"""50 Battlefield Challenges (All Enemy Buffs & Player Challenges!) & Task-Based 3-Star Mission System."""

from __future__ import annotations

import random

from constants import GOLD

# ======================================================================
# 50 DISTINCT BATTLEFIELD CHALLENGES (STRICTLY ENEMY BUFFS OR PLAYER CHALLENGES!)
# ZERO enemy debuffs, ZERO free player damage buffs!
# ======================================================================

_CHALLENGE_DEFAULTS: dict = {
    "wind_accel": 0.0,
    "wind_gust_amp": 0.0,
    "wind_gust_freq": 0.0,
    "updraft_accel": 0.0,
    "gravity_mult": 1.0,
    "gravity_pulse_amp": 0.0,
    "gravity_pulse_freq": 0.0,
    "launch_power_mult": 1.0,
    "tnt_mult": 1.0,
    "extra_tnt": 0,
    "shield_pylons": 0,
    "block_hp_mult": 1.0,
    "block_elasticity_bonus": 0.0,
    "block_friction_mult": 1.0,
    "pig_hp_mult": 1.0,
    "pig_enrage_hp_ratio": 0.50,
    "bird_dmg_mult": 1.0,
    "skill_dmg_mult": 1.0,
    "combo_gold_mult": 1.0,
    "score_mult": 1.0,
    "enemy_regen_interval": 0.0,
    "lightning_charge_interval": 0.0,
    "quake_interval": 0.0,
    "vortex_pull": 0.0,
    "frost_aura": False,
    "acid_rain": False,
    "vfx_style": "none",
}


def _c(cid: int, key: str, name: str, desc: str, category: str, color: tuple[int, int, int], **kw) -> dict:
    entry = dict(_CHALLENGE_DEFAULTS)
    entry.update(
        {
            "id": cid,
            "key": key,
            "name": name,
            "desc": desc,
            "category": category,
            "color": color,
        }
    )
    entry.update(kw)
    return entry


