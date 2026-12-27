"""Who moves through the house: the girl, and the man searching it."""
import random
from house_world import *

SNEAK, WALK, RUN = 52.0, 100.0, 190.0
STEP_NOISE = {"sneak": 0, "walk": 105, "run": 380}
HUNGER_PER_SEC = 0.13


class Controls:
    """One frame of input. The game fills it from the keyboard."""
    def __init__(self, **kw):
        self.move = 0            # -1 left, 1 right
        self.up = self.down = self.run = self.sneak = False
        self.act = False         # E pressed this frame
        self.act_held = False    # E held down
        self.close = False
        self.slot = None         # 0-5 when a number key is pressed
        self.pick = 0            # -1 / 1 to move through a list
        self.__dict__.update(kw)


class Walker:
    def __init__(self, floor, x):
        self.floor, self.x, self.y = floor, float(x), float(FLOOR_Y[floor])
        self.facing = 1
        self.stairs, self.stair_t, self.stair_dir = None, 0.0, 0
        self.stride, self.speed = 0.0, 0.0
        self.step_acc = 0.0

    def take_stairs(self, stairs):
        self.stairs = stairs
        up = self.floor == stairs.low
        self.stair_t, self.stair_dir = (0.0, 1) if up else (1.0, -1)

    def climb(self, speed, dt):
        s = self.stairs
        length = ((s.high_x - s.low_x) ** 2 + (FLOOR_Y[s.low] - FLOOR_Y[s.high]) ** 2) ** 0.5
        self.stair_t += self.stair_dir * speed * dt / length
        self.stride += speed * dt
        self.facing = self.stair_dir * (1 if s.high_x > s.low_x else -1)
        self.floor = s.high if self.stair_t > 0.5 else s.low
        self.x, self.y = s.point(max(0.0, min(1.0, self.stair_t)))
        if not 0.0 < self.stair_t < 1.0:
            self.y = float(FLOOR_Y[self.floor])
            self.stairs = None

    def footstep(self, dist, every):
        self.step_acc += dist
        if self.step_acc >= every:
            self.step_acc = 0.0
            return True
        return False


class Girl(Walker):
    def __init__(self):
        super().__init__(GROUND, 110)
        self.health, self.hunger = 100.0, 45.0
        self.bag = []
        self.hidden = None
        self.seen_hiding = False      # he watched her go in, so it won't help
        self.gait = "walk"

    def use(self, i):
        """Eat, drink or use the item in slot i. Returns a line for the player."""
        if i >= len(self.bag):
            return None
        name = self.bag[i]
        item = ITEMS[name]
        if item["kind"] == "keepsake":
            return item["desc"]
        if item["kind"] == "heal":
            if self.health >= 100:
                return "She isn't hurt. Better to save it."
            self.health = min(100.0, self.health + item["heal"])
        else:
            self.hunger = max(0.0, self.hunger - item["eat"])
        self.bag.pop(i)
        return {"food": "She eats slowly, to make it last.",
                "water": "A few mouthfuls.", "heal": "That will hold."}[item["kind"]]

    def update(self, dt, c, game):
        self.hunger = min(100.0, self.hunger + HUNGER_PER_SEC * dt)
        if self.hunger >= 100:
            self.health = max(0.0, self.health - 2.0 * dt)
        weak = self.hunger > 85
        self.gait = "sneak" if c.sneak else ("run" if c.run and not weak else "walk")
        pace = {"sneak": SNEAK, "walk": WALK, "run": RUN}[self.gait] * (0.85 if weak else 1.0)
        self.speed = 0.0
        if self.hidden:
            return

        if self.stairs:
            self.speed = pace
            self.climb(pace, dt)
            if self.footstep(pace * dt, 38):
                game.noise(self, STEP_NOISE[self.gait] * 1.15)
            return

        for s in game.house.stairs:
            if self.floor in (s.low, s.high) and abs(self.x - s.end_x(self.floor)) < 34:
                if (c.up and self.floor == s.low) or (c.down and self.floor == s.high):
                    self.take_stairs(s)
                    return

        if c.move:
            self.facing = c.move
            self.speed = pace
            new_x = self.x + c.move * pace * dt
            for d in game.house.doors:
                if d.floor == self.floor and not d.open:
                    if self.x < d.x <= new_x + 15:
                        new_x = d.x - 15.5
                    elif new_x - 15 <= d.x < self.x:
                        new_x = d.x + 15.5
            left, right = game.house.bounds(self.floor)
            new_x = max(left + 16, min(right - 16, new_x))
            moved = abs(new_x - self.x)
            for floor, a, b in game.house.glass:
                if floor == self.floor and self.gait != "sneak":
                    if a <= new_x <= b and not a <= self.x <= b:
                        self.health = max(0.0, self.health - 10)
                        game.noise(self, 300)
                        game.say("Broken glass. She should have gone slowly.")
            self.x = new_x
            self.stride += moved
            if moved < 0.01:
                self.speed = 0.0
            elif self.footstep(moved, 46):
                game.noise(self, STEP_NOISE[self.gait])


# Where he goes: floor, x, seconds to wait there
PATROL = [
    (GROUND, 1240, 3.0), (GROUND, 1500, 4.0), (GROUND, 1850, 4.5),
    (GROUND, 1120, 1.5), (UPPER, 1100, 3.0), (UPPER, 1600, 4.5),
    (UPPER, 640, 4.0), (GROUND, 800, 3.5), (GROUND, 1450, 2.0),
    (CELLAR, 1120, 3.5), (GROUND, 640, 3.0),
]


