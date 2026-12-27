"""The abandoned house: layout, doors, stairs, containers and items.

Pure data and geometry, with no drawing, so it is easy to edit and test.
To add a room, container or hiding place, add a line to the lists below.
"""

VIEW_W, VIEW_H = 1280, 720

UPPER, GROUND, CELLAR = 0, 1, 2
FLOOR_Y = {UPPER: 400, GROUND: 610, CELLAR: 820}   # y of the walking surface
ROOM_H = 188                                       # floor to ceiling
HOUSE_L, HOUSE_R = 560, 1760
WORLD_L, WORLD_R = 0, 2260
EXIT_X = 45                                        # leave through the grove

# name, floor, left, right
ROOMS = [
    ("Banana grove", GROUND, WORLD_L, HOUSE_L),
    ("Front room",   GROUND, 560, 960),
    ("Hall",         GROUND, 960, 1330),
    ("Kitchen",      GROUND, 1330, 1760),
    ("Yard",         GROUND, HOUSE_R, WORLD_R),
    ("Bedroom",      UPPER,  560, 900),
    ("Landing",      UPPER,  900, 1250),
    ("Study",        UPPER,  1250, 1760),
    ("Store cellar", CELLAR, 1000, 1480),
    ("Back cellar",  CELLAR, 1480, 1760),
]

# Items ----------------------------------------------------------------
# kind: food / water feed her, heal restores health, keepsake only takes space
ITEMS = {
    "sweet potato": dict(kind="food", eat=30, desc="Filling, even cold."),
    "beans":        dict(kind="food", eat=22, desc="A small bag, already cooked."),
    "bananas":      dict(kind="food", eat=18, desc="Bruised, but good."),
    "water":        dict(kind="water", eat=10, desc="A jerrycan, half full."),
    "bandage":      dict(kind="heal", heal=30, desc="Clean cloth strips."),
    "medicine":     dict(kind="heal", heal=60, desc="Someone will need this."),
    "photograph":   dict(kind="keepsake", desc="A family, dressed for a wedding."),
    "letter":       dict(kind="keepsake", desc="Folded small. Never sent."),
}
BAG_SIZE = 6
GOAL = 3      # food or water she needs to carry out


class Door:
    def __init__(self, floor, x, is_open=False):
        self.floor, self.x, self.open = floor, x, is_open
        self.swing = 1.0 if is_open else 0.0      # animated by the renderer


class Stairs:
    """Runs from (low_x, low floor) up to (high_x, high floor)."""
    def __init__(self, low, low_x, high, high_x):
        self.low, self.low_x, self.high, self.high_x = low, low_x, high, high_x

    def end_x(self, floor):
        return self.low_x if floor == self.low else self.high_x

    def other(self, floor):
        return self.high if floor == self.low else self.low

    def point(self, t):
        """t = 0 at the bottom, 1 at the top."""
        y0, y1 = FLOOR_Y[self.low], FLOOR_Y[self.high]
        return self.low_x + (self.high_x - self.low_x) * t, y0 + (y1 - y0) * t


class Container:
    def __init__(self, look, name, floor, x, items, seconds=2.0, noise=70, locked=False):
        self.look, self.name, self.floor, self.x = look, name, floor, x
        self.items, self.seconds, self.noise = list(items), seconds, noise
        self.locked, self.searched, self.progress = locked, False, 0.0


class HidingSpot:
    def __init__(self, look, name, floor, x):
        self.look, self.name, self.floor, self.x = look, name, floor, x


class House:
    def __init__(self):
        self.doors = [
            Door(GROUND, 560), Door(GROUND, 960, True), Door(GROUND, 1330),
            Door(GROUND, 1760), Door(UPPER, 900), Door(UPPER, 1250, True),
            Door(CELLAR, 1480),
        ]
        self.stairs = [
            Stairs(GROUND, 1010, UPPER, 1190),
            Stairs(CELLAR, 1230, GROUND, 1400),
        ]
        self.containers = [
            Container("plant",   "banana plant", GROUND, 440, ["bananas"], 2.5),
            Container("cabinet", "sideboard",    GROUND, 670, ["beans", "letter"]),
            Container("basket",  "basket",       GROUND, 880, ["bandage"], 1.2, 40),
            Container("crate",   "crate",        GROUND, 1270, ["water"], 2.4, 170),
            Container("cabinet", "cupboard",     GROUND, 1480, ["sweet potato", "water"]),
            Container("stove",   "cooking pot",  GROUND, 1690, ["beans"], 1.5, 150),
            Container("well",    "well",         GROUND, 2060, ["water"], 3.5, 190),
            Container("dresser", "dresser",      UPPER, 830, ["bandage"]),
            Container("cabinet", "shelf",        UPPER, 1060, ["water"]),
            Container("desk",    "desk",         UPPER, 1390, ["beans"], 1.8, 50),
            Container("trunk",   "locked trunk", UPPER, 1670,
                      ["medicine", "photograph", "beans"], 2.6, 90, locked=True),
            Container("sacks",   "sacks",        CELLAR, 1060, ["sweet potato", "beans"], 2.4, 40),
            Container("cabinet", "cellar shelf", CELLAR, 1430, ["sweet potato"]),
        ]
        self.hiding = [
            HidingSpot("plant_hide", "banana leaves", GROUND, 290),
            HidingSpot("curtain",    "curtain",       GROUND, 775),
            HidingSpot("table",      "table",         GROUND, 1570),
            HidingSpot("plant_hide", "banana leaves", GROUND, 1900),
            HidingSpot("bed",        "bed",           UPPER, 690),
            HidingSpot("curtain",    "curtain",       UPPER, 1530),
            HidingSpot("barrel",     "barrels",       CELLAR, 1145),
        ]
        self.glass = [(GROUND, 1612, 1650), (UPPER, 955, 990)]   # crossed upright, it cuts
        self.woman_x, self.woman_floor = 1665, CELLAR
        self.woman_helped = False
        self.has_key = False

    # -- geometry ------------------------------------------------------
    def room_at(self, floor, x):
        for room in ROOMS:
            if room[1] == floor and room[2] <= x < room[3]:
                return room
        return None

    def bounds(self, floor):
        rs = [r for r in ROOMS if r[1] == floor]
        return min(r[2] for r in rs), max(r[3] for r in rs)

    def sight_span(self, floor, x):
        """The stretch of a floor visible from x: closed doors end it."""
        left, right = self.bounds(floor)
        for d in self.doors:
            if d.floor == floor and not d.open:
                if d.x <= x:
                    left = max(left, d.x)
                else:
                    right = min(right, d.x)
        return left, right

    def can_see(self, floor_a, xa, floor_b, xb):
        if floor_a != floor_b:
            return False
        left, right = self.sight_span(floor_a, xa)
        return left <= xb <= right

    def closed_doors_between(self, floor, xa, xb):
        lo, hi = min(xa, xb), max(xa, xb)
        return [d for d in self.doors if d.floor == floor and not d.open and lo < d.x < hi]

    def stairs_towards(self, floor, target_floor):
        step = floor + (1 if target_floor > floor else -1)
        for s in self.stairs:
            if {s.low, s.high} == {floor, step}:
                return s
        return None
