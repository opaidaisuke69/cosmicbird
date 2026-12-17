"""10 Hand-Crafted Procedural Colossal Boss & Mini-Boss Pig Designs for Cosmic Birds (Every 10th & 5th Level)."""

from __future__ import annotations

import math
import random
import pygame

from constants import GOLD, WHITE, fast_convert_alpha

_BOSS_ART_CACHE: dict[tuple, pygame.Surface] = {}
_BOSS_ART_CACHE_MAX = 160


BOSS_DESIGNS: list[dict] = [
    {
        "id": 0,
        "name": "Ironclad Warlord",
        "miniboss_name": "Ironclad Captain",
        "title": "Dreadnought Siege Commander",
        "theme": "fortress",
        "aura_color": (255, 146, 54),
        "accent_color": (212, 224, 240),
        "body_color": (106, 176, 68),
        "body_shade": (68, 126, 40),
        "snout_color": (146, 212, 98),
        "outline": (28, 54, 24),
        "eye_color": (255, 132, 34),
    },
    {
        "id": 1,
        "name": "Crimson Magma Overlord",
        "miniboss_name": "Magma Champion",
        "title": "Lord of the Volcanic Core",
        "theme": "volcano",
        "aura_color": (255, 86, 28),
        "accent_color": (255, 204, 66),
        "body_color": (64, 42, 46),
        "body_shade": (38, 22, 28),
        "snout_color": (124, 58, 44),
        "outline": (22, 10, 14),
        "eye_color": (255, 214, 62),
    },
    {
        "id": 2,
        "name": "Glacial Frost Emperor",
        "miniboss_name": "Frostbite Warden",
        "title": "Sovereign of Eternal Ice",
        "theme": "frost",
        "aura_color": (96, 234, 255),
        "accent_color": (218, 250, 255),
        "body_color": (98, 186, 226),
        "body_shade": (56, 128, 178),
        "snout_color": (156, 228, 250),
        "outline": (24, 62, 102),
        "eye_color": (168, 252, 255),
    },
    {
        "id": 3,
        "name": "Emerald Plague Alchemist",
        "miniboss_name": "Venom Brewer",
        "title": "Master of Corrosive Brews",
        "theme": "meadow",
        "aura_color": (136, 255, 62),
        "accent_color": (226, 255, 128),
        "body_color": (82, 184, 72),
        "body_shade": (44, 124, 42),
        "snout_color": (146, 236, 98),
        "outline": (20, 62, 20),
        "eye_color": (182, 255, 68),
    },
    {
        "id": 4,
        "name": "Thunder Shogun Pig",
        "miniboss_name": "Storm Samurai",
        "title": "Raijin of the Storm Clouds",
        "theme": "sunset",
        "aura_color": (118, 218, 255),
        "accent_color": (255, 224, 82),
        "body_color": (94, 178, 86),
        "body_shade": (56, 122, 54),
        "snout_color": (146, 220, 118),
        "outline": (26, 56, 34),
        "eye_color": (136, 244, 255),
    },
    {
        "id": 5,
        "name": "Pharaoh Sun-King Pig",
        "miniboss_name": "Solar Guardian",
        "title": "Immortal Ruler of the Dunes",
        "theme": "sunset",
        "aura_color": (255, 208, 64),
        "accent_color": (46, 122, 224),
        "body_color": (132, 192, 68),
        "body_shade": (88, 138, 36),
        "snout_color": (188, 224, 102),
        "outline": (48, 72, 20),
        "eye_color": (255, 232, 92),
    },
    {
        "id": 6,
        "name": "Abyssal Kraken Admiral",
        "miniboss_name": "Trench Corsair",
        "title": "Terror of the Sunken Deep",
        "theme": "frost",
        "aura_color": (46, 224, 236),
        "accent_color": (255, 198, 78),
        "body_color": (56, 152, 148),
        "body_shade": (30, 96, 104),
        "snout_color": (104, 206, 196),
        "outline": (14, 48, 56),
        "eye_color": (98, 254, 248),
    },
    {
        "id": 7,
        "name": "Obsidian Demon Lord",
        "miniboss_name": "Hellfire Oni",
        "title": "Overlord of Crimson Abyss",
        "theme": "volcano",
        "aura_color": (246, 44, 72),
        "accent_color": (255, 118, 82),
        "body_color": (56, 36, 52),
        "body_shade": (30, 16, 32),
        "snout_color": (112, 56, 72),
        "outline": (16, 6, 16),
        "eye_color": (255, 58, 78),
    },
    {
        "id": 8,
        "name": "Celestial Chrono-Titan",
        "miniboss_name": "Aether Warden",
        "title": "Keeper of Shattered Time",
        "theme": "royal",
        "aura_color": (118, 212, 255),
        "accent_color": (255, 222, 96),
        "body_color": (84, 134, 208),
        "body_shade": (46, 82, 152),
        "snout_color": (136, 188, 246),
        "outline": (22, 42, 86),
        "eye_color": (255, 236, 128),
    },
    {
        "id": 9,
        "name": "Cosmic Void Sovereign",
        "miniboss_name": "Starlight Harbinger",
        "title": "Emperor of the Astral Void",
        "theme": "royal",
        "aura_color": (188, 96, 255),
        "accent_color": (255, 224, 98),
        "body_color": (66, 44, 126),
        "body_shade": (34, 20, 78),
        "snout_color": (118, 86, 184),
        "outline": (18, 10, 44),
        "eye_color": (132, 248, 255),
    },
]

