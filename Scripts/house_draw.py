"""Draws the cutaway house. Everything here is made of simple shapes, so the
look can be changed without any image files."""
import math
import os
import random
import pyray as rl
from house_world import *
from house_actors import Guard

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLAB = 14


def C(r, g, b, a=255):
    return rl.Color(int(r), int(g), int(b), int(a))


INK = C(17, 18, 21)
PAPER = C(214, 208, 194)
DIM = C(146, 143, 135)
EMBER = C(196, 104, 62)


# -- shape helpers -----------------------------------------------------------
def rect(x, y, w, h, c):
    rl.draw_rectangle_rec(rl.Rectangle(x, y, w, h), c)


def line(x1, y1, x2, y2, w, c):
    rl.draw_line_ex(rl.Vector2(x1, y1), rl.Vector2(x2, y2), w, c)


def limb(x1, y1, x2, y2, w, c):
    line(x1, y1, x2, y2, w, c)
    rl.draw_circle_v(rl.Vector2(x2, y2), w / 2, c)
    rl.draw_circle_v(rl.Vector2(x1, y1), w / 2, c)


def tri(a, b, c, col):
    if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0:
        b, c = c, b                                    # raylib culls clockwise
    rl.draw_triangle(rl.Vector2(*a), rl.Vector2(*b), rl.Vector2(*c), col)


def quad(a, b, c, d, col):
    tri(a, b, c, col)
    tri(a, c, d, col)


def dot(x, y, r, c):
    rl.draw_circle_v(rl.Vector2(x, y), r, c)


# -- people ------------------------------------------------------------------
def draw_person(x, y, facing, stride, speed, h, coat, skin, crouch=0.0, dress=False,
                torch=False, bag=False, t=0.0):
    """Side-view figure standing on (x, y). stride drives the legs."""
    k = h / 100.0
    moving = speed > 1
    phase = stride / (15.0 * k)
    swing = math.sin(phase) * (17 if speed < 140 else 26) * k if moving else 0
    bob = abs(math.cos(phase)) * 2 * k if moving else math.sin(t * 1.7) * 0.7 * k
    hip = y - (46 - 15 * crouch) * k - bob
    lean = (5 * crouch + (6 if speed > 140 else 1.5)) * facing * k
    neck_x, neck_y = x + lean * 1.7, hip - (31 - 5 * crouch) * k
    dark = C(coat.r * .62, coat.g * .62, coat.b * .62)
    f = facing

    def leg(s, col):
        lift = max(0.0, math.cos(phase if s > 0 else phase + math.pi)) * 7 * k if moving else 0
        foot_x, foot_y = x + s * swing + (0 if moving else s * 4 * k), y - 3 * k - lift
        knee_x = (x + foot_x) / 2 + f * (4 + 12 * crouch) * k
        knee_y = (hip + foot_y) / 2
        limb(x, hip, knee_x, knee_y, 9 * k, col)
        limb(knee_x, knee_y, foot_x, foot_y, 7 * k, col)
        limb(foot_x, foot_y, foot_x + f * 7 * k, foot_y + k, 5 * k, INK)

    legs = skin if dress else C(46, 46, 48)
    leg(-1, C(legs.r * .7, legs.g * .7, legs.b * .7))
    # far arm
    limb(neck_x, neck_y + 5 * k, x - swing * .6 * 1 + f * 3 * k, hip - 2 * k, 6 * k, dark)
    leg(1, legs)
    # body
    if dress:
        sway = swing * .25
        quad((neck_x - 8 * k, neck_y + k), (neck_x + 8 * k, neck_y + k),
             (x + 15 * k + sway, hip + 21 * k), (x - 14 * k + sway, hip + 21 * k), coat)
        quad((x - 9 * k, hip), (x - 4 * k, hip), (x - 5 * k + sway, hip + 21 * k),
             (x - 14 * k + sway, hip + 21 * k), dark)
    else:
        quad((neck_x - 11 * k, neck_y + k), (neck_x + 11 * k, neck_y + k),
             (x + 10 * k, hip + 8 * k), (x - 11 * k, hip + 8 * k), coat)
        quad((neck_x - 11 * k, neck_y + k), (neck_x - 3 * k, neck_y + k),
             (x - 4 * k, hip + 8 * k), (x - 11 * k, hip + 8 * k), dark)
    dot(neck_x, neck_y + 3 * k, 7 * k, coat)
    if bag:
        rl.draw_ellipse(int(x - f * 13 * k), int(hip - 9 * k), 9 * k, 13 * k, C(98, 84, 62))
        line(neck_x, neck_y, x - f * 14 * k, hip - 14 * k, 3 * k, C(70, 60, 45))
    # head
    hx, hy = neck_x + f * 2.5 * k, neck_y - 10 * k
    line(neck_x, neck_y + 3 * k, hx, hy, 6 * k, skin)
    dot(hx, hy, 8.4 * k, skin)
    dot(hx + f * 7 * k, hy + 2 * k, 2.6 * k, skin)
    if dress:                                          # headscarf
        rl.draw_circle_sector(rl.Vector2(hx, hy), 9.6 * k, 170 if f > 0 else 190,
                              350 if f > 0 else 370, 16, C(150, 132, 104))
        dot(hx - f * 8 * k, hy + 2 * k, 4 * k, C(150, 132, 104))
    else:                                              # cap
        rl.draw_circle_sector(rl.Vector2(hx, hy), 9.6 * k, 180, 360, 16, C(38, 40, 38))
        line(hx, hy - k, hx + f * 14 * k, hy - k, 3 * k, C(38, 40, 38))
    # near arm
    if torch:
        ex, ey = neck_x + f * 13 * k, neck_y + 21 * k
        hx2, hy2 = ex + f * 14 * k, ey - 6 * k
        limb(neck_x, neck_y + 5 * k, ex, ey, 8 * k, coat)
        limb(ex, ey, hx2, hy2, 6 * k, coat)
        line(hx2, hy2, hx2 + f * 11 * k, hy2, 5 * k, C(120, 118, 105))
        return hx2 + f * 11 * k, hy2
    hand_x = x + swing * .7 + f * (4 + 9 * crouch) * k
    limb(neck_x, neck_y + 5 * k, (neck_x + hand_x) / 2 - f * 3 * k, (neck_y + hip) / 2 + 3 * k, 7 * k, coat)
    limb((neck_x + hand_x) / 2 - f * 3 * k, (neck_y + hip) / 2 + 3 * k, hand_x, hip, 5 * k, skin)
    return hx, hy