BATTLEFIELD_CHALLENGES: list[dict] = [
    # 1–10: Wind, Gravity, Fortress & Enemy Buff Fundamentals
    _c(1, "cosmic_wind_east", "COSMIC TAILWIND >>>", "Fast East Wind (+145) — Don't Overshoot Targets!", "Wind", (92, 232, 255), wind_accel=145.0, vfx_style="wind"),
    _c(2, "heavy_crush", "CRUSHING GRAVITY (1.24x)", "Heavy 1.24x Gravity Pulls Shots Down Early!", "Gravity", (255, 96, 118), gravity_mult=1.24, vfx_style="gravity_down"),
    _c(3, "cosmic_wind_west", "HEADWIND STORM <<<", "Fierce West Headwind (-145) — Aim High & Lead!", "Wind", (128, 198, 255), wind_accel=-145.0, vfx_style="wind"),
    _c(4, "low_gravity", "LOW-G NEBULA (0.74x)", "Floaty 0.74x Gravity — Re-Calibrate Every Arc!", "Gravity", (198, 128, 255), gravity_mult=0.74, vfx_style="gravity_up"),
    _c(5, "dampened_powder", "BLAST DAMPENER FIELD", "Fortress Dampens TNT Explosions (-25% Blast)!", "Fortress", (255, 138, 48), tnt_mult=0.75, block_hp_mult=1.10, vfx_style="embers"),
    _c(6, "shield_pylons", "CURSED SHIELD PYLONS", "2 Glowing Crystal Pylons Shield All Enemies!", "Fortress", (108, 248, 238), shield_pylons=2, vfx_style="shield"),
    _c(7, "warlord_armor", "WARLORD FORTIFICATION", "Enemies Gain +18% HP & +15% Wall Durability!", "Wrath", GOLD, pig_hp_mult=1.18, block_hp_mult=1.15, vfx_style="gold"),
    _c(8, "solar_updraft", "SOLAR THERMAL UPDRAFT", "Rising Updraft (-155) Pushes Shots Over Castles!", "Wind", (255, 212, 82), updraft_accel=-155.0, vfx_style="gravity_up"),
    _c(9, "tempest_downdraft", "TEMPEST DOWNDRAFT", "Fierce Sky Downdraft (+155) Slams Birds Down!", "Wind", (112, 168, 255), updraft_accel=155.0, vfx_style="gravity_down"),
    _c(10, "hurricane_jetstream", "HURRICANE JETSTREAM", "Blistering +225 Gale Warps Flight Trajectories!", "Wind", (74, 246, 236), wind_accel=225.0, vfx_style="wind"),

    # 11–20: Extreme Weather, Gravity & Enemy Regeneration / Overcharge
    _c(11, "gale_wall", "GALE WALL HEADWIND", "Relentless -205 Headwind Blocks Long Shots!", "Wind", (142, 178, 255), wind_accel=-205.0, vfx_style="wind"),
    _c(12, "turbulent_shear", "TURBULENT CROSSWINDS", "Shifting Wind Shear Swings East & West Live!", "Wind", (116, 224, 255), wind_gust_amp=195.0, wind_gust_freq=1.35, vfx_style="wind"),
    _c(13, "moon_zero_g", "ZERO-G MOONFIELD (0.60x)", "Ultra-Light 0.60x Gravity — Tough Aim Control!", "Gravity", (214, 172, 255), gravity_mult=0.60, pig_hp_mult=1.10, vfx_style="gravity_up"),
    _c(14, "singularity_crush", "SINGULARITY CRUSH (1.42x)", "Extreme 1.42x Gravity Drags Every Shot Short!", "Gravity", (248, 62, 108), gravity_mult=1.42, vfx_style="gravity_down"),
    _c(15, "gravity_pulse", "GRAVITY PULSE WAVES", "Gravity Oscillates Wildly Between Light & Heavy!", "Gravity", (188, 96, 255), gravity_pulse_amp=0.34, gravity_pulse_freq=1.15, vfx_style="void"),
    _c(16, "rubber_fortress", "RUBBERIZED DEFLECTORS", "Bouncy Armored Walls (+0.58) Deflect Birds Away!", "Physics", (255, 132, 228), block_elasticity_bonus=0.58, block_hp_mult=1.12, vfx_style="prism"),
    _c(17, "glacial_fortress", "GLACIAL ICE ARMOR", "Frozen Walls (+20% HP) & Chilled Headwind (-90)!", "Frost", (134, 236, 255), block_hp_mult=1.20, wind_accel=-90.0, frost_aura=True, vfx_style="snow"),
    _c(18, "blood_regen", "BLOOD VITALITY REGEN", "Enemies Regenerate HP Every 4.5s Until Slain!", "Wrath", (255, 86, 118), enemy_regen_interval=4.5, pig_hp_mult=1.15, vfx_style="blood_moon"),
    _c(19, "thunder_overcharge", "THUNDER OVERCHARGE", "Sky Lightning Overcharges & Heals Enemies!", "Storm", (255, 242, 92), lightning_charge_interval=4.8, pig_hp_mult=1.12, vfx_style="lightning"),
    _c(20, "tectonic_tremor", "TECTONIC AIM TREMORS", "Ground Quakes Shake Aim + Reinforced Walls (+18%)!", "Cataclysm", (236, 154, 72), quake_interval=5.2, block_hp_mult=1.18, vfx_style="quake"),

    # 21–30: Anti-Magic, Dampeners, Drag & Heavy Fortifications
    _c(21, "venom_carapace", "VENOMOUS CARAPACE", "Toxic Enemy Hide (+22% HP) & -15% Direct Hits!", "Wrath", (136, 255, 68), pig_hp_mult=1.22, bird_dmg_mult=0.85, vfx_style="regen"),
    _c(22, "blood_moon", "BLOOD MOON FRENZY", "Bosses Enrage Early (75% HP) & +22% Enemy HP!", "Wrath", (255, 48, 76), pig_hp_mult=1.22, pig_enrage_hp_ratio=0.75, vfx_style="blood_moon"),
    _c(23, "astral_vortex", "ASTRAL SINGULARITY PULL", "Cosmic Vortex Above Castle Warps Flight Paths!", "Void", (194, 82, 255), vortex_pull=185.0, block_hp_mult=1.12, vfx_style="void"),
    _c(24, "heavy_sling_drag", "GRAVITATIONAL SLING DRAG", "Dense Field Cuts Launch Velocity (-14%)!", "Slingshot", (255, 178, 72), launch_power_mult=0.86, vfx_style="gravity_down"),
    _c(25, "nebula_drag", "DENSE NEBULA DRAG", "Thick Star-Fog Slows Launch (-12%) & +15% Walls!", "Slingshot", (142, 134, 218), launch_power_mult=0.88, block_hp_mult=1.15, vfx_style="void"),
    _c(26, "obsidian_bulwark", "OBSIDIAN BULWARK (+28%)", "Fortified +28% Castle Wall Armor Durability!", "Fortress", (166, 132, 212), block_hp_mult=1.28, vfx_style="shield"),
    _c(27, "crystal_aegis", "CRYSTAL AEGIS BARRIER", "Shield Pylon + +22% Enemy HP & +15% Walls!", "Fortress", (128, 224, 255), shield_pylons=1, pig_hp_mult=1.22, block_hp_mult=1.15, vfx_style="snow"),
    _c(28, "mana_suppression", "MANA SUPPRESSION FIELD", "Suppresses All Bird Skills by -22% Power!", "Magic", (118, 214, 255), skill_dmg_mult=0.78, vfx_style="prism"),
    _c(29, "antimagic_haze", "ANTI-MAGIC HAZE", "Dampens Skills (-20%) & Direct Bird Hits (-12%)!", "Magic", (242, 68, 92), skill_dmg_mult=0.80, bird_dmg_mult=0.88, vfx_style="blood_moon"),
    _c(30, "iron_skin_boars", "IRON-SKIN WAR-BOARS", "Thick Armored Hide Cuts Direct Hits by -22%!", "Wrath", (255, 168, 62), bird_dmg_mult=0.78, pig_hp_mult=1.16, vfx_style="embers"),

    # 31–40: Elite Enemy Buffs & Multi-Pylon Citadels
    _c(31, "triple_pylons", "TRIPLE PYLON CITADEL", "3 Glowing Shield Pylons Fortify All Enemies!", "Fortress", (86, 252, 232), shield_pylons=3, vfx_style="shield"),
    _c(32, "flameproof_walls", "FLAMEPROOF BASTION", "Blast-Proof Masonry (-30% TNT) & +22% Wall HP!", "Fortress", (255, 98, 36), tnt_mult=0.70, block_hp_mult=1.22, vfx_style="embers"),
    _c(33, "permafrost_chill", "PERMAFROST BLIZZARD", "Freezing -130 Headwind & +20% Frozen Wall HP!", "Frost", (156, 244, 255), frost_aura=True, wind_accel=-130.0, block_hp_mult=1.20, vfx_style="snow"),
    _c(34, "gilded_citadel", "GILDED IMPERIAL GUARD", "Royal Guards Gain +26% HP & +22% Wall Armor!", "Fortress", GOLD, pig_hp_mult=1.26, block_hp_mult=1.22, vfx_style="gold"),
    _c(35, "ironclad_legion", "IRONCLAD BOAR LEGION", "Enemies Fortify With +30% Bonus Vitality HP!", "Wrath", (214, 172, 118), pig_hp_mult=1.30, vfx_style="shield"),
    _c(36, "impact_absorbers", "SHOCK-ABSORBER WALLS", "Cushioned Walls Cut Direct Impact Damage (-24%)!", "Fortress", (255, 224, 96), bird_dmg_mult=0.76, block_elasticity_bonus=0.35, vfx_style="prism"),
    _c(37, "twin_crosswind", "TWIN-GUST CROSSWIND", "East Wind (+130) + Rising Updraft (-110) Curves!", "Wind", (98, 242, 212), wind_accel=130.0, updraft_accel=-110.0, vfx_style="wind"),
    _c(38, "abyssal_eclipse", "ABYSSAL ECLIPSE", "Dark Sky: +24% Enemy HP & -18% Bird Skills!", "Void", (184, 72, 255), pig_hp_mult=1.24, skill_dmg_mult=0.82, vfx_style="void"),
    _c(39, "supernova_pressure", "SOLAR PRESSURE FIELD", "1.22x Gravity, -10% Launch & +20% Enemy HP!", "Cosmic", (255, 196, 56), gravity_mult=1.22, launch_power_mult=0.90, pig_hp_mult=1.20, vfx_style="embers"),
    _c(40, "blight_regeneration", "CURSED BLIGHT VITALITY", "Regenerating Enemies Every 5s & +24% Wall HP!", "Wrath", (148, 232, 72), enemy_regen_interval=5.0, block_hp_mult=1.24, vfx_style="regen"),

    # 41–50: Master & Dual-Anomaly Gauntlet Challenges
    _c(41, "ricochet_bulwark", "RICOCHET BULWARK", "Bouncy Walls (+0.48), +24% Armor & -22% TNT!", "Fortress", (255, 152, 72), block_elasticity_bonus=0.48, block_hp_mult=1.24, tnt_mult=0.78, vfx_style="prism"),
    _c(42, "skyward_gale", "SKYWARD GALE & LOW-G", "Low Gravity (0.76x) + Strong Updraft (-115)!", "Wind", (152, 236, 255), gravity_mult=0.76, updraft_accel=-115.0, pig_hp_mult=1.15, vfx_style="gravity_up"),
    _c(43, "titan_hammer", "TITAN GRAVITY PRESS", "1.32x Gravity + Storm Downdraft (+105)!", "Gravity", (255, 108, 72), gravity_mult=1.32, updraft_accel=105.0, block_hp_mult=1.16, vfx_style="gravity_down"),
    _c(44, "headwind_fortress", "GALE-SHIELD FORTRESS", "-175 Headwind, -10% Launch & +20% Wall Armor!", "Wind", (108, 224, 255), wind_accel=-175.0, launch_power_mult=0.90, block_hp_mult=1.20, vfx_style="wind"),
    _c(45, "frostbite_headwind", "FROSTBITE HEADWIND", "Freezing -165 Headwind & +25% Frost-Plated HP!", "Frost", (118, 212, 255), wind_accel=-165.0, pig_hp_mult=1.25, frost_aura=True, vfx_style="snow"),
    _c(46, "volcanic_fortress", "VOLCANIC MAGMA ARMOR", "Early Enrage (70% HP), +24% Walls & -20% TNT!", "Wrath", (255, 112, 46), pig_enrage_hp_ratio=0.70, block_hp_mult=1.24, tnt_mult=0.80, vfx_style="embers"),
    _c(47, "plasma_storm", "PLASMA STORMFRONT", "Gusty Winds + Lightning Overcharges Enemies!", "Storm", (162, 226, 255), wind_gust_amp=155.0, wind_gust_freq=1.25, lightning_charge_interval=4.6, pig_hp_mult=1.16, vfx_style="lightning"),
    _c(48, "royal_citadel", "ROYAL AEGIS CITADEL", "2 Shield Pylons, +26% Walls & +20% Enemy HP!", "Fortress", GOLD, shield_pylons=2, block_hp_mult=1.26, pig_hp_mult=1.20, vfx_style="gold"),
    _c(49, "chaos_rift", "CHAOS RIFT ANOMALY", "Gravity Pulse + Astral Vortex + -18% Skills!", "Void", (226, 98, 255), gravity_pulse_amp=0.28, gravity_pulse_freq=1.3, vortex_pull=145.0, skill_dmg_mult=0.82, vfx_style="void"),
    _c(50, "apocalypse_gauntlet", "APOCALYPSE GAUNTLET", "1.26x Gravity, Early Enrage (75%), Regen & +25% HP!", "Cataclysm", (255, 58, 72), gravity_mult=1.26, pig_enrage_hp_ratio=0.75, enemy_regen_interval=5.0, pig_hp_mult=1.25, block_hp_mult=1.22, vfx_style="blood_moon"),
]

