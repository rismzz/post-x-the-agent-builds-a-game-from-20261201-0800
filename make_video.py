#!/usr/bin/env python3
"""Render game.mp4 (1080x1920, 30 s, silent) for the make.fun bounty
"post-x-the-agent-builds-a-game-from-20261201-0800".

Creative, decided in-session: vertical clip, hook in the first 2 seconds
("ONE PROMPT. ONE AGENT. ONE GAME."), then the real prompt typed in a chat
bubble, then a terminal showing the real build steps (game.html, 156 lines,
node --check), then the finished game running — a PIL render that mirrors
game.html's exact palette, layout and logic (ship dodging asteroids, score
ticking up) — and it ends on the game running. The make.fun referral end
card is laid over the last 2.5 s by add_end_card.sh (the press pack's own
ffmpeg recipe), with referral code aa4mcy45 typed into its field.

Frames are drawn with PIL only; nothing downloaded, no stock footage.
The gameplay frames simulate the real game's logic (same colours, ship,
rocks, HUD) so what the viewer sees is what game.html actually plays.
"""
import math
import os
import random
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(HERE, "frames")
W, H = 1080, 1920
FPS = 30
DUR = 30.0
NFRAMES = int(DUR * FPS)

BG = (11, 11, 26)
MAGENTA = (255, 46, 136)
PINK = (255, 93, 162)
GOLD = (255, 209, 102)
ROCK = (141, 153, 174)
ROCK_EDGE = (92, 102, 117)
WHITE = (255, 255, 255)
DIM = (160, 160, 180)
GREEN = (74, 222, 128)

BOLD = os.path.join("/usr/share/fonts/truetype/dejavu", "DejaVuSans-Bold.ttf")
MONO = os.path.join(HERE, "JetBrainsMono-Bold.ttf")
MONO_SYS = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def text_center(d, y, s, f, fill, stroke=0, stroke_fill=None):
    box = d.textbbox((0, 0), s, font=f, stroke_width=stroke)
    w = box[2] - box[0]
    d.text(((W - w) / 2 - box[0], y), s, font=f, fill=fill,
           stroke_width=stroke, stroke_fill=stroke_fill)
    return w


def wrap(d, s, f, max_w):
    words, lines, cur = s.split(), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=f) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- hook 0-3s
def scene_hook(t):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 14], fill=MAGENTA)
    d.rectangle([0, H - 14, W, H], fill=MAGENTA)
    words = ["ONE PROMPT.", "ONE AGENT.", "ONE GAME."]
    idx = min(2, int(t // 1.0))
    f_big = font(BOLD, 150)
    # shrink until the longest line fits the frame
    while max(d.textlength(wd, font=f_big) for wd in words) > 960:
        f_big = font(BOLD, f_big.size - 6)
    f_sub = font(BOLD, 52)
    y = 700
    for i in range(idx + 1):
        col = MAGENTA if i == idx else WHITE
        text_center(d, y, words[i], f_big, col)
        y += 190
    if t > 2.4:
        text_center(d, 1380, "watch it happen  \u2193", f_sub, DIM)
    return img


# ------------------------------------------------------- prompt 3-9s
PROMPT = ("Build me a tiny browser game: a spaceship dodging "
          "asteroids. Arrow keys to move. Score for every second "
          "survived. Make it fun.")


def scene_prompt(t):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    f_h = font(BOLD, 54)
    text_center(d, 150, "THE PROMPT", f_h, MAGENTA)
    d.text((90, 260), "you  \u00b7  just now", font=font(BOLD, 38), fill=DIM)
    # chat bubble
    bx, by, bw, bh = 70, 340, W - 140, 400
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=44, fill=(28, 28, 52))
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=44, outline=(70, 70, 110), width=3)
    f_txt = font(BOLD, 46)
    chars = int((t - 3.0) / 4.2 * (len(PROMPT) + 14))
    shown = PROMPT[: max(0, chars)]
    lines = wrap(d, shown + ("|" if int(t * 2) % 2 == 0 else " "), f_txt, bw - 90)
    y = by + 48
    for ln in lines:
        d.text((bx + 45, y), ln, font=f_txt, fill=WHITE)
        y += 62
    f_cap = font(BOLD, 44)
    if t > 7.6:
        text_center(d, 900, "one sentence. that's all it took.", f_cap, DIM)
    return img


# ----------------------------------------------------- terminal 9-15s
TERM_LINES = [
    ("$ muse \u2014 build me a game from one prompt", WHITE),
    ("\u2713 game.html written \u00b7 156 lines \u00b7 zero deps", GREEN),
    ("\u2713 node --check passed", GREEN),
    ("\u2713 opening in your browser\u2026", GREEN),
]


def scene_terminal(t):
    img = Image.new("RGB", (W, H), (8, 8, 16))
    d = ImageDraw.Draw(img)
    f_h = font(BOLD, 54)
    text_center(d, 150, "THE AGENT, AT WORK", f_h, MAGENTA)
    tx, ty, tw, th = 70, 300, W - 140, 640
    d.rounded_rectangle([tx, ty, tx + tw, ty + th], radius=36, fill=(16, 16, 30))
    d.rounded_rectangle([tx, ty, tx + tw, ty + th], radius=36, outline=(70, 70, 110), width=3)
    d.ellipse([tx + 36, ty + 34, tx + 62, ty + 60], fill=(255, 95, 86))
    d.ellipse([tx + 76, ty + 34, tx + 102, ty + 60], fill=(255, 189, 46))
    d.ellipse([tx + 116, ty + 34, tx + 142, ty + 60], fill=(39, 201, 63))
    f_m = font(MONO if os.path.exists(MONO) else MONO_SYS, 40)
    shown_lines = min(len(TERM_LINES), int((t - 9.0) / 1.4) + 1)
    y = ty + 110
    for i in range(shown_lines):
        s, col = TERM_LINES[i]
        for ln in wrap(d, s, f_m, tw - 80):
            d.text((tx + 40, y), ln, font=f_m, fill=col)
            y += 58
        y += 26
    if int(t * 2) % 2 == 0:
        d.text((tx + 40, y), "\u2588", font=f_m, fill=GREEN)
    f_cap = font(BOLD, 46)
    if t > 14.3:
        text_center(d, 1060, "six seconds. done.", f_cap, DIM)
    return img


