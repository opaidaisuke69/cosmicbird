"""100 Distinct Evil Colossal Boss & Mini-Boss Pig Designs for Cosmic Birds (Campaign 1–500 & Unlimited Endless)."""

from __future__ import annotations

import math
import pygame

from constants import GOLD, WHITE, fast_convert_alpha

_BOSS_ART_CACHE: dict[tuple, pygame.Surface] = {}
_BOSS_ART_CACHE_MAX = 240

# 10 Awakened Phase-2 Enraged Form Evolutions (1 unique apocalyptic evolution per faction + per-variant shifts!)
_FACTION_ENRAGE_FORMS: list[dict] = [
    {
        "form_name": "MOLTEN FORGE-TITAN",
        "enrage_style": "molten_forge",
        "aura": (255, 108, 22),
        "core": (255, 226, 98),
        "body": (34, 24, 28),
        "shade": (16, 10, 14),
        "snout": (62, 34, 30),
        "eye": (255, 232, 86),
        "vein": (255, 132, 34),
    },
    {
        "form_name": "SOLAR CATACLYSM DEMON",
        "enrage_style": "hellfire_wings",
        "aura": (255, 42, 18),
        "core": (255, 214, 62),
        "body": (24, 10, 14),
        "shade": (12, 4, 8),
        "snout": (56, 18, 18),
        "eye": (255, 238, 104),
        "vein": (255, 86, 20),
    },
    {
        "form_name": "ABSOLUTE-ZERO WRAITH",
        "enrage_style": "cryo_seraph",
        "aura": (42, 226, 255),
        "core": (224, 252, 255),
        "body": (18, 36, 58),
        "shade": (8, 18, 34),
        "snout": (34, 64, 96),
        "eye": (172, 252, 255),
        "vein": (92, 238, 255),
    },
    {
        "form_name": "TOXIC BLIGHT LEVIATHAN",
        "enrage_style": "plague_spines",
        "aura": (144, 255, 38),
        "core": (232, 255, 134),
        "body": (24, 42, 18),
        "shade": (10, 22, 10),
        "snout": (46, 76, 30),
        "eye": (208, 255, 58),
        "vein": (132, 255, 48),
    },
    {
        "form_name": "RAIJIN OVERDRIVE GOD",
        "enrage_style": "storm_raijin",
        "aura": (126, 188, 255),
        "core": (255, 236, 92),
        "body": (22, 26, 48),
        "shade": (10, 12, 28),
        "snout": (44, 52, 84),
        "eye": (255, 238, 84),
        "vein": (118, 224, 255),
    },
    {
        "form_name": "BLOOD-ECLIPSE PHARAOH",
        "enrage_style": "eclipse_pharaoh",
        "aura": (255, 62, 46),
        "core": (255, 214, 72),
        "body": (36, 24, 18),
        "shade": (18, 10, 8),
        "snout": (68, 44, 26),
        "eye": (255, 196, 48),
        "vein": (255, 168, 38),
    },
    {
        "form_name": "ABYSSAL MAELSTROM",
        "enrage_style": "abyss_kraken",
        "aura": (24, 236, 224),
        "core": (255, 62, 104),
        "body": (14, 34, 44),
        "shade": (6, 16, 26),
        "snout": (28, 58, 72),
        "eye": (255, 68, 112),
        "vein": (48, 246, 232),
    },
    {
        "form_name": "CRIMSON APOCALYPSE",
        "enrage_style": "blood_archfiend",
        "aura": (255, 22, 56),
        "core": (255, 178, 86),
        "body": (26, 8, 16),
        "shade": (12, 4, 8),
        "snout": (58, 16, 28),
        "eye": (255, 42, 62),
        "vein": (255, 48, 74),
    },
    {
        "form_name": "PARADOX TIME-REAPER",
        "enrage_style": "chrono_shatter",
        "aura": (96, 178, 255),
        "core": (255, 226, 108),
        "body": (22, 24, 54),
        "shade": (10, 12, 30),
        "snout": (46, 52, 92),
        "eye": (255, 232, 112),
        "vein": (112, 236, 255),
    },
    {
        "form_name": "SINGULARITY HORROR",
        "enrage_style": "void_singularity",
        "aura": (208, 46, 255),
        "core": (255, 92, 198),
        "body": (18, 8, 36),
        "shade": (8, 4, 18),
        "snout": (44, 20, 72),
        "eye": (255, 76, 192),
        "vein": (224, 82, 255),
    },
]

# 10 Sinister Evil Factions — dark, menacing warlord palettes (NO cute or pastel tones!)
_FACTIONS: list[dict] = [
    {
        "theme": "fortress",
        "aura_color": (255, 92, 36),
        "accent_color": (196, 208, 224),
        "body_color": (82, 114, 58),
        "body_shade": (44, 68, 30),
        "snout_color": (106, 138, 72),
        "outline": (18, 24, 16),
        "eye_color": (255, 84, 24),
    },
    {
        "theme": "volcano",
        "aura_color": (255, 62, 22),
        "accent_color": (255, 192, 48),
        "body_color": (56, 32, 36),
        "body_shade": (28, 14, 18),
        "snout_color": (96, 44, 38),
        "outline": (16, 6, 10),
        "eye_color": (255, 208, 42),
    },
    {
        "theme": "frost",
        "aura_color": (72, 218, 255),
        "accent_color": (204, 244, 255),
        "body_color": (62, 112, 142),
        "body_shade": (32, 62, 92),
        "snout_color": (92, 152, 184),
        "outline": (14, 28, 48),
        "eye_color": (142, 252, 255),
    },
    {
        "theme": "meadow",
        "aura_color": (132, 248, 36),
        "accent_color": (212, 255, 92),
        "body_color": (66, 118, 44),
        "body_shade": (34, 68, 22),
        "snout_color": (96, 154, 58),
        "outline": (14, 32, 12),
        "eye_color": (194, 255, 42),
    },
    {
        "theme": "sunset",
        "aura_color": (96, 196, 255),
        "accent_color": (255, 212, 64),
        "body_color": (64, 96, 78),
        "body_shade": (34, 54, 48),
        "snout_color": (94, 134, 108),
        "outline": (16, 26, 24),
        "eye_color": (118, 246, 255),
    },
    {
        "theme": "sunset",
        "aura_color": (244, 178, 36),
        "accent_color": (216, 46, 54),
        "body_color": (96, 106, 56),
        "body_shade": (54, 62, 28),
        "snout_color": (128, 138, 76),
        "outline": (24, 26, 14),
        "eye_color": (255, 58, 46),
    },
    {
        "theme": "frost",
        "aura_color": (32, 218, 212),
        "accent_color": (248, 72, 92),
        "body_color": (38, 92, 96),
        "body_shade": (18, 52, 62),
        "snout_color": (62, 128, 128),
        "outline": (10, 26, 32),
        "eye_color": (255, 76, 98),
    },
    {
        "theme": "volcano",
        "aura_color": (244, 26, 52),
        "accent_color": (255, 96, 62),
        "body_color": (44, 22, 34),
        "body_shade": (20, 8, 18),
        "snout_color": (84, 36, 52),
        "outline": (12, 4, 10),
        "eye_color": (255, 34, 52),
    },
    {
        "theme": "royal",
        "aura_color": (104, 168, 255),
        "accent_color": (255, 206, 72),
        "body_color": (54, 72, 124),
        "body_shade": (28, 38, 76),
        "snout_color": (82, 106, 164),
        "outline": (14, 20, 44),
        "eye_color": (255, 226, 86),
    },
    {
        "theme": "royal",
        "aura_color": (184, 58, 255),
        "accent_color": (255, 76, 148),
        "body_color": (46, 26, 76),
        "body_shade": (22, 10, 42),
        "snout_color": (78, 48, 118),
        "outline": (12, 6, 26),
        "eye_color": (255, 62, 168),
    },
]

