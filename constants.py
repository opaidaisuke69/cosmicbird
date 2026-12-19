"""Core constants, physics tuning, palettes, and material/pig configurations."""

from __future__ import annotations

import os
import pygame

# Detect Android (python-for-android / Buildozer) runtime for mobile-tuned rendering & physics
IS_ANDROID: bool = (
    "ANDROID_ARGUMENT" in os.environ
    or "ANDROID_PRIVATE" in os.environ
    or "P4A_BOOTSTRAP" in os.environ
)

# 4-Tier Graphics Quality Presets (LOW | MEDIUM | HIGH | ULTRA HIGH)
GRAPHICS_QUALITIES: tuple[str, ...] = ("low", "medium", "high", "ultra")
DEFAULT_GRAPHICS_QUALITY: str = "medium" if IS_ANDROID else "high"
GRAPHICS_QUALITY_CFG: dict[str, dict] = {
    "low": {
        "key": "low",
        "label": "LOW",
        "short": "LOW",
        "color": (176, 188, 212),
        "particle_mult": 0.35,
        "max_particles": 90,
        "max_debris": 20,
        "ambient_density": 0.0,
        "hud_hz": 5.0,
        "menu_hz": 5.0,
        "bloom": False,
    },
    "medium": {
        "key": "medium",
        "label": "MEDIUM",
        "short": "MED",
        "color": (96, 224, 255),
        "particle_mult": 0.68,
        "max_particles": 220,
        "max_debris": 52,
        "ambient_density": 0.55,
        "hud_hz": 8.0,
        "menu_hz": 9.0,
        "bloom": False,
    },
    "high": {
        "key": "high",
        "label": "HIGH",
        "short": "HIGH",
        "color": (108, 252, 158),
        "particle_mult": 1.00,
        "max_particles": 480,
        "max_debris": 110,
        "ambient_density": 1.00,
        "hud_hz": 12.0,
        "menu_hz": 14.0,
        "bloom": True,
    },
    "ultra": {
        "key": "ultra",
        "label": "ULTRA HIGH",
        "short": "ULTRA",
        "color": (255, 212, 59),
        "particle_mult": 1.45,
        "max_particles": 780,
        "max_debris": 170,
        "ambient_density": 1.65,
        "hud_hz": 20.0,
        "menu_hz": 20.0,
        "bloom": True,
    },
}


def get_graphics_cfg(quality: str | None) -> dict:
    q = str(quality or DEFAULT_GRAPHICS_QUALITY).lower()
    return GRAPHICS_QUALITY_CFG.get(q, GRAPHICS_QUALITY_CFG[DEFAULT_GRAPHICS_QUALITY])

# Display & World Dimensions
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
WORLD_WIDTH = 2400
GROUND_Y = 636
FPS = 60

# Physics Parameters (Pygame Y-down coordinate space)
GRAVITY = 900.0
PHYSICS_SUBSTEPS = 2
FIXED_DT = 1.0 / (FPS * PHYSICS_SUBSTEPS)
SPACE_ITERATIONS = 28
SPACE_DAMPING = 0.996
SETTLE_GRACE_SECONDS = 0.55

# Slingshot Geometry & Launch Tuning
SLINGSHOT_X = 295.0
SLINGSHOT_BASE_Y = float(GROUND_Y)
SLINGSHOT_ANCHOR_X = SLINGSHOT_X
SLINGSHOT_ANCHOR_Y = float(GROUND_Y - 138)
SLINGSHOT_MAX_PULL = 124.0
SLINGSHOT_MIN_PULL = 18.0
SLINGSHOT_LAUNCH_POWER = 13.0
SLINGSHOT_GRAB_RADIUS = 72.0

# Camera Tuning
CAMERA_MAX_X = float(WORLD_WIDTH - SCREEN_WIDTH)
CAMERA_PAN_SPEED = 780.0
CAMERA_FOLLOW_SMOOTH = 6.5

# Collision Type Identifiers
COLLISION_GROUND = 1
COLLISION_BIRD = 2
COLLISION_BLOCK = 3
COLLISION_PIG = 4
COLLISION_EGG = 5
COLLISION_PROJECTILE = 6

# Damage & Scoring Constants
MIN_COLLISION_IMPULSE = 145.0
UNUSED_BIRD_BONUS = 10000

