"""500-Level Campaign & Unlimited Endless Castles: 80 Wall Designs, 10 Colossal Bosses, Mini-Bosses & Persistence."""

from __future__ import annotations

import json
import math
import os
import random
from dataclasses import dataclass, field

import pymunk

from birds import BIRD_ORDER
from boss_art import BOSS_DESIGNS, get_boss_design
from challenges import (
    BATTLEFIELD_CHALLENGES,
    CHALLENGE_BY_KEY,
    compute_stars_from_tasks,
    evaluate_star_tasks,
    generate_star_tasks_for_level,
    get_challenge_by_key,
    get_challenge_for_level,
)
from constants import (
    DEFAULT_GRAPHICS_QUALITY,
    GOLD,
    GRAPHICS_QUALITIES,
    GROUND_Y,
    MATERIALS,
    PIG_TYPES,
    SQUAD_MAX_POINTS,
    UNUSED_BIRD_BONUS,
    WORLD_WIDTH,
    build_random_squad_for_budget,
    get_bird_points,
    get_squad_point_budget,
    sanitize_squad_for_budget,
)
from entities import Block, BossChest, Pig
from shop_data import (
    BOSS_RAID_EMERALD_REWARD,
    BOSS_RAID_GOLD_REWARD,
    LIMITED_CHARACTER_KEYS,
    POTION_ORDER,
    STARTER_EMERALDS,
    STARTER_GOLD,
    compute_boss_chest_rewards,
)
from slingshot_skins import SLINGSHOT_SKIN_BY_KEY
from wall_designs import WALL_DESIGNS, get_wall_design, get_wall_design_id_for_level


def _resolve_user_save_path() -> str:
    """Store saves in the per-user OS profile folder (OUTSIDE the game directory) so forwarding
    or zipping the game folder to a friend ALWAYS starts them fresh at zero score & clean saves!"""
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    if base:
        save_dir = os.path.join(base, "CosmicBirds")
    else:
        save_dir = os.path.join(os.path.expanduser("~"), ".local", "share", "CosmicBirds")
    return os.path.join(save_dir, "save_data.json")


SAVE_PATH = _resolve_user_save_path()

CAMPAIGN_LEVEL_COUNT: int = 500
ENDLESS_MAX_WAVE: int | None = None  # Unlimited Endless waves!
ENDLESS_MILESTONES: list[int] = [
    1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50,
    55, 60, 65, 70, 75, 80, 85, 90, 95, 100,
    125, 150, 175, 200, 250, 300, 350, 400, 500, 1000,
]


# ======================================================================
# REBALANCED DURABILITY, PIG HP & BOSS SCALING (ARMOR ALWAYS > BIRD PWR!)
# ======================================================================

def get_wall_durability_scale(level_num: int, is_endless: bool = True) -> float:
    """Progressive great wall durability scaling (upgrades every 5 levels & across all 80 Wall Designs)."""
    w = max(1, int(level_num))
    if w == 1:
        return 1.00
    wall_tier = w // 5
    design = get_wall_design(get_wall_design_id_for_level(w))
    design_bonus = (float(design["durability_mult"]) - 1.0) * 0.24
    if w <= 50:
        base = 1.08 + 0.056 * (w - 1) + 0.14 * wall_tier
    elif w <= 150:
        base = 5.22 + 0.050 * (w - 50) + 0.06 * (wall_tier - 10)
    else:
        base = 11.42 + math.log1p((w - 150) * 0.08) * 4.3
    mode_mult = 1.0 if is_endless else 0.96
    return round(max(1.08, (base + design_bonus) * mode_mult), 2)


def get_bird_damage_scale_for_level(level_num: int, durability_scale: float, is_endless: bool = True) -> float:
    """Nerfed bird additional damage scaling: Wall Armor is ALWAYS strictly higher than Bird Power on level >= 2,
    while keeping walls genuinely breakable (~1.35x to ~2.15x effective durability ratio) with strategy!"""
    w = max(1, int(level_num))
    dur = max(1.0, float(durability_scale))
    if w <= 1:
        return 1.00
    slope = 0.44 if is_endless else 0.50
    raw = 1.0 + (dur - 1.0) * slope
    # Strict mathematical guarantee: Bird Power is ALWAYS < Wall Armor on level/wave >= 2!
    capped = min(raw, max(1.01, dur * 0.78), round(dur - 0.04, 2))
    return round(max(1.0, capped), 2)


def get_pig_hp_scale(level_num: int) -> float:
    """Enhanced progressive durability scaling for regular castle pigs."""
    w = max(1, int(level_num))
    if w <= 1:
        return 1.00
    if w <= 60:
        return round(1.0 + 0.055 * (w - 1), 2)
    return round(4.25 + math.log1p((w - 60) * 0.075) * 2.10, 2)


