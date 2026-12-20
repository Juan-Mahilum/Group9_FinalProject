"""
HIRAP AH! GAME HUB
==================
Main menu that launches every game made by the team.

Setup:
    pip install pygame
    Put this main.py in the SAME folder as the game files
    (TANK_WARS.py, RUST_GAR....py, tower_defe....py, starwalker.py).

Controls:
    Mouse / Arrow keys / WASD  - pick a game
    Click / Enter / Space      - play
    Esc                        - quit (or skip intro)
"""

import ast
import importlib
import importlib.util
import math
import os
import random
import runpy
import subprocess
import sys
import traceback

# --------------------------------------------------------------------------
# REQUIREMENTS CHECK  (runs BEFORE pygame is imported)
# --------------------------------------------------------------------------
# Always needs pygame. It also reads every game file in this folder and adds
# any other third-party package they import (numpy, PIL, ...).
_HERE = os.path.dirname(os.path.abspath(__file__))
_PIP_NAMES = {          # import name -> pip name, when they differ
    "PIL": "pillow", "cv2": "opencv-python", "yaml": "pyyaml",
    "sklearn": "scikit-learn", "bs4": "beautifulsoup4", "serial": "pyserial",
    "dotenv": "python-dotenv", "OpenGL": "PyOpenGL",
}


def _third_party_imports():
    std = getattr(sys, "stdlib_module_names", None)
    if not std:                                   # very old Python: skip scanning
        return set()
    local = {os.path.splitext(f)[0] for f in os.listdir(_HERE) if f.endswith(".py")}
    local |= {d for d in os.listdir(_HERE) if os.path.isdir(os.path.join(_HERE, d))}
    found = set()
    for f in os.listdir(_HERE):
        if not f.endswith(".py") or f.lower() == "main.py":
            continue
        try:
            with open(os.path.join(_HERE, f), encoding="utf-8", errors="ignore") as fh:
                tree = ast.parse(fh.read())
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module.split(".")[0]]
            else:
                continue
            for n in names:
                if n not in std and n not in local:
                    found.add(n)
    return found


def check_requirements():
    names = ["pygame"] + sorted(_third_party_imports() - {"pygame"})
    reqs = []
    for n in names:
        try:
            ok = importlib.util.find_spec(n) is not None
        except Exception:
            ok = False
        reqs.append({"import": n, "pip": _PIP_NAMES.get(n, n), "ok": ok})
    return reqs


def _pip_install(pip_name):
    try:
        r = subprocess.run([sys.executable, "-m", "pip", "install", pip_name],
                           capture_output=True, text=True)
        ok = r.returncode == 0
    except Exception:
        ok = False
    importlib.invalidate_caches()
    return ok


def _installer_window(reqs):
    """Small checklist window with an install button (tkinter ships with Python)."""
    try:
        import tkinter as tk
    except ImportError:
        print("\nMissing packages:", ", ".join(r["pip"] for r in reqs if not r["ok"]))
        print("Install them with:  pip install " + " ".join(r["pip"] for r in reqs if not r["ok"]))
        return check_requirements()

    root = tk.Tk()
    root.title("Hirap Ah! - Requirements")
    root.configure(bg="#0e0e26")
    root.resizable(False, False)
    tk.Label(root, text="HIRAP AH!  -  REQUIREMENTS", bg="#0e0e26", fg="#ffaa3c",
             font=("Courier New", 14, "bold")).pack(padx=24, pady=(18, 4))
    tk.Label(root, text="These packages are needed to run the game hub:", bg="#0e0e26",
             fg="#c8c8ff", font=("Courier New", 10)).pack(padx=24, pady=(0, 10))
    box = tk.Frame(root, bg="#0e0e26")
    box.pack(padx=24, anchor="w")
    status = tk.Label(root, text="", bg="#0e0e26", fg="#ffeaaa", font=("Courier New", 10))
    status.pack(pady=(10, 0))
    state = {"reqs": reqs}

    def render():
        for w in box.winfo_children():
            w.destroy()
        for r in state["reqs"]:
            mark = "[X]" if r["ok"] else "[ ]"
            note = "installed" if r["ok"] else "MISSING"
            tk.Label(box, text=f"{mark}  {r['pip']:<18} {note}", bg="#0e0e26",
                     fg="#6ee68c" if r["ok"] else "#f05a5a",
                     font=("Courier New", 11, "bold")).pack(anchor="w")
        has_pygame = state["reqs"][0]["ok"]
        all_ok = all(r["ok"] for r in state["reqs"])
        install_btn.config(state="disabled" if all_ok else "normal")
        go_btn.config(state="normal" if has_pygame else "disabled",
                      text="Continue" if all_ok else "Continue anyway")

    def install():
        install_btn.config(state="disabled")
        go_btn.config(state="disabled")
        for r in state["reqs"]:
            if not r["ok"]:
                status.config(text=f"Installing {r['pip']} ...")
                root.update()
                _pip_install(r["pip"])
        state["reqs"] = check_requirements()
        left = [r["pip"] for r in state["reqs"] if not r["ok"]]
        status.config(text="All set!" if not left else
                      "Could not install: " + ", ".join(left) + "\n(check your internet)")
        render()

    row = tk.Frame(root, bg="#0e0e26")
    row.pack(pady=16)
    install_btn = tk.Button(row, text="Install missing packages", command=install,
                            font=("Courier New", 10, "bold"), bg="#ffaa3c", relief="flat", padx=10, pady=4)
    install_btn.pack(side="left", padx=6)
    go_btn = tk.Button(row, text="Continue", command=root.destroy,
                       font=("Courier New", 10, "bold"), bg="#6ee68c", relief="flat", padx=10, pady=4)
    go_btn.pack(side="left", padx=6)
    render()
    root.mainloop()
    return state["reqs"]