# UI Color Palette
WHITE = (255, 255, 255)
BLACK = (18, 20, 26)
GOLD = (255, 212, 59)
GOLD_DARK = (204, 142, 16)
UI_PANEL_BG = (22, 28, 42, 210)
UI_PANEL_BORDER = (255, 255, 255, 55)
UI_ACCENT = (242, 183, 41)
UI_RED = (224, 62, 54)
UI_GREEN = (72, 196, 98)
UI_BLUE = (64, 164, 244)

# Structural Block Materials (Buffed durability so castles feel strongly fortified while still breakable!)
MATERIALS: dict[str, dict] = {
    "glass": {
        "name": "Glass",
        "density": 0.0011,
        "friction": 0.52,
        "elasticity": 0.14,
        "hp": 84.0,
        "score": 500,
        "damage_scale": 1.12,
        "fill": (152, 224, 248),
        "fill_alpha": 205,
        "border": (74, 156, 194),
        "highlight": (232, 250, 255),
        "crack_color": (240, 252, 255),
        "particle_colors": [(165, 232, 252), (218, 246, 255), (105, 198, 232)],
    },
    "wood": {
        "name": "Wood",
        "density": 0.0020,
        "friction": 0.76,
        "elasticity": 0.10,
        "hp": 185.0,
        "score": 500,
        "damage_scale": 0.96,
        "fill": (196, 134, 68),
        "fill_alpha": 255,
        "border": (112, 68, 28),
        "highlight": (224, 168, 102),
        "grain": (158, 98, 44),
        "crack_color": (68, 38, 14),
        "particle_colors": [(196, 134, 68), (164, 102, 46), (222, 166, 98)],
    },
    "stone": {
        "name": "Stone",
        "density": 0.0036,
        "friction": 0.86,
        "elasticity": 0.06,
        "hp": 340.0,
        "score": 800,
        "damage_scale": 0.78,
        "fill": (132, 140, 152),
        "fill_alpha": 255,
        "border": (72, 78, 88),
        "highlight": (176, 184, 196),
        "shadow": (98, 106, 118),
        "crack_color": (44, 48, 56),
        "particle_colors": [(132, 140, 152), (102, 108, 120), (168, 174, 184)],
    },
    "reinforced": {
        "name": "Fortress Brick",
        "density": 0.0044,
        "friction": 0.90,
        "elasticity": 0.05,
        "hp": 465.0,
        "score": 1100,
        "damage_scale": 0.70,
        "fill": (96, 102, 118),
        "fill_alpha": 255,
        "border": (46, 50, 62),
        "highlight": (146, 154, 174),
        "shadow": (66, 72, 86),
        "crack_color": (28, 30, 38),
        "particle_colors": [(96, 102, 118), (68, 74, 88), (144, 152, 170)],
    },
    "iron": {
        "name": "Iron Armor",
        "density": 0.0052,
        "friction": 0.88,
        "elasticity": 0.08,
        "hp": 610.0,
        "score": 1500,
        "damage_scale": 0.64,
        "fill": (84, 98, 116),
        "fill_alpha": 255,
        "border": (38, 46, 58),
        "highlight": (166, 186, 208),
        "shadow": (52, 62, 76),
        "crack_color": (22, 26, 34),
        "particle_colors": [(118, 134, 154), (72, 84, 102), (192, 208, 224)],
    },
    "obsidian_block": {
        "name": "Obsidian Stone",
        "density": 0.0058,
        "friction": 0.91,
        "elasticity": 0.06,
        "hp": 760.0,
        "score": 2000,
        "damage_scale": 0.58,
        "fill": (48, 38, 56),
        "fill_alpha": 255,
        "border": (22, 16, 28),
        "highlight": (118, 86, 138),
        "shadow": (30, 22, 36),
        "crack_color": (255, 118, 36),
        "particle_colors": [(68, 52, 82), (255, 124, 38), (38, 28, 46)],
    },
    "titanium": {
        "name": "Titanium Plate",
        "density": 0.0062,
        "friction": 0.90,
        "elasticity": 0.08,
        "hp": 920.0,
        "score": 2600,
        "damage_scale": 0.54,
        "fill": (116, 146, 174),
        "fill_alpha": 255,
        "border": (44, 68, 92),
        "highlight": (214, 238, 255),
        "shadow": (74, 102, 128),
        "crack_color": (96, 242, 255),
        "particle_colors": [(154, 198, 232), (96, 242, 255), (86, 116, 144)],
    },
    "mythril": {
        "name": "Celestial Mythril",
        "density": 0.0068,
        "friction": 0.92,
        "elasticity": 0.07,
        "hp": 1100.0,
        "score": 3500,
        "damage_scale": 0.50,
        "fill": (108, 72, 168),
        "fill_alpha": 255,
        "border": (56, 32, 98),
        "highlight": (255, 224, 118),
        "shadow": (68, 42, 114),
        "crack_color": (255, 234, 148),
        "particle_colors": [(164, 112, 238), (255, 218, 88), (226, 194, 255)],
    },
    "tnt": {
        "name": "TNT Crate",
        "density": 0.0018,
        "friction": 0.76,
        "elasticity": 0.10,
        "hp": 46.0,
        "score": 1000,
        "damage_scale": 1.25,
        "fill": (184, 62, 46),
        "fill_alpha": 255,
        "border": (104, 28, 20),
        "highlight": (228, 168, 88),
        "crack_color": (48, 14, 10),
        "particle_colors": [(236, 96, 44), (255, 196, 62), (176, 118, 60)],
        "explosion_radius": 200.0,
        "explosion_force": 1750.0,
        "explosion_damage": 240.0,
    },
}