# 100 Unique Menacing Evil Boss Names, Mini-Boss Names, and Dread Titles!
_BOSS_ROSTER_100: list[tuple[str, str, str]] = [
    # 0–9: Ironclad Dreadnought Legion
    ("Ironclad Butcher", "Ironclad Captain", "Dreadnought Siege Executioner"),
    ("Skullcrusher Juggernaut", "Skullcrusher Brute", "Breaker of Iron Gates"),
    ("Blacksteel Tyrant", "Blacksteel Warden", "Warden of the Blood Foundry"),
    ("Siegebreaker Gorehorn", "Gorehorn Raider", "Ram of Ten Thousand Walls"),
    ("Dreadforge Colossus", "Dreadforge Enforcer", "Anvil of Ruined Citadels"),
    ("Chainripper Warlord", "Chainripper Guard", "Master of Rusted Chains"),
    ("Warhammer Grimtusk", "Grimtusk Sergeant", "Crusher of Fallen Heroes"),
    ("Brimiron Executioner", "Brimiron Stalker", "Lord of the Guillotine"),
    ("Bloodbolt Ravager", "Bloodbolt Sentry", "Harbinger of Iron Storms"),
    ("Fortress Devourer", "Bastion Crusher", "Supreme Ironclad Overlord"),
    # 10–19: Infernal Magma Demons
    ("Crimson Magma Overlord", "Magma Champion", "Lord of the Volcanic Core"),
    ("Cindermaw Hellboar", "Cindermaw Grunt", "Consumer of Scorched Realms"),
    ("Ashen Skull-Burner", "Ashen Ravager", "Incinerator of Kingdoms"),
    ("Molten Spine-Ripper", "Molten Mauler", "Forge-Fiend of the Caldera"),
    ("Sulfur Horn-Demon", "Sulfur Brute", "Bringer of Boiling Ash"),
    ("Pyroclasm Destroyer", "Pyroclasm Hound", "Eruption Incarnate"),
    ("Scorchfang Tyrant", "Scorchfang Killer", "Ruler of the Lava Pit"),
    ("Obsidian Ash-King", "Ash-King Knight", "Sovereign of Charred Bones"),
    ("Hellfire Crucible", "Crucible Burner", "Avatar of Eternal Flame"),
    ("Inferno Cataclysm", "Inferno Warden", "Supreme Magma Archdemon"),
    # 20–29: Abyssal Frost Liches
    ("Glacial Frost Emperor", "Frostbite Warden", "Sovereign of Eternal Ice"),
    ("Permafrost Lich-Boar", "Permafrost Stalker", "Necromancer of Frozen Wastes"),
    ("Rimefang Bone-Chiller", "Rimefang Hunter", "Reaper of the Blizzard"),
    ("Icebreaker Dread-Tusk", "Icebreaker Guard", "Lord of Shattered Glaciers"),
    ("Subzero Death-Maw", "Subzero Raider", "Freezer of Living Souls"),
    ("Cryoskull Ravager", "Cryoskull Brute", "Scourge of Frozen Peaks"),
    ("Avalanche Butcher", "Avalanche Sentry", "Burier of Armies"),
    ("Winterghoul Tyrant", "Winterghoul Fiend", "Monarch of Dead Snows"),
    ("Hoarfrost Executioner", "Hoarfrost Knight", "Blade of the Polar Abyss"),
    ("Absolute Zero Lich", "Zero Harbinger", "Supreme Frost Necrolord"),
    # 30–39: Bio-Plague Abominations
    ("Emerald Plague Alchemist", "Venom Brewer", "Master of Corrosive Blight"),
    ("Blightmaw Rot-Lord", "Blightmaw Spitter", "Spreader of Toxic Decay"),
    ("Acidfang Abomination", "Acidfang Mutate", "Terror of the Caustic Swamp"),
    ("Pestilence War-Boar", "Pestilence Brute", "Harbinger of Black Rot"),
    ("Venomspine Defiler", "Venomspine Creeper", "Corruptor of Living Stone"),
    ("Sludgeheart Monster", "Sludgeheart Ooze", "Fiend of the Sewer Depths"),
    ("Toxinhorn Ravager", "Toxinhorn Marauder", "Drinker of Virulent Bile"),
    ("Miasma Death-Brewer", "Miasma Cultist", "Architect of the Plague"),
    ("Necrobile Overlord", "Necrobile Stalker", "Sovereign of Poisoned Earth"),
    ("Pandemic World-Blight", "Blight Harbinger", "Supreme Plague Leviathan"),
    # 40–49: Storm Oni Shoguns
    ("Thunder Shogun Pig", "Storm Samurai", "Raijin of the Black Tempest"),
    ("Voltfang Oni-Lord", "Voltfang Ronin", "Cleaver of Sky and Cloud"),
    ("Tempest Blood-Daimyo", "Tempest Ashigaru", "Warlord of Raging Gales"),
    ("Shockhorn Berserker", "Shockhorn Raider", "Fury of Ten Thousand Bolts"),
    ("Cyclone Skull-Shogun", "Cyclone Guard", "Eye of the Screaming Storm"),
    ("Railbolt Executioner", "Railbolt Hunter", "Striker from Dark Skies"),
    ("Kaminari Dread-Oni", "Kaminari Brute", "Demon of Shattered Thunder"),
    ("Hurricane Fang-King", "Hurricane Sentry", "Devastator of Mountain Keeps"),
    ("Skyrend Tyrant-Oni", "Skyrend Stalker", "Splitter of Heavens"),
    ("Stormgod Raijin-Rex", "Raijin Herald", "Supreme Storm Oni Overlord"),
    # 50–59: Cursed Bone-Pharaohs
    ("Pharaoh Sun-King Pig", "Solar Guardian", "Undying Despot of the Dunes"),
    ("Mummy-Lord Grimsand", "Grimsand Stalker", "Curse of the Buried Tomb"),
    ("Scarab-King Devourer", "Scarab Swarm-Guard", "Ruler of Flesh-Eating Sands"),
    ("Anubis Dread-Jackal", "Dread-Jackal Guard", "Weigher of Condemned Souls"),
    ("Sandstorm Skull-King", "Sandstorm Raider", "Scourge of the Red Desert"),
    ("Pyramid Necro-Tyrant", "Pyramid Sentinel", "Master of Cursed Obelisks"),
    ("Golden Bone-Sovereign", "Bone-Guard Knight", "Immortal Tomb Conqueror"),
    ("Sunscourge War-Mummy", "Sunscourge Fiend", "Burner of Oasis Kingdoms"),
    ("Tomb-Reaper Khufu", "Tomb-Reaper Guard", "Keeper of Dark Sarcophagi"),
    ("Cursed God-Pharaoh", "Pharaoh Herald", "Supreme Undead Dune Emperor"),
    # 60–69: Deep Kraken Terrors
    ("Abyssal Kraken Admiral", "Trench Corsair", "Terror of the Sunken Deep"),
    ("Leviathan Jaw-Crusher", "Leviathan Raider", "Sinker of Dreadnought Fleets"),
    ("Barnacle Dread-Captain", "Barnacle Mate", "Ghost of the Blood Ocean"),
    ("Maelstrom Tentacle-King", "Maelstrom Fiend", "Swallower of Islands"),
    ("Trenchfang Horror", "Trenchfang Lurker", "Nightmare Below the Waves"),
    ("Cursed Depth-Butcher", "Depth-Butcher Diver", "Harpooner of Screaming Souls"),
    ("Siren-Bane Sea-Tyrant", "Sea-Tyrant Guard", "Ruler of Black Coral Reefs"),
    ("Abyss-Walker Dreadnought", "Abyss-Walker Brute", "Crusher of Sunken Ships"),
    ("Tidal Bone-Kraken", "Tidal Marauder", "Scourge of the Seven Seas"),
    ("Cthulhu Reef-Overlord", "Deep One Herald", "Supreme Abyssal Sea-Demon"),
    # 70–79: Blood-Horned Archfiends
    ("Obsidian Demon Lord", "Hellfire Oni", "Overlord of the Crimson Abyss"),
    ("Bloodhorn Archfiend", "Bloodhorn Imp", "Slaughterer of Celestial Hosts"),
    ("Nightmare Skull-Fiend", "Nightmare Stalker", "Consumer of Mortal Dread"),
    ("Goreclaw Demon-King", "Goreclaw Mauler", "Ruler of the Pit of Blades"),
    ("Hellspike Behemoth", "Hellspike Brute", "Living Fortress of Torment"),
    ("Soulflayer War-Demon", "Soulflayer Guard", "Harvester of Screaming Spirits"),
    ("Brimstone Arch-Butcher", "Brimstone Hunter", "Executioner of the Underworld"),
    ("Doomfang Hell-Baron", "Doomfang Raider", "General of the Demon Horde"),
    ("Scarlet Abyss-Reaver", "Abyss-Reaver Fiend", "Lord of the Blood Eclipse"),
    ("Satanic Crimson Sovereign", "Archfiend Herald", "Supreme Demon Emperor"),
    # 80–89: Corrupted Chrono-Liches
    ("Celestial Chrono-Titan", "Aether Warden", "Corrupted Keeper of Time"),
    ("Clockwork Dread-Golem", "Clockwork Enforcer", "Crusher of Mortal Eras"),
    ("Paradox Skull-Warden", "Paradox Sentry", "Eraser of Broken Timelines"),
    ("Hourglass Doom-Lich", "Hourglass Cultist", "Collector of Final Seconds"),
    ("Epoch-Breaker Tyrant", "Epoch-Breaker Brute", "Destroyer of Civilizations"),
    ("Riftgear Overlord", "Riftgear Stalker", "Master of Jagged Pendulums"),
    ("Temporal Executioner", "Temporal Knight", "Blade of Frozen Fate"),
    ("Eternity Gravedigger", "Eternity Guard", "Entomber of Forgotten Gods"),
    ("Chrono-Reaper Omega", "Chrono-Reaper Fiend", "Ender of All Tomorrow"),
    ("Doomsday Clock-God", "Doomsday Herald", "Supreme Corrupted Time-Lord"),
    # 90–99: Eldritch Void-Eaters
    ("Cosmic Void Sovereign", "Starlight Harbinger", "Emperor of the Astral Abyss"),
    ("Singularity Devourer", "Singularity Spawn", "Swallower of Dying Suns"),
    ("Star-Eater Abomination", "Star-Eater Fiend", "Nightmare Beyond Galaxies"),
    ("Nebula Horror-King", "Nebula Lurker", "Twister of Dark Constellations"),
    ("Event-Horizon Tyrant", "Horizon Stalker", "Lord of Crushing Darkness"),
    ("Voidfang Astral-Demon", "Voidfang Hunter", "Ripper of Reality Fabric"),
    ("Eclipse Mind-Flayer", "Eclipse Cultist", "Shatterer of Cosmic Sanity"),
    ("Oblivion Dread-Emperor", "Oblivion Knight", "Monarch of Infinite Nothing"),
    ("Dark-Matter Behemoth", "Dark-Matter Brute", "Colossus of Dead Space"),
    ("Omega Abyssal World-Eater", "Omega Harbinger", "Final Evil God of Destruction"),
]

assert len(_BOSS_ROSTER_100) == 100


def _tint(col: tuple[int, int, int], dr: int, dg: int, db: int) -> tuple[int, int, int]:
    return (
        max(0, min(255, col[0] + dr)),
        max(0, min(255, col[1] + dg)),
        max(0, min(255, col[2] + db)),
    )


