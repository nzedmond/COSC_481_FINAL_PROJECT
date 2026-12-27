"""Rules for one night in the house. No drawing and no keyboard here."""
from house_world import *
from house_actors import Girl, Guard, Controls

NIGHT_SECONDS = 330.0                 # real seconds from 22:00 to 05:00
NOTES = {
    "letter": "\"We will wait for you at the church. Bring your sister, and bring the blankets.\"",
    "photograph": "Nine people outside this same door. Someone has written the names on the back.",
}


class Ripple:
    def __init__(self, x, y, radius, hers):
        self.x, self.y, self.radius, self.hers, self.age = x, y, radius, hers, 0.0


class HouseGame:
    def __init__(self):
        self.house, self.girl, self.guard = House(), Girl(), Guard()
        self.time = 0.0
        self.result = None            # caught / dawn / collapsed / away
        self.message, self.message_t = "", 0.0
        self.ripples = []
        self.panel = None             # an open Container, or "woman"
        self.pick = 0
        self.visited = {"Banana grove"}
        self.notes_read = set()
        self.say("Find food. Be gone before it gets light.", 6)

    def say(self, text, seconds=4.0):
        self.message, self.message_t = text, seconds

    def clock(self):
        m = int(22 * 60 + self.time / NIGHT_SECONDS * 420) % 1440
        return "%02d:%02d" % (m // 60, m // 10 * 10 % 60)

    def supplies(self):
        return sum(ITEMS[i]["kind"] in ("food", "water") for i in self.girl.bag)

    def finish(self, how):
        if self.result is None:
            self.result, self.panel = how, None

    def noise(self, who, radius):
        hers = who is self.girl
        if hers and radius <= 0:
            return
        self.ripples.append(Ripple(who.x, who.y - 12, radius if hers else 70, hers))
        if hers:
            self.guard.hear(who.x, who.floor, radius, self.house)

    def guard_visible(self):
        g, h = self.girl, self.guard
        return self.house.can_see(g.floor, g.x, h.floor, h.x)

    # -- what E would do here --------------------------------------------
    def target(self):
        g = self.girl
        if g.stairs:
            return None
        if g.hidden:
            return ("hide", g.hidden)
        h = self.house
        near = [("search", c) for c in h.containers] + [("hide", s) for s in h.hiding]
        near += [("door", d) for d in h.doors]
        best, best_d = None, 40
        for kind, thing in near:
            d = abs(thing.x - g.x)
            if thing.floor == g.floor and d < best_d:
                best, best_d = (kind, thing), d
        if g.floor == h.woman_floor and abs(g.x - h.woman_x) < 45:
            best = ("woman", None)
        return best

    def prompt(self):
        if self.panel or self.result:
            return ""
        g = self.girl
        t = self.target()
        if t:
            kind, thing = t
            if kind == "door":
                return "E  close door" if thing.open else "E  open door"
            if kind == "hide":
                return "E  come out" if g.hidden else "E  hide: " + thing.name
            if kind == "woman":
                return "E  sit with her"
            if thing.locked and not self.house.has_key:
                return "Locked"
            if thing.searched:
                return "E  look in " + thing.name if thing.items else thing.name + ": empty"
            return "Hold E  search " + thing.name
        if not g.stairs:
            for s in self.house.stairs:
                if g.floor in (s.low, s.high) and abs(g.x - s.end_x(g.floor)) < 34:
                    return "W  go up" if g.floor == s.low else "S  go down"
            if g.x < 150 and g.floor == GROUND:
                return "< leave with what you have"
        return ""

    # -- frame -------------------------------------------------------------
    def update(self, dt, c):
        self.message_t = max(0.0, self.message_t - dt)
        for r in self.ripples:
            r.age += dt
        self.ripples = [r for r in self.ripples if r.age < 0.9]
        if self.result:
            return
        self.time += dt
        g = self.girl

        if self.panel:
            self.update_panel(c)
            c = Controls()                      # standing still, but time passes
        else:
            if c.slot is not None:
                line = g.use(c.slot)
                if line:
                    self.say(line)
            self.interact(dt, c)

        g.update(dt, c, self)
        self.guard.update(dt, self)
        room = self.house.room_at(g.floor, g.x)
        if room:
            self.visited.add(room[0])
        for d in self.house.doors:
            d.swing += ((1.0 if d.open else 0.0) - d.swing) * min(1.0, dt * 9)

        if self.result is None:
            if g.health <= 0:
                self.finish("collapsed")
            elif g.x < EXIT_X and g.floor == GROUND and not g.hidden:
                if self.supplies() or self.time > NIGHT_SECONDS * 0.9:
                    self.finish("away")
                else:
                    g.x = EXIT_X + 4.0
                    self.say("Not yet. She has nothing to bring back.")
            elif self.time >= NIGHT_SECONDS:
                self.finish("dawn")

    def interact(self, dt, c):
        g, t = self.girl, self.target()
        searching = False
        if t and (c.act or c.act_held):
            kind, thing = t
            if kind == "search":
                if thing.locked and not self.house.has_key:
                    if c.act:
                        self.say("It needs a small key.")
                elif thing.searched:
                    if c.act and thing.items:
                        self.panel, self.pick = thing, 0
                elif c.act_held and not c.move:
                    searching = True
                    before = thing.progress
                    thing.progress += dt / thing.seconds
                    if int(before * 3) != int(thing.progress * 3):
                        self.noise(g, thing.noise)
                    if thing.progress >= 1:
                        thing.searched, thing.locked = True, False
                        self.panel, self.pick = thing, 0
            elif c.act:
                if kind == "door":
                    if not (thing.open and abs(self.guard.x - thing.x) < 24
                            and self.guard.floor == thing.floor):
                        thing.open = not thing.open
                        if not thing.open and abs(g.x - thing.x) < 16:
                            g.x = thing.x + (17 if g.x >= thing.x else -17)
                        self.noise(g, 60 if c.sneak else 130)
                elif kind == "hide":
                    if g.hidden:
                        g.hidden, g.seen_hiding = None, False
                    else:
                        g.seen_hiding = (self.guard.state == "chase"
                                         and self.guard.sees(g, self.house))
                        g.hidden, g.x = thing, float(thing.x)
                elif kind == "woman":
                    self.panel = "woman"
        if not searching:
            for box in self.house.containers:
                if not box.searched:
                    box.progress = 0.0

    def update_panel(self, c):
        g = self.girl
        if c.close:
            self.panel = None
            return
        if self.panel == "woman":
            if c.slot is not None and c.slot < len(g.bag) and not self.house.woman_helped:
                if ITEMS[g.bag[c.slot]]["kind"] == "keepsake":
                    self.say("She looks at it for a long time, and hands it back.")
                    return
                g.bag.pop(c.slot)
                self.house.woman_helped = self.house.has_key = True
                self.panel = None
                self.say("She presses a small key into her hand. \"Upstairs. Take it with you.\"", 7)
            return
        box = self.panel
        if c.slot is not None and c.slot < len(g.bag):
            box.items.append(g.bag.pop(c.slot))
        if box.items:
            self.pick = (self.pick + c.pick) % len(box.items)
            if c.act:
                if len(g.bag) >= BAG_SIZE:
                    self.say("The bag is full. Something has to stay.")
                else:
                    name = box.items.pop(self.pick)
                    g.bag.append(name)
                    self.pick = max(0, min(self.pick, len(box.items) - 1))
                    if name in NOTES and name not in self.notes_read:
                        self.notes_read.add(name)
                        self.say(NOTES[name], 8)
        elif c.act:
            self.panel = None
