"""100 Distinct Evil Colossal Boss & Mini-Boss Pig Designs for Cosmic Birds (Campaign 1–500 & Unlimited Endless)."""

from __future__ import annotations

import math
import pygame

from constants import GOLD, WHITE, fast_convert_alpha

_BOSS_ART_CACHE: dict[tuple, pygame.Surface] = {}
_BOSS_ART_CACHE_MAX = 180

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
    canvas_sz = int(r * 4.8) + 28
    mid = canvas_sz // 2
    img = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)

    aura = (255, 28, 48) if enraged else cfg["aura_color"]
    accent = cfg["accent_color"]
    body = cfg["body_color"]
    shade = cfg["body_shade"]
    snout = cfg["snout_color"]
    outline = cfg["outline"]
    eye_col = (255, 24, 38) if enraged else cfg["eye_color"]
    back_style = int(cfg["back_style"])
    head_style = int(cfg["head_style"])
    face_style = int(cfg["face_style"])
    pulse = 0.88 + 0.14 * math.sin(anim_phase * (7.5 if enraged else 4.5))

    # 1. SINISTER EVIL BACKDROP AURA & ENRAGE FLAME RING
    if not knocked_out:
        a_rad = int(r * (1.84 if enraged else (1.72 if not is_miniboss else 1.48)) * pulse)
        pygame.draw.circle(img, (*aura, int((68 if enraged else 46) * pulse)), (mid, mid), a_rad)
        pygame.draw.circle(img, (16, 6, 20, 96), (mid, mid), int(r * 1.38))
        pygame.draw.circle(img, (*aura, int((155 if enraged else 98) * pulse)), (mid, mid), int(r * 1.28), max(2, int(3.4 * sc)))
        if enraged:
            # Jagged crimson-black rage lightning spikes around enraged boss!
            for ek in range(12):
                ea = anim_phase * 2.8 + ek * (math.tau / 12.0)
                p0 = (mid + math.cos(ea) * (r * 1.15), mid + math.sin(ea) * (r * 1.15))
                p1 = (mid + math.cos(ea + 0.10) * (r * 1.56), mid + math.sin(ea + 0.10) * (r * 1.56))
                p2 = (mid + math.cos(ea - 0.06) * (r * 1.88), mid + math.sin(ea - 0.06) * (r * 1.88))
                pygame.draw.lines(img, (255, 42, 62), False, [p0, p1, p2], max(2, int(3.2 * sc)))

    # 2. 10 DISTINCT EVIL BACK SILHOUETTES (Behind Body!)
    if back_style == 0:  # Spiked Dreadnought Iron Pauldrons + Razor Blades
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
    hi = (min(255, body[0] + 42), min(255, body[1] + 42), min(255, body[2] + 42))
    pygame.draw.arc(img, (*hi, 172), (mid - r + 4, mid - r + 4, (r - 4) * 2, (r - 4) * 2), 0.45, 2.45, max(2, int(3.2 * sc)))
    pygame.draw.circle(img, outline, (mid, mid), r, max(2, int(3.4 * sc)))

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
    eye_r = max(5, int(r * 0.22))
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
            # Sunken black socket + blazing demonic sclera + razor vertical slit pupil!
            pygame.draw.circle(img, (10, 6, 14), (ex, eye_y), eye_r + int(3.5 * sc))
            if face_style == 5 and sd == 1:
                # Cybernetic glowing red steel eye-implant!
                pygame.draw.circle(img, (124, 134, 152), (ex, eye_y), eye_r + 2)
                pygame.draw.circle(img, (255, 28, 44), (ex, eye_y), max(3, int(eye_r * 0.68)))
                pygame.draw.circle(img, WHITE, (ex, eye_y), max(1, int(eye_r * 0.26)))
            else:
                pygame.draw.circle(img, eye_col, (ex, eye_y), eye_r)
                px = int(ex + lx * (eye_r * 0.30))
                py = int(eye_y + ly * (eye_r * 0.30))
                # Razor demonic vertical slit pupil!
                slit_w = max(2, int(eye_r * 0.28))
                slit_h = max(4, int(eye_r * 1.48))
                pygame.draw.ellipse(img, (12, 4, 10), (px - slit_w // 2, py - slit_h // 2, slit_w, slit_h))
                pygame.draw.circle(img, WHITE, (px - max(1, slit_w // 2), py - max(2, eye_r // 3)), max(1, int(2.2 * sc)))

        # Heavy V-shaped demonic furrowed brow ridge casting shadow over eyes!
        brow_poly = [
            (mid + sd * int(r * 0.74), eye_y - eye_r - int(8 * sc)),
            (mid + sd * int(r * 0.14), eye_y - int(2 * sc)),
            (mid + sd * int(r * 0.18), eye_y - int(11 * sc)),
            (mid + sd * int(r * 0.72), eye_y - eye_r - int(16 * sc)),
        ]
        pygame.draw.polygon(img, outline, brow_poly)
        pygame.draw.line(img, shade, brow_poly[0], brow_poly[1], max(1, int(2.0 * sc)))

    if face_style == 2:  # Blazing 3rd Demon Eye on Forehead!
        ty = mid - int(r * 0.48)
        pygame.draw.polygon(img, (12, 4, 14), [(mid, ty - int(11 * sc)), (mid + int(15 * sc), ty), (mid, ty + int(11 * sc)), (mid - int(15 * sc), ty)])
        pygame.draw.polygon(img, eye_col, [(mid, ty - int(8 * sc)), (mid + int(11 * sc), ty), (mid, ty + int(8 * sc)), (mid - int(11 * sc), ty)])
        pygame.draw.ellipse(img, (12, 4, 10), (mid - max(1, int(2.2 * sc)), ty - int(6 * sc), max(2, int(4.4 * sc)), int(12 * sc)))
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
    pygame.draw.ellipse(img, outline, srect, max(2, int(2.8 * sc)))
    # Slanted flared evil nostrils!
    pygame.draw.ellipse(img, (12, 6, 10), (mid - int(sw * 0.32), srect.centery - int(sh * 0.24), max(4, int(sw * 0.22)), max(5, int(sh * 0.48))))
    pygame.draw.ellipse(img, (12, 6, 10), (mid + int(sw * 0.10), srect.centery - int(sh * 0.22), max(4, int(sw * 0.22)), max(5, int(sh * 0.46))))

    # Snarling jagged black-crimson mouth filled with razor teeth + twin huge curved boar tusks!
    mouth_y = mid + int(r * 0.56)
    m_poly = [
        (mid - int(r * 0.46), mouth_y + int(r * 0.04)),
        (mid - int(r * 0.24), mouth_y - int(r * 0.10)),
        (mid + int(r * 0.24), mouth_y - int(r * 0.10)),
        (mid + int(r * 0.46), mouth_y + int(r * 0.04)),
        (mid + int(r * 0.30), mouth_y + int(r * 0.22)),
        (mid - int(r * 0.30), mouth_y + int(r * 0.22)),
    ]
    pygame.draw.polygon(img, (26, 6, 12), m_poly)
    pygame.draw.polygon(img, outline, m_poly, max(2, int(2.2 * sc)))
    # Jagged interior fangs
    for fi in range(-2, 3):
        fx = mid + int(fi * r * 0.12)
        pygame.draw.polygon(img, (238, 232, 212), [(fx - int(3.5 * sc), mouth_y - int(r * 0.08)), (fx + int(3.5 * sc), mouth_y - int(r * 0.08)), (fx, mouth_y + int(r * 0.08))])
    # Giant upward-curving war-boar tusks!
    for sd in (-1, 1):
        t_len = 1.25 if face_style in (6, 7, 9) else 1.0
        _draw_curved_horn(
            img,
            mid + sd * int(r * 0.28), mouth_y + int(r * 0.12),
            mid + sd * int(r * 0.54 * t_len), mouth_y + int(r * 0.02),
            mid + sd * int(r * 0.48 * t_len), mouth_y - int(r * 0.26 * t_len),
            max(3.0, 6.2 * sc), (242, 236, 214), outline, segs=5,
        )
    if face_style == 3:  # Brutal Iron War-Jaw Clamp over lower chin!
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

    # 7. 10 MENACING EVIL HEADGEAR / HORN / CROWN SILHOUETTES!
    top_y = mid - r
    if head_style == 0:  # Spiked Executioner Steel Dread-Helm + Tall Razor Spike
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
