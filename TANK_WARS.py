import math, os, random, struct, tempfile, time, wave, tkinter as tk
try:
  import winsound
except ImportError:
  winsound = None

def _write_kaboom_file(big=False):
  rate = 22050
  dur = 0.72 if big else 0.45
  n = int(rate * dur)
  fd, path = tempfile.mkstemp(suffix=".wav")
  os.close(fd)
  with wave.open(path, "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(rate)
    lp = 0.0
    frames = bytearray()
    for i in range(n):
      t = i / rate
      raw_noise = random.uniform(-1.0, 1.0)
      lp = lp + 0.14 * (raw_noise - lp)
      crack = raw_noise * math.exp(-t * 42.0) * 0.9
      sub_freq = (95.0 if big else 120.0) * math.exp(-t * 3.2) + 32.0
      sub = math.sin(2.0 * math.pi * sub_freq * t) * math.exp(-t * (4.5 if big else 6.5)) * 0.85
      rumble = lp * math.exp(-t * (4.2 if big else 6.0)) * 1.45
      val = max(-1.0, min(1.0, (crack + sub + rumble) * (0.95 if big else 0.75)))
      frames.extend(struct.pack("<h", int(val * 32767)))
    wf.writeframes(frames)
  return path

_BOOM_SMALL_WAV = _write_kaboom_file(False) if winsound else None
_BOOM_BIG_WAV = _write_kaboom_file(True) if winsound else None

def play_bomb_sfx(big=False):
  if winsound:
    winsound.PlaySound(_BOOM_BIG_WAV if big else _BOOM_SMALL_WAV, winsound.SND_FILENAME | winsound.SND_ASYNC)

BIOMES = [
    ("War Zone", "#5A6B47", "#4E5E3D", "#78644B", "#57534E", "#FACC15", "forest"),
    ("City", "#475569", "#334155", "#1E293B", "#64748B", "#F8FAFC", "city"),
    ("Desert", "#D9A05B", "#C68B45", "#B87A35", "#92400E", "#FEF08A", "desert"),
    ("Underwater", "#0E7490", "#155E75", "#0891B2", "#164E63", "#67E8F9", "sea"),
    ("Air Base", "#7DD3FC", "#BAE6FD", "#64748B", "#334155", "#38BDF8", "air"),
    ("Arctic", "#E2E8F0", "#CBD5E1", "#94A3B8", "#475569", "#38BDF8", "snow"),
    ("Volcano", "#292524", "#1C1917", "#44403C", "#7F1D1D", "#F97316", "lava"),
    ("Jungle", "#2D4F1E", "#1E3A12", "#4A3B2C", "#3F6212", "#A3E635", "forest"),
    ("Factory", "#334155", "#1E293B", "#475569", "#B45309", "#FACC15", "city"),
    ("Citadel", "#1E1B4B", "#312E81", "#3730A3", "#4C1D95", "#F43F5E", "lava"),
]

MAPS = [
    [(0.24,0.18,0.265,0.44),(0.24,0.56,0.265,0.82),(0.487,0.25,0.513,0.75),(0.735,0.18,0.76,0.44),(0.735,0.56,0.76,0.82)],
    [(0.18,0.20,0.40,0.225),(0.60,0.20,0.82,0.225),(0.18,0.775,0.40,0.80),(0.60,0.775,0.82,0.80),(0.36,0.36,0.385,0.64),(0.615,0.36,0.64,0.64)],
    [(0.20,0.12,0.225,0.58),(0.38,0.42,0.405,0.88),(0.595,0.12,0.62,0.58),(0.775,0.42,0.80,0.88),(0.38,0.42,0.48,0.445)],
    [(0.18,0.22,0.42,0.245),(0.58,0.22,0.82,0.245),(0.28,0.488,0.72,0.512),(0.18,0.755,0.42,0.78),(0.58,0.755,0.82,0.78),(0.487,0.14,0.513,0.36),(0.487,0.64,0.513,0.86)],
    [(0.22,0.16,0.245,0.44),(0.22,0.56,0.245,0.84),(0.755,0.16,0.78,0.44),(0.755,0.56,0.78,0.84),(0.36,0.28,0.64,0.305),(0.36,0.695,0.64,0.72),(0.487,0.42,0.513,0.58)],
    [(0.18,0.15,0.205,0.85),(0.34,0.12,0.365,0.56),(0.50,0.44,0.525,0.88),(0.655,0.12,0.68,0.56),(0.795,0.15,0.82,0.85)],
    [(0.18,0.20,0.52,0.225),(0.48,0.40,0.82,0.425),(0.18,0.60,0.52,0.625),(0.48,0.80,0.82,0.825)],
    [(0.20,0.14,0.225,0.44),(0.20,0.56,0.225,0.86),(0.38,0.24,0.405,0.76),(0.595,0.24,0.62,0.76),(0.775,0.14,0.80,0.44),(0.775,0.56,0.80,0.86),(0.38,0.488,0.62,0.512)],
    [(0.18,0.18,0.44,0.205),(0.56,0.18,0.82,0.205),(0.18,0.18,0.205,0.43),(0.795,0.57,0.82,0.82),(0.18,0.795,0.44,0.82),(0.56,0.795,0.82,0.82),(0.32,0.36,0.68,0.385),(0.32,0.615,0.68,0.64)],
    [(0.18,0.14,0.205,0.43),(0.18,0.57,0.205,0.86),(0.33,0.24,0.355,0.76),(0.645,0.24,0.67,0.76),(0.795,0.14,0.82,0.43),(0.795,0.57,0.82,0.86),(0.33,0.24,0.45,0.265),(0.55,0.735,0.67,0.76),(0.46,0.42,0.54,0.58)],
]

def rot_pts(cx, cy, ang, pts):
  c, s = math.cos(ang), math.sin(ang)
  res = []
  for px, py in pts:
    res.extend([cx + px * c - py * s, cy + px * s + py * c])
  return res
class MenuBattleBG:
  def __init__(self, parent):
    self.active = True
    self.cv = tk.Canvas(parent, bg="#3B4930", highlightthickness=0)
    self.cv.place(relx=0, rely=0, relwidth=1, relheight=1)
    self.cv.update_idletasks()
    self.w = max(980, self.cv.winfo_width())
    self.h = max(690, self.cv.winfo_height())
    self.cv.bind("<Configure>", self.on_cfg)
    self.draw_bg()
    self.t1 = self.mk_tank(160.0, 140.0, 0.3, ("#4D7C0F", "#365314", "#65A30D", "#3F6212"))
    self.t2 = self.mk_tank(820.0, 540.0, 3.4, ("#DC2626", "#7F1D1D", "#EF4444", "#991B1B"))
    self.shells, self.sparks, self.frm = [], [], 0
    self.tick()

  def on_cfg(self, e):
    if e.width > 100 and e.height > 100:
      self.w, self.h = e.width, e.height
      self.draw_bg()

  def draw_bg(self):
    self.cv.delete("bg")
    w, h = self.w, self.h
    rng = random.Random(42)
    for _ in range(16):
      gx, gy, gr = rng.randint(40, w-40), rng.randint(40, h-40), rng.randint(40, 90)
      self.cv.create_oval(gx-gr, gy-gr*0.6, gx+gr, gy+gr*0.6, fill="#313E27", outline="", tags="bg")
    self.cv.create_rectangle(0, h//2 - 26, w, h//2 + 26, fill="#5C4B37", outline="", tags="bg")
    self.cv.create_line(0, h//2, w, h//2, fill="#3F3325", dash=(12, 10), width=2, tags="bg")
    self.cv.tag_lower("bg")

  def mk_tank(self, x, y, ang, pal):
    sp = {
        "tl": self.cv.create_polygon(0,0,0,0, fill="#1E293B", outline="#0F172A"),
        "tr": self.cv.create_polygon(0,0,0,0, fill="#1E293B", outline="#0F172A"),
        "hl": self.cv.create_polygon(0,0,0,0, fill=pal[0], outline="#0F172A", width=2),
        "br": self.cv.create_polygon(0,0,0,0, fill=pal[3], outline="#0F172A", width=2),
        "tu": self.cv.create_polygon(0,0,0,0, fill=pal[2], outline="#0F172A", width=2),
    }
    return {"sp": sp, "x": x, "y": y, "ang": ang, "aim": ang, "cd": random.randint(25, 55), "pal": pal}

  def upd_tank(self, t):
    x, y, ba, aa = t["x"], t["y"], t["ang"], t["aim"]
    self.cv.coords(t["sp"]["tl"], *rot_pts(x, y, ba, [(-21,-17),(21,-17),(21,-11),(-21,-11)]))
    self.cv.coords(t["sp"]["tr"], *rot_pts(x, y, ba, [(-21,11),(21,11),(21,17),(-21,17)]))
    self.cv.coords(t["sp"]["hl"], *rot_pts(x, y, ba, [(-19,-12),(15,-12),(20,-8),(20,8),(15,12),(-19,12)]))
    self.cv.coords(t["sp"]["br"], *rot_pts(x, y, aa, [(6,-3),(28,-2.5),(28,2.5),(6,3)]))
    self.cv.coords(t["sp"]["tu"], *rot_pts(x, y, aa, [(-10,-8),(6,-9),(11,-5),(11,5),(6,9),(-10,8)]))

  def boom(self, x, y, col):
    for _ in range(10):
      a, spd = random.uniform(0, math.tau), random.uniform(2, 6)
      pid = self.cv.create_oval(x-5, y-5, x+5, y+5, fill=random.choice([col, "#FACC15", "#F97316"]), outline="")
      self.sparks.append({"id": pid, "vx": math.cos(a)*spd, "vy": math.sin(a)*spd, "age": 0})

  def tick(self):
    if not self.active: return
    self.frm += 1
    for t, foe in ((self.t1, self.t2), (self.t2, self.t1)):
      t["ang"] += math.sin(self.frm * 0.03 + (0 if t == self.t1 else 2)) * 0.035
      nx, ny = t["x"] + math.cos(t["ang"]) * 2.4, t["y"] + math.sin(t["ang"]) * 2.4
      if 50 < nx < self.w - 50 and 50 < ny < self.h - 50:
        t["x"], t["y"] = nx, ny
      else:
        t["ang"] += 1.8
      t["aim"] = math.atan2(foe["y"] - t["y"], foe["x"] - t["x"])
      self.upd_tank(t)
      t["cd"] -= 1
      if t["cd"] <= 0:
        t["cd"] = random.randint(45, 80)
        bx, by = t["x"] + math.cos(t["aim"]) * 30, t["y"] + math.sin(t["aim"]) * 30
        sid = self.cv.create_polygon(*rot_pts(bx, by, t["aim"], [(-8,-3),(8,0),(-8,3)]), fill="#FACC15", outline="#EF4444")
        self.shells.append({"id": sid, "x": bx, "y": by, "vx": math.cos(t["aim"])*8.0, "vy": math.sin(t["aim"])*8.0, "foe": foe})
    for s in self.shells[:]:
      s["x"] += s["vx"]; s["y"] += s["vy"]
      ang = math.atan2(s["vy"], s["vx"])
      self.cv.coords(s["id"], *rot_pts(s["x"], s["y"], ang, [(-8,-3),(8,0),(-8,3)]))
      foe = s["foe"]
      if math.hypot(s["x"] - foe["x"], s["y"] - foe["y"]) < 24:
        self.cv.delete(s["id"]); self.shells.remove(s)
        self.boom(foe["x"], foe["y"], foe["pal"][0])
        foe["x"] = float(random.choice([120, max(200, self.w - 120)]))
        foe["y"] = float(random.randint(100, max(160, self.h - 100)))
      elif not (10 < s["x"] < self.w - 10 and 10 < s["y"] < self.h - 10):
        self.cv.delete(s["id"]); self.shells.remove(s)
    for sp in self.sparks[:]:
      sp["age"] += 1
      self.cv.move(sp["id"], sp["vx"], sp["vy"])
      if sp["age"] >= 16:
        self.cv.delete(sp["id"]); self.sparks.remove(sp)
    self.cv.after(24, self.tick)

  def stop(self):
    self.active = False

class TankGameApp:
  def __init__(self, root):
    self.root = root
    self.root.title("TANK WARS")
    self.root.geometry("980x690")
    self.root.minsize(640, 480)
    self.fullscreen = False
    self.root.bind("<F11>", self.toggle_fs)
    self.difficulty, self.tank_color, self.arena_walls = "Normal", "Olive", True
    self.level, self.unlocked_level, self.high_score = 1, 1, 0
    self.menu_bg = None
    self.container = tk.Frame(root, bg="#1E293B")
    self.container.pack(fill="both", expand=True)
    self.show_main_menu()

  def toggle_fs(self, e=None):
    self.fullscreen = not self.fullscreen
    self.root.attributes("-fullscreen", self.fullscreen)
    if not self.fullscreen:
      self.root.geometry("980x690")

  def clear(self):
    if self.menu_bg:
      self.menu_bg.stop()
      self.menu_bg = None
    for w in self.container.winfo_children():
      w.destroy()

  def btn(self, parent, text, bg, cmd, w=26):
    return tk.Button(parent, text=text, font=("Arial", 14, "bold"), width=w, bg=bg, fg="white", bd=0, pady=8, cursor="hand2", command=cmd)

  def show_main_menu(self):
    self.clear()
    self.menu_bg = MenuBattleBG(self.container)
    bname = BIOMES[self.level - 1][0]
    box = tk.Frame(self.container, bg="#0F172A", padx=28, pady=22, highlightbackground="#FACC15", highlightthickness=3)
    box.place(relx=0.5, rely=0.5, anchor="center")
    tk.Label(box, text="TANK WARS", font=("Arial", 40, "bold"), fg="#FACC15", bg="#0F172A").pack(pady=(0, 6))
    tk.Label(box, text=f"Level {self.level}: {bname}  |  Unlocked: {self.unlocked_level}/10  |  High Score: {self.high_score}", font=("Arial", 13, "bold"), fg="#94A3B8", bg="#0F172A").pack(pady=(0, 18))
    self.btn(box, "PLAY", "#22C55E", self.start_game).pack(pady=6)
    self.btn(box, "LEVELS", "#F59E0B", self.show_levels).pack(pady=6)
    self.btn(box, "SETTINGS", "#3B82F6", self.show_settings).pack(pady=6)
    self.btn(box, "OPTIONS", "#8B5CF6", self.show_options).pack(pady=6)
    self.btn(box, "QUIT", "#EF4444", self.root.destroy).pack(pady=6)

  def show_levels(self):
    self.clear()
    box = tk.Frame(self.container, bg="#1E293B")
    box.place(relx=0.5, rely=0.5, anchor="center")
    tk.Label(box, text="SELECT BATTLEFIELD (CLEAR TO UNLOCK)", font=("Arial", 24, "bold"), fg="#FACC15", bg="#1E293B").pack(pady=(0, 16))
    grid = tk.Frame(box, bg="#1E293B")
    grid.pack(pady=8)
    for lv in range(1, 11):
      r, c = (lv - 1) // 5, (lv - 1) % 5
      unlocked = lv <= self.unlocked_level
      if unlocked:
        bg = "#22C55E" if self.level == lv else "#334155"
        txt = f"LVL {lv}\n{BIOMES[lv-1][0]}"
        tk.Button(grid, text=txt, font=("Arial", 11, "bold"), width=13, bg=bg, fg="white", bd=0, pady=8, cursor="hand2",
                  command=lambda x=lv: self.pick_level(x)).grid(row=r, column=c, padx=6, pady=6)
      else:
        txt = f"LOCKED\nLVL {lv}"
        tk.Button(grid, text=txt, font=("Arial", 11, "bold"), width=13, bg="#0F172A", fg="#64748B", bd=0, pady=8,
                  state="disabled").grid(row=r, column=c, padx=6, pady=6)
    self.btn(box, "BACK TO MENU", "#64748B", self.show_main_menu).pack(pady=(22, 0))

  def pick_level(self, lv):
    if lv <= self.unlocked_level:
      self.level = lv
      self.show_main_menu()

  def show_settings(self):
    self.clear()
    box = tk.Frame(self.container, bg="#1E293B")
    box.place(relx=0.5, rely=0.5, anchor="center")
    tk.Label(box, text="GAME SETTINGS", font=("Arial", 28, "bold"), fg="#38BDF8", bg="#1E293B").pack(pady=(0, 18))
    tk.Label(box, text="MODE", font=("Arial", 14, "bold"), fg="white", bg="#1E293B").pack(pady=4)
    row = tk.Frame(box, bg="#1E293B")
    row.pack(pady=5)
    for lvl in ("Easy", "Normal", "Hard"):
      self.btn(row, lvl, "#22C55E" if self.difficulty == lvl else "#334155", lambda l=lvl: self.set_diff(l), 10).pack(side="left", padx=6)
    tk.Label(box, text="Tactical Maze Walls:", font=("Arial", 14, "bold"), fg="white", bg="#1E293B").pack(pady=(18, 4))
    self.btn(box, "ON (Maze Barriers)" if self.arena_walls else "OFF (Open Arena)", "#F59E0B" if self.arena_walls else "#475569", self.toggle_walls, 22).pack(pady=5)
    self.btn(box, "BACK TO MENU", "#64748B", self.show_main_menu).pack(pady=(30, 0))

  def set_diff(self, l):
    self.difficulty = l
    self.show_settings()

  def toggle_walls(self):
    self.arena_walls = not self.arena_walls
    self.show_settings()

  def show_options(self):
    self.clear()
    box = tk.Frame(self.container, bg="#1E293B")
    box.place(relx=0.5, rely=0.5, anchor="center")
    tk.Label(box, text="OPTIONS & CONTROLS", font=("Arial", 28, "bold"), fg="#C084FC", bg="#1E293B").pack(pady=(0, 15))
    self.btn(box, "Mode: FULLSCREEN (F11)" if self.fullscreen else "Mode: FLOATING WINDOW (F11)", "#0EA5E9", self.toggle_fs_opt, 28).pack(pady=(0, 15))
    tk.Label(box, text="Tank Camo Paint:", font=("Arial", 14, "bold"), fg="white", bg="#1E293B").pack(pady=4)
    row = tk.Frame(box, bg="#1E293B")
    row.pack(pady=5)
    for name, hx in (("Olive", "#4D7C0F"), ("Navy", "#1D4ED8"), ("Desert", "#B45309")):
      self.btn(row, name, hx, lambda c=name: self.set_color(c), 10).pack(side="left", padx=6)
    info = "Move: WASD / Arrows  |  Aim: Mouse  |  Fire Missile: Left Click\nReload Missiles: R  |  Next Level / Retry: ENTER  |  Menu: ESC\nSupply Crate (30s): Random +6 to +24 Missiles + Random Ability\nBoss Heavy Missiles = 2 Hearts DMG  |  Giant Supply = 2x DMG"
    tk.Label(box, text=info, font=("Arial", 11), fg="#E2E8F0", bg="#0F172A", padx=18, pady=12).pack(pady=16)
    self.btn(box, "BACK TO MENU", "#64748B", self.show_main_menu).pack()

  def toggle_fs_opt(self):
    self.toggle_fs()
    self.show_options()

  def set_color(self, c):
    self.tank_color = c
    self.show_options()

  def start_game(self):
    self.clear()
    TankGameSession(self)


class TankGameSession:
  def __init__(self, app):
    self.app, self.root, self.active = app, app.root, True
    self.biome = BIOMES[(app.level - 1) % len(BIOMES)]
    self.canvas = tk.Canvas(app.container, bg=self.biome[1], highlightthickness=0)
    self.canvas.pack(fill="both", expand=True)
    self.root.update_idletasks()
    diffs = {"Easy": 1.6, "Normal": 2.0, "Hard": 2.5}
    self.base_e_spd = diffs[app.difficulty]
    pal = {
        "Olive": ("#4D7C0F", "#365314", "#65A30D", "#3F6212"),
        "Navy": ("#1D4ED8", "#1E3A8A", "#3B82F6", "#1E40AF"),
        "Desert": ("#B45309", "#78350F", "#D97706", "#92400E"),
    }
    self.pal = pal[app.tank_color]
    self.keys = {k: False for k in ("w", "a", "s", "d", "Up", "Left", "Down", "Right")}
    self.mx, self.my = 400, 300
    self.root.bind("<KeyPress>", self.key_dn)
    self.root.bind("<KeyRelease>", self.key_up)
    self.canvas.bind("<Motion>", self.mouse_mv)
    self.canvas.bind("<Button-1>", self.shoot)
    self.canvas.bind("<Configure>", self.on_resize)
    self.reset()
    self.loop()

  def on_resize(self, e):
    if not self.active or e.width < 100 or e.height < 100: return
    self.w, self.h = e.width, e.height
    self.draw_arena()
    self.px = min(max(self.px, 40), self.w - 40)
    self.py = min(max(self.py, 40), self.h - 40)

  def create_tank_sprite(self, pal):
    return {
        "trk_l": self.canvas.create_polygon(0,0,0,0, fill="#1E293B", outline="#0F172A", width=1),
        "trk_r": self.canvas.create_polygon(0,0,0,0, fill="#1E293B", outline="#0F172A", width=1),
        "hull": self.canvas.create_polygon(0,0,0,0, fill=pal[0], outline="#0F172A", width=2),
        "deck": self.canvas.create_polygon(0,0,0,0, fill=pal[1], outline="", width=0),
        "barrel": self.canvas.create_polygon(0,0,0,0, fill=pal[3], outline="#0F172A", width=2),
        "muzzle": self.canvas.create_polygon(0,0,0,0, fill="#1E293B", outline="#0F172A", width=1),
        "turret": self.canvas.create_polygon(0,0,0,0, fill=pal[2], outline="#0F172A", width=2),
        "hatch": self.canvas.create_oval(0,0,0,0, fill=pal[1], outline="#0F172A", width=1),
    }

  def update_tank_sprite(self, sp, x, y, r, body_ang, aim_ang, recoil=0.0):
    s = r / 18.0
    self.canvas.coords(sp["trk_l"], *rot_pts(x, y, body_ang, [(-21*s,-17*s),(21*s,-17*s),(21*s,-11*s),(-21*s,-11*s)]))
    self.canvas.coords(sp["trk_r"], *rot_pts(x, y, body_ang, [(-21*s,11*s),(21*s,11*s),(21*s,17*s),(-21*s,17*s)]))
    self.canvas.coords(sp["hull"], *rot_pts(x, y, body_ang, [(-19*s,-12*s),(15*s,-12*s),(20*s,-8*s),(20*s,8*s),(15*s,12*s),(-19*s,12*s)]))
    self.canvas.coords(sp["deck"], *rot_pts(x, y, body_ang, [(-15*s,-8*s),(-5*s,-8*s),(-5*s,8*s),(-15*s,8*s)]))
    rc = recoil * s
    self.canvas.coords(sp["barrel"], *rot_pts(x, y, aim_ang, [((6-rc)*s,-3*s),((27-rc)*s,-2.5*s),((27-rc)*s,2.5*s),((6-rc)*s,3*s)]))
    self.canvas.coords(sp["muzzle"], *rot_pts(x, y, aim_ang, [((25-rc)*s,-4.5*s),((31-rc)*s,-4.5*s),((31-rc)*s,4.5*s),((25-rc)*s,4.5*s)]))
    self.canvas.coords(sp["turret"], *rot_pts(x, y, aim_ang, [(-10*s,-8*s),(6*s,-9*s),(11*s,-5*s),(11*s,5*s),(6*s,9*s),(-10*s,8*s)]))
    self.canvas.coords(sp["hatch"], x - 4*s, y - 4*s, x + 4*s, y + 4*s)

  def delete_tank_sprite(self, sp):
    for item in sp.values():
      self.canvas.delete(item)

  def create_missile_sprite(self, x, y, ang, sc, body_c, tip_c):
    flm = self.canvas.create_polygon(*rot_pts(x, y, ang, [(-14*sc,0),(-7*sc,-3.5*sc),(-7*sc,3.5*sc)]), fill="#FACC15", outline="#F97316", width=1)
    fin = self.canvas.create_polygon(*rot_pts(x, y, ang, [(-8*sc,-5*sc),(-3*sc,-2.5*sc),(-3*sc,2.5*sc),(-8*sc,5*sc)]), fill="#1E293B", outline="")
    bdy = self.canvas.create_polygon(*rot_pts(x, y, ang, [(-7*sc,-2.6*sc),(4*sc,-2.6*sc),(4*sc,2.6*sc),(-7*sc,2.6*sc)]), fill=body_c, outline="#0F172A", width=1)
    tip = self.canvas.create_polygon(*rot_pts(x, y, ang, [(4*sc,-2.6*sc),(10*sc,0),(4*sc,2.6*sc)]), fill=tip_c, outline="#0F172A", width=1)
    return {"flm": flm, "fin": fin, "bdy": bdy, "tip": tip}

  def update_missile_sprite(self, sp, x, y, ang, sc, frm):
    fl_len = -11*sc if (frm % 2 == 0) else -16*sc
    self.canvas.coords(sp["flm"], *rot_pts(x, y, ang, [(fl_len,0),(-7*sc,-3.5*sc),(-7*sc,3.5*sc)]))
    self.canvas.coords(sp["fin"], *rot_pts(x, y, ang, [(-8*sc,-5*sc),(-3*sc,-2.5*sc),(-3*sc,2.5*sc),(-8*sc,5*sc)]))
    self.canvas.coords(sp["bdy"], *rot_pts(x, y, ang, [(-7*sc,-2.6*sc),(4*sc,-2.6*sc),(4*sc,2.6*sc),(-7*sc,2.6*sc)]))
    self.canvas.coords(sp["tip"], *rot_pts(x, y, ang, [(4*sc,-2.6*sc),(10*sc,0),(4*sc,2.6*sc)]))

  def delete_missile_sprite(self, sp):
    for item in sp.values():
      self.canvas.delete(item)


  def draw_arena(self):
    self.canvas.delete("arena")
    w, h = self.w, self.h
    cx, cy = w // 2, h // 2
    bname, bg1, bg2, road_c, wall_c, stripe_c, kind = self.biome
    self.canvas.config(bg=bg1)
    rng = random.Random(self.app.level * 107)
    for _ in range(22):
      gx, gy, gr = rng.randint(35, w - 35), rng.randint(35, h - 35), rng.randint(35, 95)
      self.canvas.create_oval(gx-gr, gy-gr*0.65, gx+gr, gy+gr*0.65, fill=bg2, outline="", tags="arena")
    self.canvas.create_rectangle(cx - 24, 16, cx + 24, h - 16, fill=road_c, outline="#1E293B", width=1, tags="arena")
    self.canvas.create_rectangle(16, cy - 28, w - 16, cy + 28, fill=road_c, outline="#1E293B", width=1, tags="arena")
    if kind == "city":
      self.canvas.create_line(16, cy, w - 16, cy, fill="#FACC15", dash=(14, 10), width=2, tags="arena")
      self.canvas.create_line(cx, 16, cx, h - 16, fill="#FACC15", dash=(14, 10), width=2, tags="arena")
      for sx in range(95, w - 95, 18):
        self.canvas.create_rectangle(sx, cy - 24, sx + 10, cy + 24, fill="#F8FAFC", outline="", tags="arena")
    elif kind == "air":
      for _ in range(12):
        clx, cly, clr = rng.randint(60, w - 60), rng.randint(60, h - 60), rng.randint(35, 65)
        self.canvas.create_oval(clx-clr, cly-clr*0.5, clx+clr, cly+clr*0.5, fill="#FFFFFF", outline="", tags="arena")
      self.canvas.create_line(16, cy, w - 16, cy, fill="#F8FAFC", dash=(16, 12), width=3, tags="arena")
    elif kind == "sea":
      for _ in range(20):
        bx, by, br = rng.randint(40, w - 40), rng.randint(40, h - 40), rng.randint(4, 11)
        self.canvas.create_oval(bx-br, by-br, bx+br, by+br, outline="#A5F3FC", width=2, tags="arena")
    elif kind == "lava":
      for _ in range(8):
        lx, ly = rng.randint(90, w - 90), rng.randint(70, h - 70)
        self.canvas.create_line(lx-35, ly-10, lx, ly+12, lx+40, ly-8, fill="#EA580C", width=4, tags="arena")
        self.canvas.create_line(lx-30, ly-8, lx, ly+10, lx+35, ly-6, fill="#FACC15", width=1, tags="arena")
    else:
      for _ in range(6):
        kx, ky, kr = rng.randint(100, w - 100), rng.randint(70, h - 70), rng.randint(12, 22)
        self.canvas.create_oval(kx-kr, ky-kr, kx+kr, ky+kr, fill="#3B3126", outline="#292524", width=2, tags="arena")
      self.canvas.create_line(16, cy - 12, w - 16, cy - 12, fill="#1E293B", dash=(10, 8), width=1, tags="arena")
      self.canvas.create_line(16, cy + 12, w - 16, cy + 12, fill="#1E293B", dash=(10, 8), width=1, tags="arena")
    for bx in (26, w - 34):
      for sy in range(cy - 44, cy + 44, 14):
        self.canvas.create_rectangle(bx, sy, bx + 8, sy + 11, fill="#C2B29B", outline="#57534E", width=1, tags="arena")
    self.canvas.create_rectangle(12, 12, w - 12, h - 12, outline="#0F172A", width=6, tags="arena")
    layout = MAPS[(self.app.level - 1) % len(MAPS)]
    self.walls = [(int(w*x1), int(h*y1), int(w*x2), int(h*y2)) for x1, y1, x2, y2 in layout] if self.app.arena_walls else []
    for x1, y1, x2, y2 in self.walls:
      self.canvas.create_rectangle(x1, y1, x2, y2, fill=wall_c, outline="#0F172A", width=2, tags="arena")
      if x2 - x1 > y2 - y1:
        for sx in range(x1 + 6, x2 - 8, 16):
          self.canvas.create_line(sx, y1+2, sx+6, y2-2, fill=stripe_c, width=2, tags="arena")
      else:
        for sy in range(y1 + 6, y2 - 8, 16):
          self.canvas.create_line(x1+2, sy, x2-2, sy+6, fill=stripe_c, width=2, tags="arena")
    self.rocks, self.trees = [], []
    for _ in range(5):
      for _ in range(20):
        rx, ry, rr = rng.randint(120, w - 120), rng.randint(70, h - 70), rng.randint(13, 18)
        if not any(rx+rr+26 > x1 and rx-rr-26 < x2 and ry+rr+26 > y1 and ry-rr-26 < y2 for x1, y1, x2, y2 in self.walls) and abs(ry - cy) > 60:
          self.rocks.append((rx, ry, rr))
          rcol = "#9A3412" if kind == "desert" else ("#44403C" if kind == "lava" else "#78716C")
          poly = [rx + math.cos(i*(math.tau/7))*rr*rng.uniform(0.82, 1.08) if k==0 else ry + math.sin(i*(math.tau/7))*rr*rng.uniform(0.82, 1.08) for i in range(7) for k in (0,1)]
          self.canvas.create_polygon(*poly, fill=rcol, outline="#1C1917", width=2, tags="arena")
          break
    if kind not in ("city", "air", "lava"):
      for _ in range(5):
        for _ in range(20):
          tx, ty, tr = rng.randint(110, w - 110), rng.randint(60, h - 60), rng.randint(15, 20)
          if not self.wall_hit(tx, ty, tr + 26) and abs(ty - cy) > 60:
            self.trees.append((tx, ty, tr))
            t_out = "#F43F5E" if kind == "sea" else ("#15803D" if kind == "desert" else "#2D4F1E")
            t_in = "#FB7185" if kind == "sea" else ("#22C55E" if kind == "desert" else "#528A38")
            self.canvas.create_oval(tx-tr, ty-tr, tx+tr, ty+tr, fill=t_out, outline="#0F172A", width=2, tags="arena")
            self.canvas.create_oval(tx-tr*0.5, ty-tr*0.5, tx+tr*0.5, ty+tr*0.5, fill=t_in, outline="", tags="arena")
            break
    self.canvas.tag_lower("arena")

  def spawn_cars(self):
    for c in getattr(self, "cars", []):
      for part in c["parts"]: self.canvas.delete(part)
    self.cars = []
    if self.biome[6] in ("sea", "air"): return
    car_cols = [("#DC2626", "#991B1B"), ("#2563EB", "#1E40AF"), ("#D97706", "#92400E"), ("#E2E8F0", "#94A3B8")]
    for _ in range(4):
      for _ in range(30):
        cx = random.randint(int(self.w * 0.22), max(int(self.w * 0.25), int(self.w * 0.78)))
        cy = random.randint(85, max(110, self.h - 85))
        if not self.wall_hit(cx, cy, 36) and math.hypot(cx - self.px, cy - self.py) > 130:
          ang = random.choice([0.0, math.pi, math.pi/2, -math.pi/2])
          body_c, roof_c = random.choice(car_cols)
          p_w1 = self.canvas.create_polygon(*rot_pts(cx, cy, ang, [(-16,-14),(-8,-14),(-8,14),(-16,14)]), fill="#18181B", outline="")
          p_w2 = self.canvas.create_polygon(*rot_pts(cx, cy, ang, [(8,-14),(16,-14),(16,14),(8,14)]), fill="#18181B", outline="")
          p_bd = self.canvas.create_polygon(*rot_pts(cx, cy, ang, [(-21,-11),(19,-11),(22,-8),(22,8),(19,11),(-21,11)]), fill=body_c, outline="#0F172A", width=2)
          p_gl = self.canvas.create_polygon(*rot_pts(cx, cy, ang, [(-11,-8),(11,-8),(11,8),(-11,8)]), fill="#38BDF8", outline="#0F172A", width=1)
          p_rf = self.canvas.create_polygon(*rot_pts(cx, cy, ang, [(-8,-7),(5,-7),(5,7),(-8,7)]), fill=roof_c, outline="#0F172A", width=1)
          self.cars.append({"parts": [p_w1, p_w2, p_bd, p_gl, p_rf], "x": cx, "y": cy, "r": 20, "hp": 2, "col": body_c})
          break

  def exit_menu(self):
    self.active = False
    self.root.unbind("<KeyPress>")
    self.root.unbind("<KeyRelease>")
    self.app.show_main_menu()

  def reset(self):
    self.canvas.delete("all")
    self.root.update_idletasks()
    self.w, self.h = self.canvas.winfo_width(), self.canvas.winfo_height()
    self.biome = BIOMES[(self.app.level - 1) % len(BIOMES)]
    self.walls, self.rocks, self.trees, self.cars = [], [], [], []
    self.draw_arena()
    lv = self.app.level
    self.px, self.py, self.p_ang = float(int(self.w * 0.08)), float(self.h // 2), 0.0
    self.pvx, self.pvy, self.p_recoil = 0.0, 0.0, 0.0
    self.base_r, self.r = 18, 18
    self.lives, self.immune_end = 3, 0.0
    self.score, self.over, self.won, self.dying = 0, False, False, False
    self.mag_size, self.ammo, self.reserve_ammo = 6, 6, 24
    self.reloading, self.reload_end = False, 0
    self.ability, self.ability_end = None, 0
    self.next_supply = time.time() + 30.0
    self.next_airstrike = time.time() + 60.0
    self.supply, self.sup_plane, self.plane, self.bombs = None, None, None, []
    self.kills_needed, self.kills_done, self.boss = 3 + lv, 0, None
    self.e_spd = self.base_e_spd + (lv * 0.12)
    self.shake_t, self.shake_mag = 0, 0
    self.spawn_cars()
    self.shield_ring = self.canvas.create_oval(0, 0, 0, 0, outline="#38BDF8", width=3, state="hidden")
    self.p_sp = self.create_tank_sprite(self.pal)
    self.update_tank_sprite(self.p_sp, self.px, self.py, self.r, 0.0, 0.0)
    self.laser_outer = self.canvas.create_line(0, 0, 0, 0, fill="#F43F5E", width=12, state="hidden")
    self.laser_beam = self.canvas.create_line(0, 0, 0, 0, fill="#FEF08A", width=4, state="hidden")
    self.bullets, self.enemies, self.explosions, self.popups, self.treads, self.frm = [], [], [], [], [], 0
    self.hud_bg = self.canvas.create_rectangle(16, 14, self.w - 16, 44, fill="#0F172A", outline="#334155", width=2)
    self.hud = self.canvas.create_text(24, 21, anchor="nw", fill="#F8FAFC", font=("Arial", 11, "bold"), text="")
    for _ in range(min(3, self.kills_needed)):
      self.spawn_enemy()

  def start_reload(self):
    if not self.reloading and self.ammo < self.mag_size and self.reserve_ammo > 0:
      self.reloading = True
      self.reload_end = time.time() + 1.4
      self.add_popup(self.px, self.py - 28, "RELOADING...", "#38BDF8")

  def key_dn(self, e):
    k = e.keysym
    if k == "Escape": self.exit_menu()
    elif k.lower() == "r" and not self.over and not self.won and not self.dying:
      self.start_reload()
    elif k in ("Return", "KP_Enter") and (self.over or self.won):
      if self.won and self.app.level < 10:
        self.app.level += 1
      self.reset()
    elif k in self.keys: self.keys[k] = True
    elif k.lower() in self.keys: self.keys[k.lower()] = True

  def key_up(self, e):
    k = e.keysym
    if k in self.keys: self.keys[k] = False
    elif k.lower() in self.keys: self.keys[k.lower()] = False

  def mouse_mv(self, e):
    self.mx, self.my = e.x, e.y

  def wall_hit(self, x, y, r):
    if x-r < 16 or x+r > self.w-16 or y-r < 16 or y+r > self.h-16: return True
    if any(x+r > x1 and x-r < x2 and y+r > y1 and y-r < y2 for x1, y1, x2, y2 in self.walls): return True
    if any(math.hypot(x - rx, y - ry) < r + rr - 3 for rx, ry, rr in getattr(self, "rocks", [])): return True
    if any(math.hypot(x - tx, y - ty) < r + tr * 0.52 for tx, ty, tr in getattr(self, "trees", [])): return True
    if any(math.hypot(x - c["x"], y - c["y"]) < r + c["r"] - 2 for c in getattr(self, "cars", [])): return True
    return False

  def trigger_shake(self, frames=8, mag=5):
    self.shake_t = max(self.shake_t, frames)
    self.shake_mag = max(self.shake_mag, mag)

  def add_popup(self, x, y, text, col="#FEF08A"):
    tid = self.canvas.create_text(x, y, text=text, fill=col, font=("Arial", 11, "bold"))
    self.popups.append({"id": tid, "age": 0})

  def add_crater(self, x, y, r=18):
    c1 = self.canvas.create_oval(x-r, y-r, x+r, y+r, fill="#292524", stipple="gray50", outline="")
    c2 = self.canvas.create_oval(x-r*0.55, y-r*0.55, x+r*0.55, y+r*0.55, fill="#1C1917", outline="")
    self.canvas.tag_raise(c1, "arena"); self.canvas.tag_raise(c2, "arena")

  def spawn_muzzle_fire(self, x, y, ang, scale=1.0):
    cols = ["#FEF08A", "#FACC15", "#F97316", "#EF4444"]
    parts = []
    for _ in range(int(9 * scale)):
      spread = ang + random.uniform(-0.48, 0.48)
      spd = random.uniform(2.5, 6.5) * scale
      sz = random.uniform(3.0, 6.5) * scale
      pid = self.canvas.create_oval(x-sz, y-sz, x+sz, y+sz, fill=random.choice(cols), outline="")
      parts.append({"id": pid, "x": x, "y": y, "vx": math.cos(spread)*spd, "vy": math.sin(spread)*spd, "sz": sz})
    ring = self.canvas.create_oval(x-9*scale, y-9*scale, x+9*scale, y+9*scale, fill="#FEF08A", outline="#F97316", width=2)
    self.explosions.append({"ring": ring, "flash": None, "x": x, "y": y, "parts": parts, "age": 0, "max_age": 10, "scale": 0.45 * scale})

  def spawn_smoke(self, x, y, col="#CBD5E1", sz=3.0):
    pid = self.canvas.create_oval(x-sz, y-sz, x+sz, y+sz, fill=col, outline="")
    self.explosions.append({"ring": pid, "flash": None, "x": x, "y": y, "parts": [], "age": 0, "max_age": 12, "scale": 0.25})

  def spawn_explosion(self, x, y, base_col="#DC2626", scale=1.0):
    ring = self.canvas.create_oval(x-6, y-6, x+6, y+6, outline="#F97316", width=int(3*scale))
    flash = self.canvas.create_oval(x-15*scale, y-15*scale, x+15*scale, y+15*scale, fill="#FACC15", outline="")
    parts = []
    cols = [base_col, "#F97316", "#FACC15", "#EF4444", "#1E293B"]
    for _ in range(int(18 * scale)):
      ang = random.uniform(0, math.tau)
      spd = random.uniform(2.2, 7.2) * scale
      sz = random.uniform(3.0, 7.5) * scale
      pid = self.canvas.create_rectangle(x-sz, y-sz, x+sz, y+sz, fill=random.choice(cols), outline="#0F172A", width=1)
      parts.append({"id": pid, "x": x, "y": y, "vx": math.cos(ang)*spd, "vy": math.sin(ang)*spd, "sz": sz})
    self.explosions.append({"ring": ring, "flash": flash, "x": x, "y": y, "parts": parts, "age": 0, "max_age": int(24 * scale), "scale": scale})

  def update_explosions(self):
    for ex in self.explosions[:]:
      ex["age"] += 1
      age, mx, sc = ex["age"], ex["max_age"], ex["scale"]
      if age == 4 and ex["flash"]:
        self.canvas.delete(ex["flash"]); ex["flash"] = None
      rr = (6 + age * 2.6) * sc
      self.canvas.coords(ex["ring"], ex["x"]-rr, ex["y"]-rr, ex["x"]+rr, ex["y"]+rr)
      if age > mx // 2:
        self.canvas.itemconfig(ex["ring"], outline="#94A3B8")
      for p in ex["parts"]:
        p["x"] += p["vx"]; p["y"] += p["vy"]
        p["vx"] *= 0.91; p["vy"] *= 0.91
        sz = max(0.5, p["sz"] * (1.0 - age / mx))
        self.canvas.coords(p["id"], p["x"]-sz, p["y"]-sz, p["x"]+sz, p["y"]+sz)
      if age >= mx:
        self.canvas.delete(ex["ring"])
        if ex["flash"]: self.canvas.delete(ex["flash"])
        for p in ex["parts"]: self.canvas.delete(p["id"])
        self.explosions.remove(ex)
    for pp in self.popups[:]:
      pp["age"] += 1
      self.canvas.move(pp["id"], 0, -1.2)
      if pp["age"] >= 32:
        self.canvas.delete(pp["id"]); self.popups.remove(pp)

  def add_tread_mark(self, x, y, ang, r):
    s = r / 18.0
    m1 = self.canvas.create_polygon(*rot_pts(x, y, ang, [(-12*s,-16*s),(-8*s,-16*s),(-8*s,-12*s),(-12*s,-12*s)]), fill="#334155", stipple="gray50", outline="")
    m2 = self.canvas.create_polygon(*rot_pts(x, y, ang, [(-12*s,12*s),(-8*s,12*s),(-8*s,16*s),(-12*s,16*s)]), fill="#334155", stipple="gray50", outline="")
    self.canvas.tag_raise(m1, "arena"); self.canvas.tag_raise(m2, "arena")
    self.treads.extend([m1, m2])
    while len(self.treads) > 70:
      self.canvas.delete(self.treads.pop(0))
  def start_supply_plane(self):
    if self.sup_plane: return
    for _ in range(40):
      tx, ty = random.randint(120, max(160, self.w - 120)), random.randint(100, max(140, self.h - 100))
      if not self.wall_hit(tx, ty, 26):
        px = -80.0
        sh = self.canvas.create_polygon(px-42, ty+45, px+48, ty+45, px-12, ty+18, fill="#1E293B", outline="")
        wg = self.canvas.create_polygon(px-14, ty-55, px+14, ty, px-14, ty+55, px-26, ty, fill="#3F6212", outline="#0F172A", width=2)
        bd = self.canvas.create_polygon(px-46, ty-11, px+48, ty-5, px+52, ty, px+48, ty+5, px-46, ty+11, fill="#4D7C0F", outline="#0F172A", width=2)
        tl = self.canvas.create_polygon(px-46, ty-20, px-30, ty, px-46, ty+20, fill="#365314", outline="#0F172A", width=1)
        self.sup_plane = {"x": px, "y": float(ty), "tx": tx, "ty": ty, "spd": 8.5, "dropped": False, "parts": [sh, wg, bd, tl]}
        break

  def update_supply_plane(self):
    if not self.sup_plane: return
    sp = self.sup_plane; sp["x"] += sp["spd"]
    for p in sp["parts"]: self.canvas.move(p, sp["spd"], 0)
    if self.frm % 2 == 0:
      self.spawn_smoke(sp["x"] - 46, sp["y"], "#F8FAFC", 2.5)
    if not sp["dropped"] and sp["x"] >= sp["tx"]:
      sp["dropped"] = True
      self.spawn_supply_crate(sp["tx"], sp["ty"])
    if sp["x"] > self.w + 110:
      for p in sp["parts"]: self.canvas.delete(p)
      self.sup_plane = None

  def spawn_supply_crate(self, sx, sy):
    if self.supply:
      for item in self.supply["parts"]: self.canvas.delete(item)
    ab = random.choice(["Shield", "Laser Gun", "Speed", "Shrinking", "Getting Bigger"])
    ammo_bonus = random.randint(6, 24)
    cols = {"Shield": "#0284C7", "Laser Gun": "#E11D48", "Speed": "#16A34A", "Shrinking": "#9333EA", "Getting Bigger": "#EA580C"}
    halo = self.canvas.create_oval(sx-26, sy-26, sx+26, sy+26, outline=cols[ab], width=2)
    sh = self.canvas.create_rectangle(sx-17, sy-15, sx+21, sy+21, fill="#1E293B", outline="")
    bx = self.canvas.create_rectangle(sx-19, sy-19, sx+19, sy+19, fill="#78350F", outline="#0F172A", width=2)
    st1 = self.canvas.create_line(sx-19, sy-8, sx+19, sy-8, fill="#94A3B8", width=3)
    st2 = self.canvas.create_line(sx-19, sy+8, sx+19, sy+8, fill="#94A3B8", width=3)
    bdg = self.canvas.create_rectangle(sx-10, sy-6, sx+10, sy+6, fill=cols[ab], outline="#0F172A", width=1)
    bg_t = self.canvas.create_rectangle(sx-60, sy-38, sx+60, sy-22, fill="#0F172A", outline=cols[ab], width=1)
    txt = self.canvas.create_text(sx, sy-30, text=f"+{ammo_bonus} AMMO | {ab.upper()}", fill="#FEF08A", font=("Arial", 8, "bold"))
    chute = self.canvas.create_arc(sx-24, sy-56, sx+24, sy-22, start=0, extent=180, fill="#F8FAFC", outline="#0F172A", width=2)
    self.supply = {"parts": [halo, sh, bx, st1, st2, bdg, bg_t, txt, chute], "halo": halo, "chute": chute, "ch_t": 35, "x": sx, "y": sy, "ab": ab, "ammo": ammo_bonus}

  def start_airstrike(self):
    y_path = random.randint(110, max(150, self.h - 110))
    px = -85.0
    sh = self.canvas.create_polygon(px-40, y_path+48, px+50, y_path+48, px-12, y_path+16, fill="#0F172A", outline="")
    wg = self.canvas.create_polygon(px-22, y_path-54, px+22, y_path, px-22, y_path+54, px-34, y_path, fill="#1E293B", outline="#EF4444", width=2)
    bd = self.canvas.create_polygon(px-44, y_path-9, px+52, y_path, px-44, y_path+9, px-30, y_path, fill="#0F172A", outline="#94A3B8", width=1)
    drop_xs = sorted([random.randint(160, max(220, self.w - 160)) for _ in range(3)])
    self.plane = {"x": px, "y": float(y_path), "spd": 11.0, "parts": [sh, wg, bd], "drops": drop_xs}

  def update_airstrike(self):
    if self.plane:
      pl = self.plane; pl["x"] += pl["spd"]
      for p in pl["parts"]: self.canvas.move(p, pl["spd"], 0)
      if self.frm % 2 == 0:
        self.spawn_smoke(pl["x"] - 22, pl["y"] - 50, "#F8FAFC", 2.0)
        self.spawn_smoke(pl["x"] - 22, pl["y"] + 50, "#F8FAFC", 2.0)
      for dx in pl["drops"][:]:
        if pl["x"] >= dx:
          pl["drops"].remove(dx)
          ty = pl["y"] + random.randint(-38, 38)
          rng = self.canvas.create_oval(dx-62, ty-62, dx+62, ty+62, outline="#EF4444", dash=(6, 4), width=3)
          crs1 = self.canvas.create_line(dx-18, ty, dx+18, ty, fill="#EF4444", width=2)
          crs2 = self.canvas.create_line(dx, ty-18, dx, ty+18, fill="#EF4444", width=2)
          bmb = self.canvas.create_oval(dx-13, ty-13, dx+13, ty+13, fill="#0F172A", outline="#FACC15", width=2)
          self.bombs.append({"x": dx, "y": ty, "ring": rng, "c1": crs1, "c2": crs2, "bmb": bmb, "timer": 50})
      if pl["x"] > self.w + 115:
        for p in pl["parts"]: self.canvas.delete(p)
        self.plane = None
    for bm in self.bombs[:]:
      bm["timer"] -= 1
      r = 13 * max(0.3, bm["timer"] / 50.0)
      self.canvas.coords(bm["bmb"], bm["x"]-r, bm["y"]-r, bm["x"]+r, bm["y"]+r)
      if bm["timer"] <= 0:
        bx, by = bm["x"], bm["y"]
        for it in (bm["ring"], bm["c1"], bm["c2"], bm["bmb"]): self.canvas.delete(it)
        self.bombs.remove(bm)
        self.trigger_shake(10, 7)
        self.add_crater(bx, by, 24)
        self.spawn_explosion(bx, by, "#EA580C", 1.8)
        hit_any = False
        if math.hypot(self.px - bx, self.py - by) < 65:
          self.damage_player(1); hit_any = True
        for en in self.enemies[:]:
          if math.hypot(en["x"] - bx, en["y"] - by) < 68:
            self.kill_enemy(en); hit_any = True
        for car in self.cars[:]:
          if math.hypot(car["x"] - bx, car["y"] - by) < 68:
            self.damage_car(car, 2); hit_any = True
        if self.boss and math.hypot(self.boss["x"] - bx, self.boss["y"] - by) < self.boss["r"] + 62:
          self.damage_boss(5); hit_any = True
        if hit_any:
          play_bomb_sfx(True)

  def damage_car(self, car, dmg=1):
    car["hp"] -= dmg
    play_bomb_sfx(car["hp"] <= 0)
    if car["hp"] <= 0:
      self.trigger_shake(7, 5)
      self.add_crater(car["x"], car["y"], 18)
      self.spawn_explosion(car["x"], car["y"], car["col"], 1.15)
      self.add_popup(car["x"], car["y"] - 16, "+5", "#FACC15")
      for part in car["parts"]: self.canvas.delete(part)
      self.cars.remove(car); self.score += 5
      self.app.high_score = max(self.app.high_score, self.score)
    else:
      self.trigger_shake(4, 3)
      self.spawn_explosion(car["x"], car["y"], "#FACC15", 0.45)

  def apply_supply(self, ab, ammo_bonus):
    self.reserve_ammo = min(30, self.reserve_ammo + ammo_bonus)
    self.add_popup(self.px, self.py - 28, f"+{ammo_bonus} AMMO & {ab.upper()}!", "#22C55E")
    if self.ammo == 0 and not self.reloading:
      self.start_reload()
    self.ability = ab
    self.ability_end = time.time() + 15.0
    self.r = 10 if ab == "Shrinking" else (30 if ab == "Getting Bigger" else self.base_r)
    self.px = min(max(self.px, self.r + 20), self.w - self.r - 20)
    self.py = min(max(self.py, self.r + 20), self.h - self.r - 20)
  def spawn_boss(self):
    lv = self.app.level
    br = 28 + lv * 2
    bx, by = float(int(self.w * 0.85)), float(self.h // 2)
    if self.wall_hit(bx, by, br):
      bx, by = float(self.w - br - 30), float(br + 35)
    max_hp = 12 + lv * 8
    sp = self.create_tank_sprite(("#7F1D1D", "#450A0A", "#B91C1C", "#991B1B"))
    self.update_tank_sprite(sp, bx, by, br, math.pi, math.pi)
    lbl = self.canvas.create_text(bx, by-br-16, text=f"LVL {lv} BOSS: {max_hp}/{max_hp}", fill="#FEF08A", font=("Arial", 11, "bold"))
    self.boss = {"sp": sp, "lbl": lbl, "x": bx, "y": by, "r": br, "hp": max_hp, "max": max_hp, "cd": 60, "spd": 1.1 + lv * 0.12}
    self.add_popup(self.w // 2, self.h // 2, f"WARNING: LEVEL {lv} BOSS!", "#EF4444")

  def hide_laser(self):
    if self.active:
      self.canvas.itemconfig(self.laser_outer, state="hidden")
      self.canvas.itemconfig(self.laser_beam, state="hidden")

  def shoot(self, e=None):
    if self.over or self.won or self.dying or not self.active or self.reloading: return
    if self.ammo <= 0:
      if self.reserve_ammo > 0: self.start_reload()
      return
    a = math.atan2(self.my - self.py, self.mx - self.px)
    mx_tip, my_tip = self.px + math.cos(a)*(self.r*1.75), self.py + math.sin(a)*(self.r*1.75)
    is_giant = self.ability == "Getting Bigger"
    self.p_recoil = 6.5 if is_giant else 4.5
    self.spawn_muzzle_fire(mx_tip, my_tip, a, 1.5 if is_giant else 1.0)
    if self.ability == "Laser Gun":
      lx, ly = self.px + math.cos(a) * 1600, self.py + math.sin(a) * 1600
      self.canvas.coords(self.laser_outer, self.px, self.py, lx, ly)
      self.canvas.coords(self.laser_beam, self.px, self.py, lx, ly)
      self.canvas.itemconfig(self.laser_outer, state="normal")
      self.canvas.itemconfig(self.laser_beam, state="normal")
      self.root.after(110, self.hide_laser)
      for car in self.cars[:]:
        dx, dy = car["x"] - self.px, car["y"] - self.py
        if dx * math.cos(a) + dy * math.sin(a) > 0 and abs(dx * math.sin(a) - dy * math.cos(a)) < car["r"] + 8:
          self.damage_car(car, 10)
      for en in self.enemies[:]:
        dx, dy = en["x"] - self.px, en["y"] - self.py
        if dx * math.cos(a) + dy * math.sin(a) > 0 and abs(dx * math.sin(a) - dy * math.cos(a)) < 26:
          self.kill_enemy(en)
      if self.boss:
        dx, dy = self.boss["x"] - self.px, self.boss["y"] - self.py
        if dx * math.cos(a) + dy * math.sin(a) > 0 and abs(dx * math.sin(a) - dy * math.cos(a)) < self.boss["r"] + 8:
          self.damage_boss(10)
    else:
      dmg = 2 if is_giant else 1
      sc = 1.65 if is_giant else 1.0
      br = 9 if is_giant else 5
      msp = self.create_missile_sprite(mx_tip, my_tip, a, sc, "#F97316" if is_giant else "#E2E8F0", "#EF4444")
      self.bullets.append({"sp": msp, "x": mx_tip, "y": my_tip, "vx": math.cos(a)*9.5, "vy": math.sin(a)*9.5, "own": "p", "bnc": 0, "dmg": dmg, "br": br, "sc": sc})
    self.ammo -= 1
    if self.ammo == 0 and self.reserve_ammo > 0:
      self.start_reload()

  def kill_enemy(self, en):
    play_bomb_sfx(True)
    self.trigger_shake(7, 5)
    self.add_crater(en["x"], en["y"], 16)
    self.spawn_explosion(en["x"], en["y"], "#DC2626", 1.1)
    self.add_popup(en["x"], en["y"] - 18, "+10", "#FACC15")
    self.delete_tank_sprite(en["sp"]); self.enemies.remove(en)
    self.kills_done += 1; self.score += 10
    self.app.high_score = max(self.app.high_score, self.score)
    if self.kills_done < self.kills_needed:
      self.spawn_enemy()
    elif not self.enemies and not self.boss:
      self.spawn_boss()

  def play_final_boss_cutscene(self, bx, by, step=0):
    if not self.active: return
    if step == 0:
      cx, cy = self.w // 2, self.h // 2
      self.canvas.create_rectangle(cx - 230, cy - 115, cx + 230, cy - 45, fill="#0F172A", outline="#EF4444", width=3)
      self.canvas.create_text(cx, cy - 80, text="FINAL BOSS: I'VE LOST...", fill="#FACC15", font=("Arial", 22, "bold"))
    if step < 7:
      ox, oy = bx + random.randint(-45, 45), by + random.randint(-45, 45)
      self.trigger_shake(8, 8)
      self.spawn_explosion(ox, oy, random.choice(["#DC2626", "#FACC15", "#38BDF8", "#22C55E"]), 1.5)
      if step % 2 == 0: play_bomb_sfx(True)
      self.root.after(220, lambda: self.play_final_boss_cutscene(bx, by, step + 1))
    else:
      self.end_screen(True)

  def damage_boss(self, dmg):
    if not self.boss: return
    self.boss["hp"] -= dmg
    play_bomb_sfx(self.boss["hp"] <= 0)
    if self.boss["hp"] <= 0:
      bx, by = self.boss["x"], self.boss["y"]
      self.trigger_shake(14, 9)
      self.add_crater(bx, by, 30)
      self.delete_tank_sprite(self.boss["sp"]); self.canvas.delete(self.boss["lbl"])
      self.boss = None; self.dying = True
      self.score += 50 * self.app.level
      self.app.high_score = max(self.app.high_score, self.score)
      if self.app.level < 10 and self.app.unlocked_level < self.app.level + 1:
        self.app.unlocked_level = self.app.level + 1
      self.spawn_explosion(bx, by, "#7F1D1D", 1.8)
      if self.app.level < 10:
        cx, cy = self.w // 2, self.h // 2
        self.canvas.create_rectangle(cx - 310, cy - 115, cx + 310, cy - 55, fill="#0F172A", outline="#FACC15", width=3)
        self.canvas.create_text(cx, cy - 85, text="BOSS: YOU BEAT ME, BUT YOU CANNOT BEAT THE OTHER HAHA!", fill="#FACC15", font=("Arial", 13, "bold"))
        self.root.after(240, lambda: self.spawn_explosion(bx - 24, by + 18, "#DC2626", 1.3) if self.active else None)
        self.root.after(1450, lambda: self.end_screen(True) if self.active else None)
      else:
        self.root.after(250, lambda: self.play_final_boss_cutscene(bx, by, 0))
    else:
      self.trigger_shake(5, 3)
      self.spawn_explosion(self.boss["x"], self.boss["y"], "#FACC15", 0.55)
      self.add_popup(self.boss["x"], self.boss["y"] - self.boss["r"] - 28, f"-{dmg}", "#EF4444")
      self.canvas.itemconfig(self.boss["lbl"], text=f"LVL {self.app.level} BOSS: {self.boss['hp']}/{self.boss['max']}")
  def spawn_enemy(self):
    for _ in range(40):
      ex, ey = random.randint(int(self.w*.35), max(int(self.w*.35)+20, self.w-45)), random.randint(45, max(65, self.h-45))
      if not self.wall_hit(ex, ey, 22) and math.hypot(ex-self.px, ey-self.py) > 180:
        sp = self.create_tank_sprite(("#DC2626", "#7F1D1D", "#EF4444", "#991B1B"))
        self.update_tank_sprite(sp, ex, ey, 18, math.pi, math.pi)
        self.enemies.append({"sp": sp, "x": float(ex), "y": float(ey), "cd": random.randint(55, 110), "strafe": random.choice([-1, 1]), "st_t": 40})
        break

  def damage_player(self, dmg=1):
    now = time.time()
    if self.ability == "Shield" or now < self.immune_end or self.dying: return
    self.lives -= dmg
    play_bomb_sfx(self.lives <= 0)
    if self.lives <= 0:
      self.lives = 0; self.dying = True
      self.trigger_shake(12, 8)
      self.add_crater(self.px, self.py, 22)
      self.delete_tank_sprite(self.p_sp)
      self.canvas.itemconfig(self.shield_ring, state="hidden")
      self.spawn_explosion(self.px, self.py, self.pal[0], 1.4)
      self.root.after(550, lambda: self.end_screen(False) if self.active else None)
    else:
      self.trigger_shake(7, 5)
      self.immune_end = now + 5.0
      self.add_popup(self.px, self.py - 28, f"-{dmg} HEART!", "#EF4444")
      self.spawn_explosion(self.px, self.py, "#FACC15", 0.75)

  def move_bot_smart(self, bot, desired_ang, spd, r):
    for off in (0.0, 0.45, -0.45, 0.95, -0.95, 1.5, -1.5, math.pi):
      ang = desired_ang + off
      nx, ny = bot["x"] + math.cos(ang) * spd, bot["y"] + math.sin(ang) * spd
      if not self.wall_hit(nx, ny, r):
        bot["x"], bot["y"] = nx, ny
        return ang
    return desired_ang

  def smart_enemy_step(self, e):
    tx, ty = self.px - e["x"], self.py - e["y"]
    dist = math.hypot(tx, ty)
    ang_to_p = math.atan2(ty, tx)
    e["st_t"] -= 1
    if e["st_t"] <= 0:
      e["strafe"] = random.choice([-1, 0, 1])
      e["st_t"] = random.randint(35, 75)
    dodge_x, dodge_y = 0.0, 0.0
    for b in self.bullets:
      if b["own"] == "p" and math.hypot(b["x"] - e["x"], b["y"] - e["y"]) < 135:
        perp = math.atan2(b["vy"], b["vx"]) + math.pi / 2
        dodge_x += math.cos(perp) * self.e_spd * 1.5
        dodge_y += math.sin(perp) * self.e_spd * 1.5
    if dodge_x or dodge_y:
      desired_ang = math.atan2(dodge_y, dodge_x)
    else:
      flank = e["strafe"] * (0.85 if dist < 240 else 0.45)
      desired_ang = ang_to_p + (math.pi if dist < 135 else 0.0) + flank
    mv_ang = self.move_bot_smart(e, desired_ang, self.e_spd, 18)
    lead_t = dist / 7.0
    aim_x, aim_y = self.px + self.pvx * lead_t * 0.75, self.py + self.pvy * lead_t * 0.75
    aim_ang = math.atan2(aim_y - e["y"], aim_x - e["x"])
    self.update_tank_sprite(e["sp"], e["x"], e["y"], 18, mv_ang, aim_ang)
    return aim_ang

  def loop(self):
    if not self.active: return
    self.update_explosions()
    self.update_supply_plane()
    self.update_airstrike()
    sx_off, sy_off = 0, 0
    if self.shake_t > 0:
      self.shake_t -= 1
      sx_off = random.randint(-self.shake_mag, self.shake_mag)
      sy_off = random.randint(-self.shake_mag, self.shake_mag)
    if not self.over and not self.won and not self.dying:
      self.frm += 1; now = time.time()
      if self.reloading and now >= self.reload_end:
        self.reloading = False
        take = min(self.mag_size - self.ammo, self.reserve_ammo)
        self.ammo += take; self.reserve_ammo -= take
        self.add_popup(self.px, self.py - 28, "RELOADED!", "#22C55E")
      if self.ability and now >= self.ability_end:
        self.ability, self.r = None, self.base_r
      if now >= self.next_supply:
        self.start_supply_plane(); self.next_supply = now + 30.0
      if now >= self.next_airstrike:
        self.start_airstrike(); self.next_airstrike = now + 60.0
      spd = 6.0 if self.ability == "Speed" else 3.2
      dx = (-spd if (self.keys["a"] or self.keys["Left"]) else 0) + (spd if (self.keys["d"] or self.keys["Right"]) else 0)
      dy = (-spd if (self.keys["w"] or self.keys["Up"]) else 0) + (spd if (self.keys["s"] or self.keys["Down"]) else 0)
      self.pvx, self.pvy = float(dx), float(dy)
      if dx or dy:
        self.p_ang = math.atan2(dy, dx)
        if self.frm % 6 == 0: self.add_tread_mark(self.px, self.py, self.p_ang, self.r)
      if dx and not self.wall_hit(self.px+dx, self.py, self.r): self.px += dx
      if dy and not self.wall_hit(self.px, self.py+dy, self.r): self.py += dy
      if self.lives == 1 and self.frm % 7 == 0:
        self.spawn_smoke(self.px - math.cos(self.p_ang)*12, self.py - math.sin(self.p_ang)*12, "#475569", 4.5)
      if self.p_recoil > 0:
        self.p_recoil = max(0.0, self.p_recoil - 0.6)
      aim = math.atan2(self.my-self.py, self.mx-self.px)
      self.update_tank_sprite(self.p_sp, self.px + sx_off, self.py + sy_off, self.r, self.p_ang, aim, self.p_recoil)
      is_immune = now < self.immune_end
      if self.ability == "Shield" or is_immune:
        ring_col = "#FACC15" if (is_immune and (self.frm // 4) % 2 == 0) else "#38BDF8"
        self.canvas.coords(self.shield_ring, self.px-self.r-10+sx_off, self.py-self.r-10+sy_off, self.px+self.r+10+sx_off, self.py+self.r+10+sy_off)
        self.canvas.itemconfig(self.shield_ring, outline=ring_col, state="normal")
      else:
        self.canvas.itemconfig(self.shield_ring, state="hidden")
      if self.supply:
        hr = 24 + math.sin(self.frm * 0.2) * 4
        sx, sy = self.supply["x"], self.supply["y"]
        self.canvas.coords(self.supply["halo"], sx-hr, sy-hr, sx+hr, sy+hr)
        if self.supply.get("ch_t", 0) > 0:
          self.supply["ch_t"] -= 1
          self.canvas.move(self.supply["chute"], 0, -0.5)
          if self.supply["ch_t"] == 0:
            self.canvas.delete(self.supply["chute"])
            self.supply["parts"].remove(self.supply["chute"])
        if math.hypot(self.px - sx, self.py - sy) < self.r + 24:
          self.apply_supply(self.supply["ab"], self.supply["ammo"])
          for item in self.supply["parts"]: self.canvas.delete(item)
          self.supply = None
      for e in self.enemies[:]:
        aim_ang = self.smart_enemy_step(e)
        if self.ability == "Getting Bigger":
          if math.hypot(self.px-e["x"], self.py-e["y"]) < self.r + 18:
            self.kill_enemy(e); continue
          for car in self.cars[:]:
            if math.hypot(self.px-car["x"], self.py-car["y"]) < self.r + car["r"]:
              self.damage_car(car, 2)
        e["cd"] -= 1
        if e["cd"] <= 0:
          e["cd"] = max(48, 115 - self.app.level * 5)
          bx, by = e["x"]+math.cos(aim_ang)*30, e["y"]+math.sin(aim_ang)*30
          self.spawn_muzzle_fire(bx, by, aim_ang, 0.8)
          msp = self.create_missile_sprite(bx, by, aim_ang, 0.95, "#FB923C", "#DC2626")
          self.bullets.append({"sp": msp, "x": bx, "y": by, "vx": math.cos(aim_ang)*7.0, "vy": math.sin(aim_ang)*7.0, "own": "e", "bnc": 0, "dmg": 1, "br": 5, "sc": 0.95})
      if self.boss:
        bs = self.boss; a = math.atan2(self.py-bs["y"], self.px-bs["x"])
        mv = self.move_bot_smart(bs, a, bs["spd"], bs["r"]) if math.hypot(self.px-bs["x"], self.py-bs["y"]) > 190 else a
        r = bs["r"]
        self.update_tank_sprite(bs["sp"], bs["x"] + sx_off, bs["y"] + sy_off, r, mv, a)
        self.canvas.coords(bs["lbl"], bs["x"], bs["y"]-r-18)
        bs["cd"] -= 1
        if bs["cd"] <= 0:
          bs["cd"] = max(42, 100 - self.app.level * 5)
          spread = [0.0] if self.app.level < 4 else ([-0.22, 0.22] if self.app.level < 8 else [-0.3, 0.0, 0.3])
          for off in spread:
            ang = a + off
            bx, by = bs["x"]+math.cos(ang)*(r*1.7), bs["y"]+math.sin(ang)*(r*1.7)
            self.spawn_muzzle_fire(bx, by, ang, 1.35)
            msp = self.create_missile_sprite(bx, by, ang, 1.65, "#991B1B", "#FACC15")
            self.bullets.append({"sp": msp, "x": bx, "y": by, "vx": math.cos(ang)*(6.8+self.app.level*0.25), "vy": math.sin(ang)*(6.8+self.app.level*0.25), "own": "e", "bnc": 0, "dmg": 2, "br": 9, "sc": 1.65})
      for b in self.bullets[:]:
        nx, ny = b["x"] + b["vx"], b["y"] + b["vy"]
        br = b["br"]
        hit_car = next((c for c in self.cars if math.hypot(nx - c["x"], ny - c["y"]) < c["r"] + br), None)
        if hit_car:
          self.delete_missile_sprite(b["sp"]); self.bullets.remove(b); self.damage_car(hit_car, b["dmg"]); continue
        bounced = False
        if self.wall_hit(nx, b["y"], br + 1): b["vx"] = -b["vx"]; bounced = True
        else: b["x"] = nx
        if self.wall_hit(b["x"], ny, br + 1): b["vy"] = -b["vy"]; bounced = True
        else: b["y"] = ny
        if bounced:
          b["bnc"] += 1
          self.spawn_smoke(b["x"], b["y"], "#FACC15", 3.5)
          if b["bnc"] >= 3:
            self.delete_missile_sprite(b["sp"]); self.bullets.remove(b); continue
        ang_m = math.atan2(b["vy"], b["vx"])
        self.update_missile_sprite(b["sp"], b["x"], b["y"], ang_m, b["sc"], self.frm)
        if self.frm % 3 == 0:
          self.spawn_smoke(b["x"] - math.cos(ang_m)*8*b["sc"], b["y"] - math.sin(ang_m)*8*b["sc"], "#E2E8F0", 2.5*b["sc"])
        if b["own"] == "p":
          hit = next((e for e in self.enemies if math.hypot(b["x"]-e["x"], b["y"]-e["y"]) < 19 + br), None)
          if hit:
            self.delete_missile_sprite(b["sp"]); self.bullets.remove(b); self.kill_enemy(hit)
          elif self.boss and math.hypot(b["x"]-self.boss["x"], b["y"]-self.boss["y"]) < self.boss["r"] + br:
            self.delete_missile_sprite(b["sp"]); self.bullets.remove(b); self.damage_boss(b["dmg"])
        elif math.hypot(b["x"]-self.px, b["y"]-self.py) < self.r + br:
          self.delete_missile_sprite(b["sp"]); self.bullets.remove(b); self.damage_player(b["dmg"])
          if self.dying: break
      hearts = "♥" * self.lives + "♡" * (3 - self.lives)
      sup_sec, air_sec = max(0, int(self.next_supply - now)), max(0, int(self.next_airstrike - now))
      stage = "BOSS!" if self.boss else f"Enemies: {self.kills_done}/{self.kills_needed}"
      ammo_txt = f"RELOAD ({max(0.0, self.reload_end - now):.1f}s)" if self.reloading else f"Missiles: {self.ammo}/{self.reserve_ammo} [R]"
      imm_txt = f" | IMMUNE:{int(self.immune_end - now)+1}s" if is_immune else ""
      ab_txt = f" | {self.ability}:{int(self.ability_end - now)+1}s" if self.ability else ""
      self.canvas.itemconfig(self.hud, text=f"TANKS WAR LVL {self.app.level} ({self.biome[0]}) | {hearts} | {ammo_txt} | {stage} | Sup:{sup_sec}s | Bomb:{air_sec}s{imm_txt}{ab_txt}")
    self.root.after(16, self.loop)

  def end_screen(self, victory):
    self.dying, self.won, self.over = False, victory, not victory
    cx, cy = self.w // 2, self.h // 2
    self.canvas.create_rectangle(cx-250, cy-90, cx+250, cy+90, fill="#1E293B", outline="#FACC15", width=4)
    title = "ALL 10 LEVELS BEATEN!" if (victory and self.app.level == 10) else (f"LEVEL {self.app.level} CLEARED!" if victory else "TANK DESTROYED!")
    sub = "Press ENTER for Next Level  |  ESC for Menu" if (victory and self.app.level < 10) else "Press ENTER to Retry  |  ESC for Menu"
    self.canvas.create_text(cx, cy-25, fill="#22C55E" if victory else "#EF4444", font=("Arial", 22, "bold"), text=f"{title}\nScore: {self.score}", justify="center")
    self.canvas.create_text(cx, cy+48, fill="white", font=("Arial", 13, "bold"), text=sub)

root = tk.Tk()
TankGameApp(root)
root.mainloop()
