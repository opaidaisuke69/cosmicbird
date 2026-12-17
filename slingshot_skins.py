"""50 Unique Procedural Slingshot Designs & Upgraded 3D-Shaded Slingshot Renderer for Cosmic Birds."""

from __future__ import annotations

import math
import pygame

from constants import GOLD, WHITE


# 50 Distinct Buyable Slingshot Designs (ID 0 = Free Redesigned Classic; IDs 1..49 = Buyable with Gold!)
# Fields: id, key, name, tier, tier_color, price, style, primary, secondary, highlight, outline,
#         wrap_col, band_dark, band_light, pouch_col, gem_col, aura_col, effect
SLINGSHOT_SKINS: list[dict] = [
    # --- TIER 1: CRAFTSMAN (IDs 0–7) ---
    {
        "id": 0, "key": "royal_oak", "name": "Royal Oak Classic", "tier": "CLASSIC", "tier_color": (214, 178, 124),
        "price": 0, "style": "classic_oak",
        "primary": (142, 86, 40), "secondary": (96, 56, 24), "highlight": (196, 134, 72), "outline": (44, 24, 10),
        "wrap_col": (118, 42, 34), "band_dark": (58, 26, 14), "band_light": (122, 62, 34),
        "pouch_col": (86, 44, 22), "gem_col": (248, 206, 68), "aura_col": None, "effect": "none",
    },
    {
        "id": 1, "key": "birch_ranger", "name": "Birch Ranger", "tier": "COMMON", "tier_color": (182, 204, 224),
        "price": 250, "style": "classic_oak",
        "primary": (214, 198, 168), "secondary": (162, 146, 118), "highlight": (244, 236, 218), "outline": (78, 66, 50),
        "wrap_col": (48, 128, 72), "band_dark": (34, 88, 48), "band_light": (78, 178, 104),
        "pouch_col": (92, 64, 38), "gem_col": (112, 234, 138), "aura_col": None, "effect": "none",
    },
    {
        "id": 2, "key": "ironwood_siege", "name": "Ironwood Siege", "tier": "COMMON", "tier_color": (182, 204, 224),
        "price": 320, "style": "runic_arch",
        "primary": (98, 92, 88), "secondary": (62, 58, 56), "highlight": (148, 142, 136), "outline": (28, 26, 26),
        "wrap_col": (156, 164, 176), "band_dark": (54, 48, 46), "band_light": (112, 98, 90),
        "pouch_col": (72, 62, 56), "gem_col": (224, 152, 58), "aura_col": None, "effect": "none",
    },
    {
        "id": 3, "key": "mahogany_marksman", "name": "Mahogany Sniper", "tier": "COMMON", "tier_color": (182, 204, 224),
        "price": 400, "style": "classic_oak",
        "primary": (126, 44, 34), "secondary": (82, 24, 18), "highlight": (176, 78, 62), "outline": (40, 12, 10),
        "wrap_col": (228, 178, 64), "band_dark": (76, 22, 18), "band_light": (178, 52, 42),
        "pouch_col": (66, 28, 22), "gem_col": (255, 196, 66), "aura_col": None, "effect": "none",
    },
    {
        "id": 4, "key": "bamboo_shinobi", "name": "Bamboo Shinobi", "tier": "COMMON", "tier_color": (182, 204, 224),
        "price": 480, "style": "twin_blade",
        "primary": (116, 178, 72), "secondary": (76, 128, 42), "highlight": (176, 226, 124), "outline": (34, 62, 18),
        "wrap_col": (34, 38, 52), "band_dark": (38, 74, 26), "band_light": (112, 198, 76),
        "pouch_col": (42, 48, 62), "gem_col": (236, 72, 72), "aura_col": None, "effect": "leaves",
    },
    {
        "id": 5, "key": "copper_forge", "name": "Copper Automaton", "tier": "COMMON", "tier_color": (182, 204, 224),
        "price": 540, "style": "mecha_claw",
        "primary": (198, 114, 66), "secondary": (136, 70, 36), "highlight": (244, 168, 118), "outline": (68, 32, 14),
        "wrap_col": (68, 142, 134), "band_dark": (108, 52, 24), "band_light": (224, 132, 72),
        "pouch_col": (98, 52, 28), "gem_col": (82, 236, 222), "aura_col": None, "effect": "sparks",
    },
    {
        "id": 6, "key": "hunter_ebony", "name": "Ebony Stalker", "tier": "COMMON", "tier_color": (182, 204, 224),
        "price": 600, "style": "twin_blade",
        "primary": (52, 54, 66), "secondary": (30, 32, 42), "highlight": (96, 102, 122), "outline": (14, 14, 20),
        "wrap_col": (168, 42, 54), "band_dark": (28, 30, 40), "band_light": (196, 56, 72),
        "pouch_col": (36, 36, 46), "gem_col": (244, 68, 86), "aura_col": None, "effect": "none",
    },
    {
        "id": 7, "key": "redwood_titan", "name": "Redwood Goliath", "tier": "COMMON", "tier_color": (182, 204, 224),
        "price": 680, "style": "runic_arch",
        "primary": (158, 66, 38), "secondary": (104, 38, 18), "highlight": (212, 112, 74), "outline": (52, 18, 8),
        "wrap_col": (198, 164, 88), "band_dark": (92, 34, 18), "band_light": (214, 104, 52),
        "pouch_col": (88, 40, 22), "gem_col": (255, 178, 56), "aura_col": None, "effect": "none",
    },
    # --- TIER 2: ELEMENTAL FORGE (IDs 8–17) ---
    {
        "id": 8, "key": "magma_fork", "name": "Blazing Magma", "tier": "RARE", "tier_color": (82, 194, 255),
        "price": 850, "style": "horned_demon",
        "primary": (76, 32, 34), "secondary": (44, 16, 18), "highlight": (255, 116, 32), "outline": (24, 8, 10),
        "wrap_col": (248, 86, 26), "band_dark": (168, 34, 14), "band_light": (255, 168, 42),
        "pouch_col": (64, 24, 22), "gem_col": (255, 214, 62), "aura_col": (255, 96, 28), "effect": "flame",
    },
    {
        "id": 9, "key": "glacier_frostbow", "name": "Glacier Frostbow", "tier": "RARE", "tier_color": (82, 194, 255),
        "price": 950, "style": "crystal_spire",
        "primary": (108, 206, 248), "secondary": (58, 142, 204), "highlight": (222, 250, 255), "outline": (28, 72, 118),
        "wrap_col": (212, 244, 255), "band_dark": (48, 134, 206), "band_light": (168, 242, 255),
        "pouch_col": (66, 148, 206), "gem_col": (236, 254, 255), "aura_col": (124, 228, 255), "effect": "frost",
    },
    {
        "id": 10, "key": "stormcaller_volt", "name": "Stormcaller Volt", "tier": "RARE", "tier_color": (82, 194, 255),
        "price": 1050, "style": "twin_blade",
        "primary": (44, 72, 138), "secondary": (24, 42, 88), "highlight": (255, 236, 86), "outline": (14, 22, 52),
        "wrap_col": (255, 224, 62), "band_dark": (48, 118, 224), "band_light": (255, 246, 132),
        "pouch_col": (34, 52, 102), "gem_col": (255, 248, 128), "aura_col": (104, 206, 255), "effect": "lightning",
    },
    {
        "id": 11, "key": "emerald_vine", "name": "Emerald Overgrowth", "tier": "RARE", "tier_color": (82, 194, 255),
        "price": 1150, "style": "dragon_fang",
        "primary": (38, 158, 86), "secondary": (22, 104, 54), "highlight": (122, 246, 158), "outline": (12, 54, 26),
        "wrap_col": (146, 98, 48), "band_dark": (24, 118, 56), "band_light": (92, 248, 142),
        "pouch_col": (42, 112, 62), "gem_col": (72, 255, 168), "aura_col": (62, 234, 132), "effect": "leaves",
    },
    {
        "id": 12, "key": "pharaoh_sand", "name": "Sun Pharaoh Relic", "tier": "RARE", "tier_color": (82, 194, 255),
        "price": 1250, "style": "runic_arch",
        "primary": (228, 184, 74), "secondary": (166, 122, 34), "highlight": (255, 236, 154), "outline": (86, 56, 14),
        "wrap_col": (36, 124, 192), "band_dark": (148, 98, 24), "band_light": (255, 214, 84),
        "pouch_col": (44, 102, 166), "gem_col": (68, 224, 242), "aura_col": (255, 208, 72), "effect": "sparkle",
    },
    {
        "id": 13, "key": "coral_trident", "name": "Atlantean Coral", "tier": "RARE", "tier_color": (82, 194, 255),
        "price": 1350, "style": "angelic_wing",
        "primary": (242, 108, 102), "secondary": (176, 62, 68), "highlight": (255, 178, 168), "outline": (88, 28, 34),
        "wrap_col": (48, 198, 212), "band_dark": (34, 134, 156), "band_light": (108, 244, 252),
        "pouch_col": (52, 154, 172), "gem_col": (124, 252, 244), "aura_col": (72, 222, 236), "effect": "bubbles",
    },
    {
        "id": 14, "key": "venom_fang", "name": "Venom Fang", "tier": "RARE", "tier_color": (82, 194, 255),
        "price": 1450, "style": "dragon_fang",
        "primary": (62, 92, 36), "secondary": (36, 56, 20), "highlight": (164, 252, 64), "outline": (18, 30, 10),
        "wrap_col": (118, 42, 168), "band_dark": (72, 142, 24), "band_light": (174, 255, 68),
        "pouch_col": (76, 32, 108), "gem_col": (176, 255, 72), "aura_col": (146, 242, 48), "effect": "bubbles",
    },
    {
        "id": 15, "key": "obsidian_crucible", "name": "Obsidian Crucible", "tier": "RARE", "tier_color": (82, 194, 255),
        "price": 1550, "style": "horned_demon",
        "primary": (44, 34, 58), "secondary": (24, 18, 34), "highlight": (148, 86, 218), "outline": (10, 8, 16),
        "wrap_col": (228, 84, 34), "band_dark": (92, 32, 148), "band_light": (255, 124, 42),
        "pouch_col": (36, 26, 48), "gem_col": (255, 108, 36), "aura_col": (182, 68, 255), "effect": "flame",
    },
    {
        "id": 16, "key": "typhoon_crest", "name": "Typhoon Gale", "tier": "RARE", "tier_color": (82, 194, 255),
        "price": 1650, "style": "angelic_wing",
        "primary": (64, 188, 174), "secondary": (36, 128, 122), "highlight": (184, 252, 242), "outline": (18, 66, 64),
        "wrap_col": (228, 248, 252), "band_dark": (34, 142, 134), "band_light": (148, 255, 242),
        "pouch_col": (42, 124, 122), "gem_col": (212, 255, 252), "aura_col": (104, 246, 232), "effect": "wind",
    },
    {
        "id": 17, "key": "terracotta_ruin", "name": "Ancient Stonehenge", "tier": "RARE", "tier_color": (82, 194, 255),
        "price": 1800, "style": "runic_arch",
        "primary": (146, 136, 126), "secondary": (98, 90, 82), "highlight": (198, 192, 184), "outline": (48, 44, 40),
        "wrap_col": (66, 214, 196), "band_dark": (62, 124, 118), "band_light": (102, 246, 224),
        "pouch_col": (84, 78, 72), "gem_col": (88, 252, 232), "aura_col": (78, 232, 212), "effect": "runes",
    },
    # --- TIER 3: ROYAL & MEDIEVAL (IDs 18–25) ---
    {
        "id": 18, "key": "paladin_gold", "name": "Paladin Goldcrest", "tier": "EPIC", "tier_color": (198, 108, 255),
        "price": 2100, "style": "angelic_wing",
        "primary": (246, 202, 64), "secondary": (182, 132, 24), "highlight": (255, 246, 178), "outline": (96, 62, 10),
        "wrap_col": (248, 250, 255), "band_dark": (188, 136, 24), "band_light": (255, 234, 112),
        "pouch_col": (204, 52, 56), "gem_col": (118, 228, 255), "aura_col": (255, 224, 92), "effect": "sparkle",
    },
    {
        "id": 19, "key": "silver_knight", "name": "Silver Templar", "tier": "EPIC", "tier_color": (198, 108, 255),
        "price": 2300, "style": "twin_blade",
        "primary": (198, 210, 228), "secondary": (132, 146, 168), "highlight": (246, 252, 255), "outline": (54, 62, 78),
        "wrap_col": (46, 98, 196), "band_dark": (72, 104, 158), "band_light": (162, 212, 255),
        "pouch_col": (48, 78, 142), "gem_col": (92, 198, 255), "aura_col": (176, 218, 255), "effect": "sparkle",
    },
    {
        "id": 20, "key": "crimson_warlord", "name": "Crimson Warlord", "tier": "EPIC", "tier_color": (198, 108, 255),
        "price": 2500, "style": "horned_demon",
        "primary": (186, 28, 42), "secondary": (118, 14, 24), "highlight": (252, 92, 98), "outline": (52, 8, 14),
        "wrap_col": (42, 38, 46), "band_dark": (136, 16, 28), "band_light": (255, 86, 96),
        "pouch_col": (46, 24, 28), "gem_col": (255, 206, 62), "aura_col": (248, 42, 62), "effect": "flame",
    },
    {
        "id": 21, "key": "sapphire_crown", "name": "Sapphire Sovereign", "tier": "EPIC", "tier_color": (198, 108, 255),
        "price": 2700, "style": "crystal_spire",
        "primary": (44, 108, 226), "secondary": (24, 64, 158), "highlight": (134, 198, 255), "outline": (12, 30, 82),
        "wrap_col": (246, 206, 74), "band_dark": (28, 78, 186), "band_light": (106, 198, 255),
        "pouch_col": (34, 68, 154), "gem_col": (168, 236, 255), "aura_col": (72, 162, 255), "effect": "sparkle",
    },
    {
        "id": 22, "key": "amethyst_archmage", "name": "Amethyst Archmage", "tier": "EPIC", "tier_color": (198, 108, 255),
        "price": 2950, "style": "crystal_spire",
        "primary": (146, 64, 224), "secondary": (92, 34, 158), "highlight": (222, 158, 255), "outline": (44, 14, 82),
        "wrap_col": (244, 204, 88), "band_dark": (108, 36, 186), "band_light": (218, 134, 255),
        "pouch_col": (82, 32, 136), "gem_col": (242, 178, 255), "aura_col": (188, 92, 255), "effect": "runes",
    },
    {
        "id": 23, "key": "rose_quartz_queen", "name": "Rose Quartz Queen", "tier": "EPIC", "tier_color": (198, 108, 255),
        "price": 3200, "style": "angelic_wing",
        "primary": (244, 134, 186), "secondary": (188, 78, 136), "highlight": (255, 212, 236), "outline": (98, 34, 70),
        "wrap_col": (255, 224, 118), "band_dark": (196, 72, 138), "band_light": (255, 178, 222),
        "pouch_col": (172, 68, 122), "gem_col": (255, 234, 248), "aura_col": (255, 138, 204), "effect": "petals",
    },
    {
        "id": 24, "key": "onyx_executioner", "name": "Onyx Dreadblade", "tier": "EPIC", "tier_color": (198, 108, 255),
        "price": 3450, "style": "twin_blade",
        "primary": (34, 36, 48), "secondary": (18, 18, 26), "highlight": (112, 118, 142), "outline": (6, 6, 12),
        "wrap_col": (196, 36, 64), "band_dark": (48, 14, 26), "band_light": (242, 54, 86),
        "pouch_col": (26, 22, 32), "gem_col": (255, 58, 86), "aura_col": (212, 34, 62), "effect": "sparks",
    },
    {
        "id": 25, "key": "jade_dragon", "name": "Jade Imperial", "tier": "EPIC", "tier_color": (198, 108, 255),
        "price": 3700, "style": "dragon_fang",
        "primary": (32, 192, 136), "secondary": (16, 128, 88), "highlight": (146, 255, 212), "outline": (10, 62, 42),
        "wrap_col": (248, 202, 68), "band_dark": (18, 132, 92), "band_light": (108, 255, 202),
        "pouch_col": (186, 38, 42), "gem_col": (255, 228, 98), "aura_col": (56, 242, 178), "effect": "sparkle",
    },
    # --- TIER 4: SCI-FI & CYBER (IDs 26–33) ---
    {
        "id": 26, "key": "cyber_neon", "name": "Cyber Neon Pulse", "tier": "LEGENDARY", "tier_color": (255, 192, 52),
        "price": 4200, "style": "cyber_rail",
        "primary": (26, 34, 58), "secondary": (14, 18, 34), "highlight": (56, 246, 255), "outline": (8, 12, 24),
        "wrap_col": (255, 48, 186), "band_dark": (28, 152, 224), "band_light": (72, 252, 255),
        "pouch_col": (34, 24, 62), "gem_col": (255, 76, 212), "aura_col": (64, 242, 255), "effect": "cyber",
    },
    {
        "id": 27, "key": "plasma_railgun", "name": "Plasma Railgun", "tier": "LEGENDARY", "tier_color": (255, 192, 52),
        "price": 4600, "style": "cyber_rail",
        "primary": (78, 92, 118), "secondary": (46, 56, 76), "highlight": (152, 232, 255), "outline": (22, 28, 42),
        "wrap_col": (52, 196, 255), "band_dark": (32, 122, 226), "band_light": (128, 236, 255),
        "pouch_col": (42, 54, 78), "gem_col": (118, 244, 255), "aura_col": (82, 212, 255), "effect": "lightning",
    },
    {
        "id": 28, "key": "holo_matrix", "name": "Holo-Matrix Prism", "tier": "LEGENDARY", "tier_color": (255, 192, 52),
        "price": 5000, "style": "crystal_spire",
        "primary": (24, 56, 48), "secondary": (12, 32, 28), "highlight": (78, 255, 164), "outline": (8, 22, 18),
        "wrap_col": (62, 248, 146), "band_dark": (26, 156, 86), "band_light": (116, 255, 178),
        "pouch_col": (18, 46, 38), "gem_col": (146, 255, 198), "aura_col": (68, 252, 154), "effect": "cyber",
    },
    {
        "id": 29, "key": "quantum_hyperion", "name": "Quantum Hyperion", "tier": "LEGENDARY", "tier_color": (255, 192, 52),
        "price": 5400, "style": "celestial_halo",
        "primary": (236, 242, 252), "secondary": (176, 190, 214), "highlight": (255, 255, 255), "outline": (68, 82, 108),
        "wrap_col": (255, 158, 36), "band_dark": (48, 134, 242), "band_light": (132, 226, 255),
        "pouch_col": (56, 72, 102), "gem_col": (255, 192, 58), "aura_col": (118, 214, 255), "effect": "orbit",
    },
    {
        "id": 30, "key": "mecha_claw", "name": "Mecha Titan Claw", "tier": "LEGENDARY", "tier_color": (255, 192, 52),
        "price": 5800, "style": "mecha_claw",
        "primary": (236, 168, 36), "secondary": (166, 108, 18), "highlight": (255, 224, 118), "outline": (58, 42, 16),
        "wrap_col": (46, 52, 66), "band_dark": (186, 62, 24), "band_light": (255, 158, 44),
        "pouch_col": (44, 50, 62), "gem_col": (255, 76, 56), "aura_col": (255, 166, 42), "effect": "sparks",
    },
    {
        "id": 31, "key": "synthwave_laser", "name": "Synthwave Overdrive", "tier": "LEGENDARY", "tier_color": (255, 192, 52),
        "price": 6200, "style": "cyber_rail",
        "primary": (108, 28, 146), "secondary": (58, 14, 88), "highlight": (255, 92, 214), "outline": (28, 8, 46),
        "wrap_col": (58, 232, 255), "band_dark": (198, 38, 162), "band_light": (255, 138, 234),
        "pouch_col": (46, 18, 72), "gem_col": (84, 248, 255), "aura_col": (255, 82, 204), "effect": "cyber",
    },
    {
        "id": 32, "key": "chrome_valkyrie", "name": "Chrome Valkyrie", "tier": "LEGENDARY", "tier_color": (255, 192, 52),
        "price": 6600, "style": "angelic_wing",
        "primary": (214, 224, 242), "secondary": (138, 154, 182), "highlight": (255, 255, 255), "outline": (48, 58, 78),
        "wrap_col": (62, 198, 255), "band_dark": (78, 148, 238), "band_light": (186, 244, 255),
        "pouch_col": (52, 76, 118), "gem_col": (122, 242, 255), "aura_col": (132, 228, 255), "effect": "sparkle",
    },
    {
        "id": 33, "key": "nano_stealth", "name": "Nano-Carbon Stealth", "tier": "LEGENDARY", "tier_color": (255, 192, 52),
        "price": 7000, "style": "mecha_claw",
        "primary": (42, 46, 56), "secondary": (22, 24, 32), "highlight": (88, 96, 116), "outline": (8, 10, 14),
        "wrap_col": (58, 244, 168), "band_dark": (24, 128, 88), "band_light": (78, 255, 186),
        "pouch_col": (24, 28, 36), "gem_col": (86, 255, 192), "aura_col": (56, 236, 164), "effect": "cyber",
    },
    # --- TIER 5: ANIME & MYTHIC (IDs 34–41) ---
    {
        "id": 34, "key": "limitless_gojo", "name": "Limitless Six-Eyes", "tier": "MYTHIC", "tier_color": (255, 92, 168),
        "price": 7600, "style": "celestial_halo",
        "primary": (22, 28, 52), "secondary": (12, 14, 30), "highlight": (128, 236, 255), "outline": (8, 10, 22),
        "wrap_col": (244, 250, 255), "band_dark": (56, 134, 248), "band_light": (198, 92, 255),
        "pouch_col": (28, 22, 58), "gem_col": (136, 242, 255), "aura_col": (152, 124, 255), "effect": "orbit",
    },
    {
        "id": 35, "key": "shrine_sukuna", "name": "Malevolent Shrine", "tier": "MYTHIC", "tier_color": (255, 92, 168),
        "price": 8000, "style": "horned_demon",
        "primary": (226, 214, 198), "secondary": (162, 148, 134), "highlight": (255, 246, 236), "outline": (42, 12, 18),
        "wrap_col": (212, 24, 46), "band_dark": (138, 12, 26), "band_light": (255, 64, 78),
        "pouch_col": (36, 10, 16), "gem_col": (255, 38, 58), "aura_col": (244, 32, 54), "effect": "flame",
    },
    {
        "id": 36, "key": "eclipse_yami", "name": "Dark-Light Equinox", "tier": "MYTHIC", "tier_color": (255, 92, 168),
        "price": 8400, "style": "twin_blade",
        "primary": (34, 18, 56), "secondary": (16, 8, 30), "highlight": (255, 228, 118), "outline": (10, 4, 20),
        "wrap_col": (176, 68, 255), "band_dark": (118, 32, 218), "band_light": (255, 232, 128),
        "pouch_col": (24, 12, 42), "gem_col": (255, 238, 148), "aura_col": (188, 86, 255), "effect": "runes",
    },
    {
        "id": 37, "key": "spirit_yuno", "name": "Four-Leaf Zephyr", "tier": "MYTHIC", "tier_color": (255, 92, 168),
        "price": 8800, "style": "angelic_wing",
        "primary": (32, 164, 96), "secondary": (16, 104, 58), "highlight": (158, 255, 202), "outline": (10, 52, 28),
        "wrap_col": (246, 212, 74), "band_dark": (24, 148, 86), "band_light": (128, 255, 192),
        "pouch_col": (24, 72, 48), "gem_col": (255, 232, 112), "aura_col": (92, 255, 174), "effect": "wind",
    },
    {
        "id": 38, "key": "antimagic_asta", "name": "Devil Union Slayer", "tier": "MYTHIC", "tier_color": (255, 92, 168),
        "price": 9200, "style": "horned_demon",
        "primary": (22, 16, 24), "secondary": (10, 6, 12), "highlight": (252, 44, 64), "outline": (6, 4, 8),
        "wrap_col": (244, 34, 56), "band_dark": (36, 8, 16), "band_light": (255, 58, 76),
        "pouch_col": (26, 10, 16), "gem_col": (255, 42, 62), "aura_col": (248, 34, 54), "effect": "lightning",
    },
    {
        "id": 39, "key": "leviathan_noelle", "name": "Sea-God Leviathan", "tier": "MYTHIC", "tier_color": (255, 92, 168),
        "price": 9600, "style": "dragon_fang",
        "primary": (36, 134, 224), "secondary": (18, 78, 162), "highlight": (146, 246, 255), "outline": (10, 38, 88),
        "wrap_col": (255, 214, 72), "band_dark": (24, 136, 212), "band_light": (104, 252, 246),
        "pouch_col": (22, 74, 148), "gem_col": (255, 224, 96), "aura_col": (78, 236, 255), "effect": "bubbles",
    },
    {
        "id": 40, "key": "sakura_katana", "name": "Sakura Blossom Blade", "tier": "MYTHIC", "tier_color": (255, 92, 168),
        "price": 10000, "style": "twin_blade",
        "primary": (248, 172, 206), "secondary": (198, 108, 152), "highlight": (255, 232, 244), "outline": (98, 42, 72),
        "wrap_col": (242, 204, 84), "band_dark": (192, 82, 136), "band_light": (255, 198, 226),
        "pouch_col": (82, 34, 62), "gem_col": (255, 224, 242), "aura_col": (255, 164, 206), "effect": "petals",
    },
    {
        "id": 41, "key": "phoenix_sunfire", "name": "Phoenix Sunfire", "tier": "MYTHIC", "tier_color": (255, 92, 168),
        "price": 10600, "style": "angelic_wing",
        "primary": (248, 96, 28), "secondary": (182, 42, 14), "highlight": (255, 228, 92), "outline": (92, 18, 8),
        "wrap_col": (255, 216, 62), "band_dark": (198, 56, 16), "band_light": (255, 204, 54),
        "pouch_col": (148, 36, 16), "gem_col": (255, 248, 168), "aura_col": (255, 142, 36), "effect": "flame",
    },
    # --- TIER 6: COSMIC & DIVINE (IDs 42–49) ---
    {
        "id": 42, "key": "solar_corona", "name": "Solaris Sun-God", "tier": "COSMIC", "tier_color": (92, 246, 255),
        "price": 11500, "style": "celestial_halo",
        "primary": (255, 188, 36), "secondary": (212, 108, 16), "highlight": (255, 252, 196), "outline": (108, 48, 8),
        "wrap_col": (255, 92, 28), "band_dark": (218, 98, 18), "band_light": (255, 238, 108),
        "pouch_col": (168, 68, 16), "gem_col": (255, 255, 224), "aura_col": (255, 212, 68), "effect": "flame",
    },
    {
        "id": 43, "key": "astral_nebula", "name": "Astral Nebula Void", "tier": "COSMIC", "tier_color": (92, 246, 255),
        "price": 12400, "style": "celestial_halo",
        "primary": (76, 36, 168), "secondary": (36, 16, 98), "highlight": (196, 148, 255), "outline": (16, 8, 48),
        "wrap_col": (92, 224, 255), "band_dark": (84, 34, 198), "band_light": (168, 132, 255),
        "pouch_col": (34, 18, 84), "gem_col": (168, 242, 255), "aura_col": (146, 96, 255), "effect": "orbit",
    },
    {
        "id": 44, "key": "chronos_clock", "name": "Chronos Timepiece", "tier": "COSMIC", "tier_color": (92, 246, 255),
        "price": 13200, "style": "runic_arch",
        "primary": (44, 196, 192), "secondary": (22, 126, 128), "highlight": (182, 255, 248), "outline": (12, 58, 62),
        "wrap_col": (248, 206, 68), "band_dark": (28, 142, 144), "band_light": (136, 255, 246),
        "pouch_col": (184, 136, 32), "gem_col": (255, 238, 138), "aura_col": (98, 248, 238), "effect": "runes",
    },
    {
        "id": 45, "key": "zeus_thunder", "name": "Zeus Olympus Bolt", "tier": "COSMIC", "tier_color": (92, 246, 255),
        "price": 14000, "style": "twin_blade",
        "primary": (248, 236, 168), "secondary": (198, 174, 86), "highlight": (255, 255, 236), "outline": (92, 76, 24),
        "wrap_col": (64, 186, 255), "band_dark": (54, 148, 242), "band_light": (255, 248, 124),
        "pouch_col": (42, 92, 168), "gem_col": (148, 238, 255), "aura_col": (255, 242, 108), "effect": "lightning",
    },
    {
        "id": 46, "key": "hades_reaper", "name": "Hades Soul-Reaper", "tier": "COSMIC", "tier_color": (92, 246, 255),
        "price": 15000, "style": "horned_demon",
        "primary": (26, 32, 48), "secondary": (12, 16, 26), "highlight": (88, 236, 255), "outline": (6, 8, 14),
        "wrap_col": (64, 212, 242), "band_dark": (22, 98, 138), "band_light": (98, 244, 255),
        "pouch_col": (18, 26, 42), "gem_col": (118, 248, 255), "aura_col": (72, 224, 255), "effect": "flame",
    },
    {
        "id": 47, "key": "seraphim_halo", "name": "Seraphim Ascension", "tier": "DIVINE", "tier_color": (255, 236, 118),
        "price": 16000, "style": "angelic_wing",
        "primary": (242, 248, 255), "secondary": (176, 208, 242), "highlight": (255, 255, 255), "outline": (68, 98, 148),
        "wrap_col": (255, 218, 74), "band_dark": (92, 184, 252), "band_light": (236, 252, 255),
        "pouch_col": (232, 186, 54), "gem_col": (152, 242, 255), "aura_col": (182, 238, 255), "effect": "orbit",
    },
    {
        "id": 48, "key": "supernova_star", "name": "Supernova Singularity", "tier": "DIVINE", "tier_color": (255, 236, 118),
        "price": 17000, "style": "celestial_halo",
        "primary": (18, 12, 38), "secondary": (8, 6, 20), "highlight": (255, 138, 248), "outline": (255, 218, 112),
        "wrap_col": (255, 122, 236), "band_dark": (146, 36, 238), "band_light": (255, 192, 255),
        "pouch_col": (28, 12, 54), "gem_col": (255, 248, 255), "aura_col": (236, 112, 255), "effect": "orbit",
    },
    {
        "id": 49, "key": "omega_sovereign", "name": "Omega Infinity Sovereign", "tier": "DIVINE", "tier_color": (255, 236, 118),
        "price": 18500, "style": "celestial_halo",
        "primary": (255, 218, 76), "secondary": (196, 126, 24), "highlight": (255, 254, 226), "outline": (86, 38, 124),
        "wrap_col": (122, 242, 255), "band_dark": (166, 58, 255), "band_light": (128, 248, 255),
        "pouch_col": (88, 32, 168), "gem_col": (124, 255, 236), "aura_col": (255, 224, 96), "effect": "orbit",
    },
]