assert len(BOSS_DESIGNS) == 10, f"Expected 10 boss designs, got {len(BOSS_DESIGNS)}"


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
) -> None:
    """Render one of the 10 distinct hand-crafted Colossal Boss / Mini-Boss Pig designs (HD supersampled & cached!)."""
    cfg = get_boss_design(boss_design_id)
    bid = int(cfg["id"])
    r = max(14, int(round(radius)))
    lx_q = int(round(look_offset[0] * 3.0))
    ly_q = int(round(look_offset[1] * 3.0))
    anim_q = 0 if (anim_phase == 0.0 or r <= 24) else (int(anim_phase * 8.0) % 24)
    ck = (bid, r, bool(is_miniboss), damage_stage, bool(panic), lx_q, ly_q, anim_q, bool(knocked_out), frost_tint > 0.0, hit_flash > 0.0)
    img = _BOSS_ART_CACHE.get(ck)
    if img is None:
        q_anim = (anim_q / 8.0) if anim_q > 0 else 0.0
        # 1.5x supersampled anti-aliasing for crisp HD boss art!
        r_hi = int(round(r * 1.5)) if r <= 68 else r
        raw = _render_boss_base_surface(
            cfg, bid, r_hi, is_miniboss, damage_stage, panic, (lx_q / 3.0, ly_q / 3.0), q_anim,
            hit_flash if hit_flash > 0.0 else 0.0, 1.0 if frost_tint > 0.0 else 0.0, knocked_out,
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
) -> pygame.Surface:
    sc = r / 58.0
    canvas_sz = int(r * 4.8) + 28
    mid = canvas_sz // 2
    img = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)

    aura = cfg["aura_color"]
    accent = cfg["accent_color"]
    body = cfg["body_color"]
    shade = cfg["body_shade"]
    snout = cfg["snout_color"]
    outline = cfg["outline"]
    eye_col = cfg["eye_color"]
    pulse = 0.88 + 0.12 * math.sin(anim_phase * 4.5)

    # 1. BOSS-SPECIFIC BACKDROP AURA & SILHOUETTE APPENDAGES (Behind Body!)
    if not knocked_out:
        pygame.draw.circle(img, (*aura, int(44 * pulse)), (mid, mid), int(r * (1.72 if not is_miniboss else 1.48) * pulse))
        pygame.draw.circle(img, (*aura, int(86 * pulse)), (mid, mid), int(r * 1.28), max(2, int(3.2 * sc)))

    if bid == 0:  # Ironclad Warlord: Twin riveted steel pauldrons + spiked dreadnought back-plates!
        for sd in (-1, 1):
            p_pts = [
                (mid + sd * int(r * 0.78), mid - int(r * 0.15)),
                (mid + sd * int(r * 1.36), mid + int(r * 0.10)),
                (mid + sd * int(r * 1.24), mid + int(r * 0.62)),
                (mid + sd * int(r * 0.72), mid + int(r * 0.52)),
            ]
            pygame.draw.polygon(img, (72, 82, 98), p_pts)
            pygame.draw.polygon(img, (212, 224, 240), p_pts, max(2, int(2.4 * sc)))
            # Pauldron spikes
            sp = [(mid + sd * int(r * 1.18), mid + int(r * 0.04)), (mid + sd * int(r * 1.56), mid - int(r * 0.18)), (mid + sd * int(r * 1.28), mid + int(r * 0.24))]
            pygame.draw.polygon(img, (226, 236, 248), sp)
            pygame.draw.polygon(img, (34, 42, 54), sp, 1)
    elif bid == 1:  # Crimson Magma Overlord: Blazing volcanic flame spikes radiating behind!
        for k in range(10):
            ang = -math.pi * 0.92 + k * (math.pi * 0.92 / 4.5)
            fl_h = r * (1.42 + 0.16 * math.sin(anim_phase * 8.0 + k))
            fl = [
                (mid + math.cos(ang - 0.18) * (r * 0.92), mid + math.sin(ang - 0.18) * (r * 0.92)),
                (mid + math.cos(ang) * fl_h, mid + math.sin(ang) * fl_h),
                (mid + math.cos(ang + 0.18) * (r * 0.92), mid + math.sin(ang + 0.18) * (r * 0.92)),
            ]
            pygame.draw.polygon(img, (255, 86, 28, 215), fl)
            pygame.draw.polygon(img, (255, 222, 88, 235), fl, 1)
    elif bid == 2:  # Glacial Frost Emperor: Orbiting translucent diamond ice shards!
        for k in range(6):
            ang = anim_phase * 1.6 + k * (math.tau / 6.0)
            ix = mid + math.cos(ang) * (r * 1.44)
            iy = mid + math.sin(ang) * (r * 1.12)
            sh = [(ix, iy - int(11 * sc)), (ix + int(6 * sc), iy), (ix, iy + int(11 * sc)), (ix - int(6 * sc), iy)]
            pygame.draw.polygon(img, (124, 238, 255, 215), sh)
            pygame.draw.polygon(img, WHITE, sh, 1)
    elif bid == 3:  # Emerald Plague Alchemist: Bubbling toxic aura rings!
        for k in range(8):
            ba = anim_phase * 2.2 + k * (math.tau / 8.0)
            bx = mid + math.cos(ba) * (r * 1.32)
            by = mid + math.sin(ba) * (r * 1.15) - abs(math.sin(anim_phase * 3.0 + k)) * 10 * sc
            pygame.draw.circle(img, (132, 255, 64, 175), (int(bx), int(by)), max(4, int(8 * sc)))
            pygame.draw.circle(img, (232, 255, 168), (int(bx), int(by)), max(4, int(8 * sc)), 1)
    elif bid == 4:  # Thunder Shogun: Raijin Thunder Drum Ring + crackling lightning arcs!
        drum_r = int(r * 1.42)
        pygame.draw.circle(img, (255, 218, 78, 178), (mid, mid - int(r * 0.15)), drum_r, max(2, int(3 * sc)))
        for k in range(6):
            da = -math.pi * 0.85 + k * (math.pi * 0.7 / 5.0)
            dx = mid + math.cos(da) * drum_r
            dy = mid - int(r * 0.15) + math.sin(da) * drum_r
            dr = max(6, int(13 * sc))
            pygame.draw.circle(img, (176, 46, 56), (int(dx), int(dy)), dr)
            pygame.draw.circle(img, (248, 232, 186), (int(dx), int(dy)), max(3, int(dr * 0.68)))
            pygame.draw.circle(img, GOLD, (int(dx), int(dy)), dr, 2)
    elif bid == 5:  # Pharaoh Sun-King: Blazing Rotating Solar Halo Sun-Disc behind head!
        sr = int(r * 1.48)
        pygame.draw.circle(img, (255, 206, 56, 92), (mid, mid - int(r * 0.18)), sr)
        for k in range(12):
            ra = anim_phase * 0.9 + k * (math.tau / 12.0)
            p1 = (mid + math.cos(ra) * (r * 0.95), mid - int(r * 0.18) + math.sin(ra) * (r * 0.95))
            p2 = (mid + math.cos(ra) * (r * 1.66), mid - int(r * 0.18) + math.sin(ra) * (r * 1.66))
            pygame.draw.line(img, (255, 228, 98, 224), p1, p2, max(2, int(4 * sc)))
        pygame.draw.circle(img, (255, 224, 92), (mid, mid - int(r * 0.18)), int(r * 1.24), max(2, int(3.5 * sc)))
    elif bid == 6:  # Abyssal Kraken Admiral: 6 Curling Animated Kraken Tentacles!
        for sd in (-1, 1):
            for ti in range(3):
                pts_t = []
                base_a = (0.35 + ti * 0.36) if sd > 0 else (math.pi - 0.35 - ti * 0.36)
                for k in range(8):
                    f = k / 7.0
                    a_t = base_a + math.sin(anim_phase * 4.5 + ti * 1.4 + f * 3.2) * 0.34 * sd
                    rad_t = r * (0.82 + f * 0.92)
                    pts_t.append((mid + math.cos(a_t) * rad_t, mid + int(r * 0.12) + math.sin(a_t) * rad_t))
                pygame.draw.lines(img, (24, 108, 128), False, pts_t, max(4, int(11 * sc)))
                pygame.draw.lines(img, (72, 232, 238), False, pts_t, max(2, int(4 * sc)))
    elif bid == 7:  # Obsidian Demon Lord: Jagged Crimson-Black Hellfire Mantle!
        for sd in (-1, 1):
            wing = [
                (mid + sd * int(r * 0.62), mid - int(r * 0.10)),
                (mid + sd * int(r * 1.54), mid - int(r * 0.72)),
                (mid + sd * int(r * 1.32), mid + int(r * 0.04)),
                (mid + sd * int(r * 1.62), mid + int(r * 0.36)),
                (mid + sd * int(r * 0.74), mid + int(r * 0.56)),
            ]
            pygame.draw.polygon(img, (24, 10, 22), wing)
            pygame.draw.polygon(img, (248, 48, 72), wing, max(2, int(2.6 * sc)))
    elif bid == 8:  # Celestial Chrono-Titan: Spinning Golden Astrolabe Clockwork Halo!
        cr = int(r * 1.48)
        pygame.draw.circle(img, (38, 74, 154, 104), (mid, mid - int(r * 0.12)), cr)
        pygame.draw.circle(img, GOLD, (mid, mid - int(r * 0.12)), cr, max(2, int(3.5 * sc)))
        pygame.draw.circle(img, (132, 232, 255), (mid, mid - int(r * 0.12)), int(cr * 0.84), max(1, int(2 * sc)))
        for k in range(12):
            ka = anim_phase * 0.5 + k * (math.tau / 12.0)
            p1 = (mid + math.cos(ka) * (cr * 0.84), mid - int(r * 0.12) + math.sin(ka) * (cr * 0.84))
            p2 = (mid + math.cos(ka) * cr, mid - int(r * 0.12) + math.sin(ka) * cr)
            pygame.draw.line(img, GOLD, p1, p2, 2)
    elif bid == 9:  # Cosmic Void Sovereign: Tilted Galaxy Ring + Orbiting Stars + Royal Void Mantle!
        gal_rx = int(r * 1.72)
        gal_ry = max(10, int(r * 0.46))
        pygame.draw.ellipse(img, (158, 78, 255, 198), (mid - gal_rx, mid - gal_ry, gal_rx * 2, gal_ry * 2), max(3, int(5 * sc)))
        pygame.draw.ellipse(img, (255, 224, 106, 224), (mid - int(gal_rx * 0.88), mid - int(gal_ry * 0.85), int(gal_rx * 1.76), int(gal_ry * 1.70)), max(1, int(2 * sc)))
        for k in range(6):
            ga = anim_phase * 2.4 + k * (math.tau / 6.0)
            gx = mid + math.cos(ga) * gal_rx
            gy = mid + math.sin(ga) * gal_ry
            pygame.draw.circle(img, WHITE if k % 2 == 0 else GOLD, (int(gx), int(gy)), max(2, int(4.5 * sc)))

    # 2. SCULPTED 3D BOSS PIG BODY + EARS!
    ear_r = max(5, int(r * 0.25))
    for sd in (-1, 1):
        ex = mid + int(sd * r * 0.72)
        ey = mid - int(r * 0.66)
        pygame.draw.circle(img, shade, (ex, ey), ear_r + 2)
        pygame.draw.circle(img, body, (ex, ey), ear_r)
        pygame.draw.circle(img, outline, (ex, ey), ear_r, 2)

    pygame.draw.circle(img, shade, (mid, mid), r)
    pygame.draw.circle(img, body, (mid - int(r * 0.05), mid - int(r * 0.06)), int(r * 0.93))
    hi = (min(255, body[0] + 54), min(255, body[1] + 54), min(255, body[2] + 54))
    pygame.draw.ellipse(img, (*hi, 128), (mid - int(r * 0.56), mid - int(r * 0.76), int(r * 0.86), int(r * 0.44)))
    pygame.draw.circle(img, outline, (mid, mid), r, max(2, int(3.2 * sc)))

    # Body Surface Details for specific bosses (Lava fissures / Battle scars / Frost crystals)
    if bid == 1:  # Glowing magma veins across volcanic hide!
        for pts_v in (
            [(mid - int(r * 0.68), mid - int(r * 0.12)), (mid - int(r * 0.35), mid + int(r * 0.18)), (mid - int(r * 0.54), mid + int(r * 0.52))],
            [(mid + int(r * 0.62), mid - int(r * 0.08)), (mid + int(r * 0.36), mid + int(r * 0.22)), (mid + int(r * 0.56), mid + int(r * 0.54))],
        ):
            pygame.draw.lines(img, (255, 114, 32), False, pts_v, max(2, int(4 * sc)))
            pygame.draw.lines(img, (255, 232, 112), False, pts_v, max(1, int(1.6 * sc)))
    elif bid == 0:  # Battle scar across cheek
        pygame.draw.line(img, (54, 86, 34), (mid + int(r * 0.26), mid + int(r * 0.18)), (mid + int(r * 0.64), mid + int(r * 0.44)), max(2, int(3 * sc)))

    # Damage bruise/cracks when wounded!
    if damage_stage >= 1:
        pygame.draw.line(img, (38, 22, 48), (mid - int(r * 0.52), mid - int(r * 0.22)), (mid - int(r * 0.28), mid - int(r * 0.08)), max(2, int(2.6 * sc)))
    if damage_stage >= 2:
        pygame.draw.circle(img, (112, 54, 138, 175), (mid - int(r * 0.46), mid + int(r * 0.24)), max(5, int(r * 0.22)))

    # 3. FIERCE GLOWING BOSS EYES + ANGRY WARLORD BROWS!
    eye_r = max(5, int(r * 0.22))
    eye_y = mid - int(r * 0.08)
    lx, ly = look_offset
    for sd in (-1, 1):
        ex = mid + int(sd * r * 0.44)
        if knocked_out:
            pygame.draw.circle(img, WHITE, (ex, eye_y), eye_r + 1)
            d_x = max(3, eye_r - 2)
            pygame.draw.line(img, (24, 24, 30), (ex - d_x, eye_y - d_x), (ex + d_x, eye_y + d_x), 3)
            pygame.draw.line(img, (24, 24, 30), (ex - d_x, eye_y + d_x), (ex + d_x, eye_y - d_x), 3)
        else:
            pygame.draw.circle(img, (18, 14, 24), (ex, eye_y), eye_r + 2)
            pygame.draw.circle(img, eye_col, (ex, eye_y), eye_r)
            pup_r = max(2, int(eye_r * 0.46))
            px = int(ex + lx * (eye_r * 0.34))
            py = int(eye_y + ly * (eye_r * 0.34))
            pygame.draw.circle(img, (18, 12, 22), (px, py), pup_r)
            pygame.draw.circle(img, WHITE, (px - 1, py - 1), max(1, pup_r // 2))
            if bid == 3:  # Plague Alchemist brass goggles rim!
                pygame.draw.circle(img, (196, 152, 58), (ex, eye_y), eye_r + 4, max(2, int(3.2 * sc)))

        # Fierce slanted angry boss brows!
        brow_y = eye_y - eye_r - int(3 * sc)
        pygame.draw.line(img, outline, (mid + sd * int(r * 0.68), brow_y - int(5 * sc)), (mid + sd * int(r * 0.20), brow_y + int(4 * sc)), max(3, int(4.5 * sc)))

    if bid == 7:  # Demon Lord glowing crimson third-eye rune on forehead!
        ty = mid - int(r * 0.46)
        pygame.draw.polygon(img, (255, 48, 72), [(mid, ty - int(9 * sc)), (mid + int(12 * sc), ty), (mid, ty + int(9 * sc)), (mid - int(12 * sc), ty)])
        pygame.draw.circle(img, (255, 236, 152), (mid, ty), max(2, int(4 * sc)))

    # 4. BOSS SNOUT + TWIN CURVED WAR-TUSKS + GRIMACE!
    sw = int(r * 0.68)
    sh = int(r * 0.48)
    srect = pygame.Rect(mid - sw // 2, mid - sh // 2 + int(r * 0.14), sw, sh)
    pygame.draw.ellipse(img, shade, srect.move(0, 3))
    pygame.draw.ellipse(img, snout, srect)
    pygame.draw.ellipse(img, outline, srect, max(2, int(2.6 * sc)))
    pygame.draw.ellipse(img, outline, (mid - int(sw * 0.30), srect.centery - int(sh * 0.22), max(4, int(sw * 0.21)), max(5, int(sh * 0.44))))
    pygame.draw.ellipse(img, outline, (mid + int(sw * 0.09), srect.centery - int(sh * 0.20), max(4, int(sw * 0.20)), max(5, int(sh * 0.40))))

    mouth_y = mid + int(r * 0.56)
    pygame.draw.arc(img, outline, (mid - int(r * 0.38), mouth_y - int(r * 0.12), int(r * 0.76), int(r * 0.28)), 0.15, math.pi - 0.15, max(2, int(3 * sc)))
    # Twin upward-curving ivory war-tusks!
    for sd in (-1, 1):
        tusk = [
            (mid + sd * int(r * 0.26), mouth_y + int(r * 0.06)),
            (mid + sd * int(r * 0.44), mouth_y - int(r * 0.14)),
            (mid + sd * int(r * 0.36), mouth_y + int(r * 0.12)),
        ]
        pygame.draw.polygon(img, (248, 246, 232), tusk)
        pygame.draw.polygon(img, outline, tusk, 1)

    # 5. ICONIC SIGNATURE HEADGEAR FOR EACH OF THE 10 BOSS DESIGNS!
    top_y = mid - r
    if bid == 0:  # Ironclad Warlord: Spiked Dreadnought Steel Helm!
        h_rect = pygame.Rect(mid - r - 4, top_y - int(r * 0.12), (r + 4) * 2, int(r * 0.96))
        h_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
        pygame.draw.ellipse(h_s, (58, 68, 84), h_rect)
        pygame.draw.ellipse(h_s, (112, 126, 146), h_rect.inflate(-6, -6))
        h_s.fill((0, 0, 0, 0), (0, mid - int(r * 0.26), canvas_sz, canvas_sz))
        pygame.draw.rect(h_s, (42, 50, 64), (mid - r - 5, mid - int(r * 0.34), (r + 5) * 2, int(12 * sc)), border_radius=4)
        img.blit(h_s, (0, 0))
        # Tall iron crown spike + side horns
        pygame.draw.polygon(img, (218, 228, 244), [(mid, top_y - int(r * 0.56)), (mid - int(11 * sc), top_y + int(4 * sc)), (mid + int(11 * sc), top_y + int(4 * sc))])
        pygame.draw.polygon(img, (38, 46, 60), [(mid, top_y - int(r * 0.56)), (mid - int(11 * sc), top_y + int(4 * sc)), (mid + int(11 * sc), top_y + int(4 * sc))], 2)
    elif bid == 1:  # Crimson Magma Overlord: Curved Volcanic Obsidian-Lava Crown Horns!
        for sd in (-1, 1):
            horn = [(mid + sd * int(r * 0.36), top_y + int(r * 0.16)), (mid + sd * int(r * 0.88), top_y - int(r * 0.14)), (mid + sd * int(r * 1.06), top_y - int(r * 0.62)), (mid + sd * int(r * 0.68), top_y - int(r * 0.26)), (mid + sd * int(r * 0.22), top_y + int(r * 0.04))]
            pygame.draw.polygon(img, (44, 24, 30), horn)
            pygame.draw.polygon(img, (255, 118, 34), horn, max(2, int(2.6 * sc)))
        crown = [(mid - int(r * 0.44), top_y + int(r * 0.14)), (mid - int(r * 0.28), top_y - int(r * 0.36)), (mid, top_y - int(r * 0.10)), (mid + int(r * 0.28), top_y - int(r * 0.36)), (mid + int(r * 0.44), top_y + int(r * 0.14))]
        pygame.draw.polygon(img, (255, 128, 32), crown)
        pygame.draw.polygon(img, (255, 232, 108), crown, 2)
    elif bid == 2:  # Glacial Frost Emperor: Jagged 5-Spire Diamond Ice-Crown + Icicle Beard!
        icrown = [
            (mid - int(r * 0.66), top_y + int(r * 0.18)), (mid - int(r * 0.78), top_y - int(r * 0.34)),
            (mid - int(r * 0.38), top_y - int(r * 0.04)), (mid - int(r * 0.24), top_y - int(r * 0.56)),
            (mid, top_y - int(r * 0.16)), (mid + int(r * 0.24), top_y - int(r * 0.56)),
            (mid + int(r * 0.38), top_y - int(r * 0.04)), (mid + int(r * 0.78), top_y - int(r * 0.34)),
            (mid + int(r * 0.66), top_y + int(r * 0.18)),
        ]
        pygame.draw.polygon(img, (124, 238, 255, 236), icrown)
        pygame.draw.polygon(img, WHITE, icrown, 2)
        for ox_i in (-0.32, 0.0, 0.32):
            ix = mid + int(r * ox_i)
            pygame.draw.polygon(img, (186, 248, 255), [(ix - int(8 * sc), mid + int(r * 0.88)), (ix, mid + int(r * 1.24)), (ix + int(8 * sc), mid + int(r * 0.88))])
    elif bid == 3:  # Emerald Plague Alchemist: Bubbling Alchemy Vial Crown!
        pygame.draw.rect(img, (72, 58, 42), (mid - int(r * 0.56), top_y - int(r * 0.04), int(r * 1.12), int(r * 0.24)), border_radius=5)
        for vx_o, vh_o in ((-0.34, 0.42), (0.0, 0.58), (0.34, 0.42)):
            vx = mid + int(r * vx_o)
            pygame.draw.rect(img, (152, 255, 68), (vx - int(7 * sc), top_y - int(r * vh_o), int(14 * sc), int(r * vh_o)))
            pygame.draw.rect(img, WHITE, (vx - int(7 * sc), top_y - int(r * vh_o), int(14 * sc), int(r * vh_o)), 2)
    elif bid == 4:  # Thunder Shogun: Ornate Samurai Kabuto + Giant Golden Crescent Crest!
        kab = [(mid - int(r * 0.96), mid - int(r * 0.24)), (mid - int(r * 0.66), top_y - int(r * 0.10)), (mid + int(r * 0.66), top_y - int(r * 0.10)), (mid + int(r * 0.96), mid - int(r * 0.24))]
        pygame.draw.polygon(img, (44, 34, 86), kab)
        pygame.draw.polygon(img, GOLD, kab, 2)
        # Sweeping Golden Crescent Maedate Crest!
        cres = [
            (mid, top_y - int(r * 0.02)), (mid - int(r * 0.84), top_y - int(r * 0.68)),
            (mid - int(r * 0.36), top_y - int(r * 0.24)), (mid, top_y - int(r * 0.18)),
            (mid + int(r * 0.36), top_y - int(r * 0.24)), (mid + int(r * 0.84), top_y - int(r * 0.68)),
        ]
        pygame.draw.polygon(img, GOLD, cres)
        pygame.draw.polygon(img, WHITE, cres, 1)
    elif bid == 5:  # Pharaoh Sun-King: Striped Lapis-and-Gold Nemes Headdress + Golden Cobra Uraeus!
        nemes = [(mid - int(r * 1.12), mid + int(r * 0.46)), (mid - int(r * 1.02), top_y - int(r * 0.18)), (mid + int(r * 1.02), top_y - int(r * 0.18)), (mid + int(r * 1.12), mid + int(r * 0.46)), (mid + int(r * 0.78), mid + int(r * 0.46)), (mid + int(r * 0.68), mid - int(r * 0.28)), (mid - int(r * 0.68), mid - int(r * 0.28)), (mid - int(r * 0.78), mid + int(r * 0.46))]
        pygame.draw.polygon(img, (32, 74, 182), nemes)
        pygame.draw.polygon(img, GOLD, nemes, 3)
        # Golden Cobra Uraeus
        pygame.draw.polygon(img, GOLD, [(mid - int(10 * sc), top_y + int(r * 0.18)), (mid, top_y - int(r * 0.46)), (mid + int(10 * sc), top_y + int(r * 0.18))])
        pygame.draw.circle(img, (242, 46, 56), (mid, top_y - int(r * 0.18)), max(3, int(5 * sc)))
    elif bid == 6:  # Abyssal Kraken Admiral: Barnacle-Gold Pirate Tricorne Hat!
        hat = [
            (mid - int(r * 1.14), top_y + int(r * 0.24)),
            (mid - int(r * 0.84), top_y - int(r * 0.38)),
            (mid, top_y - int(r * 0.54)),
            (mid + int(r * 0.84), top_y - int(r * 0.38)),
            (mid + int(r * 1.14), top_y + int(r * 0.24)),
            (mid, top_y + int(r * 0.04)),
        ]
        pygame.draw.polygon(img, (22, 34, 54), hat)
        pygame.draw.polygon(img, GOLD, hat, 3)
        pygame.draw.circle(img, (98, 254, 248), (mid, top_y - int(r * 0.18)), max(4, int(10 * sc)))
        pygame.draw.circle(img, WHITE, (mid, top_y - int(r * 0.18)), max(2, int(4 * sc)))
    elif bid == 7:  # Obsidian Demon Lord: Colossal Swept Black-Crimson Oni Horns!
        for sd in (-1, 1):
            oni = [(mid + sd * int(r * 0.28), top_y + int(r * 0.16)), (mid + sd * int(r * 0.88), top_y - int(r * 0.24)), (mid + sd * int(r * 1.12), top_y - int(r * 0.84)), (mid + sd * int(r * 0.62), top_y - int(r * 0.42)), (mid + sd * int(r * 0.16), top_y + int(r * 0.04))]
            pygame.draw.polygon(img, (24, 10, 20), oni)
            pygame.draw.polygon(img, (255, 56, 78), oni, max(2, int(3 * sc)))
    elif bid == 8:  # Celestial Chrono-Titan: Radiant Sapphire Crystal Crown!
        ccr = [
            (mid - int(r * 0.64), top_y + int(r * 0.16)), (mid - int(r * 0.72), top_y - int(r * 0.36)),
            (mid - int(r * 0.30), top_y - int(r * 0.08)), (mid, top_y - int(r * 0.62)),
            (mid + int(r * 0.30), top_y - int(r * 0.08)), (mid + int(r * 0.72), top_y - int(r * 0.36)),
            (mid + int(r * 0.64), top_y + int(r * 0.16)),
        ]
        pygame.draw.polygon(img, (68, 178, 255), ccr)
        pygame.draw.polygon(img, GOLD, ccr, 3)
        pygame.draw.polygon(img, WHITE, [(mid, top_y - int(r * 0.32)), (mid + int(8 * sc), top_y - int(r * 0.14)), (mid, top_y + int(r * 0.04)), (mid - int(8 * sc), top_y - int(r * 0.14))])
    else:  # Cosmic Void Sovereign: Event-Horizon Dark Star Crown + Floating Supernova Halo!
        vcr = [
            (mid - int(r * 0.68), top_y + int(r * 0.14)), (mid - int(r * 0.82), top_y - int(r * 0.42)),
            (mid - int(r * 0.34), top_y - int(r * 0.12)), (mid, top_y - int(r * 0.68)),
            (mid + int(r * 0.34), top_y - int(r * 0.12)), (mid + int(r * 0.82), top_y - int(r * 0.42)),
            (mid + int(r * 0.68), top_y + int(r * 0.14)),
        ]
        pygame.draw.polygon(img, (24, 14, 52), vcr)
        pygame.draw.polygon(img, GOLD, vcr, 3)
        pygame.draw.circle(img, (132, 248, 255), (mid, top_y - int(r * 0.34)), max(4, int(11 * sc)))
        pygame.draw.circle(img, WHITE, (mid, top_y - int(r * 0.34)), max(2, int(5 * sc)))

    if frost_tint > 0.0:
        img.fill((18, 56, 86, 0), special_flags=pygame.BLEND_RGBA_ADD)
    if hit_flash > 0.0:
        img.fill((86, 76, 76, 0), special_flags=pygame.BLEND_RGBA_ADD)

    return img