def draw_woman(x, y, t):
    """Sitting against the wall, wrapped in a blanket."""
    b = math.sin(t * 1.2) * .8
    cloth, dark = C(92, 78, 88), C(62, 54, 62)
    quad((x - 6, y - 48 + b), (x + 14, y - 46 + b), (x + 22, y), (x - 26, y), cloth)
    quad((x - 24, y - 24), (x - 6, y - 30), (x - 4, y), (x - 38, y), cloth)
    quad((x + 4, y - 40 + b), (x + 14, y - 46 + b), (x + 22, y), (x + 6, y), dark)
    dot(x + 1, y - 57 + b, 9, C(82, 58, 46))
    rl.draw_circle_sector(rl.Vector2(x + 2, y - 58 + b), 11, 180, 360, 16, C(132, 122, 116))


# -- furniture ----------------------------------------------------------------
WOOD, WOOD_D, WOOD_L = C(92, 74, 58), C(62, 50, 41), C(116, 95, 74)


def banana_plant(x, y, seed, t, near=False):
    rnd = random.Random(seed)
    col = C(48, 62, 50) if not near else C(58, 76, 56)
    h = rnd.uniform(105, 150)
    line(x, y, x + 3, y - h, 13, C(66, 66, 50))
    line(x - 3, y, x, y - h, 4, C(84, 82, 62))
    for i in range(8):
        a = -math.pi / 2 + (i - 3.5) * .42 + rnd.uniform(-.1, .1)
        ln = rnd.uniform(62, 98)
        droop = abs(i - 3.5) * 13 + math.sin(t * .8 + seed + i) * 3
        mx, my = x + math.cos(a) * ln * .55, y - h + math.sin(a) * ln * .6
        ex, ey = x + math.cos(a) * ln, y - h + math.sin(a) * ln * .6 + droop
        shade = rnd.uniform(.75, 1.15)
        c = C(col.r * shade, col.g * shade, col.b * shade)
        quad((x, y - h), (mx - 4, my - 16), (ex, ey), (mx + 4, my + 14), c)
        line(x, y - h, mx, my, 2, C(88, 98, 72))


