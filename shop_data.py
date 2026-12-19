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
GACHA_PITY_MAX: int = 250              # 250 pulls = GUARANTEED 1 Collab Bird Selector Card (CHOICE, not random!)


STAR_EMERALD_BONUS: int = 5  # +5 Emeralds per Star earned (both Campaign & Endless!)
BOSS_RAID_GOLD_REWARD: int = 5000      # 5,000 Gold per Boss defeated in Boss Raid!
BOSS_RAID_EMERALD_REWARD: int = 100    # 100 Emeralds per Boss defeated in Boss Raid!


def compute_level_clear_rewards(
    level_num: int,
    stars: int,
    is_endless: bool = False,
    *,
    is_boss: bool = False,
    is_miniboss: bool = False,
) -> tuple[int, int]:
    """Return (gold, emeralds) awarded on stage clear (EXCLUDING Boss Kill + Chest loot, INCLUDING Star Emerald Bonus):
    - Normal Campaign wave: 500–1,000 Gold + 5 Emeralds + (5 Emeralds x Stars)!
    - Normal Endless wave:  200–300 Gold + 0 Emeralds + (5 Emeralds x Stars)!
    - Boss / Mini-Boss stages: Boss Kill + Boss Chest pay the exact Boss Gold & Emerald bounty; clear adds (5 Emeralds x Stars)!"""
    lv = max(1, int(level_num))
    st = max(1, min(3, int(stars)))
    star_emeralds = st * STAR_EMERALD_BONUS
    if is_boss or is_miniboss:
        return 0, int(star_emeralds)
    if is_endless:
        # Smooth 200 -> 300 Gold per Endless wave, 0 base wave Emeralds + 5 Emeralds per Star
        gold = min(300, 200 + ((lv - 1) * 100) // 49)
        emeralds = star_emeralds
    else:
        # Smooth 500 -> 1,000 Gold per Campaign wave, 5 base wave Emeralds + 5 Emeralds per Star
        gold = min(1000, 500 + ((lv - 1) * 500) // 99)
        emeralds = 5 + star_emeralds
    return int(gold), int(emeralds)


def compute_boss_kill_rewards(level_num: int, is_colossal_boss: bool, is_endless: bool = False) -> tuple[int, int]:
    """Immediate (gold, emeralds) dropped on Boss/Mini-Boss kill (40% of total Boss bounty; Chest holds the other 60%).
    Combined Kill + Chest EXACT totals:
    - Campaign Mini-Boss: 2,500 Gold + 50 Emeralds
    - Campaign Main Boss: 5,000 Gold + 100 Emeralds
    - Endless Mini-Boss:  1,500 Gold + 5 Emeralds
    - Endless Main Boss:  3,000 Gold + 10 Emeralds"""
    if is_endless:
        if is_colossal_boss:
            return 1200, 4
        return 600, 2
    if is_colossal_boss:
        return 2000, 40
    return 1000, 20


def compute_boss_chest_rewards(level_num: int, is_colossal_boss: bool, is_endless: bool = False) -> tuple[int, int]:
    """Return (gold, emeralds) inside a Mini-Boss or Colossal Boss Chest (60% of total Boss bounty)."""
    if is_endless:
        if is_colossal_boss:
            return 1800, 6
        return 900, 3
    if is_colossal_boss:
        return 3000, 60
    return 1500, 30


# ======================================================================
# 14 TACTICAL POTIONS (11 PLAYER BUFFS + 3 ENEMY DEBUFFS — BUYABLE WITH GOLD!)
# ======================================================================

POTIONS: list[dict] = [
    # --- PAGE 1: CORE PLAYER BUFFS ---
    {
        "key": "fury_elixir",
        "name": "Fury Elixir",
        "kind": "BUFF",
        "hotkey": "1",
        "price": 450,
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
        "price": 400,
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
        "price": 650,
        "color": (72, 212, 255),
        "glow": (176, 248, 255),
        "short": "+2 Extra Birds",
        "hotbar": "+2 Birds",
        "desc": "Instantly summons +2 powerful reinforcement birds directly into your slingshot queue!",
    },
    {
        "key": "skill_overdrive",
        "name": "Skill Overdrive Brew",
        "kind": "BUFF",
        "hotkey": "4",
        "price": 600,
        "color": (168, 72, 255),
        "glow": (232, 174, 255),
        "short": "+75% Skill DMG",
        "hotbar": "+75% Skill",
        "desc": "Overcharges ALL bird Special Abilities & Ultimates to deal +75% devastation this battle!",
    },
    {
        "key": "boss_slayer",
        "name": "Boss Slayer Elixir",
        "kind": "BUFF",
        "hotkey": "5",
        "price": 750,
        "color": (255, 42, 86),
        "glow": (255, 158, 132),
        "short": "+60% Boss DMG",
        "hotbar": "+60% Boss",
        "desc": "Forged for Boss Raids! Grants +60% bonus damage & armor-piercing strikes vs ALL Bosses!",
    },
    {
        "key": "crit_surge",
        "name": "Crit Surge Vial",
        "kind": "BUFF",
        "hotkey": "6",
        "price": 550,
        "color": (255, 224, 52),
        "glow": (255, 252, 186),
        "short": "+50% Crit Impact",
        "hotbar": "+50% Crit",
        "desc": "Charges birds with volatile lightning — every impact deals +50% critical shockwave damage!",
    },
    {
        "key": "union_elixir",
        "name": "Spirit-Devil Elixir",
        "kind": "BUFF",
        "hotkey": "7",
        "price": 800,
        "color": (192, 56, 255),
        "glow": (88, 255, 188),
        "short": "Spirit Dive / Union",
        "hotbar": "Dive/Union",
        "desc": "REQUIRED to awaken Spirit Dive (Yuno, Noelle) or Devil Union (Asta, Yami)! Consumed on transformation.",
    },
    # --- PAGE 2: ADVANCED PLAYER BUFFS + ENEMY DEBUFFS ---
    {
        "key": "colossus_brew",
        "name": "Colossus Titan Brew",
        "kind": "BUFF",
        "hotkey": "1",
        "price": 620,
        "color": (255, 118, 36),
        "glow": (255, 214, 128),
        "short": "+45% Force & Mass",
        "hotbar": "+45% Force",
        "desc": "Infuses every bird with colossal weight (+45% impact force & +40% explosion power)!",
    },
    {
        "key": "feather_tonic",
        "name": "Celestial Feather Tonic",
        "kind": "BUFF",
        "hotkey": "2",
        "price": 480,
        "color": (118, 248, 214),
        "glow": (222, 255, 246),
        "short": "Low-G Soaring Arc",
        "hotbar": "Low-G Arc",
        "desc": "Grants anti-gravity flight (-26% gravity pull) so your birds soar straight into high Boss targets!",
    },
    {
        "key": "shield_breaker",
        "name": "Shield Breaker Serum",
        "kind": "BUFF",
        "hotkey": "3",
        "price": 700,
        "color": (64, 182, 255),
        "glow": (188, 238, 255),
        "short": "Shatter Shields",
        "hotbar": "Break Shld",
        "desc": "Instantly shatters ALL Boss & Pylon shields and grants +35% armor-piercing damage!",
    },
    {
        "key": "combo_frenzy",
        "name": "Golden Frenzy Elixir",
        "kind": "BUFF",
        "hotkey": "4",
        "price": 580,
        "color": (255, 182, 24),
        "glow": (255, 246, 168),
        "short": "2x Combo & Blast",
        "hotbar": "2x Combo",
        "desc": "Doubles Destruction Combo scaling and expands all blast & shockwave radii by +35%!",
    },
    # --- ENEMY DEBUFFS ---
    {
        "key": "armor_shatter",
        "name": "Armor Shatter Brew",
        "kind": "DEBUFF",
        "hotkey": "5",
        "price": 520,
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
        "hotkey": "6",
        "price": 580,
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
        "hotkey": "7",
        "price": 490,
        "color": (92, 232, 255),
        "glow": (214, 252, 255),
        "short": "Freeze & Brittle",
        "hotbar": "Freeze -35%",
        "desc": "Flash-freezes ALL enemies in deep frost & chills castle walls brittle (+35% shatter damage)!",
    },
]


def _build_200_potions() -> None:
    """Expand POTIONS to EXACTLY 100 Player Buff Potions + 100 Enemy Debuff Potions (200 total)!"""
    tier_specs = [
        ("Common",    0.18, 420,  (176, 186, 202), (224, 232, 244)),
        ("Rare",      0.34, 680,  (76, 178, 255),  (178, 232, 255)),
        ("Epic",      0.52, 1050, (68, 232, 128),  (182, 255, 206)),
        ("Exotic",    0.72, 1650, (196, 86, 255),  (238, 178, 255)),
        ("Legendary", 0.96, 2600, (255, 208, 52),  (255, 248, 176)),
    ]

    # 89 Unique Buff Potions (11 signature + 89 = 100 Buff Potions!)
    buff_prefixes = [
        "Solar", "Astral", "Valkyrie", "Dragon", "Thunder", "Phoenix", "Titan", "Nova",
        "Zephyr", "Aegis", "Starlight", "Eclipse", "Crimson", "Emerald", "Obsidian", "Celestial",
        "Imperial", "Sovereign", "Hyperion", "Omega",
    ]
    buff_archetypes = [
        ("Might Elixir",      "bird_dmg",     (255, 88, 62),  (255, 204, 118)),
        ("Arcane Surge",      "skill_dmg",    (176, 78, 255), (236, 184, 255)),
        ("Bossbane Vial",     "boss_dmg",     (255, 48, 92),  (255, 168, 152)),
        ("Sling Draught",     "sling_power",  (255, 198, 56), (255, 246, 172)),
        ("Shockwave Tonic",   "blast_radius", (72, 218, 255), (192, 248, 255)),
        ("Piercer Serum",     "armor_pierce", (92, 238, 196), (206, 255, 238)),
        ("Frenzy Nectar",     "combo_mult",   (255, 162, 38), (255, 236, 148)),
        ("Colossus Brew",     "force_mult",   (238, 112, 48), (255, 212, 138)),
        ("Windwalker Oil",    "low_grav",     (124, 246, 224),(222, 255, 248)),
        ("Reinforce Flask",   "extra_bird",   (86, 196, 255), (202, 240, 255)),
    ]
    cur_buffs = sum(1 for p in POTIONS if p["kind"] == "BUFF")
    bi = 0
    while cur_buffs < 100:
        tier_i = min(4, (bi * 5) // 89)
        t_name, t_str, base_p, _, _ = tier_specs[tier_i]
        pref = buff_prefixes[bi % len(buff_prefixes)]
        arch_name, eff_k, col_c, glow_c = buff_archetypes[(bi // len(buff_prefixes) + bi * 3) % len(buff_archetypes)]
        num_tag = bi + 12
        price = int(round((base_p + (bi % 7) * 45) / 10.0) * 10)
        pct = int(round((18 + t_str * 88) + (bi % 5) * 4))
        if eff_k == "bird_dmg":
            short_s = f"+{pct}% Bird DMG"
            desc_s = f"[{t_name}] Empowers all birds with +{pct}% attack damage for this battle!"
            eff = {"bird_dmg": 1.0 + pct / 100.0}
        elif eff_k == "skill_dmg":
            short_s = f"+{pct + 10}% Skill DMG"
            desc_s = f"[{t_name}] Supercharges all bird special skills by +{pct + 10}% damage!"
            eff = {"skill_dmg": 1.0 + (pct + 10) / 100.0}
        elif eff_k == "boss_dmg":
            short_s = f"+{pct + 15}% Boss DMG"
            desc_s = f"[{t_name}] Deals +{pct + 15}% bonus damage & armor pierce against Bosses!"
            eff = {"boss_dmg": 1.0 + (pct + 15) / 100.0}
        elif eff_k == "sling_power":
            sp = min(55, 14 + tier_i * 9 + (bi % 4) * 2)
            short_s = f"+{sp}% Sling Pwr"
            desc_s = f"[{t_name}] Boosts slingshot launch power by +{sp}% & impact velocity!"
            eff = {"sling_power": 1.0 + sp / 100.0}
        elif eff_k == "blast_radius":
            br = min(65, 16 + tier_i * 10 + (bi % 4) * 2)
            short_s = f"+{br}% Blast AoE"
            desc_s = f"[{t_name}] Expands all explosions & shockwaves by +{br}% radius & +{pct // 2}% DMG!"
            eff = {"blast_radius": 1.0 + br / 100.0, "bird_dmg": 1.0 + (pct * 0.5) / 100.0}
        elif eff_k == "armor_pierce":
            ap = min(45, 12 + tier_i * 7 + (bi % 3) * 2)
            short_s = f"+{ap}% Armor Pierce"
            desc_s = f"[{t_name}] Strips Boss/Pylon armor by {ap}% & adds +{pct // 2}% piercing DMG!"
            eff = {"armor_pierce": ap / 100.0, "bird_dmg": 1.0 + (pct * 0.5) / 100.0}
        elif eff_k == "combo_mult":
            short_s = f"+{pct}% Combo Pwr"
            desc_s = f"[{t_name}] Amplifies Destruction Combos & grants +{pct // 2}% impact force!"
            eff = {"combo_mult": 1.0 + pct / 100.0, "force_mult": 1.0 + (pct * 0.5) / 100.0}
        elif eff_k == "force_mult":
            short_s = f"+{pct}% Smash Force"
            desc_s = f"[{t_name}] Infuses birds with +{pct}% heavy knockback & crushing mass!"
            eff = {"force_mult": 1.0 + pct / 100.0, "bird_dmg": 1.0 + (pct * 0.45) / 100.0}
        elif eff_k == "low_grav":
            lg = min(38, 12 + tier_i * 6)
            short_s = f"-{lg}% Gravity Arc"
            desc_s = f"[{t_name}] Cuts gravity pull by -{lg}% for soaring long-range precision strikes!"
            eff = {"gravity_mult": max(0.58, 1.0 - lg / 100.0)}
        else:
            eb = 1 if tier_i < 2 else (2 if tier_i < 4 else 3)
            short_s = f"+{eb} Bonus Bird" + ("s" if eb > 1 else "")
            desc_s = f"[{t_name}] Summons +{eb} reinforcement bird{'s' if eb > 1 else ''} straight into your slingshot!"
            eff = {"extra_birds": eb}
        POTIONS.append({
            "key": f"buff_{num_tag:03d}",
            "name": f"{pref} {arch_name} #{num_tag}",
            "kind": "BUFF",
            "tier": t_name,
            "hotkey": str((cur_buffs % 7) + 1),
            "price": price,
            "color": col_c,
            "glow": glow_c,
            "short": short_s,
            "hotbar": short_s[:11],
            "desc": desc_s,
            "effect": eff,
        })
        cur_buffs += 1
        bi += 1

    # 97 Unique Debuff Potions (3 signature + 97 = 100 Debuff Potions!)
    debuff_prefixes = [
        "Venom", "Blight", "Abyssal", "Plague", "Frostbite", "Cursed", "Ruin", "Corrosive",
        "Wither", "Shadow", "Hexed", "Brimstone", "Decay", "Shatter", "Doom", "Malice",
        "Necro", "Acidic", "Void", "Dread",
    ]
    debuff_archetypes = [
        ("Armor Melt",       "wall_cut",   (255, 126, 38), (255, 216, 128)),
        ("Plague Flask",     "pig_cut",    (132, 242, 58), (206, 255, 132)),
        ("Boss Hex",         "boss_cut",   (218, 52, 132), (255, 152, 208)),
        ("Cryo Freeze",      "frost_hex",  (86, 228, 255), (212, 252, 255)),
        ("Vulnerability",    "enemy_vuln", (182, 68, 255), (238, 168, 255)),
        ("Shield Rend",      "shield_cut", (62, 186, 255), (186, 238, 255)),
        ("Acid Deluge",      "acid_hex",   (112, 255, 76), (212, 255, 158)),
        ("Carapace Crack",   "boss_armor", (255, 92, 68),  (255, 198, 152)),
    ]
    cur_debuffs = sum(1 for p in POTIONS if p["kind"] == "DEBUFF")
    di = 0
    while cur_debuffs < 100:
        tier_i = min(4, (di * 5) // 97)
        t_name, t_str, base_p, _, _ = tier_specs[tier_i]
        pref = debuff_prefixes[di % len(debuff_prefixes)]
        arch_name, eff_k, col_c, glow_c = debuff_archetypes[(di // len(debuff_prefixes) + di * 3) % len(debuff_archetypes)]
        num_tag = di + 4
        price = int(round((base_p + (di % 7) * 45) / 10.0) * 10)
        if eff_k == "wall_cut":
            wc = min(65, 18 + tier_i * 10 + (di % 4) * 2)
            short_s = f"-{wc}% Wall HP"
            desc_s = f"[{t_name}] Corrodes all enemy walls for -{wc}% HP & cracks fortress armor!"
            eff = {"wall_hp_cut": wc / 100.0}
        elif eff_k == "pig_cut":
            pc = min(50, 14 + tier_i * 8 + (di % 3) * 2)
            bc = max(5, pc // 3)
            short_s = f"-{pc}% Pig/-{bc}% Boss"
            desc_s = f"[{t_name}] Poisons enemies (-{pc}% pig / -{bc}% boss HP) & applies acid burn!"
            eff = {"pig_hp_cut": pc / 100.0, "boss_hp_cut": bc / 100.0, "acid_sec": 2.4}
        elif eff_k == "boss_cut":
            bc = min(22, 6 + tier_i * 4 + (di % 2))
            short_s = f"-{bc}% Boss HP"
            desc_s = f"[{t_name}] Drains -{bc}% of Boss max HP & curses Boss with +35% vulnerability!"
            eff = {"boss_hp_cut": bc / 100.0, "enemy_vuln": True}
        elif eff_k == "frost_hex":
            fs = round(3.0 + tier_i * 1.4, 1)
            short_s = f"Freeze {fs:.0f}s"
            desc_s = f"[{t_name}] Flash-freezes enemies for {fs:.1f}s & turns walls brittle (+35% shatter)!"
            eff = {"frost_sec": fs, "brittle_walls": True}
        elif eff_k == "enemy_vuln":
            ev = 25 + tier_i * 12
            short_s = f"Foes +{ev}% DMG"
            desc_s = f"[{t_name}] Marks ALL Pigs & Bosses to take +{ev}% extra damage from every hit!"
            eff = {"enemy_vuln": True, "boss_dmg": 1.0 + ev / 100.0}
        elif eff_k == "shield_cut":
            ap = min(35, 10 + tier_i * 6)
            short_s = f"Break & -{ap}% Arm"
            desc_s = f"[{t_name}] Shatters Pylon/Boss shields & strips {ap}% Boss carapace durability!"
            eff = {"shield_break": True, "armor_pierce": ap / 100.0}
        elif eff_k == "acid_hex":
            wc = min(42, 12 + tier_i * 7)
            short_s = f"Acid -{wc}% Wall"
            desc_s = f"[{t_name}] Acid rain melts -{wc}% wall HP & poisons every enemy with venom!"
            eff = {"wall_hp_cut": wc / 100.0, "acid_sec": 3.2, "enemy_vuln": True}
        else:
            ap = min(40, 12 + tier_i * 7)
            bc = min(16, 4 + tier_i * 3)
            short_s = f"-{ap}% Boss Arm"
            desc_s = f"[{t_name}] Fractures Boss armor by {ap}% & inflicts -{bc}% instant Boss HP burn!"
            eff = {"armor_pierce": ap / 100.0, "boss_hp_cut": bc / 100.0}
        POTIONS.append({
            "key": f"debuff_{num_tag:03d}",
            "name": f"{pref} {arch_name} #{num_tag}",
            "kind": "DEBUFF",
            "tier": t_name,
            "hotkey": str((cur_debuffs % 7) + 1),
            "price": price,
            "color": col_c,
            "glow": glow_c,
            "short": short_s,
            "hotbar": short_s[:11],
            "desc": desc_s,
            "effect": eff,
        })
        cur_debuffs += 1
        di += 1

    for p in POTIONS:
        p.setdefault("tier", "Epic" if p["price"] >= 600 else "Rare")


_build_200_potions()

BUFF_POTIONS: list[dict] = [p for p in POTIONS if p["kind"] == "BUFF"]
DEBUFF_POTIONS: list[dict] = [p for p in POTIONS if p["kind"] == "DEBUFF"]
assert len(BUFF_POTIONS) == 100, f"Expected 100 Buff Potions, got {len(BUFF_POTIONS)}"
assert len(DEBUFF_POTIONS) == 100, f"Expected 100 Debuff Potions, got {len(DEBUFF_POTIONS)}"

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


def roll_gacha_card_pull(rng: random.Random | None = None, *, guaranteed_collab: bool = False) -> dict:
    """Generate a single surprising Mystery Card Pull payload (Gold, Emeralds, Buff/Debuff Potions, or 0.5% Collab Selector Card!)."""
    rr = rng or random
    seg_idx = 0 if guaranteed_collab else roll_emerald_wheel(rr)
    seg = WHEEL_SEGMENTS[seg_idx]
    rtype = seg["reward_type"]
    if rtype in ("collab_char", "limited_char"):
        return {
            "reward_type": "collab_selector",
            "rarity": "MYTHIC",
            "title": "COLLAB SELECTOR!",
            "sub": "PICK ANY COLLAB BIRD!",
            "amount": 1,
            "potion_key": None,
            "color": (255, 206, 52),
            "glow": (255, 118, 244),
            "revealed": False,
            "flip_t": 0.0,
            "pity_triggered": guaranteed_collab,
        }
    if rtype == "buff_potion":
        pot = rr.choice(BUFF_POTIONS)
        return {
            "reward_type": "buff_potion",
            "rarity": pot.get("tier", "Epic").upper(),
            "title": pot["name"][:18],
            "sub": f"BUFF • {pot['short']}",
            "amount": 1,
            "potion_key": pot["key"],
            "color": pot["color"],
            "glow": pot["glow"],
            "revealed": False,
            "flip_t": 0.0,
            "pity_triggered": False,
        }
    if rtype == "debuff_potion":
        pot = rr.choice(DEBUFF_POTIONS)
        return {
            "reward_type": "debuff_potion",
            "rarity": pot.get("tier", "Epic").upper(),
            "title": pot["name"][:18],
            "sub": f"HEX • {pot['short']}",
            "amount": 1,
            "potion_key": pot["key"],
            "color": pot["color"],
            "glow": pot["glow"],
            "revealed": False,
            "flip_t": 0.0,
            "pity_triggered": False,
        }
    if rtype == "emerald":
        amt = int(seg["amount"])
        return {
            "reward_type": "emerald",
            "rarity": "EPIC",
            "title": f"+{amt} EMERALDS",
            "sub": "Cosmic Gems!",
            "amount": amt,
            "potion_key": None,
            "color": (46, 224, 138),
            "glow": (148, 255, 198),
            "revealed": False,
            "flip_t": 0.0,
            "pity_triggered": False,
        }
    amt = int(seg["amount"])
    rar = "EXOTIC" if amt >= 2500 else ("EPIC" if amt >= 1000 else ("RARE" if amt >= 500 else "COMMON"))
    col = (255, 174, 42) if amt >= 2500 else ((188, 92, 232) if amt >= 1000 else ((76, 152, 248) if amt >= 500 else (112, 134, 168)))
    return {
        "reward_type": "gold",
        "rarity": rar,
        "title": f"+{amt:,} GOLD",
        "sub": seg["sub"],
        "amount": amt,
        "potion_key": None,
        "color": col,
        "glow": GOLD,
        "revealed": False,
        "flip_t": 0.0,
        "pity_triggered": False,
    }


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