assert len(BATTLEFIELD_CHALLENGES) == 50, f"Expected 50 challenges, got {len(BATTLEFIELD_CHALLENGES)}"

CHALLENGE_BY_KEY: dict[str, dict] = {c["key"]: c for c in BATTLEFIELD_CHALLENGES}
assert len(CHALLENGE_BY_KEY) == 50, "Duplicate challenge key detected!"

# Strict guarantee: EVERY SINGLE ONE of the 50 challenges is an Enemy Buff or Player Challenge (NEVER an enemy debuff!)
for _ch in BATTLEFIELD_CHALLENGES:
    assert _ch["block_hp_mult"] >= 1.0, f"{_ch['key']} must not weaken walls!"
    assert _ch["pig_hp_mult"] >= 1.0, f"{_ch['key']} must not weaken enemies!"
    assert _ch["bird_dmg_mult"] <= 1.0, f"{_ch['key']} must not buff bird damage!"
    assert _ch["skill_dmg_mult"] <= 1.0, f"{_ch['key']} must not buff skill damage!"
    assert _ch["tnt_mult"] <= 1.0, f"{_ch['key']} must not buff TNT!"
    assert _ch["launch_power_mult"] <= 1.0, f"{_ch['key']} must not buff launch power!"
    assert _ch["extra_tnt"] == 0, f"{_ch['key']} must not add free TNT!"
    assert not _ch["acid_rain"], f"{_ch['key']} must not damage walls with acid!"