# Pig Tier Configurations (Sinister Evil War-Boar Palettes + Enhanced Enemy Durability + 100-Design Evil Bosses!)
PIG_TYPES: dict[str, dict] = {
    "minion": {
        "name": "Goblin Boar",
        "radius": 17.0,
        "mass": 2.0,
        "hp": 150.0,
        "score": 5000,
        "body_color": (86, 134, 52),
        "body_shade": (52, 86, 28),
        "snout_color": (118, 158, 68),
        "outline": (20, 34, 14),
    },
    "helmet": {
        "name": "Iron Raider Pig",
        "radius": 20.0,
        "mass": 2.9,
        "hp": 330.0,
        "score": 7000,
        "body_color": (78, 124, 48),
        "body_shade": (46, 78, 26),
        "snout_color": (112, 150, 64),
        "outline": (18, 30, 12),
        "helmet_color": (68, 74, 88),
        "helmet_light": (126, 136, 154),
        "helmet_dark": (30, 34, 44),
    },
    "knight": {
        "name": "Dread Executioner",
        "radius": 22.0,
        "mass": 3.6,
        "hp": 510.0,
        "score": 8500,
        "body_color": (70, 114, 46),
        "body_shade": (40, 70, 24),
        "snout_color": (104, 142, 62),
        "outline": (16, 26, 12),
        "helmet_color": (52, 56, 70),
        "helmet_light": (118, 126, 146),
        "helmet_dark": (22, 24, 34),
    },
    "king": {
        "name": "Tyrant Warlord Pig",
        "radius": 26.0,
        "mass": 4.5,
        "hp": 740.0,
        "score": 10000,
        "body_color": (66, 108, 44),
        "body_shade": (36, 64, 22),
        "snout_color": (98, 136, 60),
        "outline": (16, 24, 12),
    },
    "emperor": {
        "name": "Abyssal Overlord Pig",
        "radius": 29.0,
        "mass": 5.6,
        "hp": 1080.0,
        "score": 15000,
        "body_color": (58, 94, 46),
        "body_shade": (30, 52, 24),
        "snout_color": (88, 122, 62),
        "outline": (14, 20, 12),
    },
    "miniboss": {
        "name": "Evil Mini-Boss",
        "radius": 38.0,
        "mass": 14.0,
        "hp": 2450.0,
        "score": 35000,
        "body_color": (62, 104, 42),
        "body_shade": (34, 60, 20),
        "snout_color": (94, 134, 58),
        "outline": (14, 24, 10),
    },
    "boss": {
        "name": "Evil Colossal Boss",
        "radius": 68.0,
        "mass": 52.0,
        "hp": 6400.0,
        "score": 100000,
        "body_color": (56, 94, 38),
        "body_shade": (28, 52, 18),
        "snout_color": (88, 124, 54),
        "outline": (12, 20, 10),
    },
}

