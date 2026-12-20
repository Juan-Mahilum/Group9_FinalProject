import tkinter as tk
import random
import math
import json
import os
import sys
import wave
import struct
import time
import queue
import threading
import tempfile
import shutil
import subprocess
import traceback

try:
    import winsound
    HAS_WINSOUND = True
except ImportError:
    winsound = None
    HAS_WINSOUND = False

# ============================================================================
# CONFIGURATION & CONSTANTS
# ============================================================================
GAME_TITLE = "STARWALKER"
GAME_SUBTITLE = "STARWALKER LEGACY"
WIDTH = 900
HEIGHT = 720
HUD_HEIGHT = 58
TARGET_MS = 16
SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "starwalker_save.json")
PLAYER_MAX_HP = 60

MAPS = [
    {
        "id": 0,
        "name": "DEEP NEBULA",
        "unlock_score": 0,
        "bg": "#060811",
        "nebula": ["#0d1226", "#130d24", "#091726"],
        "star_colors": ["#94a3b8", "#64748b", "#7dd3fc"],
        "accent": "#38bdf8",
        "style": "NEBULA",
    },
    {
        "id": 1,
        "name": "CRIMSON NOVA",
        "unlock_score": 1500,
        "bg": "#110508",
        "nebula": ["#240910", "#300c14", "#1b070e"],
        "star_colors": ["#94a3b8", "#fda4af", "#fdba74"],
        "accent": "#fb7185",
        "style": "NEBULA",
    },
    {
        "id": 2,
        "name": "CYBER GRID",
        "unlock_score": 3500,
        "bg": "#040f12",
        "nebula": ["#071f24", "#09282e", "#05161b"],
        "star_colors": ["#64748b", "#5eead4", "#38bdf8"],
        "accent": "#2dd4bf",
        "style": "GRID",
    },
    {
        "id": 3,
        "name": "EMERALD VOID",
        "unlock_score": 6000,
        "bg": "#041009",
        "nebula": ["#082112", "#0c2e19", "#06170e"],
        "star_colors": ["#64748b", "#86efac", "#bef264"],
        "accent": "#4ade80",
        "style": "NEBULA",
    },
    {
        "id": 4,
        "name": "SOLAR ECLIPSE",
        "unlock_score": 10000,
        "bg": "#0f0a03",
        "nebula": ["#241605", "#301d07", "#1a0e03"],
        "star_colors": ["#94a3b8", "#fcd34d", "#fb923c"],
        "accent": "#fbbf24",
        "style": "RINGS",
    },
    {
        "id": 5,
        "name": "VIOLET RIFT",
        "unlock_score": 15000,
        "bg": "#0b0514",
        "nebula": ["#1a0b2e", "#250f40", "#130824"],
        "star_colors": ["#94a3b8", "#d8b4fe", "#f0abfc"],
        "accent": "#c084fc",
        "style": "RINGS",
    },
    {
        "id": 6,
        "name": "COBALT CITADEL",
        "unlock_score": 22000,
        "bg": "#040b17",
        "nebula": ["#081936", "#0b2247", "#061229"],
        "star_colors": ["#94a3b8", "#93c5fd", "#67e8f9"],
        "accent": "#60a5fa",
        "style": "GRID",
    },
    {
        "id": 7,
        "name": "OBSIDIAN ABYSS",
        "unlock_score": 30000,
        "bg": "#0d0706",
        "nebula": ["#21110e", "#2b1511", "#180c0a"],
        "star_colors": ["#94a3b8", "#fca5a5", "#fdba74"],
        "accent": "#f87171",
        "style": "RINGS",
    },
    {
        "id": 8,
        "name": "PRISM CORRIDOR",
        "unlock_score": 40000,
        "bg": "#051114",
        "nebula": ["#092229", "#0e1d33", "#071821"],
        "star_colors": ["#67e8f9", "#d8b4fe", "#fde047"],
        "accent": "#22d3ee",
        "style": "GRID",
    },
    {
        "id": 9,
        "name": "SUPERNOVA CORE",
        "unlock_score": 52000,
        "bg": "#140605",
        "nebula": ["#2b0d09", "#361408", "#1f0806"],
        "star_colors": ["#fde047", "#fb7185", "#fdba74"],
        "accent": "#fb923c",
        "style": "NEBULA",
    },
    {
        "id": 10,
        "name": "ASTRAL SANCTUM",
        "unlock_score": 66000,
        "bg": "#06081a",
        "nebula": ["#0e1338", "#18103d", "#090d26"],
        "star_colors": ["#bae6fd", "#e9d5ff", "#cbd5e1"],
        "accent": "#a5b4fc",
        "style": "RINGS",
    },
    {
        "id": 11,
        "name": "SINGULARITY GATE",
        "unlock_score": 82000,
        "bg": "#090410",
        "nebula": ["#1a0826", "#24092e", "#11051c"],
        "star_colors": ["#f5d0fe", "#67e8f9", "#e2e8f0"],
        "accent": "#e879f9",
        "style": "GRID",
    },
]

POWERUP_TYPES = [
    {"type": "WEAPON", "label": "W", "color": "#38bdf8", "desc": "WEAPON UP"},
    {"type": "SPREAD", "label": "S", "color": "#a855f7", "desc": "SPREAD SHOT"},
    {"type": "RAPID",  "label": "R", "color": "#facc15", "desc": "RAPID FIRE"},
    {"type": "SHIELD", "label": "E", "color": "#2dd4bf", "desc": "SHIELD +20"},
    {"type": "HEAL",   "label": "+", "color": "#4ade80", "desc": "REPAIR +15"},
]


DIFFICULTIES = [
    {"name": "NORMAL",    "color": "#4ade80", "hp": 1.00, "spd": 1.00, "fire": 1.00, "bullet": 1.00, "dmg": 1.00, "spawn": 1.00, "drops": 1.00, "score": 1.00},
    {"name": "HARD",      "color": "#facc15", "hp": 1.20, "spd": 1.08, "fire": 1.18, "bullet": 1.10, "dmg": 1.15, "spawn": 1.20, "drops": 0.85, "score": 1.25},
    {"name": "NIGHTMARE", "color": "#f43f5e", "hp": 1.45, "spd": 1.18, "fire": 1.40, "bullet": 1.22, "dmg": 1.35, "spawn": 1.45, "drops": 0.70, "score": 1.60},
]


# ============================================================================
# SOFT, EAR-FRIENDLY PROCEDURAL SOUND ENGINE
# ============================================================================
class SoundFX:
    def __init__(self, sample_rate=22050):
        self.sample_rate = sample_rate
        self.muted = False
        self.enabled = HAS_WINSOUND and (sys.platform == "win32")
        self.player_cmd = None
        if not self.enabled:
            for cmd in (["afplay"], ["paplay"], ["aplay", "-q"]):
                if shutil.which(cmd[0]):
                    self.player_cmd = cmd
                    self.enabled = True
                    break
        self.last_play_times = {}
        self.wav_paths = {}
        if not self.enabled:
            self.last_status = "NO AUDIO BACKEND"
        elif self.player_cmd:
            self.last_status = "AUDIO VIA " + self.player_cmd[0].upper()
        else:
            self.last_status = "SOFT AUDIO READY"
        self._queue = queue.Queue(maxsize=32)

        if self.enabled:
            self._build_sounds()
            self._worker = threading.Thread(target=self._audio_worker, daemon=True)
            self._worker.start()

    def _triangle(self, phase):
        norm = (phase / (2.0 * math.pi)) % 1.0
        return 4.0 * abs(norm - 0.5) - 1.0

    def _write_wav_file(self, name, samples):
        tmp = tempfile.NamedTemporaryFile(prefix=f"sw_soft_{name}_", suffix=".wav", delete=False)
        path = tmp.name
        tmp.close()
        with wave.open(path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            frames = bytearray()
            for s in samples:
                clamped = max(-1.0, min(1.0, s))
                frames.extend(struct.pack("<h", int(clamped * 32767)))
            wf.writeframes(bytes(frames))
        self.wav_paths[name] = path

    def _build_sounds(self):
        sr = self.sample_rate

        # 1. Soft rounded laser pulse
        n_laser = int(sr * 0.065)
        laser_samples = []
        phase = 0.0
        lp_laser = 0.0
        for i in range(n_laser):
            t = i / max(1, n_laser - 1)
            freq = 450.0 * ((1.0 - t) ** 1.25) + 150.0
            phase += 2.0 * math.pi * freq / sr
            attack = min(1.0, t / 0.14)
            release = (1.0 - t) ** 1.8
            env = attack * release
            raw = 0.72 * math.sin(phase) + 0.28 * self._triangle(phase)
            lp_laser = lp_laser + 0.24 * (raw - lp_laser)
            laser_samples.append(lp_laser * env * 0.14)
        self._write_wav_file("laser", laser_samples)

        # 2. Warm muffled explosion
        n_exp = int(sr * 0.26)
        exp_samples = []
        rng = random.Random(42)
        lp = 0.0
        for i in range(n_exp):
            t = i / max(1, n_exp - 1)
            attack = min(1.0, t / 0.04)
            env = attack * ((1.0 - t) ** 1.9)
            noise = rng.uniform(-1.0, 1.0)
            lp = lp + (0.065 * (1.0 - 0.5 * t)) * (noise - lp)
            thud = math.sin(2.0 * math.pi * (76.0 - 34.0 * t) * (i / sr)) * 0.55
            exp_samples.append((lp * 1.15 + thud) * env * 0.24)
        self._write_wav_file("explosion", exp_samples)

        # 3. Deep warm boss rumble-boom
        n_boss = int(sr * 0.62)
        boss_samples = []
        lp_b = 0.0
        for i in range(n_boss):
            t = i / max(1, n_boss - 1)
            attack = min(1.0, t / 0.05)
            env = attack * ((1.0 - t) ** 1.45)
            noise = rng.uniform(-1.0, 1.0)
            lp_b = lp_b + 0.05 * (noise - lp_b)
            sub = math.sin(2.0 * math.pi * (58.0 - 24.0 * t) * (i / sr)) * 0.65
            boss_samples.append((lp_b * 1.1 + sub) * env * 0.30)
        self._write_wav_file("boss_boom", boss_samples)

        # 4. Gentle warm major-9th chime
        n_pu = int(sr * 0.24)
        pu_samples = []
        notes = [329.63, 392.00, 493.88, 587.33]
        for i in range(n_pu):
            t = i / max(1, n_pu - 1)
            idx = min(len(notes) - 1, int(t * len(notes)))
            local_t = (t * len(notes)) - idx
            freq = notes[idx]
            soft_env = math.sin(min(1.0, local_t * 1.15) * math.pi) * ((1.0 - t) ** 1.1)
            val = 0.78 * math.sin(2.0 * math.pi * freq * (i / sr)) + 0.22 * self._triangle(2.0 * math.pi * freq * (i / sr))
            pu_samples.append(val * soft_env * 0.20)
        self._write_wav_file("powerup", pu_samples)

        # 5. Soft low thump on player hit
        n_hit = int(sr * 0.15)
        hit_samples = []
        for i in range(n_hit):
            t = i / max(1, n_hit - 1)
            attack = min(1.0, t / 0.03)
            env = attack * ((1.0 - t) ** 1.7)
            freq = 145.0 - 65.0 * t
            val = 0.75 * math.sin(2.0 * math.pi * freq * (i / sr)) + 0.25 * self._triangle(2.0 * math.pi * freq * (i / sr))
            hit_samples.append(val * env * 0.22)
        self._write_wav_file("hit", hit_samples)

        # 6. Gentle descending warm cadence on game over
        n_go = int(sr * 0.55)
        go_samples = []
        go_notes = [293.66, 261.63, 220.00, 196.00]
        for i in range(n_go):
            t = i / max(1, n_go - 1)
            idx = min(len(go_notes) - 1, int(t * len(go_notes)))
            freq = go_notes[idx]
            env = (1.0 - t) ** 1.25
            val = 0.8 * math.sin(2.0 * math.pi * freq * (i / sr)) + 0.2 * math.sin(2.0 * math.pi * (freq * 0.5) * (i / sr))
            go_samples.append(val * env * 0.22)
        self._write_wav_file("gameover", go_samples)

    def _audio_worker(self):
        while True:
            path = self._queue.get()
            if path is None:
                break
            try:
                if self.player_cmd:
                    subprocess.Popen(self.player_cmd + [path],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                self.last_status = "SOFT AUDIO OK"
            except Exception as e:
                self.last_status = f"ERR: {e}"
            finally:
                self._queue.task_done()

    def toggle_mute(self):
        self.muted = not self.muted
        return self.muted

    def play(self, name, min_gap_sec=0.0):
        if self.muted or not self.enabled:
            return
        path = self.wav_paths.get(name)
        if not path:
            return

        now = time.perf_counter()
        default_gaps = {
            "laser": 0.12,
            "explosion": 0.08,
            "hit": 0.12,
        }
        gap = max(default_gaps.get(name, 0.0), min_gap_sec)
        last = self.last_play_times.get(name, 0.0)
        if now - last < gap:
            return
        self.last_play_times[name] = now

        try:
            self._queue.put_nowait(path)
        except queue.Full:
            pass

    def cleanup(self):
        for p in self.wav_paths.values():
            try:
                if os.path.exists(p):
                    os.remove(p)
            except Exception:
                pass


# ============================================================================
# SAVE DATA MANAGEMENT
# ============================================================================
def load_save_data():
    default = {"high_score": 0, "selected_map": 0, "difficulty": 1}
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {
                "high_score": max(0, int(data.get("high_score", 0))),
                "selected_map": int(data.get("selected_map", 0)),
                "difficulty": max(0, min(len(DIFFICULTIES) - 1, int(data.get("difficulty", 1)))),
            }
        except Exception:
            pass
    return default


def write_save_data(high_score, selected_map, difficulty=1):
    try:
        tmp = SAVE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"high_score": high_score, "selected_map": selected_map,
                       "difficulty": difficulty}, f)
        os.replace(tmp, SAVE_FILE)
    except Exception:
        pass