def get_challenge_by_key(key: str) -> dict | None:
    return CHALLENGE_BY_KEY.get(key)


def get_challenge_for_level(level_num: int, is_endless: bool = False) -> dict:
    """Deterministically assign one of all 50 Battlefield Challenges to EVERY Level (1–500) & Endless Wave (1–∞).
    - Campaign Levels 1–50 showcase Challenges #1..#50 in exact sequence, then cycle cleanly through 500!
    - Endless Waves cycle through all 50 unique challenges via coprime stride 7 so every 50 waves hits all 50!"""
    lv = max(1, int(level_num))
    if is_endless:
        idx = ((lv - 1) * 7) % len(BATTLEFIELD_CHALLENGES)
    else:
        idx = (lv - 1) % len(BATTLEFIELD_CHALLENGES)
    return BATTLEFIELD_CHALLENGES[idx]


# ======================================================================
# TASK-BASED 3-STAR SYSTEM (Earn 1*, 2*, 3* via Mission Tasks — NOT Points!)
# ======================================================================


def generate_star_tasks_for_level(
    level_num: int,
    *,
    is_boss: bool = False,
    is_miniboss: bool = False,
    is_endless: bool = False,
    block_count: int = 20,
    pig_count: int = 6,
    tnt_count: int = 0,
    squad_size: int = 3,
    challenge_key: str = "",
) -> list[dict]:
    """Build 3 crisp, achievable, level-appropriate Star Tasks (1 Star per completed task — NOT score points!)."""
    lv = max(1, int(level_num))
    rng = random.Random(lv * 9377 + (4099 if is_endless else 173))
    chal = CHALLENGE_BY_KEY.get(challenge_key) or {}
    has_pylons = int(chal.get("shield_pylons", 0)) > 0

    # STAR 1 TASK: Always clear the level/boss (guarantees 1 Star on any Victory!)
    if is_boss:
        t1 = {"slot": 1, "kind": "clear_all", "target": 1, "title": "Defeat the Colossal Boss & Escorts", "short": "Defeat Boss & Escorts"}
    elif is_miniboss:
        t1 = {"slot": 1, "kind": "clear_all", "target": 1, "title": "Slay the Mini-Boss & Guards", "short": "Slay Mini-Boss & All"}
    else:
        t1 = {"slot": 1, "kind": "clear_all", "target": 1, "title": "Defeat All Evil Enemies", "short": "Defeat All Enemies"}

    # STAR 2 TASK POOL (Tactical Combat Objective — guaranteed achievable!)
    pool2: list[dict] = []
    if has_pylons:
        pool2.append({"slot": 2, "kind": "break_pylons", "target": 1, "title": "Shatter All Cursed Shield Pylons", "short": "Break Shield Pylons"})
    if block_count >= 10:
        pct2 = 45 if lv <= 5 else 50
        pool2.append({"slot": 2, "kind": "destroy_blocks_pct", "target": pct2, "title": f"Destroy >= {pct2}% of Castle Blocks", "short": f"Break {pct2}% Blocks"})
    if tnt_count >= 1:
        pool2.append({"slot": 2, "kind": "detonate_tnt", "target": 1, "title": "Detonate a TNT Powder Crate", "short": "Detonate 1 TNT"})
    combo2 = 2 if lv <= 3 else (3 if lv <= 20 else 4)
    pool2.append({"slot": 2, "kind": "max_combo", "target": combo2, "title": f"Reach a {combo2}x Destruction Combo", "short": f"Reach {combo2}x Combo"})
    sk2 = 1 if squad_size <= 2 else 2
    pool2.append({"slot": 2, "kind": "skills_used", "target": sk2, "title": f"Activate {sk2} Bird Skill{'s' if sk2 > 1 else ''}", "short": f"Use {sk2} Bird Skill{'s' if sk2 > 1 else ''}"})
    if pig_count >= 4:
        pool2.append({"slot": 2, "kind": "multi_kill_shot", "target": 2, "title": "Defeat 2+ Enemies in 1 Launch", "short": "2+ Kills in 1 Shot"})
    if is_boss or is_miniboss:
        pool2.append({"slot": 2, "kind": "direct_boss_hit", "target": 1, "title": "Land a Direct Bird Hit on the Boss", "short": "Direct Hit on Boss"})
    pool2.append({"slot": 2, "kind": "no_potions", "target": 0, "title": "Clear Without Using Shop Potions", "short": "No Shop Potions"})

    if has_pylons:
        t2 = dict(pool2[0])
    else:
        t2 = dict(pool2[rng.randrange(len(pool2))])
    t2["slot"] = 2

    # STAR 3 TASK POOL (Mastery Challenge — distinct kind from Task 2, always achievable!)
    pool3: list[dict] = []
    if squad_size >= 2:
        pool3.append({"slot": 3, "kind": "unused_birds", "target": 1, "title": "Finish With >= 1 Unused Bird", "short": "Keep >= 1 Bird Left"})
    if is_boss or is_miniboss:
        pool3.append({"slot": 3, "kind": "slay_enraged_boss", "target": 1, "title": "Break Boss Enrage & Slay Boss", "short": "Slay Enraged Boss"})
    if block_count >= 12 and t2["kind"] != "destroy_blocks_pct":
        pct3 = 68 if lv <= 10 else 72
        pool3.append({"slot": 3, "kind": "destroy_blocks_pct", "target": pct3, "title": f"Demolish >= {pct3}% of Structures", "short": f"Break {pct3}% Blocks"})
    if t2["kind"] != "max_combo":
        combo3 = 3 if lv <= 3 else (4 if lv <= 15 else 5)
        pool3.append({"slot": 3, "kind": "max_combo", "target": combo3, "title": f"Achieve a {combo3}x Destruction Combo", "short": f"Reach {combo3}x Combo"})
    if t2["kind"] != "no_potions":
        pool3.append({"slot": 3, "kind": "no_potions", "target": 0, "title": "Victory With Zero Shop Potions", "short": "No Shop Potions"})
    t_lim = 80 if is_boss else (65 if is_miniboss else (55 if lv <= 10 else 65))
    pool3.append({"slot": 3, "kind": "time_limit", "target": t_lim, "title": f"Speed Clear Within {t_lim} Seconds", "short": f"Clear in <= {t_lim}s"})
    if pig_count >= 6 and t2["kind"] != "multi_kill_shot":
        pool3.append({"slot": 3, "kind": "multi_kill_shot", "target": 3, "title": "Defeat 3+ Enemies in 1 Launch", "short": "3+ Kills in 1 Shot"})

    t3 = dict(pool3[rng.randrange(len(pool3))])
    t3["slot"] = 3
    return [t1, t2, t3]


