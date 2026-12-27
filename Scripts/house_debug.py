"""God mode for testing. Only active when the game is started with --god:

    .venv/bin/python Scripts/house_main.py --god

It works by wrapping one running HouseGame, so the real rules stay untouched.
"""
import pyray as rl
from house_world import *
from house_actors import Controls
from house_game import NIGHT_SECONDS

K = rl.KeyboardKey
HIM = ["ignores her", "hunts, can't catch", "frozen"]
HELP = [
    ("G", "god mode"), ("Click", "jump there"), ("Shift", "move very fast"),
    ("V", "the man"), ("L", "light everything"), ("T", "stop the clock"),
    ("[  ]", "30 minutes back / on"), ("I", "add next item"), ("X", "empty the bag"),
    ("K", "small key"), ("H", "heal and feed"), ("O", "see next ending"),
    ("N", "new night"), ("Tab", "hide this list"),
]


class GodMode:
    def __init__(self):
        self.on, self.him, self.light, self.stop_clock = True, 0, True, True
        self.help, self.item_i, self.ending_i = True, 0, 0

    def attach(self, game):
        """Wrap a fresh game. Each wrapper falls back to the real rule when off."""
        self.game = game
        guard = game.guard
        finish, sees, hear = game.finish, guard.sees, guard.hear
        update, visible = guard.update, game.guard_visible

        def god_finish(how):
            if not self.on or how == "away":
                finish(how)
        game.finish, self.real_finish = god_finish, finish
        guard.sees = lambda girl, house: not (self.on and self.him == 0) and sees(girl, house)

        def god_hear(*args):
            if not (self.on and self.him == 0):
                hear(*args)
        guard.hear = god_hear

        def god_update(dt, g):
            if self.on and self.him == 2:
                guard.speed = 0.0
            else:
                update(dt, g)
        guard.update = god_update
        game.guard_visible = lambda: (self.on and self.light) or visible()

    def calm(self):
        """Send him back to his patrol."""
        guard = self.game.guard
        guard.state, guard.alert, guard.goal, guard.wait = "patrol", 0.0, None, 0.5

    def keys(self, camera):
        """Read the debug keys. Returns True when a new night was asked for."""
        hit, game = rl.is_key_pressed, self.game
        girl = game.girl
        if hit(K.KEY_TAB):
            self.help = not self.help
        if hit(K.KEY_N):
            return True
        if hit(K.KEY_G):
            self.on = not self.on
            self.calm()
            game.say("God mode on." if self.on else "God mode off. Normal rules.")
        if not self.on or game.result:
            return False
        if hit(K.KEY_V):
            self.him = (self.him + 1) % 3
            self.calm()
        if hit(K.KEY_L):
            self.light = not self.light
        if hit(K.KEY_T):
            self.stop_clock = not self.stop_clock
        for key, step in ((K.KEY_LEFT_BRACKET, -1), (K.KEY_RIGHT_BRACKET, 1)):
            if hit(key):
                game.time = max(0.0, min(NIGHT_SECONDS - 1, game.time + step * NIGHT_SECONDS / 14))
        if hit(K.KEY_I):
            if len(girl.bag) < BAG_SIZE:
                girl.bag.append(list(ITEMS)[self.item_i % len(ITEMS)])
                self.item_i += 1
            else:
                game.say("The bag is full. X empties it.")
        if hit(K.KEY_X):
            girl.bag.clear()
        if hit(K.KEY_K):
            game.house.has_key = not game.house.has_key
        if hit(K.KEY_H):
            girl.health, girl.hunger = 100.0, 0.0
        if hit(K.KEY_O):
            self.real_finish(("caught", "dawn", "collapsed", "away")[self.ending_i % 4])
            self.ending_i += 1
        if rl.is_mouse_button_pressed(rl.MouseButton.MOUSE_BUTTON_LEFT):
            p = rl.get_screen_to_world_2d(rl.get_mouse_position(), camera)
            self.jump(p.x, p.y)
        return False

    def jump(self, x, y):
        floor = UPPER if y < FLOOR_Y[UPPER] + 10 else GROUND if y < FLOOR_Y[GROUND] + 10 else CELLAR
        left, right = self.game.house.bounds(floor)
        girl = self.game.girl
        girl.hidden, girl.seen_hiding, girl.stairs = None, False, None
        girl.floor, girl.x = floor, float(max(left + 16, min(right - 16, x)))
        if floor == GROUND:
            girl.x = max(girl.x, 70.0)              # don't land on the exit
        girl.y, self.game.panel = float(FLOOR_Y[floor]), None

    def update(self, dt, c):
        """Stands in for game.update."""
        game, girl = self.game, self.game.girl
        if not self.on:
            game.update(dt, c)
            return
        time, health, hunger = min(game.time, NIGHT_SECONDS - 1), girl.health, girl.hunger
        game.time = time
        if c.run and not game.panel and not game.result:
            for _ in range(2):
                girl.update(dt, Controls(move=c.move, up=c.up, down=c.down, run=True), game)
        game.update(dt, c)
        # nothing wears her down, but eating and bandages still work
        girl.health, girl.hunger = max(health, girl.health), min(hunger, girl.hunger)
        if self.stop_clock:
            game.time = time

    def draw(self, r, paper, dim):
        game, m = self.game, self.game.guard
        x, y = 28, 92
        r.text("GOD MODE" if self.on else "god mode off  (G)", x, y, 18, paper if self.on else dim)
        if not self.on:
            return
        state = {"G": "on", "V": HIM[self.him], "L": "on" if self.light else "off",
                 "T": "stopped" if self.stop_clock else "running",
                 "I": list(ITEMS)[self.item_i % len(ITEMS)],
                 "K": "yes" if game.house.has_key else "no"}
        if self.help:
            for i, (key, what) in enumerate(HELP):
                yy = y + 26 + i * 21
                r.text(key, x, yy, 18, paper)
                r.text(what + (": " + state[key] if key in state else ""), x + 48, yy, 18, dim)
            y += 26 + len(HELP) * 21
        room = game.house.room_at(m.floor, m.x)
        r.text("Him: %s, %s, alert %d%%" % (room[0] if room else "stairs", m.state, m.alert * 100), x, y + 28, 18, dim)
        r.text("Her: floor %d, x %d" % (game.girl.floor, game.girl.x), x, y + 49, 18, dim)
