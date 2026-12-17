"""80 Unique Procedural Fortress Wall Designs (Tiers 1–80) with progressive durability & rich architectural motifs."""

from __future__ import annotations

import math
import random
import pygame

from constants import GOLD, WHITE


def _clamp_rgb(r: int, g: int, b: int) -> tuple[int, int, int]:
    return (max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))))


def _shade_rgb(col: tuple[int, int, int], delta: int) -> tuple[int, int, int]:
    return _clamp_rgb(col[0] + delta, col[1] + delta, col[2] + delta)


# 80 Hand-Curated Architectural Wall Designs across 8 Progressive Fortress Eras!
# Each entry: (name, fill, accent, pattern, trim_style, base_dur_mult)
_RAW_80_WALLS: list[tuple[str, tuple[int, int, int], tuple[int, int, int], str, str, float]] = [
    # Era 1 (1–10): Frontier Timber & Masonry
    ("Oak Palisade",          (176, 118, 62),  (222, 168, 102), "planks",    "bolts",      1.00),
    ("Pine Logworks",         (192, 138, 76),  (238, 194, 128), "planks",    "brackets",   1.03),
    ("Birch Stockade",        (206, 178, 134), (118, 92, 62),   "planks",    "bolts",      1.06),
    ("Cedar Timberwall",      (152, 82, 48),   (218, 136, 78),  "planks",    "brackets",   1.09),
    ("Slate Masonry",         (118, 128, 142), (176, 188, 204), "bricks",    "bolts",      1.13),
    ("Sandstone Arch",        (198, 162, 104), (242, 212, 152), "ashlar",    "brackets",   1.16),
    ("Cobblestone Bastion",   (134, 136, 138), (186, 190, 194), "bricks",    "brackets",   1.20),
    ("Limestone Rampart",     (184, 182, 168), (232, 230, 214), "ashlar",    "bolts",      1.23),
    ("Granite Keep",          (106, 112, 124), (168, 178, 196), "ashlar",    "brackets",   1.27),
    ("Royal Ashlar Wall",     (142, 146, 162), (244, 206, 86),  "ashlar",    "gold_frame", 1.30),

    # Era 2 (11–20): Forged Metal & Siege Plate
    ("Copper Clad Wall",      (176, 98, 62),   (246, 164, 112), "rivets",    "bolts",      1.34),
    ("Bronze Bulwark",        (164, 124, 62),  (238, 196, 112), "rivets",    "brackets",   1.38),
    ("Cast-Iron Battlement",  (86, 96, 110),   (156, 172, 192), "rivets",    "brackets",   1.42),
    ("Riveted Steel Plate",   (112, 128, 146), (198, 218, 236), "rivets",    "bolts",      1.46),
    ("Forged Gunmetal",       (68, 76, 88),    (138, 154, 174), "chevron",   "brackets",   1.50),
    ("Damascus Barrier",      (94, 104, 122),  (204, 216, 238), "scales",    "brackets",   1.54),
    ("Brass Gearwork",        (178, 144, 58),  (252, 220, 118), "clockwork", "gold_frame", 1.58),
    ("Cobalt Alloy Wall",     (56, 96, 156),   (126, 188, 252), "chevron",   "bolts",      1.62),
    ("Chrome Dreadnought",    (148, 164, 182), (238, 248, 255), "chevron",   "brackets",   1.66),
    ("Tungsten Fortress",     (72, 82, 98),    (255, 192, 68),  "rivets",    "gold_frame", 1.70),

    # Era 3 (21–30): Elemental & Volcanic Stone
    ("Basalt Monolith",       (64, 60, 68),    (128, 118, 134), "ashlar",    "spikes",     1.74),
    ("Magma-Vein Slate",      (68, 44, 48),    (255, 122, 34),  "magma",     "glow_core",  1.78),
    ("Scorched Brimstone",    (112, 68, 36),   (255, 188, 46),  "magma",     "spikes",     1.82),
    ("Molten Obsidian",       (46, 34, 54),    (255, 98, 32),   "magma",     "glow_core",  1.86),
    ("Glacial Permafrost",    (102, 176, 218), (222, 248, 255), "crystal",   "gems",       1.90),
    ("Frostbite Crystal",     (74, 154, 212),  (168, 242, 255), "crystal",   "glow_core",  1.94),
    ("Storm-Carved Quartz",   (124, 136, 176), (176, 224, 255), "crystal",   "brackets",   1.98),
    ("Thunderite Pillar",     (66, 78, 132),   (255, 228, 78),  "circuits",  "glow_core",  2.02),
    ("Emerald Jade Wall",     (42, 134, 88),   (112, 246, 168), "ashlar",    "gems",       2.06),
    ("Venom-Etched Shale",    (48, 86, 56),    (156, 252, 64),  "runes",     "glow_core",  2.10),

    # Era 4 (31–40): Royal Gilded & Stained Citadel
    ("Ivory Marble Wall",     (216, 210, 198), (248, 206, 94),  "gilded",    "gold_frame", 2.14),
    ("Crimson Velvet Brick",  (138, 36, 48),   (252, 198, 78),  "bricks",    "gold_frame", 2.18),
    ("Azure Porcelain",       (58, 118, 188),  (228, 244, 255), "stained",   "gold_frame", 2.22),
    ("Sun-Gilded Sandstone",  (196, 148, 64),  (255, 232, 128), "gilded",    "gems",       2.26),
    ("Imperial Gold-Trim",    (112, 46, 62),   (255, 214, 72),  "gilded",    "gold_frame", 2.30),
    ("Rose-Quartz Bastion",   (182, 102, 138), (255, 208, 228), "crystal",   "gems",       2.34),
    ("Sapphire Cloister",     (36, 82, 168),   (118, 218, 255), "stained",   "gems",       2.38),
    ("Amethyst Cathedral",    (102, 52, 152),  (212, 148, 255), "stained",   "gold_frame", 2.42),
    ("Obsidian-Gold Vault",   (42, 36, 52),    (255, 216, 76),  "gilded",    "gold_frame", 2.46),
    ("Sovereign Crownwork",   (86, 48, 128),   (255, 226, 98),  "gilded",    "gems",       2.50),

    # Era 5 (41–50): Arcane Rune & Crystal Lattice
    ("Runestone Monolith",    (76, 86, 112),   (112, 234, 255), "runes",     "glow_core",  2.54),
    ("Mana-Crystal Facet",    (52, 142, 196),  (132, 254, 248), "crystal",   "gems",       2.58),
    ("Astral Prism Wall",     (84, 72, 164),   (174, 226, 255), "crystal",   "glow_core",  2.62),
    ("Arcane Hex-Grid",       (46, 66, 118),   (92, 244, 228),  "hexgrid",   "glow_core",  2.66),
    ("Starlight Lattice",     (42, 54, 108),   (255, 238, 146), "stained",   "gems",       2.70),
    ("Aether Conduit",        (54, 114, 148),  (148, 255, 232), "circuits",  "glow_core",  2.74),
    ("Moonstone Archway",     (128, 142, 178), (226, 238, 255), "runes",     "gems",       2.78),
    ("Eclipse Basalt",        (38, 30, 56),    (216, 108, 255), "runes",     "glow_core",  2.82),
    ("Chronos Clockwork",     (72, 96, 128),   (255, 218, 86),  "clockwork", "gold_frame", 2.86),
    ("Grimoire Sanctum",      (54, 42, 98),    (128, 244, 255), "runes",     "gold_frame", 2.90),

    # Era 6 (51–60): Draconic & Abyssal Armor
    ("Dragonscale Plate",     (128, 36, 42),   (255, 178, 56),  "scales",    "spikes",     2.94),
    ("Wyrmbone Wall",         (178, 166, 142), (242, 92, 68),   "ashlar",    "spikes",     2.97),
    ("Leviathan Coral",       (26, 102, 148),  (98, 252, 242),  "scales",    "gems",       3.00),
    ("Abyssal Trenchplate",   (18, 44, 96),    (68, 218, 255),  "rivets",    "glow_core",  3.03),
    ("Sea-God Sapphire",      (22, 68, 158),   (255, 216, 78),  "scales",    "gold_frame", 3.06),
    ("Hydra-Scale Bulwark",   (36, 104, 78),   (112, 252, 164), "scales",    "spikes",     3.09),
    ("Phoenix-Feather Gold",  (178, 66, 32),   (255, 218, 76),  "gilded",    "glow_core",  3.12),
    ("Hellfire Demonsteel",   (52, 22, 32),    (255, 62, 74),   "magma",     "spikes",     3.15),
    ("Bloodmoon Onyx",        (38, 18, 34),    (242, 46, 86),   "runes",     "spikes",     3.18),
    ("Void-Drake Bastion",    (42, 22, 72),    (196, 88, 255),  "scales",    "glow_core",  3.21),

    # Era 7 (61–70): Cyber-Titanium & Nebula Tech
    ("Titanium Hex-Mesh",     (102, 134, 164), (126, 246, 255), "hexgrid",   "bolts",      3.24),
    ("Plasma-Seam Alloy",     (72, 94, 128),   (86, 248, 255),  "circuits",  "glow_core",  3.27),
    ("Neon-Circuit Plate",    (32, 46, 74),    (72, 255, 178),  "circuits",  "glow_core",  3.30),
    ("Quantum Carbon",        (42, 48, 62),    (148, 224, 255), "hexgrid",   "brackets",   3.33),
    ("Ion-Shield Barrier",    (44, 92, 152),   (138, 252, 255), "chevron",   "glow_core",  3.36),
    ("Hyper-Alloy Bulkhead",  (118, 138, 162), (255, 198, 68),  "chevron",   "bolts",      3.39),
    ("Solar-Core Titanium",   (126, 98, 56),   (255, 228, 92),  "circuits",  "gold_frame", 3.42),
    ("Cryo-Plasma Wall",      (56, 126, 168),  (186, 254, 255), "hexgrid",   "gems",       3.45),
    ("Antimatter Matrix",     (46, 24, 68),    (255, 78, 148),  "hexgrid",   "glow_core",  3.48),
    ("Singularity Frame",     (24, 22, 44),    (186, 126, 255), "nebula",    "glow_core",  3.50),

    # Era 8 (71–80): Divine Celestial & Omniversal Mythril
    ("Seraphic Alabaster",    (192, 206, 228), (255, 232, 132), "celestial", "gold_frame", 3.53),
    ("Solaris Sun-Alloy",     (184, 114, 34),  (255, 236, 112), "celestial", "gold_frame", 3.56),
    ("Athena Aegis Plate",    (142, 152, 178), (255, 222, 92),  "gilded",    "gold_frame", 3.59),
    ("Zeus Storm-Mythril",    (58, 86, 158),   (255, 234, 86),  "celestial", "glow_core",  3.62),
    ("Hades Stygian Iron",    (42, 26, 54),    (255, 86, 62),   "celestial", "spikes",     3.65),
    ("Nebula Star-Forged",    (54, 38, 112),   (124, 242, 255), "nebula",    "gems",       3.68),
    ("Supernova Prism",       (122, 56, 148),  (255, 220, 96),  "nebula",    "glow_core",  3.71),
    ("Astral Mythril Core",   (96, 66, 162),   (255, 228, 112), "celestial", "gold_frame", 3.74),
    ("Cosmic Infinity Wall",  (32, 42, 104),   (136, 246, 255), "nebula",    "gold_frame", 3.77),
    ("Omniversal Sovereign",  (78, 36, 136),   (255, 234, 108), "celestial", "gems",       3.80),
]