def adapt_star_tasks_for_squad(tasks: list[dict], squad_size: int, initial_pylons: int = 0) -> list[dict]:
    """Ensure every Star Task is 100% fair and achievable for the player's actual equipped squad size!"""
    sq = max(1, int(squad_size))
    out: list[dict] = []
    used_kinds: set[str] = set()
    for t in tasks:
        nt = dict(t)
        kind = nt["kind"]
        if kind == "unused_birds" and sq < 2:
            nt = {"slot": nt["slot"], "kind": "time_limit", "target": 60, "title": "Speed Clear Within 60 Seconds", "short": "Clear in <= 60s"}
        elif kind == "skills_used" and int(nt["target"]) > sq:
            nt["target"] = sq
            nt["title"] = f"Activate {sq} Bird Skill{'s' if sq > 1 else ''}"
            nt["short"] = f"Use {sq} Bird Skill{'s' if sq > 1 else ''}"
        elif kind == "break_pylons" and initial_pylons <= 0:
            nt = {"slot": nt["slot"], "kind": "max_combo", "target": 3, "title": "Reach a 3x Destruction Combo", "short": "Reach 3x Combo"}
        if nt["kind"] in used_kinds and nt["slot"] != 1:
            nt = {"slot": nt["slot"], "kind": "no_potions", "target": 0, "title": "Victory With Zero Shop Potions", "short": "No Shop Potions"}
        used_kinds.add(nt["kind"])
        out.append(nt)
    return out