BOSS_DESIGNS: list[dict] = []
for _idx, (_bname, _mname, _title) in enumerate(_BOSS_ROSTER_100):
    _f_idx = _idx // 10
    _v_idx = _idx % 10
    _fac = _FACTIONS[_f_idx]
    _efac = _FACTION_ENRAGE_FORMS[_f_idx]
    # Subtle per-variant sinister palette shift so even bosses within a faction look uniquely menacing!
    _shift = [
        (0, 0, 0), (14, -6, -4), (-10, 10, 8), (18, 6, -12), (-14, -8, 16),
        (10, 12, -6), (-8, 14, 14), (20, -10, 6), (-12, 4, 20), (8, -12, 18),
    ][_v_idx]
    BOSS_DESIGNS.append(
        {
            "id": _idx,
            "name": _bname,
            "miniboss_name": _mname,
            "title": _title,
            "theme": _fac["theme"],
            "faction": _f_idx,
            "variant": _v_idx,
            "back_style": (_idx * 3 + _f_idx) % 10,
            "head_style": (_idx * 7 + _f_idx * 3) % 10,
            "face_style": (_idx * 9 + _f_idx * 2) % 10,
            "aura_color": _tint(_fac["aura_color"], _shift[0], _shift[1], _shift[2]),
            "accent_color": _tint(_fac["accent_color"], _shift[1], _shift[2], _shift[0]),
            "body_color": _tint(_fac["body_color"], _shift[0] // 2, _shift[1] // 2, _shift[2] // 2),
            "body_shade": _tint(_fac["body_shade"], _shift[0] // 3, _shift[1] // 3, _shift[2] // 3),
            "snout_color": _tint(_fac["snout_color"], _shift[0] // 2, _shift[1] // 2, _shift[2] // 2),
            "outline": _fac["outline"],
            "eye_color": _tint(_fac["eye_color"], _shift[0], _shift[1] // 2, _shift[2] // 2),
            # Awakened Phase 2 Enraged Form Metadata & Unique Palette!
            "enrage_form_name": _efac["form_name"],
            "enrage_style": _efac["enrage_style"],
            "enrage_aura": _tint(_efac["aura"], _shift[0] // 2, _shift[1] // 2, _shift[2] // 2),
            "enrage_core": _tint(_efac["core"], _shift[1] // 2, _shift[2] // 3, _shift[0] // 3),
            "enrage_body": _tint(_efac["body"], _shift[0] // 3, _shift[1] // 3, _shift[2] // 3),
            "enrage_shade": _tint(_efac["shade"], _shift[0] // 4, _shift[1] // 4, _shift[2] // 4),
            "enrage_snout": _tint(_efac["snout"], _shift[0] // 3, _shift[1] // 3, _shift[2] // 3),
            "enrage_eye": _tint(_efac["eye"], _shift[0] // 3, _shift[1] // 3, _shift[2] // 3),
            "enrage_vein": _tint(_efac["vein"], _shift[0] // 2, _shift[1] // 2, _shift[2] // 2),
        }
    )

assert len(BOSS_DESIGNS) == 100, f"Expected 100 boss designs, got {len(BOSS_DESIGNS)}"


def get_boss_design(boss_design_id: int) -> dict:
    return BOSS_DESIGNS[int(boss_design_id) % len(BOSS_DESIGNS)]


def draw_boss_pig_artwork(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    radius: float,
    boss_design_id: int = 0,
    is_miniboss: bool = False,
    angle_rad: float = 0.0,
    damage_stage: int = 0,
    panic: bool = False,
    look_offset: tuple[float, float] = (-0.25, 0.0),
    anim_phase: float = 0.0,
    hit_flash: float = 0.0,
    frost_tint: float = 0.0,
    knocked_out: bool = False,
    enraged: bool = False,
) -> None:
    """Render any of the 100 distinct Evil Colossal Boss / Mini-Boss Pig designs (1.5x HD supersampled & cached!)."""
    cfg = get_boss_design(boss_design_id)
    bid = int(cfg["id"])
    r = max(14, int(round(radius)))
    lx_q = int(round(look_offset[0] * 3.0))
    ly_q = int(round(look_offset[1] * 3.0))
    anim_q = 0 if (anim_phase == 0.0 or r <= 24) else (int(anim_phase * 5.0) % 10)
    ck = (
        bid,
        r,
        bool(is_miniboss),
        damage_stage,
        bool(panic),
        lx_q,
        ly_q,
        anim_q,
        bool(knocked_out),
        frost_tint > 0.0,
        hit_flash > 0.03,
        bool(enraged),
    )
    img = _BOSS_ART_CACHE.get(ck)
    if img is None:
        q_anim = (anim_q / 5.0) if anim_q > 0 else 0.0
        r_hi = int(round(r * 1.5)) if r <= 68 else r
        raw = _render_boss_base_surface(
            cfg,
            bid,
            r_hi,
            is_miniboss,
            damage_stage,
            panic,
            (lx_q / 3.0, ly_q / 3.0),
            q_anim,
            0.75 if hit_flash > 0.03 else 0.0,
            1.0 if frost_tint > 0.0 else 0.0,
            knocked_out,
            enraged,
        )
        if r_hi != r:
            tgt = max(24, int(round(raw.get_width() * (r / float(r_hi)))))
            raw = pygame.transform.smoothscale(raw, (tgt, tgt))
        img = fast_convert_alpha(raw)
        if len(_BOSS_ART_CACHE) >= _BOSS_ART_CACHE_MAX:
            for old_k in list(_BOSS_ART_CACHE.keys())[: _BOSS_ART_CACHE_MAX // 4]:
                _BOSS_ART_CACHE.pop(old_k, None)
        _BOSS_ART_CACHE[ck] = img

    angle_deg = -math.degrees(angle_rad)
    final_img = img if abs(angle_deg) < 0.3 else pygame.transform.rotate(img, angle_deg)
    surface.blit(final_img, final_img.get_rect(center=(int(round(cx)), int(round(cy)))))


def _draw_curved_horn(
    img: pygame.Surface,
    x0: float,
    y0: float,
    cpx: float,
    cpy: float,
    x1: float,
    y1: float,
    base_w: float,
    fill: tuple[int, int, int],
    edge: tuple[int, int, int],
    segs: int = 8,
) -> None:
    left_p, right_p = [], []
    for k in range(segs + 1):
        t = k / float(segs)
        mt = 1.0 - t
        px = mt * mt * x0 + 2.0 * mt * t * cpx + t * t * x1
        py = mt * mt * y0 + 2.0 * mt * t * cpy + t * t * y1
        tx = 2.0 * mt * (cpx - x0) + 2.0 * t * (x1 - cpx)
        ty = 2.0 * mt * (cpy - y0) + 2.0 * t * (y1 - cpy)
        ln = max(1e-4, math.hypot(tx, ty))
        nx, ny = -ty / ln, tx / ln
        w = base_w * ((1.0 - t) ** 0.85)
        left_p.append((px + nx * w, py + ny * w))
        right_p.append((px - nx * w, py - ny * w))
    poly = left_p + list(reversed(right_p[:-1]))
    pygame.draw.polygon(img, fill, poly)
    pygame.draw.polygon(img, edge, poly, 2)


def _draw_enraged_back_evolution(
    img: pygame.Surface,
    mid: int,
    r: int,
    sc: float,
    style: str,
    aura: tuple[int, int, int],
    core: tuple[int, int, int],
    shade: tuple[int, int, int],
    anim_phase: float,
) -> None:
    """Brand-new Phase-2 Awakened Apocalyptic Back Transformation (10 unique faction evolutions + orbiting shards)."""
    wf = math.sin(anim_phase * 7.2) * 10.0 * sc
    # Dark eclipse shadow-fire halo + 6 orbiting shattered energy relic shards behind EVERY enraged boss!
    pygame.draw.circle(img, (10, 4, 14, 152), (mid, mid), int(r * 1.48))
    pygame.draw.circle(img, (*aura, 185), (mid, mid), int(r * 1.48), max(2, int(4.0 * sc)))
    pygame.draw.circle(img, (*core, 210), (mid, mid), int(r * 1.32), max(1, int(2.2 * sc)))
    for k in range(6):
        sa = anim_phase * 2.4 + k * (math.tau / 6.0)
        sx = mid + math.cos(sa) * (r * 1.88)
        sy = mid + math.sin(sa) * (r * 1.54)
        sh = [
            (sx, sy - int(13 * sc)),
            (sx + int(7 * sc), sy),
            (sx, sy + int(13 * sc)),
            (sx - int(7 * sc), sy),
        ]
        pygame.draw.polygon(img, (18, 8, 22), sh)
        pygame.draw.polygon(img, aura, sh, max(2, int(2.4 * sc)))
        pygame.draw.circle(img, core, (int(sx), int(sy)), max(2, int(3.4 * sc)))

    if style == "molten_forge":  # Superheated Molten Forge-Wings + Blazing Furnace Stacks + Chains
        for sd in (-1, 1):
            # Twin blazing smokestack furnaces behind shoulders
            st_pts = [
                (mid + sd * int(r * 0.56), mid - int(r * 0.52)),
                (mid + sd * int(r * 1.12), mid - int(r * 1.54)),
                (mid + sd * int(r * 1.38), mid - int(r * 1.42)),
                (mid + sd * int(r * 0.88), mid - int(r * 0.24)),
            ]
            pygame.draw.polygon(img, (26, 22, 30), st_pts)
            pygame.draw.polygon(img, aura, st_pts, max(2, int(2.6 * sc)))
            # Roaring furnace flame jet erupting out of stack
            fl = [
                (mid + sd * int(r * 1.12), mid - int(r * 1.50)),
                (mid + sd * int(r * 1.46), mid - int(r * 2.08) + wf * 0.6),
                (mid + sd * int(r * 1.40), mid - int(r * 1.42)),
            ]
            pygame.draw.polygon(img, aura, fl)
            pygame.draw.polygon(img, core, [(fl[0][0], fl[0][1]), (mid + sd * int(r * 1.36), mid - int(r * 1.82) + wf * 0.4), fl[2]])
            # Heavy jagged superheated iron blade-wings
            for wi, (wy_a, wy_b, wx_e) in enumerate(((-0.22, 0.14, 2.08), (0.14, 0.52, 1.86))):
                bw = [
                    (mid + sd * int(r * 0.72), mid + int(r * wy_a)),
                    (mid + sd * int(r * wx_e), mid + int(r * (wy_a - 0.16)) + wf * (0.6 - wi * 0.2)),
                    (mid + sd * int(r * (wx_e - 0.26)), mid + int(r * wy_b) + wf * 0.3),
                    (mid + sd * int(r * 0.72), mid + int(r * (wy_b + 0.08))),
                ]
                pygame.draw.polygon(img, (32, 24, 34), bw)
                pygame.draw.polygon(img, core if wi == 0 else aura, bw, max(2, int(2.8 * sc)))
    elif style == "hellfire_wings":  # Colossal 6-Plume Hellfire Archdemon Wings
        for sd in (-1, 1):
            for wi, (ang_o, ext) in enumerate(((-0.62, 2.18), (-0.12, 2.06), (0.34, 1.78))):
                a0 = ang_o if sd > 0 else (math.pi - ang_o)
                tip_x = mid + math.cos(a0) * (r * ext)
                tip_y = mid + math.sin(a0) * (r * ext) + wf * (0.9 - wi * 0.25)
                pl = [
                    (mid + sd * int(r * 0.64), mid + int(r * (-0.28 + wi * 0.26))),
                    (tip_x, tip_y),
                    (mid + math.cos(a0 + sd * 0.24) * (r * (ext * 0.72)), mid + math.sin(a0 + sd * 0.24) * (r * (ext * 0.72))),
                    (mid + sd * int(r * 0.68), mid + int(r * (0.04 + wi * 0.26))),
                ]
                pygame.draw.polygon(img, (24, 6, 10), pl)
                pygame.draw.polygon(img, aura, pl, max(2, int(3.2 * sc)))
                inner = [(pl[0][0], pl[0][1]), ((pl[0][0] + tip_x * 2) / 3, (pl[0][1] + tip_y * 2) / 3), pl[3]]
                pygame.draw.polygon(img, core, inner)
    elif style == "cryo_seraph":  # 6 Shattered Absolute-Zero Glacial Seraph Crystal Wings
        for sd in (-1, 1):
            for wi, (wy_o, ext, rot_y) in enumerate(((-0.88, 2.16, -0.42), (-0.20, 2.08, 0.02), (0.42, 1.74, 0.36))):
                cr_w = [
                    (mid + sd * int(r * 0.68), mid + int(r * (wy_o * 0.4))),
                    (mid + sd * int(r * (ext * 0.62)), mid + int(r * (wy_o - 0.14)) + wf * 0.4),
                    (mid + sd * int(r * ext), mid + int(r * (wy_o + rot_y * 0.3)) + wf * 0.7),
                    (mid + sd * int(r * (ext * 0.56)), mid + int(r * (wy_o + 0.36))),
                ]
                pygame.draw.polygon(img, (18, 62, 104, 224), cr_w)
                pygame.draw.polygon(img, core, cr_w, max(2, int(2.6 * sc)))
                pygame.draw.line(img, WHITE, cr_w[0], cr_w[2], max(1, int(2.0 * sc)))
    elif style == "plague_spines":  # Mutated Bio-Toxin Spine Wings + Glowing Venom Sacs
        for sd in (-1, 1):
            for ri in range(4):
                ry_s = mid - int(r * 0.54) + ri * int(r * 0.34)
                _draw_curved_horn(
                    img,
                    mid + sd * int(r * 0.68), ry_s,
                    mid + sd * int(r * 1.66), ry_s - int(r * 0.24) + wf * 0.35,
                    mid + sd * int(r * 2.04), ry_s - int(r * 0.72) + wf * 0.65,
                    max(4.5, 11.5 * sc), (22, 46, 18), aura, segs=7,
                )
                # Pulsing toxic venom sac nestled along spine
                sac_x = mid + sd * int(r * (1.28 + (ri % 2) * 0.16))
                sac_y = ry_s - int(r * 0.06)
                pygame.draw.circle(img, (18, 34, 14), (sac_x, sac_y), max(5, int(11 * sc)))
                pygame.draw.circle(img, aura, (sac_x, sac_y), max(4, int(8.5 * sc)))
                pygame.draw.circle(img, core, (sac_x - int(2 * sc), sac_y - int(2 * sc)), max(2, int(3.5 * sc)))
    elif style == "storm_raijin":  # Overcharged Raijin Thunder-Wheel + Twin Lightning Wings
        wheel_r = int(r * 1.64)
        pygame.draw.circle(img, core, (mid, mid - int(r * 0.10)), wheel_r, max(3, int(4.5 * sc)))
        for k in range(8):
            da = anim_phase * 2.2 + k * (math.tau / 8.0)
            dx = mid + math.cos(da) * wheel_r
            dy = mid - int(r * 0.10) + math.sin(da) * wheel_r
            dr = max(6, int(13 * sc))
            pygame.draw.circle(img, (18, 12, 32), (int(dx), int(dy)), dr + 2)
            pygame.draw.circle(img, aura, (int(dx), int(dy)), dr)
            pygame.draw.circle(img, core, (int(dx), int(dy)), max(3, int(dr * 0.56)))
            # Crackling bolt from drum to boss body
            pygame.draw.line(img, core, (mid + math.cos(da) * r, mid + math.sin(da) * r), (dx, dy), max(2, int(2.4 * sc)))
        for sd in (-1, 1):
            lw = [
                (mid + sd * int(r * 0.76), mid - int(r * 0.12)),
                (mid + sd * int(r * 1.56), mid - int(r * 0.94) + wf),
                (mid + sd * int(r * 1.38), mid - int(r * 0.18)),
                (mid + sd * int(r * 2.12), mid - int(r * 0.36) + wf * 0.6),
                (mid + sd * int(r * 1.24), mid + int(r * 0.34)),
            ]
            pygame.draw.polygon(img, (*aura, 210), lw)
            pygame.draw.polygon(img, core, lw, max(2, int(2.6 * sc)))
    elif style == "eclipse_pharaoh":  # Blazing Blood-Sun Eclipse Disc + Golden Scarab Wings
        # Colossal blood-eclipse solar disc behind head
        sun_y = mid - int(r * 0.42)
        pygame.draw.circle(img, (*aura, 210), (mid, sun_y), int(r * 1.38))
        pygame.draw.circle(img, (14, 4, 10), (mid, sun_y), int(r * 1.16))
        pygame.draw.circle(img, core, (mid, sun_y), int(r * 1.38), max(2, int(3.8 * sc)))
        for sd in (-1, 1):
            # Layered Egyptian solar-scarab blade wings
            for layer_i, (span_x, drop_y) in enumerate(((2.14, -0.56), (1.92, -0.06), (1.58, 0.40))):
                sw = [
                    (mid + sd * int(r * 0.64), mid + int(r * (-0.20 + layer_i * 0.22))),
                    (mid + sd * int(r * span_x), mid + int(r * drop_y) + wf * (0.7 - layer_i * 0.2)),
                    (mid + sd * int(r * (span_x - 0.36)), mid + int(r * (drop_y + 0.34))),
                    (mid + sd * int(r * 0.66), mid + int(r * (0.06 + layer_i * 0.22))),
                ]
                pygame.draw.polygon(img, (36, 16, 14) if layer_i % 2 == 0 else (72, 22, 18), sw)
                pygame.draw.polygon(img, core, sw, max(2, int(2.4 * sc)))
    elif style == "abyss_kraken":  # 8 Spiked Bioluminescent Kraken Tentacle-Wings + Maelstrom Swirl
        for sd in (-1, 1):
            for ti in range(4):
                pts_t = []
                base_a = (-0.52 + ti * 0.42) if sd > 0 else (math.pi + 0.52 - ti * 0.42)
                for k in range(9):
                    f = k / 8.0
                    a_t = base_a + math.sin(anim_phase * 6.0 + ti * 1.3 + f * 3.8) * 0.40 * sd
                    rad_t = r * (0.82 + f * 1.32)
                    pts_t.append((mid + math.cos(a_t) * rad_t, mid + math.sin(a_t) * rad_t))
                pygame.draw.lines(img, (10, 22, 32), False, pts_t, max(6, int(14 * sc)))
                pygame.draw.lines(img, aura, False, pts_t, max(3, int(6 * sc)))
                # Glowing bioluminescent suction-orbs along tentacles!
                for k in (3, 5, 7):
                    pygame.draw.circle(img, core, (int(pts_t[k][0]), int(pts_t[k][1])), max(2, int(4.2 * sc)))
    elif style == "blood_archfiend":  # Colossal Torn Demon-Dragon Bone Wings + Crimson Sigil
        for sd in (-1, 1):
            wing = [
                (mid + sd * int(r * 0.56), mid - int(r * 0.16)),
                (mid + sd * int(r * 1.48), mid - int(r * 1.38) + wf),
                (mid + sd * int(r * 2.18), mid - int(r * 0.88) + wf * 1.1),
                (mid + sd * int(r * 1.72), mid - int(r * 0.10) + wf * 0.5),
                (mid + sd * int(r * 2.02), mid + int(r * 0.42) + wf * 0.3),
                (mid + sd * int(r * 1.28), mid + int(r * 0.36)),
                (mid + sd * int(r * 0.72), mid + int(r * 0.64)),
            ]
            pygame.draw.polygon(img, (28, 4, 12), wing)
            pygame.draw.polygon(img, aura, wing, max(3, int(3.8 * sc)))
            # Glowing demonic bone ribs inside membrane
            for tx_w, ty_w in ((1.48, -1.38), (2.14, -0.86), (1.96, 0.38)):
                pygame.draw.line(
                    img, core,
                    (mid + sd * int(r * 0.64), mid - int(r * 0.08)),
                    (mid + sd * int(r * tx_w), mid + int(r * ty_w) + wf * 0.7),
                    max(2, int(2.6 * sc)),
                )
    elif style == "chrono_shatter":  # Shattered Paradox Clockwork Gear-Wings + Pendulum Scythes
        # Giant fractured zodiac clock gear behind boss
        gear_pts = []
        for k in range(32):
            a = anim_phase * 2.2 + k * (math.tau / 32.0)
            rad = r * (1.84 if k % 2 == 0 else 1.46)
            gear_pts.append((mid + math.cos(a) * rad, mid + math.sin(a) * rad))
        pygame.draw.polygon(img, (20, 22, 46, 215), gear_pts)
        pygame.draw.polygon(img, core, gear_pts, max(2, int(2.8 * sc)))
        # Twin sweeping glowing chrono clock-hand scythes
        for sd, hand_a in ((-1, -2.55 + anim_phase * 1.5), (1, -0.58 - anim_phase * 1.5)):
            hx = mid + math.cos(hand_a) * (r * 2.15)
            hy = mid + math.sin(hand_a) * (r * 2.15)
            pygame.draw.line(img, aura, (mid, mid), (hx, hy), max(4, int(7.5 * sc)))
            pygame.draw.line(img, core, (mid, mid), (hx, hy), max(2, int(3.0 * sc)))
    else:  # void_singularity: 4 Orbiting Black-Hole Reality Wings + Floating Eldritch Eyes
        for sd in (-1, 1):
            for wi, (wy_o, rx_w) in enumerate(((-0.72, 2.08), (0.34, 1.88))):
                vw = [
                    (mid + sd * int(r * 0.66), mid + int(r * (wy_o * 0.35))),
                    (mid + sd * int(r * rx_w), mid + int(r * wy_o) + wf * (0.8 - wi * 0.3)),
                    (mid + sd * int(r * (rx_w - 0.38)), mid + int(r * (wy_o + 0.42))),
                    (mid + sd * int(r * 0.68), mid + int(r * (wy_o * 0.35 + 0.28))),
                ]
                pygame.draw.polygon(img, (12, 4, 24), vw)
                pygame.draw.polygon(img, aura, vw, max(2, int(3.2 * sc)))
                # Glowing Eldritch Eye open on each void wing!
                ex_w = mid + sd * int(r * (rx_w * 0.74))
                ey_w = mid + int(r * (wy_o + 0.10)) + int(wf * 0.4)
                pygame.draw.ellipse(img, core, (ex_w - int(11 * sc), ey_w - int(6 * sc), int(22 * sc), int(12 * sc)))
                pygame.draw.ellipse(img, (12, 4, 20), (ex_w - int(3 * sc), ey_w - int(5 * sc), int(6 * sc), int(10 * sc)))


def _draw_enraged_head_evolution(
    img: pygame.Surface,
    mid: int,
    r: int,
    sc: float,
    style: str,
    aura: tuple[int, int, int],
    core: tuple[int, int, int],
    outline: tuple[int, int, int],
    anim_phase: float,
) -> None:
    """Brand-new Phase-2 Awakened Dread Crown / 4-Horn Metamorphosis / Relic Halo for ALL enraged bosses!"""
    top_y = mid - r
    # Floating blazing awakened boss halo behind horns
    halo_rx = int(r * 0.92)
    halo_ry = max(6, int(r * 0.22))
    halo_y = top_y - int(r * 0.56)
    pygame.draw.ellipse(img, (*aura, 210), (mid - halo_rx, halo_y - halo_ry, halo_rx * 2, halo_ry * 2), max(3, int(4.4 * sc)))
    pygame.draw.ellipse(img, (*core, 236), (mid - int(halo_rx * 0.84), halo_y - int(halo_ry * 0.72), int(halo_rx * 1.68), int(halo_ry * 1.44)), max(1, int(2.2 * sc)))

    if style in ("hellfire_wings", "blood_archfiend"):
        # 4 Colossal Swept Apocalypse Archdemon Horns + Central Flame Crest!
        for sd in (-1, 1):
            # Outer gigantic swept demon horn
            _draw_curved_horn(
                img,
                mid + sd * int(r * 0.46), top_y + int(r * 0.24),
                mid + sd * int(r * 1.44), top_y - int(r * 0.16),
                mid + sd * int(r * 1.24), top_y - int(r * 1.18),
                max(5.5, 16.0 * sc), (18, 6, 12), aura, segs=9,
            )
            # Inner sharp crown horn
            _draw_curved_horn(
                img,
                mid + sd * int(r * 0.20), top_y + int(r * 0.08),
                mid + sd * int(r * 0.62), top_y - int(r * 0.42),
                mid + sd * int(r * 0.42), top_y - int(r * 0.92),
                max(4.0, 10.5 * sc), aura, core, segs=7,
            )
        # Burning center spire
        sp = [(mid, top_y - int(r * 0.86)), (mid - int(15 * sc), top_y + int(r * 0.10)), (mid + int(15 * sc), top_y + int(r * 0.10))]
        pygame.draw.polygon(img, aura, sp)
        pygame.draw.polygon(img, core, [(mid, top_y - int(r * 0.66)), (mid - int(7 * sc), top_y + int(r * 0.04)), (mid + int(7 * sc), top_y + int(r * 0.04))])
    elif style in ("cryo_seraph", "chrono_shatter", "void_singularity"):
        # 7-Spire Shattered Cosmic/Glacial Overlord Crown + Levitating Eye-Star Core!
        cr = [
            (mid - int(r * 0.82), top_y + int(r * 0.22)),
            (mid - int(r * 1.08), top_y - int(r * 0.66)),
            (mid - int(r * 0.54), top_y - int(r * 0.10)),
            (mid - int(r * 0.38), top_y - int(r * 0.94)),
            (mid - int(r * 0.14), top_y - int(r * 0.18)),
            (mid, top_y - int(r * 1.14)),
            (mid + int(r * 0.14), top_y - int(r * 0.18)),
            (mid + int(r * 0.38), top_y - int(r * 0.94)),
            (mid + int(r * 0.54), top_y - int(r * 0.10)),
            (mid + int(r * 1.08), top_y - int(r * 0.66)),
            (mid + int(r * 0.82), top_y + int(r * 0.22)),
        ]
        pygame.draw.polygon(img, (16, 12, 34), cr)
        pygame.draw.polygon(img, aura, cr, max(2, int(3.4 * sc)))
        # Floating awakened relic orb in center of crown
        oy = top_y - int(r * 0.48) + int(math.sin(anim_phase * 7.0) * 3.5 * sc)
        pygame.draw.circle(img, aura, (mid, oy), max(6, int(14 * sc)))
        pygame.draw.circle(img, (12, 4, 22), (mid, oy), max(4, int(8 * sc)))
        pygame.draw.circle(img, core, (mid, oy), max(2, int(4.5 * sc)))
    elif style in ("molten_forge", "storm_raijin"):
        # Awakened Dread-Warlord Armored Horn-Helm + Blazing Crescent & Horn-Spikes!
        helm = [
            (mid - int(r * 1.06), mid - int(r * 0.22)),
            (mid - int(r * 0.84), top_y - int(r * 0.14)),
            (mid, top_y - int(r * 0.34)),
            (mid + int(r * 0.84), top_y - int(r * 0.14)),
            (mid + int(r * 1.06), mid - int(r * 0.22)),
            (mid + int(r * 0.72), mid - int(r * 0.38)),
            (mid - int(r * 0.72), mid - int(r * 0.38)),
        ]
        pygame.draw.polygon(img, (24, 20, 32), helm)
        pygame.draw.polygon(img, core, helm, max(2, int(2.8 * sc)))
        for sd in (-1, 1):
            _draw_curved_horn(
                img,
                mid + sd * int(r * 0.42), top_y + int(r * 0.08),
                mid + sd * int(r * 1.28), top_y - int(r * 0.30),
                mid + sd * int(r * 1.18), top_y - int(r * 1.08),
                max(5.0, 14.5 * sc), (34, 26, 38), core, segs=8,
            )
        # Blazing crescent blade crest
        cres = [
            (mid, top_y - int(r * 0.12)), (mid - int(r * 0.88), top_y - int(r * 0.92)),
            (mid - int(r * 0.26), top_y - int(r * 0.36)), (mid, top_y - int(r * 0.88)),
            (mid + int(r * 0.26), top_y - int(r * 0.36)), (mid + int(r * 0.88), top_y - int(r * 0.92)),
        ]
        pygame.draw.polygon(img, core, cres)
        pygame.draw.polygon(img, outline, cres, 2)
    else:  # plague_spines, eclipse_pharaoh, abyss_kraken: Mutated Bone-Serpent / Trident Dread-Crown!
        for sd in (-1, 1):
            _draw_curved_horn(
                img,
                mid + sd * int(r * 0.44), top_y + int(r * 0.18),
                mid + sd * int(r * 1.32), top_y - int(r * 0.34),
                mid + sd * int(r * 1.06), top_y - int(r * 1.08),
                max(5.0, 14.0 * sc), (26, 18, 22), aura, segs=8,
            )
        # Central dread-trident / bone-skull diadem
        tr = [
            (mid - int(r * 0.56), top_y + int(r * 0.12)),
            (mid - int(r * 0.64), top_y - int(r * 0.68)),
            (mid - int(r * 0.24), top_y - int(r * 0.18)),
            (mid, top_y - int(r * 1.04)),
            (mid + int(r * 0.24), top_y - int(r * 0.18)),
            (mid + int(r * 0.64), top_y - int(r * 0.68)),
            (mid + int(r * 0.56), top_y + int(r * 0.12)),
        ]
        pygame.draw.polygon(img, aura, tr)
        pygame.draw.polygon(img, outline, tr, 2)
        pygame.draw.circle(img, core, (mid, top_y - int(r * 0.22)), max(5, int(10 * sc)))
        pygame.draw.circle(img, (16, 6, 14), (mid, top_y - int(r * 0.22)), max(2, int(4.5 * sc)))


def _render_boss_base_surface(
    cfg: dict,
    bid: int,
    r: int,
    is_miniboss: bool,
    damage_stage: int,
    panic: bool,
    look_offset: tuple[float, float],
    anim_phase: float,
    hit_flash: float,
    frost_tint: float,
    knocked_out: bool,
    enraged: bool = False,
) -> pygame.Surface:
    sc = r / 58.0
    canvas_sz = int(r * (5.3 if enraged else 4.8)) + 32
    mid = canvas_sz // 2
    img = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)

    aura = cfg["enrage_aura"] if enraged else cfg["aura_color"]
    accent = cfg["enrage_core"] if enraged else cfg["accent_color"]
    body = cfg["enrage_body"] if enraged else cfg["body_color"]
    shade = cfg["enrage_shade"] if enraged else cfg["body_shade"]
    snout = cfg["enrage_snout"] if enraged else cfg["snout_color"]
    outline = (10, 4, 12) if enraged else cfg["outline"]
    eye_col = cfg["enrage_eye"] if enraged else cfg["eye_color"]
    vein_col = cfg["enrage_vein"] if enraged else aura
    enrage_style = str(cfg.get("enrage_style", "blood_archfiend"))
    back_style = int(cfg["back_style"])
    head_style = int(cfg["head_style"])
    face_style = int(cfg["face_style"])
    pulse = 0.88 + 0.14 * math.sin(anim_phase * (7.5 if enraged else 4.5))

    # 1. SINISTER EVIL BACKDROP AURA & PHASE-2 AWAKENED FLAME-STORM RING
    if not knocked_out:
        a_rad = int(r * (2.08 if enraged else (1.72 if not is_miniboss else 1.48)) * pulse)
        pygame.draw.circle(img, (*aura, int((76 if enraged else 46) * pulse)), (mid, mid), a_rad)
        pygame.draw.circle(img, (16, 6, 20, 112 if enraged else 96), (mid, mid), int(r * (1.50 if enraged else 1.38)))
        pygame.draw.circle(img, (*aura, int((175 if enraged else 98) * pulse)), (mid, mid), int(r * 1.28), max(2, int(3.4 * sc)))
        if enraged:
            # Rising serrated apocalyptic energy flame-tongues + crackling overdrive lightning arcs!
            for fk in range(14):
                fa = anim_phase * 2.4 + fk * (math.tau / 14.0)
                fl_ext = r * (1.72 + 0.24 * math.sin(anim_phase * 9.0 + fk * 1.4))
                fp = [
                    (mid + math.cos(fa - 0.14) * (r * 1.18), mid + math.sin(fa - 0.14) * (r * 1.18)),
                    (mid + math.cos(fa) * fl_ext, mid + math.sin(fa) * fl_ext),
                    (mid + math.cos(fa + 0.14) * (r * 1.18), mid + math.sin(fa + 0.14) * (r * 1.18)),
                ]
                pygame.draw.polygon(img, (*aura, 178), fp)
                if fk % 2 == 0:
                    p0 = (mid + math.cos(fa) * (r * 1.15), mid + math.sin(fa) * (r * 1.15))
                    p1 = (mid + math.cos(fa + 0.12) * (r * 1.64), mid + math.sin(fa + 0.12) * (r * 1.64))
                    p2 = (mid + math.cos(fa - 0.08) * (r * 2.08), mid + math.sin(fa - 0.08) * (r * 2.08))
                    pygame.draw.lines(img, accent, False, [p0, p1, p2], max(2, int(3.0 * sc)))

    # 2. BACK SILHOUETTE — BRAND-NEW PHASE-2 AWAKENED EVOLUTION WHEN ENRAGED!
    if enraged:
        _draw_enraged_back_evolution(img, mid, r, sc, enrage_style, aura, accent, shade, anim_phase)
    elif back_style == 0:  # Spiked Dreadnought Iron Pauldrons + Razor Blades
        for sd in (-1, 1):
            p_pts = [
                (mid + sd * int(r * 0.72), mid - int(r * 0.24)),
                (mid + sd * int(r * 1.44), mid - int(r * 0.04)),
                (mid + sd * int(r * 1.34), mid + int(r * 0.62)),
                (mid + sd * int(r * 0.68), mid + int(r * 0.56)),
            ]
            pygame.draw.polygon(img, (46, 52, 66), p_pts)
            pygame.draw.polygon(img, accent, p_pts, max(2, int(2.4 * sc)))
            for sy_o, sx_o in ((-0.26, 1.66), (0.14, 1.72)):
                sp = [
                    (mid + sd * int(r * 1.22), mid + int(r * (sy_o + 0.14))),
                    (mid + sd * int(r * sx_o), mid + int(r * sy_o)),
                    (mid + sd * int(r * 1.28), mid + int(r * (sy_o + 0.30))),
                ]
                pygame.draw.polygon(img, (218, 224, 236), sp)
                pygame.draw.polygon(img, (18, 18, 26), sp, 2)
    elif back_style == 1:  # Jagged Bat-Demon Wings with Glowing Veins
        wf = math.sin(anim_phase * 5.2) * 8.0 * sc
        for sd in (-1, 1):
            wing = [
                (mid + sd * int(r * 0.58), mid - int(r * 0.14)),
                (mid + sd * int(r * 1.66), mid - int(r * 0.88) + wf),
                (mid + sd * int(r * 1.36), mid - int(r * 0.04) + wf * 0.5),
                (mid + sd * int(r * 1.72), mid + int(r * 0.32) + wf * 0.3),
                (mid + sd * int(r * 1.18), mid + int(r * 0.36)),
                (mid + sd * int(r * 0.72), mid + int(r * 0.60)),
            ]
            pygame.draw.polygon(img, (22, 10, 22), wing)
            pygame.draw.polygon(img, aura, wing, max(2, int(2.8 * sc)))
            pygame.draw.line(img, aura, (mid + sd * int(r * 0.68), mid), (mid + sd * int(r * 1.54), mid - int(r * 0.72) + wf), max(2, int(2.2 * sc)))
    elif back_style == 2:  # Blazing Volcanic / Hellfire Spike Corona
        for k in range(12):
            ang = -math.pi * 0.96 + k * (math.pi * 0.96 / 5.5)
            fl_h = r * (1.48 + 0.18 * math.sin(anim_phase * 7.5 + k))
            fl = [
                (mid + math.cos(ang - 0.16) * (r * 0.90), mid + math.sin(ang - 0.16) * (r * 0.90)),
                (mid + math.cos(ang) * fl_h, mid + math.sin(ang) * fl_h),
                (mid + math.cos(ang + 0.16) * (r * 0.90), mid + math.sin(ang + 0.16) * (r * 0.90)),
            ]
            pygame.draw.polygon(img, (*aura, 224), fl)
            pygame.draw.polygon(img, (*accent, 236), fl, 1)
    elif back_style == 3:  # Orbiting Jagged Razor Crystal / Obsidian Spires
        for k in range(7):
            ang = anim_phase * 1.5 + k * (math.tau / 7.0)
            ix = mid + math.cos(ang) * (r * 1.48)
            iy = mid + math.sin(ang) * (r * 1.18)
            sh = [(ix, iy - int(14 * sc)), (ix + int(7 * sc), iy), (ix, iy + int(14 * sc)), (ix - int(7 * sc), iy)]
            pygame.draw.polygon(img, (*aura, 222), sh)
            pygame.draw.polygon(img, outline, sh, 2)
            pygame.draw.polygon(img, WHITE, [(ix, iy - int(8 * sc)), (ix + int(3 * sc), iy), (ix, iy + int(8 * sc)), (ix - int(3 * sc), iy)])
    elif back_style == 4:  # Writhing Abyssal Kraken Tentacles / Shadow Tendrils
        for sd in (-1, 1):
            for ti in range(3):
                pts_t = []
                base_a = (0.30 + ti * 0.38) if sd > 0 else (math.pi - 0.30 - ti * 0.38)
                for k in range(8):
                    f = k / 7.0
                    a_t = base_a + math.sin(anim_phase * 4.5 + ti * 1.5 + f * 3.2) * 0.36 * sd
                    rad_t = r * (0.82 + f * 0.98)
                    pts_t.append((mid + math.cos(a_t) * rad_t, mid + int(r * 0.10) + math.sin(a_t) * rad_t))
                pygame.draw.lines(img, shade, False, pts_t, max(5, int(12 * sc)))
                pygame.draw.lines(img, aura, False, pts_t, max(2, int(4 * sc)))
    elif back_style == 5:  # Skeletal Warlord Bone Rib-Cage & Spine Spikes
        for sd in (-1, 1):
            for ri in range(3):
                ry_o = mid - int(r * 0.35) + ri * int(r * 0.34)
                _draw_curved_horn(
                    img,
                    mid + sd * int(r * 0.72), ry_o,
                    mid + sd * int(r * 1.42), ry_o - int(r * 0.12),
                    mid + sd * int(r * 1.54), ry_o - int(r * 0.42),
                    max(4.0, 9.5 * sc), (224, 212, 194), (24, 14, 18), segs=6,
                )
    elif back_style == 6:  # Raijin Dark War-Drums & Lightning Ring
        drum_r = int(r * 1.46)
        pygame.draw.circle(img, (*accent, 188), (mid, mid - int(r * 0.14)), drum_r, max(2, int(3.2 * sc)))
        for k in range(6):
            da = -math.pi * 0.88 + k * (math.pi * 0.76 / 5.0)
            dx = mid + math.cos(da) * drum_r
            dy = mid - int(r * 0.14) + math.sin(da) * drum_r
            dr = max(6, int(13 * sc))
            pygame.draw.circle(img, (24, 14, 22), (int(dx), int(dy)), dr + 2)
            pygame.draw.circle(img, (164, 24, 38), (int(dx), int(dy)), dr)
            pygame.draw.circle(img, (238, 222, 186), (int(dx), int(dy)), max(3, int(dr * 0.62)))
            pygame.draw.circle(img, accent, (int(dx), int(dy)), dr, 2)
    elif back_style == 7:  # Spinning Blood-Stained Saw-Blade / Gear Halo
        saw_pts = []
        for k in range(24):
            a = anim_phase * 1.8 + k * (math.tau / 24.0)
            rad = r * (1.56 if k % 2 == 0 else 1.24)
            saw_pts.append((mid + math.cos(a) * rad, mid + math.sin(a) * rad))
        pygame.draw.polygon(img, (48, 52, 64), saw_pts)
        pygame.draw.polygon(img, aura, saw_pts, max(2, int(2.6 * sc)))
    elif back_style == 8:  # 6 Floating Cursed Executioner Blades Orbiting
        for k in range(6):
            ang = anim_phase * 1.4 + k * (math.tau / 6.0)
            bx = mid + math.cos(ang) * (r * 1.54)
            by = mid + math.sin(ang) * (r * 1.32)
            ca, sa = math.cos(ang), math.sin(ang)
            b_pts = [
                (bx - ca * 14 * sc - sa * 4 * sc, by - sa * 14 * sc + ca * 4 * sc),
                (bx + ca * 18 * sc, by + sa * 18 * sc),
                (bx - ca * 14 * sc + sa * 4 * sc, by - sa * 14 * sc - ca * 4 * sc),
            ]
            pygame.draw.polygon(img, (186, 198, 214), b_pts)
            pygame.draw.polygon(img, aura, b_pts, 2)
    else:  # Tilted Abyssal Void Eclipse Ring + Cursed Rune Orbs
        gal_rx = int(r * 1.76)
        gal_ry = max(10, int(r * 0.48))
        pygame.draw.ellipse(img, (*aura, 208), (mid - gal_rx, mid - gal_ry, gal_rx * 2, gal_ry * 2), max(3, int(5.2 * sc)))
        pygame.draw.ellipse(img, (*accent, 224), (mid - int(gal_rx * 0.86), mid - int(gal_ry * 0.82), int(gal_rx * 1.72), int(gal_ry * 1.64)), max(1, int(2.2 * sc)))
        for k in range(6):
            ga = anim_phase * 2.2 + k * (math.tau / 6.0)
            gx = mid + math.cos(ga) * gal_rx
            gy = mid + math.sin(ga) * gal_ry
            pygame.draw.circle(img, (20, 8, 26), (int(gx), int(gy)), max(4, int(6.5 * sc)))
            pygame.draw.circle(img, accent if k % 2 == 0 else aura, (int(gx), int(gy)), max(2, int(4.2 * sc)))

    # 3. POINTED, NOTCHED EVIL WAR-BOAR EARS + SCULPTED DARK BOSS BODY!
    for sd in (-1, 1):
        e_pts = [
            (mid + sd * int(r * 0.56), mid - int(r * 0.52)),
            (mid + sd * int(r * 1.06), mid - int(r * 0.94)),
            (mid + sd * int(r * 0.96), mid - int(r * 0.58)),
            (mid + sd * int(r * 0.88), mid - int(r * 0.38)),
        ]
        pygame.draw.polygon(img, shade, e_pts)
        pygame.draw.polygon(img, body, [(e_pts[0][0], e_pts[0][1]), (mid + sd * int(r * 0.96), mid - int(r * 0.84)), (mid + sd * int(r * 0.84), mid - int(r * 0.48))])
        pygame.draw.polygon(img, outline, e_pts, max(2, int(2.4 * sc)))
        # Iron ear-ring barb
        pygame.draw.circle(img, (176, 186, 202), (mid + sd * int(r * 0.96), mid - int(r * 0.66)), max(2, int(4.0 * sc)), max(1, int(2.0 * sc)))

    # Heavy shadowed spherical body with harsh dark underside
    pygame.draw.circle(img, (max(0, shade[0] - 18), max(0, shade[1] - 18), max(0, shade[2] - 18)), (mid, mid), r)
    pygame.draw.circle(img, shade, (mid - 1, mid - 1), int(r * 0.95))
    pygame.draw.circle(img, body, (mid - int(r * 0.06), mid - int(r * 0.08)), int(r * 0.88))
    # Harsh metallic top rim instead of cute pastel gloss
    hi = aura if enraged else (min(255, body[0] + 42), min(255, body[1] + 42), min(255, body[2] + 42))
    pygame.draw.arc(img, (*hi, 215 if enraged else 172), (mid - r + 4, mid - r + 4, (r - 4) * 2, (r - 4) * 2), 0.45, 2.45, max(2, int((4.2 if enraged else 3.2) * sc)))
    pygame.draw.circle(img, aura if enraged else outline, (mid, mid), r, max(2, int((4.2 if enraged else 3.4) * sc)))

    # 3b. ENRAGED PHASE-2 CRACKED ENERGY FISSURES & FRACTURED ARMOR PLATES ACROSS BODY!
    if enraged:
        for sd in (-1, 1):
            # Branching glowing lava/abyssal skin fissures radiating from eyes & cheeks to body rim!
            crack_a = [
                (mid + sd * int(r * 0.90), mid - int(r * 0.28)),
                (mid + sd * int(r * 0.64), mid - int(r * 0.04)),
                (mid + sd * int(r * 0.78), mid + int(r * 0.24)),
                (mid + sd * int(r * 0.46), mid + int(r * 0.48)),
            ]
            crack_b = [
                (mid + sd * int(r * 0.64), mid - int(r * 0.04)),
                (mid + sd * int(r * 0.32), mid - int(r * 0.34)),
                (mid + sd * int(r * 0.16), mid - int(r * 0.72)),
            ]
            for c_pts in (crack_a, crack_b):
                pygame.draw.lines(img, vein_col, False, c_pts, max(3, int(5.4 * sc)))
                pygame.draw.lines(img, accent, False, c_pts, max(1, int(2.2 * sc)))
            # Jagged cheek-armor war-plates glowing at rim!
            chk_pl = [
                (mid + sd * int(r * 0.96), mid + int(r * 0.16)),
                (mid + sd * int(r * 0.62), mid + int(r * 0.34)),
                (mid + sd * int(r * 0.74), mid + int(r * 0.68)),
                (mid + sd * int(r * 0.92), mid + int(r * 0.52)),
            ]
            pygame.draw.polygon(img, (22, 12, 24), chk_pl)
            pygame.draw.polygon(img, vein_col, chk_pl, max(2, int(2.2 * sc)))

    # 4. 10 SINISTER FACIAL / BATTLE-SCAR / CORRUPTION MARKINGS
    if face_style in (0, 7):  # Deep jagged battle scar + iron stitches across eye & cheek
        p_sc1 = (mid - int(r * 0.56), mid - int(r * 0.44))
        p_sc2 = (mid - int(r * 0.24), mid + int(r * 0.42))
        pygame.draw.line(img, (158, 22, 34), p_sc1, p_sc2, max(2, int(4.0 * sc)))
        pygame.draw.line(img, (24, 8, 12), p_sc1, p_sc2, max(1, int(1.6 * sc)))
        for st_i in range(1, 5):
            f = st_i / 5.0
            sx_t = p_sc1[0] + (p_sc2[0] - p_sc1[0]) * f
            sy_t = p_sc1[1] + (p_sc2[1] - p_sc1[1]) * f
            pygame.draw.line(img, (182, 192, 206), (sx_t - 6 * sc, sy_t - 2 * sc), (sx_t + 6 * sc, sy_t + 2 * sc), max(1, int(1.8 * sc)))
    elif face_style == 1:  # Glowing molten/corrupted veins spidering across face
        for sd in (-1, 1):
            pts_v = [
                (mid + sd * int(r * 0.72), mid - int(r * 0.14)),
                (mid + sd * int(r * 0.38), mid + int(r * 0.18)),
                (mid + sd * int(r * 0.62), mid + int(r * 0.52)),
            ]
            pygame.draw.lines(img, aura, False, pts_v, max(2, int(4.2 * sc)))
            pygame.draw.lines(img, accent, False, pts_v, max(1, int(1.8 * sc)))
    elif face_style == 4:  # Sinister white skull war-paint across brow & cheeks
        for sd in (-1, 1):
            wp = [
                (mid + sd * int(r * 0.22), mid - int(r * 0.34)),
                (mid + sd * int(r * 0.74), mid - int(r * 0.20)),
                (mid + sd * int(r * 0.64), mid + int(r * 0.26)),
                (mid + sd * int(r * 0.24), mid + int(r * 0.08)),
            ]
            pygame.draw.polygon(img, (218, 212, 198, 165), wp)
    elif face_style == 9:  # Eldritch glowing cursed runes on cheeks
        for sd in (-1, 1):
            rx_c, ry_c = mid + sd * int(r * 0.56), mid + int(r * 0.28)
            pygame.draw.polygon(img, aura, [(rx_c, ry_c - int(10 * sc)), (rx_c + int(8 * sc), ry_c), (rx_c, ry_c + int(10 * sc)), (rx_c - int(8 * sc), ry_c)], max(2, int(2.2 * sc)))

    if damage_stage >= 1:
        pygame.draw.line(img, (24, 10, 26), (mid + int(r * 0.22), mid - int(r * 0.34)), (mid + int(r * 0.62), mid - int(r * 0.08)), max(2, int(3.0 * sc)))
    if damage_stage >= 2:
        pygame.draw.circle(img, (132, 24, 58, 175), (mid - int(r * 0.44), mid + int(r * 0.24)), max(5, int(r * 0.20)))

    # 5. MENACING SUNKEN EVIL EYES + SLIT PUPILS + DEEP FURROWED WARLORD BROWS!
    eye_r = max(5, int(r * (0.25 if enraged else 0.22)))
    eye_y = mid - int(r * 0.09)
    lx, ly = look_offset
    for sd in (-1, 1):
        ex = mid + int(sd * r * 0.43)
        if knocked_out:
            pygame.draw.circle(img, (226, 224, 218), (ex, eye_y), eye_r + 1)
            d_x = max(3, eye_r - 2)
            pygame.draw.line(img, (18, 14, 22), (ex - d_x, eye_y - d_x), (ex + d_x, eye_y + d_x), 3)
            pygame.draw.line(img, (18, 14, 22), (ex - d_x, eye_y + d_x), (ex + d_x, eye_y - d_x), 3)
        else:
            # Enraged Anime Fiery Eye-Flares sweeping outward past the temples!
            if enraged:
                ef_wob = math.sin(anim_phase * 10.0 + sd) * 5.0 * sc
                flare = [
                    (ex, eye_y - int(eye_r * 0.85)),
                    (ex + sd * int(r * 0.92), eye_y - int(r * 0.46) + ef_wob),
                    (ex + sd * int(r * 0.62), eye_y - int(r * 0.08) + ef_wob * 0.5),
                    (ex + sd * int(r * 0.82), eye_y + int(r * 0.14) + ef_wob * 0.4),
                    (ex, eye_y + int(eye_r * 0.72)),
                ]
                pygame.draw.polygon(img, (*aura, 210), flare)
                pygame.draw.polygon(img, (*accent, 232), [flare[0], (ex + sd * int(r * 0.64), eye_y - int(r * 0.28) + ef_wob * 0.6), flare[4]])
            # Sunken black socket + blazing demonic sclera + razor vertical slit pupil!
            pygame.draw.circle(img, (10, 6, 14), (ex, eye_y), eye_r + int((4.8 if enraged else 3.5) * sc))
            if face_style == 5 and sd == 1 and not enraged:
                # Cybernetic glowing red steel eye-implant!
                pygame.draw.circle(img, (124, 134, 152), (ex, eye_y), eye_r + 2)
                pygame.draw.circle(img, (255, 28, 44), (ex, eye_y), max(3, int(eye_r * 0.68)))
                pygame.draw.circle(img, WHITE, (ex, eye_y), max(1, int(eye_r * 0.26)))
            else:
                pygame.draw.circle(img, eye_col, (ex, eye_y), eye_r)
                if enraged:
                    pygame.draw.circle(img, WHITE, (ex, eye_y), max(3, int(eye_r * 0.62)))
                    pygame.draw.circle(img, eye_col, (ex, eye_y), max(2, int(eye_r * 0.44)))
                px = int(ex + lx * (eye_r * 0.30))
                py = int(eye_y + ly * (eye_r * 0.30))
                # Razor demonic vertical slit pupil!
                slit_w = max(2, int(eye_r * (0.24 if enraged else 0.28)))
                slit_h = max(4, int(eye_r * (1.68 if enraged else 1.48)))
                pygame.draw.ellipse(img, (12, 4, 10), (px - slit_w // 2, py - slit_h // 2, slit_w, slit_h))
                pygame.draw.circle(img, WHITE, (px - max(1, slit_w // 2), py - max(2, eye_r // 3)), max(1, int(2.2 * sc)))

        # Heavy V-shaped demonic furrowed brow ridge casting shadow over eyes!
        brow_poly = [
            (mid + sd * int(r * 0.78), eye_y - eye_r - int((11 if enraged else 8) * sc)),
            (mid + sd * int(r * 0.12), eye_y - int((0 if enraged else 2) * sc)),
            (mid + sd * int(r * 0.16), eye_y - int((13 if enraged else 11) * sc)),
            (mid + sd * int(r * 0.76), eye_y - eye_r - int((20 if enraged else 16) * sc)),
        ]
        pygame.draw.polygon(img, outline, brow_poly)
        pygame.draw.line(img, aura if enraged else shade, brow_poly[0], brow_poly[1], max(2 if enraged else 1, int(2.6 * sc)))

    if enraged or face_style == 2:  # Blazing Awakened 3rd Demon Eye / Dread Brand on Forehead!
        ty = mid - int(r * 0.48)
        ew_3 = int((19 if enraged else 15) * sc)
        eh_3 = int((13 if enraged else 11) * sc)
        pygame.draw.polygon(img, (12, 4, 14), [(mid, ty - eh_3), (mid + ew_3, ty), (mid, ty + eh_3), (mid - ew_3, ty)])
        pygame.draw.polygon(img, eye_col, [(mid, ty - int(eh_3 * 0.74)), (mid + int(ew_3 * 0.76), ty), (mid, ty + int(eh_3 * 0.74)), (mid - int(ew_3 * 0.76), ty)])
        if enraged:
            pygame.draw.polygon(img, WHITE, [(mid, ty - int(eh_3 * 0.44)), (mid + int(ew_3 * 0.44), ty), (mid, ty + int(eh_3 * 0.44)), (mid - int(ew_3 * 0.44), ty)])
        pygame.draw.ellipse(img, (12, 4, 10), (mid - max(1, int(2.4 * sc)), ty - int(7 * sc), max(2, int(4.8 * sc)), int(14 * sc)))
    elif face_style == 8:  # Burning Evil Visor Slit!
        vr = pygame.Rect(mid - int(r * 0.72), eye_y - int(eye_r * 0.52), int(r * 1.44), int(eye_r * 1.04))
        pygame.draw.rect(img, (16, 12, 22), vr, border_radius=4)
        pygame.draw.line(img, eye_col, (vr.x + 4, eye_y), (vr.right - 4, eye_y), max(2, int(4.5 * sc)))
        pygame.draw.rect(img, accent, vr, max(1, int(2.0 * sc)), border_radius=4)

    # 6. BRUTAL WAR-BOAR SNOUT + SNARLING FANGED MAW + GIANT CURVED TUSKS!
    sw = int(r * 0.68)
    sh = int(r * 0.44)
    srect = pygame.Rect(mid - sw // 2, mid - sh // 2 + int(r * 0.14), sw, sh)
    pygame.draw.ellipse(img, outline, srect.move(0, 3))
    pygame.draw.ellipse(img, snout, srect)
    pygame.draw.ellipse(img, aura if enraged else outline, srect, max(2, int((3.2 if enraged else 2.8) * sc)))
    # Slanted flared evil nostrils (glowing ember-lit when enraged!)
    n_col = aura if enraged else (12, 6, 10)
    pygame.draw.ellipse(img, (12, 6, 10), (mid - int(sw * 0.32), srect.centery - int(sh * 0.24), max(4, int(sw * 0.22)), max(5, int(sh * 0.48))))
    pygame.draw.ellipse(img, (12, 6, 10), (mid + int(sw * 0.10), srect.centery - int(sh * 0.22), max(4, int(sw * 0.22)), max(5, int(sh * 0.46))))
    if enraged:
        pygame.draw.circle(img, n_col, (mid - int(sw * 0.21), srect.centery), max(2, int(4.0 * sc)))
        pygame.draw.circle(img, n_col, (mid + int(sw * 0.21), srect.centery), max(2, int(4.0 * sc)))

    # Snarling jagged roaring demonic maw filled with razor teeth + giant curved boar tusks!
    mouth_y = mid + int(r * 0.56)
    m_w_sc = 1.24 if enraged else 1.0
    m_h_sc = 1.48 if enraged else 1.0
    m_poly = [
        (mid - int(r * 0.46 * m_w_sc), mouth_y + int(r * 0.02)),
        (mid - int(r * 0.26 * m_w_sc), mouth_y - int(r * 0.12 * m_h_sc)),
        (mid + int(r * 0.26 * m_w_sc), mouth_y - int(r * 0.12 * m_h_sc)),
        (mid + int(r * 0.46 * m_w_sc), mouth_y + int(r * 0.02)),
        (mid + int(r * 0.34 * m_w_sc), mouth_y + int(r * 0.24 * m_h_sc)),
        (mid - int(r * 0.34 * m_w_sc), mouth_y + int(r * 0.24 * m_h_sc)),
    ]
    pygame.draw.polygon(img, (18, 4, 10), m_poly)
    if enraged:
        # Blazing energy glow roaring from deep inside the enraged boss's throat!
        inner_m = [
            (mid - int(r * 0.30), mouth_y + int(r * 0.02)),
            (mid, mouth_y - int(r * 0.06)),
            (mid + int(r * 0.30), mouth_y + int(r * 0.02)),
            (mid + int(r * 0.20), mouth_y + int(r * 0.22)),
            (mid - int(r * 0.20), mouth_y + int(r * 0.22)),
        ]
        pygame.draw.polygon(img, aura, inner_m)
        pygame.draw.ellipse(img, accent, (mid - int(r * 0.18), mouth_y, int(r * 0.36), int(r * 0.16)))
    pygame.draw.polygon(img, aura if enraged else outline, m_poly, max(2, int(2.6 * sc)))
    # Jagged interior upper & lower fangs
    for fi in range(-2, 3):
        fx = mid + int(fi * r * (0.14 if enraged else 0.12))
        pygame.draw.polygon(img, WHITE if enraged else (238, 232, 212), [(fx - int(3.8 * sc), mouth_y - int(r * 0.08 * m_h_sc)), (fx + int(3.8 * sc), mouth_y - int(r * 0.08 * m_h_sc)), (fx, mouth_y + int(r * 0.09))])
        if enraged and fi != 0:
            pygame.draw.polygon(img, WHITE, [(fx - int(3.2 * sc), mouth_y + int(r * 0.24 * m_h_sc)), (fx + int(3.2 * sc), mouth_y + int(r * 0.24 * m_h_sc)), (fx, mouth_y + int(r * 0.10))])
    # Giant upward-curving war-boar tusks (oversized glowing demonic tusks when enraged!)
    for sd in (-1, 1):
        t_len = 1.48 if enraged else (1.25 if face_style in (6, 7, 9) else 1.0)
        _draw_curved_horn(
            img,
            mid + sd * int(r * 0.30), mouth_y + int(r * 0.14),
            mid + sd * int(r * 0.58 * t_len), mouth_y + int(r * 0.00),
            mid + sd * int(r * 0.50 * t_len), mouth_y - int(r * 0.30 * t_len),
            max(3.5, (8.2 if enraged else 6.2) * sc),
            accent if enraged else (242, 236, 214),
            aura if enraged else outline,
            segs=6,
        )
    if face_style == 3 and not enraged:  # Brutal Iron War-Jaw Clamp over lower chin!
        jc = [
            (mid - int(r * 0.54), mouth_y - int(r * 0.04)),
            (mid + int(r * 0.54), mouth_y - int(r * 0.04)),
            (mid + int(r * 0.42), mouth_y + int(r * 0.34)),
            (mid - int(r * 0.42), mouth_y + int(r * 0.34)),
        ]
        pygame.draw.polygon(img, (54, 62, 76), jc)
        pygame.draw.polygon(img, (186, 198, 214), jc, max(2, int(2.4 * sc)))
        for gi in range(-2, 3):
            gx_j = mid + int(gi * r * 0.16)
            pygame.draw.line(img, (18, 20, 28), (gx_j, mouth_y - int(r * 0.02)), (gx_j, mouth_y + int(r * 0.30)), max(2, int(3.0 * sc)))

    # 7. HEADGEAR — AWAKENED PHASE-2 DREAD CROWN / 4-HORN METAMORPHOSIS WHEN ENRAGED!
    top_y = mid - r
    if enraged:
        _draw_enraged_head_evolution(img, mid, r, sc, enrage_style, aura, accent, outline, anim_phase)
    elif head_style == 0:  # Spiked Executioner Steel Dread-Helm + Tall Razor Spike
        h_rect = pygame.Rect(mid - r - 4, top_y - int(r * 0.12), (r + 4) * 2, int(r * 0.96))
        h_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
        pygame.draw.ellipse(h_s, (34, 40, 52), h_rect)
        pygame.draw.ellipse(h_s, (78, 88, 106), h_rect.inflate(-6, -6))
        h_s.fill((0, 0, 0, 0), (0, mid - int(r * 0.26), canvas_sz, canvas_sz))
        pygame.draw.rect(h_s, (26, 30, 40), (mid - r - 5, mid - int(r * 0.34), (r + 5) * 2, int(12 * sc)), border_radius=3)
        img.blit(h_s, (0, 0))
        for sp_x, sp_h, sp_w in ((0.0, 0.66, 12), (-0.52, 0.42, 8), (0.52, 0.42, 8)):
            sx_p = mid + int(r * sp_x)
            sp = [(sx_p, top_y - int(r * sp_h)), (sx_p - int(sp_w * sc), top_y + int(6 * sc)), (sx_p + int(sp_w * sc), top_y + int(6 * sc))]
            pygame.draw.polygon(img, accent, sp)
            pygame.draw.polygon(img, (18, 20, 28), sp, 2)
    elif head_style == 1:  # Twin Colossal Swept Demon Bull-Horns
        for sd in (-1, 1):
            _draw_curved_horn(
                img,
                mid + sd * int(r * 0.38), top_y + int(r * 0.14),
                mid + sd * int(r * 1.16), top_y - int(r * 0.10),
                mid + sd * int(r * 0.98), top_y - int(r * 0.92),
                max(5.0, 14.5 * sc), (30, 16, 24), aura, segs=8,
            )
    elif head_style == 2:  # Jagged Blackened-Iron Tyrant Crown with Blood Rubies
        cr = [
            (mid - int(r * 0.72), top_y + int(r * 0.16)),
            (mid - int(r * 0.86), top_y - int(r * 0.48)),
            (mid - int(r * 0.38), top_y - int(r * 0.08)),
            (mid - int(r * 0.22), top_y - int(r * 0.56)),
            (mid, top_y - int(r * 0.14)),
            (mid + int(r * 0.22), top_y - int(r * 0.56)),
            (mid + int(r * 0.38), top_y - int(r * 0.08)),
            (mid + int(r * 0.86), top_y - int(r * 0.48)),
            (mid + int(r * 0.72), top_y + int(r * 0.16)),
        ]
        pygame.draw.polygon(img, (32, 28, 38), cr)
        pygame.draw.polygon(img, accent, cr, max(2, int(2.6 * sc)))
        pygame.draw.circle(img, aura, (mid, top_y - int(r * 0.02)), max(4, int(7 * sc)))
        pygame.draw.circle(img, WHITE, (mid - 1, top_y - int(r * 0.04)), max(1, int(2.5 * sc)))
    elif head_style == 3:  # 5-Spire Shattered Crystal / Obsidian Horn-Crown
        icrown = [
            (mid - int(r * 0.68), top_y + int(r * 0.18)), (mid - int(r * 0.84), top_y - int(r * 0.42)),
            (mid - int(r * 0.40), top_y - int(r * 0.04)), (mid - int(r * 0.26), top_y - int(r * 0.64)),
            (mid, top_y - int(r * 0.16)), (mid + int(r * 0.26), top_y - int(r * 0.64)),
            (mid + int(r * 0.40), top_y - int(r * 0.04)), (mid + int(r * 0.84), top_y - int(r * 0.42)),
            (mid + int(r * 0.68), top_y + int(r * 0.18)),
        ]
        pygame.draw.polygon(img, (*aura, 232), icrown)
        pygame.draw.polygon(img, outline, icrown, 2)
    elif head_style == 4:  # Evil Oni Samurai Kabuto + Jagged Blood-Crescent
        kab = [(mid - int(r * 1.02), mid - int(r * 0.24)), (mid - int(r * 0.68), top_y - int(r * 0.12)), (mid + int(r * 0.68), top_y - int(r * 0.12)), (mid + int(r * 1.02), mid - int(r * 0.24))]
        pygame.draw.polygon(img, (24, 18, 36), kab)
        pygame.draw.polygon(img, aura, kab, 2)
        cres = [
            (mid, top_y - int(r * 0.02)), (mid - int(r * 0.92), top_y - int(r * 0.74)),
            (mid - int(r * 0.36), top_y - int(r * 0.24)), (mid, top_y - int(r * 0.18)),
            (mid + int(r * 0.36), top_y - int(r * 0.24)), (mid + int(r * 0.92), top_y - int(r * 0.74)),
        ]
        pygame.draw.polygon(img, accent, cres)
        pygame.draw.polygon(img, outline, cres, 2)
    elif head_style == 5:  # Cursed Skull-Horned Bone Diadem
        for sd in (-1, 1):
            _draw_curved_horn(
                img,
                mid + sd * int(r * 0.42), top_y + int(r * 0.12),
                mid + sd * int(r * 0.96), top_y - int(r * 0.26),
                mid + sd * int(r * 0.72), top_y - int(r * 0.76),
                max(4.0, 10.5 * sc), (222, 210, 192), (24, 14, 18), segs=7,
            )
        # Central bleached mini-skull crest
        sr = max(6, int(14 * sc))
        sy_s = top_y - int(r * 0.08)
        pygame.draw.circle(img, (232, 222, 206), (mid, sy_s), sr)
        pygame.draw.circle(img, (20, 10, 16), (mid, sy_s), sr, 2)
        for sd in (-1, 1):
            pygame.draw.circle(img, aura, (mid + sd * int(sr * 0.38), sy_s), max(2, int(sr * 0.26)))
    elif head_style == 6:  # Spiral Ram-Demon Horns + Glowing Brand
        for sd in (-1, 1):
            _draw_curved_horn(
                img,
                mid + sd * int(r * 0.44), top_y + int(r * 0.16),
                mid + sd * int(r * 1.24), top_y - int(r * 0.42),
                mid + sd * int(r * 1.22), mid + int(r * 0.16),
                max(5.0, 13.5 * sc), (54, 42, 46), outline, segs=9,
            )
        pygame.draw.polygon(img, aura, [(mid, top_y - int(r * 0.24)), (mid + int(10 * sc), top_y + int(r * 0.06)), (mid, top_y + int(r * 0.20)), (mid - int(10 * sc), top_y + int(r * 0.06))])
    elif head_style == 7:  # Triple-Crown Abyssal Archfiend Spires
        for sd in (-1, 1):
            _draw_curved_horn(
                img,
                mid + sd * int(r * 0.30), top_y + int(r * 0.16),
                mid + sd * int(r * 0.92), top_y - int(r * 0.28),
                mid + sd * int(r * 1.16), top_y - int(r * 0.88),
                max(5.0, 12.5 * sc), (22, 8, 18), aura, segs=7,
            )
        pygame.draw.polygon(img, aura, [(mid, top_y - int(r * 0.72)), (mid - int(14 * sc), top_y + int(r * 0.12)), (mid + int(14 * sc), top_y + int(r * 0.12))])
        pygame.draw.polygon(img, outline, [(mid, top_y - int(r * 0.72)), (mid - int(14 * sc), top_y + int(r * 0.12)), (mid + int(14 * sc), top_y + int(r * 0.12))], 2)
    elif head_style == 8:  # Spiked Iron Gladiator Visor Crown + Side Blades
        pygame.draw.rect(img, (36, 42, 54), (mid - int(r * 0.88), top_y - int(r * 0.08), int(r * 1.76), int(r * 0.34)), border_radius=4)
        pygame.draw.rect(img, accent, (mid - int(r * 0.88), top_y - int(r * 0.08), int(r * 1.76), int(r * 0.34)), 2, border_radius=4)
        for sx_f in (-0.62, -0.31, 0.0, 0.31, 0.62):
            sx_p = mid + int(r * sx_f)
            sh_p = int(r * (0.56 if sx_f == 0.0 else 0.38))
            pygame.draw.polygon(img, (212, 222, 236), [(sx_p, top_y - sh_p), (sx_p - int(7 * sc), top_y), (sx_p + int(7 * sc), top_y)])
            pygame.draw.polygon(img, (18, 22, 30), [(sx_p, top_y - sh_p), (sx_p - int(7 * sc), top_y), (sx_p + int(7 * sc), top_y)], 2)
    else:  # Eldritch Void Crown + Floating Abyssal Eye-Star
        vcr = [
            (mid - int(r * 0.70), top_y + int(r * 0.14)), (mid - int(r * 0.88), top_y - int(r * 0.46)),
            (mid - int(r * 0.34), top_y - int(r * 0.10)), (mid, top_y - int(r * 0.74)),
            (mid + int(r * 0.34), top_y - int(r * 0.10)), (mid + int(r * 0.88), top_y - int(r * 0.46)),
            (mid + int(r * 0.70), top_y + int(r * 0.14)),
        ]
        pygame.draw.polygon(img, (18, 10, 38), vcr)
        pygame.draw.polygon(img, aura, vcr, max(2, int(3.0 * sc)))
        pygame.draw.circle(img, aura, (mid, top_y - int(r * 0.36)), max(5, int(13 * sc)))
        pygame.draw.circle(img, (10, 4, 18), (mid, top_y - int(r * 0.36)), max(3, int(7 * sc)))
        pygame.draw.circle(img, accent, (mid, top_y - int(r * 0.36)), max(2, int(3.5 * sc)))

    if frost_tint > 0.0:
        img.fill((18, 56, 86, 0), special_flags=pygame.BLEND_RGBA_ADD)
    if hit_flash > 0.0:
        img.fill((86, 76, 76, 0), special_flags=pygame.BLEND_RGBA_ADD)

    return img
