import math
import random
import sys
import json
from pathlib import Path

import pygame

W, H, FLOOR = 960, 540, 470
LEFT, RIGHT, GRAV = 30, 930, 0.6
MAX_HP = 10
SLAM_IFRAMES = 45  # 0.75 seconds at 60 FPS after landing
INTRO, MORPH = 170, 130  # cinematic lengths in frames
REST_CALM, REST_ANGRY = 100, 65  # pause between boss attacks, 60 = 1 second
SOUL_TIME, SOUL_DAMAGE, SOUL_RANGE = 480, 1.5, 1.4  # 480 frames = 8 s
CAST_TIME = {"burst": 0, "soul": 45, "slam": 0}  # frames, 60 = 1 second
CAST_COLOR = {"burst": (100, 240, 255), "soul": (170, 110, 255), "slam": (255, 170, 80)}
PLATFORMS = [pygame.Rect(130, 340, 150, 12), pygame.Rect(680, 340, 150, 12)]


class SoundBank:
    """Procedural sound effects and subtle boss-specific ambient loops."""
    RATE = 22050

    def __init__(self):
        self.enabled = pygame.mixer.get_init() is not None
        self.sounds = {}
        self.ambience = {}
        self.current_ambience = None
        self.last_play = {}
        if not self.enabled:
            return
        pygame.mixer.set_num_channels(32)
        specs = {
            # Player
            "slash": (620, 150, .13, .24), "hit": (190, 65, .12, .42),
            "hurt": (250, 75, .24, .48), "dash": (320, 900, .18, .24),
            "jump": (230, 510, .12, .20), "spark": (760, 1450, .20, .22),
            "spend": (1050, 280, .22, .25), "burst": (210, 48, .30, .38),
            "soul": (260, 1050, .55, .25), "slam": (115, 32, .50, .58),
            "heal": (390, 820, .55, .24), "heal_done": (650, 1320, .34, .24),
            # Boss and enemy actions
            "warning": (430, 300, .25, .18), "boss_attack": (150, 55, .34, .34),
            "boss_roar": (95, 38, .90, .48), "boss_land": (100, 42, .26, .38),
            "boss_step": (125, 70, .12, .20), "boss_hit": (175, 55, .15, .38),
            "player_land": (170, 90, .11, .16), "projectile": (520, 190, .16, .18),
            "projectile_break": (900, 360, .12, .22), "rustle": (640, 280, .22, .13),
            "heavy_impact": (85, 30, .38, .52), "stagger": (260, 70, .62, .42),
            # Environment and UI
            "environment_warning": (310, 210, .42, .24),
            "environment_active": (130, 70, .30, .22),
            "environment_end": (420, 720, .24, .18),
            "thunder": (80, 35, .65, .42), "wind": (260, 110, .40, .18),
            "fire": (180, 75, .32, .25), "phase": (110, 560, .82, .42),
            "victory": (440, 990, .95, .28), "defeat": (230, 48, .85, .30),
            "menu": (500, 700, .09, .13), "pause": (390, 260, .13, .16),
        }
        attack_names = (
            "lunge", "leap", "seeds", "roots", "dive", "rain", "swoop", "orbs",
            "bolt", "tempest", "spiral", "charge", "toss", "stomp", "meteor",
            "magma", "sweep", "lantern", "seal", "palm", "bell"
        )
        for name in attack_names:
            # Different pitch movement makes each boss move recognizable by ear.
            base = 100 + (sum(ord(c) for c in name) % 9) * 35
            specs[f"tell_{name}"] = (base * 2.1, base, .22, .18)
            specs[f"attack_{name}"] = (base * 1.5, max(35, base * .42), .32, .30)
        for name, spec in specs.items():
            self.sounds[name] = self._make(*spec, noisy=name in {
                "hurt", "boss_attack", "boss_roar", "boss_land", "boss_step",
                "projectile_break", "heavy_impact", "environment_active", "thunder", "fire"
            })
        self.ambience = {
            "garden": self._make_ambience((58, 87, 117), .07),
            "storm": self._make_ambience((48, 72, 96), .10),
            "forge": self._make_ambience((42, 63, 84), .09),
        }

    def _make(self, start_hz, end_hz, duration, volume, noisy=False):
        count = int(self.RATE * duration)
        data = bytearray()
        phase = 0.0
        for i in range(count):
            t = i / max(1, count - 1)
            hz = start_hz + (end_hz - start_hz) * t
            phase += 2 * math.pi * hz / self.RATE
            envelope = min(1.0, t * 16) * ((1 - t) ** 1.65)
            wave = math.sin(phase) * .68 + math.sin(phase * 2.03) * .20
            if noisy:
                wave += random.uniform(-.24, .24)
            sample = max(-1.0, min(1.0, wave * envelope * volume))
            data.extend(int(sample * 32767).to_bytes(2, "little", signed=True))
        return pygame.mixer.Sound(buffer=bytes(data))

    def _make_ambience(self, frequencies, volume):
        # Integer-second loop with whole-cycle oscillators to avoid a hard seam.
        count = self.RATE * 3
        data = bytearray()
        for i in range(count):
            t = i / self.RATE
            wave = sum(math.sin(math.tau * hz * t) for hz in frequencies) / len(frequencies)
            slow = .72 + .28 * math.sin(math.tau * t / 3)
            sample = wave * slow * volume
            data.extend(int(sample * 32767).to_bytes(2, "little", signed=True))
        return pygame.mixer.Sound(buffer=bytes(data))

    def play(self, name):
        if not self.enabled or name not in self.sounds:
            return
        # Repeated projectile/step events are rate-limited so effects stay distinct.
        now = pygame.time.get_ticks()
        cooldown = 110 if name in ("projectile", "boss_step", "boss_land") else 0
        if cooldown and now - self.last_play.get(name, -cooldown) < cooldown:
            return
        self.last_play[name] = now
        try:
            self.sounds[name].play()
        except pygame.error:
            pass

    def set_ambience(self, theme):
        if not self.enabled or theme == self.current_ambience:
            return
        self.current_ambience = theme
        channel = pygame.mixer.Channel(0)
        channel.stop()
        if theme in self.ambience:
            channel.set_volume(.42)
            channel.play(self.ambience[theme], loops=-1)


SFX = None

SAVE_FILE = Path(__file__).with_name("rust_gardener_save.json")
ACHIEVEMENTS = {
    "first_bloom": ("First Bloom", "Defeat your first boss."),
    "swift_gardener": ("Swift Gardener", "Defeat a boss in under 120 seconds."),
    "untouched": ("Untouched", "Win a boss fight without taking damage."),
    "phase_breaker": ("Phase Breaker", "Reach the boss's second phase."),
    "veteran": ("Greenhouse Veteran", "Defeat all three bosses at least once."),
    "spark_keeper": ("Spark Keeper", "Fill your spark meter to 9."),
    "no_spark": ("Plain Steel", "Defeat a boss without spending any spark."),
    "low_hp_clear": ("Last Petal", "Defeat a boss with 2 HP or less remaining."),
    "no_healing": ("No Second Chances", "Defeat a boss without using healing."),
    "hard_clear": ("Hardy Gardener", "Defeat a boss in Hard Mode."),
    "hard_no_heal": ("Unmended", "Defeat a boss in Hard Mode without healing."),
    "hard_all_bosses": ("Thorns of Steel", "Defeat all three bosses in Hard Mode."),
    "first_stagger": ("Crack in the Canopy", "Stagger a boss for the first time."),
    "stagger_chain": ("Relentless Pressure", "Stagger a boss three times in one fight."),
    "stagger_finisher": ("Opening Strike", "Defeat a boss while it is staggered."),
    "stagger_collector": ("Break Their Guard", "Stagger all three main bosses."),
}

class Progress:
    """Persistent profile: scores, boss clears, playtime and achievements."""
    def __init__(self):
        self.data = {"total_wins": 0, "total_attempts": 0,
                     "total_frames": 0, "bosses": {}, "achievements": [],
                     "tutorial_step": 0}
        self.load()

    def load(self):
        try:
            saved = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
            if isinstance(saved, dict): self.data.update(saved)
            self.data.pop("total_score", None)
            self.data.pop("best_score", None)
            for record in self.data.get("bosses", {}).values():
                if isinstance(record, dict):
                    record.pop("best_score", None)
        except (OSError, json.JSONDecodeError, TypeError):
            pass

    def save(self):
        try:
            temp = SAVE_FILE.with_suffix(".tmp")
            temp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
            temp.replace(SAVE_FILE)
        except OSError:
            pass

    def unlock(self, key):
        if key in ACHIEVEMENTS and key not in self.data["achievements"]:
            self.data["achievements"].append(key)
            self.save()
            return True
        return False

    def abandon_run(self, game):
        """Leaving an unfinished fight counts as an attempt (never as a win)."""
        record = self.data["bosses"].setdefault(game.NAME, {"attempts": 0, "wins": 0,
                            "best_time": None})
        record["attempts"] += 1
        self.data["total_attempts"] += 1
        self.save()

    def finish_run(self, game):
        name = game.NAME
        record = self.data["bosses"].setdefault(name, {"attempts": 0, "wins": 0,
                            "best_time": None})
        record["attempts"] += 1
        self.data["total_attempts"] += 1
        if game.bhp <= 0:
            record["wins"] += 1
            if getattr(game, "stagger_count", 0) > 0:
                record["stagger_wins"] = record.get("stagger_wins", 0) + 1
            self.data["total_wins"] += 1
            elapsed = game.fought / 60
            if record["best_time"] is None or elapsed < record["best_time"]:
                record["best_time"] = round(elapsed, 2)
            # Training encounters can be completed, but never award achievements.
            if not getattr(game, "COUNTS_FOR_ACHIEVEMENTS", True):
                self.save()
                return
            self.unlock("first_bloom")
            if elapsed < 120: self.unlock("swift_gardener")
            if game.damage_taken == 0: self.unlock("untouched")
            if game.phase_reached: self.unlock("phase_breaker")
            if getattr(game, "stagger_count", 0) >= 1: self.unlock("first_stagger")
            if getattr(game, "stagger_count", 0) >= 3: self.unlock("stagger_chain")
            if getattr(game, "killed_while_staggered", False): self.unlock("stagger_finisher")
            if all(self.data["bosses"].get(b.NAME, {}).get("stagger_wins", 0) > 0 for b in BOSSES):
                self.unlock("stagger_collector")
            if game.spark_spent == 0: self.unlock("no_spark")
            if game.hp <= 2: self.unlock("low_hp_clear")
            if not game.heal_used: self.unlock("no_healing")
            if game.hard_mode:
                self.unlock("hard_clear")
                if not game.heal_used: self.unlock("hard_no_heal")
                if all(self.data["bosses"].get(b.NAME, {}).get("hard_wins", 0) > 0 for b in BOSSES):
                    self.unlock("hard_all_bosses")
            if all(self.data["bosses"].get(b.NAME, {}).get("wins", 0) > 0 for b in BOSSES):
                self.unlock("veteran")
            if game.hard_mode:
                record["hard_wins"] = record.get("hard_wins", 0) + 1
                if all(self.data["bosses"].get(b.NAME, {}).get("hard_wins", 0) > 0 for b in BOSSES):
                    self.unlock("hard_all_bosses")
        self.save()


def sound(name):
    if SFX is not None:
        SFX.play(name)


def set_ambience(theme):
    if SFX is not None:
        SFX.set_ambience(theme)


def box(x, y, w, h):
    """Rect from a bottom-center position."""
    return pygame.Rect(int(x - w / 2), int(y - h), w, h)