def draw_thing(look, x, y, opened, t, front=False):
    if look == "plant" or look == "plant_hide":
        if look == "plant_hide":
            banana_plant(x - 26, y, int(x), t, True)
            banana_plant(x + 24, y, int(x) + 5, t, True)
        else:
            banana_plant(x, y, int(x), t, True)
            if not opened:
                for i in range(5):
                    line(x + 12 + i * 3, y - 96 + i % 2 * 5, x + 15 + i * 3, y - 80 + i % 2 * 5, 5, C(158, 148, 72))
    elif look == "cabinet":
        rect(x - 32, y - 92, 64, 92, WOOD_D)
        rect(x - 29, y - 89, 58, 84, WOOD)
        rect(x - 35, y - 96, 70, 6, WOOD_L)
        if opened:
            rect(x - 27, y - 86, 54, 78, C(28, 24, 22))
            rect(x - 27, y - 50, 54, 4, WOOD_D)
            quad((x - 29, y - 89), (x - 42, y - 84), (x - 42, y - 2), (x - 29, y - 5), WOOD_L)
        else:
            line(x, y - 88, x, y - 6, 2, WOOD_D)
            dot(x - 5, y - 46, 2, WOOD_L)
            dot(x + 5, y - 46, 2, WOOD_L)
    elif look == "dresser":
        rect(x - 30, y - 56, 60, 56, WOOD_D)
        for i in range(3):
            pull = 6 if opened and i == 1 else 0
            rect(x - 27 - pull, y - 52 + i * 17, 54 + pull, 14, WOOD if not pull else WOOD_L)
            dot(x, y - 45 + i * 17, 2, WOOD_D)
        rect(x - 33, y - 60, 66, 5, WOOD_L)
        rl.draw_ellipse(int(x), int(y - 86), 15, 21, WOOD_D)
        rl.draw_ellipse(int(x), int(y - 86), 12, 18, C(88, 98, 108))
    elif look == "basket":
        quad((x - 20, y - 26), (x + 20, y - 26), (x + 15, y), (x - 15, y), C(122, 100, 66))
        for i in range(4):
            line(x - 19 + i, y - 22 + i * 6, x + 19 - i, y - 22 + i * 6, 2, C(88, 72, 48))
        if not opened:
            rl.draw_ellipse(int(x), int(y - 27), 18, 6, C(134, 128, 116))
    elif look == "crate":
        rect(x - 25, y - 44, 50, 44, WOOD)
        for i in range(4):
            line(x - 25, y - 44 + i * 14, x + 25, y - 44 + i * 14, 2, WOOD_D)
        line(x - 22, y - 2, x + 22, y - 42, 4, WOOD_D)
        if opened:
            line(x - 28, y - 46, x + 14, y - 62, 5, WOOD_L)
    elif look == "stove":
        rect(x - 32, y - 40, 64, 40, C(74, 62, 56))
        rect(x - 12, y - 26, 24, 26, C(24, 20, 19))
        rl.draw_ellipse(int(x), int(y - 50), 20, 14, C(44, 44, 46))
        rect(x - 21, y - 60, 42, 5, C(60, 60, 62))
        rect(x + 34, y - ROOM_H, 12, ROOM_H, C(52, 48, 47))
    elif look == "well":
        rect(x - 38, y - 34, 76, 34, C(92, 92, 92))
        for i in range(3):
            for j in range(4):
                rl.draw_rectangle_lines(int(x - 38 + j * 19 + (i % 2) * 7), int(y - 34 + i * 11), 19, 11, C(62, 63, 66))
        line(x - 32, y - 34, x - 32, y - 104, 5, WOOD_D)
        line(x + 32, y - 34, x + 32, y - 104, 5, WOOD_D)
        line(x - 40, y - 104, x + 40, y - 104, 6, WOOD)
        line(x, y - 102, x, y - 56, 2, C(130, 120, 98))
        rect(x - 7, y - 58, 14, 14, C(104, 108, 110))
    elif look == "desk":
        rect(x - 44, y - 50, 88, 7, WOOD_L)
        rect(x - 40, y - 44, 24, 44, WOOD_D)
        rect(x + 34, y - 44, 6, 44, WOOD_D)
        rect(x - 38, y - 40, 20, 12, WOOD if not opened else C(28, 24, 22))
        rect(x + 2, y - 55, 26, 5, C(108, 62, 52))
        rect(x + 5, y - 60, 22, 5, C(76, 86, 92))
    elif look == "trunk":
        rect(x - 34, y - 32, 68, 32, C(78, 58, 46))
        rect(x - 24, y - 32, 5, 32, C(110, 96, 72))
        rect(x + 19, y - 32, 5, 32, C(110, 96, 72))
        if opened:
            quad((x - 34, y - 34), (x + 34, y - 34), (x + 30, y - 58), (x - 30, y - 58), C(58, 43, 35))
        else:
            rect(x - 36, y - 42, 72, 12, C(92, 69, 54))
            rect(x - 5, y - 34, 10, 11, C(158, 138, 90))
    elif look == "sacks":
        for dx, dy, w in ((-18, 0, 21), (17, 0, 20), (0, -24, 19)):
            rl.draw_ellipse(int(x + dx), int(y - 15 + dy), w, 16, C(118, 104, 80))
            rl.draw_ellipse(int(x + dx - 4), int(y - 18 + dy), w * .6, 9, C(136, 121, 94))
            line(x + dx - 5, y - 31 + dy, x + dx + 5, y - 31 + dy, 4, C(84, 72, 54))
    elif look == "barrel":
        for dx in (-26, 24):
            rect(x + dx - 20, y - 60, 40, 60, C(74, 60, 48))
            rl.draw_ellipse(int(x + dx), int(y - 60), 20, 5, C(98, 80, 63))
            for yy in (48, 28, 10):
                rect(x + dx - 21, y - yy, 42, 4, C(62, 64, 66))
    elif look == "bed":
        rect(x - 62, y - 32, 124, 10, WOOD)
        rect(x - 60, y - 44, 120, 14, C(126, 122, 114))
        quad((x - 22, y - 47), (x + 62, y - 47), (x + 62, y - 14), (x - 26, y - 20), C(92, 98, 108))
        rl.draw_ellipse(int(x - 44), int(y - 47), 17, 7, C(152, 148, 138))
        rect(x - 66, y - 70, 6, 70, WOOD_D)
        rect(x + 60, y - 52, 6, 52, WOOD_D)
    elif look == "table":
        cloth = C(118, 108, 96)
        rect(x - 50, y - 54, 100, 7, WOOD_L)
        rect(x - 44, y - 48, 6, 48, WOOD_D)
        rect(x + 38, y - 48, 6, 48, WOOD_D)
        quad((x - 52, y - 55), (x + 52, y - 55), (x + 48, y - 18), (x - 49, y - 22), cloth)
        for i in range(7):
            line(x - 42 + i * 14, y - 52, x - 43 + i * 14, y - 24, 2, C(98, 90, 80))
        dot(x + 20, y - 60, 5, C(134, 134, 128))
    elif look == "curtain":
        rect(x - 38, y - 158, 76, 5, WOOD_D)
        for i in range(7):
            s = .8 + .25 * (i % 2)
            sway = math.sin(t * .9 + i) * 1.5
            quad((x - 34 + i * 10, y - 154), (x - 23 + i * 10, y - 154),
                 (x - 23 + i * 10 + sway, y - 3), (x - 34 + i * 10 + sway, y - 3),
                 C(96 * s, 66 * s, 62 * s))


