"""50 Battlefield Challenges & Task-Based 3-Star Mission System for Cosmic Birds."""

from __future__ import annotations

import random

from constants import GOLD

# ======================================================================
# 50 DISTINCT BATTLEFIELD CHALLENGES (Cosmic Tailwind, Crushing Gravity, etc.)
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
    "meteor_interval": 0.0,
    "lightning_interval": 0.0,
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
    # 1–10: Wind, Gravity & Core Hazards
    _c(1, "cosmic_wind_east", "COSMIC TAILWIND >>>", "Strong East Wind (+140) Boosts Long Arcs!", "Wind", (92, 232, 255), wind_accel=140.0, vfx_style="wind"),
    _c(2, "heavy_crush", "CRUSHING GRAVITY (1.24x)", "Heavy 1.24x Gravity Smashes Roofs Below!", "Gravity", (255, 96, 118), gravity_mult=1.24, vfx_style="gravity_down"),
    _c(3, "cosmic_wind_west", "HEADWIND STORM <<<", "Fierce West Headwind (-135) — Aim High!", "Wind", (128, 198, 255), wind_accel=-135.0, vfx_style="wind"),
    _c(4, "low_gravity", "LOW-G NEBULA (0.76x)", "Soaring 0.76x Gravity Arcs & Floating Ruins!", "Gravity", (198, 128, 255), gravity_mult=0.76, vfx_style="gravity_up"),
    _c(5, "volatile_kegs", "VOLATILE POWDER KEGS", "TNT Blasts +32% Radius, Power & Chain Fury!", "Explosive", (255, 138, 48), tnt_mult=1.32, vfx_style="embers"),
    _c(6, "shield_pylons", "CURSED SHIELD PYLONS", "Smash Glowing Crystal Blocks to Drop Shields!", "Fortress", (108, 248, 238), shield_pylons=2, vfx_style="shield"),
    _c(7, "warlord_bounty", "WARLORD BOUNTY (+35%)", "High-Stakes Raid: +35% Score & Gold Loot!", "Treasure", GOLD, score_mult=1.35, combo_gold_mult=1.35, vfx_style="gold"),
    _c(8, "solar_updraft", "SOLAR THERMAL UPDRAFT", "Rising Thermal Currents Lift Airborne Birds!", "Wind", (255, 212, 82), updraft_accel=-145.0, vfx_style="gravity_up"),
    _c(9, "tempest_downdraft", "TEMPEST DOWNDRAFT", "Fierce Sky Downdraft Pushes Birds Downward!", "Wind", (112, 168, 255), updraft_accel=145.0, vfx_style="gravity_down"),
    _c(10, "hurricane_jetstream", "HURRICANE JETSTREAM", "Blistering +220 East Gale Rockets Shots Far!", "Wind", (74, 246, 236), wind_accel=220.0, vfx_style="wind"),

    # 11–20: Extreme Weather, Physics & Cosmic Disasters
    _c(11, "gale_wall", "GALE WALL HEADWIND", "Relentless -195 Headwind — Lead Every Shot!", "Wind", (142, 178, 255), wind_accel=-195.0, vfx_style="wind"),
    _c(12, "turbulent_shear", "TURBULENT CROSSWINDS", "Shifting Wind Shear Swings East & West Live!", "Wind", (116, 224, 255), wind_gust_amp=185.0, wind_gust_freq=1.35, vfx_style="wind"),
    _c(13, "moon_zero_g", "ZERO-G MOONFIELD (0.60x)", "Ultra-Light Lunar Gravity for Giant Sky Arcs!", "Gravity", (214, 172, 255), gravity_mult=0.60, vfx_style="gravity_up"),
    _c(14, "singularity_crush", "SINGULARITY CRUSH (1.42x)", "Extreme Hyper-Gravity — Fast Brutal Drops!", "Gravity", (248, 62, 108), gravity_mult=1.42, vfx_style="gravity_down"),
    _c(15, "gravity_pulse", "GRAVITY PULSE WAVES", "Gravity Oscillates Between Floaty & Crushing!", "Gravity", (188, 96, 255), gravity_pulse_amp=0.34, gravity_pulse_freq=1.15, vfx_style="void"),
    _c(16, "rubber_fortress", "RUBBERIZED FORTRESS", "Super-Bouncy Castle Blocks Ricochet Wildly!", "Physics", (255, 132, 228), block_elasticity_bonus=0.58, vfx_style="prism"),
    _c(17, "glacial_ice", "GLACIAL ICE FLOOR", "Slippery Frozen Blocks Slide & Topple Easily!", "Frost", (134, 236, 255), block_friction_mult=0.22, frost_aura=True, vfx_style="snow"),
    _c(18, "meteor_shower", "COSMIC METEOR SHOWER", "Blazing Meteors Rain Down Every 5 Seconds!", "Cataclysm", (255, 124, 42), meteor_interval=5.2, vfx_style="meteor"),
    _c(19, "thunderstorm_skies", "THUNDERSTORM SKIES", "Sky Lightning Bolts Zap Fortress Peaks!", "Cataclysm", (255, 242, 92), lightning_interval=4.6, vfx_style="lightning"),
    _c(20, "tectonic_quake", "TECTONIC EARTHQUAKES", "Periodic Ground Tremors Rattle Tall Towers!", "Cataclysm", (236, 154, 72), quake_interval=5.5, vfx_style="quake"),

    # 21–30: Elemental Anomalies, Combat Modifiers & Slingshot Tuning
    _c(21, "acid_rain", "ACIDIC MIASMA RAIN", "Corrosive Green Rain Erodes Fortress Roofs!", "Hazard", (136, 255, 68), acid_rain=True, vfx_style="acid"),
    _c(22, "blood_moon", "BLOOD MOON FRENZY", "Bosses Enrage at 75% HP & +18% Foe HP (+50%G)!", "Wrath", (255, 48, 76), pig_hp_mult=1.18, pig_enrage_hp_ratio=0.75, combo_gold_mult=1.50, score_mult=1.35, vfx_style="blood_moon"),
    _c(23, "astral_vortex", "ASTRAL SINGULARITY PULL", "Cosmic Vortex Above Castle Curves Flight Paths!", "Void", (194, 82, 255), vortex_pull=175.0, vfx_style="void"),
    _c(24, "hyper_slingshot", "HYPER-CHARGE SLINGSHOT", "+20% Launch Velocity — Supersonic Power Shots!", "Slingshot", (255, 214, 58), launch_power_mult=1.20, vfx_style="prism"),
    _c(25, "nebula_drag", "DENSE NEBULA DRAG", "Thick Star-Fog Slows Launch (-12%) — Use Skills!", "Slingshot", (142, 134, 218), launch_power_mult=0.88, skill_dmg_mult=1.15, vfx_style="void"),
    _c(26, "obsidian_bulwark", "OBSIDIAN BULWARK (+24%)", "Reinforced +24% Castle Armor — Smash Weakpoints!", "Fortress", (166, 132, 212), block_hp_mult=1.24, score_mult=1.25, vfx_style="shield"),
    _c(27, "brittle_siege", "BRITTLE CRYSTAL SIEGE", "Fragile Walls (-20% HP), Tough Armored Pigs (+22%)!", "Fortress", (128, 224, 255), block_hp_mult=0.80, pig_hp_mult=1.22, vfx_style="snow"),
    _c(28, "arcane_surge", "ARCANE MANA SURGE", "All Bird Skills & Explosions Deal +35% Damage!", "Magic", (118, 248, 226), skill_dmg_mult=1.35, tnt_mult=1.20, vfx_style="prism"),
    _c(29, "antimagic_haze", "ANTI-MAGIC HAZE", "Skills -18% Power, Direct Bird Hits +38% Damage!", "Magic", (242, 68, 92), skill_dmg_mult=0.82, bird_dmg_mult=1.38, vfx_style="blood_moon"),
    _c(30, "glass_cannon", "GLASS CANNON BLITZ", "Direct Hits +30% & Explosions +28% — Pure Chaos!", "Combat", (255, 168, 62), bird_dmg_mult=1.30, tnt_mult=1.28, vfx_style="embers"),

    # 31–40: Siege Modifiers, Treasures & Combo Challenges
    _c(31, "triple_pylons", "TRIPLE PYLON CITADEL", "3 Glowing Shield Pylons Protect Enemies!", "Fortress", (86, 252, 232), shield_pylons=3, score_mult=1.30, vfx_style="shield"),
    _c(32, "pyro_kegstorm", "PYROCLASTIC KEGSTORM", "Extra Volatile TNT Crates & +45% Blast Radius!", "Explosive", (255, 98, 36), tnt_mult=1.45, extra_tnt=2, vfx_style="embers"),
    _c(33, "permafrost_chill", "PERMAFROST CHILL", "Bitter Frost Makes Impacts +20% Sharper on Walls!", "Frost", (156, 244, 255), frost_aura=True, bird_dmg_mult=1.20, block_friction_mult=0.45, vfx_style="snow"),
    _c(34, "emerald_raid", "GOLDEN TREASURE RAID", "2.0x Combo Gold Bonus & +40% Victory Score!", "Treasure", (96, 255, 174), combo_gold_mult=2.0, score_mult=1.40, vfx_style="gold"),
    _c(35, "ironclad_legion", "IRONCLAD BOAR LEGION", "Enemies Fortify with +26% HP (+30% Bonus Gold)!", "Wrath", (214, 172, 118), pig_hp_mult=1.26, combo_gold_mult=1.30, score_mult=1.25, vfx_style="shield"),
    _c(36, "shatterpoint", "SHATTERPOINT PROTOCOL", "Direct Bird Impacts Shred Structures (+42% Dmg)!", "Combat", (255, 224, 96), bird_dmg_mult=1.42, vfx_style="prism"),
    _c(37, "twin_crosswind", "TWIN-GUST CROSSWIND", "East Tailwind (+115) + Rising Updraft (-95)!", "Wind", (98, 242, 212), wind_accel=115.0, updraft_accel=-95.0, vfx_style="wind"),
    _c(38, "abyssal_eclipse", "ABYSSAL ECLIPSE", "Dark Sky: +18% Foe HP, +28% Skills & +45% Score!", "Void", (184, 72, 255), pig_hp_mult=1.18, skill_dmg_mult=1.28, score_mult=1.45, vfx_style="void"),
    _c(39, "supernova_overdrive", "SUPERNOVA OVERDRIVE", "+16% Launch, +28% Explosions & 1.18x Gravity!", "Cosmic", (255, 196, 56), launch_power_mult=1.16, tnt_mult=1.28, gravity_mult=1.18, vfx_style="embers"),
    _c(40, "blight_fog", "CURSED BLIGHT FOG", "Weakened Foes (-15% HP), Thickened Walls (+20%)!", "Hazard", (148, 232, 72), pig_hp_mult=0.85, block_hp_mult=1.20, vfx_style="acid"),

    # 41–50: Master & Dual-Anomaly Gauntlet Challenges
    _c(41, "chain_reaction", "CHAIN REACTION HAVEN", "Bouncy Blocks + Extra TNT + Big Blasts!", "Explosive", (255, 152, 72), block_elasticity_bonus=0.45, tnt_mult=1.35, extra_tnt=2, vfx_style="embers"),
    _c(42, "skyward_gale", "SKYWARD GALE & LOW-G", "Low Gravity (0.80x) + Updraft (-90) Trick Shots!", "Wind", (152, 236, 255), gravity_mult=0.80, updraft_accel=-90.0, vfx_style="gravity_up"),
    _c(43, "titan_hammer", "TITAN HAMMER FALL", "1.30x Gravity + Downdraft (+95) Meteor Plunges!", "Gravity", (255, 108, 72), gravity_mult=1.30, updraft_accel=95.0, bird_dmg_mult=1.18, vfx_style="gravity_down"),
    _c(44, "valkyrie_rush", "VALKYRIE TAILWIND RUSH", "Fast +175 Tailwind, +14% Launch & +25% Impact!", "Combat", (108, 224, 255), wind_accel=175.0, launch_power_mult=1.14, bird_dmg_mult=1.25, vfx_style="wind"),
    _c(45, "frostbite_headwind", "FROSTBITE HEADWIND", "Freezing -160 Headwind + Slippery Ice Towers!", "Frost", (118, 212, 255), wind_accel=-160.0, block_friction_mult=0.28, frost_aura=True, vfx_style="snow"),
    _c(46, "volcanic_updraft", "VOLCANIC UPDRAFT", "Thermal Lift (-115) + Falling Volcanic Meteors!", "Cataclysm", (255, 112, 46), updraft_accel=-115.0, meteor_interval=5.8, vfx_style="meteor"),
    _c(47, "plasma_storm", "PLASMA STORMFRONT", "Gusty Winds + Sky Lightning + 22% Skill Surge!", "Cataclysm", (162, 226, 255), wind_gust_amp=145.0, wind_gust_freq=1.2, lightning_interval=4.8, skill_dmg_mult=1.22, vfx_style="lightning"),
    _c(48, "royal_treasury", "ROYAL TREASURY SIEGE", "Shield Pylon & +20% Walls — +65% Gold & Score!", "Treasure", GOLD, shield_pylons=1, block_hp_mult=1.20, combo_gold_mult=1.65, score_mult=1.65, vfx_style="gold"),
    _c(49, "chaos_rift", "CHAOS RIFT ANOMALY", "Gravity Pulse + Astral Vortex + 32% Skill Fury!", "Void", (226, 98, 255), gravity_pulse_amp=0.28, gravity_pulse_freq=1.3, vortex_pull=135.0, skill_dmg_mult=1.32, combo_gold_mult=1.40, vfx_style="void"),
    _c(50, "apocalypse_gauntlet", "APOCALYPSE GAUNTLET", "1.26x Gravity, Meteors, Early Enrage & 2x Gold!", "Cataclysm", (255, 58, 72), gravity_mult=1.26, meteor_interval=5.0, pig_enrage_hp_ratio=0.72, combo_gold_mult=2.0, score_mult=1.60, vfx_style="blood_moon"),
]

assert len(BATTLEFIELD_CHALLENGES) == 50, f"Expected 50 challenges, got {len(BATTLEFIELD_CHALLENGES)}"

CHALLENGE_BY_KEY: dict[str, dict] = {c["key"]: c for c in BATTLEFIELD_CHALLENGES}
assert len(CHALLENGE_BY_KEY) == 50, "Duplicate challenge key detected!"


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
            # 1-bird squad can't have an unused bird on win -> adapt to Speed Clear!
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