# Level Sky & Landscape Themes
THEMES: dict[str, dict] = {
    "meadow": {
        "sky_top": (64, 152, 236),
        "sky_bottom": (196, 234, 255),
        "sun_color": (255, 242, 168),
        "sun_glow": (255, 230, 128),
        "sun_pos": (0.78, 0.19),
        "cloud_color": (252, 254, 255),
        "mountain_far": (118, 162, 196),
        "mountain_near": (92, 144, 172),
        "hill_back": (96, 178, 92),
        "hill_front": (76, 158, 72),
        "grass_top": (94, 196, 68),
        "grass_edge": (64, 148, 46),
        "dirt_top": (142, 92, 54),
        "dirt_bottom": (92, 58, 34),
    },
    "frost": {
        "sky_top": (84, 148, 216),
        "sky_bottom": (222, 244, 255),
        "sun_color": (255, 252, 224),
        "sun_glow": (210, 240, 255),
        "sun_pos": (0.24, 0.21),
        "cloud_color": (244, 250, 255),
        "mountain_far": (146, 184, 214),
        "mountain_near": (118, 164, 198),
        "hill_back": (122, 184, 166),
        "hill_front": (96, 166, 144),
        "grass_top": (128, 206, 164),
        "grass_edge": (82, 158, 124),
        "dirt_top": (126, 98, 76),
        "dirt_bottom": (82, 62, 48),
    },
    "sunset": {
        "sky_top": (92, 74, 142),
        "sky_bottom": (250, 168, 108),
        "sun_color": (255, 224, 128),
        "sun_glow": (255, 146, 78),
        "sun_pos": (0.72, 0.28),
        "cloud_color": (255, 216, 188),
        "mountain_far": (132, 96, 134),
        "mountain_near": (106, 76, 112),
        "hill_back": (112, 124, 78),
        "hill_front": (86, 108, 62),
        "grass_top": (118, 168, 68),
        "grass_edge": (76, 122, 44),
        "dirt_top": (134, 82, 50),
        "dirt_bottom": (86, 48, 28),
    },
    "fortress": {
        "sky_top": (48, 62, 108),
        "sky_bottom": (152, 136, 178),
        "sun_color": (244, 238, 214),
        "sun_glow": (200, 188, 226),
        "sun_pos": (0.82, 0.18),
        "cloud_color": (206, 200, 222),
        "mountain_far": (82, 82, 118),
        "mountain_near": (64, 68, 98),
        "hill_back": (74, 108, 86),
        "hill_front": (58, 92, 68),
        "grass_top": (84, 146, 72),
        "grass_edge": (54, 106, 48),
        "dirt_top": (116, 78, 52),
        "dirt_bottom": (72, 46, 30),
    },
    "royal": {
        "sky_top": (44, 96, 184),
        "sky_bottom": (246, 206, 148),
        "sun_color": (255, 244, 178),
        "sun_glow": (255, 202, 108),
        "sun_pos": (0.52, 0.17),
        "cloud_color": (255, 244, 230),
        "mountain_far": (112, 124, 166),
        "mountain_near": (86, 102, 142),
        "hill_back": (84, 156, 98),
        "hill_front": (66, 136, 78),
        "grass_top": (92, 184, 76),
        "grass_edge": (60, 136, 52),
        "dirt_top": (136, 86, 52),
        "dirt_bottom": (84, 52, 30),
    },
    "volcano": {
        "sky_top": (38, 22, 36),
        "sky_bottom": (196, 74, 42),
        "sun_color": (255, 198, 92),
        "sun_glow": (255, 104, 42),
        "sun_pos": (0.68, 0.24),
        "cloud_color": (132, 86, 82),
        "mountain_far": (78, 38, 44),
        "mountain_near": (56, 28, 34),
        "hill_back": (74, 44, 38),
        "hill_front": (58, 36, 32),
        "grass_top": (116, 78, 48),
        "grass_edge": (76, 48, 32),
        "dirt_top": (84, 50, 38),
        "dirt_bottom": (46, 28, 24),
    },
    "black_moon": {
        "sky_top": (4, 3, 12),
        "sky_bottom": (22, 11, 44),
        "sun_color": (8, 5, 18),
        "sun_glow": (152, 74, 255),
        "sun_pos": (0.82, 0.36),
        "cloud_color": (22, 16, 38),
        "mountain_far": (18, 12, 34),
        "mountain_near": (13, 9, 26),
        "hill_back": (14, 14, 28),
        "hill_front": (10, 12, 22),
        "grass_top": (18, 26, 36),
        "grass_edge": (10, 14, 24),
        "dirt_top": (18, 12, 26),
        "dirt_bottom": (9, 6, 16),
    },
}