# -- the renderer ----------------------------------------------------------------
class Renderer:
    def __init__(self):
        self.light = rl.load_render_texture(VIEW_W, VIEW_H)
        img = rl.gen_image_gradient_radial(256, 256, 0.0, rl.WHITE, rl.BLACK)
        self.glow = rl.load_texture_from_image(img)
        rl.unload_image(img)
        rl.set_texture_filter(self.glow, rl.TextureFilter.TEXTURE_FILTER_BILINEAR)
        path = os.path.join(ROOT, "Assets", "fonts", "LiberationSerif-Regular.ttf")
        self.fonts = {}
        for size in (18, 22, 30, 56):
            self.fonts[size] = rl.load_font_ex(path, size, rl.ffi.NULL, 0)
        self.cam = rl.Camera2D(rl.Vector2(VIEW_W / 2, VIEW_H / 2 + 40), rl.Vector2(420, 540), 0.0, 1.3)
        self.t, self.dt = 0.0, 0.0
        self.reveal = False                            # god mode: light every room
        self.shown = {r[0]: 0.0 for r in ROOMS}        # how lit each room is, eased
        rnd = random.Random(4)
        self.rain = [(rnd.uniform(0, VIEW_W), rnd.uniform(0, VIEW_H), rnd.uniform(.7, 1.3)) for _ in range(130)]
        self.cracks = [(rnd.choice(ROOMS), rnd.random(), rnd.random(), rnd.uniform(6, 22)) for _ in range(70)]
        self.grain = [(rnd.randrange(VIEW_W), rnd.randrange(VIEW_H)) for _ in range(500)]

    def close(self):
        rl.unload_render_texture(self.light)
        rl.unload_texture(self.glow)
        for f in self.fonts.values():
            rl.unload_font(f)

    # text -------------------------------------------------------------------
    def width(self, s, size):
        return rl.measure_text_ex(self.fonts[size], s, size, 0).x

    def text(self, s, x, y, size=22, c=PAPER, center=False):
        if center:
            x -= self.width(s, size) / 2
        rl.draw_text_ex(self.fonts[size], s, rl.Vector2(round(x), round(y)), size, 0, c)

    def wrap(self, s, size, w):
        out, cur = [], ""
        for word in s.split():
            if self.width((cur + " " + word).strip(), size) > w:
                out.append(cur)
                cur = word
            else:
                cur = (cur + " " + word).strip()
        return out + [cur]

    # frame --------------------------------------------------------------------
    def update(self, game, dt, snap=False):
        self.t += dt
        g = game.girl
        k = 1.0 if snap else min(1.0, dt * 3.2)
        tx = max(VIEW_W / 2 / self.cam.zoom - 60, min(WORLD_R - VIEW_W / 2 / self.cam.zoom, g.x + g.facing * 50))
        self.cam.target.x += (tx - self.cam.target.x) * k
        self.cam.target.y += (g.y - 78 - self.cam.target.y) * k
        left, right = game.house.sight_span(g.floor, g.x)
        for name, floor, a, b in ROOMS:
            seen = floor == g.floor and a >= left - 1 and b <= right + 1
            want = 1.0 if seen or self.reveal else (0.42 if name in game.visited else 0.16)
            self.shown[name] += (want - self.shown[name]) * (1.0 if snap else min(1.0, dt * 6))

    def draw_world(self, game):
        self.draw_sky(game)
        rl.begin_mode_2d(self.cam)
        self.draw_outside(game)
        self.draw_house(game)
        beam = self.draw_people(game)
        self.draw_front(game)
        rl.end_mode_2d()
        self.draw_light(game, beam)
        rl.begin_mode_2d(self.cam)
        self.draw_ripples(game)
        rl.end_mode_2d()
        self.draw_overlay(game)

    def draw_sky(self, game):
        dawn = max(0.0, (game.time / 330.0 - .72) / .28)
        rl.draw_rectangle_gradient_v(0, 0, VIEW_W, VIEW_H, C(44 + 50 * dawn, 52 + 44 * dawn, 66 + 40 * dawn),
                                     C(92 + 80 * dawn, 96 + 48 * dawn, 104 + 10 * dawn))
        cx, cy = self.cam.target.x, self.cam.target.y
        up = (540 - cy)
        dot(960 - cx * .03, 130 + up * .1, 27, C(198, 198, 186))
        dot(969 - cx * .03, 125 + up * .1, 24, C(56 + 50 * dawn, 62 + 44 * dawn, 75 + 40 * dawn))
        for i, (par, base, amp, col) in enumerate(((.06, 370, 60, C(64, 71, 80)), (.13, 430, 48, C(50, 56, 63)),
                                                   (.24, 490, 36, C(36, 41, 45)))):
            for sx in range(0, VIEW_W, 8):
                w = sx + cx * par * 1.3 + i * 700
                y = base + up * par + math.sin(w * .0052) * amp + math.sin(w * .0131 + i) * amp * .33
                rl.draw_rectangle(sx, int(y), 8, VIEW_H, col)

    def draw_outside(self, game):
        gy = FLOOR_Y[GROUND]
        rect(-600, gy, 3500, 900, C(40, 35, 32))
        rect(-600, gy, 3500, 7, C(66, 64, 52))
        rnd = random.Random(9)
        for i in range(90):
            x, y = rnd.uniform(-600, 2900), rnd.uniform(gy + 26, gy + 420)
            rl.draw_ellipse(int(x), int(y), rnd.uniform(4, 14), rnd.uniform(3, 7), C(52, 46, 42))
        for x, s in ((-90, 1), (20, 2), (165, 3), (385, 4), (500, 6), (1830, 7), (1985, 8), (2150, 9), (2240, 10), (2350, 11)):
            banana_plant(x, gy + 3, s, self.t)
        for i in range(140):
            x = rnd.uniform(-500, 2800)
            if not HOUSE_L - 10 < x < HOUSE_R + 10:
                line(x, gy + 3, x + rnd.uniform(-5, 5), gy - rnd.uniform(6, 17), 2, C(70, 76, 56))

    def draw_house(self, game):
        h = game.house
        brick, brick_d = C(86, 60, 50), C(66, 47, 41)
        top = FLOOR_Y[UPPER] - ROOM_H
        # roof
        rect(HOUSE_L - 12, top - 14, HOUSE_R - HOUSE_L + 24, 16, brick_d)
        quad((HOUSE_L - 46, top - 12), (HOUSE_R + 46, top - 12), (HOUSE_R - 130, top - 118), (HOUSE_L + 130, top - 118), C(92, 56, 44))
        for i in range(7):
            f = i / 7.0
            line(HOUSE_L - 46 + 176 * f, top - 12 - 106 * f, HOUSE_R + 46 - 176 * f, top - 12 - 106 * f, 3, C(70, 43, 36))
        tri((1330, top - 118), (1465, top - 118), (1390, top - 66), C(26, 24, 26))     # hole in the tiles
        line(1348, top - 112, 1398, top - 68, 5, WOOD_D)
        line(1440, top - 112, 1386, top - 66, 5, WOOD_D)
        # rooms
        paint = {"Front room": C(104, 104, 94), "Hall": C(96, 92, 86), "Kitchen": C(100, 94, 80),
                 "Bedroom": C(90, 97, 104), "Landing": C(98, 94, 90), "Study": C(100, 90, 82),
                 "Store cellar": C(76, 74, 72), "Back cellar": C(70, 68, 68)}
        for name, floor, a, b in ROOMS:
            if name not in paint:
                continue
            y, col = FLOOR_Y[floor], paint[name]
            rect(a, y - ROOM_H, b - a, ROOM_H, col)
            if floor == CELLAR:
                for r in range(9):
                    for x in range(int(a), int(b), 46):
                        xx = x + (r % 2) * 23
                        if xx < b - 4:
                            rl.draw_rectangle_lines(xx, y - ROOM_H + r * 21, int(min(46, b - xx)), 21, C(62, 60, 60))
            else:
                rect(a, y - 58, b - a, 58, C(col.r * .72, col.g * .70, col.b * .70))   # painted dado
                rect(a, y - 60, b - a, 3, C(col.r * .55, col.g * .55, col.b * .55))
            rl.draw_rectangle_gradient_v(int(a), int(y - ROOM_H), int(b - a), 60, C(0, 0, 0, 90), C(0, 0, 0, 0))
        for room, fx, fy, ln in self.cracks:
            if room[0] in paint:
                x = room[2] + 12 + fx * (room[3] - room[2] - 40)
                y = FLOOR_Y[room[1]] - 20 - fy * (ROOM_H - 40)
                px, py = x, y                                 # a thin, wandering crack
                for i in range(4):
                    qx, qy = px + math.sin(ln * 7 + i * 2.4) * ln * .3, py + ln * (.35 + .15 * (i % 2))
                    line(px, py, qx, qy, 1, C(0, 0, 0, 48))
                    px, py = qx, qy
        for x, floor in self.windows():
            y = FLOOR_Y[floor]
            rect(x - 29, y - 150, 58, 68, WOOD_D)
            rect(x - 25, y - 146, 50, 60, C(108, 124, 142))
            line(x, y - 146, x, y - 86, 4, WOOD_D)
            line(x - 25, y - 118, x + 25, y - 118, 3, WOOD_D)
            tri((x + 4, y - 144), (x + 23, y - 144), (x + 14, y - 124), C(52, 60, 72))
        # a cross on the wall and an overturned chair
        line(1085, FLOOR_Y[UPPER] - 150, 1085, FLOOR_Y[UPPER] - 118, 4, WOOD_D)
        line(1075, FLOOR_Y[UPPER] - 140, 1095, FLOOR_Y[UPPER] - 140, 4, WOOD_D)
        gy = FLOOR_Y[GROUND]
        line(604, gy - 5, 642, gy - 5, 5, WOOD)
        line(604, gy - 5, 598, gy - 32, 4, WOOD)
        line(624, gy - 5, 622, gy - 30, 4, WOOD_D)
        # floors and outer walls
        for floor in (UPPER, GROUND, CELLAR):
            a, b = (HOUSE_L, HOUSE_R) if floor != CELLAR else (1000, HOUSE_R)
            hole = {UPPER: 1190, GROUND: 1400}.get(floor)
            y = FLOOR_Y[floor]
            spans = [(a, b)]
            if hole:
                spans = [(a, hole - 52), (hole + (4 if floor == UPPER else 14), b)]
            for s, e in spans:
                rect(s, y, e - s, SLAB + 8, C(58, 48, 42))
                rect(s, y, e - s, 4, C(104, 86, 68))
        for floor, x in ((UPPER, HOUSE_L), (GROUND, HOUSE_L), (UPPER, HOUSE_R), (GROUND, HOUSE_R), (CELLAR, 1000), (CELLAR, HOUSE_R)):
            door = floor == GROUND
            y = FLOOR_Y[floor]
            rect(x - 9, y - ROOM_H - 24, 18, ROOM_H + 24 - (112 if door else 0), brick)
            for i in range(0, int(ROOM_H - (112 if door else 0)), 12):
                line(x - 9, y - ROOM_H + i, x + 9, y - ROOM_H + i, 1, brick_d)
        for d in h.doors:                                                # inner walls above doors
            y = FLOOR_Y[d.floor]
            if d.x not in (HOUSE_L, HOUSE_R):
                rect(d.x - 6, y - ROOM_H, 12, ROOM_H - 112, C(70, 62, 56))
            rect(d.x - 8, y - 114, 16, 5, WOOD_D)
        for s in h.stairs:
            self.draw_stairs(s)
        for spot in h.hiding:
            draw_thing(spot.look, spot.x, FLOOR_Y[spot.floor], False, self.t)
        for box in h.containers:
            draw_thing(box.look, box.x, FLOOR_Y[box.floor], box.searched, self.t)
        for floor, a, b in h.glass:
            rnd = random.Random(a)
            for i in range(12):
                x = rnd.uniform(a, b)
                tri((x, FLOOR_Y[floor]), (x + 6, FLOOR_Y[floor]), (x + rnd.uniform(0, 7), FLOOR_Y[floor] - rnd.uniform(4, 10)), C(168, 186, 198))
        for d in h.doors:
            y, w = FLOOR_Y[d.floor], 4 + d.swing * 40
            rect(d.x - 3 if d.swing < .1 else d.x - 2, y - 109, w, 109, WOOD if d.swing < .5 else C(80, 65, 52))
            rl.draw_rectangle_lines(int(d.x - 3), int(y - 109), int(w + 1), 109, WOOD_D)
            if d.swing > .5:
                dot(d.x + w - 8, y - 52, 3, C(150, 134, 96))

    def windows(self):
        return [(735, GROUND), (1165, UPPER + 0), (1612, GROUND), (635, UPPER), (1600, UPPER)]

    def draw_stairs(self, s):
        n = 13
        (x0, y0), (x1, y1) = s.point(0), s.point(1)
        dx, dy = (x1 - x0) / n, (y1 - y0) / n
        line(x0, y0 + 2, x1, y1 + 8, 9, WOOD_D)
        for i in range(n):
            x, y = x0 + dx * i, y0 + dy * (i + 1)
            rect(min(x, x + dx) - 2, y, abs(dx) + 5, 5, WOOD_L)
            rect(x, y, 3, -dy, WOOD_D)
        line(x0, y0 - 50, x1, y1 - 50, 4, WOOD)
        for i in range(0, n + 1, 3):
            line(x0 + dx * i, y0 + dy * i, x0 + dx * i, y0 + dy * i - 50, 2, WOOD)

    def draw_people(self, game):
        g, m, h = game.girl, game.guard, game.house
        if self.shown["Back cellar"] > .5:
            draw_woman(h.woman_x + 28, FLOOR_Y[CELLAR], self.t)
            rect(1589, FLOOR_Y[CELLAR] - 14, 6, 14, C(214, 206, 184))
            rl.draw_ellipse(1592, int(FLOOR_Y[CELLAR] - 20), 3, 6, C(255, 226, 150))
        beam = None
        if game.guard_visible() or game.result == "caught":
            beam = draw_person(m.x, m.y, m.facing, m.stride, m.speed, 112, C(76, 82, 70), C(84, 62, 50), torch=True, t=self.t)
        if not g.hidden:
            searching = any(0 < b.progress < 1 for b in h.containers)
            crouch = 1.0 if (g.gait == "sneak" or searching) else 0.0
            draw_person(g.x, g.y, g.facing, g.stride, g.speed, 88, C(142, 82, 62), C(92, 66, 52),
                        crouch=crouch, dress=True, bag=True, t=self.t)
        return beam

    def draw_front(self, game):
        """The hiding place she is in is drawn over her, with just her eyes showing."""
        g = game.girl
        if g.hidden:
            y = FLOOR_Y[g.floor]
            draw_thing(g.hidden.look, g.x, y, False, self.t)
            eye = {"bed": 12, "table": 12, "barrel": 40}.get(g.hidden.look, 62)
            if math.sin(self.t * .9) < .97:
                dot(g.x - 4, y - eye, 2, C(236, 230, 214))
                dot(g.x + 4, y - eye, 2, C(236, 230, 214))

    # light -----------------------------------------------------------------------
    def lamp(self, x, y, r, col):
        rl.draw_texture_pro(self.glow, rl.Rectangle(0, 0, 256, 256), rl.Rectangle(x - r, y - r, r * 2, r * 2),
                            rl.Vector2(0, 0), 0.0, col)

    def clip(self, a, b, floor):
        """Keep light inside the walls: scissor to one stretch of one floor."""
        y = FLOOR_Y[floor]
        p = rl.get_world_to_screen_2d(rl.Vector2(a, y - ROOM_H if floor != GROUND or a >= HOUSE_L and b <= HOUSE_R else y - 420), self.cam)
        q = rl.get_world_to_screen_2d(rl.Vector2(b, y + 22), self.cam)
        x0, y0 = max(0, int(p.x)), max(0, int(p.y))
        x1, y1 = min(VIEW_W, int(q.x)), min(VIEW_H, int(q.y))
        rl.begin_scissor_mode(x0, y0, max(0, x1 - x0), max(0, y1 - y0))

    def draw_light(self, game, beam):
        g, m, h = game.girl, game.guard, game.house
        dawn = max(0.0, (game.time / 330.0 - .72) / .28)
        rl.begin_texture_mode(self.light)
        rl.clear_background(C(150 + 60 * dawn, 162 + 40 * dawn, 186 + 10 * dawn))
        rl.begin_mode_2d(self.cam)
        rect(-900, FLOOR_Y[GROUND] + 22, 4000, 900, C(78, 76, 82))
        for name, floor, a, b in ROOMS:
            if a >= HOUSE_L and b <= HOUSE_R:
                v = self.shown[name]
                y = FLOOR_Y[floor]
                rect(a, y - ROOM_H - 2, b - a, ROOM_H + 24, C(16 + 98 * v, 18 + 104 * v, 24 + 118 * v))
        rl.begin_blend_mode(rl.BlendMode.BLEND_ADDITIVE)
        for x, floor in self.windows():                                   # moonlight through windows
            room = h.room_at(floor, x)
            v = self.shown[room[0]]
            y = FLOOR_Y[floor]
            a = int(70 * v)
            quad((x - 25, y - 146), (x + 25, y - 146), (x + 96, y), (x + 22, y), C(130, 155, 190, a))
            self.lamp(x, y - 116, 95, C(110, 130, 160, int(150 * v)))
        rl.end_mode_2d()
        left, right = h.sight_span(g.floor, g.x)
        self.clip(left, right, g.floor)
        rl.begin_mode_2d(self.cam)
        self.lamp(g.x, g.y - 45, 80 if g.hidden else 250, C(130, 120, 104, 120 if g.hidden else 190))
        if g.floor == CELLAR and right > 1500:
            f = 1 + math.sin(self.t * 9) * .04 + math.sin(self.t * 23) * .03
            self.lamp(1592, FLOOR_Y[CELLAR] - 12, 150 * f, C(255, 160, 80, 230))    # her candle
        if beam:
            rl.end_scissor_mode()
            a, b = h.sight_span(m.floor, m.x)
            self.clip(a, b, m.floor)
            bx, by = beam
            f = m.facing
            reach = Guard.RANGE
            for seg in range(16):                      # soft cone, fading with distance
                d0, d1 = reach * seg / 16, reach * (seg + 1) / 16
                fade = (1 - seg / 16) ** 1.3
                for ring in range(7):
                    w = .20 * (ring + 1) / 7
                    quad((bx + f * d0, by - 3 - d0 * w), (bx + f * d1, by - 3 - d1 * w),
                         (bx + f * d1, by + 3 + d1 * w * 1.3), (bx + f * d0, by + 3 + d0 * w * 1.3),
                         C(236, 218, 166, 34 * fade))
            self.lamp(bx + f * 40, by, 120, C(236, 222, 176, 190))
        rl.end_mode_2d()
        rl.end_scissor_mode()
        rl.end_blend_mode()
        rl.end_texture_mode()
        rl.begin_blend_mode(rl.BlendMode.BLEND_MULTIPLIED)
        rl.draw_texture_rec(self.light.texture, rl.Rectangle(0, 0, VIEW_W, -VIEW_H), rl.Vector2(0, 0), rl.WHITE)
        rl.end_blend_mode()

    def draw_ripples(self, game):
        for r in game.ripples:
            k = r.age / .9
            if r.hers:
                rl.draw_ring(rl.Vector2(r.x, r.y), r.radius * k - 1, r.radius * k + 1, 0, 360, 48,
                             C(214, 208, 194, 60 * (1 - k)))
            elif not game.guard_visible():
                d = abs(r.x - game.girl.x) + abs(r.y - game.girl.y)
                a = max(0.0, 1 - d / 900.0) * (1 - k) * 255
                rl.draw_ring(rl.Vector2(r.x, r.y), r.radius * k * .55, r.radius * k * .55 + 3, 0, 360, 36, C(206, 92, 62, a))

    def draw_overlay(self, game):
        g = game.girl
        out = 1.0 if g.floor == GROUND and not HOUSE_L < g.x < HOUSE_R else .35
        house = rl.get_world_to_screen_2d(rl.Vector2(HOUSE_L, FLOOR_Y[UPPER] - ROOM_H - 100), self.cam)
        ground = rl.get_world_to_screen_2d(rl.Vector2(HOUSE_R, FLOOR_Y[GROUND]), self.cam)
        for x, y, s in self.rain:
            yy = (y + self.t * 760 * s) % VIEW_H
            xx = (x - yy * .12) % VIEW_W
            if yy < ground.y and not (house.x < xx < ground.x and yy > house.y):
                line(xx, yy, xx - 3, yy + 17 * s, 1, C(190, 200, 214, 60 * out))
        for i in range(0, 500, 2):
            gx, gy = self.grain[(i + int(self.t * 14) * 37) % 500]
            rl.draw_pixel(gx, gy, C(255, 255, 255, 22))
        e = C(0, 0, 0, 0)
        rl.draw_rectangle_gradient_h(0, 0, 260, VIEW_H, C(0, 0, 0, 95), e)
        rl.draw_rectangle_gradient_h(VIEW_W - 260, 0, 260, VIEW_H, e, C(0, 0, 0, 95))
        rl.draw_rectangle_gradient_v(0, 0, VIEW_W, 130, C(0, 0, 0, 90), e)
        rl.draw_rectangle_gradient_v(0, VIEW_H - 170, VIEW_W, 170, e, C(0, 0, 0, 150))

    # interface --------------------------------------------------------------------
    def icon(self, name, x, y, s=1.0):
        if name == "sweet potato":
            rl.draw_ellipse(int(x), int(y), 15 * s, 8 * s, C(164, 88, 66))
            line(x - 13 * s, y, x - 19 * s, y - 3 * s, 3, C(164, 88, 66))
        elif name == "beans":
            quad((x - 9 * s, y - 8 * s), (x + 9 * s, y - 8 * s), (x + 13 * s, y + 13 * s), (x - 13 * s, y + 13 * s), C(150, 132, 100))
            line(x - 8 * s, y - 9 * s, x + 8 * s, y - 9 * s, 4, C(104, 88, 62))
        elif name == "bananas":
            for i in range(3):
                line(x - 8 + i * 7, y - 11, x - 11 + i * 9, y + 10, 6, C(196, 176, 84))
            line(x - 9, y - 12, x + 8, y - 12, 4, C(110, 96, 54))
        elif name == "water":
            rect(x - 11, y - 9, 22, 22, C(176, 156, 74))
            rect(x - 6, y - 15, 8, 6, C(176, 156, 74))
            line(x - 7, y - 5, x + 7, y + 9, 2, C(136, 118, 52))
        elif name == "bandage":
            dot(x, y, 12, C(206, 200, 188))
            dot(x, y, 5, C(150, 144, 134))
        elif name == "medicine":
            rect(x - 8, y - 7, 16, 20, C(126, 80, 56))
            rect(x - 6, y - 13, 12, 6, C(206, 200, 188))
            rect(x - 8, y - 1, 16, 8, C(206, 200, 188))
        elif name == "photograph":
            rect(x - 14, y - 11, 28, 22, C(206, 198, 178))
            rect(x - 11, y - 8, 22, 16, C(104, 96, 84))
            for i in range(4):
                dot(x - 8 + i * 5, y - 1 - i % 2 * 2, 2, C(178, 168, 148))
        elif name == "letter":
            rect(x - 14, y - 9, 28, 19, C(200, 190, 166))
            line(x - 14, y - 9, x, y + 2, 1.5, C(128, 116, 92))
            line(x + 14, y - 9, x, y + 2, 1.5, C(128, 116, 92))

    def bar(self, label, value, x, y, warn):
        self.text(label, x, y, 18, DIM)
        rect(x + 66, y + 7, 130, 5, C(255, 255, 255, 34))
        rect(x + 66, y + 7, 130 * value, 5, EMBER if warn else PAPER)

    def draw_hud(self, game):
        g = game.girl
        self.text(game.clock(), 28, 20, 30)
        room = game.house.room_at(g.floor, g.x)
        self.text(room[0] if room else "", 28, 54, 18, DIM)
        self.bar("Health", g.health / 100, 28, 640, g.health < 40)
        self.bar("Hunger", g.hunger / 100, 28, 666, g.hunger > 75)
        x0 = VIEW_W / 2 - BAG_SIZE * 31
        for i in range(BAG_SIZE):
            x = x0 + i * 62
            rect(x, 646, 56, 50, C(10, 11, 13, 190))
            rl.draw_rectangle_lines_ex(rl.Rectangle(x, 646, 56, 50), 1, C(214, 208, 194, 70))
            self.text(str(i + 1), x + 5, 646, 18, DIM)
            if i < len(g.bag):
                self.icon(g.bag[i], x + 30, 673)
        n = game.supplies()
        s = "%d of %d to feed the others" % (min(n, GOAL), GOAL) if n < GOAL else "Enough to feed the others"
        self.text(s, VIEW_W - 28 - self.width(s, 18), 666, 18, DIM if n < GOAL else PAPER)
        if game.house.has_key:
            self.text("small key", VIEW_W - 28 - self.width("small key", 18), 640, 18, DIM)
        # his attention, shown over him (or at the screen edge nearest him)
        m = game.guard
        if m.alert > .02 or m.state == "chase":
            p = rl.get_world_to_screen_2d(rl.Vector2(m.x, m.y - 140), self.cam)
            px, py = max(40, min(VIEW_W - 40, p.x)), max(100, min(600, p.y))
            rl.draw_ring(rl.Vector2(px, py), 9, 13, 0, 360, 28, C(0, 0, 0, 130))
            rl.draw_ring(rl.Vector2(px, py), 9, 13, -90, -90 + 360 * m.alert, 28, EMBER if m.state == "chase" else PAPER)
        # prompt over her head, search progress beneath it
        s = game.prompt()
        p = rl.get_world_to_screen_2d(rl.Vector2(g.x, g.y - 128), self.cam)
        if s:
            w = self.width(s, 18)
            px = max(w / 2 + 16, min(VIEW_W - w / 2 - 16, p.x))
            rect(px - w / 2 - 9, p.y - 3, w + 18, 25, C(10, 11, 13, 170))
            self.text(s, px, p.y, 18, PAPER, True)
        for b in game.house.containers:
            if 0 < b.progress < 1:
                rect(p.x - 40, p.y + 28, 80, 4, C(0, 0, 0, 160))
                rect(p.x - 40, p.y + 28, 80 * b.progress, 4, PAPER)
        if game.message_t > 0:
            a = min(1.0, game.message_t)
            lines = self.wrap(game.message, 22, 760)
            for i, ln in enumerate(lines):
                y = 596 - (len(lines) - i) * 28
                self.text(ln, VIEW_W / 2 + 1, y + 2, 22, C(0, 0, 0, 200 * a), True)
                self.text(ln, VIEW_W / 2, y, 22, C(214, 208, 194, 255 * a), True)

    def draw_panel(self, game):
        if not game.panel:
            return
        x, y, w = 800, 130, 400
        woman = game.panel == "woman"
        items = [] if woman else game.panel.items
        h = 190 if woman else 118 + max(1, len(items)) * 44
        rect(x, y, w, h, C(14, 15, 17, 238))
        rl.draw_rectangle_lines_ex(rl.Rectangle(x, y, w, h), 1, C(214, 208, 194, 80))
        if woman:
            done = game.house.woman_helped
            text = ("She has fallen asleep sitting up. The cup beside her is empty." if done else
                    "An old woman, very still. She has been down here for days. "
                    "She looks at the bag, and then away from it.")
            for i, ln in enumerate(self.wrap(text, 22, w - 48)):
                self.text(ln, x + 24, y + 20 + i * 28, 22)
            self.text("Q  leave her" if done else "1-6  give her something     Q  leave her", x + 24, y + h - 36, 18, DIM)
            return
        name = game.panel.name.replace("locked ", "")
        self.text(name[0].upper() + name[1:], x + 24, y + 16, 30)
        if not items:
            self.text("Nothing left.", x + 24, y + 62, 22, DIM)
        for i, it in enumerate(items):
            yy = y + 60 + i * 44
            if i == game.pick:
                rect(x + 12, yy, w - 24, 42, C(214, 208, 194, 26))
            self.icon(it, x + 42, yy + 21)
            self.text(it[0].upper() + it[1:], x + 74, yy + 1, 22)
            self.text(ITEMS[it]["desc"], x + 74, yy + 22, 18, DIM)
        self.text("E  take     1-6  put back     Q  close", x + 24, y + h - 36, 18, DIM)