assert len(_RAW_80_WALLS) == 80, f"Expected exactly 80 wall designs, got {len(_RAW_80_WALLS)}"

WALL_DESIGNS: list[dict] = []
for _idx, (_name, _fill, _accent, _pat, _trim, _dur) in enumerate(_RAW_80_WALLS, start=1):
    WALL_DESIGNS.append(
        {
            "id": _idx,
            "name": _name,
            "fill": _fill,
            "border": _shade_rgb(_fill, -48),
            "highlight": _shade_rgb(_fill, 46),
            "shadow": _shade_rgb(_fill, -28),
            "accent": _accent,
            "crack_color": _accent if (_fill[0] + _fill[1] + _fill[2]) < 240 else _shade_rgb(_fill, -72),
            "pattern": _pat,
            "trim": _trim,
            "durability_mult": _dur,
        }
    )


def get_wall_design(design_id: int) -> dict:
    """Return wall design dictionary for 1-based design_id (1..80)."""
    idx = (max(1, int(design_id)) - 1) % len(WALL_DESIGNS)
    return WALL_DESIGNS[idx]


def get_wall_design_id_for_level(level_num: int) -> int:
    """Map every non-boss level cleanly across all 80 Wall Designs with ZERO designs skipped by Boss levels!"""
    lv = max(1, int(level_num))
    non_boss_idx = lv - (lv // 10)
    return ((max(1, non_boss_idx) - 1) % len(WALL_DESIGNS)) + 1


def draw_wall_design_block(
    surf: pygame.Surface,
    design: dict,
    w: int,
    h: int,
) -> None:
    """Render one of the 80 unique procedural architectural wall designs onto a block surface."""
    fill = design["fill"]
    border = design["border"]
    highlight = design["highlight"]
    shadow = design["shadow"]
    accent = design["accent"]
    pat = design["pattern"]
    trim = design["trim"]
    did = int(design["id"])
    rect = pygame.Rect(0, 0, w, h)

    # Base sculpted block fill + 3D bevel edges
    pygame.draw.rect(surf, (*fill, 255), rect, border_radius=3)
    pygame.draw.line(surf, highlight, (2, 2), (w - 3, 2), 2)
    pygame.draw.line(surf, highlight, (2, 2), (2, h - 3), 2)
    pygame.draw.line(surf, shadow, (2, h - 3), (w - 3, h - 3), 3)
    pygame.draw.line(surf, shadow, (w - 3, 2), (w - 3, h - 3), 3)

    # 16 Distinct Architectural Surface Patterns!
    if pat == "planks":
        horiz = w >= h
        step = max(6, (h if horiz else w) // 4)
        if horiz:
            for gy in range(step, h - 3, step):
                pygame.draw.line(surf, shadow, (3, gy), (w - 4, gy), 1)
                pygame.draw.line(surf, highlight, (3, gy + 1), (w - 4, gy + 1), 1)
        else:
            for gx in range(step, w - 3, step):
                pygame.draw.line(surf, shadow, (gx, 3), (gx, h - 4), 1)
                pygame.draw.line(surf, highlight, (gx + 1, 3), (gx + 1, h - 4), 1)
    elif pat == "bricks":
        bh = max(7, min(14, h // 3))
        bw = max(14, min(26, w // 3))
        row_i = 0
        for by in range(bh, h - 2, bh):
            pygame.draw.line(surf, shadow, (2, by), (w - 3, by), 1)
            off = (bw // 2) if (row_i % 2 == 1) else 0
            for bx in range(off, w - 3, bw):
                if bx > 2:
                    pygame.draw.line(surf, shadow, (bx, max(2, by - bh)), (bx, by), 1)
            row_i += 1
    elif pat == "ashlar":
        if w >= h * 1.5 and w >= 42:
            seams = max(2, w // 36)
            for i in range(1, seams):
                sx = int(w * i / seams)
                pygame.draw.line(surf, shadow, (sx, 3), (sx, h - 4), 2)
                pygame.draw.line(surf, highlight, (sx + 2, 4), (sx + 2, h - 5), 1)
        elif h >= w * 1.5 and h >= 42:
            seams = max(2, h // 36)
            for i in range(1, seams):
                sy = int(h * i / seams)
                pygame.draw.line(surf, shadow, (3, sy), (w - 4, sy), 2)
                pygame.draw.line(surf, highlight, (4, sy + 2), (w - 5, sy + 2), 1)
        else:
            pygame.draw.rect(surf, shadow, rect.inflate(-8, -8), 1)
    elif pat == "rivets":
        sheen = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.polygon(sheen, (255, 255, 255, 52), [(int(w * 0.14), 0), (int(w * 0.42), 0), (int(w * 0.10), h), (0, h)])
        surf.blit(sheen, (0, 0))
        if w >= 16 and h >= 16:
            pygame.draw.rect(surf, shadow, rect.inflate(-8, -8), 1)
            for rx in range(6, w - 5, max(16, w // 4)):
                pygame.draw.circle(surf, border, (rx, 5), 2)
                pygame.draw.circle(surf, accent, (rx, h - 6), 2)
    elif pat == "chevron":
        step = max(12, min(22, min(w, h)))
        if w >= h:
            for cx in range(-h, w + h, step):
                pygame.draw.line(surf, accent, (cx, h - 4), (cx + h // 2, 3), 2)
        else:
            for cy in range(-w, h + w, step):
                pygame.draw.line(surf, accent, (3, cy), (w - 4, cy + w // 2), 2)
    elif pat == "scales":
        step = max(10, min(16, min(w, h) // 2 + 6))
        for sy in range(4, h - 2, max(6, step // 2)):
            off = (step // 2) if ((sy // max(6, step // 2)) % 2 == 1) else 0
            for sx in range(off - step, w + step, step):
                pygame.draw.arc(surf, accent, (sx, sy, step, step), math.pi, math.tau, 1)
    elif pat == "runes":
        pygame.draw.rect(surf, shadow, rect.inflate(-6, -6), 1)
        if w >= h:
            for rx in range(12, w - 10, 22):
                cy = h // 2
                pygame.draw.polygon(surf, accent, [(rx, cy - 4), (rx + 4, cy), (rx, cy + 4), (rx - 4, cy)], 1)
                pygame.draw.line(surf, accent, (rx - 6, cy), (rx + 6, cy), 1)
        else:
            for ry in range(12, h - 10, 22):
                cx = w // 2
                pygame.draw.polygon(surf, accent, [(cx, ry - 4), (cx + 4, ry), (cx, ry + 4), (cx - 4, ry)], 1)
                pygame.draw.line(surf, accent, (cx, ry - 6), (cx, ry + 6), 1)
    elif pat == "hexgrid":
        step = 14
        for gy in range(6, h - 4, step):
            for gx in range(8, w - 4, step):
                ox = gx + (step // 2 if ((gy // step) % 2 == 1) else 0)
                if ox < w - 4:
                    h_pts = [(ox + math.cos(k * math.tau / 6.0) * 5, gy + math.sin(k * math.tau / 6.0) * 5) for k in range(6)]
                    pygame.draw.polygon(surf, accent, h_pts, 1)
    elif pat == "crystal":
        glare = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.polygon(glare, (*accent, 76), [(0, 0), (w // 2, 0), (0, h)])
        pygame.draw.polygon(glare, (255, 255, 255, 58), [(w // 3, 0), (int(w * 0.68), 0), (int(w * 0.35), h), (int(w * 0.12), h)])
        surf.blit(glare, (0, 0))
        pygame.draw.line(surf, accent, (3, h - 4), (w - 4, 3), 1)
    elif pat == "magma":
        if w >= h * 1.2:
            pts = [(4 + int((w - 8) * k / 6.0), h // 2 + (3 if k % 2 == 0 else -3)) for k in range(7)]
        else:
            pts = [(w // 2 + (3 if k % 2 == 0 else -3), 4 + int((h - 8) * k / 6.0)) for k in range(7)]
        pygame.draw.lines(surf, accent, False, pts, 3)
        pygame.draw.lines(surf, (255, 236, 152), False, pts, 1)
    elif pat == "stained":
        pygame.draw.rect(surf, accent, rect.inflate(-6, -6), 2, border_radius=2)
        cx, cy = w // 2, h // 2
        if w >= 24 and h >= 14:
            pygame.draw.polygon(surf, accent, [(cx, 4), (w - 5, cy), (cx, h - 5), (4, cy)], 1)
    elif pat == "gilded":
        pygame.draw.rect(surf, accent, rect.inflate(-5, -5), 2, border_radius=2)
        if w >= 24 and h >= 14:
            pygame.draw.line(surf, accent, (8, h // 2), (w - 9, h // 2), 1)
            pygame.draw.polygon(surf, accent, [(w // 2, h // 2 - 4), (w // 2 + 5, h // 2), (w // 2, h // 2 + 4), (w // 2 - 5, h // 2)])
    elif pat == "clockwork":
        cx, cy = w // 2, h // 2
        rg = max(4, min(w, h) // 3)
        pygame.draw.circle(surf, accent, (cx, cy), rg, 2)
        for k in range(6):
            a = k * (math.tau / 6.0)
            pygame.draw.line(surf, accent, (cx, cy), (cx + math.cos(a) * rg, cy + math.sin(a) * rg), 1)
    elif pat == "circuits":
        if w >= h:
            pygame.draw.line(surf, accent, (5, h // 2), (w - 6, h // 2), 2)
            for cx_n in range(14, w - 10, 24):
                pygame.draw.circle(surf, WHITE, (cx_n, h // 2), 2)
        else:
            pygame.draw.line(surf, accent, (w // 2, 5), (w // 2, h - 6), 2)
            for cy_n in range(14, h - 10, 24):
                pygame.draw.circle(surf, WHITE, (w // 2, cy_n), 2)
    elif pat == "nebula":
        rng_n = random.Random(did * 97 + w * 13 + h * 7)
        neb = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(neb, (*accent, 64), (2, 2, max(4, w - 4), max(4, h - 4)))
        surf.blit(neb, (0, 0))
        for _ in range(max(4, (w * h) // 220)):
            pygame.draw.circle(surf, WHITE if rng_n.random() < 0.5 else accent, (rng_n.randint(3, max(3, w - 4)), rng_n.randint(3, max(3, h - 4))), 1)
    elif pat == "celestial":
        sheen = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.polygon(sheen, (*accent, 68), [(int(w * 0.14), 0), (int(w * 0.44), 0), (int(w * 0.12), h), (0, h)])
        surf.blit(sheen, (0, 0))
        pygame.draw.rect(surf, accent, rect.inflate(-5, -5), 2, border_radius=2)
        cx, cy = w // 2, h // 2
        if w >= 18 and h >= 14:
            pygame.draw.polygon(surf, accent, [(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)])
            pygame.draw.circle(surf, WHITE, (cx, cy), 2)

    # 6 Structural Corner Trim Styles!
    if w >= 16 and h >= 14:
        if trim == "brackets":
            for bx, by in ((2, 2), (w - 8, 2), (2, h - 8), (w - 8, h - 8)):
                pygame.draw.rect(surf, border, (bx, by, 6, 6))
                pygame.draw.circle(surf, highlight, (bx + 3, by + 3), 1)
        elif trim == "gold_frame":
            pygame.draw.rect(surf, GOLD, rect.inflate(-4, -4), 1, border_radius=2)
            for bx, by in ((4, 4), (w - 5, 4), (4, h - 5), (w - 5, h - 5)):
                pygame.draw.circle(surf, GOLD, (bx, by), 2)
        elif trim == "glow_core":
            for bx, by in ((5, 5), (w - 6, 5), (5, h - 6), (w - 6, h - 6)):
                pygame.draw.circle(surf, accent, (bx, by), 2)
                pygame.draw.circle(surf, WHITE, (bx, by), 1)
        elif trim == "gems":
            for bx, by in ((5, 5), (w - 6, 5), (5, h - 6), (w - 6, h - 6)):
                pygame.draw.polygon(surf, accent, [(bx, by - 3), (bx + 3, by), (bx, by + 3), (bx - 3, by)])
        elif trim == "spikes":
            for bx, by in ((4, 4), (w - 5, 4), (4, h - 5), (w - 5, h - 5)):
                pygame.draw.circle(surf, accent, (bx, by), 2)
        else:  # bolts
            for bx, by in ((5, 5), (w - 6, 5), (5, h - 6), (w - 6, h - 6)):
                pygame.draw.circle(surf, border, (bx, by), 2)
                pygame.draw.circle(surf, highlight, (bx - 1, by - 1), 1)
