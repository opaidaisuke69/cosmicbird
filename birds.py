"""All 18 playable Bird classifications with enhanced procedural art and unique physics abilities."""

from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

import pygame
import pymunk

from bird_art import draw_extra_bird
from birds_extra import build_extra_bird_classes
from constants import (
    COLLISION_BIRD,
    GOLD,
    GRAVITY,
    GROUND_Y,
    IS_ANDROID,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WHITE,
    WORLD_WIDTH,
    fast_convert_alpha,
    get_bird_points,
    get_bird_tier,
    get_bird_tier_color,
    get_font,
    render_outlined_text,
)
from entities import EggBomb, SpecialProjectile

if TYPE_CHECKING:
    from game import Game


_TRANS_FS_POOL: dict[int, pygame.Surface] = {}


def _get_trans_fs(slot: int) -> pygame.Surface:
    """Reusable display-native 1280x720 SRCALPHA overlay for god-tier anime transformations."""
    s = _TRANS_FS_POOL.get(slot)
    if s is None:
        s = fast_convert_alpha(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA))
        _TRANS_FS_POOL[slot] = s
    s.set_alpha(255)
    s.fill((0, 0, 0, 0))
    return s


def _shade(color: tuple[int, int, int], delta: int) -> tuple[int, int, int]:
    return (
        max(0, min(255, color[0] + delta)),
        max(0, min(255, color[1] + delta)),
        max(0, min(255, color[2] + delta)),
    )


_COLLAB_BIRD_KEYS: frozenset[str] = frozenset(("gojo", "sukuna", "yami", "yuno", "asta", "noelle"))
_BIRD_FLIGHT_AURA_CACHE: dict[tuple[tuple[int, int, int], int], pygame.Surface] = {}


def _draw_cosmic_tier_aura(
    img: pygame.Surface,
    mid: int,
    r: int,
    bird_key: str,
    anim_t: float,
) -> None:
    """Draw a sleek animated Cosmic Tier Aura behind all 50 non-collab Cosmic Birds (excludes the 6 Collab birds)."""
    if bird_key in _COLLAB_BIRD_KEYS:
        return
    tier = get_bird_tier(bird_key)
    tcol = get_bird_tier_color(tier)
    pulse = 1.0 + 0.07 * math.sin(anim_t * 6.0)
    sc = max(0.65, r / 20.0)

    if tier == "Legendary":
        # GOD-TIER Celestial Pantheon Double-Halo + Rotating Golden Sunburst Spokes + 6 Orbiting Stars!
        rad_o = int(r * 1.66 * pulse)
        pygame.draw.circle(img, (*tcol, 42), (mid, mid), rad_o)
        pygame.draw.circle(img, (255, 246, 176, 68), (mid, mid), int(r * 1.34 * pulse))
        ring_r = int(r * 1.48)
        for ri in range(6):
            a = anim_t * 2.2 + ri * (math.tau / 6.0)
            pygame.draw.arc(img, (*tcol, 212), (mid - ring_r, mid - ring_r, ring_r * 2, ring_r * 2), a, a + 0.56, max(2, int(2.4 * sc)))
        for si in range(4):
            sa = -anim_t * 3.0 + si * (math.tau / 4.0)
            sx = mid + int(math.cos(sa) * (r * 1.56))
            sy = mid + int(math.sin(sa) * (r * 1.24))
            d = max(3, int(4.2 * sc))
            pygame.draw.polygon(img, (255, 248, 196, 238), [(sx, sy - d), (sx + d, sy), (sx, sy + d), (sx - d, sy)])
    elif tier == "Exotic":
        # Astral Radiant Halo + Counter-Rotating Energy Arcs + 4 Orbiting Star Diamonds!
        pygame.draw.circle(img, (*tcol, 46), (mid, mid), int(r * 1.52 * pulse))
        pygame.draw.circle(img, (238, 196, 255, 68), (mid, mid), int(r * 1.24 * pulse))
        ring_r = int(r * 1.38)
        for ri in range(4):
            a = anim_t * 2.5 + ri * (math.tau / 4.0)
            pygame.draw.arc(img, (*tcol, 198), (mid - ring_r, mid - ring_r, ring_r * 2, ring_r * 2), a, a + 0.72, max(1, int(2.2 * sc)))
        for si in range(3):
            sa = -anim_t * 3.2 + si * (math.tau / 3.0)
            sx = mid + int(math.cos(sa) * (r * 1.44))
            sy = mid + int(math.sin(sa) * (r * 1.16))
            d = max(2, int(3.4 * sc))
            pygame.draw.polygon(img, (242, 224, 255, 225), [(sx, sy - d), (sx + d, sy), (sx, sy + d), (sx - d, sy)])
    elif tier == "Epic":
        # Crackling Dual-Tone Cosmic Ring + 3 Orbiting Energy Sparks!
        pygame.draw.circle(img, (*tcol, 38), (mid, mid), int(r * 1.38 * pulse))
        ring_r = int(r * 1.28)
        for ri in range(3):
            a = anim_t * 2.6 + ri * (math.tau / 3.0)
            pygame.draw.arc(img, (*tcol, 178), (mid - ring_r, mid - ring_r, ring_r * 2, ring_r * 2), a, a + 0.85, max(1, int(1.8 * sc)))
        for si in range(2):
            sa = -anim_t * 3.4 + si * math.pi
            sx = mid + int(math.cos(sa) * (r * 1.34))
            sy = mid + int(math.sin(sa) * (r * 1.08))
            pygame.draw.circle(img, (*tcol, 220), (sx, sy), max(2, int(3.0 * sc)))
            pygame.draw.circle(img, (255, 255, 255, 235), (sx, sy), max(1, int(1.4 * sc)))
    elif tier == "Rare":
        # Pulsing Sapphire Energy Ring + 2 Orbiting Motes!
        pygame.draw.circle(img, (*tcol, 32), (mid, mid), int(r * 1.28 * pulse))
        ring_r = int(r * 1.20)
        a = anim_t * 2.4
        pygame.draw.arc(img, (*tcol, 148), (mid - ring_r, mid - ring_r, ring_r * 2, ring_r * 2), a, a + 1.4, max(1, int(1.6 * sc)))
        pygame.draw.arc(img, (*tcol, 148), (mid - ring_r, mid - ring_r, ring_r * 2, ring_r * 2), a + math.pi, a + math.pi + 1.4, max(1, int(1.6 * sc)))
    else:
        # Common: Sleek Kinetic Air-Stream Arc!
        ring_r = int(r * 1.16)
        a = anim_t * 2.2
        pygame.draw.arc(img, (218, 228, 242, 112), (mid - ring_r, mid - ring_r, ring_r * 2, ring_r * 2), a, a + 1.15, max(1, int(1.4 * sc)))


def _draw_animated_wing(
    img: pygame.Surface,
    cx: int,
    cy: int,
    r: int,
    base: tuple[int, int, int],
    flap_deg: float = 0.0,
    outline: tuple[int, int, int] = (22, 22, 28),
) -> None:
    """Draw a lush 3-plume articulated side-wing with fanned primary feathers & glossy crest ridge."""
    w = max(12, int(r * 0.84))
    h = max(8, int(r * 0.54))
    w_surf = pygame.Surface((w * 2 + 12, h * 2 + 12), pygame.SRCALPHA)
    mx, my = w_surf.get_width() // 2, w_surf.get_height() // 2
    dark = _shade(base, -48)
    mid_c = _shade(base, 18)
    hi_c = _shade(base, 64)

    # 3 layered fanned primary wing feathers for crisp anime/cartoon silhouette!
    for fi, (ox, oy, fw, fh, col_f) in enumerate((
        (-int(w * 0.14), int(h * 0.16), int(w * 0.78), int(h * 0.54), dark),
        (-int(w * 0.06), 0, int(w * 0.94), int(h * 0.68), mid_c),
        (int(w * 0.04), -int(h * 0.14), int(w * 0.84), int(h * 0.56), _shade(base, 36)),
    )):
        fr = pygame.Rect(mx - fw // 2 + ox, my - fh // 2 + oy, fw, fh)
        pygame.draw.ellipse(w_surf, col_f, fr)
        pygame.draw.ellipse(w_surf, outline, fr, 2)
    # Bright specular highlight along top wing leading edge
    pygame.draw.ellipse(w_surf, hi_c, (mx - int(w * 0.24), my - int(h * 0.34), max(5, int(w * 0.50)), max(3, int(h * 0.24))))
    rot = pygame.transform.rotate(w_surf, flap_deg) if abs(flap_deg) > 0.5 else w_surf
    lift_y = -int(flap_deg * 0.16)
    img.blit(rot, rot.get_rect(center=(cx, cy + lift_y)))


def _draw_shaded_body(
    img: pygame.Surface,
    mid: int,
    r: int,
    base: tuple[int, int, int],
    belly: tuple[int, int, int] | None,
    outline: tuple[int, int, int] = (22, 22, 28),
    wing_flap: float = 0.0,
) -> None:
    """Draw a rich multi-stop 3D cel-shaded bird body with scalloped belly & animated wing."""
    deep = _shade(base, -58)
    dark = _shade(base, -28)
    light = _shade(base, 44)
    spec = _shade(base, 88)

    # 4-stop volumetric radial shading
    pygame.draw.circle(img, deep, (mid, mid), r)
    pygame.draw.circle(img, dark, (mid - 1, mid - 1), int(r * 0.96))
    pygame.draw.circle(img, base, (mid - max(1, r // 11), mid - max(1, r // 10)), int(r * 0.90))
    pygame.draw.circle(img, _shade(base, 20), (mid - int(r * 0.16), mid - int(r * 0.22)), int(r * 0.62))

    if belly is not None:
        bw = int(r * 1.34)
        bh = int(r * 0.78)
        belly_rect = pygame.Rect(mid - bw // 2, mid + int(r * 0.22), bw, bh)
        mask = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (r + 2, r + 2), r - 1)
        b_surf = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
        b_local = belly_rect.move(-(mid - r - 2), -(mid - r - 2))
        pygame.draw.ellipse(b_surf, (*_shade(belly, -22), 255), b_local)
        pygame.draw.ellipse(b_surf, (*belly, 255), b_local.inflate(-2, -4))
        # Soft feather scallops along top belly contour
        sc_y = b_local.y + 3
        for ox in (-int(r * 0.34), 0, int(r * 0.34)):
            pygame.draw.circle(b_surf, (*belly, 255), (r + 2 + ox, sc_y), max(3, int(r * 0.18)))
        b_surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        img.blit(b_surf, (mid - r - 2, mid - r - 2))

    # Glossy top-left dome sheen + crisp sparkle dot + warm bounce rim
    pygame.draw.ellipse(img, light, (mid - int(r * 0.60), mid - int(r * 0.79), int(r * 0.80), int(r * 0.34)))
    pygame.draw.ellipse(img, spec, (mid - int(r * 0.44), mid - int(r * 0.70), int(r * 0.38), int(r * 0.15)))
    pygame.draw.circle(img, WHITE, (mid - int(r * 0.32), mid - int(r * 0.64)), max(1, r // 11))
    pygame.draw.arc(img, light, (mid - r + 3, mid - r + 3, (r - 3) * 2, (r - 3) * 2), math.pi * 1.48, math.pi * 1.88, 2)
    # Crisp outer contour
    pygame.draw.circle(img, outline, (mid, mid), r, 2)
    # Animated teardrop wing along left flank
    _draw_animated_wing(img, mid - int(r * 0.58), mid + int(r * 0.22), r, base, flap_deg=wing_flap, outline=outline)


def _draw_two_part_beak(
    img: pygame.Surface,
    x: int,
    y: int,
    length: int,
    height: int,
    top_col: tuple[int, int, int] = (252, 184, 34),
    bot_col: tuple[int, int, int] = (214, 128, 18),
    open_mouth: bool = False,
    outline: tuple[int, int, int] = (22, 22, 28),
) -> None:
    """Draw a sharp articulated two-part bird beak with glossy ridge & shouting tongue."""
    gap = 4 if open_mouth else 0
    if open_mouth:
        pygame.draw.polygon(img, (118, 20, 32), [(x, y), (x + int(length * 0.84), y + 2), (x + 2, y + height // 2 + gap)])
        pygame.draw.ellipse(img, (238, 102, 118), (x + 2, y + 2, max(4, int(length * 0.38)), max(3, height // 3)))
    upper = [(x, y - height // 2), (x + length, y + 1 - gap // 2), (x, y + 2 - gap // 2)]
    lower = [(x + 1, y + 1 + gap // 2), (x + int(length * 0.82), y + 3 + gap // 2), (x + 1, y + height // 2 + 2 + gap)]
    pygame.draw.polygon(img, top_col, upper)
    pygame.draw.line(img, _shade(top_col, 56), (x + 2, y - height // 2 + 2), (x + int(length * 0.72), y - 1), 2)
    pygame.draw.polygon(img, bot_col, lower)
    pygame.draw.polygon(img, outline, upper, 2)
    pygame.draw.polygon(img, outline, lower, 2)


def _draw_eyes(
    img: pygame.Surface,
    mid: int,
    r: int,
    y_off: int = -2,
    eye_scale: float = 0.25,
    iris_col: tuple[int, int, int] = (20, 22, 28),
    ring_col: tuple[int, int, int] | None = None,
    glow_col: tuple[int, int, int] | None = None,
    outline: tuple[int, int, int] = (22, 22, 28),
    blink: bool = False,
    dizzy: bool = False,
    squint: float = 0.0,
) -> None:
    """Draw expressive eyes supporting natural blinking, aiming squints & post-impact dizzy spirals."""
    er = max(4, int(r * eye_scale))
    for idx_e, ex in enumerate((mid - 1, mid + int(r * 0.45))):
        ey = mid + y_off
        if ring_col is not None:
            pygame.draw.circle(img, ring_col, (ex, ey), er + 2)
        if blink and not dizzy:
            pygame.draw.arc(img, outline, (ex - er, ey - 2, er * 2, 7), 0.15, math.pi - 0.15, 2)
            continue
        pygame.draw.circle(img, glow_col or WHITE, (ex, ey), er)
        pygame.draw.circle(img, outline, (ex, ey), er, 1)
        if dizzy:
            # Comical mismatched dizzy spiral/X eyes!
            if idx_e == 0:
                pygame.draw.circle(img, outline, (ex, ey), max(2, er // 2), 1)
                pygame.draw.circle(img, outline, (ex + 1, ey - 1), 1)
            else:
                d = max(2, er - 2)
                pygame.draw.line(img, outline, (ex - d, ey - d), (ex + d, ey + d), 2)
                pygame.draw.line(img, outline, (ex - d, ey + d), (ex + d, ey - d), 2)
        else:
            pr = max(2, int(er * 0.50))
            # Subtle colored iris ring + dark pupil + twin specular glints
            iris_rim = _shade(iris_col, 48) if iris_col != (20, 22, 28) else (62, 76, 98)
            pygame.draw.circle(img, iris_rim, (ex + 2, ey), pr + 1)
            pygame.draw.circle(img, iris_col, (ex + 2, ey), pr)
            pygame.draw.circle(img, WHITE, (ex + 1, ey - 1), max(1, pr // 2))
            pygame.draw.circle(img, WHITE, (ex + 3, ey + 1), 1)
            # Intense determined upper eyelid squint while pulling back slingshot!
            if squint > 0.22:
                lid_h = int(er * min(0.75, squint * 0.72))
                pygame.draw.rect(img, outline, (ex - er, ey - er, er * 2, max(2, lid_h)))


def _draw_four_leaf_clover(
    surf: pygame.Surface,
    cx: float,
    cy: float,
    size: float,
    col: tuple[int, int, int] | tuple[int, int, int, int],
    outline_col: tuple[int, int, int] | tuple[int, int, int, int] | None = None,
    rot: float = 0.0,
) -> None:
    """Draw a crisp Black Clover 4-leaf clover emblem (4 sculpted heart-petals + delicate stem)."""
    for k in range(4):
        ang = rot + k * (math.pi * 0.5) + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        px_v, py_v = -sa, ca
        l_cx = cx + ca * (size * 0.58)
        l_cy = cy + sa * (size * 0.58)
        pts = [
            (cx + ca * (size * 0.08), cy + sa * (size * 0.08)),
            (l_cx - ca * (size * 0.16) + px_v * (size * 0.42), l_cy - sa * (size * 0.16) + py_v * (size * 0.42)),
            (l_cx + ca * (size * 0.46) + px_v * (size * 0.28), l_cy + sa * (size * 0.46) + py_v * (size * 0.28)),
            (l_cx + ca * (size * 0.28), l_cy + sa * (size * 0.28)),
            (l_cx + ca * (size * 0.46) - px_v * (size * 0.28), l_cy + sa * (size * 0.46) - py_v * (size * 0.28)),
            (l_cx - ca * (size * 0.16) - px_v * (size * 0.42), l_cy - sa * (size * 0.16) - py_v * (size * 0.42)),
        ]
        pygame.draw.polygon(surf, col, pts)
        if outline_col is not None:
            pygame.draw.polygon(surf, outline_col, pts, 1)
    # Tiny curved clover stem
    st_ang = rot + math.pi * 0.5
    s1 = (cx, cy + size * 0.12)
    s2 = (cx + math.cos(st_ang + 0.15) * (size * 1.05), cy + math.sin(st_ang + 0.15) * (size * 1.05))
    pygame.draw.line(surf, col, s1, s2, max(1, int(size * 0.18)))


def _draw_sylph_fairy(
    surf: pygame.Surface,
    fx: float,
    fy: float,
    scale: float,
    anim_t: float,
    alpha: int = 255,
) -> None:
    """Draw Sylph (Bell), Yuno's animated emerald Wind Spirit fairy companion!"""
    if alpha <= 8:
        return
    sz = max(24, int(round(36 * scale)))
    fs = pygame.Surface((sz, sz), pygame.SRCALPHA)
    mx, my = sz // 2, sz // 2
    flap = math.sin(anim_t * 24.0) * 0.34
    a_cl = max(0, min(255, alpha))

    # Soft radiant emerald fairy glow halo
    pygame.draw.circle(fs, (62, 248, 156, max(0, min(255, int(68 * (a_cl / 255.0))))), (mx, my), int(13 * scale))
    pygame.draw.circle(fs, (186, 255, 224, max(0, min(255, int(92 * (a_cl / 255.0))))), (mx, my), int(8.5 * scale))

    # Translucent dual-lobe butterfly fairy wings flapping rapidly!
    for side in (-1.0, 1.0):
        # Upper wing lobe
        uw = [
            (mx + side * 1.5 * scale, my - 1.0 * scale),
            (mx + side * (11.5 * scale), my - (7.5 + flap * 5.0) * scale),
            (mx + side * (12.5 * scale), my - (1.5 + flap * 2.5) * scale),
            (mx + side * (4.0 * scale), my + 1.0 * scale),
        ]
        # Lower wing lobe
        lw = [
            (mx + side * 1.5 * scale, my + 0.5 * scale),
            (mx + side * (9.2 * scale), my + (1.5 - flap * 2.2) * scale),
            (mx + side * (7.4 * scale), my + (6.8 - flap * 3.0) * scale),
            (mx + side * (2.0 * scale), my + 3.5 * scale),
        ]
        pygame.draw.polygon(fs, (132, 255, 198, max(0, min(255, int(190 * (a_cl / 255.0))))), uw)
        pygame.draw.polygon(fs, (238, 255, 246, a_cl), uw, 1)
        pygame.draw.polygon(fs, (86, 244, 166, max(0, min(255, int(165 * (a_cl / 255.0))))), lw)
        pygame.draw.polygon(fs, (226, 255, 240, a_cl), lw, 1)

    # Flowing emerald fairy dress skirt
    dress = [
        (mx, my - 0.5 * scale),
        (mx - 4.2 * scale, my + 7.2 * scale),
        (mx, my + 5.6 * scale),
        (mx + 4.2 * scale, my + 7.2 * scale),
    ]
    pygame.draw.polygon(fs, (42, 214, 126, a_cl), dress)
    pygame.draw.polygon(fs, (196, 255, 224, a_cl), dress, 1)

    # Tiny fair fairy head + vibrant emerald-green anime hair & bangs!
    hx, hy = mx, int(my - 3.6 * scale)
    hr = max(2, int(round(3.4 * scale)))
    pygame.draw.circle(fs, (252, 236, 224, a_cl), (hx, hy), hr)
    # Emerald hair crown + flowing twin locks
    hair_pts = [
        (hx - hr - 1, hy + 1),
        (hx - hr - 2, hy - hr),
        (hx, hy - hr - 2),
        (hx + hr + 2, hy - hr),
        (hx + hr + 1, hy + 1),
        (hx + hr * 0.5, hy - hr * 0.2),
        (hx, hy - hr * 0.55),
        (hx - hr * 0.5, hy - hr * 0.2),
    ]
    pygame.draw.polygon(fs, (34, 216, 118, a_cl), hair_pts)
    pygame.draw.polygon(fs, (156, 255, 204, a_cl), hair_pts, 1)
    # Tiny bright eyes
    pygame.draw.circle(fs, (20, 92, 52, a_cl), (hx - max(1, int(1.2 * scale)), hy + 1), 1)
    pygame.draw.circle(fs, (20, 92, 52, a_cl), (hx + max(1, int(1.2 * scale)), hy + 1), 1)

    surf.blit(fs, (int(fx - mx), int(fy - my)))


def _draw_five_leaf_clover(
    surf: pygame.Surface,
    cx: float,
    cy: float,
    size: float,
    col: tuple[int, int, int] | tuple[int, int, int, int],
    outline_col: tuple[int, int, int] | tuple[int, int, int, int] | None = None,
    rot: float = 0.0,
) -> None:
    """Draw Asta's iconic Black Clover 5-Leaf Anti-Magic Clover emblem!"""
    for k in range(5):
        ang = rot + k * (math.tau / 5.0) - math.pi * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        px_v, py_v = -sa, ca
        l_cx = cx + ca * (size * 0.56)
        l_cy = cy + sa * (size * 0.56)
        pts = [
            (cx + ca * (size * 0.08), cy + sa * (size * 0.08)),
            (l_cx - ca * (size * 0.14) + px_v * (size * 0.36), l_cy - sa * (size * 0.14) + py_v * (size * 0.36)),
            (l_cx + ca * (size * 0.44) + px_v * (size * 0.22), l_cy + sa * (size * 0.44) + py_v * (size * 0.22)),
            (l_cx + ca * (size * 0.26), l_cy + sa * (size * 0.26)),
            (l_cx + ca * (size * 0.44) - px_v * (size * 0.22), l_cy + sa * (size * 0.44) - py_v * (size * 0.22)),
            (l_cx - ca * (size * 0.14) - px_v * (size * 0.36), l_cy - sa * (size * 0.14) - py_v * (size * 0.36)),
        ]
        pygame.draw.polygon(surf, col, pts)
        if outline_col is not None:
            pygame.draw.polygon(surf, outline_col, pts, 1)


def _draw_liebe_devil(
    surf: pygame.Surface,
    lx: float,
    ly: float,
    scale: float,
    anim_t: float,
    alpha: int = 255,
) -> None:
    """Draw authentic anime Chibi Liebe — Asta's animated Anti-Magic Devil partner!"""
    if alpha <= 8:
        return
    sz = max(32, int(round(52 * scale)))
    ls = pygame.Surface((sz, sz), pygame.SRCALPHA)
    mx, my = sz // 2, sz // 2
    flap = math.sin(anim_t * 20.0) * 0.34
    a_cl = max(0, min(255, alpha))
    a_f = a_cl / 255.0

    # Soft dark-crimson Anti-Magic devil aura halo
    pygame.draw.circle(ls, (226, 22, 46, max(0, min(255, int(62 * a_f)))), (mx, my), int(15.5 * scale))
    pygame.draw.circle(ls, (14, 8, 18, max(0, min(255, int(105 * a_f)))), (mx, my), int(10.5 * scale))

    # Arched obsidian-black bat devil wings with delicate crimson wing-bone rim!
    for side in (-1.0, 1.0):
        w_pts = [
            (mx + side * 2.0 * scale, my - 0.5 * scale),
            (mx + side * 8.5 * scale, my - (7.5 + flap * 4.0) * scale),
            (mx + side * 15.0 * scale, my - (9.2 + flap * 5.2) * scale),
            (mx + side * 13.8 * scale, my - (2.0 + flap * 2.0) * scale),
            (mx + side * 10.6 * scale, my + (1.2 - flap * 1.5) * scale),
            (mx + side * 11.4 * scale, my + (5.2 - flap * 2.2) * scale),
            (mx + side * 7.2 * scale, my + (3.2 - flap * 1.2) * scale),
            (mx + side * 3.0 * scale, my + 3.6 * scale),
        ]
        pygame.draw.polygon(ls, (16, 12, 22, a_cl), w_pts)
        pygame.draw.polygon(ls, (242, 38, 60, max(0, min(255, int(215 * a_f)))), w_pts, 1)

    # Swishing spade-tipped devil tail
    tsw = math.sin(anim_t * 12.0) * 3.2 * scale
    tail_pts = [(mx, my + 5 * scale), (mx - 5.5 * scale, my + 9.2 * scale + tsw * 0.5), (mx - 11.2 * scale, my + 6.8 * scale + tsw)]
    pygame.draw.lines(ls, (16, 12, 22, a_cl), False, tail_pts, max(1, int(2.2 * scale)))
    tx, ty = tail_pts[-1]
    pygame.draw.polygon(ls, (242, 36, 58, a_cl), [(tx - 3.6 * scale, ty), (tx + 0.8 * scale, ty - 2.4 * scale), (tx + 0.8 * scale, ty + 2.4 * scale)])

    # Slim dark devil body + subtle red collar/chest mark
    body = [(mx, my - 1.2 * scale), (mx - 4.6 * scale, my + 8.0 * scale), (mx, my + 6.6 * scale), (mx + 4.6 * scale, my + 8.0 * scale)]
    pygame.draw.polygon(ls, (20, 16, 28, a_cl), body)
    pygame.draw.polygon(ls, (198, 36, 54, a_cl), body, 1)
    pygame.draw.line(ls, (248, 42, 64, a_cl), (mx - 2.4 * scale, my + 2.4 * scale), (mx + 2.4 * scale, my + 2.4 * scale), max(1, int(1.4 * scale)))

    # Chibi Liebe head: pale-gray devil skin + wild layered snow-white anime hair + curved black horns + sharp red eyes!
    hx, hy = mx, int(my - 4.2 * scale)
    hr = max(3, int(round(4.4 * scale)))
    pygame.draw.circle(ls, (42, 36, 48, a_cl), (hx, hy), hr)
    # Wild layered snow-white spiky anime hair!
    hair_w = [
        (hx - hr - 1.5 * scale, hy + 0.5 * scale),
        (hx - hr - 3.2 * scale, hy - hr * 0.6),
        (hx - hr * 0.85, hy - hr - 2.6 * scale),
        (hx - hr * 0.25, hy - hr * 0.9),
        (hx + 0.4 * scale, hy - hr - 3.6 * scale),
        (hx + hr * 0.5, hy - hr * 0.85),
        (hx + hr + 2.8 * scale, hy - hr * 0.7),
        (hx + hr + 1.5 * scale, hy + 0.6 * scale),
        (hx + hr * 0.55, hy - hr * 0.2),
        (hx, hy - hr * 0.55),
        (hx - hr * 0.55, hy - hr * 0.2),
    ]
    pygame.draw.polygon(ls, (240, 244, 250, a_cl), hair_w)
    pygame.draw.polygon(ls, (54, 48, 66, a_cl), hair_w, 1)
    # Twin curved obsidian-black devil horns rising cleanly out of his white hair!
    for side in (-1.0, 1.0):
        h_pts = [
            (hx + side * 2.0 * scale, hy - hr + 0.5),
            (hx + side * 5.2 * scale, hy - hr - 3.2 * scale),
            (hx + side * 6.8 * scale, hy - hr - 6.8 * scale),
            (hx + side * 4.4 * scale, hy - hr - 1.4 * scale),
        ]
        pygame.draw.polygon(ls, (16, 10, 20, a_cl), h_pts)
        pygame.draw.polygon(ls, (244, 42, 62, a_cl), h_pts, 1)
    # Mischievous glowing crimson eyes!
    for side in (-1.0, 1.0):
        ex_l = int(hx + side * 1.8 * scale)
        ey_l = int(hy + 0.8 * scale)
        pygame.draw.circle(ls, (255, 38, 60, a_cl), (ex_l, ey_l), max(1, int(1.4 * scale)))
        pygame.draw.circle(ls, (255, 224, 228, a_cl), (ex_l, ey_l), max(1, int(0.6 * scale)))

    surf.blit(ls, (int(lx - mx), int(ly - my)))


def _curved_horn_poly(
    base_x: float,
    base_y: float,
    ctrl_x: float,
    ctrl_y: float,
    tip_x: float,
    tip_y: float,
    base_half_w: float,
    segs: int = 10,
) -> list[tuple[float, float]]:
    """Generate a smooth tapered organic curved anime devil horn polygon along a quadratic Bezier spine."""
    left_pts: list[tuple[float, float]] = []
    right_pts: list[tuple[float, float]] = []
    for i in range(segs + 1):
        t = i / float(segs)
        omt = 1.0 - t
        px = omt * omt * base_x + 2.0 * omt * t * ctrl_x + t * t * tip_x
        py = omt * omt * base_y + 2.0 * omt * t * ctrl_y + t * t * tip_y
        tx = 2.0 * omt * (ctrl_x - base_x) + 2.0 * t * (tip_x - ctrl_x)
        ty = 2.0 * omt * (ctrl_y - base_y) + 2.0 * t * (tip_y - ctrl_y)
        tl = max(0.001, math.hypot(tx, ty))
        nx, ny = -ty / tl, tx / tl
        hw = base_half_w * ((1.0 - t) ** 1.18)
        left_pts.append((px + nx * hw, py + ny * hw))
        right_pts.append((px - nx * hw, py - ny * hw))
    return left_pts + list(reversed(right_pts[:-1]))


def _draw_adramelech_devil(
    surf: pygame.Surface,
    ax: float,
    ay: float,
    scale: float,
    anim_t: float,
    alpha: int = 255,
) -> None:
    """Draw authentic Black Clover anime/manga Supreme Devil ADRAMMELECH (2nd Gate of Qliphoth — Light Magic Devil)!
    Features:
    - Sleek slender aristocratic physique in high-collar obsidian coat-suit with subtle tailored silver-white trim & pockets
    - Alabaster-pale devil skin, sharp pointed elf-devil ears, wild swept-parted jet-black anime hair
    - 4 smooth curved obsidian devil horns (tall curved inner pair + sleek outer curved lower pair)
    - Cold half-lidded serpent devil eyes (pitch-black sclera + glowing pale-gold vertical slit pupils) & aloof smirk
    - Graceful curved arched bat-feathered dark wings shimmering with ethereal Light Magic glow & sleek curled tail!
    """
    if alpha <= 8:
        return
    sz = max(56, int(round(104 * scale)))
    ds = pygame.Surface((sz, sz), pygame.SRCALPHA)
    mx, my = sz // 2, sz // 2
    flap = math.sin(anim_t * 11.5) * 0.24
    a_cl = max(0, min(255, alpha))
    a_f = a_cl / 255.0

    # 1. Ethereal Angelic-Demonic Light & Abyssal Shadow Halo behind Supreme Devil Adramelech!
    pygame.draw.circle(ds, (18, 8, 34, max(0, min(255, int(74 * a_f)))), (mx, my), int(30.0 * scale))
    pygame.draw.circle(ds, (255, 240, 184, max(0, min(255, int(42 * a_f)))), (mx, my - int(4 * scale)), int(24.0 * scale))
    pygame.draw.circle(ds, (255, 250, 224, max(0, min(255, int(62 * a_f)))), (mx, my - int(6 * scale)), int(15.5 * scale))
    # Subtle rotating Qliphoth light-rune ring
    rr_e = int(24.0 * scale)
    for k_a in range(4):
        sa = anim_t * 1.4 + k_a * (math.pi * 0.5)
        col_a = (255, 244, 196, max(0, min(255, int(172 * a_f)))) if k_a % 2 == 0 else (182, 108, 255, max(0, min(255, int(155 * a_f))))
        pygame.draw.arc(ds, col_a, (mx - rr_e, my - rr_e - int(3 * scale), rr_e * 2, rr_e * 2), sa, sa + 0.82, max(1, int(1.4 * scale)))

    # 2. Gracefully Arched Sweeping Bat-Feathered Supreme Devil Wings (curved upper arch + scalloped membrane bays!)
    for side in (-1.0, 1.0):
        # Outer sweeping arched wing silhouette with scalloped lower bays (NOT a flat block!)
        w_top0 = (mx + side * 4.0 * scale, my - 3.5 * scale)
        w_elbow = (mx + side * 16.5 * scale, my - (16.5 + flap * 4.5) * scale)
        w_tip1 = (mx + side * 36.0 * scale, my - (20.5 + flap * 7.0) * scale)
        w_bay1 = (mx + side * 29.5 * scale, my - (8.5 + flap * 4.0) * scale)
        w_tip2 = (mx + side * 34.5 * scale, my - (1.0 + flap * 3.0) * scale)
        w_bay2 = (mx + side * 25.0 * scale, my + (3.0 - flap * 1.8) * scale)
        w_tip3 = (mx + side * 26.5 * scale, my + (11.5 - flap * 2.5) * scale)
        w_bay3 = (mx + side * 16.0 * scale, my + (9.0 - flap * 1.5) * scale)
        w_tip4 = (mx + side * 15.0 * scale, my + (15.5 - flap * 1.8) * scale)
        w_root = (mx + side * 5.0 * scale, my + 8.5 * scale)
        w_poly = [w_top0, w_elbow, w_tip1, w_bay1, w_tip2, w_bay2, w_tip3, w_bay3, w_tip4, w_root]

        # Subtle glowing Light-Magic backlit shimmer edge behind Adramelech's dark wings!
        glow_poly = [(p[0] + side * 1.2 * scale, p[1] - 1.0 * scale) for p in w_poly]
        pygame.draw.polygon(ds, (255, 242, 188, max(0, min(255, int(86 * a_f)))), glow_poly)
        pygame.draw.polygon(ds, (14, 12, 22, a_cl), w_poly)
        # Sleek silver-white wing bone ribs fanning gracefully from the wing joint!
        rib_col = (232, 226, 246, max(0, min(255, int(186 * a_f))))
        pygame.draw.lines(ds, rib_col, False, [w_top0, w_elbow, w_tip1], max(1, int(1.6 * scale)))
        for rt in (w_tip2, w_tip3, w_tip4):
            pygame.draw.line(ds, (124, 114, 152, max(0, min(255, int(156 * a_f)))), w_elbow, rt, max(1, int(1.0 * scale)))
        pygame.draw.polygon(ds, (218, 206, 244, max(0, min(255, int(165 * a_f)))), w_poly, max(1, int(1.1 * scale)))
        # Adramelech's canonical subtle recessed wing pocket-slits (sleek dark-silver arcs, NOT clunky squares!)
        for pk_x, pk_y in ((18.5, -10.0), (25.5, -11.5), (22.5, -2.5), (16.5, 4.5)):
            px_w = mx + side * pk_x * scale
            py_w = my + (pk_y - flap * 2.2) * scale
            pygame.draw.line(ds, (255, 238, 178, max(0, min(255, int(168 * a_f)))), (px_w - 2.2 * scale, py_w), (px_w + 2.2 * scale, py_w), max(1, int(1.0 * scale)))

    # 3. Sleek Curled-Tip Supreme Devil Tail swaying gracefully!
    tsw = math.sin(anim_t * 8.2) * 3.6 * scale
    tail_pts = [
        (mx, my + 13.0 * scale),
        (mx - 7.5 * scale, my + 22.0 * scale + tsw * 0.4),
        (mx - 19.5 * scale, my + 21.5 * scale + tsw * 0.8),
        (mx - 26.0 * scale, my + 14.5 * scale + tsw),
        (mx - 23.0 * scale, my + 9.2 * scale + tsw),
        (mx - 18.8 * scale, my + 11.4 * scale + tsw),
        (mx - 20.5 * scale, my + 14.2 * scale + tsw),
    ]
    pygame.draw.lines(ds, (14, 11, 22, a_cl), False, tail_pts, max(2, int(2.4 * scale)))
    pygame.draw.lines(ds, (255, 238, 176, max(0, min(255, int(175 * a_f)))), False, tail_pts[3:], max(1, int(1.0 * scale)))

    # 4. Slender Aristocratic Tailored Obsidian Coat-Suit with High Swept Collar & Crisp Silver-Gold Trim!
    coat = [
        (mx - 5.0 * scale, my - 3.5 * scale),
        (mx + 5.0 * scale, my - 3.5 * scale),
        (mx + 8.6 * scale, my + 20.5 * scale),
        (mx + 2.6 * scale, my + 16.5 * scale),
        (mx, my + 22.0 * scale),
        (mx - 2.6 * scale, my + 16.5 * scale),
        (mx - 8.6 * scale, my + 20.5 * scale),
    ]
    pygame.draw.polygon(ds, (16, 15, 24, a_cl), coat)
    pygame.draw.polygon(ds, (196, 192, 218, max(0, min(255, int(196 * a_f)))), coat, max(1, int(1.1 * scale)))
    # Crisp V-lapel & subtle Light-Magic glowing sternum line
    pygame.draw.lines(ds, (246, 238, 206, a_cl), False, [(mx - 5.2 * scale, my - 3.2 * scale), (mx, my + 5.5 * scale), (mx + 5.2 * scale, my - 3.2 * scale)], max(1, int(1.2 * scale)))
    # High aristocratic swept collar framing his pale chin
    collar = [
        (mx - 7.6 * scale, my - 7.2 * scale),
        (mx - 3.2 * scale, my - 2.0 * scale),
        (mx + 3.2 * scale, my - 2.0 * scale),
        (mx + 7.6 * scale, my - 7.2 * scale),
        (mx + 5.8 * scale, my - 0.2 * scale),
        (mx - 5.8 * scale, my - 0.2 * scale),
    ]
    pygame.draw.polygon(ds, (22, 20, 34, a_cl), collar)
    pygame.draw.polygon(ds, (246, 232, 182, a_cl), collar, max(1, int(1.1 * scale)))
    # Sleek minimalist tailored pocket slits on coat (clean, refined, canonical!)
    for py_r in (6.5, 11.2, 15.2):
        for sx_p in (-4.4, 1.4):
            pygame.draw.line(ds, (214, 204, 236, max(0, min(255, int(175 * a_f)))), (mx + sx_p * scale, my + py_r * scale), (mx + (sx_p + 2.8) * scale, my + py_r * scale), max(1, int(1.0 * scale)))

    # 5. Pale Aristocratic Devil Head, Sharp Pointed Elf-Devil Ears, Swept Jet-Black Anime Hair & 4 CURVED HORNS!
    hx, hy = mx, int(my - 11.0 * scale)
    hr = max(4, int(round(6.6 * scale)))
    # Long tapered pointed devil/elf ears
    for side in (-1.0, 1.0):
        ear = [
            (hx + side * (hr - 1), hy - 1.2 * scale),
            (hx + side * (hr + 7.6 * scale), hy - 5.0 * scale),
            (hx + side * (hr + 1.8 * scale), hy + 2.2 * scale),
        ]
        pygame.draw.polygon(ds, (232, 228, 240, a_cl), ear)
        pygame.draw.polygon(ds, (32, 26, 46, a_cl), ear, 1)
    # Sharp anime jawline & alabaster devil visage
    face_pts = [
        (hx - hr * 0.96, hy - hr * 0.55),
        (hx + hr * 0.96, hy - hr * 0.55),
        (hx + hr * 0.88, hy + hr * 0.45),
        (hx, hy + hr * 1.15),
        (hx - hr * 0.88, hy + hr * 0.45),
    ]
    pygame.draw.circle(ds, (236, 232, 244, a_cl), (hx, hy - int(0.8 * scale)), hr)
    pygame.draw.polygon(ds, (236, 232, 244, a_cl), face_pts)
    pygame.draw.lines(ds, (38, 30, 54, a_cl), False, face_pts[1:], max(1, int(1.0 * scale)))

    # Wild sleek dark/jet-black layered anime hair with sharp parted bangs!
    hair_a = [
        (hx - hr * 1.25, hy + 1.4 * scale),
        (hx - hr * 1.45, hy - hr * 0.65),
        (hx - hr * 0.92, hy - hr * 1.42),
        (hx - hr * 0.35, hy - hr * 1.15),
        (hx, hy - hr * 1.56),
        (hx + hr * 0.40, hy - hr * 1.18),
        (hx + hr * 0.95, hy - hr * 1.42),
        (hx + hr * 1.45, hy - hr * 0.65),
        (hx + hr * 1.25, hy + 1.4 * scale),
        (hx + hr * 0.72, hy - hr * 0.20),
        (hx + hr * 0.34, hy + hr * 0.16),   # Long sharp side-bang
        (hx + hr * 0.10, hy - hr * 0.52),
        (hx - hr * 0.16, hy + hr * 0.22),   # Signature sharp center-left bang
        (hx - hr * 0.52, hy - hr * 0.42),
        (hx - hr * 0.80, hy + hr * 0.05),
    ]
    pygame.draw.polygon(ds, (14, 13, 22, a_cl), hair_a)
    pygame.draw.polygon(ds, (112, 102, 148, max(0, min(255, int(172 * a_f)))), hair_a, 1)

    # 4 SMOOTH CURVED OBSIDIAN SUPREME DEVIL HORNS (2 tall gracefully curving inner horns + 2 sleek curved outer horns!)
    for side in (-1.0, 1.0):
        # Upper Inner Curved Pair (#1 & #2) — arching smoothly up & gently inward at the razor tips!
        h_up = _curved_horn_poly(
            hx + side * 2.8 * scale, hy - hr * 0.90,
            hx + side * 7.8 * scale, hy - hr * 1.88,
            hx + side * 5.6 * scale, hy - hr * 3.05,
            base_half_w=2.1 * scale,
            segs=10,
        )
        # Lower Outer Curved Pair (#3 & #4) — sweeping cleanly outward & curving upward at the temples!
        h_lo = _curved_horn_poly(
            hx + side * 6.0 * scale, hy - hr * 0.48,
            hx + side * 12.8 * scale, hy - hr * 0.92,
            hx + side * 14.6 * scale, hy - hr * 1.98,
            base_half_w=1.7 * scale,
            segs=9,
        )
        for h_poly in (h_up, h_lo):
            pygame.draw.polygon(ds, (12, 10, 18, a_cl), h_poly)
            pygame.draw.polygon(ds, (242, 232, 194, max(0, min(255, int(205 * a_f)))), h_poly, max(1, int(1.0 * scale)))

    # Cold, bored, calculating serpent devil eyes (pitch-black sclera + luminous golden-white slit!) & aloof grin!
    for side in (-1.0, 1.0):
        ex_a = int(hx + side * 2.7 * scale)
        ey_a = int(hy + 0.8 * scale)
        ew_a = max(2, int(2.7 * scale))
        eh_a = max(1, int(1.3 * scale))
        eye_p = [
            (ex_a - ew_a, ey_a - (int(0.8 * scale) if side < 0 else 0)),
            (ex_a + ew_a, ey_a - (0 if side < 0 else int(0.8 * scale))),
            (ex_a + int(ew_a * 0.72), ey_a + eh_a),
            (ex_a - int(ew_a * 0.72), ey_a + eh_a),
        ]
        pygame.draw.polygon(ds, (10, 8, 16, a_cl), eye_p)
        pygame.draw.circle(ds, (255, 228, 126, a_cl), (ex_a, ey_a + int(0.2 * scale)), max(1, int(1.25 * scale)))
        pygame.draw.line(ds, (10, 6, 14, a_cl), (ex_a, ey_a - int(0.8 * scale)), (ex_a, ey_a + int(1.3 * scale)), 1)
    # Aloof aristocratic smirk
    pygame.draw.lines(ds, (34, 24, 46, a_cl), False, [(hx - int(2.2 * scale), hy + int(4.4 * scale)), (hx + int(0.4 * scale), hy + int(4.7 * scale)), (hx + int(3.0 * scale), hy + int(3.5 * scale))], 1)

    surf.blit(ds, (int(ax - mx), int(ay - my)))


def _draw_anti_magic_lightning(
    surf: pygame.Surface,
    cx: float,
    cy: float,
    radius: float,
    anim_t: float,
    count: int = 6,
    scale: float = 1.0,
) -> None:
    """Draw sleek crackling Black-and-Crimson Anti-Magic Thunder arcing cleanly around Asta's outer wings & aura (never blocking his face!)."""
    tick = int(anim_t * 14.0)
    rng = random.Random(tick * 7919 + int(radius * 13) + 666)
    for bi in range(count):
        base_a = (bi / float(count)) * math.tau + rng.uniform(-0.28, 0.28) + anim_t * 1.3
        # Keep lightning strictly outside the face (1.22*r -> 2.18*r) arcing tangentially around wings & horns!
        r0 = radius * rng.uniform(1.22, 1.48)
        r1 = radius * rng.uniform(1.62, 2.24)
        span = rng.uniform(0.42, 0.88) * rng.choice((-1.0, 1.0))
        pts = []
        segs = 5
        for k in range(segs + 1):
            f = k / float(segs)
            a = base_a + span * f + rng.uniform(-0.10, 0.10)
            rr = r0 + (r1 - r0) * f + rng.uniform(-radius * 0.14, radius * 0.14)
            rr = max(radius * 1.18, rr)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        w_blk = max(3, int(round(4.2 * scale)))
        w_red = max(2, int(round(2.2 * scale)))
        pygame.draw.lines(surf, (10, 6, 14, 238), False, pts, w_blk)
        pygame.draw.lines(surf, (252, 28, 52, 248), False, pts, w_red)
        pygame.draw.lines(surf, (255, 224, 230, 232), False, pts, 1)


def _draw_noelle_sea_lightning(
    surf: pygame.Surface,
    cx: float,
    cy: float,
    radius: float,
    anim_t: float,
    count: int = 5,
    scale: float = 1.0,
) -> None:
    """Perimeter electric sea-cyan & sea-gold ocean lightning arcing around Leviathan Noelle (never obstructing her face!)."""
    tick = int(anim_t * 14.0)
    rng = random.Random(tick * 6151 + int(radius * 17) + 888)
    for bi in range(count):
        base_a = (bi / float(count)) * math.tau + rng.uniform(-0.26, 0.26) - anim_t * 1.4
        r0 = radius * rng.uniform(1.24, 1.50)
        r1 = radius * rng.uniform(1.66, 2.24)
        span = rng.uniform(0.42, 0.86) * rng.choice((-1.0, 1.0))
        pts = []
        for k in range(6):
            f = k / 5.0
            a = base_a + span * f + rng.uniform(-0.10, 0.10)
            rr = max(radius * 1.20, r0 + (r1 - r0) * f + rng.uniform(-radius * 0.13, radius * 0.13))
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        col_mid = (255, 214, 78, 242) if bi % 2 == 0 else (64, 234, 255, 245)
        pygame.draw.lines(surf, (14, 56, 152, 226), False, pts, max(3, int(round(4.0 * scale))))
        pygame.draw.lines(surf, col_mid, False, pts, max(2, int(round(2.1 * scale))))
        pygame.draw.lines(surf, (236, 252, 255, 232), False, pts, 1)


def _draw_undine_spirit(
    surf: pygame.Surface,
    cx: float,
    cy: float,
    scale: float = 1.0,
    anim_t: float = 0.0,
    alpha: int = 255,
) -> None:
    """Draw translucent anime Water Spirit UNDINE floating gracefully beside Noelle Silva!"""
    if alpha <= 6:
        return
    sz = max(44, int(round(58 * scale)))
    us = pygame.Surface((sz, sz), pygame.SRCALPHA)
    mc = sz // 2
    s = scale
    sway = math.sin(anim_t * 6.4) * (2.6 * s)
    # Soft luminous aqua-pearl spirit halo
    pygame.draw.circle(us, (48, 242, 238, int(68 * alpha / 255)), (mc, mc), int(18 * s))
    pygame.draw.circle(us, (168, 255, 252, int(92 * alpha / 255)), (mc, mc), int(12 * s))
    # Flowing translucent liquid-water gown tail curving downward
    gown = [
        (mc - 4.5 * s, mc + 1.0 * s),
        (mc + 4.5 * s, mc + 1.0 * s),
        (mc + 7.5 * s + sway * 0.5, mc + 11.0 * s),
        (mc + 2.0 * s + sway, mc + 18.0 * s),
        (mc - 3.5 * s + sway * 0.8, mc + 14.5 * s),
        (mc - 6.8 * s + sway * 0.4, mc + 9.0 * s),
    ]
    pygame.draw.polygon(us, (42, 218, 236, int(196 * alpha / 255)), gown)
    pygame.draw.polygon(us, (218, 255, 255, int(235 * alpha / 255)), gown, max(1, int(1.2 * s)))
    # Graceful translucent water-ribbon arms & halo fin
    for side in (-1.0, 1.0):
        fin = [
            (mc + side * 3.0 * s, mc + 1.0 * s),
            (mc + side * 12.5 * s, mc - 4.5 * s + sway * 0.5),
            (mc + side * 10.0 * s, mc + 4.5 * s + sway * 0.4),
        ]
        pygame.draw.polygon(us, (96, 248, 244, int(162 * alpha / 255)), fin)
    # Flowing long Undine aqua hair + head + tiny pearl tiara
    hair = [
        (mc - 5.5 * s, mc - 6.0 * s),
        (mc, mc - 11.0 * s),
        (mc + 5.5 * s, mc - 6.0 * s),
        (mc + 8.5 * s - sway * 0.4, mc + 3.0 * s),
        (mc - 8.5 * s - sway * 0.4, mc + 3.0 * s),
    ]
    pygame.draw.polygon(us, (36, 186, 228, int(218 * alpha / 255)), hair)
    pygame.draw.circle(us, (218, 250, 255, alpha), (mc, int(mc - 4.8 * s)), max(3, int(4.4 * s)))
    # Tiny glowing aqua spirit eyes & crown glint
    pygame.draw.circle(us, (24, 142, 214, alpha), (int(mc - 1.6 * s), int(mc - 4.8 * s)), max(1, int(1.2 * s)))
    pygame.draw.circle(us, (24, 142, 214, alpha), (int(mc + 1.8 * s), int(mc - 4.8 * s)), max(1, int(1.2 * s)))
    pygame.draw.polygon(
        us,
        (255, 236, 148, alpha),
        [(mc - 3.6 * s, mc - 8.6 * s), (mc, mc - 13.0 * s), (mc + 3.6 * s, mc - 8.6 * s)],
    )
    surf.blit(us, (int(cx - mc), int(cy - mc)))


_BIRD_ART_CACHE: dict[tuple, pygame.Surface] = {}
_BIRD_ART_CACHE_MAX = 420


def draw_bird_artwork(
    surface: pygame.Surface,
    bird_key: str,
    cx: float,
    cy: float,
    radius: float,
    angle_rad: float = 0.0,
    state: dict | None = None,
) -> None:
    """Procedurally draw any of the 56 birds with rich layered 3D shading and signature gear (sprite-cached!)."""
    st = state or {}
    target_r = max(6.0, float(radius))
    scale_down = 1.0
    if target_r < 17.5:
        r = 20
        scale_down = target_r / float(r)
    else:
        r = int(round(target_r))

    war_cry = bool(st.get("war_cry", False))
    blink = bool(st.get("blink", False))
    dizzy = bool(st.get("dizzy", False))
    squint = float(st.get("squint", 0.0))
    wing_flap = float(st.get("wing_flap", 0.0))
    anim_t = float(st.get("anim_t", 0.0))

    # Skip caching only during continuous transformation / fuse / inflation frames
    can_cache = (
        float(st.get("devil_transform", 0.0)) <= 0.0
        and float(st.get("noelle_transform", 0.0)) <= 0.0
        and float(st.get("spirit_transform", 0.0)) <= 0.0
        and float(st.get("fuse_progress", 0.0)) <= 0.0
        and float(st.get("inflate_ratio", 0.0)) <= 0.0
        and float(st.get("drill_spin", 0.0)) == 0.0
    )
    cache_key: tuple | None = None
    img: pygame.Surface | None = None
    if can_cache:
        if anim_t == 0.0 or target_r <= 18.0:
            # UI preview & queue icons (<=18px) stay 100% cache-hot without evicting large hero sprites
            at_bucket = 0
        else:
            hz = 4.0 if IS_ANDROID else 6.0
            at_bucket = int(anim_t * hz) % 8
        cache_key = (
            bird_key,
            int(round(target_r * 2.0)),
            at_bucket,
            war_cry,
            blink,
            dizzy,
            int(round(squint * 4.0)),
            int(round(wing_flap / 4.0)),
            bool(st.get("six_eyes", False)),
            bool(st.get("devil_union", False)),
            bool(st.get("dark_magic", False)),
            bool(st.get("deflated", False)),
            bool(st.get("domain_active", False)),
            bool(st.get("in_magic", False)),
            str(st.get("noelle_form", "normal")),
            bool(st.get("spirit_dive", False)),
        )
        img = _BIRD_ART_CACHE.get(cache_key)
        if img is None and anim_t != 0.0:
            anim_t = (at_bucket / (6.0 if IS_ANDROID else 8.0)) if at_bucket > 0 else 0.0

    if img is None:
        # 1.5x supersampled HD anti-aliasing for crisp vector edges on mobile & PC (cached -> 0 FPS cost!)
        use_hd = (target_r >= 16.0 and can_cache and bird_key not in ("yami", "yuno", "asta", "noelle"))
        if use_hd:
            r_hi = int(round(r * 1.5))
            raw_hi = _render_bird_base_surface(bird_key, r_hi, 1.0, st, war_cry, blink, dizzy, squint, wing_flap, anim_t)
            tgt_sz = max(16, int(round(raw_hi.get_width() / 1.5)))
            img = pygame.transform.smoothscale(raw_hi, (tgt_sz, tgt_sz))
        else:
            img = _render_bird_base_surface(bird_key, r, scale_down, st, war_cry, blink, dizzy, squint, wing_flap, anim_t)
        img = fast_convert_alpha(img)
        if cache_key is not None:
            if len(_BIRD_ART_CACHE) >= _BIRD_ART_CACHE_MAX:
                for old_k in list(_BIRD_ART_CACHE.keys())[: _BIRD_ART_CACHE_MAX // 4]:
                    _BIRD_ART_CACHE.pop(old_k, None)
            _BIRD_ART_CACHE[cache_key] = img

    # Squash-and-stretch + pre-pop balloon swell + bright flash animation!
    sq_x = float(st.get("squash_x", 1.0))
    sq_y = float(st.get("squash_y", 1.0))
    dying_ratio = float(st.get("dying_ratio", 0.0))
    if dying_ratio > 0.0:
        swell = 1.0 + dying_ratio * 0.44
        sq_x *= swell * (1.0 + math.sin(dying_ratio * 24.0) * 0.08)
        sq_y *= swell * (1.0 - math.sin(dying_ratio * 24.0) * 0.08)
    out_img = img
    if abs(sq_x - 1.0) > 0.015 or abs(sq_y - 1.0) > 0.015:
        sw = max(12, int(round(out_img.get_width() * sq_x)))
        sh = max(12, int(round(out_img.get_height() * sq_y)))
        out_img = pygame.transform.smoothscale(out_img, (sw, sh))
    if dying_ratio > 0.0:
        if out_img is img:
            out_img = img.copy()
        flash = int(min(215, dying_ratio * 225))
        out_img.fill((flash, flash, flash, 0), special_flags=pygame.BLEND_RGBA_ADD)

    angle_deg = -math.degrees(angle_rad)
    rotated = out_img if abs(angle_deg) < 0.35 else pygame.transform.rotate(out_img, angle_deg)
    surface.blit(rotated, rotated.get_rect(center=(int(round(cx)), int(round(cy)))))


def _render_bird_base_surface(
    bird_key: str,
    r: int,
    scale_down: float,
    st: dict,
    war_cry: bool,
    blink: bool,
    dizzy: bool,
    squint: float,
    wing_flap: float,
    anim_t: float,
) -> pygame.Surface:
    """Render the unrotated, pre-squash base bird sprite surface for caching."""
    is_divine_6 = bird_key in ("gojo", "sukuna", "yami", "yuno", "asta", "noelle", "solaris", "seraph", "zeus", "hades", "athena", "chronos")
    if bird_key in ("yami", "yuno", "asta", "noelle"):
        canvas_sz = int(r * 6.4) + 38
    else:
        canvas_sz = (int(r * 5.2) + 28) if is_divine_6 else (int(r * 4.6) + 20)
    mid = canvas_sz // 2
    img = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
    outline = (22, 22, 28)

    # Local shortcuts passing live animation state to shaded body & expressive eyes
    def shaded_body(base_c: tuple[int, int, int], belly_c: tuple[int, int, int] | None) -> None:
        _draw_shaded_body(img, mid, r, base_c, belly_c, outline=outline, wing_flap=wing_flap)

    def draw_eyes(y_off: int = -2, eye_scale: float = 0.25, iris_col: tuple[int, int, int] = (20, 22, 28), ring_col: tuple[int, int, int] | None = None, glow_col: tuple[int, int, int] | None = None, x_mid: int = mid) -> None:
        _draw_eyes(img, x_mid, r, y_off=y_off, eye_scale=eye_scale, iris_col=iris_col, ring_col=ring_col, glow_col=glow_col, outline=outline, blink=blink, dizzy=dizzy, squint=squint)

    # Live tail wag & crest bounce helpers driven by anim_t
    tail_wag = int(round(math.sin(anim_t * 8.0) * 3.0))
    crest_bob = int(round(math.sin(anim_t * 5.6) * 2.0))

    # Enhanced animated Cosmic Tier Aura behind all 50 non-collab Cosmic Birds (excludes Gojo/Sukuna/Yami/Yuno/Asta/Noelle!)
    _draw_cosmic_tier_aura(img, mid, r, bird_key, anim_t)

    if bird_key == "gojo":
        # COSMIC BIRD X JUJUTSU KAISEN: REAL ANIME SATORU GOJO (THE STRONGEST)
        # Authentic JJK Gojo: High-collar dark Jujutsu High uniform w/ gold swirl button,
        # Blindfold (swept-up spiky snow-white hair) -> SIX EYES REVEAL (hair-down windswept white bangs,
        # crystalline sky-blue Six Eyes w/ snow-white eyelashes & lens-flare glint), plus orbiting Lapse Blue & Reversal Red!
        sc = r / 22.0
        six_eyes = bool(st.get("six_eyes", False)) or war_cry
        gp = 1.0 + math.sin(anim_t * (7.2 if six_eyes else 5.0)) * (0.09 if six_eyes else 0.05)

        # 1. Ethereal Limitless Infinity Aura (Sapphire-Cyan & Royal-Violet Space Distortion Ring!)
        glow = pygame.Surface((r * 6, r * 6), pygame.SRCALPHA)
        gc = (r * 6) // 2
        pygame.draw.circle(glow, (88, 42, 224, 58 if six_eyes else 36), (gc, gc), int(r * 1.82 * gp))
        pygame.draw.circle(glow, (56, 196, 255, 86 if six_eyes else 54), (gc, gc), int(r * 1.48 * gp))
        pygame.draw.circle(glow, (216, 248, 255, 102 if six_eyes else 64), (gc, gc), int(r * 1.18 * gp))
        # Shimmering Limitless Barrier Ring + Counter-Rotating Spatial Arcs!
        ring_r = int(r * 1.56)
        pygame.draw.circle(glow, (148, 238, 255, 92 if six_eyes else 54), (gc, gc), ring_r, max(1, int(round(1.4 * sc))))
        for ri in range(6):
            ra = anim_t * (2.6 if six_eyes else 1.5) + ri * (math.tau / 6.0)
            ar_c = (156, 244, 255, 206) if ri % 2 == 0 else (186, 118, 255, 186)
            pygame.draw.arc(glow, ar_c, (gc - ring_r, gc - ring_r, ring_r * 2, ring_r * 2), ra, ra + 0.42, max(1, int(round(2.0 * sc))))
        img.blit(glow, (mid - gc, mid - gc))

        # 2. Flowing Dark Jujutsu High Uniform Coat-Tail (sleek anime silhouette without jagged neon rim!)
        sw = math.sin(anim_t * 8.4) * 2.4 * sc
        coat_tail = [
            (mid - int(r * 0.74), mid + int(r * 0.20)),
            (mid - int(r * 1.24), mid + int(r * 0.04) + int(sw * 0.5)),
            (mid - int(r * 1.12), mid + int(r * 0.36) + int(sw * 0.5)),
            (mid - int(r * 1.28), mid + int(r * 0.62) - int(sw * 0.3)),
            (mid - int(r * 0.56), mid + int(r * 0.74)),
        ]
        pygame.draw.polygon(img, (18, 22, 40), coat_tail)
        pygame.draw.polygon(img, (42, 54, 88), coat_tail, max(1, int(round(1.5 * sc))))
        pygame.draw.line(
            img,
            (92, 206, 255) if six_eyes else (64, 134, 198),
            (mid - int(r * 1.06), mid + int(r * 0.54) - int(sw * 0.2)),
            (mid - int(r * 0.60), mid + int(r * 0.64)),
            max(1, int(round(1.2 * sc))),
        )

        # 3. Fair Anime Skin Face + Flush-Fitted Dark Navy Jujutsu High Stand-Collar Uniform!
        shaded_body((248, 224, 212), (228, 198, 188))
        # Circular-contour-fitted Jujutsu High high-collar jacket covering lower 34% of body!
        collar = [
            (mid - int(r * 0.94), mid + int(r * 0.30)),
            (mid - int(r * 0.46), mid + int(r * 0.38)),
            (mid + int(r * 0.04), mid + int(r * 0.44)),
            (mid + int(r * 0.52), mid + int(r * 0.38)),
            (mid + int(r * 0.94), mid + int(r * 0.30)),
        ]
        for k_arc in range(13):
            a_k = 0.32 + (k_arc / 12.0) * (math.pi - 0.64)
            collar.append((mid + int(math.cos(a_k) * (r - 1)), mid + int(math.sin(a_k) * (r - 1))))
        pygame.draw.polygon(img, (18, 22, 38), collar)
        # Crisp structured high stand-collar rim & vertical seam!
        pygame.draw.lines(img, (74, 102, 152), False, collar[:5], max(1, int(round(2.0 * sc))))
        pygame.draw.line(img, (44, 58, 92), (mid + int(r * 0.04), mid + int(r * 0.44)), (mid + int(r * 0.04), mid + int(r * 0.94)), max(1, int(round(1.6 * sc))))
        # Signature Jujutsu High Golden Swirl Uniform Button!
        bx_btn, by_btn = mid + int(r * 0.24), mid + int(r * 0.62)
        br_btn = max(2, int(round(3.4 * sc)))
        pygame.draw.circle(img, (248, 208, 72), (bx_btn, by_btn), br_btn)
        pygame.draw.circle(img, (142, 92, 14), (bx_btn, by_btn), br_btn, 1)
        pygame.draw.circle(img, (255, 246, 188), (bx_btn - int(0.5 * sc), by_btn - int(0.5 * sc)), max(1, br_btn // 3))
        pygame.draw.circle(img, (18, 22, 36), (mid, mid), r, max(1, int(round(2.0 * sc))))

        # 4. REAL ANIME SATORU GOJO EYES / BLINDFOLD + ICONIC SNOW-WHITE HAIR!
        hb = math.sin(anim_t * 6.2) * 1.8 * sc
        if six_eyes and not dizzy:
            # --- SIX EYES REVEALED: Dazzling Crystalline Sky-Blue Eyes + Snow-White Eyelashes + Windswept Hair-Down Bangs! ---
            # Back layer of windswept snow-white Gojo hair
            hair_back = [
                (mid - int(r * 1.02), mid - int(r * 0.08)),
                (mid - int(r * 1.34), mid - int(r * 0.64) + int(hb)),
                (mid - int(r * 0.92), mid - int(r * 1.32) - int(hb * 0.5)),
                (mid - int(r * 0.34), mid - int(r * 1.04)),
                (mid - int(r * 0.14), mid - int(r * 1.56) + int(hb)),
                (mid + int(r * 0.26), mid - int(r * 1.08)),
                (mid + int(r * 0.62), mid - int(r * 1.44) - int(hb * 0.6)),
                (mid + int(r * 1.18), mid - int(r * 0.96) + int(hb * 0.5)),
                (mid + int(r * 1.02), mid - int(r * 0.10)),
                (mid, mid - int(r * 0.44)),
            ]
            pygame.draw.polygon(img, (194, 218, 244), hair_back)
            pygame.draw.polygon(img, (34, 46, 72), hair_back, max(1, int(round(1.6 * sc))))

            # DAZZLING MAPPA ANIME SIX EYES (Razor-sharp almond shape, faceted crystalline sky-blue iris, pure snow-white eyelashes!)
            for side_s, ex_off in ((-1.0, -0.30), (1.0, 0.34)):
                ex_c = mid + int(r * ex_off)
                ey_g = mid - int(r * 0.12)
                ew = max(5, int(round(6.2 * sc)))
                eh = max(4, int(round(4.4 * sc)))
                # Tight delicate cyan socket sheen (NEVER bulky round goggles!)
                eg = pygame.Surface((ew * 4, eh * 4), pygame.SRCALPHA)
                pygame.draw.ellipse(eg, (98, 226, 255, 68), (int(ew * 0.72), int(eh * 0.65), int(ew * 2.56), int(eh * 2.70)))
                img.blit(eg, (ex_c - ew * 2, ey_g - eh * 2))
                # Sleek almond anime eye contour
                eye_poly = [
                    (ex_c - ew, ey_g + int(side_s * 0.8 * sc)),
                    (ex_c - int(ew * 0.42), ey_g - eh),
                    (ex_c + int(ew * 0.46), ey_g - eh),
                    (ex_c + ew, ey_g - int(side_s * 0.8 * sc)),
                    (ex_c + int(ew * 0.36), ey_g + int(eh * 0.84)),
                    (ex_c - int(ew * 0.36), ey_g + int(eh * 0.84)),
                ]
                pygame.draw.polygon(img, (248, 252, 255), eye_poly)
                # Multi-ring crystalline Six Eyes sky-blue iris with delicate radial facets!
                ir_r = max(3, int(round(4.0 * sc)))
                pygame.draw.circle(img, (20, 114, 236), (ex_c + int(0.4 * sc), ey_g), ir_r)
                pygame.draw.circle(img, (72, 208, 255), (ex_c + int(0.4 * sc), ey_g), max(2, int(round(3.1 * sc))))
                pygame.draw.circle(img, (186, 246, 255), (ex_c + int(0.4 * sc), ey_g), max(1, int(round(1.9 * sc))))
                if ir_r >= 7:
                    for fi in range(6):
                        fa = anim_t * 1.4 + fi * (math.tau / 6.0)
                        pygame.draw.line(
                            img, (232, 252, 255),
                            (ex_c + int(0.4 * sc + math.cos(fa) * ir_r * 0.36), ey_g + int(math.sin(fa) * ir_r * 0.36)),
                            (ex_c + int(0.4 * sc + math.cos(fa) * ir_r * 0.84), ey_g + int(math.sin(fa) * ir_r * 0.84)),
                            1,
                        )
                pygame.draw.circle(img, (16, 78, 188), (ex_c + int(0.4 * sc), ey_g), max(1, int(round(1.1 * sc))))
                # Dual anime specular sparkles inside the Six Eyes!
                pygame.draw.circle(img, WHITE, (ex_c - int(1.3 * sc), ey_g - int(1.4 * sc)), max(1, int(round(1.3 * sc))))
                pygame.draw.circle(img, WHITE, (ex_c + int(1.6 * sc), ey_g + int(1.2 * sc)), max(1, int(round(0.8 * sc))))
                pygame.draw.polygon(img, (32, 48, 82), eye_poly, max(1, int(round(1.1 * sc))))
                # Iconic Gojo SNOW-WHITE upper eyelashes (soft pale-blue base + bright pure-white top stroke!)
                lash_pts = [(ex_c - ew - int(1.4 * sc), ey_g - int(eh * 0.50)), (ex_c, ey_g - eh - int(0.9 * sc)), (ex_c + ew + int(1.4 * sc), ey_g - int(eh * 0.50))]
                pygame.draw.lines(img, (192, 218, 244), False, lash_pts, max(2, int(round(3.0 * sc))))
                pygame.draw.lines(img, WHITE, False, lash_pts, max(1, int(round(1.8 * sc))))
                # Crisp Six Eyes star-glint accent on outer eye!
                if side_s > 0.0:
                    gl_w = int(round((8.5 + math.sin(anim_t * 10.0) * 2.0) * sc))
                    pygame.draw.line(img, (176, 246, 255), (ex_c - gl_w, ey_g), (ex_c + gl_w, ey_g), 1)
                    pygame.draw.line(img, WHITE, (ex_c, ey_g - int(eh * 0.9)), (ex_c, ey_g + int(eh * 0.9)), 1)

            # Windswept snow-white Gojo bangs cascading stylishly over his forehead (framing his Six Eyes cleanly!)
            hair_front = [
                (mid - int(r * 0.96), mid - int(r * 0.22)),
                (mid - int(r * 1.06), mid - int(r * 0.92) + int(hb * 0.7)),
                (mid - int(r * 0.56), mid - int(r * 0.64)),
                (mid - int(r * 0.44), mid - int(r * 1.34) - int(hb * 0.4)),
                (mid - int(r * 0.06), mid - int(r * 0.66)),
                (mid + int(r * 0.20), mid - int(r * 1.38) + int(hb * 0.7)),
                (mid + int(r * 0.48), mid - int(r * 0.68)),
                (mid + int(r * 0.84), mid - int(r * 1.16) - int(hb * 0.4)),
                (mid + int(r * 0.98), mid - int(r * 0.24)),
                # Swept bangs parting right above both eyes!
                (mid + int(r * 0.64), mid - int(r * 0.46)),
                (mid + int(r * 0.14), mid - int(r * 0.24)),  # Stylish center bang strand between eyes!
                (mid - int(r * 0.08), mid - int(r * 0.54)),
                (mid - int(r * 0.56), mid - int(r * 0.42)),
            ]
            pygame.draw.polygon(img, (246, 251, 255), hair_front)
            for sx0, sy0, sx1, sy1 in ((-0.54, -0.44, -0.44, -1.12), (0.04, -0.42, 0.20, -1.16), (0.56, -0.48, 0.78, -0.98)):
                pygame.draw.line(img, (198, 222, 246), (mid + int(r * sx0), mid + int(r * sy0)), (mid + int(r * sx1), mid + int(r * sy1)), max(1, int(round(1.2 * sc))))
            pygame.draw.polygon(img, (56, 74, 108), hair_front, max(1, int(round(1.4 * sc))))
        else:
            # --- BLINDFOLD ON (IDLE / AIM): Iconic Tall Upward-Swept Spiky Snow-White Hair + Matte-Black Blindfold! ---
            bf_top = mid - int(r * 0.46)
            bf_bot = mid + int(r * 0.06)
            bf_hw_t = int(math.sqrt(max(4.0, (r - 1) ** 2 - (r * 0.46) ** 2)))
            bf_hw_b = int(math.sqrt(max(4.0, (r - 1) ** 2 - (r * 0.06) ** 2)))
            bf_poly = [
                (mid - bf_hw_t - int(sc), bf_top),
                (mid + bf_hw_t + int(sc), bf_top),
                (mid + bf_hw_b + int(sc), bf_bot),
                (mid - bf_hw_b - int(sc), bf_bot),
            ]
            pygame.draw.polygon(img, (14, 16, 24), bf_poly)
            # Subtle fabric highlights & gentle anime cloth fold
            pygame.draw.line(img, (44, 54, 78), bf_poly[0], bf_poly[1], max(1, int(round(1.3 * sc))))
            pygame.draw.line(img, (32, 40, 58), (mid - int(bf_hw_b * 0.78), bf_bot - int(3 * sc)), (mid + int(bf_hw_b * 0.78), bf_bot - int(3 * sc)), max(1, int(round(1.0 * sc))))
            pygame.draw.line(img, (44, 54, 78), bf_poly[3], bf_poly[2], max(1, int(round(1.3 * sc))))
            # Fluttering black blindfold cloth tails on the left
            bf_cy = (bf_top + bf_bot) // 2
            pygame.draw.line(img, (16, 18, 28), (mid - bf_hw_b, bf_cy), (mid - r - int(11 * sc), bf_cy - int(5 * sc) + int(sw * 0.6)), max(2, int(round(3.0 * sc))))
            pygame.draw.line(img, (16, 18, 28), (mid - bf_hw_b, bf_cy + int(2 * sc)), (mid - r - int(10 * sc), bf_cy + int(6 * sc) - int(sw * 0.5)), max(2, int(round(2.6 * sc))))
            # Delicate slender cyan Six Eyes crescent shimmer faintly sensing through the matte-black blindfold!
            sh_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
            sh_a = int(128 + 64 * math.sin(anim_t * 3.8))
            for gx_e in (mid - int(r * 0.28), mid + int(r * 0.34)):
                pygame.draw.line(sh_s, (118, 232, 255, sh_a), (gx_e - int(3.4 * sc), bf_cy), (gx_e + int(3.4 * sc), bf_cy), max(1, int(round(1.6 * sc))))
            img.blit(sh_s, (0, 0))

            # Iconic Season-1 Tall Spiky Upward-Swept Snow-White Gojo Hair propped up by the blindfold!
            hair_back = [
                (mid - int(r * 0.94), bf_top + int(2 * sc)),
                (mid - int(r * 1.24), mid - int(r * 1.08) + int(hb)),
                (mid - int(r * 0.76), mid - int(r * 1.56) - int(hb * 0.5)),
                (mid - int(r * 0.36), mid - int(r * 1.14)),
                (mid - int(r * 0.12), mid - int(r * 1.78) + int(hb)),
                (mid + int(r * 0.22), mid - int(r * 1.20)),
                (mid + int(r * 0.56), mid - int(r * 1.66) - int(hb * 0.6)),
                (mid + int(r * 1.12), mid - int(r * 1.14) + int(hb * 0.4)),
                (mid + int(r * 0.94), bf_top + int(2 * sc)),
            ]
            pygame.draw.polygon(img, (196, 218, 244), hair_back)
            pygame.draw.polygon(img, (44, 58, 88), hair_back, max(1, int(round(1.4 * sc))))
            hair_front = [
                (mid - int(r * 0.88), bf_top + int(2 * sc)),
                (mid - int(r * 0.96), mid - int(r * 1.28) + int(hb * 0.6)),
                (mid - int(r * 0.52), mid - int(r * 0.90)),
                (mid - int(r * 0.36), mid - int(r * 1.58) - int(hb * 0.4)),
                (mid - int(r * 0.04), mid - int(r * 0.94)),
                (mid + int(r * 0.24), mid - int(r * 1.62) + int(hb * 0.6)),
                (mid + int(r * 0.50), mid - int(r * 0.96)),
                (mid + int(r * 0.86), mid - int(r * 1.34) - int(hb * 0.4)),
                (mid + int(r * 0.88), bf_top + int(2 * sc)),
                # Organic root wisps softly overlapping the top rim of the black blindfold!
                (mid + int(r * 0.56), bf_top + int(5.5 * sc)),
                (mid + int(r * 0.28), bf_top + int(0.5 * sc)),
                (mid + int(r * 0.02), bf_top + int(6.5 * sc)),
                (mid - int(r * 0.26), bf_top + int(0.5 * sc)),
                (mid - int(r * 0.54), bf_top + int(5.0 * sc)),
            ]
            pygame.draw.polygon(img, (248, 252, 255), hair_front)
            for sx0, sy0, sx1, sy1 in ((-0.52, -0.44, -0.38, -1.36), (0.04, -0.42, 0.22, -1.42), (0.50, -0.44, 0.78, -1.16)):
                pygame.draw.line(img, (198, 222, 246), (mid + int(r * sx0), mid + int(r * sy0)), (mid + int(r * sx1), mid + int(r * sy1)), max(1, int(round(1.2 * sc))))
            pygame.draw.polygon(img, (54, 72, 106), hair_front, max(1, int(round(1.4 * sc))))

        # 5. Confident Satoru Gojo Half-Smirk + Compact Sleek Beak (cleanly below eyes/blindfold!)
        sm_pts = [
            (mid - int(r * 0.30), mid + int(r * 0.17)),
            (mid - int(r * 0.04), mid + int(r * 0.23)),
            (mid + int(r * 0.14), mid + int(r * 0.14)),
        ]
        pygame.draw.lines(img, (38, 42, 60), False, sm_pts, max(1, int(round(1.6 * sc))))
        _draw_two_part_beak(
            img,
            mid + int(r * 0.14),
            mid + int(r * 0.18),
            int(r * 0.60),
            max(5, int(round(6.4 * sc))),
            top_col=(255, 224, 112),
            bot_col=(224, 152, 48),
            open_mouth=war_cry,
        )

        # 6. Twin Orbiting Limitless Cursed Orbs: LAPSE BLUE (Imploding Cyan Vortex) & REVERSAL RED (Repelling Scarlet Flare)!
        for oi, (o_out, o_mid, o_in) in enumerate((
            ((42, 168, 255), (146, 236, 255), WHITE),
            ((248, 38, 62), (255, 134, 146), WHITE),
        )):
            oa = anim_t * 3.4 + oi * math.pi
            ox = mid + int(math.cos(oa) * (r + 12 * sc))
            oy = mid + int(math.sin(oa) * (r * 0.78 + 8 * sc))
            orad = max(3, int(round(5.2 * sc)))
            pygame.draw.circle(img, o_out, (ox, oy), orad + 2)
            pygame.draw.circle(img, o_mid, (ox, oy), orad)
            pygame.draw.circle(img, o_in, (ox, oy), max(2, orad // 2))

    elif bird_key == "sukuna":
        # COSMIC BIRD X JUJUTSU KAISEN: REAL ANIME RYOMEN SUKUNA (KING OF CURSES)
        # Authentic Shibuya/Heian Sukuna: Swept-back salmon-rose hair w/ dark undercut, 4 fierce crimson eyes,
        # symmetrical black cursed markings, white kimono w/ black lapels & crimson obi, and dark-crimson cursed aura!
        sc = r / 22.0
        domain_active = bool(st.get("domain_active", False))
        gp = 1.0 + math.sin(anim_t * (8.4 if domain_active else 5.8)) * (0.10 if domain_active else 0.06)

        # 1. Blazing Dark-Crimson & Obsidian JJK Cursed Energy Aura + Subtle Malevolent Torii Crest
        glow = pygame.Surface((r * 6, r * 6), pygame.SRCALPHA)
        gc = (r * 6) // 2
        pygame.draw.circle(glow, (18, 4, 10, 128 if domain_active else 92), (gc, gc), int(r * 1.82 * gp))
        pygame.draw.circle(glow, (192, 16, 36, 96 if domain_active else 68), (gc, gc), int(r * 1.46 * gp))
        pygame.draw.circle(glow, (255, 62, 56, 74 if domain_active else 48), (gc, gc), int(r * 1.18 * gp))
        # Flickering JJK black-rimmed crimson cursed flame tongues rising behind Sukuna!
        for fi in range(7):
            fa = -math.pi * 0.88 + (fi / 6.0) * math.pi * 0.76
            f_h = r * (1.58 + 0.24 * math.sin(anim_t * 11.0 + fi * 1.7)) * (1.12 if domain_active else 1.0)
            fx_b = gc + math.cos(fa) * (r * 0.92)
            fy_b = gc + math.sin(fa) * (r * 0.92)
            fx_t = gc + math.cos(fa + math.sin(anim_t * 9.0 + fi) * 0.08) * f_h
            fy_t = gc + math.sin(fa) * f_h
            nx_f, ny_f = -math.sin(fa), math.cos(fa)
            fw = 4.6 * sc
            f_poly = [(fx_t, fy_t), (fx_b + nx_f * fw, fy_b + ny_f * fw), (fx_b - nx_f * fw, fy_b - ny_f * fw)]
            pygame.draw.polygon(glow, (16, 4, 10, 178), f_poly)
            pygame.draw.polygon(glow, (238, 28, 48, 198), f_poly, max(1, int(round(1.6 * sc))))
        # Rotating thin crimson Cleave & Dismantle slash arcs framing the King of Curses!
        for ri in range(4):
            ra = -anim_t * (3.2 if domain_active else 1.9) + ri * (math.tau / 4.0)
            arc_r = int(r * 1.56)
            pygame.draw.arc(glow, (255, 48, 66, 196), (gc - arc_r, gc - arc_r, arc_r * 2, arc_r * 2), ra, ra + 0.56, max(1, int(round(2.0 * sc))))
        img.blit(glow, (mid - gc, mid - gc))

        # 2. Flowing White Shibuya/Heian Kimono Sleeves & Haori Sash Tails (with jet-black trim & crimson lining!)
        sw = math.sin(anim_t * 8.6) * 3.0 * sc
        sleeve_l = [
            (mid - int(r * 0.82), mid + int(r * 0.08)),
            (mid - int(r * 1.62), mid - int(r * 0.24) + int(sw)),
            (mid - int(r * 1.46), mid + int(r * 0.36) + int(sw * 0.6)),
            (mid - int(r * 1.58), mid + int(r * 0.68) - int(sw * 0.4)),
            (mid - int(r * 0.64), mid + int(r * 0.78)),
        ]
        pygame.draw.polygon(img, (240, 234, 228), sleeve_l)
        pygame.draw.polygon(img, (20, 14, 20), sleeve_l, max(1, int(round(2.0 * sc))))
        pygame.draw.line(img, (198, 24, 42), sleeve_l[1], sleeve_l[3], max(1, int(round(2.2 * sc))))

        # 3. Sculpted Warm Anime Skin Face + Flush-Fitted White Shibuya Kimono Robe with Jet-Black Lapels & Crimson Obi!
        shaded_body((244, 206, 184), (220, 178, 156))
        # Circular-contour-fitted White Kimono Robe covering lower 35% of body (clean breathing room for ALL 4 eyes & tattoos!)
        kimono = []
        # Left chest collar -> open V showing black cursed chest bands -> right chest collar -> circular lower rim!
        kimono.append((mid - int(r * 0.92), mid + int(r * 0.34)))
        kimono.append((mid - int(r * 0.34), mid + int(r * 0.36)))
        kimono.append((mid + int(r * 0.04), mid + int(r * 0.66)))
        kimono.append((mid + int(r * 0.38), mid + int(r * 0.36)))
        kimono.append((mid + int(r * 0.92), mid + int(r * 0.34)))
        for k_arc in range(13):
            a_k = 0.35 + (k_arc / 12.0) * (math.pi - 0.70)
            kimono.append((mid + int(math.cos(a_k) * (r - 1)), mid + int(math.sin(a_k) * (r - 1))))
        pygame.draw.polygon(img, (248, 244, 240), kimono)
        # Signature black cursed chest bands peeking cleanly inside the open kimono V-neck!
        pygame.draw.line(img, (18, 14, 22), (mid - int(r * 0.18), mid + int(r * 0.45)), (mid + int(r * 0.22), mid + int(r * 0.45)), max(1, int(round(1.8 * sc))))
        pygame.draw.line(img, (18, 14, 22), (mid - int(r * 0.11), mid + int(r * 0.56)), (mid + int(r * 0.16), mid + int(r * 0.56)), max(1, int(round(1.6 * sc))))
        # Crisp crossed Jet-Black Kimono Lapels + Blood-Crimson Obi Sash!
        lap_w = max(2, int(round(3.4 * sc)))
        pygame.draw.line(img, (18, 14, 22), (mid - int(r * 0.38), mid + int(r * 0.34)), (mid + int(r * 0.22), mid + int(r * 0.90)), lap_w)
        pygame.draw.line(img, (18, 14, 22), (mid + int(r * 0.42), mid + int(r * 0.34)), (mid - int(r * 0.04), mid + int(r * 0.74)), lap_w)
        obi_y = mid + int(r * 0.78)
        obi_hw = int(math.sqrt(max(1.0, (r - 2) ** 2 - (r * 0.78) ** 2)))
        pygame.draw.line(img, (176, 18, 34), (mid - obi_hw, obi_y), (mid + obi_hw, obi_y), max(2, int(round(4.4 * sc))))
        pygame.draw.line(img, (242, 46, 62), (mid - int(obi_hw * 0.85), obi_y - int(sc)), (mid + int(obi_hw * 0.85), obi_y - int(sc)), max(1, int(round(1.4 * sc))))
        pygame.draw.circle(img, (24, 14, 22), (mid, mid), r, max(1, int(round(2.0 * sc))))

        # 4. REAL ANIME SHIBUYA SUKUNA HAIR — Dark Undercut + Layered Swept-Back Spiky Salmon-Rose Crown!
        hb = math.sin(anim_t * 6.4) * 1.6 * sc
        for side_u in (-1.0, 1.0):
            u_poly = [
                (mid + int(side_u * r * 0.98), mid - int(r * 0.06)),
                (mid + int(side_u * r * 0.86), mid - int(r * 0.48)),
                (mid + int(side_u * r * 0.72), mid - int(r * 0.16)),
            ]
            pygame.draw.polygon(img, (34, 18, 26), u_poly)

        hair_back = [
            (mid - int(r * 0.98), mid - int(r * 0.24)),
            (mid - int(r * 1.38), mid - int(r * 0.80) + int(hb)),
            (mid - int(r * 0.88), mid - int(r * 0.88)),
            (mid - int(r * 0.94), mid - int(r * 1.50) - int(hb * 0.6)),
            (mid - int(r * 0.42), mid - int(r * 1.08)),
            (mid - int(r * 0.24), mid - int(r * 1.68) + int(hb)),
            (mid + int(r * 0.14), mid - int(r * 1.14)),
            (mid + int(r * 0.44), mid - int(r * 1.58) - int(hb * 0.7)),
            (mid + int(r * 0.68), mid - int(r * 1.00)),
            (mid + int(r * 1.18), mid - int(r * 1.16) + int(hb * 0.5)),
            (mid + int(r * 0.98), mid - int(r * 0.26)),
            (mid, mid - int(r * 0.56)),
        ]
        pygame.draw.polygon(img, (196, 74, 96), hair_back)
        pygame.draw.polygon(img, (36, 16, 26), hair_back, max(1, int(round(1.8 * sc))))

        hair_front = [
            (mid - int(r * 0.90), mid - int(r * 0.28)),
            (mid - int(r * 1.12), mid - int(r * 0.94) + int(hb * 0.7)),
            (mid - int(r * 0.64), mid - int(r * 0.70)),
            (mid - int(r * 0.62), mid - int(r * 1.36) - int(hb * 0.5)),
            (mid - int(r * 0.18), mid - int(r * 0.78)),
            (mid + int(r * 0.04), mid - int(r * 1.46) + int(hb)),
            (mid + int(r * 0.36), mid - int(r * 0.80)),
            (mid + int(r * 0.78), mid - int(r * 1.26) - int(hb * 0.5)),
            (mid + int(r * 0.92), mid - int(r * 0.32)),
            (mid + int(r * 0.54), mid - int(r * 0.58)),
            (mid + int(r * 0.08), mid - int(r * 0.68)),
            (mid - int(r * 0.46), mid - int(r * 0.56)),
        ]
        pygame.draw.polygon(img, (246, 128, 144), hair_front)
        pygame.draw.polygon(img, (44, 18, 28), hair_front, max(1, int(round(1.6 * sc))))
        for hx0, hy0, hx1, hy1 in (
            (-0.56, -0.84, -0.58, -1.26),
            (-0.04, -0.90, 0.03, -1.36),
            (0.46, -0.86, 0.70, -1.18),
        ):
            pygame.draw.line(
                img, (255, 184, 194),
                (mid + int(r * hx0), mid + int(r * hy0)),
                (mid + int(r * hx1), mid + int(r * hy1)),
                max(1, int(round(1.4 * sc))),
            )

        # 5. ICONIC SYMMETRICAL RYOMEN SUKUNA BLACK CURSED TATTOOS!
        tat_c = (18, 12, 20)
        tw = max(1, int(round(2.1 * sc)))
        # Double curved forehead marks cleanly framed above his brows
        pygame.draw.lines(img, tat_c, False, [(mid - int(r * 0.24), mid - int(r * 0.62)), (mid - int(r * 0.14), mid - int(r * 0.52)), (mid - int(r * 0.20), mid - int(r * 0.42))], tw)
        pygame.draw.lines(img, tat_c, False, [(mid + int(r * 0.34), mid - int(r * 0.62)), (mid + int(r * 0.24), mid - int(r * 0.52)), (mid + int(r * 0.30), mid - int(r * 0.42))], tw)
        # Signature black horizontal band across the bridge of his nose!
        pygame.draw.line(img, tat_c, (mid - int(r * 0.10), mid - int(r * 0.18)), (mid + int(r * 0.20), mid - int(r * 0.18)), max(2, int(round(2.4 * sc))))
        # Twin sweeping curved tribal cheek marks framing BOTH lower cheeks!
        pygame.draw.lines(
            img, tat_c, False,
            [
                (mid - int(r * 0.80), mid - int(r * 0.12)),
                (mid - int(r * 0.64), mid + int(r * 0.10)),
                (mid - int(r * 0.72), mid + int(r * 0.28)),
            ],
            tw,
        )
        pygame.draw.lines(
            img, tat_c, False,
            [
                (mid + int(r * 0.82), mid - int(r * 0.12)),
                (mid + int(r * 0.68), mid + int(r * 0.10)),
                (mid + int(r * 0.74), mid + int(r * 0.28)),
            ],
            tw,
        )

        # 6. FOUR FIERCE UNOBSTRUCTED ANIME SUKUNA CRIMSON EYES (2 Sharp Almond Upper Eyes + 2 Menacing Narrow Lower Slit-Eyes!)
        for side_s, ex_off in ((-1.0, -0.32), (1.0, 0.36)):
            ex_c = mid + int(r * ex_off)
            ey_u = mid - int(r * 0.26)
            ew = max(4, int(round(5.4 * sc)))
            eh = max(3, int(round(3.4 * sc)))
            if not dizzy:
                sl_t = int(round(side_s * 1.4 * sc))
                eye_poly = [
                    (ex_c - ew, ey_u - sl_t),
                    (ex_c, ey_u - eh),
                    (ex_c + ew, ey_u + sl_t),
                    (ex_c, ey_u + eh),
                ]
                pygame.draw.polygon(img, (255, 248, 244), eye_poly)
                ir_r = max(2, int(round(2.8 * sc)))
                pygame.draw.circle(img, (226, 18, 42), (ex_c + int(side_s * 0.5 * sc), ey_u), ir_r)
                pygame.draw.circle(img, (255, 118, 108), (ex_c + int(side_s * 0.5 * sc), ey_u), max(1, int(round(1.5 * sc))))
                pygame.draw.circle(img, (18, 8, 14), (ex_c + int(side_s * 0.5 * sc), ey_u), max(1, int(round(1.0 * sc))))
                pygame.draw.circle(img, WHITE, (ex_c - int(sc), ey_u - int(sc)), max(1, int(round(0.8 * sc))))
                pygame.draw.polygon(img, (20, 12, 18), eye_poly, max(1, int(round(1.4 * sc))))
                pygame.draw.line(
                    img, (20, 12, 18),
                    (ex_c - ew - int(sc), ey_u - eh + int(side_s * 1.5 * sc) - int(sc)),
                    (ex_c + ew + int(sc), ey_u - eh - int(side_s * 2.2 * sc)),
                    max(2, int(round(2.4 * sc))),
                )
                # SECOND PAIR OF EYES: Cleanly visible narrow crimson Sukuna lower slit-eyes right beneath BOTH eyes!
                ey_l = ey_u + eh + max(3, int(round(3.4 * sc)))
                lw = max(3, int(round(4.6 * sc)))
                lh = max(2, int(round(2.1 * sc)))
                low_eye = [
                    (ex_c - lw, ey_l - int(side_s * 0.8 * sc)),
                    (ex_c, ey_l - lh),
                    (ex_c + lw, ey_l + int(side_s * 0.8 * sc)),
                    (ex_c, ey_l + lh),
                ]
                pygame.draw.polygon(img, (238, 26, 48), low_eye)
                pygame.draw.circle(img, (255, 232, 186), (ex_c, ey_l), max(1, int(round(1.0 * sc))))
                pygame.draw.polygon(img, (18, 10, 16), low_eye, max(1, int(round(1.2 * sc))))

        # 7. Sleek Menacing Sukuna Fang-Smirk + Compact Sharp King of Curses Beak (cleanly below ALL 4 eyes!)
        sm_pts = [
            (mid - int(r * 0.36), mid + int(r * 0.16)),
            (mid - int(r * 0.08), mid + int(r * 0.26)),
            (mid + int(r * 0.16), mid + int(r * 0.16)),
        ]
        pygame.draw.lines(img, (24, 12, 18), False, sm_pts, max(1, int(round(2.0 * sc))))
        pygame.draw.polygon(img, WHITE, [(mid - int(r * 0.25), mid + int(r * 0.19)), (mid - int(r * 0.20), mid + int(r * 0.29)), (mid - int(r * 0.15), mid + int(r * 0.22))])
        _draw_two_part_beak(
            img,
            mid + int(r * 0.12),
            mid + int(r * 0.22),
            int(r * 0.62),
            max(5, int(round(6.6 * sc))),
            top_col=(244, 192, 92),
            bot_col=(182, 34, 46),
            open_mouth=war_cry or domain_active,
        )

        # 8. Orbiting Signature Emblems: Razor Crimson Cleave Cross-Slash & Blazing Fūga Molten Fire-Orb!
        oa1 = -anim_t * 3.4
        cx1 = mid + int(math.cos(oa1) * (r + 12 * sc))
        cy1 = mid + int(math.sin(oa1) * (r * 0.78 + 8 * sc))
        csz = max(4, int(round(6.5 * sc)))
        pygame.draw.line(img, (246, 32, 56), (cx1 - csz, cy1 - csz), (cx1 + csz, cy1 + csz), max(2, int(round(2.4 * sc))))
        pygame.draw.line(img, (246, 32, 56), (cx1 + csz, cy1 - csz), (cx1 - csz, cy1 + csz), max(2, int(round(2.4 * sc))))
        pygame.draw.line(img, WHITE, (cx1 - csz + 1, cy1 - csz + 1), (cx1 + csz - 1, cy1 + csz - 1), 1)
        pygame.draw.line(img, WHITE, (cx1 + csz - 1, cy1 - csz + 1), (cx1 - csz + 1, cy1 + csz - 1), 1)

        oa2 = oa1 + math.pi
        fx2 = mid + int(math.cos(oa2) * (r + 12 * sc))
        fy2 = mid + int(math.sin(oa2) * (r * 0.78 + 8 * sc))
        fr2 = max(3, int(round(5.4 * sc)))
        pygame.draw.circle(img, (226, 46, 26), (fx2, fy2), fr2 + 2)
        pygame.draw.circle(img, (255, 148, 32), (fx2, fy2), fr2)
        pygame.draw.circle(img, (255, 250, 212), (fx2, fy2), max(2, fr2 // 2))

    elif bird_key == "yami":
        # LIMITED COLLAB #3: CAPTAIN YAMI SUKEHIRO (Cosmic Bird X Black Clover)
        # Normal Captain Yami AND Authentic Black Clover DEVIL UNION: YAMI x SUPREME DEVIL ADRAMELECH (4 Curved Horns + Dark-Light Wings + Samurai-Devil Armor)!
        dark_surge = bool(st.get("dark_magic", False))
        d_union = bool(st.get("devil_union", False))
        sc = r / 22.0
        gp = 1.0 + math.sin(anim_t * (7.6 if d_union else (7.2 if dark_surge else 5.2))) * (0.08 if d_union else (0.09 if dark_surge else 0.05))

        # 1. BACKDROP AURA: High-Contrast Black Clover Dark-Light Eclipse Aura in Devil Union!
        aura_sz = int(r * 6.2) + 28
        glow = pygame.Surface((aura_sz, aura_sz), pygame.SRCALPHA)
        gc = aura_sz // 2
        if d_union:
            # Clean, refined manga high-contrast aura: Abyssal Black-Violet left, Celestial Pure-White/Pale-Gold right!
            pygame.draw.circle(glow, (10, 4, 22, 118), (gc - int(4 * sc), gc), int(r * 1.98 * gp))
            pygame.draw.circle(glow, (124, 34, 224, 72), (gc - int(7 * sc), gc), int(r * 1.66 * gp))
            pygame.draw.circle(glow, (255, 238, 168, 66), (gc + int(6 * sc), gc), int(r * 1.66 * gp))
            pygame.draw.circle(glow, (255, 252, 238, 74), (gc + int(3 * sc), gc), int(r * 1.24 * gp))
            # Crisp thin rotating Qliphoth Dark-Light circle (subtle, never muddying the face!)
            rr_du = int(r * 1.84 * gp)
            for ri in range(6):
                ra = anim_t * 2.2 + ri * (math.tau / 6.0)
                col_a = (182, 82, 255, 178) if ri % 2 == 0 else (255, 240, 176, 192)
                pygame.draw.arc(glow, col_a, (gc - rr_du, gc - rr_du, rr_du * 2, rr_du * 2), ra, ra + 0.52, max(1, int(2.0 * sc)))
        else:
            pygame.draw.circle(glow, (12, 4, 24, 118 if dark_surge else 74), (gc, gc), int(r * (1.92 if dark_surge else 1.56) * gp))
            pygame.draw.circle(glow, (112, 28, 206, 98 if dark_surge else 54), (gc, gc), int(r * (1.54 if dark_surge else 1.28) * gp))
            pygame.draw.circle(glow, (196, 86, 255, 86 if dark_surge else 42), (gc, gc), int(r * 1.16 * gp))
            for fi in range(8):
                fa = anim_t * (2.6 if dark_surge else 1.5) + fi * (math.tau / 8.0)
                fr = r * (1.26 + 0.18 * math.sin(anim_t * 5.0 + fi * 1.3))
                fx_w = gc + math.cos(fa) * fr
                fy_w = gc + math.sin(fa) * (fr * 0.88) - (5.0 * sc if dark_surge else 2.0 * sc)
                fw_r = max(3, int((6.8 if dark_surge else 4.6) * sc))
                pygame.draw.circle(glow, (16, 6, 30, 192 if dark_surge else 132), (int(fx_w), int(fy_w)), fw_r + 2)
                pygame.draw.circle(glow, (176, 64, 255, 168 if dark_surge else 104), (int(fx_w), int(fy_w)), fw_r, 1)
            rr_m = int(r * (1.68 if dark_surge else 1.44))
            for ri in range(6):
                ra = anim_t * (2.8 if dark_surge else 1.6) + ri * (math.tau / 6.0)
                pygame.draw.arc(glow, (196, 92, 255, 214 if dark_surge else 132), (gc - rr_m, gc - rr_m, rr_m * 2, rr_m * 2), ra, ra + 0.42, 2)
            if dark_surge:
                pygame.draw.circle(glow, (232, 166, 255, 168), (gc, gc), int(r * 1.82), 1)
        img.blit(glow, (mid - gc, mid - gc))

        # 1b. AUTHENTIC BLACK CLOVER DEVIL UNION WINGS & CURLED DEVIL TAIL (Sleek Curved Bat-Dark Left + Radiant Angelic-Light Right!)
        if d_union:
            wflap = math.sin(anim_t * 9.8) * 4.8 * sc
            # Left Wing: Curved Obsidian-Black Adramelech Supreme Devil Bat-Wing with sleek violet rib veins!
            l_root = (mid - int(r * 0.56), mid - int(2 * sc))
            l_elb = (mid - int(r * 1.38), mid - int(24 * sc) + wflap * 0.7)
            l_t1 = (mid - int(r * 2.58), mid - int(26 * sc) + wflap * 1.2)
            l_b1 = (mid - int(r * 2.08), mid - int(8 * sc) + wflap * 0.6)
            l_t2 = (mid - int(r * 2.46), mid + int(2 * sc) + wflap * 0.4)
            l_b2 = (mid - int(r * 1.82), mid + int(6 * sc))
            l_t3 = (mid - int(r * 1.98), mid + int(17 * sc) - wflap * 0.4)
            l_b3 = (mid - int(r * 1.22), mid + int(14 * sc))
            l_bot = (mid - int(r * 0.60), mid + int(11 * sc))
            lw_pts = [l_root, l_elb, l_t1, l_b1, l_t2, l_b2, l_t3, l_b3, l_bot]
            pygame.draw.polygon(img, (12, 8, 22), lw_pts)
            pygame.draw.lines(img, (176, 86, 255), False, [l_root, l_elb, l_t1], max(2, int(2.2 * sc)))
            for ltip in (l_t2, l_t3):
                pygame.draw.line(img, (118, 56, 188), l_elb, ltip, max(1, int(1.3 * sc)))
            pygame.draw.polygon(img, (186, 98, 255), lw_pts, max(1, int(1.6 * sc)))

            # Right Wing: Blazing Pure-White & Pale-Gold Adramelech Light-Magic Wing (Sweeping Tapered Plumes!)
            r_root = (mid + int(r * 0.56), mid - int(2 * sc))
            r_elb = (mid + int(r * 1.38), mid - int(24 * sc) + wflap * 0.7)
            r_t1 = (mid + int(r * 2.58), mid - int(26 * sc) + wflap * 1.2)
            r_b1 = (mid + int(r * 2.08), mid - int(8 * sc) + wflap * 0.6)
            r_t2 = (mid + int(r * 2.46), mid + int(2 * sc) + wflap * 0.4)
            r_b2 = (mid + int(r * 1.82), mid + int(6 * sc))
            r_t3 = (mid + int(r * 1.98), mid + int(17 * sc) - wflap * 0.4)
            r_b3 = (mid + int(r * 1.22), mid + int(14 * sc))
            r_bot = (mid + int(r * 0.60), mid + int(11 * sc))
            rw_pts = [r_root, r_elb, r_t1, r_b1, r_t2, r_b2, r_t3, r_b3, r_bot]
            # Soft warm gold outer glow + pure incandescent pearl-white inner blade wing!
            pygame.draw.polygon(img, (255, 228, 132), rw_pts)
            rw_in = [r_root, (mid + int(r * 1.36), mid - int(19 * sc) + wflap * 0.6), (mid + int(r * 2.26), mid - int(20 * sc) + wflap), (mid + int(r * 2.06), mid + int(1 * sc)), (mid + int(r * 1.66), mid + int(11 * sc)), r_bot]
            pygame.draw.polygon(img, (255, 253, 244), rw_in)
            pygame.draw.lines(img, (255, 214, 92), False, [r_root, r_elb, r_t1], max(2, int(2.2 * sc)))
            for rtip in (r_t2, r_t3):
                pygame.draw.line(img, (248, 212, 108), r_elb, rtip, max(1, int(1.3 * sc)))
            pygame.draw.polygon(img, (246, 202, 86), rw_pts, max(1, int(1.6 * sc)))

            # Sleek Curled Adramelech Devil Tail curving cleanly beneath Yami!
            tsw = math.sin(anim_t * 7.6) * 3.6 * sc
            dt_pts = [
                (mid - int(r * 0.24), mid + int(r * 0.90)),
                (mid - int(r * 0.94), mid + int(r * 1.44) + tsw * 0.4),
                (mid - int(r * 1.72), mid + int(r * 1.32) + tsw),
                (mid - int(r * 1.94), mid + int(r * 0.96) + tsw),
                (mid - int(r * 1.64), mid + int(0.84 * r) + tsw),
            ]
            pygame.draw.lines(img, (12, 8, 20), False, dt_pts, max(3, int(3.4 * sc)))
            pygame.draw.lines(img, (244, 228, 168), False, dt_pts[2:], max(1, int(1.3 * sc)))

        # 2. FLOATING OPEN GRIMOIRE (Normal Dark surge only — keep Devil Union silhouette ultra-clean & anime-focused!)
        if (not d_union) and (dark_surge or war_cry):
            gbob = math.sin(anim_t * 5.8) * 3.0 * sc
            gx = mid + int(r * 1.42)
            gy = mid - int(r * 0.34) + int(gbob)
            g_cov = [(gx - 11 * sc, gy - 6 * sc), (gx, gy - 2 * sc), (gx + 11 * sc, gy - 6 * sc), (gx + 10 * sc, gy + 8 * sc), (gx, gy + 11 * sc), (gx - 10 * sc, gy + 8 * sc)]
            g_pg = [(gx - 9 * sc, gy - 5 * sc), (gx, gy - 1 * sc), (gx + 9 * sc, gy - 5 * sc), (gx + 8 * sc, gy + 6 * sc), (gx, gy + 9 * sc), (gx - 8 * sc, gy + 6 * sc)]
            pygame.draw.polygon(img, (18, 12, 28, 245), g_cov)
            pygame.draw.polygon(img, (238, 192, 68, 240), g_cov, 1)
            pygame.draw.polygon(img, (226, 206, 250, 240), g_pg)
            pygame.draw.line(img, (152, 54, 242, 240), (gx, gy - 1 * sc), (gx, gy + 9 * sc), max(1, int(1.6 * sc)))
            for lk in range(3):
                la = -math.pi * 0.5 + (lk - 1) * 1.15 + math.sin(anim_t * 4.0) * 0.15
                pygame.draw.circle(img, (186, 76, 255, 240), (int(gx + math.cos(la) * 4.2 * sc), int(gy - 11.5 * sc + math.sin(la) * 3.6 * sc)), max(2, int(2.4 * sc)))

        # 3. AUTHENTIC CURVED HINO-COUNTRY KATANA (Dark-Light Twin-Imbued Samurai Blade in Devil Union!)
        kb = math.sin(anim_t * 4.8) * 1.5 * sc
        saya_pts = [
            (mid - int(r * 0.18), mid + int(r * 0.34)),
            (mid + int(r * 0.62), mid + int(r * 0.72)),
            (mid + int(r * 1.38), mid + int(r * 1.02 + kb * 0.5)),
        ]
        pygame.draw.lines(img, (12, 10, 20), False, saya_pts, max(4, int(6.0 * sc)))
        pygame.draw.lines(img, (255, 238, 168) if d_union else ((162, 66, 242) if dark_surge else (92, 52, 138)), False, saya_pts, max(1, int(1.8 * sc)))
        pygame.draw.circle(img, (255, 232, 148) if d_union else (238, 192, 68), (int(saya_pts[-1][0]), int(saya_pts[-1][1])), max(2, int(2.6 * sc)))

        hx0, hy0 = mid - int(r * 0.52), mid - int(r * 0.42)
        hx1, hy1 = mid - int(r * 1.46), mid - int(r * 1.44 + kb)
        if d_union:
            pygame.draw.line(img, (158, 56, 248, 182), (hx0, hy0), (hx1, hy1), max(8, int(11 * sc)))
            pygame.draw.line(img, (255, 244, 188, 210), (hx0 + int(1.5 * sc), hy0 - int(1.5 * sc)), (hx1 + int(1.5 * sc), hy1 - int(1.5 * sc)), max(3, int(4.4 * sc)))
        elif dark_surge:
            pygame.draw.line(img, (168, 52, 255, 190), (hx0, hy0), (hx1, hy1), max(8, int(12 * sc)))
        pygame.draw.line(img, (12, 10, 20), (hx0, hy0), (hx1, hy1), max(5, int(7.2 * sc)))
        for dk in range(1, 5):
            fu = dk / 5.0
            dx_h = int(hx0 + (hx1 - hx0) * fu)
            dy_h = int(hy0 + (hy1 - hy0) * fu)
            w_col = ((255, 240, 178) if dk % 2 == 0 else (186, 86, 255)) if d_union else ((142, 62, 214) if dark_surge else (106, 52, 154))
            pygame.draw.circle(img, w_col, (dx_h, dy_h), max(1, int(2.0 * sc)))
        pygame.draw.circle(img, (255, 234, 142) if d_union else (242, 198, 72), (hx1, hy1), max(2, int(3.2 * sc)))
        pygame.draw.line(img, (38, 26, 12), (hx0 - int(6.5 * sc), hy0 + int(6.5 * sc)), (hx0 + int(6.5 * sc), hy0 - int(6.5 * sc)), max(5, int(6.4 * sc)))
        pygame.draw.line(img, (252, 224, 118) if d_union else (244, 202, 78), (hx0 - int(5.5 * sc), hy0 + int(5.5 * sc)), (hx0 + int(5.5 * sc), hy0 - int(5.5 * sc)), max(3, int(3.8 * sc)))

        # 4. FLOWING BLACK BULLS HALF-CAPE (Normal Yami) — in Devil Union, the curved Dark-Light wings replace the blocky cape for a sleek Tabata silhouette!
        if not d_union:
            sw = math.sin(anim_t * 8.4) * 4.5 * sc
            cloak_tail = [
                (mid - r + int(4 * sc), mid - int(2 * sc)),
                (mid - r - int(24 * sc), mid - int(11 * sc) + sw),
                (mid - r - int(17 * sc), mid + int(3 * sc) + sw * 0.4),
                (mid - r - int(26 * sc), mid + int(16 * sc) - sw * 0.6),
                (mid - int(r * 0.35), mid + int(r * 0.88)),
            ]
            pygame.draw.polygon(img, (18, 16, 26), cloak_tail)
            pygame.draw.polygon(img, (242, 196, 68), cloak_tail, max(2, int(2.2 * sc)))

        # 5. CIRCULAR-CLIPPED ANIME YAMI FACE, TORSO & ATTIRE (Normal White Tank Top OR Sleek Black Clover Devil Union Samurai-Coat Armor!)
        b_sz = r * 2 + 6
        bm = b_sz // 2
        body_s = pygame.Surface((b_sz, b_sz), pygame.SRCALPHA)
        pygame.draw.circle(body_s, (192, 146, 114, 255), (bm, bm), r)
        pygame.draw.circle(body_s, (228, 184, 152, 255), (bm - int(1 * sc), bm - int(2 * sc)), int(r * 0.96))

        if d_union:
            # REAL BLACK CLOVER YAMI x ADRAMELECH DEVIL UNION ARMOR:
            # Sleek jet-black demonic samurai-coat cladding with crisp pearl-white/pale-gold Light-Magic lapels & radiant 4-point cross sternum crest!
            armor_pts = [
                (bm - r - 2, bm + int(r * 0.14)),
                (bm - int(r * 0.42), bm + int(r * 0.30)),
                (bm, bm + int(r * 0.50)),
                (bm + int(r * 0.42), bm + int(r * 0.30)),
                (bm + r + 2, bm + int(r * 0.14)),
                (bm + r + 2, bm + r + 2),
                (bm - r - 2, bm + r + 2),
            ]
            pygame.draw.polygon(body_s, (14, 13, 22, 255), armor_pts)
            # Crisp high-contrast pearl-white & pale-gold V-collar armor piping (Tabata manga ink look!)
            pygame.draw.lines(body_s, (252, 244, 212, 255), False, armor_pts[:5], max(2, int(2.4 * sc)))
            # Subtle charcoal armor plate seam & sleek silver-gold Adramelech clasp accents
            pygame.draw.line(body_s, (46, 42, 64, 255), (bm - int(r * 0.84), bm + int(r * 0.56)), (bm - int(r * 0.32), bm + int(r * 0.62)), max(1, int(1.6 * sc)))
            pygame.draw.line(body_s, (46, 42, 64, 255), (bm + int(r * 0.84), bm + int(r * 0.56)), (bm + int(r * 0.32), bm + int(r * 0.62)), max(1, int(1.6 * sc)))
            # Glowing Celestial Light-Magic 4-Point Star Crest centered cleanly on the pitch-black chestplate!
            cx_st, cy_st = bm, bm + int(r * 0.72)
            sp_r = max(4, int(6.2 * sc))
            sp_w = max(2, int(2.2 * sc))
            pygame.draw.polygon(body_s, (255, 226, 118, 255), [(cx_st, cy_st - sp_r), (cx_st + sp_w, cy_st), (cx_st, cy_st + sp_r), (cx_st - sp_w, cy_st)])
            pygame.draw.polygon(body_s, (255, 226, 118, 255), [(cx_st - sp_r, cy_st), (cx_st, cy_st - sp_w), (cx_st + sp_r, cy_st), (cx_st, cy_st + sp_w)])
            pygame.draw.circle(body_s, WHITE, (cx_st, cy_st), max(1, int(2.0 * sc)))
            # Tabata's Iconic Jagged Black Devil-Host Cheek Markings rising cleanly below both eyes!
            pygame.draw.polygon(body_s, (16, 12, 26, 240), [(bm - int(r * 0.58), bm + int(r * 0.24)), (bm - int(r * 0.36), bm + int(r * 0.04)), (bm - int(r * 0.24), bm + int(r * 0.24))])
            pygame.draw.polygon(body_s, (16, 12, 26, 240), [(bm + int(r * 0.62), bm + int(r * 0.24)), (bm + int(r * 0.42), bm + int(r * 0.04)), (bm + int(r * 0.30), bm + int(r * 0.24))])
        else:
            pygame.draw.arc(body_s, (176, 130, 98, 195), (bm - int(r * 0.48), bm + int(r * 0.24), int(r * 0.96), int(r * 0.28)), math.pi * 1.05, math.pi * 1.95, max(1, int(1.6 * sc)))
            tank_pts = [
                (bm - int(r * 0.54), bm + int(r * 0.34)),
                (bm - int(r * 0.26), bm + int(r * 0.46)),
                (bm + int(r * 0.26), bm + int(r * 0.46)),
                (bm + int(r * 0.54), bm + int(r * 0.34)),
                (bm + int(r * 0.52), bm + r + 2),
                (bm - int(r * 0.52), bm + r + 2),
            ]
            pygame.draw.polygon(body_s, (244, 244, 248, 255), tank_pts)
            pygame.draw.lines(body_s, (172, 168, 184, 255), False, tank_pts[:4], max(1, int(1.6 * sc)))
            pygame.draw.arc(body_s, (214, 214, 224, 195), (bm - int(r * 0.36), bm + int(r * 0.56), int(r * 0.72), int(r * 0.28)), math.pi * 1.12, math.pi * 1.88, max(1, int(1.4 * sc)))
            robe_l = [(bm - r - 2, bm + int(r * 0.16)), (bm - int(r * 0.28), bm + int(r * 0.26)), (bm - int(r * 0.20), bm + r + 2), (bm - r - 2, bm + r + 2)]
            robe_r = [(bm + r + 2, bm + int(r * 0.16)), (bm + int(r * 0.32), bm + int(r * 0.26)), (bm + int(r * 0.24), bm + r + 2), (bm + r + 2, bm + r + 2)]
            pygame.draw.polygon(body_s, (20, 18, 28, 255), robe_l)
            pygame.draw.polygon(body_s, (20, 18, 28, 255), robe_r)
            pygame.draw.line(body_s, (244, 198, 68, 255), (bm - int(r * 0.28), bm + int(r * 0.26)), (bm - int(r * 0.20), bm + r + 2), max(2, int(2.6 * sc)))
            pygame.draw.line(body_s, (244, 198, 68, 255), (bm + int(r * 0.32), bm + int(r * 0.26)), (bm + int(r * 0.24), bm + r + 2), max(2, int(2.6 * sc)))
            pygame.draw.arc(body_s, (244, 198, 68, 255), (bm - int(r * 0.56), bm + int(r * 0.28), int(r * 1.14), int(r * 0.24)), math.pi * 1.05, math.pi * 1.95, max(2, int(2.0 * sc)))
            bull_x, bull_y = bm - int(r * 0.58), bm + int(r * 0.58)
            pygame.draw.circle(body_s, (244, 198, 68, 255), (bull_x, bull_y), max(3, int(4.4 * sc)))
            pygame.draw.circle(body_s, (20, 18, 28, 255), (bull_x, bull_y), max(2, int(2.4 * sc)))
            pygame.draw.lines(body_s, (244, 198, 68, 255), False, [(bull_x - int(5 * sc), bull_y - int(4 * sc)), (bull_x - int(3 * sc), bull_y - int(1 * sc)), (bull_x + int(3 * sc), bull_y - int(1 * sc)), (bull_x + int(5 * sc), bull_y - int(4 * sc))], max(1, int(1.6 * sc)))

        # Rugged Captain Yami Chin/Jawline Stubble & Sideburns!
        for sd_x in (-11, -8, -5, -2, 1, 4, 7, 10, 12):
            sx_st = bm + int(sd_x * sc)
            sy_st = bm + int((5.8 + (abs(sd_x) * 0.14) + ((sd_x % 2) * 0.8)) * sc)
            pygame.draw.circle(body_s, (68, 56, 54, 210), (sx_st, sy_st), max(1, int(1.1 * sc)))
        pygame.draw.polygon(body_s, (20, 18, 28, 255), [(bm - r, bm - int(4 * sc)), (bm - int(r * 0.72), bm - int(3 * sc)), (bm - int(r * 0.78), bm + int(5 * sc)), (bm - r, bm + int(6 * sc))])
        pygame.draw.polygon(body_s, (20, 18, 28, 255), [(bm + r, bm - int(4 * sc)), (bm + int(r * 0.78), bm - int(3 * sc)), (bm + int(r * 0.82), bm + int(4 * sc)), (bm + r, bm + int(5 * sc))])

        # Clip cleanly to crisp circular bird silhouette + bold outline!
        b_mask = pygame.Surface((b_sz, b_sz), pygame.SRCALPHA)
        pygame.draw.circle(b_mask, (255, 255, 255, 255), (bm, bm), r)
        body_s.blit(b_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        img.blit(body_s, (mid - bm, mid - bm))
        pygame.draw.circle(img, (242, 234, 206) if d_union else (18, 16, 26), (mid, mid), r, max(2, int(2.2 * sc)))

        # 6. AUTHENTIC ANIME YAMI WILD SWEPT-BACK LAYERED JET-BLACK HAIR + MESSY FOREHEAD BANGS!
        hb = math.sin(anim_t * (7.0 if d_union else 5.8)) * 1.8 * sc
        hair_back = [
            (mid - int(r * 1.04), mid - int(2 * sc)),
            (mid - int(r * 1.38), mid - int(11 * sc) + hb),
            (mid - int(r * 1.02), mid - int(17 * sc)),
            (mid - int(r * 1.18), mid - int(25 * sc) - hb * 0.6),
            (mid - int(r * 0.64), mid - int(24 * sc)),
            (mid - int(r * 0.44), mid - int(34 * sc) + hb),
            (mid - int(r * 0.04), mid - int(26 * sc)),
            (mid + int(r * 0.24), mid - int(35 * sc) - hb * 0.8),
            (mid + int(r * 0.56), mid - int(25 * sc)),
            (mid + int(r * 0.96), mid - int(29 * sc) + hb * 0.5),
            (mid + int(r * 0.92), mid - int(15 * sc)),
            (mid + int(r * 1.16), mid - int(12 * sc) - hb * 0.4),
            (mid + int(r * 1.00), mid - int(3 * sc)),
            (mid, mid - int(r * 0.42)),
        ]
        pygame.draw.polygon(img, (14, 13, 22), hair_back)
        pygame.draw.polygon(img, (238, 226, 186) if d_union else ((132, 68, 224) if dark_surge else (56, 52, 76)), hair_back, max(1, int(1.5 * sc)))
        hair_front = [
            (mid - int(r * 0.92), mid - int(4 * sc)),
            (mid - int(r * 0.80), mid - int(22 * sc)),
            (mid - int(r * 0.36), mid - int(16 * sc)),
            (mid - int(r * 0.14), mid - int(28 * sc)),
            (mid + int(r * 0.18), mid - int(17 * sc)),
            (mid + int(r * 0.52), mid - int(24 * sc)),
            (mid + int(r * 0.88), mid - int(6 * sc)),
            (mid + int(r * 0.52), mid - int(11 * sc)),
            (mid + int(r * 0.24), mid - int(4 * sc)),
            (mid + int(r * 0.06), mid - int(12 * sc)),
            (mid - int(r * 0.14), mid - int(3 * sc)),
            (mid - int(r * 0.46), mid - int(11 * sc)),
        ]
        pygame.draw.polygon(img, (24, 22, 36), hair_front)
        pygame.draw.line(img, (186, 108, 255) if d_union else ((92, 68, 138) if dark_surge else (64, 62, 88)), (mid - int(r * 0.58), mid - int(18 * sc)), (mid - int(r * 0.24), mid - int(24 * sc)), max(1, int(1.5 * sc)))
        pygame.draw.line(img, (255, 242, 178) if d_union else ((92, 68, 138) if dark_surge else (64, 62, 88)), (mid + int(r * 0.16), mid - int(20 * sc)), (mid + int(r * 0.46), mid - int(22 * sc)), max(1, int(1.5 * sc)))

        # 6b. REAL BLACK CLOVER 4 SMOOTH CURVED OBSIDIAN DEVIL UNION HORNS (Adramelech Crown — Crisp, Uncluttered, Badass!)
        if d_union:
            for side in (-1.0, 1.0):
                rim_h = (206, 128, 255) if side < 0 else (255, 240, 168)
                # Upper Tall Pair (#1 & #2) — smoothly arched upward & slightly inward like Tabata's Supreme Devil crown!
                h_upper = _curved_horn_poly(
                    mid + side * (r * 0.34), mid - (r * 0.86),
                    mid + side * (r * 0.82), mid - (r * 1.56),
                    mid + side * (r * 0.58), mid - (r * 2.34),
                    base_half_w=4.4 * sc,
                    segs=10,
                )
                # Lower Outer Pair (#3 & #4) — sweeping cleanly outward & hooking sharply upward at the temples!
                h_lower = _curved_horn_poly(
                    mid + side * (r * 0.78), mid - (r * 0.56),
                    mid + side * (r * 1.44), mid - (r * 0.88),
                    mid + side * (r * 1.68), mid - (r * 1.62),
                    base_half_w=3.5 * sc,
                    segs=9,
                )
                for h_poly in (h_upper, h_lower):
                    pygame.draw.polygon(img, (12, 10, 18), h_poly)
                    pygame.draw.polygon(img, rim_h, h_poly, max(1, int(1.5 * sc)))
                # Subtle organic demonic horn sheen ridge along inner curve
                pygame.draw.line(img, (250, 244, 224), (mid + side * int(r * 0.50), mid - int(r * 1.24)), (mid + side * int(r * 0.64), mid - int(r * 1.68)), max(1, int(1.2 * sc)))

        # 7. STERN HALF-LIDDED ANIME CAPTAIN EYES (Black Clover Devil-Host Dark Sclera + Glowing Slit Heterochromia Eyes!)
        ey_m = mid - int(3.5 * sc)
        for is_right, side_x in ((False, mid - int(r * 0.30)), (True, mid + int(r * 0.38))):
            ew = max(4, int(5.4 * sc))
            eh = max(3, int(3.4 * sc))
            if dizzy:
                pygame.draw.circle(img, (242, 240, 248), (side_x, ey_m), ew)
                pygame.draw.circle(img, (22, 18, 30), (side_x, ey_m), max(2, ew // 2), 1)
            elif blink:
                pygame.draw.line(img, (18, 16, 26), (side_x - ew, ey_m), (side_x + ew, ey_m), max(2, int(2.2 * sc)))
            else:
                eye_poly = [
                    (side_x - ew, ey_m - (int(1.2 * sc) if not is_right else int(0.4 * sc))),
                    (side_x + ew, ey_m - (int(0.4 * sc) if not is_right else int(1.2 * sc))),
                    (side_x + int(ew * 0.78), ey_m + eh),
                    (side_x - int(ew * 0.78), ey_m + eh),
                ]
                sclera_c = (12, 10, 20) if d_union else (248, 246, 255)
                pygame.draw.polygon(img, sclera_c, eye_poly)
                if d_union:
                    iris_c = (255, 236, 134) if is_right else (204, 88, 255)
                    pygame.draw.circle(img, iris_c, (side_x + int(0.6 * sc), ey_m + int(0.8 * sc)), max(2, int(2.7 * sc)))
                    pygame.draw.line(img, (10, 6, 16), (side_x + int(0.6 * sc), ey_m - int(1.1 * sc)), (side_x + int(0.6 * sc), ey_m + int(2.7 * sc)), max(1, int(1.3 * sc)))
                else:
                    iris_c = (188, 64, 255) if dark_surge else (42, 44, 58)
                    pygame.draw.circle(img, iris_c, (side_x + int(0.6 * sc), ey_m + int(0.8 * sc)), max(2, int(2.7 * sc)))
                    pygame.draw.circle(img, WHITE if dark_surge else (14, 12, 20), (side_x + int(0.6 * sc), ey_m + int(0.8 * sc)), max(1, int(1.2 * sc)))
                pygame.draw.line(img, (14, 12, 20), eye_poly[0], eye_poly[1], max(2, int(2.6 * sc)))
                pygame.draw.polygon(img, (255, 240, 178) if (d_union and is_right) else ((196, 102, 255) if d_union else (18, 16, 26)), eye_poly, 1)
        pygame.draw.line(img, (14, 12, 20), (mid - int(r * 0.62), ey_m - int(6.5 * sc)), (mid - int(r * 0.04), ey_m - int(3.8 * sc)), max(2, int(3.0 * sc)))
        pygame.draw.line(img, (14, 12, 20), (mid + int(r * 0.68), ey_m - int(6.5 * sc)), (mid + int(r * 0.12), ey_m - int(3.8 * sc)), max(2, int(3.0 * sc)))

        # 8. SLEEK CAPTAIN BEAK + ICONIC LIT CIGARETTE WITH PULSING EMBER & CURLING ANIME SMOKE!
        _draw_two_part_beak(img, mid + int(2.5 * sc), mid + int(4.5 * sc), int(r * 0.88), int(7.5 * sc), top_col=(236, 178, 76), bot_col=(184, 124, 42), open_mouth=war_cry)
        cig_x0, cig_y0 = mid + int(r * 0.34), mid + int(6.2 * sc)
        cig_x1, cig_y1 = mid + int(r * 0.98), mid + int(10.0 * sc)
        pygame.draw.line(img, (32, 28, 34), (cig_x0, cig_y0), (cig_x1, cig_y1), max(4, int(4.6 * sc)))
        pygame.draw.line(img, (246, 244, 240), (cig_x0, cig_y0), (cig_x1, cig_y1), max(2, int(2.8 * sc)))
        pygame.draw.line(img, (214, 148, 62), (cig_x0, cig_y0), (cig_x0 + int(4.5 * sc), cig_y0 + int(1.2 * sc)), max(2, int(2.8 * sc)))
        ember_p = 0.72 + 0.28 * math.sin(anim_t * 10.0)
        ember_col = (255, 236, int(124 + 80 * ember_p)) if d_union else (255, int(74 + 54 * ember_p), 22)
        pygame.draw.circle(img, ember_col, (cig_x1, cig_y1), max(2, int(2.4 * sc)))
        for sk in range(3):
            su = ((anim_t * 0.95) + sk * 0.33) % 1.0
            sm_x = cig_x1 + math.sin(anim_t * 5.2 + sk * 2.1 + su * 4.0) * (4.2 * sc) + su * 3.0 * sc
            sm_y = cig_y1 - (3.0 + su * 19.0) * sc
            sm_r = max(1, int((2.0 + su * 3.0) * sc))
            sm_a = max(0, min(255, int(162 * math.sin(su * math.pi))))
            sm_c = ((255, 246, 212, sm_a) if sk % 2 == 0 else (206, 152, 255, sm_a)) if d_union else (218, 210, 232, sm_a)
            pygame.draw.circle(img, sm_c, (int(sm_x), int(sm_y)), sm_r)

        # 9. ORBITING MANA ORBS (Sleek Refined Yin-Yang Dark Singularity & Pure Celestial Light Star!)
        for oi in range(2):
            oa = anim_t * (4.0 if d_union else (4.0 if dark_surge else 2.8)) + oi * math.pi
            ox = mid + int(math.cos(oa) * (r + int((18 if d_union else 17) * sc)))
            oy = mid + int(math.sin(oa) * (r + int((12 if d_union else 11) * sc)))
            if oi == 0:
                if d_union:
                    pygame.draw.circle(img, (255, 236, 148, 230), (ox, oy), max(3, int(4.8 * sc)))
                    pygame.draw.circle(img, WHITE, (ox, oy), max(2, int(2.4 * sc)))
                else:
                    pygame.draw.circle(img, (176, 56, 255, 225), (ox, oy), max(3, int(5.0 * sc)))
                    pygame.draw.circle(img, WHITE, (ox, oy), max(1, int(2.0 * sc)))
            else:
                pygame.draw.circle(img, (204, 108, 255, 230), (ox, oy), max(3, int(5.0 * sc)))
                pygame.draw.circle(img, (10, 4, 20), (ox, oy), max(2, int(3.2 * sc)))

    elif bird_key == "yuno":
        # LIMITED COLLAB #4: YUNO GRINBERRYALL (Cosmic Bird X Black Clover) — Authentic Normal Golden Dawn & Asymmetric Spirit Dive!
        s_dive = bool(st.get("spirit_dive", False))
        t_trans = float(st.get("spirit_transform", 0.0))
        in_magic = bool(st.get("in_magic", False))
        gp = 1.0 + math.sin(anim_t * (7.4 if s_dive else 5.0)) * (0.09 if s_dive else 0.05)

        # 1. BACKDROP WIND SPIRIT AURA + ROTATING FOUR-LEAF MAGIC CIRCLE!
        aura_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
        if s_dive:
            # Blazing layered emerald-mint Spirit Dive radiance
            pygame.draw.circle(aura_s, (22, 198, 112, 54), (mid, mid), int(r * 2.08 * gp))
            pygame.draw.circle(aura_s, (78, 252, 166, 82), (mid, mid), int(r * 1.62 * gp))
            pygame.draw.circle(aura_s, (220, 255, 236, 74), (mid, mid), int(r * 1.24 * gp))
            # Delicate rotating 4-Leaf Wind Magic Circle behind Spirit Dive Yuno!
            mc_r = int(r * 1.72 * gp)
            pygame.draw.circle(aura_s, (96, 255, 178, 138), (mid, mid), mc_r, 2)
            pygame.draw.circle(aura_s, (244, 218, 92, 118), (mid, mid), int(mc_r * 0.84), 1)
            for ri in range(8):
                ra = anim_t * 1.9 + ri * (math.tau / 8.0)
                p1 = (mid + math.cos(ra) * (mc_r * 0.84), mid + math.sin(ra) * (mc_r * 0.84))
                p2 = (mid + math.cos(ra) * mc_r, mid + math.sin(ra) * mc_r)
                pygame.draw.line(aura_s, (186, 255, 222, 175), p1, p2, 2)
            # Sweeping translucent emerald wind-cushion updraft ribbons curling beneath Yuno!
            for rib in range(2):
                r_pts = []
                ph = anim_t * 6.4 + rib * math.pi
                for k in range(13):
                    u = k / 12.0
                    ang_w = ph + u * 2.55
                    rx = mid + math.cos(ang_w) * (r * (1.28 + u * 0.45))
                    ry = mid + int(r * (0.86 - u * 1.55)) + math.sin(ang_w * 2.0) * 4.0
                    r_pts.append((rx, ry))
                col_w = (128, 255, 194, 165) if rib == 0 else (246, 232, 136, 135)
                pygame.draw.lines(aura_s, col_w, False, r_pts, 3 if rib == 0 else 2)
        else:
            # Serene light emerald-white Wind Magic breeze halo + gentle curled zephyr ribbons!
            pygame.draw.circle(aura_s, (78, 232, 154, 42), (mid, mid), int(r * 1.62 * gp))
            pygame.draw.circle(aura_s, (216, 255, 238, 48), (mid, mid), int(r * 1.24 * gp))
            for rib in range(2):
                r_pts = []
                ph = anim_t * 4.2 + rib * math.pi
                for k in range(11):
                    u = k / 10.0
                    ang_w = ph + u * 2.1
                    rx = mid + math.cos(ang_w) * (r * (1.16 + u * 0.28))
                    ry = mid + int(r * (0.68 - u * 1.15)) + math.sin(ang_w) * 3.0
                    r_pts.append((rx, ry))
                pygame.draw.lines(aura_s, (186, 255, 224, 128), False, r_pts, 2)
        img.blit(aura_s, (0, 0))

        # 2. HOVERING OPEN FOUR-LEAF CLOVER GRIMOIRE (Behind/beside Yuno's right flank in Spirit Dive or casting!)
        sc = r / 22.0
        if s_dive or in_magic:
            gbob = math.sin(anim_t * 5.6 + 0.8) * (3.2 * sc)
            gx = mid + int(r * 1.42)
            gy = mid - int(r * 0.34) + gbob
            grim_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
            # Soft emerald grimoire backlight
            pygame.draw.circle(grim_s, (82, 252, 168, 108), (int(gx), int(gy)), int(r * 0.72))
            # Golden-trimmed emerald leather open covers (left & right wings)
            cov_l = [(gx - 1 * sc, gy + 7 * sc), (gx - 14 * sc, gy + 4 * sc), (gx - 12 * sc, gy - 11 * sc), (gx - 1 * sc, gy - 7 * sc)]
            cov_r = [(gx + 1 * sc, gy + 7 * sc), (gx + 14 * sc, gy + 4 * sc), (gx + 12 * sc, gy - 11 * sc), (gx + 1 * sc, gy - 7 * sc)]
            pygame.draw.polygon(grim_s, (18, 96, 56, 240), cov_l)
            pygame.draw.polygon(grim_s, (18, 96, 56, 240), cov_r)
            pygame.draw.polygon(grim_s, (242, 206, 78, 250), cov_l, max(1, int(round(1.8 * sc))))
            pygame.draw.polygon(grim_s, (242, 206, 78, 250), cov_r, max(1, int(round(1.8 * sc))))
            # Fluttering luminous white-mint grimoire pages!
            pf = math.sin(anim_t * 14.0) * (2.2 * sc)
            pg_l = [(gx - 1 * sc, gy + 5 * sc), (gx - 11 * sc, gy + 1 * sc), (gx - 10 * sc, gy - 9 * sc + pf * 0.5), (gx - 1 * sc, gy - 6 * sc)]
            pg_r = [(gx + 1 * sc, gy + 5 * sc), (gx + 11 * sc, gy + 1 * sc), (gx + 10 * sc, gy - 9 * sc - pf * 0.5), (gx + 1 * sc, gy - 6 * sc)]
            pygame.draw.polygon(grim_s, (236, 255, 244, 245), pg_l)
            pygame.draw.polygon(grim_s, (236, 255, 244, 245), pg_r)
            # Animated turning page fluttering between left & right!
            turn_x = gx + math.cos(anim_t * 9.0) * (7.5 * sc)
            pygame.draw.polygon(
                grim_s,
                (198, 255, 228, 225),
                [(gx, gy + 4 * sc), (turn_x, gy - 11 * sc), (gx, gy - 6 * sc)],
            )
            # Tiny gleaming 4-leaf clover spirit sigil hovering just above the open Grimoire!
            _draw_four_leaf_clover(grim_s, gx, gy - 14 * sc + pf * 0.4, 4.8 * sc, (112, 255, 182, 235), (255, 255, 255, 220), rot=anim_t * 1.4)
            img.blit(grim_s, (0, 0))

        # 3. ASYMMETRIC SPIRIT DIVE SWALLOWTAIL FAIRY WING (Left side!) OR BILLOWING GOLDEN DAWN CAPE TAIL!
        if s_dive:
            # True Black Clover translucent emerald swallowtail fairy wing unfurling gracefully from Yuno's left back!
            wf = math.sin(anim_t * 10.5) * 6.5
            wf2 = math.cos(anim_t * 10.5) * 3.5
            wing_surf = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
            root = (mid - int(r * 0.36), mid + 1)
            # Upper arched swallowtail wing lobe (graceful multi-point silhouette!)
            upper_w = [
                root,
                (mid - int(r * 1.02), mid - int(r * 1.18) + wf * 0.55),
                (mid - int(r * 1.76), mid - int(r * 1.66) + wf),
                (mid - int(r * 2.34), mid - int(r * 1.42) + wf * 1.15),
                (mid - int(r * 2.08), mid - int(r * 0.72) + wf * 0.8),
                (mid - int(r * 2.22), mid - int(r * 0.36) + wf * 0.6),
                (mid - int(r * 1.56), mid - int(r * 0.04) + wf * 0.35),
                (mid - int(r * 0.56), mid + int(r * 0.24)),
            ]
            # Lower curved swallowtail fairy streamer lobe
            lower_w = [
                (mid - int(r * 0.46), mid + int(r * 0.14)),
                (mid - int(r * 1.52), mid + int(r * 0.12) - wf2 * 0.5),
                (mid - int(r * 1.98), mid + int(r * 0.62) - wf * 0.65),
                (mid - int(r * 1.64), mid + int(r * 1.18) - wf * 0.55),
                (mid - int(r * 1.12), mid + int(r * 0.86) - wf2 * 0.4),
                (mid - int(r * 0.42), mid + int(r * 0.54)),
            ]
            # Soft outer emerald spirit-mana bloom behind the wing
            pygame.draw.polygon(wing_surf, (42, 236, 146, 92), [(px - 3, py - 2) for px, py in upper_w])
            pygame.draw.polygon(wing_surf, (42, 236, 146, 78), [(px - 2, py + 2) for px, py in lower_w])
            # Translucent luminous emerald wing membranes
            pygame.draw.polygon(wing_surf, (56, 244, 152, 188), upper_w)
            pygame.draw.polygon(wing_surf, (38, 224, 134, 168), lower_w)
            # Inner lighter luminous mint core pane
            inner_u = [
                root,
                (mid - int(r * 1.12), mid - int(r * 0.92) + wf * 0.55),
                (mid - int(r * 1.88), mid - int(r * 1.24) + wf * 0.95),
                (mid - int(r * 1.66), mid - int(r * 0.44) + wf * 0.55),
                (mid - int(r * 0.62), mid + int(r * 0.10)),
            ]
            pygame.draw.polygon(wing_surf, (158, 255, 208, 145), inner_u)
            # Glowing white-gold filigree veins branching through the wing!
            pygame.draw.lines(
                wing_surf,
                (238, 255, 246, 235),
                False,
                [root, (mid - int(r * 1.22), mid - int(r * 0.94) + wf * 0.6), (mid - int(r * 2.18), mid - int(r * 1.36) + wf * 1.05)],
                2,
            )
            pygame.draw.line(
                wing_surf,
                (244, 226, 118, 215),
                (mid - int(r * 0.96), mid - int(r * 0.62) + wf * 0.45),
                (mid - int(r * 2.02), mid - int(r * 0.42) + wf * 0.65),
                2,
            )
            pygame.draw.line(
                wing_surf,
                (238, 255, 246, 205),
                (mid - int(r * 0.48), mid + int(r * 0.22)),
                (mid - int(r * 1.76), mid + int(r * 0.72) - wf * 0.55),
                2,
            )
            pygame.draw.polygon(wing_surf, (218, 255, 236, 242), upper_w, 2)
            pygame.draw.polygon(wing_surf, (192, 255, 224, 225), lower_w, 2)
            # Trailing glowing emerald fairy motes drifting off wingtips!
            for mi in range(3):
                mp = (anim_t * 2.8 + mi * 0.33) % 1.0
                mx_p = mid - int(r * (2.05 + mp * 0.68))
                my_p = mid - int(r * (1.15 - mi * 0.55)) + wf * (0.7 - mi * 0.3) - mp * 12.0
                ma = max(0, min(255, int(225 * (1.0 - mp))))
                pygame.draw.circle(wing_surf, (148, 255, 202, ma), (int(mx_p), int(my_p)), max(1, int(3.0 * (1.0 - mp * 0.5))))
            img.blit(wing_surf, (0, 0))
        else:
            # Billowing Golden Dawn White-and-Gold Squad Cape fluttering in the breeze!
            sw = math.sin(anim_t * 7.8) * 4.2
            sw2 = math.cos(anim_t * 7.8) * 2.6
            cape_pts = [
                (mid - int(r * 0.78), mid + 1),
                (mid - r - 20, mid - 7 + sw),
                (mid - r - 14, mid + 4 + sw2),
                (mid - r - 22, mid + 14 - sw * 0.5),
                (mid - int(r * 0.62), mid + int(r * 0.76)),
            ]
            pygame.draw.polygon(img, (242, 246, 252), cape_pts)
            pygame.draw.polygon(img, (238, 194, 62), cape_pts, 2)
            # Royal blue inner shadow fold on Golden Dawn mantle
            pygame.draw.line(img, (34, 78, 162), (mid - int(r * 0.85), mid + 3), (mid - r - 15, mid + 4 + sw2), 3)

        # 4. FAIR ANIME FACE + AUTHENTIC GOLDEN DAWN WHITE/BLUE/GOLD ROBE + EMERALD MAGIC STONE NECKLACE!
        # Crisp volumetric round Cosmic Bird silhouette (fair skin face upper + dark Golden Dawn uniform lower)
        face_surf = pygame.Surface((r * 2 + 6, r * 2 + 6), pygame.SRCALPHA)
        fc = r + 3
        pygame.draw.circle(face_surf, (232, 206, 188, 255), (fc, fc), r)
        pygame.draw.circle(face_surf, (248, 232, 218, 255), (fc - 1, fc - 2), int(r * 0.94))
        pygame.draw.circle(face_surf, (254, 242, 232, 255), (fc - int(r * 0.16), fc - int(r * 0.22)), int(r * 0.64))

        # Clip clothing cleanly inside the circular Cosmic Bird body!
        cloth_s = pygame.Surface((r * 2 + 6, r * 2 + 6), pygame.SRCALPHA)
        mask_s = pygame.Surface((r * 2 + 6, r * 2 + 6), pygame.SRCALPHA)
        pygame.draw.circle(mask_s, (255, 255, 255, 255), (fc, fc), r - 1)

        # Black high-collar Golden Dawn inner uniform tunic
        tunic_rect = pygame.Rect(fc - r, fc + int(r * 0.22), r * 2, r)
        pygame.draw.rect(cloth_s, (22, 26, 40, 255), tunic_rect)
        # Subtle emerald wind sheen on left uniform chest in Spirit Dive
        if s_dive:
            pygame.draw.rect(cloth_s, (28, 78, 58, 185), (fc - r, fc + int(r * 0.22), r, r))
        # Iconic Golden Dawn Squad Robe: Royal-Blue Shoulder Yoke + Snowy-White Draped Mantle + Gold Trim!
        yoke_l = [(fc - r, fc + int(r * 0.16)), (fc - int(r * 0.26), fc + int(r * 0.28)), (fc - int(r * 0.22), fc + int(r * 0.48)), (fc - r, fc + int(r * 0.44))]
        yoke_r = [(fc + r, fc + int(r * 0.16)), (fc + int(r * 0.26), fc + int(r * 0.28)), (fc + int(r * 0.22), fc + int(r * 0.48)), (fc + r, fc + int(r * 0.44))]
        mantle_l = [(fc - r, fc + int(r * 0.36)), (fc - int(r * 0.24), fc + int(r * 0.36)), (fc - int(r * 0.16), fc + r + 2), (fc - r, fc + r + 2)]
        mantle_r = [(fc + r, fc + int(r * 0.36)), (fc + int(r * 0.24), fc + int(r * 0.36)), (fc + int(r * 0.16), fc + r + 2), (fc + r, fc + r + 2)]
        yoke_col_l = (24, 146, 98, 255) if s_dive else (30, 74, 158, 255)
        yoke_col_r = (30, 74, 158, 255)
        mantle_col_l = (188, 255, 224, 255) if s_dive else (242, 246, 254, 255)
        mantle_col_r = (242, 246, 254, 255)
        pygame.draw.polygon(cloth_s, mantle_col_l, mantle_l)
        pygame.draw.polygon(cloth_s, mantle_col_r, mantle_r)
        pygame.draw.polygon(cloth_s, yoke_col_l, yoke_l)
        pygame.draw.polygon(cloth_s, yoke_col_r, yoke_r)
        # Crisp Golden Dawn gold borders along the draped lapels!
        gold_c = (244, 206, 74, 255)
        pygame.draw.line(cloth_s, gold_c, (fc - int(r * 0.24), fc + int(r * 0.30)), (fc - int(r * 0.16), fc + r), 2)
        pygame.draw.line(cloth_s, gold_c, (fc + int(r * 0.24), fc + int(r * 0.30)), (fc + int(r * 0.16), fc + r), 2)
        pygame.draw.line(cloth_s, gold_c, (fc - r, fc + int(r * 0.42)), (fc - int(r * 0.22), fc + int(r * 0.44)), 2)
        pygame.draw.line(cloth_s, gold_c, (fc + r, fc + int(r * 0.42)), (fc + int(r * 0.22), fc + int(r * 0.44)), 2)
        # Signature red-and-gold Golden Dawn shoulder sun-medallion clasps + gold rope!
        pygame.draw.line(cloth_s, gold_c, (fc - int(r * 0.34), fc + int(r * 0.34)), (fc + int(r * 0.34), fc + int(r * 0.34)), 2)
        for sx_m in (-int(r * 0.34), int(r * 0.34)):
            pygame.draw.circle(cloth_s, (214, 48, 52, 255), (fc + sx_m, fc + int(r * 0.34)), 3)
            pygame.draw.circle(cloth_s, gold_c, (fc + sx_m, fc + int(r * 0.34)), 3, 1)

        # Iconic Glowing Emerald 4-Leaf Magic Stone Pendant hanging at Yuno's chest!
        px_p, py_p = fc, fc + int(r * 0.58)
        pygame.draw.line(cloth_s, gold_c, (fc - int(r * 0.14), fc + int(r * 0.34)), (px_p, py_p - 3), 1)
        pygame.draw.line(cloth_s, gold_c, (fc + int(r * 0.14), fc + int(r * 0.34)), (px_p, py_p - 3), 1)
        pygame.draw.circle(cloth_s, (78, 252, 166, 125), (px_p, py_p), 6 if s_dive else 5)
        pygame.draw.polygon(cloth_s, (36, 224, 128, 255), [(px_p, py_p - 5), (px_p + 4, py_p), (px_p, py_p + 5), (px_p - 4, py_p)])
        pygame.draw.polygon(cloth_s, (226, 255, 240, 255), [(px_p, py_p - 4), (px_p + 2, py_p - 1), (px_p, py_p + 1), (px_p - 2, py_p - 1)])

        cloth_s.blit(mask_s, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        face_surf.blit(cloth_s, (0, 0))
        img.blit(face_surf, (mid - fc, mid - fc))
        pygame.draw.circle(img, outline, (mid, mid), r, 2)

        # 5. SPIRIT DIVE ASYMMETRIC LEFT-CHEEK EMERALD SPIRIT MANA MARKINGS!
        if s_dive:
            mk_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
            # Sleek flowing emerald filigree curves beneath Yuno's left eye & cheek
            mk1 = [
                (mid - int(r * 0.78), mid - int(r * 0.08)),
                (mid - int(r * 0.56), mid + int(r * 0.08)),
                (mid - int(r * 0.32), mid + int(r * 0.04)),
            ]
            mk2 = [
                (mid - int(r * 0.72), mid + int(r * 0.10)),
                (mid - int(r * 0.48), mid + int(r * 0.22)),
                (mid - int(r * 0.28), mid + int(r * 0.18)),
            ]
            pygame.draw.lines(mk_s, (36, 226, 134, 225), False, mk1, 3)
            pygame.draw.lines(mk_s, (206, 255, 232, 245), False, mk1, 1)
            pygame.draw.lines(mk_s, (56, 246, 154, 205), False, mk2, 2)
            img.blit(mk_s, (0, 0))

        # 6. AUTHENTIC LAYERED WINDSWEPT YUNO ANIME HAIR (Half-Emerald Merge in Spirit Dive!)
        hb = math.sin(anim_t * (8.6 if s_dive else 6.0)) * 2.4
        hb2 = math.cos(anim_t * (7.2 if s_dive else 5.2)) * 1.8
        hair_dark = (18, 22, 34)
        hair_mid = (28, 34, 52)
        hair_edge = (68, 86, 132)
        sd_hair_dark = (16, 136, 78)
        sd_hair_mid = (52, 226, 136)
        sd_hair_hi = (196, 255, 226)

        # Back hair silhouette — windswept tapered anime spikes sweeping naturally to the left!
        back_hair_r = [
            (mid - int(r * 0.05), mid - int(r * 0.52)),
            (mid + int(r * 0.20), mid - r - 12 + hb2),
            (mid + int(r * 0.42), mid - r - 4),
            (mid + int(r * 0.76), mid - r - 9 - hb * 0.6),
            (mid + r + 2, mid - int(r * 0.64)),
            (mid + r + 8, mid - int(r * 0.34) + hb * 0.7),
            (mid + r + 2, mid - int(r * 0.04)),
            (mid + int(r * 0.84), mid + int(r * 0.14)),
            (mid + int(r * 0.74), mid - int(r * 0.36)),
        ]
        back_hair_l = [
            (mid - int(r * 0.05), mid - int(r * 0.52)),
            (mid - int(r * 0.28), mid - r - 13 - hb * 0.7),
            (mid - int(r * 0.54), mid - r - 5),
            (mid - int(r * 0.88), mid - r - 9 + hb),
            (mid - r - 6, mid - int(r * 0.58) + hb * 0.6),
            (mid - r - 11, mid - int(r * 0.22) - hb * 0.5),
            (mid - r - 2, mid + int(r * 0.04)),
            (mid - int(r * 0.82), mid + int(r * 0.14)),
            (mid - int(r * 0.74), mid - int(r * 0.34)),
        ]
        pygame.draw.polygon(img, sd_hair_dark if s_dive else hair_dark, back_hair_l)
        pygame.draw.polygon(img, hair_dark, back_hair_r)
        pygame.draw.polygon(img, sd_hair_hi if s_dive else hair_edge, back_hair_l, 1)
        pygame.draw.polygon(img, hair_edge, back_hair_r, 1)

        # Crown volume cap + layered parted front bangs framing Yuno's forehead & temples!
        # Left bangs (glowing emerald-jade Spirit Dive assimilation on the left side!)
        bangs_l = [
            (mid + int(r * 0.04), mid - int(r * 0.96)),
            (mid - int(r * 0.46), mid - int(r * 0.98) + hb2 * 0.5),
            (mid - int(r * 0.90), mid - int(r * 0.62)),
            (mid - int(r * 0.96), mid + int(r * 0.08)),
            (mid - int(r * 0.74), mid - int(r * 0.30)),
            (mid - int(r * 0.62), mid - int(r * 0.14) + hb * 0.4),
            (mid - int(r * 0.44), mid - int(r * 0.44)),
            (mid - int(r * 0.22), mid - int(r * 0.18) - hb * 0.3),
            (mid - int(r * 0.04), mid - int(r * 0.50)),
        ]
        # Right bangs (sleek windswept jet-black anime locks!)
        bangs_r = [
            (mid - int(r * 0.04), mid - int(r * 0.96)),
            (mid + int(r * 0.48), mid - int(r * 0.98) - hb2 * 0.4),
            (mid + int(r * 0.90), mid - int(r * 0.62)),
            (mid + int(r * 0.96), mid + int(r * 0.06)),
            (mid + int(r * 0.76), mid - int(r * 0.30)),
            (mid + int(r * 0.58), mid - int(r * 0.18) + hb * 0.35),
            (mid + int(r * 0.36), mid - int(r * 0.46)),
            (mid + int(r * 0.14), mid - int(r * 0.20) - hb * 0.25),
            (mid - int(r * 0.04), mid - int(r * 0.50)),
        ]
        pygame.draw.polygon(img, sd_hair_mid if s_dive else hair_mid, bangs_l)
        pygame.draw.polygon(img, hair_mid, bangs_r)
        pygame.draw.polygon(img, sd_hair_hi if s_dive else hair_edge, bangs_l, 1)
        pygame.draw.polygon(img, hair_edge, bangs_r, 1)
        # Signature swept cowlick ahoge & glossy anime hair highlight arcs
        cowlick = [
            (mid - int(r * 0.08), mid - int(r * 0.90)),
            (mid - int(r * 0.36), mid - r - 14 + hb),
            (mid + int(r * 0.04), mid - r - 4),
        ]
        pygame.draw.polygon(img, sd_hair_mid if s_dive else hair_mid, cowlick)
        pygame.draw.polygon(img, sd_hair_hi if s_dive else hair_edge, cowlick, 1)
        pygame.draw.arc(
            img,
            sd_hair_hi if s_dive else (92, 114, 166),
            (mid - int(r * 0.72), mid - int(r * 0.88), int(r * 0.74), int(r * 0.38)),
            0.35,
            2.45,
            2,
        )
        pygame.draw.arc(
            img,
            (92, 114, 166),
            (mid + int(r * 0.04), mid - int(r * 0.88), int(r * 0.68), int(r * 0.36)),
            0.55,
            2.65,
            2,
        )

        # 7. SPIRIT DIVE ORNATE EMERALD-GOLD HALF-CROWN (Proportionally sculpted over Yuno's left temple!)
        if s_dive:
            cb = math.sin(anim_t * 6.4) * (1.6 * sc)
            cr_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
            c_pts = [
                (mid - int(r * 0.80), mid - int(r * 0.88) + cb),
                (mid - int(r * 0.94), mid - int(r * 1.42) + cb),
                (mid - int(r * 0.62), mid - int(r * 1.18) + cb),
                (mid - int(r * 0.44), mid - int(r * 1.66) + cb),
                (mid - int(r * 0.22), mid - int(r * 1.20) + cb),
                (mid + int(r * 0.02), mid - int(r * 1.44) + cb),
                (mid + int(r * 0.08), mid - int(r * 0.92) + cb),
                (mid - int(r * 0.36), mid - int(r * 0.84) + cb),
            ]
            # Soft radiant glow behind the half-crown
            pygame.draw.circle(cr_s, (108, 255, 182, 110), (mid - int(r * 0.44), int(mid - r * 1.24 + cb)), int(r * 0.56))
            pygame.draw.polygon(cr_s, (56, 238, 146, 238), c_pts)
            # Inner bright crystalline facet on tallest spire
            facet = [
                (mid - int(r * 0.44), mid - int(r * 1.60) + cb),
                (mid - int(r * 0.34), mid - int(r * 1.22) + cb),
                (mid - int(r * 0.44), mid - int(r * 1.06) + cb),
                (mid - int(r * 0.54), mid - int(r * 1.22) + cb),
            ]
            pygame.draw.polygon(cr_s, (220, 255, 238, 245), facet)
            pygame.draw.polygon(cr_s, (246, 212, 82, 255), c_pts, max(2, int(round(1.8 * sc))))
            # Floating gleaming 4-point Spirit Star right above central crown spire!
            sx_c, sy_c = mid - int(r * 0.44), mid - int(r * 1.82) + cb
            sr_c = 4.2 * sc
            star_c = [
                (sx_c, sy_c - sr_c), (sx_c + sr_c * 0.38, sy_c - sr_c * 0.38), (sx_c + sr_c, sy_c),
                (sx_c + sr_c * 0.38, sy_c + sr_c * 0.38), (sx_c, sy_c + sr_c), (sx_c - sr_c * 0.38, sy_c + sr_c * 0.38),
                (sx_c - sr_c, sy_c), (sx_c - sr_c * 0.38, sy_c - sr_c * 0.38),
            ]
            pygame.draw.polygon(cr_s, (255, 244, 156, 255), star_c)
            pygame.draw.circle(cr_s, WHITE, (int(sx_c), int(sy_c)), max(1, int(round(1.6 * sc))))
            img.blit(cr_s, (0, 0))

        # 8. PIERCING ANIME EYES (Golden-Amber; LEFT EYE blazes Luminous Emerald-Gold in Spirit Dive!)
        ey_m = mid - int(r * 0.16)
        ew = max(5, int(r * 0.30))
        eh = max(4, int(r * 0.25))
        for e_idx, side_x in enumerate((mid - int(r * 0.30), mid + int(r * 0.36))):
            is_left_sd = s_dive and (e_idx == 0)
            if dizzy:
                pygame.draw.circle(img, (248, 252, 255), (side_x, ey_m), eh)
                pygame.draw.circle(img, (24, 28, 36), (side_x, ey_m), eh, 1)
                pygame.draw.line(img, (24, 28, 36), (side_x - 3, ey_m - 3), (side_x + 3, ey_m + 3), 2)
                pygame.draw.line(img, (24, 28, 36), (side_x - 3, ey_m + 3), (side_x + 3, ey_m - 3), 2)
            elif blink:
                pygame.draw.arc(img, (20, 24, 34), (side_x - ew, ey_m - 3, ew * 2, 7), 0.1, math.pi - 0.1, 2)
            else:
                if is_left_sd:
                    eg_s = pygame.Surface((ew * 4, eh * 4), pygame.SRCALPHA)
                    pygame.draw.circle(eg_s, (78, 255, 168, 128), (ew * 2, eh * 2), int(ew * 1.45))
                    img.blit(eg_s, (side_x - ew * 2, ey_m - eh * 2))
                # Sharp anime almond sclera
                eye_rect = pygame.Rect(side_x - ew, ey_m - eh + (1 if squint > 0.25 else 0), ew * 2, max(4, eh * 2 - (2 if squint > 0.25 else 0)))
                pygame.draw.ellipse(img, (248, 254, 252), eye_rect)
                # Rich iris gradient (blazing emerald-gold on left in Spirit Dive; regal golden-amber otherwise!)
                ir_r = max(3, int(eh * 0.82))
                ix = side_x + (1 if e_idx == 0 else 1)
                if is_left_sd:
                    pygame.draw.circle(img, (22, 168, 96), (ix, ey_m), ir_r)
                    pygame.draw.circle(img, (98, 255, 178), (ix, ey_m + 1), max(2, int(ir_r * 0.72)))
                    pygame.draw.circle(img, (255, 248, 192), (ix, ey_m), max(1, int(ir_r * 0.34)))
                else:
                    pygame.draw.circle(img, (156, 102, 18), (ix, ey_m), ir_r)
                    pygame.draw.circle(img, (238, 184, 52), (ix, ey_m + 1), max(2, int(ir_r * 0.74)))
                    pygame.draw.circle(img, (24, 18, 12), (ix, ey_m), max(1, int(ir_r * 0.34)))
                # Twin crisp anime catchlights
                pygame.draw.circle(img, WHITE, (ix - max(1, ir_r // 2), ey_m - max(1, ir_r // 2)), max(1, ir_r // 3))
                pygame.draw.circle(img, WHITE, (ix + max(1, ir_r // 3), ey_m + max(1, ir_r // 3)), 1)
                # Sharp dark upper anime lash line
                pygame.draw.arc(img, (16, 20, 28), eye_rect.inflate(1, 1), 0.12, math.pi - 0.12, 2)
                pygame.draw.ellipse(img, (24, 28, 36), eye_rect, 1)

        # Cool, regal composed anime eyebrows (angled sharper when casting / Spirit Dive!)
        brow_dip = 3 if (s_dive or war_cry or squint > 0.25) else 1
        pygame.draw.line(img, (18, 22, 32), (mid - int(r * 0.56), ey_m - eh - 3), (mid - int(r * 0.08), ey_m - eh - 1 + brow_dip), 2)
        pygame.draw.line(img, (18, 22, 32), (mid + int(r * 0.64), ey_m - eh - 3), (mid + int(r * 0.14), ey_m - eh - 1 + brow_dip), 2)

        # Sleek proportionally scaled Wind Knight beak
        _draw_two_part_beak(
            img,
            mid + max(2, int(r * 0.08)),
            mid + int(r * 0.14),
            max(10, int(r * 0.56)),
            max(7, int(r * 0.34)),
            top_col=(148, 250, 192) if s_dive else (246, 198, 76),
            bot_col=(48, 184, 114) if s_dive else (196, 142, 42),
            open_mouth=war_cry,
        )

        # 9. DETAILED FLUTTERING SYLPH (BELL) FAIRY COMPANION OR SPIRIT DIVE ASSIMILATION STARS!
        if not s_dive:
            # Sylph hovers playfully on a smooth figure-8 breeze path near Yuno's upper-left!
            ba = anim_t * 2.6
            bx_s = mid - int(r * 1.32) + math.sin(ba) * (7.2 * sc)
            by_s = mid - int(r * 0.96) + math.sin(ba * 2.0) * (4.8 * sc)
            # Sparkling emerald fairy-dust wake behind Sylph
            for di in range(1, 4):
                pa = ba - di * 0.28
                dx_s = mid - int(r * 1.32) + math.sin(pa) * (7.2 * sc)
                dy_s = mid - int(r * 0.96) + math.sin(pa * 2.0) * (4.8 * sc)
                dsz = max(8, int(round(10 * sc)))
                dust_s = pygame.Surface((dsz, dsz), pygame.SRCALPHA)
                pygame.draw.circle(dust_s, (132, 255, 198, max(0, 185 - di * 48)), (dsz // 2, dsz // 2), max(1, int(round((3 - di // 2) * sc))))
                img.blit(dust_s, (int(dx_s - dsz // 2), int(dy_s - dsz // 2)))
            _draw_sylph_fairy(img, bx_s, by_s, scale=0.92 * sc, anim_t=anim_t, alpha=255)
        else:
            if t_trans > 0.05:
                # Live Spirit Dive Assimilation! Sylph spirals rapidly INTO Yuno's heart!
                u_tr = max(0.0, min(1.0, t_trans / 0.85))
                sp_a = (1.0 - u_tr) * math.tau * 2.4
                sp_r = u_tr * (r * 1.85)
                _draw_sylph_fairy(
                    img,
                    mid + math.cos(sp_a) * sp_r,
                    mid + math.sin(sp_a) * sp_r * 0.72,
                    scale=(0.65 + u_tr * 0.45) * sc,
                    anim_t=anim_t * 1.6,
                    alpha=int(255 * u_tr),
                )
            # Orbiting radiant Emerald & Gold 4-Point Spirit Stars around Spirit Dive Yuno!
            st_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
            for si in range(3):
                sa = anim_t * 3.1 + si * (math.tau / 3.0)
                ox = mid + math.cos(sa) * (r * 1.48)
                oy = mid + math.sin(sa) * (r * 1.05)
                sc_col = (248, 224, 96, 240) if si == 0 else (112, 255, 184, 235)
                sr = (4.6 if si == 0 else 3.8) * sc
                pts_st = [
                    (ox, oy - sr), (ox + sr * 0.35, oy - sr * 0.35), (ox + sr, oy),
                    (ox + sr * 0.35, oy + sr * 0.35), (ox, oy + sr), (ox - sr * 0.35, oy + sr * 0.35),
                    (ox - sr, oy), (ox - sr * 0.35, oy - sr * 0.35),
                ]
                pygame.draw.polygon(st_s, sc_col, pts_st)
                pygame.draw.circle(st_s, WHITE, (int(ox), int(oy)), max(1, int(round(1.4 * sc))))
            img.blit(st_s, (0, 0))

    elif bird_key == "asta":
        # LIMITED COLLAB #5: ASTA (Cosmic Bird X Black Clover) — Authentic Anime Normal Asta (+ Liebe) & Spade-Arc DEVIL UNION ASTA!
        d_union = bool(st.get("devil_union", False))
        t_trans = float(st.get("devil_transform", 0.0))
        in_magic = bool(st.get("in_magic", False))
        sc = r / 22.0
        gp = 1.0 + math.sin(anim_t * (8.4 if d_union else 5.2)) * (0.09 if d_union else 0.05)

        # 1. ANTI-MAGIC AURA + ROTATING 5-LEAF DEVIL CIRCLE (Clean subtle contrast behind silhouette!)
        aura_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
        if d_union:
            pygame.draw.circle(aura_s, (14, 4, 10, 88), (mid, mid), int(r * 2.15 * gp))
            pygame.draw.circle(aura_s, (226, 20, 44, 68), (mid, mid), int(r * 1.72 * gp))
            pygame.draw.circle(aura_s, (255, 68, 86, 48), (mid, mid), int(r * 1.28 * gp))
            mc_r = int(r * 1.74 * gp)
            pygame.draw.circle(aura_s, (14, 8, 18, 195), (mid, mid), mc_r, max(3, int(3.0 * sc)))
            pygame.draw.circle(aura_s, (248, 32, 54, 165), (mid, mid), mc_r, max(1, int(1.5 * sc)))
            pygame.draw.circle(aura_s, (248, 32, 54, 105), (mid, mid), int(mc_r * 0.84), 1)
            for ri in range(10):
                ra = -anim_t * 2.2 + ri * (math.tau / 10.0)
                p1 = (mid + math.cos(ra) * (mc_r * 0.84), mid + math.sin(ra) * (mc_r * 0.84))
                p2 = (mid + math.cos(ra) * mc_r, mid + math.sin(ra) * mc_r)
                pygame.draw.line(aura_s, (255, 92, 108, 175), p1, p2, max(1, int(1.8 * sc)))
            # Swirling translucent black-red Anti-Magic flame updraft curls beneath Asta
            for rib in range(2):
                r_pts = []
                ph = anim_t * 7.2 + rib * math.pi
                for k in range(13):
                    u = k / 12.0
                    ang_w = ph + u * 2.55
                    rx = mid + math.cos(ang_w) * (r * (1.28 + u * 0.44))
                    ry = mid + int(r * (0.88 - u * 1.56)) + math.sin(ang_w * 2.0) * (3.6 * sc)
                    r_pts.append((rx, ry))
                pygame.draw.lines(aura_s, (12, 6, 16, 175), False, r_pts, max(3, int(4.0 * sc)))
                pygame.draw.lines(aura_s, (248, 34, 56, 165), False, r_pts, max(1, int(1.8 * sc)))
        else:
            pygame.draw.circle(aura_s, (26, 14, 22, 48), (mid, mid), int(r * 1.52 * gp))
            pygame.draw.circle(aura_s, (216, 32, 54, 38), (mid, mid), int(r * 1.24 * gp))
            for ri in range(4):
                ra = -anim_t * 1.9 + ri * (math.tau / 4.0)
                pygame.draw.arc(
                    aura_s,
                    (238, 48, 68, 128),
                    (mid - int(r * 1.38), mid - int(r * 1.38), int(r * 2.76), int(r * 2.76)),
                    ra,
                    ra + 0.44,
                    max(1, int(1.8 * sc)),
                )
        img.blit(aura_s, (0, 0))

        # 2. FOUR SCULPTED ANIME DEVIL UNION WINGS (Arched Obsidian Bat-Flame Wings w/ Glowing Crimson Veins!)
        if d_union:
            wf = math.sin(anim_t * 10.8) * (7.2 * sc)
            wf2 = math.cos(anim_t * 10.8) * (3.8 * sc)
            wing_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
            for side in (-1.0, 1.0):
                reach = 1.06 if side < 0 else 0.88
                root = (mid + side * int(r * 0.36), mid + int(r * 0.04))
                # Graceful arched bat-wing silhouette with torn jagged Anti-Magic feather tips!
                upper_w = [
                    root,
                    (mid + side * int(r * 0.88 * reach), mid - int(r * 0.92) + wf * 0.45),
                    (mid + side * int(r * 1.62 * reach), mid - int(r * 1.56) + wf * 0.85),
                    (mid + side * int(r * 2.38 * reach), mid - int(r * 1.48) + wf * 1.15),
                    (mid + side * int(r * 2.52 * reach), mid - int(r * 0.92) + wf * 1.00),
                    (mid + side * int(r * 2.02 * reach), mid - int(r * 0.62) + wf * 0.72),
                    (mid + side * int(r * 2.26 * reach), mid - int(r * 0.24) + wf * 0.52),
                    (mid + side * int(r * 1.68 * reach), mid - int(r * 0.08) + wf * 0.32),
                    (mid + side * int(r * 1.82 * reach), mid + int(r * 0.16) + wf * 0.20),
                    (mid + side * int(r * 1.18 * reach), mid + int(r * 0.14)),
                    (mid + side * int(r * 0.52 * reach), mid + int(r * 0.34)),
                ]
                # Sleek swept lower Devil Union wing blade
                lower_w = [
                    (mid + side * int(r * 0.40 * reach), mid + int(r * 0.22)),
                    (mid + side * int(r * 1.44 * reach), mid + int(r * 0.28) - wf2 * 0.4),
                    (mid + side * int(r * 2.12 * reach), mid + int(r * 0.78) - wf * 0.55),
                    (mid + side * int(r * 1.66 * reach), mid + int(r * 1.16) - wf * 0.45),
                    (mid + side * int(r * 1.24 * reach), mid + int(r * 0.82) - wf2 * 0.3),
                    (mid + side * int(r * 0.42 * reach), mid + int(r * 0.58)),
                ]
                # Soft glowing crimson Anti-Magic flame bloom behind obsidian wings!
                pygame.draw.polygon(wing_s, (238, 22, 46, 86), [(px + side * 4 * sc, py - 3 * sc) for px, py in upper_w])
                pygame.draw.polygon(wing_s, (238, 22, 46, 72), [(px + side * 3 * sc, py + 2 * sc) for px, py in lower_w])
                # Deep pitch-black obsidian Devil Union membranes with metallic dark-plum inner shade!
                pygame.draw.polygon(wing_s, (12, 8, 16, 246), upper_w)
                pygame.draw.polygon(wing_s, (16, 10, 22, 238), lower_w)
                # Subtle dark crimson inner membrane gradient panel
                inner_m = [
                    root,
                    (mid + side * int(r * 1.48 * reach), mid - int(r * 1.24) + wf * 0.75),
                    (mid + side * int(r * 2.16 * reach), mid - int(r * 0.96) + wf * 0.90),
                    (mid + side * int(r * 1.54 * reach), mid - int(r * 0.14) + wf * 0.30),
                ]
                pygame.draw.polygon(wing_s, (68, 12, 24, 155), inner_m)
                # Sleek arched crimson-metallic wing bone ribs!
                pygame.draw.lines(
                    wing_s,
                    (248, 34, 58, 238),
                    False,
                    [root, (mid + side * int(r * 0.92 * reach), mid - int(r * 0.88) + wf * 0.45),
                     (mid + side * int(r * 1.64 * reach), mid - int(r * 1.50) + wf * 0.85),
                     (mid + side * int(r * 2.34 * reach), mid - int(r * 1.42) + wf * 1.12)],
                    max(2, int(2.6 * sc)),
                )
                pygame.draw.line(
                    wing_s,
                    (236, 36, 58, 195),
                    (mid + side * int(r * 1.24 * reach), mid - int(r * 1.10) + wf * 0.65),
                    (mid + side * int(r * 2.18 * reach), mid - int(r * 0.28) + wf * 0.52),
                    max(1, int(1.6 * sc)),
                )
                pygame.draw.line(
                    wing_s,
                    (236, 36, 58, 195),
                    (mid + side * int(r * 0.44 * reach), mid + int(r * 0.28)),
                    (mid + side * int(r * 1.98 * reach), mid + int(r * 0.76) - wf * 0.50),
                    max(1, int(1.8 * sc)),
                )
                pygame.draw.polygon(wing_s, (242, 34, 56, 225), upper_w, max(1, int(1.6 * sc)))
                pygame.draw.polygon(wing_s, (226, 28, 50, 210), lower_w, max(1, int(1.4 * sc)))
            img.blit(wing_s, (0, 0))
        else:
            # Fluttering Black Bulls cloth headband tails + cropped Black Bulls squad cape tail!
            sw = math.sin(anim_t * 8.4) * (4.2 * sc)
            sw2 = math.cos(anim_t * 8.4) * (2.6 * sc)
            # Two sleek fluttering Black Bulls headband ribbons streaming from the back of his head!
            t1 = [(mid - int(r * 0.82), mid - int(r * 0.44)), (mid - r - int(15 * sc), mid - int(r * 0.56) + sw * 0.7), (mid - r - int(22 * sc), mid - int(r * 0.36) + sw)]
            t2 = [(mid - int(r * 0.80), mid - int(r * 0.36)), (mid - r - int(12 * sc), mid - int(r * 0.24) + sw2), (mid - r - int(18 * sc), mid - int(r * 0.08) + sw * 0.6)]
            pygame.draw.lines(img, (20, 22, 32), False, t1, max(3, int(3.8 * sc)))
            pygame.draw.lines(img, (20, 22, 32), False, t2, max(2, int(3.0 * sc)))
            pygame.draw.lines(img, (208, 38, 56), False, t1, max(1, int(1.0 * sc)))
            # Cropped Black Bulls black-and-gold squad cape fluttering behind left flank
            cape_pts = [
                (mid - int(r * 0.78), mid + int(r * 0.14)),
                (mid - r - int(18 * sc), mid + int(r * 0.02) + sw),
                (mid - r - int(13 * sc), mid + int(r * 0.40) + sw2),
                (mid - r - int(20 * sc), mid + int(r * 0.68) - sw * 0.4),
                (mid - int(r * 0.58), mid + int(r * 0.78)),
            ]
            pygame.draw.polygon(img, (20, 22, 32), cape_pts)
            pygame.draw.polygon(img, (242, 198, 62), cape_pts, max(1, int(1.8 * sc)))
            pygame.draw.line(img, (198, 34, 52), (mid - int(r * 0.84), mid + int(r * 0.28)), (mid - r - int(14 * sc), mid + int(r * 0.38) + sw2), max(1, int(2.0 * sc)))
            # Weathered Black Demon-Slayer Sword handle & square crossguard peeking boldly over his right shoulder!
            sh_base = (mid + int(r * 0.56), mid - int(r * 0.44))
            sh_end = (mid + int(r * 1.18), mid - int(r * 1.06))
            pygame.draw.line(img, (18, 16, 24), sh_base, sh_end, max(5, int(6.2 * sc)))
            pygame.draw.line(img, (198, 34, 52), sh_base, sh_end, max(1, int(1.8 * sc)))
            # Square Demon-Slayer crossguard bar
            pygame.draw.line(img, (34, 34, 46), (sh_base[0] - int(6 * sc), sh_base[1] - int(6 * sc)), (sh_base[0] + int(8 * sc), sh_base[1] + int(8 * sc)), max(3, int(4.2 * sc)))
            pygame.draw.circle(img, (72, 76, 92), (int(sh_end[0]), int(sh_end[1])), max(2, int(3.6 * sc)))

        # 3. HOVERING OPEN 5-LEAF BLACK CLOVER GRIMOIRE (Cleanly framed outside right flank in Devil Union or casting!)
        if d_union or in_magic:
            gbob = math.sin(anim_t * 5.8 + 0.6) * (3.0 * sc)
            gx = mid + int(r * 1.62)
            gy = mid - int(r * 0.48) + gbob
            grim_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
            pygame.draw.circle(grim_s, (232, 22, 46, 92), (int(gx), int(gy)), int(r * 0.68))
            cov_l = [(gx - 1 * sc, gy + 7 * sc), (gx - 13 * sc, gy + 4 * sc), (gx - 11 * sc, gy - 10 * sc), (gx - 1 * sc, gy - 7 * sc)]
            cov_r = [(gx + 1 * sc, gy + 7 * sc), (gx + 13 * sc, gy + 4 * sc), (gx + 11 * sc, gy - 10 * sc), (gx + 1 * sc, gy - 7 * sc)]
            pygame.draw.polygon(grim_s, (14, 10, 18, 248), cov_l)
            pygame.draw.polygon(grim_s, (14, 10, 18, 248), cov_r)
            pygame.draw.polygon(grim_s, (242, 34, 56, 248), cov_l, max(1, int(round(1.6 * sc))))
            pygame.draw.polygon(grim_s, (242, 34, 56, 248), cov_r, max(1, int(round(1.6 * sc))))
            pf = math.sin(anim_t * 14.0) * (2.0 * sc)
            pg_l = [(gx - 1 * sc, gy + 5 * sc), (gx - 10 * sc, gy + 1 * sc), (gx - 9 * sc, gy - 8 * sc + pf * 0.5), (gx - 1 * sc, gy - 6 * sc)]
            pg_r = [(gx + 1 * sc, gy + 5 * sc), (gx + 10 * sc, gy + 1 * sc), (gx + 9 * sc, gy - 8 * sc - pf * 0.5), (gx + 1 * sc, gy - 6 * sc)]
            pygame.draw.polygon(grim_s, (46, 24, 34, 245), pg_l)
            pygame.draw.polygon(grim_s, (46, 24, 34, 245), pg_r)
            turn_x = gx + math.cos(anim_t * 9.0) * (7.0 * sc)
            pygame.draw.polygon(grim_s, (248, 52, 72, 220), [(gx, gy + 4 * sc), (turn_x, gy - 10 * sc), (gx, gy - 6 * sc)])
            _draw_five_leaf_clover(grim_s, gx, gy - 14 * sc + pf * 0.4, 4.8 * sc, (16, 8, 18, 245), (252, 42, 64, 245), rot=-anim_t * 1.5)
            img.blit(grim_s, (0, 0))

        # 4. FAIR ANIME FACE + BLACK BULLS UNIFORM (Normal) OR SPADE-ARC DEVIL UNION BLACK KNIGHT ARMOR!
        face_surf = pygame.Surface((r * 2 + 6, r * 2 + 6), pygame.SRCALPHA)
        fc = r + 3
        # Warm fair anime skin clearly visible in BOTH Normal and Devil Union modes!
        pygame.draw.circle(face_surf, (232, 202, 180, 255), (fc, fc), r)
        pygame.draw.circle(face_surf, (250, 228, 210, 255), (fc - 1, fc - 2), int(r * 0.94))
        pygame.draw.circle(face_surf, (255, 240, 226, 255), (fc - int(r * 0.16), fc - int(r * 0.22)), int(r * 0.62))

        cloth_s = pygame.Surface((r * 2 + 6, r * 2 + 6), pygame.SRCALPHA)
        mask_s = pygame.Surface((r * 2 + 6, r * 2 + 6), pygame.SRCALPHA)
        pygame.draw.circle(mask_s, (255, 255, 255, 255), (fc, fc), r - 1)

        if d_union:
            # SPADE-ARC DEVIL UNION FULL-PLATE OBSIDIAN BLACK KNIGHT ARMOR!
            pygame.draw.rect(cloth_s, (14, 12, 20, 255), (fc - r, fc + int(r * 0.24), r * 2, r))
            # Metallic dark-gunmetal beveled shoulder pauldrons & chest plates
            pauld_l = [(fc - r, fc + int(r * 0.16)), (fc - int(r * 0.34), fc + int(r * 0.32)), (fc - int(r * 0.26), fc + int(r * 0.56)), (fc - r, fc + int(r * 0.52))]
            pauld_r = [(fc + r, fc + int(r * 0.16)), (fc + int(r * 0.34), fc + int(r * 0.32)), (fc + int(r * 0.26), fc + int(r * 0.56)), (fc + r, fc + int(r * 0.52))]
            pygame.draw.polygon(cloth_s, (34, 30, 44, 255), pauld_l)
            pygame.draw.polygon(cloth_s, (34, 30, 44, 255), pauld_r)
            # Signature obsidian-black Devil Union cheek/jawline markings sweeping cleanly up sides of his face!
            mk_l = [(fc - r, fc - int(r * 0.06)), (fc - int(r * 0.68), fc + int(r * 0.08)), (fc - int(r * 0.52), fc + int(r * 0.24)), (fc - r, fc + int(r * 0.32))]
            mk_r = [(fc + r, fc - int(r * 0.06)), (fc + int(r * 0.68), fc + int(r * 0.08)), (fc + int(r * 0.52), fc + int(r * 0.24)), (fc + r, fc + int(r * 0.32))]
            pygame.draw.polygon(cloth_s, (16, 12, 22, 245), mk_l)
            pygame.draw.polygon(cloth_s, (16, 12, 22, 245), mk_r)
            # Crisp glowing crimson Devil Armor V-seams & iconic 4-Point Devil Union Chest Star!
            red_c = (248, 34, 56, 255)
            pygame.draw.line(cloth_s, red_c, (fc - r, fc + int(r * 0.26)), (fc, fc + int(r * 0.54)), max(2, int(2.2 * sc)))
            pygame.draw.line(cloth_s, red_c, (fc + r, fc + int(r * 0.26)), (fc, fc + int(r * 0.54)), max(2, int(2.2 * sc)))
            pygame.draw.line(cloth_s, (112, 108, 128, 220), (fc - int(r * 0.82), fc + int(r * 0.22)), (fc - int(r * 0.34), fc + int(r * 0.34)), max(1, int(1.4 * sc)))
            pygame.draw.line(cloth_s, (112, 108, 128, 220), (fc + int(r * 0.82), fc + int(r * 0.22)), (fc + int(r * 0.34), fc + int(r * 0.34)), max(1, int(1.4 * sc)))
            # Iconic gleaming 4-point Crimson-Gold Star Crest centered on Devil Union Asta's breastplate!
            sx_d, sy_d = fc, fc + int(r * 0.58)
            sr_d = 5.6 * sc
            pygame.draw.polygon(
                cloth_s,
                (252, 46, 68, 255),
                [(sx_d, sy_d - sr_d), (sx_d + sr_d * 0.34, sy_d - sr_d * 0.34), (sx_d + sr_d, sy_d),
                 (sx_d + sr_d * 0.34, sy_d + sr_d * 0.34), (sx_d, sy_d + sr_d), (sx_d - sr_d * 0.34, sy_d + sr_d * 0.34),
                 (sx_d - sr_d, sy_d), (sx_d - sr_d * 0.34, sy_d - sr_d * 0.34)],
            )
            pygame.draw.circle(cloth_s, (255, 228, 198, 255), (sx_d, sy_d), max(1, int(1.8 * sc)))
        else:
            # Iconic Black Bulls Sleeveless High-Collar Vest + Crimson Trim + Gold-Bordered Black Mantle!
            pygame.draw.rect(cloth_s, (24, 26, 38, 255), (fc - r, fc + int(r * 0.24), r * 2, r))
            # Crisp white V-undershirt + crimson inner collar
            pygame.draw.polygon(cloth_s, (242, 244, 248, 255), [(fc - int(r * 0.22), fc + int(r * 0.25)), (fc + int(r * 0.22), fc + int(r * 0.25)), (fc, fc + int(r * 0.64))])
            # Black Bulls black squad robe draped over shoulders with vibrant gold borders!
            mantle_l = [(fc - r, fc + int(r * 0.20)), (fc - int(r * 0.22), fc + int(r * 0.30)), (fc - int(r * 0.14), fc + r + 2), (fc - r, fc + r + 2)]
            mantle_r = [(fc + r, fc + int(r * 0.20)), (fc + int(r * 0.22), fc + int(r * 0.30)), (fc + int(r * 0.14), fc + r + 2), (fc + r, fc + r + 2)]
            pygame.draw.polygon(cloth_s, (16, 18, 26, 255), mantle_l)
            pygame.draw.polygon(cloth_s, (16, 18, 26, 255), mantle_r)
            gold_c = (244, 202, 62, 255)
            pygame.draw.line(cloth_s, gold_c, (fc - int(r * 0.22), fc + int(r * 0.30)), (fc - int(r * 0.14), fc + r), max(2, int(2.2 * sc)))
            pygame.draw.line(cloth_s, gold_c, (fc + int(r * 0.22), fc + int(r * 0.30)), (fc + int(r * 0.14), fc + r), max(2, int(2.2 * sc)))
            pygame.draw.line(cloth_s, (224, 34, 52, 255), (fc - int(r * 0.36), fc + int(r * 0.34)), (fc + int(r * 0.36), fc + int(r * 0.34)), max(2, int(2.0 * sc)))
            # Gold Black Bull shoulder clasp!
            pygame.draw.circle(cloth_s, gold_c, (fc, fc + int(r * 0.37)), max(3, int(3.4 * sc)))
            pygame.draw.circle(cloth_s, (18, 14, 22, 255), (fc, fc + int(r * 0.37)), max(1, int(1.6 * sc)))

        cloth_s.blit(mask_s, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        face_surf.blit(cloth_s, (0, 0))
        img.blit(face_surf, (mid - fc, mid - fc))
        pygame.draw.circle(img, (238, 34, 56) if d_union else outline, (mid, mid), r, 2)

        # 5. AUTHENTIC ANIME LAYERED SPIKY ASTA HAIR (Ash-Silver in Normal; Obsidian-Black in Devil Union!)
        hb = math.sin(anim_t * (9.0 if d_union else 6.2)) * (2.4 * sc)
        hb2 = math.cos(anim_t * (7.4 if d_union else 5.2)) * (1.8 * sc)
        if d_union:
            h_dark = (10, 8, 16)
            h_mid = (22, 18, 30)
            h_edge = (118, 38, 54)
            h_sheen = (242, 62, 82)
        else:
            h_dark = (144, 152, 166)
            h_mid = (206, 212, 224)
            h_edge = (54, 60, 74)
            h_sheen = (244, 248, 255)

        # Back layered swept anime spikes framing the dome naturally (no stiff boxy helmet!)
        hair_back = [
            (mid - int(r * 0.94), mid - int(r * 0.16)),
            (mid - r - int(10 * sc), mid - int(r * 0.44) + hb * 0.8),
            (mid - int(r * 0.88), mid - int(r * 0.64)),
            (mid - int(r * 1.04), mid - int(r * 0.96) - hb * 0.6),
            (mid - int(r * 0.68), mid - int(r * 0.92)),
            (mid - int(r * 0.64), mid - r - int(12 * sc) + hb),
            (mid - int(r * 0.30), mid - int(r * 0.98)),
            (mid - int(r * 0.08), mid - r - int(15 * sc) - hb * 0.7),
            (mid + int(r * 0.18), mid - int(r * 0.98)),
            (mid + int(r * 0.48), mid - r - int(13 * sc) + hb * 0.8),
            (mid + int(r * 0.68), mid - int(r * 0.90)),
            (mid + int(r * 1.02), mid - int(r * 0.92) - hb2),
            (mid + int(r * 0.88), mid - int(r * 0.62)),
            (mid + r + int(9 * sc), mid - int(r * 0.40) + hb * 0.6),
            (mid + int(r * 0.94), mid - int(r * 0.14)),
            (mid, mid - int(r * 0.44)),
        ]
        pygame.draw.polygon(img, h_dark, hair_back)
        pygame.draw.polygon(img, h_edge, hair_back, max(1, int(1.5 * sc)))

        # Sculpted layered crown dome & dynamic swept front bangs!
        crown_dome = [
            (mid - int(r * 0.96), mid - int(r * 0.24)),
            (mid - int(r * 0.86), mid - int(r * 0.76)),
            (mid - int(r * 0.48), mid - int(r * 1.04) + hb2 * 0.35),
            (mid + int(r * 0.04), mid - int(r * 1.08)),
            (mid + int(r * 0.54), mid - int(r * 1.02) - hb2 * 0.35),
            (mid + int(r * 0.88), mid - int(r * 0.74)),
            (mid + int(r * 0.96), mid - int(r * 0.22)),
            (mid + int(r * 0.76), mid - int(r * 0.06) + hb * 0.25),
            (mid + int(r * 0.62), mid - int(r * 0.40)),
            (mid + int(r * 0.38), mid - int(r * 0.16) - hb * 0.25),
            (mid + int(r * 0.18), mid - int(r * 0.48)),
            (mid - int(r * 0.04), mid - int(r * 0.18) + hb * 0.25),
            (mid - int(r * 0.24), mid - int(r * 0.48)),
            (mid - int(r * 0.48), mid - int(r * 0.16) - hb * 0.25),
            (mid - int(r * 0.66), mid - int(r * 0.40)),
            (mid - int(r * 0.78), mid - int(r * 0.06) + hb * 0.25),
        ]
        pygame.draw.polygon(img, h_mid, crown_dome)
        pygame.draw.polygon(img, h_edge, crown_dome, 1)
        # Subtle curved anime hair gloss highlight arc across the crown
        pygame.draw.arc(
            img,
            h_sheen,
            (mid - int(r * 0.68), mid - int(r * 0.96), int(r * 1.36), int(r * 0.44)),
            0.35,
            2.75,
            max(1, int(1.8 * sc)),
        )

        if not d_union:
            # AUTHENTIC BLACK BULLS HEADBAND (Sleek black cloth band + crimson-gold Black Bull crest + tiny peeking bangs!)
            hb_rect = pygame.Rect(mid - int(r * 0.88), mid - int(r * 0.68), int(r * 1.76), max(4, int(r * 0.22)))
            pygame.draw.rect(img, (18, 20, 28), hb_rect, border_radius=max(2, int(3 * sc)))
            pygame.draw.rect(img, (48, 52, 66), hb_rect, 1, border_radius=max(2, int(3 * sc)))
            # Iconic crimson 4-point star / gold Black Bull emblem centered on headband!
            bx_h, by_h = mid, hb_rect.centery
            sr_h = 3.6 * sc
            pygame.draw.polygon(
                img,
                (236, 36, 54),
                [(bx_h, by_h - sr_h), (bx_h + sr_h * 0.35, by_h - sr_h * 0.35), (bx_h + sr_h, by_h),
                 (bx_h + sr_h * 0.35, by_h + sr_h * 0.35), (bx_h, by_h + sr_h), (bx_h - sr_h * 0.35, by_h + sr_h * 0.35),
                 (bx_h - sr_h, by_h), (bx_h - sr_h * 0.35, by_h - sr_h * 0.35)],
            )
            pygame.draw.circle(img, (246, 204, 64), (bx_h, by_h), max(1, int(1.6 * sc)))
            # Signature spiky silver hair locks poking cleanly OVER the bottom edge of the headband!
            for lx_f, ly_f in ((-0.38, -0.34), (0.04, -0.32), (0.42, -0.34)):
                lk = [
                    (mid + int(r * (lx_f - 0.14)), mid - int(r * 0.56)),
                    (mid + int(r * lx_f), mid + int(r * ly_f) + hb * 0.2),
                    (mid + int(r * (lx_f + 0.14)), mid - int(r * 0.56)),
                ]
                pygame.draw.polygon(img, h_mid, lk)
                pygame.draw.lines(img, h_edge, False, lk, 1)
        else:
            # FOUR ICONIC ANIME CURVED DEVIL UNION HORNS (Gracefully swept obsidian horns + metallic crimson groove!)
            horn_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
            for side in (-1.0, 1.0):
                # Tall curved upper Devil Union horn sweeping outward then gracefully UPWARD into a razor tip!
                h_main = [
                    (mid + side * int(r * 0.36), mid - int(r * 0.80)),
                    (mid + side * int(r * 0.72), mid - int(r * 1.04)),
                    (mid + side * int(r * 1.02), mid - int(r * 1.44)),
                    (mid + side * int(r * 1.00), mid - int(r * 1.88)),
                    (mid + side * int(r * 0.78), mid - int(r * 1.98)),
                    (mid + side * int(r * 0.78), mid - int(r * 1.54)),
                    (mid + side * int(r * 0.52), mid - int(r * 1.18)),
                    (mid + side * int(r * 0.18), mid - int(r * 0.86)),
                ]
                pygame.draw.polygon(horn_s, (242, 26, 48, 92), [(px + side * 2 * sc, py - 2 * sc) for px, py in h_main])
                pygame.draw.polygon(horn_s, (14, 10, 20, 255), h_main)
                pygame.draw.polygon(horn_s, (124, 118, 138, 220), h_main, max(1, int(1.4 * sc)))
                # Subtle glowing crimson Anti-Magic groove running up the inner curve of each horn
                pygame.draw.lines(
                    horn_s,
                    (252, 42, 64, 245),
                    False,
                    [(mid + side * int(r * 0.34), mid - int(r * 0.88)),
                     (mid + side * int(r * 0.78), mid - int(r * 1.38)),
                     (mid + side * int(r * 0.86), mid - int(r * 1.88))],
                    max(1, int(1.8 * sc)),
                )
                # Sleek curved lower temple Devil Horn!
                h_sub = [
                    (mid + side * int(r * 0.76), mid - int(r * 0.56)),
                    (mid + side * int(r * 1.24), mid - int(r * 0.78)),
                    (mid + side * int(r * 1.38), mid - int(r * 0.94)),
                    (mid + side * int(r * 1.10), mid - int(r * 0.50)),
                    (mid + side * int(r * 0.84), mid - int(r * 0.36)),
                ]
                pygame.draw.polygon(horn_s, (16, 10, 22, 255), h_sub)
                pygame.draw.polygon(horn_s, (242, 34, 56, 238), h_sub, max(1, int(1.3 * sc)))
            img.blit(horn_s, (0, 0))

        # 6. CRISP ANIME EYES (Bright Emerald-Green in Normal; Blazing Ruby-Crimson Devil Eyes in Devil Union!)
        ey_m = mid - int(r * 0.12)
        ew = max(5, int(r * 0.28))
        eh = max(4, int(r * 0.23))
        for side_x in (mid - int(r * 0.30), mid + int(r * 0.36)):
            if dizzy:
                pygame.draw.circle(img, (248, 252, 255), (side_x, ey_m), eh)
                pygame.draw.circle(img, (24, 28, 36), (side_x, ey_m), eh, 1)
                pygame.draw.line(img, (24, 28, 36), (side_x - 3, ey_m - 3), (side_x + 3, ey_m + 3), 2)
                pygame.draw.line(img, (24, 28, 36), (side_x - 3, ey_m + 3), (side_x + 3, ey_m - 3), 2)
            elif blink:
                pygame.draw.arc(img, (20, 24, 34), (side_x - ew, ey_m - 3, ew * 2, 7), 0.1, math.pi - 0.1, 2)
            else:
                eye_rect = pygame.Rect(side_x - ew, ey_m - eh + (1 if squint > 0.25 else 0), ew * 2, max(4, eh * 2 - (2 if squint > 0.25 else 0)))
                ir_r = max(3, int(eh * 0.82))
                ix = side_x + 1
                if d_union:
                    # Subtle localized crimson ocular glow (clean, NEVER blurring his face!)
                    eg_s = pygame.Surface((ew * 3, eh * 3), pygame.SRCALPHA)
                    pygame.draw.circle(eg_s, (255, 24, 48, 86), (int(ew * 1.5), int(eh * 1.5)), int(ew * 1.18))
                    img.blit(eg_s, (int(side_x - ew * 1.5), int(ey_m - eh * 1.5)))
                    pygame.draw.ellipse(img, (18, 10, 18), eye_rect)
                    pygame.draw.circle(img, (186, 14, 32), (ix, ey_m), ir_r)
                    pygame.draw.circle(img, (255, 42, 64), (ix, ey_m + 1), max(2, int(ir_r * 0.72)))
                    # Fierce dark slit pupil + twin bright anime catchlights!
                    pygame.draw.line(img, (14, 6, 12), (ix, ey_m - max(1, int(ir_r * 0.52))), (ix, ey_m + max(1, int(ir_r * 0.52))), max(1, int(1.6 * sc)))
                    pygame.draw.circle(img, (255, 232, 236), (ix - max(1, ir_r // 2), ey_m - max(1, ir_r // 2)), max(1, ir_r // 3))
                    pygame.draw.arc(img, (14, 8, 16), eye_rect.inflate(1, 1), 0.12, math.pi - 0.12, max(2, int(2.0 * sc)))
                    pygame.draw.ellipse(img, (242, 34, 56), eye_rect, 1)
                else:
                    # Bright determined anime emerald-green Asta eyes!
                    pygame.draw.ellipse(img, (250, 254, 252), eye_rect)
                    pygame.draw.circle(img, (20, 124, 54), (ix, ey_m), ir_r)
                    pygame.draw.circle(img, (54, 224, 106), (ix, ey_m + 1), max(2, int(ir_r * 0.72)))
                    pygame.draw.circle(img, (18, 26, 20), (ix, ey_m), max(1, int(ir_r * 0.34)))
                    pygame.draw.circle(img, WHITE, (ix - max(1, ir_r // 2), ey_m - max(1, ir_r // 2)), max(1, ir_r // 3))
                    pygame.draw.circle(img, WHITE, (ix + max(1, ir_r // 3), ey_m + max(1, ir_r // 3)), 1)
                    pygame.draw.arc(img, (18, 20, 28), eye_rect.inflate(1, 1), 0.12, math.pi - 0.12, max(2, int(2.0 * sc)))
                    pygame.draw.ellipse(img, (24, 28, 36), eye_rect, 1)

        # Intense furrowed shonen / devil eyebrows
        brow_dip = int(3.2 * sc) if (d_union or war_cry or squint > 0.25) else int(2.0 * sc)
        b_col = (18, 12, 22) if d_union else (26, 28, 38)
        pygame.draw.line(img, b_col, (mid - int(r * 0.56), ey_m - eh - int(2.5 * sc)), (mid - int(r * 0.08), ey_m - eh + brow_dip), max(2, int(2.2 * sc)))
        pygame.draw.line(img, b_col, (mid + int(r * 0.64), ey_m - eh - int(2.5 * sc)), (mid + int(r * 0.14), ey_m - eh + brow_dip), max(2, int(2.2 * sc)))

        # Compact fierce Anti-Magic Knight beak
        _draw_two_part_beak(
            img,
            mid + max(2, int(r * 0.08)),
            mid + int(r * 0.16),
            max(10, int(r * 0.54)),
            max(7, int(r * 0.33)),
            top_col=(48, 36, 46) if d_union else (246, 186, 62),
            bot_col=(214, 28, 48) if d_union else (196, 132, 34),
            open_mouth=war_cry,
            outline=(242, 36, 58) if d_union else outline,
        )

        # 7. ANIMATED CHIBI LIEBE (Normal) OR PERIMETER BLACK-RED ANTI-MAGIC THUNDER (Devil Union!)
        if not d_union:
            ba = anim_t * 2.7
            lx_s = mid - int(r * 1.38) + math.sin(ba) * (7.2 * sc)
            ly_s = mid - int(r * 0.94) + math.sin(ba * 2.0) * (5.0 * sc)
            for di in range(1, 4):
                pa = ba - di * 0.28
                dx_s = mid - int(r * 1.38) + math.sin(pa) * (7.2 * sc)
                dy_s = mid - int(r * 0.94) + math.sin(pa * 2.0) * (5.0 * sc)
                dsz = max(8, int(round(10 * sc)))
                dust_s = pygame.Surface((dsz, dsz), pygame.SRCALPHA)
                pygame.draw.circle(dust_s, (242, 34, 56, max(0, 180 - di * 46)), (dsz // 2, dsz // 2), max(1, int(round((3 - di // 2) * sc))))
                img.blit(dust_s, (int(dx_s - dsz // 2), int(dy_s - dsz // 2)))
            _draw_liebe_devil(img, lx_s, ly_s, scale=0.96 * sc, anim_t=anim_t, alpha=255)
        else:
            if t_trans > 0.05:
                u_tr = max(0.0, min(1.0, t_trans / 0.88))
                sp_a = (1.0 - u_tr) * math.tau * 2.5
                sp_r = u_tr * (r * 1.90)
                _draw_liebe_devil(
                    img,
                    mid + math.cos(sp_a) * sp_r,
                    mid + math.sin(sp_a) * sp_r * 0.74,
                    scale=(0.68 + u_tr * 0.45) * sc,
                    anim_t=anim_t * 1.7,
                    alpha=int(255 * u_tr),
                )
            # CRACKLING PERIMETER BLACK-AND-RED ANTI-MAGIC THUNDER ARCING CLEANLY AROUND WINGS & HORNS!
            th_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
            _draw_anti_magic_lightning(th_s, mid, mid, r * 1.06, anim_t, count=6, scale=sc)
            img.blit(th_s, (0, 0))

    elif bird_key == "noelle":
        # LIMITED COLLAB #6: NOELLE SILVA (Cosmic Bird X Black Clover) — Authentic Anime & Manga Black Clover Designs!
        # normal (Black Bulls + Water Wand) | valkyrie (Valkyrie Dress + Ear-Wings + Lance)
        # undine (Saint Valkyrie Dress + Water Spirit Undine + Queen Crown) | leviathan (Dragon Form + Sea-God Horns & Scale Armor)
        n_form = str(st.get("noelle_form", "normal"))
        t_trans = float(st.get("noelle_transform", 0.0))
        sc = r / 22.0
        gp = 1.0 + math.sin(anim_t * (7.2 if n_form != "normal" else 4.8)) * (0.08 if n_form != "normal" else 0.05)

        # 1. FORM-SPECIFIC ROYAL WATER / SAINT UNDINE / SEA-GOD LEVIATHAN AURA & ROTATING MAGIC CIRCLE
        aura_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
        if n_form == "valkyrie":
            pygame.draw.circle(aura_s, (18, 114, 226, 56), (mid, mid), int(r * 2.08 * gp))
            pygame.draw.circle(aura_s, (78, 214, 255, 62), (mid, mid), int(r * 1.58 * gp))
            mc_r = int(r * 1.68 * gp)
            pygame.draw.circle(aura_s, (92, 224, 255, 192), (mid, mid), mc_r, max(2, int(2.0 * sc)))
            pygame.draw.circle(aura_s, (226, 250, 255, 132), (mid, mid), int(mc_r * 0.85), 1)
            for ri in range(8):
                ra = anim_t * 2.0 + ri * (math.tau / 8.0)
                p1 = (mid + math.cos(ra) * (mc_r * 0.83), mid + math.sin(ra) * (mc_r * 0.83))
                p2 = (mid + math.cos(ra) * (mc_r * 1.03), mid + math.sin(ra) * (mc_r * 1.03))
                pygame.draw.line(aura_s, (218, 248, 255, 188), p1, p2, max(1, int(1.6 * sc)))
        elif n_form == "undine":
            pygame.draw.circle(aura_s, (26, 206, 224, 62), (mid, mid), int(r * 2.16 * gp))
            pygame.draw.circle(aura_s, (112, 252, 246, 68), (mid, mid), int(r * 1.64 * gp))
            mc_r = int(r * 1.76 * gp)
            pygame.draw.circle(aura_s, (62, 246, 240, 202), (mid, mid), mc_r, max(2, int(2.2 * sc)))
            pygame.draw.circle(aura_s, (255, 234, 152, 182), (mid, mid), int(mc_r * 0.88), max(1, int(1.5 * sc)))
            for ri in range(6):
                ra = -anim_t * 1.7 + ri * (math.tau / 6.0)
                sx_r = mid + math.cos(ra) * mc_r
                sy_r = mid + math.sin(ra) * mc_r
                pygame.draw.circle(aura_s, (255, 242, 178, 238), (int(sx_r), int(sy_r)), max(2, int(2.8 * sc)))
                pygame.draw.circle(aura_s, WHITE, (int(sx_r), int(sy_r)), max(1, int(1.3 * sc)))
        elif n_form == "leviathan":
            pygame.draw.circle(aura_s, (8, 28, 96, 94), (mid, mid), int(r * 2.22 * gp))
            pygame.draw.circle(aura_s, (22, 132, 246, 72), (mid, mid), int(r * 1.74 * gp))
            pygame.draw.circle(aura_s, (255, 210, 72, 46), (mid, mid), int(r * 1.32 * gp))
            mc_r = int(r * 1.78 * gp)
            pygame.draw.circle(aura_s, (16, 76, 198, 212), (mid, mid), mc_r, max(3, int(2.8 * sc)))
            pygame.draw.circle(aura_s, (255, 214, 78, 202), (mid, mid), mc_r, max(1, int(1.5 * sc)))
            for rib in range(2):
                r_pts = []
                ph = anim_t * 6.6 + rib * math.pi
                for k in range(13):
                    u = k / 12.0
                    ang_w = ph + u * 2.6
                    rx = mid + math.cos(ang_w) * (r * (1.28 + u * 0.46))
                    ry = mid + int(r * (0.86 - u * 1.56)) + math.sin(ang_w * 2.0) * (3.6 * sc)
                    r_pts.append((rx, ry))
                pygame.draw.lines(aura_s, (24, 152, 255, 196), False, r_pts, max(3, int(3.6 * sc)))
                pygame.draw.lines(aura_s, (255, 224, 108, 184), False, r_pts, max(1, int(1.5 * sc)))
        else:
            pygame.draw.circle(aura_s, (36, 154, 242, 42), (mid, mid), int(r * 1.52 * gp))
            pygame.draw.circle(aura_s, (124, 226, 255, 38), (mid, mid), int(r * 1.22 * gp))
            for ri in range(4):
                ra = anim_t * 1.7 + ri * (math.tau / 4.0)
                pygame.draw.arc(
                    aura_s,
                    (118, 226, 255, 146),
                    (mid - int(r * 1.38), mid - int(r * 1.38), int(r * 2.76), int(r * 2.76)),
                    ra,
                    ra + 0.48,
                    max(1, int(1.7 * sc)),
                )
        img.blit(aura_s, (0, 0))

        # 2. CANONICAL FORM WINGS (Smooth Curved Feathered Water Valkyrie / Saint Undine Angel-Mermaid / Leviathan Sea-Dragon Fin-Wings!)
        wing_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
        wf = math.sin(anim_t * (9.8 if n_form == "leviathan" else 8.2)) * (6.4 * sc)
        if n_form == "valkyrie":
            # Graceful Arched Multi-Segment Feathered Liquid-Water Valkyrie Wings (4 curved translucent plumes per side + water mist!)
            for side in (-1.0, 1.0):
                reach = 1.08 if side < 0 else 0.96
                root = (mid + side * int(r * 0.34), mid + int(r * 0.06))
                for pi, (tip_x, tip_y, arch_y, width_f) in enumerate((
                    (2.48, -1.36, -0.58, 0.25),
                    (2.38, -0.68, -0.26, 0.23),
                    (2.14, -0.02, 0.02, 0.20),
                    (1.74, 0.54, 0.22, 0.17),
                )):
                    fl = wf * (1.08 - pi * 0.20)
                    tx_w = mid + side * (r * tip_x * reach)
                    ty_w = mid + (r * tip_y) + fl
                    cx_w = mid + side * (r * tip_x * 0.54 * reach)
                    cy_w = mid + (r * arch_y) + fl * 0.45
                    top_arc, bot_arc = [], []
                    for k in range(8):
                        f = k / 7.0
                        omf = 1.0 - f
                        bx = omf * omf * root[0] + 2.0 * omf * f * cx_w + f * f * tx_w
                        by = omf * omf * root[1] + 2.0 * omf * f * cy_w + f * f * ty_w
                        hw = r * width_f * math.sin(f * math.pi) * (1.15 - f * 0.35)
                        top_arc.append((bx, by - hw))
                        bot_arc.append((bx, by + hw * 0.85))
                    plume = top_arc + list(reversed(bot_arc))
                    pygame.draw.polygon(wing_s, (38, 172, 255, 148 + pi * 14), plume)
                    pygame.draw.polygon(wing_s, (168, 238, 255, 165), top_arc + [(tx_w, ty_w), (cx_w, cy_w)])
                    pygame.draw.polygon(wing_s, (226, 250, 255, 232), plume, max(1, int(1.5 * sc)))
                    pygame.draw.lines(wing_s, (244, 254, 255, 215), False, top_arc[:7], max(1, int(1.3 * sc)))
                    # Sparkling water droplet trailing off each crystal feather tip!
                    pygame.draw.circle(wing_s, (214, 248, 255, 210), (int(tx_w + side * 4 * sc), int(ty_w + 3 * sc)), max(1, int(2.2 * sc)))
        elif n_form == "undine":
            # Radiant Saint Stage Undine Translucent Angel-Mermaid Spirit Wings + Flowing Pearl-Gold Ribbons!
            for side in (-1.0, 1.0):
                reach = 1.10 if side < 0 else 0.98
                root = (mid + side * int(r * 0.32), mid + int(r * 0.04))
                for pi, (tip_x, tip_y, arch_y, width_f) in enumerate((
                    (2.58, -1.56, -0.78, 0.28),
                    (2.46, -0.82, -0.34, 0.24),
                    (2.16, -0.10, -0.02, 0.21),
                )):
                    fl = wf * (1.14 - pi * 0.22)
                    tx_w = mid + side * (r * tip_x * reach)
                    ty_w = mid + (r * tip_y) + fl
                    cx_w = mid + side * (r * tip_x * 0.56 * reach)
                    cy_w = mid + (r * arch_y) + fl * 0.48
                    top_arc, bot_arc = [], []
                    for k in range(8):
                        f = k / 7.0
                        omf = 1.0 - f
                        bx = omf * omf * root[0] + 2.0 * omf * f * cx_w + f * f * tx_w
                        by = omf * omf * root[1] + 2.0 * omf * f * cy_w + f * f * ty_w
                        hw = r * width_f * math.sin(f * math.pi)
                        top_arc.append((bx, by - hw))
                        bot_arc.append((bx, by + hw * 0.85))
                    plume = top_arc + list(reversed(bot_arc))
                    pygame.draw.polygon(wing_s, (40, 236, 236, 156 + pi * 14), plume)
                    pygame.draw.polygon(wing_s, (226, 255, 254, 238), plume, max(1, int(1.6 * sc)))
                    pygame.draw.lines(wing_s, (255, 242, 174, 212), False, top_arc[:7], max(1, int(1.4 * sc)))
                # Lower sinuous mermaid-fin spirit wingtails trimmed in pearl-gold!
                lower_u = [
                    (mid + side * int(r * 0.40 * reach), mid + int(r * 0.20)),
                    (mid + side * int(r * 1.46 * reach), mid + int(r * 0.26) - wf * 0.28),
                    (mid + side * int(r * 2.08 * reach), mid + int(r * 0.86) - wf * 0.52),
                    (mid + side * int(r * 1.54 * reach), mid + int(r * 1.02) - wf * 0.36),
                    (mid + side * int(r * 1.04 * reach), mid + int(r * 0.72) - wf * 0.20),
                ]
                pygame.draw.polygon(wing_s, (88, 250, 246, 158), lower_u)
                pygame.draw.polygon(wing_s, (255, 236, 152, 232), lower_u, max(1, int(1.7 * sc)))
            # Radiant Floating Saint-Stage Halo Ring behind Undine Noelle's Crown!
            halo_y = mid - int(r * 1.58) + int(math.sin(anim_t * 5.0) * 2.2 * sc)
            pygame.draw.ellipse(wing_s, (255, 238, 154, 238), (mid - int(r * 0.96), halo_y - int(r * 0.20), int(r * 1.92), int(r * 0.40)), max(2, int(2.2 * sc)))
            pygame.draw.ellipse(wing_s, (162, 255, 252, 215), (mid - int(r * 0.78), halo_y - int(r * 0.14), int(r * 1.56), int(r * 0.28)), 1)
        elif n_form == "leviathan":
            # Colossal Sea-God Leviathan Curved 4-Ribbed Dragon Fin-Wings with Electric-Cyan Membranes & Gold Spines!
            for side in (-1.0, 1.0):
                reach = 1.10 if side < 0 else 0.96
                root = (mid + side * int(r * 0.34), mid + int(r * 0.06))
                dr_w = [
                    root,
                    (mid + side * int(r * 0.98 * reach), mid - int(r * 1.08) + wf * 0.48),
                    (mid + side * int(r * 1.82 * reach), mid - int(r * 1.72) + wf * 0.90),
                    (mid + side * int(r * 2.62 * reach), mid - int(r * 1.50) + wf * 1.18),
                    (mid + side * int(r * 2.22 * reach), mid - int(r * 0.78) + wf * 0.84),
                    (mid + side * int(r * 2.52 * reach), mid - int(r * 0.24) + wf * 0.62),
                    (mid + side * int(r * 1.92 * reach), mid + int(r * 0.10) + wf * 0.38),
                    (mid + side * int(r * 2.16 * reach), mid + int(r * 0.64) + wf * 0.26),
                    (mid + side * int(r * 1.32 * reach), mid + int(r * 0.52)),
                    (mid + side * int(r * 0.48 * reach), mid + int(r * 0.42)),
                ]
                pygame.draw.polygon(wing_s, (12, 54, 174, 224), dr_w)
                # Luminous inner translucent electric-cyan aquatic membrane sheen
                pygame.draw.polygon(wing_s, (42, 206, 255, 165), [root, dr_w[2], dr_w[4], dr_w[6], dr_w[8]])
                pygame.draw.polygon(wing_s, (162, 246, 255, 118), [root, dr_w[1], dr_w[3], dr_w[5], dr_w[7]])
                pygame.draw.polygon(wing_s, (255, 214, 76, 245), dr_w, max(2, int(2.2 * sc)))
                for tip_i in (3, 5, 7):
                    pygame.draw.line(wing_s, (255, 228, 114, 238), root, dr_w[tip_i], max(1, int(1.9 * sc)))
        img.blit(wing_s, (0, 0))

        # 3. ICONIC BLACK CLOVER SILKY CURVED SILVER-WHITE TWIN-TAILS (Smooth Flowing Tapered Anime Strands!)
        tw_sw = math.sin(anim_t * 5.8) * (4.2 * sc)
        tw_sw2 = math.cos(anim_t * 5.5) * (3.6 * sc)
        hair_main = (238, 242, 252) if n_form != "leviathan" else (222, 236, 254)
        hair_shad = (182, 190, 222) if n_form != "leviathan" else (118, 158, 222)
        hair_out = (54, 64, 96) if n_form != "leviathan" else (18, 42, 106)
        hair_tip_glow = (78, 248, 244) if n_form == "undine" else ((48, 196, 255) if n_form == "leviathan" else None)

        for side, sw_v in ((-1.0, tw_sw), (1.0, tw_sw2)):
            tie_x = mid + side * int(r * 0.86)
            tie_y = mid - int(r * 0.56)
            tail_l = (1.88 if n_form != "normal" else 1.56) * r
            # Smooth 12-sample curved silky anime twin-tail polygon tapering into an elegant pointed tip!
            outer_c, inner_c = [], []
            for k in range(11):
                f = k / 10.0
                # Graceful S-curve sweeping outward from temple tie then cascading down!
                cx_t = tie_x + side * (r * (0.24 + 0.68 * math.sin(f * math.pi * 0.72) + 0.14 * f)) + sw_v * (f * f)
                cy_t = tie_y + tail_l * (f ** 1.12)
                hw_t = r * (0.28 * math.sin(min(1.0, f * 1.12) * math.pi * 0.88) + 0.12 * (1.0 - f)) * (1.0 - f * 0.88)
                outer_c.append((cx_t + side * hw_t, cy_t - hw_t * 0.25))
                inner_c.append((cx_t - side * hw_t, cy_t + hw_t * 0.20))
            tip_pt = (tie_x + side * (r * 0.76) + sw_v * 1.15, tie_y + tail_l * 1.06)
            tail_poly = outer_c + [tip_pt] + list(reversed(inner_c))
            pygame.draw.polygon(img, hair_shad, [(px + side * 1, py + 2) for px, py in tail_poly])
            pygame.draw.polygon(img, hair_main, tail_poly)
            # Elemental glowing hair tips in Spirit Dive Undine & Leviathan!
            if hair_tip_glow is not None:
                tip_sub = outer_c[6:] + [tip_pt] + list(reversed(inner_c[6:]))
                pygame.draw.polygon(img, hair_tip_glow, tip_sub)
            # Soft silky anime hair strand crease line along each twin-tail
            pygame.draw.lines(img, hair_shad, False, outer_c[2:8], max(1, int(1.2 * sc)))
            pygame.draw.polygon(img, hair_out, tail_poly, max(1, int(1.6 * sc)))

            # Iconic Black Clover Twin-Tail Bow Ribbon / Form Ornament!
            if n_form == "normal":
                # Classic anime dark royal-purple/indigo silk bow ribbons with crimson-gold knot!
                bow_c, knot_c = (44, 34, 96), (222, 58, 92)
                for b_ang in (-0.45, 0.45):
                    bp = [
                        (tie_x, tie_y),
                        (tie_x + side * int(r * 0.34), tie_y + int(r * (b_ang - 0.14))),
                        (tie_x + side * int(r * 0.26), tie_y + int(r * (b_ang + 0.16))),
                    ]
                    pygame.draw.polygon(img, bow_c, bp)
                    pygame.draw.polygon(img, GOLD, bp, 1)
                pygame.draw.circle(img, knot_c, (int(tie_x), int(tie_y)), max(3, int(3.8 * sc)))
                pygame.draw.circle(img, GOLD, (int(tie_x), int(tie_y)), max(3, int(3.8 * sc)), 1)
            elif n_form == "valkyrie":
                # Translucent aqua-crystal Valkyrie wing-clasp
                pygame.draw.circle(img, (72, 212, 255), (int(tie_x), int(tie_y)), max(3, int(4.2 * sc)))
                pygame.draw.circle(img, WHITE, (int(tie_x), int(tie_y)), max(3, int(4.2 * sc)), max(1, int(1.4 * sc)))
            elif n_form == "undine":
                pygame.draw.circle(img, (56, 248, 240), (int(tie_x), int(tie_y)), max(3, int(4.4 * sc)))
                pygame.draw.circle(img, (255, 236, 148), (int(tie_x), int(tie_y)), max(3, int(4.4 * sc)), max(1, int(1.5 * sc)))
            else:
                pygame.draw.circle(img, (18, 74, 192), (int(tie_x), int(tie_y)), max(3, int(4.4 * sc)))
                pygame.draw.circle(img, (255, 214, 76), (int(tie_x), int(tie_y)), max(3, int(4.4 * sc)), max(1, int(1.5 * sc)))

        # 4. ICONIC NORMAL WATER WAND OR VALKYRIE CRYSTAL LANCE AT FLANK!
        if n_form == "normal":
            # Noelle's iconic silver-azure curled Water Control Wand hovering diagonally on the right!
            wb = math.sin(anim_t * 5.2) * (2.6 * sc)
            wx0, wy0 = mid + int(r * 1.18), mid + int(r * 0.72 + wb)
            wx1, wy1 = mid + int(r * 1.62), mid - int(r * 0.68 + wb)
            pygame.draw.line(img, (58, 92, 152), (wx0, wy0), (wx1, wy1), max(3, int(3.4 * sc)))
            pygame.draw.line(img, (226, 242, 255), (wx0, wy0), (wx1, wy1), max(1, int(1.5 * sc)))
            # Curled silver crescent & glowing azure water-orb wand tip!
            pygame.draw.circle(img, (68, 206, 255), (wx1, wy1), max(3, int(4.6 * sc)))
            pygame.draw.circle(img, WHITE, (wx1, wy1), max(2, int(2.2 * sc)))
            pygame.draw.arc(img, (232, 244, 255), (wx1 - int(6 * sc), wy1 - int(6 * sc), int(12 * sc), int(12 * sc)), 0.3, math.pi + 1.2, max(1, int(1.6 * sc)))
        elif n_form == "valkyrie":
            # Translucent gleaming Water Valkyrie Lance poised diagonally beside Valkyrie Noelle!
            lb = math.sin(anim_t * 6.0) * (2.4 * sc)
            lx0, ly0 = mid + int(r * 1.06), mid + int(r * 0.94 + lb)
            lx1, ly1 = mid + int(r * 1.78), mid - int(r * 0.98 + lb)
            pygame.draw.line(img, (52, 188, 255), (lx0, ly0), (lx1, ly1), max(3, int(3.8 * sc)))
            pygame.draw.line(img, (232, 252, 255), (lx0, ly0), (lx1, ly1), max(1, int(1.6 * sc)))
            # Spearhead diamond crystal tip!
            da = math.atan2(ly1 - ly0, lx1 - lx0)
            dca, dsa = math.cos(da), math.sin(da)
            dpx, dpy = -dsa, dca
            sp = [
                (lx1 + dca * 9.0 * sc, ly1 + dsa * 9.0 * sc),
                (lx1 - dca * 5.0 * sc + dpx * 5.2 * sc, ly1 - dsa * 5.0 * sc + dpy * 5.2 * sc),
                (lx1 - dca * 10.0 * sc, ly1 - dsa * 10.0 * sc),
                (lx1 - dca * 5.0 * sc - dpx * 5.2 * sc, ly1 - dsa * 5.0 * sc - dpy * 5.2 * sc),
            ]
            pygame.draw.polygon(img, (158, 240, 255), sp)
            pygame.draw.polygon(img, WHITE, sp, 1)

        # 5. ROUND PORCELAIN ANIME FACE + CIRCULAR-CLIPPED CANONICAL BLACK CLOVER OUTFIT / ARMOR!
        face_skin = (255, 236, 224)
        face_shade = (238, 206, 190)
        shaded_body(face_skin, face_shade)

        # Render outfit/armor cleanly clipped inside her round body silhouette (ZERO boxy corners!)
        out_sz = r * 2 + 6
        oc = out_sz // 2
        out_s = pygame.Surface((out_sz, out_sz), pygame.SRCALPHA)
        mask_s = pygame.Surface((out_sz, out_sz), pygame.SRCALPHA)
        pygame.draw.circle(mask_s, (255, 255, 255, 255), (oc, oc), r)

        if n_form == "normal":
            # Iconic Black Bulls Dark-Obsidian Robe + Crimson Lining + Gold Trim + White Royal Silva High Collar!
            pygame.draw.rect(out_s, (238, 244, 254, 255), (0, oc + int(r * 0.34), out_sz, out_sz))
            # Black Bulls Cape halves draped cleanly over both shoulders
            left_cape = [(0, oc + int(r * 0.28)), (oc - int(r * 0.24), oc + int(r * 0.42)), (oc - int(r * 0.14), oc + r + 2), (0, oc + r + 2)]
            right_cape = [(out_sz, oc + int(r * 0.28)), (oc + int(r * 0.24), oc + int(r * 0.42)), (oc + int(r * 0.14), oc + r + 2), (out_sz, oc + r + 2)]
            pygame.draw.polygon(out_s, (24, 24, 38, 255), left_cape)
            pygame.draw.polygon(out_s, (24, 24, 38, 255), right_cape)
            # Crimson inner lining flash & Royal Gold trim along the Black Bulls cape!
            pygame.draw.line(out_s, (198, 42, 62, 255), (oc - int(r * 0.22), oc + int(r * 0.44)), (oc - int(r * 0.12), oc + r), max(2, int(2.2 * sc)))
            pygame.draw.line(out_s, (198, 42, 62, 255), (oc + int(r * 0.22), oc + int(r * 0.44)), (oc + int(r * 0.12), oc + r), max(2, int(2.2 * sc)))
            pygame.draw.line(out_s, (*GOLD, 255), (0, oc + int(r * 0.30)), (oc - int(r * 0.24), oc + int(r * 0.44)), max(2, int(2.2 * sc)))
            pygame.draw.line(out_s, (*GOLD, 255), (out_sz, oc + int(r * 0.30)), (oc + int(r * 0.24), oc + int(r * 0.44)), max(2, int(2.2 * sc)))
            # Royal Silva sapphire brooch & gold ribbon clasp at collar center
            pygame.draw.circle(out_s, (56, 194, 255, 255), (oc, oc + int(r * 0.56)), max(3, int(3.8 * sc)))
            pygame.draw.circle(out_s, (*GOLD, 255), (oc, oc + int(r * 0.56)), max(3, int(3.8 * sc)), 1)
        elif n_form == "valkyrie":
            # Canonical Anime VALKYRIE DRESS: Translucent shimmering pale-aqua & crystal-sapphire liquid armor!
            pygame.draw.rect(out_s, (46, 174, 252, 232), (0, oc + int(r * 0.40), out_sz, out_sz))
            # Sculpted V-shaped crystalline ice-white Valkyrie corseted breastplate!
            v_plate = [(oc - int(r * 0.72), oc + int(r * 0.38)), (oc, oc + int(r * 0.54)), (oc + int(r * 0.72), oc + int(r * 0.38)), (oc + int(r * 0.54), oc + r + 2), (oc - int(r * 0.54), oc + r + 2)]
            pygame.draw.polygon(out_s, (168, 238, 255, 245), v_plate)
            pygame.draw.polygon(out_s, (242, 254, 255, 255), v_plate, max(2, int(1.8 * sc)))
            # Radiant teardrop aqua jewel at breastplate heart
            pygame.draw.polygon(out_s, (42, 162, 252, 255), [(oc, oc + int(r * 0.56)), (oc + int(r * 0.14), oc + int(r * 0.74)), (oc, oc + int(r * 0.90)), (oc - int(r * 0.14), oc + int(r * 0.74))])
            pygame.draw.circle(out_s, WHITE, (oc, oc + int(r * 0.70)), max(1, int(1.6 * sc)))
        elif n_form == "undine":
            # Canonical Spade-Arc SAINT VALKYRIE DRESS (Undine): Diamond-aqua liquid armor w/ golden-pearl filigree!
            pygame.draw.rect(out_s, (42, 224, 228, 236), (0, oc + int(r * 0.40), out_sz, out_sz))
            u_plate = [(oc - int(r * 0.74), oc + int(r * 0.38)), (oc, oc + int(r * 0.52)), (oc + int(r * 0.74), oc + int(r * 0.38)), (oc + int(r * 0.52), oc + r + 2), (oc - int(r * 0.52), oc + r + 2)]
            pygame.draw.polygon(out_s, (206, 254, 252, 245), u_plate)
            pygame.draw.polygon(out_s, (255, 234, 146, 255), u_plate, max(2, int(2.0 * sc)))
            pygame.draw.circle(out_s, (255, 244, 184, 255), (oc, oc + int(r * 0.72)), max(3, int(4.4 * sc)))
            pygame.draw.circle(out_s, (54, 244, 240, 255), (oc, oc + int(r * 0.72)), max(2, int(2.6 * sc)))
        else:
            # Canonical Final-Arc DRAGON FORM (Leviathan): Midnight-sapphire overlapping dragon-scale armor + Sea-God Gold!
            pygame.draw.rect(out_s, (14, 52, 148, 255), (0, oc + int(r * 0.38), out_sz, out_sz))
            # Overlapping draconic V-scale armor plates with glowing aqua-cyan veins!
            for row_s in range(2):
                sy_sc = oc + int(r * (0.46 + row_s * 0.24))
                sc_poly = [(oc - int(r * 0.82), sy_sc), (oc, sy_sc + int(r * 0.22)), (oc + int(r * 0.82), sy_sc), (oc + int(r * 0.72), sy_sc + int(r * 0.16)), (oc, sy_sc + int(r * 0.36)), (oc - int(r * 0.72), sy_sc + int(r * 0.16))]
                pygame.draw.polygon(out_s, (34, 164, 246, 236), sc_poly)
                pygame.draw.lines(out_s, (255, 214, 76, 255), False, sc_poly[:3], max(2, int(1.8 * sc)))
            # Glowing Sea-God Dragon Diamond Core
            pygame.draw.polygon(out_s, (255, 222, 92, 255), [(oc, oc + int(r * 0.48)), (oc + int(r * 0.18), oc + int(r * 0.72)), (oc, oc + int(r * 0.94)), (oc - int(r * 0.18), oc + int(r * 0.72))])
            pygame.draw.circle(out_s, (132, 246, 255, 255), (oc, oc + int(r * 0.72)), max(2, int(2.8 * sc)))

        out_s.blit(mask_s, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        img.blit(out_s, (mid - oc, mid - oc))
        # Crisp body outline re-drawn cleanly over the armor edge
        out_col = (18, 54, 138) if n_form == "leviathan" else ((28, 128, 162) if n_form in ("valkyrie", "undine") else (38, 42, 62))
        pygame.draw.circle(img, out_col, (mid, mid), r, max(2, int(1.8 * sc)))

        # 6. EXPRESSIVE ANIME NOELLE EYES (Large Luminous Rosy-Magenta -> Saint Aqua -> Sea-God Cyan-Gold!)
        ey_m = mid - int(r * 0.04)
        ew = max(5, int(r * 0.28))
        eh = max(5, int(r * 0.29))
        for side_i, side_x in enumerate((mid - int(r * 0.33), mid + int(r * 0.36))):
            side_dir = -1.0 if side_i == 0 else 1.0
            if dizzy:
                pygame.draw.circle(img, (248, 252, 255), (side_x, ey_m), eh)
                pygame.draw.circle(img, (34, 38, 52), (side_x, ey_m), eh, 1)
                pygame.draw.line(img, (34, 38, 52), (side_x - 3, ey_m - 3), (side_x + 3, ey_m + 3), 2)
                pygame.draw.line(img, (34, 38, 52), (side_x - 3, ey_m + 3), (side_x + 3, ey_m - 3), 2)
            elif blink:
                pygame.draw.arc(img, (44, 34, 58), (side_x - ew, ey_m - 3, ew * 2, 7), 0.1, math.pi - 0.1, 2)
            else:
                eye_rect = pygame.Rect(side_x - ew, ey_m - eh + (1 if squint > 0.25 else 0), ew * 2, max(5, eh * 2 - (2 if squint > 0.25 else 0)))
                ir_r = max(4, int(eh * 0.84))
                ix = side_x + (1 if side_i == 0 else -1)
                if n_form == "leviathan":
                    pygame.draw.ellipse(img, (236, 252, 255), eye_rect)
                    pygame.draw.circle(img, (16, 118, 224), (ix, ey_m), ir_r)
                    pygame.draw.circle(img, (68, 242, 255), (ix, ey_m + 1), max(2, int(ir_r * 0.74)))
                    pygame.draw.circle(img, (255, 226, 94), (ix, ey_m), max(2, int(ir_r * 0.40)))
                    pygame.draw.circle(img, WHITE, (ix - max(1, ir_r // 2), ey_m - max(1, ir_r // 2)), max(1, ir_r // 3))
                    lash_c = (14, 34, 82)
                elif n_form == "undine":
                    pygame.draw.ellipse(img, (250, 254, 255), eye_rect)
                    pygame.draw.circle(img, (24, 152, 214), (ix, ey_m), ir_r)
                    pygame.draw.circle(img, (98, 248, 246), (ix, ey_m + 1), max(2, int(ir_r * 0.76)))
                    pygame.draw.circle(img, (24, 62, 108), (ix, ey_m), max(1, int(ir_r * 0.34)))
                    pygame.draw.circle(img, (255, 244, 178), (ix + max(1, ir_r // 3), ey_m + max(1, ir_r // 3)), max(1, ir_r // 4))
                    pygame.draw.circle(img, WHITE, (ix - max(1, ir_r // 2), ey_m - max(1, ir_r // 2)), max(1, ir_r // 3))
                    lash_c = (28, 48, 78)
                else:
                    # Iconic Black Clover Anime Rosy-Magenta / Violet-Rose Silva Eyes!
                    pygame.draw.ellipse(img, (254, 252, 255), eye_rect)
                    pygame.draw.circle(img, (178, 44, 124), (ix, ey_m), ir_r)
                    pygame.draw.circle(img, (242, 114, 194), (ix, ey_m + 1), max(2, int(ir_r * 0.76)))
                    pygame.draw.circle(img, (255, 198, 232), (ix, ey_m + max(1, ir_r // 2)), max(1, int(ir_r * 0.34)))
                    pygame.draw.circle(img, (68, 18, 54), (ix, ey_m), max(1, int(ir_r * 0.34)))
                    pygame.draw.circle(img, WHITE, (ix - max(1, ir_r // 2), ey_m - max(1, ir_r // 2)), max(2, ir_r // 3))
                    pygame.draw.circle(img, WHITE, (ix + max(1, ir_r // 3), ey_m + max(1, ir_r // 3)), 1)
                    lash_c = (46, 24, 52)
                # Sweeping curved anime upper eyelashes with cute winged outer corner!
                pygame.draw.arc(img, lash_c, eye_rect.inflate(2, 2), 0.14, math.pi - 0.14, max(2, int(2.4 * sc)))
                pygame.draw.line(
                    img,
                    lash_c,
                    (side_x + side_dir * (ew - 1), ey_m - eh + 2),
                    (side_x + side_dir * (ew + int(3.0 * sc)), ey_m - eh - int(1.2 * sc)),
                    max(2, int(1.8 * sc)),
                )
                pygame.draw.ellipse(img, (48, 44, 66), eye_rect, 1)

        # Warm anime rose cheek blush + sleek Leviathan Spirit Dive cheek markings!
        bl_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
        pygame.draw.ellipse(bl_s, (255, 138, 174, 96), (mid - int(r * 0.62), ey_m + eh - 1, int(r * 0.32), max(3, int(r * 0.16))))
        pygame.draw.ellipse(bl_s, (255, 138, 174, 96), (mid + int(r * 0.32), ey_m + eh - 1, int(r * 0.32), max(3, int(r * 0.16))))
        if n_form == "leviathan":
            # Sleek Sapphire-Cyan Spirit Dive draconic cheek markings under both temples!
            for side in (-1.0, 1.0):
                mk = [(mid + side * int(r * 0.66), ey_m + int(r * 0.16)), (mid + side * int(r * 0.44), ey_m + int(r * 0.30)), (mid + side * int(r * 0.56), ey_m + int(r * 0.34))]
                pygame.draw.polygon(bl_s, (42, 212, 255, 224), mk)
        img.blit(bl_s, (0, 0))

        # Delicate confident royal anime eyebrows
        brow_dip = int(2.4 * sc) if (n_form == "leviathan" or war_cry) else int(1.1 * sc)
        pygame.draw.line(img, (124, 132, 162), (mid - int(r * 0.56), ey_m - eh - int(2.4 * sc)), (mid - int(r * 0.10), ey_m - eh + brow_dip), max(2, int(1.8 * sc)))
        pygame.draw.line(img, (124, 132, 162), (mid + int(r * 0.62), ey_m - eh - int(2.4 * sc)), (mid + int(r * 0.14), ey_m - eh + brow_dip), max(2, int(1.8 * sc)))

        # Sleek compact golden-ivory Cosmic Bird beak tucked gracefully below eyes
        _draw_two_part_beak(
            img,
            mid + max(1, int(r * 0.04)),
            mid + int(r * 0.22),
            max(8, int(r * 0.40)),
            max(5, int(r * 0.24)),
            top_col=(255, 216, 102) if n_form != "leviathan" else (255, 224, 108),
            bot_col=(218, 152, 54) if n_form != "leviathan" else (58, 198, 255),
            open_mouth=war_cry,
            outline=(48, 46, 68),
        )

        # 7. ICONIC ANIME SILVER HAIR CROWN, LAYERED WISPY BANGS & FACE-FRAMING SIDELOCKS!
        hb = math.sin(anim_t * 5.8) * (1.6 * sc)
        # Sleek cheek-framing silver sidelocks curving smoothly along both sides of Noelle's face!
        for side in (-1.0, 1.0):
            sl = [
                (mid + side * int(r * 0.96), mid - int(r * 0.34)),
                (mid + side * int(r * 1.02), mid + int(r * 0.12)),
                (mid + side * int(r * 0.84), mid + int(r * 0.54)),
                (mid + side * int(r * 0.68), mid + int(r * 0.30)),
                (mid + side * int(r * 0.78), mid - int(r * 0.18)),
            ]
            pygame.draw.polygon(img, hair_main, sl)
            pygame.draw.polygon(img, hair_out, sl, max(1, int(1.4 * sc)))
        # Lush layered anime silver bangs framing forehead cleanly ABOVE her eyes!
        top_hair = [
            (mid - int(r * 1.00), mid - int(r * 0.16)),
            (mid - int(r * 0.94), mid - int(r * 0.78)),
            (mid - int(r * 0.50), mid - int(r * 1.12)),
            (mid, mid - int(r * 1.18) + hb * 0.35),
            (mid + int(r * 0.50), mid - int(r * 1.10)),
            (mid + int(r * 0.94), mid - int(r * 0.76)),
            (mid + int(r * 1.00), mid - int(r * 0.16)),
            (mid + int(r * 0.74), mid - int(r * 0.42)),
            (mid + int(r * 0.52), mid - int(r * 0.28)),
            (mid + int(r * 0.32), mid - int(r * 0.54)),
            (mid + int(r * 0.10), mid - int(r * 0.26)),
            (mid - int(r * 0.12), mid - int(r * 0.56)),
            (mid - int(r * 0.36), mid - int(r * 0.28)),
            (mid - int(r * 0.62), mid - int(r * 0.44)),
        ]
        pygame.draw.polygon(img, hair_main, top_hair)
        pygame.draw.polygon(img, hair_out, top_hair, max(1, int(1.6 * sc)))
        # Silky white anime hair sheen halo across bangs
        pygame.draw.arc(img, WHITE, (mid - int(r * 0.68), mid - int(r * 1.02), int(r * 1.36), int(r * 0.52)), 0.32, math.pi - 0.32, max(2, int(2.2 * sc)))

        # 8. CANONICAL FORM HEADPIECES (Valkyrie Winged Ear-Crests / Undine Water-Queen Crown / Leviathan Curved Sea-Dragon Horns!)
        if n_form == "valkyrie":
            # Canonical Black Clover VALKYRIE DRESS: Slender silver-cyan circlet + swept translucent winged ear-crests!
            pygame.draw.arc(img, (168, 240, 255), (mid - int(r * 0.88), mid - int(r * 1.02), int(r * 1.76), int(r * 0.56)), 0.25, math.pi - 0.25, max(2, int(2.2 * sc)))
            for side in (-1.0, 1.0):
                ear_w = [
                    (mid + side * int(r * 0.62), mid - int(r * 0.74)),
                    (mid + side * int(r * 1.36), mid - int(r * 1.28) + hb),
                    (mid + side * int(r * 1.48), mid - int(r * 0.96) + hb * 0.7),
                    (mid + side * int(r * 1.18), mid - int(r * 0.82) + hb * 0.4),
                    (mid + side * int(r * 1.28), mid - int(r * 0.60)),
                    (mid + side * int(r * 0.76), mid - int(r * 0.56)),
                ]
                pygame.draw.polygon(img, (76, 214, 255), ear_w)
                pygame.draw.polygon(img, WHITE, ear_w, max(1, int(1.5 * sc)))
            pygame.draw.polygon(img, (232, 252, 255), [(mid, mid - int(r * 1.06)), (mid + int(r * 0.14), mid - int(r * 0.82)), (mid, mid - int(r * 0.66)), (mid - int(r * 0.14), mid - int(r * 0.82))])
        elif n_form == "undine":
            # Canonical SAINT VALKYRIE DRESS (Undine): Sculpted Translucent Aqua-Pearl Water-Queen Crown + Winged Tiara Fins!
            u_crown = [
                (mid - int(r * 0.78), mid - int(r * 0.82)),
                (mid - int(r * 1.04), mid - int(r * 1.44) + hb),
                (mid - int(r * 0.46), mid - int(r * 1.08)),
                (mid - int(r * 0.26), mid - int(r * 1.48) + hb * 0.7),
                (mid, mid - int(r * 1.72) + hb),
                (mid + int(r * 0.26), mid - int(r * 1.48) + hb * 0.7),
                (mid + int(r * 0.46), mid - int(r * 1.08)),
                (mid + int(r * 1.04), mid - int(r * 1.44) + hb),
                (mid + int(r * 0.78), mid - int(r * 0.82)),
            ]
            pygame.draw.polygon(img, (68, 248, 244), u_crown)
            pygame.draw.polygon(img, (226, 255, 254), [(mid - int(r * 0.34), mid - int(r * 0.90)), (mid, mid - int(r * 1.62) + hb), (mid + int(r * 0.34), mid - int(r * 0.90))])
            pygame.draw.polygon(img, (255, 236, 152), u_crown, max(2, int(1.9 * sc)))
            # Radiant Royal Blue-Aqua Teardrop Center Jewel!
            pygame.draw.polygon(img, (32, 148, 252), [(mid, mid - int(r * 1.30)), (mid + int(r * 0.16), mid - int(r * 1.04)), (mid, mid - int(r * 0.86)), (mid - int(r * 0.16), mid - int(r * 1.04))])
            pygame.draw.circle(img, WHITE, (mid, mid - int(r * 1.08)), max(1, int(1.6 * sc)))
        elif n_form == "leviathan":
            # Canonical DRAGON FORM (Leviathan): Twin Bold Curved Sea-Dragon Horns + Gilded Draconic Diadem!
            for side in (-1.0, 1.0):
                d_horn = [
                    (mid + side * int(r * 0.36), mid - int(r * 0.86)),
                    (mid + side * int(r * 0.72), mid - int(r * 1.38) + hb * 0.4),
                    (mid + side * int(r * 1.24), mid - int(r * 1.90) + hb),
                    (mid + side * int(r * 1.40), mid - int(r * 1.56) + hb * 0.8),
                    (mid + side * int(r * 0.94), mid - int(r * 1.08)),
                    (mid + side * int(r * 0.56), mid - int(r * 0.74)),
                ]
                pygame.draw.polygon(img, (16, 64, 184), d_horn)
                pygame.draw.polygon(img, (68, 234, 255), [d_horn[1], d_horn[2], d_horn[3], d_horn[4]])
                pygame.draw.polygon(img, (255, 216, 78), d_horn, max(1, int(1.7 * sc)))
            # Gilded Draconic Forehead Diadem Crest
            diadem = [
                (mid - int(r * 0.66), mid - int(r * 0.78)),
                (mid - int(r * 0.24), mid - int(r * 0.96)),
                (mid, mid - int(r * 1.28)),
                (mid + int(r * 0.24), mid - int(r * 0.96)),
                (mid + int(r * 0.66), mid - int(r * 0.78)),
                (mid, mid - int(r * 0.68)),
            ]
            pygame.draw.polygon(img, (255, 214, 76), diadem)
            pygame.draw.circle(img, (96, 246, 255), (mid, mid - int(r * 0.92)), max(2, int(2.8 * sc)))

        # 9. FLOATING WATER SPIRIT UNDINE / ORBITING WATER MOTES / LEVIATHAN PERIMETER SEA-LIGHTNING!
        acc_s = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
        if n_form == "undine":
            # Translucent Water Spirit UNDINE floating harmoniously beside Noelle (or spiraling in on transform)!
            ua = anim_t * 2.5
            ux_s = mid - int(r * 1.46) + math.sin(ua) * (6.0 * sc)
            uy_s = mid - int(r * 0.96) + math.sin(ua * 2.0) * (4.4 * sc)
            _draw_undine_spirit(acc_s, ux_s, uy_s, scale=0.84 * sc, anim_t=anim_t, alpha=240)
            for bi in range(3):
                ba = anim_t * 2.3 + bi * (math.tau / 3.0)
                bx_u = mid + math.cos(ba) * (r * 1.56)
                by_u = mid + math.sin(ba) * (r * 1.14)
                br_u = max(3, int(round((4.5 + (bi % 2) * 1.4) * sc)))
                pygame.draw.circle(acc_s, (108, 252, 246, 112), (int(bx_u), int(by_u)), br_u)
                pygame.draw.circle(acc_s, (226, 255, 255, 238), (int(bx_u), int(by_u)), br_u, 1)
                pygame.draw.circle(acc_s, WHITE, (int(bx_u - br_u * 0.32), int(by_u - br_u * 0.32)), max(1, br_u // 3))
        elif n_form == "valkyrie":
            for oi in range(3):
                oa = anim_t * 3.2 + oi * (math.tau / 3.0)
                ox = mid + math.cos(oa) * (r * 1.50)
                oy = mid + math.sin(oa) * (r * 1.06)
                pygame.draw.polygon(acc_s, (168, 242, 255, 232), [(ox, oy - 5.5 * sc), (ox + 3.2 * sc, oy), (ox, oy + 5.5 * sc), (ox - 3.2 * sc, oy)])
                pygame.draw.circle(acc_s, WHITE, (int(ox), int(oy)), max(1, int(1.6 * sc)))
        elif n_form == "leviathan":
            _draw_noelle_sea_lightning(acc_s, mid, mid, r * 1.08, anim_t, count=5, scale=sc)
        else:
            for wi in range(3):
                wa = anim_t * 2.7 + wi * (math.tau / 3.0)
                wx = mid + math.cos(wa) * (r * 1.38)
                wy = mid + math.sin(wa) * (r * 0.98)
                pygame.draw.circle(acc_s, (96, 224, 255, 215), (int(wx), int(wy)), max(2, int(2.6 * sc)))
                pygame.draw.circle(acc_s, WHITE, (int(wx), int(wy)), 1)
        if t_trans > 0.05:
            u_tr = max(0.0, min(1.0, t_trans / 0.92))
            t_col = (86, 224, 255) if n_form == "valkyrie" else ((78, 252, 244) if n_form == "undine" else (255, 216, 86))
            pygame.draw.circle(acc_s, (*t_col, max(0, min(255, int(215 * u_tr)))), (mid, mid), int(r * (1.25 + (1.0 - u_tr) * 1.15)), max(2, int(3.0 * sc)))
        img.blit(acc_s, (0, 0))

    elif bird_key == "cosmic_emperor":
        # LIMITED EDITION (0.5% EMERALD WHEEL): ASTRAL SOVEREIGN — Galaxy Rings, Supernova Crown & Prismatic Nebula!
        sc = r / 22.0
        gp = 1.0 + math.sin(anim_t * 5.2) * 0.08
        glow = pygame.Surface((r * 6, r * 6), pygame.SRCALPHA)
        gc = (r * 6) // 2
        pygame.draw.circle(glow, (148, 56, 255, 58), (gc, gc), int(r * 1.92 * gp))
        pygame.draw.circle(glow, (255, 214, 72, 74), (gc, gc), int(r * 1.44 * gp))
        # Intersecting 3D tilted golden-cyan galaxy orbital rings!
        for tilt_a, r_col in ((0.38 + anim_t * 0.9, (255, 224, 96, 225)), (-0.42 - anim_t * 0.75, (118, 242, 255, 220))):
            ct, st_v = math.cos(tilt_a), math.sin(tilt_a)
            pts_o = []
            for k in range(28):
                a = k * (math.tau / 28.0)
                lx = math.cos(a) * (r * 1.66)
                ly = math.sin(a) * (r * 0.48)
                pts_o.append((gc + lx * ct - ly * st_v, gc + lx * st_v + ly * ct))
            pygame.draw.polygon(glow, r_col, pts_o, max(2, int(2.2 * sc)))
        img.blit(glow, (mid - gc, mid - gc))
        # Flowing royal cosmos cape
        cape_w = math.sin(anim_t * 7.2) * (3.2 * sc)
        cape = [
            (mid - int(r * 0.65), mid + int(r * 0.12)),
            (mid - int(r * 1.48), mid - int(r * 0.06) + int(cape_w)),
            (mid - int(r * 1.32), mid + int(r * 0.56) + int(cape_w * 0.7)),
            (mid - int(r * 0.45), mid + int(r * 0.84)),
        ]
        pygame.draw.polygon(img, (44, 18, 92), cape)
        pygame.draw.polygon(img, GOLD, cape, max(1, int(1.6 * sc)))
        # Deep galactic indigo-violet body + sparkling constellation specks
        shaded_body((48, 22, 108), (112, 62, 212))
        for si in range(6):
            sx = mid + int(math.cos(si * 1.3 + 0.4) * r * 0.56)
            sy = mid + int(math.sin(si * 1.7 + 0.2) * r * 0.48)
            pygame.draw.circle(img, (255, 244, 178) if si % 2 == 0 else (146, 244, 255), (sx, sy), max(1, int(1.5 * sc)))
        # Grand 5-spire Golden Supernova Crown!
        cr_y = mid - int(r * 0.78)
        crown = [
            (mid - int(r * 0.76), cr_y + int(3 * sc)),
            (mid - int(r * 0.94), cr_y - int(r * 0.56)),
            (mid - int(r * 0.42), cr_y - int(r * 0.16)),
            (mid, cr_y - int(r * 0.92)),
            (mid + int(r * 0.42), cr_y - int(r * 0.16)),
            (mid + int(r * 0.94), cr_y - int(r * 0.56)),
            (mid + int(r * 0.76), cr_y + int(3 * sc)),
        ]
        pygame.draw.polygon(img, GOLD, crown)
        pygame.draw.polygon(img, (255, 248, 198), [(mid - int(r * 0.30), cr_y), (mid, cr_y - int(r * 0.78)), (mid + int(r * 0.30), cr_y)])
        pygame.draw.polygon(img, (128, 72, 12), crown, max(1, int(1.6 * sc)))
        pygame.draw.circle(img, (118, 246, 255), (mid, cr_y - int(r * 0.32)), max(2, int(3.4 * sc)))
        pygame.draw.circle(img, WHITE, (mid, cr_y - int(r * 0.32)), max(1, int(1.5 * sc)))
        # Fierce luminous golden-cyan cosmic eyes & gilded beak
        draw_eyes(y_off=-int(2 * sc), eye_scale=0.27, iris_col=(255, 218, 68), ring_col=(136, 242, 255), glow_col=(255, 232, 128))
        _draw_two_part_beak(img, mid + int(r * 0.18), mid + int(r * 0.22), int(r * 0.64), max(5, int(6.6 * sc)), top_col=GOLD, bot_col=(214, 134, 24), open_mouth=war_cry)

    elif bird_key == "void_seraph":
        # LIMITED EDITION (0.5% EMERALD WHEEL): ECLIPSE ARCHANGEL — Total Eclipse Halo & 6 Obsidian-Gold Wings!
        sc = r / 22.0
        gp = 1.0 + math.sin(anim_t * 5.6) * 0.08
        glow = pygame.Surface((r * 6, r * 6), pygame.SRCALPHA)
        gc = (r * 6) // 2
        pygame.draw.circle(glow, (255, 186, 48, 56), (gc, gc), int(r * 1.90 * gp))
        pygame.draw.circle(glow, (96, 48, 182, 54), (gc, gc), int(r * 1.52 * gp))
        # Blazing Total Solar Eclipse Halo floating above head!
        hy = gc - int(r * 1.24 + math.sin(anim_t * 4.2) * 2.5 * sc)
        pygame.draw.circle(glow, (255, 206, 62, 195), (gc, hy), int(r * 0.66))
        pygame.draw.circle(glow, (10, 6, 18, 250), (gc, hy), int(r * 0.46))
        pygame.draw.circle(glow, (255, 248, 204, 245), (gc, hy), int(r * 0.49), max(1, int(2.0 * sc)))
        img.blit(glow, (mid - gc, mid - gc))
        # Sweeping twin layered Obsidian-and-Gold Archangel Wings!
        wf = math.sin(anim_t * 7.8) * (4.0 * sc)
        for side in (-1.0, 1.0):
            for wi, (wy_o, w_len) in enumerate(((-0.22, 1.62), (0.14, 1.44), (0.48, 1.18))):
                w_poly = [
                    (mid + side * int(r * 0.72), mid + int(r * wy_o)),
                    (mid + side * int(r * w_len), mid + int(r * (wy_o - 0.56)) + int(wf * (1.0 - wi * 0.2))),
                    (mid + side * int(r * (w_len - 0.16)), mid + int(r * (wy_o - 0.12)) + int(wf * 0.5)),
                    (mid + side * int(r * 0.68), mid + int(r * (wy_o + 0.24))),
                ]
                pygame.draw.polygon(img, (22, 16, 36) if wi != 1 else (246, 202, 64), w_poly)
                pygame.draw.polygon(img, GOLD if wi != 1 else WHITE, w_poly, max(1, int(1.4 * sc)))
        # Obsidian-gold celestial armor body
        shaded_body((28, 22, 46), (242, 204, 88))
        pygame.draw.circle(img, GOLD, (mid, mid), r, max(1, int(2.0 * sc)))
        # Fierce burning white-gold Judgment eyes
        draw_eyes(y_off=-int(2 * sc), eye_scale=0.27, iris_col=(255, 232, 92), ring_col=WHITE, glow_col=(255, 208, 68))
        _draw_two_part_beak(img, mid + int(r * 0.18), mid + int(r * 0.22), int(r * 0.62), max(5, int(6.4 * sc)), top_col=(255, 232, 118), bot_col=(188, 124, 24), open_mouth=war_cry)

    elif bird_key == "emerald_dragon":
        # LIMITED EDITION (0.5% EMERALD WHEEL): JADE EMPEROR DRAGON — Curved Antlers, Whiskers & Floating Emerald Pearl!
        sc = r / 22.0
        gp = 1.0 + math.sin(anim_t * 5.0) * 0.08
        glow = pygame.Surface((r * 6, r * 6), pygame.SRCALPHA)
        gc = (r * 6) // 2
        pygame.draw.circle(glow, (42, 248, 146, 62), (gc, gc), int(r * 1.84 * gp))
        pygame.draw.circle(glow, (255, 218, 72, 56), (gc, gc), int(r * 1.38 * gp))
        img.blit(glow, (mid - gc, mid - gc))
        # Twin sweeping Golden-Jade Imperial Dragon Antlers!
        for side in (-1.0, 1.0):
            ant = [
                (mid + side * int(r * 0.36), mid - int(r * 0.78)),
                (mid + side * int(r * 0.78), mid - int(r * 1.46)),
                (mid + side * int(r * 1.26), mid - int(r * 1.72)),
                (mid + side * int(r * 0.96), mid - int(r * 1.18)),
                (mid + side * int(r * 1.32), mid - int(r * 1.12)),
                (mid + side * int(r * 0.76), mid - int(r * 0.88)),
                (mid + side * int(r * 0.56), mid - int(r * 0.64)),
            ]
            pygame.draw.polygon(img, GOLD, ant)
            pygame.draw.polygon(img, (112, 68, 12), ant, max(1, int(1.5 * sc)))
        # Gleaming Imperial Jade Dragon body + golden belly scales
        shaded_body((24, 178, 96), (112, 248, 168))
        for si in range(-1, 2):
            pygame.draw.arc(img, GOLD, (mid + int(si * 6 * sc) - int(6 * sc), mid + int(r * 0.36), int(12 * sc), int(8 * sc)), math.pi, math.tau, max(1, int(1.5 * sc)))
        # Flowing Golden Dragon Whiskers fluttering outward!
        wh_w = math.sin(anim_t * 8.2) * (3.0 * sc)
        for side in (-1.0, 1.0):
            w_pts = [
                (mid + side * int(r * 0.36), mid + int(r * 0.24)),
                (mid + side * int(r * 0.98), mid + int(r * 0.14) + int(wh_w)),
                (mid + side * int(r * 1.48), mid + int(r * 0.38) - int(wh_w)),
            ]
            pygame.draw.lines(img, GOLD, False, w_pts, max(2, int(2.4 * sc)))
        # Fierce golden imperial dragon eyes & emerald crest jewel
        pygame.draw.polygon(img, (92, 255, 174), [(mid, mid - int(r * 0.92)), (mid + int(4 * sc), mid - int(r * 0.62)), (mid, mid - int(r * 0.44)), (mid - int(4 * sc), mid - int(r * 0.62))])
        draw_eyes(y_off=-int(2 * sc), eye_scale=0.27, iris_col=(255, 206, 42), ring_col=(148, 255, 198), glow_col=(255, 224, 88))
        _draw_two_part_beak(img, mid + int(r * 0.18), mid + int(r * 0.20), int(r * 0.64), max(5, int(6.6 * sc)), top_col=(248, 214, 78), bot_col=(198, 134, 24), open_mouth=war_cry)
        # Orbiting Radiant Emerald Dragon Pearl!
        pa = anim_t * 2.8
        px_p = mid + int(math.cos(pa) * (r + 12 * sc))
        py_p = mid + int(math.sin(pa) * (r * 0.72 + 8 * sc))
        pygame.draw.circle(img, (54, 252, 152), (px_p, py_p), max(3, int(5.4 * sc)))
        pygame.draw.circle(img, WHITE, (px_p - int(1.2 * sc), py_p - int(1.2 * sc)), max(1, int(2.2 * sc)))

    elif bird_key == "infinity_reaper":
        # LIMITED EDITION (0.5% EMERALD WHEEL): CHRONO VOID REAPER — Twin Crescent Scythe-Wings & Broken Clock Halo!
        sc = r / 22.0
        gp = 1.0 + math.sin(anim_t * 6.0) * 0.08
        glow = pygame.Surface((r * 6, r * 6), pygame.SRCALPHA)
        gc = (r * 6) // 2
        pygame.draw.circle(glow, (226, 48, 218, 56), (gc, gc), int(r * 1.88 * gp))
        pygame.draw.circle(glow, (72, 232, 255, 64), (gc, gc), int(r * 1.42 * gp))
        # Fractured glowing Cyan-Gold Clock Halo behind Reaper!
        hr = int(r * 1.46)
        for seg in range(4):
            a0 = anim_t * 1.2 + seg * (math.pi * 0.5)
            pygame.draw.arc(glow, (118, 244, 255, 220) if seg % 2 == 0 else (248, 92, 232, 220), (gc - hr, gc - hr, hr * 2, hr * 2), a0, a0 + 0.95, max(2, int(2.4 * sc)))
        img.blit(glow, (mid - gc, mid - gc))
        # Twin Glowing Cyan-Magenta Crescent Scythe Wings!
        sw_r = math.sin(anim_t * 7.5) * (3.5 * sc)
        for side in (-1.0, 1.0):
            scythe = [
                (mid + side * int(r * 0.72), mid + int(r * 0.12)),
                (mid + side * int(r * 1.66), mid - int(r * 0.74) + int(sw_r)),
                (mid + side * int(r * 1.42), mid - int(r * 0.10) + int(sw_r * 0.5)),
                (mid + side * int(r * 1.54), mid + int(r * 0.58)),
                (mid + side * int(r * 0.86), mid + int(r * 0.36)),
            ]
            pygame.draw.polygon(img, (242, 64, 224) if side < 0 else (72, 236, 255), scythe)
            pygame.draw.polygon(img, WHITE, scythe, max(1, int(1.6 * sc)))
        # Abyssal hooded reaper body + glowing cowl trim
        shaded_body((20, 14, 38), (58, 32, 98))
        hood = [
            (mid - int(r * 0.96), mid - int(r * 0.14)),
            (mid - int(r * 0.72), mid - int(r * 0.94)),
            (mid, mid - int(r * 1.24)),
            (mid + int(r * 0.72), mid - int(r * 0.94)),
            (mid + int(r * 0.96), mid - int(r * 0.14)),
            (mid, mid - int(r * 0.42)),
        ]
        pygame.draw.polygon(img, (16, 10, 30), hood)
        pygame.draw.polygon(img, (118, 244, 255), hood, max(1, int(1.8 * sc)))
        # Burning twin spectral cyan-white eyes inside hood shadow!
        for ex_o in (-0.28, 0.32):
            ex_r = mid + int(r * ex_o)
            ey_r = mid - int(r * 0.04)
            pygame.draw.polygon(img, (118, 248, 255), [(ex_r - int(5 * sc), ey_r), (ex_r, ey_r - int(3 * sc)), (ex_r + int(5 * sc), ey_r), (ex_r, ey_r + int(2.6 * sc))])
            pygame.draw.circle(img, WHITE, (ex_r, ey_r), max(1, int(1.8 * sc)))
        _draw_two_part_beak(img, mid + int(r * 0.18), mid + int(r * 0.24), int(r * 0.56), max(4, int(5.6 * sc)), top_col=(186, 238, 255), bot_col=(128, 76, 212), open_mouth=war_cry)

    elif bird_key == "solaris":
        # DIVINE #1: SOLARIS (Sun God) — dual counter-rotating solar coronas, 3-stage sun aura & 4 orbiting solar flares!
        glow = pygame.Surface((r * 5, r * 5), pygame.SRCALPHA)
        gc = (r * 5) // 2
        gp = 1.0 + math.sin(anim_t * 5.8) * 0.08
        pygame.draw.circle(glow, (255, 168, 28, 36), (gc, gc), int(r * 1.62 * gp))
        pygame.draw.circle(glow, (255, 206, 54, 62), (gc, gc), int(r * 1.38 * gp))
        pygame.draw.circle(glow, (255, 244, 152, 92), (gc, gc), int(r * 1.16 * gp))
        img.blit(glow, (mid - gc, mid - gc))
        # Outer 12-ray fiery solar corona spinning clockwise
        outer_pts = []
        for i in range(24):
            ang = anim_t * 1.45 + i * (math.pi / 12.0)
            rad = r + (14 if i % 2 == 0 else 4)
            outer_pts.append((mid + math.cos(ang) * rad, mid + math.sin(ang) * rad))
        pygame.draw.polygon(img, (255, 146, 22), outer_pts)
        pygame.draw.polygon(img, (182, 72, 12), outer_pts, 2)
        # Inner 8-ray white-gold corona spinning counter-clockwise
        inner_pts = []
        for i in range(16):
            ang = -anim_t * 2.35 + i * (math.pi / 8.0)
            rad = r + (10 if i % 2 == 0 else 2)
            inner_pts.append((mid + math.cos(ang) * rad, mid + math.sin(ang) * rad))
        pygame.draw.polygon(img, (255, 236, 98), inner_pts)
        # Radiant sunbeam back wings
        sw = int(round(math.sin(anim_t * 11.0) * 5.0))
        pygame.draw.polygon(img, (255, 214, 68), [(mid - r + 2, mid), (mid - r - 20, mid - 14 + sw), (mid - r - 12, mid + 2), (mid - r - 18, mid + 13 - sw // 2)])
        shaded_body((255, 192, 34), (255, 250, 214))
        # Ornate imperial golden sun-crown
        crown = [(mid - 12, mid - r + 5), (mid - 16, mid - r - 10 + crest_bob), (mid - 5, mid - r - 2), (mid, mid - r - 18 + crest_bob), (mid + 5, mid - r - 2), (mid + 16, mid - r - 10 + crest_bob), (mid + 12, mid - r + 5)]
        pygame.draw.polygon(img, (255, 240, 112), crown)
        pygame.draw.polygon(img, (176, 88, 12), crown, 2)
        pygame.draw.circle(img, WHITE, (mid, mid - r - 7 + crest_bob), 3)
        draw_eyes(y_off=-2, eye_scale=0.25, iris_col=(204, 68, 12), glow_col=(255, 252, 206))
        furrow = int(round(squint * 2.4))
        pygame.draw.line(img, WHITE, (mid - 11, mid - 12), (mid + 4, mid - 5 + furrow), 3)
        pygame.draw.line(img, WHITE, (mid + 17, mid - 12), (mid + 6, mid - 5 + furrow), 3)
        _draw_two_part_beak(img, mid + 4, mid + 5, r + 4, 11, top_col=(255, 218, 62), bot_col=(228, 128, 18), open_mouth=war_cry)
        # 4 orbiting blazing solar flares!
        for fi in range(4):
            fa = anim_t * 3.8 + fi * (math.tau / 4.0)
            fx = mid + int(math.cos(fa) * (r + 14))
            fy = mid + int(math.sin(fa) * (r + 11))
            pygame.draw.circle(img, (255, 196, 48), (fx, fy), 4)
            pygame.draw.circle(img, WHITE, (fx, fy), 2)

    elif bird_key == "seraph":
        # DIVINE #2: SERAPH (Seraphim) — SIX fluttering angel wings, double halo & 6 orbiting heavenly stars!
        glow = pygame.Surface((r * 5, r * 5), pygame.SRCALPHA)
        gc = (r * 5) // 2
        gp = 1.0 + math.sin(anim_t * 5.2) * 0.08
        pygame.draw.circle(glow, (124, 218, 255, 42), (gc, gc), int(r * 1.60 * gp))
        pygame.draw.circle(glow, (226, 248, 255, 74), (gc, gc), int(r * 1.28 * gp))
        img.blit(glow, (mid - gc, mid - gc))
        # 3 sweeping pairs of angelic golden-trimmed wings (6 wings!) beating in harmonic wave!
        for wi, (dy_w, span_x, span_y, phase_off) in enumerate(((-10, 22, -14, 0.0), (0, 24, -4, 0.85), (10, 20, 8, 1.7))):
            wf = int(round(math.sin(anim_t * 9.5 + phase_off) * 5.5))
            # Left wing plume
            w_l = [(mid - r + 4, mid + dy_w), (mid - r - span_x, mid + dy_w + span_y + wf), (mid - r - span_x + 7, mid + dy_w + span_y // 2 + 6 + wf // 2), (mid - r - 6, mid + dy_w + 5)]
            pygame.draw.polygon(img, (248, 253, 255), w_l)
            pygame.draw.polygon(img, GOLD, w_l, 2)
            # Subtle right-back halo feather silhouette
            w_r = [(mid + r - 5, mid + dy_w - 2), (mid + r + span_x // 2, mid + dy_w + span_y // 2 - wf // 2), (mid + r + 3, mid + dy_w + 4)]
            pygame.draw.polygon(img, (232, 248, 255), w_r)
            pygame.draw.polygon(img, GOLD, w_r, 1)
        shaded_body((108, 208, 255), (248, 254, 255))
        # Double concentric floating golden Seraphim halo!
        hb = int(round(math.sin(anim_t * 5.2) * 2.5))
        pygame.draw.ellipse(img, (255, 212, 62), (mid - 17, mid - r - 18 + hb, 34, 11), 3)
        pygame.draw.ellipse(img, WHITE, (mid - 12, mid - r - 16 + hb, 24, 7), 2)
        pygame.draw.circle(img, GOLD, (mid, mid - r - 2), 4)
        pygame.draw.circle(img, WHITE, (mid, mid - r - 2), 2)
        draw_eyes(y_off=-1, eye_scale=0.27, iris_col=(24, 126, 228), glow_col=(240, 253, 255))
        _draw_two_part_beak(img, mid + 4, mid + 5, r + 2, 9, top_col=(255, 214, 68), open_mouth=war_cry)
        # 6 orbiting twinkling angelic starlights!
        for si in range(6):
            sa = anim_t * 3.6 + si * (math.tau / 6.0)
            sx_s = mid + int(math.cos(sa) * (r + 13))
            sy_s = mid - 3 + int(math.sin(sa) * (r * 0.72))
            pygame.draw.circle(img, GOLD if si % 2 == 0 else (186, 244, 255), (sx_s, sy_s), 3)
            pygame.draw.circle(img, WHITE, (sx_s, sy_s), 1)

    elif bird_key == "zeus":
        # DIVINE #3: ZEUS (Thunder God) — dual crackling storm arcs, golden Master Bolt & billowing thundercloud mane!
        glow = pygame.Surface((r * 5, r * 5), pygame.SRCALPHA)
        gc = (r * 5) // 2
        gp = 1.0 + math.sin(anim_t * 14.0) * 0.09
        pygame.draw.circle(glow, (124, 218, 255, 42), (gc, gc), int(r * 1.56 * gp))
        pygame.draw.circle(glow, (255, 232, 86, 62), (gc, gc), int(r * 1.32 * gp))
        img.blit(glow, (mid - gc, mid - gc))
        # Electrified golden thunderbolt wings & tail!
        bolt_tail = [(mid - r + 2, mid - 3), (mid - r - 18, mid - 12 + tail_wag), (mid - r - 8, mid), (mid - r - 20, mid + 10 + tail_wag), (mid - r - 5, mid + 7)]
        pygame.draw.polygon(img, (255, 242, 78), bolt_tail)
        pygame.draw.polygon(img, outline, bolt_tail, 2)
        # Continuous dual crackling lightning storm arcs snapping around Zeus!
        j1 = int(math.sin(anim_t * 36.0) * 4)
        j2 = int(math.cos(anim_t * 42.0) * 4)
        pygame.draw.lines(img, (162, 246, 255), False, [(mid - r - 8, mid - 14), (mid - r + 2, mid - r - 12 + j1), (mid + 8, mid - r - 16 - j1), (mid + r + 8, mid - 12)], 2)
        if math.sin(anim_t * 18.0) > -0.35:
            pygame.draw.lines(img, (255, 248, 128), False, [(mid - r - 6, mid + 10), (mid - r - 12, mid - 2 + j2), (mid - r + 4, mid - r - 4 - j2)], 2)
        shaded_body((242, 192, 36), (242, 248, 255))
        # Imperial Olympic laurel crown + floating Master Bolt crest!
        laurel = [(mid - 14, mid - r + 5), (mid - 18, mid - r - 9 + crest_bob), (mid - 6, mid - r - 2), (mid, mid - r - 19 + crest_bob), (mid + 6, mid - r - 2), (mid + 18, mid - r - 9 + crest_bob), (mid + 14, mid - r + 5)]
        pygame.draw.polygon(img, (255, 238, 88), laurel)
        pygame.draw.polygon(img, (148, 92, 14), laurel, 2)
        # Floating mini lightning crest above crown
        mb_y = mid - r - 20 + int(math.sin(anim_t * 10.0) * 2)
        pygame.draw.lines(img, (186, 250, 255), False, [(mid - 4, mb_y + 4), (mid + 2, mb_y - 2), (mid - 1, mb_y - 2), (mid + 5, mb_y - 8)], 3)
        # Billowing animated white storm-cloud thunder-beard!
        for bi, (ox, oy) in enumerate(((-10, r - 7), (-3, r - 4), (4, r - 4), (10, r - 7))):
            cb = int(round(math.sin(anim_t * 8.0 + bi) * 1.5))
            pygame.draw.circle(img, (244, 250, 255), (mid + ox, mid + oy + cb), 5)
        draw_eyes(y_off=-2, eye_scale=0.25, iris_col=(42, 162, 252), glow_col=(236, 253, 255))
        pygame.draw.line(img, WHITE, (mid - 12, mid - 11), (mid + 5, mid - 5), 4)
        pygame.draw.line(img, WHITE, (mid + 18, mid - 11), (mid + 6, mid - 5), 4)
        _draw_two_part_beak(img, mid + 4, mid + 5, r + 5, 10, top_col=(255, 184, 34), open_mouth=war_cry)

    elif bird_key == "hades":
        # DIVINE #4: HADES (Underworld) — swirling Stygian Abyss ring, 3-layer soulfire crown & 6 orbiting soul-flames!
        fuse_progress = float(st.get("fuse_progress", 0.0))
        pulse = 0.5 + 0.5 * math.sin((fuse_progress * 28.0) if fuse_progress > 0 else anim_t * 14.0)
        glow = pygame.Surface((r * 5, r * 5), pygame.SRCALPHA)
        gc = (r * 5) // 2
        pygame.draw.circle(glow, (112, 46, 218, int(44 + fuse_progress * 45)), (gc, gc), int(r * (1.60 + fuse_progress * 0.25)))
        pygame.draw.circle(glow, (64, 218, 255, int(58 + fuse_progress * 65)), (gc, gc), int(r * (1.34 + fuse_progress * 0.18)))
        img.blit(glow, (mid - gc, mid - gc))
        # Swirling Stygian Abyss runes ring rotating behind Hades!
        abyss_r = r + 11
        pygame.draw.circle(img, (98, 52, 214), (mid, mid), abyss_r, 2)
        for ai in range(6):
            aa = anim_t * 3.8 + ai * (math.tau / 6.0)
            ax = mid + int(math.cos(aa) * abyss_r)
            ay = mid + int(math.sin(aa) * abyss_r)
            pygame.draw.circle(img, (76, 224, 255), (ax, ay), 4)
            pygame.draw.circle(img, WHITE, (ax, ay), 2)
        # 3-Layer Towering Stygian Soulfire Flame Crown!
        f1 = int(round(math.sin(anim_t * 14.0) * 3.5))
        f2 = int(round(math.cos(anim_t * 19.0) * 4.0))
        f3 = int(round(math.sin(anim_t * 23.0) * 3.0))
        outer_fl = [(mid - 15, mid - r + 5), (mid - 18 + f1, mid - r - 15 - abs(f1)), (mid - 6, mid - r - 5), (mid + f2, mid - r - 25 - abs(f2)), (mid + 8, mid - r - 5), (mid + 18 - f1, mid - r - 14), (mid + 15, mid - r + 5)]
        mid_fl = [(mid - 11, mid - r + 4), (mid - 12 + f3, mid - r - 11), (mid - 3, mid - r - 4), (mid + 1 + f2 // 2, mid - r - 19 - abs(f2 // 2)), (mid + 11 - f3, mid - r - 10), (mid + 11, mid - r + 4)]
        core_fl = [(mid - 6, mid - r + 2), (mid + f3 // 2, mid - r - 12), (mid + 6, mid - r + 2)]
        pygame.draw.polygon(img, (118, 54, 232), outer_fl)
        pygame.draw.polygon(img, (54, 204, 255), mid_fl)
        pygame.draw.polygon(img, (218, 252, 255), core_fl)
        body_col = (int(40 + fuse_progress * 125 * (0.6 + 0.4 * pulse)), int(34 + fuse_progress * 165 * pulse), int(78 + fuse_progress * 165 * pulse))
        shaded_body(body_col, (114, 98, 166))
        # Ornate spiked golden Hades underworld crown diadem
        diadem = [(mid - r + 2, mid - r + 9), (mid - 10, mid - r + 2), (mid, mid - r - 3), (mid + 10, mid - r + 2), (mid + r - 2, mid - r + 9)]
        pygame.draw.lines(img, GOLD, False, diadem, 3)
        draw_eyes(y_off=-1, eye_scale=0.25, iris_col=(18, 96, 178), glow_col=(156, 250, 255))
        pygame.draw.line(img, (112, 238, 255), (mid - 12, mid - 11), (mid + 5, mid - 4), 4)
        pygame.draw.line(img, (112, 238, 255), (mid + 18, mid - 11), (mid + 6, mid - 4), 4)
        _draw_two_part_beak(img, mid + 5, mid + 6, r + 3, 12, top_col=(228, 186, 68), bot_col=(148, 112, 32), open_mouth=war_cry)

    elif bird_key == "athena":
        # DIVINE #5: ATHENA (Wisdom) — spinning golden Aegis Rune Shield, divine wings, Olympian helm & 3 orbiting Aegis orbs!
        deflated = bool(st.get("deflated", False))
        glow = pygame.Surface((r * 5, r * 5), pygame.SRCALPHA)
        gc = (r * 5) // 2
        pygame.draw.circle(glow, (255, 224, 118, 46), (gc, gc), int(r * 1.56))
        pygame.draw.circle(glow, (255, 246, 198, 74), (gc, gc), int(r * 1.24))
        img.blit(glow, (mid - gc, mid - gc))
        # Spinning golden Aegis Rune Shield halo behind Athena!
        sh_r = r + 10
        pygame.draw.circle(img, GOLD, (mid, mid), sh_r, 2)
        for ri in range(4):
            ra = anim_t * 2.4 + ri * (math.pi * 0.5)
            rx = mid + int(math.cos(ra) * sh_r)
            ry = mid + int(math.sin(ra) * sh_r)
            pygame.draw.polygon(img, (255, 238, 118), [(rx, ry - 4), (rx + 4, ry), (rx, ry + 4), (rx - 4, ry)])
            pygame.draw.circle(img, WHITE, (rx, ry), 1)
        # Shimmering golden-white divine back wings
        aw = int(round(math.sin(anim_t * 8.5) * 4.5))
        pygame.draw.polygon(img, (255, 248, 224), [(mid - r + 2, mid), (mid - r - 20, mid - 14 + aw), (mid - r - 12, mid + 3), (mid - r - 16, mid + 11 - aw // 2)])
        pygame.draw.polygon(img, GOLD, [(mid - r + 2, mid), (mid - r - 20, mid - 14 + aw), (mid - r - 12, mid + 3), (mid - r - 16, mid + 11 - aw // 2)], 2)
        # Flowing royal crimson-gold Olympian helmet plume
        plume_w = int(round(math.sin(anim_t * 9.0) * 3.5))
        plume = [(mid - 11, mid - r - 2), (mid - 18 + plume_w, mid - r - 16), (mid + 4, mid - r - 20 + crest_bob), (mid + 14, mid - r - 7), (mid + 7, mid - r + 2)]
        pygame.draw.polygon(img, (224, 44, 58), plume)
        pygame.draw.polygon(img, GOLD, plume, 2)
        shaded_body((248, 242, 228), (255, 232, 166))
        # Sculpted golden Olympian battle-helm
        helm = pygame.Rect(mid - r + 1, mid - r - 3, (r - 1) * 2, int(r * 0.72))
        pygame.draw.ellipse(img, (246, 202, 58), helm)
        pygame.draw.ellipse(img, (152, 106, 18), helm, 2)
        pygame.draw.circle(img, WHITE, (mid + 2, mid - r + 4), 3)
        draw_eyes(y_off=-2, eye_scale=0.25, iris_col=(188, 122, 18), glow_col=(255, 250, 204))
        pygame.draw.line(img, (152, 102, 18), (mid - 10, mid - 12), (mid + 4, mid - 7), 3)
        pygame.draw.line(img, (152, 102, 18), (mid + 16, mid - 12), (mid + 5, mid - 7), 3)
        _draw_two_part_beak(img, mid + 4, mid + 5, r + 3, 10, top_col=(248, 192, 46), open_mouth=war_cry)
        # 3 orbiting golden Aegis Meteors hovering before launch drop!
        if not deflated:
            for oi in range(3):
                oa = anim_t * 3.8 + oi * (math.tau / 3.0)
                ox = mid + int(math.cos(oa) * (r + 14))
                oy = mid + int(math.sin(oa) * (r + 9))
                pygame.draw.circle(img, GOLD, (ox, oy), 5)
                pygame.draw.circle(img, WHITE, (ox - 1, oy - 1), 2)

    elif bird_key == "chronos":
        # DIVINE #6: CHRONOS (Time God) — DUAL counter-rotating golden clockwork rings, 3-hand live clock & time sand!
        glow = pygame.Surface((r * 5, r * 5), pygame.SRCALPHA)
        gc = (r * 5) // 2
        gp = 1.0 + math.sin(anim_t * 5.0) * 0.07
        pygame.draw.circle(glow, (48, 224, 214, 44), (gc, gc), int(r * 1.58 * gp))
        pygame.draw.circle(glow, (255, 224, 118, 54), (gc, gc), int(r * 1.28 * gp))
        img.blit(glow, (mid - gc, mid - gc))
        # Outer 12-hour ornate celestial clock ring spinning clockwise
        clk_out = r + 12
        pygame.draw.circle(img, GOLD, (mid, mid), clk_out, 2)
        for ti in range(12):
            ta = anim_t * 1.3 + ti * (math.pi / 6.0)
            l_in = clk_out - (4 if ti % 3 == 0 else 2)
            l_out = clk_out + (4 if ti % 3 == 0 else 2)
            pygame.draw.line(img, (255, 236, 128), (mid + int(math.cos(ta) * l_in), mid + int(math.sin(ta) * l_in)), (mid + int(math.cos(ta) * l_out), mid + int(math.sin(ta) * l_out)), 2)
        # Inner emerald-cyan temporal gear ring spinning counter-clockwise
        clk_in = r + 6
        pygame.draw.circle(img, (112, 248, 238), (mid, mid), clk_in, 1)
        for gi in range(6):
            ga = -anim_t * 2.8 + gi * (math.tau / 6.0)
            pygame.draw.circle(img, (152, 255, 246), (mid + int(math.cos(ga) * clk_in), mid + int(math.sin(ga) * clk_in)), 2)
        # Floating celestial clock crest with 3 live ticking clock hands (hour, minute, fast second)!
        ccx, ccy = mid, mid - r - 14 + crest_bob // 2
        pygame.draw.circle(img, (20, 56, 72), (ccx, ccy), 10)
        pygame.draw.circle(img, GOLD, (ccx, ccy), 10, 2)
        pygame.draw.line(img, (118, 252, 242), (ccx, ccy), (ccx + int(math.cos(anim_t * 11.0) * 8), ccy + int(math.sin(anim_t * 11.0) * 8)), 1)
        pygame.draw.line(img, WHITE, (ccx, ccy), (ccx + int(math.cos(anim_t * 4.5) * 7), ccy + int(math.sin(anim_t * 4.5) * 7)), 2)
        pygame.draw.line(img, GOLD, (ccx, ccy), (ccx + int(math.cos(anim_t * 1.1) * 5), ccy + int(math.sin(anim_t * 1.1) * 5)), 2)
        shaded_body((34, 174, 172), (246, 236, 196))
        draw_eyes(y_off=-2, eye_scale=0.25, iris_col=(16, 86, 118), glow_col=(196, 255, 248))
        pygame.draw.line(img, GOLD, (mid - 11, mid - 12), (mid + 4, mid - 6), 3)
        pygame.draw.line(img, GOLD, (mid + 17, mid - 12), (mid + 5, mid - 6), 3)
        _draw_two_part_beak(img, mid + 4, mid + 5, r + 4, 11, top_col=(248, 202, 58), bot_col=(178, 128, 24), open_mouth=war_cry)

    elif bird_key == "orange":
        inflated = float(st.get("inflate_ratio", 0.0))
        pygame.draw.polygon(img, outline, [(mid - 2, mid - r + 1), (mid - 7 + crest_bob, mid - r - 11), (mid + 3, mid - r - 1)])
        pygame.draw.polygon(img, outline, [(mid + 2, mid - r + 1), (mid + 8 - crest_bob, mid - r - 10), (mid + 6, mid - r + 2)])
        if inflated > 0.15:
            spikes = 16
            spike_pts = []
            for i in range(spikes * 2):
                ang = i * math.pi / spikes + anim_t * 1.4
                rad = r + (7 * inflated * (0.9 + 0.15 * math.sin(anim_t * 14.0 + i)) if i % 2 == 0 else -1)
                spike_pts.append((mid + math.cos(ang) * rad, mid + math.sin(ang) * rad))
            pygame.draw.polygon(img, (244, 128, 22), spike_pts)
            pygame.draw.polygon(img, outline, spike_pts, 2)
        shaded_body((252, 144, 24), (255, 226, 170))
        face_r = max(13, min(22, int(r * (0.45 if inflated > 0.3 else 0.96))))
        for ex in (mid - int(face_r * 0.12), mid + int(face_r * 0.46)):
            pygame.draw.circle(img, (48, 34, 26), (ex, mid - 2), max(5, int(face_r * 0.38)))
            if blink and not dizzy:
                pygame.draw.line(img, WHITE, (ex - 3, mid - 2), (ex + 3, mid - 2), 2)
            else:
                pygame.draw.circle(img, WHITE, (ex, mid - 2), max(4, int(face_r * 0.30)))
                pygame.draw.circle(img, outline, (ex + 1, mid - 2), max(2, int(face_r * 0.14)))
                pygame.draw.circle(img, WHITE, (ex, mid - 3), 1)
        _draw_two_part_beak(img, mid + int(face_r * 0.2), mid + 5, int(face_r * 0.85), 8, top_col=(255, 214, 48), open_mouth=war_cry)

    elif bird_key == "silver":
        pygame.draw.polygon(img, (88, 98, 114), [(mid - r + 2, mid + 2), (mid - r - 14, mid - 7 + tail_wag), (mid - r - 7, mid + 8 + tail_wag // 2)])
        pygame.draw.polygon(img, (152, 166, 186), [(mid - 6, mid - r + 2), (mid - 18, mid - r - 13 + crest_bob), (mid + 5, mid - r - 2)])
        pygame.draw.polygon(img, outline, [(mid - 6, mid - r + 2), (mid - 18, mid - r - 13 + crest_bob), (mid + 5, mid - r - 2)], 2)
        shaded_body((176, 188, 206), (240, 246, 254))
        # Sweeping aerodynamic sheen glint
        glint_x = mid - r + int(((anim_t * 28.0) % (r * 2)))
        if mid - r + 4 < glint_x < mid + r - 4:
            pygame.draw.line(img, WHITE, (glint_x, mid - r + 4), (glint_x - 5, mid - 2), 2)
        pygame.draw.polygon(img, (68, 78, 96), [(mid - 13, mid - 9), (mid + int(r * 0.76), mid - 10), (mid + int(r * 0.80), mid + 2), (mid - 8, mid + 2)])
        pygame.draw.circle(img, outline, (mid, mid), r, 2)
        draw_eyes(y_off=-3, eye_scale=0.23)
        _draw_two_part_beak(img, mid + 5, mid + 5, r + 6, 11, top_col=(248, 200, 44), open_mouth=war_cry)

    elif bird_key == "pink":
        for bi, (ox, oy, w_c, h_c) in enumerate(((-14, -r - 7, 10, 14), (-6, -r - 12, 12, 18), (3, -r - 8, 10, 13))):
            pb = int(round(math.sin(anim_t * 6.0 + bi * 0.9) * 2.0))
            pygame.draw.ellipse(img, (248, 104, 166), (mid + ox, mid + oy + pb, w_c, h_c))
            pygame.draw.ellipse(img, outline, (mid + ox, mid + oy + pb, w_c, h_c), 2)
        pygame.draw.polygon(img, (216, 68, 132), [(mid - r + 2, mid), (mid - r - 11, mid - 6 + tail_wag), (mid - r - 8, mid + 6 + tail_wag // 2)])
        shaded_body((248, 108, 168), (255, 224, 238))
        pygame.draw.circle(img, (255, 162, 202), (mid - 8, mid + 5), 4)
        draw_eyes(y_off=-2, eye_scale=0.27, iris_col=(46, 118, 204))
        pygame.draw.line(img, outline, (mid - 7, mid - 8), (mid - 11, mid - 12), 2)
        pygame.draw.line(img, outline, (mid + int(r * 0.45) + 5, mid - 8), (mid + int(r * 0.45) + 10, mid - 12), 2)
        _draw_two_part_beak(img, mid + 4, mid + 5, r + 1, 9, top_col=(255, 184, 52), open_mouth=war_cry)
        # Floating rising soap bubbles drifting above Pink!
        for b_i in range(2):
            bp = (anim_t * 0.95 + b_i * 0.5) % 1.0
            bx = mid + (-10 if b_i == 0 else 11) + int(math.sin(anim_t * 5.0 + b_i * 2.0) * 4)
            by = mid - r - 6 - int(bp * 16)
            br = max(2, int(4.5 - bp * 2.0))
            pygame.draw.circle(img, (212, 246, 255), (bx, by), br, 1)
            pygame.draw.circle(img, WHITE, (bx - 1, by - 1), 1)

    elif bird_key == "crimson":
        pygame.draw.polygon(img, outline, [(mid - r + 3, mid - 3), (mid - r - 14, mid - 12 + tail_wag), (mid - r - 7, mid + 6 + tail_wag // 2)])
        pygame.draw.ellipse(img, (158, 24, 34), (mid - 16, mid - r - 9 + crest_bob, 14, 16))
        pygame.draw.ellipse(img, (176, 30, 40), (mid - 5, mid - r - 13 + crest_bob, 15, 19))
        pygame.draw.ellipse(img, outline, (mid - 5, mid - r - 13 + crest_bob, 15, 19), 2)
        shaded_body((166, 28, 38), (222, 186, 162))
        for sx_o, sy_o in ((-10, 6), (-15, -2), (-6, 12)):
            pygame.draw.circle(img, (118, 18, 26), (mid + sx_o, mid + sy_o), 3)
        draw_eyes(y_off=-2, eye_scale=0.22, ring_col=(104, 16, 22))
        pygame.draw.polygon(img, (34, 16, 18), [(mid - 16, mid - 14), (mid + 20, mid - 14), (mid + 18, mid - 6), (mid + 4, mid - 3), (mid - 15, mid - 6)])
        _draw_two_part_beak(img, mid + 4, mid + 6, r + 2, 14, top_col=(242, 168, 32), open_mouth=war_cry)
        # Rising twin rage steam puffs above brow!
        for st_i in range(2):
            sp = (anim_t * 1.4 + st_i * 0.5) % 1.0
            sx_p = mid + (-14 if st_i == 0 else 15) + int(math.sin(anim_t * 6.0 + st_i) * 2)
            sy_p = mid - r - 4 - int(sp * 14)
            pygame.draw.circle(img, (242, 236, 236), (sx_p, sy_p), max(2, int(4 - sp * 2.5)))

    elif bird_key == "cyan":
        crown = [(mid - 12, mid - r + 4), (mid - 14, mid - r - 10 + crest_bob), (mid - 4, mid - r - 1), (mid, mid - r - 16 + crest_bob), (mid + 6, mid - r - 1), (mid + 14, mid - r - 9 + crest_bob), (mid + 11, mid - r + 5)]
        pygame.draw.polygon(img, (156, 236, 255), crown)
        pygame.draw.polygon(img, (44, 134, 188), crown, 2)
        oct_pts = [(mid + math.cos(math.pi / 8.0 + i * math.pi / 4.0) * r, mid + math.sin(math.pi / 8.0 + i * math.pi / 4.0) * r) for i in range(8)]
        pygame.draw.polygon(img, (72, 194, 242), oct_pts)
        pygame.draw.polygon(img, (164, 238, 255), [oct_pts[4], oct_pts[5], oct_pts[6], (mid, mid)])
        pygame.draw.polygon(img, (224, 250, 255), [oct_pts[5], oct_pts[6], (mid - 2, mid - 4)])
        pygame.draw.polygon(img, (32, 108, 162), oct_pts, 2)
        draw_eyes(y_off=-1, eye_scale=0.25, iris_col=(18, 76, 146), glow_col=(236, 252, 255))
        pygame.draw.line(img, (24, 92, 146), (mid - 10, mid - 10), (mid + 4, mid - 6), 3)
        pygame.draw.line(img, (24, 92, 146), (mid + 16, mid - 10), (mid + 6, mid - 6), 3)
        _draw_two_part_beak(img, mid + 4, mid + 6, r + 3, 10, top_col=(118, 224, 255), bot_col=(54, 162, 214), open_mouth=war_cry)
        # Orbiting icy crystal sparkles around Cyan!
        for c_i in range(3):
            ca = anim_t * 3.4 + c_i * (math.tau / 3.0)
            cx_i = mid + int(math.cos(ca) * (r + 8))
            cy_i = mid + int(math.sin(ca) * (r + 5))
            pygame.draw.line(img, WHITE, (cx_i - 3, cy_i), (cx_i + 3, cy_i), 1)
            pygame.draw.line(img, (176, 246, 255), (cx_i, cy_i - 3), (cx_i, cy_i + 3), 1)

    elif bird_key == "violet":
        # Orbiting cosmic gravity energy motes around Violet!
        for v_i in range(2):
            va = anim_t * 4.6 + v_i * math.pi
            vx_m = mid + int(math.cos(va) * (r + 10))
            vy_m = mid + int(math.sin(va) * (r * 0.45))
            pygame.draw.circle(img, (216, 118, 255), (vx_m, vy_m), 4)
            pygame.draw.circle(img, WHITE, (vx_m, vy_m), 2)
        pygame.draw.circle(img, (186, 78, 255), (mid - r - 6, mid - 3 + tail_wag), 6)
        pygame.draw.circle(img, (124, 42, 212), (mid - r - 11, mid + 4 + tail_wag // 2), 4)
        pygame.draw.polygon(img, (108, 38, 184), [(mid - 12, mid - r + 6), (mid - 19, mid - r - 12 + crest_bob), (mid - 2, mid - r + 2)])
        pygame.draw.polygon(img, outline, [(mid - 12, mid - r + 6), (mid - 19, mid - r - 12 + crest_bob), (mid - 2, mid - r + 2)], 2)
        pygame.draw.polygon(img, (108, 38, 184), [(mid + 12, mid - r + 6), (mid + 19, mid - r - 12 - crest_bob), (mid + 2, mid - r + 2)])
        pygame.draw.polygon(img, outline, [(mid + 12, mid - r + 6), (mid + 19, mid - r - 12 - crest_bob), (mid + 2, mid - r + 2)], 2)
        shaded_body((122, 48, 196), (218, 178, 252))
        gem_r = 4 + int(round(math.sin(anim_t * 7.0) * 1.0))
        pygame.draw.circle(img, (248, 118, 255), (mid + 4, mid - int(r * 0.52)), gem_r)
        pygame.draw.circle(img, WHITE, (mid + 4, mid - int(r * 0.52)), 2)
        draw_eyes(y_off=-1, eye_scale=0.26, iris_col=(186, 24, 214), glow_col=(255, 224, 255))
        _draw_two_part_beak(img, mid + 4, mid + 6, r + 3, 10, top_col=(244, 178, 56), open_mouth=war_cry)

    elif bird_key == "gold":
        fl = int(round(math.sin(anim_t * 16.0) * 3.0))
        pygame.draw.polygon(img, (255, 134, 34), [(mid - r + 2, mid - 2), (mid - r - 16 - fl, mid - 10 + tail_wag), (mid - r - 6, mid + 2)])
        pygame.draw.polygon(img, (255, 212, 54), [(mid - r + 2, mid + 2), (mid - r - 15 + fl, mid + 6 + tail_wag), (mid - r - 5, mid + 9)])
        pygame.draw.polygon(img, (255, 216, 62), [(mid - 8, mid - r + 3), (mid - 16, mid - r - 14 + crest_bob), (mid + 2, mid - r - 2), (mid + 8, mid - r - 12 - crest_bob), (mid + 10, mid - r + 4)])
        pygame.draw.polygon(img, (168, 104, 12), [(mid - 8, mid - r + 3), (mid - 16, mid - r - 14 + crest_bob), (mid + 2, mid - r - 2), (mid + 8, mid - r - 12 - crest_bob), (mid + 10, mid - r + 4)], 2)
        shaded_body((248, 192, 34), (255, 246, 198))
        visor = pygame.Rect(mid - 7, mid - 9, int(r * 1.15), 11)
        pygame.draw.rect(img, (226, 48, 36), visor, border_radius=5)
        pygame.draw.line(img, (255, 232, 134), (visor.x + 3, visor.y + 3), (visor.right - 4, visor.y + 3), 2)
        # Scanning bright laser target dot sweeping across Gold's visor!
        scan_x = visor.x + 4 + int((0.5 + 0.5 * math.sin(anim_t * 6.5)) * max(1, visor.w - 8))
        pygame.draw.circle(img, WHITE, (scan_x, visor.centery), 3)
        pygame.draw.rect(img, (98, 22, 16), visor, 2, border_radius=5)
        _draw_two_part_beak(img, mid + 5, mid + 6, r + 5, 10, top_col=(255, 146, 26), open_mouth=war_cry)

    elif bird_key == "teal":
        bolt = [(mid - 2, mid - r + 2), (mid - 8, mid - r - 11 + crest_bob), (mid + 1, mid - r - 9 + crest_bob), (mid - 4, mid - r - 19 + crest_bob), (mid + 10, mid - r - 7 + crest_bob), (mid + 3, mid - r - 5), (mid + 7, mid - r + 3)]
        pygame.draw.polygon(img, (255, 236, 56), bolt)
        pygame.draw.polygon(img, outline, bolt, 2)
        # Crackling animated electric arcs around Teal's lightning crest!
        if math.sin(anim_t * 24.0) > -0.25:
            z_off = int(math.sin(anim_t * 38.0) * 3)
            pygame.draw.lines(img, (152, 248, 255), False, [(mid - 14, mid - r - 4), (mid - 7, mid - r - 12 + z_off), (mid + 10, mid - r - 15 - z_off), (mid + 15, mid - r - 5)], 2)
        pygame.draw.polygon(img, (18, 134, 146), [(mid - r + 2, mid), (mid - r - 12, mid - 7 + tail_wag), (mid - r - 9, mid + 6 + tail_wag // 2)])
        shaded_body((32, 186, 196), (196, 248, 250))
        pygame.draw.line(img, (108, 72, 28), (mid - r + 1, mid - 2), (mid + r - 1, mid - 2), 4)
        for gx in (mid - 1, mid + int(r * 0.48)):
            pygame.draw.circle(img, (198, 148, 42), (gx, mid - 2), max(6, int(r * 0.34)))
            pygame.draw.circle(img, outline, (gx, mid - 2), max(6, int(r * 0.34)), 2)
            pygame.draw.circle(img, (176, 248, 255), (gx, mid - 2), max(4, int(r * 0.24)))
            pygame.draw.circle(img, (22, 42, 62), (gx + 1, mid - 2), max(2, int(r * 0.11)))
            pygame.draw.circle(img, WHITE, (gx - 1, mid - 4), 1)
        _draw_two_part_beak(img, mid + 5, mid + 6, r + 3, 10, top_col=(246, 198, 42), open_mouth=war_cry)

    elif bird_key == "brown":
        shaded_body((148, 94, 52), (222, 192, 154))
        hat = pygame.Rect(mid - r + 1, mid - r - 4, (r - 1) * 2, int(r * 0.92))
        pygame.draw.arc(img, (238, 184, 34), hat, 0.0, math.pi, max(6, r // 3))
        pygame.draw.ellipse(img, (238, 184, 34), (mid - r + 2, mid - r - 3, (r - 2) * 2, int(r * 0.62)))
        pygame.draw.ellipse(img, (152, 108, 16), (mid - r + 2, mid - r - 3, (r - 2) * 2, int(r * 0.62)), 2)
        # Pulsing bright miner headlamp glow! (blitted on SRCALPHA cone for true transparency)
        lamp_x, lamp_y = mid + int(r * 0.45), mid - int(r * 0.64)
        lamp_glow = 0.5 + 0.5 * math.sin(anim_t * 6.0)
        cone = pygame.Surface((30, 24), pygame.SRCALPHA)
        pygame.draw.polygon(cone, (255, 246, 168, int(48 + 52 * lamp_glow)), [(2, 12), (28, 2), (28, 22)])
        img.blit(cone, (lamp_x + 1, lamp_y - 12))
        pygame.draw.circle(img, (255, 248, 168), (lamp_x, lamp_y), 5)
        pygame.draw.circle(img, (148, 112, 24), (lamp_x, lamp_y), 5, 2)
        draw_eyes(y_off=0, eye_scale=0.22)
        drill_pts = [(mid + 5, mid - 3), (mid + r + 18, mid + 5), (mid + 5, mid + 13)]
        pygame.draw.polygon(img, (164, 174, 188), drill_pts)
        pygame.draw.line(img, (232, 240, 250), (mid + 6, mid), (mid + r + 14, mid + 5), 2)
        # Continuously rotating drill grooves (even in idle, blazing fast while drilling!)
        spin_val = float(st.get("drill_spin", 0.0)) + anim_t * 3.8
        spin_off = int((spin_val * 6.0) % 6)
        for dx in (8, 14, 20):
            fx = mid + dx + (spin_off % 5)
            if fx < mid + r + 15:
                pygame.draw.line(img, (72, 80, 94), (fx, mid), (fx - 3, mid + 10), 2)
        pygame.draw.polygon(img, outline, drill_pts, 2)

    elif bird_key == "magenta":
        sway_l = int(round(math.sin(anim_t * 7.5) * 3.5))
        sway_r = int(round(math.cos(anim_t * 7.5) * 3.5))
        pygame.draw.line(img, (242, 46, 178), (mid - 4, mid - r + 2), (mid - 15 + sway_l, mid - r - 12), 3)
        pygame.draw.line(img, (242, 46, 178), (mid + 4, mid - r + 2), (mid + 14 + sway_r, mid - r - 12), 3)
        orb_r = 4 + (1 if math.sin(anim_t * 10.0) > 0.3 else 0)
        pygame.draw.circle(img, (112, 246, 255), (mid - 15 + sway_l, mid - r - 12), orb_r)
        pygame.draw.circle(img, (112, 246, 255), (mid + 14 + sway_r, mid - r - 12), orb_r)
        shaded_body((232, 42, 168), (255, 206, 242))
        pygame.draw.lines(img, (98, 242, 255), False, [(mid - r + 4, mid - 4), (mid - 5, mid + 2), (mid - r + 5, mid + 8)], 3)
        draw_eyes(y_off=-2, eye_scale=0.27, iris_col=(28, 20, 44))
        _draw_two_part_beak(img, mid + 4, mid + 5, r + 3, 10, top_col=(255, 214, 58), open_mouth=war_cry)

    elif bird_key == "lime":
        # Bubbling pulsing toxic acid bubbles on Lime's head!
        for b_idx, (ox, oy, rad_b) in enumerate(((-8, -r - 4, 6), (1, -r - 8, 7), (9, -r - 3, 5))):
            b_pulse = math.sin(anim_t * 7.0 + b_idx * 2.1)
            rb = max(3, int(round(rad_b + b_pulse * 1.6)))
            by_off = int(round(-abs(b_pulse) * 2.5))
            pygame.draw.circle(img, (152, 242, 42), (mid + ox, mid + oy + by_off), rb)
            pygame.draw.circle(img, (44, 114, 18), (mid + ox, mid + oy + by_off), rb, 2)
            pygame.draw.circle(img, (226, 255, 164), (mid + ox - 2, mid + oy + by_off - 2), max(1, rb // 3))
        shaded_body((124, 218, 36), (218, 252, 152))
        pygame.draw.circle(img, (68, 154, 22), (mid - 9, mid + 4), 4)
        pygame.draw.circle(img, (186, 255, 92), (mid - 10, mid + 3), 2)
        draw_eyes(y_off=-2, eye_scale=0.25, iris_col=(34, 92, 16), glow_col=(240, 255, 206))
        pygame.draw.line(img, (34, 88, 14), (mid - 11, mid - 11), (mid + 4, mid - 5), 3)
        pygame.draw.line(img, (34, 88, 14), (mid + 16, mid - 11), (mid + 6, mid - 5), 3)
        _draw_two_part_beak(img, mid + 4, mid + 6, r + 3, 10, top_col=(192, 244, 48), bot_col=(118, 176, 24), open_mouth=war_cry)

    elif bird_key == "obsidian":
        # Flickering live volcano flame crown & glowing pulsing magma veins!
        f1 = int(round(math.sin(anim_t * 15.0) * 3.0))
        f2 = int(round(math.cos(anim_t * 19.0) * 3.5))
        flame = [(mid - 10, mid - r + 4), (mid - 14 + f1, mid - r - 12 - abs(f1)), (mid - 3, mid - r - 5), (mid + 2 + f2, mid - r - 18 - abs(f2)), (mid + 9, mid - r - 4), (mid + 14 - f1, mid - r - 10), (mid + 11, mid - r + 4)]
        pygame.draw.polygon(img, (255, 102, 24), flame)
        pygame.draw.polygon(img, (255, 226, 84), [(mid - 5, mid - r + 2), (mid + 2 + f2 // 2, mid - r - 12 - abs(f2 // 2)), (mid + 7, mid - r + 2)])
        pygame.draw.polygon(img, (255, 122, 28), [(mid - r + 2, mid - 2), (mid - r - 16 - f1, mid - 7 + tail_wag), (mid - r - 10, mid + 7)])
        shaded_body((52, 46, 58), (88, 72, 82))
        glow_w = 3 if math.sin(anim_t * 8.0) > 0.0 else 2
        pygame.draw.lines(img, (255, 114, 24), False, [(mid - r + 5, mid - 5), (mid - 7, mid + 1), (mid - 11, mid + 11)], glow_w)
        pygame.draw.lines(img, (255, 226, 86), False, [(mid - r + 6, mid - 4), (mid - 8, mid + 1)], 1)
        draw_eyes(y_off=-2, eye_scale=0.24, iris_col=(182, 24, 14), glow_col=(255, 224, 92))
        pygame.draw.line(img, (255, 96, 24), (mid - 12, mid - 12), (mid + 5, mid - 5), 4)
        pygame.draw.line(img, (255, 96, 24), (mid + 18, mid - 12), (mid + 6, mid - 5), 4)
        _draw_two_part_beak(img, mid + 5, mid + 6, r + 5, 12, top_col=(255, 152, 28), bot_col=(196, 74, 18), open_mouth=war_cry)

    else:
        draw_extra_bird(img, bird_key, mid, r, st)

    # Orbiting cartoon dizzy stars above head after collision!
    if dizzy:
        for i in range(2):
            ang_d = anim_t * 6.5 + i * math.pi
            sx_d = mid + int(math.cos(ang_d) * (r * 0.72))
            sy_d = mid - r - 11 + int(math.sin(ang_d) * 4)
            pygame.draw.circle(img, GOLD, (sx_d, sy_d), 4)
            pygame.draw.circle(img, WHITE, (sx_d, sy_d), 2)

    if scale_down < 0.999:
        new_sz = max(12, int(round(canvas_sz * scale_down)))
        img = pygame.transform.smoothscale(img, (new_sz, new_sz))
    return img


class Bird:
    """Base class for all 50 Cosmic Bird Castle Destroyer classifications."""

    bird_key: str = "solaris"
    name: str = "Solaris"
    classification: str = "Sun God"
    ability_name: str = "Solar Flare"
    ability_hint: str = "Emits a radiant solar shockwave pushing & scorching nearby blocks & pigs"
    strength_hint = "Balanced divine power"
    base_radius: float = 20.0
    base_mass: float = 3.0
    primary_color: tuple[int, int, int] = (252, 182, 28)
    material_multipliers: dict[str, float] = {
        "glass": 1.1,
        "wood": 1.1,
        "stone": 1.0,
        "tnt": 1.2,
    }

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        self.x = float(x)
        self.y = float(y)
        self.radius = float(self.base_radius)
        self.mass = float(self.base_mass)

        self.space: pymunk.Space | None = None
        self.body: pymunk.Body | None = None
        self.shape: pymunk.Circle | None = None

        self.alive = True
        self.launched = False
        self.ability_used = False
        self.has_collided = False
        self.is_clone = False
        self.dying = False
        self.dying_timer = 0.0
        self.dying_duration = 0.24
        self.poofed = False

        # Live animation states: blinking, squash-and-stretch, slingshot tension, wing flap!
        self.blink_timer = random.uniform(1.4, 4.2)
        self.is_blinking = False
        self.anim_time = random.uniform(0.0, 6.0)
        self.aim_tension = 0.0
        self.launch_stretch_timer = 0.0
        self.impact_squash_timer = 0.0
        self.ability_pop_timer = 0.0

        self.flight_time = 0.0
        self.time_since_collision = 0.0
        self.low_speed_time = 0.0
        self.idle_phase = random.uniform(0.0, math.tau)
        self.trail_points: list[tuple[float, float]] = []
        self._trail_timer = 0.0

    def get_pos(self) -> tuple[float, float]:
        if self.body is not None:
            return (float(self.body.position.x), float(self.body.position.y))
        return (self.x, self.y)

    def get_velocity(self) -> tuple[float, float]:
        if self.body is not None:
            return (float(self.body.velocity.x), float(self.body.velocity.y))
        return (0.0, 0.0)

    def get_material_multiplier(self, material: str) -> float:
        if material in self.material_multipliers:
            return self.material_multipliers[material]
        # Scale ultra-durable castle materials smoothly from stone/iron effectiveness
        if material in ("reinforced", "iron", "obsidian_block", "titanium", "mythril"):
            return self.material_multipliers.get("iron", self.material_multipliers.get("stone", 1.0))
        return 1.0

    def begin_death_poof(self) -> None:
        """Start the brief comical pre-pop swell before harmless explosion poof (ZERO damage)."""
        if self.alive and not self.dying and not self.poofed:
            self.dying = True
            self.dying_timer = 0.0

    def launch(
        self,
        space: pymunk.Space,
        pos: tuple[float, float],
        velocity: tuple[float, float],
        collision_group: int = 0,
    ) -> None:
        self.space = space
        moment = pymunk.moment_for_circle(self.mass, 0.0, self.radius)
        self.body = pymunk.Body(self.mass, moment)
        self.body.position = pos
        self.body.velocity = velocity

        self.shape = pymunk.Circle(self.body, self.radius)
        self.shape.friction = 0.58
        self.shape.elasticity = 0.34
        self.shape.collision_type = COLLISION_BIRD
        if collision_group != 0:
            self.shape.filter = pymunk.ShapeFilter(group=collision_group)
        self.shape.entity = self  # type: ignore[attr-defined]

        space.add(self.body, self.shape)
        self.launched = True
        self.aim_tension = 0.0
        self.launch_stretch_timer = 0.22
        self.x, self.y = pos

    def can_activate_ability(self) -> bool:
        return self.launched and self.alive and not self.ability_used and not self.has_collided

    def activate_ability(self, game: Game) -> bool:
        if not self.can_activate_ability():
            return False
        self.ability_used = True
        self.ability_pop_timer = 0.24
        game.sounds.play_ability_for_bird(self.bird_key)
        self._do_ability(game)
        # Tier-Scaled Overpowered Cosmic Skill Surge & Animated FX for ALL 50 non-collab Cosmic Birds!
        if self.bird_key not in _COLLAB_BIRD_KEYS:
            self._apply_tier_cosmic_overpower(game)
        return True

    def _apply_tier_cosmic_overpower(self, game: Game) -> None:
        """Unleash tier-scaled OVERPOWERED Cosmic destruction + rich animated VFX for all 50 non-collab Cosmic Birds!
        - Common (1PT): Tactical Kinetic Surge + Shockwave
        - Rare (2PT): Elemental Overdrive Blast + Twin Energy Slashes + Homing Arcs
        - Epic (3PT): Cataclysmic Mastery — 2 Towering Sky Pillars + 4 Chain Bolts + Armor-Shattering Wave
        - Exotic (4PT): Astral Annihilation — 3 Sky Pillars + 4 Radial Cosmic Beams + Singularity Vortex + Screen Flash
        - Legendary (5PT): GOD-TIER PANTHEON ULTIMATE — 5 Celestial Pillars + 8-Way Starburst Beams + Cataclysmic Wave!"""
        px, py = self.get_pos()
        tier = get_bird_tier(self.bird_key)
        col = self.primary_color
        tcol = get_bird_tier_color(tier)
        game.particles.spawn_cosmic_tier_burst(px, py, col, tier)

        # Pick live target anchors ahead of the bird (prioritizing intact towers, bosses & exposed pigs!)
        target_xs: list[float] = []
        cand_ents = [p for p in game.pigs if p.alive] + [b for b in game.blocks if b.alive]
        if cand_ents:
            cand_ents.sort(key=lambda e: abs(float(e.body.position.x) - (px + 180.0)))
            for ent in cand_ents:
                ex = float(ent.body.position.x)
                if all(abs(ex - ox) >= 88.0 for ox in target_xs):
                    target_xs.append(ex)
                if len(target_xs) >= 5:
                    break
        while len(target_xs) < 5:
            target_xs.append(max(420.0, min(WORLD_WIDTH - 90.0, px + 110.0 + len(target_xs) * 120.0)))

        if tier == "Common":
            # Common (1 PT): Crisp Tactical Kinetic Surge — punchy local shockwave & energy slash!
            game.apply_radial_impulse(px, py, radius=135.0, force=1150.0, damage=105.0, chain_tnt=True)
            game.particles.spawn_slash_arc(px, py, radius=92.0, angle=0.0, color=col, duration=0.30)
            game.particles.add_shake(8.0)

        elif tier == "Rare":
            # Rare (2 PT): Elemental Overdrive — dual crescent slashes + wider overdrive wave + 2 elemental bolts!
            game.apply_radial_impulse(px, py, radius=195.0, force=1550.0, damage=185.0, chain_tnt=True)
            game.particles.spawn_slash_arc(px, py, radius=128.0, angle=-0.35, color=col, duration=0.34)
            game.particles.spawn_slash_arc(px, py, radius=128.0, angle=0.35, color=tcol, duration=0.34)
            affectable = game.get_affectable_pigs((px, py))
            zapped = 0
            for ent in list(game.blocks) + list(game.pigs):
                if not ent.alive or zapped >= 3:
                    continue
                if hasattr(ent, "tier") and id(ent) not in affectable:
                    continue
                ex, ey = float(ent.body.position.x), float(ent.body.position.y)
                if math.hypot(ex - px, ey - py) <= 320.0:
                    game.particles.spawn_lightning((px, py), (ex, ey), color=col, duration=0.34)
                    if hasattr(ent, "tier"):
                        if ent.take_damage(145.0):
                            game._destroy_pig(ent)
                    else:
                        if ent.take_damage(165.0):
                            game._destroy_block(ent)
                    zapped += 1
            game.particles.add_shake(12.0)

        elif tier == "Epic":
            # Epic (3 PT): Cataclysmic Mastery — 2 Towering Sky Pillars + Swirling Vortex + 4 Chain Strikes!
            game.apply_radial_impulse(px, py, radius=255.0, force=1950.0, damage=280.0, chain_tnt=True)
            game.particles.spawn_vortex(px, py, radius=210.0, color=col, duration=0.52)
            for tx in target_xs[:2]:
                game.particles.spawn_sky_pillar(tx, color=col, width=62, duration=0.55)
                game.apply_radial_impulse(tx, GROUND_Y - 120.0, radius=155.0, force=1450.0, damage=215.0, chain_tnt=True)
            affectable = game.get_affectable_pigs((px, py))
            zapped = 0
            for ent in list(game.blocks) + list(game.pigs):
                if not ent.alive or zapped >= 4:
                    continue
                if hasattr(ent, "tier") and id(ent) not in affectable:
                    continue
                ex, ey = float(ent.body.position.x), float(ent.body.position.y)
                if math.hypot(ex - px, ey - py) <= 410.0:
                    game.particles.spawn_lightning((px, py), (ex, ey), color=tcol, duration=0.38)
                    if hasattr(ent, "tier"):
                        if ent.take_damage(210.0):
                            game._destroy_pig(ent)
                    else:
                        if ent.take_damage(240.0):
                            game._destroy_block(ent)
                    zapped += 1
            game.particles.add_shake(16.0)

        elif tier == "Exotic":
            # Exotic (4 PT): Astral Annihilation — 3 Towering Astral Pillars + 4 Piercing Beams + 330px Cataclysm!
            game.apply_radial_impulse(px, py, radius=335.0, force=2450.0, damage=430.0, chain_tnt=True)
            for ang_d in (-28.0, 0.0, 28.0, 180.0):
                ang = math.radians(ang_d)
                game.particles.spawn_beam((px, py), (px + math.cos(ang) * 440.0, py + math.sin(ang) * 440.0), color=col, width=16, duration=0.42)
            for tx in target_xs[:3]:
                game.particles.spawn_sky_pillar(tx, color=col, width=74, duration=0.62)
                game.apply_radial_impulse(tx, GROUND_Y - 140.0, radius=185.0, force=1850.0, damage=310.0, chain_tnt=True)
            game.particles.spawn_slash_arc(px, py, radius=175.0, angle=0.0, color=tcol, duration=0.40)
            game.particles.add_shake(22.0)

        elif tier == "Legendary":
            # Legendary (5 PT — Divine Cosmic Guardians): GOD-TIER PANTHEON ULTIMATE!
            # 5 Towering Celestial Sky Pillars + 8-Way Starburst Beams + Colossal 420px Pantheon Shockwave!
            game.apply_radial_impulse(px, py, radius=420.0, force=2950.0, damage=620.0, chain_tnt=True)
            for ang_d in range(0, 360, 45):
                ang = math.radians(ang_d)
                game.particles.spawn_beam((px, py), (px + math.cos(ang) * 480.0, py + math.sin(ang) * 480.0), color=GOLD if ang_d % 90 == 0 else col, width=18, duration=0.48)
            for tx in target_xs[:5]:
                game.particles.spawn_sky_pillar(tx, color=col, width=82, duration=0.70)
                game.apply_radial_impulse(tx, GROUND_Y - 160.0, radius=210.0, force=2150.0, damage=390.0, chain_tnt=True)
            game.particles.spawn_slash_arc(px, py, radius=220.0, angle=0.0, color=GOLD, duration=0.45)
            game.particles.add_shake(26.0)

    def _do_ability(self, game: Game) -> None:
        raise NotImplementedError

    def on_collision(self, game: Game, other: object, impulse: float) -> None:
        if impulse > 150.0:
            self.impact_squash_timer = 0.18
        if not self.has_collided:
            self.has_collided = True
            if impulse > 220.0:
                px, py = self.get_pos()
                game.particles.spawn_feathers(px, py, self.primary_color, count=6)

    def tick_idle_animation(self, dt: float) -> None:
        """Advance natural breathing, blinking, squash timers, and wing animations."""
        self.anim_time += dt
        self.idle_phase += dt * 3.5
        if self.launch_stretch_timer > 0.0:
            self.launch_stretch_timer = max(0.0, self.launch_stretch_timer - dt)
        if self.impact_squash_timer > 0.0:
            self.impact_squash_timer = max(0.0, self.impact_squash_timer - dt)
        if self.ability_pop_timer > 0.0:
            self.ability_pop_timer = max(0.0, self.ability_pop_timer - dt)
        self.blink_timer -= dt
        if self.blink_timer <= 0.0:
            if self.is_blinking:
                self.is_blinking = False
                self.blink_timer = random.uniform(2.0, 4.8)
            else:
                self.is_blinking = True
                self.blink_timer = 0.12

    def update(self, dt: float, game: Game) -> None:
        self.tick_idle_animation(dt)
        if not self.launched or not self.alive or self.body is None:
            return

        # Handle comic swell -> harmless death explosion animation (ZERO damage!)
        if self.dying:
            self.dying_timer += dt
            if self.dying_timer >= self.dying_duration:
                px, py = self.get_pos()
                self.poofed = True
                self.dying = False
                self.remove_from_space()
                game.sounds.play("bird_poof", volume=0.92, cooldown=0.05)
                game.particles.spawn_bird_death_poof(px, py, self.primary_color, self.radius)
            return

        self.flight_time += dt
        if self.has_collided:
            self.time_since_collision += dt

        pos = self.body.position
        self.x, self.y = float(pos.x), float(pos.y)

        if not self.has_collided:
            self._trail_timer += dt
            if self._trail_timer >= 0.036:
                self._trail_timer = 0.0
                self.trail_points.append((self.x, self.y))
                if len(self.trail_points) > 65:
                    self.trail_points.pop(0)

        spd = self.body.velocity.length
        if self.has_collided and spd < 26.0 and abs(self.body.angular_velocity) < 1.2:
            self.low_speed_time += dt
        else:
            self.low_speed_time = max(0.0, self.low_speed_time - dt * 0.5)

        if self.x < -340 or self.x > WORLD_WIDTH + 340 or self.y > GROUND_Y + 260:
            px, py = self.get_pos()
            self.poofed = True
            self.remove_from_space()
            game.sounds.play("bird_poof", volume=0.65, cooldown=0.08)
            game.particles.spawn_bird_death_poof(max(20.0, min(WORLD_WIDTH - 20.0, px)), min(GROUND_Y - 12.0, py), self.primary_color, self.radius)

    def is_settled(self) -> bool:
        if not self.alive:
            return True
        if not self.launched or self.body is None:
            return False
        if self.low_speed_time >= 0.72:
            return True
        if self.has_collided and self.time_since_collision >= 4.2:
            return True
        if self.flight_time >= 9.5:
            return True
        return False

    def remove_from_space(self) -> None:
        if self.alive:
            self.alive = False
            if self.space is not None:
                if self.shape is not None and self.shape in self.space.shapes:
                    self.space.remove(self.shape)
                if self.body is not None and self.body in self.space.bodies:
                    self.space.remove(self.body)

    def _visual_state(self) -> dict:
        return {}

    def _compute_full_visual_state(self) -> dict:
        st = dict(self._visual_state())
        dying_ratio = min(1.0, self.dying_timer / max(0.01, self.dying_duration)) if self.dying else 0.0
        # Animated wing flap & dynamic squash-and-stretch!
        sq_x, sq_y = 1.0, 1.0
        if not self.launched:
            if self.aim_tension > 0.05:
                wing_flap = -26.0 * self.aim_tension
                sq_x = 1.0 + self.aim_tension * 0.14
                sq_y = 1.0 - self.aim_tension * 0.10
            else:
                # Subtle living idle breathing + gentle wing rustle
                breath = math.sin(self.anim_time * 3.8) * 0.045
                sq_x = 1.0 + breath
                sq_y = 1.0 - breath
                wing_flap = math.sin(self.anim_time * 4.5) * 8.0
        elif not self.has_collided:
            # Active energetic mid-air wing flapping!
            wing_flap = math.sin(self.anim_time * 24.0) * 28.0
            if self.launch_stretch_timer > 0.0:
                t = self.launch_stretch_timer / 0.22
                sq_x = 1.0 + 0.24 * t
                sq_y = 1.0 - 0.16 * t
        else:
            wing_flap = -12.0 + math.sin(self.anim_time * 10.0) * 6.0

        if self.impact_squash_timer > 0.0:
            t = self.impact_squash_timer / 0.18
            osc = math.sin(t * math.pi * 1.5) * t
            sq_x *= 1.0 - 0.22 * osc
            sq_y *= 1.0 + 0.24 * osc
        if self.ability_pop_timer > 0.0:
            t = math.sin((self.ability_pop_timer / 0.24) * math.pi)
            sq_x *= 1.0 + 0.24 * t
            sq_y *= 1.0 + 0.24 * t

        st["war_cry"] = bool(st.get("war_cry", False)) or (self.launched and not self.has_collided)
        st["blink"] = self.is_blinking and not self.launched and self.aim_tension < 0.2
        st["dizzy"] = self.launched and self.has_collided and not self.dying and not st.get("in_magic", False)
        st["squint"] = self.aim_tension
        st["wing_flap"] = wing_flap
        st["squash_x"] = sq_x
        st["squash_y"] = sq_y
        st["dying_ratio"] = dying_ratio
        st["anim_t"] = self.anim_time
        return st

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if not self.alive:
            return
        px, py = self.get_pos()
        sx = px - cam_x
        sy = py
        if sx < -140 or sx > SCREEN_WIDTH + 140:
            return

        # Bird-themed animated flight trail (upgraded glowing tapered Cosmic Ribbon for all 50 non-collab Cosmic Birds!)
        n_tr = len(self.trail_points)
        is_collab = self.bird_key in _COLLAB_BIRD_KEYS
        if n_tr > 0:
            t_col = self.primary_color
            if not is_collab:
                tier = get_bird_tier(self.bird_key)
                t_ring_col = get_bird_tier_color(tier)
                # Tapered energy ribbon connecting consecutive flight points + bright starlight core!
                prev_pt: tuple[int, int] | None = None
                for i, (tx, ty) in enumerate(self.trail_points):
                    cur_pt = (int(tx - cam_x), int(ty))
                    frac = (i + 1) / n_tr
                    if prev_pt is not None and -80 <= cur_pt[0] <= SCREEN_WIDTH + 80:
                        w_rib = max(2, int(round((2.5 + frac * (8.5 if tier in ("Exotic", "Legendary") else 5.5)))))
                        pygame.draw.line(surface, t_col, prev_pt, cur_pt, w_rib)
                        if w_rib >= 4:
                            pygame.draw.line(surface, WHITE, prev_pt, cur_pt, max(1, w_rib // 3))
                    if i % 3 == 0 and -40 <= cur_pt[0] <= SCREEN_WIDTH + 40:
                        sr = max(2, int(round(1.5 + frac * 3.5)))
                        pygame.draw.circle(surface, t_ring_col, cur_pt, sr + 1)
                        pygame.draw.circle(surface, WHITE, cur_pt, max(1, sr - 1))
                    prev_pt = cur_pt
            else:
                for i, (tx, ty) in enumerate(self.trail_points):
                    tsx = int(tx - cam_x)
                    tsy = int(ty)
                    frac = (i + 1) / n_tr
                    rad = max(2, int(round((2.0 + frac * 3.5) * (1.0 if i % 2 == 0 else 0.65))))
                    pygame.draw.circle(surface, t_col, (tsx, tsy), rad + 1)
                    pygame.draw.circle(surface, WHITE, (tsx, tsy), max(1, rad - 1))

        if self.launched and self.body is not None:
            if not self.has_collided and self.body.velocity.length > 40.0 and not isinstance(self, ChronosBird):
                angle = math.atan2(self.body.velocity.y, self.body.velocity.x) * 0.35
            else:
                angle = float(self.body.angle)
        else:
            angle = 0.0

        # Subtle comedic tension jitter when stretched near max pull, or wobble before death poof
        if not self.launched and self.aim_tension > 0.65:
            sx += math.sin(self.anim_time * 68.0) * (self.aim_tension - 0.6) * 4.5
            sy += math.cos(self.anim_time * 62.0) * (self.aim_tension - 0.6) * 3.5
        if self.dying:
            sx += math.sin(self.dying_timer * 75.0) * 4.5
            sy += math.cos(self.dying_timer * 65.0) * 3.0

        st = self._compute_full_visual_state()

        # Subtle ground shadow only when perched near the grass queue
        if not self.launched and abs((sy + self.radius) - GROUND_Y) < 22:
            pygame.draw.ellipse(surface, (42, 74, 30), (int(sx - self.radius * 0.78), int(GROUND_Y - 3), int(self.radius * 1.56), 7))

        # Live Slingshot Charge-Up Energy Arc for all 50 non-collab Cosmic Birds when pulling back!
        if (not is_collab) and (not self.launched) and self.aim_tension > 0.25:
            t_ch = (self.aim_tension - 0.25) / 0.75
            ch_r = int(self.radius * (1.72 - 0.38 * t_ch))
            ch_col = get_bird_tier_color(get_bird_tier(self.bird_key))
            a_ch = self.anim_time * 7.0
            pygame.draw.arc(surface, ch_col, (int(sx - ch_r), int(sy - ch_r), ch_r * 2, ch_r * 2), a_ch, a_ch + 1.8, 3)
            pygame.draw.arc(surface, WHITE, (int(sx - ch_r), int(sy - ch_r), ch_r * 2, ch_r * 2), a_ch + math.pi, a_ch + math.pi + 1.4, 2)

        # Cached glowing flight aura halo (ZERO per-frame SRCALPHA allocs — 60 FPS safe on Android!)
        if self.launched and not self.has_collided:
            pulse = 1.0 + math.sin(self.anim_time * 14.0) * 0.12
            ar = max(16, int(round(self.radius * (1.60 if not is_collab else 1.54) * pulse)) & ~1)
            ak = (self.primary_color, ar)
            aura = _BIRD_FLIGHT_AURA_CACHE.get(ak)
            if aura is None:
                if len(_BIRD_FLIGHT_AURA_CACHE) >= 180:
                    _BIRD_FLIGHT_AURA_CACHE.clear()
                raw_a = pygame.Surface((ar * 2 + 4, ar * 2 + 4), pygame.SRCALPHA)
                pygame.draw.circle(raw_a, (*self.primary_color, 58), (ar + 2, ar + 2), ar)
                pygame.draw.circle(raw_a, (*self.primary_color, 96), (ar + 2, ar + 2), int(ar * 0.72), 2)
                aura = fast_convert_alpha(raw_a)
                _BIRD_FLIGHT_AURA_CACHE[ak] = aura
            surface.blit(aura, (int(sx - ar - 2), int(sy - ar - 2)))

        # Crisp Skill-Activation Burst Ring on all 50 non-collab Cosmic Birds!
        if (not is_collab) and self.ability_pop_timer > 0.0:
            p_t = 1.0 - (self.ability_pop_timer / 0.24)
            pop_r = int(self.radius * (1.3 + p_t * 2.4))
            pygame.draw.circle(surface, get_bird_tier_color(get_bird_tier(self.bird_key)), (int(sx), int(sy)), pop_r, max(1, int(5 * (1.0 - p_t))))
            pygame.draw.circle(surface, WHITE, (int(sx), int(sy)), max(4, int(pop_r * 0.78)), max(1, int(2 * (1.0 - p_t))))

        draw_bird_artwork(surface, self.bird_key, sx, sy, self.radius, angle_rad=angle, state=st)

        # Crisp floating character Name tag on airborne birds!
        if self.launched and not self.dying and not self.is_clone:
            is_gojo = self.bird_key == "gojo"
            is_sukuna = self.bird_key == "sukuna"
            is_yami = self.bird_key == "yami"
            is_yuno = self.bird_key == "yuno"
            is_asta = self.bird_key == "asta"
            is_divine = self.bird_key in ("solaris", "seraph", "zeus", "hades", "athena", "chronos", "aether")
            lbl_col = (
                (148, 242, 255)
                if is_gojo
                else (
                    (255, 112, 124)
                    if is_sukuna
                    else (
                        (204, 136, 255)
                        if is_yami
                        else (
                            (112, 255, 178)
                            if is_yuno
                            else ((255, 68, 86) if is_asta else (GOLD if is_divine else WHITE))
                        )
                    )
                )
            )
            if is_yuno and getattr(self, "spirit_dive", False):
                tag_name = "Spirit Dive Yuno"
            elif is_asta and getattr(self, "devil_union", False):
                tag_name = "Devil Union Asta"
            else:
                tag_name = self.name
            nm = render_outlined_text(tag_name, get_font(12, bold=True), lbl_col, outline_width=2)
            if sy < -self.radius and 24 <= sx <= SCREEN_WIDTH - 24:
                # Off-screen high-arc sky indicator cleanly below top HUD bar!
                ind_y = 122 if sx <= 955 else 68
                ix = int(sx)
                arrow = [(ix, ind_y - 10), (ix - 9, ind_y + 2), (ix + 9, ind_y + 2)]
                pygame.draw.polygon(surface, (24, 28, 38), [(ix, ind_y - 12), (ix - 11, ind_y + 4), (ix + 11, ind_y + 4)])
                pygame.draw.polygon(surface, self.primary_color, arrow)
                pygame.draw.polygon(surface, WHITE, arrow, 1)
                surface.blit(nm, nm.get_rect(center=(ix, ind_y + 14)))
            else:
                surface.blit(nm, nm.get_rect(center=(int(sx), int(sy - self.radius - 27))))


# ======================================================================
# LIMITED COLLAB + 6 DIVINE GUARDIANS + CORE COSMIC BIRDS
# ======================================================================

class GojoBird(Bird):
    """Cosmic Bird X Jujutsu Kaisen: Gojo Satoru — Domain Expansion selecting 1 of 3 Overpowered Limitless Arts!"""

    bird_key = "gojo"
    name = "Gojo Satoru"
    classification = "Cosmic Bird X Jujutsu Kaisen"
    ability_name = "Domain Expansion"
    ability_hint = "Casts 1 random Art: Infinite Void, Modified Barriers, or Hollow Purple!"
    strength_hint = "3 Overpowered Limitless Arts"
    base_radius = 22.0
    base_mass = 4.6
    primary_color = (116, 226, 255)
    material_multipliers = {
        "glass": 3.0,
        "wood": 3.0,
        "stone": 3.0,
        "reinforced": 3.0,
        "iron": 3.0,
        "obsidian_block": 3.0,
        "titanium": 3.0,
        "mythril": 3.0,
        "tnt": 2.5,
    }
    DOMAIN_SKILLS: tuple[str, str, str] = ("infinite_void", "modified_barriers", "hollow_purple")

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.domain_effect: object | None = None
        self.chosen_skill: str | None = None
        self.domain_done = False

    def can_activate_ability(self) -> bool:
        return self.launched and self.alive and not self.ability_used and not self.dying

    def _pick_domain_skill(self, game: Game) -> str:
        forced = getattr(game, "_gojo_forced_skill", None)
        if forced in self.DOMAIN_SKILLS:
            return str(forced)
        bag: list[str] = getattr(game, "_gojo_skill_bag", [])
        if not bag:
            bag = list(self.DOMAIN_SKILLS)
            random.shuffle(bag)
            game._gojo_skill_bag = bag  # type: ignore[attr-defined]
        return bag.pop(0)

    def _do_ability(self, game: Game) -> None:
        from entities import GojoDomainEffect

        px, py = self.get_pos()
        chosen = self._pick_domain_skill(game)
        self.chosen_skill = chosen
        self.domain_done = False

        # Cancel Gojo's momentum & suspend him dramatically in mid-air while his Domain expands!
        if self.body is not None:
            self.body.velocity = (0.0, 0.0)
            self.body.angular_velocity = 0.0
            self.body.angle = 0.0

        dom = GojoDomainEffect(self, chosen, px, py, game)
        self.domain_effect = dom
        game.gojo_domains.append(dom)

        # Initial Limitless aura gather as the 3 Domain cards fan out overhead!
        game.particles.spawn_ring(px, py, 145.0, (124, 232, 255), duration=0.34, width=6, fill_alpha=68)
        game.particles.spawn_ring(px, py, 95.0, WHITE, duration=0.26, width=4, fill_alpha=75)
        game.particles.spawn_feathers(px, py, (132, 236, 255), count=14)
        game.particles.add_shake(6.0)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if self.domain_effect is not None and not getattr(self.domain_effect, "alive", False):
            self.domain_effect = None
            self.domain_done = True
            self.has_collided = True
            self.low_speed_time = 0.9

    def is_settled(self) -> bool:
        if self.domain_effect is not None and getattr(self.domain_effect, "alive", False):
            return False
        if self.domain_done:
            return True
        return super().is_settled()

    def _visual_state(self) -> dict:
        in_domain = self.domain_effect is not None and getattr(self.domain_effect, "alive", False)
        return {
            "six_eyes": in_domain or self.ability_used or (self.launched and not self.has_collided),
            "war_cry": in_domain or (self.launched and not self.has_collided),
        }


class SukunaBird(Bird):
    """Cosmic Bird X Jujutsu Kaisen: Cursed Sukuna — Domain Expansion selecting 1 of 2 King of Curses Arts!"""

    bird_key = "sukuna"
    name = "Cursed Sukuna"
    classification = "Cosmic Bird X Jujutsu Kaisen"
    ability_name = "Domain Expansion"
    ability_hint = "Casts 1 Art: Malevolent Shrine (10s slash storm) or Divine Flame (Fuga Bow)!"
    strength_hint = "King of Curses • 10s Shrine & Divine Flame"
    base_radius = 23.0
    base_mass = 4.8
    primary_color = (242, 48, 68)
    material_multipliers = {
        "glass": 3.0,
        "wood": 3.0,
        "stone": 3.0,
        "reinforced": 3.0,
        "iron": 3.0,
        "obsidian_block": 3.0,
        "titanium": 3.0,
        "mythril": 3.0,
        "tnt": 2.5,
    }
    DOMAIN_SKILLS: tuple[str, str] = ("malevolent_shrine", "divine_flame")

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.domain_effect: object | None = None
        self.chosen_skill: str | None = None
        self.domain_done = False

    def can_activate_ability(self) -> bool:
        return self.launched and self.alive and not self.ability_used and not self.dying

    def _pick_domain_skill(self, game: Game) -> str:
        forced = getattr(game, "_sukuna_forced_skill", None)
        if forced in self.DOMAIN_SKILLS:
            return str(forced)
        bag: list[str] = getattr(game, "_sukuna_skill_bag", [])
        if not bag:
            bag = list(self.DOMAIN_SKILLS)
            random.shuffle(bag)
            game._sukuna_skill_bag = bag  # type: ignore[attr-defined]
        return bag.pop(0)

    def _do_ability(self, game: Game) -> None:
        from entities import SukunaDomainEffect

        px, py = self.get_pos()
        chosen = self._pick_domain_skill(game)
        self.chosen_skill = chosen
        self.domain_done = False

        if self.body is not None:
            self.body.velocity = (0.0, 0.0)
            self.body.angular_velocity = 0.0
            self.body.angle = 0.0

        dom = SukunaDomainEffect(self, chosen, px, py, game)
        self.domain_effect = dom
        game.sukuna_domains.append(dom)

        # Initial King of Curses dark-crimson aura gather as the 2 Domain cards fan out overhead!
        game.particles.spawn_ring(px, py, 150.0, (242, 42, 62), duration=0.34, width=7, fill_alpha=72)
        game.particles.spawn_ring(px, py, 95.0, (255, 168, 48), duration=0.26, width=4, fill_alpha=75)
        game.particles.spawn_feathers(px, py, (242, 48, 68), count=14)
        game.particles.add_shake(7.0)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if self.domain_effect is not None and not getattr(self.domain_effect, "alive", False):
            self.domain_effect = None
            self.domain_done = True
            self.has_collided = True
            self.low_speed_time = 0.9

    def is_settled(self) -> bool:
        if self.domain_effect is not None and getattr(self.domain_effect, "alive", False):
            return False
        if self.domain_done:
            return True
        return super().is_settled()

    def _visual_state(self) -> dict:
        in_domain = self.domain_effect is not None and getattr(self.domain_effect, "alive", False)
        return {
            "domain_active": in_domain,
            "war_cry": in_domain or (self.launched and not self.has_collided),
        }


class YamiBird(Bird):
    """LIMITED COLLAB — Cosmic Bird X Black Clover: Captain Yami Sukehiro!
    - Normal Yami: Dark Magic (2 Cards) — Redesigned Dimension Slash Equinox | Black Moon (5.0s Black Hole)!
    - Click Yami on the slingshot BEFORE launching to awaken DEVIL UNION: SUPREME DEVIL ADRAMELECH (4 Horns)!
    - Devil Union Yami: Dark-Light Magic (2 Cards):
        1. Dark-Light Magic: Dimension Slash Final Equinox (2 gigantic continuous Light & Dark slashes!)
        2. Dark-Light Magic: Death Thrust (Dark-Light magic sword double-blowout super-cannon!)
    """

    bird_key = "yami"
    name = "Yami Sukihero"
    classification = "Cosmic Bird X Black Clover"
    ability_name = "Dark Magic / Devil Union"
    ability_hint = "Normal: Equinox • Black Moon (5s) | Click Yami on Slingshot -> DEVIL UNION: ADRAMELECH!"
    strength_hint = "Click on Slingshot -> DEVIL UNION: ADRAMELECH!"
    base_radius = 23.0
    base_mass = 4.9
    primary_color = (156, 62, 242)
    material_multipliers = {
        "glass": 3.0,
        "wood": 3.0,
        "stone": 3.0,
        "reinforced": 3.0,
        "iron": 3.0,
        "obsidian_block": 3.0,
        "titanium": 3.0,
        "mythril": 3.0,
        "tnt": 2.5,
    }
    DARK_MAGIC_SKILLS: tuple[str, str] = ("dimension_slash_equinox", "black_moon")
    DEVIL_UNION_SKILLS: tuple[str, str] = ("final_equinox", "death_thrust")
    TRANSFORM_DUR: float = 2.05

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.devil_union = False
        self.devil_transform_timer = 0.0
        self.dark_magic_effect: object | None = None
        self.chosen_skill: str | None = None
        self.dark_magic_done = False

    def activate_devil_union(self, game: Game) -> bool:
        """Transform Yami on the slingshot into God-Tier DEVIL UNION: SUPREME DEVIL ADRAMELECH!"""
        if self.launched or not self.alive or self.devil_union:
            return False
        self.devil_union = True
        self.devil_transform_timer = self.TRANSFORM_DUR
        self.impact_squash_timer = 0.38
        px, py = self.get_pos()
        game.sounds.play("yami_devil_union", volume=1.0, cooldown=0.0)
        game.particles.spawn_ring(px, py, 320.0, (186, 62, 255), duration=0.74, width=11, fill_alpha=88)
        game.particles.spawn_ring(px, py, 240.0, (255, 224, 92), duration=0.60, width=9, fill_alpha=96)
        game.particles.spawn_ring(px, py, 145.0, (12, 5, 24), duration=0.46, width=8, fill_alpha=128)
        game.particles.spawn_ring(px, py, 96.0, WHITE, duration=0.34, width=5, fill_alpha=145)
        game.particles.spawn_yami_dark_light_burst(px, py, radius=62.0, mode="eclipse")
        game.particles.spawn_feathers(px, py, (192, 72, 255), count=26)
        game.particles.spawn_feathers(px, py, (255, 224, 96), count=24)
        game.particles.spawn_text(px, py - 90.0, "DEVIL UNION: ADRAMELECH!", (255, 228, 118), size=31, duration=1.65)
        game.particles.add_shake(20.0)
        return True

    def can_activate_ability(self) -> bool:
        return self.launched and self.alive and not self.ability_used and not self.dying

    def _pick_dark_magic_skill(self, game: Game) -> str:
        pool = self.DEVIL_UNION_SKILLS if self.devil_union else self.DARK_MAGIC_SKILLS
        forced = getattr(game, "_yami_forced_skill", None)
        if forced in pool:
            return str(forced)
        bag_attr = "_yami_du_skill_bag" if self.devil_union else "_yami_skill_bag"
        bag: list[str] = getattr(game, bag_attr, [])
        if not bag:
            bag = list(pool)
            random.shuffle(bag)
            setattr(game, bag_attr, bag)
        return bag.pop(0)

    def _do_ability(self, game: Game) -> None:
        from entities import YamiDarkMagicEffect

        px, py = self.get_pos()
        chosen = self._pick_dark_magic_skill(game)
        self.chosen_skill = chosen
        self.dark_magic_done = False

        if self.body is not None:
            self.body.velocity = (0.0, 0.0)
            self.body.angular_velocity = 0.0
            self.body.angle = 0.0

        eff = YamiDarkMagicEffect(self, chosen, px, py, game, is_devil_union=self.devil_union)
        self.dark_magic_effect = eff
        game.yami_dark_magics.append(eff)

        if self.devil_union:
            game.particles.spawn_ring(px, py, 195.0, (255, 224, 96), duration=0.40, width=8, fill_alpha=86)
            game.particles.spawn_ring(px, py, 140.0, (186, 62, 255), duration=0.34, width=7, fill_alpha=92)
            game.particles.spawn_yami_dark_light_burst(px, py, radius=38.0, mode="eclipse")
            game.particles.add_shake(10.5)
        else:
            game.particles.spawn_ring(px, py, 155.0, (162, 58, 255), duration=0.34, width=7, fill_alpha=76)
            game.particles.spawn_ring(px, py, 98.0, (24, 12, 42), duration=0.28, width=5, fill_alpha=95)
            game.particles.spawn_feathers(px, py, (166, 68, 255), count=14)
            game.particles.add_shake(7.5)

    def tick_idle_animation(self, dt: float) -> None:
        super().tick_idle_animation(dt)
        if self.devil_transform_timer > 0.0:
            self.devil_transform_timer = max(0.0, self.devil_transform_timer - dt)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if self.devil_transform_timer > 0.0:
            self.devil_transform_timer = max(0.0, self.devil_transform_timer - dt)
        if self.dark_magic_effect is not None and not getattr(self.dark_magic_effect, "alive", False):
            self.dark_magic_effect = None
            self.dark_magic_done = True
            self.has_collided = True
            self.low_speed_time = 0.9

    def is_settled(self) -> bool:
        if self.dark_magic_effect is not None and getattr(self.dark_magic_effect, "alive", False):
            return False
        if self.dark_magic_done:
            return True
        return super().is_settled()

    def _visual_state(self) -> dict:
        in_dark = self.dark_magic_effect is not None and getattr(self.dark_magic_effect, "alive", False)
        return {
            "war_cry": in_dark or self.devil_transform_timer > 0.0 or (self.launched and not self.has_collided),
            "dark_magic": in_dark,
            "devil_union": self.devil_union,
            "devil_transform": self.devil_transform_timer,
        }

    def draw_transform_backdrop(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        """God-tier full-screen Dark-Light Total Eclipse, colossal Supreme Devil Adramelech manifestation (4 Horns + Pocket Wings), Qliphoth Seal & Eclipse Lightning!"""
        if not self.alive or self.devil_transform_timer <= 0.0:
            return
        dur = max(0.01, self.TRANSFORM_DUR)
        prog = max(0.0, min(1.0, 1.0 - (self.devil_transform_timer / dur)))
        env = min(1.0, prog / 0.13) * min(1.0, (1.0 - prog) / 0.24)
        if env <= 0.02:
            return

        px, py = self.get_pos()
        sx = max(80.0, min(SCREEN_WIDTH - 80.0, px - cam_x))
        sy = max(80.0, min(SCREEN_HEIGHT - 80.0, py))
        c_blk = (6, 4, 14)
        c_vio = (176, 68, 255)
        c_gld = (255, 234, 142)
        c_wht = (255, 253, 245)

        bg = _get_trans_fs(0)
        # Deep High-Contrast Black Clover Manga/Anime Pitch-Dark Eclipse Night Sky (ZERO muddy beige!)
        bg.fill((4, 2, 12, max(0, min(255, int(238 * env)))))
        # Subtle Royal-Violet Dark Magic Nebula swirling behind the left horizon
        for ni in range(5):
            nx_c = int(sx - 140 + ni * 110 + math.cos(anim_time * 1.5 + ni) * 26)
            ny_c = int(150 + (ni % 3) * 90)
            pygame.draw.circle(bg, (88, 24, 182, max(0, min(255, int(44 * env)))), (nx_c, ny_c), 126)
        # Crystalline Pure-White & Pale-Gold Celestial Light Shafts piercing diagonally through the abyssal night!
        for gi in range(5):
            rx0 = int(SCREEN_WIDTH * 0.44 + gi * 176 + math.sin(anim_time * 1.4 + gi) * 24)
            pygame.draw.polygon(bg, (255, 252, 232, max(0, min(255, int(22 * env)))), [(rx0, 0), (rx0 + 58, 0), (rx0 + 178, GROUND_Y), (rx0 + 96, GROUND_Y)])
            pygame.draw.line(bg, (255, 254, 244, max(0, min(255, int(52 * env)))), (rx0 + 29, 0), (rx0 + 137, GROUND_Y), 2)

        # 1. RAZOR-SHARP DARK-LIGHT TOTAL ECLIPSE BLAZING HIGH ABOVE THE ARENA!
        ecl_x, ecl_y = int(sx + 230), 118
        ecl_r = int(76 * (0.45 + 0.55 * min(1.0, prog / 0.28)))
        pygame.draw.circle(bg, (*c_gld, max(0, min(255, int(36 * env)))), (ecl_x, ecl_y), int(ecl_r * 2.05))
        pygame.draw.circle(bg, (*c_vio, max(0, min(255, int(68 * env)))), (ecl_x, ecl_y), int(ecl_r * 1.44))
        pygame.draw.circle(bg, (*c_wht, max(0, min(255, int(156 * env)))), (ecl_x, ecl_y), int(ecl_r * 1.10))
        pygame.draw.circle(bg, (*c_blk, max(0, min(255, int(252 * env)))), (ecl_x, ecl_y), ecl_r)
        pygame.draw.circle(bg, (*c_wht, max(0, min(255, int(242 * env)))), (ecl_x, ecl_y), ecl_r, 3)
        for k in range(24):
            a_c = anim_time * 0.45 + k * (math.tau / 24.0)
            r1 = ecl_r * 1.12
            r2 = ecl_r * (1.82 + 0.20 * math.sin(anim_time * 6.0 + k))
            rc = c_wht if k % 2 == 0 else c_vio
            pygame.draw.line(bg, (*rc, max(0, min(255, int(112 * env)))), (ecl_x + math.cos(a_c) * r1, ecl_y + math.sin(a_c) * r1), (ecl_x + math.cos(a_c) * r2, ecl_y + math.sin(a_c) * r2), 2)

        # 2. GIANT ROTATING QLIPHOTH DARK-LIGHT SEAL INSCRIBED BEHIND SUPREME DEVIL ADRAMELECH!
        gate_r = int(218 * (0.42 + 0.58 * min(1.0, prog / 0.28)))
        ad_cx = min(SCREEN_WIDTH - 240.0, sx + 265.0)
        ad_cy = 432.0
        ga = max(0, min(255, int(124 * env)))
        pygame.draw.circle(bg, (22, 8, 50, max(0, min(255, int(68 * env)))), (int(ad_cx), int(ad_cy)), gate_r)
        pygame.draw.arc(bg, (*c_vio, ga), (int(ad_cx - gate_r), int(ad_cy - gate_r), gate_r * 2, gate_r * 2), math.pi * 0.5, math.pi * 1.5, 4)
        pygame.draw.arc(bg, (*c_wht, ga), (int(ad_cx - gate_r), int(ad_cy - gate_r), gate_r * 2, gate_r * 2), -math.pi * 0.5, math.pi * 0.5, 4)
        pygame.draw.circle(bg, (*c_gld, max(0, min(255, int(88 * env)))), (int(ad_cx), int(ad_cy)), int(gate_r * 0.80), 2)
        for off_s, scol in ((0.0, c_vio), (math.pi / 3.0, c_gld)):
            tri = [(ad_cx + math.cos(anim_time * (0.9 if off_s == 0.0 else -0.9) + off_s + k * (math.tau / 3.0)) * gate_r * 0.78, ad_cy + math.sin(anim_time * (0.9 if off_s == 0.0 else -0.9) + off_s + k * (math.tau / 3.0)) * gate_r * 0.78) for k in range(3)]
            pygame.draw.polygon(bg, (*scol, ga), tri, 2)

        # 3. TOWERING UNOBSTRUCTED HIGH-DETAIL ANIME SUPREME DEVIL ADRAMELECH MANIFESTING HEROICALLY BESIDE YAMI (cleanly below the cut-in banner)!
        ad_u = min(1.0, max(0.0, (prog - 0.06) / 0.24))
        if ad_u > 0.02:
            ad_al = max(0, min(255, int(246 * env * ad_u)))
            _draw_adramelech_devil(bg, ad_cx, ad_cy - (1.0 - ad_u) * 44.0, scale=4.25 * (0.78 + 0.22 * ad_u), anim_t=anim_time * 1.25, alpha=ad_al)
            # Glowing Twin Dark-Light Pact Tether Arc linking Supreme Devil Adramelech's chest directly into Yami!
            teth_pts = []
            for tk in range(13):
                fu_t = tk / 12.0
                tx_t = ad_cx + (sx - ad_cx) * fu_t
                ty_t = (ad_cy + 14.0) + (sy - (ad_cy + 14.0)) * fu_t - math.sin(fu_t * math.pi) * 48.0 + math.sin(fu_t * 10.0 - anim_time * 18.0) * 8.0
                teth_pts.append((tx_t, ty_t))
            pygame.draw.lines(bg, (*c_vio, max(0, min(255, int(186 * env * ad_u)))), False, teth_pts, 8)
            pygame.draw.lines(bg, (*c_gld, max(0, min(255, int(224 * env * ad_u)))), False, teth_pts, 4)
            pygame.draw.lines(bg, (*c_wht, max(0, min(255, int(248 * env * ad_u)))), False, teth_pts, 2)

        # 4. TWIN-POLARITY FORKED ECLIPSE LIGHTNING BOLTS (Dark-Violet & Pure Celestial White-Gold!)
        rng_s = random.Random(int(anim_time * 13.0) * 853 + 19)
        for bi in range(6):
            bx_l = rng_s.uniform(70.0, SCREEN_WIDTH - 70.0)
            lpts = [(bx_l + rng_s.uniform(-38.0, 38.0), (k / 10.0) * GROUND_Y) for k in range(11)]
            is_light_b = (bi % 2 == 1)
            pygame.draw.lines(bg, (*c_blk, max(0, min(255, int(172 * env)))), False, lpts, 6)
            pygame.draw.lines(bg, (*(c_gld if is_light_b else c_vio), max(0, min(255, int(196 * env)))), False, lpts, 3)
            pygame.draw.lines(bg, (*c_wht, max(0, min(255, int(188 * env)))), False, lpts, 1)

        # 5. Crisp Manga Radial Anime Speed-Lines zooming toward Yami!
        if 0.14 <= prog <= 0.80:
            sl_env = math.sin(((prog - 0.14) / 0.66) * math.pi)
            for li in range(36):
                ang_l = li * (math.tau / 36.0) + math.sin(anim_time * 8.0 + li) * 0.025
                r_in = 152.0 + (li % 4) * 26.0 - sl_env * 30.0
                p1 = (sx + math.cos(ang_l) * r_in, sy + math.sin(ang_l) * r_in)
                p2 = (sx + math.cos(ang_l) * 980.0, sy + math.sin(ang_l) * 980.0)
                lcol = c_wht if li % 3 == 0 else (c_gld if li % 2 == 0 else c_vio)
                pygame.draw.line(bg, (*lcol, max(0, min(255, int(74 * sl_env * env)))), p1, p2, 2 if li % 4 == 0 else 1)

        # 6. 52 Rising Dark-Light Eclipse Sparks across the arena!
        for mi in range(52):
            mx = (mi * 65.0 + math.sin(anim_time * 3.0 + mi) * 30.0) % SCREEN_WIDTH
            my = (GROUND_Y - ((anim_time * (96.0 + (mi % 5) * 26.0) + mi * 41.0) % GROUND_Y))
            mc = c_wht if mi % 3 == 0 else (c_gld if mi % 2 == 0 else c_vio)
            pygame.draw.circle(bg, (*mc, max(0, min(255, int(188 * env)))), (int(mx), int(my)), 2 + (mi % 2))

        surface.blit(bg, (0, 0))

    def draw_transform_foreground(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        """God-tier Polarity-Inversion Climax Flash, Obsidian-Gold Letterbox Bars & DEVIL UNION: ADRAMELECH Cut-In Banner!"""
        if not self.alive or self.devil_transform_timer <= 0.0:
            return
        dur = max(0.01, self.TRANSFORM_DUR)
        prog = max(0.0, min(1.0, 1.0 - (self.devil_transform_timer / dur)))
        env = min(1.0, prog / 0.13) * min(1.0, (1.0 - prog) / 0.24)
        if env <= 0.02:
            return

        c_vio = (196, 82, 255)
        c_gld = (255, 224, 96)
        c_wht = (255, 252, 236)
        fg = _get_trans_fs(1)

        # 1. Crisp Brief Sakuga Polarity-Inversion Flash (0.18->0.34 ONLY — keeps main transformation pitch-dark & razor sharp!)
        if 0.18 <= prog <= 0.34:
            fl_u = math.sin(((prog - 0.18) / 0.16) * math.pi)
            if prog < 0.26:
                pygame.draw.rect(fg, (6, 2, 14, max(0, min(255, int(124 * fl_u)))), (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))
            else:
                pygame.draw.rect(fg, (255, 253, 244, max(0, min(255, int(72 * fl_u)))), (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))

        # 2. Obsidian-Gold & Violet Anime Letterbox Bars
        bar_h = int(26 * min(1.0, prog / 0.12) * min(1.0, (1.0 - prog) / 0.22))
        if bar_h >= 2:
            pygame.draw.rect(fg, (8, 3, 16, int(230 * env)), (0, 0, SCREEN_WIDTH, bar_h))
            pygame.draw.rect(fg, (8, 3, 16, int(230 * env)), (0, SCREEN_HEIGHT - bar_h, SCREEN_WIDTH, bar_h))
            pygame.draw.line(fg, (*c_gld, int(244 * env)), (0, bar_h), (SCREEN_WIDTH // 2, bar_h), 2)
            pygame.draw.line(fg, (*c_vio, int(244 * env)), (SCREEN_WIDTH // 2, bar_h), (SCREEN_WIDTH, bar_h), 2)
            pygame.draw.line(fg, (*c_vio, int(244 * env)), (0, SCREEN_HEIGHT - bar_h), (SCREEN_WIDTH // 2, SCREEN_HEIGHT - bar_h), 2)
            pygame.draw.line(fg, (*c_gld, int(244 * env)), (SCREEN_WIDTH // 2, SCREEN_HEIGHT - bar_h), (SCREEN_WIDTH, SCREEN_HEIGHT - bar_h), 2)

        # 3. DEVIL UNION: SUPREME DEVIL ADRAMELECH Cut-In Banner (cleanly below Boss/Mini-Boss HP bar at by=178!)
        if 0.14 <= prog <= 0.88:
            b_u = min(1.0, (prog - 0.14) / 0.12) * min(1.0, (0.88 - prog) / 0.18)
            slide = (1.0 - min(1.0, (prog - 0.14) / 0.14)) ** 3
            by = 178
            bh = 76
            pygame.draw.rect(fg, (10, 4, 22, int(230 * b_u)), (0, by, SCREEN_WIDTH, bh))
            pygame.draw.rect(fg, (76, 20, 128, int(68 * b_u)), (0, by, SCREEN_WIDTH // 2, bh // 2))
            pygame.draw.rect(fg, (148, 108, 24, int(68 * b_u)), (SCREEN_WIDTH // 2, by, SCREEN_WIDTH // 2, bh // 2))
            pygame.draw.line(fg, (*c_vio, int(250 * b_u)), (0, by), (SCREEN_WIDTH // 2, by), 3)
            pygame.draw.line(fg, (*c_gld, int(250 * b_u)), (SCREEN_WIDTH // 2, by), (SCREEN_WIDTH, by), 3)
            pygame.draw.line(fg, (*c_gld, int(250 * b_u)), (0, by + bh), (SCREEN_WIDTH // 2, by + bh), 3)
            pygame.draw.line(fg, (*c_vio, int(250 * b_u)), (SCREEN_WIDTH // 2, by + bh), (SCREEN_WIDTH, by + bh), 3)
            # Crackling Dark-Light streaks streaming inside banner
            rng_b = random.Random(int(anim_time * 18.0) * 131 + 9)
            for si in range(6):
                sx_s = int(((anim_time * (640 + si * 105) + si * 215) % (SCREEN_WIDTH + 320)) - 220)
                bpts = [(sx_s + k * 34, by + 10 + si * 11 + rng_b.uniform(-4, 4)) for k in range(6)]
                scol = c_gld if si % 2 == 0 else c_vio
                pygame.draw.lines(fg, (*scol, int(156 * b_u)), False, bpts, 2)

            # Twin Rotating 4-Horned Dark-Light Eclipse Seals flanking the banner!
            for idx_s, scx in enumerate((SCREEN_WIDTH // 2 - 368, SCREEN_WIDTH // 2 + 368)):
                scy = by + bh // 2
                pygame.draw.circle(fg, (10, 4, 20, int(240 * b_u)), (scx, scy), 29)
                pygame.draw.arc(fg, (*c_vio, int(248 * b_u)), (scx - 29, scy - 29, 58, 58), anim_time * 2.8, anim_time * 2.8 + math.pi, 3)
                pygame.draw.arc(fg, (*c_gld, int(248 * b_u)), (scx - 29, scy - 29, 58, 58), anim_time * 2.8 + math.pi, anim_time * 2.8 + math.tau, 3)
                # Mini 4-horned silhouette emblem inside each seal!
                pygame.draw.circle(fg, (18, 10, 32, int(245 * b_u)), (scx, scy + 4), 10)
                for hside in (-1, 1):
                    pygame.draw.line(fg, (*(c_gld if hside > 0 else c_vio), int(250 * b_u)), (scx + hside * 4, scy - 4), (scx + hside * 10, scy - 19), 3)
                    pygame.draw.line(fg, (*(c_gld if hside > 0 else c_vio), int(250 * b_u)), (scx + hside * 8, scy - 1), (scx + hside * 17, scy - 13), 2)

            s_main = render_outlined_text("DEVIL UNION: SUPREME DEVIL ADRAMELECH", get_font(26, bold=True), c_gld, outline_color=(12, 4, 24), outline_width=3)
            s_sub = render_outlined_text("DARK-LIGHT MAGIC AWAKENED  •  FINAL EQUINOX (2 GIGANTIC SLASHES) & DOUBLE DEATH THRUST!", get_font(12, bold=True), c_wht, outline_color=(12, 4, 24), outline_width=2)
            s_main.set_alpha(max(0, min(255, int(255 * b_u))))
            s_sub.set_alpha(max(0, min(255, int(255 * b_u))))
            ox_sl = int(slide * 145.0)
            fg.blit(s_main, s_main.get_rect(center=(SCREEN_WIDTH // 2 - ox_sl, by + 27)))
            fg.blit(s_sub, s_sub.get_rect(center=(SCREEN_WIDTH // 2 + ox_sl, by + 57)))

        surface.blit(fg, (0, 0))

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if not self.alive:
            return
        px, py = self.get_pos()
        sx = px - cam_x
        sy = py

        # 1. GOD-TIER 3-STAGE SUPREME DEVIL ADRAMELECH DEVIL UNION AWAKENING CENTERPIECE!
        if self.devil_transform_timer > 0.0 and -380 <= sx <= SCREEN_WIDTH + 380:
            dur = max(0.01, self.TRANSFORM_DUR)
            prog = max(0.0, min(1.0, 1.0 - (self.devil_transform_timer / dur)))
            env = min(1.0, prog / 0.13) * min(1.0, (1.0 - prog) / 0.24)
            pw, ph = 380, 570
            pil = pygame.Surface((pw * 2, ph), pygame.SRCALPHA)
            pc = pw
            cy_y = ph - 74
            c_blk, c_vio, c_gld, c_wht = (10, 4, 22), (192, 72, 255), (255, 224, 92), (255, 252, 236)

            # A. 3-TIER 3D-FORESHORTENED ROTATING QLIPHOTH DARK-LIGHT RITUAL CIRCLE beneath Yami!
            arr_u = min(1.0, prog / 0.24)
            arr_r = 56.0 + 136.0 * (1.0 - (1.0 - arr_u) ** 2)
            arr_ry = arr_r * 0.34
            for ring_sc, rcol, rw in ((1.0, c_blk, 8), (1.0, c_vio, 3), (0.80, c_gld, 3), (0.56, c_wht, 2)):
                rx_i = max(4, int(arr_r * ring_sc))
                ry_i = max(2, int(arr_ry * ring_sc))
                pygame.draw.ellipse(pil, (*rcol, max(0, min(255, int(242 * env)))), (pc - rx_i, cy_y - ry_i, rx_i * 2, ry_i * 2), rw)
            # Counter-rotating Dark & Light Hexagram projected on ground!
            for off_s, hcol, hdir in ((0.0, c_vio, 1.0), (math.pi / 3.0, c_gld, -1.0)):
                tri3d = [
                    (pc + math.cos(self.anim_time * 2.1 * hdir + off_s + k * (math.tau / 3.0)) * (arr_r * 0.92),
                     cy_y + math.sin(self.anim_time * 2.1 * hdir + off_s + k * (math.tau / 3.0)) * (arr_ry * 0.92))
                    for k in range(3)
                ]
                pygame.draw.polygon(pil, (*hcol, max(0, min(255, int(232 * env)))), tri3d, 2)
            # 8 Orbiting Alternating Eclipse Moon & Sun Nodes around the ritual ring!
            for nk in range(8):
                na = self.anim_time * 2.0 + nk * (math.tau / 8.0)
                nx_p = int(pc + math.cos(na) * (arr_r * 0.88))
                ny_p = int(cy_y + math.sin(na) * (arr_ry * 0.88))
                if nk % 2 == 0:
                    pygame.draw.circle(pil, (*c_gld, max(0, min(255, int(244 * env)))), (nx_p, ny_p), 5)
                else:
                    pygame.draw.circle(pil, (*c_vio, max(0, min(255, int(244 * env)))), (nx_p, ny_p), 5)
                    pygame.draw.circle(pil, (*c_blk, max(0, min(255, int(250 * env)))), (nx_p, ny_p), 3)

            # B. STAGE 1 (0.00 -> 0.38): 14 Converging Yin-Yang Dark & Light Mana Streams spiraling INTO Yami!
            if prog < 0.38:
                conv_u = prog / 0.38
                conv_a = math.sin(conv_u * math.pi)
                for ci in range(14):
                    ang_c = ci * (math.tau / 14.0) + (conv_u * 4.2 if ci % 2 == 0 else -conv_u * 4.2)
                    r_start = 264.0 * (1.0 - conv_u * 0.88)
                    pts_c = []
                    for k in range(7):
                        f = k / 6.0
                        rr = r_start + 84.0 * f
                        aa = ang_c + (0.55 if ci % 2 == 0 else -0.55) * f
                        pts_c.append((pc + math.cos(aa) * rr, cy_y - 18 + math.sin(aa) * rr * 0.65))
                    ccol = c_gld if ci % 2 == 0 else c_vio
                    pygame.draw.lines(pil, (*c_blk, max(0, min(255, int(218 * conv_a)))), False, pts_c, 6)
                    pygame.draw.lines(pil, (*ccol, max(0, min(255, int(248 * conv_a)))), False, pts_c, 3)
                    pygame.draw.circle(pil, (*c_wht, max(0, min(255, int(248 * conv_a)))), (int(pts_c[0][0]), int(pts_c[0][1])), 4)

            # C. SLEEK 4-LAYER ERUPTING DARK-LIGHT ECLIPSE PILLAR (High-Contrast Pitch-Black, Violet & Pearl-White!)
            pil_u = min(1.0, max(0.0, (prog - 0.08) / 0.22))
            if pil_u > 0.02:
                for bw, tw, turb, col_rgb, al_f in (
                    (52.0, 146.0, 20.0, c_blk, 168),
                    (36.0, 96.0, 15.0, c_vio, 134),
                    (18.0, 48.0, 8.0, (255, 246, 198), 146),
                    (7.0, 18.0, 3.0, c_wht, 224),
                ):
                    lp_v, rp_v = [], []
                    for k in range(20):
                        f = k / 19.0
                        yy = cy_y + 14 - f * (cy_y + 14)
                        wob = math.sin(f * 20.0 - self.anim_time * 36.0) * turb * (0.26 + 0.74 * f)
                        hw = (bw + (tw - bw) * (f ** 1.25) + wob) * max(0.28, env * pil_u)
                        lp_v.append((pc - hw, yy))
                        rp_v.append((pc + hw, yy))
                    pygame.draw.polygon(pil, (*col_rgb, max(0, min(255, int(al_f * env * pil_u)))), lp_v + list(reversed(rp_v)))
                # Twin counter-coiling Dark-Violet & Radiant-Gold Helices climbing the Eclipse Pillar!
                for ph_w, rcol_w in ((0.0, c_gld), (math.pi, c_vio)):
                    rib_v = [(pc + math.sin((k / 23.0) * math.tau * 3.4 - self.anim_time * 26.0 + ph_w) * (58.0 + (k / 23.0) * 74.0), cy_y - (k / 23.0) * (cy_y - 10)) for k in range(24)]
                    pygame.draw.lines(pil, (*rcol_w, max(0, min(255, int(238 * env * pil_u)))), False, rib_v, 4)
                # Crackling Dark-Light Lightning bolts snapping along the pillar!
                rng_p = random.Random(int(self.anim_time * 16.0) * 4099 + 17)
                for bi in range(4):
                    bpts = [(pc + rng_p.uniform(-124.0, 124.0) * (0.4 + 0.6 * (k / 13.0)), cy_y - (k / 13.0) * cy_y) for k in range(14)]
                    a_b = max(0, min(255, int(238 * env * pil_u)))
                    pygame.draw.lines(pil, (*c_blk, a_b), False, bpts, 6)
                    pygame.draw.lines(pil, (*(c_gld if bi % 2 == 0 else c_vio), a_b), False, bpts, 2)
                    pygame.draw.lines(pil, (*c_wht, a_b), False, bpts, 1)

            # D. STAGE 2: GODLY SUPREME DEVIL ADRAMELECH MANIFESTATION (Authentic Adramelech Merge + Dark-Light Wings + 4-Horn Crown + Dual Skill Crests!)
            man_u = min(1.0, max(0.0, (prog - 0.16) / 0.24))
            if man_u > 0.02:
                man_ease = 1.0 - (1.0 - man_u) ** 3

                # 1. AUTHENTIC ANIME SUPREME DEVIL ADRAMELECH spiraling down from the Eclipse & fusing INTO Yami!
                merge_u = min(1.0, max(0.0, (prog - 0.13) / 0.37))
                if merge_u < 0.98:
                    sp_ang = merge_u * math.tau * 1.9 + self.anim_time * 2.2
                    sp_rad = (1.0 - merge_u) * 162.0
                    ax_d = pc + math.cos(sp_ang) * sp_rad
                    ay_d = cy_y - 28 - (1.0 - merge_u) * 215.0 + math.sin(sp_ang) * sp_rad * 0.36
                    a_al = max(0, min(255, int(254 * (1.0 - max(0.0, (merge_u - 0.78) / 0.22)) * env)))
                    tr_pts = []
                    for tk in range(14):
                        tu = max(0.0, merge_u - tk * 0.025)
                        ta = tu * math.tau * 1.9 + self.anim_time * 2.2
                        trr = (1.0 - tu) * 162.0
                        tr_pts.append((pc + math.cos(ta) * trr, cy_y - 28 - (1.0 - tu) * 215.0 + math.sin(ta) * trr * 0.36))
                    if len(tr_pts) >= 2:
                        pygame.draw.lines(pil, (*c_blk, int(a_al * 0.78)), False, tr_pts, 18)
                        pygame.draw.lines(pil, (*c_vio, int(a_al * 0.88)), False, tr_pts, 8)
                        pygame.draw.lines(pil, (*c_gld, int(a_al * 0.96)), False, tr_pts, 3)
                    _draw_adramelech_devil(pil, ax_d, ay_d, scale=2.15 - merge_u * 0.65, anim_t=self.anim_time * 1.8, alpha=a_al)

                # 2. SCULPTED SMOOTH CURVED ASYMMETRIC DARK & LIGHT DEVIL UNION WINGS (Zero sawtooth spikes!)
                flap = math.sin(self.anim_time * 9.6) * 12.0
                for side in (-1.0, 1.0):
                    is_light = side > 0
                    sc_w = man_ease
                    w0 = (pc + side * 20, cy_y - 36)
                    w_elb = (pc + side * 128 * sc_w, cy_y - 148 * sc_w + flap * 0.7)
                    w_t1 = (pc + side * 310 * sc_w, cy_y - 178 * sc_w + flap * 1.2)
                    w_b1 = (pc + side * 246 * sc_w, cy_y - 84 * sc_w + flap * 0.7)
                    w_t2 = (pc + side * 296 * sc_w, cy_y - 34 * sc_w + flap * 0.5)
                    w_b2 = (pc + side * 212 * sc_w, cy_y + 2 * sc_w)
                    w_t3 = (pc + side * 238 * sc_w, cy_y + 52 * sc_w - flap * 0.4)
                    w_b3 = (pc + side * 144 * sc_w, cy_y + 40 * sc_w)
                    w_t4 = (pc + side * 136 * sc_w, cy_y + 78 * sc_w - flap * 0.5)
                    w_bot = (pc + side * 26, cy_y + 12)
                    w_pts_o = [w0, w_elb, w_t1, w_b1, w_t2, w_b2, w_t3, w_b3, w_t4, w_bot]
                    fill_w = (255, 246, 208, max(0, min(255, int(156 * env * sc_w)))) if is_light else (10, 6, 22, max(0, min(255, int(206 * env * sc_w))))
                    rim_w = (255, 252, 238, max(0, min(255, int(242 * env * sc_w)))) if is_light else (188, 92, 255, max(0, min(255, int(238 * env * sc_w))))
                    pygame.draw.polygon(pil, fill_w, w_pts_o)
                    if is_light:
                        w_in = [w0, (pc + side * 124 * sc_w, cy_y - 122 * sc_w + flap * 0.6), (pc + side * 264 * sc_w, cy_y - 142 * sc_w + flap), (pc + side * 238 * sc_w, cy_y - 26 * sc_w), (pc + side * 176 * sc_w, cy_y + 34 * sc_w), w_bot]
                        pygame.draw.polygon(pil, (255, 254, 248, max(0, min(255, int(188 * env * sc_w)))), w_in)
                    pygame.draw.lines(pil, rim_w, False, [w0, w_elb, w_t1], 4)
                    for rt in (w_t2, w_t3, w_t4):
                        pygame.draw.line(pil, rim_w, w_elb, rt, 2)
                    pygame.draw.polygon(pil, rim_w, w_pts_o, 2)

                # 3. GIANT SMOOTH CURVED 4-HORN SUPREME DEVIL ADRAMELECH CROWN erupting above Yami!
                cr_y = cy_y - 148 - int(math.sin(self.anim_time * 6.4) * 5)
                for side in (-1.0, 1.0):
                    hcol = c_wht if side > 0 else c_vio
                    hu = _curved_horn_poly(
                        pc + side * 22 * man_ease, cr_y + 12,
                        pc + side * 66 * man_ease, cr_y - 46 * man_ease,
                        pc + side * 46 * man_ease, cr_y - 116 * man_ease,
                        base_half_w=12.0 * man_ease,
                        segs=10,
                    )
                    hl = _curved_horn_poly(
                        pc + side * 52 * man_ease, cr_y + 18,
                        pc + side * 116 * man_ease, cr_y - 12 * man_ease,
                        pc + side * 136 * man_ease, cr_y - 72 * man_ease,
                        base_half_w=9.5 * man_ease,
                        segs=9,
                    )
                    for h_poly in (hu, hl):
                        pygame.draw.polygon(pil, (*c_blk, max(0, min(255, int(234 * env * man_ease)))), h_poly)
                        pygame.draw.polygon(pil, (*hcol, max(0, min(255, int(242 * env * man_ease)))), h_poly, 2)

                # 4. 5 ASCENDING CONCENTRIC DARK-LIGHT ECLIPSE HALO RINGS!
                for hi in range(5):
                    h_prog = (prog * 1.42 + hi * 0.20) % 1.0
                    hy_r = cy_y - 26 - h_prog * (cy_y - 34)
                    hrx = int((66 + hi * 24 + h_prog * 62) * env)
                    hry = max(8, int(hrx * 0.28))
                    ha = max(0, min(255, int(242 * math.sin(h_prog * math.pi) * env)))
                    pygame.draw.ellipse(pil, (*(c_gld if hi % 2 == 0 else c_vio), ha), (pc - hrx, int(hy_r) - hry, max(6, hrx * 2), hry * 2), 4)
                    pygame.draw.ellipse(pil, (*c_wht, max(0, min(255, int(ha * 0.85)))), (pc - int(hrx * 0.86), int(hy_r) - int(hry * 0.86), max(4, int(hrx * 1.72)), max(4, int(hry * 1.72))), 2)

                # 5. 2 ORBITING DUAL-POLARITY SKILL SEALS (Final Equinox Twin Blades & Double Death Thrust Cannon!)
                for wi in range(2):
                    wa = self.anim_time * 3.6 + wi * math.pi
                    wx = pc + math.cos(wa) * (134.0 * man_ease)
                    wy = cy_y - 72 + math.sin(wa) * (40.0 * man_ease)
                    wa_al = max(0, min(255, int(242 * env * man_ease)))
                    pygame.draw.circle(pil, (*c_blk, int(wa_al * 0.82)), (int(wx), int(wy)), 19)
                    pygame.draw.circle(pil, (*(c_gld if wi == 0 else c_vio), wa_al), (int(wx), int(wy)), 19, 2)
                    if wi == 0:  # Crossed Dark & Light Final Equinox Katanas!
                        pygame.draw.line(pil, (*c_gld, wa_al), (wx - 11, wy + 11), (wx + 11, wy - 11), 4)
                        pygame.draw.line(pil, (*c_vio, wa_al), (wx - 11, wy - 11), (wx + 11, wy + 11), 4)
                        pygame.draw.line(pil, (*c_wht, wa_al), (wx - 9, wy + 9), (wx + 9, wy - 9), 1)
                    else:  # Double Death Thrust Twin-Helix Cannon Seal!
                        pygame.draw.line(pil, (*c_vio, wa_al), (wx - 12, wy), (wx + 12, wy), 5)
                        pygame.draw.line(pil, (*c_gld, wa_al), (wx - 12, wy), (wx + 12, wy), 2)
                        pygame.draw.circle(pil, (*c_wht, wa_al), (int(wx + 9), int(wy)), 4)

            surface.blit(pil, (int(sx - pc), int(sy - cy_y)))

        # 2. LIVE DARK-LIGHT ECLIPSE LEVITATION RING (when Devil Union is active before impact!)
        if self.devil_union and not self.has_collided and -180 <= sx <= SCREEN_WIDTH + 180:
            u_s = pygame.Surface((132, 76), pygame.SRCALPHA)
            for ri in range(2):
                p_u = (self.anim_time * 1.75 + ri * 0.5) % 1.0
                rx_u = int(22 + p_u * 38)
                ry_u = max(4, int(rx_u * 0.28))
                uy_u = int(58 - p_u * 36)
                ua = max(0, min(255, int(172 * (1.0 - p_u))))
                ucol = (255, 224, 96, ua) if ri == 0 else (196, 86, 255, ua)
                pygame.draw.ellipse(u_s, ucol, (66 - rx_u, uy_u - ry_u, rx_u * 2, ry_u * 2), 2)
            surface.blit(u_s, (int(sx - 66), int(sy - 10)))

        # 3. SLEEK FLIGHT SLIPSTREAM (Twin-Braided Dark-Light Eclipse Trail in Devil Union, or Obsidian-Violet Trail in Normal!)
        if self.launched and not self.has_collided and len(self.trail_points) >= 4:
            pts_t = [(tx - cam_x, ty) for tx, ty in self.trail_points[-24:]]
            n_t = len(pts_t)
            min_x = int(min(p[0] for p in pts_t)) - 28
            max_x = int(max(p[0] for p in pts_t)) + 28
            min_y = int(min(p[1] for p in pts_t)) - 28
            max_y = int(max(p[1] for p in pts_t)) + 28
            if max_x > 0 and min_x < SCREEN_WIDTH and (max_x - min_x) < 1600 and (max_y - min_y) < 900:
                rw, rh = max(4, max_x - min_x), max(4, max_y - min_y)
                tr_s = pygame.Surface((rw, rh), pygame.SRCALPHA)
                for i in range(n_t - 1):
                    f = (i + 1) / float(n_t)
                    p0 = (pts_t[i][0] - min_x, pts_t[i][1] - min_y)
                    p1 = (pts_t[i + 1][0] - min_x, pts_t[i + 1][1] - min_y)
                    a_o = max(0, min(255, int((205 if self.devil_union else 185) * f)))
                    w_o = max(3, int((16 if self.devil_union else 14) * f))
                    if self.devil_union:
                        pygame.draw.line(tr_s, (10, 4, 22, a_o), p0, p1, w_o + 6)
                        pygame.draw.line(tr_s, (186, 62, 255, a_o), p0, p1, max(3, int(w_o * 0.78)))
                        pygame.draw.line(tr_s, (255, 224, 92, a_o), p0, p1, max(2, int(w_o * 0.42)))
                        pygame.draw.line(tr_s, (255, 252, 240, min(255, int(a_o * 1.15))), p0, p1, max(1, w_o // 5))
                    else:
                        pygame.draw.line(tr_s, (12, 5, 24, a_o), p0, p1, w_o + 4)
                        pygame.draw.line(tr_s, (166, 56, 255, a_o), p0, p1, max(2, int(w_o * 0.65)))
                        pygame.draw.line(tr_s, (238, 206, 255, min(255, int(a_o * 1.1))), p0, p1, max(1, w_o // 4))
                surface.blit(tr_s, (min_x, min_y))
        super().draw(surface, cam_x)


class YunoBird(Bird):
    """LIMITED COLLAB — Cosmic Bird X Black Clover: Yuno Grinberryall!
    - Click Yuno on the slingshot BEFORE launching to transform into SPIRIT DIVE YUNO!
    - Normal Yuno: Wind Magic — Swift White Bow (big white bow & massive arrow toward pigs!)
    - Spirit Dive Yuno: 4-Card Random Selection — Spirit of Euros, Spirit of Zypher, Spirit of Boreas, or Spirit Storm!
    """

    bird_key = "yuno"
    name = "Yuno Grinberryall"
    classification = "Cosmic Bird X Black Clover"
    ability_name = "Wind Magic / Spirit Dive"
    ability_hint = "Normal: Swift White Bow | Click Yuno on Slingshot -> SPIRIT DIVE (4 Cards)!"
    strength_hint = "Click on Slingshot -> SPIRIT DIVE (4 Arts)!"
    base_radius = 22.0
    base_mass = 4.4
    primary_color = (62, 232, 138)
    material_multipliers = {
        "glass": 3.0,
        "wood": 3.0,
        "stone": 2.9,
        "reinforced": 2.8,
        "iron": 2.8,
        "obsidian_block": 2.8,
        "titanium": 2.8,
        "mythril": 2.8,
        "tnt": 2.5,
    }
    SPIRIT_DIVE_SKILLS: tuple[str, str, str, str] = (
        "spirit_of_euros",
        "spirit_of_zypher",
        "spirit_of_boreas",
        "spirit_storm",
    )

    TRANSFORM_DUR: float = 1.95

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.spirit_dive = False
        self.spirit_transform_timer = 0.0
        self.wind_magic_effect: object | None = None
        self.chosen_skill: str | None = None
        self.wind_magic_done = False

    def activate_spirit_dive(self, game: Game) -> bool:
        """Transform Yuno on the slingshot into God-Tier Spirit Dive Yuno (unlocking 4-Card Spirit Magic Selection!)."""
        if self.launched or not self.alive or self.spirit_dive:
            return False
        self.spirit_dive = True
        self.spirit_transform_timer = self.TRANSFORM_DUR
        self.impact_squash_timer = 0.34
        px, py = self.get_pos()
        game.sounds.play("yuno_spirit_dive", volume=1.0, cooldown=0.0)
        game.particles.spawn_ring(px, py, 275.0, (52, 242, 152), duration=0.68, width=10, fill_alpha=88)
        game.particles.spawn_ring(px, py, 192.0, GOLD, duration=0.52, width=7, fill_alpha=104)
        game.particles.spawn_ring(px, py, 114.0, WHITE, duration=0.38, width=5, fill_alpha=136)
        game.particles.spawn_yuno_wind_burst(px, py, radius=54.0, emerald=True)
        game.particles.spawn_feathers(px, py, (78, 252, 162), count=28)
        game.particles.spawn_feathers(px, py, GOLD, count=18)
        game.particles.spawn_text(px, py - 84.0, "SPIRIT DIVE: SAINT STAGE!", (148, 255, 202), size=30, duration=1.55)
        game.particles.add_shake(14.0)
        return True

    def can_activate_ability(self) -> bool:
        return self.launched and self.alive and not self.ability_used and not self.dying

    def _pick_spirit_skill(self, game: Game) -> str:
        forced = getattr(game, "_yuno_forced_skill", None)
        if forced in self.SPIRIT_DIVE_SKILLS:
            return str(forced)
        bag: list[str] = getattr(game, "_yuno_skill_bag", [])
        if not bag:
            bag = list(self.SPIRIT_DIVE_SKILLS)
            random.shuffle(bag)
            game._yuno_skill_bag = bag  # type: ignore[attr-defined]
        return bag.pop(0)

    def _do_ability(self, game: Game) -> None:
        from entities import YunoWindMagicEffect

        px, py = self.get_pos()
        if self.spirit_dive:
            chosen = self._pick_spirit_skill(game)
        else:
            chosen = "swift_white_bow"
        self.chosen_skill = chosen
        self.wind_magic_done = False

        if self.body is not None:
            self.body.velocity = (0.0, 0.0)
            self.body.angular_velocity = 0.0
            self.body.angle = 0.0

        eff = YunoWindMagicEffect(self, chosen, px, py, game, is_spirit_dive=self.spirit_dive)
        self.wind_magic_effect = eff
        game.yuno_wind_magics.append(eff)

        if self.spirit_dive:
            game.particles.spawn_ring(px, py, 160.0, (72, 248, 158), duration=0.36, width=7, fill_alpha=78)
            game.particles.spawn_ring(px, py, 102.0, GOLD, duration=0.28, width=5, fill_alpha=88)
            game.particles.spawn_feathers(px, py, (92, 255, 174), count=16)
            game.particles.add_shake(8.0)
        else:
            game.particles.spawn_ring(px, py, 130.0, (232, 255, 246), duration=0.30, width=6, fill_alpha=76)
            game.particles.spawn_feathers(px, py, (168, 255, 214), count=10)
            game.particles.add_shake(5.5)

    def tick_idle_animation(self, dt: float) -> None:
        super().tick_idle_animation(dt)
        if self.spirit_transform_timer > 0.0:
            self.spirit_transform_timer = max(0.0, self.spirit_transform_timer - dt)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if self.spirit_transform_timer > 0.0:
            self.spirit_transform_timer = max(0.0, self.spirit_transform_timer - dt)
        if self.wind_magic_effect is not None and not getattr(self.wind_magic_effect, "alive", False):
            self.wind_magic_effect = None
            self.wind_magic_done = True
            self.has_collided = True
            self.low_speed_time = 0.9

    def is_settled(self) -> bool:
        if self.wind_magic_effect is not None and getattr(self.wind_magic_effect, "alive", False):
            return False
        if self.wind_magic_done:
            return True
        return super().is_settled()

    def _visual_state(self) -> dict:
        in_magic = self.wind_magic_effect is not None and getattr(self.wind_magic_effect, "alive", False)
        return {
            "war_cry": in_magic or self.spirit_transform_timer > 0.0 or (self.launched and not self.has_collided),
            "spirit_dive": self.spirit_dive,
            "spirit_transform": self.spirit_transform_timer,
            "in_magic": in_magic,
            "launched": self.launched,
        }

    def draw_transform_backdrop(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        """God-tier full-screen Emerald Wind Sanctuary atmospheric shift, 4-Leaf Cathedral Halo, colossal Sylph Wings & anime speed-lines!"""
        if not self.alive or self.spirit_transform_timer <= 0.0:
            return
        dur = max(0.01, self.TRANSFORM_DUR)
        prog = max(0.0, min(1.0, 1.0 - (self.spirit_transform_timer / dur)))
        env = min(1.0, prog / 0.14) * min(1.0, (1.0 - prog) / 0.24)
        if env <= 0.02:
            return

        px, py = self.get_pos()
        sx = max(80.0, min(SCREEN_WIDTH - 80.0, px - cam_x))
        sy = max(80.0, min(SCREEN_HEIGHT - 80.0, py))
        c_sky = (6, 42, 30)
        c_out = (26, 204, 126)
        c_mid = (112, 255, 188)
        c_gold = (255, 224, 96)

        bg = _get_trans_fs(0)
        bg.fill((*c_sky, max(0, min(255, int(146 * env)))))

        # 1. Sweeping Emerald-Gold Celestial Zephyr God-Rays pouring from the heavens!
        for si in range(7):
            sx_r = int(((si * 224 + anim_time * 46.0) % (SCREEN_WIDTH + 260)) - 130)
            ray_a = max(0, min(255, int(36 * env)))
            pygame.draw.polygon(bg, (*c_mid, ray_a), [(sx_r, 0), (sx_r + 74, 0), (sx_r + 186, GROUND_Y), (sx_r + 70, GROUND_Y)])

        # 2. Giant Rotating 4-Leaf Clover Wind Cathedral Halo blazing behind the slingshot!
        r_halo = int(285 * (0.45 + 0.55 * min(1.0, prog / 0.34)))
        ra_h = max(0, min(255, int(78 * env)))
        hy_c = int(sy - 110)
        pygame.draw.circle(bg, (*c_out, max(0, min(255, int(34 * env)))), (int(sx), hy_c), r_halo)
        pygame.draw.circle(bg, (*c_gold, ra_h), (int(sx), hy_c), r_halo, 4)
        pygame.draw.circle(bg, (*c_mid, ra_h), (int(sx), hy_c), int(r_halo * 0.78), 2)
        for k in range(12):
            a_r = anim_time * 0.95 + k * (math.tau / 12.0)
            p1 = (sx + math.cos(a_r) * (r_halo * 0.24), hy_c + math.sin(a_r) * (r_halo * 0.24))
            p2 = (sx + math.cos(a_r) * r_halo, hy_c + math.sin(a_r) * r_halo)
            pygame.draw.line(bg, (*c_gold, ra_h), p1, p2, 2)
        _draw_four_leaf_clover(bg, sx, hy_c, r_halo * 0.38, (*c_mid, max(0, min(255, int(46 * env)))), (*c_gold, max(0, min(255, int(92 * env)))), rot=anim_time * 0.55)

        # 3. Colossal Translucent Swallowtail Wind-Spirit Wings spanning the heavens behind Yuno!
        wing_span = min(1.0, max(0.0, (prog - 0.14) / 0.34))
        if wing_span > 0.02:
            for side in (-1.0, 1.0):
                for fi in range(6):
                    fa = -1.06 + fi * 0.27
                    flen = (445.0 - fi * 38.0) * wing_span
                    tip = (sx + side * math.cos(fa) * flen, sy - 64 + math.sin(fa) * flen)
                    mid_p = (sx + side * math.cos(fa) * flen * 0.56, sy - 92 + math.sin(fa) * flen * 0.52)
                    fpoly = [(sx, sy - 20), (mid_p[0], mid_p[1] - 28), tip, (mid_p[0], mid_p[1] + 24)]
                    pygame.draw.polygon(bg, (*c_out, max(0, min(255, int(46 * env)))), fpoly)
                    pygame.draw.polygon(bg, (*c_gold, max(0, min(255, int(64 * env)))), fpoly, 2)

        # 4. Sweeping Horizontal Emerald Gale Currents streaming across the entire battlefield!
        for gi in range(3):
            gy_base = 165.0 + gi * 155.0
            gpts = [(k / 27.0 * (SCREEN_WIDTH + 120.0) - 60.0, gy_base + math.sin((k / 27.0) * math.tau * 1.8 - anim_time * (3.6 + gi * 0.8) + gi) * 34.0) for k in range(28)]
            pygame.draw.lines(bg, (*c_mid, max(0, min(255, int(46 * env)))), False, gpts, 12 - gi * 2)
            pygame.draw.lines(bg, (*c_gold, max(0, min(255, int(58 * env)))), False, gpts, 2)

        # 5. High-Energy Radial Anime Focus Speed-Lines zooming toward Yuno during climax!
        if 0.14 <= prog <= 0.78:
            sl_env = math.sin(((prog - 0.14) / 0.64) * math.pi)
            for li in range(28):
                ang_l = li * (math.tau / 28.0) + math.sin(anim_time * 7.5 + li) * 0.03
                r_in = 148.0 + (li % 4) * 30.0 - sl_env * 34.0
                r_out = 940.0
                p1 = (sx + math.cos(ang_l) * r_in, sy + math.sin(ang_l) * r_in)
                p2 = (sx + math.cos(ang_l) * r_out, sy + math.sin(ang_l) * r_out)
                lcol = c_gold if li % 3 == 0 else c_mid
                pygame.draw.line(bg, (*lcol, max(0, min(255, int(56 * sl_env * env)))), p1, p2, 2 if li % 3 == 0 else 1)

        # 6. 42 Rising Emerald Spirit Mana Orbs & Golden Fairy Petals across the whole screen!
        for mi in range(42):
            mx = (mi * 73.0 + math.sin(anim_time * 2.8 + mi) * 38.0) % SCREEN_WIDTH
            my = (GROUND_Y - ((anim_time * (78.0 + (mi % 5) * 26.0) + mi * 49.0) % GROUND_Y))
            mc = c_gold if mi % 3 == 0 else c_mid
            mr = 2 + (mi % 3)
            pygame.draw.circle(bg, (*mc, max(0, min(255, int(164 * env)))), (int(mx), int(my)), mr)

        surface.blit(bg, (0, 0))

    def draw_transform_foreground(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        """God-tier Spirit Dive metamorphosis screen flash, emerald-gold letterbox bars & Saint Stage Awakening Cut-In Banner!"""
        if not self.alive or self.spirit_transform_timer <= 0.0:
            return
        dur = max(0.01, self.TRANSFORM_DUR)
        prog = max(0.0, min(1.0, 1.0 - (self.spirit_transform_timer / dur)))
        env = min(1.0, prog / 0.14) * min(1.0, (1.0 - prog) / 0.24)
        if env <= 0.02:
            return

        c_out = (26, 204, 126)
        c_mid = (118, 255, 192)
        c_gold = (255, 224, 96)
        fg = _get_trans_fs(1)

        # 1. Blinding Emerald-Gold Spirit Assimilation Climax Flash right when Sylph fuses into Yuno!
        if 0.20 <= prog <= 0.42:
            fl_u = math.sin(((prog - 0.20) / 0.22) * math.pi)
            pygame.draw.rect(fg, (152, 255, 208, max(0, min(255, int(76 * fl_u)))), (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))

        # 2. Sleek Translucent Emerald-Gold Anime Letterbox Bars sliding in at top & bottom!
        bar_h = int(24 * min(1.0, prog / 0.12) * min(1.0, (1.0 - prog) / 0.22))
        if bar_h >= 2:
            pygame.draw.rect(fg, (4, 24, 16, int(214 * env)), (0, 0, SCREEN_WIDTH, bar_h))
            pygame.draw.rect(fg, (4, 24, 16, int(214 * env)), (0, SCREEN_HEIGHT - bar_h, SCREEN_WIDTH, bar_h))
            pygame.draw.line(fg, (*c_gold, int(236 * env)), (0, bar_h), (SCREEN_WIDTH, bar_h), 2)
            pygame.draw.line(fg, (*c_gold, int(236 * env)), (0, SCREEN_HEIGHT - bar_h), (SCREEN_WIDTH, SCREEN_HEIGHT - bar_h), 2)

        # 3. Godly Anime Cut-In Awakening Banner sweeping horizontally across the upper battlefield!
        if 0.14 <= prog <= 0.88:
            b_u = min(1.0, (prog - 0.14) / 0.12) * min(1.0, (0.88 - prog) / 0.18)
            slide = (1.0 - min(1.0, (prog - 0.14) / 0.14)) ** 3
            by = 178
            bh = 74
            pygame.draw.rect(fg, (6, 36, 24, int(216 * b_u)), (0, by, SCREEN_WIDTH, bh))
            pygame.draw.rect(fg, (*c_out, int(58 * b_u)), (0, by, SCREEN_WIDTH, bh // 2))
            pygame.draw.line(fg, (*c_mid, int(246 * b_u)), (0, by), (SCREEN_WIDTH, by), 3)
            pygame.draw.line(fg, (*c_gold, int(246 * b_u)), (0, by + bh), (SCREEN_WIDTH, by + bh), 3)
            # Sweeping golden-emerald wind streaks inside banner
            for si in range(6):
                sy_s = by + 10 + si * 11
                sx_s = int(((anim_time * (560 + si * 95) + si * 210) % (SCREEN_WIDTH + 300)) - 220)
                st_c = c_gold if si % 2 == 0 else c_mid
                pygame.draw.line(fg, (*st_c, int(124 * b_u)), (sx_s, sy_s), (sx_s + 165, sy_s), 2)

            # Twin Rotating 4-Leaf Clover Wind Grimoire Seals flanking the banner title!
            for scx in (SCREEN_WIDTH // 2 - 348, SCREEN_WIDTH // 2 + 348):
                scy = by + bh // 2
                rot = anim_time * (3.2 if scx < SCREEN_WIDTH // 2 else -3.2)
                pygame.draw.circle(fg, (*c_mid, int(238 * b_u)), (scx, scy), 26, 2)
                pygame.draw.circle(fg, (*c_gold, int(224 * b_u)), (scx, scy), 20, 1)
                _draw_four_leaf_clover(fg, scx, scy, 11.5, (*c_mid, int(238 * b_u)), (*c_gold, int(245 * b_u)), rot=rot)

            s_main = render_outlined_text("SPIRIT DIVE: SAINT STAGE", get_font(27, bold=True), c_gold, outline_color=(6, 28, 18), outline_width=3)
            s_sub = render_outlined_text("WIND SPIRIT SYLPH ASSIMILATED  •  EUROS, ZYPHER, BOREAS & SPIRIT STORM UNLOCKED!", get_font(12, bold=True), c_mid, outline_color=(6, 28, 18), outline_width=2)
            s_main.set_alpha(max(0, min(255, int(255 * b_u))))
            s_sub.set_alpha(max(0, min(255, int(255 * b_u))))
            ox_sl = int(slide * 140.0)
            fg.blit(s_main, s_main.get_rect(center=(SCREEN_WIDTH // 2 - ox_sl, by + 26)))
            fg.blit(s_sub, s_sub.get_rect(center=(SCREEN_WIDTH // 2 + ox_sl, by + 56)))

        surface.blit(fg, (0, 0))

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if not self.alive:
            return
        px, py = self.get_pos()
        sx = px - cam_x
        sy = py

        # 1. GOD-TIER 3-STAGE SPIRIT DIVE AWAKENING CENTERPIECE (Same highest tier as Noelle!)
        if self.spirit_transform_timer > 0.0 and -360 <= sx <= SCREEN_WIDTH + 360:
            dur = max(0.01, self.TRANSFORM_DUR)
            prog = max(0.0, min(1.0, 1.0 - (self.spirit_transform_timer / dur)))
            env = min(1.0, prog / 0.14) * min(1.0, (1.0 - prog) / 0.24)
            pw, ph = 360, 560
            pil = pygame.Surface((pw * 2, ph), pygame.SRCALPHA)
            pc = pw
            cy_y = ph - 74
            c_out, c_mid, c_gold = (26, 206, 128), (118, 255, 192), (255, 224, 96)

            # A. 3-TIER 3D-FORESHORTENED ROTATING 4-LEAF WIND SANCTUARY ARRAY beneath Yuno!
            arr_u = min(1.0, prog / 0.26)
            arr_r = 50.0 + 126.0 * (1.0 - (1.0 - arr_u) ** 2)
            arr_ry = arr_r * 0.34
            for ring_sc, rcol, rw in ((1.0, c_out, 5), (0.96, c_gold, 2), (0.76, c_mid, 3), (0.52, c_gold, 2)):
                rx_i = max(4, int(arr_r * ring_sc))
                ry_i = max(2, int(arr_ry * ring_sc))
                pygame.draw.ellipse(pil, (*rcol, max(0, min(255, int(238 * env)))), (pc - rx_i, cy_y - ry_i, rx_i * 2, ry_i * 2), rw)
            # Counter-rotating 6-point Emerald-Gold Wind Star projected onto the 3D ground circle!
            for off_h, spd_h in ((0.0, 2.6), (math.pi / 3.0, -2.6)):
                tri_3d = [
                    (pc + math.cos(self.anim_time * spd_h + off_h + k * (math.tau / 3.0)) * (arr_r * 0.90),
                     cy_y + math.sin(self.anim_time * spd_h + off_h + k * (math.tau / 3.0)) * (arr_ry * 0.90))
                    for k in range(3)
                ]
                pygame.draw.polygon(pil, (*c_gold, max(0, min(255, int(226 * env)))), tri_3d, 2)
            # 4 Orbiting Glowing 4-Leaf Clovers & 12 Wind Runes around the sanctuary ellipse!
            for ck in range(4):
                ca = self.anim_time * 2.2 + ck * (math.tau / 4.0)
                _draw_four_leaf_clover(
                    pil,
                    pc + math.cos(ca) * (arr_r * 0.88),
                    cy_y + math.sin(ca) * (arr_ry * 0.88),
                    8.0,
                    (*c_mid, max(0, min(255, int(242 * env)))),
                    (*c_gold, max(0, min(255, int(248 * env)))),
                    rot=ca,
                )
            for rk in range(12):
                ra = -self.anim_time * 3.0 + rk * (math.tau / 12.0)
                pygame.draw.circle(pil, (*c_gold, max(0, min(255, int(244 * env)))), (int(pc + math.cos(ra) * (arr_r * 0.66)), int(cy_y + math.sin(ra) * (arr_ry * 0.66))), 3)

            # B. STAGE 1 (0.00 -> 0.38): 12 SPIRALING CONVERGING WIND-MANA RIBBONS + SYLPH (BELL) SPIRIT ASSIMILATION!
            if prog < 0.38:
                conv_u = prog / 0.38
                conv_a = math.sin(conv_u * math.pi)
                for ci in range(12):
                    ang_c = ci * (math.tau / 12.0) + conv_u * 4.5
                    rad_start = 246.0 * (1.0 - conv_u * 0.88)
                    rad_tail = min(286.0, rad_start + 78.0)
                    p_head = (pc + math.cos(ang_c) * rad_start, cy_y - 16 + math.sin(ang_c) * rad_start * 0.65)
                    p_tail = (pc + math.cos(ang_c - 0.56) * rad_tail, cy_y - 16 + math.sin(ang_c - 0.56) * rad_tail * 0.65)
                    pygame.draw.line(pil, (*c_mid, max(0, min(255, int(226 * conv_a)))), p_tail, p_head, 4)
                    pygame.draw.circle(pil, (*c_gold, max(0, min(255, int(248 * conv_a)))), (int(p_head[0]), int(p_head[1])), 6)
                    pygame.draw.circle(pil, WHITE, (int(p_head[0]), int(p_head[1])), 3)

            # C. 4-LAYER FLARING EMERALD-GOLD CELESTIAL CYCLONE PILLAR!
            pil_u = min(1.0, max(0.0, (prog - 0.08) / 0.22))
            if pil_u > 0.02:
                for bw, tw, turb, col_rgb, al_f in (
                    (66.0, 176.0, 18.0, c_out, 120),
                    (40.0, 106.0, 12.0, c_mid, 172),
                    (19.0, 48.0, 6.0, c_gold, 220),
                    (7.0, 17.0, 2.5, WHITE, 242),
                ):
                    lp_v, rp_v = [], []
                    for k in range(20):
                        f = k / 19.0
                        yy = cy_y + 14 - f * (cy_y + 14)
                        wob = math.sin(f * 18.0 - self.anim_time * 34.0) * turb * (0.26 + 0.74 * f)
                        hw = (bw + (tw - bw) * (f ** 1.30) + wob) * max(0.28, env * pil_u)
                        lp_v.append((pc - hw, yy))
                        rp_v.append((pc + hw, yy))
                    pygame.draw.polygon(pil, (*col_rgb, max(0, min(255, int(al_f * env * pil_u)))), lp_v + list(reversed(rp_v)))
                # Twin rising emerald & gold spiral wind-ribbons coiling rapidly up the cyclone column!
                for ph_w, rcol_w in ((0.0, c_gold), (math.pi, c_mid)):
                    rib_v = [(pc + math.sin((k / 23.0) * math.tau * 3.2 - self.anim_time * 26.0 + ph_w) * (54.0 + (k / 23.0) * 68.0), cy_y - (k / 23.0) * (cy_y - 10)) for k in range(24)]
                    pygame.draw.lines(pil, (*rcol_w, max(0, min(255, int(234 * env * pil_u)))), False, rib_v, 4)

            # D. STAGE 2: GODLY SPIRIT DIVE MANIFESTATION (Sylph Merge + Swallowtail Fairy Wings + Saint Crown + 5 Gale Halos!)
            man_u = min(1.0, max(0.0, (prog - 0.16) / 0.24))
            if man_u > 0.02:
                man_ease = 1.0 - (1.0 - man_u) ** 3

                # 1. FULL-BODY WIND SPIRIT SYLPH (BELL) spiraling down into Yuno for Spirit Assimilation!
                merge_u = min(1.0, max(0.0, (prog - 0.14) / 0.36))
                if merge_u < 0.98:
                    sp_ang = merge_u * math.tau * 2.1 + self.anim_time * 2.5
                    sp_rad = (1.0 - merge_u) * 150.0
                    ux = pc + math.cos(sp_ang) * sp_rad
                    uy = cy_y - 22 - (1.0 - merge_u) * 195.0 + math.sin(sp_ang) * sp_rad * 0.38
                    u_al = max(0, min(255, int(252 * (1.0 - max(0.0, (merge_u - 0.78) / 0.22)) * env)))
                    st_pts = []
                    for tk in range(14):
                        tu = max(0.0, merge_u - tk * 0.025)
                        ta = tu * math.tau * 2.1 + self.anim_time * 2.5
                        tr = (1.0 - tu) * 150.0
                        st_pts.append((pc + math.cos(ta) * tr, cy_y - 22 - (1.0 - tu) * 195.0 + math.sin(ta) * tr * 0.38))
                    if len(st_pts) >= 2:
                        pygame.draw.lines(pil, (74, 252, 168, int(u_al * 0.65)), False, st_pts, 14)
                        pygame.draw.lines(pil, (255, 228, 102, int(u_al * 0.88)), False, st_pts, 4)
                    _draw_sylph_fairy(pil, ux, uy, scale=1.85 - merge_u * 0.55, anim_t=self.anim_time * 2.2, alpha=u_al)

                # 2. COLOSSAL 7-PLUME EMERALD-GOLD SWALLOWTAIL SPIRIT WINGS unfolding behind Yuno (350px span)!
                flap = math.sin(self.anim_time * 9.8) * 14.0
                for side in (-1.0, 1.0):
                    for fi in range(7):
                        ang_f = -1.08 + fi * 0.27
                        span = (274.0 - fi * 22.0) * man_ease
                        arch_x = pc + side * math.cos(ang_f - 0.14) * (span * 0.56)
                        arch_y = cy_y - 34 + math.sin(ang_f - 0.14) * (span * 0.52) - 24.0 + flap * (1.0 - fi * 0.10)
                        tip_x = pc + side * math.cos(ang_f) * span
                        tip_y = cy_y - 20 + math.sin(ang_f) * span + flap * (1.15 - fi * 0.10)
                        f_out = [(pc + side * 14, cy_y - 14 + fi * 4), (arch_x, arch_y - 16), (tip_x, tip_y), (arch_x, arch_y + 15)]
                        f_in = [(pc + side * 16, cy_y - 14 + fi * 4), (arch_x, arch_y - 7), (tip_x, tip_y), (arch_x, arch_y + 6)]
                        pygame.draw.polygon(pil, (26, 208, 126, max(0, min(255, int(156 * env * man_ease)))), f_out)
                        pygame.draw.polygon(pil, (148, 255, 202, max(0, min(255, int(202 * env * man_ease)))), f_in)
                        pygame.draw.polygon(pil, (255, 228, 108, max(0, min(255, int(238 * env * man_ease)))), f_out, 2)
                        pygame.draw.line(pil, (246, 255, 250, max(0, min(255, int(244 * env * man_ease)))), (pc + side * 18, cy_y - 14 + fi * 4), (tip_x, tip_y), 2)
                        pygame.draw.circle(pil, (255, 238, 138, max(0, min(255, int(236 * env)))), (int(tip_x + side * 12), int(tip_y - 6)), 3)

                # 3. 5 ASCENDING CONCENTRIC EMERALD-GOLD SAINT GALE HALO RINGS!
                for hi in range(5):
                    h_prog = (prog * 1.38 + hi * 0.20) % 1.0
                    hy_r = cy_y - 26 - h_prog * (cy_y - 34)
                    hrx = int((64 + hi * 24 + h_prog * 58) * env)
                    hry = max(8, int(hrx * 0.28))
                    ha = max(0, min(255, int(238 * math.sin(h_prog * math.pi) * env)))
                    pygame.draw.ellipse(pil, (*c_gold, ha), (pc - hrx, int(hy_r) - hry, max(6, hrx * 2), hry * 2), 4)
                    pygame.draw.ellipse(pil, (*c_mid, ha), (pc - int(hrx * 0.86), int(hy_r) - int(hry * 0.86), max(4, int(hrx * 1.72)), max(4, int(hry * 1.72))), 2)

                # 4. GIANT RADIANT GOLDEN 4-LEAF SPIRIT CROWN manifesting above Yuno!
                cr_y = cy_y - 154 - int(math.sin(self.anim_time * 6.4) * 6)
                cr_sc = man_ease
                cr_pts = [
                    (pc - 62 * cr_sc, cr_y + 18), (pc - 72 * cr_sc, cr_y - 26), (pc - 30 * cr_sc, cr_y - 4),
                    (pc, cr_y - 50), (pc + 30 * cr_sc, cr_y - 4), (pc + 72 * cr_sc, cr_y - 26), (pc + 62 * cr_sc, cr_y + 18),
                ]
                pygame.draw.polygon(pil, (46, 232, 146, max(0, min(255, int(156 * env * man_ease)))), cr_pts)
                pygame.draw.polygon(pil, (*c_gold, max(0, min(255, int(248 * env * man_ease)))), cr_pts, 3)
                _draw_four_leaf_clover(pil, pc, cr_y - 10, 12.0 * cr_sc, (255, 236, 118, max(0, min(255, int(248 * env)))), (255, 255, 255, max(0, min(255, int(248 * env)))), rot=0.0)

                # 5. 4 ORBITING HOLOGRAPHIC SPIRIT WEAPONS RING (Euros Bow, Zypher Blade, Boreas Halberd, Spirit Star)!
                for wi in range(4):
                    wa = self.anim_time * 3.4 + wi * (math.tau / 4.0)
                    wx = pc + math.cos(wa) * (128.0 * man_ease)
                    wy = cy_y - 68 + math.sin(wa) * (38.0 * man_ease)
                    wa_al = max(0, min(255, int(236 * env * man_ease)))
                    pygame.draw.circle(pil, (48, 242, 152, int(wa_al * 0.45)), (int(wx), int(wy)), 17)
                    pygame.draw.circle(pil, (*c_gold, wa_al), (int(wx), int(wy)), 17, 2)
                    if wi == 0:  # Euros Wind Bow
                        pygame.draw.arc(pil, (*c_mid, wa_al), (int(wx - 10), int(wy - 11), 20, 22), -1.2, 1.2, 3)
                        pygame.draw.line(pil, WHITE, (wx - 8, wy), (wx + 11, wy), 2)
                    elif wi == 1:  # Zypher Sword
                        pygame.draw.line(pil, (*c_mid, wa_al), (wx - 9, wy + 9), (wx + 10, wy - 10), 4)
                        pygame.draw.line(pil, WHITE, (wx - 7, wy + 7), (wx + 10, wy - 10), 2)
                    elif wi == 2:  # Boreas Halberd Axe
                        pygame.draw.line(pil, (*c_gold, wa_al), (wx - 9, wy + 9), (wx + 8, wy - 8), 3)
                        pygame.draw.polygon(pil, (*c_mid, wa_al), [(wx + 1, wy - 9), (wx + 12, wy - 5), (wx + 7, wy + 5)])
                    else:  # Spirit Storm Core
                        pygame.draw.circle(pil, (*c_mid, wa_al), (int(wx), int(wy)), 8)
                        pygame.draw.circle(pil, WHITE, (int(wx), int(wy)), 4)

            surface.blit(pil, (int(sx - pc), int(sy - cy_y)))

        # 2. LIVE WIND-CUSHION LEVITATION & STREAMING FLIGHT RIBBONS!
        if self.spirit_dive and not self.has_collided and -180 <= sx <= SCREEN_WIDTH + 180:
            # Subtle rising emerald wind-ring updraft beneath Spirit Dive Yuno!
            u_s = pygame.Surface((120, 72), pygame.SRCALPHA)
            for ri in range(2):
                prog = (self.anim_time * 1.65 + ri * 0.5) % 1.0
                rx_u = int(20 + prog * 34)
                ry_u = max(4, int(rx_u * 0.28))
                uy_u = int(56 - prog * 34)
                ua = max(0, min(255, int(155 * (1.0 - prog))))
                pygame.draw.ellipse(u_s, (118, 255, 188, ua), (60 - rx_u, uy_u - ry_u, rx_u * 2, ry_u * 2), 2)
            surface.blit(u_s, (int(sx - 60), int(sy - 10)))

        # Sleek alpha-blended wind-ribbon flight slipstream when launched!
        if self.launched and not self.has_collided and len(self.trail_points) >= 4:
            pts_t = [(tx - cam_x, ty) for tx, ty in self.trail_points[-22:]]
            n_t = len(pts_t)
            min_x = int(min(p[0] for p in pts_t)) - 22
            max_x = int(max(p[0] for p in pts_t)) + 22
            min_y = int(min(p[1] for p in pts_t)) - 22
            max_y = int(max(p[1] for p in pts_t)) + 22
            if max_x > 0 and min_x < SCREEN_WIDTH and (max_x - min_x) < 1600 and (max_y - min_y) < 900:
                rw, rh = max(4, max_x - min_x), max(4, max_y - min_y)
                tr_s = pygame.Surface((rw, rh), pygame.SRCALPHA)
                for i in range(n_t - 1):
                    f = (i + 1) / float(n_t)
                    p0 = (pts_t[i][0] - min_x, pts_t[i][1] - min_y)
                    p1 = (pts_t[i + 1][0] - min_x, pts_t[i + 1][1] - min_y)
                    a_o = max(0, min(255, int((145 if self.spirit_dive else 95) * f)))
                    w_o = max(2, int((11 if self.spirit_dive else 7) * f))
                    c_o = (64, 248, 156, a_o) if self.spirit_dive else (186, 255, 228, a_o)
                    pygame.draw.line(tr_s, c_o, p0, p1, w_o)
                    pygame.draw.line(tr_s, (244, 255, 250, min(255, int(a_o * 1.25))), p0, p1, max(1, w_o // 3))
                surface.blit(tr_s, (min_x, min_y))

        super().draw(surface, cam_x)


class AstaBird(Bird):
    """LIMITED COLLAB — Cosmic Bird X Black Clover: Asta (with Liebe)!
    - Click Asta on the slingshot BEFORE launching to perform DEVIL UNION MODE with Liebe!
    - Normal Asta: Anti-Magic — Demon Slayer Sword (casts colossal black greatsword chopping enemies!)
    - Devil Union Mode Asta: 3-Card Random Selection:
        1. Demon-Slasher Infinite Slash Equinox (katana with massive black Anti-Magic cutting thru enemies!)
        2. Demon Black Meteor (dashes straight to enemies using the colossal Demon-Slayer Sword!)
        3. Demon Black Hurricane (summons a massive black Anti-Magic tornado hitting the enemies!)
    """

    bird_key = "asta"
    name = "Asta"
    classification = "Cosmic Bird X Black Clover"
    ability_name = "Anti-Magic / Devil Union"
    ability_hint = "Normal: Demon Slayer Sword | Click Asta on Slingshot -> DEVIL UNION (3 Cards)!"
    strength_hint = "Click on Slingshot -> DEVIL UNION (3 Arts)!"
    base_radius = 22.0
    base_mass = 4.6
    primary_color = (238, 32, 54)
    material_multipliers = {
        "glass": 3.0,
        "wood": 3.0,
        "stone": 3.0,
        "reinforced": 2.9,
        "iron": 2.9,
        "obsidian_block": 2.9,
        "titanium": 2.9,
        "mythril": 2.9,
        "tnt": 2.6,
    }
    DEVIL_UNION_SKILLS: tuple[str, str, str] = (
        "infinite_slash_equinox",
        "black_meteor",
        "black_hurricane",
    )

    TRANSFORM_DUR: float = 1.95

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.devil_union = False
        self.devil_transform_timer = 0.0
        self.anti_magic_effect: object | None = None
        self.chosen_skill: str | None = None
        self.anti_magic_done = False

    def activate_devil_union(self, game: Game) -> bool:
        """Transform Asta on the slingshot into God-Tier Devil Union Mode with Liebe (unlocking 3-Card Devil Union Selection!)."""
        if self.launched or not self.alive or self.devil_union:
            return False
        self.devil_union = True
        self.devil_transform_timer = self.TRANSFORM_DUR
        self.impact_squash_timer = 0.36
        px, py = self.get_pos()
        game.sounds.play("asta_devil_union", volume=1.0, cooldown=0.0)
        game.particles.spawn_ring(px, py, 290.0, (242, 28, 52), duration=0.70, width=11, fill_alpha=92)
        game.particles.spawn_ring(px, py, 200.0, (16, 10, 18), duration=0.54, width=9, fill_alpha=120)
        game.particles.spawn_ring(px, py, 118.0, WHITE, duration=0.38, width=5, fill_alpha=136)
        game.particles.spawn_asta_antimagic_burst(px, py, radius=56.0, heavy=True)
        game.particles.spawn_feathers(px, py, (242, 32, 54), count=30)
        game.particles.spawn_feathers(px, py, (22, 16, 26), count=22)
        game.particles.spawn_text(px, py - 86.0, "DEVIL UNION: LIEBE!", (255, 78, 96), size=31, duration=1.55)
        game.particles.add_shake(18.0)
        return True

    def can_activate_ability(self) -> bool:
        return self.launched and self.alive and not self.ability_used and not self.dying

    def _pick_devil_skill(self, game: Game) -> str:
        forced = getattr(game, "_asta_forced_skill", None)
        if forced in self.DEVIL_UNION_SKILLS:
            return str(forced)
        bag: list[str] = getattr(game, "_asta_skill_bag", [])
        if not bag:
            bag = list(self.DEVIL_UNION_SKILLS)
            random.shuffle(bag)
            game._asta_skill_bag = bag  # type: ignore[attr-defined]
        return bag.pop(0)

    def _do_ability(self, game: Game) -> None:
        from entities import AstaAntiMagicEffect

        px, py = self.get_pos()
        if self.devil_union:
            chosen = self._pick_devil_skill(game)
        else:
            chosen = "demon_slayer_sword"
        self.chosen_skill = chosen
        self.anti_magic_done = False

        if self.body is not None:
            self.body.velocity = (0.0, 0.0)
            self.body.angular_velocity = 0.0
            self.body.angle = 0.0

        eff = AstaAntiMagicEffect(self, chosen, px, py, game, is_devil_union=self.devil_union)
        self.anti_magic_effect = eff
        game.asta_anti_magics.append(eff)

        if self.devil_union:
            game.particles.spawn_ring(px, py, 175.0, (242, 28, 52), duration=0.38, width=8, fill_alpha=82)
            game.particles.spawn_ring(px, py, 115.0, (16, 10, 18), duration=0.30, width=6, fill_alpha=95)
            game.particles.spawn_asta_antimagic_burst(px, py, radius=32.0, heavy=True)
            game.particles.add_shake(9.5)
        else:
            game.particles.spawn_ring(px, py, 138.0, (232, 34, 54), duration=0.30, width=6, fill_alpha=72)
            game.particles.spawn_asta_antimagic_burst(px, py, radius=24.0, heavy=False)
            game.particles.add_shake(6.5)

    def tick_idle_animation(self, dt: float) -> None:
        super().tick_idle_animation(dt)
        if self.devil_transform_timer > 0.0:
            self.devil_transform_timer = max(0.0, self.devil_transform_timer - dt)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if self.devil_transform_timer > 0.0:
            self.devil_transform_timer = max(0.0, self.devil_transform_timer - dt)
        if self.anti_magic_effect is not None and not getattr(self.anti_magic_effect, "alive", False):
            self.anti_magic_effect = None
            self.anti_magic_done = True
            self.has_collided = True
            self.low_speed_time = 0.9

    def is_settled(self) -> bool:
        if self.anti_magic_effect is not None and getattr(self.anti_magic_effect, "alive", False):
            return False
        if self.anti_magic_done:
            return True
        return super().is_settled()

    def _visual_state(self) -> dict:
        in_magic = self.anti_magic_effect is not None and getattr(self.anti_magic_effect, "alive", False)
        return {
            "war_cry": in_magic or self.devil_transform_timer > 0.0 or (self.launched and not self.has_collided),
            "devil_union": self.devil_union,
            "devil_transform": self.devil_transform_timer,
            "in_magic": in_magic,
            "launched": self.launched,
        }

    def draw_transform_backdrop(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        """God-tier full-screen Anti-Magic Underworld eclipse, Devil Gate, colossal Liebe demon silhouette & black-red thunder storm!"""
        if not self.alive or self.devil_transform_timer <= 0.0:
            return
        dur = max(0.01, self.TRANSFORM_DUR)
        prog = max(0.0, min(1.0, 1.0 - (self.devil_transform_timer / dur)))
        env = min(1.0, prog / 0.14) * min(1.0, (1.0 - prog) / 0.24)
        if env <= 0.02:
            return

        px, py = self.get_pos()
        sx = max(80.0, min(SCREEN_WIDTH - 80.0, px - cam_x))
        sy = max(80.0, min(SCREEN_HEIGHT - 80.0, py))
        c_red = (246, 30, 54)
        c_crim = (148, 12, 30)
        c_blk = (10, 4, 12)
        c_hot = (255, 214, 220)

        bg = _get_trans_fs(0)
        bg.fill((14, 2, 8, max(0, min(255, int(186 * env)))))

        # 1. Blood-Crimson Anti-Magic Eclipse: black sun ringed by a burning red corona high above!
        ecl_x, ecl_y = int(sx + 40), 150
        ecl_r = int(92 * (0.5 + 0.5 * min(1.0, prog / 0.32)))
        pygame.draw.circle(bg, (*c_red, max(0, min(255, int(64 * env)))), (ecl_x, ecl_y), int(ecl_r * 1.65))
        pygame.draw.circle(bg, (*c_red, max(0, min(255, int(118 * env)))), (ecl_x, ecl_y), int(ecl_r * 1.18))
        pygame.draw.circle(bg, (*c_blk, max(0, min(255, int(250 * env)))), (ecl_x, ecl_y), ecl_r)
        pygame.draw.circle(bg, (*c_hot, max(0, min(255, int(172 * env)))), (ecl_x, ecl_y), ecl_r, 2)
        for k in range(16):
            a_c = anim_time * 0.6 + k * (math.tau / 16.0)
            r1 = ecl_r * 1.22
            r2 = ecl_r * (1.62 + 0.18 * math.sin(anim_time * 6.0 + k))
            pygame.draw.line(bg, (*c_red, max(0, min(255, int(110 * env)))), (ecl_x + math.cos(a_c) * r1, ecl_y + math.sin(a_c) * r1), (ecl_x + math.cos(a_c) * r2, ecl_y + math.sin(a_c) * r2), 3)

        # 2. Colossal Translucent LIEBE DEMON SILHOUETTE looming behind the battlefield (horns, wings & red eyes)!
        lb_u = min(1.0, max(0.0, (prog - 0.12) / 0.32))
        if lb_u > 0.02:
            lb_al = max(0, min(255, int(96 * env * lb_u)))
            lcx, lcy = int(sx), int(sy - 250)
            # Giant tattered bat wings
            for side in (-1.0, 1.0):
                wing = [
                    (lcx + side * 40, lcy + 30),
                    (lcx + side * 210 * lb_u, lcy - 120 * lb_u),
                    (lcx + side * 380 * lb_u, lcy - 160 * lb_u),
                    (lcx + side * 340 * lb_u, lcy - 40 * lb_u),
                    (lcx + side * 300 * lb_u, lcy + 40 * lb_u),
                    (lcx + side * 250 * lb_u, lcy + 10 * lb_u),
                    (lcx + side * 200 * lb_u, lcy + 90 * lb_u),
                    (lcx + side * 120 * lb_u, lcy + 60 * lb_u),
                ]
                pygame.draw.polygon(bg, (*c_blk, lb_al), wing)
                pygame.draw.polygon(bg, (*c_red, max(0, min(255, int(lb_al * 1.4)))), wing, 3)
            # Demon head & curved horns
            pygame.draw.circle(bg, (*c_blk, lb_al), (lcx, lcy), int(78 * lb_u))
            for side in (-1.0, 1.0):
                horn = [(lcx + side * 34 * lb_u, lcy - 60 * lb_u), (lcx + side * 88 * lb_u, lcy - 150 * lb_u), (lcx + side * 112 * lb_u, lcy - 210 * lb_u), (lcx + side * 66 * lb_u, lcy - 96 * lb_u)]
                pygame.draw.polygon(bg, (*c_blk, max(0, min(255, int(lb_al * 1.3)))), horn)
                pygame.draw.polygon(bg, (*c_red, max(0, min(255, int(lb_al * 1.5)))), horn, 2)
                pygame.draw.circle(bg, (*c_red, max(0, min(255, int(220 * env * lb_u)))), (int(lcx + side * 28 * lb_u), int(lcy - 4)), max(3, int(10 * lb_u)))
                pygame.draw.circle(bg, (*c_hot, max(0, min(255, int(240 * env * lb_u)))), (int(lcx + side * 28 * lb_u), int(lcy - 4)), max(1, int(4 * lb_u)))

        # 3. Giant Rotating 5-LEAF ANTI-MAGIC DEVIL GATE inscribed behind Asta!
        gate_r = int(255 * (0.4 + 0.6 * min(1.0, prog / 0.30)))
        gy_c = int(sy - 104)
        ga = max(0, min(255, int(96 * env)))
        pygame.draw.circle(bg, (*c_crim, max(0, min(255, int(46 * env)))), (int(sx), gy_c), gate_r)
        pygame.draw.circle(bg, (*c_red, ga), (int(sx), gy_c), gate_r, 5)
        pygame.draw.circle(bg, (*c_blk, max(0, min(255, int(180 * env)))), (int(sx), gy_c), int(gate_r * 0.80), 6)
        pygame.draw.circle(bg, (*c_red, ga), (int(sx), gy_c), int(gate_r * 0.80), 2)
        pent = [(sx + math.cos(-anim_time * 0.9 + k * (math.tau * 2 / 5.0) - math.pi / 2) * gate_r * 0.78, gy_c + math.sin(-anim_time * 0.9 + k * (math.tau * 2 / 5.0) - math.pi / 2) * gate_r * 0.78) for k in range(5)]
        pygame.draw.polygon(bg, (*c_red, ga), pent, 3)
        _draw_five_leaf_clover(bg, sx, gy_c, gate_r * 0.34, (*c_blk, max(0, min(255, int(170 * env)))), (*c_red, max(0, min(255, int(160 * env)))), rot=anim_time * 0.7)

        # 4. Forked Black-Red ANTI-MAGIC THUNDERBOLTS crashing from the eclipse across the sky!
        rng_s = random.Random(int(anim_time * 13.0) * 733 + 41)
        for bi in range(5):
            bx_l = rng_s.uniform(80.0, SCREEN_WIDTH - 80.0)
            lpts = [(bx_l + rng_s.uniform(-40.0, 40.0), (k / 10.0) * GROUND_Y) for k in range(11)]
            pygame.draw.lines(bg, (*c_blk, max(0, min(255, int(170 * env)))), False, lpts, 7)
            pygame.draw.lines(bg, (*c_red, max(0, min(255, int(196 * env)))), False, lpts, 3)
            pygame.draw.lines(bg, (*c_hot, max(0, min(255, int(176 * env)))), False, lpts, 1)

        # 5. High-Energy Radial Anime Speed-Lines (black & crimson) zooming toward Asta!
        if 0.14 <= prog <= 0.80:
            sl_env = math.sin(((prog - 0.14) / 0.66) * math.pi)
            for li in range(32):
                ang_l = li * (math.tau / 32.0) + math.sin(anim_time * 8.0 + li) * 0.03
                r_in = 140.0 + (li % 4) * 30.0 - sl_env * 36.0
                p1 = (sx + math.cos(ang_l) * r_in, sy + math.sin(ang_l) * r_in)
                p2 = (sx + math.cos(ang_l) * 960.0, sy + math.sin(ang_l) * 960.0)
                lcol = c_red if li % 2 == 0 else c_blk
                pygame.draw.line(bg, (*lcol, max(0, min(255, int(84 * sl_env * env)))), p1, p2, 3 if li % 4 == 0 else 1)

        # 6. 44 Rising Anti-Magic Ash Embers & Crimson Sparks across the whole screen!
        for mi in range(44):
            mx = (mi * 71.0 + math.sin(anim_time * 3.1 + mi) * 30.0) % SCREEN_WIDTH
            my = (GROUND_Y - ((anim_time * (96.0 + (mi % 5) * 30.0) + mi * 43.0) % GROUND_Y))
            mc = c_red if mi % 3 != 0 else c_hot
            pygame.draw.circle(bg, (*mc, max(0, min(255, int(176 * env)))), (int(mx), int(my)), 2 + (mi % 3))

        surface.blit(bg, (0, 0))

    def draw_transform_foreground(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        """God-tier Devil Union shockwave flash, black-crimson letterbox bars & DEVIL UNION Awakening Cut-In Banner!"""
        if not self.alive or self.devil_transform_timer <= 0.0:
            return
        dur = max(0.01, self.TRANSFORM_DUR)
        prog = max(0.0, min(1.0, 1.0 - (self.devil_transform_timer / dur)))
        env = min(1.0, prog / 0.14) * min(1.0, (1.0 - prog) / 0.24)
        if env <= 0.02:
            return

        c_red = (246, 30, 54)
        c_hot = (255, 214, 220)
        fg = _get_trans_fs(1)

        # 1. Inverted Anti-Magic Climax Flash (black then crimson) right when Liebe fuses with Asta!
        if 0.20 <= prog <= 0.44:
            fl_u = math.sin(((prog - 0.20) / 0.24) * math.pi)
            if prog < 0.30:
                pygame.draw.rect(fg, (8, 2, 6, max(0, min(255, int(120 * fl_u)))), (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))
            else:
                pygame.draw.rect(fg, (255, 52, 72, max(0, min(255, int(82 * fl_u)))), (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))

        # 2. Black-Crimson Anime Letterbox Bars
        bar_h = int(26 * min(1.0, prog / 0.12) * min(1.0, (1.0 - prog) / 0.22))
        if bar_h >= 2:
            pygame.draw.rect(fg, (8, 2, 6, int(226 * env)), (0, 0, SCREEN_WIDTH, bar_h))
            pygame.draw.rect(fg, (8, 2, 6, int(226 * env)), (0, SCREEN_HEIGHT - bar_h, SCREEN_WIDTH, bar_h))
            pygame.draw.line(fg, (*c_red, int(240 * env)), (0, bar_h), (SCREEN_WIDTH, bar_h), 2)
            pygame.draw.line(fg, (*c_red, int(240 * env)), (0, SCREEN_HEIGHT - bar_h), (SCREEN_WIDTH, SCREEN_HEIGHT - bar_h), 2)

        # 3. DEVIL UNION Awakening Cut-In Banner
        if 0.14 <= prog <= 0.88:
            b_u = min(1.0, (prog - 0.14) / 0.12) * min(1.0, (0.88 - prog) / 0.18)
            slide = (1.0 - min(1.0, (prog - 0.14) / 0.14)) ** 3
            by = 178
            bh = 74
            pygame.draw.rect(fg, (12, 2, 8, int(226 * b_u)), (0, by, SCREEN_WIDTH, bh))
            pygame.draw.rect(fg, (120, 8, 24, int(70 * b_u)), (0, by, SCREEN_WIDTH, bh // 2))
            pygame.draw.line(fg, (*c_red, int(250 * b_u)), (0, by), (SCREEN_WIDTH, by), 3)
            pygame.draw.line(fg, (*c_red, int(250 * b_u)), (0, by + bh), (SCREEN_WIDTH, by + bh), 3)
            # Jagged black-red thunder streaks crackling inside banner
            rng_b = random.Random(int(anim_time * 18.0) * 97 + 5)
            for si in range(5):
                sx_s = int(((anim_time * (620 + si * 110) + si * 230) % (SCREEN_WIDTH + 300)) - 220)
                bpts = [(sx_s + k * 34, by + 10 + si * 13 + rng_b.uniform(-5, 5)) for k in range(6)]
                pygame.draw.lines(fg, (*c_red, int(150 * b_u)), False, bpts, 2)

            # Twin rotating 5-Leaf Anti-Magic Grimoire Seals
            for scx in (SCREEN_WIDTH // 2 - 340, SCREEN_WIDTH // 2 + 340):
                scy = by + bh // 2
                rot = anim_time * (3.4 if scx < SCREEN_WIDTH // 2 else -3.4)
                pygame.draw.circle(fg, (10, 4, 12, int(236 * b_u)), (scx, scy), 27)
                pygame.draw.circle(fg, (*c_red, int(244 * b_u)), (scx, scy), 27, 2)
                _draw_five_leaf_clover(fg, scx, scy, 18.0, (16, 8, 18, int(250 * b_u)), (*c_red, int(250 * b_u)), rot=rot)

            s_main = render_outlined_text("DEVIL UNION: LIEBE", get_font(28, bold=True), c_red, outline_color=(6, 2, 4), outline_width=3)
            s_sub = render_outlined_text("ANTI-MAGIC DEVIL FULLY UNITED  •  INFINITE SLASH EQUINOX, BLACK METEOR & BLACK HURRICANE!", get_font(12, bold=True), c_hot, outline_color=(6, 2, 4), outline_width=2)
            s_main.set_alpha(max(0, min(255, int(255 * b_u))))
            s_sub.set_alpha(max(0, min(255, int(255 * b_u))))
            ox_sl = int(slide * 140.0)
            fg.blit(s_main, s_main.get_rect(center=(SCREEN_WIDTH // 2 - ox_sl, by + 26)))
            fg.blit(s_sub, s_sub.get_rect(center=(SCREEN_WIDTH // 2 + ox_sl, by + 56)))

        surface.blit(fg, (0, 0))

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if not self.alive:
            return
        px, py = self.get_pos()
        sx = px - cam_x
        sy = py

        # 1. GOD-TIER 3-STAGE DEVIL UNION AWAKENING CENTERPIECE (Same highest tier as Noelle!)
        if self.devil_transform_timer > 0.0 and -360 <= sx <= SCREEN_WIDTH + 360:
            dur = max(0.01, self.TRANSFORM_DUR)
            prog = max(0.0, min(1.0, 1.0 - (self.devil_transform_timer / dur)))
            env = min(1.0, prog / 0.14) * min(1.0, (1.0 - prog) / 0.24)
            pw, ph = 360, 560
            pil = pygame.Surface((pw * 2, ph), pygame.SRCALPHA)
            pc = pw
            cy_a = ph - 74
            c_red, c_blk, c_hot, c_crim = (246, 30, 54), (12, 4, 14), (255, 214, 220), (150, 14, 32)

            # A. 3-TIER 3D-FORESHORTENED ROTATING 5-LEAF ANTI-MAGIC DEVIL CIRCLE beneath Asta!
            arr_u = min(1.0, prog / 0.24)
            arr_r = 52.0 + 128.0 * (1.0 - (1.0 - arr_u) ** 2)
            arr_ry = arr_r * 0.34
            for ring_sc, rcol, rw in ((1.0, c_blk, 8), (1.0, c_red, 3), (0.78, c_red, 2), (0.54, c_hot, 2)):
                rx_i = max(4, int(arr_r * ring_sc))
                ry_i = max(2, int(arr_ry * ring_sc))
                pygame.draw.ellipse(pil, (*rcol, max(0, min(255, int(240 * env)))), (pc - rx_i, cy_a - ry_i, rx_i * 2, ry_i * 2), rw)
            # Rotating inverted demonic pentagram projected on the ground!
            pent3d = [
                (pc + math.cos(-self.anim_time * 2.2 + k * (math.tau * 2 / 5.0) - math.pi / 2) * (arr_r * 0.92),
                 cy_a + math.sin(-self.anim_time * 2.2 + k * (math.tau * 2 / 5.0) - math.pi / 2) * (arr_ry * 0.92))
                for k in range(5)
            ]
            pygame.draw.polygon(pil, (*c_red, max(0, min(255, int(232 * env)))), pent3d, 2)
            # 5 orbiting 5-leaf anti-magic clovers & demon runes
            for ck in range(5):
                ca = -self.anim_time * 2.0 + ck * (math.tau / 5.0)
                _draw_five_leaf_clover(
                    pil,
                    pc + math.cos(ca) * (arr_r * 0.86),
                    cy_a + math.sin(ca) * (arr_ry * 0.86),
                    9.0,
                    (*c_blk, max(0, min(255, int(250 * env)))),
                    (*c_red, max(0, min(255, int(250 * env)))),
                    rot=ca,
                )

            # B. STAGE 1 (0.00 -> 0.38): 12 converging jagged black-red anti-magic bolts sucked INTO Asta!
            if prog < 0.38:
                conv_u = prog / 0.38
                conv_a = math.sin(conv_u * math.pi)
                rng_c = random.Random(int(self.anim_time * 20.0) * 311 + 7)
                for ci in range(12):
                    ang_c = ci * (math.tau / 12.0) - conv_u * 4.0
                    r_start = 252.0 * (1.0 - conv_u * 0.88)
                    pts_c = []
                    for k in range(6):
                        f = k / 5.0
                        rr = r_start + 80.0 * f
                        aa = ang_c - 0.5 * f + rng_c.uniform(-0.08, 0.08)
                        pts_c.append((pc + math.cos(aa) * rr, cy_a - 18 + math.sin(aa) * rr * 0.65))
                    pygame.draw.lines(pil, (*c_blk, max(0, min(255, int(232 * conv_a)))), False, pts_c, 6)
                    pygame.draw.lines(pil, (*c_red, max(0, min(255, int(248 * conv_a)))), False, pts_c, 2)
                    pygame.draw.circle(pil, (*c_hot, max(0, min(255, int(248 * conv_a)))), (int(pts_c[0][0]), int(pts_c[0][1])), 4)

            # C. 4-LAYER ERUPTING BLACK ANTI-MAGIC FLAME PILLAR with crimson core!
            pil_u = min(1.0, max(0.0, (prog - 0.08) / 0.22))
            if pil_u > 0.02:
                for bw, tw, turb, col_rgb, al_f in (
                    (70.0, 184.0, 26.0, c_blk, 196),
                    (44.0, 112.0, 18.0, c_crim, 186),
                    (22.0, 52.0, 9.0, c_red, 224),
                    (7.0, 18.0, 3.0, c_hot, 236),
                ):
                    lp_v, rp_v = [], []
                    for k in range(20):
                        f = k / 19.0
                        yy = cy_a + 14 - f * (cy_a + 14)
                        wob = math.sin(f * 21.0 - self.anim_time * 38.0) * turb * (0.26 + 0.74 * f)
                        hw = (bw + (tw - bw) * (f ** 1.25) + wob) * max(0.28, env * pil_u)
                        lp_v.append((pc - hw, yy))
                        rp_v.append((pc + hw, yy))
                    pygame.draw.polygon(pil, (*col_rgb, max(0, min(255, int(al_f * env * pil_u)))), lp_v + list(reversed(rp_v)))
                # Jagged anti-magic lightning arcing up and down the pillar!
                rng_p = random.Random(int(self.anim_time * 16.0) * 3571 + 42)
                for bi in range(5):
                    bpts = [(pc + rng_p.uniform(-120.0, 120.0) * (0.4 + 0.6 * (k / 13.0)), cy_a - (k / 13.0) * cy_a) for k in range(14)]
                    a_b = max(0, min(255, int(236 * env * pil_u)))
                    pygame.draw.lines(pil, (*c_blk, a_b), False, bpts, 6)
                    pygame.draw.lines(pil, (*c_red, a_b), False, bpts, 2)
                    pygame.draw.lines(pil, (*c_hot, a_b), False, bpts, 1)

            # D. STAGE 2: GODLY DEVIL UNION MANIFESTATION (Liebe Merge + Colossal Demon Wings + Horn Crown + Orbiting Swords!)
            man_u = min(1.0, max(0.0, (prog - 0.16) / 0.24))
            if man_u > 0.02:
                man_ease = 1.0 - (1.0 - man_u) ** 3

                # 1. LIEBE spiraling down from the eclipse & diving into Asta's body!
                merge_u = min(1.0, max(0.0, (prog - 0.14) / 0.36))
                if merge_u < 0.98:
                    sp_ang = -merge_u * math.tau * 2.2 - self.anim_time * 2.6
                    sp_rad = (1.0 - merge_u) * 155.0
                    lx = pc + math.cos(sp_ang) * sp_rad
                    ly = cy_a - 22 - (1.0 - merge_u) * 200.0 + math.sin(sp_ang) * sp_rad * 0.38
                    l_al = max(0, min(255, int(252 * (1.0 - max(0.0, (merge_u - 0.78) / 0.22)) * env)))
                    tr_pts = []
                    for tk in range(14):
                        tu = max(0.0, merge_u - tk * 0.025)
                        ta = -tu * math.tau * 2.2 - self.anim_time * 2.6
                        trr = (1.0 - tu) * 155.0
                        tr_pts.append((pc + math.cos(ta) * trr, cy_a - 22 - (1.0 - tu) * 200.0 + math.sin(ta) * trr * 0.38))
                    if len(tr_pts) >= 2:
                        pygame.draw.lines(pil, (*c_blk, int(l_al * 0.80)), False, tr_pts, 16)
                        pygame.draw.lines(pil, (*c_red, int(l_al * 0.92)), False, tr_pts, 4)
                    _draw_liebe_devil(pil, lx, ly, scale=2.0 - merge_u * 0.6, anim_t=self.anim_time * 2.0, alpha=l_al)

                # 2. COLOSSAL 7-RIB TATTERED BLACK-CRIMSON DEMON BAT WINGS ripping open behind Asta!
                flap = math.sin(self.anim_time * 10.5) * 14.0
                for side in (-1.0, 1.0):
                    w_pts_o = [(pc + side * 16, cy_a - 40)]
                    for ri in range(7):
                        ang_r = -1.10 + ri * 0.30
                        span = (286.0 - ri * 20.0) * man_ease
                        tip = (pc + side * math.cos(ang_r) * span, cy_a - 34 + math.sin(ang_r) * span + flap * (1.1 - ri * 0.12))
                        w_pts_o.append(tip)
                        # Scalloped membrane notch between ribs
                        if ri < 6:
                            ang_n = ang_r + 0.15
                            nspan = span * 0.72
                            w_pts_o.append((pc + side * math.cos(ang_n) * nspan, cy_a - 34 + math.sin(ang_n) * nspan + flap * 0.8))
                    w_pts_o.append((pc + side * 22, cy_a - 4))
                    pygame.draw.polygon(pil, (*c_blk, max(0, min(255, int(222 * env * man_ease)))), w_pts_o)
                    pygame.draw.polygon(pil, (*c_red, max(0, min(255, int(246 * env * man_ease)))), w_pts_o, 3)
                    # Crimson wing bones
                    for ri in range(7):
                        ang_r = -1.10 + ri * 0.30
                        span = (286.0 - ri * 20.0) * man_ease
                        tip = (pc + side * math.cos(ang_r) * span, cy_a - 34 + math.sin(ang_r) * span + flap * (1.1 - ri * 0.12))
                        pygame.draw.line(pil, (*c_red, max(0, min(255, int(214 * env * man_ease)))), (pc + side * 16, cy_a - 40), tip, 2)
                        pygame.draw.circle(pil, (*c_hot, max(0, min(255, int(232 * env)))), (int(tip[0]), int(tip[1])), 3)

                # 3. GIANT CURVED DEVIL HORN CROWN erupting above Asta with burning eyes!
                cr_y = cy_a - 150 - int(math.sin(self.anim_time * 7.0) * 5)
                for side in (-1.0, 1.0):
                    horn = [
                        (pc + side * 18 * man_ease, cr_y + 20),
                        (pc + side * 54 * man_ease, cr_y - 22 * man_ease),
                        (pc + side * 74 * man_ease, cr_y - 78 * man_ease),
                        (pc + side * 46 * man_ease, cr_y - 30 * man_ease),
                        (pc + side * 30 * man_ease, cr_y + 6),
                    ]
                    pygame.draw.polygon(pil, (*c_blk, max(0, min(255, int(242 * env * man_ease)))), horn)
                    pygame.draw.polygon(pil, (*c_red, max(0, min(255, int(250 * env * man_ease)))), horn, 3)
                _draw_five_leaf_clover(pil, pc, cr_y + 4, 15.0 * man_ease, (*c_blk, max(0, min(255, int(250 * env)))), (*c_red, max(0, min(255, int(250 * env)))), rot=self.anim_time * 2.0)

                # 4. 5 ORBITING ANTI-MAGIC SWORDS (Demon-Slayer, Demon-Dweller, Demon-Destroyer, Demon-Slasher x2)!
                for wi in range(5):
                    wa = -self.anim_time * 3.2 + wi * (math.tau / 5.0)
                    wx = pc + math.cos(wa) * (138.0 * man_ease)
                    wy = cy_a - 72 + math.sin(wa) * (40.0 * man_ease)
                    s_ang = wa + math.pi * 0.5
                    ca_s, sa_s = math.cos(s_ang), math.sin(s_ang)
                    blen = 34.0 if wi == 0 else 24.0
                    w_al = max(0, min(255, int(240 * env * man_ease)))
                    tip_s = (wx + ca_s * blen, wy + sa_s * blen)
                    hilt_s = (wx - ca_s * blen * 0.45, wy - sa_s * blen * 0.45)
                    pygame.draw.line(pil, (*c_blk, w_al), hilt_s, tip_s, 9 if wi == 0 else 6)
                    pygame.draw.line(pil, (*c_red, w_al), hilt_s, tip_s, 2)
                    pygame.draw.line(pil, (*c_hot, w_al), (wx - sa_s * 8, wy + ca_s * 8), (wx + sa_s * 8, wy - ca_s * 8), 2)

                # 5. 4 Expanding Black-Red Anti-Magic Shockwave rings
                for hi in range(4):
                    h_prog = (prog * 1.5 + hi * 0.25) % 1.0
                    hrx = int((70 + h_prog * 170) * env)
                    hry = max(8, int(hrx * 0.30))
                    ha = max(0, min(255, int(232 * math.sin(h_prog * math.pi) * env)))
                    pygame.draw.ellipse(pil, (*c_blk, ha), (pc - hrx, cy_a - 12 - hry, max(6, hrx * 2), hry * 2), 5)
                    pygame.draw.ellipse(pil, (*c_red, ha), (pc - hrx, cy_a - 12 - hry, max(6, hrx * 2), hry * 2), 2)

            surface.blit(pil, (int(sx - pc), int(sy - cy_a)))

        # 2. LIVE DEVIL UNION ANTI-MAGIC UPDRAFT RINGS & STREAMING BLACK-RED FLIGHT SLIPSTREAM!
        if self.devil_union and not self.has_collided and -180 <= sx <= SCREEN_WIDTH + 180:
            u_s = pygame.Surface((132, 76), pygame.SRCALPHA)
            for ri in range(2):
                prog = (self.anim_time * 1.85 + ri * 0.5) % 1.0
                rx_u = int(22 + prog * 38)
                ry_u = max(4, int(rx_u * 0.28))
                uy_u = int(58 - prog * 36)
                ua = max(0, min(255, int(175 * (1.0 - prog))))
                pygame.draw.ellipse(u_s, (16, 8, 18, ua), (66 - rx_u, uy_u - ry_u, rx_u * 2, ry_u * 2), 4)
                pygame.draw.ellipse(u_s, (252, 34, 58, ua), (66 - rx_u, uy_u - ry_u, rx_u * 2, ry_u * 2), 2)
            surface.blit(u_s, (int(sx - 66), int(sy - 12)))

        if self.launched and not self.has_collided and len(self.trail_points) >= 4:
            pts_t = [(tx - cam_x, ty) for tx, ty in self.trail_points[-22:]]
            n_t = len(pts_t)
            min_x = int(min(p[0] for p in pts_t)) - 26
            max_x = int(max(p[0] for p in pts_t)) + 26
            min_y = int(min(p[1] for p in pts_t)) - 26
            max_y = int(max(p[1] for p in pts_t)) + 26
            if max_x > 0 and min_x < SCREEN_WIDTH and (max_x - min_x) < 1600 and (max_y - min_y) < 900:
                rw, rh = max(4, max_x - min_x), max(4, max_y - min_y)
                tr_s = pygame.Surface((rw, rh), pygame.SRCALPHA)
                for i in range(n_t - 1):
                    f = (i + 1) / float(n_t)
                    p0 = (pts_t[i][0] - min_x, pts_t[i][1] - min_y)
                    p1 = (pts_t[i + 1][0] - min_x, pts_t[i + 1][1] - min_y)
                    a_o = max(0, min(255, int((185 if self.devil_union else 110) * f)))
                    w_o = max(3, int((14 if self.devil_union else 8) * f))
                    pygame.draw.line(tr_s, (14, 8, 18, a_o), p0, p1, w_o + 4)
                    pygame.draw.line(tr_s, (246, 28, 52, a_o), p0, p1, max(2, int(w_o * 0.65)))
                    pygame.draw.line(tr_s, (255, 224, 228, min(255, int(a_o * 1.1))), p0, p1, max(1, w_o // 4))
                surface.blit(tr_s, (min_x, min_y))

        super().draw(surface, cam_x)


class NoelleBird(Bird):
    """LIMITED COLLAB — Cosmic Bird X Black Clover: Noelle Silva!
    - Click Noelle Silva on the slingshot BEFORE launching to open her 3-Card Transformation Selector:
        1. Water Valkyrie Armor -> 2 Skills: Water Lancer | Sea Dragon's Roar
        2. Spirit Dive Model Undine -> 2 Skills: Water Tsunami | Water Bubbles (3s sky lift -> pop & fall!)
        3. Spirit Dive Model Leviathan -> 2 Skills: Water Dragon Dance (4s devour loop) | Ultimate Water Magic: Leviathan (up to 10s back-to-back shadow blitz!)
    - Normal Noelle (if launched untransformed): Water Creation Magic — Sea Dragon's Surge!
    """

    bird_key = "noelle"
    name = "Noelle Silva"
    classification = "Cosmic Bird X Black Clover"
    ability_name = "Water Magic / 3 Forms"
    ability_hint = "Click on Slingshot -> Choose 3 Forms: Valkyrie Armor • Spirit Dive Undine • Leviathan!"
    strength_hint = "Click on Slingshot -> 3 Transformation Cards!"
    base_radius = 22.0
    base_mass = 4.4
    primary_color = (48, 196, 255)
    material_multipliers = {
        "glass": 3.0,
        "wood": 3.0,
        "stone": 2.9,
        "reinforced": 2.9,
        "iron": 2.9,
        "obsidian_block": 2.9,
        "titanium": 2.9,
        "mythril": 2.9,
        "tnt": 2.6,
    }
    TRANSFORMS: tuple[str, str, str] = ("valkyrie", "undine", "leviathan")
    FORM_SKILLS: dict[str, tuple[str, str]] = {
        "valkyrie": ("water_lancer", "sea_dragons_roar"),
        "undine": ("water_tsunami", "water_bubbles"),
        "leviathan": ("water_dragon_dance", "ultimate_leviathan"),
    }
    FORM_DISPLAY_NAMES: dict[str, str] = {
        "normal": "Noelle Silva",
        "valkyrie": "Water Valkyrie Noelle",
        "undine": "Spirit Dive: Undine",
        "leviathan": "Spirit Dive: Leviathan",
    }

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.noelle_form: str = "normal"
        self.noelle_transform_timer: float = 0.0
        self.water_magic_effect: object | None = None
        self.chosen_skill: str | None = None
        self.water_magic_done: bool = False

    TRANSFORM_DUR: float = 1.90

    def transform_form(self, form_key: str, game: Game) -> bool:
        """Transform Noelle Silva on the slingshot into one of her 3 Royal Water Magic / Spirit Dive forms!"""
        if self.launched or not self.alive or form_key not in self.TRANSFORMS:
            return False
        self.noelle_form = form_key
        self.noelle_transform_timer = self.TRANSFORM_DUR
        self.impact_squash_timer = 0.34
        px, py = self.get_pos()

        if form_key == "valkyrie":
            game.sounds.play("noelle_transform_valkyrie", volume=1.0, cooldown=0.0)
            c1, c2, lbl = (52, 192, 255), (218, 248, 255), "WATER VALKYRIE ARMOR!"
        elif form_key == "undine":
            game.sounds.play("noelle_transform_undine", volume=1.0, cooldown=0.0)
            c1, c2, lbl = (56, 246, 238), (255, 234, 146), "SPIRIT DIVE: UNDINE!"
        else:
            game.sounds.play("noelle_transform_leviathan", volume=1.0, cooldown=0.0)
            c1, c2, lbl = (24, 138, 255), (255, 214, 76), "SPIRIT DIVE: LEVIATHAN!"

        game.particles.spawn_ring(px, py, 268.0, c1, duration=0.68, width=10, fill_alpha=88)
        game.particles.spawn_ring(px, py, 184.0, c2, duration=0.52, width=7, fill_alpha=102)
        game.particles.spawn_ring(px, py, 108.0, WHITE, duration=0.38, width=5, fill_alpha=136)
        game.particles.spawn_noelle_water_burst(px, py, radius=52.0, mode=form_key)
        game.particles.spawn_feathers(px, py, c1, count=26)
        game.particles.spawn_feathers(px, py, c2, count=18)
        # Clear any prior Noelle transform banner text so rapid form switches stay crisp!
        if hasattr(game.particles, "texts"):
            _old_lbls = ("WATER VALKYRIE ARMOR!", "SPIRIT DIVE: UNDINE!", "SPIRIT DIVE: LEVIATHAN!")
            game.particles.texts[:] = [ft for ft in game.particles.texts if getattr(ft, "text", "") not in _old_lbls]
        game.particles.spawn_text(px, py - 84.0, lbl, c2 if form_key != "valkyrie" else (156, 238, 255), size=29, duration=1.55)
        game.particles.add_shake(15.0 if form_key == "leviathan" else 12.0)
        return True

    def can_activate_ability(self) -> bool:
        return self.launched and self.alive and not self.ability_used and not self.dying

    def _pick_form_skill(self, game: Game) -> str:
        skills = self.FORM_SKILLS.get(self.noelle_form)
        if not skills:
            return "sea_dragons_surge"
        forced = getattr(game, "_noelle_forced_skill", None)
        if forced in skills:
            return str(forced)
        bags: dict[str, list[str]] = getattr(game, "_noelle_skill_bags", {})
        bag = bags.get(self.noelle_form)
        if not bag:
            bag = list(skills)
            random.shuffle(bag)
            bags[self.noelle_form] = bag
            game._noelle_skill_bags = bags  # type: ignore[attr-defined]
        return bag.pop(0)

    def _do_ability(self, game: Game) -> None:
        from entities import NoelleWaterMagicEffect

        px, py = self.get_pos()
        chosen = self._pick_form_skill(game)
        self.chosen_skill = chosen
        self.water_magic_done = False

        if self.body is not None:
            self.body.velocity = (0.0, 0.0)
            self.body.angular_velocity = 0.0
            self.body.angle = 0.0

        eff = NoelleWaterMagicEffect(self, chosen, px, py, game, form=self.noelle_form)
        self.water_magic_effect = eff
        game.noelle_water_magics.append(eff)

        mode = self.noelle_form if self.noelle_form in self.TRANSFORMS else "valkyrie"
        ring_c = (54, 198, 255) if mode == "valkyrie" else ((56, 246, 238) if mode == "undine" else (255, 214, 76))
        game.particles.spawn_ring(px, py, 178.0, ring_c, duration=0.40, width=8, fill_alpha=80)
        game.particles.spawn_noelle_water_burst(px, py, radius=34.0, mode=mode)
        game.particles.add_shake(9.0 if self.noelle_form != "normal" else 6.0)

    def tick_idle_animation(self, dt: float) -> None:
        super().tick_idle_animation(dt)
        if self.noelle_transform_timer > 0.0:
            self.noelle_transform_timer = max(0.0, self.noelle_transform_timer - dt)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if self.noelle_transform_timer > 0.0:
            self.noelle_transform_timer = max(0.0, self.noelle_transform_timer - dt)
        if self.water_magic_effect is not None and not getattr(self.water_magic_effect, "alive", False):
            self.water_magic_effect = None
            self.water_magic_done = True
            self.has_collided = True
            self.low_speed_time = 0.9

    def is_settled(self) -> bool:
        if self.water_magic_effect is not None and getattr(self.water_magic_effect, "alive", False):
            return False
        if self.water_magic_done:
            return True
        return super().is_settled()

    def _visual_state(self) -> dict:
        in_magic = self.water_magic_effect is not None and getattr(self.water_magic_effect, "alive", False)
        return {
            "war_cry": in_magic or self.noelle_transform_timer > 0.0 or (self.launched and not self.has_collided),
            "dizzy": False if in_magic else (self.has_collided and not self.dying),
            "noelle_form": self.noelle_form,
            "noelle_transform": self.noelle_transform_timer,
            "in_magic": in_magic,
            "launched": self.launched,
        }

    def _transform_palette(self) -> tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]:
        if self.noelle_form == "undine":
            return ((8, 52, 74), (36, 226, 234), (128, 254, 248), (255, 236, 152))
        if self.noelle_form == "leviathan":
            return ((6, 16, 54), (16, 86, 224), (56, 214, 255), (255, 214, 76))
        return ((8, 28, 72), (28, 146, 246), (112, 232, 255), (240, 254, 255))

    def draw_transform_backdrop(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        """Godly full-screen atmospheric shift, caustic god-rays, anime speed-lines & colossal sky silhouettes during Noelle's transformation!"""
        if not self.alive or self.noelle_transform_timer <= 0.0:
            return
        dur = max(0.01, self.TRANSFORM_DUR)
        prog = max(0.0, min(1.0, 1.0 - (self.noelle_transform_timer / dur)))
        env = min(1.0, prog / 0.14) * min(1.0, (1.0 - prog) / 0.24)
        if env <= 0.02:
            return

        px, py = self.get_pos()
        sx = max(80.0, min(SCREEN_WIDTH - 80.0, px - cam_x))
        sy = max(80.0, min(SCREEN_HEIGHT - 80.0, py))
        c_sky, c_out, c_mid, c_core = self._transform_palette()

        bg = _get_trans_fs(0)
        bg.fill((*c_sky, max(0, min(255, int((168 if self.noelle_form == "leviathan" else 136) * env)))))

        # 1. Sweeping Celestial / Underwater Caustic God-Rays pouring down from the heavens!
        for si in range(7):
            sx_r = int(((si * 220 + anim_time * (52.0 if self.noelle_form == "leviathan" else 34.0)) % (SCREEN_WIDTH + 260)) - 130)
            ray_a = max(0, min(255, int(34 * env)))
            pygame.draw.polygon(bg, (*c_mid, ray_a), [(sx_r, 0), (sx_r + 72, 0), (sx_r + 178, GROUND_Y), (sx_r + 68, GROUND_Y)])

        # 2. Form-Specific Colossal Translucent Sky Silhouette behind the battlefield!
        if self.noelle_form == "valkyrie":
            # Colossal translucent Seraphic Water-Valkyrie Wings spanning the heavens behind Noelle!
            wing_span = min(1.0, max(0.0, (prog - 0.16) / 0.36))
            if wing_span > 0.02:
                for side in (-1.0, 1.0):
                    for fi in range(6):
                        fa = -1.05 + fi * 0.28
                        flen = (430.0 - fi * 38.0) * wing_span
                        tip = (sx + side * math.cos(fa) * flen, sy - 60 + math.sin(fa) * flen)
                        mid_p = (sx + side * math.cos(fa) * flen * 0.56, sy - 88 + math.sin(fa) * flen * 0.52)
                        fpoly = [(sx, sy - 20), (mid_p[0], mid_p[1] - 28), tip, (mid_p[0], mid_p[1] + 24)]
                        pygame.draw.polygon(bg, (*c_out, max(0, min(255, int(44 * env)))), fpoly)
                        pygame.draw.polygon(bg, (*c_core, max(0, min(255, int(62 * env)))), fpoly, 2)
        elif self.noelle_form == "undine":
            # Giant Rotating Saint Cathedral Rose-Window Halo blazing behind the slingshot!
            r_rose = int(265 * (0.45 + 0.55 * min(1.0, prog / 0.35)))
            ra_rose = max(0, min(255, int(74 * env)))
            pygame.draw.circle(bg, (*c_mid, max(0, min(255, int(32 * env)))), (int(sx), int(sy - 110)), r_rose)
            pygame.draw.circle(bg, (*c_core, ra_rose), (int(sx), int(sy - 110)), r_rose, 4)
            pygame.draw.circle(bg, (*c_mid, ra_rose), (int(sx), int(sy - 110)), int(r_rose * 0.76), 2)
            for k in range(12):
                a_r = anim_time * 0.9 + k * (math.tau / 12.0)
                p1 = (sx + math.cos(a_r) * (r_rose * 0.25), sy - 110 + math.sin(a_r) * (r_rose * 0.25))
                p2 = (sx + math.cos(a_r) * r_rose, sy - 110 + math.sin(a_r) * r_rose)
                pygame.draw.line(bg, (*c_core, ra_rose), p1, p2, 2)
            for off_t in (0.0, math.pi / 3.0):
                t_pts = [(sx + math.cos(anim_time * 1.1 + off_t + k * (math.tau / 3.0)) * (r_rose * 0.92), sy - 110 + math.sin(anim_time * 1.1 + off_t + k * (math.tau / 3.0)) * (r_rose * 0.92)) for k in range(3)]
                pygame.draw.polygon(bg, (*c_core, ra_rose), t_pts, 2)
        else:
            # Colossal Abyssal Storm Sea-Dragon Vortex coiling across the sky + distant forked gold lightning!
            sp_pts = [(k / 27.0 * (SCREEN_WIDTH + 140.0) - 70.0, 210.0 + math.sin((k / 27.0) * math.tau * 1.5 - anim_time * 2.4) * 92.0) for k in range(28)]
            pygame.draw.lines(bg, (22, 118, 246, max(0, min(255, int(54 * env)))), False, sp_pts, 48)
            pygame.draw.lines(bg, (84, 226, 255, max(0, min(255, int(68 * env)))), False, sp_pts, 18)
            pygame.draw.lines(bg, (255, 218, 82, max(0, min(255, int(64 * env)))), False, sp_pts, 4)
            rng_s = random.Random(int(anim_time * 11.0) * 521 + 19)
            for bi in range(3):
                bx_l = rng_s.uniform(120.0, SCREEN_WIDTH - 120.0)
                lpts = [(bx_l + rng_s.uniform(-34.0, 34.0), (k / 9.0) * GROUND_Y) for k in range(10)]
                pygame.draw.lines(bg, (255, 224, 96, max(0, min(255, int(92 * env)))), False, lpts, 3)
                pygame.draw.lines(bg, (238, 254, 255, max(0, min(255, int(105 * env)))), False, lpts, 1)

        # 3. High-Energy Radial Anime Focus Speed-Lines zooming toward Noelle during climax!
        if 0.14 <= prog <= 0.78:
            sl_env = math.sin(((prog - 0.14) / 0.64) * math.pi)
            for li in range(28):
                ang_l = li * (math.tau / 28.0) + math.sin(anim_time * 7.0 + li) * 0.03
                r_in = 148.0 + (li % 4) * 32.0 - sl_env * 34.0
                r_out = 940.0
                p1 = (sx + math.cos(ang_l) * r_in, sy + math.sin(ang_l) * r_in)
                p2 = (sx + math.cos(ang_l) * r_out, sy + math.sin(ang_l) * r_out)
                pygame.draw.line(bg, (*c_core, max(0, min(255, int(52 * sl_env * env)))), p1, p2, 2 if li % 3 == 0 else 1)

        # 4. Rising Luminous Elemental Mana Orbs & Sparkling Petals across the whole screen!
        for mi in range(38):
            mx = (mi * 79.0 + math.sin(anim_time * 2.6 + mi) * 34.0) % SCREEN_WIDTH
            my = (GROUND_Y - ((anim_time * (72.0 + (mi % 5) * 24.0) + mi * 47.0) % GROUND_Y))
            mc = c_core if mi % 3 == 0 else c_mid
            mr = 2 + (mi % 3)
            pygame.draw.circle(bg, (*mc, max(0, min(255, int(158 * env)))), (int(mx), int(my)), mr)

        surface.blit(bg, (0, 0))

    def draw_transform_foreground(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        """Godly anime metamorphosis screen flash, sleek ocean-gold letterbox bars & Royal Awakening Crest Cut-In Banner!"""
        if not self.alive or self.noelle_transform_timer <= 0.0:
            return
        dur = max(0.01, self.TRANSFORM_DUR)
        prog = max(0.0, min(1.0, 1.0 - (self.noelle_transform_timer / dur)))
        env = min(1.0, prog / 0.14) * min(1.0, (1.0 - prog) / 0.24)
        if env <= 0.02:
            return

        c_sky, c_out, c_mid, c_core = self._transform_palette()
        fg = _get_trans_fs(1)

        # 1. Blinding Prismatic Metamorphosis Climax Flash right when armor/spirit locks in (prog ~ 0.28)!
        if 0.20 <= prog <= 0.42:
            fl_u = math.sin(((prog - 0.20) / 0.22) * math.pi)
            fl_col = (168, 254, 248) if self.noelle_form == "undine" else (138, 236, 255)
            pygame.draw.rect(fg, (*fl_col, max(0, min(255, int(74 * fl_u)))), (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))

        # 2. Sleek Translucent Anime Letterbox Bars sliding in at top & bottom!
        bar_h = int(24 * min(1.0, prog / 0.12) * min(1.0, (1.0 - prog) / 0.22))
        if bar_h >= 2:
            pygame.draw.rect(fg, (4, 12, 32, int(212 * env)), (0, 0, SCREEN_WIDTH, bar_h))
            pygame.draw.rect(fg, (4, 12, 32, int(212 * env)), (0, SCREEN_HEIGHT - bar_h, SCREEN_WIDTH, bar_h))
            pygame.draw.line(fg, (*c_core, int(232 * env)), (0, bar_h), (SCREEN_WIDTH, bar_h), 2)
            pygame.draw.line(fg, (*c_core, int(232 * env)), (0, SCREEN_HEIGHT - bar_h), (SCREEN_WIDTH, SCREEN_HEIGHT - bar_h), 2)

        # 3. Godly Anime Cut-In Awakening Banner sweeping horizontally across the upper battlefield!
        if 0.14 <= prog <= 0.88:
            b_u = min(1.0, (prog - 0.14) / 0.12) * min(1.0, (0.88 - prog) / 0.18)
            slide = (1.0 - min(1.0, (prog - 0.14) / 0.14)) ** 3
            by = 178
            bh = 74
            # Translucent royal gradient banner ribbon
            pygame.draw.rect(fg, (6, 18, 48, int(212 * b_u)), (0, by, SCREEN_WIDTH, bh))
            pygame.draw.rect(fg, (*c_out, int(52 * b_u)), (0, by, SCREEN_WIDTH, bh // 2))
            pygame.draw.line(fg, (*c_mid, int(245 * b_u)), (0, by), (SCREEN_WIDTH, by), 3)
            pygame.draw.line(fg, (*c_core, int(245 * b_u)), (0, by + bh), (SCREEN_WIDTH, by + bh), 3)
            # Sweeping anime speed streaks inside banner
            for si in range(6):
                sy_s = by + 10 + si * 11
                sx_s = int(((anim_time * (540 + si * 90) + si * 210) % (SCREEN_WIDTH + 300)) - 220)
                pygame.draw.line(fg, (*c_core, int(118 * b_u)), (sx_s, sy_s), (sx_s + 160, sy_s), 2)

            # Twin Rotating 6-Point Royal Water Magic Seals flanking the banner title!
            for scx in (SCREEN_WIDTH // 2 - 340, SCREEN_WIDTH // 2 + 340):
                scy = by + bh // 2
                rot = anim_time * (3.2 if scx < SCREEN_WIDTH // 2 else -3.2)
                pygame.draw.circle(fg, (*c_mid, int(235 * b_u)), (scx, scy), 25, 2)
                pygame.draw.circle(fg, (*c_core, int(220 * b_u)), (scx, scy), 19, 1)
                for off_s in (0.0, math.pi / 3.0):
                    tri = [(scx + math.cos(rot + off_s + k * (math.tau / 3.0)) * 22, scy + math.sin(rot + off_s + k * (math.tau / 3.0)) * 22) for k in range(3)]
                    pygame.draw.polygon(fg, (*c_core, int(225 * b_u)), tri, 2)

            if self.noelle_form == "valkyrie":
                t_main, t_sub = "WATER VALKYRIE ARMOR", "ROYAL VALKYRIE DRESS AWAKENED  •  2 OVERPOWERED LANCE & DRAGON SKILLS!"
            elif self.noelle_form == "undine":
                t_main, t_sub = "SPIRIT DIVE: MODEL UNDINE", "SAINT STAGE WATER SPIRIT AWAKENED  •  TSUNAMI & SKY BUBBLES UNLOCKED!"
            else:
                t_main, t_sub = "SPIRIT DIVE: MODEL LEVIATHAN", "SEA-GOD DRAGON ARMOR AWAKENED  •  DRAGON DANCE & 10s SHADOW BLITZ!"

            s_main = render_outlined_text(t_main, get_font(27, bold=True), c_core, outline_color=(6, 14, 38), outline_width=3)
            s_sub = render_outlined_text(t_sub, get_font(12, bold=True), c_mid, outline_color=(6, 14, 38), outline_width=2)
            s_main.set_alpha(max(0, min(255, int(255 * b_u))))
            s_sub.set_alpha(max(0, min(255, int(255 * b_u))))
            ox_sl = int(slide * 140.0)
            fg.blit(s_main, s_main.get_rect(center=(SCREEN_WIDTH // 2 - ox_sl, by + 26)))
            fg.blit(s_sub, s_sub.get_rect(center=(SCREEN_WIDTH // 2 + ox_sl, by + 56)))

        surface.blit(fg, (0, 0))

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if not self.alive:
            return
        px, py = self.get_pos()
        sx = px - cam_x
        sy = py

        # 1. GODLY 3-STAGE FORM-SPECIFIC TRANSFORMATION AWAKENING CENTERPIECE!
        if self.noelle_transform_timer > 0.0 and -360 <= sx <= SCREEN_WIDTH + 360:
            dur = max(0.01, self.TRANSFORM_DUR)
            prog = max(0.0, min(1.0, 1.0 - (self.noelle_transform_timer / dur)))
            env = min(1.0, prog / 0.14) * min(1.0, (1.0 - prog) / 0.24)
            pw, ph = 360, 560
            pil = pygame.Surface((pw * 2, ph), pygame.SRCALPHA)
            pc = pw
            cy_n = ph - 74
            _, c_out, c_mid, c_core = self._transform_palette()

            # A. 3-TIER 3D-FORESHORTENED ROTATING WATER MAGIC SANCTUARY ARRAY beneath Noelle!
            arr_u = min(1.0, prog / 0.26)
            arr_r = (48.0 + 124.0 * (1.0 - (1.0 - arr_u) ** 2))
            arr_ry = arr_r * 0.34
            for ring_sc, rcol, rw in ((1.0, c_out, 5), (0.96, c_core, 2), (0.76, c_mid, 3), (0.52, c_core, 2)):
                rx_i = max(4, int(arr_r * ring_sc))
                ry_i = max(2, int(arr_ry * ring_sc))
                pygame.draw.ellipse(pil, (*rcol, max(0, min(255, int(238 * env)))), (pc - rx_i, cy_n - ry_i, rx_i * 2, ry_i * 2), rw)
            # Counter-rotating 6-point Royal Water Hexagram projected onto the 3D ground circle!
            for off_h, spd_h in ((0.0, 2.4), (math.pi / 3.0, -2.4)):
                tri_3d = [
                    (pc + math.cos(self.anim_time * spd_h + off_h + k * (math.tau / 3.0)) * (arr_r * 0.90),
                     cy_n + math.sin(self.anim_time * spd_h + off_h + k * (math.tau / 3.0)) * (arr_ry * 0.90))
                    for k in range(3)
                ]
                pygame.draw.polygon(pil, (*c_core, max(0, min(255, int(222 * env)))), tri_3d, 2)
            # 12 Orbiting Arcane Runes around the outer sanctuary ellipse!
            for rk in range(12):
                ra = self.anim_time * 2.8 + rk * (math.tau / 12.0)
                rx_r = pc + math.cos(ra) * (arr_r * 0.84)
                ry_r = cy_n + math.sin(ra) * (arr_ry * 0.84)
                pygame.draw.circle(pil, (*c_core, max(0, min(255, int(244 * env)))), (int(rx_r), int(ry_r)), 3)

            # B. STAGE 1 (0.00 -> 0.34): 12 SPIRALING CONVERGING HYDRO-MANA RIBBONS & ORBS whipping into Noelle!
            if prog < 0.38:
                conv_u = prog / 0.38
                conv_a = math.sin(conv_u * math.pi)
                for ci in range(12):
                    ang_c = ci * (math.tau / 12.0) + conv_u * 4.2
                    rad_start = 240.0 * (1.0 - conv_u * 0.88)
                    rad_tail = min(280.0, rad_start + 74.0)
                    p_head = (pc + math.cos(ang_c) * rad_start, cy_n - 16 + math.sin(ang_c) * rad_start * 0.65)
                    p_tail = (pc + math.cos(ang_c - 0.55) * rad_tail, cy_n - 16 + math.sin(ang_c - 0.55) * rad_tail * 0.65)
                    pygame.draw.line(pil, (*c_mid, max(0, min(255, int(224 * conv_a)))), p_tail, p_head, 4)
                    pygame.draw.circle(pil, (*c_core, max(0, min(255, int(248 * conv_a)))), (int(p_head[0]), int(p_head[1])), 6)
                    pygame.draw.circle(pil, WHITE, (int(p_head[0]), int(p_head[1])), 3)

            # C. 4-LAYER FLARING CELESTIAL / OCEANIC AWAKENING LIGHT PILLAR!
            pil_u = min(1.0, max(0.0, (prog - 0.08) / 0.22))
            if pil_u > 0.02:
                for bw, tw, turb, col_rgb, al_f in (
                    (64.0, 172.0, 18.0, c_out, 118),
                    (38.0, 102.0, 12.0, c_mid, 168),
                    (18.0, 44.0, 6.0, c_core, 218),
                    (6.0, 16.0, 2.5, WHITE, 240),
                ):
                    lp_v, rp_v = [], []
                    for k in range(20):
                        f = k / 19.0
                        yy = cy_n + 14 - f * (cy_n + 14)
                        wob = math.sin(f * 18.0 - self.anim_time * 32.0) * turb * (0.26 + 0.74 * f)
                        hw = (bw + (tw - bw) * (f ** 1.32) + wob) * max(0.28, env * pil_u)
                        lp_v.append((pc - hw, yy))
                        rp_v.append((pc + hw, yy))
                    pygame.draw.polygon(pil, (*col_rgb, max(0, min(255, int(al_f * env * pil_u)))), lp_v + list(reversed(rp_v)))

            # D. STAGE 2: GODLY FORM-SPECIFIC MANIFESTATION!
            man_u = min(1.0, max(0.0, (prog - 0.18) / 0.24))
            if man_u > 0.02:
                man_ease = 1.0 - (1.0 - man_u) ** 3
                if self.noelle_form == "valkyrie":
                    # 1. GIGANTIC TRANSLUCENT HOLOGRAPHIC VALKYRIE LANCE plunging vertically from the heavens!
                    lance_y = cy_n - 52 - (1.0 - man_ease) * 260.0
                    l_al = max(0, min(255, int(218 * env * man_ease)))
                    l_blade = [(pc, lance_y - 310), (pc - 22, lance_y - 110), (pc - 36, lance_y - 44), (pc, lance_y + 24), (pc + 36, lance_y - 44), (pc + 22, lance_y - 110)]
                    pygame.draw.polygon(pil, (58, 206, 255, int(l_al * 0.72)), l_blade)
                    pygame.draw.polygon(pil, (238, 254, 255, l_al), l_blade, 2)
                    pygame.draw.line(pil, (255, 255, 255, l_al), (pc, lance_y - 304), (pc, lance_y + 18), 4)
                    # Twin rising spiral aqua ribbons wrapping the vertical lance pillar!
                    for ph_w in (0.0, math.pi):
                        rib_v = [(pc + math.sin((k / 23.0) * math.tau * 3.0 - self.anim_time * 24.0 + ph_w) * (54.0 + (k / 23.0) * 62.0), cy_n - (k / 23.0) * (cy_n - 10)) for k in range(24)]
                        pygame.draw.lines(pil, (188, 248, 255, max(0, min(255, int(232 * env * man_ease)))), False, rib_v, 4)

                    # 2. COLOSSAL 7-PLUME SERAPHIC WATER-VALKYRIE ANGEL WINGS unfolding behind Noelle (350px span)!
                    flap = math.sin(self.anim_time * 9.5) * 14.0
                    for side in (-1.0, 1.0):
                        for fi in range(7):
                            ang_f = -1.08 + fi * 0.27
                            span = (268.0 - fi * 22.0) * man_ease
                            arch_x = pc + side * math.cos(ang_f - 0.14) * (span * 0.56)
                            arch_y = cy_n - 34 + math.sin(ang_f - 0.14) * (span * 0.52) - 24.0 + flap * (1.0 - fi * 0.10)
                            tip_x = pc + side * math.cos(ang_f) * span
                            tip_y = cy_n - 20 + math.sin(ang_f) * span + flap * (1.15 - fi * 0.10)
                            f_out = [(pc + side * 14, cy_n - 14 + fi * 4), (arch_x, arch_y - 16), (tip_x, tip_y), (arch_x, arch_y + 15)]
                            f_in = [(pc + side * 16, cy_n - 14 + fi * 4), (arch_x, arch_y - 7), (tip_x, tip_y), (arch_x, arch_y + 6)]
                            pygame.draw.polygon(pil, (32, 166, 252, max(0, min(255, int(152 * env * man_ease)))), f_out)
                            pygame.draw.polygon(pil, (148, 240, 255, max(0, min(255, int(196 * env * man_ease)))), f_in)
                            pygame.draw.polygon(pil, (242, 254, 255, max(0, min(255, int(238 * env * man_ease)))), f_out, 2)
                            pygame.draw.line(pil, (255, 255, 255, max(0, min(255, int(245 * env * man_ease)))), (pc + side * 18, cy_n - 14 + fi * 4), (tip_x, tip_y), 2)
                            # Sparkling crystal droplets trailing off every feather tip!
                            pygame.draw.circle(pil, (244, 254, 255, max(0, min(255, int(232 * env)))), (int(tip_x + side * 12), int(tip_y - 6)), 3)

                    # 3. 3 Angled Armor Lock-On Rings flashing around Noelle!
                    for ai in range(3):
                        rx_a = int((76 + ai * 26) * man_ease)
                        ry_a = max(6, int(rx_a * 0.30))
                        ay_a = cy_n - 18 - ai * 28 + int(math.sin(self.anim_time * 12.0 + ai) * 6)
                        pygame.draw.ellipse(pil, (238, 254, 255, max(0, min(255, int(224 * env)))), (pc - rx_a, ay_a - ry_a, rx_a * 2, ry_a * 2), 2)

                elif self.noelle_form == "undine":
                    # 1. FULL-BODY QUEEN WATER SPIRIT UNDINE spiraling gracefully down and merging into Noelle!
                    merge_u = min(1.0, max(0.0, (prog - 0.16) / 0.34))
                    if merge_u < 0.98:
                        sp_ang = merge_u * math.tau * 2.0 + self.anim_time * 2.2
                        sp_rad = (1.0 - merge_u) * 145.0
                        ux = pc + math.cos(sp_ang) * sp_rad
                        uy = cy_n - 20 - (1.0 - merge_u) * 190.0 + math.sin(sp_ang) * sp_rad * 0.38
                        u_al = max(0, min(255, int(252 * (1.0 - max(0.0, (merge_u - 0.78) / 0.22)) * env)))
                        # Flowing turquoise-gold spirit trail ribbon behind Queen Undine!
                        ut_pts = []
                        for tk in range(14):
                            tu = max(0.0, merge_u - tk * 0.025)
                            ta = tu * math.tau * 2.0 + self.anim_time * 2.2
                            tr = (1.0 - tu) * 145.0
                            ut_pts.append((pc + math.cos(ta) * tr, cy_n - 20 - (1.0 - tu) * 190.0 + math.sin(ta) * tr * 0.38))
                        if len(ut_pts) >= 2:
                            pygame.draw.lines(pil, (64, 248, 244, int(u_al * 0.65)), False, ut_pts, 14)
                            pygame.draw.lines(pil, (255, 238, 152, int(u_al * 0.85)), False, ut_pts, 4)
                        _draw_undine_spirit(pil, ux, uy, scale=1.75 - merge_u * 0.55, anim_t=self.anim_time * 2.0, alpha=u_al)

                    # 2. 5 ASCENDING CONCENTRIC GOLDEN SAINT CATHEDRAL HALO RINGS with spinning star-spokes!
                    for hi in range(5):
                        h_prog = (prog * 1.35 + hi * 0.20) % 1.0
                        hy_r = cy_n - 28 - h_prog * (cy_n - 36)
                        hrx = int((64 + hi * 24 + h_prog * 58) * env)
                        hry = max(8, int(hrx * 0.28))
                        ha = max(0, min(255, int(238 * math.sin(h_prog * math.pi) * env)))
                        pygame.draw.ellipse(pil, (255, 234, 138, ha), (pc - hrx, int(hy_r) - hry, max(6, hrx * 2), hry * 2), 4)
                        pygame.draw.ellipse(pil, (132, 254, 250, ha), (pc - int(hrx * 0.86), int(hy_r) - int(hry * 0.86), max(4, int(hrx * 1.72)), max(4, int(hry * 1.72))), 2)

                    # 3. GIANT RADIANT SAINT CROWN EMBLEM manifesting above Noelle!
                    cr_y = cy_n - 148 - int(math.sin(self.anim_time * 6.0) * 6)
                    cr_sc = 1.0 * man_ease
                    cr_pts = [
                        (pc - 58 * cr_sc, cr_y + 18), (pc - 68 * cr_sc, cr_y - 24), (pc - 28 * cr_sc, cr_y - 4),
                        (pc, cr_y - 46), (pc + 28 * cr_sc, cr_y - 4), (pc + 68 * cr_sc, cr_y - 24), (pc + 58 * cr_sc, cr_y + 18),
                    ]
                    pygame.draw.polygon(pil, (58, 244, 238, max(0, min(255, int(148 * env * man_ease)))), cr_pts)
                    pygame.draw.polygon(pil, (255, 234, 138, max(0, min(255, int(248 * env * man_ease)))), cr_pts, 3)
                    pygame.draw.circle(pil, (255, 252, 224, max(0, min(255, int(245 * env)))), (pc, int(cr_y - 12)), max(3, int(9 * cr_sc)))

                    # 4. 18 Iridescent Pearl Undine Bubbles ascending gracefully!
                    for bi in range(18):
                        b_u = (prog * 1.45 + bi * 0.11) % 1.0
                        bx_b = pc + math.sin(bi * 2.1 + self.anim_time * 3.8) * (42.0 + (bi % 4) * 32.0)
                        by_b = cy_n - b_u * (cy_n - 20)
                        br_b = 6 + (bi % 4) * 3
                        ba_b = max(0, min(255, int(218 * math.sin(b_u * math.pi) * env)))
                        pygame.draw.circle(pil, (86, 250, 246, int(ba_b * 0.45)), (int(bx_b), int(by_b)), br_b)
                        pygame.draw.circle(pil, (242, 254, 255, ba_b), (int(bx_b), int(by_b)), br_b, 2)

                else:
                    # 1. MASSIVE 24-SEGMENT ARTICULATED SEA-GOD LEVIATHAN DRAGON COILING IN TRUE 3D AROUND THE PILLAR!
                    climb = min(1.0, max(0.0, (prog - 0.12) / 0.34))
                    n_seg = 24
                    seg_pts = []
                    for k in range(n_seg):
                        f = k / float(n_seg - 1)
                        ca_c = self.anim_time * 9.5 + f * math.tau * 2.15
                        rad_c = (72.0 + f * 78.0) * max(0.45, env)
                        sx_d = pc + math.cos(ca_c) * rad_c
                        sy_d = cy_n + 10.0 - f * (cy_n - 84.0) * climb
                        z_front = math.sin(ca_c)  # >0 = front of pillar, <0 = behind pillar
                        seg_pts.append((sx_d, sy_d, z_front, f))
                    # Draw back coils darker, front coils blazing electric cyan + royal gold!
                    for pass_front in (False, True):
                        for k in range(n_seg - 1):
                            x0, y0, z0, f0 = seg_pts[k]
                            x1, y1, z1, f1 = seg_pts[k + 1]
                            is_f = (z0 + z1) * 0.5 >= 0.0
                            if is_f != pass_front:
                                continue
                            w_seg = max(6, int((28.0 - f0 * 10.0) * (1.0 if is_f else 0.78)))
                            c_s1 = (16, 86, 228) if is_f else (10, 42, 134)
                            c_s2 = (66, 224, 255) if is_f else (28, 124, 214)
                            al_s = max(0, min(255, int((242 if is_f else 156) * env)))
                            pygame.draw.line(pil, (*c_s1, al_s), (x0, y0), (x1, y1), w_seg + 8)
                            pygame.draw.line(pil, (*c_s2, al_s), (x0, y0), (x1, y1), w_seg)
                            if is_f:
                                pygame.draw.line(pil, (255, 222, 88, al_s), (x0, y0), (x1, y1), 3)
                                # Serrated golden dorsal scale crest every 2nd front segment!
                                if k % 2 == 0:
                                    pygame.draw.polygon(pil, (255, 216, 78, al_s), [(x0, y0 - 4), ((x0 + x1) * 0.5, (y0 + y1) * 0.5 - 22), (x1, y1 - 4)])

                    # 2. ROARING HORNED SEA-GOD LEVIATHAN DRAGON HEAD AT THE COIL APEX!
                    hx_d, hy_d, _, _ = seg_pts[-1]
                    hx_p, hy_p, _, _ = seg_pts[-2]
                    hang = math.atan2(hy_d - hy_p, hx_d - hx_p)
                    ca_h, sa_h = math.cos(hang), math.sin(hang)
                    up_s = 1.0 if ca_h >= 0.0 else -1.0
                    px_h, py_h = -sa_h * up_s, ca_h * up_s
                    def _lhp(along: float, across: float) -> tuple[float, float]:
                        return (hx_d + ca_h * along + px_h * across, hy_d + sa_h * along + py_h * across)
                    h_al = max(0, min(255, int(248 * env * man_ease)))
                    # Swept golden Sea-God dragon horns!
                    for sd in (-1.0, 1.0):
                        h_horn = [_lhp(-4, sd * 12), _lhp(-38, sd * 38), _lhp(-64, sd * 42), _lhp(-30, sd * 22)]
                        pygame.draw.polygon(pil, (255, 218, 78, h_al), h_horn)
                    # Roaring upper & lower jaws + glowing hydro core + fangs!
                    j_open = 18.0 + abs(math.sin(self.anim_time * 14.0)) * 10.0
                    up_j = [_lhp(-22, -16), _lhp(16, -24), _lhp(58, -14 - j_open * 0.4), _lhp(50, -2 - j_open * 0.3), _lhp(-16, 4)]
                    dn_j = [_lhp(-16, 6), _lhp(44, 12 + j_open * 0.55), _lhp(34, 24 + j_open * 0.4), _lhp(-14, 18)]
                    rc_d = _lhp(28, 2)
                    pygame.draw.circle(pil, (88, 238, 255, h_al), (int(rc_d[0]), int(rc_d[1])), 16)
                    pygame.draw.circle(pil, (255, 255, 255, h_al), (int(rc_d[0]), int(rc_d[1])), 8)
                    pygame.draw.polygon(pil, (18, 92, 232, h_al), up_j)
                    pygame.draw.polygon(pil, (255, 218, 78, h_al), up_j, 2)
                    pygame.draw.polygon(pil, (18, 92, 232, h_al), dn_j)
                    pygame.draw.polygon(pil, (255, 218, 78, h_al), dn_j, 2)
                    ey_d = _lhp(14, -12)
                    pygame.draw.circle(pil, (255, 224, 86, h_al), (int(ey_d[0]), int(ey_d[1])), 6)
                    pygame.draw.circle(pil, WHITE, (int(ey_d[0]), int(ey_d[1])), 3)

                    # 3. 6 MULTI-FORKED JAGGED GOLDEN-SAPPHIRE SEA-GOD LIGHTNING BOLTS crashing into the slingshot!
                    rng_l = random.Random(int(self.anim_time * 18.0) * 419 + 99)
                    for li in range(6):
                        bx0 = pc + (li - 2.5) * 76.0
                        lpts = [(bx0 + rng_l.uniform(-32.0, 32.0) * (1.0 - k / 12.0 * 0.35), (k / 11.0) * (cy_n + 8)) for k in range(12)]
                        pygame.draw.lines(pil, (46, 188, 255, max(0, min(255, int(196 * env)))), False, lpts, 7)
                        pygame.draw.lines(pil, (255, 220, 86, max(0, min(255, int(248 * env)))), False, lpts, 3)
                        pygame.draw.lines(pil, (246, 254, 255, max(0, min(255, int(252 * env)))), False, lpts, 1)
                        # Side fork branch!
                        mid_k = lpts[5]
                        fork_p = [mid_k, (mid_k[0] + rng_l.uniform(-68, 68), mid_k[1] + rng_l.uniform(28, 76)), (mid_k[0] + rng_l.uniform(-108, 108), mid_k[1] + rng_l.uniform(68, 128))]
                        pygame.draw.lines(pil, (255, 224, 96, max(0, min(255, int(224 * env)))), False, fork_p, 2)

            surface.blit(pil, (int(sx - pc), int(sy - cy_n)))

        # 2. LIVE FORM WATER-RING UPDRAFT & SILKY AQUA FLIGHT SLIPSTREAM!
        if self.noelle_form != "normal" and not self.has_collided and -180 <= sx <= SCREEN_WIDTH + 180:
            u_s = pygame.Surface((132, 76), pygame.SRCALPHA)
            c_r1 = (54, 198, 255) if self.noelle_form == "valkyrie" else ((56, 246, 238) if self.noelle_form == "undine" else (24, 134, 248))
            c_r2 = (224, 250, 255) if self.noelle_form == "valkyrie" else ((255, 234, 146) if self.noelle_form == "undine" else (255, 214, 76))
            for ri in range(2):
                prog_u = (self.anim_time * 1.75 + ri * 0.5) % 1.0
                rx_u = int(22 + prog_u * 38)
                ry_u = max(4, int(rx_u * 0.28))
                uy_u = int(58 - prog_u * 36)
                ua = max(0, min(255, int(172 * (1.0 - prog_u))))
                pygame.draw.ellipse(u_s, (*c_r1, ua), (66 - rx_u, uy_u - ry_u, rx_u * 2, ry_u * 2), 3)
                pygame.draw.ellipse(u_s, (*c_r2, ua), (66 - rx_u, uy_u - ry_u, rx_u * 2, ry_u * 2), 1)
            surface.blit(u_s, (int(sx - 66), int(sy - 12)))

        if self.launched and not self.has_collided and len(self.trail_points) >= 4:
            pts_t = [(tx - cam_x, ty) for tx, ty in self.trail_points[-22:]]
            n_t = len(pts_t)
            min_x = int(min(p[0] for p in pts_t)) - 24
            max_x = int(max(p[0] for p in pts_t)) + 24
            min_y = int(min(p[1] for p in pts_t)) - 24
            max_y = int(max(p[1] for p in pts_t)) + 24
            if max_x > 0 and min_x < SCREEN_WIDTH and (max_x - min_x) < 1600 and (max_y - min_y) < 900:
                rw, rh = max(4, max_x - min_x), max(4, max_y - min_y)
                tr_s = pygame.Surface((rw, rh), pygame.SRCALPHA)
                tr_c = (48, 192, 255) if self.noelle_form in ("normal", "valkyrie") else ((54, 246, 238) if self.noelle_form == "undine" else (24, 128, 244))
                tr_hi = (255, 220, 94) if self.noelle_form == "leviathan" else (228, 252, 255)
                for i in range(n_t - 1):
                    f = (i + 1) / float(n_t)
                    p0 = (pts_t[i][0] - min_x, pts_t[i][1] - min_y)
                    p1 = (pts_t[i + 1][0] - min_x, pts_t[i + 1][1] - min_y)
                    a_o = max(0, min(255, int((178 if self.noelle_form != "normal" else 112) * f)))
                    w_o = max(3, int((13 if self.noelle_form != "normal" else 8) * f))
                    pygame.draw.line(tr_s, (*tr_c, a_o), p0, p1, w_o + 3)
                    pygame.draw.line(tr_s, (*tr_hi, min(255, int(a_o * 1.1))), p0, p1, max(1, w_o // 3))
                surface.blit(tr_s, (min_x, min_y))

        super().draw(surface, cam_x)


class SolarisBird(Bird):
    bird_key = "solaris"
    name = "Solaris"
    classification = "Sun God"
    ability_name = "Solar Cataclysm"
    ability_hint = "3 Big Solar Meteors + 1 Massive Sun Meteor dropping on the highest Pig!"
    strength_hint = "GOD-TIER Solar Meteor Barrage"
    base_radius = 21.0
    base_mass = 4.2
    primary_color = (255, 192, 34)
    material_multipliers = {"glass": 2.8, "wood": 3.0, "stone": 2.8, "reinforced": 2.8, "iron": 2.7, "tnt": 2.5}

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.sun_core_timer = 0.0
        self.sun_core_pos = (0.0, 0.0)
        self.big_meteors_left = 0
        self._meteor_cd = 0.0
        self._meteor_xs: list[float] = []
        self.massive_phase = "idle"  # idle | telegraph | done
        self.massive_timer = 0.0
        self.massive_target_x = 1550.0
        self.massive_target_y = 320.0

    def _do_ability(self, game: Game) -> None:
        px, py = self.get_pos()
        self.sun_core_timer = 0.72
        self.sun_core_pos = (px, py)

        # Compute 3 well-spaced castle strike lanes for the 3 Big Solar Meteors!
        live_xs = sorted(float(b.body.position.x) for b in game.blocks if b.alive)
        if not live_xs:
            live_xs = sorted(float(p.body.position.x) for p in game.pigs if p.alive)
        if len(live_xs) >= 3:
            lo, hi = live_xs[0], live_xs[-1]
            span = max(240.0, hi - lo)
            self._meteor_xs = [lo + span * 0.18, (lo + hi) * 0.5, hi - span * 0.18]
        else:
            base_x = max(720.0, min(WORLD_WIDTH - 360.0, px + 220.0))
            self._meteor_xs = [base_x - 130.0, base_x + 40.0, base_x + 210.0]

        self.big_meteors_left = 3
        self._meteor_cd = 0.0
        self.massive_phase = "idle"
        self.massive_timer = 0.0

        game.particles.spawn_ring(px, py, 195.0, WHITE, duration=0.34, width=9, fill_alpha=85)
        game.particles.spawn_ring(px, py, 145.0, GOLD, duration=0.28, width=7, fill_alpha=75)
        game.particles.spawn_feathers(px, py, GOLD, count=18)
        game.particles.add_shake(12.0)
        game.particles.spawn_text(px, py - 40, "SOLAR METEORS!", GOLD, size=27)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if self.sun_core_timer > 0.0:
            self.sun_core_timer = max(0.0, self.sun_core_timer - dt)

        # Phase 1: Drop 3 BIG blazing Solar Meteors across the castle!
        if self.big_meteors_left > 0:
            self._meteor_cd -= dt
            if self._meteor_cd <= 0.0:
                idx = 3 - self.big_meteors_left
                self.big_meteors_left -= 1
                self._meteor_cd = 0.16
                tx = self._meteor_xs[idx] if idx < len(self._meteor_xs) else 1550.0
                mx = max(420.0, min(WORLD_WIDTH - 100.0, tx - 65.0))
                my = -42.0
                if game.space is not None:
                    game.projectiles.append(SpecialProjectile(game.space, mx, my, 130.0, 840.0, kind="big_solar_meteor"))
                    game.sounds.play("launch", volume=0.72, cooldown=0.04)
                    game.particles.spawn_ring(mx, 22.0, 85.0, GOLD, duration=0.26, width=6, fill_alpha=70)

                # After the 3rd Big Meteor launches, lock onto the HIGHEST alive Pig for the Massive Sun Meteor!
                if self.big_meteors_left == 0:
                    self.massive_phase = "telegraph"
                    self.massive_timer = 0.28
                    alive_pigs = [p for p in game.pigs if p.alive]
                    prio = {"emperor": 4, "king": 3, "knight": 2, "helmet": 1, "minion": 0}
                    if alive_pigs:
                        # Pick the HIGHEST (smallest y!) alive Pig; break ties by highest pig tier!
                        highest = min(alive_pigs, key=lambda p: (float(p.body.position.y), -prio.get(p.tier, 0)))
                        self.massive_target_x = float(highest.body.position.x)
                        self.massive_target_y = float(highest.body.position.y)
                    else:
                        self.massive_target_x = self._meteor_xs[1] if len(self._meteor_xs) > 1 else 1550.0
                        self.massive_target_y = GROUND_Y - 120.0
                    game.particles.spawn_beam((self.massive_target_x, 0.0), (self.massive_target_x, self.massive_target_y), color=(255, 148, 32), width=24, duration=0.34)
                    game.particles.spawn_ring(self.massive_target_x, self.massive_target_y, 92.0, GOLD, duration=0.34, width=6, fill_alpha=55)
                    game.particles.spawn_text(self.massive_target_x, max(95.0, self.massive_target_y - 72.0), "MASSIVE METEOR!", (255, 224, 92), size=28, duration=0.95)
                    game.sounds.play("star_ping", volume=0.92, cooldown=0.0)

        # Phase 2: Drop 1 MASSIVE Sun Meteor straight vertically onto the HIGHEST Pig!
        elif self.massive_phase == "telegraph":
            self.massive_timer -= dt
            if self.massive_timer <= 0.0:
                self.massive_phase = "done"
                if game.space is not None:
                    game.projectiles.append(
                        SpecialProjectile(game.space, self.massive_target_x, -72.0, 0.0, 960.0, kind="massive_solar_meteor")
                    )
                    game.sounds.play("explosion", volume=0.78, cooldown=0.0)
                    game.particles.spawn_ring(self.massive_target_x, 32.0, 155.0, (255, 168, 42), duration=0.34, width=9, fill_alpha=85)

    def is_settled(self) -> bool:
        if self.big_meteors_left > 0 or self.massive_phase == "telegraph":
            return False
        return super().is_settled()

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if self.sun_core_timer > 0.0:
            t = self.sun_core_timer / 0.72
            sx = int(self.sun_core_pos[0] - cam_x)
            sy = int(self.sun_core_pos[1])
            rad = int(165 * (1.2 - t * 0.4))
            sun = pygame.Surface((rad * 2 + 8, rad * 2 + 8), pygame.SRCALPHA)
            c = rad + 4
            pygame.draw.circle(sun, (255, 192, 34, int(115 * t)), (c, c), rad)
            pygame.draw.circle(sun, (255, 244, 152, int(175 * t)), (c, c), int(rad * 0.62))
            pygame.draw.circle(sun, (255, 255, 255, int(235 * t)), (c, c), int(rad * 0.30))
            surface.blit(sun, (sx - c, sy - c))
        if self.massive_phase == "telegraph":
            tx = int(self.massive_target_x - cam_x)
            ty = int(self.massive_target_y)
            if -120 <= tx <= SCREEN_WIDTH + 120:
                t = max(0.0, self.massive_timer / 0.28)
                rr = int(42 + 46 * t)
                pygame.draw.circle(surface, (255, 118, 24), (tx, ty), rr, 4)
                pygame.draw.circle(surface, GOLD, (tx, ty), max(10, rr // 2), 3)
        super().draw(surface, cam_x)


class SeraphBird(Bird):
    bird_key = "seraph"
    name = "Seraph"
    classification = "Seraphim"
    ability_name = "Heavenly Judgement"
    ability_hint = "Splits into 5 radiant Seraphim + calls down 4 Sky Pillars of Light!"
    strength_hint = "GOD-TIER Sky Smite & Swarm"
    base_radius = 18.0
    base_mass = 2.8
    primary_color = (108, 208, 255)
    material_multipliers = {"glass": 3.4, "wood": 2.8, "stone": 2.4, "reinforced": 2.4, "iron": 2.3, "tnt": 2.2}

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.pillar_xs: list[float] = []
        self.pillar_timer = 0.0

    def _do_ability(self, game: Game) -> None:
        if self.body is None or self.space is None:
            return
        px, py = self.get_pos()
        vx, vy = self.get_velocity()
        speed = max(680.0, math.hypot(vx, vy) * 1.18)
        base_ang = math.atan2(vy, vx)

        # 1. Split into 5 high-velocity luminous Seraph Avatars fanning across every castle floor!
        split_group = 9001
        if self.shape is not None:
            self.shape.filter = pymunk.ShapeFilter(group=split_group)
        self.body.velocity = (math.cos(base_ang) * speed, math.sin(base_ang) * speed)

        perp_x = -math.sin(base_ang)
        perp_y = math.cos(base_ang)
        for sign_i, spread_deg in ((-2, -22.0), (-1, -11.0), (1, 11.0), (2, 22.0)):
            ang = base_ang + math.radians(spread_deg)
            sx_c = px + perp_x * sign_i * 14.0
            sy_c = py + perp_y * sign_i * 14.0
            clone = SeraphBird(sx_c, sy_c)
            clone.radius = 15.5
            clone.mass = 2.4
            clone.ability_used = True
            clone.is_clone = True
            clone.launch(self.space, (sx_c, sy_c), (math.cos(ang) * speed, math.sin(ang) * speed), collision_group=split_group)
            game.active_birds.append(clone)

        # 2. Call down 4 colossal Heavenly Pillars of Light straight from heaven onto Pigs & Towers!
        alive_pigs = [p for p in game.pigs if p.alive]
        prio = {"emperor": 4, "king": 3, "knight": 2, "helmet": 1, "minion": 0}
        alive_pigs.sort(key=lambda p: (prio.get(p.tier, 0), -abs(float(p.body.position.x) - (px + 260.0))), reverse=True)
        chosen_xs: list[float] = []
        for p in alive_pigs:
            tx = float(p.body.position.x)
            if all(abs(tx - cx) > 70.0 for cx in chosen_xs):
                chosen_xs.append(tx)
            if len(chosen_xs) >= 4:
                break
        while len(chosen_xs) < 4:
            chosen_xs.append(max(500.0, min(WORLD_WIDTH - 140.0, px + 140.0 + len(chosen_xs) * 145.0)))

        self.pillar_xs = chosen_xs
        self.pillar_timer = 0.62
        for tx in chosen_xs:
            affectable = game.get_affectable_pigs((tx, 0.0))
            game.particles.spawn_beam((tx, 0.0), (tx, GROUND_Y), color=(196, 246, 255), width=26, duration=0.52)
            game.particles.spawn_beam((tx, 0.0), (tx, GROUND_Y), color=GOLD, width=12, duration=0.45)
            game.particles.spawn_ring(tx, GROUND_Y - 24.0, 155.0, (176, 238, 255), duration=0.38, width=8, fill_alpha=75)
            # Smite every block & exposed pig inside the vertical Heavenly Pillar column!
            for blk in list(game.blocks):
                if blk.alive and abs(float(blk.body.position.x) - tx) <= 56.0:
                    blk.body.apply_impulse_at_world_point((0.0, 950.0), blk.body.position)
                    if blk.take_damage(260.0):
                        game._destroy_block(blk)
            for pig in list(game.pigs):
                if pig.alive and abs(float(pig.body.position.x) - tx) <= 64.0:
                    if id(pig) not in affectable:
                        game.can_affect_pig(pig, (tx, 0.0), show_shield=True)
                        continue
                    if pig.take_damage(290.0):
                        game._destroy_pig(pig)

        game.particles.spawn_ring(px, py, 140.0, (186, 242, 255), duration=0.34, width=8, fill_alpha=75)
        game.particles.spawn_ring(px, py, 92.0, GOLD, duration=0.26, width=6, fill_alpha=65)
        game.particles.add_shake(18.0)
        game.particles.spawn_feathers(px, py, WHITE, count=18)
        game.particles.spawn_text(px, py - 38, "HEAVENLY JUDGEMENT!", (212, 248, 255), size=26)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if self.pillar_timer > 0.0:
            self.pillar_timer = max(0.0, self.pillar_timer - dt)

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if self.pillar_timer > 0.0 and self.pillar_xs:
            t = self.pillar_timer / 0.62
            pw = max(14, int(52 * t))
            for tx in self.pillar_xs:
                sx = int(tx - cam_x)
                if -80 <= sx <= SCREEN_WIDTH + 80:
                    col_s = pygame.Surface((pw + 24, int(GROUND_Y)), pygame.SRCALPHA)
                    cx_l = (pw + 24) // 2
                    pygame.draw.rect(col_s, (168, 236, 255, int(115 * t)), (cx_l - pw // 2, 0, pw, int(GROUND_Y)))
                    pygame.draw.rect(col_s, (255, 242, 168, int(185 * t)), (cx_l - pw // 4, 0, max(4, pw // 2), int(GROUND_Y)))
                    surface.blit(col_s, (sx - cx_l, 0))
        super().draw(surface, cam_x)


class ZeusBird(Bird):
    bird_key = "zeus"
    name = "Zeus"
    classification = "Thunder God"
    ability_name = "Olympic Storm"
    ability_hint = "10-ton hypersonic Thunder Dash + 10 chain bolts + 5 Sky Thunderbolts!"
    strength_hint = "GOD-TIER Lightning Crusher"
    base_radius = 21.0
    base_mass = 4.4
    primary_color = (242, 192, 36)
    material_multipliers = {"glass": 2.6, "wood": 3.4, "stone": 2.8, "reinforced": 2.9, "iron": 3.2, "tnt": 2.5}

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.dash_timer = 0.0
        self.sky_bolts_left = 0
        self._sky_bolt_cd = 0.0

    def _do_ability(self, game: Game) -> None:
        if self.body is None:
            return
        px, py = self.get_pos()
        vx, vy = self.get_velocity()
        spd = math.hypot(vx, vy)
        dx, dy = (1.0, 0.0) if spd < 10.0 else (vx / spd, vy / spd)
        # Ascend into a 10-ton hypersonic Thunder God!
        self.body.mass = 10.0
        self.body.moment = pymunk.moment_for_circle(10.0, 0.0, self.radius)
        boost_speed = max(1750.0, spd * 2.4)
        self.body.velocity = (dx * boost_speed, dy * boost_speed)
        self.dash_timer = 0.85
        self.sky_bolts_left = 5
        self._sky_bolt_cd = 0.08

        # Chain 10 blinding Olympic lightning bolts across exposed Pigs, TNT & armored blocks in 480px!
        affectable = game.get_affectable_pigs((px, py))
        pool = [
            e
            for e in [p for p in game.pigs if id(p) in affectable]
            + [b for b in game.blocks if b.material == "tnt"]
            + list(game.blocks)
            if e.alive
        ]
        seen: set[int] = set()
        targets: list[object] = []
        for e in pool:
            if id(e) not in seen:
                d = math.hypot(float(e.body.position.x) - px, float(e.body.position.y) - py)
                if d <= 480.0:
                    seen.add(id(e))
                    targets.append((0 if hasattr(e, "tier") else (1 if getattr(e, "material", "") == "tnt" else 2), d, e))
        targets.sort(key=lambda item: (item[0], item[1]))

        prev_pt = (px, py)
        for _, _, ent in targets[:10]:
            if not ent.alive:
                continue
            ex, ey = float(ent.body.position.x), float(ent.body.position.y)
            game.particles.spawn_lightning(prev_pt, (ex, ey), color=(255, 242, 92))
            game.particles.spawn_ring(ex, ey, 65.0, (168, 244, 255), duration=0.22, width=5, fill_alpha=65)
            prev_pt = (ex, ey)
            if hasattr(ent, "tier"):
                if ent.take_damage(235.0):
                    game._destroy_pig(ent)
            else:
                if ent.take_damage(230.0):
                    game._destroy_block(ent)

        game.particles.spawn_ring(px, py, 165.0, GOLD, duration=0.34, width=9, fill_alpha=80)
        game.particles.spawn_ring(px, py, 110.0, (168, 248, 255), duration=0.26, width=6, fill_alpha=70)
        game.particles.spawn_feathers(px, py, GOLD, count=16)
        game.particles.add_shake(18.0)
        game.particles.spawn_text(px, py - 38, "OLYMPIC STORM!", GOLD, size=27)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if not self.alive or self.body is None:
            return
        if self.dash_timer > 0.0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            if not self.has_collided:
                self.body.apply_force_at_world_point((0.0, -GRAVITY * self.body.mass * 0.78), self.body.position)
            px, py = self.get_pos()
            if random.random() < 0.65:
                game.particles.spawn_feathers(px, py, random.choice([GOLD, (168, 248, 255)]), count=1)
        # Call down 5 crashing Sky-to-Earth Thunderbolts onto the fortress!
        if self.sky_bolts_left > 0:
            self._sky_bolt_cd -= dt
            if self._sky_bolt_cd <= 0.0:
                self._sky_bolt_cd = 0.14
                self.sky_bolts_left -= 1
                px, py = self.get_pos()
                alive_targets = [p for p in game.pigs if p.alive and game.can_affect_pig(p, (float(p.body.position.x), 0.0))] or [b for b in game.blocks if b.alive]
                if alive_targets:
                    tgt = random.choice(alive_targets)
                    tx, ty = float(tgt.body.position.x), float(tgt.body.position.y)
                    # Strike topmost roof block above column if striking from the sky
                    roof_hits = [b for b in game.blocks if b.alive and abs(float(b.body.position.x) - tx) <= b.width * 0.5 + 10.0 and float(b.body.position.y) < ty]
                    if roof_hits:
                        top_b = min(roof_hits, key=lambda b: float(b.body.position.y))
                        ty = float(top_b.body.position.y) - top_b.height * 0.5
                else:
                    tx, ty = min(WORLD_WIDTH - 120.0, px + 180.0), GROUND_Y - 40.0
                game.particles.spawn_lightning((tx + random.uniform(-45, 45), 0.0), (tx, ty), color=(255, 244, 118))
                game.particles.spawn_lightning((tx, 0.0), (tx, ty), color=(158, 246, 255))
                game.sounds.play("explosion", volume=0.72, cooldown=0.08)
                game.apply_radial_impulse(tx, ty, radius=185.0, force=1750.0, damage=220.0, chain_tnt=True)
                game.particles.spawn_ring(tx, ty, 175.0, GOLD, duration=0.30, width=8, fill_alpha=72)
                game.particles.add_shake(12.0)

    def is_settled(self) -> bool:
        if self.alive and (self.sky_bolts_left > 0 or self.dash_timer > 0.0):
            return False
        return super().is_settled()


class HadesBird(Bird):
    bird_key = "hades"
    name = "Hades"
    classification = "Underworld"
    ability_name = "Stygian Abyss"
    ability_hint = "380px Soul Vortex pull -> 390px Underworld Nova + 5 Soul Geysers + 3 Orbs!"
    strength_hint = "GOD-TIER Abyss Annihilator"
    base_radius = 24.0
    base_mass = 6.2
    primary_color = (76, 198, 255)
    material_multipliers = {"glass": 2.6, "wood": 2.8, "stone": 3.2, "reinforced": 3.2, "iron": 3.2, "tnt": 2.5}

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.fuse_timer: float | None = None
        self.fuse_duration = 1.2
        self.abyss_timer = 0.0
        self.exploded = False
        self._spark_timer = 0.0

    def can_activate_ability(self) -> bool:
        return self.launched and self.alive and not self.ability_used and not self.exploded and self.abyss_timer <= 0.0

    def on_collision(self, game: Game, other: object, impulse: float) -> None:
        super().on_collision(game, other, impulse)
        if not self.exploded and self.fuse_timer is None and self.abyss_timer <= 0.0:
            self.fuse_timer = self.fuse_duration

    def _do_ability(self, game: Game) -> None:
        self._begin_abyss(game)

    def _begin_abyss(self, game: Game) -> None:
        if self.exploded or not self.alive or self.abyss_timer > 0.0:
            return
        self.ability_used = True
        self.fuse_timer = None
        self.abyss_timer = 0.36
        px, py = self.get_pos()
        if self.body is not None:
            self.body.velocity = (self.body.velocity.x * 0.12, self.body.velocity.y * 0.12)
        game.particles.spawn_ring(px, py, 370.0, (132, 64, 248), duration=0.36, width=10, fill_alpha=75)
        game.particles.spawn_text(px, py - 40, "STYGIAN ABYSS!", (118, 238, 255), size=26)

    def _detonate(self, game: Game) -> None:
        if self.exploded or not self.alive:
            return
        self.exploded = True
        self.ability_used = True
        self.abyss_timer = 0.0
        px, py = self.get_pos()
        space_ref = self.space
        self.remove_from_space()
        # 1. Colossal 390px Stygian Soulfire Nova!
        game.trigger_explosion(px, py, radius=390.0, force=3000.0, damage=400.0, shake=28.0, label="SOULFIRE NOVA!")
        game.particles.spawn_ring(px, py, 410.0, (76, 224, 255), duration=0.48, width=12, fill_alpha=88)
        game.particles.spawn_ring(px, py, 300.0, (148, 72, 255), duration=0.40, width=10, fill_alpha=80)
        # 2. 5 Underworld Soulfire Geyser Beams erupting from beneath castles!
        for dx in (-220.0, -110.0, 0.0, 110.0, 220.0):
            gx = max(380.0, min(WORLD_WIDTH - 120.0, px + dx))
            game.particles.spawn_beam((gx, GROUND_Y), (gx, GROUND_Y - 340.0), color=(76, 218, 255), width=18, duration=0.44)
            game.apply_radial_impulse(gx, GROUND_Y - 55.0, radius=135.0, force=1450.0, damage=190.0, chain_tnt=True)
        # 3. Scatter 3 explosive Stygian Soul Orbs!
        if space_ref is not None:
            for ang_deg in (-55.0, -25.0, 10.0):
                ang = math.radians(ang_deg)
                game.projectiles.append(SpecialProjectile(space_ref, px + math.cos(ang) * 20, py + math.sin(ang) * 20, math.cos(ang) * 540.0, math.sin(ang) * 540.0 - 160.0, kind="soul_orb"))

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if not self.alive or self.exploded or not self.launched:
            return
        # Phase 1: Stygian Abyss Vortex pulls ALL blocks & pigs within 380px violently inward!
        if self.abyss_timer > 0.0:
            self.abyss_timer -= dt
            px, py = self.get_pos()
            if self.body is not None:
                self.body.apply_force_at_world_point((0.0, -GRAVITY * self.body.mass), self.body.position)
            r_sq = 380.0 * 380.0
            affectable = game.get_affectable_pigs((px, py))
            for ent in list(game.blocks) + list(game.pigs):
                if not ent.alive:
                    continue
                if hasattr(ent, "tier") and id(ent) not in affectable:
                    continue
                dx = px - float(ent.body.position.x)
                dy = py - float(ent.body.position.y)
                d_sq = dx * dx + dy * dy
                if 16.0 < d_sq <= r_sq:
                    dist = math.sqrt(d_sq)
                    pull = 4600.0 * dt * ent.body.mass
                    ent.body.apply_impulse_at_world_point(((dx / dist) * pull, (dy / dist) * pull), ent.body.position)
                    if hasattr(ent, "tier"):
                        if ent.take_damage(260.0 * dt):
                            game._destroy_pig(ent)
                    else:
                        if ent.take_damage(280.0 * dt):
                            game._destroy_block(ent)
            if self.abyss_timer <= 0.0:
                self._detonate(game)
            return

        if self.fuse_timer is not None:
            self.fuse_timer -= dt
            self._spark_timer += dt
            if self._spark_timer >= 0.05:
                self._spark_timer = 0.0
                px, py = self.get_pos()
                game.particles.spawn_feathers(px, py - self.radius, (86, 224, 255), count=1)
            if self.fuse_timer <= 0.0:
                self._begin_abyss(game)

    def is_settled(self) -> bool:
        if self.alive and not self.exploded and (self.abyss_timer > 0.0 or (self.fuse_timer is not None and self.fuse_timer > 0.0)):
            return False
        return super().is_settled()

    def _visual_state(self) -> dict:
        if self.abyss_timer > 0.0:
            return {"fuse_progress": 1.0, "war_cry": True}
        prog = 0.0 if self.fuse_timer is None else max(0.0, min(1.0, 1.0 - self.fuse_timer / self.fuse_duration))
        return {"fuse_progress": prog, "war_cry": self.launched and not self.has_collided}

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if self.alive and self.abyss_timer > 0.0:
            px, py = self.get_pos()
            sx, sy = int(px - cam_x), int(py)
            t = self.abyss_timer / 0.36
            vr = int(85 + 220 * t)
            vortex = pygame.Surface((vr * 2 + 8, vr * 2 + 8), pygame.SRCALPHA)
            c = vr + 4
            pygame.draw.circle(vortex, (86, 36, 186, 95), (c, c), vr)
            pygame.draw.circle(vortex, (64, 212, 255, 130), (c, c), int(vr * 0.65), 6)
            pygame.draw.circle(vortex, (18, 12, 36, 215), (c, c), int(vr * 0.32))
            surface.blit(vortex, (sx - c, sy - c))
        super().draw(surface, cam_x)
        if self.alive and self.fuse_timer is not None and not self.exploded:
            px, py = self.get_pos()
            sx, sy = int(px - cam_x), int(py)
            ratio = max(0.0, min(1.0, self.fuse_timer / self.fuse_duration))
            r = int(self.radius + 11)
            pygame.draw.arc(surface, (76, 224, 255), (sx - r, sy - r, r * 2, r * 2), math.pi * 0.5, math.pi * 0.5 + math.tau * ratio, 4)


class AthenaBird(Bird):
    bird_key = "athena"
    name = "Athena"
    classification = "Wisdom"
    ability_name = "Rain of Arrows"
    ability_hint = "Wall-piercing Golden Arrow Rain followed by a colossal Great Arrow drop!"
    strength_hint = "GOD-TIER Wall-Piercing Barrage"
    base_radius = 22.0
    base_mass = 4.5
    primary_color = (248, 228, 132)
    material_multipliers = {"glass": 2.6, "wood": 2.8, "stone": 2.8, "reinforced": 2.8, "iron": 2.8, "tnt": 2.4}

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.deflated = False
        self.aegis_halo_timer = 0.0
        self.portal_timer = 0.0
        self.portal_x = 1550.0
        self.portal_w = 560.0
        self.arrows_remaining = 0
        self._arrow_cd = 0.0
        self.great_arrow_phase = "idle"  # idle | telegraph | done
        self.great_arrow_timer = 0.0
        self.great_arrow_x = 1550.0

    def _do_ability(self, game: Game) -> None:
        if self.body is None:
            return
        px, py = self.get_pos()
        vx, vy = self.get_velocity()

        # Center the golden sky portal over surviving castle blocks/pigs ahead of Athena!
        live_xs = [float(b.body.position.x) for b in game.blocks if b.alive]
        if not live_xs:
            live_xs = [float(p.body.position.x) for p in game.pigs if p.alive]
        if live_xs:
            min_x, max_x = min(live_xs), max(live_xs)
            self.portal_x = max(min_x, min(max_x, (min_x + max_x) * 0.5))
            self.portal_w = max(440.0, min(780.0, (max_x - min_x) + 120.0))
        else:
            self.portal_x = max(720.0, min(WORLD_WIDTH - 240.0, px + 320.0))
            self.portal_w = 520.0

        self.portal_timer = 1.45
        self.arrows_remaining = 20
        self._arrow_cd = 0.0
        self.great_arrow_phase = "idle"
        self.great_arrow_timer = 0.0
        self.aegis_halo_timer = 1.15
        self.deflated = True

        # Divine upward grace vault + radiant shockwave
        self.body.velocity = (max(360.0, vx * 0.9 + 140.0), min(-420.0, vy - 440.0))
        self.body.angular_velocity = -9.0
        game.particles.spawn_ring(px, py, 165.0, GOLD, duration=0.34, width=8, fill_alpha=75)
        game.particles.spawn_ring(px, py, 105.0, WHITE, duration=0.25, width=5, fill_alpha=68)
        game.particles.spawn_feathers(px, py, (255, 244, 186), count=16)
        game.particles.add_shake(10.0)
        game.particles.spawn_text(px, py - 38, "RAIN OF ARROWS!", GOLD, size=27)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if self.aegis_halo_timer > 0.0:
            self.aegis_halo_timer = max(0.0, self.aegis_halo_timer - dt)
        if self.portal_timer > 0.0:
            self.portal_timer = max(0.0, self.portal_timer - dt)

        # Phase 1: Rain 20 wall-piercing Golden War Arrows from the sky portal across the castle!
        if self.arrows_remaining > 0:
            self._arrow_cd -= dt
            while self.arrows_remaining > 0 and self._arrow_cd <= 0.0:
                from entities import AthenaArrow

                self._arrow_cd += 0.044
                idx = 20 - self.arrows_remaining
                self.arrows_remaining -= 1
                # Sweep cleanly back-and-forth across the portal width with organic jitter
                u = ((idx * 0.37) % 1.0) - 0.5
                ax = self.portal_x + u * self.portal_w + random.uniform(-24.0, 24.0)
                ax = max(460.0, min(WORLD_WIDTH - 80.0, ax))
                ay = random.uniform(22.0, 56.0)
                ang = math.radians(random.uniform(76.0, 86.0))
                spd = random.uniform(1240.0, 1440.0)
                game.athena_arrows.append(AthenaArrow(ax, ay, math.cos(ang) * spd, math.sin(ang) * spd, is_great=False))
                if idx % 3 == 0:
                    game.sounds.play("ui_click", volume=0.45, cooldown=0.05)

            # Once the last raining arrow leaves the portal, lock on for the Colossal Great Arrow finale!
            if self.arrows_remaining == 0:
                self.great_arrow_phase = "telegraph"
                self.great_arrow_timer = 0.24
                # Pick highest-value castle column (boss pig or densest surviving block tower!)
                live_pigs = [p for p in game.pigs if p.alive]
                prio = {"emperor": 4, "king": 3, "knight": 2, "helmet": 1, "minion": 0}
                if live_pigs:
                    best = max(live_pigs, key=lambda p: (prio.get(p.tier, 0), -abs(float(p.body.position.x) - self.portal_x)))
                    self.great_arrow_x = float(best.body.position.x)
                elif game.blocks:
                    live_b = [b for b in game.blocks if b.alive]
                    self.great_arrow_x = float(live_b[len(live_b) // 2].body.position.x) if live_b else self.portal_x
                else:
                    self.great_arrow_x = self.portal_x
                game.particles.spawn_beam((self.great_arrow_x, 0.0), (self.great_arrow_x, GROUND_Y), color=GOLD, width=18, duration=0.28)
                game.particles.spawn_text(self.great_arrow_x, 125.0, "GREAT ARROW!", (255, 244, 152), size=28, duration=0.95)
                game.sounds.play("star_ping", volume=0.90, cooldown=0.0)

        # Phase 2: Drop the COLOSSAL OLYMPIAN GREAT ARROW straight down through every wall!
        elif self.great_arrow_phase == "telegraph":
            self.great_arrow_timer -= dt
            if self.great_arrow_timer <= 0.0:
                from entities import AthenaArrow

                self.great_arrow_phase = "done"
                game.athena_arrows.append(AthenaArrow(self.great_arrow_x, -65.0, 0.0, 1780.0, is_great=True))
                game.sounds.play("launch", volume=0.95, cooldown=0.0)
                game.particles.spawn_ring(self.great_arrow_x, 42.0, 130.0, GOLD, duration=0.30, width=8, fill_alpha=85)

    def is_settled(self) -> bool:
        if self.arrows_remaining > 0 or self.great_arrow_phase == "telegraph":
            return False
        return super().is_settled()

    def _visual_state(self) -> dict:
        return {"deflated": self.deflated, "war_cry": self.launched and not self.has_collided}

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        # Radiant Golden Sky Portal Arc where Athena's Rain of Arrows pours down!
        if self.portal_timer > 0.0:
            t = min(1.0, self.portal_timer / 1.45)
            psx = int(self.portal_x - cam_x)
            pw = int(self.portal_w)
            ph = 38
            p_surf = pygame.Surface((pw + 24, ph + 24), pygame.SRCALPHA)
            pygame.draw.ellipse(p_surf, (255, 206, 56, int(115 * t)), (12, 12, pw, ph))
            pygame.draw.ellipse(p_surf, (255, 250, 196, int(185 * t)), (24, 18, max(20, pw - 24), max(8, ph - 12)))
            pygame.draw.ellipse(p_surf, (255, 232, 118, int(230 * t)), (12, 12, pw, ph), 3)
            surface.blit(p_surf, (psx - (pw + 24) // 2, 26))
        if self.aegis_halo_timer > 0.0 and self.alive:
            px, py = self.get_pos()
            sx, sy = int(px - cam_x), int(py)
            t = min(1.0, self.aegis_halo_timer / 1.15)
            hr = int(self.radius * 2.4 + (1.0 - t) * 40)
            halo = pygame.Surface((hr * 2 + 8, hr * 2 + 8), pygame.SRCALPHA)
            c = hr + 4
            pygame.draw.circle(halo, (255, 224, 86, int(130 * t)), (c, c), hr, 6)
            pygame.draw.circle(halo, (255, 250, 212, int(80 * t)), (c, c), int(hr * 0.72), 3)
            surface.blit(halo, (sx - c, sy - c))
        super().draw(surface, cam_x)


class ChronosBird(Bird):
    bird_key = "chronos"
    name = "Chronos"
    classification = "Time God"
    ability_name = "Chrono Sphere"
    ability_hint = "1.5s Chrono Sphere: clock hands slash walls & pigs, then vanish them!"
    strength_hint = "GOD-TIER Time Erasure"
    base_radius = 21.0
    base_mass = 4.2
    primary_color = (44, 198, 192)
    material_multipliers = {"glass": 2.8, "wood": 3.0, "stone": 2.8, "reinforced": 2.8, "iron": 2.8, "tnt": 2.4}

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.expanding_sphere = False
        self.sphere_anchor = (0.0, 0.0)
        self.exploded = False

    def can_activate_ability(self) -> bool:
        return (
            self.launched
            and self.alive
            and not self.ability_used
            and not self.exploded
            and (not self.has_collided or self.time_since_collision < 0.85)
        )

    def _do_ability(self, game: Game) -> None:
        if self.body is None:
            return
        from entities import ChronoSphere

        px, py = self.get_pos()
        self.expanding_sphere = True
        self.sphere_anchor = (px, py)
        self.body.velocity = (0.0, 0.0)
        if self.shape is not None:
            self.shape.sensor = True

        # Summon 1 colossal Chrono Sphere centered on Chronos expanding for 1.5 seconds -> explodes Chronos + all pigs inside!
        game.chrono_spheres.append(
            ChronoSphere(
                px,
                py,
                owner_bird=self,
                duration=1.5,
                start_radius=44.0,
                max_radius=365.0,
                damage=420.0,
                force=2900.0,
            )
        )

        game.particles.spawn_ring(px, py, 145.0, GOLD, duration=0.32, width=7, fill_alpha=70)
        game.particles.spawn_ring(px, py, 95.0, (112, 252, 242), duration=0.26, width=5, fill_alpha=65)
        game.particles.spawn_feathers(px, py, GOLD, count=14)
        game.particles.add_shake(10.0)
        game.particles.spawn_text(px, py - 42, "CHRONO SPHERE!", (148, 255, 246), size=27)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if self.expanding_sphere and self.alive and not self.exploded and self.body is not None:
            # Hover majestically at the center of the expanding 1.5s Chrono Sphere
            ax, ay = self.sphere_anchor
            self.body.position = (ax, ay)
            self.body.velocity = (0.0, 0.0)
            self.body.angle += dt * 9.5
            self.x, self.y = ax, ay

    def is_settled(self) -> bool:
        if self.alive and self.expanding_sphere and not self.exploded:
            return False
        return super().is_settled()

    def _visual_state(self) -> dict:
        return {"war_cry": self.expanding_sphere or (self.launched and not self.has_collided)}

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        super().draw(surface, cam_x)


class OrangeBird(Bird):
    bird_key = "orange"
    name = "Puffball"
    classification = "Inflator"
    ability_name = "Mega Inflate"
    ability_hint = "Rapidly inflates to 3x size, shoving nearby blocks outward"
    strength_hint = "Tight gap buster"
    base_radius = 14.0
    base_mass = 1.8
    primary_color = (252, 144, 24)
    material_multipliers = {"glass": 1.8, "wood": 1.7, "stone": 1.05, "tnt": 1.4}

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.target_radius = self.base_radius * 3.0
        self.inflate_phase = "idle"
        self.phase_timer = 0.0
        self.inflate_ratio = 0.0

    def can_activate_ability(self) -> bool:
        return (
            self.launched
            and self.alive
            and not self.ability_used
            and (not self.has_collided or self.time_since_collision < 0.9)
        )

    def _set_physics_radius(self, new_radius: float) -> None:
        self.radius = new_radius
        if self.body is None or self.shape is None:
            return
        scale = new_radius / self.base_radius
        new_mass = self.base_mass * (scale ** 1.45)
        self.body.mass = new_mass
        self.body.moment = pymunk.moment_for_circle(new_mass, 0.0, new_radius)
        self.shape.unsafe_set_radius(new_radius)

    def _do_ability(self, game: Game) -> None:
        px, py = self.get_pos()
        self.inflate_phase = "expanding"
        self.phase_timer = 0.0
        game.apply_radial_impulse(px, py, radius=165.0, force=1680.0, damage=96.0)
        game.particles.spawn_ring(px, py, 145.0, (255, 166, 48), duration=0.32, width=8, fill_alpha=75)
        game.particles.spawn_feathers(px, py, self.primary_color, count=14)
        game.particles.add_shake(11.0)
        game.particles.spawn_text(px, py - 48, "INFLATE x3!", (255, 178, 58), size=24)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if not self.alive or self.inflate_phase in ("idle", "done"):
            return
        self.phase_timer += dt
        if self.inflate_phase == "expanding":
            t = min(1.0, self.phase_timer / 0.16)
            self.inflate_ratio = t
            self._set_physics_radius(self.base_radius + (self.target_radius - self.base_radius) * t)
            if t >= 1.0:
                self.inflate_phase = "held"
                self.phase_timer = 0.0
                px, py = self.get_pos()
                game.apply_radial_impulse(px, py, radius=115.0, force=760.0, damage=38.0)
        elif self.inflate_phase == "held":
            if self.phase_timer >= 2.2:
                self.inflate_phase = "deflating"
                self.phase_timer = 0.0
                px, py = self.get_pos()
                game.particles.spawn_feathers(px, py, self.primary_color, count=8)
        elif self.inflate_phase == "deflating":
            t = min(1.0, self.phase_timer / 0.35)
            self.inflate_ratio = 1.0 - t
            self._set_physics_radius(self.target_radius - (self.target_radius - self.base_radius) * t)
            if t >= 1.0:
                self.inflate_phase = "done"

    def is_settled(self) -> bool:
        if self.alive and self.inflate_phase in ("expanding", "held"):
            return False
        return super().is_settled()

    def _visual_state(self) -> dict:
        return {"inflate_ratio": self.inflate_ratio, "war_cry": self.launched and not self.has_collided}


class SilverBird(Bird):
    bird_key = "silver"
    name = "Quicksilver"
    classification = "Slammer"
    ability_name = "Loop & Slam"
    ability_hint = "Tight loop then slams straight down vertically"
    strength_hint = "Crushes roofs & Stone"
    base_radius = 21.0
    base_mass = 4.0
    primary_color = (176, 188, 206)
    material_multipliers = {"glass": 1.8, "wood": 1.9, "stone": 2.5, "tnt": 1.45}

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.slam_phase = "idle"
        self.loop_timer = 0.0
        self.loop_duration = 0.28
        self.loop_center = (0.0, 0.0)
        self.loop_radius = 44.0
        self.loop_start_angle = 0.0
        self._streak_timer = 0.0

    def _do_ability(self, game: Game) -> None:
        if self.body is None:
            return
        px, py = self.get_pos()
        self.slam_phase = "loop"
        self.loop_timer = 0.0
        self.loop_center = (px, py - self.loop_radius)
        self.loop_start_angle = math.pi * 0.5
        self.body.velocity = (0.0, 0.0)
        game.particles.spawn_ring(px, py, 70.0, (214, 224, 240), duration=0.24, width=5, fill_alpha=50)
        game.particles.spawn_feathers(px, py, self.primary_color, count=10)
        game.particles.spawn_text(px, py - 38, "LOOP SLAM!", (224, 234, 248), size=22)

    def on_collision(self, game: Game, other: object, impulse: float) -> None:
        was_slamming = self.slam_phase == "slam"
        super().on_collision(game, other, impulse)
        if was_slamming:
            self.slam_phase = "impacted"
            px, py = self.get_pos()
            game.apply_radial_impulse(px, py, radius=145.0, force=1420.0, damage=150.0)
            game.particles.spawn_ring(px, py, 145.0, (226, 236, 250), duration=0.32, width=9, fill_alpha=75)
            game.particles.spawn_impact_dust(px, py, intensity=2.4)
            game.particles.add_shake(13.5)
            game.particles.spawn_text(px, py - 32, "CRUSH!", WHITE, size=24)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if not self.alive or self.body is None:
            return
        if self.slam_phase == "loop":
            self.loop_timer += dt
            t = min(1.0, self.loop_timer / self.loop_duration)
            ang = self.loop_start_angle - t * math.radians(330.0)
            nx = self.loop_center[0] + math.cos(ang) * self.loop_radius
            ny = self.loop_center[1] + math.sin(ang) * self.loop_radius
            self.body.position = (nx, ny)
            self.body.velocity = (0.0, 0.0)
            self.body.angle = ang - math.pi * 0.5
            self.x, self.y = nx, ny
            if t >= 1.0:
                self.slam_phase = "slam"
                self.body.mass = 7.4
                self.body.moment = pymunk.moment_for_circle(7.4, 0.0, self.radius)
                self.body.velocity = (0.0, 1460.0)
                self.body.angle = math.pi * 0.5
                game.particles.spawn_ring(nx, ny, 62.0, WHITE, duration=0.22, width=5, fill_alpha=65)
        elif self.slam_phase == "slam" and not self.has_collided:
            self.body.velocity = (self.body.velocity.x * 0.85, max(1380.0, self.body.velocity.y))
            self._streak_timer += dt
            if self._streak_timer >= 0.03:
                self._streak_timer = 0.0
                px, py = self.get_pos()
                game.particles.spawn_feathers(px, py - 14, (218, 228, 244), count=1)


# ======================================================================
# 10 NEW BIRD CLASSIFICATIONS (9–18)
# ======================================================================

class PinkBird(Bird):
    """9. Pink (Bubbler) - Encases nearby blocks & pigs in floating soap bubbles, then drops them."""

    bird_key = "pink"
    name = "Bubbles"
    classification = "Bubbler"
    ability_name = "Bubble Lift"
    ability_hint = "Lifts nearby blocks & pigs in bubbles before dropping them"
    strength_hint = "Strong vs Glass & tall stacks"
    base_radius = 17.0
    base_mass = 2.1
    primary_color = (248, 108, 168)
    material_multipliers = {"glass": 1.65, "wood": 1.35, "stone": 0.75, "tnt": 1.3}

    def can_activate_ability(self) -> bool:
        return self.launched and self.alive and not self.ability_used and (not self.has_collided or self.time_since_collision < 0.7)

    def _do_ability(self, game: Game) -> None:
        px, py = self.get_pos()
        radius = 205.0
        r_sq = radius * radius
        lifted = 0
        for block in game.blocks:
            if block.alive:
                dx = float(block.body.position.x) - px
                dy = float(block.body.position.y) - py
                if dx * dx + dy * dy <= r_sq:
                    block.apply_bubble(2.0)
                    block.body.apply_impulse_at_world_point((0.0, -240.0 * block.body.mass), block.body.position)
                    lifted += 1
        affectable_pigs = game.get_affectable_pigs((px, py))
        for pig in game.pigs:
            if pig.alive:
                dx = float(pig.body.position.x) - px
                dy = float(pig.body.position.y) - py
                if dx * dx + dy * dy <= r_sq:
                    if id(pig) not in affectable_pigs:
                        game.can_affect_pig(pig, (px, py), show_shield=True)
                        continue
                    pig.apply_bubble(2.0)
                    pig.body.apply_impulse_at_world_point((0.0, -260.0 * pig.body.mass), pig.body.position)
                    lifted += 1

        game.particles.spawn_ring(px, py, radius, (255, 148, 212), duration=0.38, width=8, fill_alpha=65)
        game.particles.spawn_ring(px, py, radius * 0.65, (186, 240, 255), duration=0.28, width=5, fill_alpha=45)
        game.particles.spawn_feathers(px, py, self.primary_color, count=12)
        game.particles.spawn_text(px, py - 34, f"BUBBLE LIFT! ({lifted})" if lifted else "BUBBLE POP!", (255, 168, 224), size=22)


class CrimsonBird(Bird):
    """10. Crimson (Titan) - Colossal heavy juggernaut that unleashes a castle-toppling seismic quake."""

    bird_key = "crimson"
    name = "Goliath"
    classification = "Titan"
    ability_name = "Seismic Quake"
    ability_hint = "Surges forward & triggers a massive castle-shaking quake"
    strength_hint = "Crushes ALL materials"
    base_radius = 28.0
    base_mass = 8.8
    primary_color = (166, 28, 38)
    material_multipliers = {"glass": 2.4, "wood": 2.2, "stone": 2.2, "tnt": 1.8}

    def can_activate_ability(self) -> bool:
        return self.launched and self.alive and not self.ability_used and (not self.has_collided or self.time_since_collision < 0.65)

    def _do_ability(self, game: Game) -> None:
        if self.body is None:
            return
        px, py = self.get_pos()
        vx, vy = self.get_velocity()
        self.body.velocity = (vx + 220.0, vy + 240.0)
        # Wide seismic tremor rattling an entire fortress!
        r_sq = 330.0 * 330.0
        affectable_pigs = game.get_affectable_pigs((px, py))
        for idx, block in enumerate(list(game.blocks)):
            if not block.alive:
                continue
            dx = float(block.body.position.x) - px
            dy = float(block.body.position.y) - py
            if dx * dx + dy * dy <= r_sq:
                dist = max(20.0, math.hypot(dx, dy))
                fac = max(0.25, 1.0 - dist / 330.0)
                jolt_x = (1.0 if idx % 2 == 0 else -1.0) * 620.0 * fac + (dx / dist) * 480.0 * fac
                block.body.apply_impulse_at_world_point((jolt_x, -540.0 * fac), block.body.position)
                if block.take_damage(78.0 * fac):
                    game._destroy_block(block)
        for pig in list(game.pigs):
            if not pig.alive:
                continue
            dx = float(pig.body.position.x) - px
            dy = float(pig.body.position.y) - py
            if dx * dx + dy * dy <= r_sq:
                if id(pig) not in affectable_pigs:
                    game.can_affect_pig(pig, (px, py), show_shield=True)
                    continue
                dist = max(20.0, math.hypot(dx, dy))
                fac = max(0.25, 1.0 - dist / 330.0)
                pig.body.apply_impulse_at_world_point(((dx / dist) * 420.0 * fac, -460.0 * fac), pig.body.position)
                if pig.take_damage(88.0 * fac):
                    game._destroy_pig(pig)

        game.particles.spawn_ring(px, py, 320.0, (226, 74, 58), duration=0.42, width=11, fill_alpha=60)
        game.particles.spawn_ring(px, py, 200.0, (255, 198, 92), duration=0.30, width=7, fill_alpha=55)
        game.particles.spawn_feathers(px, py, self.primary_color, count=14)
        game.particles.add_shake(19.0)
        game.particles.spawn_text(px, py - 44, "SEISMIC QUAKE!", (255, 118, 96), size=26)


class CyanBird(Bird):
    """11. Cyan (Cryo) - Freezes nearby Wood & Stone blocks into fragile Ice/Glass!"""

    bird_key = "cyan"
    name = "Glacius"
    classification = "Cryo"
    ability_name = "Flash Freeze"
    ability_hint = "Converts nearby Stone & Wood blocks into fragile Glass/Ice"
    strength_hint = "Turns Stone into fragile Ice"
    base_radius = 19.0
    base_mass = 2.9
    primary_color = (72, 194, 242)
    material_multipliers = {"glass": 2.4, "wood": 1.25, "stone": 1.15, "tnt": 1.3}

    def can_activate_ability(self) -> bool:
        return self.launched and self.alive and not self.ability_used and (not self.has_collided or self.time_since_collision < 0.75)

    def _do_ability(self, game: Game) -> None:
        px, py = self.get_pos()
        radius = 215.0
        r_sq = radius * radius
        frozen_count = 0
        affectable_pigs = game.get_affectable_pigs((px, py))
        for block in list(game.blocks):
            if not block.alive:
                continue
            dx = float(block.body.position.x) - px
            dy = float(block.body.position.y) - py
            if dx * dx + dy * dy <= r_sq:
                if block.convert_to_glass():
                    frozen_count += 1
                    game.particles.spawn_material_burst(float(block.body.position.x), float(block.body.position.y), "glass", count=5)
                if block.take_damage(26.0):
                    game._destroy_block(block)
        for pig in list(game.pigs):
            if not pig.alive:
                continue
            dx = float(pig.body.position.x) - px
            dy = float(pig.body.position.y) - py
            if dx * dx + dy * dy <= r_sq:
                if id(pig) not in affectable_pigs:
                    game.can_affect_pig(pig, (px, py), show_shield=True)
                    continue
                pig.apply_frost(2.6)
                if pig.take_damage(42.0):
                    game._destroy_pig(pig)

        game.particles.spawn_ring(px, py, radius, (132, 232, 255), duration=0.40, width=10, fill_alpha=80)
        game.particles.spawn_ring(px, py, radius * 0.65, WHITE, duration=0.28, width=5, fill_alpha=65)
        game.particles.spawn_material_burst(px, py, "glass", count=18)
        game.particles.add_shake(8.0)
        game.particles.spawn_text(px, py - 36, f"FLASH FREEZE! ({frozen_count})" if frozen_count else "FROST NOVA!", (168, 242, 255), size=23)


class VioletBird(Bird):
    """12. Violet (Vortex) - Spawns a gravity black hole that pulls blocks inward, then ejects them!"""

    bird_key = "violet"
    name = "Nebula"
    classification = "Vortex"
    ability_name = "Gravity Vortex"
    ability_hint = "Pulls blocks & pigs into a black hole, then blasts them outward"
    strength_hint = "Castle collapse specialist"
    base_radius = 20.0
    base_mass = 3.0
    primary_color = (122, 48, 196)
    material_multipliers = {"glass": 1.35, "wood": 1.35, "stone": 1.3, "tnt": 1.4}

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.vortex_active = False
        self.vortex_timer = 0.0
        self.vortex_center = (0.0, 0.0)
        self._ring_tick = 0.0

    def _do_ability(self, game: Game) -> None:
        if self.body is None:
            return
        px, py = self.get_pos()
        self.vortex_active = True
        self.vortex_timer = 1.2
        self.vortex_center = (px, py)
        self.body.velocity = (0.0, 0.0)
        game.particles.spawn_ring(px, py, 240.0, (186, 86, 255), duration=0.35, width=7, fill_alpha=65)
        game.particles.spawn_feathers(px, py, self.primary_color, count=12)
        game.particles.spawn_text(px, py - 38, "GRAVITY VORTEX!", (218, 136, 255), size=23)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if not self.vortex_active or not self.alive or self.body is None:
            return

        self.vortex_timer -= dt
        vx_c, vy_c = self.vortex_center
        # Keep bird hovering at the heart of the vortex while pulling
        self.body.position = (vx_c, vy_c)
        self.body.velocity = (0.0, 0.0)
        self.body.angle += dt * 16.0
        self.x, self.y = vx_c, vy_c

        pull_r = 285.0
        r_sq = pull_r * pull_r
        affectable = game.get_affectable_pigs((vx_c, vy_c))
        for ent in list(game.blocks) + list(game.pigs):
            if not ent.alive:
                continue
            if hasattr(ent, "tier") and id(ent) not in affectable:
                continue
            dx = vx_c - float(ent.body.position.x)
            dy = vy_c - float(ent.body.position.y)
            d_sq = dx * dx + dy * dy
            if 100.0 < d_sq <= r_sq:
                dist = math.sqrt(d_sq)
                strength = 1850.0 * (1.0 - dist / pull_r * 0.45)
                fx = (dx / dist) * strength * ent.body.mass
                fy = ((dy / dist) * strength - GRAVITY * 0.75) * ent.body.mass
                ent.body.apply_force_at_world_point((fx, fy), ent.body.position)

        self._ring_tick += dt
        if self._ring_tick >= 0.16:
            self._ring_tick = 0.0
            game.particles.spawn_ring(vx_c, vy_c, 95.0, (198, 96, 255), duration=0.22, width=4, fill_alpha=35)

        if self.vortex_timer <= 0.0:
            self.vortex_active = False
            game.apply_radial_impulse(vx_c, vy_c, radius=235.0, force=1650.0, damage=128.0, chain_tnt=True)
            game.particles.spawn_ring(vx_c, vy_c, 235.0, (242, 118, 255), duration=0.38, width=10, fill_alpha=85)
            game.particles.add_shake(14.0)
            game.particles.spawn_text(vx_c, vy_c - 34, "IMPLOSION!", (248, 152, 255), size=24)

    def is_settled(self) -> bool:
        if self.alive and self.vortex_active:
            return False
        return super().is_settled()

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if self.alive and self.vortex_active:
            sx = int(self.vortex_center[0] - cam_x)
            sy = int(self.vortex_center[1])
            for rad, col in ((68, (112, 32, 186, 70)), (44, (196, 84, 255, 115)), (24, (24, 8, 42, 190))):
                glow = pygame.Surface((rad * 2 + 4, rad * 2 + 4), pygame.SRCALPHA)
                pygame.draw.circle(glow, col, (rad + 2, rad + 2), rad)
                surface.blit(glow, (sx - rad - 2, sy - rad - 2))
        super().draw(surface, cam_x)


class GoldBird(Bird):
    """13. Gold (Laser) - Fires a piercing solar beam slicing through blocks, TNT & pigs!"""

    bird_key = "gold"
    name = "Helios"
    classification = "Laser"
    ability_name = "Solar Beam"
    ability_hint = "Fires a piercing golden laser straight ahead through obstacles"
    strength_hint = "Pierces lines & triggers TNT"
    base_radius = 19.0
    base_mass = 2.8
    primary_color = (248, 192, 34)
    material_multipliers = {"glass": 1.8, "wood": 1.8, "stone": 1.6, "tnt": 1.8}

    def _do_ability(self, game: Game) -> None:
        if self.body is None:
            return
        px, py = self.get_pos()
        vx, vy = self.get_velocity()
        spd = math.hypot(vx, vy)
        dx, dy = (1.0, 0.0) if spd < 10.0 else (vx / spd, vy / spd)

        beam_len = 620.0
        end_x = px + dx * beam_len
        end_y = py + dy * beam_len
        game.particles.spawn_beam((px, py), (end_x, end_y), color=(255, 214, 54), width=18, duration=0.38)
        game.particles.spawn_ring(px, py, 75.0, GOLD, duration=0.24, width=6, fill_alpha=70)
        game.particles.add_shake(10.0)

        # Piercing ray-circle intersection against all blocks and exposed pigs
        affectable_pigs = game.get_affectable_pigs((px, py))
        for block in list(game.blocks):
            if not block.alive:
                continue
            bx, by = float(block.body.position.x), float(block.body.position.y)
            proj = (bx - px) * dx + (by - py) * dy
            if 0.0 <= proj <= beam_len:
                cx_p = px + dx * proj
                cy_p = py + dy * proj
                hit_r = max(block.width, block.height) * 0.52 + 22.0
                if math.hypot(bx - cx_p, by - cy_p) <= hit_r:
                    block.body.apply_impulse_at_world_point((dx * 780.0, dy * 780.0 - 140.0), block.body.position)
                    if block.take_damage(195.0):
                        game._destroy_block(block)

        for pig in list(game.pigs):
            if not pig.alive:
                continue
            bx, by = float(pig.body.position.x), float(pig.body.position.y)
            proj = (bx - px) * dx + (by - py) * dy
            if 0.0 <= proj <= beam_len:
                cx_p = px + dx * proj
                cy_p = py + dy * proj
                if math.hypot(bx - cx_p, by - cy_p) <= pig.radius + 26.0:
                    if id(pig) not in affectable_pigs:
                        game.can_affect_pig(pig, (px, py), show_shield=True)
                        continue
                    pig.body.apply_impulse_at_world_point((dx * 520.0, dy * 520.0 - 180.0), pig.body.position)
                    if pig.take_damage(175.0):
                        game._destroy_pig(pig)

        # Recoil backward slightly from firing solar cannon
        self.body.velocity = (vx - dx * 280.0, vy - dy * 220.0 - 120.0)
        game.particles.spawn_text(px, py - 34, "SOLAR BEAM!", GOLD, size=24)


class TealBird(Bird):
    """14. Teal (Volt) - Unleashes arcing Chain Lightning across up to 6 nearby targets!"""

    bird_key = "teal"
    name = "Tesla"
    classification = "Volt"
    ability_name = "Chain Lightning"
    ability_hint = "Arcs high-voltage lightning across up to 6 pigs, TNT & blocks"
    strength_hint = "Shocks Helmet Pigs & Stone"
    base_radius = 20.0
    base_mass = 3.3
    primary_color = (32, 186, 196)
    material_multipliers = {"glass": 1.4, "wood": 1.35, "stone": 2.3, "tnt": 1.7}

    def _do_ability(self, game: Game) -> None:
        px, py = self.get_pos()
        max_range = 320.0
        # Prioritize exposed pigs & TNT crates first, then closest structural blocks
        candidates: list[tuple[int, float, object]] = []
        affectable = game.get_affectable_pigs((px, py))
        for p in game.pigs:
            if p.alive and id(p) in affectable:
                d = math.hypot(float(p.body.position.x) - px, float(p.body.position.y) - py)
                if d <= max_range:
                    candidates.append((0, d, p))
        for b in game.blocks:
            if b.alive:
                d = math.hypot(float(b.body.position.x) - px, float(b.body.position.y) - py)
                if d <= max_range:
                    prio = 1 if b.material == "tnt" else 2
                    candidates.append((prio, d, b))

        candidates.sort(key=lambda item: (item[0], item[1]))
        targets = [t for _, _, t in candidates[:6]]

        prev = (px, py)
        for tgt in targets:
            if not tgt.alive:
                continue
            tx, ty = float(tgt.body.position.x), float(tgt.body.position.y)
            game.particles.spawn_lightning(prev, (tx, ty), color=(96, 246, 255), duration=0.38)
            game.particles.spawn_ring(tx, ty, 44.0, (255, 242, 92), duration=0.22, width=4, fill_alpha=55)
            tgt.body.apply_impulse_at_world_point((random.uniform(-340, 340), -380.0), tgt.body.position)
            if hasattr(tgt, "tier"):
                bonus = 1.45 if tgt.tier == "helmet" else 1.0  # Steel helmet conducts lightning!
                if tgt.take_damage(145.0 * bonus):
                    game._destroy_pig(tgt)
            else:
                if tgt.take_damage(140.0):
                    game._destroy_block(tgt)
            prev = (tx, ty)

        game.particles.spawn_ring(px, py, 145.0, (96, 246, 255), duration=0.30, width=7, fill_alpha=55)
        game.particles.spawn_feathers(px, py, self.primary_color, count=10)
        game.particles.add_shake(10.0)
        game.particles.spawn_text(px, py - 34, f"CHAIN VOLT x{len(targets)}!", (118, 248, 255), size=23)


class BrownBird(Bird):
    """15. Brown (Driller) - High-torque spinning bore drill that tunnels straight through castles!"""

    bird_key = "brown"
    name = "Digger"
    classification = "Driller"
    ability_name = "Bore Drill"
    ability_hint = "Tunnels straight through Stone & Wood walls with a spinning drill"
    strength_hint = "Bores through Stone & Wood"
    base_radius = 21.0
    base_mass = 4.6
    primary_color = (148, 94, 52)
    material_multipliers = {"glass": 1.8, "wood": 2.4, "stone": 2.6, "tnt": 1.5}

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.drilling = False
        self.drill_timer = 0.0
        self.drill_dir = (1.0, 0.0)
        self._spark_tick = 0.0

    def can_activate_ability(self) -> bool:
        return self.launched and self.alive and not self.ability_used and (not self.has_collided or self.time_since_collision < 0.5)

    def _do_ability(self, game: Game) -> None:
        if self.body is None:
            return
        px, py = self.get_pos()
        vx, vy = self.get_velocity()
        spd = math.hypot(vx, vy)
        dx, dy = (1.0, 0.08) if spd < 15.0 else (vx / spd, vy / spd)
        self.drill_dir = (dx, dy)
        self.drilling = True
        self.drill_timer = 0.92
        self.body.velocity = (dx * 980.0, dy * 980.0)
        game.particles.spawn_ring(px, py, 75.0, (238, 184, 54), duration=0.25, width=6, fill_alpha=55)
        game.particles.spawn_text(px, py - 34, "BORE DRILL!", (248, 206, 98), size=23)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if not self.drilling or not self.alive or self.body is None:
            return
        self.drill_timer -= dt
        if self.drill_timer <= 0.0:
            self.drilling = False
            return

        dx, dy = self.drill_dir
        self.body.velocity = (dx * 920.0, dy * 920.0)
        self.body.angle = math.atan2(dy, dx)
        px, py = self.get_pos()
        nose_x = px + dx * (self.radius + 18.0)
        nose_y = py + dy * (self.radius + 18.0)

        # Continuously shred blocks & pigs right in front of the spinning steel drill nose!
        affectable = game.get_affectable_pigs((px, py))
        for block in list(game.blocks):
            if not block.alive:
                continue
            bx, by = float(block.body.position.x), float(block.body.position.y)
            if math.hypot(bx - nose_x, by - nose_y) <= max(block.width, block.height) * 0.55 + 24.0:
                if block.take_damage(520.0 * dt):
                    game._destroy_block(block)
        for pig in list(game.pigs):
            if not pig.alive or id(pig) not in affectable:
                continue
            bx, by = float(pig.body.position.x), float(pig.body.position.y)
            if math.hypot(bx - nose_x, by - nose_y) <= pig.radius + 26.0:
                if pig.take_damage(420.0 * dt):
                    game._destroy_pig(pig)

        self._spark_tick += dt
        if self._spark_tick >= 0.05:
            self._spark_tick = 0.0
            game.particles.spawn_impact_dust(nose_x, nose_y, intensity=1.3)

    def is_settled(self) -> bool:
        if self.alive and self.drilling:
            return False
        return super().is_settled()

    def _visual_state(self) -> dict:
        return {"drill_spin": self.flight_time * (22.0 if self.drilling else 2.0), "war_cry": self.drilling}


class MagentaBird(Bird):
    """16. Magenta (Ricochet) - Super-elastic pinball mode with explosive neon bounce pops!"""

    bird_key = "magenta"
    name = "Pinball"
    classification = "Ricochet"
    ability_name = "Hyper Ricochet"
    ability_hint = "Pinball bounce mode—every impact triggers a neon blast!"
    strength_hint = "Interior pinball havoc"
    base_radius = 17.0
    base_mass = 2.5
    primary_color = (232, 42, 168)
    material_multipliers = {"glass": 1.75, "wood": 1.65, "stone": 1.25, "tnt": 1.5}

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.ricochet_timer = 0.0
        self.bounces = 0

    def _do_ability(self, game: Game) -> None:
        if self.body is None or self.shape is None:
            return
        px, py = self.get_pos()
        vx, vy = self.get_velocity()
        spd = max(1160.0, math.hypot(vx, vy) * 1.45)
        ang = math.atan2(vy, vx) if math.hypot(vx, vy) > 10.0 else 0.0
        self.body.velocity = (math.cos(ang) * spd, math.sin(ang) * spd)
        self.shape.elasticity = 1.04
        self.ricochet_timer = 2.2
        game.particles.spawn_ring(px, py, 85.0, (255, 78, 206), duration=0.26, width=6, fill_alpha=60)
        game.particles.spawn_text(px, py - 32, "RICOCHET!", (255, 118, 224), size=23)

    def on_collision(self, game: Game, other: object, impulse: float) -> None:
        super().on_collision(game, other, impulse)
        if self.ricochet_timer > 0.0 and self.body is not None and self.bounces < 7:
            self.bounces += 1
            px, py = self.get_pos()
            game.apply_radial_impulse(px, py, radius=108.0, force=840.0, damage=78.0)
            game.particles.spawn_ring(px, py, 95.0, (98, 242, 255), duration=0.24, width=5, fill_alpha=55)
            game.particles.add_shake(5.0)
            # Keep pinball energy lively!
            v = self.body.velocity
            if v.length < 720.0:
                ang = math.atan2(v.y, v.x) if v.length > 5.0 else -math.pi * 0.4
                self.body.velocity = (math.cos(ang) * 780.0, math.sin(ang) * 780.0)

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if self.ricochet_timer > 0.0 and self.alive:
            self.ricochet_timer = max(0.0, self.ricochet_timer - dt)
            if self.ricochet_timer <= 0.0 and self.shape is not None:
                self.shape.elasticity = 0.34

    def is_settled(self) -> bool:
        if self.alive and self.ricochet_timer > 0.0:
            return False
        return super().is_settled()


class LimeBird(Bird):
    """17. Lime (Acid) - Rains a 5-glob volley of sizzling corrosive acid that dissolves blocks!"""

    bird_key = "lime"
    name = "Venom"
    classification = "Acid"
    ability_name = "Acid Rain"
    ability_hint = "Fires 5 corrosive acid globs that dissolve blocks & pigs"
    strength_hint = "Melts Stone, Wood & Glass"
    base_radius = 19.0
    base_mass = 2.7
    primary_color = (124, 218, 36)
    material_multipliers = {"glass": 1.6, "wood": 1.9, "stone": 1.9, "tnt": 1.4}

    def _do_ability(self, game: Game) -> None:
        if self.body is None or self.space is None:
            return
        px, py = self.get_pos()
        vx, vy = self.get_velocity()
        base_ang = math.atan2(max(240.0, vy + 360.0), max(120.0, vx * 0.65))
        for deg in (-30.0, -15.0, 0.0, 15.0, 30.0):
            ang = base_ang + math.radians(deg)
            spd = 680.0
            glob = SpecialProjectile(
                self.space,
                px + math.cos(ang) * 18.0,
                py + math.sin(ang) * 18.0,
                math.cos(ang) * spd,
                math.sin(ang) * spd,
                kind="acid",
            )
            game.projectiles.append(glob)

        # Gentle upward hop as globs release
        self.body.velocity = (vx * 0.9, min(-220.0, vy - 240.0))
        game.particles.spawn_ring(px, py, 95.0, (162, 252, 62), duration=0.28, width=6, fill_alpha=60)
        game.particles.spawn_feathers(px, py, self.primary_color, count=12)
        game.particles.spawn_text(px, py - 34, "ACID RAIN!", (172, 255, 78), size=23)


class ObsidianBird(Bird):
    """18. Obsidian (Meteor) - Blazing meteor dive + 3 mini-meteors ending in a volcanic blast!"""

    bird_key = "obsidian"
    name = "Obsidian"
    classification = "Meteor"
    ability_name = "Meteor Strike"
    ability_hint = "Ignites into a blazing comet dive with 3 mini-meteors & lava blast"
    strength_hint = "Cataclysmic Stone & Castle smasher"
    base_radius = 23.0
    base_mass = 5.4
    primary_color = (255, 114, 28)
    material_multipliers = {"glass": 2.2, "wood": 2.3, "stone": 2.7, "tnt": 1.8}

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        super().__init__(x, y)
        self.meteor_active = False
        self.blasted = False
        self._ember_tick = 0.0

    def _do_ability(self, game: Game) -> None:
        if self.body is None or self.space is None:
            return
        px, py = self.get_pos()
        self.meteor_active = True
        self.body.mass = 7.8
        self.body.moment = pymunk.moment_for_circle(7.8, 0.0, self.radius)
        dive_ang = math.radians(52.0)
        self.body.velocity = (math.cos(dive_ang) * 1480.0, math.sin(dive_ang) * 1480.0)

        # Shower 3 flaming mini-meteors flanking the main strike
        for spread in (-16.0, 0.0, 16.0):
            ang = dive_ang + math.radians(spread)
            mx = px + math.cos(ang + math.pi * 0.5) * spread * 1.4
            my = py + math.sin(ang + math.pi * 0.5) * spread * 1.4
            m = SpecialProjectile(
                self.space,
                mx,
                my,
                math.cos(ang) * 1120.0,
                math.sin(ang) * 1120.0,
                kind="meteor",
            )
            game.projectiles.append(m)

        game.particles.spawn_ring(px, py, 105.0, (255, 118, 32), duration=0.28, width=8, fill_alpha=75)
        game.particles.add_shake(9.0)
        game.particles.spawn_text(px, py - 38, "METEOR STRIKE!", (255, 152, 48), size=25)

    def on_collision(self, game: Game, other: object, impulse: float) -> None:
        should_blast = self.meteor_active and not self.blasted
        super().on_collision(game, other, impulse)
        if should_blast:
            self.blasted = True
            self.meteor_active = False
            px, py = self.get_pos()
            game.trigger_explosion(px, py, radius=230.0, force=2200.0, damage=250.0, shake=22.0, label="METEOR BLAST!")

    def update(self, dt: float, game: Game) -> None:
        super().update(dt, game)
        if self.meteor_active and self.alive and not self.has_collided:
            self._ember_tick += dt
            if self._ember_tick >= 0.03:
                self._ember_tick = 0.0
                px, py = self.get_pos()
                game.particles.spawn_feathers(px, py, random.choice([(255, 118, 28), (255, 224, 72)]), count=2)


class AstralSovereignBird(Bird):
    """LIMITED EDITION (0.5% EMERALD WHEEL) #1: Astral Sovereign — Galactic Supernova!"""

    bird_key = "cosmic_emperor"
    name = "Astral Sovereign"
    classification = "LIMITED • 0.5% Wheel"
    ability_name = "Galactic Supernova"
    ability_hint = "Rains 6 Starlight Beams & detonates a collapsing Galaxy Supernova!"
    strength_hint = "0.5% LIMITED • Cosmic Fortress Annihilator"
    base_radius = 23.0
    base_mass = 4.9
    primary_color = (255, 218, 86)
    material_multipliers = {
        "glass": 3.4, "wood": 3.4, "stone": 3.4, "reinforced": 3.4,
        "iron": 3.4, "obsidian_block": 3.4, "titanium": 3.4, "mythril": 3.4, "tnt": 2.8,
    }

    def _do_ability(self, game: Game) -> None:
        if self.body is None:
            return
        px, py = self.get_pos()
        live_pigs = [p for p in game.pigs if p.alive]
        live_blocks = [b for b in game.blocks if b.alive]
        xs = [float(p.body.position.x) for p in live_pigs] + [float(b.body.position.x) for b in live_blocks]
        cx = (min(xs) + max(xs)) * 0.5 if xs else max(1320.0, px + 360.0)
        span = max(320.0, (max(xs) - min(xs)) if xs else 520.0)
        game.sounds.play("explosion", volume=0.98, cooldown=0.0)
        game.sounds.play("star_ping", volume=0.95, cooldown=0.0)
        game.particles.add_shake(26.0)
        game.particles.spawn_text(cx, 250.0, "GALACTIC SUPERNOVA!", GOLD, size=34, duration=1.6)
        game.particles.spawn_ring(cx, GROUND_Y - 220.0, 440.0, GOLD, duration=0.58, width=12, fill_alpha=95)
        game.particles.spawn_ring(cx, GROUND_Y - 220.0, 320.0, (176, 86, 255), duration=0.50, width=10, fill_alpha=88)
        for i in range(6):
            bx = cx - span * 0.48 + (span * 0.96) * (i / 5.0)
            col = GOLD if i % 2 == 0 else (186, 108, 255)
            game.particles.spawn_beam((bx, 0.0), (bx, float(GROUND_Y)), color=col, width=28, duration=0.54)
            game.apply_radial_impulse(bx, float(GROUND_Y) - 135.0, radius=210.0, force=1750.0, damage=280.0, chain_tnt=True)
        for pig in list(game.pigs):
            if pig.alive and (getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False)):
                chunk = pig.max_hp * (0.34 if pig.is_boss else 0.56)
                if pig.take_damage(chunk, raw_percent=True):
                    game._destroy_pig(pig)


class EclipseArchangelBird(Bird):
    """LIMITED EDITION (0.5% EMERALD WHEEL) #2: Eclipse Archangel — Eclipse Judgment!"""

    bird_key = "void_seraph"
    name = "Eclipse Archangel"
    classification = "LIMITED • 0.5% Wheel"
    ability_name = "Eclipse Judgment"
    ability_hint = "Calls down 5 towering Obsidian-Gold Eclipse Pillars across enemies & Bosses!"
    strength_hint = "0.5% LIMITED • Divine Pillar Siege"
    base_radius = 23.0
    base_mass = 4.7
    primary_color = (255, 194, 72)
    material_multipliers = {
        "glass": 3.4, "wood": 3.4, "stone": 3.4, "reinforced": 3.4,
        "iron": 3.4, "obsidian_block": 3.4, "titanium": 3.4, "mythril": 3.4, "tnt": 2.8,
    }

    def _do_ability(self, game: Game) -> None:
        if self.body is None:
            return
        px, py = self.get_pos()
        live_pigs = [p for p in game.pigs if p.alive]
        targets_x: list[float] = []
        for p in sorted(live_pigs, key=lambda pp: (0 if pp.is_boss else (1 if pp.is_miniboss else 2), -pp.hp)):
            tx = float(p.body.position.x)
            if all(abs(tx - ox) > 78.0 for ox in targets_x):
                targets_x.append(tx)
            if len(targets_x) >= 5:
                break
        while len(targets_x) < 5:
            targets_x.append(1280.0 + len(targets_x) * 185.0)
        game.sounds.play("explosion", volume=0.96, cooldown=0.0)
        game.particles.add_shake(24.0)
        game.particles.spawn_text(sum(targets_x) / len(targets_x), 245.0, "ECLIPSE JUDGMENT!", (255, 212, 84), size=34, duration=1.55)
        for tx in targets_x:
            game.particles.spawn_beam((tx, 0.0), (tx, float(GROUND_Y)), color=(255, 196, 54), width=34, duration=0.58)
            game.particles.spawn_beam((tx, 0.0), (tx, float(GROUND_Y)), color=(42, 18, 68), width=16, duration=0.52)
            game.particles.spawn_ring(tx, float(GROUND_Y) - 60.0, 220.0, GOLD, duration=0.45, width=9, fill_alpha=82)
            game.apply_radial_impulse(tx, float(GROUND_Y) - 110.0, radius=225.0, force=1850.0, damage=310.0, chain_tnt=True)
        for pig in list(game.pigs):
            if pig.alive and (getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False)):
                chunk = pig.max_hp * (0.35 if pig.is_boss else 0.58)
                if pig.take_damage(chunk, raw_percent=True):
                    game._destroy_pig(pig)


class JadeEmperorDragonBird(Bird):
    """LIMITED EDITION (0.5% EMERALD WHEEL) #3: Jade Emperor Dragon — Imperial Jade Breath!"""

    bird_key = "emerald_dragon"
    name = "Jade Emperor Dragon"
    classification = "LIMITED • 0.5% Wheel"
    ability_name = "Imperial Jade Breath"
    ability_hint = "Sweeps a colossal Emerald Dragon Plasma Beam + explosive Jade Crystal rain!"
    strength_hint = "0.5% LIMITED • Piercing Dragon Breath"
    base_radius = 23.0
    base_mass = 5.0
    primary_color = (68, 252, 158)
    material_multipliers = {
        "glass": 3.5, "wood": 3.5, "stone": 3.5, "reinforced": 3.5,
        "iron": 3.5, "obsidian_block": 3.5, "titanium": 3.5, "mythril": 3.5, "tnt": 2.8,
    }

    def _do_ability(self, game: Game) -> None:
        if self.body is None or self.space is None:
            return
        px, py = self.get_pos()
        live_pigs = [p for p in game.pigs if p.alive]
        tx = sum(float(p.body.position.x) for p in live_pigs) / len(live_pigs) if live_pigs else px + 700.0
        ty = sum(float(p.body.position.y) for p in live_pigs) / len(live_pigs) if live_pigs else float(GROUND_Y) - 130.0
        ang = math.atan2(ty - py, max(160.0, tx - px))
        dx, dy = math.cos(ang), math.sin(ang)
        ex, ey = px + dx * 1650.0, py + dy * 1650.0
        game.sounds.play("explosion", volume=0.98, cooldown=0.0)
        game.particles.add_shake(24.0)
        game.particles.spawn_beam((px, py), (ex, ey), color=(54, 248, 146), width=54, duration=0.58)
        game.particles.spawn_beam((px, py), (ex, ey), color=GOLD, width=22, duration=0.50)
        game.particles.spawn_ring(px, py, 145.0, (78, 255, 168), duration=0.38, width=8, fill_alpha=78)
        game.particles.spawn_text(px + 220.0, max(240.0, py - 58.0), "IMPERIAL JADE BREATH!", (92, 255, 174), size=32, duration=1.5)
        for blk in list(game.blocks):
            if not blk.alive:
                continue
            bx, by = float(blk.body.position.x), float(blk.body.position.y)
            proj = (bx - px) * dx + (by - py) * dy
            if 0.0 <= proj <= 1650.0 and abs(-(bx - px) * dy + (by - py) * dx) <= 135.0:
                if blk.take_damage(620.0):
                    game._destroy_block(blk)
        for pig in list(game.pigs):
            if not pig.alive:
                continue
            bx, by = float(pig.body.position.x), float(pig.body.position.y)
            proj = (bx - px) * dx + (by - py) * dy
            if 0.0 <= proj <= 1650.0 and abs(-(bx - px) * dy + (by - py) * dx) <= 155.0 + pig.radius:
                if pig.is_boss or pig.is_miniboss:
                    chunk = pig.max_hp * (0.34 if pig.is_boss else 0.56)
                    if pig.take_damage(chunk, raw_percent=True):
                        game._destroy_pig(pig)
                elif pig.take_damage(560.0):
                    game._destroy_pig(pig)
        # Shower 6 explosive Jade Crystal projectiles down onto the castle!
        for ci in range(6):
            cx_p = px + 260.0 + ci * 145.0
            game.projectiles.append(SpecialProjectile(self.space, cx_p, max(60.0, py - 120.0), 140.0, 560.0 + ci * 35.0, kind="plasma"))


class ChronoVoidReaperBird(Bird):
    """LIMITED EDITION (0.5% EMERALD WHEEL) #4: Chrono Void Reaper — Dimensional Scythe Cleave!"""

    bird_key = "infinity_reaper"
    name = "Chrono Void Reaper"
    classification = "LIMITED • 0.5% Wheel"
    ability_name = "Dimensional Scythe Cleave"
    ability_hint = "Blinks behind the castle & unleashes 3 colossal sweeping Dimensional Scythe waves!"
    strength_hint = "0.5% LIMITED • Armor-Ignoring Scythe"
    base_radius = 23.0
    base_mass = 4.6
    primary_color = (118, 244, 255)
    material_multipliers = {
        "glass": 3.5, "wood": 3.5, "stone": 3.5, "reinforced": 3.5,
        "iron": 3.5, "obsidian_block": 3.5, "titanium": 3.5, "mythril": 3.5, "tnt": 2.8,
    }

    def _do_ability(self, game: Game) -> None:
        if self.body is None:
            return
        px, py = self.get_pos()
        live_pigs = [p for p in game.pigs if p.alive]
        live_blocks = [b for b in game.blocks if b.alive]
        xs = [float(p.body.position.x) for p in live_pigs] + [float(b.body.position.x) for b in live_blocks]
        min_x = min(xs) if xs else px + 260.0
        max_x = max(xs) if xs else px + 920.0
        cx = (min_x + max_x) * 0.5
        # Blink to the far flank behind the castle!
        dest_x = min(WORLD_WIDTH - 95.0, max_x + 120.0)
        dest_y = max(210.0, min(GROUND_Y - 140.0, py))
        game.particles.spawn_ring(px, py, 120.0, (244, 72, 224), duration=0.35, width=7, fill_alpha=75)
        self.body.position = (dest_x, dest_y)
        self.body.velocity = (-420.0, -80.0)
        self.x, self.y = dest_x, dest_y
        game.sounds.play("explosion", volume=0.96, cooldown=0.0)
        game.particles.add_shake(26.0)
        game.particles.spawn_text(cx, 245.0, "DIMENSIONAL SCYTHE CLEAVE!", (148, 248, 255), size=32, duration=1.55)
        # 3 Colossal Sweeping Dimensional Scythe Slash Waves slicing horizontally & diagonally across everything!
        for sy_off, col in ((-150.0, (118, 244, 255)), (-45.0, (244, 72, 224)), (65.0, WHITE)):
            y_s = max(140.0, min(GROUND_Y - 24.0, GROUND_Y - 190.0 + sy_off))
            game.particles.spawn_beam((min_x - 160.0, y_s - 42.0), (max_x + 160.0, y_s + 42.0), color=col, width=26, duration=0.52)
        for blk in list(game.blocks):
            if blk.alive and blk.take_damage(540.0):
                game._destroy_block(blk)
        for pig in list(game.pigs):
            if not pig.alive:
                continue
            if pig.is_boss or pig.is_miniboss:
                chunk = pig.max_hp * (0.36 if pig.is_boss else 0.58)
                if pig.take_damage(chunk, raw_percent=True):
                    game._destroy_pig(pig)
            elif pig.take_damage(520.0):
                game._destroy_pig(pig)


# Registry of ALL 56 Cosmic Bird Classifications (6 Anime Collab + 6 Divine Guardians + 12 Core + 32 Extended)
BIRD_CLASSES: dict[str, type[Bird]] = {
    "gojo": GojoBird,
    "sukuna": SukunaBird,
    "yami": YamiBird,
    "yuno": YunoBird,
    "asta": AstaBird,
    "noelle": NoelleBird,
    "solaris": SolarisBird,
    "seraph": SeraphBird,
    "zeus": ZeusBird,
    "hades": HadesBird,
    "athena": AthenaBird,
    "chronos": ChronosBird,
    "orange": OrangeBird,
    "silver": SilverBird,
    "pink": PinkBird,
    "crimson": CrimsonBird,
    "cyan": CyanBird,
    "violet": VioletBird,
    "gold": GoldBird,
    "teal": TealBird,
    "brown": BrownBird,
    "magenta": MagentaBird,
    "lime": LimeBird,
    "obsidian": ObsidianBird,
}

_EXTRA_CLASSES = build_extra_bird_classes(Bird)
BIRD_CLASSES.update(_EXTRA_CLASSES)

# Attach Tier metadata (Common=Gray/1pt, Rare=Blue/2pt, Epic=Green/3pt, Exotic=Purple/4pt, Legendary=Yellow/5pt) to EVERY Bird class!
for _bkey, _bcls in BIRD_CLASSES.items():
    _bcls.tier = get_bird_tier(_bkey)
    _bcls.tier_color = get_bird_tier_color(_bkey)
    _bcls.tier_points = get_bird_points(_bkey)

BIRD_ORDER: list[str] = [
    "gojo", "sukuna", "yami", "yuno", "asta", "noelle",
    "solaris", "seraph", "zeus", "hades", "athena", "chronos", "orange", "silver", "pink", "crimson",
    "cyan", "violet", "gold", "teal", "brown", "magenta", "lime", "obsidian",
    "azure", "amber", "jade", "cobalt", "scarlet", "ivory", "indigo", "coral",
    "olive", "turquoise", "maroon", "mint", "ochre", "plum", "steel", "ruby",
    "sapphire", "emerald", "topaz", "bronze", "pearl", "charcoal", "lavender", "saffron",
    "rose", "slate", "copper", "neon", "frost", "magma", "shadow", "aether",
]


def create_bird(bird_key: str, x: float = 0.0, y: float = 0.0) -> Bird:
    return BIRD_CLASSES[bird_key](x, y)
