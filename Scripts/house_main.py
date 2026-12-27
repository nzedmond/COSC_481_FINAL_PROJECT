"""Crossing Kabgayi: the abandoned house (cutaway survival area).

Run from the project folder:  .venv/bin/python Scripts/house_main.py
To test freely, add --god (see house_debug.py).
"""
import os
import sys
import pyray as rl
from house_world import VIEW_W, VIEW_H, GOAL
from house_actors import Controls
from house_game import HouseGame
from house_debug import GodMode
from house_draw import Renderer, ROOT, C, PAPER, DIM

K = rl.KeyboardKey
ENDINGS = {
    "caught": ("The light found her.", "Nobody at the church heard what happened."),
    "dawn": ("It got light.", "She could not cross the road again without being seen."),
    "collapsed": ("She could not go on.", "She sat down for a moment, and did not get up."),
}


def read_controls():
    down, hit = rl.is_key_down, rl.is_key_pressed
    c = Controls()
    c.move = int(down(K.KEY_D) or down(K.KEY_RIGHT)) - int(down(K.KEY_A) or down(K.KEY_LEFT))
    c.up = down(K.KEY_W) or down(K.KEY_UP)
    c.down = down(K.KEY_S) or down(K.KEY_DOWN)
    c.pick = int(hit(K.KEY_S) or hit(K.KEY_DOWN)) - int(hit(K.KEY_W) or hit(K.KEY_UP))
    c.run = down(K.KEY_LEFT_SHIFT) or down(K.KEY_RIGHT_SHIFT)
    c.sneak = down(K.KEY_C) or down(K.KEY_LEFT_CONTROL)
    c.act, c.act_held = hit(K.KEY_E), down(K.KEY_E)
    c.close = hit(K.KEY_Q) or hit(K.KEY_ESCAPE)
    for i in range(6):
        if hit(K.KEY_ONE + i):
            c.slot = i
    return c


def shade(alpha):
    rl.draw_rectangle(0, 0, VIEW_W, VIEW_H, C(0, 0, 0, alpha))


def draw_title(r):
    shade(165)
    r.text("The House by the Grove", VIEW_W / 2, 150, 56, PAPER, True)
    r.text("Near Kabgayi, 1994. The others have not eaten in two days.", VIEW_W / 2, 226, 22, PAPER, True)
    rows = [("A  D", "walk"), ("W  S", "take the stairs"), ("C", "hold to move without a sound"),
            ("Shift", "run, and be heard"), ("E", "search (hold), doors, hide"),
            ("1 - 6", "eat or use what is in the bag"), ("P", "pause")]
    for i, (key, what) in enumerate(rows):
        r.text(key, VIEW_W / 2 - 40 - r.width(key, 22), 296 + i * 31, 22, PAPER)
        r.text(what, VIEW_W / 2 - 10, 296 + i * 31, 22, DIM)
    r.text("Enter  begin", VIEW_W / 2, 548, 30, PAPER, True)
    r.text("This house and the people in it are imagined. The history around them is not.",
           VIEW_W / 2, 640, 18, DIM, True)


def draw_ending(r, game, age):
    shade(min(232, age * 170))
    if age < 1.2:
        return
    if game.result == "away":
        n = game.supplies()
        head = "She made it back."
        if n >= GOAL:
            body = "There was enough for everyone to eat."
        elif n:
            body = "It was not enough. They shared it anyway."
        else:
            body = "She came back with empty hands, but she came back."
    else:
        head, body = ENDINGS[game.result]
    r.text(head, VIEW_W / 2, 200, 56, PAPER, True)
    r.text(body, VIEW_W / 2, 280, 22, PAPER, True)
    if game.result == "away":
        bag = game.girl.bag
        for i, it in enumerate(bag):
            r.icon(it, VIEW_W / 2 + (i - (len(bag) - 1) / 2) * 60, 350, 1.2)
        extra = []
        if "medicine" in bag:
            extra.append("The medicine went to a boy with a fever.")
        if "photograph" in bag:
            extra.append("She kept the photograph dry the whole way.")
        extra.append("The old woman in the cellar had eaten that night." if game.house.woman_helped else
                     "She did not tell anyone about the old woman in the cellar." if "Back cellar" in game.visited else "")
        for i, s in enumerate(s for s in extra if s):
            r.text(s, VIEW_W / 2, 400 + i * 30, 22, DIM, True)
    r.text("Enter  try the night again", VIEW_W / 2, 580, 22, PAPER, True)


def main():
    rl.set_config_flags(rl.ConfigFlags.FLAG_MSAA_4X_HINT | rl.ConfigFlags.FLAG_VSYNC_HINT)
    rl.init_window(VIEW_W, VIEW_H, "Crossing Kabgayi - The House")
    rl.set_exit_key(0)                          # Esc closes panels, not the game
    rl.init_audio_device()
    rl.set_target_fps(60)
    music = rl.load_music_stream(os.path.join(ROOT, "audio", "soundtrack.mp3"))
    rl.set_music_volume(music, 0.25)
    rl.play_music_stream(music)

    r, game = Renderer(), HouseGame()
    god = GodMode() if "--god" in sys.argv else None
    if god:
        god.attach(game)
    mode, ended = "title", 0.0
    r.update(game, 0.016, snap=True)
    while not rl.window_should_close():
        dt = min(rl.get_frame_time(), 0.05)
        rl.update_music_stream(music)
        if mode == "title":
            if rl.is_key_pressed(K.KEY_ENTER):
                mode = "play"
        elif mode == "paused":
            if rl.is_key_pressed(K.KEY_P):
                mode = "play"
        else:
            if rl.is_key_pressed(K.KEY_P) and not game.result:
                mode = "paused"
            fresh = god.keys(r.cam) if god else False
            if god:
                god.update(dt, read_controls())
            else:
                game.update(dt, read_controls())
            if game.result:
                ended += dt
                if ended > 1.5 and rl.is_key_pressed(K.KEY_ENTER):
                    fresh = True
            if fresh:
                game, ended = HouseGame(), 0.0
                if god:
                    god.attach(game)
                r.update(game, 0.016, snap=True)
        r.reveal = bool(god and god.on and god.light)
        r.update(game, 0.0 if mode == "paused" else dt)

        rl.begin_drawing()
        rl.clear_background(rl.BLACK)
        r.draw_world(game)
        if mode == "title":
            draw_title(r)
        elif game.result:
            draw_ending(r, game, ended)
        else:
            r.draw_hud(game)
            r.draw_panel(game)
            if god:
                god.draw(r, PAPER, DIM)
        if mode == "paused":
            shade(150)
            r.text("Paused", VIEW_W / 2, 290, 56, PAPER, True)
            r.text("P  go on", VIEW_W / 2, 366, 22, DIM, True)
        rl.end_drawing()

    r.close()
    rl.unload_music_stream(music)
    rl.close_audio_device()
    rl.close_window()


if __name__ == "__main__":
    main()