SLINGSHOT_SKIN_BY_KEY: dict[str, dict] = {s["key"]: s for s in SLINGSHOT_SKINS}


def get_slingshot_skin(key: str | None) -> dict:
    if key and key in SLINGSHOT_SKIN_BY_KEY:
        return SLINGSHOT_SKIN_BY_KEY[key]
    return SLINGSHOT_SKINS[0]


def _draw_skin_ambient_aura(
    surface: pygame.Surface,
    ax: float,
    ay: float,
    by: float,
    skin: dict,
    anim_time: float,
    scale: float = 1.0,
) -> None:
    """Draw animated cosmic/elemental aura & specialty effects behind the slingshot."""
    aura = skin.get("aura_col")
    eff = skin.get("effect", "none")
    if aura is None and eff == "none":
        return

    cx = int(ax)
    cy = int((ay + by) * 0.52)
    rad = int(86 * scale)
    surf = pygame.Surface((rad * 2 + 24, rad * 2 + 24), pygame.SRCALPHA)
    mc = rad + 12

    if aura is not None:
        pulse = 0.85 + 0.15 * math.sin(anim_time * 4.2)
        pygame.draw.circle(surf, (*aura, int(28 * pulse)), (mc, mc), int(rad * 0.96 * pulse))
        pygame.draw.circle(surf, (*aura, int(46 * pulse)), (mc, mc), int(rad * 0.64 * pulse))

    if eff == "orbit" and aura is not None:
        # Rotating celestial infinity/orbital halo behind the fork!
        rot = anim_time * 1.4
        r_ring = int(52 * scale)
        pts = [
            (
                mc + math.cos(rot + k * (math.tau / 24.0)) * r_ring,
                mc - int(22 * scale) + math.sin(rot + k * (math.tau / 24.0)) * (r_ring * 0.42),
            )
            for k in range(24)
        ]
        pygame.draw.polygon(surf, (*aura, 155), pts, max(1, int(2 * scale)))
        for oi in range(3):
            oa = anim_time * 2.8 + oi * (math.tau / 3.0)
            ox = mc + math.cos(oa) * r_ring
            oy = mc - int(22 * scale) + math.sin(oa) * (r_ring * 0.42)
            pygame.draw.circle(surf, (255, 255, 255, 235), (int(ox), int(oy)), max(2, int(3.5 * scale)))
    elif eff == "runes" and aura is not None:
        rot = anim_time * 0.9
        r_ru = int(48 * scale)
        hx = [(mc + math.cos(rot + k * (math.tau / 6.0)) * r_ru, mc - int(18 * scale) + math.sin(rot + k * (math.tau / 6.0)) * r_ru) for k in range(6)]
        pygame.draw.polygon(surf, (*aura, 125), hx, max(1, int(2 * scale)))
        pygame.draw.circle(surf, (*aura, 95), (mc, mc - int(18 * scale)), int(r_ru * 1.12), 1)
    elif eff == "flame" and aura is not None:
        for fi in range(6):
            ph = (anim_time * 2.4 + fi * 0.43) % 1.0
            fx = mc + math.sin(anim_time * 5.0 + fi * 1.7) * (26 * scale)
            fy = mc + int((22 - ph * 86) * scale)
            fr = max(2, int((6.5 * (1.0 - ph)) * scale))
            pygame.draw.circle(surf, (*aura, int(195 * (1.0 - ph))), (int(fx), int(fy)), fr)
            pygame.draw.circle(surf, (255, 244, 168, int(215 * (1.0 - ph))), (int(fx), int(fy)), max(1, fr // 2))
    elif eff == "lightning" and aura is not None:
        for li in range(2):
            sx0 = mc + (-24 if li == 0 else 24) * scale
            sy0 = mc - 36 * scale
            pts = [(int(sx0), int(sy0))]
            for k in range(1, 5):
                jx = math.sin(anim_time * 38.0 + k * 3.1 + li * 5.0) * (10 * scale)
                pts.append((int(sx0 + jx), int(sy0 + k * 14 * scale)))
            pygame.draw.lines(surf, (*aura, 195), False, pts, max(1, int(2 * scale)))
            pygame.draw.lines(surf, (255, 255, 255, 235), False, pts, 1)
    elif eff in ("frost", "sparkle", "petals", "bubbles", "leaves", "cyber", "wind", "sparks"):
        pcol = aura or skin["gem_col"]
        for pi in range(7):
            ph = (anim_time * 1.35 + pi * 0.37) % 1.0
            ang = pi * 1.2 + anim_time * 1.8
            px = mc + math.cos(ang) * (34 * scale)
            py = mc + int((28 - ph * 92) * scale)
            al = int(205 * math.sin(ph * math.pi))
            pr = max(2, int(3.4 * scale))
            if eff in ("sparkle", "frost"):
                pygame.draw.line(surf, (*pcol, al), (int(px - pr * 1.6), int(py)), (int(px + pr * 1.6), int(py)), 1)
                pygame.draw.line(surf, (*pcol, al), (int(px), int(py - pr * 1.6)), (int(px), int(py + pr * 1.6)), 1)
            elif eff == "bubbles":
                pygame.draw.circle(surf, (*pcol, al), (int(px), int(py)), pr + 1, 1)
            else:
                pygame.draw.circle(surf, (*pcol, al), (int(px), int(py)), pr)

    surface.blit(surf, (cx - mc, cy - mc))


def _fork_polygons(
    bx: float,
    by: float,
    ax: float,
    ay: float,
    style: str,
    scale: float = 1.0,
) -> tuple[list[tuple[float, float]], list[tuple[float, float]], list[tuple[float, float]]]:
    """Compute sculpted (trunk, back_prong, front_prong) polygons tailored to the skin's style."""
    s = scale
    y_crotch = by - 64.0 * s

    # Sculpted curved pedestal trunk (wider anchored base tapering cleanly up to the Y-crotch!)
    trunk = [
        (bx - 18.0 * s, by + 3.0 * s),
        (bx + 18.0 * s, by + 3.0 * s),
        (bx + 13.5 * s, by - 16.0 * s),
        (bx + 10.5 * s, y_crotch + 4.0 * s),
        (bx + 12.5 * s, y_crotch - 6.0 * s),
        (bx - 12.5 * s, y_crotch - 6.0 * s),
        (bx - 10.5 * s, y_crotch + 4.0 * s),
        (bx - 13.5 * s, by - 16.0 * s),
    ]

    if style == "horned_demon":
        # Curved sweeping demon-horn prongs!
        back_p = [
            (bx - 3.0 * s, y_crotch + 2.0 * s),
            (bx + 12.0 * s, y_crotch + 2.0 * s),
            (ax + 30.0 * s, ay + 22.0 * s),
            (ax + 29.0 * s, ay - 16.0 * s),
            (ax + 19.0 * s, ay - 26.0 * s),
            (ax + 15.0 * s, ay - 6.0 * s),
            (ax + 12.0 * s, ay + 16.0 * s),
        ]
        front_p = [
            (bx - 12.0 * s, y_crotch + 2.0 * s),
            (bx + 3.0 * s, y_crotch + 2.0 * s),
            (ax - 12.0 * s, ay + 18.0 * s),
            (ax - 14.0 * s, ay - 4.0 * s),
            (ax - 22.0 * s, ay - 24.0 * s),
            (ax - 30.0 * s, ay - 10.0 * s),
            (ax - 28.0 * s, ay + 24.0 * s),
        ]
    elif style == "angelic_wing":
        # Sweeping feathered/winged crescent prongs!
        back_p = [
            (bx - 2.0 * s, y_crotch + 2.0 * s),
            (bx + 12.0 * s, y_crotch),
            (ax + 34.0 * s, ay + 26.0 * s),
            (ax + 38.0 * s, ay - 2.0 * s),
            (ax + 24.0 * s, ay - 20.0 * s),
            (ax + 11.0 * s, ay - 10.0 * s),
            (ax + 14.0 * s, ay + 16.0 * s),
        ]
        front_p = [
            (bx - 12.0 * s, y_crotch),
            (bx + 2.0 * s, y_crotch + 2.0 * s),
            (ax - 12.0 * s, ay + 18.0 * s),
            (ax - 10.0 * s, ay - 8.0 * s),
            (ax - 26.0 * s, ay - 18.0 * s),
            (ax - 38.0 * s, ay + 2.0 * s),
            (ax - 32.0 * s, ay + 28.0 * s),
        ]
    elif style == "twin_blade":
        # Razor-sharp angled katana / twin-blade fork!
        back_p = [
            (bx - 2.0 * s, y_crotch + 2.0 * s),
            (bx + 11.0 * s, y_crotch + 2.0 * s),
            (ax + 29.0 * s, ay - 24.0 * s),
            (ax + 17.0 * s, ay - 14.0 * s),
            (ax + 10.0 * s, ay - 2.0 * s),
        ]
        front_p = [
            (bx - 11.0 * s, y_crotch + 2.0 * s),
            (bx + 2.0 * s, y_crotch + 2.0 * s),
            (ax - 9.0 * s, ay + 2.0 * s),
            (ax - 18.0 * s, ay - 10.0 * s),
            (ax - 29.0 * s, ay - 20.0 * s),
        ]
    elif style == "crystal_spire":
        # Faceted crystalline diamond prongs!
        back_p = [
            (bx - 3.0 * s, y_crotch + 2.0 * s),
            (bx + 11.0 * s, y_crotch + 2.0 * s),
            (ax + 28.0 * s, ay + 12.0 * s),
            (ax + 24.0 * s, ay - 20.0 * s),
            (ax + 12.0 * s, ay - 12.0 * s),
            (ax + 10.0 * s, ay + 14.0 * s),
        ]
        front_p = [
            (bx - 11.0 * s, y_crotch + 2.0 * s),
            (bx + 3.0 * s, y_crotch + 2.0 * s),
            (ax - 9.0 * s, ay + 16.0 * s),
            (ax - 11.0 * s, ay - 8.0 * s),
            (ax - 24.0 * s, ay - 18.0 * s),
            (ax - 28.0 * s, ay + 14.0 * s),
        ]
    elif style in ("cyber_rail", "mecha_claw"):
        # Angular sci-fi rail / mechanical pincer prongs!
        back_p = [
            (bx - 2.0 * s, y_crotch + 2.0 * s),
            (bx + 12.0 * s, y_crotch + 2.0 * s),
            (ax + 29.0 * s, ay + 22.0 * s),
            (ax + 27.0 * s, ay - 14.0 * s),
            (ax + 13.0 * s, ay - 14.0 * s),
            (ax + 14.0 * s, ay + 16.0 * s),
        ]
        front_p = [
            (bx - 12.0 * s, y_crotch + 2.0 * s),
            (bx + 2.0 * s, y_crotch + 2.0 * s),
            (ax - 13.0 * s, ay + 18.0 * s),
            (ax - 12.0 * s, ay - 10.0 * s),
            (ax - 27.0 * s, ay - 10.0 * s),
            (ax - 29.0 * s, ay + 24.0 * s),
        ]
    elif style == "dragon_fang":
        # Serrated organic dragon-fang prongs!
        back_p = [
            (bx - 3.0 * s, y_crotch + 2.0 * s),
            (bx + 12.0 * s, y_crotch + 2.0 * s),
            (ax + 26.0 * s, ay + 18.0 * s),
            (ax + 32.0 * s, ay + 4.0 * s),
            (ax + 24.0 * s, ay - 20.0 * s),
            (ax + 12.0 * s, ay - 6.0 * s),
            (ax + 11.0 * s, ay + 18.0 * s),
        ]
        front_p = [
            (bx - 12.0 * s, y_crotch + 2.0 * s),
            (bx + 3.0 * s, y_crotch + 2.0 * s),
            (ax - 10.0 * s, ay + 20.0 * s),
            (ax - 11.0 * s, ay - 4.0 * s),
            (ax - 25.0 * s, ay - 18.0 * s),
            (ax - 32.0 * s, ay + 6.0 * s),
            (ax - 26.0 * s, ay + 20.0 * s),
        ]
    else:
        # Sculpted ergonomic curved Y-fork (classic_oak, runic_arch, celestial_halo)!
        back_p = [
            (bx - 3.0 * s, y_crotch + 2.0 * s),
            (bx + 11.0 * s, y_crotch + 2.0 * s),
            (ax + 25.0 * s, ay + 18.0 * s),
            (ax + 24.0 * s, ay - 13.0 * s),
            (ax + 10.0 * s, ay - 13.0 * s),
            (ax + 11.0 * s, ay + 14.0 * s),
        ]
        front_p = [
            (bx - 11.0 * s, y_crotch + 2.0 * s),
            (bx + 3.0 * s, y_crotch + 2.0 * s),
            (ax - 10.0 * s, ay + 18.0 * s),
            (ax - 9.0 * s, ay - 8.0 * s),
            (ax - 24.0 * s, ay - 8.0 * s),
            (ax - 25.0 * s, ay + 20.0 * s),
        ]

    return trunk, back_p, front_p


def draw_slingshot_back_layer(
    surface: pygame.Surface,
    bx: float,
    by: float,
    ax: float,
    ay: float,
    back_tip: tuple[float, float],
    pouch_pt: tuple[float, float],
    pull_ratio: float,
    skin: dict,
    anim_time: float = 0.0,
    scale: float = 1.0,
    titan_buff: bool = False,
) -> None:
    """Render upgraded 3D-shaded slingshot base mount, ambient aura, back prong, trunk & back elastic band."""
    s = scale
    _draw_skin_ambient_aura(surface, ax, ay, by, skin, anim_time, scale=s)

    prim = skin["primary"]
    sec = skin["secondary"]
    hi = skin["highlight"]
    out = skin["outline"]
    wrap = skin["wrap_col"]
    gem = skin["gem_col"]
    b_dark = (188, 128, 18) if titan_buff else skin["band_dark"]
    b_light = (255, 232, 92) if titan_buff else skin["band_light"]

    trunk, back_p, _ = _fork_polygons(bx, by, ax, ay, skin["style"], scale=s)

    # 1. Soft Ground Shadow + Carved Stone/Metal Pedestal Collar!
    sh = pygame.Surface((int(88 * s), int(24 * s)), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (18, 28, 18, 118), (0, 0, int(88 * s), int(24 * s)))
    surface.blit(sh, (int(bx - 44 * s), int(by - 8 * s)))

    ped = [
        (bx - 27 * s, by + 5 * s),
        (bx + 27 * s, by + 5 * s),
        (bx + 22 * s, by - 9 * s),
        (bx - 22 * s, by - 9 * s),
    ]
    pygame.draw.polygon(surface, sec, ped)
    pygame.draw.line(surface, hi, (bx - 20 * s, by - 7 * s), (bx + 20 * s, by - 7 * s), max(1, int(2 * s)))
    pygame.draw.polygon(surface, out, ped, max(1, int(2 * s)))

    # 2. Back Fork Prong (darker shaded for crisp 3D depth) + Anchor Collar!
    pygame.draw.polygon(surface, sec, back_p)
    pygame.draw.polygon(surface, out, back_p, max(1, int(2 * s)))
    # Metallic/Wrapped anchor sleeve at back fork tip
    bt_x, bt_y = back_tip
    pygame.draw.rect(surface, wrap, (int(bt_x - 8 * s), int(bt_y - 5 * s), int(16 * s), int(11 * s)), border_radius=max(2, int(3 * s)))
    pygame.draw.rect(surface, out, (int(bt_x - 8 * s), int(bt_y - 5 * s), int(16 * s), int(11 * s)), max(1, int(1.5 * s)), border_radius=max(2, int(3 * s)))

    # 3. Sculpted 3D-Shaded Main Trunk + Specular Edge Highlight + Criss-Cross Handle Wrap + Center Gem!
    pygame.draw.polygon(surface, prim, trunk)
    # Right-side shadow bevel strip
    shade_poly = [
        (bx + 4 * s, by + 1 * s),
        (bx + 17 * s, by + 1 * s),
        (bx + 12 * s, by - 16 * s),
        (bx + 10 * s, by - 60 * s),
        (bx + 3 * s, by - 60 * s),
    ]
    pygame.draw.polygon(surface, sec, shade_poly)
    # Left-side specular rim highlight
    pygame.draw.line(surface, hi, (bx - 8 * s, by - 10 * s), (bx - 6 * s, by - 64 * s), max(2, int(3.2 * s)))
    # Crisp leather/metal grip wraps around trunk waist
    for wy in (by - 24 * s, by - 36 * s, by - 48 * s):
        pygame.draw.line(surface, wrap, (bx - 12 * s, wy - 2 * s), (bx + 12 * s, wy + 3 * s), max(2, int(4.0 * s)))
        pygame.draw.line(surface, out, (bx - 12 * s, wy + 1 * s), (bx + 12 * s, wy + 6 * s), max(1, int(1.2 * s)))
    pygame.draw.polygon(surface, out, trunk, max(1, int(2 * s)))

    # Radiant Emblem / Crest Gemstone nestled cleanly in the Y-crotch!
    gy = by - 64 * s
    gr = max(4, int(7.5 * s))
    pygame.draw.circle(surface, out, (int(bx), int(gy)), gr + max(1, int(2 * s)))
    pygame.draw.circle(surface, wrap, (int(bx), int(gy)), gr + max(1, int(1 * s)))
    dia = [(bx, gy - gr), (bx + gr * 0.82, gy), (bx, gy + gr), (bx - gr * 0.82, gy)]
    pygame.draw.polygon(surface, gem, dia)
    pygame.draw.polygon(surface, WHITE, [(bx, gy - gr * 0.52), (bx + gr * 0.36, gy - gr * 0.1), (bx, gy + gr * 0.1), (bx - gr * 0.36, gy - gr * 0.1)])

    # 4. Back Elastic Band (glows subtly at high pull tension!)
    band_w = max(3, int((9.5 - pull_ratio * 4.2) * s))
    p_pt = (int(pouch_pt[0]), int(pouch_pt[1]))
    bt_i = (int(bt_x), int(bt_y))
    if pull_ratio > 0.65 or titan_buff:
        glow_c = (255, 224, 86) if titan_buff else (skin.get("aura_col") or hi)
        pygame.draw.line(surface, glow_c, bt_i, p_pt, band_w + max(3, int(4 * s)))
    pygame.draw.line(surface, out, bt_i, p_pt, band_w + max(2, int(2.4 * s)))
    pygame.draw.line(surface, b_dark, bt_i, p_pt, band_w)
    pygame.draw.line(surface, b_light, bt_i, p_pt, max(1, band_w // 2))


def draw_slingshot_front_layer(
    surface: pygame.Surface,
    bx: float,
    by: float,
    ax: float,
    ay: float,
    front_tip: tuple[float, float],
    back_tip: tuple[float, float],
    pouch_edge: tuple[float, float] | None,
    pull_ratio: float,
    skin: dict,
    anim_time: float = 0.0,
    scale: float = 1.0,
    titan_buff: bool = False,
) -> None:
    """Render sculpted leather/energy pouch, front elastic band, and 3D-beveled front fork prong."""
    s = scale
    prim = skin["primary"]
    sec = skin["secondary"]
    hi = skin["highlight"]
    out = skin["outline"]
    wrap = skin["wrap_col"]
    pouch_c = skin["pouch_col"]
    gem = skin["gem_col"]
    b_dark = (188, 128, 18) if titan_buff else skin["band_dark"]
    b_light = (255, 232, 92) if titan_buff else skin["band_light"]

    ft_x, ft_y = front_tip
    ft_i = (int(ft_x), int(ft_y))
    band_w = max(3, int((9.5 - pull_ratio * 4.2) * s))

    # 1. Front Elastic Band + Detailed Sculpted Cradle Pouch!
    if pouch_edge is not None:
        pe_i = (int(pouch_edge[0]), int(pouch_edge[1]))
        if pull_ratio > 0.65 or titan_buff:
            glow_c = (255, 224, 86) if titan_buff else (skin.get("aura_col") or hi)
            pygame.draw.line(surface, glow_c, ft_i, pe_i, band_w + max(3, int(4 * s)))
        pygame.draw.line(surface, out, ft_i, pe_i, band_w + max(2, int(2.4 * s)))
        pygame.draw.line(surface, b_dark, ft_i, pe_i, band_w)
        pygame.draw.line(surface, b_light, ft_i, pe_i, max(1, band_w // 2))

        # Sculpted stitched leather / armored sling pouch!
        pr = max(6, int(10.5 * s))
        pygame.draw.circle(surface, out, pe_i, pr + max(1, int(2 * s)))
        pygame.draw.circle(surface, pouch_c, pe_i, pr)
        pygame.draw.circle(surface, hi, (pe_i[0] - int(2 * s), pe_i[1] - int(2 * s)), max(2, int(pr * 0.42)))
        pygame.draw.circle(surface, wrap, pe_i, pr, max(1, int(1.6 * s)))
        pygame.draw.circle(surface, gem, pe_i, max(2, int(2.8 * s)))
    else:
        mid_x = int((ft_x + back_tip[0]) * 0.5)
        mid_y = int((ft_y + back_tip[1]) * 0.5 + 8 * s)
        pygame.draw.line(surface, out, ft_i, (mid_x, mid_y), int(8 * s))
        pygame.draw.line(surface, b_light, ft_i, (mid_x, mid_y), int(5 * s))

    # 2. Front Fork Prong (crisp bevel highlight + anchor sleeve + tip jewel!)
    _, _, front_p = _fork_polygons(bx, by, ax, ay, skin["style"], scale=s)
    pygame.draw.polygon(surface, prim, front_p)
    # Specular outer-edge highlight along front prong
    pygame.draw.line(surface, hi, front_p[0], front_p[-2], max(2, int(3.0 * s)))
    pygame.draw.polygon(surface, out, front_p, max(1, int(2 * s)))

    # Front fork metallic anchor collar + glowing tip jewel!
    pygame.draw.rect(surface, wrap, (int(ft_x - 8 * s), int(ft_y - 5 * s), int(16 * s), int(11 * s)), border_radius=max(2, int(3 * s)))
    pygame.draw.rect(surface, out, (int(ft_x - 8 * s), int(ft_y - 5 * s), int(16 * s), int(11 * s)), max(1, int(1.5 * s)), border_radius=max(2, int(3 * s)))
    pygame.draw.circle(surface, gem, (int(ft_x - 2 * s), int(ft_y)), max(2, int(2.6 * s)))

    # Special Celestial Halo Crown floating cleanly above celestial_halo skins!
    if skin["style"] == "celestial_halo":
        hx = int(ax)
        hy = int(ay - 28 * s + math.sin(anim_time * 4.5) * 2.5 * s)
        pygame.draw.ellipse(surface, gem, (hx - int(22 * s), hy - int(5 * s), int(44 * s), int(10 * s)), max(1, int(2.2 * s)))
        pygame.draw.ellipse(surface, WHITE, (hx - int(18 * s), hy - int(3 * s), int(36 * s), int(6 * s)), 1)


def draw_slingshot_skin_preview(
    surface: pygame.Surface,
    cx: float,
    bottom_y: float,
    skin_key: str,
    anim_time: float = 0.0,
    scale: float = 0.72,
) -> None:
    """Render a complete standalone animated preview of any of the 50 slingshot skins for the Shop!"""
    skin = get_slingshot_skin(skin_key)
    ax = cx
    ay = bottom_y - 124.0 * scale
    back_tip = (ax + 16.0 * scale, ay - 3.0 * scale)
    front_tip = (ax - 16.0 * scale, ay + 3.0 * scale)
    pull_x = ax - (18.0 + math.sin(anim_time * 2.4) * 10.0) * scale
    pull_y = ay + (10.0 + math.cos(anim_time * 2.4) * 5.0) * scale
    pull_ratio = 0.25 + 0.15 * (0.5 + 0.5 * math.sin(anim_time * 2.4))

    draw_slingshot_back_layer(
        surface, cx, bottom_y, ax, ay, back_tip, (pull_x, pull_y), pull_ratio, skin, anim_time=anim_time, scale=scale
    )
    draw_slingshot_front_layer(
        surface, cx, bottom_y, ax, ay, front_tip, back_tip, (pull_x, pull_y), pull_ratio, skin, anim_time=anim_time, scale=scale
    )