def evaluate_star_tasks(tasks: list[dict], stats: dict, *, victory: bool = False) -> list[dict]:
    """Evaluate live or final completion state of all 3 Star Tasks from live level telemetry."""
    results: list[dict] = []
    init_pigs = max(1, int(stats.get("initial_pigs", 1)))
    rem_pigs = max(0, int(stats.get("remaining_pigs", 0)))
    killed_pigs = max(0, init_pigs - rem_pigs)
    init_blocks = max(0, int(stats.get("initial_blocks", 0)))
    broken_blocks = max(0, int(stats.get("blocks_destroyed", 0)))
    block_pct = int(round((broken_blocks / float(init_blocks)) * 100.0)) if init_blocks > 0 else 100
    max_combo = int(stats.get("max_combo", 0))
    skills_used = int(stats.get("skills_used", 0))
    potions_used = int(stats.get("potions_used", 0))
    elapsed = float(stats.get("elapsed", 0.0))
    unused_birds = int(stats.get("unused_birds", 0))
    max_shot_kills = int(stats.get("max_shot_kills", 0))
    tnt_detonated = int(stats.get("tnt_detonated", 0))
    direct_boss_hits = int(stats.get("direct_boss_hits", 0))
    enraged_boss_slain = bool(stats.get("enraged_boss_slain", False))
    init_pylons = int(stats.get("initial_pylons", 0))
    pylons_broken = int(stats.get("pylons_broken", 0))

    for t in tasks:
        kind = str(t.get("kind", "clear_all"))
        tgt = int(t.get("target", 1))
        done = False
        failed = False
        prog = ""

        if kind == "clear_all":
            done = victory or (rem_pigs == 0)
            prog = "DONE" if done else f"{killed_pigs}/{init_pigs}"
        elif kind == "destroy_blocks_pct":
            done = block_pct >= tgt
            prog = "DONE" if done else f"{block_pct}%/{tgt}%"
        elif kind == "max_combo":
            done = max_combo >= tgt
            prog = "DONE" if done else f"{max_combo}/{tgt}x"
        elif kind == "skills_used":
            done = skills_used >= tgt
            prog = "DONE" if done else f"{skills_used}/{tgt}"
        elif kind == "no_potions":
            failed = potions_used > 0
            done = (not failed) and (victory or rem_pigs == 0)
            prog = "FAIL" if failed else ("DONE" if done else "OK")
        elif kind == "time_limit":
            failed = elapsed > float(tgt)
            done = (not failed) and (victory or rem_pigs == 0)
            rem_s = max(0, int(round(tgt - elapsed)))
            prog = "FAIL" if failed else ("DONE" if done else f"{rem_s}s left")
        elif kind == "unused_birds":
            failed = unused_birds < tgt
            done = (not failed) and (victory or rem_pigs == 0)
            prog = "FAIL" if failed else ("DONE" if done else f"{unused_birds} left")
        elif kind == "multi_kill_shot":
            done = max_shot_kills >= tgt
            prog = "DONE" if done else f"{max_shot_kills}/{tgt}"
        elif kind == "detonate_tnt":
            done = tnt_detonated >= tgt
            prog = "DONE" if done else f"{tnt_detonated}/{tgt}"
        elif kind == "direct_boss_hit":
            done = direct_boss_hits >= tgt
            prog = "DONE" if done else f"{direct_boss_hits}/{tgt}"
        elif kind == "slay_enraged_boss":
            done = enraged_boss_slain
            prog = "DONE" if done else "0/1"
        elif kind == "break_pylons":
            done = (init_pylons > 0 and pylons_broken >= init_pylons)
            prog = "DONE" if done else f"{pylons_broken}/{max(1, init_pylons)}"

        results.append(
            {
                "slot": int(t.get("slot", len(results) + 1)),
                "kind": kind,
                "target": tgt,
                "title": str(t.get("title", "")),
                "short": str(t.get("short", t.get("title", ""))),
                "completed": bool(done),
                "failed": bool(failed),
                "progress": prog,
            }
        )
    return results


def compute_stars_from_tasks(task_results: list[dict], *, victory: bool = True) -> int:
    """Award 1 Star per completed Star Task (minimum 1 Star on Victory, max 3 Stars)."""
    count = sum(1 for r in task_results if r.get("completed", False))
    if victory:
        return max(1, min(3, count))
    return max(0, min(3, count))