class Guard(Walker):
    """patrol -> wary (heard or glimpsed something) -> chase -> search -> patrol"""
    RANGE, RANGE_SNEAK = 430, 290

    def __init__(self):
        super().__init__(GROUND, 1240)
        self.state, self.alert = "patrol", 0.0
        self.route_i, self.wait = 0, 3.0
        self.goal = None
        self.unseen, self.door_delay = 0.0, 0.0
        self.look_t = 0.0
        self.opened = []              # doors to pull shut behind him

    # -- senses --------------------------------------------------------
    def sees(self, girl, house):
        if girl.hidden and not girl.seen_hiding:
            return False
        if not house.can_see(self.floor, self.x, girl.floor, girl.x):
            return False
        dx = girl.x - self.x
        if abs(dx) < 48:
            return True
        reach = self.RANGE_SNEAK if girl.gait == "sneak" else self.RANGE
        return dx * self.facing > 0 and abs(dx) < reach

    def hear(self, x, floor, radius, house):
        dist = abs(x - self.x) + 170 * abs(floor - self.floor)
        if floor == self.floor:
            radius *= 0.72 ** len(house.closed_doors_between(floor, x, self.x))
        if dist > radius:
            return
        if self.state == "chase":
            self.goal = (floor, x)
        else:
            self.state, self.goal = "wary", (floor, x)
            self.wait = 0.7
            self.alert = max(self.alert, 0.35)

    # -- movement ------------------------------------------------------
    def go(self, floor, x, pace, dt, game):
        """Step towards a place, using stairs and doors. True on arrival."""
        self.speed = 0.0
        if self.door_delay > 0:
            self.door_delay -= dt
            return False
        if self.stairs:
            self.speed = pace
            self.climb(pace, dt)
        else:
            stairs = None
            tx = x
            if floor != self.floor:
                stairs = game.house.stairs_towards(self.floor, floor)
                tx = stairs.end_x(self.floor)
            dx = tx - self.x
            if abs(dx) < 5:
                if stairs is None:
                    return True
                self.take_stairs(stairs)
                return False
            self.facing = 1 if dx > 0 else -1
            step = min(abs(dx), pace * dt)
            for d in game.house.doors:
                if d.floor == self.floor and not d.open and 0 < (d.x - self.x) * self.facing < 26:
                    d.open = True
                    self.opened.append(d)
                    self.door_delay = 0.45
                    game.noise(self, 0)
                    return False
            self.x += self.facing * step
            self.stride += step
            self.speed = pace
        if self.footstep(pace * dt, 50):
            game.noise(self, 0)
        if self.state != "chase":
            for d in self.opened[:]:
                if d.floor != self.floor or abs(d.x - self.x) > 34:
                    if abs(game.girl.x - d.x) > 20 or game.girl.floor != d.floor:
                        d.open = False
                        self.opened.remove(d)
        return False

    def update(self, dt, game):
        girl, house = game.girl, game.house
        seen = self.sees(girl, house)
        if seen:
            dist = abs(girl.x - self.x)
            rate = 3.2 if dist < 110 else 1.35 - dist / 500.0
            self.alert = min(1.0, self.alert + rate * (0.6 if girl.gait == "sneak" else 1.0) * dt)
            if self.alert >= 1.0 and self.state != "chase":
                self.state = "chase"
                self.door_delay = 0.35
                game.say("He has seen her. Run.")
            elif self.alert > 0.35 and self.state in ("patrol", "search"):
                self.state, self.wait = "wary", 0.6
            if self.state in ("wary", "chase"):
                self.goal = (girl.floor, girl.x)
            self.unseen = 0.0
        else:
            self.unseen += dt
            if self.state != "chase":
                self.alert = max(0.0, self.alert - 0.16 * dt)

        if self.state == "patrol":
            floor, x, wait = PATROL[self.route_i]
            if self.go(floor, x, 72, dt, game):
                self.look_around(dt)
                self.wait -= dt
                if self.wait <= 0:
                    self.route_i = (self.route_i + 1) % len(PATROL)
                    self.wait = PATROL[self.route_i][2]
        elif self.state == "wary":
            if self.wait > 0:
                self.wait -= dt
                self.speed = 0.0
            elif self.go(self.goal[0], self.goal[1], 88, dt, game):
                self.start_search(4.0)
        elif self.state == "chase":
            arrived = self.go(self.goal[0], self.goal[1], 168, dt, game)
            if (girl.floor == self.floor and abs(girl.x - self.x) < 27
                    and (not girl.hidden or girl.seen_hiding)):
                game.finish("caught")
            elif arrived and self.unseen > 0.8:
                self.start_search(6.0)
                self.alert = 0.6
        elif self.state == "search":
            self.speed = 0.0
            self.look_around(dt)
            self.wait -= dt
            if self.wait <= 0:
                self.state, self.wait = "patrol", PATROL[self.route_i][2]

    def start_search(self, seconds):
        self.state, self.wait, self.look_t = "search", seconds, 0.0

    def look_around(self, dt):
        self.speed = 0.0
        self.look_t += dt
        if self.look_t > 1.6:
            self.look_t = random.uniform(-0.6, 0.2)
            self.facing = -self.facing