def glow(surface, pos, color, radius, strength=90):
    """Cheap layered glow, kept small so it remains friendly to Pygame."""
    x, y = int(pos[0]), int(pos[1])
    layer = pygame.Surface((radius * 4, radius * 4), pygame.SRCALPHA)
    cx = cy = radius * 2
    for r, a in ((radius, strength // 5), (int(radius * .72), strength // 3),
                 (int(radius * .42), strength // 2)):
        if r > 0:
            pygame.draw.circle(layer, (*color, a), (cx, cy), r)
    surface.blit(layer, (x - cx, y - cy), special_flags=pygame.BLEND_RGBA_ADD)


def panel(surface, rect, fill=(13, 17, 25, 220), edge=(115, 150, 145), radius=9, width=2):
    layer = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    pygame.draw.rect(layer, fill, layer.get_rect(), border_radius=radius)
    pygame.draw.rect(layer, (*edge, 225), layer.get_rect(), width, border_radius=radius)
    surface.blit(layer, rect.topleft)


class Game:
    COUNTS_FOR_ACHIEVEMENTS = True
    SOUND_THEME = "garden"
    NAME, OPENERS = "RUST GARDENER", ("dive", "rain")
    GROUND, LEDGE = (60, 52, 38), (110, 130, 70)
    ENV_NAME, ENV_TIME = "OVERGROWTH", 420
    TITLE, FLIES = "Keeper of the Rusted Glasshouse", False
    WIN_HINT = "R to fight again  |  M for boss select"

    def __init__(self):
        self.x, self.y, self.vx, self.vy, self.face = 180.0, FLOOR, 0, 0, 1
        self.hp, self.spark, self.inv, self.ground = MAX_HP, 0, 0, True
        self.hard_mode = False
        self.spark_spent = 0
        self.heal_used = False
        self.coyote = self.buffer = self.dash = self.dash_cd = 0
        self.atk = self.heal = 0
        self.air_dash, self.jumping, self.hit_done = True, False, False
        self.air_jump = True
        self.art, self.art_t, self.quake, self.soul = None, 0, None, 0
        self.aim = (1, 0)
        self.cast, self.cast_t = None, 0
        self.bx, self.by, self.bvx, self.bvy, self.bface = 740.0, FLOOR, 0, 0, -1
        self.bhp = self.bmax = 2500  # Rust Gardener HP
        self.bhp_display = float(self.bhp)
        self.rage, self.queue = 0, []
        self.goal = 500
        self.fought = 0
        self.score = 0
        self.damage_taken = 0
        self.phase_reached = False
        # Boss poise: repeated hits build pressure until a temporary opening appears.
        self.stagger = 0.0
        self.stagger_max = 12.5
        self.stagger_timer = 0
        self.stagger_lockout = 0
        self.stagger_decay_tick = 0
        self.stagger_count = 0
        self.killed_while_staggered = False
        # Short, damped recoil impulses make confirmed sword hits feel physical.
        self.player_recoil = 0.0
        self.player_recoil_timer = 0
        self.boss_recoil = 0.0
        self.boss_recoil_timer = 0
        self.max_spark = 0
        self.intro, self.morph, self.bolts = INTRO, 0, []
        self.layer = self.corpse = None
        self.platforms = list(PLATFORMS)
        self.env_cd, self.env_t, self.env_data = 420, 0, None
        self.steps = self.hop = 0
        self.state, self.timer, self.move, self.last = "rest", 80, None, None
        self.shots, self.roots, self.bits = [], [], []
        self.stop = self.shake = self.flash = 0
        self.over = None
        self.t = self.end = 0
        self.run = self.squash = self.bsquash = 0.0
        self.scarf = [[self.x, self.y - 16] for _ in range(7)]
        self.ghosts = []
        self.slash_sparks = []
        self.slam_flash = 0
        # Smooth HUD values and resource-change effects.
        self.hp_display, self.spark_display = float(self.hp), float(self.spark)
        self.hp_pulse = self.spark_pulse = 0
        self.resource_particles = []
        self.ability_fx = None
        self.boss_trails = []
        self.boss_land = 0

    # ---------- helpers ----------
    def burst(self, x, y, color, n=10):
        for _ in range(n):
            self.bits.append([x, y, random.uniform(-5, 5),
                              random.uniform(-6, 3), 24, color])

    def spend_spark(self, amount):
        """Spend spark with a visible burst travelling away from the player."""
        if self.spark < amount:
            return False
        self.spark -= amount
        self.spark_spent += amount
        self.spark_pulse = 16
        sound("spend")
        for _ in range(12):
            a = random.random() * math.tau
            speed = random.uniform(1.2, 3.8)
            self.resource_particles.append([
                self.x + math.cos(a) * 15, self.y - 24 + math.sin(a) * 15,
                math.cos(a) * speed, math.sin(a) * speed,
                random.randint(16, 26), (100, 220, 255), random.randint(2, 4)
            ])
        return True

    def resource_gain(self, amount=1):
        """Add spark and animate energy flowing from the target to the player."""
        before = self.spark
        self.spark = min(9, self.spark + amount)
        self.max_spark = max(self.max_spark, self.spark)
        gained = self.spark - before
        if gained:
            self.spark_pulse = 18
            sound("spark")
            for _ in range(12 + gained * 4):
                a = random.random() * math.tau
                speed = random.uniform(1.5, 4.0)
                self.resource_particles.append([
                    self.bx + random.uniform(-18, 18), self.by - 48 + random.uniform(-18, 18),
                    (self.x - self.bx) * 0.035 + math.cos(a) * speed,
                    (self.y - 24 - (self.by - 48)) * 0.035 + math.sin(a) * speed,
                    random.randint(22, 34), (105, 225, 255), random.randint(2, 4)
                ])

    def update_resource_fx(self):
        self.hp_display += (self.hp - self.hp_display) * 0.20
        self.spark_display += (self.spark - self.spark_display) * 0.24
        self.bhp_display += (self.bhp - self.bhp_display) * 0.16
        self.hp_pulse = max(0, self.hp_pulse - 1)
        self.spark_pulse = max(0, self.spark_pulse - 1)
        updated = []
        for x, y, vx, vy, life, color, size in self.resource_particles:
            updated.append([x + vx, y + vy, vx * 0.94, vy * 0.94,
                            life - 1, color, size])
        self.resource_particles = [p for p in updated if p[4] > 0]

    def hurt(self, dmg=1):
        if self.inv or self.over or self.morph:
            return
        if self.hard_mode:
            dmg *= 2
        old_hp = self.hp
        self.damage_taken += dmg
        self.hp = max(0, self.hp - dmg)
        self.hp_pulse = 22
        self.inv, self.heal, self.dash = 70, 0, 0
        sound("hurt")
        for _ in range(16):
            a = random.random() * math.tau
            speed = random.uniform(1.0, 4.2)
            self.resource_particles.append([
                self.x, self.y - 24, math.cos(a) * speed, math.sin(a) * speed,
                random.randint(18, 30), (255, 105, 100), random.randint(2, 4)
            ])
        self.cast = None  # a hit interrupts casting
        self.vy, self.jumping = -7, False
        self.stop, self.shake = 8, 14
        self.burst(self.x, self.y - 20, (255, 90, 90), 18)
        if self.hp <= 0:
            self.over = "YOU WILTED"

    def damage_boss(self, dmg, poise=1.6):
        before = self.bhp
        was_staggered = self.stagger_timer > 0
        self.score += int(dmg * 10)
        self.bhp -= dmg
        if was_staggered and self.bhp <= 0:
            self.killed_while_staggered = True
        # Heavy abilities apply more poise pressure. Stagger cannot chain immediately.
        if self.stagger_lockout <= 0 and not was_staggered and self.bhp > 0:
            self.stagger = min(self.stagger_max, self.stagger + poise)
            if self.stagger >= self.stagger_max:
                self.stagger = 0
                self.stagger_timer = 120  # two-second punish window
                self.stagger_lockout = 120  # two seconds before poise can break again
                self.stagger_count += 1
                self.state, self.timer = "rest", 120
                self.bvx = self.bvy = 0
                self.shots.clear()
                self.roots.clear()
                self.bolts = []
                self.shake = 16
                self.stop = max(self.stop, 7)
                sound("stagger")
                self.burst(self.bx, self.by - 55, (125, 225, 255), 34)
        if before > self.bmax / 2 >= self.bhp:  # phase 2 begins
            self.rage, self.queue = 90, list(self.OPENERS)
            self.phase_reached = True
            sound("phase")
            self.burst(self.bx, self.by - 60, (255, 90, 60), 40)
            self.morph = MORPH
            self.calm()
        # Hit feedback comes from particles and recoil, not a full-sprite flash.
        self.stop, self.shake = 3, 4
        sound("hit")
        sound("boss_hit")
        self.burst(self.bx, self.by - 50, (255, 200, 90), 12)
        self.boss_trails.append([self.bx, self.by, 10])
        if self.bhp <= 0:
            self.bhp, self.over = 0, self.NAME + " FELLED"
            self.score += 5000 + self.hp * 250
            self.morph, self.end = 0, 0
            self.calm()
            self.shots.clear()
            self.roots.clear()

    def calm(self):
        """Stop every attack in progress."""
        self.shots.clear()
        self.roots.clear()
        self.bolts = []
        self.state, self.timer, self.bvx, self.bvy = "rest", 50, 0, 0
        if not self.FLIES:
            self.by = FLOOR

    def shatter(self, area):
        """Break every orb, seed or ember touching the area. True if any broke."""
        broke = False
        for p in self.shots[:]:
            r = p["r"]
            if p["kind"] == "seed" and area.colliderect(box(p["x"], p["y"] + r, r * 2, r * 2)):
                self.shots.remove(p)
                self.burst(p["x"], p["y"], (210, 190, 255), 8)
                broke = True
        if broke:
            sound("projectile_break")
        return broke

    def slash_box(self):
        """Generous collision area that follows the visible sword sweep.

        The old hitbox was narrower than the crescent and barely reached the
        boss when the player stood beside it. These directional rectangles
        now cover the actual arc, while still requiring the target to be near.
        """
        dx, dy = self.aim
        cx, cy = self.x, self.y - 20
        scale = SOUL_RANGE if self.soul else 1.0
        if dy < 0:  # upward slash
            return pygame.Rect(int(cx - 48 * scale), int(cy - 126 * scale),
                               int(96 * scale), int(132 * scale))
        if dy > 0:  # downward slash / pogo
            return pygame.Rect(int(cx - 48 * scale), int(cy - 2),
                               int(96 * scale), int(116 * scale))
        reach, height = 112 * scale, 76 * scale
        left = cx + 5 if dx > 0 else cx - reach - 5
        return pygame.Rect(int(left), int(cy - height / 2),
                           int(reach), int(height))

    # ---------- player ----------
    def press(self, key, keys):
        if self.intro:  # skip the entrance
            if key in (pygame.K_j, pygame.K_SPACE, pygame.K_RETURN):
                self.intro = 1
            return
        if self.morph:
            return
        if key == pygame.K_SPACE:
            self.buffer = 8
        elif self.art or self.cast:  # no other actions during an ability
            return
        elif key == pygame.K_j and not self.atk and not self.heal:
            if keys[pygame.K_w]:
                self.aim = (0, -1)
            elif keys[pygame.K_s] and not self.ground:
                self.aim = (0, 1)
            else:
                self.aim = (self.face, 0)
            self.atk, self.hit_done = 18, False
            sound("slash")
        elif key == pygame.K_l and not self.dash_cd and self.air_dash:
            self.dash, self.dash_cd, self.heal = 11, 30, 0
            sound("dash")
            self.air_dash = self.ground
        elif key == pygame.K_k and self.spark >= 9 and self.hp < MAX_HP and not self.heal:
            self.spend_spark(9)
            self.heal_used = True
            self.heal = 90
            sound("heal")
            self.ability_fx = ["heal", 30]
        elif key == pygame.K_i and keys[pygame.K_w] and self.spark >= 4 and not self.heal and not self.soul:
            self.spend_spark(4)  # Soul Slash
            sound("soul")
            self.start_cast("soul")
        elif key == pygame.K_i and keys[pygame.K_s] and self.spark >= 4 and not self.heal:
            self.spend_spark(4)  # Meteor Slam
            sound("slam")
            self.start_cast("slam")
        elif (key == pygame.K_i and not keys[pygame.K_w] and not keys[pygame.K_s]
              and self.spark >= 4 and not self.heal):
            self.spend_spark(4)
            sound("burst")
            self.start_cast("burst")

    def start_cast(self, name):
        self.cast, self.cast_t = name, CAST_TIME[name]
        self.dash = 0

    def release(self):
        name, self.cast = self.cast, None
        if name == "burst":
            self.ability_fx = ["burst", 22]
            self.shots.append(dict(x=self.x, y=self.y - 20, vx=13 * self.face,
                                   vy=0, r=16, kind="mine"))
        elif name == "soul":
            self.soul = SOUL_TIME
            self.ability_fx = ["soul", 32]
            self.burst(self.x, self.y - 20, CAST_COLOR[name], 30)
        else:
            self.art, self.art_t = "slam", 10
            self.inv = max(self.inv, SLAM_IFRAMES)
            self.ability_fx = ["slam", SLAM_IFRAMES]

    def update_player(self, keys):
        for name in ("inv", "buffer", "coyote", "dash_cd", "atk"):
            setattr(self, name, max(0, getattr(self, name) - 1))
        if self.soul:
            self.soul -= 1
            if self.atk and self.soul % 2:
                self.atk -= 1
        move = keys[pygame.K_d] - keys[pygame.K_a]
        if move and not self.atk and not self.dash:
            self.face = move
        self.vx = move * 5.2
        if self.player_recoil_timer > 0:
            self.vx += self.player_recoil
            self.player_recoil *= 0.72
            self.player_recoil_timer -= 1
        else:
            self.player_recoil = 0.0
        if self.buffer and self.coyote and not (self.heal or self.art or self.cast or self.dash):
            self.vy, self.jumping = -12.5, True
            self.buffer = self.coyote = 0
            sound("jump")
        elif self.buffer and self.air_jump and not (self.heal or self.art or self.cast or self.dash):  # double jump
            self.vy, self.jumping = -11, True
            self.air_jump, self.buffer = False, 0
            self.squash = -8
            sound("jump")
            self.burst(self.x, self.y, (190, 245, 255), 12)
        if self.jumping and not keys[pygame.K_SPACE] and self.vy < -75:
            self.vy = -75
        self.vy = min(self.vy + GRAV, 13)
        if self.dash:
            self.dash -= 1
            self.vx, self.vy = self.face * 13, 0
        if self.heal:  # healing hangs you in place, even mid-air
            self.heal -= 1
            self.vx = self.vy = 0
            if self.heal % 7 == 0:
                for _ in range(3):
                    a = random.random() * math.tau
                    self.resource_particles.append([
                        self.x + math.cos(a) * 34, self.y - 22 + math.sin(a) * 28,
                        -math.cos(a) * 1.2, -1.5 - random.random() * 1.5,
                        28, (135, 255, 205), 3
                    ])
            if self.heal % 18 == 0:
                self.hp_pulse = 12
                self.burst(self.x, self.y - 24, (140, 255, 220), 5)
            if not self.heal:
                old_hp = self.hp
                self.hp = min(MAX_HP, self.hp + 3)
                self.hp_pulse = 26
                sound("heal_done")
                self.burst(self.x, self.y - 20, (140, 255, 220), 30)
        if self.cast:  # hang in place while casting
            self.vx = self.vy = 0
            self.jumping = False
            self.cast_t -= 1
            if self.cast_t <= 0:
                self.release()
        if self.art:
            self.inv = max(self.inv, 2)  # untouchable while casting
            self.vx, self.jumping = 0, False
            self.art_t = max(0, self.art_t - 1)
            self.vy = -8 if self.art_t else 19
        old_y = self.y
        self.x = max(LEFT, min(RIGHT, self.x + self.vx))
        self.y += self.vy
        self.ground = False
        for p in self.platforms:
            if self.vy >= 0 and old_y <= p.top <= self.y and p.left - 12 < self.x < p.right + 12:
                self.y, self.vy, self.ground = p.top, 0, True
        if self.y >= FLOOR:
            self.y, self.vy, self.ground = FLOOR, 0, True
        if self.ground:
            self.coyote, self.air_dash, self.jumping = 7, True, False
            self.air_jump = True
        if self.atk > 8:
            self.check_slash()
        boss = box(self.bx, self.by, 70, 96)
        if self.art == "slam" and not self.art_t and self.ground:
            self.art, self.quake = None, [self.x, self.y, 22]
            # Keep slam invulnerability active for 0.75 seconds after landing.
            self.inv = max(self.inv, SLAM_IFRAMES)
            self.ability_fx = ["slam", SLAM_IFRAMES]
            self.slam_flash = 10
            self.shake = 20
            sound("slam")
            sound("heavy_impact")
            self.burst(self.x, self.y, (255, 170, 80), 42)
            # Wide ground shockwave. Its vertical span includes grounded and
            # low-air targets without turning the slam into a screen-wide hit.
            slam_area = box(self.x, self.y + 16, 420, 166)
            self.shatter(slam_area)
            if slam_area.colliderect(boss):
                self.damage_boss(150, poise=3.0)
                self.shake = 20

    def check_slash(self):
        hit, landed = self.slash_box(), False
        if not self.hit_done and hit.colliderect(box(self.bx, self.by, 70, 96)):
            self.hit_done = landed = True
            if not self.soul:
                self.resource_gain(1)  # Soul Slash does not generate spark.
            self.damage_boss(25 * SOUL_DAMAGE if self.soul else 25, poise=1.3 if self.soul else 1.0)
            # Push the boss away from the player and give the attacker a small
            # opposite recoil. Both impulses decay quickly rather than launching
            # either character across the arena.
            push_dir = 1 if self.bx >= self.x else -1
            self.boss_recoil = push_dir * (6 if self.soul else 4)
            self.boss_recoil_timer = 6
            self.player_recoil = -self.face * (12 if self.soul else 8)
            self.player_recoil_timer = 5
        if self.shatter(hit):
            landed = True
        if landed:
            # Small impact sparks make confirmed hits readable.
            for _ in range(7):
                self.slash_sparks.append([self.bx, self.by - 45,
                    random.uniform(-4, 4), random.uniform(-5, 1), 14,
                    (170, 230, 255) if self.soul else (255, 225, 165)])
        if landed and self.aim[1] == 1:  # pogo bounce
            self.vy, self.jumping, self.air_dash, self.dash_cd = -11.5, False, True, 0
            self.air_jump = True

    # ---------- arena ----------
    def update_env(self):
        angry = self.bhp <= self.bmax / 2
        if self.env_t:
            self.env_t -= 1
            if not self.env_t:
                self.env_end()
                sound("environment_end")
                self.env_cd = 220 if angry else 420
            elif self.env_t == self.ENV_TIME - 70:
                sound("environment_active")
                if self.ENV_NAME == "GALE":
                    sound("wind")
                elif self.ENV_NAME in ("ERUPTION", "OVERGROWTH"):
                    sound("fire" if self.ENV_NAME == "ERUPTION" else "environment_active")
                self.env_step(angry)
            elif self.env_t < self.ENV_TIME - 70:
                self.env_step(angry)
        else:
            self.env_cd -= 1
            if self.env_cd <= 0 and self.state == "rest":
                self.env_t, self.flash, self.shake = self.ENV_TIME, 30, 14
                sound("environment_warning")
                self.env_start(angry)

    def env_start(self, angry):
        spots = [x for x in range(90, 900, 130) if abs(x - self.x) > 110]
        self.env_data = random.sample(spots, 3 if angry else 2)

    def env_step(self, angry):
        if self.y >= FLOOR - 2 and any(abs(self.x - x) < 55 for x in self.env_data):
            self.hurt()

    def env_end(self):
        pass

    def draw_env(self, s):
        warning = self.env_t > self.ENV_TIME - 70
        for x in self.env_data:
            if warning:
                if self.env_t % 12 < 7:
                    pygame.draw.rect(s, (255, 90, 70), (x - 55, FLOOR - 4, 110, 6))
            else:
                for i in range(-50, 51, 20):
                    h = 22 + math.sin(self.t * 0.1 + i) * 5
                    pygame.draw.polygon(s, (130, 180, 60), [(x + i - 9, FLOOR), (x + i, FLOOR - h), (x + i + 9, FLOOR)])

    def draw_backdrop(self, s):  # overgrown greenhouse
        s.fill((20, 34, 32))
        for x in range(0, W + 1, 160):
            pygame.draw.line(s, (52, 76, 70), (x, 90), (x, FLOOR), 6)
            pygame.draw.arc(s, (52, 76, 70), (x, 20, 160, 140), 0, math.pi, 5)
        for i in range(14):  # hanging vines
            x, length = i * 73 + 20, 60 + i * 47 % 120
            sway = math.sin(self.t * 0.02 + i) * 9
            pygame.draw.line(s, (48, 96, 52), (x, 0), (x + sway, length), 4)
            pygame.draw.circle(s, (80, 130, 60), (int(x + sway), length), 8)
        for i in range(12):  # sparse pollen
            x = (i * 137 + self.t * 0.3) % W
            y = (i * 71 - self.t * 0.25) % FLOOR
            pygame.draw.circle(s, (170, 180, 100), (int(x), int(y)), 2)

    # ---------- boss ----------
    def wander(self, speed):
        """Roam between random spots while waiting to attack."""
        if abs(self.goal - self.bx) <= speed:
            self.goal = random.randint(90, 870)
        self.bx += speed if self.goal > self.bx else -speed

    def update_boss(self):
        angry = self.bhp <= self.bmax / 2
        self.timer -= 1
        self.flash = max(0, self.flash - 1)
        if self.state == "rest":
            self.bface = 1 if self.x > self.bx else -1
            self.wander(3.5 if angry else 2.5)
            if self.timer <= 0:
                self.state, self.timer = "step", 0
                self.steps = random.randint(1, 3)
        elif self.state == "step":
            self.bface = 1 if self.x > self.bx else -1
            if self.timer < 0 and self.steps:  # start a new hop
                self.steps -= 1
                self.hop = self.timer = 12 if angry else 16
                sound("boss_step")
                dx = random.choice((-1, 1)) * random.randint(40, 110)
                if not 70 <= self.bx + dx <= 890:
                    dx = -dx
                self.bvx = dx / self.hop
                self.timer -= 1
            if self.timer >= 0 and self.hop:
                self.bx = max(65, min(895, self.bx + self.bvx))
                self.by = FLOOR - math.sin(math.pi * (1 - self.timer / self.hop)) * 22
            if self.timer < 0 and not self.steps:
                self.by, self.bvx, self.hop = FLOOR, 0, 0
                moves = ("lunge", "leap", "seeds", "roots") + (("dive", "rain") if angry else ())
                options = [m for m in moves if m != self.last]
                pick = self.queue.pop(0) if self.queue else random.choice(options)
                self.move = self.last = pick
                self.state, self.timer = "tell", 28 if angry else 42
                if self.move == "roots":
                    spots = [self.x] + [random.randint(70, 890) for _ in range(5 if angry else 3)]
                    self.roots = [[x, self.timer + 30] for x in spots]
        elif self.state == "tell":
            if self.timer <= 0:
                self.state = "act"
                self.timer = {"lunge": 40, "leap": 120, "seeds": 80 if angry else 55,
                              "roots": 50,
                              "dive": 90, "rain": 96}[self.move]
                if self.move == "lunge":
                    self.bvx = self.bface * (15 if angry else 12)
                if self.move == "leap":
                    self.bvy, self.bvx = -15, (self.x - self.bx) / 50
        else:
            if self.move == "seeds" and self.timer % 10 == 0:
                a = math.atan2(self.y - 20 - (self.by - 70), self.x - self.bx)
                a += random.uniform(-0.15, 0.15)
                self.shots.append(dict(x=self.bx, y=self.by - 70, vx=math.cos(a) * 6,
                                       vy=math.sin(a) * 6, r=9, kind="seed"))
            if self.move == "leap":
                self.bvy += GRAV
                self.by += self.bvy
                if self.by >= FLOOR:
                    self.by, self.bvx, self.bvy, self.timer = FLOOR, 0, 0, 0
                    self.shake = 16
                    for d in (-1, 1):
                        self.shots.append(dict(x=self.bx, y=FLOOR - 14, vx=d * (8 if angry else 6),
                                               vy=0, r=14, kind="wave"))
            if self.move == "dive":
                if self.timer > 36:  # soar, then hover over the player
                    self.by = max(190, self.by - 12)
                    self.bx += max(-9, min(9, self.x - self.bx))
                elif self.timer <= 28:  # short pause, then plunge
                    self.by = min(FLOOR, self.by + 20)
                    if self.by == FLOOR:
                        self.timer, self.shake = 0, 18
                        for d in (-1, 1):
                            for speed in (5, 9):
                                self.shots.append(dict(x=self.bx, y=FLOOR - 14, vx=d * speed,
                                                       vy=0, r=13, kind="wave"))
            if self.move == "rain":
                k = self.timer % 16
                if k == 15:  # new random hop
                    dx = random.choice((-1, 1)) * random.randint(40, 110)
                    if not 70 <= self.bx + dx <= 890:
                        dx = -dx
                    self.bvx = dx / 16
                    self.bface = 1 if self.x > self.bx else -1
                self.by = FLOOR - math.sin(math.pi * (1 - k / 16)) * 22 if k else FLOOR
            if self.move == "rain" and self.timer % 7 == 0:
                aimed = self.timer % 21 == 0
                x = self.x if aimed else random.randint(50, 910)
                self.shots.append(dict(x=x, y=-20, vx=0, vy=6, r=10, kind="seed"))
            self.bx = max(65, min(895, self.bx + self.bvx))
            if self.timer <= 0:
                self.state, self.bvx = "rest", 0
                self.timer = REST_ANGRY if angry else REST_CALM
        if box(self.bx, self.by, 60, 86).colliderect(box(self.x, self.y, 22, 38)):
            if not self.dash:  # dashing passes through the body
                self.hurt()

    def update_hazards(self):
        me = box(self.x, self.y, 22, 38)
        for s in self.shots[:]:
            if s not in self.shots:  # already broken this frame
                continue
            s["x"] += s["vx"]
            s["y"] += s["vy"]
            s["vy"] += s.get("g", 0)
            area = box(s["x"], s["y"] + s["r"], s["r"] * 2, s["r"] * 2)
            gone = not (-30 < s["x"] < W + 30 and -30 < s["y"] < H)
            if s["kind"] == "mine":  # spark burst clears a path
                self.shatter(area)
            if s["kind"] == "mine" and area.colliderect(box(self.bx, self.by, 70, 96)):
                self.damage_boss(125, poise=2.0)
                gone = True
            elif s["kind"] != "mine" and area.colliderect(me) and not self.inv:
                self.hurt()
                gone = True
            if gone and s in self.shots:
                self.shots.remove(s)
        for root in self.roots:
            root[1] -= 1
            if 0 < root[1] <= 18 and me.colliderect(box(root[0], FLOOR, 36, 170)):
                self.hurt()
        self.roots = [r for r in self.roots if r[1] > 0]

    def update(self, keys):
        self.shake = max(0, self.shake - 1)
        if self.stop:
            self.stop -= 1
            return
        for b in self.bits:
            b[0] += b[2]
            b[1] += b[3]
            b[3] += 0.3
            b[4] -= 1
        self.bits = [b for b in self.bits if b[4] > 0]
        self.t += 1
        self.rage = max(0, self.rage - 1)
        self.stagger_lockout = max(0, self.stagger_lockout - 1)
        if self.stagger > 0 and not self.stagger_timer and self.stagger_lockout <= 0:
            self.stagger_decay_tick += 1
            if self.stagger_decay_tick >= 30:
                self.stagger = max(0.0, self.stagger - 0.75)
                self.stagger_decay_tick = 0
        else:
            self.stagger_decay_tick = 0
        if self.stagger_timer:
            self.stagger_timer -= 1
            self.bvx = self.bvy = 0
            self.by = FLOOR if not self.FLIES else self.by
            if self.stagger_timer == 0:
                self.state, self.timer = "rest", 45
        if self.intro:
            self.intro -= 1
            if self.intro == INTRO - 100:  # arrival
                self.shake = 22
                self.burst(self.bx, self.by - 20, (255, 220, 160), 45)
            return
        if self.morph and not self.over:
            self.morph -= 1
            self.flash = 0
            if self.morph % 6 == 0:
                self.burst(self.bx + random.randint(-50, 50), self.by - random.randint(10, 110),
                           (255, 90, 60), 6)
                self.shake = 7
            if self.morph == 35:  # the roar
                sound("boss_roar")
                self.shake = 26
                self.burst(self.bx, self.by - 60, (255, 230, 180), 60)
            if not self.morph:
                self.inv = max(self.inv, 60)
            return
        if self.quake:
            self.quake[2] -= 1
            if not self.quake[2]:
                self.quake = None
        self.squash *= 0.8
        self.bsquash *= 0.82
        self.slam_flash = max(0, self.slam_flash - 1)
        self.update_resource_fx()
        if (self.max_spark >= 9 and PROFILE
                and self.COUNTS_FOR_ACHIEVEMENTS):
            PROFILE.unlock("spark_keeper")
        if self.ability_fx:
            self.ability_fx[1] -= 1
            if self.ability_fx[1] <= 0:
                self.ability_fx = None
        self.boss_trails = [[x, y, life - 1] for x, y, life in self.boss_trails if life > 1]
        self.slash_sparks = [[x + vx, y + vy, vx, vy, life - 1, color]
                             for x, y, vx, vy, life, color in self.slash_sparks
                             if life > 1]
        self.ghosts = [[i, c, a - 22] for i, c, a in self.ghosts if a > 22]
        if self.over:
            if self.end == 0:
                sound("victory" if self.bhp <= 0 else "defeat")
            self.end += 1
            if self.bhp <= 0:
                self.celebrate()
            if self.bhp <= 0 and self.end <= 100 and self.end % 7 == 0:
                self.burst(self.bx + random.randint(-35, 35),
                           self.by - random.randint(10, 100), (255, 190, 80), 14)
                self.shake = 8
        else:
            was, bwas = self.ground, self.by >= FLOOR
            self.fought += 1
            self.update_player(keys)
            if self.ground and not was:
                self.squash = 9
                sound("player_land")
                self.burst(self.x, self.y, (170, 150, 130), 7)
            elif was and self.vy < -8:
                self.squash = -8
            if not self.over:
                previous_state = self.state
                if not self.stagger_timer:
                    self.update_boss()
                if self.boss_recoil_timer > 0 and not self.stagger_timer:
                    self.bx = max(65, min(895, self.bx + self.boss_recoil))
                    self.boss_recoil *= 0.68
                    self.boss_recoil_timer -= 1
                else:
                    self.boss_recoil = 0.0
                    self.boss_recoil_timer = 0
                if self.state == "tell" and previous_state != "tell":
                    sound("warning")
                    if self.move:
                        sound("tell_" + self.move)
                elif self.state == "act" and previous_state != "act":
                    sound("boss_attack")
                    if self.move:
                        sound("attack_" + self.move)
                        if self.move in ("bolt", "tempest"):
                            sound("thunder")
                        elif self.move in ("magma", "meteor", "stomp"):
                            sound("fire")
                        elif self.move in ("roots", "seeds", "lantern"):
                            sound("rustle")
                self.update_env()
                self.update_hazards()
            if self.by >= FLOOR and not bwas:
                self.bsquash = 10
                sound("boss_land")
                self.burst(self.bx, FLOOR, (190, 160, 130), 24)
            self.run += abs(self.vx) * 0.065 if self.ground else 0
        # scarf: each link trails the one before it
        lead = [self.x - self.face * 3, self.y - 17 + self.squash]
        self.scarf[0] = lead
        for i in range(1, len(self.scarf)):
            p = self.scarf[i]
            p[0] -= self.face * 1.6
            p[1] += 1.1 + math.sin(self.t * 0.3 - i) * 0.9
            dx, dy = p[0] - lead[0], p[1] - lead[1]
            d = math.hypot(dx, dy) or 1
            if d > 7:
                p[0], p[1] = lead[0] + dx / d * 7, lead[1] + dy / d * 7
            lead = p

    # ---------- drawing ----------
    def draw_player(self, s):
        img = pygame.Surface((80, 80), pygame.SRCALPHA)  # faces right, feet at y=60
        fur, dark = (235, 150, 70), (120, 70, 45)
        moving = self.ground and self.vx
        attacking = self.atk > 8
        attack_phase = min(1.0, max(0.0, (18 - self.atk) / 10)) if attacking else 0.0
        bob = abs(math.sin(self.run)) * 3 if moving else math.sin(self.t * 0.07)
        if attacking:
            bob -= 2 + math.sin(attack_phase * math.pi) * 3
        for side in (-1, 1):
            if moving:
                foot = (40 + math.sin(self.run) * 11 * side,
                        60 - max(0, math.cos(self.run) * side) * 7)
            elif not self.ground:
                foot = (40 + side * 7, 54 if self.vy < 0 else 59)
            else:
                foot = (40 + side * 7, 60)
            pygame.draw.line(img, dark, (40 + side * 4, 48), foot, 5)
        sway = math.sin(self.t * 0.12) * 4
        pygame.draw.line(img, fur, (32, 46), (16, 42 + sway), 9)  # tail
        pygame.draw.circle(img, (250, 240, 220), (16, int(42 + sway)), 5)
        body_y = 25 - bob
        pygame.draw.ellipse(img, (180, 105, 55), (27, 42 - bob, 27, 12))
        pygame.draw.rect(img, fur, (28, body_y, 24, 27), border_radius=9)
        pygame.draw.ellipse(img, (255, 190, 115), (31, 29 - bob, 17, 13))
        for ex in (32, 47):
            pygame.draw.polygon(img, fur, [(ex - 6, 29 - bob), (ex - 2, 14 - bob), (ex + 6, 29 - bob)])
            pygame.draw.line(img, dark, (ex - 2, 20 - bob), (ex, 27 - bob), 2)
        blink = 1 if self.t % 150 < 6 else 6
        pygame.draw.ellipse(img, (20, 20, 30), (45, 35 - bob - blink / 2, 5, blink))
        pygame.draw.circle(img, (255, 255, 245), (47, int(35 - bob)), 1)
        # Arm and blade follow the slash instead of remaining in the idle pose.
        if attacking:
            arm_end = (57 + 8 * attack_phase, 43 - bob - 5 * attack_phase)
            pygame.draw.line(img, dark, (45, 43 - bob), arm_end, 6)
            blade_start = arm_end
            blade_end = (72, 25 + 18 * (1 - attack_phase) - bob)
            pygame.draw.line(img, (95, 185, 205), blade_start, blade_end, 7)
            pygame.draw.line(img, (245, 255, 255), blade_start, blade_end, 3)
        else:
            pygame.draw.line(img, (220, 230, 240), (42, 46 - bob), (66, 55 - bob), 3)
        # Original fox adventurer design restored; scarf and base outfit remain unchanged.
        sx, sy = 1 + self.squash * 0.035, 1 - self.squash * 0.035
        img = pygame.transform.scale(img, (int(80 * sx), int(80 * sy)))
        if self.face < 0:
            img = pygame.transform.flip(img, True, False)
        angle = -18 * self.face if self.dash else -5 * self.face if moving else 0
        if self.hp <= 0:
            angle = min(90, self.end * 5) * self.face
        img = pygame.transform.rotate(img, angle)
        center = (int(self.x), int(self.y - 20 * sy))
        if self.dash and not self.over:
            self.ghosts.append([img.copy(), center, 150])
        for ghost, pos, alpha in self.ghosts:
            ghost.set_alpha(alpha)
            s.blit(ghost, ghost.get_rect(center=pos))
        pygame.draw.lines(s, (60, 210, 200), False, self.scarf, 6)
        if self.art == "slam" or not self.inv or self.inv % 8 < 5 or self.over:
            s.blit(img, img.get_rect(center=center))
        if self.heal:
            for i in range(6):
                ang = i * math.pi / 3 + self.t * 0.25
                rad = 22 + (90 - self.heal) * 0.55
                pygame.draw.circle(s, (140, 255, 220), (int(self.x + math.cos(ang) * rad),
                                   int(self.y - 20 + math.sin(ang) * rad)), 4)
        if self.atk > 8:  # sweeping crescent
            p = min(1, (19 - self.atk) / 6)
            base = math.atan2(self.aim[1], self.aim[0])
            flip = -1 if self.aim[0] < 0 else 1
            outer, inner = [], []
            for i in range(11):
                k = i / 10
                ang = base + flip * (-1.3 + 2.6 * p * k)
                m = SOUL_RANGE if self.soul else 1
                for pts, rad in ((outer, 82 * m), (inner, (82 - 26 * math.sin(math.pi * k)) * m)):
                    pts.append((self.x + math.cos(ang) * rad, self.y - 20 + math.sin(ang) * rad))
            slash_color = (215, 185, 255) if self.soul else (235, 250, 255)
            pygame.draw.polygon(s, (85, 155, 190) if not self.soul else (95, 55, 175),
                                outer + inner[::-1])
            pygame.draw.lines(s, slash_color, False, outer, 8 if self.soul else 6)
            pygame.draw.lines(s, (255, 255, 255), False, outer, 2)
            if self.soul:  # layered violet echo
                echo = [(x + (x - self.x) * 0.18, y + (y - self.y + 20) * 0.18) for x, y in outer]
                pygame.draw.lines(s, (150, 80, 255), False, echo, 5)
                pygame.draw.lines(s, (225, 205, 255), False, echo, 1)
        for x, y, vx, vy, life, color in self.slash_sparks:
            radius = max(1, life // 4)
            pygame.draw.circle(s, color, (int(x), int(y)), radius)

    def draw_arts(self, s):
        # Resource particles make spark gain/spending and health changes legible.
        for x, y, vx, vy, life, color, size in self.resource_particles:
            radius = max(1, int(size * min(1, life / 8)))
            pygame.draw.circle(s, color, (int(x), int(y)), radius)
            if life > 12:
                pygame.draw.circle(s, (235, 250, 255), (int(x), int(y)), max(1, radius // 2))
        # Slam has a clear protective shell during the dive and 0.75-second landing window.
        if self.art == "slam" or (self.inv and self.ability_fx and self.ability_fx[0] == "slam"):
            pulse = 2 * math.sin(self.t * 0.5)
            pygame.draw.ellipse(s, (255, 195, 105),
                                (self.x - 28 - pulse, self.y - 65, 56 + pulse * 2, 72), 2)
            pygame.draw.arc(s, (255, 245, 205),
                            (self.x - 35, self.y - 72, 70, 82),
                            self.t * 0.08, self.t * 0.08 + math.pi * 1.45, 3)
        # Short-lived release bursts differentiate the abilities.
        if self.ability_fx:
            kind, life = self.ability_fx
            x, y = int(self.x), int(self.y - 22)
            color = {"burst": CAST_COLOR["burst"], "soul": CAST_COLOR["soul"],
                     "slam": CAST_COLOR["slam"], "heal": (135, 255, 205)}[kind]
            age = ({"burst": 22, "soul": 32, "slam": SLAM_IFRAMES, "heal": 30}[kind] - life)
            radius = 12 + age * (4 if kind != "heal" else 2)
            pygame.draw.circle(s, color, (x, y), radius, max(1, 5 - age // 7))
            if kind in ("soul", "heal"):
                for i in range(8):
                    a = self.t * 0.12 + i * math.tau / 8
                    rr = radius + 10
                    px, py = x + math.cos(a) * rr, y + math.sin(a) * rr
                    pygame.draw.circle(s, color, (int(px), int(py)), 3)
        # soul aura: flickers during the last 2 seconds
        if self.soul and not self.over and (self.soul > 120 or self.soul % 16 < 10):
            for i in range(10):
                rise = (self.t * 2 + i * 13) % 56
                wx = self.x + math.sin(self.t * 0.15 + i * 2) * (22 - rise * 0.25)
                wy = self.y - rise
                pygame.draw.circle(s, (170, 110, 255), (int(wx), int(wy)), max(1, 5 - rise // 12))
            pulse = math.sin(self.t * 0.2) * 3
            pygame.draw.ellipse(s, (150, 80, 255), (self.x - 24 - pulse, self.y - 6,
                                                    48 + pulse * 2, 12), 2)
            age = SOUL_TIME - self.soul
            if age < 20:  # casting shockwave
                pygame.draw.circle(s, (215, 185, 255), (int(self.x), int(self.y - 20)),
                                   10 + age * 6, max(1, 6 - age // 4))
        if self.cast:
            color, done = CAST_COLOR[self.cast], 1 - self.cast_t / max(1, CAST_TIME[self.cast])
            x, y = self.x, self.y - 20
            pygame.draw.circle(s, color, (int(x), int(y)), int(48 - done * 30), 3)
            for i in range(6):
                ang = i * math.pi / 3 + self.t * 0.2
                rad = 60 * (1 - done) + 12
                pygame.draw.circle(s, color, (int(x + math.cos(ang) * rad),
                                              int(y + math.sin(ang) * rad)), 4)
            pygame.draw.rect(s, color, (x - 22, y - 42, 44, 6), 1)
            pygame.draw.rect(s, color, (x - 22, y - 42, 44 * done, 6))
        if self.art == "slam":
            pulse = 4 * math.sin(self.t * 0.8)
            center = (int(self.x), int(self.y - 20))
            pygame.draw.circle(s, (255, 170, 80), center, int(28 + pulse), 4)
            pygame.draw.circle(s, (255, 235, 175), center, int(15 + pulse / 2), 2)
            for i in range(8):
                a = self.t * 0.12 + i * math.tau / 8
                r = 42 + 5 * math.sin(self.t * 0.3 + i)
                pygame.draw.circle(s, (255, 205, 115),
                    (int(self.x + math.cos(a) * r), int(self.y - 20 + math.sin(a) * r)), 3)
        if self.slam_flash:
            alpha = min(180, self.slam_flash * 18)
            flash = pygame.Surface((W, H), pygame.SRCALPHA)
            pygame.draw.ellipse(flash, (255, 190, 95, alpha),
                                (self.x - 220, self.y - 24, 440, 48))
            s.blit(flash, (0, 0))
        if self.quake:
            x, y, t = self.quake
            progress = 22 - t
            w = progress * 20
            pygame.draw.ellipse(s, (255, 200, 90), (x - w / 2, y - w / 10, w, w / 5), max(1, 1 + t // 3))
            pygame.draw.ellipse(s, (255, 245, 190), (x - w / 3, y - w / 15, 2 * w / 3, 2 * w / 15), 2)

    def draw_boss(self, s, font):
        """Rust Gardener: ancient ironwood warden with a living, overgrown core."""
        img = pygame.Surface((220, 200), pygame.SRCALPHA)
        tell = self.state == "tell"
        lunging = self.state == "act" and self.move == "lunge"
        total = 28 if self.bhp <= self.bmax / 2 else 42
        wind = max(0, min(1, 1 - self.timer / total)) if tell else 0
        bob = math.sin(self.t * 0.06) * 3 + wind * 12
        phase_two = self.bhp <= self.bmax / 2
        armor = (92, 54, 43) if not phase_two else (105, 42, 35)
        metal = (157, 111, 70) if not phase_two else (195, 86, 54)
        leaf = (91, 145, 63) if not phase_two else (155, 83, 48)
        glow_color = (255, 205, 88) if not phase_two else (255, 93, 48)
        if tell and self.timer % 8 < 4:
            glow_color = (255, 245, 190)

        # Rooted legs, bark shins and heavy ironwood feet.
        for side in (-1, 1):
            step = math.sin(self.t * 0.6) * 10 * side if lunging or self.state in ("step", "rest") and not self.over else 0
            hip = (110 + side * 22, 139 + bob)
            ankle = (110 + side * 29 + step, 169)
            pygame.draw.line(img, (55, 42, 34), hip, ankle, 19)
            pygame.draw.line(img, (119, 76, 48), hip, ankle, 12)
            pygame.draw.line(img, metal, (hip[0], hip[1] + 8), (ankle[0], ankle[1] - 5), 3)
            pygame.draw.ellipse(img, (65, 47, 37), (ankle[0] - 17, 160, 37, 13))
            pygame.draw.line(img, (145, 105, 65), (ankle[0] - 10, 164), (ankle[0] + 12, 164), 2)

        # Broad trunk torso with layered bark plates and a riveted chest harness.
        pygame.draw.polygon(img, (48, 37, 31), [(73, 75+bob), (147, 75+bob),
                           (160, 133+bob), (140, 153+bob), (80, 153+bob), (60, 132+bob)])
        pygame.draw.polygon(img, armor, [(78, 78+bob), (142, 78+bob),
                           (151, 128+bob), (135, 145+bob), (84, 145+bob), (68, 128+bob)])
        for i in range(4):
            yy = 91 + i * 12 + bob
            pygame.draw.arc(img, (181, 125, 76), (78, yy-5, 64, 17), 0.1, math.pi-0.1, 3)
        pygame.draw.polygon(img, metal, [(76, 91+bob), (91, 84+bob), (87, 137+bob), (72, 128+bob)])
        pygame.draw.polygon(img, (75, 48, 38), [(145, 91+bob), (154, 124+bob), (139, 140+bob), (135, 88+bob)])
        for x in (82, 138):
            for yy in (100, 126):
                pygame.draw.circle(img, (231, 185, 105), (x, int(yy+bob)), 3)

        # Molten heart held behind a cage of roots and old brass.
        core = (110, int(112+bob))
        glow(img, core, glow_color, 17 + int(wind*5), 110)
        pygame.draw.circle(img, (40, 28, 25), core, 15)
        pygame.draw.circle(img, glow_color, core, 10 + int(2*math.sin(self.t*.18)))
        pygame.draw.circle(img, (255, 242, 174), core, 4)
        pygame.draw.arc(img, metal, (91, 92+bob, 38, 39), 0.2, 2.8, 4)
        pygame.draw.arc(img, metal, (91, 92+bob, 38, 39), 3.4, 6.0, 4)

        # Branch shoulders and long root arms, with thorn-like fingers.
        for side in (-1, 1):
            shoulder = (78 if side < 0 else 142, 91+bob)
            elbow = (54 if side < 0 else 166, 111+bob - wind*8)
            hand = (35 if side < 0 else 185, 130+bob - wind*18)
            pygame.draw.line(img, (57, 40, 32), shoulder, elbow, 17)
            pygame.draw.line(img, (132, 83, 49), shoulder, elbow, 10)
            pygame.draw.line(img, metal, (shoulder[0], shoulder[1]+3), (elbow[0], elbow[1]-3), 3)
            pygame.draw.line(img, (65, 44, 34), elbow, hand, 12)
            pygame.draw.line(img, (151, 91, 52), elbow, hand, 7)
            for k in (-1, 0, 1):
                pygame.draw.line(img, leaf, hand, (hand[0] + side*10, hand[1] + k*9), 3)
            pygame.draw.circle(img, (195, 139, 77), (int(elbow[0]), int(elbow[1])), 8)

        # Crown of twisted branches, leaves and rusted crown bands.
        pygame.draw.circle(img, (56, 43, 32), (110, int(66+bob)), 29)
        pygame.draw.circle(img, (121, 78, 47), (110, int(65+bob)), 23)
        pygame.draw.arc(img, metal, (85, 47+bob, 50, 38), 0.1, math.pi-0.1, 4)
        for i, dx in enumerate((-23, -11, 2, 16, 27)):
            base = (110 + dx//2, 49+bob)
            tip = (110 + dx, 18 + (abs(dx)//5) + bob)
            pygame.draw.line(img, (73, 105, 49), base, tip, 5)
            pygame.draw.ellipse(img, leaf, (tip[0]-8, tip[1]-5, 16, 9))
            pygame.draw.line(img, (178, 194, 105), tip, (tip[0]+3, tip[1]-2), 1)
        # Face: two ember eyes, a carved wooden brow and a small iron jaw.
        for side in (-1, 1):
            ex = 110 + side*10
            pygame.draw.line(img, (48, 34, 29), (ex-5, 62+bob), (ex+5, 59+bob), 4)
            pygame.draw.circle(img, glow_color, (ex, int(69+bob)), 4)
            pygame.draw.circle(img, (255, 244, 195), (ex, int(69+bob)), 1)
        pygame.draw.polygon(img, (53, 39, 31), [(101, 78+bob), (119, 78+bob), (110, 87+bob)])
        pygame.draw.line(img, metal, (101, 84+bob), (119, 84+bob), 3)

        # Phase two adds a crown flare and drifting ember motes.
        if phase_two:
            for i in range(7):
                a = self.t * .07 + i * math.tau / 7
                px = 110 + math.cos(a) * 91
                py = 104 + bob + math.sin(a) * 48
                pygame.draw.circle(img, (255, 105, 55), (int(px), int(py)), 2 + (i % 2))
            pygame.draw.circle(img, (255, 95, 45), (110, int(111+bob)), 20, 2)

        squash = self.bsquash + wind * 3
        if self.state == "act" and self.move == "leap" and self.by < FLOOR:
            squash = -min(8, abs(self.bvy) * 0.7)
        sx, sy = 1 + squash * 0.02, 1 - squash * 0.02
        img = pygame.transform.scale(img, (int(220 * sx), int(200 * sy)))
        if self.bface < 0:
            img = pygame.transform.flip(img, True, False)
        angle = (wind * 7 - (12 if lunging else 0)) * self.bface
        if self.bhp <= 0:
            angle = min(80, max(0, self.end - 45) * 3) * self.bface
        img = pygame.transform.rotate(img, angle)
        s.blit(img, img.get_rect(center=(int(self.bx), int(self.by - 70 * sy))))
        if tell and not self.over:
            label = font.render(self.move.upper() + "!", True, (255, 120, 100))
            s.blit(label, label.get_rect(center=(self.bx, self.by - 160)))

    def entry(self, p):  # climbs out of the ground
        return math.sin(p * 40) * 4 * (1 - p), (1 - p) * 150

    def draw_actor(self, s, font):
        """Draw the boss, adding entrance, transformation and defeat effects."""
        if self.layer is None:
            self.layer = pygame.Surface((W, H), pygame.SRCALPHA)
        layer, cx, cy = self.layer, int(self.bx), int(self.by - 60)
        layer.fill((0, 0, 0, 0))
        self.draw_boss(layer, font)
        if self.intro:
            p = min(1, (INTRO - self.intro) / 100)
            dx, dy = self.entry(p)
            s.set_clip((0, 0, W, FLOOR))
            s.blit(layer, (dx, dy))
            s.set_clip(None)
        elif self.bhp <= 0:
            self.draw_death(s, cx, cy)
        elif self.morph:
            age = MORPH - self.morph
            for i in range(3):  # energy drawn inwards
                r = 190 - (age * 4 + i * 60) % 180
                pygame.draw.circle(s, (255, 90, 60), (cx, cy), r, 4)
            glow = min(200, age * 2) if self.morph % 10 < 5 else 30
            layer.fill((glow, glow // 3, 0, 0), special_flags=pygame.BLEND_RGBA_ADD)
            s.blit(layer, (random.randint(-4, 4), random.randint(-2, 2)))
            if self.morph <= 35:  # shockwaves of the roar
                for k in (1, 0.6):
                    pygame.draw.circle(s, (255, 230, 180), (cx, cy), int((36 - self.morph) * 18 * k), 6)
        else:
            if self.bhp <= self.bmax / 2:  # permanent phase 2 aura
                for i in range(14):
                    rise = (self.t * 2 + i * 23) % 130
                    x = cx + math.sin(i * 2.4 + self.t * 0.05) * 55
                    pygame.draw.circle(s, (255, 70, 50), (int(x), int(self.by - rise)), max(1, 6 - rise // 24))
            s.blit(layer, (0, 0))

    def draw_death(self, s, cx, cy):
        e = self.end
        if e < 100:  # shudder while light bursts out
            for i in range(min(9, 1 + e // 10)):
                a = i * 2.4 + e * 0.02
                tips = [(cx + math.cos(a + d) * (40 + e * 3), cy + math.sin(a + d) * (40 + e * 3))
                        for d in (-0.05, 0.05)]
                pygame.draw.polygon(s, (255, 240, 200), [(cx, cy)] + tips)
            glow = min(220, e * 2)
            self.layer.fill((glow, glow, glow, 0), special_flags=pygame.BLEND_RGBA_ADD)
            s.blit(self.layer, (random.randint(-6, 6), random.randint(-3, 3)))
            return
        if self.corpse is None:  # freeze the pose, then shatter it
            self.corpse = self.layer.copy()
            self.area = self.corpse.get_bounding_rect()
        k = e - 100
        if k < 90:
            self.corpse.set_alpha(255 - k * 255 // 90)
            a = self.area
            for x in range(a.left, a.right, 14):
                for y in range(a.top, a.bottom, 14):
                    pos = (x + (x - cx) * k * 0.035, y + (y - cy) * k * 0.025 + 0.04 * k * k)
                    s.blit(self.corpse, pos, (x, y, 14, 14))
        if k < 25:
            pygame.draw.circle(s, (255, 250, 230), (cx, cy), k * 22, max(1, 25 - k))

    def celebrate(self):
        """The fox lands, then hops for joy."""
        self.vy = min(13, self.vy + GRAV)
        self.y += self.vy
        self.ground = self.y >= FLOOR
        if self.ground:
            self.y, self.vy = FLOOR, 0
            if self.end > 180:
                self.vy, self.face = -9, -self.face
                self.burst(self.x, FLOOR, (255, 220, 120), 8)

    def draw_victory(self, s, font, big):
        age = self.end - 180
        for i in range(12):  # turning light rays
            a = i * math.tau / 12 + age * 0.01
            tips = [(W / 2 + math.cos(a + d) * 190, 150 + math.sin(a + d) * 190) for d in (-0.07, 0.07)]
            pygame.draw.polygon(s, (120, 95, 50), [(W / 2, 150)] + tips)
        colors = ((255, 210, 90), (255, 120, 140), (110, 230, 255), (170, 255, 140), (190, 140, 255))
        for i in range(90):  # confetti
            y = age * (2 + i % 4) - i * 17 % 300
            x = (i * 97 + math.sin(age * 0.05 + i) * 30) % W
            if 0 <= y < H:
                pygame.draw.rect(s, colors[i % 5], (x, y, 7, 4 + 5 * abs(math.sin(age * 0.2 + i))))
        k = min(1, age / 25)
        size = k + math.sin(k * math.pi) * 0.4  # pops in with a bounce
        title = big.render("VICTORY!", True, (255, 225, 110))
        title = pygame.transform.rotozoom(title, 0, max(0.05, size * 1.5))
        s.blit(title, title.get_rect(center=(W // 2, 150)))
        secs = self.fought // 60
        lines = ((self.over, 215, 30), (f"Time {secs // 60}:{secs % 60:02d}   |   Health left {self.hp}/{MAX_HP}", 245, 55),
                 (self.WIN_HINT, 285, 80))
        for text, y, when in lines:
            if age > when:
                img = font.render(text, True, (255, 245, 230))
                panel = img.get_rect(center=(W // 2, y)).inflate(24, 10)
                pygame.draw.rect(s, (20, 18, 30), panel, border_radius=6)
                s.blit(img, img.get_rect(center=(W // 2, y)))

    def draw_attacks(self, s):
        pass

    def draw_titles(self, s, font, big):
        if not (self.intro or self.morph):
            return
        pygame.draw.rect(s, (8, 6, 12), (0, 0, W, 60))
        pygame.draw.rect(s, (8, 6, 12), (0, H - 60, W, 60))
        if self.intro and self.intro < INTRO - 100:
            for text, fnt, y in ((self.NAME, big, 150), (self.TITLE, font, 195)):
                img = fnt.render(text, True, (255, 240, 220))
                s.blit(img, img.get_rect(center=(W // 2, y)))
        if self.intro:
            s.blit(font.render("J or SPACE to skip", True, (150, 145, 165)), (W - 180, H - 36))

    def draw_stage_details(self, s):
        """Shared arena dressing: layered floor, platform bevels and animated motes."""
        # Distant atmospheric bands give every arena a little depth.
        horizon = FLOOR - 5
        pygame.draw.line(s, (95, 111, 93), (0, horizon), (W, horizon), 2)
        for i in range(9):
            x = (i * 61 - self.t * 0.34) % (W + 30)
            y = 75 + (i * 47) % 245
            a = 0.5 + 0.5 * math.sin(self.t * 0.035 + i * 1.7)
            c = (int(80 + 35*a), int(100 + 40*a), int(105 + 35*a))
            pygame.draw.circle(s, c, (int(x), int(y)), 1 if i % 3 else 2)
        # Floor planks / stone seams and small edge highlights.
        for x in range(-((self.t // 2) % 80), W, 80):
            pygame.draw.line(s, (68, 69, 58), (x, FLOOR + 13), (x + 24, H), 1)
        pygame.draw.line(s, (145, 150, 111), (0, FLOOR + 2), (W, FLOOR + 2), 2)
        for p in self.platforms:
            pygame.draw.rect(s, (166, 177, 122), (p.x, p.y, p.w, 3), border_radius=2)
            pygame.draw.line(s, (45, 55, 48), (p.left + 5, p.bottom - 2), (p.right - 5, p.bottom - 2), 2)

    def draw_post_fx(self, s):
        """Keep the screen clean; gameplay cues and sound carry the feedback."""
        pygame.draw.line(s, (30, 45, 42), (0, 0), (W, 0), 3)

    def draw_enemy_motion_fx(self, s):
        """Shared animated telegraphs and attack motion accents for every boss."""
        if self.stagger_timer and not self.over:
            pulse = 0.5 + 0.5 * math.sin(self.t * 0.32)
            radius = 54 + int(pulse * 8)
            pygame.draw.ellipse(s, (105, 210, 245),
                                (self.bx - radius, self.by - 128, radius * 2, 112), 3)
            for i in range(8):
                a = self.t * 0.08 + i * math.tau / 8
                px = self.bx + math.cos(a) * (radius + 8)
                py = self.by - 72 + math.sin(a) * 38
                pygame.draw.circle(s, (190, 240, 255), (int(px), int(py)), 3)
        elif self.state == "tell" and not self.over:
            # Contracting/expanding ground marker makes the danger zone readable.
            total = 28 if self.bhp <= self.bmax / 2 else 42
            progress = 1 - max(0, self.timer) / max(1, total)
            pulse = 0.5 + 0.5 * math.sin(self.t * 0.28)
            radius = 34 + progress * 24 + pulse * 5
            color = (255, 115, 90) if self.bhp <= self.bmax / 2 else (255, 190, 105)
            pygame.draw.ellipse(s, (24, 20, 24),
                                (self.bx - radius - 12, FLOOR - 8, (radius + 12) * 2, 16))
            pygame.draw.ellipse(s, color,
                                (self.bx - radius, FLOOR - 10, radius * 2, 20), 2)
            pygame.draw.arc(s, (255, 235, 185),
                            (self.bx - radius - 7, FLOOR - 15, (radius + 7) * 2, 30),
                            self.t * 0.08, self.t * 0.08 + math.pi * 1.35, 2)
            for i in range(4):
                a = self.t * 0.09 + i * math.pi / 2
                px = self.bx + math.cos(a) * radius
                py = FLOOR - 9 + math.sin(a) * 5
                pygame.draw.circle(s, color, (int(px), int(py)), 3)
        elif self.state == "act" and not self.over:
            # Rotating marks at the feet add motion without a distracting full-screen flash.
            pulse = 0.5 + 0.5 * math.sin(self.t * 0.42)
            color = (255, 115, 85) if self.bhp <= self.bmax / 2 else (215, 175, 115)
            width = 2 if pulse < 0.8 else 3
            pygame.draw.ellipse(s, color,
                                (self.bx - 38 - pulse * 5, FLOOR - 7,
                                 76 + pulse * 10, 14), width)
            for i in range(3):
                a = self.t * 0.12 + i * math.tau / 3
                px = self.bx + math.cos(a) * 42
                py = FLOOR - 10 + math.sin(a) * 4
                pygame.draw.circle(s, color, (int(px), int(py)), 2)

    def draw(self, s, font, big):
        self.draw_backdrop(s)
        pygame.draw.rect(s, self.GROUND, (0, FLOOR, W, H - FLOOR))
        for p in self.platforms:
            pygame.draw.rect(s, self.LEDGE, p, border_radius=4)
        self.draw_stage_details(s)
        if self.env_t and not self.over:
            self.draw_env(s)
        for x, t in self.roots:
            if t <= 18:
                h = 170 * min(1, (19 - t) / 4, t / 5)
                pygame.draw.polygon(s, (170, 200, 80),
                                    [(x - 18, FLOOR), (x + 6, FLOOR - h), (x + 18, FLOOR)])
            else:
                for k in (-12, 0, 12):
                    pygame.draw.circle(s, (255, 90, 70),
                                       (x + k, FLOOR - 3 - random.randint(0, 7)), 3)
        # Soft contact shadows make jumps and landings easier to read.
        player_shadow_w = max(18, 42 - int(abs(self.y - FLOOR) * 0.12))
        pygame.draw.ellipse(s, (18, 22, 24),
                            (int(self.x - player_shadow_w / 2), FLOOR - 7,
                             player_shadow_w, 9))
        boss_shadow_w = max(28, 82 - int(abs(self.by - FLOOR) * 0.10))
        pygame.draw.ellipse(s, (18, 22, 24),
                            (int(self.bx - boss_shadow_w / 2), FLOOR - 8,
                             boss_shadow_w, 11))
        self.draw_enemy_motion_fx(s)
        self.draw_actor(s, font)
        # A brief, non-flashing afterimage emphasizes boss lunges and heavy hits.
        for bx, by, life in self.boss_trails:
            radius = 18 + (10 - life) * 4
            pygame.draw.circle(s, (225, 170, 110), (int(bx), int(by - 52)),
                               radius, 2)
        self.draw_attacks(s)
        self.draw_player(s)
        self.draw_arts(s)
        for p in self.shots:
            c = {"seed": (190, 230, 90), "wave": (255, 170, 80), "mine": (100, 240, 255)}[p["kind"]]
            x, y, r = p["x"], p["y"], p["r"]
            for k in (2, 1):  # short motion trail
                pygame.draw.circle(s, c, (int(x - p["vx"] * k * 1.5), int(y - p["vy"] * k * 1.5)),
                                   max(2, r - k * 3), 1)
            pts = []
            for k in range(8):
                ang = k * math.pi / 4 + self.t * 0.35
                rad = r * (1.3 if k % 2 == 0 else 0.65)
                pts.append((x + math.cos(ang) * rad, y + math.sin(ang) * rad))
            pygame.draw.polygon(s, c, pts)
            pygame.draw.circle(s, (245, 250, 220), (int(x), int(y)), max(2, r // 3))
            if p["kind"] == "wave":
                pygame.draw.ellipse(s, (255, 220, 150),
                                    (x - r * 1.8, y - 5, r * 3.6, 10), 2)
            elif p["kind"] == "mine":
                glow(s, (x, y), c, int(r * 1.4), 55)
        for b in self.bits:
            pygame.draw.circle(s, b[5], (int(b[0]), int(b[1])), 1 + b[4] // 8)
        if self.state == "act" and self.move == "dive" and self.by < FLOOR:
            pygame.draw.ellipse(s, (255, 90, 70), (self.bx - 45, FLOOR - 6, 90, 12), 3)
        if self.rage and not self.over and self.rage % 16 < 11:
            img = big.render("PHASE 2", True, (255, 110, 80))
            s.blit(img, img.get_rect(center=(W // 2, 130)))
        if self.env_t > self.ENV_TIME - 80 and not self.over and self.env_t % 16 < 11:
            img = font.render(self.ENV_NAME + "!", True, (255, 220, 120))
            s.blit(img, img.get_rect(center=(W // 2, 175)))
        # Polished HUD: framed player status and a segmented boss bar.
        panel(s, pygame.Rect(12, 12, 192, 74), fill=(10, 16, 22, 205), edge=(95, 139, 130), radius=10)
        s.blit(font.render("VITALITY", True, (180, 207, 190)), (23, 17))
        for i in range(MAX_HP):
            x, y = 31 + i * 17, 48
            active = i < self.hp
            shown = i < self.hp_display
            pulse = self.hp_pulse / 22
            col = (255, 135, 125) if active else (75, 79, 82)
            pygame.draw.circle(s, (28, 31, 37), (x, y), 7)
            # A fading outer pip shows the health value moving toward its new amount.
            if shown and not active:
                pygame.draw.circle(s, (170, 85, 82), (x, y), 5)
            if active and i >= self.hp_display:
                # New health blooms in over several frames.
                growth = min(1.0, max(0.0, self.hp_display - i))
                pygame.draw.circle(s, (105, 180, 145), (x, y), 5, 1)
                radius = max(2, int(5 * growth)) + int(pulse * 2)
            else:
                radius = 5 + int(pulse * 2) if active else 3
            pygame.draw.circle(s, col, (x, y), radius if active else 3)
            if active and radius >= 4:
                pygame.draw.circle(s, (255, 225, 210), (x - 1, y - 2), 2)
        s.blit(font.render("SPARK", True, (151, 211, 226)), (23, 62))
        for i in range(9):
            r = pygame.Rect(79 + i * 12, 64, 9, 10)
            pygame.draw.rect(s, (35, 55, 63), r, border_radius=2)
            if i < self.spark_display:
                fill_h = 4 + int(6 * min(1, self.spark_display - i))
                fill = pygame.Rect(r.x, r.bottom - fill_h, r.w, fill_h)
                pulse = self.spark_pulse / 18
                pygame.draw.rect(s, (70, 190, 225) if i < self.spark else (93, 221, 245),
                                 fill, border_radius=2)
                pygame.draw.line(s, (210, 250, 255), (r.x+2, r.y+2),
                                 (r.right-2, r.y+2), 1)
                if pulse:
                    pygame.draw.rect(s, (180, 245, 255), r.inflate(2, 2), 1, border_radius=3)
        time_text = font.render(f"TIME {self.fought // 3600:02d}:{(self.fought // 60) % 60:02d}", True, (222, 213, 174))
        s.blit(time_text, (218, 20))
        if self.hard_mode:
            hard_text = font.render("HARD MODE  x2 DAMAGE", True, (255, 130, 110))
            s.blit(hard_text, (218, 43))
        if self.soul:
            pygame.draw.rect(s, (39, 27, 58), (23, 81, 164, 4), border_radius=2)
            pygame.draw.rect(s, (183, 130, 255), (23, 81, 164 * self.soul / SOUL_TIME, 4), border_radius=2)

        # Poise meter: fills as attacks pressure the boss, then empties on stagger.
        poise_rect = pygame.Rect(390, 466, 180, 7)
        pygame.draw.rect(s, (28, 37, 43), poise_rect, border_radius=4)
        poise_ratio = 1.0 if self.stagger_timer else self.stagger / self.stagger_max
        poise_color = (130, 225, 255) if self.stagger_timer else (170, 195, 150)
        if poise_ratio > 0:
            pygame.draw.rect(s, poise_color,
                             (poise_rect.x, poise_rect.y, int(poise_rect.w * poise_ratio), poise_rect.h),
                             border_radius=4)
        poise_label = "STAGGERED!" if self.stagger_timer else "POISE"
        poise_text = pygame.font.Font(None, 16).render(poise_label, True, poise_color)
        s.blit(poise_text, poise_text.get_rect(center=(W // 2, 459)))

        boss_panel = pygame.Rect(270, 485, 420, 39)
        panel(s, boss_panel, fill=(10, 13, 20, 220), edge=(122, 91, 83), radius=8)
        name = font.render(self.NAME, True, (244, 222, 202))
        s.blit(name, name.get_rect(center=(W // 2, 493)))
        bar = pygame.Rect(284, 507, 392, 9)
        pygame.draw.rect(s, (48, 35, 39), bar, border_radius=4)
        ratio = max(0, min(1, self.bhp / self.bmax))
        if ratio:
            fill_rect = pygame.Rect(bar.x, bar.y, max(2, int(bar.w * ratio)), bar.h)
            ghost_ratio = max(ratio, min(1, self.bhp_display / self.bmax))
            ghost_w = int(bar.w * ghost_ratio)
            if ghost_w > fill_rect.w:
                pygame.draw.rect(s, (112, 52, 55),
                                 (fill_rect.right, bar.y, ghost_w - fill_rect.w, bar.h),
                                 border_radius=3)
            pygame.draw.rect(s, (194, 67, 66), fill_rect, border_radius=4)
            pygame.draw.rect(s, (255, 151, 117), (fill_rect.x, fill_rect.y, fill_rect.w, 2), border_radius=2)
        for i in range(1, 10):
            xx = bar.x + i * bar.w / 10
            pygame.draw.line(s, (35, 28, 34), (int(xx), bar.y), (int(xx), bar.bottom), 1)
        hint = "A/D move   SPACE jump   J slash   L dash   K heal   I ability   P pause   M menu"
        hint_img = font.render(hint, True, (184, 194, 185))
        hint_panel = pygame.Rect(W - hint_img.get_width() - 28, 10, hint_img.get_width() + 18, 28)
        panel(s, hint_panel, fill=(10, 15, 22, 185), edge=(65, 91, 89), radius=6, width=1)
        s.blit(hint_img, (hint_panel.x + 9, hint_panel.y + 5))
        self.draw_titles(s, font, big)
        if self.over and self.bhp <= 0 and self.end > 180:
            self.draw_victory(s, font, big)
        elif self.over and self.hp <= 0:
            for text, fnt, y in ((self.over, big, 210), ("R to fight again  |  M for boss select", font, 260)):
                img = fnt.render(text, True, (255, 240, 220))
                s.blit(img, img.get_rect(center=(W // 2, y)))
        self.draw_post_fx(s)


class Duelist(Game):
    """Shared rest -> warning -> attack cycle for the extra bosses."""
    HP, MOVES, EXTRA, DUR = 3000, (), (), {}

    def __init__(self):
        super().__init__()
        self.bhp = self.bmax = self.HP
        self.bhp_display = float(self.bhp)
        self.bolts, self.from_pos = [], (self.bx, self.by)

    def shoot(self, x, y, vx, vy, r=10, kind="seed", **more):
        self.shots.append(dict(x=x, y=y, vx=vx, vy=vy, r=r, kind=kind, **more))
        sound("projectile")

    def waves(self, x, speed=6):
        for d in (-1, 1):
            self.shoot(x, FLOOR - 14, d * speed, 0, 13, "wave")

    def idle(self):
        pass

    def extra(self):
        pass

    def begin(self, angry):
        pass

    def update_boss(self):
        angry = self.bhp <= self.bmax / 2
        self.timer -= 1
        self.flash = max(0, self.flash - 1)
        self.extra()
        if self.state != "act":
            self.bface = 1 if self.x > self.bx else -1
            self.idle()
        if self.state == "rest" and self.timer <= 0:
            moves = self.MOVES + (self.EXTRA if angry else ())
            pick = random.choice([m for m in moves if m != self.last])
            self.move = self.last = self.queue.pop(0) if self.queue else pick
            self.state, self.timer = "tell", 26 if angry else 40
        elif self.state == "tell" and self.timer <= 0:
            self.state, self.timer = "act", self.DUR[self.move]
            self.from_pos = (self.bx, self.by)
            self.begin(angry)
        elif self.state == "act":
            self.act(angry)
            if self.timer <= 0:
                self.state, self.timer = "rest", REST_ANGRY if angry else REST_CALM
        if box(self.bx, self.by, 60, 86).colliderect(box(self.x, self.y, 22, 38)) and not self.dash:
            self.hurt()

    def label(self, s, font):
        if self.state == "tell" and not self.over:
            img = font.render(self.move.upper() + "!", True, (255, 120, 100))
            s.blit(img, img.get_rect(center=(self.bx, self.by - 140)))

    def tint(self, color):
        flashing = self.flash or (self.state == "tell" and self.timer % 8 < 4)
        return (255, 235, 200) if flashing else color


class Moth(Duelist):
    SOUND_THEME = "storm"
    NAME, HP, OPENERS = "STORM MOTH", 1800, ("tempest", "spiral")
    MOVES, EXTRA = ("swoop", "orbs", "bolt"), ("tempest", "spiral")
    GROUND, LEDGE = (52, 56, 76), (120, 130, 165)
    ENV_NAME = "GALE"
    TITLE, FLIES = "Voice of the Thunderhead", True

    def entry(self, p):  # spirals down from the clouds
        return math.sin(p * 9) * (1 - p) * 220, -(1 - p) * 420

    def env_start(self, angry):
        self.env_data = random.choice((-1, 1))

    def env_step(self, angry):
        push = self.env_data * (3 if angry else 2)
        self.x = max(LEFT, min(RIGHT, self.x + push))

    def draw_env(self, s):
        d = self.env_data
        for i in range(45):
            x = (i * 149 + d * self.t * 17) % W
            y = i * 83 % FLOOR
            pygame.draw.line(s, (170, 200, 240), (x, y), (x + d * 34, y + 5), 2)
        for i in range(3):  # arrows show the wind direction
            x = W // 2 + (i - 1) * 40
            pygame.draw.lines(s, (255, 220, 120), False, [(x - d * 8, 190), (x + d * 8, 200), (x - d * 8, 210)], 4)

    def draw_backdrop(self, s):  # rooftop in a storm
        flash = self.t % 330 < 5
        s.fill((70, 75, 115) if flash else (18, 20, 44))
        for i in range(9):
            x = (i * 170 + self.t * (0.3 + i % 3 * 0.2)) % (W + 240) - 120
            pygame.draw.ellipse(s, (40, 42, 72), (x, 40 + i * 37 % 120, 220, 60))
        for i in range(11):  # distant towers
            top = 270 + i * 67 % 130
            pygame.draw.rect(s, (28, 30, 56), (i * 92, top, 60, FLOOR - top))
            pygame.draw.rect(s, (230, 200, 110), (i * 92 + 18, top + 20, 8, 10))
        for i in range(60):  # rain
            x = (i * 97 - self.t * 3) % W
            y = (i * 59 + self.t * 11) % FLOOR
            pygame.draw.line(s, (80, 100, 150), (x, y), (x - 3, y + 11))
    DUR = {"swoop": 60, "orbs": 60, "bolt": 60, "tempest": 140, "spiral": 100}

    def idle(self):
        if self.state == "rest":
            self.wander(4.5 if self.bhp <= self.bmax / 2 else 3)
        self.by += (320 + math.sin(self.t * 0.06) * 20 - self.by) * 0.08

    def begin(self, angry):
        if self.move == "swoop":
            self.target = max(65, min(895, 2 * self.x - self.bx))
        if self.move == "bolt":
            spots = [self.x] + [random.randint(60, 900) for _ in range(5 if angry else 3)]
            self.bolts = [[x, 52] for x in spots]
        if self.move == "tempest":
            d = random.choice((1, -1))
            self.bolts = [[480 + d * (i * 95 - 430), 45 + i * 9] for i in range(10)]

    def act(self, angry):
        if self.move == "swoop":
            k, (sx, sy) = 1 - self.timer / 60, self.from_pos
            self.bx = sx + (self.target - sx) * k
            self.by = sy + math.sin(math.pi * k) * (FLOOR - sy)
        if self.move == "orbs" and self.timer % 20 == 0:
            n = 12 if angry else 8
            for i in range(n):
                a = i * math.tau / n + self.timer
                self.shoot(self.bx, self.by - 50, math.cos(a) * 4, math.sin(a) * 4)
        if self.move == "spiral" and self.timer % 5 == 0:
            for a in (self.timer * 0.11, self.timer * 0.11 + math.pi):
                self.shoot(self.bx, self.by - 50, math.cos(a) * 4, math.sin(a) * 4, 8)

    def extra(self):
        for b in self.bolts:
            b[1] -= 1
            if 0 < b[1] <= 12 and abs(self.x - b[0]) < 29:
                self.hurt()
        self.bolts = [b for b in self.bolts if b[1] > 0]

    def draw_boss(self, s, font):
        # Storm Moth: layered wings, luminous markings and a segmented body.
        for x, t in [] if self.over else self.bolts:
            if t <= 12:
                pts = [(x + (0 if i % 2 else random.randint(-14, 14)), i * FLOOR / 8) for i in range(9)]
                pygame.draw.lines(s, (255, 250, 150), False, pts, 14)
                pygame.draw.lines(s, (255, 255, 225), False, pts, 3)
            elif t % 8 < 5:
                pygame.draw.line(s, (130, 120, 190), (x, 0), (x, FLOOR), 2)
        x, y = int(self.bx), int(self.by - 50)
        flap = math.sin(self.t * (0.6 if self.state == "act" else 0.25)) * 28
        phase_glow = self.bhp <= self.bmax / 2
        wing = self.tint((130, 105, 205))
        edge = (225, 215, 255) if not phase_glow else (255, 145, 220)
        # Four distinct wing lobes with inner panels and vein lines.
        for d in (-1, 1):
            top = (x + d * 8, y - 24)
            outer = (x + d * 88, y - 45 - flap)
            lower = (x + d * 66, y + 38 - flap / 3)
            pygame.draw.polygon(s, (55, 42, 100), [top, outer, lower, (x + d * 8, y + 8)])
            pygame.draw.polygon(s, wing, [top, (x + d * 68, y - 35 - flap), lower, (x + d * 12, y + 2)])
            pygame.draw.polygon(s, edge, [top, outer, lower], 3)
            pygame.draw.line(s, (245, 225, 255), top, (x + d * 60, y - 2 - flap / 2), 2)
            pygame.draw.line(s, (205, 185, 245), (x + d * 22, y - 8), lower, 2)
            pygame.draw.circle(s, (255, 225, 120), (x + d * 55, int(y - 18 - flap / 2)), 7)
            pygame.draw.circle(s, (255, 245, 190), (x + d * 55, int(y - 18 - flap / 2)), 3)
        # Fuzzy thorax, abdomen plates, head and antennae.
        pygame.draw.ellipse(s, (45, 35, 80), (x - 19, y - 28, 38, 78))
        pygame.draw.ellipse(s, self.tint((100, 75, 145)), (x - 15, y - 32, 30, 70))
        for i in range(4):
            yy = y - 5 + i * 13
            pygame.draw.arc(s, (190, 165, 225), (x - 12, yy - 7, 24, 15), 0, math.pi, 2)
        pygame.draw.circle(s, self.tint((175, 145, 205)), (x, y - 38), 17)
        pygame.draw.circle(s, (255, 230, 110), (x + self.bface * 7, y - 40), 5)
        pygame.draw.circle(s, (255, 255, 225), (x + self.bface * 8, y - 41), 2)
        for d in (-1, 1):
            pygame.draw.lines(s, (225, 215, 255), False,
                              [(x + d * 5, y - 51), (x + d * 17, y - 66),
                               (x + d * 25, y - 70 + math.sin(self.t * .08 + d) * 3)], 2)
        # Glowing abdomen core pulses harder in phase two.
        core_r = 7 + int(2 * math.sin(self.t * .18)) + (3 if phase_glow else 0)
        glow(s, (x, y + 3), (180, 125, 255) if not phase_glow else (255, 90, 190), 18, 85)
        pygame.draw.circle(s, (245, 220, 255), (x, y + 3), core_r)
        self.label(s, font)


class Colossus(Duelist):
    SOUND_THEME = "forge"
    NAME, HP, OPENERS = "CINDER COLOSSUS", 3200, ("magma", "meteor")
    MOVES, EXTRA = ("charge", "toss", "stomp"), ("meteor", "magma")
    GROUND, LEDGE = (58, 36, 34), (150, 90, 60)
    ENV_NAME = "ERUPTION"
    TITLE = "Heart of the Ember Forge"

    def entry(self, p):  # drops from the cavern roof
        return 0, -(1 - p * p) * 520

    def env_start(self, angry):
        self.env_data = 190 if angry else 130  # lava width on each side

    def env_step(self, angry):
        if self.env_t == self.ENV_TIME - 70:  # ledges break and reform
            shift = random.randint(-50, 50)
            self.platforms = [pygame.Rect(x + shift, random.randint(345, 375), 130, 12)
                              for x in (90, 415, 740)]
            self.shake = 18
        if self.y >= FLOOR - 2 and not self.env_data < self.x < W - self.env_data:
            self.hurt()

    def env_end(self):
        self.platforms = list(PLATFORMS)

    def draw_env(self, s):
        w, warning = self.env_data, self.env_t > self.ENV_TIME - 70
        for left in (0, W - w):
            if not warning:
                pygame.draw.rect(s, (255, 100, 30), (left, FLOOR - 5, w, H - FLOOR + 5))
                for i in range(left + 12, left + w, 30):
                    r = 4 + math.sin(self.t * 0.15 + i) * 4
                    pygame.draw.circle(s, (255, 200, 70), (i, FLOOR - 4), int(r))
            elif self.env_t % 12 < 7:
                pygame.draw.rect(s, (255, 90, 40), (left, FLOOR - 4, w, 6))

    def draw_backdrop(self, s):  # volcanic forge
        s.fill((36, 16, 20))
        for i in range(8):  # glow rising from below
            pygame.draw.rect(s, (40 + i * 9, 18 + i * 3, 20), (0, 300 + i * 22, W, 22))
        for i in range(16):  # stalactites
            x, length = i * 64, 50 + i * 53 % 110
            pygame.draw.polygon(s, (60, 32, 32), [(x, 0), (x + 56, 0), (x + 26, length)])
        for x in (200, 700):  # lava falls
            pygame.draw.rect(s, (200, 70, 25), (x, 0, 22, FLOOR))
            for y in range(int(self.t * 4 % 60), FLOOR, 60):
                pygame.draw.rect(s, (255, 170, 60), (x + 6, y, 8, 26))
        for i in range(35):  # embers
            x = (i * 131 + math.sin(self.t * 0.03 + i) * 30) % W
            y = (i * 67 - self.t * 1.2) % FLOOR
            pygame.draw.circle(s, (255, 140, 50), (int(x), int(y)), 2)
    DUR = {"charge": 60, "toss": 60, "stomp": 75, "meteor": 100, "magma": 110}

    def idle(self):
        if self.state == "rest":
            self.wander(2.8 if self.bhp <= self.bmax / 2 else 1.8)

    def begin(self, angry):
        if self.move == "charge":
            self.bvx = self.bface * (14 if angry else 11)

    def act(self, angry):
        if self.move == "charge":
            self.bx += self.bvx
            if not 65 < self.bx < 895:  # crashed into the wall
                self.bx = max(65, min(895, self.bx))
                self.waves(self.bx)
                self.timer, self.shake = 0, 18
        if self.move == "toss" and self.timer % (12 if angry else 18) == 0:
            vy = (self.y - self.by + 70) / 50 - 0.35 * 25
            self.shoot(self.bx, self.by - 90, (self.x - self.bx) / 50, vy, 12, g=0.35, bomb=True)
        if self.move == "stomp" and self.timer % 25 == 0:
            self.waves(self.bx, 8 if angry else 6)
            self.shake = 12
        if self.move == "meteor" and self.timer % 12 == 0:
            x = self.x if self.timer % 36 == 0 else random.randint(50, 910)
            self.shoot(x, -20, 0, 3, 13, g=0.12, bomb=True)
        if self.move == "magma" and self.timer <= 50 and self.y >= FLOOR - 2:
            self.hurt()  # only platforms and the air are safe

    def extra(self):
        for p in self.shots[:]:
            if p.get("bomb") and p["vy"] > 0 and p["y"] >= FLOOR - 12:
                self.shots.remove(p)
                self.waves(p["x"], 4)
                self.burst(p["x"], FLOOR, (255, 130, 60), 10)

    def draw_boss(self, s, font):
        if self.state == "act" and self.move == "magma" and not self.over:
            if self.timer <= 50:
                for x0 in range(0, W, 24):
                    h = 16 + math.sin(self.t * 0.4 + x0) * 9
                    pygame.draw.polygon(s, (255, 120, 40), [(x0, FLOOR), (x0 + 12, FLOOR - h), (x0 + 24, FLOOR)])
                    pygame.draw.line(s, (255, 220, 90), (x0 + 12, FLOOR - h), (x0 + 12, FLOOR - 2), 2)
            elif self.timer % 10 < 6:
                pygame.draw.rect(s, (255, 70, 40), (0, FLOOR - 4, W, 6))
        x, y = int(self.bx), int(self.by)
        walk = math.sin(self.t * 0.5) * 8 if (self.state == "act" and self.move == "charge") or (self.state == "rest" and not self.over) else 0
        bob = math.sin(self.t * 0.07) * 3
        phase_two = self.bhp <= self.bmax / 2
        armor = self.tint((105, 78, 76))
        armor_light = self.tint((155, 105, 86))
        dark = (48, 35, 38)
        ember = (255, 115, 35) if not phase_two else (255, 65, 25)
        # Heavy legs with layered greaves and glowing joints.
        for d in (-1, 1):
            lx = x + d * 23 + int(walk * d)
            pygame.draw.rect(s, dark, (lx - 13, y - 36, 26, 38), border_radius=5)
            pygame.draw.rect(s, armor, (lx - 11, y - 34, 22, 31), border_radius=4)
            pygame.draw.line(s, armor_light, (lx - 8, y - 28), (lx + 7, y - 28), 3)
            pygame.draw.rect(s, (75, 49, 43), (lx - 16, y - 7, 32, 9), border_radius=3)
            pygame.draw.circle(s, ember, (lx, y - 38), 4)
        # Broad torso and overlapping chest plates.
        body_rect = pygame.Rect(x - 48, int(y - 112 + bob), 96, 82)
        pygame.draw.rect(s, dark, body_rect.inflate(8, 6), border_radius=13)
        pygame.draw.rect(s, armor, body_rect, border_radius=12)
        pygame.draw.polygon(s, armor_light, [(x - 42, y - 105 + bob), (x, y - 116 + bob), (x + 42, y - 105 + bob), (x + 31, y - 75 + bob), (x, y - 65 + bob), (x - 31, y - 75 + bob)])
        pygame.draw.polygon(s, (75, 48, 45), [(x - 29, y - 96 + bob), (x, y - 104 + bob), (x + 29, y - 96 + bob), (x + 21, y - 77 + bob), (x, y - 70 + bob), (x - 21, y - 77 + bob)])
        # Molten cracks radiate from the heart.
        pygame.draw.line(s, ember, (x - 18, y - 95 + bob), (x - 7, y - 82 + bob), 3)
        pygame.draw.line(s, (255, 210, 90), (x - 7, y - 82 + bob), (x + 4, y - 92 + bob), 2)
        pygame.draw.line(s, ember, (x + 4, y - 92 + bob), (x + 18, y - 78 + bob), 3)
        core = 11 + int(3 * math.sin(self.t * .18)) + (4 if phase_two else 0)
        glow(s, (x, int(y - 87 + bob)), ember, 27, 115)
        pygame.draw.circle(s, (255, 225, 125), (x, int(y - 87 + bob)), core)
        pygame.draw.circle(s, (255, 250, 210), (x, int(y - 87 + bob)), max(3, core // 2))
        # Massive arms, shoulder pauldrons and fists; tell pose raises the arms.
        raise_amt = 28 if self.state == "tell" else (18 if self.state == "act" and self.move in ("stomp", "magma") else 0)
        for d in (-1, 1):
            shoulder = (x + d * 48, int(y - 91 + bob))
            elbow = (x + d * 66, int(y - 61 - raise_amt + bob))
            fist = (x + d * 68, int(y - 37 - raise_amt + bob))
            pygame.draw.line(s, dark, shoulder, elbow, 25)
            pygame.draw.line(s, armor_light, shoulder, elbow, 18)
            pygame.draw.circle(s, armor, elbow, 15)
            pygame.draw.circle(s, dark, fist, 17)
            pygame.draw.circle(s, armor, fist, 14)
            pygame.draw.line(s, ember, (fist[0] - 7, fist[1] - 4), (fist[0] + 7, fist[1] + 4), 3)
            pygame.draw.polygon(s, armor_light, [(shoulder[0] - 17, shoulder[1] - 8), (shoulder[0], shoulder[1] - 25), (shoulder[0] + d * 20, shoulder[1] - 4), (shoulder[0] + d * 8, shoulder[1] + 13)])
        # Squared helmet, brow ridge, horns and bright furnace eyes.
        head_y = int(y - 139 + bob)
        pygame.draw.polygon(s, dark, [(x - 28, head_y + 12), (x - 23, head_y - 15), (x, head_y - 27), (x + 23, head_y - 15), (x + 28, head_y + 12), (x + 17, head_y + 31), (x - 17, head_y + 31)])
        pygame.draw.polygon(s, armor_light, [(x - 22, head_y + 10), (x - 18, head_y - 12), (x, head_y - 21), (x + 18, head_y - 12), (x + 22, head_y + 10), (x + 13, head_y + 24), (x - 13, head_y + 24)])
        for d in (-1, 1):
            pygame.draw.polygon(s, (75, 45, 40), [(x + d * 16, head_y - 10), (x + d * 39, head_y - 32), (x + d * 31, head_y + 1)])
            pygame.draw.line(s, (210, 125, 75), (x + d * 17, head_y - 9), (x + d * 34, head_y - 27), 4)
            pygame.draw.line(s, (255, 225, 120), (x + d * 7, head_y + 1), (x + d * 17, head_y + 1), 5)
        pygame.draw.rect(s, (50, 35, 36), (x - 10, head_y + 12, 20, 8), border_radius=3)
        pygame.draw.line(s, (255, 150, 65), (x - 6, head_y + 16), (x + 6, head_y + 16), 2)
        # Phase two adds glowing fissures and a hotter crown.
        if phase_two:
            for d in (-1, 1):
                pygame.draw.line(s, (255, 75, 25), (x + d * 23, head_y - 7), (x + d * 31, head_y - 21), 3)
            glow(s, (x, head_y - 17), (255, 65, 20), 48, 70)
        self.label(s, font)


BOSSES = (Game, Moth, Colossus)
CARDS = [pygame.Rect(75 + i * 280, 150, 250, 280) for i in range(3)]
PREVIEWS = [boss() for boss in BOSSES]  # only used to draw the portraits



def draw_achievement_panel(s, font):
    """Draw a compact, two-column achievement journal without overlapping text."""
    veil = pygame.Surface((W, H), pygame.SRCALPHA)
    veil.fill((3, 8, 13, 205))
    s.blit(veil, (0, 0))

    card = pygame.Rect(65, 28, 830, 484)
    panel(s, card, fill=(9, 18, 25, 250), edge=(143, 176, 133), radius=16, width=3)

    title_font = pygame.font.Font(None, 34)
    name_font = pygame.font.Font(None, 20)
    detail_font = pygame.font.Font(None, 16)
    small_font = pygame.font.Font(None, 19)

    heading = title_font.render("ACHIEVEMENT JOURNAL", True, (255, 225, 155))
    s.blit(heading, heading.get_rect(center=(W // 2, 66)))

    unlocked = set(PROFILE.data["achievements"]) if PROFILE is not None else set()
    total = len(ACHIEVEMENTS)
    count = sum(1 for key in ACHIEVEMENTS if key in unlocked)
    progress = small_font.render(f"UNLOCKED  {count} / {total}", True, (170, 204, 180))
    s.blit(progress, progress.get_rect(center=(W // 2, 101)))

    entries = list(ACHIEVEMENTS.items())
    columns = 3
    rows = (len(entries) + columns - 1) // columns
    card_width = 258
    col_gap = 17
    start_x = (W - (columns * card_width + (columns - 1) * col_gap)) // 2
    start_y = 122
    row_step = 58
    entry_height = 52

    def wrap_text(text, text_font, max_width):
        words = text.split()
        lines = []
        current = ""
        for word in words:
            candidate = word if not current else current + " " + word
            if text_font.size(candidate)[0] <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines[:2]

    for idx, (key, (achievement_title, desc)) in enumerate(entries):
        row = idx // columns
        col = idx % columns
        x = start_x + col * (card_width + col_gap)
        y = start_y + row * row_step
        is_unlocked = key in unlocked

        entry_rect = pygame.Rect(x, y, card_width, entry_height)
        fill = (19, 39, 34, 245) if is_unlocked else (16, 25, 31, 235)
        edge = (91, 151, 112) if is_unlocked else (55, 75, 79)
        panel(s, entry_rect, fill=fill, edge=edge, radius=9, width=2)

        status = "UNLOCKED" if is_unlocked else "LOCKED"
        status_color = (155, 230, 175) if is_unlocked else (125, 139, 145)
        name = name_font.render(f"{status}  |  {achievement_title}", True, status_color)
        s.blit(name, (x + 10, y + 7))

        detail_color = (174, 190, 181) if is_unlocked else (112, 126, 130)
        for line_no, line in enumerate(wrap_text(desc, detail_font, card_width - 20)):
            detail = detail_font.render(line, True, detail_color)
            s.blit(detail, (x + 10, y + 31 + line_no * 12))

    close = small_font.render("G  /  ESC  TO CLOSE", True, (201, 210, 195))
    s.blit(close, close.get_rect(center=(W // 2, 488)))


def draw_menu(s, font, big, choice, show_achievements=False, hard_mode=False):
    tick = pygame.time.get_ticks() / 1000.0
    s.fill((12, 19, 27))
    # Layered dusk sky and distant greenhouse ribs.
    for y in range(H):
        q = y / H
        col = (int(14 + 15*q), int(25 + 17*q), int(34 + 12*q))
        pygame.draw.line(s, col, (0, y), (W, y))
    for i in range(9):
        x = i * 125 - 20
        pygame.draw.arc(s, (39, 67, 64), (x, 35, 170, 300), math.pi, math.tau, 3)
    for i in range(34):
        x = (i * 137 + tick * (8 + i % 4 * 3)) % W
        y = (i * 71 + math.sin(tick + i) * 16) % 450
        pygame.draw.circle(s, (86, 133, 112), (int(x), int(y)), 1 + (i % 4 == 0))
    # Title plate and animated underline.
    title = big.render("RUST GARDENER", True, (239, 226, 194))
    shadow = big.render("RUST GARDENER", True, (8, 12, 17))
    s.blit(shadow, shadow.get_rect(center=(W//2 + 3, 68)))
    s.blit(title, title.get_rect(center=(W//2, 65)))
    subtitle = font.render("A LITTLE KNIGHT. A VERY UNFRIENDLY GREENHOUSE.", True, (142, 184, 164))
    s.blit(subtitle, subtitle.get_rect(center=(W//2, 112)))
    pygame.draw.line(s, (105, 153, 125), (310, 132), (650, 132), 2)
    info = (("Shears, thorns and seeds", (167, 125, 82)),
            ("Flying: lightning and orbs", (143, 125, 207)),
            ("Heavy: embers and magma", (211, 105, 75)))
    for i, (card, boss, (desc, accent)) in enumerate(zip(CARDS, BOSSES, info)):
        selected = i == choice
        lift = 5 * math.sin(tick * 2.2 + i * 1.8) if selected else 2 * math.sin(tick * 1.7 + i)
        r = card.move(0, -int(lift))
        # Card shadow, body, top accent and selection halo.
        pygame.draw.rect(s, (5, 9, 14), r.move(0, 8), border_radius=15)
        pygame.draw.rect(s, (24, 34, 43), r, border_radius=15)
        pygame.draw.rect(s, accent if selected else (58, 79, 76), r, 2 if selected else 1, border_radius=15)
        pygame.draw.rect(s, accent, (r.x + 2, r.y + 2, r.w - 4, 6), border_radius=3)
        if selected:
            glow(s, (r.centerx, r.y + 95), accent, 68, 75)
            tag = font.render("SELECTED", True, (255, 231, 184))
            s.blit(tag, tag.get_rect(center=(r.centerx, r.bottom - 17)))
        number = big.render(str(i + 1), True, (*accent,))
        number.set_alpha(80)
        s.blit(number, (r.x + 12, r.y + 12))
        # Small portrait stage, with the boss preview animated on its own clock.
        pygame.draw.ellipse(s, (10, 17, 22), (r.x + 35, r.y + 45, 180, 125))
        pygame.draw.ellipse(s, accent, (r.x + 35, r.y + 45, 180, 125), 1)
        model = PREVIEWS[i]
        model.t += 1
        model.bx = r.centerx - (25 if i == 0 else 0) + math.sin(tick * 1.4 + i) * 4
        model.by = r.y + (175 if i == 1 else 188) + math.sin(tick * 2 + i) * 3
        model.bface = 1
        model.draw_boss(s, font)
        label = font.render(boss.NAME, True, (247, 231, 208))
        s.blit(label, label.get_rect(center=(r.centerx, r.y + 225)))
        sub = font.render(desc, True, (157, 174, 166))
        s.blit(sub, sub.get_rect(center=(r.centerx, r.y + 252)))
    mode_label = "HARD MODE: ON  |  H TOGGLE" if hard_mode else "HARD MODE: OFF  |  H TOGGLE"
    mode_color = (255, 135, 115) if hard_mode else (170, 198, 177)
    mode_img = font.render(mode_label, True, mode_color)
    s.blit(mode_img, mode_img.get_rect(center=(W // 2, 438)))
    if PROFILE is not None:
        d = PROFILE.data
        summary = font.render(f"BOSS WINS {d['total_wins']}   ATTEMPTS {d['total_attempts']}", True, (221, 213, 177))
        s.blit(summary, summary.get_rect(center=(W // 2, 455)))
    draw_button(s, MENU_TUTORIAL_BUTTON, "TUTORIAL  (T)", font)
    if show_achievements and PROFILE is not None:
        draw_achievement_panel(s, font)
    footer = "1 / 2 / 3 or click to fight     A/D + ENTER     T tutorial     B practice     G achievements"
    foot = font.render(footer, True, (169, 187, 174))
    panel(s, pygame.Rect((W-foot.get_width())//2 - 18, 467, foot.get_width()+36, 34),
          fill=(8, 14, 20, 205), edge=(68, 104, 91), radius=8, width=1)
    s.blit(foot, foot.get_rect(center=(W//2, 484)))


class Tutorial(Game):
    """Practice room: a dummy that never fights back and one lesson at a time."""
    COUNTS_FOR_ACHIEVEMENTS = False
    NAME = "TRAINING DUMMY"
    LESSONS = (
        ("Move with A and D", lambda g: g.walked > 250),
        ("Press SPACE, then SPACE again in the air to double jump", lambda g: not g.air_jump and not g.ground),
        ("Press J to slash the dummy (hold W to slash upward)", lambda g: g.hits >= 3),
        ("Jump over the dummy and press S + J to pogo off it", lambda g: g.pogo),
        ("Press L to dash", lambda g: g.dash > 0),
        ("Press I to fire a spark burst (the blue meter powers abilities)",
         lambda g: any(p["kind"] == "mine" for p in g.shots)),
        ("Hold W and press I to cast Soul Slash", lambda g: g.soul > 0),
        ("Hold S and press I to use Meteor Slam", lambda g: g.quake is not None),
        ("You are hurt: press K to heal", lambda g: g.hp == MAX_HP),
    )
    HEAL = len(LESSONS) - 1

    def __init__(self):
        super().__init__()
        self.intro, self.bx = 0, 600.0
        self.step = self.wait = self.walked = self.hits = 0
        self.pogo = False

    def damage_boss(self, dmg, poise=1.6):  # the dummy never loses health; ignore stagger pressure
        self.stop, self.shake = 2, 2
        sound("boss_hit")
        self.burst(self.bx, self.by - 50, (255, 220, 150), 12)
        if self.atk:
            self.hits += 1
            self.pogo = self.pogo or self.aim[1] == 1

    def update_boss(self):
        self.flash = max(0, self.flash - 1)

    def update_env(self):
        pass

    def update(self, keys):
        super().update(keys)
        if not self.heal and not self.cast:
            self.spark = 9  # unlimited practice
        if self.step >= len(self.LESSONS):
            return
        if self.wait:
            self.wait -= 1
            if not self.wait:  # set up the next lesson
                self.step += 1
                self.walked = self.hits = self.soul = 0
                self.pogo = False
                if self.step == self.HEAL:
                    self.hp = MAX_HP - 3
            return
        if self.step == 0:
            self.walked += abs(self.vx)
        if self.LESSONS[self.step][1](self):
            self.wait = 50

    def draw(self, s, font, big):
        super().draw(s, font, big)
        panel = pygame.Rect(180, 80, 600, 86)
        pygame.draw.rect(s, (20, 18, 30), panel, border_radius=10)
        pygame.draw.rect(s, (255, 220, 120), panel, 2, border_radius=10)
        total = len(self.LESSONS)
        if self.step >= total:
            title, text = "TRAINING COMPLETE", "Press ENTER to fight the practice boss"
        else:
            title = "NICE!" if self.wait else f"TUTORIAL  {self.step + 1} / {total}"
            text = self.LESSONS[self.step][0]
        for line, y, color in ((title, 100, (255, 220, 120)), (text, 125, (255, 245, 230)),
                               ("R to practise again" if self.step >= total else "ENTER to skip the tutorial  |  P to pause",
                                150, (140, 135, 160))):
            img = font.render(line, True, color)
            s.blit(img, img.get_rect(center=(W // 2, y)))

    def draw_boss(self, s, font):
        x, y = int(self.bx), int(self.by)
        bob = math.sin(self.t * .10) * 2
        # Carved wooden practice post, weighted base and straw fringe.
        pygame.draw.ellipse(s, (20, 28, 30), (x-42, y-8, 84, 17))
        pygame.draw.rect(s, (91, 58, 39), (x-29, y-15, 58, 17), border_radius=5)
        pygame.draw.rect(s, (145, 102, 61), (x-5, y-118+bob, 10, 105), border_radius=4)
        pygame.draw.line(s, (202, 157, 94), (x-2, y-110+bob), (x-2, y-20), 2)
        pygame.draw.line(s, (62, 48, 39), (x-35, y-91+bob), (x+35, y-91+bob), 10)
        pygame.draw.line(s, (181, 132, 77), (x-34, y-95+bob), (x+34, y-95+bob), 3)
        # Straw bundles at the shoulders and crown.
        for side in (-1, 1):
            for k in range(4):
                sx, sy = x + side*(25+k*2), int(y-103+bob+k*5)
                pygame.draw.line(s, (207, 177, 105), (sx, sy), (sx+side*13, sy-8+k*3), 2)
        pygame.draw.circle(s, (177, 133, 81), (x, int(y-122+bob)), 19)
        pygame.draw.circle(s, (220, 185, 124), (x, int(y-122+bob)), 15, 2)
        # Painted target rings and friendly stitched face.
        for r in (13, 8, 3):
            pygame.draw.circle(s, (174, 68, 58), (x, int(y-72+bob)), r, 2)
        pygame.draw.circle(s, (35, 31, 29), (x-6, int(y-126+bob)), 2)
        pygame.draw.circle(s, (35, 31, 29), (x+6, int(y-126+bob)), 2)
        pygame.draw.arc(s, (75, 49, 37), (x-6, int(y-123+bob), 12, 8), 0, math.pi, 2)
        pygame.draw.line(s, (122, 85, 52), (x-21, y-15), (x-28, y), 4)
        pygame.draw.line(s, (122, 85, 52), (x+21, y-15), (x+28, y), 4)


class Mentor(Duelist):
    COUNTS_FOR_ACHIEVEMENTS = False
    SOUND_THEME = "forge"
    """A slow practice boss that explains each boss mechanic as it happens."""
    NAME, HP, OPENERS = "THE OLD MENTOR", 1000, ("bell",)
    TITLE = "Learn how a boss fight works"
    GROUND, LEDGE, ENV_NAME = (74, 52, 44), (170, 120, 80), "INK SPILL"
    WIN_HINT = "Press ENTER to choose a real boss  |  R to practise again"
    MOVES, EXTRA = ("sweep", "lantern", "seal", "palm"), ("bell",)
    DUR = {"sweep": 135, "lantern": 90, "seal": 110, "palm": 55, "bell": 85}
    TIPS = {"sweep": "A boss warns you first. A STAFF will sweep the floor: jump over it.",
            "lantern": "Falling LANTERNS can be broken with J, or simply avoided.",
            "seal": "SEALS mark where you stand, then burst. Keep moving.",
            "palm": "He will vanish and strike beside you. Dash away with L.",
            "bell": "Phase 2 adds new attacks. Leave the BELL's shadow, then jump the waves."}

    def __init__(self):
        super().__init__()
        self.platforms = [pygame.Rect(x, y, 140, 12) for x, y in ((110, 370), (410, 320), (710, 370))]
        self.sweep, self.side, self.bell = 0, 1, [0, 0]

    def hurt(self, dmg=1):
        super().hurt(dmg)
        if self.hp <= 2:  # you cannot lose the lesson
            self.hp, self.over = MAX_HP, None

    def update_boss(self):
        if self.state == "rest" and not self.queue:  # teach the attacks in order
            moves = self.MOVES + (self.EXTRA if self.bhp <= self.bmax / 2 else ())
            i = moves.index(self.last) + 1 if self.last in moves else 0
            self.queue = [moves[i % len(moves)]]
        before = self.state
        super().update_boss()
        if before == "rest" and self.state == "tell":
            self.timer = 80  # long warning so there is time to read
            self.side = 1 if self.x > W / 2 else -1  # staff comes from the far side

    def begin(self, angry):
        self.sweep = 0 if self.side > 0 else W
        self.bell = [self.x, -20]

    def act(self, angry):
        me = box(self.x, self.y, 22, 38)
        if self.move == "sweep" and self.timer < 115:
            self.sweep += self.side * 9
            if me.colliderect(box(self.sweep, FLOOR, 26, 55)):
                self.hurt()
        if self.move == "lantern" and self.timer % 15 == 0:
            x = max(40, min(920, self.x + random.randint(-220, 220)))
            self.shoot(x, -20, 0, 2.6, 13)
        if self.move == "seal" and self.timer % 30 == 0 and self.timer > 40:
            self.bolts.append([self.x, self.y - 20, 45])
        if self.move == "palm":
            if self.timer == 42:  # vanish and reappear beside the player
                self.burst(self.bx, self.by - 50, (200, 200, 230), 25)
                self.bface = 1 if self.x > 160 else -1
                self.bx = max(65, min(895, self.x - self.bface * 120))
                self.burst(self.bx, self.by - 50, (200, 200, 230), 25)
            if 6 < self.timer < 20 and not self.dash:
                if me.colliderect(box(self.bx + self.bface * 75, self.by - 20, 90, 46)):
                    self.hurt()
        if self.move == "bell" and self.timer < 45 and self.bell[1] < FLOOR:
            self.bell[1] = min(FLOOR, self.bell[1] + 22)
            if me.colliderect(box(self.bell[0], self.bell[1], 90, 90)):
                self.hurt()
            if self.bell[1] == FLOOR:
                self.waves(self.bell[0], 5)
                self.shake = 18

    def extra(self):  # seals count down and burst
        for seal in self.bolts:
            seal[2] -= 1
            if 0 < seal[2] <= 10 and math.hypot(self.x - seal[0], self.y - 20 - seal[1]) < 52:
                self.hurt()
        self.bolts = [b for b in self.bolts if b[2] > 0]

    def draw_attacks(self, s):
        for x, y, t in self.bolts:
            if t <= 10:
                pygame.draw.circle(s, (255, 120, 180), (int(x), int(y)), 52)
            else:
                pygame.draw.circle(s, (255, 120, 180), (int(x), int(y)), 52, 2)
                pygame.draw.circle(s, (255, 120, 180), (int(x), int(y)), int(52 * (1 - t / 45)) + 2, 2)
        if self.state not in ("tell", "act"):
            return
        if self.move == "sweep":
            x = self.sweep if self.state == "act" else (8 if self.side > 0 else W - 8)
            pygame.draw.line(s, (200, 150, 90), (x, FLOOR), (x, FLOOR - 55), 14)
            pygame.draw.circle(s, (255, 220, 120), (int(x), FLOOR - 58), 12)
        if self.move == "palm" and self.state == "act" and 6 < self.timer < 20:
            for r in (20, 32, 44):
                pygame.draw.circle(s, (255, 235, 180), (int(self.bx + self.bface * 75), int(self.by - 44)), r, 3)
        if self.move == "bell" and self.state == "act":
            x, y = self.bell
            pygame.draw.ellipse(s, (255, 90, 70), (x - 45, FLOOR - 6, 90, 12), 3)
            pygame.draw.rect(s, (210, 170, 70), box(x, y, 76, 80), border_top_left_radius=36, border_top_right_radius=36)
            pygame.draw.rect(s, (150, 115, 40), box(x, y, 94, 14), border_radius=4)

    def draw_env(self, s):
        warning = self.env_t > self.ENV_TIME - 70
        for x in self.env_data:
            if not warning:
                pygame.draw.ellipse(s, (20, 10, 35), (x - 55, FLOOR - 11, 110, 22))
                for i in (-30, 0, 30):
                    r = 4 + math.sin(self.t * 0.12 + i) * 4
                    pygame.draw.circle(s, (90, 50, 140), (x + i, FLOOR - 8), int(r))
            elif self.env_t % 12 < 7:
                pygame.draw.ellipse(s, (150, 90, 220), (x - 55, FLOOR - 11, 110, 22), 3)

    def draw_backdrop(self, s):  # moonlit dojo
        for i in range(10):
            pygame.draw.rect(s, (28 + i * 9, 22 + i * 4, 58 + i * 3), (0, i * 47, W, 47))
        pygame.draw.circle(s, (250, 236, 200), (750, 130), 66)
        pygame.draw.polygon(s, (48, 34, 70), [(0, FLOOR), (170, 250), (360, FLOOR), (520, 300), (760, FLOOR)])
        for x in (330, 610):  # torii gate
            pygame.draw.rect(s, (150, 55, 55), (x, 240, 20, FLOOR - 240))
        pygame.draw.rect(s, (170, 62, 60), (290, 225, 380, 22), border_radius=8)
        pygame.draw.rect(s, (150, 55, 55), (320, 268, 320, 12))
        for i in range(35):  # petals
            x = (i * 139 + self.t * 0.8 + math.sin(self.t * 0.03 + i) * 25) % W
            y = (i * 79 + self.t * 0.7) % FLOOR
            pygame.draw.ellipse(s, (255, 175, 200), (x, y, 8, 5))

    def draw_boss(self, s, font):
        x, y = int(self.bx), int(self.by)
        bob = math.sin(self.t * .07) * 3
        robe = self.tint((78, 91, 119))
        trim = self.tint((190, 151, 91))
        # Ground shadow and layered travelling robes.
        pygame.draw.ellipse(s, (16, 18, 28), (x-48, y-7, 96, 16))
        pygame.draw.polygon(s, (43, 48, 69), [(x-39,y-4),(x-28,y-78+bob),
                            (x,y-99+bob),(x+29,y-78+bob),(x+42,y-4)])
        pygame.draw.polygon(s, robe, [(x-31,y-8),(x-23,y-76+bob),
                            (x,y-91+bob),(x+25,y-76+bob),(x+34,y-8)])
        pygame.draw.polygon(s, trim, [(x-31,y-8),(x-22,y-19),(x,y-12),(x+25,y-20),(x+34,y-8)])
        pygame.draw.line(s, (224, 197, 135), (x-18,y-72+bob), (x+3,y-14), 3)
        pygame.draw.line(s, (224, 197, 135), (x+18,y-72+bob), (x-3,y-14), 3)
        # Sleeves, hands and layered cuffs.
        pygame.draw.polygon(s, robe, [(x-22,y-73+bob),(x-48,y-52+bob),(x-37,y-34),(x-12,y-57+bob)])
        pygame.draw.polygon(s, robe, [(x+22,y-73+bob),(x+48,y-52+bob),(x+37,y-34),(x+12,y-57+bob)])
        pygame.draw.circle(s, (198, 164, 132), (x-37,y-33), 7)
        pygame.draw.circle(s, (198, 164, 132), (x+37,y-33), 7)
        pygame.draw.line(s, trim, (x-40,y-43), (x-31,y-35), 3)
        pygame.draw.line(s, trim, (x+40,y-43), (x+31,y-35), 3)
        # Face, long silver beard and broad travel hat.
        pygame.draw.ellipse(s, (183, 143, 112), (x-17,int(y-119+bob),34,37))
        pygame.draw.ellipse(s, (225, 215, 190), (x-13,int(y-92+bob),26,37))
        pygame.draw.polygon(s, (215, 213, 196), [(x-13,y-87+bob),(x,y-61+bob),(x+13,y-87+bob),(x+7,y-101+bob),(x-7,y-101+bob)])
        pygame.draw.circle(s, (34, 34, 43), (x+self.bface*7,int(y-105+bob)), 3)
        pygame.draw.line(s, (105, 73, 57), (x-7,y-96+bob), (x+7,y-96+bob), 2)
        pygame.draw.ellipse(s, (48, 53, 73), (x-32,int(y-133+bob),64,19))
        pygame.draw.ellipse(s, (75, 83, 111), (x-20,int(y-149+bob),40,24))
        pygame.draw.arc(s, trim, (x-32,int(y-136+bob),64,17), 0, math.pi, 2)
        # Amulet and staff with a softly pulsing crystal.
        pygame.draw.circle(s, trim, (x,int(y-69+bob)), 7)
        pygame.draw.polygon(s, (130, 220, 220), [(x,y-77+bob),(x+5,y-69+bob),(x,y-61+bob),(x-5,y-69+bob)])
        staff = x + self.bface * 53
        pygame.draw.line(s, (89, 58, 39), (staff, y), (staff, y-112+bob), 7)
        pygame.draw.line(s, (177, 128, 75), (staff-1,y-8), (staff-1,y-102+bob), 2)
        pygame.draw.circle(s, (222, 174, 89), (staff,int(y-117+bob)), 12)
        pygame.draw.circle(s, (139, 235, 224), (staff,int(y-117+bob)), 7)
        self.label(s, font)

    def draw(self, s, font, big):
        super().draw(s, font, big)
        if self.intro or self.bhp <= 0:
            return
        if self.morph:
            tip = "At half health a boss transforms and enters PHASE 2."
        elif self.env_t > self.ENV_TIME - 90:
            tip = "Bosses can reshape the arena. Stay out of the INK."
        elif self.state == "rest":
            tip = "Safe window: attack now! Hits fill your spark meter."
        else:
            tip = self.TIPS[self.move]
        if tip:
            img = font.render(tip, True, (255, 245, 230))
            panel = img.get_rect(center=(W // 2, 232)).inflate(30, 20)
            pygame.draw.rect(s, (20, 18, 30), panel, border_radius=8)
            pygame.draw.rect(s, (255, 220, 120), panel, 2, border_radius=8)
            s.blit(img, img.get_rect(center=panel.center))


PAUSE_BUTTON = pygame.Rect(912, 40, 34, 30)
PROFILE = None

# Main-menu tutorial button (top-left, clear of the title and boss cards).
MENU_TUTORIAL_BUTTON = pygame.Rect(24, 22, 176, 40)

# Pause menu layout: a card with four stacked buttons.
PAUSE_MENU_CARD = pygame.Rect(W // 2 - 170, H // 2 - 160, 340, 336)
PAUSE_MENU_BUTTONS = [
    (name, label, pygame.Rect(W // 2 - 130, H // 2 - 70 + i * 52, 260, 40))
    for i, (name, label) in enumerate((("resume", "RESUME"), ("retry", "RETRY"),
                                       ("menu", "MENU"), ("quit", "QUIT")))
]


def pause_hit(pos):
    """Name of the pause-menu button under pos, or None."""
    for name, _label, rect in PAUSE_MENU_BUTTONS:
        if rect.collidepoint(pos):
            return name
    return None


# Confirmation dialog shown before abandoning a fight (back to menu / quit).
CONFIRM_CARD = pygame.Rect(W // 2 - 260, H // 2 - 130, 520, 260)
CONFIRM_YES = pygame.Rect(W // 2 - 175, CONFIRM_CARD.y + 166, 170, 42)
CONFIRM_NO = pygame.Rect(W // 2 + 5, CONFIRM_CARD.y + 166, 170, 42)
_CONFIRM_FONT = {}


def run_in_progress(game):
    """True while a fight is under way (past the intro, not yet won or lost)."""
    return isinstance(game, Game) and not game.over and game.fought > 0


def counts_as_attempt(game):
    """Real boss fights count; the tutorial and the practice boss never do."""
    return run_in_progress(game) and game.COUNTS_FOR_ACHIEVEMENTS


def abandon_run(game):
    """Record an unfinished boss fight as an attempt and clear the live-run marker."""
    if PROFILE is None or game is None:
        return
    if counts_as_attempt(game):
        PROFILE.abandon_run(game)
    PROFILE.data.pop("current_run", None)
    PROFILE.save()


def quit_app(game):
    """Close the program, counting an unfinished boss fight as an attempt first."""
    abandon_run(game)
    if PROFILE is not None:
        PROFILE.save()
    pygame.quit()
    sys.exit()


def draw_confirm(s, font, action, counts):
    if not _CONFIRM_FONT:
        _CONFIRM_FONT["title"] = pygame.font.Font(None, 46)
    veil = pygame.Surface((W, H), pygame.SRCALPHA)
    veil.fill((3, 6, 12, 190))
    s.blit(veil, (0, 0))
    leaving = action == "menu"
    warn = (230, 140, 110)
    panel(s, CONFIRM_CARD, fill=(13, 21, 29, 250), edge=warn if counts else (130, 171, 148),
          radius=16, width=3)
    title = _CONFIRM_FONT["title"].render("LEAVE THIS FIGHT?" if leaving else "QUIT THE GAME?",
                                          True, (245, 230, 201))
    s.blit(title, title.get_rect(center=(W // 2, CONFIRM_CARD.y + 38)))
    question = font.render("You will return to the main menu." if leaving else "The game will close.",
                           True, (190, 205, 196))
    s.blit(question, question.get_rect(center=(W // 2, CONFIRM_CARD.y + 78)))
    if counts:
        lines = (("WARNING: leaving an unfinished run counts as an attempt.", (255, 160, 120)),
                 ("This applies every time you leave a fight early.", (222, 190, 170)))
    else:
        lines = (("Your progress in this session will be lost.", (222, 190, 170)),)
    for i, (text, color) in enumerate(lines):
        img = font.render(text, True, color)
        s.blit(img, img.get_rect(center=(W // 2, CONFIRM_CARD.y + 112 + i * 22)))
    draw_button(s, CONFIRM_YES, "YES, LEAVE" if leaving else "YES, QUIT", font, accent=warn)
    draw_button(s, CONFIRM_NO, "CANCEL", font)
    hint = font.render("Y confirm   N / ESC cancel", True, (150, 170, 160))
    s.blit(hint, hint.get_rect(center=(W // 2, CONFIRM_CARD.bottom - 16)))


def draw_button(s, rect, label, font, accent=(143, 176, 133)):
    """Simple framed button that lights up when the mouse is over it."""
    hovered = rect.collidepoint(pygame.mouse.get_pos())
    fill = (36, 56, 54, 250) if hovered else (16, 26, 33, 235)
    edge = accent if hovered else (78, 108, 100)
    panel(s, rect, fill=fill, edge=edge, radius=9, width=2 if hovered else 1)
    img = font.render(label, True, (255, 236, 190) if hovered else (205, 216, 200))
    s.blit(img, img.get_rect(center=rect.center))


_TITLE_FONTS = {}


def draw_title(s, font, big):
    """Opening screen: game title, the Rust Gardener standing guard, start prompt."""
    if not _TITLE_FONTS:
        _TITLE_FONTS["huge"] = pygame.font.Font(None, 124)
        _TITLE_FONTS["prompt"] = pygame.font.Font(None, 30)
    tick = pygame.time.get_ticks() / 1000.0
    for y in range(H):  # dusk sky gradient
        q = y / H
        pygame.draw.line(s, (int(14 + 15 * q), int(25 + 17 * q), int(34 + 12 * q)), (0, y), (W, y))
    for i in range(9):  # distant greenhouse ribs
        pygame.draw.arc(s, (39, 67, 64), (i * 125 - 20, 35, 170, 300), math.pi, math.tau, 3)
    for i in range(40):  # drifting pollen
        x = (i * 137 + tick * (8 + i % 4 * 3)) % W
        y = (i * 71 + math.sin(tick + i) * 16) % FLOOR
        pygame.draw.circle(s, (86, 133, 112), (int(x), int(y)), 1 + (i % 4 == 0))
    pygame.draw.rect(s, (30, 40, 34), (0, FLOOR, W, H - FLOOR))
    pygame.draw.line(s, (105, 153, 125), (0, FLOOR), (W, FLOOR), 2)
    # The boss preview, animated on its own clock.
    model = PREVIEWS[0]
    model.t += 1
    model.bx, model.by, model.bface = W / 2, FLOOR, 1
    model.draw_boss(s, font)
    # Title with a drop shadow and gentle float.
    bob = math.sin(tick * 1.6) * 4
    huge = _TITLE_FONTS["huge"]
    shadow = huge.render("RUST GARDENER", True, (8, 12, 17))
    title = huge.render("RUST GARDENER", True, (239, 226, 194))
    s.blit(shadow, shadow.get_rect(center=(W // 2 + 4, 122 + bob)))
    s.blit(title, title.get_rect(center=(W // 2, 118 + bob)))
    sub = font.render("A LITTLE KNIGHT. A VERY UNFRIENDLY GREENHOUSE.", True, (142, 184, 164))
    s.blit(sub, sub.get_rect(center=(W // 2, 186)))
    pygame.draw.line(s, (105, 153, 125), (310, 208), (650, 208), 2)
    # Pulsing start prompt.
    prompt = _TITLE_FONTS["prompt"].render("PRESS ANY KEY OR CLICK TO START", True, (255, 236, 190))
    prompt.set_alpha(int(110 + 145 * (0.5 + 0.5 * math.sin(tick * 3.2))))
    s.blit(prompt, prompt.get_rect(center=(W // 2, 506)))
    hint = font.render("F11 fullscreen", True, (120, 140, 132))
    s.blit(hint, (W - hint.get_width() - 14, H - 24))
    if tick < 1.0:  # fade in from black
        veil = pygame.Surface((W, H))
        veil.set_alpha(int(255 * (1 - tick)))
        s.blit(veil, (0, 0))


def main():
    global SFX
    # Initialize audio first. If the device is unavailable, the game still runs silently.
    try:
        pygame.mixer.pre_init(22050, -16, 1, 512)
    except pygame.error:
        pass
    pygame.init()
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(22050, -16, 1, 512)
        SFX = SoundBank()
    except pygame.error:
        SFX = None

    screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption("Rust Gardener")
    canvas = pygame.Surface((W, H))
    clock = pygame.time.Clock()
    font, big = pygame.font.Font(None, 24), pygame.font.Font(None, 72)
    global PROFILE
    PROFILE = Progress()
    game, paused, choice = None, False, 0
    on_title = True
    confirm = None  # None, "menu" or "quit" while the confirmation dialog is open
    show_achievements = False
    hard_mode = False
    saved_end = set()
    save_tick = 0
    set_ambience("garden")
    while True:
        keys = pygame.key.get_pressed()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:  # window close button
                if confirm is None and run_in_progress(game):
                    confirm = "quit"
                    continue
                quit_app(game)
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE and confirm is not None:
                confirm = None  # ESC cancels the dialog
                sound("pause")
                continue
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE and show_achievements:
                show_achievements = False
                continue
            if e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
                continue
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                if run_in_progress(game):
                    confirm = "quit"
                    sound("pause")
                    continue
                quit_app(game)
            key = e.key if e.type == pygame.KEYDOWN else None
            click = e.pos if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 else None
            if confirm is not None:  # the dialog is modal: it swallows every other input
                answer = None
                if key == pygame.K_y or (click and CONFIRM_YES.collidepoint(click)):
                    answer = True
                elif key == pygame.K_n or (click and CONFIRM_NO.collidepoint(click)):
                    answer = False
                if answer:
                    action, confirm = confirm, None
                    sound("menu")
                    if action == "quit":
                        quit_app(game)
                    abandon_run(game)
                    game, paused = None, False
                    set_ambience(None)
                elif answer is False:
                    confirm = None
                    sound("pause")
                continue
            if on_title:  # any key or click leaves the title screen
                if key is not None or click:
                    on_title = False
                    sound("menu")
                    set_ambience(None)
                continue
            if game is None:  # boss selector
                if key == pygame.K_g:
                    show_achievements = not show_achievements
                    continue
                if key == pygame.K_h:
                    hard_mode = not hard_mode
                    sound("menu")
                    continue
                if show_achievements and key in (pygame.K_t, pygame.K_b, pygame.K_1, pygame.K_2, pygame.K_3,
                                                  pygame.K_RETURN, pygame.K_SPACE, pygame.K_j):
                    show_achievements = False
                pick = None
                if key == pygame.K_t or (click and not show_achievements
                                         and MENU_TUTORIAL_BUTTON.collidepoint(click)):
                    game, paused = Tutorial(), False
                    set_ambience(game.SOUND_THEME)
                    sound("menu")
                elif key == pygame.K_b:
                    game, paused = Mentor(), False
                    set_ambience(game.SOUND_THEME)
                    sound("menu")
                elif key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    pick = key - pygame.K_1
                elif key in (pygame.K_a, pygame.K_d):
                    choice = (choice + (1 if key == pygame.K_d else -1)) % 3
                elif key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_j):
                    pick = choice
                elif click:
                    pick = next((i for i, c in enumerate(CARDS) if c.collidepoint(click)), None)
                if pick is not None:
                    sound("menu")
                    choice, game, paused = pick, BOSSES[pick](), False
                    game.hard_mode = hard_mode
                    set_ambience(game.SOUND_THEME)
            elif key == pygame.K_g:
                show_achievements = not show_achievements
            elif show_achievements:
                pass  # Achievement journal is modal; ignore gameplay inputs until closed.
            elif key == pygame.K_RETURN and isinstance(game, Tutorial):
                done = game.step >= len(game.LESSONS)  # finished lessons lead to the Mentor
                game, paused = (Mentor() if done else None), False
                if game is not None:
                    set_ambience(game.SOUND_THEME)
            elif key == pygame.K_m and run_in_progress(game):
                confirm = "menu"
                sound("pause")
            elif key == pygame.K_m or (key == pygame.K_RETURN and isinstance(game, Mentor) and game.over):
                game, paused = None, False
                set_ambience(None)
            elif paused and click and pause_hit(click):
                action = pause_hit(click)
                sound("menu")
                if action == "resume":
                    paused = False
                elif action == "retry":
                    old_hard_mode = game.hard_mode
                    game, paused = type(game)(), False
                    game.hard_mode = old_hard_mode
                    set_ambience(game.SOUND_THEME)
                elif action == "menu":
                    if run_in_progress(game):
                        confirm = "menu"
                    else:
                        game, paused = None, False
                        set_ambience(None)
                elif action == "quit":
                    if run_in_progress(game):
                        confirm = "quit"
                    else:
                        quit_app(game)
            elif (key == pygame.K_p or (click and PAUSE_BUTTON.collidepoint(click))) and not game.over:
                paused = not paused
                sound("pause")
            elif key == pygame.K_r:
                old_hard_mode = game.hard_mode
                game, paused = type(game)(), False
                game.hard_mode = old_hard_mode
                set_ambience(game.SOUND_THEME)
                sound("menu")
            elif key and not game.over and not paused:
                game.press(key, keys)
        if on_title:
            draw_title(canvas, font, big)
            screen.blit(canvas, (0, 0))
            pygame.display.flip()
            clock.tick(60)
            continue
        if game is None:
            draw_menu(canvas, font, big, choice, show_achievements, hard_mode)
            screen.blit(canvas, (0, 0))
            pygame.display.flip()
            clock.tick(60)
            continue
        if not paused and not show_achievements and confirm is None:
            game.update(keys)
        if isinstance(game, Tutorial):
            PROFILE.data["tutorial_step"] = max(PROFILE.data.get("tutorial_step", 0), game.step)
        if isinstance(game, Game) and game.over:
            run_id = id(game)
            if run_id not in saved_end:
                PROFILE.finish_run(game)
                saved_end.add(run_id)
        if not paused and not game.over and confirm is None:
            PROFILE.data["total_frames"] += 1
            PROFILE.data["current_run"] = {
                "boss": game.NAME,
                "elapsed_frames": game.fought
            }
        if isinstance(game, Game) and game.over:
            PROFILE.data.pop("current_run", None)
        save_tick += 1
        if save_tick >= 300:
            PROFILE.save()
            save_tick = 0
        game.draw(canvas, font, big)
        if show_achievements:
            draw_achievement_panel(canvas, font)
        if paused:
            veil = pygame.Surface((W, H), pygame.SRCALPHA)
            veil.fill((5, 8, 15, 175))
            canvas.blit(veil, (0, 0))
            panel(canvas, PAUSE_MENU_CARD, fill=(13, 21, 29, 245), edge=(130, 171, 148), radius=16, width=3)
            img = big.render("PAUSED", True, (245, 230, 201))
            canvas.blit(img, img.get_rect(center=(W // 2, PAUSE_MENU_CARD.y + 42)))
            for _name, label, rect in PAUSE_MENU_BUTTONS:
                draw_button(canvas, rect, label, font)
            small = font.render("P resume   R retry   M menu   ESC quit", True, (160, 190, 174))
            canvas.blit(small, small.get_rect(center=(W // 2, PAUSE_MENU_CARD.bottom - 16)))
        pygame.draw.rect(canvas, (70, 65, 90), PAUSE_BUTTON, border_radius=6)
        x, y = PAUSE_BUTTON.center
        if paused:  # play icon
            pygame.draw.polygon(canvas, (240, 240, 250), [(x - 5, y - 8), (x - 5, y + 8), (x + 8, y)])
        else:
            for dx in (-7, 3):
                pygame.draw.rect(canvas, (240, 240, 250), (x + dx, y - 8, 4, 16))
        if confirm is not None:
            draw_confirm(canvas, font, confirm, counts_as_attempt(game))
        screen.fill((0, 0, 0))
        k = 0 if paused or confirm is not None else game.shake // 2
        screen.blit(canvas, (random.randint(-k, k), random.randint(-k, k)))
        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()