# ======================================================================
# 5 BIRD TIERS, EXACT COLORS & SQUAD POINT BUDGET RULES (NO DUPLICATES!)
# ======================================================================
# Common    - Gray   (1 pt)
# Rare      - Blue   (2 pts)
# Epic      - Green  (3 pts)
# Exotic    - Purple (4 pts)
# Legendary - Yellow (5 pts) — ALL Collab Birds are Legendary!

BIRD_TIER_CONFIG: dict[str, dict] = {
    "Common": {
        "name": "Common",
        "color": (168, 176, 190),  # Gray
        "bg_top": (48, 52, 64),
        "bg_bot": (26, 28, 36),
        "points": 1,
        "rank": 1,
        "damage_mult": 0.80,
    },
    "Rare": {
        "name": "Rare",
        "color": (74, 168, 255),   # Blue
        "bg_top": (20, 46, 86),
        "bg_bot": (10, 22, 46),
        "points": 2,
        "rank": 2,
        "damage_mult": 1.15,
    },
    "Epic": {
        "name": "Epic",
        "color": (62, 224, 114),   # Green
        "bg_top": (16, 60, 38),
        "bg_bot": (8, 30, 20),
        "points": 3,
        "rank": 3,
        "damage_mult": 1.60,
    },
    "Exotic": {
        "name": "Exotic",
        "color": (192, 92, 255),   # Purple
        "bg_top": (50, 22, 82),
        "bg_bot": (24, 10, 42),
        "points": 4,
        "rank": 4,
        "damage_mult": 2.25,
    },
    "Legendary": {
        "name": "Legendary",
        "color": (255, 218, 56),   # Yellow
        "bg_top": (72, 52, 16),
        "bg_bot": (34, 22, 8),
        "points": 5,
        "rank": 5,
        "damage_mult": 3.15,
    },
}

BIRD_TIER_BY_KEY: dict[str, str] = {
    # --- LEGENDARY (Yellow, 5 pts — ALL 6 Collab Birds + 6 Divine Guardians = 12) ---
    "gojo": "Legendary",
    "sukuna": "Legendary",
    "yami": "Legendary",
    "yuno": "Legendary",
    "asta": "Legendary",
    "noelle": "Legendary",
    "solaris": "Legendary",
    "seraph": "Legendary",
    "zeus": "Legendary",
    "hades": "Legendary",
    "athena": "Legendary",
    "chronos": "Legendary",
    # --- EXOTIC (Purple, 4 pts — 10 birds) ---
    "aether": "Exotic",
    "obsidian": "Exotic",
    "magma": "Exotic",
    "shadow": "Exotic",
    "neon": "Exotic",
    "violet": "Exotic",
    "crimson": "Exotic",
    "gold": "Exotic",
    "sapphire": "Exotic",
    "ruby": "Exotic",
    # --- EPIC (Green, 3 pts — 12 birds) ---
    "silver": "Epic",
    "cyan": "Epic",
    "magenta": "Epic",
    "teal": "Epic",
    "frost": "Epic",
    "emerald": "Epic",
    "topaz": "Epic",
    "indigo": "Epic",
    "scarlet": "Epic",
    "cobalt": "Epic",
    "turquoise": "Epic",
    "lavender": "Epic",
    # --- RARE (Blue, 2 pts — 11 birds) ---
    "orange": "Rare",
    "pink": "Rare",
    "lime": "Rare",
    "azure": "Rare",
    "amber": "Rare",
    "jade": "Rare",
    "coral": "Rare",
    "maroon": "Rare",
    "plum": "Rare",
    "steel": "Rare",
    "saffron": "Rare",
    # --- COMMON (Gray, 1 pt — 11 birds) ---
    "brown": "Common",
    "ivory": "Common",
    "olive": "Common",
    "mint": "Common",
    "ochre": "Common",
    "bronze": "Common",
    "pearl": "Common",
    "charcoal": "Common",
    "rose": "Common",
    "slate": "Common",
    "copper": "Common",
}


BIRD_TIER_CATEGORIES: tuple[str, ...] = ("all", "Legendary", "Exotic", "Epic", "Rare", "Common")


def get_bird_tier(bird_key: str) -> str:
    return BIRD_TIER_BY_KEY.get(bird_key, "Common")


def filter_birds_by_tier(bird_keys: list[str] | tuple[str, ...], category: str) -> list[str]:
    """Filter a bird list by Tier category ('all', 'Legendary', 'Exotic', 'Epic', 'Rare', 'Common')."""
    if not category or category == "all":
        return list(bird_keys)
    return [k for k in bird_keys if get_bird_tier(k) == category]