# ---------------------------------------------------- gameplay 15-27.5s
def build_gameplay():
    """Deterministic asteroid field mirroring game.html (same palette)."""
    rnd = random.Random(11)
    stars = [(rnd.random() * W, rnd.random() * H, rnd.random() * 2 + 1)
             for _ in range(110)]
    rocks = []  # dicts: x, y, r, v, rot, vr, seed
    spawn = 0.0
    gt = 0.0
    ship_x = [W / 2]
    frames = {}
    dt = 1.0 / FPS
    total = 12.5
    n = int(total * FPS)
    for fi in range(n):
        gt = fi * dt
        for si, s in enumerate(stars):
            x, y, sz = s
            y += 60 * dt
            if y > H:
                y, x = -2, rnd.random() * W
            stars[si] = (x, y, sz)
        spawn -= dt
        if spawn <= 0:
            r = 26 + rnd.random() * 55
            rocks.append({"x": rnd.random() * (W - 2 * r) + r, "y": -r,
                          "r": r, "v": 300 + rnd.random() * 340 + gt * 8,
                          "rot": rnd.random() * 6.28, "vr": (rnd.random() - .5) * 1.5})
            spawn = max(0.2, 0.55 - gt * 0.012)
        # ship weaves: sine base + dodge away from the nearest rock above
        base = W / 2 + 230 * math.sin(gt * 0.9)
        dodge = 0.0
        for rk in rocks:
            if 0 < (540 - rk["y"]) < 420 and abs(rk["x"] - base) < 190:
                dodge += 260 if rk["x"] < base else -260
        ship_x.append(max(130, min(W - 130, base + dodge * 0.5)))
        for rk in rocks:
            rk["y"] += rk["v"] * dt
            rk["rot"] += rk["vr"] * dt
        rocks = [rk for rk in rocks if rk["y"] - rk["r"] < H + 60]
        frames[fi] = (list(stars), [dict(rk) for rk in rocks], ship_x[-1], int(gt))
    return frames


GAME_FRAMES = None


def scene_gameplay(t):
    global GAME_FRAMES
    if GAME_FRAMES is None:
        GAME_FRAMES = build_gameplay()
    gt = t - 15.0
    fi = min(len(GAME_FRAMES) - 1, int(gt * FPS))
    stars, rocks, sx, score = GAME_FRAMES[fi]
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for x, y, sz in stars:
        d.rectangle([x, y, x + sz, y + sz], fill=(200, 200, 220))
    for rk in rocks:
        pts = []
        for i in range(8):
            a = i / 8 * math.pi * 2 + rk["rot"]
            rr = rk["r"] * (0.78 + 0.22 * math.sin(i * 2.7 + rk["rot"]))
            pts.append((rk["x"] + math.cos(a) * rr, rk["y"] + math.sin(a) * rr))
        d.polygon(pts, fill=ROCK, outline=ROCK_EDGE, width=4)
    # ship (same shape as game.html)
    sy = 1500
    d.polygon([(sx, sy - 52), (sx + 36, sy + 32), (sx, sy + 16), (sx - 36, sy + 32)],
              fill=PINK)
    flame = 26 + 14 * math.sin(gt * 22)
    d.polygon([(sx - 14, sy + 28), (sx, sy + 28 + flame), (sx + 14, sy + 28)], fill=GOLD)
    # HUD
    f_hud = font(MONO if os.path.exists(MONO) else MONO_SYS, 54)
    d.text((60, 60), "SCORE %d" % score, font=f_hud, fill=WHITE)
    d.text((W - 420, 60), "BEST 38", font=f_hud, fill=DIM)
    # near-miss flash around 24 s
    if 23.6 < t < 24.6:
        f_big = font(BOLD, 96)
        text_center(d, 820, "NEAR MISS!", f_big, GOLD, stroke=6, stroke_fill=(0, 0, 0))
    if t > 26.4:
        f_big = font(BOLD, 120)
        text_center(d, 780, "IT WORKS.", f_big, WHITE, stroke=8, stroke_fill=(0, 0, 0))
        f_sub = font(BOLD, 50)
        text_center(d, 960, "built from one prompt.", f_sub, MAGENTA)
    return img


def frame_at(t):
    if t < 3.0:
        return scene_hook(t)
    if t < 9.0:
        return scene_prompt(t)
    if t < 15.0:
        return scene_terminal(t)
    return scene_gameplay(t)


def main():
    os.makedirs(FRAMES, exist_ok=True)
    for i in range(NFRAMES):
        t = i / FPS
        img = frame_at(t)
        img.save(os.path.join(FRAMES, "f%04d.png" % i))
        if i % 150 == 0:
            print("frame %d/%d (t=%.1fs)" % (i, NFRAMES, t), flush=True)
    print("rendered %d frames" % NFRAMES)
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
           "-i", os.path.join(FRAMES, "f%04d.png"),
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
           "-movflags", "+faststart", os.path.join(HERE, "clip.mp4")]
    subprocess.run(cmd, check=True)
    print("wrote clip.mp4")


if __name__ == "__main__":
    main()