# ============================================================================
# MAIN GAME ENGINE
# ============================================================================
class StarwalkerApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{GAME_TITLE} // {GAME_SUBTITLE}")
        self.root.resizable(True, True)
        self.root.configure(bg="#05070e")
        self.root.minsize(860, 660)

        self.view_w = WIDTH
        self.view_h = HEIGHT
        self.fullscreen = False

        self.canvas = tk.Canvas(
            root, width=self.view_w, height=self.view_h, bg="#060811", highlightthickness=0
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.sfx = SoundFX()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        save = load_save_data()
        self.high_score = save["high_score"]
        self.selected_map_id = save["selected_map"]
        self.difficulty_id = save["difficulty"]
        self.diff = DIFFICULTIES[self.difficulty_id]
        self.save_dirty = False
        if self.selected_map_id < 0 or self.selected_map_id >= len(MAPS):
            self.selected_map_id = 0
        if MAPS[self.selected_map_id]["unlock_score"] > self.high_score:
            self.selected_map_id = 0

        self.state = "MENU"
        self.keys = set()
        self.frame_count = 0
        self.last_tick = time.perf_counter()
        self.shake_timer = 0.0
        self.shake_intensity = 0.0

        self.mouse_x = self.view_w / 2
        self.mouse_y = self.view_h - 95
        self.mouse_active = False

        self.stars = []
        self.nebula_clouds = []
        self.init_background(MAPS[self.selected_map_id])

        self.menu_buttons = []
        self.overlay_buttons = []
        self.key_last = {}
        self._err_seen = set()
        self._closing = False
        self.reset_game_state()

        self.root.bind("<KeyPress>", self.on_key_down)
        self.root.bind("<KeyRelease>", self.on_key_up)
        self.canvas.bind("<Configure>", self.on_resize)
        self.root.bind("<FocusOut>", self.on_focus_out)
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Motion>", self.on_mouse_move)
        self.canvas.bind("<Leave>", self.on_mouse_leave)

        self.game_loop()

    def save(self):
        write_save_data(self.high_score, self.selected_map_id, self.difficulty_id)
        self.save_dirty = False

    def on_close(self):
        self._closing = True
        self.save()
        self.sfx.cleanup()
        self.root.destroy()

    def on_focus_out(self, event):
        self.keys.clear()

    def set_difficulty(self, idx):
        self.difficulty_id = idx % len(DIFFICULTIES)
        self.diff = DIFFICULTIES[self.difficulty_id]
        self.save()

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        try:
            self.root.attributes("-fullscreen", self.fullscreen)
        except tk.TclError:
            self.fullscreen = False
        if self.state == "PLAYING":
            self.spawn_floating_text(
                self.player["x"], self.player["y"] - 36,
                "FULLSCREEN ON" if self.fullscreen else "WINDOWED", "#38bdf8"
            )

    def on_resize(self, event):
        nw = max(320, event.width)
        nh = max(240, event.height)
        if nw == self.view_w and nh == self.view_h:
            return
        old_w, old_h = self.view_w, self.view_h
        self.view_w, self.view_h = nw, nh
        sx = nw / float(old_w) if old_w > 0 else 1.0
        sy = nh / float(old_h) if old_h > 0 else 1.0
        pl = self.player
        pl["x"] = max(32, min(nw - 32, pl["x"] * sx))
        pl["y"] = max(HUD_HEIGHT + 40, min(nh - 36, pl["y"] * sy))
        for star in self.stars:
            star["x"] = (star["x"] * sx) % nw
            star["y"] = (star["y"] * sy) % nh
        for cloud in self.nebula_clouds:
            cloud["x"] = max(80, min(nw - 80, cloud["x"] * sx))
            cloud["y"] = (cloud["y"] * sy) % nh
        for e in self.enemies:
            e["x"] = max(35, min(nw - 35, e["x"] * sx))
        for pu in self.powerups:
            pu["x"] = max(20, min(nw - 20, pu["x"] * sx))
        if self.boss:
            self.boss["x"] = max(60, min(nw - 60, self.boss["x"] * sx))

    # ------------------------------------------------------------------------
    # BACKGROUND & MAP VISUALS (LOW-CONTRAST SO BULLETS STAND OUT)
    # ------------------------------------------------------------------------
    def init_background(self, map_cfg):
        self.stars.clear()
        self.nebula_clouds.clear()

        for _ in range(6):
            self.nebula_clouds.append({
                "x": random.randint(90, max(120, self.view_w - 90)),
                "y": random.randint(HUD_HEIGHT + 50, max(200, self.view_h - 50)),
                "r": random.randint(120, 220),
                "color": random.choice(map_cfg["nebula"]),
                "speed": random.uniform(0.14, 0.30),
            })

        for layer in range(3):
            count = [44, 28, 16][layer]
            speed = [0.55, 1.25, 2.35][layer]
            size = [1.0, 1.6, 2.1][layer]
            for _ in range(count):
                self.stars.append({
                    "x": random.uniform(0, self.view_w),
                    "y": random.uniform(0, self.view_h),
                    "speed": speed,
                    "size": size,
                    "color": random.choice(map_cfg["star_colors"]),
                    "twinkle": random.uniform(0, math.pi * 2),
                })

    def update_background(self, dt):
        for cloud in self.nebula_clouds:
            cloud["y"] += cloud["speed"] * dt
            if cloud["y"] - cloud["r"] > self.view_h:
                cloud["y"] = -cloud["r"]
                cloud["x"] = random.randint(90, max(120, self.view_w - 90))

        for star in self.stars:
            star["y"] += star["speed"] * dt
            star["twinkle"] += 0.06 * dt
            if star["y"] > self.view_h:
                star["y"] = 0
                star["x"] = random.uniform(0, self.view_w)

    def draw_background(self, ox=0, oy=0):
        map_cfg = MAPS[self.selected_map_id]
        self.canvas.configure(bg=map_cfg["bg"])

        for cloud in self.nebula_clouds:
            x, y, r = cloud["x"] + ox, cloud["y"] + oy, cloud["r"]
            self.canvas.create_oval(
                x - r, y - r, x + r, y + r,
                fill=cloud["color"], outline=""
            )

        style = map_cfg.get("style", "NEBULA")
        if style == "GRID":
            grid_offset = (self.frame_count * 1.4) % 64
            grid_colors = {
                2: "#092329",
                6: "#0a2242",
                8: "#0b2833",
                11: "#1d0a2e",
            }
            line_col = grid_colors.get(map_cfg["id"], "#0a2242")
            for gx in range(0, self.view_w + 64, 64):
                self.canvas.create_line(
                    gx + ox, HUD_HEIGHT, gx + ox, self.view_h,
                    fill=line_col, width=1
                )
            for gy in range(HUD_HEIGHT, self.view_h + 64, 64):
                y_pos = gy + grid_offset + oy
                self.canvas.create_line(
                    0, y_pos, self.view_w, y_pos,
                    fill=line_col, width=1
                )
        elif style == "RINGS":
            ring_colors = {
                4: "#241707",
                5: "#1c102e",
                7: "#26120e",
                10: "#121842",
            }
            ring_col = ring_colors.get(map_cfg["id"], "#1c102e")
            cx = self.view_w // 2 + ox
            cy = (self.view_h + HUD_HEIGHT) // 2 + oy
            pulse_offset = (self.frame_count * 0.6) % 90
            for base_r in (110, 200, 290, 380, 470):
                rr = base_r + pulse_offset * 0.25
                self.canvas.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, outline=ring_col, width=1)

        for star in self.stars:
            pulse = 0.78 + 0.22 * math.sin(star["twinkle"])
            r = star["size"] * pulse
            x, y = star["x"] + ox, star["y"] + oy
            self.canvas.create_oval(
                x - r, y - r, x + r, y + r,
                fill=star["color"], outline=""
            )

    # ------------------------------------------------------------------------
    # GAME STATE INITIALIZATION (LOWER PLAYER HP + ACCESSIBLE PACING)
    # ------------------------------------------------------------------------
    def reset_game_state(self):
        self.score = 0
        self.phase = 1
        self.kills_in_phase = 0
        self.kills_needed_for_boss = 12
        self.siphon_kills = 0
        self.boss_active = False
        self.boss = None
        self.phase_banner_timer = 100.0
        self.boss_warning_timer = 0.0
        self.hit_flash = 0.0
        self.total_kills = 0
        self.play_time = 0.0
        self.start_best = self.high_score
        self.unlock_toast_timer = 0.0
        self.unlock_toast_text = ""

        self.player = {
            "x": self.view_w / 2,
            "y": self.view_h - 95,
            "vx": 0.0,
            "vy": 0.0,
            "speed": 8.0,
            "hp": PLAYER_MAX_HP,
            "max_hp": PLAYER_MAX_HP,
            "shield": 10,
            "max_shield": 50,
            "weapon_level": 1,
            "spread_timer": 0.0,
            "rapid_timer": 0.0,
            "fire_cooldown": 0.0,
            "invuln_timer": 0.0,
            "regen_timer": 0.0,
            "heal_pulse": 0.0,
            "tilt": 0.0,
            "hull_hits": 0,
        }

        self.mouse_x = self.player["x"]
        self.mouse_y = self.player["y"]

        self.player_bullets = []
        self.enemy_bullets = []
        self.enemies = []
        self.powerups = []
        self.particles = []
        self.floating_texts = []
        self.spawn_timer = 32.0

    # ------------------------------------------------------------------------
    # INPUT HANDLING (KEYBOARD + MOUSE + FULLSCREEN)
    # ------------------------------------------------------------------------
    def on_mouse_move(self, event):
        self.mouse_active = True
        self.mouse_x = event.x
        self.mouse_y = event.y

    def on_mouse_leave(self, event):
        self.mouse_active = False

    def on_key_down(self, event):
        key = event.keysym.lower()
        repeat = key in self.keys
        self.keys.add(key)

        if key in ("left", "right", "up", "down", "w", "a", "s", "d"):
            self.mouse_active = False
            if key == "d" and self.state == "MENU" and not repeat:
                self.set_difficulty(self.difficulty_id + 1)
            return

        now = time.perf_counter()
        if repeat or now - self.key_last.get(key, 0.0) < 0.18:
            return
        self.key_last[key] = now

        alt_mask = 0x20000 if sys.platform == "win32" else 0x8
        if key == "f11" or (key == "return" and (event.state & 0x4 or event.state & alt_mask)):
            self.toggle_fullscreen()
            return

        if key == "m":
            muted = self.sfx.toggle_mute()
            self.spawn_floating_text(self.player["x"], self.player["y"] - 36,
                                     "SFX MUTED" if muted else "SFX ENABLED", "#e2e8f0")
        elif key == "t":
            self.sfx.play("powerup")
            self.spawn_floating_text(self.player["x"], self.player["y"] - 36,
                                     f"AUDIO TEST ({self.sfx.last_status})", "#38bdf8")
        elif key == "tab" and self.state == "MENU":
            self.set_difficulty(self.difficulty_id + 1)
        elif key == "p" and self.state == "PLAYING":
            self.state = "PAUSED"
        elif key == "p" and self.state == "PAUSED":
            self.last_tick = time.perf_counter()
            self.state = "PLAYING"
        elif key in ("return", "space") and self.state == "MENU":
            self.start_game()
        elif key == "r" and self.state == "GAMEOVER":
            self.start_game()
        elif key == "escape":
            if self.fullscreen:
                self.toggle_fullscreen()
            elif self.state == "PLAYING":
                self.state = "PAUSED"
            elif self.state in ("PAUSED", "GAMEOVER"):
                self.save()
                self.state = "MENU"

    def on_key_up(self, event):
        key = event.keysym.lower()
        if key in self.keys:
            self.keys.remove(key)

    def on_click(self, event):
        self.mouse_active = True
        self.mouse_x = event.x
        self.mouse_y = event.y
        if self.state == "MENU":
            buttons = self.menu_buttons
        elif self.state in ("PAUSED", "GAMEOVER"):
            buttons = self.overlay_buttons
        else:
            return
        for btn in list(buttons):
            if self.in_rect(event.x, event.y, btn["rect"]):
                self.handle_button(btn)
                break

    def handle_button(self, btn):
        act = btn["action"]
        if act == "SELECT_MAP":
            m_id = btn["map_id"]
            if self.high_score >= MAPS[m_id]["unlock_score"]:
                self.selected_map_id = m_id
                self.save()
                self.init_background(MAPS[self.selected_map_id])
        elif act == "SET_DIFF":
            self.set_difficulty(btn["diff_id"])
        elif act in ("START", "RESTART"):
            self.start_game()
        elif act == "RESUME":
            self.last_tick = time.perf_counter()
            self.state = "PLAYING"
        elif act == "MENU":
            self.save()
            self.state = "MENU"
        elif act == "TOGGLE_MUTE":
            self.sfx.toggle_mute()
        elif act == "TEST_SOUND":
            self.sfx.play("powerup")
        elif act == "TOGGLE_FULLSCREEN":
            self.toggle_fullscreen()

    def start_game(self):
        self.init_background(MAPS[self.selected_map_id])
        self.reset_game_state()
        self.last_tick = time.perf_counter()
        self.state = "PLAYING"

    # ------------------------------------------------------------------------
    # HP RECOVERY & SCORE HELPERS
    # ------------------------------------------------------------------------
    def heal_player(self, amount, label=None):
        p = self.player
        if p["hp"] >= p["max_hp"]:
            return False
        before = p["hp"]
        p["hp"] = min(p["max_hp"], p["hp"] + amount)
        gained = int(p["hp"] - before)
        if gained > 0:
            p["heal_pulse"] = 14.0
            if label:
                self.spawn_floating_text(p["x"], p["y"] - 32, label, "#4ade80")
            return True
        return False

    def register_enemy_kill(self, score_pts, x, y, color, elite=False):
        self.add_score(score_pts)
        self.kills_in_phase += 1
        self.siphon_kills += 1
        self.total_kills += 1

        if self.siphon_kills >= 10:
            self.siphon_kills = 0
            self.sfx.play("powerup")
            if not self.heal_player(5, "SIPHON +5 HP"):
                self.player["shield"] = min(self.player["max_shield"], self.player["shield"] + 10)
                self.spawn_floating_text(self.player["x"], self.player["y"] - 32, "SIPHON SHD +10", "#2dd4bf")
        else:
            self.sfx.play("explosion")

        self.spawn_explosion(x, y, [color, "#facc15", "#ffffff"], count=30 if elite else 18)
        self.maybe_drop_powerup(x, y, guaranteed=elite and random.random() < 0.4)

    def add_score(self, pts):
        pts = int(pts * self.diff["score"])
        old_high = self.high_score
        self.score += pts
        if self.score > self.high_score:
            self.high_score = self.score
            self.save_dirty = True
            for m in MAPS:
                if old_high < m["unlock_score"] <= self.high_score:
                    self.unlock_toast_text = f"NEW MAP UNLOCKED: {m['name']}!"
                    self.unlock_toast_timer = 160.0
                    self.sfx.play("powerup")
                    self.save()
        return pts

    def trigger_shake(self, duration=10.0, intensity=4.0):
        self.shake_timer = max(self.shake_timer, duration)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def spawn_floating_text(self, x, y, text, color="#ffffff"):
        for ft in self.floating_texts:
            if abs(ft["x"] - x) < 105 and abs(ft["y"] - y) < 24:
                y = ft["y"] - 24
        self.floating_texts.append({
            "x": max(85, min(self.view_w - 85, x)),
            "y": max(HUD_HEIGHT + 30, y),
            "text": text,
            "color": color,
            "life": 48.0,
        })

    def spawn_explosion(self, x, y, colors, count=18, speed_scale=1.0):
        count = min(count, max(0, 420 - len(self.particles)))
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            spd = random.uniform(1.2, 5.0) * speed_scale
            self.particles.append({
                "x": x,
                "y": y,
                "vx": math.cos(angle) * spd,
                "vy": math.sin(angle) * spd,
                "r": random.uniform(2.0, 4.8),
                "color": random.choice(colors),
                "life": random.uniform(18.0, 34.0),
                "max_life": 34.0,
            })

    def fire_player_weapons(self):
        p = self.player
        base_cd = 12.5 - min(2.5, float(p["weapon_level"] - 1) * 0.8)
        if p["rapid_timer"] > 0:
            base_cd = max(7.0, base_cd * 0.7)
        p["fire_cooldown"] = base_cd
        self.sfx.play("laser")

        lvl = p["weapon_level"]
        dmg = 13 + (lvl - 1) * 4
        color = ["#38bdf8", "#60a5fa", "#c084fc", "#f43f5e"][lvl - 1]

        shots = []
        if lvl == 1:
            shots.append((0, -14.5, 0))
        elif lvl == 2:
            shots.append((-11, -15.0, 0))
            shots.append((11, -15.0, 0))
        elif lvl == 3:
            shots.append((0, -15.5, 0))
            shots.append((-15, -15.0, -0.05))
            shots.append((15, -15.0, 0.05))
        else:
            shots.append((-7, -16.0, 0))
            shots.append((7, -16.0, 0))
            shots.append((-20, -15.0, -0.09))
            shots.append((20, -15.0, 0.09))

        if p["spread_timer"] > 0:
            shots.append((-16, -14.5, -0.20))
            shots.append((16, -14.5, 0.20))

        for ox, vy, angle in shots:
            vx = math.sin(angle) * abs(vy)
            self.player_bullets.append({
                "x": p["x"] + ox,
                "y": p["y"] - 22,
                "vx": vx,
                "vy": vy,
                "dmg": dmg,
                "color": color,
                "w": 4 if lvl < 3 else 5,
                "h": 13 if lvl < 3 else 15,
                "r": 6,
            })

    def make_enemy_bullet(self, x, y, vx, vy, r, color, dmg, kind="ORB"):
        k = self.diff["bullet"]
        return {
            "x": x, "y": y, "vx": vx * k, "vy": vy * k, "r": r,
            "color": color, "dmg": dmg, "kind": kind,
            "spin": random.uniform(0, math.pi * 2),
        }

    def spawn_enemy(self, etype=None, x=None, y=None, elite=None):
        if etype is None:
            pool = ["SCOUT", "ZIGZAG", "INTERCEPTOR"]
            if self.phase >= 2:
                pool.extend(["SCOUT", "TANK", "SNIPER", "KAMIKAZE"])
            if self.phase >= 3:
                pool.extend(["SNIPER", "TANK", "ZIGZAG", "BOMBER", "KAMIKAZE"])
            etype = random.choice(pool)

        d = self.diff
        phase_scale = 1.0 + (self.phase - 1) * 0.18
        hp_scale = phase_scale * d["hp"]
        spd_scale = min(1.9, (1.0 + (self.phase - 1) * 0.06) * d["spd"])
        cd_scale = (1.0 + (self.phase - 1) * 0.09) * d["fire"]

        if x is None:
            x = random.randint(65, max(120, self.view_w - 65))
        if y is None:
            y = HUD_HEIGHT - 25

        configs = {
            "SCOUT":       {"hp": 24, "spd": 2.35, "r": 18, "score": 90,  "color": "#fb7185", "cd": 105},
            "ZIGZAG":      {"hp": 30, "spd": 2.25, "r": 19, "score": 120, "color": "#f59e0b", "cd": 98},
            "INTERCEPTOR": {"hp": 38, "spd": 2.85, "r": 20, "score": 160, "color": "#c084fc", "cd": 92},
            "TANK":        {"hp": 82, "spd": 1.30, "r": 27, "score": 250, "color": "#f97316", "cd": 84},
            "SNIPER":      {"hp": 46, "spd": 1.75, "r": 20, "score": 200, "color": "#2dd4bf", "cd": 82},
            "KAMIKAZE":    {"hp": 28, "spd": 2.60, "r": 17, "score": 150, "color": "#ef4444", "cd": 99999},
            "BOMBER":      {"hp": 70, "spd": 1.50, "r": 25, "score": 280, "color": "#a3e635", "cd": 125},
        }
        cfg = configs[etype]
        if elite is None:
            elite = (etype != "KAMIKAZE" and self.phase >= 3
                     and random.random() < min(0.28, (self.phase - 2) * 0.07))
        hp = int(cfg["hp"] * hp_scale * (1.8 if elite else 1.0))
        self.enemies.append({
            "type": etype, "x": x, "y": y, "hp": hp, "max_hp": hp,
            "spd": cfg["spd"] * spd_scale,
            "r": cfg["r"] + (3 if elite else 0),
            "score": int(cfg["score"] * phase_scale * (1.6 if elite else 1.0)),
            "color": cfg["color"],
            "fire_cd": random.uniform(35.0, float(min(cfg["cd"], 140))),
            "base_cd": max(34.0, cfg["cd"] / cd_scale) * (0.85 if elite else 1.0),
            "age": random.uniform(0, 6.28), "hit_flash": 0.0,
            "mode": 0, "timer": 0.0, "vx": 0.0, "vy": 0.0, "elite": elite,
        })

    def summon_escorts(self, b):
        b["summons"] += 1
        kind = "SCOUT" if b["summons"] == 1 else "INTERCEPTOR"
        for side in (-1, 1):
            self.spawn_enemy(kind, x=max(60, min(self.view_w - 60, b["x"] + side * 110)),
                             y=b["y"] + 10, elite=False)
        self.spawn_floating_text(b["x"], b["y"] + b["r"] + 20, "REINFORCEMENTS!", "#f43f5e")
        self.trigger_shake(8.0, 3.0)

    def spawn_boss(self):
        self.boss_active = True
        boss_index = (self.phase - 1) % 6
        scale = 1.0 + (self.phase - 1) * 0.30

        boss_defs = [
            {
                "name": f"PHASE {self.phase} BOSS: IRON DREADNOUGHT",
                "style": 0,
                "hp": int(480 * scale),
                "color": "#f43f5e",
                "accent": "#fda4af",
                "r": 58,
            },
            {
                "name": f"PHASE {self.phase} BOSS: VORTEX CORE",
                "style": 1,
                "hp": int(590 * scale),
                "color": "#a855f7",
                "accent": "#e9d5ff",
                "r": 62,
            },
            {
                "name": f"PHASE {self.phase} BOSS: SOLAR OVERLORD",
                "style": 2,
                "hp": int(700 * scale),
                "color": "#f59e0b",
                "accent": "#fef08a",
                "r": 66,
            },
            {
                "name": f"PHASE {self.phase} BOSS: AEGIS BASTION",
                "style": 3,
                "hp": int(810 * scale),
                "color": "#14b8a6",
                "accent": "#99f6e4",
                "r": 62,
            },
            {
                "name": f"PHASE {self.phase} BOSS: CRYO LEVIATHAN",
                "style": 4,
                "hp": int(920 * scale),
                "color": "#38bdf8",
                "accent": "#bae6fd",
                "r": 64,
            },
            {
                "name": f"PHASE {self.phase} BOSS: VOID SOVEREIGN",
                "style": 5,
                "hp": int(1050 * scale),
                "color": "#ec4899",
                "accent": "#fbcfe8",
                "r": 66,
            },
        ]
        bdef = boss_defs[boss_index]
        boss_hp = int(bdef["hp"] * self.diff["hp"])
        self.boss = {
            "name": bdef["name"],
            "style": bdef["style"],
            "x": self.view_w / 2,
            "y": HUD_HEIGHT - 80,
            "target_y": HUD_HEIGHT + 125,
            "vx": 2.15 + min(1.8, self.phase * 0.14),
            "hp": boss_hp,
            "max_hp": boss_hp,
            "color": bdef["color"],
            "accent": bdef["accent"],
            "r": bdef["r"],
            "attack_timer": 58.0,
            "volley_toggle": 0,
            "angle": 0.0,
            "summons": 0,
            "hit_flash": 0.0,
        }
        self.trigger_shake(14.0, 4.0)
        self.boss_warning_timer = 110.0

    def maybe_drop_powerup(self, x, y, guaranteed=False):
        p = self.player
        hp_ratio = p["hp"] / p["max_hp"]
        drop_chance = (0.26 if hp_ratio < 0.50 else 0.17) * self.diff["drops"]

        if guaranteed or random.random() < drop_chance:
            if hp_ratio < 0.50:
                weights = [2, 2, 2, 3, 4]
            else:
                weights = [3, 2, 2, 2, 2]

            ptype = random.choices(POWERUP_TYPES, weights=weights, k=1)[0]
            self.powerups.append({
                "x": x,
                "y": y,
                "vy": 2.15,
                "r": 16,
                "type": ptype["type"],
                "label": ptype["label"],
                "color": ptype["color"],
                "desc": ptype["desc"],
                "pulse": 0.0,
            })

    def apply_powerup(self, pu):
        p = self.player
        t = pu["type"]
        self.sfx.play("powerup")

        if t == "WEAPON":
            if p["weapon_level"] < 4:
                p["weapon_level"] += 1
                self.spawn_floating_text(p["x"], p["y"] - 30, f"WEAPON LV.{p['weapon_level']}", pu["color"])
            else:
                self.add_score(200)
                self.spawn_floating_text(p["x"], p["y"] - 30, "MAX WEAPON +200", pu["color"])
        elif t == "SPREAD":
            p["spread_timer"] = 360.0
            self.spawn_floating_text(p["x"], p["y"] - 30, "SPREAD (6s)", pu["color"])
        elif t == "RAPID":
            p["rapid_timer"] = 330.0
            self.spawn_floating_text(p["x"], p["y"] - 30, "RAPID (5.5s)", pu["color"])
        elif t == "SHIELD":
            p["shield"] = min(p["max_shield"], p["shield"] + 20)
            self.spawn_floating_text(p["x"], p["y"] - 30, "SHIELD +20", pu["color"])
        elif t == "HEAL":
            if not self.heal_player(15, "REPAIR +15 HP"):
                p["shield"] = min(p["max_shield"], p["shield"] + 12)
                self.spawn_floating_text(p["x"], p["y"] - 30, "FULL HULL • SHD +12", pu["color"])

        self.add_score(40)

    def damage_player(self, dmg):
        pl = self.player
        if pl["invuln_timer"] > 0 or self.state != "PLAYING":
            return
        dmg = max(1, int(round(dmg * self.diff["dmg"])))
        pl["invuln_timer"] = 42.0
        self.hit_flash = 14.0
        self.trigger_shake(10.0, 4.5)

        if pl["shield"] > 0:
            absorbed = min(pl["shield"], dmg)
            pl["shield"] -= absorbed
            dmg -= absorbed
            self.spawn_explosion(pl["x"], pl["y"], ["#2dd4bf", "#99f6e4"], count=10, speed_scale=0.8)

        if dmg > 0:
            pl["hp"] -= dmg
            pl["hull_hits"] += 1
            self.spawn_explosion(pl["x"], pl["y"], ["#fb7185", "#facc15"], count=14, speed_scale=1.0)
            if pl["weapon_level"] > 1 and pl["hull_hits"] % 2 == 0:
                pl["weapon_level"] -= 1
                self.spawn_floating_text(pl["x"], pl["y"] - 40, "WEAPON DAMAGED", "#f97316")

        if pl["hp"] <= 0:
            pl["hp"] = 0
            self.spawn_explosion(pl["x"], pl["y"], ["#38bdf8", "#f43f5e", "#facc15"], count=45, speed_scale=1.6)
            self.sfx.play("gameover")
            self.state = "GAMEOVER"
            self.save()
        else:
            self.sfx.play("hit")

    # ------------------------------------------------------------------------
    # UPDATE STEP
    # ------------------------------------------------------------------------
    def update_gameplay(self, dt):
        p = self.player

        if self.phase_banner_timer > 0:
            self.phase_banner_timer = max(0.0, self.phase_banner_timer - dt)
        if self.unlock_toast_timer > 0:
            self.unlock_toast_timer = max(0.0, self.unlock_toast_timer - dt)
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
        if p["heal_pulse"] > 0:
            p["heal_pulse"] = max(0.0, p["heal_pulse"] - dt)
        if self.boss_warning_timer > 0:
            self.boss_warning_timer = max(0.0, self.boss_warning_timer - dt)
        self.play_time += dt * TARGET_MS / 1000.0

        if p["shield"] > 0 and p["hp"] < p["max_hp"]:
            p["regen_timer"] += dt
            if p["regen_timer"] >= 170.0:
                p["regen_timer"] = 0.0
                self.heal_player(1)
        else:
            p["regen_timer"] = 0.0

        dx = 0.0
        dy = 0.0
        if "left" in self.keys or "a" in self.keys:
            dx -= 1.0
        if "right" in self.keys or "d" in self.keys:
            dx += 1.0
        if "up" in self.keys or "w" in self.keys:
            dy -= 1.0
        if "down" in self.keys or "s" in self.keys:
            dy += 1.0

        if dx != 0.0 or dy != 0.0:
            if dx != 0.0 and dy != 0.0:
                dx *= 0.70710678
                dy *= 0.70710678
            target_vx = dx * p["speed"]
            target_vy = dy * p["speed"]
            blend = min(1.0, 0.75 * dt)
            p["vx"] = p["vx"] * (1.0 - blend) + target_vx * blend
            p["vy"] = p["vy"] * (1.0 - blend) + target_vy * blend
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
        elif self.mouse_active:
            target_x = max(32, min(self.view_w - 32, self.mouse_x))
            target_y = max(HUD_HEIGHT + 40, min(self.view_h - 36, self.mouse_y))
            diff_x = target_x - p["x"]
            diff_y = target_y - p["y"]

            max_step = 26.0 * dt
            dist = math.hypot(diff_x, diff_y)
            if dist > max_step and dist > 0:
                diff_x = (diff_x / dist) * max_step
                diff_y = (diff_y / dist) * max_step

            follow = min(1.0, 0.65)
            step_x = diff_x * follow
            step_y = diff_y * follow
            p["vx"] = step_x / max(0.5, dt)
            p["vy"] = step_y / max(0.5, dt)
            p["x"] += step_x
            p["y"] += step_y
        else:
            damp = max(0.0, 1.0 - 0.65 * dt)
            p["vx"] *= damp
            p["vy"] *= damp
            if abs(p["vx"]) < 0.08:
                p["vx"] = 0.0
            if abs(p["vy"]) < 0.08:
                p["vy"] = 0.0
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt

        p["x"] = max(32, min(self.view_w - 32, p["x"]))
        p["y"] = max(HUD_HEIGHT + 40, min(self.view_h - 36, p["y"]))
        p["tilt"] = max(-14.0, min(14.0, p["vx"] * 1.4))

        if self.frame_count % 2 == 0:
            self.particles.append({
                "x": p["x"] + random.uniform(-4, 4),
                "y": p["y"] + 22,
                "vx": random.uniform(-0.5, 0.5),
                "vy": random.uniform(2.5, 4.5),
                "r": random.uniform(2.0, 3.8),
                "color": random.choice(["#38bdf8", "#7dd3fc", "#facc15"]),
                "life": 14.0,
                "max_life": 14.0,
            })

        p["fire_cooldown"] = max(0.0, p["fire_cooldown"] - dt)
        p["spread_timer"] = max(0.0, p["spread_timer"] - dt)
        p["rapid_timer"] = max(0.0, p["rapid_timer"] - dt)
        p["invuln_timer"] = max(0.0, p["invuln_timer"] - dt)

        if p["fire_cooldown"] <= 0.0:
            self.fire_player_weapons()

        for b in self.player_bullets[:]:
            b["x"] += b["vx"] * dt
            b["y"] += b["vy"] * dt
            if b["y"] < HUD_HEIGHT - 15 or b["x"] < -20 or b["x"] > self.view_w + 20:
                self.player_bullets.remove(b)

        if not self.boss_active:
            if self.kills_in_phase >= self.kills_needed_for_boss and len(self.enemies) == 0:
                self.spawn_boss()
            elif self.kills_in_phase < self.kills_needed_for_boss:
                self.spawn_timer -= dt
                if self.spawn_timer <= 0:
                    self.spawn_enemy()
                    if (self.phase >= 3 and len(self.enemies) < 8
                            and random.random() < min(0.4, 0.1 * (self.phase - 2))):
                        self.spawn_enemy()
                    self.spawn_timer = max(15.0, (42.0 - self.phase * 3.0) / self.diff["spawn"])

        for e in self.enemies[:]:
            e["age"] += 0.06 * dt
            e["hit_flash"] = max(0.0, e["hit_flash"] - dt)

            if e["type"] == "SCOUT":
                e["y"] += e["spd"] * dt
            elif e["type"] == "ZIGZAG":
                e["y"] += e["spd"] * dt
                e["x"] += math.sin(e["age"] * 1.45) * 3.1 * dt
            elif e["type"] == "INTERCEPTOR":
                e["y"] += e["spd"] * dt
                if e["x"] < p["x"]:
                    e["x"] += 1.7 * dt
                else:
                    e["x"] -= 1.7 * dt
            elif e["type"] == "TANK":
                e["y"] += e["spd"] * dt
            elif e["type"] in ("SNIPER", "BOMBER"):
                hover_y = HUD_HEIGHT + (150 if e["type"] == "SNIPER" else 120)
                if e["mode"] == 3:
                    e["y"] += 3.2 * dt
                elif e["y"] < hover_y:
                    e["y"] += e["spd"] * dt
                else:
                    e["x"] += math.cos(e["age"]) * 2.2 * dt
                    e["timer"] += dt
                    if e["timer"] > 1100.0:
                        e["mode"] = 3
            elif e["type"] == "KAMIKAZE":
                if e["mode"] == 0:
                    e["y"] += e["spd"] * dt
                    if e["y"] > HUD_HEIGHT + 100:
                        e["mode"] = 1
                        e["timer"] = 38.0
                elif e["mode"] == 1:
                    e["timer"] -= dt
                    e["x"] += max(-2.2, min(2.2, p["x"] - e["x"])) * dt
                    if e["timer"] <= 0:
                        ddx = p["x"] - e["x"]
                        ddy = max(80.0, p["y"] - e["y"])
                        dist = math.hypot(ddx, ddy)
                        dash = 7.2 * min(1.4, e["spd"] / 2.6)
                        e["vx"] = ddx / dist * dash
                        e["vy"] = ddy / dist * dash
                        e["mode"] = 2
                else:
                    e["x"] += e["vx"] * dt
                    e["y"] += e["vy"] * dt

            e["x"] = max(35, min(self.view_w - 35, e["x"]))

            e["fire_cd"] -= dt
            if (e["fire_cd"] <= 0 and e["y"] > HUD_HEIGHT + 15
                    and e["mode"] != 3 and e["type"] != "KAMIKAZE"):
                e["fire_cd"] = e["base_cd"]
                bullet_spd_bonus = min(2.0, (self.phase - 1) * 0.15)
                if e["type"] == "SNIPER":
                    ang = math.atan2(p["y"] - e["y"], p["x"] - e["x"])
                    self.enemy_bullets.append(self.make_enemy_bullet(
                        e["x"], e["y"] + e["r"],
                        math.cos(ang) * (4.1 + bullet_spd_bonus),
                        math.sin(ang) * (4.1 + bullet_spd_bonus),
                        7, "#2dd4bf", 12, kind="DART"
                    ))
                elif e["type"] == "BOMBER":
                    ring_base = e["age"] * 2.0
                    for i in range(8):
                        ang = ring_base + i * (math.pi / 4)
                        spd = 2.7 + bullet_spd_bonus * 0.5
                        self.enemy_bullets.append(self.make_enemy_bullet(
                            e["x"], e["y"], math.cos(ang) * spd, math.sin(ang) * spd,
                            7, "#a3e635", 10, kind="ORB"
                        ))
                elif e["type"] == "TANK":
                    for spread in (-0.24, 0.0, 0.24):
                        self.enemy_bullets.append(self.make_enemy_bullet(
                            e["x"], e["y"] + e["r"],
                            math.sin(spread) * (3.5 + bullet_spd_bonus),
                            math.cos(spread) * (3.5 + bullet_spd_bonus),
                            7, "#fb923c", 12, kind="DIAMOND"
                        ))
                else:
                    aim_chance = min(0.5, max(0.0, (self.phase - 2) * 0.12))
                    if random.random() < aim_chance:
                        ang = math.atan2(p["y"] - e["y"], p["x"] - e["x"])
                        evx = math.cos(ang) * (3.6 + bullet_spd_bonus)
                        evy = math.sin(ang) * (3.6 + bullet_spd_bonus)
                    else:
                        evx, evy = 0.0, 3.6 + bullet_spd_bonus
                    self.enemy_bullets.append(self.make_enemy_bullet(
                        e["x"], e["y"] + e["r"], evx, evy,
                        6, e["color"], 10, kind="DIAMOND"
                    ))

            if math.hypot(e["x"] - p["x"], e["y"] - p["y"]) < e["r"] + 16:
                self.damage_player(15)
                self.spawn_explosion(e["x"], e["y"], [e["color"], "#ffffff"], count=18)
                self.enemies.remove(e)
                continue

            destroyed = False
            for b in self.player_bullets[:]:
                if math.hypot(e["x"] - b["x"], e["y"] - b["y"]) < e["r"] + b["r"] + 2:
                    e["hp"] -= b["dmg"]
                    e["hit_flash"] = 4.0
                    self.spawn_explosion(b["x"], b["y"], [b["color"], "#ffffff"], count=4, speed_scale=0.5)
                    self.player_bullets.remove(b)
                    if e["hp"] <= 0:
                        self.register_enemy_kill(e["score"], e["x"], e["y"], e["color"], elite=e["elite"])
                        self.enemies.remove(e)
                        destroyed = True
                        break
            if destroyed:
                continue

            if e["y"] > self.view_h + 40:
                self.enemies.remove(e)

        if self.boss_active and self.boss:
            b = self.boss
            b["angle"] += 0.045 * dt
            b["hit_flash"] = max(0.0, b["hit_flash"] - dt)
            b_ratio = b["hp"] / b["max_hp"]
            if (b["summons"] == 0 and b_ratio < 0.66) or (b["summons"] == 1 and b_ratio < 0.33):
                self.summon_escorts(b)

            if b["y"] < b["target_y"]:
                b["y"] += 1.65 * dt
            else:
                b["x"] += b["vx"] * dt * (1.3 if b["hp"] < b["max_hp"] * 0.5 else 1.0)
                if b["x"] - b["r"] < 55:
                    b["x"] = 55 + b["r"]
                    b["vx"] *= -1
                elif b["x"] + b["r"] > self.view_w - 55:
                    b["x"] = self.view_w - 55 - b["r"]
                    b["vx"] *= -1

                b["attack_timer"] -= dt * (1.45 if b["hp"] < b["max_hp"] * 0.4 else 1.0)
                if b["attack_timer"] <= 0:
                    self.fire_boss_pattern(b)

            if math.hypot(b["x"] - p["x"], b["y"] - p["y"]) < b["r"] + 16:
                self.damage_player(18)

            for pb in self.player_bullets[:]:
                if math.hypot(b["x"] - pb["x"], b["y"] - pb["y"]) < b["r"] + pb["r"] + 2:
                    b["hp"] -= pb["dmg"]
                    b["hit_flash"] = 3.0
                    self.spawn_explosion(pb["x"], pb["y"], [pb["color"], "#ffffff"], count=4, speed_scale=0.5)
                    self.player_bullets.remove(pb)

                    if b["hp"] <= 0:
                        self.defeat_boss()
                        break

        for eb in self.enemy_bullets[:]:
            eb["x"] += eb["vx"] * dt
            eb["y"] += eb["vy"] * dt
            eb["spin"] += 0.16 * dt

            if self.frame_count % 4 == 0 and len(self.particles) < 260:
                self.particles.append({
                    "x": eb["x"],
                    "y": eb["y"],
                    "vx": -eb["vx"] * 0.1,
                    "vy": -eb["vy"] * 0.1,
                    "r": eb["r"] * 0.52,
                    "color": eb["color"],
                    "life": 8.0,
                    "max_life": 8.0,
                })

            if math.hypot(eb["x"] - p["x"], eb["y"] - p["y"]) < eb["r"] + 11:
                self.damage_player(eb["dmg"])
                self.enemy_bullets.remove(eb)
                continue
            if eb["y"] > self.view_h + 20 or eb["y"] < HUD_HEIGHT - 20 or eb["x"] < -20 or eb["x"] > self.view_w + 20:
                self.enemy_bullets.remove(eb)

        for pu in self.powerups[:]:
            pu["y"] += pu["vy"] * dt
            pu["pulse"] += 0.14 * dt
            if math.hypot(pu["x"] - p["x"], pu["y"] - p["y"]) < pu["r"] + 24:
                self.apply_powerup(pu)
                self.powerups.remove(pu)
                continue
            if pu["y"] > self.view_h + 30:
                self.powerups.remove(pu)

        self.update_effects(dt)

    def update_effects(self, dt):
        self.hit_flash = max(0.0, self.hit_flash - dt)
        alive = []
        for pt in self.particles:
            pt["x"] += pt["vx"] * dt
            pt["y"] += pt["vy"] * dt
            pt["life"] -= dt
            if pt["life"] > 0:
                alive.append(pt)
        self.particles = alive
        texts = []
        for ft in self.floating_texts:
            ft["y"] -= 0.9 * dt
            ft["life"] -= dt
            if ft["life"] > 0:
                texts.append(ft)
        self.floating_texts = texts

    def fire_boss_pattern(self, b):
        p = self.player
        style = b["style"]
        spd_bonus = min(1.9, (self.phase - 1) * 0.15)
        b["volley_toggle"] = 1 - b.get("volley_toggle", 0)

        if style == 0:
            b["attack_timer"] = max(44.0, 62.0 - self.phase * 1.5)
            for i in range(-2, 3):
                ang = math.pi / 2 + i * 0.22
                self.enemy_bullets.append(self.make_enemy_bullet(
                    b["x"], b["y"] + 35,
                    math.cos(ang) * (3.8 + spd_bonus), math.sin(ang) * (3.8 + spd_bonus),
                    8, "#ff2a5f", 12, kind="DIAMOND"
                ))
        elif style == 1:
            b["attack_timer"] = max(40.0, 56.0 - self.phase * 1.4)
            for i in range(6):
                ang = b["angle"] * 1.6 + (i * math.pi / 3)
                self.enemy_bullets.append(self.make_enemy_bullet(
                    b["x"], b["y"],
                    math.cos(ang) * (3.6 + spd_bonus), math.sin(ang) * (3.6 + spd_bonus),
                    8, "#e879f9", 12, kind="ORB"
                ))
        elif style == 2:
            b["attack_timer"] = max(42.0, 58.0 - self.phase * 1.4)
            base_ang = math.atan2(p["y"] - b["y"], p["x"] - b["x"])
            for offset in (-0.20, 0.0, 0.20):
                ang = base_ang + offset
                self.enemy_bullets.append(self.make_enemy_bullet(
                    b["x"], b["y"] + 30,
                    math.cos(ang) * (4.3 + spd_bonus), math.sin(ang) * (4.3 + spd_bonus),
                    8, "#ff9e00", 12, kind="DART"
                ))
        elif style == 3:
            b["attack_timer"] = max(42.0, 58.0 - self.phase * 1.4)
            for side in (-1, 1):
                px = b["x"] + side * (b["r"] * 0.92)
                for sp in (-0.16, 0.16):
                    ang = math.pi / 2 + sp
                    self.enemy_bullets.append(self.make_enemy_bullet(
                        px, b["y"] + 22,
                        math.cos(ang) * (3.7 + spd_bonus), math.sin(ang) * (3.7 + spd_bonus),
                        7, "#5eead4", 12, kind="DIAMOND"
                    ))
            aim = math.atan2(p["y"] - b["y"], p["x"] - b["x"])
            self.enemy_bullets.append(self.make_enemy_bullet(
                b["x"], b["y"] + 32,
                math.cos(aim) * (4.1 + spd_bonus), math.sin(aim) * (4.1 + spd_bonus),
                9, "#2dd4bf", 12, kind="ORB"
            ))
        elif style == 4:
            b["attack_timer"] = max(44.0, 60.0 - self.phase * 1.4)
            for i in range(-3, 4):
                ang = math.pi / 2 + i * 0.19
                self.enemy_bullets.append(self.make_enemy_bullet(
                    b["x"], b["y"] + 28,
                    math.cos(ang) * (3.8 + spd_bonus), math.sin(ang) * (3.8 + spd_bonus),
                    8, "#7dd3fc", 12, kind="DART"
                ))
        else:
            b["attack_timer"] = max(40.0, 56.0 - self.phase * 1.4)
            for arm in range(5):
                ang = b["angle"] * 1.8 + arm * (2.0 * math.pi / 5)
                self.enemy_bullets.append(self.make_enemy_bullet(
                    b["x"], b["y"],
                    math.cos(ang) * (3.7 + spd_bonus), math.sin(ang) * (3.7 + spd_bonus),
                    8, "#f472b6", 12, kind="ORB"
                ))
            aim_ang = math.atan2(p["y"] - b["y"], p["x"] - b["x"])
            self.enemy_bullets.append(self.make_enemy_bullet(
                b["x"], b["y"] + 26,
                math.cos(aim_ang) * (4.4 + spd_bonus), math.sin(aim_ang) * (4.4 + spd_bonus),
                8, "#fbcfe8", 12, kind="DART"
            ))

        if b["hp"] < b["max_hp"] * 0.5:
            aim = math.atan2(p["y"] - b["y"], p["x"] - b["x"])
            for off in (-0.14, 0.14):
                self.enemy_bullets.append(self.make_enemy_bullet(
                    b["x"], b["y"] + 30,
                    math.cos(aim + off) * (4.6 + spd_bonus), math.sin(aim + off) * (4.6 + spd_bonus),
                    7, b["accent"], 12, kind="DART"
                ))
        b["attack_timer"] = max(26.0, b["attack_timer"] / self.diff["fire"])

    def defeat_boss(self):
        b = self.boss
        gained = self.add_score(1000 * self.phase)
        self.sfx.play("boss_boom")
        self.spawn_explosion(b["x"], b["y"], [b["color"], b["accent"], "#ffffff"], count=55, speed_scale=1.7)
        self.trigger_shake(16.0, 5.5)
        self.maybe_drop_powerup(b["x"], b["y"], guaranteed=True)

        self.heal_player(12)
        self.spawn_floating_text(b["x"], b["y"], f"BOSS DEFEATED! +{gained:,} & +12 HP", "#facc15")

        self.boss_active = False
        self.boss = None
        self.enemy_bullets.clear()
        self.phase += 1
        self.kills_in_phase = 0
        self.kills_needed_for_boss = 12 + (self.phase - 1) * 3
        self.phase_banner_timer = 110.0

    # ------------------------------------------------------------------------
    # RENDERING
    # ------------------------------------------------------------------------
    # ---- UI toolkit -------------------------------------------------------
    @staticmethod
    def _rgb(color):
        c = color.lstrip("#")
        return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)

    def mix(self, c1, c2, t):
        t = max(0.0, min(1.0, t))
        a = self._rgb(c1)
        b = self._rgb(c2)
        return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

    def in_rect(self, x, y, rect):
        return rect[0] <= x <= rect[2] and rect[1] <= y <= rect[3]

    def is_hover(self, rect):
        return self.mouse_active and self.in_rect(self.mouse_x, self.mouse_y, rect)

    def chamfer(self, x1, y1, x2, y2, cut=8):
        c = min(cut, (x2 - x1) / 2.0, (y2 - y1) / 2.0)
        return [x1 + c, y1, x2 - c, y1, x2, y1 + c, x2, y2 - c,
                x2 - c, y2, x1 + c, y2, x1, y2 - c, x1, y1 + c]

    def draw_panel(self, x1, y1, x2, y2, fill="#0b1020", outline="#1e293b", cut=8, width=2):
        self.canvas.create_polygon(self.chamfer(x1, y1, x2, y2, cut), fill=fill, outline=outline, width=width)

    def draw_text(self, x, y, text, color="#f8fafc", size=10, anchor="center", shadow=True):
        font = ("Consolas", size, "bold")
        if shadow:
            self.canvas.create_text(x + 1, y + 1, text=text, fill="#02040a", font=font, anchor=anchor)
        self.canvas.create_text(x, y, text=text, fill=color, font=font, anchor=anchor)

    def draw_bar(self, x1, y1, x2, y2, ratio, color, back="#0f172a", border="#334155", segments=0):
        ratio = max(0.0, min(1.0, ratio))
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=back, outline=border)
        fw = int((x2 - x1 - 2) * ratio)
        if fw > 0:
            self.canvas.create_rectangle(x1 + 1, y1 + 1, x1 + 1 + fw, y2 - 1, fill=color, outline="")
            self.canvas.create_rectangle(x1 + 1, y1 + 1, x1 + 1 + fw, y1 + 1 + max(1, (y2 - y1) // 4),
                                         fill=self.mix(color, "#ffffff", 0.35), outline="")
        for i in range(1, segments):
            sx = x1 + (x2 - x1) * i / segments
            self.canvas.create_line(sx, y1 + 1, sx, y2 - 1, fill=back)

    def draw_button(self, rect, label, base, text_color="#ffffff", size=11, selected=False):
        x1, y1, x2, y2 = rect
        hover = self.is_hover(rect)
        fill = self.mix("#0b1020", base, 0.5 if selected else (0.28 if hover else 0.10))
        outline = self.mix(base, "#ffffff", 0.35) if hover else base
        self.draw_panel(x1, y1, x2, y2, fill=fill, outline=outline, cut=9,
                        width=2.5 if (selected or hover) else 1.5)
        self.draw_text((x1 + x2) / 2, (y1 + y2) / 2, label, text_color, size)

    def draw_edge_glow(self, color, strength):
        if strength <= 0.02:
            return
        bg = MAPS[self.selected_map_id]["bg"]
        w, h = self.view_w, self.view_h
        for i in range(6):
            col = self.mix(bg, color, strength * (1.0 - i / 6.0))
            o = 2 + i * 4
            self.canvas.create_rectangle(o, o, w - o, h - o, outline=col, width=4)

    def _draw_star_glint(self, cx, cy, r_outer, r_inner, fill="#facc15"):
        pts = []
        for i in range(8):
            ang = i * (math.pi / 4)
            rad = r_outer if i % 2 == 0 else r_inner
            pts.extend([cx + math.cos(ang) * rad, cy + math.sin(ang) * rad])
        self.canvas.create_polygon(pts, fill=fill, outline="#ffffff", width=1)

    def draw_title_emblem(self, cx, y):
        pulse = math.sin(self.frame_count * 0.08)

        # Twin orbital arcs framing the emblem cleanly above the subtitle band
        self.canvas.create_arc(
            cx - 295, y - 30, cx + 295, y + 18,
            start=175, extent=190, style="arc", outline="#1e3a8a", width=2
        )
        self.canvas.create_arc(
            cx - 278, y - 24, cx + 278, y + 14,
            start=18, extent=144, style="arc", outline="#38bdf8", width=1.5
        )

        # Side star glints positioned outside the letter span
        self._draw_star_glint(cx - 246, y - 4, 10.5 + pulse * 1.4, 3.2, "#facc15")
        self._draw_star_glint(cx + 246, y - 4, 10.5 - pulse * 1.4, 3.2, "#38bdf8")

        # Styled letter-by-letter title with single crisp shadow + cyan/gold motif
        title_str = GAME_TITLE
        char_spacing = 34.0
        total_w = (len(title_str) - 1) * char_spacing
        start_x = cx - total_w / 2.0
        palette = [
            "#7dd3fc", "#38bdf8", "#fde047", "#facc15", "#38bdf8",
            "#7dd3fc", "#fde047", "#facc15", "#38bdf8", "#7dd3fc",
        ]

        for idx, ch in enumerate(title_str):
            lx = start_x + idx * char_spacing
            ly = y - 5 + math.sin(self.frame_count * 0.07 + idx * 0.55) * 1.6
            col = palette[idx % len(palette)]

            self.canvas.create_text(
                lx + 2.5, ly + 2.5,
                text=ch, fill="#090d1c", font=("Consolas", 31, "bold"), anchor="center"
            )
            self.canvas.create_text(
                lx, ly,
                text=ch, fill=col, font=("Consolas", 31, "bold"), anchor="center"
            )

        # Framed callsign ribbon dynamically placed outside the measured text box
        sub_y = y + 32
        sub_id = self.canvas.create_text(
            cx, sub_y,
            text=f"{GAME_SUBTITLE}  •  BEST: {self.high_score:,}  •  {len(MAPS)} SECTORS",
            fill="#e2e8f0", font=("Consolas", 9, "bold"), anchor="center"
        )
        bbox = self.canvas.bbox(sub_id)
        if bbox:
            pad = 12
            line_span = 70
            left_end = bbox[0] - pad
            right_start = bbox[2] + pad
            self.canvas.create_line(left_end - line_span, sub_y, left_end, sub_y, fill="#facc15", width=2)
            self.canvas.create_line(right_start, sub_y, right_start + line_span, sub_y, fill="#38bdf8", width=2)

    def draw_player_bullet(self, b, ox=0, oy=0):
        x, y = b["x"] + ox, b["y"] + oy
        w, h = b["w"], b["h"]
        self.canvas.create_rectangle(
            x - w / 2, y - h / 2,
            x + w / 2, y + h / 2,
            fill=b["color"], outline="#ffffff", width=1
        )
        self.canvas.create_line(x, y - h * 0.35, x, y + h * 0.35, fill="#ffffff", width=1.5)

    def draw_enemy_bullet(self, eb, ox=0, oy=0):
        x, y, r = eb["x"] + ox, eb["y"] + oy, eb["r"]
        kind = eb.get("kind", "ORB")
        col = eb["color"]

        if kind == "DIAMOND":
            ang = eb["spin"]
            pts = []
            for i in range(4):
                a = ang + i * (math.pi / 2)
                pts.extend([x + math.cos(a) * r * 1.25, y + math.sin(a) * r * 1.25])
            self.canvas.create_polygon(pts, fill=col, outline="#ffffff", width=1.5)
            self.canvas.create_oval(x - r * 0.4, y - r * 0.4, x + r * 0.4, y + r * 0.4, fill="#090d1c", outline="")
        elif kind == "DART":
            ang = math.atan2(eb["vy"], eb["vx"])
            tip_x = x + math.cos(ang) * r * 1.5
            tip_y = y + math.sin(ang) * r * 1.5
            left_x = x + math.cos(ang + 2.35) * r * 1.15
            left_y = y + math.sin(ang + 2.35) * r * 1.15
            right_x = x + math.cos(ang - 2.35) * r * 1.15
            right_y = y + math.sin(ang - 2.35) * r * 1.15
            self.canvas.create_polygon(
                tip_x, tip_y, left_x, left_y, x, y, right_x, right_y,
                fill=col, outline="#ffffff", width=1.5
            )
        else:
            self.canvas.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="#ffffff", width=1.5)
            self.canvas.create_oval(x - r * 0.48, y - r * 0.48, x + r * 0.48, y + r * 0.48, fill="#090d1c", outline="")

    def draw_player(self, ox=0, oy=0):
        p = self.player
        if p["invuln_timer"] > 0 and (self.frame_count % 4 < 2):
            return

        x, y = p["x"] + ox, p["y"] + oy
        tilt = p["tilt"]

        if p["heal_pulse"] > 0:
            hr = 26 + (14.0 - p["heal_pulse"]) * 1.1
            self.canvas.create_oval(x - hr, y - hr, x + hr, y + hr, outline="#4ade80", width=2)

        flame_len = 11 + 5 * math.sin(self.frame_count * 0.65)
        for side in (-8, 8):
            fx = x + side + tilt * 0.35
            fy = y + 16
            self.canvas.create_polygon(
                fx - 4, fy,
                fx + 4, fy,
                fx, fy + flame_len,
                fill="#38bdf8", outline="#e0f2fe", width=1
            )
            self.canvas.create_oval(fx - 2.5, fy - 2, fx + 2.5, fy + 3, fill="#facc15", outline="")

        canard_pts = [
            x, y - 22,
            x - 17 + tilt * 0.65, y - 3,
            x - 7 + tilt * 0.4, y - 6,
            x + 7 + tilt * 0.4, y - 6,
            x + 17 + tilt * 0.65, y - 3,
        ]
        self.canvas.create_polygon(canard_pts, fill="#0284c7", outline="#bae6fd", width=1.5)

        wing_pts = [
            x, y - 26,
            x - 32 + tilt, y + 19,
            x - 16 + tilt * 0.6, y + 14,
            x - 10 + tilt * 0.4, y + 11,
            x + 10 + tilt * 0.4, y + 11,
            x + 16 + tilt * 0.6, y + 14,
            x + 32 + tilt, y + 19,
        ]
        self.canvas.create_polygon(wing_pts, fill="#0369a1", outline="#7dd3fc", width=2)

        self.canvas.create_line(x - 7, y - 3, x - 22 + tilt * 0.72, y + 15, fill="#38bdf8", width=2)
        self.canvas.create_line(x + 7, y - 3, x + 22 + tilt * 0.72, y + 15, fill="#38bdf8", width=2)

        body_pts = [
            x, y - 35,
            x - 10 + tilt * 0.4, y + 15,
            x, y + 11,
            x + 10 + tilt * 0.4, y + 15,
        ]
        self.canvas.create_polygon(body_pts, fill="#f8fafc", outline="#38bdf8", width=2)

        cx = x + tilt * 0.3
        self.canvas.create_oval(cx - 4.5, y - 15, cx + 4.5, y + 3, fill="#0f172a", outline="#38bdf8", width=1.5)
        self.canvas.create_oval(cx - 2, y - 12, cx + 1, y - 5, fill="#7dd3fc", outline="")

        for side in (-26, 26):
            wx = x + side + tilt
            self.canvas.create_rectangle(wx - 2.5, y + 1, wx + 2.5, y + 17, fill="#f43f5e", outline="#fda4af", width=1)
            self.canvas.create_oval(wx - 2, y - 1, wx + 2, y + 3, fill="#fef08a", outline="")

        if p["shield"] > 0:
            r = 36 + math.sin(self.frame_count * 0.2) * 2
            self.canvas.create_oval(x - r, y - r, x + r, y + r, outline="#2dd4bf", width=2)
            rot = (self.frame_count * 2.5) % 360
            self.canvas.create_arc(
                x - r - 3, y - r - 3, x + r + 3, y + r + 3,
                start=rot, extent=55, style="arc", outline="#99f6e4", width=2
            )
            self.canvas.create_arc(
                x - r - 3, y - r - 3, x + r + 3, y + r + 3,
                start=rot + 180, extent=55, style="arc", outline="#99f6e4", width=2
            )

    def draw_enemy(self, e, ox=0, oy=0):
        x, y, r = e["x"] + ox, e["y"] + oy, e["r"]
        col = "#ffffff" if e["hit_flash"] > 0 else e["color"]

        if e["type"] == "SCOUT":
            pts = [
                x, y + r * 1.1,
                x - r, y - r * 0.72,
                x - r * 0.35, y - r * 0.25,
                x, y - r * 0.88,
                x + r * 0.35, y - r * 0.25,
                x + r, y - r * 0.72,
            ]
            self.canvas.create_polygon(pts, fill=col, outline="#ffe4e6", width=1.5)
            self.canvas.create_oval(x - 4.5, y - 3, x + 4.5, y + 5, fill="#0f172a", outline="#fecdd3", width=1)
        elif e["type"] == "ZIGZAG":
            pts = [x, y + r * 1.05, x - r * 1.08, y, x, y - r, x + r * 1.08, y]
            self.canvas.create_polygon(pts, fill=col, outline="#fef3c7", width=1.5)
            self.canvas.create_polygon(
                x, y + r * 0.45, x - r * 0.45, y, x, y - r * 0.45, x + r * 0.45, y,
                fill="#1e293b", outline="#fde68a", width=1
            )
        elif e["type"] == "INTERCEPTOR":
            pts = [
                x, y + r * 1.18,
                x - r * 0.98, y - r * 0.85,
                x - r * 0.35, y - r * 0.35,
                x, y - r * 0.98,
                x + r * 0.35, y - r * 0.35,
                x + r * 0.98, y - r * 0.85,
            ]
            self.canvas.create_polygon(pts, fill=col, outline="#f3e8ff", width=1.5)
            self.canvas.create_line(x - r * 0.55, y - r * 0.1, x + r * 0.55, y - r * 0.1, fill="#f5d0fe", width=2)
        elif e["type"] == "TANK":
            self.canvas.create_rectangle(x - r, y - r * 0.78, x + r, y + r * 0.78, fill=col, outline="#ffedd5", width=2)
            self.canvas.create_rectangle(x - r * 1.18, y - r * 0.35, x - r, y + r * 0.45, fill="#7c2d12", outline="#fdba74", width=1.5)
            self.canvas.create_rectangle(x + r, y - r * 0.35, x + r * 1.18, y + r * 0.45, fill="#7c2d12", outline="#fdba74", width=1.5)
            self.canvas.create_oval(x - r * 0.45, y - r * 0.45, x + r * 0.45, y + r * 0.45, fill="#1e1b4b", outline="#fdba74", width=1.5)
            self.canvas.create_oval(x - r * 0.18, y - r * 0.18, x + r * 0.18, y + r * 0.18, fill="#fb923c", outline="")
        elif e["type"] == "KAMIKAZE":
            pl = self.player
            if e["mode"] == 1:
                blink = (self.frame_count % 6) < 3
                self.canvas.create_line(x, y, pl["x"] + ox, pl["y"] + oy,
                                        fill="#f43f5e" if blink else "#7f1d1d", dash=(5, 5), width=2)
            ang = math.atan2(e["vy"], e["vx"]) if e["mode"] == 2 else math.pi / 2
            pts = [
                x + math.cos(ang) * r * 1.35, y + math.sin(ang) * r * 1.35,
                x + math.cos(ang + 2.5) * r * 1.1, y + math.sin(ang + 2.5) * r * 1.1,
                x - math.cos(ang) * r * 0.35, y - math.sin(ang) * r * 0.35,
                x + math.cos(ang - 2.5) * r * 1.1, y + math.sin(ang - 2.5) * r * 1.1,
            ]
            self.canvas.create_polygon(pts, fill=col, outline="#fecaca", width=1.5)
            self.canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill="#450a0a", outline="#fca5a5", width=1)
            if e["mode"] == 2:
                self.canvas.create_line(x, y, x - e["vx"] * 3, y - e["vy"] * 3, fill="#fb923c", width=3)
        elif e["type"] == "BOMBER":
            pts = []
            for i in range(8):
                a = math.pi / 8 + i * (math.pi / 4)
                pts.extend([x + math.cos(a) * r, y + math.sin(a) * r])
            self.canvas.create_polygon(pts, fill=col, outline="#ecfccb", width=2)
            self.canvas.create_oval(x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55, fill="#1a2e05", outline="#d9f99d", width=1.5)
            for i in range(4):
                a = e["age"] * 2.0 + i * (math.pi / 2)
                px_, py_ = x + math.cos(a) * r * 0.78, y + math.sin(a) * r * 0.78
                self.canvas.create_oval(px_ - 2.5, py_ - 2.5, px_ + 2.5, py_ + 2.5, fill="#d9f99d", outline="")
            if e["fire_cd"] < 14:
                gr = r * 1.3
                self.canvas.create_oval(x - gr, y - gr, x + gr, y + gr, outline="#ecfccb", width=2)
        else:
            pts = [x, y + r * 1.28, x - r * 0.78, y - r * 0.82, x, y - r * 0.45, x + r * 0.78, y - r * 0.82]
            self.canvas.create_polygon(pts, fill=col, outline="#ccfbf1", width=1.5)
            self.canvas.create_oval(x - 4.5, y - 5, x + 4.5, y + 3, fill="#042f2e", outline="#5eead4", width=1)

        if e["elite"]:
            gr = r * 1.45 + math.sin(self.frame_count * 0.2) * 2
            self.canvas.create_oval(x - gr, y - gr, x + gr, y + gr, outline="#facc15", width=2, dash=(6, 4))

        if e["hp"] < e["max_hp"] or e["elite"]:
            bw = r * 1.6
            ratio = max(0, e["hp"] / e["max_hp"])
            self.canvas.create_rectangle(x - bw / 2, y - r - 9, x + bw / 2, y - r - 5, fill="#1e293b", outline="")
            self.canvas.create_rectangle(x - bw / 2, y - r - 9, x - bw / 2 + bw * ratio, y - r - 5, fill="#4ade80", outline="")

    def draw_boss(self, ox=0, oy=0):
        b = self.boss
        if not b:
            return
        x, y, r = b["x"] + ox, b["y"] + oy, b["r"]
        col = "#ffffff" if b["hit_flash"] > 0 else b["color"]
        style = b["style"]

        if style == 0:
            # Iron Dreadnought: twin rail-cannons, armored prow, crimson reactor
            for side in (-1, 1):
                px = x + side * r * 1.05
                self.canvas.create_rectangle(px - 7, y - 16, px + 7, y + 44, fill="#3b0712", outline=b["accent"], width=2)
                self.canvas.create_line(px, y + 20, px, y + 48, fill="#fda4af", width=2)
            pts = [
                x, y + r * 1.18,
                x - r * 1.22, y + r * 0.15,
                x - r * 0.85, y - r * 0.92,
                x - r * 0.3, y - r * 0.55,
                x, y - r * 1.05,
                x + r * 0.3, y - r * 0.55,
                x + r * 0.85, y - r * 0.92,
                x + r * 1.22, y + r * 0.15,
            ]
            self.canvas.create_polygon(pts, fill=col, outline=b["accent"], width=3)
            self.canvas.create_oval(x - 22, y - 22, x + 22, y + 22, fill="#0f172a", outline=b["accent"], width=2)
            self.canvas.create_oval(x - 9, y - 9, x + 9, y + 9, fill="#fda4af", outline="")

        elif style == 1:
            # Vortex Core: rotating containment ring + 4 orbiting prism shards
            ring_r = r * 1.08
            self.canvas.create_oval(x - ring_r, y - ring_r, x + ring_r, y + ring_r, outline="#c084fc", width=2)
            for i in range(4):
                ang = b["angle"] + i * (math.pi / 2)
                nx = x + math.cos(ang) * ring_r
                ny = y + math.sin(ang) * ring_r
                self.canvas.create_polygon(
                    nx, ny - 11, nx + 11, ny, nx, ny + 11, nx - 11, ny,
                    fill="#3b0764", outline="#f5d0fe", width=2
                )
            self.canvas.create_oval(x - r * 0.76, y - r * 0.76, x + r * 0.76, y + r * 0.76, fill=col, outline=b["accent"], width=3)
            inner = r * 0.42
            self.canvas.create_oval(x - inner, y - inner, x + inner, y + inner, fill="#1e1b4b", outline="#38bdf8", width=2)
            self.canvas.create_oval(x - 9, y - 9, x + 9, y + 9, fill="#e879f9", outline="")

        elif style == 2:
            # Solar Overlord: double-offset corona spikes + solar halo
            halo = r * 1.15 + math.sin(self.frame_count * 0.14) * 3
            self.canvas.create_oval(x - halo, y - halo, x + halo, y + halo, outline="#fb923c", width=2)
            pts = []
            for i in range(12):
                ang = b["angle"] * 0.45 + i * (math.pi / 6)
                rad = r * 1.12 if i % 2 == 0 else r * 0.56
                pts.extend([x + math.cos(ang) * rad, y + math.sin(ang) * rad])
            self.canvas.create_polygon(pts, fill=col, outline=b["accent"], width=3)
            self.canvas.create_oval(x - 24, y - 24, x + 24, y + 24, fill="#451a03", outline="#fef08a", width=2)
            self.canvas.create_oval(x - 10, y - 10, x + 10, y + 10, fill="#fef08a", outline="")

        elif style == 3:
            # Aegis Bastion: angular bunker wings + twin shield pods + hex hull
            for side in (-1, 1):
                wx = x + side * (r * 1.02)
                self.canvas.create_polygon(
                    wx - 18 * side, y - 34,
                    wx + 12 * side, y - 16,
                    wx + 12 * side, y + 24,
                    wx - 18 * side, y + 36,
                    fill="#134e4a", outline="#99f6e4", width=2
                )
                self.canvas.create_oval(wx - 7, y + 26, wx + 7, y + 40, fill="#5eead4", outline="#ffffff", width=1)
            hex_pts = []
            for i in range(6):
                ang = math.pi / 6 + i * (math.pi / 3)
                hex_pts.extend([x + math.cos(ang) * r * 0.94, y + math.sin(ang) * r * 0.94])
            self.canvas.create_polygon(hex_pts, fill=col, outline=b["accent"], width=3)
            self.canvas.create_rectangle(x - 20, y - 14, x + 20, y + 14, fill="#042f2e", outline="#5eead4", width=2)
            self.canvas.create_oval(x - 8, y - 8, x + 8, y + 8, fill="#ccfbf1", outline="")

        elif style == 4:
            # Cryo Leviathan: swept icicle wings + dorsal crystal spires
            fin_pts = [
                x, y + r * 1.24,
                x - r * 1.38, y - r * 0.15,
                x - r * 0.85, y - r * 0.65,
                x - r * 0.35, y - r * 1.12,
                x, y - r * 0.55,
                x + r * 0.35, y - r * 1.12,
                x + r * 0.85, y - r * 0.65,
                x + r * 1.38, y - r * 0.15,
            ]
            self.canvas.create_polygon(fin_pts, fill=col, outline=b["accent"], width=3)
            self.canvas.create_polygon(
                x, y + r * 0.48, x - r * 0.48, y, x, y - r * 0.48, x + r * 0.48, y,
                fill="#082f49", outline="#e0f2fe", width=2
            )
            self.canvas.create_oval(x - 8, y - 8, x + 8, y + 8, fill="#bae6fd", outline="")

        else:
            # Void Sovereign: orbiting rift diamonds + asymmetrical crown silhouette
            for i in range(6):
                ang = -b["angle"] * 1.4 + i * (math.pi / 3)
                bx = x + math.cos(ang) * (r * 1.06)
                by = y + math.sin(ang) * (r * 1.06)
                self.canvas.create_polygon(
                    bx, by - 11, bx + 11, by, bx, by + 11, bx - 11, by,
                    fill="#831843", outline="#fbcfe8", width=2
                )
            crown_pts = [
                x - r * 0.92, y + r * 0.45,
                x - r * 1.05, y - r * 0.72,
                x - r * 0.46, y - r * 0.25,
                x, y - r * 1.08,
                x + r * 0.46, y - r * 0.25,
                x + r * 1.05, y - r * 0.72,
                x + r * 0.92, y + r * 0.45,
                x, y + r * 0.95,
            ]
            self.canvas.create_polygon(crown_pts, fill=col, outline=b["accent"], width=3)
            self.canvas.create_oval(x - 18, y - 18, x + 18, y + 18, fill="#500724", outline="#f9a8d4", width=2)
            self.canvas.create_oval(x - 8, y - 8, x + 8, y + 8, fill="#fdf2f8", outline="")

    def draw_hud(self):
        w = self.view_w
        pl = self.player
        map_cfg = MAPS[self.selected_map_id]
        acc = map_cfg["accent"]
        bg = map_cfg["bg"]
        diff = self.diff

        self.canvas.create_rectangle(0, 0, w, HUD_HEIGHT, fill="#080b18", outline="")
        self.canvas.create_rectangle(0, 0, w, 3, fill=self.mix("#080b18", acc, 0.8), outline="")
        self.canvas.create_line(0, HUD_HEIGHT, w, HUD_HEIGHT, fill="#1e293b", width=2)

        # hull + shield
        hp_ratio = max(0.0, pl["hp"] / pl["max_hp"])
        hp_col = "#4ade80" if hp_ratio > 0.55 else ("#facc15" if hp_ratio > 0.28 else "#f43f5e")
        self.draw_text(14, 20, "HULL", "#94a3b8", 9, "w", False)
        self.draw_bar(56, 14, 170, 26, hp_ratio, hp_col, segments=10)
        self.draw_text(176, 20, f"{int(pl['hp'])}/{int(pl['max_hp'])}", hp_col, 9, "w", False)
        self.draw_text(14, 42, "SHLD", "#94a3b8", 9, "w", False)
        self.draw_bar(56, 36, 170, 48, pl["shield"] / pl["max_shield"], "#2dd4bf", segments=5)
        self.draw_text(176, 42, f"{int(pl['shield'])}", "#2dd4bf", 9, "w", False)

        # weapon pips + siphon meter
        wcol = ["#38bdf8", "#60a5fa", "#c084fc", "#f43f5e"][pl["weapon_level"] - 1]
        self.draw_text(232, 20, "WPN", "#94a3b8", 9, "w", False)
        for i in range(4):
            px = 264 + i * 15
            on = i < pl["weapon_level"]
            self.canvas.create_polygon(px, 26, px + 5, 14, px + 10, 26,
                                       fill=wcol if on else "#1e293b", outline=wcol if on else "#334155")
        self.draw_text(232, 42, "SIP", "#94a3b8", 9, "w", False)
        for i in range(10):
            px = 264 + i * 8
            self.canvas.create_rectangle(px, 37, px + 6, 47,
                                         fill="#2dd4bf" if i < self.siphon_kills else "#1e293b", outline="")

        # center: phase + sector
        self.draw_text(w / 2 + 30, 20, f"PHASE {self.phase}", "#facc15", 12)
        self.draw_text(w / 2 + 30, 41, map_cfg["name"], acc, 9)

        # right: difficulty, sfx, score
        self.draw_text(w - 215, 20, diff["name"], diff["color"], 9)
        sfx_on = not self.sfx.muted
        self.draw_text(w - 215, 41, "SFX ON [M]" if sfx_on else "SFX OFF [M]",
                       "#4ade80" if sfx_on else "#f43f5e", 9)
        self.draw_text(w - 16, 20, f"SCORE {self.score:,}", "#f8fafc", 12, "e")
        self.draw_text(w - 16, 41, f"BEST {self.high_score:,}", "#94a3b8", 9, "e")

        # guardian progress strip
        if self.boss_active and self.boss:
            ratio, col = 1.0, self.mix(self.boss["color"], "#ffffff", 0.2 + 0.2 * math.sin(self.frame_count * 0.2))
        else:
            ratio = min(1.0, self.kills_in_phase / float(max(1, self.kills_needed_for_boss)))
            col = acc
            left = max(0, self.kills_needed_for_boss - self.kills_in_phase)
            self.draw_text(w - 16, HUD_HEIGHT + 16, f"GUARDIAN IN {left} KILLS", "#64748b", 8, "e", False)
        self.canvas.create_rectangle(0, HUD_HEIGHT + 1, w, HUD_HEIGHT + 4, fill="#0b1020", outline="")
        self.canvas.create_rectangle(0, HUD_HEIGHT + 1, int(w * ratio), HUD_HEIGHT + 4, fill=col, outline="")

        # buff chips
        chips = []
        if pl["spread_timer"] > 0:
            chips.append(("SPREAD", pl["spread_timer"] / 360.0, "#a855f7"))
        if pl["rapid_timer"] > 0:
            chips.append(("RAPID", pl["rapid_timer"] / 330.0, "#facc15"))
        if pl["shield"] > 0 and pl["hp"] < pl["max_hp"]:
            chips.append(("REGEN", pl["regen_timer"] / 170.0, "#4ade80"))
        for i, (name, ratio_c, ccol) in enumerate(chips):
            cy_ = HUD_HEIGHT + 12 + i * 22
            self.draw_panel(10, cy_, 130, cy_ + 18, fill="#0b1020", outline=ccol, cut=5, width=1.5)
            self.draw_text(18, cy_ + 9, name, ccol, 8, "w", False)
            self.draw_bar(66, cy_ + 5, 124, cy_ + 13, ratio_c, ccol)

        # boss bar
        if self.boss_active and self.boss:
            b = self.boss
            bar_w = min(520, w - 340)
            bx1 = w // 2 - bar_w // 2
            by = HUD_HEIGHT + 26
            self.draw_text(w // 2, HUD_HEIGHT + 14, b["name"], b["accent"], 10)
            self.draw_panel(bx1 - 6, by - 4, bx1 + bar_w + 6, by + 16, fill="#0b1020", outline=b["color"], cut=6, width=1.5)
            self.draw_bar(bx1, by, bx1 + bar_w, by + 12, b["hp"] / b["max_hp"], b["color"])
            for mark in (0.66, 0.33):
                mx_ = bx1 + bar_w * mark
                self.canvas.create_line(mx_, by - 2, mx_, by + 14, fill="#f8fafc", width=1)
            if b["hp"] < b["max_hp"] * 0.5:
                col_e = "#f43f5e" if (self.frame_count // 8) % 2 == 0 else "#fda4af"
                self.draw_text(w // 2, by + 28, "!! ENRAGED !!", col_e, 9)

        if self.unlock_toast_timer > 0:
            self.draw_panel(w // 2 - 230, HUD_HEIGHT + 62, w // 2 + 230, HUD_HEIGHT + 92,
                            fill="#1a1405", outline="#facc15", cut=8)
            self.draw_text(w // 2, HUD_HEIGHT + 77, self.unlock_toast_text, "#facc15", 10)

        # banners
        cy = self.view_h // 2 - 50
        if self.boss_warning_timer > 0:
            t = min(1.0, self.boss_warning_timer / 25.0)
            base = "#f43f5e" if (self.frame_count // 5) % 2 == 0 else "#9f1239"
            c = self.mix(bg, base, t)
            self.canvas.create_rectangle(w // 2 - 260, cy - 6, w // 2 + 260, cy + 2, fill=c, outline="")
            self.draw_text(w // 2, cy + 34, "!! WARNING !!", c, 28)
            self.draw_text(w // 2, cy + 72, "GUARDIAN INBOUND", self.mix(bg, "#fda4af", t), 12)
            self.canvas.create_rectangle(w // 2 - 260, cy + 94, w // 2 + 260, cy + 102, fill=c, outline="")
        elif self.phase_banner_timer > 0:
            t = min(1.0, self.phase_banner_timer / 30.0)
            self.canvas.create_line(w // 2 - 190, cy - 8, w // 2 + 190, cy - 8, fill=self.mix(bg, acc, t), width=2)
            self.draw_text(w // 2, cy + 24, f"PHASE {self.phase}", self.mix(bg, "#f8fafc", t), 28)
            self.draw_text(w // 2, cy + 62, "DEFEAT ENEMY WAVES TO SUMMON GUARDIAN", self.mix(bg, "#94a3b8", t), 11)
            self.canvas.create_line(w // 2 - 190, cy + 84, w // 2 + 190, cy + 84, fill=self.mix(bg, acc, t), width=2)

    def draw_menu(self):
        self.menu_buttons.clear()
        w = self.view_w
        cx = w // 2
        top = max(0, (self.view_h - HEIGHT) // 2)
        pulse = math.sin(self.frame_count * 0.08)

        self.draw_title_emblem(cx, 54 + top)

        hy = 124 + top
        self.draw_text(cx, hy, "SELECT SECTOR", "#e2e8f0", 11)
        self.canvas.create_line(cx - 330, hy, cx - 80, hy, fill="#334155", width=2)
        self.canvas.create_line(cx + 80, hy, cx + 330, hy, fill="#334155", width=2)

        card_w, card_h, cols = 204, 68, 4
        col_gap, row_gap = 214, 78
        start_x = cx - (cols - 1) * col_gap // 2
        start_y = 142 + top

        for idx, m in enumerate(MAPS):
            r_idx, c_idx = divmod(idx, cols)
            mx = start_x + c_idx * col_gap
            y1 = start_y + r_idx * row_gap
            x1, x2, y2 = mx - card_w // 2, mx + card_w // 2, y1 + card_h
            rect = (x1, y1, x2, y2)
            unlocked = self.high_score >= m["unlock_score"]
            selected = self.selected_map_id == m["id"]
            hover = unlocked and self.is_hover(rect)

            if unlocked:
                fill = self.mix(m["nebula"][0], m["accent"], 0.18) if hover else m["nebula"][0]
                outline = "#facc15" if selected else (m["accent"] if hover else self.mix(m["accent"], m["bg"], 0.55))
            else:
                fill, outline = "#0a0e19", "#273244"
            self.draw_panel(x1, y1, x2, y2, fill=fill, outline=outline, cut=9, width=3 if selected else 1.5)

            self.draw_text(x1 + 14, y1 + 17, m["name"], "#f8fafc" if unlocked else "#64748b", 9, "w", False)
            for s_idx, sc in enumerate(m["star_colors"]):
                sx = x2 - 46 + s_idx * 14
                self.canvas.create_oval(sx - 3, y1 + 14, sx + 3, y1 + 20,
                                        fill=sc if unlocked else "#334155", outline="")
            if unlocked:
                self.canvas.create_rectangle(x1 + 1, y1 + 12, x1 + 4, y2 - 12, fill=m["accent"], outline="")
                status = "★ EQUIPPED" if selected else "CLICK TO SELECT"
                self.draw_text(x1 + 14, y1 + 40, status, "#facc15" if selected else m["accent"], 8, "w", False)
                self.draw_text(x2 - 12, y1 + 40, m["style"], self.mix(m["accent"], m["bg"], 0.4), 7, "e", False)
            else:
                self.draw_text(x1 + 14, y1 + 38, "LOCKED", "#f43f5e", 8, "w", False)
                self.draw_text(x2 - 12, y1 + 38, f"{self.high_score:,}/{m['unlock_score']:,}", "#64748b", 7, "e", False)
                self.draw_bar(x1 + 14, y1 + 50, x2 - 14, y1 + 57,
                              self.high_score / float(m["unlock_score"]),
                              self.mix(m["accent"], "#0a0e19", 0.45))
            self.menu_buttons.append({"rect": rect, "action": "SELECT_MAP", "map_id": m["id"]})

        # difficulty selector
        dy = 394 + top
        self.draw_text(cx, dy, "DIFFICULTY  [TAB]", "#e2e8f0", 10)
        bw, bh, gap = 150, 30, 14
        sx0 = cx - (3 * bw + 2 * gap) // 2
        for i, d in enumerate(DIFFICULTIES):
            rect = (sx0 + i * (bw + gap), dy + 14, sx0 + i * (bw + gap) + bw, dy + 14 + bh)
            self.draw_button(rect, d["name"], d["color"], "#f8fafc", 10, selected=(i == self.difficulty_id))
            self.menu_buttons.append({"rect": rect, "action": "SET_DIFF", "diff_id": i})
        d = self.diff
        self.draw_text(cx, dy + 62,
                       f"ENEMY HP x{d['hp']:.2f}  •  FIRE RATE x{d['fire']:.2f}  •  "
                       f"DAMAGE TAKEN x{d['dmg']:.2f}  •  SCORE x{d['score']:.2f}", d["color"], 9)

        # launch
        by1 = 476 + top
        by2 = by1 + 48
        g = 4 + pulse * 2
        self.draw_panel(cx - 170 - g, by1 - g, cx + 170 + g, by2 + g, fill="",
                        outline=self.mix("#0284c7", "#7dd3fc", 0.5 + 0.5 * pulse), cut=12, width=1)
        rect = (cx - 170, by1, cx + 170, by2)
        self.draw_button(rect, "LAUNCH MISSION", "#0ea5e9", "#ffffff", 14, selected=True)
        self.menu_buttons.append({"rect": rect, "action": "START"})

        # utility row
        uy = 540 + top
        m_col = "#f43f5e" if self.sfx.muted else "#4ade80"
        utils = [
            ((cx - 306, uy, cx - 116, uy + 28), "SOUND: MUTED [M]" if self.sfx.muted else "SOUND: ON [M]", m_col, "TOGGLE_MUTE"),
            ((cx - 95, uy, cx + 95, uy + 28), "TEST AUDIO [T]", "#38bdf8", "TEST_SOUND"),
            ((cx + 116, uy, cx + 306, uy + 28), "WINDOWED [F11]" if self.fullscreen else "FULLSCREEN [F11]", "#facc15", "TOGGLE_FULLSCREEN"),
        ]
        for rect, label, col, act in utils:
            self.draw_button(rect, label, col, col, 9)
            self.menu_buttons.append({"rect": rect, "action": act})

        self.draw_text(cx, 588 + top, f"AUDIO ENGINE: {self.sfx.last_status}", "#94a3b8", 9)
        self.draw_text(cx, 612 + top,
                       "CONTROLS:  [MOUSE] OR [WASD / ARROWS] MOVE  •  [P / ESC] PAUSE  •  [F11] FULLSCREEN",
                       "#cbd5e1", 9)
        self.draw_text(cx, 634 + top,
                       f"{PLAYER_MAX_HP} HP  •  HULL HITS DAMAGE YOUR WEAPON  •  ELITES DROP LOOT  •  GUARDIANS CALL REINFORCEMENTS",
                       "#4ade80", 9)

    def draw_overlay_screens(self):
        self.overlay_buttons.clear()
        cx = self.view_w // 2
        cy = self.view_h // 2

        if self.state == "PAUSED":
            self.draw_panel(cx - 230, cy - 110, cx + 230, cy + 110, fill="#080b18", outline="#38bdf8", cut=14, width=2)
            self.draw_text(cx, cy - 70, "MISSION PAUSED", "#f8fafc", 20)
            r1 = (cx - 160, cy - 32, cx + 160, cy + 12)
            r2 = (cx - 160, cy + 24, cx + 160, cy + 64)
            self.draw_button(r1, "RESUME [P]", "#0ea5e9", "#ffffff", 12, selected=True)
            self.draw_button(r2, "QUIT TO MENU [ESC]", "#64748b", "#e2e8f0", 11)
            self.overlay_buttons.append({"rect": r1, "action": "RESUME"})
            self.overlay_buttons.append({"rect": r2, "action": "MENU"})
            self.draw_text(cx, cy + 90, "[F11] FULLSCREEN  •  [M] MUTE", "#94a3b8", 9)

        elif self.state == "GAMEOVER":
            self.draw_panel(cx - 250, cy - 215, cx + 250, cy + 185, fill="#080b18", outline="#f43f5e", cut=16, width=2)
            self.draw_text(cx, cy - 180, "SHIP DESTROYED", "#f43f5e", 26)
            new_best = self.score > self.start_best
            if new_best:
                pc = self.mix("#facc15", "#ffffff", 0.5 + 0.5 * math.sin(self.frame_count * 0.2))
                self.draw_text(cx, cy - 145, "★ NEW HIGH SCORE ★", pc, 12)
            mins, secs = divmod(int(self.play_time), 60)
            rows = [
                (cx - 210, cx - 20, cy - 105, "SCORE", f"{self.score:,}", "#f8fafc"),
                (cx - 210, cx - 20, cy - 70, "BEST", f"{self.high_score:,}", "#facc15"),
                (cx - 210, cx - 20, cy - 35, "PHASE", f"{self.phase}", "#38bdf8"),
                (cx + 20, cx + 210, cy - 105, "KILLS", f"{self.total_kills}", "#f8fafc"),
                (cx + 20, cx + 210, cy - 70, "TIME", f"{mins:02d}:{secs:02d}", "#f8fafc"),
                (cx + 20, cx + 210, cy - 35, "MODE", self.diff["name"], self.diff["color"]),
            ]
            for lx, rx, ry, label, value, col in rows:
                self.draw_text(lx, ry, label, "#94a3b8", 10, "w", False)
                self.draw_text(rx, ry, value, col, 12, "e")
                self.canvas.create_line(lx, ry + 14, rx, ry + 14, fill="#1e293b")
            r1 = (cx - 170, cy + 20, cx + 170, cy + 70)
            r2 = (cx - 170, cy + 86, cx + 170, cy + 132)
            self.draw_button(r1, "PLAY AGAIN [R]", "#0ea5e9", "#ffffff", 13, selected=True)
            self.draw_button(r2, "MAIN MENU [ESC]", "#64748b", "#e2e8f0", 12)
            self.overlay_buttons.append({"rect": r1, "action": "RESTART"})
            self.overlay_buttons.append({"rect": r2, "action": "MENU"})
            self.draw_text(cx, cy + 160, "HARDER DIFFICULTIES EARN MORE SCORE", "#64748b", 9)

    # ------------------------------------------------------------------------
    # MAIN LOOP
    # ------------------------------------------------------------------------
    def game_loop(self):
        if self._closing:
            return
        try:
            self._frame()
        except Exception:
            msg = traceback.format_exc()
            if msg not in self._err_seen:
                self._err_seen.add(msg)
                sys.stderr.write(msg)
        finally:
            if not self._closing:
                self.root.after(TARGET_MS, self.game_loop)

    def _frame(self):
        now = time.perf_counter()
        elapsed_ms = (now - self.last_tick) * 1000.0
        self.last_tick = now
        dt = max(0.25, min(2.0, elapsed_ms / float(TARGET_MS)))

        self.frame_count += 1
        self.canvas.delete("all")
        bg = MAPS[self.selected_map_id]["bg"]

        ox, oy = 0, 0
        if self.state == "PLAYING":
            self.update_background(dt)
            self.update_gameplay(dt)
            if self.shake_timer > 0:
                mag = int(max(1, round(self.shake_intensity)))
                ox = random.randint(-mag, mag)
                oy = random.randint(-mag, mag)
        elif self.state in ("MENU", "GAMEOVER"):
            self.update_background(dt)
            if self.state == "GAMEOVER":
                self.update_effects(dt)

        self.draw_background(ox, oy)

        if self.state == "MENU":
            self.draw_menu()
            return

        for pt in self.particles:
            r = pt["r"] * max(0.0, pt["life"] / pt["max_life"])
            if r > 0.2:
                self.canvas.create_oval(pt["x"] - r + ox, pt["y"] - r + oy,
                                        pt["x"] + r + ox, pt["y"] + r + oy, fill=pt["color"], outline="")

        for pu in self.powerups:
            x, y = pu["x"] + ox, pu["y"] + oy
            pr = pu["r"] + math.sin(pu["pulse"]) * 2.5
            glow = pr + 6 + math.sin(pu["pulse"] * 1.3) * 2
            self.canvas.create_oval(x - glow, y - glow, x + glow, y + glow,
                                    outline=self.mix(bg, pu["color"], 0.45), width=2)
            hexpts = []
            for i in range(6):
                a = math.pi / 6 + i * (math.pi / 3)
                hexpts.extend([x + math.cos(a) * pr, y + math.sin(a) * pr])
            self.canvas.create_polygon(hexpts, fill="#0f172a", outline=pu["color"], width=2.5)
            self.canvas.create_text(x, y, text=pu["label"], fill=pu["color"], font=("Consolas", 11, "bold"))

        for b in self.player_bullets:
            self.draw_player_bullet(b, ox, oy)
        for eb in self.enemy_bullets:
            self.draw_enemy_bullet(eb, ox, oy)
        for e in self.enemies:
            self.draw_enemy(e, ox, oy)
        self.draw_boss(ox, oy)
        if self.state != "GAMEOVER":
            self.draw_player(ox, oy)

        for ft in self.floating_texts:
            col = self.mix(bg, ft["color"], min(1.0, ft["life"] / 16.0))
            self.draw_text(ft["x"] + ox, ft["y"] + oy, ft["text"], col, 10)

        if self.hit_flash > 0:
            self.draw_edge_glow("#f43f5e", self.hit_flash / 14.0 * 0.9)
        elif self.state == "PLAYING" and self.player["hp"] < self.player["max_hp"] * 0.3:
            self.draw_edge_glow("#be123c", 0.25 + 0.2 * math.sin(self.frame_count * 0.15))

        self.draw_hud()
        self.draw_overlay_screens()


# ============================================================================
# ENTRY POINT
# ============================================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = StarwalkerApp(root)
    root.mainloop()