def get_boss_hp(level_num: int, is_endless: bool = False) -> float:
    """Enhanced massive escalating HP for every 10th-level Colossal Boss (+35% extra durability on Campaign Bosses!)."""
    stage = max(1, int(level_num) // 10)
    base = 6400.0 * (1.0 + 1.25 * (stage - 1) + 0.32 * ((stage - 1) ** 1.48))
    if not is_endless:
        base *= 1.35
    return float(round(base))


def get_miniboss_hp(level_num: int, is_endless: bool = False) -> float:
    """Enhanced escalating HP for every 5th-round Mini-Boss (+30% extra durability on Campaign Mini-Bosses!)."""
    stage = max(1, (int(level_num) + 5) // 10)
    base = 2450.0 * (1.0 + 0.80 * (stage - 1) + 0.18 * ((stage - 1) ** 1.38))
    if not is_endless:
        base *= 1.30
    return float(round(base))


def get_boss_raid_point_budget(stage: int, available_birds: list[str] | None = None) -> int:
    """Escalating Bird Squad Point Budget for Boss Raid!
    Starts at 12 pts on Boss #1 and increases steadily as Boss HP & Durability climb."""
    s = max(1, int(stage))
    raw = SQUAD_MAX_POINTS + ((s - 1) // 3) * 2
    budget = min(60, raw)
    if available_birds:
        max_avail = sum(get_bird_points(k) for k in dict.fromkeys(available_birds))
        if max_avail > 0:
            budget = min(budget, max_avail)
    return max(SQUAD_MAX_POINTS, int(budget))


def get_boss_raid_hp(stage: int) -> float:
    """Escalating GIGANTIC Boss Raid HP across all 100 Bosses and endlessly past Level 101+!"""
    s = max(1, int(stage))
    asc = (s - 1) // len(BOSS_DESIGNS)  # 0 for 1..100, 1 for 101..200, etc.
    base = 14000.0 * (1.0 + 0.42 * (s - 1) + 0.055 * ((s - 1) ** 1.50))
    if asc > 0:
        base *= (1.0 + 0.45 * asc)
    return float(round(base))


def get_boss_raid_armor_mult(stage: int) -> float:
    """Escalating Gigantic Boss Raid Durability / Armor (lower multiplier = much tougher boss carapace!)."""
    s = max(1, int(stage))
    # Starts at 0.78x incoming damage on Boss #1, toughens smoothly down to 0.28x at Boss #100+
    return round(max(0.28, 0.78 - 0.0052 * (s - 1)), 3)


def get_boss_damage_scale(level_num: int, bird_pwr: float) -> float:
    """Scale standard/raw bird damage against massive-HP Bosses so ALL 56 birds can contribute strategically
    (combined with Tier Damage Multipliers & Pig.take_damage's armor cap so Bosses feel genuinely epic!)."""
    if level_num % 10 == 0:
        bhp = get_boss_hp(level_num)
        return round(max(bird_pwr, (bhp / 3600.0) * 0.50), 2)
    if level_num % 5 == 0:
        mhp = get_miniboss_hp(level_num)
        return round(max(bird_pwr, (mhp / 2200.0) * 0.52), 2)
    return round(max(1.0, bird_pwr), 2)


def get_target_pig_count(level_num: int) -> int:
    """Target enemy count: Colossal Bosses bring an escalating escort army; regular/Mini-Boss levels add +5 per 5-round tier!"""
    w = max(1, int(level_num))
    if w % 10 == 0:
        # Colossal Boss + escalating escort enemies (NOT boss only!)
        stage = max(1, w // 10)
        return 1 + min(14, 5 + (stage - 1) * 2)
    if w < 5:
        return 4 + w  # Lv 1: 5, Lv 2: 6, Lv 3: 7, Lv 4: 8
    tier5 = w // 5
    # Lv 5..9: 10 (+Mini-Boss on 5), Lv 11..14: 15, Lv 15..19: 20 (+Mini-Boss on 15), ..., up to 70!
    return min(70, 5 + tier5 * 5)


@dataclass
class BlockSpec:
    x: float
    y: float
    width: float
    height: float
    material: str
    angle: float = 0.0
    wall_design_id: int = 0


@dataclass
class PigSpec:
    x: float
    y: float
    tier: str
    hp_override: float | None = None
    boss_design_id: int = 0
    radius_override: float | None = None


@dataclass
class BannerSpec:
    """Decorative fluttering medieval pennant banner atop castle spires."""

    x: float
    y: float
    color: tuple[int, int, int] = (224, 48, 52)
    trim: tuple[int, int, int] = GOLD
    pole_h: float = 42.0


@dataclass
class ChestSpec:
    """Guarded Boss Treasure Chest yielding Gold & Emerald rewards upon Boss/Mini-Boss defeat."""

    x: float
    y: float
    is_colossal: bool = False
    gold_reward: int = 800
    emerald_reward: int = 6


# Alias all 50 Battlefield Challenges from challenges.py for full compatibility
BATTLEFIELD_MODIFIERS: list[dict] = BATTLEFIELD_CHALLENGES


def get_modifier_for_level(level_num: int, is_endless: bool = False) -> dict:
    """Assign one of all 50 Battlefield Challenges deterministically for every Level & Endless Wave!"""
    return get_challenge_for_level(level_num, is_endless=is_endless)


@dataclass
class Level:
    """Data container & spawner for 500 Campaign levels and Unlimited Endless waves."""

    number: int
    name: str
    subtitle: str
    theme: str
    birds: list[str]
    chapter: str = "Chapter 1"
    castle_era: str = "Outpost"
    is_endless: bool = False
    is_boss_raid: bool = False
    raid_armor_mult: float = 1.0
    stories: int = 2
    durability_scale: float = 1.0
    wall_design_id: int = 1
    wall_design_name: str = "Oak Palisade"
    is_boss_level: bool = False
    is_miniboss_level: bool = False
    boss_design_id: int = 0
    boss_name: str = ""
    boss_hp: float = 0.0
    pig_hp_scale: float = 1.0
    boss_damage_scale: float = 1.0
    blocks: list[BlockSpec] = field(default_factory=list)
    pigs: list[PigSpec] = field(default_factory=list)
    banners: list[BannerSpec] = field(default_factory=list)
    chests: list[ChestSpec] = field(default_factory=list)
    star_thresholds: tuple[int, int, int] = (25000, 38000, 50000)
    star_tasks: list[dict] = field(default_factory=list)
    modifier_id: int = 0
    modifier_key: str = ""
    modifier_name: str = ""
    modifier_desc: str = ""
    modifier_category: str = ""
    modifier_color: tuple[int, int, int] = GOLD
    modifier_cfg: dict = field(default_factory=dict)
    wind_accel: float = 0.0
    gravity_mult: float = 1.0

    def __post_init__(self) -> None:
        mod = get_challenge_by_key(self.modifier_key) if self.modifier_key else get_challenge_for_level(self.number, is_endless=self.is_endless)
        if mod is not None:
            self.modifier_cfg = dict(mod)
            self.modifier_id = int(mod["id"])
            self.modifier_key = str(mod["key"])
            self.modifier_name = str(mod["name"])
            self.modifier_desc = str(mod["desc"])
            self.modifier_category = str(mod.get("category", "Cosmic"))
            self.modifier_color = tuple(mod["color"])
            self.wind_accel = float(mod.get("wind_accel", 0.0))
            self.gravity_mult = float(mod.get("gravity_mult", 1.0))
        if not self.star_tasks:
            tnt_cnt = sum(1 for blk in self.blocks if blk.material == "tnt") + int(self.modifier_cfg.get("extra_tnt", 0))
            self.star_tasks = generate_star_tasks_for_level(
                self.number,
                is_boss=bool(self.is_boss_level),
                is_miniboss=bool(self.is_miniboss_level),
                is_endless=bool(self.is_endless),
                block_count=len(self.blocks),
                pig_count=len(self.pigs),
                tnt_count=tnt_cnt,
                squad_size=max(1, len(self.birds)),
                challenge_key=self.modifier_key,
            )

    def spawn(self, space: pymunk.Space) -> tuple[list[Block], list[Pig]]:
        mcfg = self.modifier_cfg or {}
        blk_hp_mult = float(mcfg.get("block_hp_mult", 1.0))
        elast_bonus = float(mcfg.get("block_elasticity_bonus", 0.0))
        fric_mult = float(mcfg.get("block_friction_mult", 1.0))
        extra_tnt = int(mcfg.get("extra_tnt", 0))
        n_pyl_cfg = int(mcfg.get("shield_pylons", 0))
        pig_hp_mult = float(mcfg.get("pig_hp_mult", 1.0))
        enrage_ratio = float(mcfg.get("pig_enrage_hp_ratio", 0.50))

        # Optional extra_tnt challenge: convert up to N compact non-TNT blocks into live TNT crates (zero geometry shift!)
        tnt_convert_idxs: set[int] = set()
        if extra_tnt > 0 and self.blocks:
            cands_tnt = [
                (idx, b) for idx, b in enumerate(self.blocks)
                if b.material != "tnt" and b.width <= 76.0 and b.height <= 76.0
            ]
            if not cands_tnt:
                cands_tnt = [(idx, b) for idx, b in enumerate(self.blocks) if b.material != "tnt"]
            if cands_tnt:
                step = max(1, len(cands_tnt) // (extra_tnt + 1))
                for ti in range(min(extra_tnt, len(cands_tnt))):
                    tnt_convert_idxs.add(cands_tnt[min(len(cands_tnt) - 1, (ti + 1) * step)][0])

        spawned_blocks: list[Block] = []
        for idx, b in enumerate(self.blocks):
            mat = "tnt" if idx in tnt_convert_idxs else b.material
            blk = Block(
                space,
                b.x,
                b.y,
                b.width,
                b.height,
                mat,
                b.angle,
                durability_scale=self.durability_scale * blk_hp_mult,
                wall_design_id=(b.wall_design_id if b.wall_design_id > 0 else self.wall_design_id),
            )
            if elast_bonus > 0.0:
                blk.shape.elasticity = min(0.86, float(blk.shape.elasticity) + elast_bonus)
            if fric_mult != 1.0:
                blk.shape.friction = max(0.08, float(blk.shape.friction) * fric_mult)
            if mcfg.get("frost_aura", False):
                blk.frost_timer = 999.0
            spawned_blocks.append(blk)

        # Designate 1-3 glowing Cursed Shield Pylon blocks when a Shield Pylon challenge is active!
        if n_pyl_cfg > 0 and spawned_blocks:
            cands = [blk for blk in spawned_blocks if blk.material != "tnt" and blk.width >= 24.0]
            if cands:
                cands.sort(key=lambda blk: float(blk.body.position.y))
                n_pyl = min(n_pyl_cfg, max(1, len(cands) // 4))
                step = max(1, len(cands) // (n_pyl + 1))
                for pi in range(n_pyl):
                    cands[min(len(cands) - 1, (pi + 1) * step)].is_shield_pylon = True

        spawned_pigs: list[Pig] = []
        for p in self.pigs:
            hp_ov = (float(p.hp_override) * pig_hp_mult) if p.hp_override is not None else None
            pig = Pig(
                space,
                p.x,
                p.y,
                p.tier,
                hp_override=hp_ov,
                boss_design_id=p.boss_design_id,
                boss_level=self.number,
                pig_hp_scale=self.pig_hp_scale * (1.0 if hp_ov is not None else pig_hp_mult),
                boss_damage_scale=self.boss_damage_scale,
                is_endless=self.is_endless,
                radius_override=p.radius_override,
            )
            pig.enrage_hp_ratio = enrage_ratio
            pig.raid_armor_mult = float(getattr(self, "raid_armor_mult", 1.0))
            spawned_pigs.append(pig)
        return spawned_blocks, spawned_pigs

    def compute_stars(self, score: int = 0, task_results: list[dict] | None = None, victory: bool = True) -> int:
        """Compute earned stars (1..3) strictly from completed Star Tasks (NOT score points!)."""
        if task_results is not None:
            return compute_stars_from_tasks(task_results, victory=victory)
        return 1 if victory else 0


class _CastleBuilder:
    """Architecturally flush structural builder guaranteeing zero-overlap stable tall fortresses."""

    def __init__(self) -> None:
        self.blocks: list[BlockSpec] = []
        self.pigs: list[PigSpec] = []
        self.banners: list[BannerSpec] = []
        self.chests: list[ChestSpec] = []
        self.tower_tops: list[tuple[float, float, float]] = []  # (center_x, roof_top_y, last_span)

    def block(self, center_x: float, bottom_y: float, width: float, height: float, material: str) -> float:
        self.blocks.append(BlockSpec(center_x, bottom_y - height * 0.5, width, height, material))
        return bottom_y - height

    def tnt(self, center_x: float, bottom_y: float, size: float = 36.0) -> float:
        return self.block(center_x, bottom_y, size, size, "tnt")

    def pig(
        self,
        center_x: float,
        bottom_y: float,
        tier: str = "minion",
        hp_override: float | None = None,
        boss_design_id: int = 0,
        radius_override: float | None = None,
    ) -> float:
        radius = float(radius_override) if (radius_override is not None and radius_override > 0.0) else float(PIG_TYPES[tier]["radius"])
        self.pigs.append(PigSpec(center_x, bottom_y - radius, tier, hp_override=hp_override, boss_design_id=boss_design_id, radius_override=radius_override))
        return bottom_y - radius * 2.0

    def miniboss(self, center_x: float, bottom_y: float, hp_override: float, boss_design_id: int) -> float:
        return self.pig(center_x, bottom_y, tier="miniboss", hp_override=hp_override, boss_design_id=boss_design_id)

    def boss(self, center_x: float, bottom_y: float, hp_override: float, boss_design_id: int, radius_override: float | None = None) -> float:
        return self.pig(center_x, bottom_y, tier="boss", hp_override=hp_override, boss_design_id=boss_design_id, radius_override=radius_override)

    def can_place_pig(self, cx: float, cy: float, radius: float, margin: float = 4.0) -> bool:
        if cx < 820.0 + radius or cx > WORLD_WIDTH - 52.0 - radius:
            return False
        if cy < 126.0 + radius or cy > GROUND_Y - radius + 1.5:
            return False
        for blk in self.blocks:
            hw = blk.width * 0.5 + margin
            hh = blk.height * 0.5 + margin
            nx = max(blk.x - hw, min(cx, blk.x + hw))
            ny = max(blk.y - hh, min(cy, blk.y + hh))
            if (cx - nx) ** 2 + (cy - ny) ** 2 < radius * radius:
                return False
        for existing in self.pigs:
            er = float(PIG_TYPES[existing.tier]["radius"])
            min_d = radius + er + margin
            if (cx - existing.x) ** 2 + (cy - existing.y) ** 2 < min_d * min_d:
                return False
        for ch in self.chests:
            if abs(cx - ch.x) < (radius + 46.0) and cy > (GROUND_Y - 64.0 - radius):
                return False
        return True

    def place_miniboss_safely(self, level_num: int, is_endless: bool = False) -> int:
        """Place Mini-Boss cleanly on SOLID GROUND strictly OUTSIDE all castle frames (NEVER atop or inside walls!)
        so its heavy body NEVER crushes or destroys any castle frame — plus place its guarded Gold+Emerald Boss Chest!"""
        m_hp = get_miniboss_hp(level_num, is_endless=is_endless)
        # Coprime stride 11 spreads all 100 distinct bosses across diverse factions & 20 Enraged archetypes immediately!
        b_did = ((max(0, level_num // 10) * 2 + 1) * 11) % len(BOSS_DESIGNS)
        mr = float(PIG_TYPES["miniboss"]["radius"])
        cy_g = float(GROUND_Y) - mr

        # Candidate open ground positions strictly outside castle wall footprints (front vanguard & rear courtyard!)
        # Shield wall sits at x=1082 or x=1144 (half-width <= 15); towers start >= x=1195.
        candidates = [978.0, 922.0, 1020.0, 885.0, 2248.0, 2292.0, 855.0]
        chosen_x: float | None = None

        for margin_req in (26.0, 18.0, 12.0):
            for gx in candidates:
                # Check strict block clearance first (ignore loose ground pigs — we'll relocate any pig in this spot!)
                ok_blocks = True
                for blk in self.blocks:
                    hw = blk.width * 0.5 + margin_req
                    hh = blk.height * 0.5 + margin_req
                    nx = max(blk.x - hw, min(gx, blk.x + hw))
                    ny = max(blk.y - hh, min(cy_g, blk.y + hh))
                    if (gx - nx) ** 2 + (cy_g - ny) ** 2 < mr * mr:
                        ok_blocks = False
                        break
                if ok_blocks:
                    chosen_x = gx
                    break
            if chosen_x is not None:
                break

        if chosen_x is None:
            chosen_x = 918.0

        # Clear any loose ground pigs within Mini-Boss's clear arena zone so there is ZERO spawn overlap!
        self.pigs = [
            p for p in self.pigs
            if p.tier in ("miniboss", "boss") or math.hypot(p.x - chosen_x, p.y - cy_g) > (mr + 42.0)
        ]
        self.pigs.append(PigSpec(chosen_x, cy_g, "miniboss", hp_override=m_hp, boss_design_id=b_did))

        # Place guarded Mini-Boss Treasure Chest cleanly on solid ground beside the Mini-Boss!
        g_rew, e_rew = compute_boss_chest_rewards(level_num, is_colossal_boss=False, is_endless=is_endless)
        chest_x = chosen_x - 86.0 if chosen_x >= 940.0 else chosen_x + 86.0
        # Ensure chest doesn't overlap any block
        for cx_try in (chest_x, chosen_x - 94.0, 836.0, 2318.0):
            blk_hit = any(
                abs(cx_try - blk.x) < (blk.width * 0.5 + 38.0) and (blk.y + blk.height * 0.5) > GROUND_Y - 56.0
                for blk in self.blocks
            )
            if not blk_hit and abs(cx_try - chosen_x) >= mr + 44.0:
                chest_x = cx_try
                break
        # Keep regular ground pigs clear of the chest pedestal too
        self.pigs = [
            p for p in self.pigs
            if p.tier in ("miniboss", "boss") or math.hypot(p.x - chest_x, p.y - (GROUND_Y - 24.0)) > 52.0
        ]
        self.chests.append(ChestSpec(chest_x, float(GROUND_Y), is_colossal=False, gold_reward=g_rew, emerald_reward=e_rew))
        return b_did

    def pack_companion_pigs(self, target_total: int, elite_pig_fn, rng: random.Random) -> None:
        """Pack additional companion pigs cleanly (+5 per high-level step) with strict zero-overlap checks."""
        if len(self.pigs) >= target_total:
            return

        # 1. Gather wide horizontal roof slabs for upper-level guards
        roof_slabs = [
            blk for blk in self.blocks
            if blk.width >= 76.0 and blk.height <= 26.0 and blk.material != "tnt" and (blk.y - blk.height * 0.5) >= 165.0
        ]
        rng.shuffle(roof_slabs)
        for blk in roof_slabs:
            if len(self.pigs) >= target_total:
                return
            slab_top = blk.y - blk.height * 0.5
            x_left = blk.x - blk.width * 0.42
            x_right = blk.x + blk.width * 0.42
            tier = elite_pig_fn(2)
            r = float(PIG_TYPES[tier]["radius"])
            x_cur = x_left + r + 4.0
            while x_cur <= x_right - r - 4.0 and len(self.pigs) < target_total:
                if self.can_place_pig(x_cur, slab_top - r, r, margin=3.5):
                    self.pigs.append(PigSpec(x_cur, slab_top - r, tier))
                    x_cur += r * 2.0 + 7.0
                    tier = elite_pig_fn(2)
                    r = float(PIG_TYPES[tier]["radius"])
                else:
                    x_cur += 16.0

        # 2. Pack open interior ground bays, courtyards between towers, rear flank & front vanguard ground!
        ground_xs = list(range(1175, WORLD_WIDTH - 75, 22)) + list(range(850, 1135, 22))
        for gx in ground_xs:
            if len(self.pigs) >= target_total:
                return
            tier = elite_pig_fn(0)
            r = float(PIG_TYPES[tier]["radius"])
            if self.can_place_pig(float(gx), float(GROUND_Y) - r, r, margin=3.5):
                self.pigs.append(PigSpec(float(gx), float(GROUND_Y) - r, tier))

        # 3. For massive high-level waves (45..70 pigs), add a clean zero-overlap Vanguard Garrison Tower on front ground!
        if len(self.pigs) < target_total:
            # Check if x=[840..1020] is clear of tall blocks AND clear of any front-ground Mini-Boss / Boss Chest!
            has_front_blocks = any(825.0 <= blk.x <= 1035.0 for blk in self.blocks)
            has_front_boss = any(p.tier in ("miniboss", "boss") and p.x <= 1120.0 for p in self.pigs) or any(c.x <= 1120.0 for c in self.chests)
            if not has_front_blocks and not has_front_boss:
                # Clear loose ground pigs in [840..1020] to replace with a multi-story garrison holding 2x-3x more pigs!
                self.pigs = [p for p in self.pigs if p.tier in ("miniboss", "boss") or not (835.0 <= p.x <= 1025.0)]
                v_floors = [
                    {"span": 168, "h": 72, "pw": 18, "rh": 16, "pmat": "stone", "rmat": "stone", "pig": elite_pig_fn(0), "pig2": elite_pig_fn(0)},
                    {"span": 156, "h": 66, "pw": 16, "rh": 15, "pmat": "reinforced", "rmat": "stone", "pig": elite_pig_fn(1), "pig2": elite_pig_fn(1)},
                    {"span": 144, "h": 62, "pw": 16, "rh": 14, "pmat": "wood", "rmat": "wood", "pig": elite_pig_fn(2), "pig2": elite_pig_fn(2)},
                    {"span": 132, "h": 56, "pw": 14, "rh": 14, "pmat": "wood", "rmat": "wood", "pig": elite_pig_fn(3), "pig2": elite_pig_fn(3)},
                ]
                self.tower(930.0, v_floors, roof_pig=elite_pig_fn(3), roof_pig2=elite_pig_fn(3))

        # 4. Second pass over any remaining open perch spots (smaller minion guards fit tight bays cleanly!)
        if len(self.pigs) < target_total:
            mr = float(PIG_TYPES["minion"]["radius"])
            for blk in roof_slabs:
                if len(self.pigs) >= target_total:
                    return
                slab_top = blk.y - blk.height * 0.5
                x_cur = blk.x - blk.width * 0.44 + mr
                while x_cur <= blk.x + blk.width * 0.44 - mr and len(self.pigs) < target_total:
                    if self.can_place_pig(x_cur, slab_top - mr, mr, margin=2.5):
                        self.pigs.append(PigSpec(x_cur, slab_top - mr, "minion"))
                        x_cur += mr * 2.0 + 5.0
                    else:
                        x_cur += 14.0
            for gx in range(840, WORLD_WIDTH - 65, 18):
                if len(self.pigs) >= target_total:
                    return
                if self.can_place_pig(float(gx), float(GROUND_Y) - mr, mr, margin=2.5):
                    self.pigs.append(PigSpec(float(gx), float(GROUND_Y) - mr, "minion"))

    def banner(self, x: float, bottom_y: float, color: tuple[int, int, int] = (218, 44, 52), pole_h: float = 40.0) -> None:
        self.banners.append(BannerSpec(x, bottom_y, color=color, trim=GOLD, pole_h=pole_h))

    def bay(
        self,
        center_x: float,
        bottom_y: float,
        span_w: float,
        pillar_h: float,
        pillar_w: float,
        roof_h: float,
        pillar_mat: str,
        roof_mat: str,
        left_mat: str | None = None,
        right_mat: str | None = None,
        center_pillar_mat: str | None = None,
    ) -> float:
        lx = center_x - span_w * 0.5 + pillar_w * 0.5
        rx = center_x + span_w * 0.5 - pillar_w * 0.5
        self.block(lx, bottom_y, pillar_w, pillar_h, left_mat or pillar_mat)
        self.block(rx, bottom_y, pillar_w, pillar_h, right_mat or pillar_mat)
        if center_pillar_mat is not None:
            self.block(center_x, bottom_y, max(16.0, pillar_w - 4.0), pillar_h, center_pillar_mat)
        pillar_top = bottom_y - pillar_h
        return self.block(center_x, pillar_top, span_w, roof_h, roof_mat)

    def battlements(self, center_x: float, bottom_y: float, span_w: float, mat: str, merlon_h: float = 18.0) -> None:
        w = 20.0
        self.block(center_x - span_w * 0.5 + w * 0.5 + 2.0, bottom_y, w, merlon_h, mat)
        self.block(center_x + span_w * 0.5 - w * 0.5 - 2.0, bottom_y, w, merlon_h, mat)

    def shield_wall(self, x: float, heights: list[tuple[float, float, str]]) -> None:
        """Build a stacked freestanding armored outer shield wall."""
        cur_y = float(GROUND_Y)
        for w, h, mat in heights:
            cur_y = self.block(x, cur_y, w, h, mat)

    def tower(
        self,
        center_x: float,
        floors: list[dict],
        roof_pig: str | None = None,
        roof_pig2: str | None = None,
        roof_battlements: str | None = None,
        banner_color: tuple[int, int, int] | None = None,
    ) -> float:
        cur_y = float(GROUND_Y)
        last_span = 120.0
        for fl in floors:
            span = float(fl["span"])
            h = float(fl["h"])
            pw = float(fl.get("pw", 22.0))
            rh = float(fl.get("rh", 18.0))
            pmat = fl["pmat"]
            rmat = fl["rmat"]
            lmat = fl.get("lmat")
            rmat_side = fl.get("rmat_side")
            cmat = fl.get("center_mat")

            next_y = self.bay(
                center_x,
                cur_y,
                span,
                h,
                pw,
                rh,
                pmat,
                rmat,
                left_mat=lmat,
                right_mat=rmat_side,
                center_pillar_mat=cmat,
            )

            inner_w = span - pw * 2.0
            pig1 = fl.get("pig")
            pig2 = fl.get("pig2")
            pig3 = fl.get("pig3")
            has_tnt = bool(fl.get("tnt", False))

            if cmat is not None:
                q_off = inner_w * 0.27
                if pig1:
                    self.pig(center_x - q_off, cur_y, pig1)
                if pig2:
                    self.pig(center_x + q_off, cur_y, pig2)
                elif has_tnt:
                    self.tnt(center_x + q_off, cur_y, size=34.0)
            elif pig1 and pig2 and pig3 and inner_w >= 148.0:
                self.pig(center_x - inner_w * 0.32, cur_y, pig1)
                self.pig(center_x, cur_y, pig2)
                self.pig(center_x + inner_w * 0.32, cur_y, pig3)
            elif pig1 and pig2 and inner_w >= 96.0:
                self.pig(center_x - inner_w * 0.24, cur_y, pig1)
                self.pig(center_x + inner_w * 0.24, cur_y, pig2)
            elif pig1 and has_tnt and inner_w >= 104.0:
                self.pig(center_x - inner_w * 0.23, cur_y, pig1)
                self.tnt(center_x + inner_w * 0.24, cur_y, size=34.0)
            elif pig1:
                self.pig(center_x, cur_y, pig1)
            elif has_tnt:
                self.tnt(center_x, cur_y, size=36.0)

            cur_y = next_y
            last_span = span

        has_batt = roof_battlements is not None and last_span >= 82.0
        if has_batt:
            self.battlements(center_x, cur_y, last_span, roof_battlements, merlon_h=18.0)
        avail_roof_w = last_span - (48.0 if has_batt else 8.0)
        if roof_pig is not None and roof_pig2 is not None:
            r1 = float(PIG_TYPES[roof_pig]["radius"])
            r2 = float(PIG_TYPES[roof_pig2]["radius"])
            if avail_roof_w >= (r1 * 2.0 + r2 * 2.0 + 4.0):
                left_x = center_x - avail_roof_w * 0.5 + r1 + 1.0
                right_x = center_x + avail_roof_w * 0.5 - r2 - 1.0
                self.pig(left_x, cur_y, roof_pig)
                self.pig(right_x, cur_y, roof_pig2)
            elif avail_roof_w >= r1 * 2.0 + 2.0:
                self.pig(center_x, cur_y, roof_pig)
        elif roof_pig is not None:
            r1 = float(PIG_TYPES[roof_pig]["radius"])
            if avail_roof_w >= r1 * 2.0 + 2.0:
                self.pig(center_x, cur_y, roof_pig)
        if banner_color is not None:
            # Mount flag cleanly atop left merlon with tall pole clearing roof pigs, else centered atop roof!
            if roof_pig is not None and roof_battlements is not None and last_span >= 82.0:
                bx = center_x - last_span * 0.5 + 12.0
                by = cur_y - 18.0
                ph = 58.0
            elif roof_pig is not None:
                bx = center_x - last_span * 0.36
                by = cur_y
                ph = 60.0
            else:
                bx = center_x
                by = cur_y
                ph = 46.0
            self.banner(bx, by, color=banner_color, pole_h=ph)
        self.tower_tops.append((center_x, cur_y, last_span))
        return cur_y


# ======================================================================
# 500-LEVEL CAMPAIGN CHAPTERS & HANDCRAFTED INTRO CASTLES (Levels 1–4)
# ======================================================================

CAMPAIGN_CHAPTERS: list[tuple[int, int, str]] = [
    (1,   50,  "Chapter 1: Frontier Keeps"),
    (51,  100, "Chapter 2: Iron & Obsidian Citadels"),
    (101, 150, "Chapter 3: Volcanic Dreadnoughts"),
    (151, 200, "Chapter 4: Glacial Titanium Spires"),
    (201, 250, "Chapter 5: Imperial Mythril Empires"),
    (251, 300, "Chapter 6: Astral War Colosseums"),
    (301, 350, "Chapter 7: Celestial Star Bastions"),
    (351, 400, "Chapter 8: Sovereign Chrono Keeps"),
    (401, 450, "Chapter 9: Abyssal Void Fortresses"),
    (451, 500, "Chapter 10: Cosmic Omega Pantheon"),
]


def get_campaign_chapter_name(level_num: int) -> str:
    lv = max(1, min(CAMPAIGN_LEVEL_COUNT, int(level_num)))
    for lo, hi, title in CAMPAIGN_CHAPTERS:
        if lo <= lv <= hi:
            return title
    return CAMPAIGN_CHAPTERS[-1][2]


_ELITE_SQUAD_POOL: list[str] = [
    "gojo", "sukuna", "yami", "yuno", "asta", "noelle",
    "solaris", "seraph", "zeus", "hades", "athena", "chronos", "aether",
]
_HEAVY_SIEGE_POOL: list[str] = [
    "obsidian", "magma", "silver", "shadow", "sapphire", "ruby", "gold",
    "cobalt", "topaz", "crimson", "steel", "bronze", "maroon", "indigo",
    "violet", "scarlet", "teal", "emerald", "amber", "coral", "brown",
]


def _pick_campaign_squad(level_num: int, is_boss: bool = False, is_miniboss: bool = False) -> list[str]:
    """Curate a balanced, unique bird lineup strictly within the fixed 12-point budget."""
    rng = random.Random(level_num * 9973 + (777 if is_boss else (555 if is_miniboss else 313)))
    std_order = list(BIRD_ORDER)
    # Build a prioritized candidate pool (elites/heavies first on Boss/Mini-Boss), then fill up to 12 pts cleanly
    elites = rng.sample(_ELITE_SQUAD_POOL, k=min(2 if (is_boss or is_miniboss) else 1, len(_ELITE_SQUAD_POOL)))
    rest = [k for k in std_order if k not in elites]
    rng.shuffle(rest)
    ordered = elites + rest
    out: list[str] = []
    pts = 0
    for k in ordered:
        c = get_bird_points(k)
        if pts + c <= SQUAD_MAX_POINTS:
            out.append(k)
            pts += c
        if pts >= SQUAD_MAX_POINTS:
            break
    return out or build_random_squad_for_budget(SQUAD_MAX_POINTS, std_order, rng=rng)


def compute_balanced_star_thresholds(
    pigs: list[PigSpec],
    blocks: list[BlockSpec],
    squad_size: int,
    level_num: int = 1,
) -> tuple[int, int, int]:
    """Compute realistic, mathematically achievable 1/2/3-star thresholds from ACTUAL map pigs, blocks & squad!
    Works identically across Campaign Levels 1–500, Mini-Bosses, Colossal Bosses, and Unlimited Endless Waves!"""
    stage = max(1, int(level_num) // 10)
    pig_pts = 0
    for p in pigs:
        base_sc = int(PIG_TYPES.get(p.tier, PIG_TYPES["minion"])["score"])
        pig_pts += base_sc * stage if p.tier == "boss" else base_sc
    block_pts = sum(int(MATERIALS.get(blk.material, MATERIALS["wood"])["score"]) for blk in blocks)
    unused_potential = min(3, max(1, int(squad_size) - 1)) * UNUSED_BIRD_BONUS

    def _r500(val: float) -> int:
        return max(5000, int(round(val / 500.0)) * 500)

    # 1 Star: Clearing all pigs ALWAYS earns >= 1 Star (never 0 stars on Victory!)
    s1 = _r500(pig_pts * 0.85)
    # 2 Stars: Clearing all pigs + ~30% block destruction + modest bird efficiency
    s2 = max(s1 + 5000, _r500(pig_pts + block_pts * 0.30 + UNUSED_BIRD_BONUS * 0.60))
    # 3 Stars: Strong destruction (~58% blocks) + crisp bird efficiency / combos (100% achievable on every map!)
    s3 = max(s2 + 8000, _r500(pig_pts + block_pts * 0.58 + unused_potential * 0.78))
    return (s1, s2, s3)


def _build_boss_arena_level(
    level_num: int,
    is_endless: bool = False,
    custom_birds: list[str] | None = None,
    bonus_birds: int = 0,
) -> Level:
    """Build a Colossal Boss Battle (EVERY 10th LEVEL: 10, 20, 30, ..., 500, ∞):
    Colossal Boss + Escort Enemy Army (Helmet, Knight, King & Emperor guards — NOT boss only!) + Royal Boss Vault Chest!"""
    w = max(10, int(level_num))
    stage = max(1, w // 10)
    # Coprime stride 11 visits all 100 unique bosses while guaranteeing every consecutive Colossal Boss is radically different!
    boss_did = (((stage - 1) * 2) * 11) % len(BOSS_DESIGNS)
    bcfg = get_boss_design(boss_did)
    boss_hp = get_boss_hp(w, is_endless=is_endless)
    dur_ref = get_wall_durability_scale(w, is_endless=is_endless)
    bird_pwr = get_bird_damage_scale_for_level(w, dur_ref, is_endless=is_endless)
    boss_dmg_scale = get_boss_damage_scale(w, bird_pwr)
    pig_hp_scale = get_pig_hp_scale(w)
    wd_id = get_wall_design_id_for_level(w)
    rng = random.Random(w * 6151 + (909 if is_endless else 404))

    b = _CastleBuilder()
    # 1. Colossal Boss commands the center of the open Boss Arena (r=68 -> x=1592..1728 strictly clear!)
    b.boss(1660.0, float(GROUND_Y), hp_override=boss_hp, boss_design_id=boss_did)

    # 2. Royal Boss Vault Chest (Gold + Emerald loot) placed visibly inside the Boss Arena right behind the Boss!
    g_rew, e_rew = compute_boss_chest_rewards(w, is_colossal_boss=True, is_endless=is_endless)
    b.chests.append(ChestSpec(1865.0, float(GROUND_Y), is_colossal=True, gold_reward=g_rew, emerald_reward=e_rew))

    # 3. Colossal Boss Escort Army (Other Enemies!) — flank watch-pedestals + vanguard & rear royal guards!
    escort_target = min(14, 5 + (stage - 1) * 2)
    ped_mat = "iron" if stage >= 3 else ("reinforced" if stage >= 2 else "stone")
    # Two rock-solid wide-clear Flank Watch Pedestals (x=1140 & x=2080 — >340px away from the Colossal Boss!)
    for px_ped, guard_tier in ((1140.0, "knight" if stage >= 2 else "helmet"), (2080.0, "king" if stage >= 2 else "knight")):
        top_y = b.bay(px_ped, float(GROUND_Y), 136.0, 68.0, 20.0, 16.0, ped_mat, ped_mat)
        b.pig(px_ped, float(GROUND_Y), "helmet" if stage < 3 else "knight")
        b.pig(px_ped, top_y, guard_tier)
        b.banner(px_ped - 54.0, top_y, color=bcfg["aura_color"], pole_h=48.0)

    def _pick_escort_tier(idx: int) -> str:
        if stage >= 5 and idx % 4 == 0:
            return "emperor"
        if stage >= 3 and idx % 3 == 0:
            return "king"
        if stage >= 2 and idx % 2 == 0:
            return "knight"
        return "helmet" if idx % 2 == 0 else "minion"

    # Front vanguard & rear escort squad flanking the Colossal Boss cleanly on solid ground!
    escort_xs = [
        1495.0, 1825.0, 1410.0, 1910.0, 1325.0, 1995.0,
        1252.0, 1020.0, 955.0, 895.0, 1452.0, 1868.0, 1368.0, 1952.0,
    ]
    e_idx = 0
    for gx in escort_xs:
        if len(b.pigs) - 1 >= escort_target:
            break
        tier = _pick_escort_tier(e_idx)
        r = float(PIG_TYPES[tier]["radius"])
        if b.can_place_pig(gx, float(GROUND_Y) - r, r, margin=8.0):
            b.pigs.append(PigSpec(gx, float(GROUND_Y) - r, tier))
            e_idx += 1

    escort_n = max(0, len(b.pigs) - 1)

    if is_endless:
        squad_size = get_endless_squad_size(w, bonus_birds)
        if custom_birds:
            squad = [k for k in custom_birds if k in BIRD_ORDER][:14]
            if not squad:
                squad = _pick_campaign_squad(w, is_boss=True)[:squad_size]
        else:
            squad = _pick_campaign_squad(w, is_boss=True)[:squad_size]
        chapter_lbl = "Unlimited Endless Boss Raid"
        name_lbl = f"Wave {w} BOSS: {bcfg['name']}"
    else:
        squad = _pick_campaign_squad(w, is_boss=True)
        chapter_lbl = get_campaign_chapter_name(w)
        name_lbl = f"BOSS: {bcfg['name']}"

    boss_score_base = int(PIG_TYPES["boss"]["score"]) * stage
    return Level(
        number=w,
        name=name_lbl,
        subtitle=f"BOSS RAID • {bcfg['title']} ({int(boss_hp):,} HP) + {escort_n} Escorts • Royal Chest!",
        theme=str(bcfg["theme"]),
        chapter=chapter_lbl,
        castle_era=f"Boss #{boss_did + 1}: {bcfg['name']}",
        is_endless=is_endless,
        stories=1,
        durability_scale=dur_ref,
        wall_design_id=wd_id,
        wall_design_name="Boss Raid Arena",
        is_boss_level=True,
        is_miniboss_level=False,
        boss_design_id=boss_did,
        boss_name=str(bcfg["name"]),
        boss_hp=boss_hp,
        pig_hp_scale=pig_hp_scale,
        boss_damage_scale=boss_dmg_scale,
        birds=squad,
        blocks=b.blocks,
        pigs=b.pigs,
        banners=b.banners,
        chests=b.chests,
        star_thresholds=compute_balanced_star_thresholds(b.pigs, b.blocks, len(squad), level_num=w),
    )


def _build_level_1() -> Level:
    b = _CastleBuilder()
    b.tower(
        1390,
        [
            {"span": 156, "h": 88, "pw": 20, "rh": 18, "pmat": "wood", "rmat": "wood", "lmat": "glass", "pig": "minion", "tnt": True},
            {"span": 116, "h": 74, "pw": 18, "rh": 16, "pmat": "wood", "rmat": "wood", "pig": "minion"},
        ],
        roof_battlements="wood",
        banner_color=(214, 52, 46),
    )
    b.tower(
        1660,
        [
            {"span": 176, "h": 92, "pw": 22, "rh": 20, "pmat": "wood", "rmat": "wood", "pig": "helmet", "pig2": "minion"},
            {"span": 130, "h": 76, "pw": 18, "rh": 16, "pmat": "glass", "rmat": "wood", "pig": "minion"},
        ],
        roof_battlements="wood",
        banner_color=(214, 52, 46),
    )
    wd_id = get_wall_design_id_for_level(1)
    wd = get_wall_design(wd_id)
    dur = get_wall_durability_scale(1, is_endless=False)
    return Level(
        number=1, name="Timber Outpost", subtitle=f"2-Story {wd['name']} • {len(b.pigs)} Pigs",
        theme="meadow", chapter=get_campaign_chapter_name(1), castle_era="Wooden Outpost", stories=2,
        durability_scale=dur, wall_design_id=wd_id, wall_design_name=str(wd["name"]),
        pig_hp_scale=get_pig_hp_scale(1), boss_damage_scale=1.0,
        birds=["gojo", "aether", "silver"],
        blocks=b.blocks, pigs=b.pigs, banners=b.banners,
        star_thresholds=compute_balanced_star_thresholds(b.pigs, b.blocks, 3, level_num=1),
    )


def _build_level_2() -> Level:
    b = _CastleBuilder()
    b.tower(
        1340,
        [
            {"span": 154, "h": 84, "pw": 18, "rh": 18, "pmat": "glass", "rmat": "wood", "pig": "minion"},
            {"span": 118, "h": 74, "pw": 16, "rh": 16, "pmat": "glass", "rmat": "glass", "pig": "minion"},
        ],
        roof_battlements="glass",
    )
    b.tower(
        1585,
        [
            {"span": 188, "h": 88, "pw": 20, "rh": 18, "pmat": "wood", "rmat": "wood", "pig": "helmet", "tnt": True},
            {"span": 150, "h": 78, "pw": 18, "rh": 18, "pmat": "glass", "rmat": "wood", "pig": "minion"},
            {"span": 112, "h": 68, "pw": 16, "rh": 16, "pmat": "glass", "rmat": "glass", "pig": "minion"},
        ],
        roof_battlements="wood", banner_color=(62, 166, 238),
    )
    b.tower(
        1825,
        [
            {"span": 158, "h": 84, "pw": 20, "rh": 18, "pmat": "wood", "rmat": "glass", "pig": "helmet"},
            {"span": 116, "h": 72, "pw": 16, "rh": 16, "pmat": "glass", "rmat": "wood", "tnt": True},
        ],
        roof_pig="minion",
    )
    wd_id = get_wall_design_id_for_level(2)
    wd = get_wall_design(wd_id)
    dur = get_wall_durability_scale(2, is_endless=False)
    return Level(
        number=2, name="Crystal Spire", subtitle=f"3-Story {wd['name']} • {len(b.pigs)} Pigs",
        theme="frost", chapter=get_campaign_chapter_name(2), castle_era="Crystal Spire", stories=3,
        durability_scale=dur, wall_design_id=wd_id, wall_design_name=str(wd["name"]),
        pig_hp_scale=get_pig_hp_scale(2), boss_damage_scale=1.0,
        birds=["seraph", "frost", "pink", "saffron"],
        blocks=b.blocks, pigs=b.pigs, banners=b.banners,
        star_thresholds=compute_balanced_star_thresholds(b.pigs, b.blocks, 4, level_num=2),
    )


def _build_level_3() -> Level:
    b = _CastleBuilder()
    b.tower(
        1350,
        [
            {"span": 176, "h": 88, "pw": 24, "rh": 20, "pmat": "stone", "rmat": "stone", "pig": "helmet", "tnt": True},
            {"span": 138, "h": 76, "pw": 20, "rh": 18, "pmat": "stone", "rmat": "wood", "pig": "minion"},
            {"span": 102, "h": 66, "pw": 18, "rh": 16, "pmat": "wood", "rmat": "wood", "pig": "minion"},
        ],
        roof_battlements="stone", banner_color=(218, 92, 34),
    )
    b.tower(
        1615,
        [
            {"span": 196, "h": 90, "pw": 24, "rh": 20, "pmat": "stone", "rmat": "stone", "pig": "knight", "pig2": "minion"},
            {"span": 152, "h": 78, "pw": 20, "rh": 18, "pmat": "wood", "rmat": "stone", "pig": "helmet"},
            {"span": 110, "h": 68, "pw": 18, "rh": 16, "pmat": "glass", "rmat": "wood", "tnt": True},
        ],
        roof_battlements="stone", banner_color=(218, 92, 34),
    )
    b.tower(
        1875,
        [
            {"span": 176, "h": 88, "pw": 24, "rh": 20, "pmat": "stone", "rmat": "stone", "rmat_side": "wood", "pig": "helmet", "tnt": True},
            {"span": 132, "h": 74, "pw": 20, "rh": 18, "pmat": "wood", "rmat": "stone", "pig": "minion"},
        ],
        roof_battlements="stone",
    )
    wd_id = get_wall_design_id_for_level(3)
    wd = get_wall_design(wd_id)
    dur = get_wall_durability_scale(3, is_endless=False)
    return Level(
        number=3, name="Stone Watchkeep", subtitle=f"3-Story {wd['name']} • {len(b.pigs)} Pigs",
        theme="sunset", chapter=get_campaign_chapter_name(3), castle_era="Stone Gatehouse", stories=3,
        durability_scale=dur, wall_design_id=wd_id, wall_design_name=str(wd["name"]),
        pig_hp_scale=get_pig_hp_scale(3), boss_damage_scale=1.0,
        birds=["hades", "silver", "amber", "coral"],
        blocks=b.blocks, pigs=b.pigs, banners=b.banners,
        star_thresholds=compute_balanced_star_thresholds(b.pigs, b.blocks, 4, level_num=3),
    )


def _build_level_4() -> Level:
    b = _CastleBuilder()
    b.tower(
        1345,
        [
            {"span": 184, "h": 84, "pw": 24, "rh": 20, "pmat": "reinforced", "rmat": "stone", "pig": "helmet", "tnt": True},
            {"span": 150, "h": 74, "pw": 20, "rh": 18, "pmat": "stone", "rmat": "stone", "pig": "minion"},
            {"span": 116, "h": 66, "pw": 18, "rh": 16, "pmat": "glass", "rmat": "wood", "pig": "minion"},
        ],
        roof_battlements="stone",
    )
    b.tower(
        1615,
        [
            {"span": 210, "h": 88, "pw": 26, "rh": 20, "pmat": "reinforced", "rmat": "reinforced", "center_mat": "stone", "pig": "knight", "tnt": True},
            {"span": 176, "h": 76, "pw": 22, "rh": 18, "pmat": "stone", "rmat": "stone", "pig": "king"},
            {"span": 140, "h": 68, "pw": 18, "rh": 16, "pmat": "wood", "rmat": "stone", "pig": "helmet"},
            {"span": 104, "h": 60, "pw": 16, "rh": 15, "pmat": "glass", "rmat": "wood", "pig": "minion"},
        ],
        roof_battlements="reinforced", banner_color=(52, 168, 242),
    )
    b.tower(
        1890,
        [
            {"span": 182, "h": 86, "pw": 24, "rh": 20, "pmat": "stone", "rmat": "reinforced", "pig": "helmet", "pig2": "minion"},
            {"span": 140, "h": 74, "pw": 20, "rh": 18, "pmat": "stone", "rmat": "wood", "tnt": True},
            {"span": 102, "h": 64, "pw": 18, "rh": 16, "pmat": "glass", "rmat": "glass", "pig": "minion"},
        ],
        roof_battlements="stone",
    )
    wd_id = get_wall_design_id_for_level(4)
    wd = get_wall_design(wd_id)
    dur = get_wall_durability_scale(4, is_endless=False)
    return Level(
        number=4, name="Frostbite Bastion", subtitle=f"4-Story {wd['name']} • {len(b.pigs)} Pigs",
        theme="frost", chapter=get_campaign_chapter_name(4), castle_era="Fortified Keep", stories=4,
        durability_scale=dur, wall_design_id=wd_id, wall_design_name=str(wd["name"]),
        pig_hp_scale=get_pig_hp_scale(4), boss_damage_scale=1.0,
        birds=["solaris", "sapphire", "cyan"],
        blocks=b.blocks, pigs=b.pigs, banners=b.banners,
        star_thresholds=compute_balanced_star_thresholds(b.pigs, b.blocks, 3, level_num=4),
    )


def generate_campaign_level(level_num: int) -> Level:
    """Generate any of the 500 Campaign Levels:
    - Levels 1–4: Handcrafted starter forts with Wall Designs #1–#4
    - Every 10th level (10, 20, ..., 500): Pure Colossal Boss Battle (NO walls, 10 cycling Boss Designs, massive HP!)
    - Every 5th non-boss level (5, 15, ..., 495): Fortified Castle + Mini-Boss + Companion Pigs!
    - All other levels: Evolving Castles cycling all 80 Wall Designs with +5 enemy scaling!"""
    lv = max(1, min(CAMPAIGN_LEVEL_COUNT, int(level_num)))
    if lv == 1:
        return _build_level_1()
    if lv == 2:
        return _build_level_2()
    if lv == 3:
        return _build_level_3()
    if lv == 4:
        return _build_level_4()
    if lv % 10 == 0:
        return _build_boss_arena_level(lv, is_endless=False)
    return _build_fortress_level(lv, is_endless=False)


class CampaignLevelList:
    """Lazy-cached 500-level Campaign container with instant startup and full list-like indexing."""

    def __init__(self, count: int = CAMPAIGN_LEVEL_COUNT) -> None:
        self._count = int(count)
        self._cache: dict[int, Level] = {}

    def __len__(self) -> int:
        return self._count

    def __getitem__(self, index: int | slice) -> Level | list[Level]:
        if isinstance(index, slice):
            return [self[i] for i in range(*index.indices(self._count))]
        idx = int(index)
        if idx < 0:
            idx += self._count
        if idx < 0 or idx >= self._count:
            raise IndexError(f"Campaign level index out of range: {index}")
        lvl = self._cache.get(idx)
        if lvl is None:
            lvl = generate_campaign_level(idx + 1)
            self._cache[idx] = lvl
        return lvl

    def __iter__(self):
        for i in range(self._count):
            yield self[i]


def get_campaign_levels() -> CampaignLevelList:
    return CampaignLevelList(CAMPAIGN_LEVEL_COUNT)


get_all_levels = get_campaign_levels


# ======================================================================
# EVOLVING CASTLE ENGINE FOR ENDLESS MODE (WAVES 1–300!)
# Milestones: 5, 10, 15, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100 – 300
# ======================================================================

_ERA_SCHEDULE: list[tuple[int, str, str, str, tuple[int, int, int]]] = [
    # (min_wave, era_name, architecture_kind, theme, banner_color)
    (1,   "Timber Outpost",           "outpost",              "meadow",   (214, 52, 46)),
    (5,   "Stone Gatehouse",          "gatehouse",            "sunset",   (218, 98, 34)),
    (10,  "Fortified Brick Keep",     "fortified_keep",       "frost",    (56, 168, 242)),
    (15,  "Iron Shield Bastion",      "iron_bastion",         "fortress", (142, 72, 208)),
    (25,  "Twin Vaulted Cathedrals",  "twin_cathedrals",      "royal",    (232, 178, 42)),
    (30,  "Grand Stepped Ziggurat",   "ziggurat",             "meadow",   (46, 186, 98)),
    (35,  "Obsidian Volcanic Keep",   "obsidian_sanctum",     "volcano",  (255, 92, 32)),
    (40,  "Obsidian Twin Monoliths",  "twin_monoliths",       "sunset",   (238, 64, 48)),
    (45,  "Armored Siege Colosseum",  "colosseum",            "fortress", (186, 52, 138)),
    (50,  "Golden Half-Century Keep", "boss_50",              "royal",    (255, 212, 54)),
    (55,  "Sky-Arch Ramparts",        "sky_arch",             "frost",    (76, 214, 248)),
    (60,  "Iron-Obsidian Fortress",   "great_wall_palace",    "volcano",  (255, 118, 36)),
    (65,  "Titanium Alloy Bastion",   "titanium_dreadnought", "fortress", (56, 224, 248)),
    (70,  "Titanium Twin Spires",     "twin_monoliths",       "frost",    (84, 236, 255)),
    (75,  "Diamond Quad Citadel",     "boss_75",              "royal",    (96, 238, 255)),
    (80,  "Titanium-Obsidian Keep",   "ziggurat",             "volcano",  (255, 138, 48)),
    (85,  "Great Wall Acropolis",     "great_wall_palace",    "sunset",   (232, 86, 152)),
    (90,  "Imperial War Colosseum",   "colosseum",            "fortress", (196, 62, 224)),
    (95,  "Obsidian-Titanium Empire", "titanium_dreadnought", "volcano",  (255, 198, 54)),
    (100, "Centurion Mythril Empire", "boss_100",             "royal",    (176, 84, 255)),
    (125, "Mythril Sky Ziggurat",     "ziggurat",             "frost",    (196, 112, 255)),
    (150, "Astral Quad Acropolis",    "boss_75",              "fortress", (255, 212, 72)),
    (175, "Volcanic Mythril Keep",    "great_wall_palace",    "volcano",  (255, 96, 48)),
    (200, "Bicentennial Titan Crown", "boss_100",             "royal",    (255, 218, 86)),
    (225, "Celestial Twin Monoliths", "twin_monoliths",       "frost",    (128, 242, 255)),
    (250, "Mythril War Colosseum",    "colosseum",            "volcano",  (255, 128, 48)),
    (275, "Eternal Fortress Wall",    "great_wall_palace",    "fortress", (212, 128, 255)),
    (300, "Supreme Omega Empire",     "boss_300",             "royal",    (255, 234, 108)),
]


def get_wave_era(wave: int) -> tuple[str, str, str, tuple[int, int, int]]:
    """Return (era_name, architecture_kind, theme, banner_color) for ANY wave 1..∞."""
    wave = max(1, int(wave))
    if wave > 300:
        step5 = (wave // 5)
        inf_names = [
            "Astral Mythril Citadel",
            "Galactic Titan Stronghold",
            "Eternal Obsidian Bastion",
            "Celestial Star Colosseum",
            "Infinite Omega Acropolis",
            "Cosmic Sovereign Fortress",
        ]
        rot_archs = ["boss_300", "great_wall_palace", "boss_100", "colosseum", "ziggurat", "twin_monoliths"]
        rot_themes = ["royal", "volcano", "fortress", "frost", "sunset"]
        rot_cols = [(255, 224, 96), (186, 102, 255), (92, 236, 255), (255, 112, 54), (242, 74, 152)]
        era_name = inf_names[step5 % len(inf_names)]
        return (
            era_name,
            rot_archs[step5 % len(rot_archs)],
            rot_themes[step5 % len(rot_themes)],
            rot_cols[step5 % len(rot_cols)],
        )

    chosen = _ERA_SCHEDULE[0]
    for entry in _ERA_SCHEDULE:
        if wave >= entry[0]:
            chosen = entry
        else:
            break
    era_name, arch, theme, bcol = chosen[1], chosen[2], chosen[3], chosen[4]
    if wave > 100 and wave not in (125, 150, 175, 200, 225, 250, 275, 300):
        rot_archs = ["boss_100", "ziggurat", "great_wall_palace", "colosseum", "twin_monoliths", "titanium_dreadnought"]
        rot_themes = ["royal", "volcano", "fortress", "frost", "sunset"]
        step5 = (wave // 5)
        arch = rot_archs[step5 % len(rot_archs)]
        theme = rot_themes[step5 % len(rot_themes)]
    return era_name, arch, theme, bcol


def get_endless_squad_size(wave: int, bonus_birds: int = 0) -> int:
    """Return squad slots available for an unlimited Endless wave (scales up to 14 on ultra-high waves)."""
    if wave >= 250:
        base = 13
    elif wave >= 100:
        base = 12
    elif wave >= 50:
        base = 11
    elif wave >= 25:
        base = 10
    elif wave >= 15:
        base = 9
    elif wave >= 10:
        base = 8
    elif wave >= 5:
        base = 7
    else:
        base = 6
    return min(14, base + min(2, bonus_birds))


def _build_fortress_level(
    wave: int,
    is_endless: bool = True,
    custom_birds: list[str] | None = None,
    bonus_birds: int = 0,
    seed: int | None = None,
) -> Level:
    """Build an evolving fortified castle (shared by Campaign 5..500 & Unlimited Endless):
    - Cycles all 80 unique Wall Designs with progressive great durability!
    - Upgrades outer armor & material tiers every 5 levels!
    - Spawns a Mini-Boss + Companion Pigs every 5th non-boss round (5, 15, 25, 35, ...)!
    - Scales enemy pig count by +5 across higher levels cleanly with zero overlap!"""
    wave = max(1, int(wave))
    wall_tier = wave // 5  # Upgrades EVERY 5 levels (5, 10, 15, 20, 25, ... ∞!)
    rng = random.Random(seed if seed is not None else (wave * 7919 + (1337 if is_endless else 4219)))
    b = _CastleBuilder()

    era_name, arch, theme, banner_col = get_wave_era(wave)
    wd_id = get_wall_design_id_for_level(wave)
    wd = get_wall_design(wd_id)
    durability_scale = get_wall_durability_scale(wave, is_endless=is_endless)
    bird_pwr = get_bird_damage_scale_for_level(wave, durability_scale, is_endless=is_endless)
    pig_hp_scale = get_pig_hp_scale(wave)
    boss_dmg_scale = get_boss_damage_scale(wave, bird_pwr)
    is_miniboss_round = (wave % 5 == 0) and (wave % 10 != 0)

    wall_ladder = ["wood", "stone", "reinforced", "iron", "obsidian_block", "titanium", "mythril"]

    def armor_tier(floor_idx: int) -> str:
        """Every 5 waves upgrades wall material tier across floors (wood -> stone -> reinforced -> iron -> obsidian -> titanium -> mythril)."""
        if wall_tier == 0:
            return "wood" if floor_idx == 0 else rng.choice(["wood", "glass"])
        idx = min(len(wall_ladder) - 1, max(0, wall_tier - (floor_idx // 2)))
        if wall_tier >= 10 and floor_idx <= 1:
            return "mythril"
        if wall_tier >= 14:
            return "mythril" if (floor_idx + wall_tier) % 2 == 0 else "titanium"
        return wall_ladder[idx]

    def roof_tier(floor_idx: int) -> str:
        if wall_tier == 0:
            return "wood"
        idx = min(len(wall_ladder) - 1, max(0, wall_tier - ((floor_idx + 1) // 2)))
        return wall_ladder[idx]

    def elite_pig(floor_idx: int, is_boss_spot: bool = False) -> str:
        if wave >= 20 and (is_boss_spot or (wave >= 80 and floor_idx == 0 and rng.random() < 0.45)):
            return "emperor"
        if wave >= 10 and (is_boss_spot or (floor_idx <= 1 and wave >= 15 and rng.random() < 0.55)):
            return "king"
        if wave >= 10 and rng.random() < min(0.82, 0.30 + wave * 0.008):
            return "knight"
        if wave >= 5 and rng.random() < 0.78:
            return "helmet"
        return "minion"

    # Extra wall thickness upgrade every 10 waves (clamped cleanly so chambers always fit pigs)
    pw_upgrade = min(6.0, (wall_tier // 2) * 1.5)

    def make_floors(stories: int, base_span: float, is_center: bool = False, double_base: bool = False) -> list[dict]:
        fls: list[dict] = []
        min_top_span = 112.0 if wave >= 45 else (102.0 if wave >= 20 else 90.0)
        step = (base_span - min_top_span) / max(1, stories - 1) if stories > 1 else 0.0
        for f in range(stories):
            span = max(min_top_span, base_span - f * step)
            pmat = armor_tier(f)
            rmat = roof_tier(f)
            base_pw = 24.0 if (f == 0 and span >= 195) else (20.0 if f <= 1 else (18.0 if f <= 3 else 16.0))
            pw = min(28.0, base_pw + (pw_upgrade if f <= 2 else pw_upgrade * 0.5))
            # Slightly compact vertical height for 6–7 story mega-towers so top roof pigs & flags stay below the HUD!
            base_h = 66.0 if stories >= 7 else (74.0 if stories == 6 else 82.0)
            h = max(44.0, base_h - f * (4.2 if stories >= 7 else (5.5 if stories == 6 else 6.8)))
            rh = 16.0 if stories >= 7 else (18.0 if f <= 1 else (16.0 if f <= 3 else 14.0))

            inner_w = span - pw * 2.0
            cmat = armor_tier(f) if (double_base and f == 0 and span >= 216.0 and wave < 60) else None
            pig1 = elite_pig(f, is_boss_spot=(is_center and f == 1) or (not double_base and is_center and f == 0))
            pig2 = None
            pig3 = None
            tnt = False

            # Higher waves pack MORE pigs cleanly inside wide chambers & upper floors!
            if cmat is not None:
                pig1 = elite_pig(f, is_boss_spot=(wave >= 35 and is_center))
                pig2 = elite_pig(f)
            elif wave >= 45 and inner_w >= 156.0 and (f == 0 or (wave >= 75 and f == 1) or (wave >= 120 and f == 2)):
                pig1 = elite_pig(f)
                pig2 = elite_pig(f, is_boss_spot=(is_center and f == 0))
                pig3 = elite_pig(f)
            elif inner_w >= 100.0 and (
                (wave >= 10 and f == 0 and not (is_center and wave < 25))
                or (wave >= 20 and f == 1)
                or (wave >= 30 and f == 2)
                or (wave >= 50 and f == 3)
                or (wave >= 85 and f == 4)
                or (wave >= 130 and f >= 5)
            ):
                pig1 = elite_pig(f, is_boss_spot=(is_center and f == 0))
                pig2 = elite_pig(f)
            elif f == 0 and span >= 170.0 and wave < 25:
                tnt = True
            elif f == 1 and is_center and span >= 180.0 and wave < 45:
                tnt = True

            fls.append(
                {
                    "span": span, "h": h, "pw": pw, "rh": rh,
                    "pmat": pmat, "rmat": rmat, "center_mat": cmat,
                    "pig": pig1, "pig2": pig2, "pig3": pig3, "tnt": tnt,
                }
            )
        return fls

    # --- EVERY 5 LEVELS: Add & Upgrade Armored Outer Shield Walls! ---
    # Positioned strictly outside tower footprints (leftmost tower starts >= x=1195)
    if wall_tier >= 1:
        w_m0 = armor_tier(0)
        w_m1 = armor_tier(1)
        w_m2 = armor_tier(2)
        if wall_tier == 1:
            b.shield_wall(1144, [(26, 86, w_m0)])
        elif wall_tier == 2:
            b.shield_wall(1144, [(28, 94, w_m0), (24, 68, w_m1)])
        elif wall_tier == 3:
            b.shield_wall(1144, [(28, 102, w_m0), (26, 82, w_m1), (22, 62, w_m2)])
        elif wall_tier == 4:
            b.shield_wall(1144, [(30, 108, w_m0), (28, 88, w_m0), (24, 70, w_m1)])
        else:
            # Wave 25+ (Wall Tier 5+): Double-layered Outer Shield Curtain scaling taller every 5 levels!
            front_segs = min(4, 2 + (wall_tier - 5) // 3)
            inner_segs = min(4, 3 + (wall_tier - 5) // 4)
            b.shield_wall(1082, [(28 - i * 2, 92 - i * 10, w_m0 if i < 2 else w_m1) for i in range(front_segs)])
            b.shield_wall(1144, [(30 - i * 2, 104 - i * 10, w_m0 if i < 2 else w_m1) for i in range(inner_segs)])

    max_stories = 2
    top_batt = armor_tier(0)

    # Extra roof guards scale with higher wave levels!
    def roof_guards(is_center: bool = False) -> tuple[str | None, str | None]:
        if wave >= 60:
            return (elite_pig(4, is_boss_spot=is_center), elite_pig(4))
        if wave >= 25 or (wave >= 10 and is_center):
            return (elite_pig(3, is_boss_spot=is_center), None)
        if wave >= 5 and is_center:
            return ("helmet", None)
        return (None, None)

    # --- Dispatch Evolving Castle Architectural Blueprints (All safely inside x=[1195..2255]!) ---
    if arch == "outpost":
        max_stories = 2 if wave <= 2 else 3
        b.tower(1430, make_floors(max_stories, 184, False, False), roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1775, make_floors(max_stories, 196, True, False), roof_pig="minion" if wave <= 2 else "helmet", roof_battlements=top_batt, banner_color=banner_col)

    elif arch == "gatehouse":
        max_stories = 3
        b.tower(1320, make_floors(3, 186, False, False), roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1615, make_floors(3 if wave >= 7 else 2, 206, True, True), roof_pig="helmet", roof_battlements=top_batt)
        b.tower(1910, make_floors(3, 186, False, False), roof_battlements=top_batt, banner_color=banner_col)

    elif arch == "fortified_keep":
        max_stories = 4
        b.tower(1310, make_floors(3, 184, False, False), roof_pig="helmet" if wave >= 12 else None, roof_battlements=top_batt)
        b.tower(1620, make_floors(4, 224, True, True), roof_pig="knight" if wave >= 12 else "helmet", roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1930, make_floors(3, 184, False, False), roof_battlements=top_batt, banner_color=banner_col)

    elif arch == "iron_bastion":
        max_stories = 4 if wave < 20 else 5
        b.tower(1355, make_floors(max_stories, 192, False, False), roof_pig="helmet", roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1660, make_floors(max_stories, 224, True, True), roof_pig="knight", roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1965, make_floors(max_stories - 1, 192, False, False), roof_pig="helmet" if wave >= 18 else None, roof_battlements=top_batt)

    elif arch == "twin_cathedrals":
        max_stories = 5
        rp1, rp2 = roof_guards(True)
        b.tower(1290, make_floors(5, 204, True, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1560, make_floors(4, 214, False, True), roof_pig="knight", roof_battlements=top_batt)
        b.tower(1850, make_floors(4, 214, False, True), roof_pig="knight", roof_battlements=top_batt)
        b.tower(2125, make_floors(5, 204, True, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)

    elif arch == "ziggurat":
        max_stories = 7 if wave >= 160 else (6 if wave >= 65 else 5)
        rp1, rp2 = roof_guards(True)
        b.tower(1285, make_floors(max_stories - 1, 194, False, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1560, make_floors(max_stories, 240, True, True), roof_pig=rp1, roof_pig2=rp2, roof_battlements=top_batt, banner_color=GOLD)
        b.tower(1855, make_floors(max_stories, 240, True, True), roof_pig=rp1, roof_pig2=rp2, roof_battlements=top_batt, banner_color=GOLD)
        b.tower(2130, make_floors(max_stories - 1, 194, False, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)

    elif arch == "obsidian_sanctum":
        max_stories = 5
        rp1, rp2 = roof_guards(True)
        b.tower(1345, make_floors(5, 206, False, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1660, make_floors(5, 228, True, True), roof_pig=rp1, roof_pig2=rp2, roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1975, make_floors(5, 206, True, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)

    elif arch == "twin_monoliths":
        max_stories = 7 if wave >= 180 else (6 if wave >= 65 else 5)
        rp1, rp2 = roof_guards(True)
        b.tower(1290, make_floors(max_stories, 202, True, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1560, make_floors(max_stories - 1, 232, False, True), roof_pig=rp1, roof_pig2=rp2, roof_battlements=top_batt)
        b.tower(1850, make_floors(max_stories - 1, 232, False, True), roof_pig=rp1, roof_pig2=rp2, roof_battlements=top_batt)
        b.tower(2125, make_floors(max_stories, 202, True, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)

    elif arch == "sky_arch":
        max_stories = 6
        rp1, rp2 = roof_guards(True)
        b.tower(1290, make_floors(6, 204, False, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1560, make_floors(5, 232, True, True), roof_pig=rp1, roof_pig2=rp2, roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1855, make_floors(5, 232, True, True), roof_pig=rp1, roof_pig2=rp2, roof_battlements=top_batt, banner_color=banner_col)
        b.tower(2130, make_floors(6, 204, True, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)

    elif arch == "great_wall_palace":
        max_stories = 7 if wave >= 150 else 6
        rp1, rp2 = roof_guards(True)
        b.tower(1290, make_floors(max_stories - 1, 200, False, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1560, make_floors(max_stories, 238, True, True), roof_pig=rp1, roof_pig2=rp2, roof_battlements=top_batt, banner_color=GOLD)
        b.tower(1855, make_floors(max_stories, 238, True, True), roof_pig=rp1, roof_pig2=rp2, roof_battlements=top_batt, banner_color=GOLD)
        b.tower(2130, make_floors(max_stories - 1, 200, True, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)

    else:
        # colosseum, titanium_dreadnought, boss_50, boss_75, boss_100, boss_300 & ALL infinite high tiers!
        max_stories = 7 if wave >= 140 else (5 if arch == "colosseum" and wave < 60 else 6)
        outer_stories = max(4, max_stories - 1)
        rp1, rp2 = roof_guards(True)
        b.tower(1290, make_floors(outer_stories, 202, False, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)
        b.tower(1560, make_floors(max_stories, 240, True, True), roof_pig=rp1, roof_pig2=rp2, roof_battlements=top_batt, banner_color=GOLD)
        b.tower(1855, make_floors(max_stories, 240, True, True), roof_pig=rp1, roof_pig2=rp2, roof_battlements=top_batt, banner_color=GOLD)
        b.tower(2130, make_floors(outer_stories, 202, False, False), roof_pig=rp1, roof_battlements=top_batt, banner_color=banner_col)

    # High-wave bonus rear armored garrison bunker (x=2295, clear of tower 4 right edge at 2231!)
    if wave >= 35:
        bunker_floors = 2 if wave < 90 else (3 if wave < 200 else 4)
        b.tower(
            2298,
            [
                {
                    "span": 106, "h": 68 - f * 6, "pw": 18, "rh": 15,
                    "pmat": armor_tier(f), "rmat": roof_tier(f),
                    "pig": elite_pig(f), "pig2": None, "tnt": False,
                }
                for f in range(bunker_floors)
            ],
            roof_pig=elite_pig(3) if wave >= 110 else None,
            roof_battlements=top_batt,
        )

    # Every 5th non-boss round (5, 15, 25, 35, ...): Place Mini-Boss + Guarded Chest FIRST on solid open ground
    # so companion packing & garrison towers NEVER encroach on the Mini-Boss arena or shield walls!
    target_pigs = get_target_pig_count(wave)
    mb_did = 0
    mb_name = ""
    mb_hp = 0.0
    if is_miniboss_round:
        mb_did = b.place_miniboss_safely(wave, is_endless=is_endless)
        mb_cfg = get_boss_design(mb_did)
        mb_name = str(mb_cfg["miniboss_name"])
        mb_hp = get_miniboss_hp(wave, is_endless=is_endless)

    # Pack additional companion pigs (+5 per 5-level step) cleanly with zero physics overlaps!
    b.pack_companion_pigs(target_pigs, elite_pig, rng)

    # Squad: player-picked squad for Endless, or curated strategic squad for Campaign 500!
    if is_endless:
        squad_size = get_endless_squad_size(wave, bonus_birds)
        if custom_birds:
            squad = [k for k in custom_birds if k in BIRD_ORDER][:14]
            if not squad:
                squad = rng.choices(BIRD_ORDER, k=squad_size)
        else:
            squad = rng.choices(BIRD_ORDER, k=squad_size)
        chapter_lbl = "Unlimited Endless Siege"
        if is_miniboss_round:
            lvl_name = f"Wave {wave} MINI-BOSS: {mb_name}"
            sub_lbl = f"MINI-BOSS ({int(mb_hp):,} HP) + {max(0, len(b.pigs) - 1)} Pigs • W#{wd_id} {wd['name']}"
        else:
            lvl_name = f"Wave {wave}: {era_name}"
            sub_lbl = f"{max_stories}F • W#{wd_id} {wd['name']} ({durability_scale:.2f}x Armor) • {len(b.pigs)} Pigs"
    else:
        squad = _pick_campaign_squad(wave, is_boss=False, is_miniboss=is_miniboss_round)
        chapter_lbl = get_campaign_chapter_name(wave)
        if is_miniboss_round:
            lvl_name = f"MINI-BOSS: {mb_name}"
            sub_lbl = f"MINI-BOSS + {max(0, len(b.pigs) - 1)} Companions • W#{wd_id} {wd['name']}"
        else:
            lvl_name = str(wd["name"]) if (wave % 2 == 1) else f"{era_name}"
            sub_lbl = f"{max_stories}F • W#{wd_id} {wd['name']} ({durability_scale:.2f}x Armor) • {len(b.pigs)} Pigs"

    return Level(
        number=wave,
        name=lvl_name,
        subtitle=sub_lbl,
        theme=theme,
        chapter=chapter_lbl,
        castle_era=era_name,
        is_endless=is_endless,
        stories=max_stories,
        durability_scale=durability_scale,
        wall_design_id=wd_id,
        wall_design_name=str(wd["name"]),
        is_boss_level=False,
        is_miniboss_level=is_miniboss_round,
        boss_design_id=mb_did,
        boss_name=mb_name,
        boss_hp=mb_hp,
        pig_hp_scale=pig_hp_scale,
        boss_damage_scale=boss_dmg_scale,
        birds=squad,
        blocks=b.blocks,
        pigs=b.pigs,
        banners=b.banners,
        chests=b.chests,
        star_thresholds=compute_balanced_star_thresholds(b.pigs, b.blocks, len(squad), level_num=wave),
    )


def generate_endless_level(
    wave: int,
    custom_birds: list[str] | None = None,
    bonus_birds: int = 0,
    seed: int | None = None,
) -> Level:
    """Build an UNLIMITED Endless wave:
    - Every 10th wave (10, 20, 30, ... ∞): Colossal Boss Battle (NO walls, Boss ONLY, massive HP!)
    - Every 5th wave (5, 15, 25, ...): Fortified Castle + Mini-Boss + Companion Pigs!
    - All waves: 80 cycling Wall Designs, Wall Armor > Bird Power, +5 enemies per tier!"""
    w = max(1, int(wave))
    if w % 10 == 0:
        return _build_boss_arena_level(w, is_endless=True, custom_birds=custom_birds, bonus_birds=bonus_birds)
    return _build_fortress_level(w, is_endless=True, custom_birds=custom_birds, bonus_birds=bonus_birds, seed=seed)


def generate_boss_raid_level(
    stage: int,
    custom_birds: list[str] | None = None,
) -> Level:
    """Generate an Endless 100-Boss Raid Arena:
    - BOSS ONLY (ZERO walls, ZERO other enemies — pure 1vSquad Boss Showdown!)
    - Cycles all 100 unique Boss designs in order: Boss #1 -> #100 -> loops back to Boss #1 at Level 101+!
    - Escalating Boss HP, Boss Durability/Armor, AND increasing Bird Squad Point Budget!
    - Rewards 100 Emeralds + 5,000 Gold per Boss defeated!"""
    s = max(1, int(stage))
    boss_did = (s - 1) % len(BOSS_DESIGNS)
    asc = (s - 1) // len(BOSS_DESIGNS)
    bcfg = get_boss_design(boss_did)
    boss_hp = get_boss_raid_hp(s)
    raid_armor = get_boss_raid_armor_mult(s)
    dur_display = round(1.0 / max(0.25, raid_armor), 2)
    bird_pwr = round(1.0 + 0.08 * (s - 1), 2)
    boss_dmg_scale = round(max(bird_pwr, (boss_hp / 3600.0) * 0.56), 2)

    b = _CastleBuilder()
    # Pure GIGANTIC Boss-Only Arena: Colossal Titan Boss (radius=112px -> 224px towering giant!) + Raid Vault Chest behind!
    b.boss(1600.0, float(GROUND_Y), hp_override=boss_hp, boss_design_id=boss_did, radius_override=112.0)
    chest_gold = int(round(BOSS_RAID_GOLD_REWARD * 0.60))        # 3,000 G (+ 2,000 G on kill = 5,000 G)
    chest_em = int(round(BOSS_RAID_EMERALD_REWARD * 0.60))       # 60 E (+ 40 E on kill = 100 E)
    b.chests.append(ChestSpec(1945.0, float(GROUND_Y), is_colossal=True, gold_reward=chest_gold, emerald_reward=chest_em))

    # Cosmetic flanking war-banners on the arena floor (wide clearance for gigantic raid titan!)
    b.banner(1300.0, float(GROUND_Y), color=bcfg["aura_color"], pole_h=86.0)
    b.banner(2050.0, float(GROUND_Y), color=bcfg["aura_color"], pole_h=86.0)

    themes = ["volcano", "fortress", "royal", "frost", "sunset"]
    theme = themes[boss_did % len(themes)]
    raid_budget = get_boss_raid_point_budget(s)
    non_collab_pool = [k for k in BIRD_ORDER if k not in LIMITED_CHARACTER_KEYS]
    if custom_birds:
        birds = list(dict.fromkeys(custom_birds))
    else:
        birds = build_random_squad_for_budget(raid_budget, non_collab_pool, rng=random.Random(s * 8819))

    asc_tag = f" (Ascension {asc + 1})" if asc > 0 else ""
    lvl_name = f"Raid Lv.{s}: {bcfg['name']}{asc_tag}"
    sub = f"Boss #{boss_did + 1}/100 • {int(boss_hp):,} HP • Armor {dur_display:.2f}x • +100E +5,000G"
    return Level(
        number=s,
        name=lvl_name,
        subtitle=sub,
        theme=theme,
        chapter=f"Boss Raid #{boss_did + 1}/100",
        castle_era=f"Boss Raid Lv.{s}",
        is_endless=False,
        is_boss_raid=True,
        raid_armor_mult=raid_armor,
        stories=1,
        durability_scale=dur_display,
        wall_design_id=1,
        wall_design_name="Boss Raid Arena",
        is_boss_level=True,
        is_miniboss_level=False,
        boss_design_id=boss_did,
        boss_name=str(bcfg["name"]),
        boss_hp=boss_hp,
        pig_hp_scale=1.0,
        boss_damage_scale=boss_dmg_scale,
        birds=birds,
        blocks=[],
        pigs=b.pigs,
        banners=b.banners,
        chests=b.chests,
        star_thresholds=compute_balanced_star_thresholds(b.pigs, [], len(birds), level_num=s * 10),
    )


# ======================================================================
# SAVE / LOAD PROGRESSION
# ======================================================================

_LEGACY_BIRD_MAP: dict[str, str] = {
    "red": "solaris",
    "blue": "seraph",
    "yellow": "zeus",
    "black": "hades",
    "white": "athena",
    "green": "chronos",
}


SAVE_SCHEMA_VERSION: int = 2


def get_fresh_save_data() -> dict:
    """Return a clean brand-new zero-score save profile (Collab Birds start LOCKED — win via 0.5% Emerald Wheel!)."""
    default_potions = {k: (1 if k in ("fury_elixir", "armor_shatter") else 0) for k in POTION_ORDER}
    return {
        "save_schema_version": SAVE_SCHEMA_VERSION,
        "campaign_stars": {},
        "campaign_scores": {},
        "campaign_claimed_levels": [],
        "endless_claimed_waves": [],
        "campaign_claimed_bosses": [],
        "endless_claimed_bosses": [],
        "boss_raid_claimed_stages": [],
        "boss_raid_best_stage": 0,
        "endless_best_wave": 0,
        "endless_best_score": 0,
        "campaign_squad": ["solaris", "aether", "silver"],   # 5 + 4 + 3 = 12 pts, non-collab starter squad!
        "endless_squad": ["solaris", "aether", "silver"],    # 5 + 4 + 3 = 12 pts, non-collab starter squad!
        "boss_raid_squad": ["solaris", "aether", "silver"],  # 5 + 4 + 3 = 12 pts, scales up with Boss Raid level!
        "gold": STARTER_GOLD,
        "emeralds": STARTER_EMERALDS,
        "owned_slingshots": ["royal_oak"],
        "equipped_slingshot": "royal_oak",
        "potions": dict(default_potions),
        "unlocked_limited": [],
        "campaign_champion": None,
        "wheel_spins": 0,
        "pity_counter": 0,
        "collab_selector_tickets": 0,
        "fullscreen": False,
        "graphics_quality": DEFAULT_GRAPHICS_QUALITY,
    }


def load_save_data() -> dict:
    default = get_fresh_save_data()
    default_potions = default["potions"]
    try:
        if os.path.exists(SAVE_PATH):
            with open(SAVE_PATH, "r", encoding="utf-8") as f:
                raw = json.load(f)
            schema_ver = int(raw.get("save_schema_version", 1))
            if schema_ver < SAVE_SCHEMA_VERSION:
                # Migrate legacy saves that auto-unlocked all 6 Collab Birds -> start unowned!
                unlocked_lim: list[str] = []
            else:
                unlocked_lim = [k for k in raw.get("unlocked_limited", []) if k in LIMITED_CHARACTER_KEYS]

            avail_all = [k for k in BIRD_ORDER if k not in LIMITED_CHARACTER_KEYS or k in unlocked_lim]

            def _dedup_valid(raw_list: list, budget: int = SQUAD_MAX_POINTS) -> list[str]:
                mapped = [_LEGACY_BIRD_MAP.get(k, k) for k in raw_list]
                return sanitize_squad_for_budget(mapped, budget, avail_all)

            endless_sq = _dedup_valid(raw.get("endless_squad", default["endless_squad"]))
            camp_sq = _dedup_valid(raw.get("campaign_squad", endless_sq or default["campaign_squad"]))
            raid_best = max(0, int(raw.get("boss_raid_best_stage", 0)))
            raid_budget = get_boss_raid_point_budget(max(1, raid_best + 1), available_birds=avail_all)
            raid_sq = _dedup_valid(raw.get("boss_raid_squad", camp_sq or default["boss_raid_squad"]), budget=raid_budget)
            owned_sl = [k for k in raw.get("owned_slingshots", ["royal_oak"]) if k in SLINGSHOT_SKIN_BY_KEY]
            if "royal_oak" not in owned_sl:
                owned_sl.insert(0, "royal_oak")
            eq_sl = str(raw.get("equipped_slingshot", "royal_oak"))
            if eq_sl not in owned_sl:
                eq_sl = "royal_oak"
            raw_pots = raw.get("potions", {})
            pots = {k: max(0, int(raw_pots.get(k, default_potions[k]))) for k in POTION_ORDER}
            champ = raw.get("campaign_champion", None)
            if champ not in unlocked_lim:
                champ = None
            c_stars = {int(k): int(v) for k, v in raw.get("campaign_stars", {}).items()}
            c_claimed = sorted({int(x) for x in raw.get("campaign_claimed_levels", [])} | set(c_stars.keys()))
            e_claimed = sorted({int(x) for x in raw.get("endless_claimed_waves", [])})
            cb_claimed = sorted({int(x) for x in raw.get("campaign_claimed_bosses", [])} | set(c_claimed))
            eb_claimed = sorted({int(x) for x in raw.get("endless_claimed_bosses", [])} | set(e_claimed))
            br_claimed = sorted({int(x) for x in raw.get("boss_raid_claimed_stages", [])})
            return {
                "save_schema_version": SAVE_SCHEMA_VERSION,
                "campaign_stars": c_stars,
                "campaign_scores": {int(k): int(v) for k, v in raw.get("campaign_scores", {}).items()},
                "campaign_claimed_levels": c_claimed,
                "endless_claimed_waves": e_claimed,
                "campaign_claimed_bosses": cb_claimed,
                "endless_claimed_bosses": eb_claimed,
                "boss_raid_claimed_stages": br_claimed,
                "boss_raid_best_stage": raid_best,
                "endless_best_wave": int(raw.get("endless_best_wave", 0)),
                "endless_best_score": int(raw.get("endless_best_score", 0)),
                "campaign_squad": camp_sq if camp_sq else list(default["campaign_squad"]),
                "endless_squad": endless_sq if endless_sq else list(default["endless_squad"]),
                "boss_raid_squad": raid_sq if raid_sq else list(default["boss_raid_squad"]),
                "gold": max(0, int(raw.get("gold", STARTER_GOLD))),
                "emeralds": max(0, int(raw.get("emeralds", STARTER_EMERALDS))),
                "owned_slingshots": owned_sl,
                "equipped_slingshot": eq_sl,
                "potions": pots,
                "unlocked_limited": unlocked_lim,
                "campaign_champion": champ,
                "wheel_spins": max(0, int(raw.get("wheel_spins", 0))),
                "pity_counter": max(0, int(raw.get("pity_counter", 0))),
                "collab_selector_tickets": max(0, int(raw.get("collab_selector_tickets", 0))),
                "fullscreen": bool(raw.get("fullscreen", False)),
                "graphics_quality": (
                    str(raw.get("graphics_quality", DEFAULT_GRAPHICS_QUALITY)).lower()
                    if str(raw.get("graphics_quality", DEFAULT_GRAPHICS_QUALITY)).lower() in GRAPHICS_QUALITIES
                    else DEFAULT_GRAPHICS_QUALITY
                ),
            }
    except Exception:
        pass
    return default


def write_save_data(
    campaign_stars: dict[int, int],
    campaign_scores: dict[int, int],
    endless_best_wave: int,
    endless_best_score: int,
    endless_squad: list[str] | None = None,
    *,
    campaign_squad: list[str] | None = None,
    boss_raid_squad: list[str] | None = None,
    boss_raid_best_stage: int = 0,
    boss_raid_claimed_stages: list[int] | set[int] | None = None,
    gold: int = STARTER_GOLD,
    emeralds: int = STARTER_EMERALDS,
    owned_slingshots: list[str] | None = None,
    equipped_slingshot: str = "royal_oak",
    potions: dict[str, int] | None = None,
    unlocked_limited: list[str] | None = None,
    campaign_champion: str | None = None,
    wheel_spins: int = 0,
    pity_counter: int = 0,
    collab_selector_tickets: int = 0,
    fullscreen: bool = False,
    campaign_claimed_levels: list[int] | set[int] | None = None,
    endless_claimed_waves: list[int] | set[int] | None = None,
    campaign_claimed_bosses: list[int] | set[int] | None = None,
    endless_claimed_bosses: list[int] | set[int] | None = None,
    graphics_quality: str = DEFAULT_GRAPHICS_QUALITY,
) -> None:
    payload = {
        "save_schema_version": SAVE_SCHEMA_VERSION,
        "campaign_stars": {str(k): v for k, v in campaign_stars.items()},
        "campaign_scores": {str(k): v for k, v in campaign_scores.items()},
        "campaign_claimed_levels": sorted(int(x) for x in (campaign_claimed_levels or ())),
        "endless_claimed_waves": sorted(int(x) for x in (endless_claimed_waves or ())),
        "campaign_claimed_bosses": sorted(int(x) for x in (campaign_claimed_bosses or ())),
        "endless_claimed_bosses": sorted(int(x) for x in (endless_claimed_bosses or ())),
        "boss_raid_claimed_stages": sorted(int(x) for x in (boss_raid_claimed_stages or ())),
        "boss_raid_best_stage": max(0, int(boss_raid_best_stage)),
        "endless_best_wave": int(endless_best_wave),
        "endless_best_score": int(endless_best_score),
        "campaign_squad": list(dict.fromkeys(campaign_squad)) if campaign_squad else [],
        "endless_squad": list(dict.fromkeys(endless_squad)) if endless_squad else [],
        "boss_raid_squad": list(dict.fromkeys(boss_raid_squad)) if boss_raid_squad else [],
        "gold": max(0, int(gold)),
        "emeralds": max(0, int(emeralds)),
        "owned_slingshots": list(owned_slingshots) if owned_slingshots else ["royal_oak"],
        "equipped_slingshot": str(equipped_slingshot or "royal_oak"),
        "potions": dict(potions) if potions is not None else {k: 0 for k in POTION_ORDER},
        "unlocked_limited": list(unlocked_limited) if unlocked_limited else [],
        "campaign_champion": campaign_champion,
        "wheel_spins": max(0, int(wheel_spins)),
        "pity_counter": max(0, int(pity_counter)),
        "collab_selector_tickets": max(0, int(collab_selector_tickets)),
        "fullscreen": bool(fullscreen),
        "graphics_quality": str(graphics_quality or DEFAULT_GRAPHICS_QUALITY).lower(),
    }
    try:
        os.makedirs(os.path.dirname(SAVE_PATH), exist_ok=True)
        with open(SAVE_PATH, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    except Exception:
        pass


def reset_save_data() -> dict:
    """Wipe local user save back to zero score, 0 stars, starter Gold/Emeralds and return fresh dict."""
    fresh = get_fresh_save_data()
    try:
        if os.path.exists(SAVE_PATH):
            os.remove(SAVE_PATH)
    except Exception:
        pass
    return fresh