def get_bird_tier_info(bird_key: str) -> dict:
    return BIRD_TIER_CONFIG[get_bird_tier(bird_key)]


def get_bird_tier_color(bird_key: str) -> tuple[int, int, int]:
    return BIRD_TIER_CONFIG[get_bird_tier(bird_key)]["color"]


def get_bird_points(bird_key: str) -> int:
    return int(BIRD_TIER_CONFIG[get_bird_tier(bird_key)]["points"])


def get_bird_tier_damage_mult(bird_key: str) -> float:
    """Return strict Tier-based damage multiplier (Common 0.80x -> Rare 1.15x -> Epic 1.60x -> Exotic 2.25x -> Legendary 3.15x)."""
    return float(BIRD_TIER_CONFIG[get_bird_tier(bird_key)].get("damage_mult", 1.0))


def get_squad_points(squad: list[str]) -> int:
    return sum(get_bird_points(k) for k in squad)


SQUAD_MAX_POINTS = 12


def get_squad_point_budget(
    level_num: int,
    *,
    is_boss: bool = False,
    is_miniboss: bool = False,
    bonus_points: int = 0,
    available_birds: list[str] | None = None,
) -> int:
    """Fixed 12-point Squad Equip Budget from Level/Wave 1 onward across both Campaign and Endless."""
    raw = SQUAD_MAX_POINTS
    if available_birds is not None:
        max_avail = sum(get_bird_points(k) for k in dict.fromkeys(available_birds))
        if max_avail > 0:
            raw = min(raw, max_avail)
    return max(1, int(raw))


def sanitize_squad_for_budget(
    squad: list[str],
    max_points: int,
    available_birds: list[str],
    max_count: int = 16,
) -> list[str]:
    """Enforce NO DUPLICATES, ownership/availability, and strict total tier-point <= max_points."""
    avail_set = set(available_birds)
    out: list[str] = []
    used: set[str] = set()
    pts = 0
    for k in squad:
        if k in used or k not in avail_set:
            continue
        cost = get_bird_points(k)
        if pts + cost <= max_points and len(out) < max_count:
            out.append(k)
            used.add(k)
            pts += cost
    return out


def build_random_squad_for_budget(
    max_points: int,
    available_birds: list[str],
    rng=None,
    max_count: int = 16,
) -> list[str]:
    """Randomly assemble a valid NO-DUPLICATE squad filling up to max_points cleanly."""
    import random as _rand

    r = rng if rng is not None else _rand
    pool = list(dict.fromkeys(available_birds))
    r.shuffle(pool)
    out: list[str] = []
    pts = 0
    # First pass: pick varied birds across tiers without exceeding budget
    for k in pool:
        if len(out) >= max_count:
            break
        cost = get_bird_points(k)
        if pts + cost <= max_points:
            out.append(k)
            pts += cost
        if pts == max_points:
            break
    # Second pass: top off any leftover 1-4 points with affordable unused birds
    if pts < max_points and len(out) < max_count:
        rem = [k for k in pool if k not in out and get_bird_points(k) <= (max_points - pts)]
        rem.sort(key=get_bird_points, reverse=True)
        for k in rem:
            cost = get_bird_points(k)
            if pts + cost <= max_points and len(out) < max_count:
                out.append(k)
                pts += cost
    return out