def ensure_requirements():
    reqs = check_requirements()
    if all(r["ok"] for r in reqs):
        return reqs
    reqs = _installer_window(reqs)
    if not reqs[0]["ok"]:                         # pygame is a must
        print("pygame is required. Run:  pip install pygame")
        sys.exit(1)
    return reqs


REQS = ensure_requirements()

import pygame  # noqa: E402  (imported only after the check above)

# --------------------------------------------------------------------------
# GAME LIST  (edit this part if needed)
# --------------------------------------------------------------------------
# keyword : a word found in the game's file name (case-insensitive). The real
#           file is auto-detected, and the button title comes from the file
#           name, so you don't have to type the full (long) file names.
# func    : OPTIONAL. If you know the function that starts a member's game
#           (e.g. "main"), put its name here and main.py will import the file
#           and call that function. If left as None, the file is run as if you
#           double-clicked it (works for both guarded and unguarded scripts).
GAMES = [
    {"keyword": "tank",       "func": None},
    {"keyword": "rust",       "func": None},
    {"keyword": "tower",      "func": None},
    {"keyword": "starwalker", "func": None},
]

# --------------------------------------------------------------------------
# SETTINGS
# --------------------------------------------------------------------------
W, H = 320, 180          # low-res canvas (this is what makes it pixelated)
SCALE = 3                # window = 960 x 540
FPS = 60
HORIZON = 92
SHORE = 133
HERE = os.path.dirname(os.path.abspath(__file__))

# Name shown on the MAIN MENU (the intro still says "HIRAP AH!" = the company).
# Letters, numbers, space and . - : ' ! are supported in this pixel font.
MENU_TITLE = "PIXEL PLAY"

# colours
WHITE = (240, 240, 255)
CREAM = (255, 235, 170)
ORANGE = (255, 170, 60)
DARK = (14, 14, 38)


