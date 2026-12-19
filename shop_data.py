"""Shop Economy Data: Gold & Emerald Currencies, Buff/Debuff Potions, Limited Edition Characters & 0.5% Emerald Wheel."""

from __future__ import annotations

import math
import random
import pygame

from constants import GOLD, GOLD_DARK, WHITE

# ======================================================================
# CURRENCY CONSTANTS & REWARD FORMULAS
# ======================================================================

STARTER_GOLD: int = 1200
STARTER_EMERALDS: int = 15

WHEEL_SPIN_COST_EMERALDS: int = 5
WHEEL_SPIN10_COST_EMERALDS: int = 45
LIMITED_WHEEL_WIN_RATE: float = 0.005  # EXACT 0.5% winning probability!


def compute_level_clear_rewards(level_num: int, stars: int, is_endless: bool = False) -> tuple[int, int]:
    """Return (gold, emeralds) earned for clearing any standard level or wave."""
    lv = max(1, int(level_num))
    gold = 160 + lv * 24 + max(1, int(stars)) * 55
    if is_endless:
        gold = int(gold * 1.15)
    emeralds = 1 + (1 if lv % 3 == 0 else 0)
    return gold, emeralds


def compute_boss_chest_rewards(level_num: int, is_colossal_boss: bool) -> tuple[int, int]:
    """Return (gold, emeralds) contained inside a Mini-Boss or Colossal Boss Treasure Chest!"""
    lv = max(1, int(level_num))
    if is_colossal_boss:
        gold = 1600 + lv * 95
        emeralds = 12 + (lv // 10) * 2
    else:
        gold = 650 + lv * 45
        emeralds = 5 + (lv // 15)
    return int(gold), int(emeralds)


# ======================================================================
# 6 TACTICAL POTIONS (3 PLAYER BUFFS + 3 ENEMY DEBUFFS — BUYABLE WITH GOLD!)
# ======================================================================

POTIONS: list[dict] = [
    # --- PLAYER BUFFS ---
    {
        "key": "fury_elixir",
        "name": "Fury Elixir",
        "kind": "BUFF",
        "hotkey": "1",
        "price": 250,
        "color": (255, 76, 56),
        "glow": (255, 198, 68),
        "short": "+65% Bird DMG",
        "hotbar": "+65% DMG",
        "desc": "Empowers ALL your birds with +65% damage & crushing impact force for this entire battle!",
    },
    {
        "key": "titan_tonic",
        "name": "Titan Sling Tonic",
        "kind": "BUFF",
        "hotkey": "2",
        "price": 220,
        "color": (255, 196, 48),
        "glow": (255, 244, 152),
        "short": "+32% Sling Power",
        "hotbar": "+32% Power",
        "desc": "Supercharges your Slingshot with +32% launch power & an extended Golden Sniper Sight!",
    },
    {
        "key": "squad_draught",
        "name": "Reinforce Elixir",
        "kind": "BUFF",
        "hotkey": "3",
        "price": 350,
        "color": (72, 212, 255),
        "glow": (176, 248, 255),
        "short": "+2 Extra Birds",
        "hotbar": "+2 Birds",
        "desc": "Instantly summons +2 powerful reinforcement birds directly into your slingshot queue!",
    },
    # --- ENEMY DEBUFFS ---
    {
        "key": "armor_shatter",
        "name": "Armor Shatter Brew",
        "kind": "DEBUFF",
        "hotkey": "4",
        "price": 300,
        "color": (255, 128, 34),
        "glow": (255, 212, 112),
        "short": "-40% Wall Armor",
        "hotbar": "-40% Armor",
        "desc": "Corrodes ALL enemy walls (-40% wall HP immediately) & cracks armor (+45% damage taken)!",
    },
    {
        "key": "venom_curse",
        "name": "Venom Curse Flask",
        "kind": "DEBUFF",
        "hotkey": "5",
        "price": 340,
        "color": (132, 242, 54),
        "glow": (196, 86, 255),
        "short": "Poison & +45% DMG",
        "hotbar": "Venom +45%",
        "desc": "Curses ALL Pigs & Bosses (-25% pig / -12% boss HP) & makes enemies take +45% more damage!",
    },
    {
        "key": "cryo_hex",
        "name": "Cryo-Fragile Hex",
        "kind": "DEBUFF",
        "hotkey": "6",
        "price": 280,
        "color": (92, 232, 255),
        "glow": (214, 252, 255),
        "short": "Freeze & Brittle",
        "hotbar": "Freeze -35%",
        "desc": "Flash-freezes ALL enemies in deep frost & chills castle walls brittle (+35% shatter damage)!",
    },
    # --- SPIRIT DIVE & DEVIL UNION AWAKENING POTION ---
    {
        "key": "union_elixir",
        "name": "Spirit-Devil Elixir",
        "kind": "BUFF",
        "hotkey": "7",
        "price": 450,
        "color": (192, 56, 255),
        "glow": (88, 255, 188),
        "short": "Spirit Dive / Union",
        "hotbar": "Dive/Union",
        "desc": "REQUIRED to awaken Spirit Dive (Yuno, Noelle) or Devil Union (Asta, Yami)! Consumed on transformation (Buy with Gold).",
    },
]

POTION_BY_KEY: dict[str, dict] = {p["key"]: p for p in POTIONS}
POTION_ORDER: list[str] = [p["key"] for p in POTIONS]


# ======================================================================
# 6 COLLAB CHARACTERS ON THE 0.5% EMERALD SPIN WHEEL (ALL 6 OWNED NOW!)
# ======================================================================

COLLAB_CHARACTER_KEYS: tuple[str, ...] = (
    "gojo",
    "sukuna",
    "yami",
    "yuno",
    "asta",
    "noelle",
)

COLLAB_CHARACTER_INFO: list[dict] = [
    {
        "key": "gojo",
        "name": "Gojo Satoru",
        "series": "Cosmic Bird X Jujutsu Kaisen",
        "accent": (118, 236, 255),
        "secondary": (176, 88, 255),
        "skill": "Domain Expansion (3 Cards)",
        "desc": "Infinite Void • Modified Barriers • Hollow Purple laser!",
    },
    {
        "key": "sukuna",
        "name": "Cursed Sukuna",
        "series": "Cosmic Bird X Jujutsu Kaisen",
        "accent": (255, 86, 98),
        "secondary": (255, 168, 48),
        "skill": "Malevolent Shrine & Fuga",
        "desc": "10s Malevolent Shrine slashes • Divine Flame (Fuga) Bow!",
    },
    {
        "key": "yami",
        "name": "Yami Sukihero",
        "series": "Cosmic Bird X Black Clover",
        "accent": (208, 128, 255),
        "secondary": (255, 212, 74),
        "skill": "Dark Magic & Adramelech",
        "desc": "Dimension Slash Equinox • 5s Black Moon • Devil Union!",
    },
    {
        "key": "yuno",
        "name": "Yuno Grinberryall",
        "series": "Cosmic Bird X Black Clover",
        "accent": (74, 252, 168),
        "secondary": (255, 224, 92),
        "skill": "Spirit Dive (4 Cards)",
        "desc": "Euros • Zypher • Boreas • Spirit Storm spiraling wind beam!",
    },
    {
        "key": "asta",
        "name": "Asta",
        "series": "Cosmic Bird X Black Clover",
        "accent": (255, 72, 88),
        "secondary": (48, 22, 34),
        "skill": "Devil Union (3 Cards)",
        "desc": "Infinite Slash Equinox • Black Meteor • Black Hurricane!",
    },
    {
        "key": "noelle",
        "name": "Noelle Silva",
        "series": "Cosmic Bird X Black Clover",
        "accent": (84, 224, 255),
        "secondary": (152, 124, 255),
        "skill": "3 Royal Water Forms",
        "desc": "Valkyrie Armor • Undine Tsunami/Bubbles • 10s Leviathan!",
    },
]

# Aliases kept for backwards compatibility across modules
LIMITED_CHARACTER_KEYS: tuple[str, ...] = COLLAB_CHARACTER_KEYS
LIMITED_CHARACTER_INFO: list[dict] = COLLAB_CHARACTER_INFO


# ======================================================================
# EMERALD SPIN THE WHEEL SEGMENTS (EXACT 0.5% COLLAB CHARACTER ODDS!)
# ======================================================================

WHEEL_SEGMENTS: list[dict] = [
    {
        "id": "collab_jackpot",
        "label": "COLLAB!",
        "sub": "0.5% WIN",
        "weight": 0.005,  # EXACT 0.5%
        "color": (255, 198, 38),
        "text_col": (24, 14, 4),
        "reward_type": "collab_char",
        "amount": 1,
    },
    {
        "id": "gold_small",
        "label": "+250 G",
        "sub": "Gold Pouch",
        "weight": 0.315,
        "color": (48, 84, 152),
        "text_col": WHITE,
        "reward_type": "gold",
        "amount": 250,
    },
    {
        "id": "buff_potion",
        "label": "BUFF POT",
        "sub": "Random Buff",
        "weight": 0.140,
        "color": (198, 62, 74),
        "text_col": WHITE,
        "reward_type": "buff_potion",
        "amount": 1,
    },
    {
        "id": "gold_med",
        "label": "+500 G",
        "sub": "Gold Chest",
        "weight": 0.240,
        "color": (64, 52, 148),
        "text_col": WHITE,
        "reward_type": "gold",
        "amount": 500,
    },
    {
        "id": "debuff_potion",
        "label": "HEX POT",
        "sub": "Enemy Debuff",
        "weight": 0.130,
        "color": (44, 142, 72),
        "text_col": WHITE,
        "reward_type": "debuff_potion",
        "amount": 1,
    },
    {
        "id": "gold_big",
        "label": "+1,000 G",
        "sub": "Royal Gold",
        "weight": 0.115,
        "color": (166, 68, 188),
        "text_col": WHITE,
        "reward_type": "gold",
        "amount": 1000,
    },
    {
        "id": "emerald_rebate",
        "label": "+3 GEM",
        "sub": "Emeralds",
        "weight": 0.040,
        "color": (24, 168, 128),
        "text_col": WHITE,
        "reward_type": "emerald",
        "amount": 3,
    },
    {
        "id": "gold_mega",
        "label": "+2,500 G",
        "sub": "Vault Stash",
        "weight": 0.015,
        "color": (222, 118, 28),
        "text_col": WHITE,
        "reward_type": "gold",
        "amount": 2500,
    },
]


def roll_emerald_wheel(rng: random.Random | None = None) -> int:
    """Roll an index into WHEEL_SEGMENTS with EXACT 0.5% (0.005) probability for index 0 (Limited Edition Character)."""
    r = (rng or random).random()
    if r < LIMITED_WHEEL_WIN_RATE:
        return 0
    # Normalize remaining 99.5% across indices 1..7 strictly by their weights
    rem = r - LIMITED_WHEEL_WIN_RATE
    non_jackpot_total = sum(seg["weight"] for seg in WHEEL_SEGMENTS[1:])
    scaled = rem * (non_jackpot_total / (1.0 - LIMITED_WHEEL_WIN_RATE))
    acc = 0.0
    for idx in range(1, len(WHEEL_SEGMENTS)):
        acc += WHEEL_SEGMENTS[idx]["weight"]
        if scaled < acc:
            return idx
    return 1


# ======================================================================
# CRISP PROCEDURAL CURRENCY & POTION FLASK ARTWORK HELPERS
# ======================================================================

def draw_gold_coin(surface: pygame.Surface, cx: float, cy: float, radius: float = 11.0, anim_time: float = 0.0) -> None:
    """Draw a gleaming beveled 3D Gold Coin icon."""
    r = max(5, int(round(radius)))
    ix, iy = int(round(cx)), int(round(cy))
    pygame.draw.circle(surface, (112, 72, 8), (ix, iy + 1), r + 1)
    pygame.draw.circle(surface, GOLD, (ix, iy), r)
    pygame.draw.circle(surface, (236, 174, 24), (ix, iy), max(3, int(r * 0.78)))
    pygame.draw.circle(surface, (255, 242, 148), (ix, iy), max(3, int(r * 0.72)), 1)
    # Center star / coin stamp
    sr = max(2, int(r * 0.42))
    pygame.draw.polygon(
        surface,
        (255, 248, 192),
        [(ix, iy - sr), (ix + sr * 0.65, iy), (ix, iy + sr), (ix - sr * 0.65, iy)],
    )
    # Animated specular glint
    gl = 0.5 + 0.5 * math.sin(anim_time * 4.5)
    if gl > 0.35:
        pygame.draw.circle(surface, WHITE, (ix - int(r * 0.34), iy - int(r * 0.34)), max(1, int(r * 0.22)))


def draw_emerald_gem(surface: pygame.Surface, cx: float, cy: float, radius: float = 11.5, anim_time: float = 0.0) -> None:
    """Draw a radiant faceted Emerald Gem icon."""
    r = max(5.0, float(radius))
    ix, iy = float(cx), float(cy)
    # Soft emerald radiance glow
    gl_r = int(r * 1.65)
    gs = pygame.Surface((gl_r * 2 + 4, gl_r * 2 + 4), pygame.SRCALPHA)
    gc = gl_r + 2
    pygame.draw.circle(gs, (48, 248, 142, int(48 + 26 * math.sin(anim_time * 4.2))), (gc, gc), gl_r)
    surface.blit(gs, (int(ix - gc), int(iy - gc)))

    # Faceted octagonal / diamond emerald cut
    outer = [
        (ix, iy - r * 1.08),
        (ix + r * 0.84, iy - r * 0.34),
        (ix + r * 0.84, iy + r * 0.34),
        (ix, iy + r * 1.08),
        (ix - r * 0.84, iy + r * 0.34),
        (ix - r * 0.84, iy - r * 0.34),
    ]
    inner = [
        (ix, iy - r * 0.60),
        (ix + r * 0.46, iy - r * 0.18),
        (ix + r * 0.46, iy + r * 0.18),
        (ix, iy + r * 0.60),
        (ix - r * 0.46, iy + r * 0.18),
        (ix - r * 0.46, iy - r * 0.18),
    ]
    pygame.draw.polygon(surface, (18, 168, 86), outer)
    # Bright upper-left emerald facets
    pygame.draw.polygon(surface, (76, 252, 152), [outer[0], outer[1], inner[1], inner[0]])
    pygame.draw.polygon(surface, (148, 255, 198), [outer[5], outer[0], inner[0], inner[5]])
    # Deep lower-right emerald shadow facets
    pygame.draw.polygon(surface, (10, 112, 56), [outer[2], outer[3], inner[3], inner[2]])
    pygame.draw.polygon(surface, (52, 236, 134), inner)
    pygame.draw.polygon(surface, (8, 66, 34), outer, 2)
    pygame.draw.polygon(surface, (206, 255, 226), inner, 1)
    pygame.draw.circle(surface, WHITE, (int(ix - r * 0.24), int(iy - r * 0.36)), max(1, int(r * 0.19)))


def draw_potion_flask(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    potion_key: str,
    radius: float = 20.0,
    anim_time: float = 0.0,
) -> None:
    """Render an ornate glowing glass alchemist potion flask with bubbling elixir & cork stopper."""
    p = POTION_BY_KEY.get(potion_key, POTIONS[0])
    col = p["color"]
    glow = p["glow"]
    r = max(10.0, float(radius))
    ix, iy = int(round(cx)), int(round(cy))

    # Soft outer elixir glow
    gr = int(r * 1.55)
    gs = pygame.Surface((gr * 2 + 4, gr * 2 + 4), pygame.SRCALPHA)
    gc = gr + 2
    pygame.draw.circle(gs, (*glow, int(52 + 24 * math.sin(anim_time * 4.5))), (gc, gc), gr)
    surface.blit(gs, (ix - gc, iy - gc))

    # Glass bulb base (slightly below center)
    by = int(iy + r * 0.22)
    br = int(r * 0.78)
    # Glass neck + wooden cork stopper
    neck_w = max(5, int(r * 0.44))
    neck_h = max(6, int(r * 0.56))
    neck_r = pygame.Rect(ix - neck_w // 2, by - br - neck_h + 3, neck_w, neck_h)
    cork_r = pygame.Rect(ix - int(neck_w * 0.44), neck_r.y - max(4, int(r * 0.26)), max(4, int(neck_w * 0.88)), max(5, int(r * 0.30)))
    pygame.draw.rect(surface, (162, 108, 56), cork_r, border_radius=2)
    pygame.draw.rect(surface, (76, 46, 18), cork_r, 1, border_radius=2)
    pygame.draw.rect(surface, (196, 224, 246), neck_r, border_radius=2)
    pygame.draw.rect(surface, (52, 74, 102), neck_r, 1, border_radius=2)
    # Glass rim lip
    pygame.draw.rect(surface, (232, 246, 255), (neck_r.x - 2, neck_r.y, neck_r.w + 4, max(3, int(r * 0.16))), border_radius=2)

    # Dark glass bulb interior + glowing colored potion liquid (lower 70%)
    pygame.draw.circle(surface, (24, 34, 54), (ix, by), br)
    liq = pygame.Surface((br * 2 + 4, br * 2 + 4), pygame.SRCALPHA)
    lc = br + 2
    if potion_key == "union_elixir":
        # Twin Spirit-Emerald (left) & Devil-Crimson (right) swirling dual-aura elixir!
        pygame.draw.circle(liq, (48, 232, 148, 244), (lc, lc), br - 2)
        right_half = pygame.Surface((br * 2 + 4, br * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(right_half, (228, 34, 68, 244), (lc, lc), br - 2)
        pygame.draw.rect(right_half, (0, 0, 0, 0), (0, 0, lc, br * 2 + 4))
        liq.blit(right_half, (0, 0))
        # Glowing violet-gold spiral divider down the center
        pygame.draw.line(liq, (255, 224, 92, 235), (lc, max(2, lc - br + 4)), (lc, lc + br - 3), max(2, int(r * 0.11)))
    else:
        pygame.draw.circle(liq, (*col, 242), (lc, lc), br - 2)
    # Cut off upper 32% of liquid with gentle animated wave!
    wave_y = int(lc - br * 0.24 + math.sin(anim_time * 5.0) * 1.8)
    pygame.draw.rect(liq, (0, 0, 0, 0), (0, 0, br * 2 + 4, max(0, wave_y)))
    pygame.draw.ellipse(liq, (*glow, 235), (lc - int(br * 0.86), wave_y - 3, int(br * 1.72), 6))
    # Rising elixir bubbles inside flask!
    for bi in range(3):
        bph = (anim_time * 1.4 + bi * 0.37) % 1.0
        bx_b = lc + int(math.sin(anim_time * 3.0 + bi * 2.2) * (br * 0.44))
        by_b = int(lc + br * 0.65 - bph * (br * 0.85))
        if by_b > wave_y + 2:
            pygame.draw.circle(liq, (255, 255, 255, 200), (bx_b, by_b), max(1, int(r * 0.11)))
    surface.blit(liq, (ix - lc, by - lc))

    # Crisp glass outline & curved specular reflection
    pygame.draw.circle(surface, (224, 244, 255), (ix, by), br, max(2, int(r * 0.10)))
    pygame.draw.circle(surface, (46, 62, 86), (ix, by), br + 1, 1)
    pygame.draw.arc(
        surface,
        WHITE,
        (ix - int(br * 0.72), by - int(br * 0.72), int(br * 1.44), int(br * 1.44)),
        math.pi * 0.62,
        math.pi * 1.08,
        max(2, int(r * 0.12)),
    )
    # Small gold collar tag (BUFF = gold ring, DEBUFF = violet ring)
    ring_c = GOLD if p["kind"] == "BUFF" else (216, 112, 255)
    pygame.draw.rect(surface, ring_c, (neck_r.x - 1, neck_r.bottom - 4, neck_r.w + 2, 4), border_radius=2)