class _CachedFont:
    """Thin wrapper around pygame.font.Font that caches .render() outputs in display-native pixel format."""

    __slots__ = ("_font", "_cache", "_limit")

    def __init__(self, font: pygame.font.Font, limit: int = 160) -> None:
        self._font = font
        self._cache: dict[tuple, pygame.Surface] = {}
        self._limit = limit

    def render(
        self,
        text: str,
        antialias: bool,
        color,
        background=None,
    ) -> pygame.Surface:
        c_key = tuple(color) if not isinstance(color, tuple) else color
        bg_key = tuple(background) if (background is not None and not isinstance(background, tuple)) else background
        key = (text, bool(antialias), c_key, bg_key)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        if len(self._cache) >= self._limit:
            for old_k in list(self._cache.keys())[: max(1, self._limit // 4)]:
                self._cache.pop(old_k, None)
        surf = self._font.render(text, antialias, color, background) if background is not None else self._font.render(text, antialias, color)
        surf = fast_convert_alpha(surf)
        self._cache[key] = surf
        return surf

    def __getattr__(self, name: str):
        return getattr(self._font, name)


_FONT_CACHE: dict[tuple[int, bool], _CachedFont] = {}
_OUTLINED_TEXT_CACHE: dict[tuple[str, int, tuple[int, int, int], tuple[int, int, int], int], pygame.Surface] = {}
_OUTLINED_TEXT_CACHE_MAX = 800

_ANDROID_BOLD_FONTS = (
    "/system/fonts/Roboto-Bold.ttf",
    "/system/fonts/RobotoCondensed-Bold.ttf",
    "/system/fonts/DroidSans-Bold.ttf",
    "/system/fonts/NotoSans-Bold.ttf",
)
_ANDROID_REG_FONTS = (
    "/system/fonts/Roboto-Regular.ttf",
    "/system/fonts/DroidSans.ttf",
    "/system/fonts/NotoSans-Regular.ttf",
)


def fast_convert(surf: pygame.Surface) -> pygame.Surface:
    """Convert an opaque Surface to the active display pixel format for fast SDL2 NEON/SIMD blitting."""
    if pygame.display.get_surface() is not None:
        try:
            return surf.convert()
        except pygame.error:
            pass
    return surf


def fast_convert_alpha(surf: pygame.Surface) -> pygame.Surface:
    """Convert an alpha Surface to the active display pixel format for fast SDL2 NEON/SIMD alpha blitting."""
    if pygame.display.get_surface() is not None:
        try:
            return surf.convert_alpha()
        except pygame.error:
            pass
    return surf


def get_font(size: int, bold: bool = False) -> _CachedFont:
    """Return a cached crisp HD font (uses native Roboto TTF on Android for crystal-clear mobile text!)."""
    key = (size, bold)
    cached = _FONT_CACHE.get(key)
    if cached is not None:
        return cached
    raw_font: pygame.font.Font | None = None
    if IS_ANDROID:
        paths = _ANDROID_BOLD_FONTS if bold else _ANDROID_REG_FONTS
        for fpath in paths:
            if os.path.exists(fpath):
                try:
                    raw_font = pygame.font.Font(fpath, size)
                    break
                except Exception:
                    continue
    if raw_font is None:
        for name in ("segoeui", "arial", "helvetica", "dejavusans", None):
            try:
                f = pygame.font.SysFont(name, size, bold=bold)
                if f is not None:
                    raw_font = f
                    break
            except Exception:
                continue
    if raw_font is None:
        raw_font = pygame.font.Font(None, size)
    wrapped = _CachedFont(raw_font)
    _FONT_CACHE[key] = wrapped
    return wrapped


def render_outlined_text(
    text: str,
    font: pygame.font.Font,
    color: tuple[int, int, int],
    outline_color: tuple[int, int, int] = (18, 22, 30),
    outline_width: int = 2,
) -> pygame.Surface:
    """Render readable text with a crisp dark outline (cached & display-format converted)."""
    cache_key = (text, id(font), color, outline_color, outline_width)
    cached = _OUTLINED_TEXT_CACHE.get(cache_key)
    if cached is not None:
        return cached
    if len(_OUTLINED_TEXT_CACHE) >= _OUTLINED_TEXT_CACHE_MAX:
        # Evict oldest quarter so hot HUD/title labels stay warm without thrashing
        for old_k in list(_OUTLINED_TEXT_CACHE.keys())[: _OUTLINED_TEXT_CACHE_MAX // 4]:
            _OUTLINED_TEXT_CACHE.pop(old_k, None)

    base = font.render(text, True, color)
    if outline_width <= 0:
        res = fast_convert_alpha(base)
        _OUTLINED_TEXT_CACHE[cache_key] = res
        return res
    w, h = base.get_size()
    surf = pygame.Surface((w + outline_width * 2, h + outline_width * 2), pygame.SRCALPHA)
    outline_surf = font.render(text, True, outline_color)
    ow_sq = outline_width * outline_width + 1
    for dx in range(-outline_width, outline_width + 1):
        for dy in range(-outline_width, outline_width + 1):
            if dx * dx + dy * dy <= ow_sq:
                surf.blit(outline_surf, (dx + outline_width, dy + outline_width))
    surf.blit(base, (outline_width, outline_width))
    res = fast_convert_alpha(surf)
    _OUTLINED_TEXT_CACHE[cache_key] = res
    return res