# --------------------------------------------------------------------------
# 5x7 PIXEL FONT (just the letters of the studio title)
# --------------------------------------------------------------------------
GLYPHS = {
    "H": ["X...X", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"],
    "I": ["XXXXX", "..X..", "..X..", "..X..", "..X..", "..X..", "XXXXX"],
    "R": ["XXXX.", "X...X", "X...X", "XXXX.", "X.X..", "X..X.", "X...X"],
    "A": [".XXX.", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"],
    "P": ["XXXX.", "X...X", "X...X", "XXXX.", "X....", "X....", "X...."],
    "E": ["XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "XXXXX"],
    "X": ["X...X", "X...X", ".X.X.", "..X..", ".X.X.", "X...X", "X...X"],
    "L": ["X....", "X....", "X....", "X....", "X....", "X....", "XXXXX"],
    "Y": ["X...X", "X...X", ".X.X.", "..X..", "..X..", "..X..", "..X.."],
    "!": ["..X..", "..X..", "..X..", "..X..", "..X..", ".....", "..X.."],
    " ": ["...", "...", "...", "...", "...", "...", "..."],
}


GLYPHS.update({
    "B": ["XXXX.", "X...X", "X...X", "XXXX.", "X...X", "X...X", "XXXX."],
    "C": [".XXXX", "X....", "X....", "X....", "X....", "X....", ".XXXX"],
    "D": ["XXXX.", "X...X", "X...X", "X...X", "X...X", "X...X", "XXXX."],
    "E": ["XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "XXXXX"],
    "F": ["XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "X...."],
    "G": [".XXXX", "X....", "X....", "X..XX", "X...X", "X...X", ".XXXX"],
    "J": ["..XXX", "...X.", "...X.", "...X.", "...X.", "X..X.", ".XX.."],
    "K": ["X...X", "X..X.", "X.X..", "XX...", "X.X..", "X..X.", "X...X"],
    "L": ["X....", "X....", "X....", "X....", "X....", "X....", "XXXXX"],
    "M": ["X...X", "XX.XX", "X.X.X", "X.X.X", "X...X", "X...X", "X...X"],
    "N": ["X...X", "XX..X", "X.X.X", "X..XX", "X...X", "X...X", "X...X"],
    "O": [".XXX.", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."],
    "Q": [".XXX.", "X...X", "X...X", "X...X", "X.X.X", "X..X.", ".XX.X"],
    "S": [".XXXX", "X....", "X....", ".XXX.", "....X", "....X", "XXXX."],
    "T": ["XXXXX", "..X..", "..X..", "..X..", "..X..", "..X..", "..X.."],
    "U": ["X...X", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."],
    "V": ["X...X", "X...X", "X...X", "X...X", "X...X", ".X.X.", "..X.."],
    "W": ["X...X", "X...X", "X...X", "X.X.X", "X.X.X", "XX.XX", "X...X"],
    "X": ["X...X", "X...X", ".X.X.", "..X..", ".X.X.", "X...X", "X...X"],
    "Y": ["X...X", "X...X", ".X.X.", "..X..", "..X..", "..X..", "..X.."],
    "Z": ["XXXXX", "....X", "...X.", "..X..", ".X...", "X....", "XXXXX"],
    "0": [".XXX.", "X...X", "X..XX", "X.X.X", "XX..X", "X...X", ".XXX."],
    "1": ["..X..", ".XX..", "..X..", "..X..", "..X..", "..X..", ".XXX."],
    "2": [".XXX.", "X...X", "....X", "...X.", "..X..", ".X...", "XXXXX"],
    "3": ["XXXX.", "....X", "....X", ".XXX.", "....X", "....X", "XXXX."],
    "4": ["...X.", "..XX.", ".X.X.", "X..X.", "XXXXX", "...X.", "...X."],
    "5": ["XXXXX", "X....", "XXXX.", "....X", "....X", "X...X", ".XXX."],
    "6": [".XXX.", "X....", "X....", "XXXX.", "X...X", "X...X", ".XXX."],
    "7": ["XXXXX", "....X", "...X.", "..X..", ".X...", ".X...", ".X..."],
    "8": [".XXX.", "X...X", "X...X", ".XXX.", "X...X", "X...X", ".XXX."],
    "9": [".XXX.", "X...X", "X...X", ".XXXX", "....X", "....X", ".XXX."],
    ".": ["..", "..", "..", "..", "..", "XX", "XX"],
    "-": ["...", "...", "...", "XXX", "...", "...", "..."],
    ":": ["..", "XX", "XX", "..", "XX", "XX", ".."],
    "'": ["X", "X", ".", ".", ".", ".", "."],
})


def _g(ch):
    return GLYPHS.get(ch.upper(), GLYPHS[" "])


def text_width(text, scale):
    cols = sum(len(_g(c)[0]) + 1 for c in text) - 1
    return cols * scale


def draw_pixel_text(surf, text, x, y, scale, color, shadow=None, count=None):
    """Draw blocky title text. `count` = how many letters to show."""
    cx = x
    for i, ch in enumerate(text):
        g = _g(ch)
        if count is None or i < count:
            for ry, row in enumerate(g):
                for rx, cell in enumerate(row):
                    if cell == "X":
                        px, py = cx + rx * scale, y + ry * scale
                        if shadow:
                            pygame.draw.rect(surf, shadow, (px + scale, py + scale, scale, scale))
                        pygame.draw.rect(surf, color, (px, py, scale, scale))
        cx += (len(g[0]) + 1) * scale


# --------------------------------------------------------------------------
# SCENE: pixel night beach with lanterns
# --------------------------------------------------------------------------
def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def build_background():
    bg = pygame.Surface((W, H))
    for y in range(HORIZON):                         # sky
        bg.fill(lerp((6, 8, 32), (70, 44, 110), (y / HORIZON) ** 1.4), (0, y, W, 1))
    for y in range(HORIZON, SHORE):                  # sea
        t = (y - HORIZON) / (SHORE - HORIZON)
        bg.fill(lerp((28, 36, 88), (10, 16, 52), t), (0, y, W, 1))
    rnd = random.Random(7)
    for y in range(SHORE, H):                        # sand
        t = (y - SHORE) / (H - SHORE)
        bg.fill(lerp((70, 60, 82), (38, 32, 52), t), (0, y, W, 1))
    bg.fill((46, 44, 78), (0, SHORE, W, 4))          # wet sand
    for _ in range(260):                             # sand speckles
        x, y = rnd.randrange(W), rnd.randrange(SHORE + 5, H)
        bg.set_at((x, y), rnd.choice([(88, 76, 96), (30, 26, 44), (100, 88, 104)]))
    # far-away island silhouette on the horizon
    for x in range(30, 110):
        h = int(9 * math.sin((x - 30) / 80 * math.pi) ** 1.3)
        bg.fill((12, 14, 40), (x, HORIZON - h, 1, h))
    # moon
    pygame.draw.circle(bg, (250, 244, 200), (268, 22), 10)
    pygame.draw.circle(bg, (226, 218, 170), (265, 19), 2)
    pygame.draw.circle(bg, (226, 218, 170), (272, 26), 2)
    pygame.draw.circle(bg, (226, 218, 170), (271, 17), 1)
    # wooden poles that hold the lantern string
    for px in (2, W - 4):
        bg.fill((46, 28, 24), (px, 34, 3, SHORE + 22 - 34))
        bg.fill((70, 44, 34), (px, 34, 1, SHORE + 22 - 34))
    return bg


def make_glow(r, k):
    s = pygame.Surface((r * 2 + 1, r * 2 + 1))
    for rad in range(r, 0, -2):
        f = (1 - rad / r) ** 1.3
        pygame.draw.circle(s, (int(150 * f * k), int(80 * f * k), int(18 * f * k)), (r, r), rad)
    return s


GLOWS = [make_glow(16, k) for k in (0.75, 0.9, 1.0)]
LANTERN_COLORS = [(255, 150, 50), (255, 95, 60), (255, 200, 80), (255, 120, 90)]


def draw_lantern(surf, x, y, color, flick):
    g = GLOWS[flick % 3]
    surf.blit(g, (x - 16, y - 16), special_flags=pygame.BLEND_RGB_ADD)
    pygame.draw.rect(surf, color, (x - 3, y - 4, 7, 9))
    pygame.draw.rect(surf, (255, 240, 170), (x - 1, y - 2, 3, 5))
    pygame.draw.rect(surf, (70, 34, 24), (x - 3, y - 5, 7, 1))
    pygame.draw.rect(surf, (70, 34, 24), (x - 2, y + 5, 5, 1))
    surf.set_at((x, y + 6), (200, 90, 60))


def string_y(x):
    return 34 + int(14 * (1 - ((x - W / 2) / (W / 2)) ** 2))


class Scene:
    def __init__(self):
        self.bg = build_background()
        rnd = random.Random(3)
        self.stars = [(rnd.randrange(W), rnd.randrange(HORIZON - 4), rnd.random() * 6.28,
                       rnd.random() < 0.12) for _ in range(70)]
        self.floaters = [{"x": rnd.randrange(W), "y": rnd.randrange(-10, H), "v": rnd.uniform(5, 11),
                          "ph": rnd.random() * 6.28, "c": rnd.choice(LANTERN_COLORS)}
                         for _ in range(9)]
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        for f in self.floaters:
            f["y"] -= f["v"] * dt
            if f["y"] < -12:
                f["y"] = SHORE + 10
                f["x"] = random.randrange(10, W - 10)

    def draw(self, surf, show_lanterns=True):
        t = self.t
        surf.blit(self.bg, (0, 0))
        # twinkling stars
        for x, y, ph, big in self.stars:
            b = int(150 + 105 * math.sin(t * 2 + ph))
            c = (b, b, min(255, b + 20))
            surf.set_at((x, y), c)
            if big and b > 200:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    surf.set_at((x + dx, y + dy), (b // 2, b // 2, b // 2 + 20))
        # moon reflection
        for row in range(HORIZON + 1, SHORE - 2, 2):
            w = max(2, 14 - (row - HORIZON) // 3)
            cx = 268 + int(math.sin(t * 2 + row * 0.6) * 3)
            pygame.draw.rect(surf, (200, 196, 150), (cx - w // 2, row, w, 1))
        # waves
        for row in range(HORIZON + 2, SHORE - 1, 3):
            sp = (8 + (row % 5) * 3) * (1 if (row // 3) % 2 else -1)
            for k in range(8):
                x = int((k * 47 + row * 13 + t * sp) % (W + 20)) - 10
                pygame.draw.rect(surf, (52, 70, 130), (x, row, 5 + row % 4, 1))
        # foam on the shore
        for x in range(0, W, 2):
            fy = SHORE + int(1.6 * math.sin(t * 1.4 + x * 0.07))
            pygame.draw.rect(surf, (196, 208, 235), (x, fy, 2, 1))
            if (x // 2 + int(t * 3)) % 5 == 0:
                surf.set_at((x, fy + 1), (140, 150, 190))
        # floating sky lanterns
        for f in self.floaters:
            x = int(f["x"] + math.sin(t * 0.8 + f["ph"]) * 6)
            draw_lantern(surf, x, int(f["y"]), f["c"], int(t * 9 + f["ph"] * 5) % 3)
        # lantern string between the poles
        if show_lanterns:
            for x in range(4, W - 3):
                surf.set_at((x, string_y(x)), (110, 80, 60))
            for i in range(8):
                x = 22 + i * 39
                sway = int(math.sin(t * 1.6 + i) * 1.5)
                draw_lantern(surf, x + sway, string_y(x) + 9, LANTERN_COLORS[i % 4],
                             int(t * 10 + i * 7) % 3)
            # standing lanterns on the sand
            for i, x in enumerate((40, 118, 205, 282)):
                draw_lantern(surf, x, 156 + (i % 2) * 6, LANTERN_COLORS[(i + 1) % 4],
                             int(t * 8 + i * 3) % 3)


# --------------------------------------------------------------------------
# SPLASH TEXT (Minecraft style) - add or remove lines here
# --------------------------------------------------------------------------
SPLASHES = [
    "Ok, so...",
    "Created by Charlie Jhoenbertson et al.",
    "110 111.",
    "Cloned by Rumbus.",
    "James Games.",
    "Josh Fight.",
    "I'm Coding it.",
    "Ada LOVElace.",
    "GIT GUD!!!",
    "Games at Home:",
    "One Two Buckle my Shoee.",
    "47+ Commands, 1 Function.",
    "That is not appropriate behavior, m'kay?",
    "AI is my BFF",
    "Limit of grades as IQ -> 0",
    "I love PDF",
    "There's no such a thing...",
    "Did you know, Umm... nvm.",
    "Did you know Git tracks your code on your computer, while GitHub saves it in the cloud?",
    "Did you know a GitHub 'commit' acts like a save point you can rewind to anytime?",
    "Did you know Microsoft bought GitHub for $7.5 billion",
    "Did you know that wolverine is used to represent tuples?",
    "__init__",
    "In this town...",
    "Huss Huss Huss..",
]
SPLASH_POS = (240, 42)
SPLASH_INTERVAL = 15.0          # seconds each splash stays on screen
_last_splash = [None]


def new_splash(scale=SCALE):
    """Pick a random splash (never the same one twice in a row) and pre-render it.
    Returns (surface, angle)."""
    choices = [s for s in SPLASHES if s != _last_splash[0]] or SPLASHES
    text = random.choice(choices)
    _last_splash[0] = text
    return render_splash(text, scale)


def render_splash(text, scale=SCALE):
    """Render at FULL window resolution (not on the low-res canvas) so the
    text is smooth and sharp. `scale` = window pixels per canvas pixel."""
    long = len(text) > 30
    f = pygame.font.Font(None, max(8, int(round((12 if long else 17) * scale))))
    max_w = int((150 if long else 160) * scale)
    lines, cur = [], ""
    for word in text.split():                       # word-wrap long ones
        test = (cur + " " + word).strip()
        if f.size(test)[0] <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    lh = f.get_height()
    pad = 4
    d = max(1, int(round(scale)))                   # shadow offset
    w = max(f.size(l)[0] for l in lines) + pad * 2
    surf = pygame.Surface((w, lh * len(lines) + pad * 2), pygame.SRCALPHA)
    for i, line in enumerate(lines):
        x = (w - f.size(line)[0]) // 2
        y = pad + i * lh
        surf.blit(f.render(line, True, (50, 40, 0)), (x + d, y + d))        # shadow
        surf.blit(f.render(line, True, (255, 255, 85)), (x, y))             # yellow
    return surf, (6 if long else 15)


def draw_splash(window, surf, angle, t, age=99.0, alpha=255, scale=SCALE, off=(0, 0)):
    """Draw the splash on the full-size window with smooth rotation + pulse."""
    k = 1 + 0.07 * math.sin(t * 6)                  # gentle pulse
    k *= min(1.0, age / 0.35)                       # pop in when a new splash appears
    if k <= 0.02:
        return
    s = pygame.transform.rotozoom(surf, angle, k)   # smooth rotate + scale
    if alpha < 255:
        s.set_alpha(alpha)
    r = s.get_rect(center=(off[0] + SPLASH_POS[0] * scale, off[1] + SPLASH_POS[1] * scale))
    r.clamp_ip(window.get_rect())
    window.blit(s, r)


# --------------------------------------------------------------------------
# BUTTONS
# --------------------------------------------------------------------------
def _norm(s):
    return "".join(ch for ch in s.lower() if ch.isalnum())


def find_game_file(keyword):
    """Find the game file. Ignores case, spaces, underscores and dashes,
    so 'tank wars' matches TANK_WARS.py. Falls back to any single word."""
    files = [f for f in sorted(os.listdir(HERE))
             if f.lower().endswith(".py") and f.lower() != "main.py"]
    full = _norm(keyword)
    for f in files:
        if full in _norm(os.path.splitext(f)[0]):
            return f
    for word in keyword.replace("_", " ").replace("-", " ").split():
        if len(word) >= 3:
            for f in files:
                if _norm(word) in _norm(os.path.splitext(f)[0]):
                    return f
    return None


def pretty_title(filename, keyword):
    if not filename:
        return keyword.upper()
    return os.path.splitext(filename)[0].replace("_", " ").replace("-", " ").upper()


class Button:
    def __init__(self, rect, game):
        self.rect = pygame.Rect(rect)
        self.game = game
        self.file = find_game_file(game["keyword"])
        self.title = pretty_title(self.file, game["keyword"])
        self.enabled = self.file is not None


def draw_button(surf, font, small, b, hover, t):
    r = b.rect.copy()
    if hover and b.enabled:
        r.y -= 1 + int(math.sin(t * 8) > 0)
    bgs = pygame.Surface(r.size, pygame.SRCALPHA)
    bgs.fill((26, 22, 64, 205) if hover else (14, 14, 40, 175))
    surf.blit(bgs, r.topleft)
    if not b.enabled:
        border = (90, 60, 60)
    elif hover:
        border = (255, 200, 90)
    else:
        border = (110, 120, 200)
    pygame.draw.rect(surf, border, r, 2)
    pygame.draw.rect(surf, (0, 0, 0), r.inflate(-4, -4), 1)
    for cx, cy in ((r.left, r.top), (r.right - 2, r.top), (r.left, r.bottom - 2), (r.right - 2, r.bottom - 2)):
        pygame.draw.rect(surf, DARK, (cx, cy, 2, 2))
    label = b.title if b.enabled else b.title + " (MISSING)"
    color = CREAM if hover else WHITE
    if not b.enabled:
        color = (140, 110, 110)
    img = font.render(label, False, color)
    sh = font.render(label, False, (0, 0, 0))
    pos = img.get_rect(center=(r.centerx, r.centery))
    surf.blit(sh, (pos.x + 1, pos.y + 1))
    surf.blit(img, pos)
    if hover and b.enabled and int(t * 4) % 2 == 0:       # blinking arrows
        a = small.render(">", False, ORANGE)
        surf.blit(a, (r.left + 5, r.centery - a.get_height() // 2))
        a = small.render("<", False, ORANGE)
        surf.blit(a, (r.right - 5 - a.get_width(), r.centery - a.get_height() // 2))


# --------------------------------------------------------------------------
# LAUNCHING THE GAMES
# --------------------------------------------------------------------------
def launch_game(button):
    """Runs a member's game, then returns control to the hub. Returns an error string or None."""
    path = os.path.join(HERE, button.file)
    old_cwd = os.getcwd()
    old_path = list(sys.path)
    old_argv = list(sys.argv)
    error = None
    pygame.quit()                       # give the game a clean pygame
    try:
        os.chdir(HERE)                  # so their images/sounds load correctly
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        sys.argv = [path]
        func = button.game.get("func")
        if func:
            module_name = os.path.splitext(button.file)[0]
            module = importlib.import_module(module_name)
            module = importlib.reload(module)
            getattr(module, func)()
        else:
            runpy.run_path(path, run_name="__main__")
    except SystemExit:
        pass                            # game called sys.exit() - that's fine
    except BaseException as exc:        # game crashed -> don't take the hub down
        traceback.print_exc()
        error = f"{button.title}: {type(exc).__name__}: {exc}"
    finally:
        os.chdir(old_cwd)
        sys.path[:] = old_path
        sys.argv = old_argv
    return error


# --------------------------------------------------------------------------
# MAIN
# --------------------------------------------------------------------------
def init_display(fullscreen=False):
    pygame.init()
    if fullscreen:
        window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)   # desktop size
    else:
        window = pygame.display.set_mode((W * SCALE, H * SCALE), pygame.RESIZABLE)
    pygame.display.set_caption(MENU_TITLE.title() + " - by Hirap Ah!")
    pygame.event.clear()
    return window


def main():
    fullscreen = False
    window = init_display(fullscreen)
    view_scale, view_off = float(SCALE), (0, 0)     # how the canvas fits the window
    splash_scale = view_scale
    canvas = pygame.Surface((W, H))
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 16)
    small = pygame.font.Font(None, 13)
    scene = Scene()

    bw, bh = 134, 22
    xs = [22, 164]
    ys = [64, 92]
    buttons = []
    for i, g in enumerate(GAMES[:4]):
        buttons.append(Button((xs[i % 2], ys[i // 2], bw, bh), g))
    if len(GAMES) > 4:                         # extra games go in more rows
        for i, g in enumerate(GAMES[4:], start=4):
            buttons.append(Button((xs[i % 2], ys[0] + (i // 2) * 28, bw, bh), g))

    fade = pygame.Surface((W, H))
    fade.fill((0, 0, 0))

    state = "check"
    t_state = 0.0
    selected = 0
    error_msg, error_t = None, 0.0
    title = "HIRAP AH!"            # studio name (intro only)
    splash_surf, splash_angle = new_splash()
    splash_age = 0.0               # seconds the current splash has been showing

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000, 0.05)
        t_state += dt
        scene.update(dt)

        # ---------------- events ----------------
        for e in pygame.event.get():
            if e.type == pygame.KEYDOWN and (
                    e.key == pygame.K_F11 or (e.key == pygame.K_RETURN and e.mod & pygame.KMOD_ALT)):
                fullscreen = not fullscreen                  # F11 / Alt+Enter
                window = init_display(fullscreen)
            elif e.type == pygame.QUIT:
                running = False
            elif state in ("check", "intro"):
                if e.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                    state = "intro" if state == "check" else "menu"   # skip ahead
                    t_state = 0.0
            else:
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_ESCAPE:
                        if fullscreen:                       # Esc leaves fullscreen first
                            fullscreen = False
                            window = init_display(fullscreen)
                        else:
                            running = False
                    elif e.key in (pygame.K_RIGHT, pygame.K_d):
                        selected = min(selected + 1, len(buttons) - 1)
                    elif e.key in (pygame.K_LEFT, pygame.K_a):
                        selected = max(selected - 1, 0)
                    elif e.key in (pygame.K_DOWN, pygame.K_s):
                        selected = min(selected + 2, len(buttons) - 1)
                    elif e.key in (pygame.K_UP, pygame.K_w):
                        selected = max(selected - 2, 0)
                    elif e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                        e = pygame.event.Event(pygame.USEREVENT, action="launch")
                        pygame.event.post(e)
                elif e.type == pygame.MOUSEMOTION:
                    mx = int((e.pos[0] - view_off[0]) / view_scale)
                    my = int((e.pos[1] - view_off[1]) / view_scale)
                    for i, b in enumerate(buttons):
                        if b.rect.collidepoint(mx, my):
                            selected = i
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    mx = int((e.pos[0] - view_off[0]) / view_scale)
                    my = int((e.pos[1] - view_off[1]) / view_scale)
                    for i, b in enumerate(buttons):
                        if b.rect.collidepoint(mx, my):
                            selected = i
                            pygame.event.post(pygame.event.Event(pygame.USEREVENT, action="launch"))
                elif e.type == pygame.USEREVENT and getattr(e, "action", "") == "launch":
                    b = buttons[selected]
                    if b.enabled:
                        error_msg = launch_game(b)
                        error_t = 5.0
                        window = init_display(fullscreen)  # hub comes back
                        font = pygame.font.Font(None, 16)
                        small = pygame.font.Font(None, 13)
                        splash_surf, splash_angle = new_splash(splash_scale)   # new splash on return
                        splash_age = 0.0
                        clock.tick()
                        t_state = 0.0                      # fade menu back in
                    else:
                        error_msg, error_t = f"File for '{b.title}' not found next to main.py", 3.0

        # ---------------- draw ----------------
        if state == "check":
            canvas.fill((8, 8, 24))
            for x, y, ph, big in scene.stars[:40]:
                b = int(70 + 60 * math.sin(scene.t * 2 + ph))
                canvas.set_at((x, y), (b, b, b + 20))
            head = font.render("SYSTEM CHECK", False, CREAM)
            canvas.blit(head, ((W - head.get_width()) // 2, 22))
            sub = small.render("CHECKING REQUIRED PACKAGES", False, (170, 170, 230))
            canvas.blit(sub, ((W - sub.get_width()) // 2, 38))
            n = len(REQS)
            row_h = max(10, min(16, 100 // max(n, 1)))
            for i, r in enumerate(REQS):
                start = 0.5 + i * 0.5
                if t_state < start:
                    continue
                x, y = 84, 58 + i * row_h
                done = t_state > start + 0.35
                pygame.draw.rect(canvas, (110, 120, 200), (x, y, 10, 10), 1)
                if done:
                    col = (110, 230, 140) if r["ok"] else (240, 90, 90)
                    if r["ok"]:
                        for dx, dy in ((2, 5), (3, 6), (4, 7), (5, 6), (6, 5), (7, 4), (8, 3)):
                            canvas.fill(col, (x + dx, y + dy - 1, 1, 2))
                    else:
                        for k in range(2, 8):
                            canvas.set_at((x + k, y + k), col)
                            canvas.set_at((x + 9 - k, y + k), col)
                    status_txt = "OK" if r["ok"] else "MISSING"
                else:
                    col = (200, 200, 120)
                    if int(t_state * 8) % 2 == 0:
                        pygame.draw.rect(canvas, col, (x + 3, y + 3, 4, 4))
                    status_txt = "..."
                name = small.render(r["pip"].upper(), False, WHITE)
                canvas.blit(name, (x + 18, y + 1))
                st = small.render(status_txt, False, col)
                canvas.blit(st, (x + 118, y + 1))
            end_t = 0.5 + n * 0.5 + 0.9
            if t_state > 0.5 + n * 0.5 and not all(r["ok"] for r in REQS):
                warn = small.render("SOME GAMES MAY NOT RUN", False, (240, 120, 120))
                canvas.blit(warn, ((W - warn.get_width()) // 2, H - 24))
            elif t_state > 0.5 + n * 0.5:
                okm = small.render("ALL SYSTEMS READY", False, (110, 230, 140))
                canvas.blit(okm, ((W - okm.get_width()) // 2, H - 24))
            if t_state < 0.4:
                a = 255 * (1 - t_state / 0.4)
            elif t_state > end_t - 0.4:
                a = 255 * min(1, (t_state - (end_t - 0.4)) / 0.4)
            else:
                a = 0
            fade.set_alpha(int(a))
            canvas.blit(fade, (0, 0))
            if t_state > end_t:
                state, t_state = "intro", 0.0
        elif state == "intro":
            canvas.fill((0, 0, 0))
            # a few twinkling stars during the intro
            for x, y, ph, big in scene.stars[:40]:
                b = int(70 + 60 * math.sin(scene.t * 2 + ph))
                canvas.set_at((x, y), (b, b, b + 20))

            tscale = 4
            tw = text_width(title, tscale)
            tx, ty = (W - tw) // 2, 66
            letters = max(0, min(len(title), int((t_state - 0.5) / 0.14) + 1)) if t_state > 0.5 else 0
            letter_surf = pygame.Surface((W, H), pygame.SRCALPHA)
            draw_pixel_text(letter_surf, title, tx, ty, tscale, ORANGE, shadow=(120, 40, 30), count=letters)
            canvas.blit(letter_surf, (0, 0))
            if t_state > 1.9:                                      # tagline
                tag = small.render("A  GAME  STUDIO", False, (170, 170, 230))
                canvas.blit(tag, ((W - tag.get_width()) // 2, ty + 7 * tscale + 10))
            # in / out fade
            if t_state < 0.5:
                a = 255 * (1 - t_state / 0.5)
            elif t_state > 3.2:
                a = 255 * min(1, (t_state - 3.2) / 0.7)
            else:
                a = 0
            fade.set_alpha(int(a))
            canvas.blit(fade, (0, 0))
            if t_state > 4.0:
                state, t_state = "menu", 0.0
        else:
            scene.draw(canvas)
            # menu title (gently bobbing) - auto-shrinks if the name is long
            mtitle = MENU_TITLE.upper()
            tscale = 3 if text_width(mtitle, 3) <= W - 24 else (2 if text_width(mtitle, 2) <= W - 24 else 1)
            tw = text_width(mtitle, tscale)
            bob = int(math.sin(scene.t * 2) * 1.5)
            draw_pixel_text(canvas, mtitle, (W - tw) // 2, 6 + bob, tscale, ORANGE, shadow=(110, 36, 30))
            # splash text: yellow, tilted, pulsing (word-wrapped when long)
            splash_age += dt
            if splash_age >= SPLASH_INTERVAL:                      # next splash every 15 s
                splash_surf, splash_angle = new_splash(splash_scale)
                splash_age = 0.0
            # (the splash itself is drawn after scaling, at full resolution)
            for i, b in enumerate(buttons):
                draw_button(canvas, font, small, b, i == selected, scene.t)
            hint = small.render("ENTER - PLAY    F11 - FULLSCREEN    ESC - QUIT", False, (210, 200, 230))
            canvas.blit(hint, ((W - hint.get_width()) // 2, H - 12))
            if error_msg and error_t > 0:
                error_t -= dt
                bar = pygame.Surface((W, 14), pygame.SRCALPHA)
                bar.fill((120, 20, 30, 220))
                canvas.blit(bar, (0, H - 28))
                msg = small.render(error_msg[:70], False, (255, 220, 220))
                canvas.blit(msg, ((W - msg.get_width()) // 2, H - 25))
            if t_state < 0.8:                                      # fade in from the intro
                fade.set_alpha(int(255 * (1 - t_state / 0.8)))
                canvas.blit(fade, (0, 0))

        # fit the canvas to the window (any size / fullscreen), keeping the aspect ratio
        window = pygame.display.get_surface()
        ww, wh = window.get_size()
        view_scale = min(ww / W, wh / H)
        sw, sh = int(W * view_scale), int(H * view_scale)
        view_off = ((ww - sw) // 2, (wh - sh) // 2)
        window.fill((0, 0, 0))
        window.blit(pygame.transform.scale(canvas, (sw, sh)), view_off)
        if abs(view_scale - splash_scale) > 0.01:                  # window size changed:
            splash_scale = view_scale                              # re-render splash sharply
            splash_surf, splash_angle = render_splash(_last_splash[0], splash_scale)
        if state == "menu":                                        # smooth, full-res splash
            fade_a = 255 if t_state >= 0.8 else int(255 * t_state / 0.8)
            draw_splash(window, splash_surf, splash_angle, scene.t, splash_age, fade_a,
                        view_scale, view_off)
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
