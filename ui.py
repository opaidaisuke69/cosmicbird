"""Procedural UI: Title, 10-Level Campaign Map, Endless 50-Bird Squad Selector, 50-Bird Guide & HUD."""

from __future__ import annotations

import math
import pygame

from birds import BIRD_CLASSES, BIRD_ORDER, Bird, draw_bird_artwork
from boss_art import BOSS_DESIGNS, draw_boss_pig_artwork, get_boss_design
from challenges import BATTLEFIELD_CHALLENGES, get_challenge_for_level
from constants import (
    BIRD_TIER_CATEGORIES,
    BIRD_TIER_CONFIG,
    DEFAULT_GRAPHICS_QUALITY,
    GOLD,
    GOLD_DARK,
    GRAPHICS_QUALITIES,
    GRAPHICS_QUALITY_CFG,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    UI_BLUE,
    UI_GREEN,
    UI_PANEL_BG,
    UI_PANEL_BORDER,
    UI_RED,
    WHITE,
    IS_ANDROID,
    fast_convert_alpha,
    filter_birds_by_tier,
    get_bird_points,
    get_bird_tier,
    get_bird_tier_color,
    get_bird_tier_info,
    get_font,
    get_graphics_cfg,
    get_squad_point_budget,
    get_squad_points,
    render_outlined_text,
)
from entities import draw_pig_artwork
from levels import (
    CAMPAIGN_CHAPTERS,
    CAMPAIGN_LEVEL_COUNT,
    Level,
    get_bird_damage_scale_for_level,
    get_boss_hp,
    get_boss_raid_armor_mult,
    get_boss_raid_hp,
    get_campaign_chapter_name,
    get_miniboss_hp,
    get_target_pig_count,
    get_wall_durability_scale,
    get_wave_era,
)
from shop_data import (
    COLLAB_CHARACTER_INFO,
    COLLAB_CHARACTER_KEYS,
    LIMITED_CHARACTER_KEYS,
    POTIONS,
    WHEEL_SEGMENTS,
    draw_emerald_gem,
    draw_gold_coin,
    draw_potion_flask,
)
from slingshot_skins import draw_slingshot_skin_preview, get_slingshot_skin
from wall_designs import get_wall_design, get_wall_design_id_for_level


# Bounded procedural UI sprite caches (100% identical visuals, zero per-frame SRCALPHA/BLEND_RGBA_MIN churn!)
_BTN_BODY_CACHE: dict[tuple, pygame.Surface] = {}
_BTN_GLOW_CACHE: dict[tuple, pygame.Surface] = {}
_PANEL_CACHE: dict[tuple, pygame.Surface] = {}
_CARD_BODY_CACHE: dict[tuple, pygame.Surface] = {}
_CARD_GLOW_CACHE: dict[tuple, pygame.Surface] = {}
_STAR_GLOW_CACHE: dict[int, pygame.Surface] = {}
_VEIL_CACHE: dict[int, pygame.Surface] = {}
_BLOOM_CACHE: dict[tuple[int, int, int], pygame.Surface] = {}
_HALO_BASE_CACHE: dict[tuple[int, tuple[int, int, int]], pygame.Surface] = {}
_SHINE_STRIP_CACHE: dict[tuple[int, int, int], pygame.Surface] = {}
_RAY_HALF_SURF: pygame.Surface | None = None
_RAY_FULL_SURF: pygame.Surface | None = None
_RAY_LAST_KEY: tuple | None = None


def _cache_put(cache: dict, key: tuple, val: pygame.Surface, limit: int = 240) -> pygame.Surface:
    if len(cache) >= limit:
        for old_k in list(cache.keys())[: max(1, limit // 4)]:
            cache.pop(old_k, None)
    cache[key] = val
    return val


def _get_shine_strip(height: int, width: int, alpha: int) -> pygame.Surface:
    key = (height, width, alpha)
    cached = _SHINE_STRIP_CACHE.get(key)
    if cached is not None:
        return cached
    sw = width + 44
    s = pygame.Surface((sw, max(2, height)), pygame.SRCALPHA)
    pygame.draw.polygon(s, (255, 252, 228, alpha), [(36, 0), (36 + width, 0), (width, height), (0, height)])
    return _cache_put(_SHINE_STRIP_CACHE, key, fast_convert_alpha(s), limit=64)


class Button:
    """Godly forged-metallic beveled button with vertical gradient, liquid gloss, gold trim & hover glow."""

    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        color: tuple[int, int, int] = UI_GREEN,
        font_size: int = 24,
        action: str = "",
        sublabel: str = "",
        gold_trim: bool = True,
        shine: bool = False,
    ) -> None:
        self.rect = rect
        self.label = label
        self.color = color
        self.font_size = font_size
        self.action = action
        self.sublabel = sublabel
        self.gold_trim = gold_trim
        self.shine = shine
        self.hovered = False

    def contains(self, pos: tuple[int, int]) -> bool:
        return self.rect.collidepoint(pos)

    def draw(self, surface: pygame.Surface, mouse_pos: tuple[int, int], anim_time: float = 0.0) -> None:
        self.hovered = self.rect.collidepoint(mouse_pos)
        base = self.color
        lip_c = tuple(max(0, c - 72) for c in base)
        border_c = GOLD if (self.hovered or self.gold_trim) else tuple(max(0, c - 48) for c in base)
        rad = 11 if self.rect.h >= 34 else 8

        r = self.rect.move(0, -2 if self.hovered else 0)
        # Soft outer hover radiance (cached!) + crisp 3D shadow lip
        if self.hovered:
            gk = (r.w, r.h, rad)
            gl = _BTN_GLOW_CACHE.get(gk)
            if gl is None:
                gl_raw = pygame.Surface((r.w + 14, r.h + 14), pygame.SRCALPHA)
                pygame.draw.rect(gl_raw, (*GOLD, 54), (0, 0, r.w + 14, r.h + 14), 5, border_radius=rad + 4)
                gl = _cache_put(_BTN_GLOW_CACHE, gk, fast_convert_alpha(gl_raw), limit=120)
            surface.blit(gl, (r.x - 7, r.y - 7))
        pygame.draw.rect(surface, (8, 6, 16), r.move(0, 4), border_radius=rad)
        pygame.draw.rect(surface, lip_c, r.move(0, 2), border_radius=rad)

        # Cached 8-band metallic vertical gradient + liquid top gloss + inner bevel
        bk = (r.w, r.h, base, self.hovered, rad)
        bs = _BTN_BODY_CACHE.get(bk)
        if bs is None:
            top_c = tuple(min(255, c + (38 if self.hovered else 22)) for c in base)
            bot_c = tuple(max(0, c - (26 if self.hovered else 42)) for c in base)
            raw = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            bands = 8
            bh = max(1, (r.h + bands - 1) // bands)
            for bi in range(bands):
                t = bi / max(1, bands - 1)
                cr = int(top_c[0] * (1.0 - t) + bot_c[0] * t)
                cg = int(top_c[1] * (1.0 - t) + bot_c[1] * t)
                cb = int(top_c[2] * (1.0 - t) + bot_c[2] * t)
                pygame.draw.rect(raw, (cr, cg, cb, 255), (0, bi * bh, r.w, bh + 1))
            gl_s = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            pygame.draw.rect(
                gl_s,
                (255, 252, 232, 74 if self.hovered else 50),
                (3, 2, max(2, r.w - 6), max(5, int(r.h * 0.36))),
                border_radius=max(3, rad - 3),
            )
            raw.blit(gl_s, (0, 0))
            mask = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, r.w, r.h), border_radius=rad)
            raw.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            if r.w > 12 and r.h > 14:
                pygame.draw.rect(raw, (255, 246, 200, 96 if self.hovered else 54), (2, 2, r.w - 4, r.h - 4), 1, border_radius=max(3, rad - 2))
            bs = _cache_put(_BTN_BODY_CACHE, bk, fast_convert_alpha(raw), limit=220)
        surface.blit(bs, r.topleft)

        if self.shine or self.hovered:
            sp = ((anim_time * 0.85) if anim_time > 0.0 else 0.38) % 1.65
            if sp < 1.0:
                sx = int(-48 + (r.w + 96) * sp)
                strip = _get_shine_strip(r.h, 24, 62)
                prev_clip = surface.get_clip()
                surface.set_clip(prev_clip.clip(r.inflate(-4, -4)))
                surface.blit(strip, (r.x + sx - 36, r.y))
                surface.set_clip(prev_clip)

        # Forged metallic border
        pygame.draw.rect(surface, (255, 244, 178) if self.hovered else border_c, r, 2, border_radius=rad)

        if self.label:
            txt = render_outlined_text(self.label, get_font(self.font_size, bold=True), WHITE, outline_color=(16, 12, 22), outline_width=2)
            if self.sublabel:
                surface.blit(txt, txt.get_rect(center=(r.centerx, r.centery - 11)))
                sub = render_outlined_text(self.sublabel, get_font(max(12, self.font_size - 11), bold=True), (255, 246, 212), outline_width=0)
                surface.blit(sub, sub.get_rect(center=(r.centerx, r.centery + 15)))
            else:
                surface.blit(txt, txt.get_rect(center=r.center))


def draw_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    alpha: int = 216,
    radius: int = 16,
    border_col: tuple[int, int, int] | None = None,
) -> None:
    """Render a royal obsidian-gold beveled glass panel with subtle top sheen (cached!)."""
    bc = border_col if border_col is not None else (178, 138, 52)
    pk = (rect.w, rect.h, alpha, radius, bc)
    panel = _PANEL_CACHE.get(pk)
    if panel is None:
        raw = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(raw, (18, 16, 32, alpha), (0, 0, rect.w, rect.h), border_radius=radius)
        sh = pygame.Surface((rect.w, max(6, rect.h // 3)), pygame.SRCALPHA)
        pygame.draw.rect(sh, (255, 232, 168, 16), (3, 2, max(2, rect.w - 6), max(4, rect.h // 3 - 2)), border_radius=max(4, radius - 3))
        raw.blit(sh, (0, 0))
        pygame.draw.rect(raw, (*bc, 195), (0, 0, rect.w, rect.h), 2, border_radius=radius)
        if rect.w > 12 and rect.h > 12:
            pygame.draw.rect(raw, (255, 240, 186, 48), (3, 3, rect.w - 6, rect.h - 6), 1, border_radius=max(4, radius - 2))
        panel = _cache_put(_PANEL_CACHE, pk, fast_convert_alpha(raw), limit=160)
    surface.blit(panel, rect.topleft)


def draw_godly_backdrop(
    surface: pygame.Surface,
    anim_time: float,
    accent: tuple[int, int, int] = GOLD,
    ray_center: tuple[int, int] = (640, 96),
    stars: int = 26,
    darkness: int = 198,
    rays: bool = True,
) -> None:
    """Draw the unified Godly Celestial Golden Backdrop (cached veil & bloom + half-res reusable volumetric rays!)."""
    global _RAY_HALF_SURF, _RAY_FULL_SURF, _RAY_LAST_KEY

    # 1. Cached dark obsidian gradient veil (zero per-frame 1280x720 allocation!)
    veil = _VEIL_CACHE.get(darkness)
    if veil is None:
        v_raw = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        bands = 10
        bh = SCREEN_HEIGHT // bands + 1
        for bi in range(bands):
            t = bi / max(1, bands - 1)
            alp = max(110, min(242, int(darkness - 24 * math.sin(t * math.pi) + 28 * t)))
            pygame.draw.rect(v_raw, (11, 10, 24, alp), (0, bi * bh, SCREEN_WIDTH, bh))
        veil = _cache_put(_VEIL_CACHE, darkness, fast_convert_alpha(v_raw), limit=24)

    # 2. Composite veil + native 720p HD volumetric god-rays + solar bloom into ONE cached surface (1 blit/frame, zero slow smoothscale!)
    if rays:
        rcx, rcy = ray_center
        if _RAY_HALF_SURF is None:
            _RAY_HALF_SURF = fast_convert_alpha(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA))
            _RAY_FULL_SURF = fast_convert_alpha(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA))
        ray_hz = 6.0 if IS_ANDROID else 12.0
        t_tick = int(anim_time * ray_hz)
        ray_key = (accent, rcx, rcy, darkness, t_tick)
        if ray_key != _RAY_LAST_KEY:
            _RAY_LAST_KEY = ray_key
            _RAY_HALF_SURF.fill((0, 0, 0, 0))
            ang_base = (t_tick / ray_hz) * 0.14
            rlen = 840.0
            for ri in range(12):
                ang = ang_base + ri * (math.tau / 12.0)
                a1, a2 = ang - 0.085, ang + 0.085
                pygame.draw.polygon(
                    _RAY_HALF_SURF,
                    (*accent, 22 if ri % 2 == 0 else 12),
                    [(rcx, rcy), (rcx + math.cos(a1) * rlen, rcy + math.sin(a1) * rlen), (rcx + math.cos(a2) * rlen, rcy + math.sin(a2) * rlen)],
                )
            _RAY_FULL_SURF.fill((0, 0, 0, 0))
            _RAY_FULL_SURF.blit(veil, (0, 0))
            _RAY_FULL_SURF.blit(_RAY_HALF_SURF, (0, 0))
            bloom = _BLOOM_CACHE.get(accent)
            if bloom is None:
                b_raw = pygame.Surface((440, 440), pygame.SRCALPHA)
                pygame.draw.circle(b_raw, (*accent, 34), (220, 220), 215)
                pygame.draw.circle(b_raw, (255, 242, 174, 28), (220, 220), 120)
                bloom = _cache_put(_BLOOM_CACHE, accent, fast_convert_alpha(b_raw), limit=24)
            _RAY_FULL_SURF.blit(bloom, (rcx - 220, rcy - 220))
        surface.blit(_RAY_FULL_SURF, (0, 0))
    else:
        surface.blit(veil, (0, 0))

    # 3. Rising golden stardust drawn directly onto surface (tiny 2-3px motes need zero 3.7MB SRCALPHA copy!)
    star_cnt = max(14, stars // 2) if IS_ANDROID else stars
    for si in range(star_cnt):
        seed = si * 137.5
        mx = int((seed * 19.3 + math.sin(anim_time * 0.72 + si) * 26.0) % SCREEN_WIDTH)
        my = int(SCREEN_HEIGHT - ((anim_time * (18.0 + (si % 5) * 6.5) + seed * 7.3) % SCREEN_HEIGHT))
        tw = 0.45 + 0.55 * math.sin(anim_time * 3.4 + si * 1.15)
        f = 0.35 + 0.65 * tw
        base_c = (255, 236, 142) if si % 3 else accent
        col = (int(base_c[0] * f), int(base_c[1] * f), int(base_c[2] * f))
        pygame.draw.circle(surface, col, (mx, my), 2 if si % 3 else 3)
        if si % 5 == 0 and tw > 0.72:
            sc = (int(255 * f), int(250 * f), int(214 * f))
            pygame.draw.line(surface, sc, (mx - 6, my), (mx + 6, my), 1)
            pygame.draw.line(surface, sc, (mx, my - 6), (mx, my + 6), 1)

    pygame.draw.rect(surface, (172, 130, 38), (7, 7, SCREEN_WIDTH - 14, SCREEN_HEIGHT - 14), 1, border_radius=14)


def draw_rotating_halo(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    radius: float,
    color: tuple[int, int, int] = GOLD,
    anim_time: float = 0.0,
    spokes: int = 10,
    speed: float = 0.85,
) -> None:
    """Draw a lightweight rotating golden/elemental celestial ring behind portraits and emblems (cached halo base!)."""
    r = int(round(radius))
    hk = (r, color)
    hs = _HALO_BASE_CACHE.get(hk)
    c = r + 12
    if hs is None:
        sz = r * 2 + 24
        raw = pygame.Surface((sz, sz), pygame.SRCALPHA)
        pygame.draw.circle(raw, (*color, 30), (c, c), r + 8)
        pygame.draw.circle(raw, (*color, 135), (c, c), r, 2)
        pygame.draw.circle(raw, (255, 244, 186, 86), (c, c), max(4, r - 6), 1)
        hs = _cache_put(_HALO_BASE_CACHE, hk, fast_convert_alpha(raw), limit=96)
    surface.blit(hs, (int(cx - c), int(cy - c)))
    for k in range(spokes):
        a = anim_time * speed + k * (math.tau / spokes)
        ca, sa = math.cos(a), math.sin(a)
        p0 = (cx + ca * (r - 4), cy + sa * (r - 4))
        p1 = (cx + ca * (r + 5), cy + sa * (r + 5))
        pygame.draw.line(surface, (255, 242, 174) if k % 2 == 0 else color, p0, p1, 2)


def draw_animated_energy_bar(
    surface: pygame.Surface,
    rect: pygame.Rect,
    ratio: float,
    fill_top: tuple[int, int, int],
    fill_bot: tuple[int, int, int],
    border_col: tuple[int, int, int] = GOLD,
    anim_time: float = 0.0,
    trail_ratio: float = 0.0,
    segments: int = 4,
    radius: int = 6,
) -> None:
    """Draw a glossy beveled progress/HP gauge with smooth animated flowing highlight wave (zero SRCALPHA churn!)."""
    ratio = max(0.0, min(1.0, float(ratio)))
    trail_ratio = max(ratio, min(1.0, float(trail_ratio)))
    pygame.draw.rect(surface, (20, 14, 28), rect, border_radius=radius)
    inner_rad = max(2, radius - 1)
    if trail_ratio > ratio + 0.004:
        tw = max(2, int((rect.w - 2) * trail_ratio))
        pygame.draw.rect(surface, (255, 232, 138), (rect.x + 1, rect.y + 1, tw, rect.h - 2), border_radius=inner_rad)
    if ratio > 0.0:
        fw = max(3, int((rect.w - 2) * ratio))
        fh = max(3, rect.h - 2)
        fill_r = pygame.Rect(rect.x + 1, rect.y + 1, fw, fh)
        pygame.draw.rect(surface, fill_bot, fill_r, border_radius=inner_rad)
        pygame.draw.rect(surface, fill_top, (fill_r.x, fill_r.y, fw, max(2, fh // 2 + 1)), border_radius=inner_rad)
        hi_col = (min(255, fill_top[0] + 55), min(255, fill_top[1] + 55), min(255, fill_top[2] + 55))
        pygame.draw.rect(surface, hi_col, (fill_r.x + 2, fill_r.y + 1, max(1, fw - 4), max(2, fh // 3)), border_radius=2)
        sx = int(((anim_time * 125.0) % (rect.w + 90)) - 45)
        if -30 <= sx <= fw + 20:
            strip = _get_shine_strip(fh, 24, 90)
            prev_clip = surface.get_clip()
            surface.set_clip(prev_clip.clip(fill_r))
            surface.blit(strip, (fill_r.x + sx - 36, fill_r.y))
            surface.set_clip(prev_clip)
    if segments > 1:
        for si in range(1, segments):
            qx = rect.x + int(rect.w * (si / float(segments)))
            pygame.draw.line(surface, (18, 12, 26), (qx, rect.y + 1), (qx, rect.bottom - 2), 2)
    pygame.draw.rect(surface, border_col, rect, 2 if rect.h >= 14 else 1, border_radius=radius)


def draw_godly_header_banner(
    surface: pygame.Surface,
    cx: int,
    y: int,
    title: str,
    subtitle: str = "",
    anim_time: float = 0.0,
    accent: tuple[int, int, int] = GOLD,
    title_size: int = 34,
) -> None:
    """Draw a sculpted golden winged header crest with animated diamond accents & ribbon subtitle."""
    t_surf = render_outlined_text(title, get_font(title_size, bold=True), accent, outline_color=(24, 14, 8), outline_width=3)
    tr = t_surf.get_rect(center=(cx, y))
    wing_gap = tr.w // 2 + 16
    for side in (-1, 1):
        wx0 = cx + side * wing_gap
        wx1 = cx + side * (wing_gap + 84)
        pygame.draw.line(surface, accent, (wx0, y - 3), (wx1, y - 3), 2)
        pygame.draw.line(surface, (176, 124, 24), (wx0 + side * 8, y + 3), (wx1 - side * 16, y + 3), 2)
        pygame.draw.polygon(surface, (255, 246, 184), [(wx0, y - 7), (wx0 + side * 6, y - 2), (wx0, y + 3), (wx0 - side * 6, y - 2)])
    surface.blit(t_surf, tr)
    if subtitle:
        s_surf = render_outlined_text(subtitle, get_font(13, bold=True), (242, 236, 214), outline_color=(14, 12, 24), outline_width=1)
        sr = s_surf.get_rect(center=(cx, y + title_size // 2 + 16))
        rib = sr.inflate(34, 8)
        pygame.draw.rect(surface, (22, 18, 36), rib, border_radius=9)
        pygame.draw.rect(surface, accent, rib, 1, border_radius=9)
        surface.blit(s_surf, sr)


def draw_star(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    outer_r: float,
    filled: bool = True,
    scale: float = 1.0,
) -> None:
    r_out = outer_r * scale
    r_in = r_out * 0.44
    pts: list[tuple[float, float]] = []
    for i in range(10):
        ang = -math.pi * 0.5 + i * math.pi / 5.0
        rad = r_out if i % 2 == 0 else r_in
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))

    if filled:
        g_rad = max(2, int(r_out * 1.20))
        glow = _STAR_GLOW_CACHE.get(g_rad)
        if glow is None:
            raw = pygame.Surface((g_rad * 2 + 4, g_rad * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(raw, (255, 224, 82, 46), (g_rad + 2, g_rad + 2), g_rad)
            glow = _cache_put(_STAR_GLOW_CACHE, g_rad, fast_convert_alpha(raw), limit=64)
        surface.blit(glow, (int(cx - g_rad - 2), int(cy - g_rad - 2)))
        pygame.draw.polygon(surface, GOLD, pts)
        inner_pts = [(cx + (px - cx) * 0.58, cy + (py - cy) * 0.58 - 1) for px, py in pts]
        pygame.draw.polygon(surface, (255, 242, 148), inner_pts)
        pygame.draw.polygon(surface, GOLD_DARK, pts, 3)
    else:
        pygame.draw.polygon(surface, (42, 48, 64), pts)
        pygame.draw.polygon(surface, (86, 96, 118), pts, 2)


def _draw_golden_card(
    surface: pygame.Surface,
    rect: pygame.Rect,
    top_col: tuple[int, int, int],
    bot_col: tuple[int, int, int],
    border_col: tuple[int, int, int] = GOLD,
    hovered: bool = False,
    anim_time: float = 0.0,
    shine: bool = False,
    radius: int = 16,
    alpha: int = 248,
) -> pygame.Rect:
    """Render a beveled 3D forged-gold AAA game button/card (cached metallic body + clipped animated shine!)."""
    r = rect.move(0, -3 if hovered else 0)
    # Deep grounded drop shadow + metallic bottom bevel lip
    pygame.draw.rect(surface, (8, 6, 14), r.move(0, 6), border_radius=radius)
    lip_col = tuple(max(0, c - 68) for c in bot_col)
    pygame.draw.rect(surface, lip_col, r.move(0, 3), border_radius=radius)

    # Cached smooth 14-band vertical metallic gradient + top liquid glass sheen clipped to rounded rect
    ck = (r.w, r.h, top_col, bot_col, hovered, radius, alpha)
    card_s = _CARD_BODY_CACHE.get(ck)
    if card_s is None:
        raw = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        bands = 14
        bh = max(1, (r.h + bands - 1) // bands)
        boost = 22 if hovered else 0
        for bi in range(bands):
            t = bi / max(1, bands - 1)
            cr = min(255, int(top_col[0] * (1.0 - t) + bot_col[0] * t) + boost)
            cg = min(255, int(top_col[1] * (1.0 - t) + bot_col[1] * t) + boost)
            cb = min(255, int(top_col[2] * (1.0 - t) + bot_col[2] * t) + boost)
            pygame.draw.rect(raw, (cr, cg, cb, alpha), (0, bi * bh, r.w, bh + 1))

        is_tall_panel = r.h >= 220
        gloss_h = min(42, max(16, int(r.h * 0.14))) if is_tall_panel else max(8, int(r.h * 0.34))
        gloss_a = 20 if is_tall_panel else (72 if hovered else 52)
        gloss_s = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.rect(gloss_s, (255, 252, 228, gloss_a), (4, 3, max(2, r.w - 8), gloss_h), border_radius=max(4, radius - 4))
        raw.blit(gloss_s, (0, 0))

        mask_s = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.rect(mask_s, (255, 255, 255, 255), (0, 0, r.w, r.h), border_radius=radius)
        raw.blit(mask_s, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        card_s = _cache_put(_CARD_BODY_CACHE, ck, fast_convert_alpha(raw), limit=260)
    surface.blit(card_s, r.topleft)

    # Animated diagonal champagne-gold specular sheen sweep (cached strip clipped to card!)
    if shine:
        sweep_p = (anim_time * 0.52) % 1.85
        if sweep_p < 1.0:
            sx = int(-80 + (r.w + 160) * sweep_p)
            strip = _get_shine_strip(r.h, 40, 86 if hovered else 64)
            prev_clip = surface.get_clip()
            surface.set_clip(prev_clip.clip(r.inflate(-4, -4)))
            surface.blit(strip, (r.x + sx - 40, r.y))
            surface.set_clip(prev_clip)

    # Outer forged metallic border + crisp inner champagne highlight line
    if hovered:
        gk = (r.w, r.h, border_col, radius)
        glow_s = _CARD_GLOW_CACHE.get(gk)
        if glow_s is None:
            g_raw = pygame.Surface((r.w + 16, r.h + 16), pygame.SRCALPHA)
            pygame.draw.rect(g_raw, (*border_col, 62), (0, 0, r.w + 16, r.h + 16), 6, border_radius=radius + 4)
            glow_s = _cache_put(_CARD_GLOW_CACHE, gk, fast_convert_alpha(g_raw), limit=120)
        surface.blit(glow_s, (r.x - 8, r.y - 8))
    pygame.draw.rect(surface, border_col, r, 3 if hovered else 2, border_radius=radius)
    inner_r = r.inflate(-6, -6)
    if inner_r.w > 8 and inner_r.h > 8:
        pygame.draw.rect(surface, (255, 242, 186), inner_r, 1, border_radius=max(4, radius - 3))
    return r


def _draw_golden_corner_filigree(surface: pygame.Surface, rect: pygame.Rect, color: tuple[int, int, int] = GOLD, size: int = 16) -> None:
    """Draw ornate 24k gold corner brackets + diamond rivets around a luxury panel."""
    x0, y0, x1, y1 = rect.left + 4, rect.top + 4, rect.right - 5, rect.bottom - 5
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        pygame.draw.line(surface, color, (cx, cy), (cx + sx * size, cy), 2)
        pygame.draw.line(surface, color, (cx, cy), (cx, cy + sy * size), 2)
        dx, dy = cx + sx * 4, cy + sy * 4
        pygame.draw.polygon(surface, (255, 244, 178), [(dx, dy - 3), (dx + 3, dy), (dx, dy + 3), (dx - 3, dy)])


def _draw_golden_crown_icon(surface: pygame.Surface, cx: float, cy: float, scale: float = 1.0) -> None:
    """Draw a sculpted 24k gold royal crown emblem."""
    s = scale
    pts = [
        (cx - 13 * s, cy + 7 * s),
        (cx - 15 * s, cy - 6 * s),
        (cx - 6 * s, cy + 1 * s),
        (cx, cy - 11 * s),
        (cx + 6 * s, cy + 1 * s),
        (cx + 15 * s, cy - 6 * s),
        (cx + 13 * s, cy + 7 * s),
    ]
    pygame.draw.polygon(surface, (146, 86, 8), [(px, py + 2) for px, py in pts])
    pygame.draw.polygon(surface, GOLD, pts)
    pygame.draw.polygon(surface, (255, 246, 174), pts, 2)
    pygame.draw.rect(surface, (196, 128, 18), (int(cx - 13 * s), int(cy + 4 * s), int(26 * s), max(3, int(5 * s))), border_radius=2)
    for gx, gc in ((-7 * s, (255, 76, 92)), (0.0, (74, 246, 168)), (7 * s, (84, 212, 255))):
        pygame.draw.circle(surface, gc, (int(cx + gx), int(cy + 5 * s)), max(2, int(2.6 * s)))


def _draw_mini_royal_chest(surface: pygame.Surface, cx: float, cy: float, anim_time: float) -> None:
    """Draw a miniature animated Royal Obsidian-Gold Boss Vault Chest with emerald gem."""
    ix, iy = int(cx), int(cy)
    pulse = 0.5 + 0.5 * math.sin(anim_time * 4.2)
    # Soft golden aura halo behind chest
    gl = pygame.Surface((108, 108), pygame.SRCALPHA)
    pygame.draw.circle(gl, (255, 212, 68, int(36 + 26 * pulse)), (54, 54), 48)
    pygame.draw.circle(gl, (68, 252, 164, int(28 + 18 * pulse)), (54, 54), 34)
    surface.blit(gl, (ix - 54, iy - 54))

    w, h = 68, 46
    body = pygame.Rect(ix - w // 2, iy - h // 2 + 6, w, h)
    lid = pygame.Rect(ix - w // 2 - 2, iy - h // 2 - 4, w + 4, 20)
    # Shadow
    pygame.draw.ellipse(surface, (8, 6, 16), (ix - 38, iy + 22, 76, 14))
    # Chest body (royal obsidian-violet + heavy gold bands)
    pygame.draw.rect(surface, (52, 24, 88), body, border_radius=7)
    pygame.draw.rect(surface, GOLD, body, 3, border_radius=7)
    pygame.draw.rect(surface, (238, 178, 32), (body.x + 11, body.y + 2, 7, body.h - 4))
    pygame.draw.rect(surface, (238, 178, 32), (body.right - 18, body.y + 2, 7, body.h - 4))
    # Arched lid
    pygame.draw.rect(surface, (78, 36, 132), lid, border_radius=8)
    pygame.draw.rect(surface, (255, 226, 98), lid, 3, border_radius=8)
    # Center clasp + glowing emerald gem
    clasp = pygame.Rect(ix - 10, iy - 4, 20, 22)
    pygame.draw.rect(surface, GOLD, clasp, border_radius=5)
    pygame.draw.rect(surface, (112, 64, 8), clasp, 2, border_radius=5)
    draw_emerald_gem(surface, ix, iy + 7, radius=7.0, anim_time=anim_time)
    # Tiny crown atop lid
    _draw_golden_crown_icon(surface, ix, iy - 22 + math.sin(anim_time * 3.5) * 1.5, scale=0.72)


def _draw_mini_spin_wheel(surface: pygame.Surface, cx: float, cy: float, radius: int, anim_time: float) -> None:
    """Draw a live miniature spinning 8-wedge Emerald Collab Wheel preview."""
    ix, iy = int(cx), int(cy)
    ang_base = anim_time * 0.85
    # Soft emerald-gold glow
    gl = pygame.Surface((radius * 2 + 28, radius * 2 + 28), pygame.SRCALPHA)
    gc = radius + 14
    pygame.draw.circle(gl, (72, 252, 162, 42), (gc, gc), radius + 12)
    pygame.draw.circle(gl, (255, 212, 68, 52), (gc, gc), radius + 6)
    surface.blit(gl, (ix - gc, iy - gc))
    pygame.draw.circle(surface, (24, 18, 38), (ix, iy), radius + 5)
    pygame.draw.circle(surface, GOLD, (ix, iy), radius + 5, 3)

    n = len(WHEEL_SEGMENTS)
    step = math.tau / n
    for i, seg in enumerate(WHEEL_SEGMENTS):
        a0 = ang_base + i * step
        a1 = a0 + step
        pts = [(ix, iy)] + [
            (ix + math.cos(a0 + (a1 - a0) * (k / 5.0)) * radius, iy + math.sin(a0 + (a1 - a0) * (k / 5.0)) * radius)
            for k in range(6)
        ]
        pygame.draw.polygon(surface, seg["color"], pts)
        pygame.draw.polygon(surface, (18, 16, 30), pts, 1)

    pygame.draw.circle(surface, (20, 26, 44), (ix, iy), 13)
    pygame.draw.circle(surface, GOLD, (ix, iy), 13, 2)
    draw_emerald_gem(surface, ix, iy, radius=7.5, anim_time=anim_time)
    # Top pointer triangle
    py = iy - radius - 8
    pygame.draw.polygon(surface, (255, 52, 72), [(ix, py + 12), (ix - 6, py - 1), (ix + 6, py - 1)])
    pygame.draw.polygon(surface, GOLD, [(ix, py + 12), (ix - 6, py - 1), (ix + 6, py - 1)], 1)


def draw_tier_pill(
    surface: pygame.Surface,
    x: int,
    y: int,
    bird_key: str,
    *,
    align_right: bool = False,
    compact: bool = False,
    font_size: int = 9,
) -> pygame.Rect:
    """Draw a crisp color-coded Tier + Point Cost pill (Common Gray 1pt -> Legendary Yellow 5pt)."""
    info = get_bird_tier_info(bird_key)
    t_name = info["name"].upper()
    t_col = info["color"]
    t_pts = info["points"]
    bg_c = info["bg_bot"]
    lbl = f"{t_name[:3]} {t_pts}P" if compact else f"{t_name} • {t_pts}PT"
    txt = get_font(font_size, bold=True).render(lbl, True, t_col)
    pw = txt.get_width() + 18
    ph = txt.get_height() + 6
    rx = (x - pw) if align_right else x
    rect = pygame.Rect(rx, y, pw, ph)
    pygame.draw.rect(surface, bg_c, rect, border_radius=6)
    pygame.draw.rect(surface, t_col, rect, 1, border_radius=6)
    # Crisp little tier diamond emblem on left of text
    dx, dy = rect.x + 6, rect.centery
    pygame.draw.polygon(surface, t_col, [(dx, dy - 3), (dx + 3, dy), (dx, dy + 3), (dx - 3, dy)])
    surface.blit(txt, (rect.x + 12, rect.centery - txt.get_height() // 2))
    return rect


# Public aliases shared with shop_ui.py
draw_golden_card = _draw_golden_card
draw_golden_corner_filigree = _draw_golden_corner_filigree
draw_golden_crown_icon = _draw_golden_crown_icon
draw_mini_royal_chest = _draw_mini_royal_chest
draw_mini_spin_wheel = _draw_mini_spin_wheel


class UIManager:
    """Draws HUD, Title, Campaign Map, Endless 50-Bird Squad Builder, 50-Bird Guide & Overlays."""

    def __init__(self) -> None:
        self.mute_btn = Button(pygame.Rect(SCREEN_WIDTH - 320, 16, 66, 38), "SFX", color=(46, 152, 108), font_size=15, action="toggle_mute")
        self.hud_buttons: list[Button] = [
            self.mute_btn,
            Button(pygame.Rect(SCREEN_WIDTH - 246, 16, 74, 38), "Guide", color=UI_BLUE, font_size=15, action="guide"),
            Button(pygame.Rect(SCREEN_WIDTH - 164, 16, 74, 38), "Retry", color=(224, 134, 38), font_size=15, action="restart"),
            Button(pygame.Rect(SCREEN_WIDTH - 82, 16, 68, 38), "Pause", color=(94, 106, 132), font_size=15, action="pause"),
        ]
        self.pan_left_btn = Button(pygame.Rect(16, SCREEN_HEIGHT // 2 - 22, 152, 40), "< Slingshot", color=(54, 72, 102), font_size=15, action="pan_left")
        self.pan_right_btn = Button(pygame.Rect(SCREEN_WIDTH - 168, SCREEN_HEIGHT // 2 - 22, 152, 40), "Castle >", color=(54, 72, 102), font_size=15, action="pan_right")

        cx = SCREEN_WIDTH // 2
        guide_lbl = f"{len(BIRD_ORDER)}-BIRD GUIDE"
        # Title screen buttons (fallback layout; draw_title_screen renders the Godly Golden Real-Game Lobby!)
        self.lobby_mute_btn = Button(pygame.Rect(SCREEN_WIDTH - 148, 16, 126, 40), "AUDIO: ON", color=(46, 152, 108), font_size=14, action="toggle_mute")
        self.campaign_btn = Button(pygame.Rect(856, 194, 396, 114), "PLAY CAMPAIGN", color=UI_GREEN, font_size=26, action="campaign_map")
        self.endless_btn = Button(pygame.Rect(856, 322, 396, 86), "ENDLESS SIEGE", color=(156, 68, 224), font_size=24, action="open_endless_select")
        self.shop_btn = Button(pygame.Rect(856, 422, 191, 114), "COSMIC SHOP", color=(224, 154, 28), font_size=20, action="open_shop")
        self.guide_btn = Button(pygame.Rect(1061, 422, 191, 114), guide_lbl, color=UI_BLUE, font_size=19, action="guide")

        self.campaign_back_btn = Button(pygame.Rect(42, 26, 148, 44), "< MENU", color=(88, 98, 122), font_size=18, action="menu")
        self.campaign_guide_btn = Button(pygame.Rect(SCREEN_WIDTH - 210, 26, 168, 44), guide_lbl, color=UI_BLUE, font_size=16, action="guide")

        # Unified Campaign & Endless Squad Selector buttons
        self.sel_back_btn = Button(pygame.Rect(34, 16, 118, 38), "< BACK", color=(88, 98, 122), font_size=15, action="sel_back")
        self.sel_random_btn = Button(pygame.Rect(SCREEN_WIDTH - 418, 84, 118, 38), "AUTO FILL", color=(146, 78, 212), font_size=14, action="sel_random")
        self.sel_clear_btn = Button(pygame.Rect(SCREEN_WIDTH - 294, 84, 86, 38), "CLEAR", color=(188, 72, 68), font_size=14, action="sel_clear")
        self.sel_launch_btn = Button(pygame.Rect(SCREEN_WIDTH - 200, 80, 166, 46), "PLAY WAVE!", color=UI_GREEN, font_size=17, action="sel_launch")

        # Pause overlay buttons (includes FULLSCREEN + COSMIC SHOP + EDIT BIRD SQUAD!)
        self.pause_buttons: list[Button] = [
            Button(pygame.Rect(cx - 140, 218, 280, 38), "RESUME  (Esc)", color=UI_GREEN, font_size=17, action="resume"),
            Button(pygame.Rect(cx - 140, 264, 280, 38), "FULLSCREEN  (F11)", color=(46, 122, 184), font_size=16, action="toggle_fullscreen"),
            Button(pygame.Rect(cx - 140, 310, 280, 38), "COSMIC SHOP", color=(224, 154, 28), font_size=17, action="open_shop"),
            Button(pygame.Rect(cx - 140, 356, 280, 38), "RESTART  (R)", color=(224, 122, 38), font_size=17, action="restart"),
            Button(pygame.Rect(cx - 140, 402, 280, 38), guide_lbl, color=UI_BLUE, font_size=16, action="guide"),
            Button(pygame.Rect(cx - 140, 448, 280, 38), "EDIT BIRD SQUAD", color=(144, 72, 208), font_size=16, action="pause_switch"),
            Button(pygame.Rect(cx - 140, 494, 280, 38), "MAIN MENU", color=(92, 102, 124), font_size=17, action="menu"),
        ]

        # Victory / Wave Clear buttons (includes SHOP button right alongside!)
        self.victory_buttons: list[Button] = [
            Button(pygame.Rect(cx - 246, 526, 236, 50), "NEXT LEVEL (N)", color=UI_GREEN, font_size=18, action="next"),
            Button(pygame.Rect(cx + 10, 526, 236, 50), "REPLAY  (R)", color=(224, 134, 38), font_size=18, action="restart"),
            Button(pygame.Rect(cx - 246, 586, 236, 42), "COSMIC SHOP", color=(222, 156, 26), font_size=16, action="open_shop"),
            Button(pygame.Rect(cx + 10, 586, 236, 42), "MAIN MENU", color=(88, 98, 120), font_size=16, action="menu"),
        ]

        # Game Over buttons
        self.gameover_buttons: list[Button] = [
            Button(pygame.Rect(cx - 215, 502, 205, 52), "TRY AGAIN (R)", color=UI_RED, font_size=19, action="restart"),
            Button(pygame.Rect(cx + 10, 502, 205, 52), "MAIN MENU", color=(88, 98, 120), font_size=19, action="menu"),
        ]

        # Guide pagination buttons
        self.guide_prev_btn = Button(pygame.Rect(cx - 390, 634, 130, 42), "< PREV", color=(76, 92, 126), font_size=16, action="guide_prev")
        self.guide_close_btn = Button(pygame.Rect(cx + 260, 634, 150, 42), "CLOSE (Esc)", color=UI_GREEN, font_size=17, action="close_guide")
        self.guide_next_btn = Button(pygame.Rect(cx + 115, 634, 130, 42), "NEXT >", color=(76, 92, 126), font_size=16, action="guide_next")

        # Cached strip-blitted HUD overlay (skips 64% empty middle rows + eliminates 4ms/frame HUD redraw!)
        self._hud_cache_surf: pygame.Surface | None = None
        self._hud_cache_key: tuple | None = None
        self._hud_cached_btns: list[Button] = []

    def draw_hud(
        self,
        surface: pygame.Surface,
        level: Level,
        mode: str,
        score: int,
        endless_total_score: int,
        endless_best_wave: int,
        remaining_pigs: int,
        remaining_birds: int,
        active_bird: Bird | None,
        bird_airborne: bool,
        cam_x: float,
        cam_max_x: float,
        anim_time: float,
        mouse_pos: tuple[int, int],
        sfx_muted: bool = False,
        pigs: list | None = None,
        gold: int = 0,
        emeralds: int = 0,
        potions: dict[str, int] | None = None,
        active_potions: set[str] | None = None,
        is_fullscreen: bool = False,
        combo_count: int = 0,
        combo_mult: float = 1.0,
        star_tasks: list[dict] | None = None,
        fps: float = 60.0,
        frame_ms: float = 16.6,
        graphics_quality: str = DEFAULT_GRAPHICS_QUALITY,
        hud_potion_page: int = 0,
    ) -> list[Button]:
        ab_key = (
            (
                active_bird.bird_key,
                bool(getattr(active_bird, "ability_used", False)),
                bool(getattr(active_bird, "spirit_dive", False)),
                bool(getattr(active_bird, "devil_union", False)),
                str(getattr(active_bird, "noelle_form", "")),
            )
            if active_bird is not None
            else None
        )
        boss_sig = tuple(
            (
                int(p.hp),
                int(p.hp_trail),
                int(p.boss_design_id),
                bool(p.is_boss),
                bool(getattr(p, "enraged", False)),
                bool(getattr(p, "shielded_by_pylon", False)),
            )
            for p in (pigs or ())
            if p.alive and (p.is_boss or p.is_miniboss)
        )
        pylon_shield_active = any(p.alive and getattr(p, "shielded_by_pylon", False) for p in (pigs or ()))
        tasks_sig = tuple(
            (bool(t.get("completed")), bool(t.get("failed")), str(t.get("progress", "")))
            for t in (star_tasks or ())
        )
        cam_l = (not bird_airborne) and (cam_x > 160)
        cam_r = (not bird_airborne) and (cam_x < cam_max_x - 160)
        hov_sig = tuple(i for i, b in enumerate(self._hud_cached_btns) if b.rect.collidepoint(mouse_pos))
        gcfg = get_graphics_cfg(graphics_quality)
        hud_hz = float(gcfg.get("hud_hz", 6.0 if IS_ANDROID else 10.0))
        t_tick = int(anim_time * hud_hz)
        fps_i = int(round(fps))
        hud_key = (
            level.number,
            mode,
            score,
            endless_total_score,
            endless_best_wave,
            remaining_pigs,
            remaining_birds,
            ab_key,
            bird_airborne,
            boss_sig,
            gold,
            emeralds,
            tuple(sorted(potions.items())) if potions else (),
            tuple(sorted(active_potions)) if active_potions else (),
            sfx_muted,
            is_fullscreen,
            cam_l,
            cam_r,
            hov_sig,
            combo_count,
            pylon_shield_active,
            tasks_sig,
            fps_i,
            graphics_quality,
            hud_potion_page,
            t_tick,
        )
        if self._hud_cache_surf is None:
            self._hud_cache_surf = fast_convert_alpha(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA))
        if self._hud_cache_key != hud_key:
            self._hud_cache_key = hud_key
            self._hud_cache_surf.fill((0, 0, 0, 0))
            self._hud_cached_btns = self._render_hud_uncached(
                self._hud_cache_surf,
                level,
                mode,
                score,
                endless_total_score,
                endless_best_wave,
                remaining_pigs,
                remaining_birds,
                active_bird,
                bird_airborne,
                cam_x,
                cam_max_x,
                anim_time,
                mouse_pos,
                sfx_muted=sfx_muted,
                pigs=pigs,
                gold=gold,
                emeralds=emeralds,
                potions=potions,
                active_potions=active_potions,
                is_fullscreen=is_fullscreen,
                combo_count=combo_count,
                combo_mult=combo_mult,
                star_tasks=star_tasks,
                fps=fps,
                frame_ms=frame_ms,
                graphics_quality=graphics_quality,
                hud_potion_page=hud_potion_page,
            )
        # Blit ONLY the occupied HUD strips (top band incl. Star Tasks panel, optional pan arrows, bottom potion/control strip)!
        surface.blit(self._hud_cache_surf, (0, 0), area=pygame.Rect(0, 0, SCREEN_WIDTH, 224))
        if cam_l:
            surface.blit(self._hud_cache_surf, (6, 326), area=pygame.Rect(6, 326, 174, 64))
        if cam_r:
            surface.blit(self._hud_cache_surf, (SCREEN_WIDTH - 180, 326), area=pygame.Rect(SCREEN_WIDTH - 180, 326, 174, 64))
        surface.blit(self._hud_cache_surf, (0, 626), area=pygame.Rect(0, 626, SCREEN_WIDTH, SCREEN_HEIGHT - 626))
        return self._hud_cached_btns

    def _render_hud_uncached(
        self,
        surface: pygame.Surface,
        level: Level,
        mode: str,
        score: int,
        endless_total_score: int,
        endless_best_wave: int,
        remaining_pigs: int,
        remaining_birds: int,
        active_bird: Bird | None,
        bird_airborne: bool,
        cam_x: float,
        cam_max_x: float,
        anim_time: float,
        mouse_pos: tuple[int, int],
        sfx_muted: bool = False,
        pigs: list | None = None,
        gold: int = 0,
        emeralds: int = 0,
        potions: dict[str, int] | None = None,
        active_potions: set[str] | None = None,
        is_fullscreen: bool = False,
        combo_count: int = 0,
        combo_mult: float = 1.0,
        star_tasks: list[dict] | None = None,
        fps: float = 60.0,
        frame_ms: float = 16.6,
        graphics_quality: str = DEFAULT_GRAPHICS_QUALITY,
        hud_potion_page: int = 0,
    ) -> list[Button]:
        active_btns: list[Button] = []

        # 1. Top-left Godly Forged Score / Stage / Armor Crest
        left_rect = pygame.Rect(14, 12, 348, 98)
        pwr_val = get_bird_damage_scale_for_level(level.number, level.durability_scale, is_endless=(mode == "endless"))
        l_bd = (255, 118, 92) if level.is_boss_level else ((255, 198, 72) if level.is_miniboss_level else ((196, 128, 255) if mode == "endless" else GOLD))
        _draw_golden_card(surface, left_rect, (28, 22, 46), (14, 11, 26), border_col=l_bd, hovered=False, anim_time=anim_time, radius=14, alpha=228)
        _draw_golden_corner_filigree(surface, left_rect, color=l_bd, size=10)

        if mode == "endless":
            if level.is_boss_level:
                hdr_s = f"W{level.number} BOSS #{level.boss_design_id + 1} • {level.boss_name[:14].upper()}"
                hdr_col = (255, 118, 96)
                sub_s = f"Total {endless_total_score + score:,} • Boss {int(level.boss_hp):,} HP"
                sub_col = (255, 212, 118)
            elif level.is_miniboss_level:
                hdr_s = f"W{level.number} MINI-BOSS • W#{level.wall_design_id} {level.wall_design_name[:12]}"
                hdr_col = (255, 192, 86)
                sub_s = f"Total {endless_total_score + score:,} • Armor {level.durability_scale:.2f}x"
                sub_col = (218, 232, 252)
            else:
                hdr_s = f"W{level.number} ({level.stories}F) • W#{level.wall_design_id} {level.wall_design_name[:14]}"
                hdr_col = (222, 162, 255)
                sub_s = f"Total {endless_total_score + score:,} • Armor {level.durability_scale:.2f}x"
                sub_col = (218, 232, 252)
            hdr_txt = render_outlined_text(hdr_s, get_font(12, bold=True), hdr_col, outline_width=1)
            surface.blit(hdr_txt, (left_rect.x + 12, left_rect.y + 9))
            score_txt = render_outlined_text(f"WAVE  {score:,}", get_font(20, bold=True), (255, 246, 214), outline_width=2)
            surface.blit(score_txt, (left_rect.x + 12, left_rect.y + 29))

            # Task-Based 3-Star Progress Gauge (NOT score points!)
            t_list = list(star_tasks or ())
            t_done = sum(1 for tr in t_list if tr.get("completed", False))
            bar_r = pygame.Rect(left_rect.x + 12, left_rect.y + 57, 206, 12)
            draw_animated_energy_bar(
                surface,
                bar_r,
                t_done / 3.0,
                fill_top=(238, 178, 255),
                fill_bot=(148, 62, 224),
                border_col=(218, 152, 255),
                anim_time=anim_time,
                segments=3,
                radius=6,
            )
            for si in range(3):
                mx = bar_r.x + int(bar_r.w * ((si + 1) / 3.0)) - 10
                earned_s = (si < len(t_list) and bool(t_list[si].get("completed", False)))
                sc_s = (1.0 + 0.14 * math.sin(anim_time * 5.0 + si)) if earned_s else 1.0
                draw_star(surface, mx, bar_r.centery, 7.2, filled=earned_s, scale=sc_s)

            wave_sub = get_font(11, bold=True).render(sub_s, True, sub_col)
            surface.blit(wave_sub, (left_rect.x + 12, left_rect.y + 77))
        else:
            if mode == "boss_raid":
                hdr_s = f"BOSS RAID LV.{level.number} • BOSS #{level.boss_design_id + 1}/100"
                hdr_col = (255, 92, 108)
            elif level.is_boss_level:
                hdr_s = f"LVL {level.number}/{CAMPAIGN_LEVEL_COUNT} • COLOSSAL BOSS RAID"
                hdr_col = (255, 116, 90)
            elif level.is_miniboss_level:
                hdr_s = f"LVL {level.number}/{CAMPAIGN_LEVEL_COUNT} • MINI-BOSS + CHEST"
                hdr_col = (255, 198, 82)
            else:
                hdr_s = f"LVL {level.number}/{CAMPAIGN_LEVEL_COUNT} ({level.stories}F) • W#{level.wall_design_id} {level.wall_design_name[:12]}"
                hdr_col = GOLD
            lvl_txt = render_outlined_text(hdr_s, get_font(12, bold=True), hdr_col, outline_width=1)
            surface.blit(lvl_txt, (left_rect.x + 12, left_rect.y + 9))
            score_txt = render_outlined_text(f"SCORE  {score:,}", get_font(21, bold=True), (255, 248, 224), outline_width=2)
            surface.blit(score_txt, (left_rect.x + 12, left_rect.y + 29))

            # Task-Based 3-Star Progress Gauge (NOT score points!)
            t_list = list(star_tasks or ())
            t_done = sum(1 for tr in t_list if tr.get("completed", False))
            bar_r = pygame.Rect(left_rect.x + 12, left_rect.y + 58, 206, 12)
            draw_animated_energy_bar(
                surface,
                bar_r,
                t_done / 3.0,
                fill_top=(255, 232, 98),
                fill_bot=(218, 138, 18),
                border_col=GOLD,
                anim_time=anim_time,
                segments=3,
                radius=6,
            )
            for si in range(3):
                mx = bar_r.x + int(bar_r.w * ((si + 1) / 3.0)) - 10
                earned_s = (si < len(t_list) and bool(t_list[si].get("completed", False)))
                sc_s = (1.0 + 0.14 * math.sin(anim_time * 5.0 + si)) if earned_s else 1.0
                draw_star(surface, mx, bar_r.centery, 7.2, filled=earned_s, scale=sc_s)

            if mode == "boss_raid":
                c_sub = f"BOSS ONLY • Armor {level.durability_scale:.2f}x • +100E +5kG"
                c_col = (255, 198, 128)
            elif level.is_boss_level:
                c_sub = f"BOSS: {level.boss_name} + Escorts!"
                c_col = (255, 212, 132)
            else:
                c_sub = f"Armor {level.durability_scale:.2f}x > Bird Pwr {pwr_val:.2f}x"
                c_col = (194, 222, 250)
            surface.blit(get_font(11, bold=True).render(c_sub, True, c_col), (left_rect.x + 12, left_rect.y + 77))

        # Divider + live Foes/Birds counters inside left crest
        pygame.draw.line(surface, (142, 108, 42), (left_rect.x + 234, left_rect.y + 26), (left_rect.x + 234, left_rect.bottom - 14), 1)
        pig_lbl = render_outlined_text(
            f"Foes: {remaining_pigs}" if level.is_boss_level else f"Pigs: {remaining_pigs}",
            get_font(14, bold=True),
            (255, 138, 102) if level.is_boss_level else (152, 248, 118),
            outline_width=1,
        )
        bird_lbl = render_outlined_text(f"Birds: {remaining_birds}", get_font(14, bold=True), (255, 216, 112), outline_width=1)
        surface.blit(pig_lbl, (left_rect.x + 244, left_rect.y + 32))
        surface.blit(bird_lbl, (left_rect.x + 244, left_rect.y + 60))

        # 2. Top-Center Godly Active Bird Command Crest (with rotating celestial halo!)
        if active_bird is not None:
            card_rect = pygame.Rect(374, 12, 574, 98)
            is_jjk = active_bird.bird_key in ("gojo", "sukuna")
            is_bc = active_bird.bird_key in ("yami", "yuno", "asta", "noelle")
            is_yami_du = active_bird.bird_key == "yami" and getattr(active_bird, "devil_union", False)
            is_yuno_sd = active_bird.bird_key == "yuno" and getattr(active_bird, "spirit_dive", False)
            is_asta_du = active_bird.bird_key == "asta" and getattr(active_bird, "devil_union", False)
            noelle_form = getattr(active_bird, "noelle_form", "normal") if active_bird.bird_key == "noelle" else "normal"
            halo_col = GOLD if (is_yami_du or is_bc or is_jjk) else active_bird.primary_color

            _draw_golden_card(surface, card_rect, (28, 22, 46), (14, 11, 26), border_col=halo_col, hovered=False, anim_time=anim_time, radius=14, alpha=228)
            _draw_golden_corner_filigree(surface, card_rect, color=GOLD, size=9)

            badge_cx, badge_cy = card_rect.x + 46, card_rect.centery
            draw_rotating_halo(surface, badge_cx, badge_cy, 34, color=halo_col, anim_time=anim_time, spokes=10, speed=1.05)
            pygame.draw.circle(surface, (18, 16, 34), (badge_cx, badge_cy), 30)
            pygame.draw.circle(surface, halo_col, (badge_cx, badge_cy), 30, 2)
            hud_icon_r = 14.5 if is_yami_du else min(20.0, active_bird.base_radius * 0.88)
            draw_bird_artwork(
                surface,
                active_bird.bird_key,
                badge_cx,
                badge_cy + int(math.sin(anim_time * 4.5) * 1.8),
                hud_icon_r,
                state={
                    "wing_flap": math.sin(anim_time * 5.0) * 10.0,
                    "spirit_dive": is_yuno_sd,
                    "devil_union": is_asta_du or is_yami_du,
                    "noelle_form": noelle_form,
                    "dark_magic": active_bird.bird_key == "yami",
                    "anim_t": anim_time,
                },
            )
            if is_jjk:
                t_col = (148, 242, 255) if active_bird.bird_key == "gojo" else (255, 112, 124)
                t_surf = render_outlined_text(active_bird.name.upper(), get_font(18, bold=True), t_col, outline_width=2)
                surface.blit(t_surf, (card_rect.x + 90, card_rect.y + 10))
                collab_c = (212, 152, 255) if active_bird.bird_key == "gojo" else (255, 168, 72)
                str_txt = get_font(12, bold=True).render("Cosmic Bird X Jujutsu Kaisen", True, collab_c)
            elif is_bc:
                if active_bird.bird_key == "yuno":
                    disp_ttl = "SPIRIT DIVE YUNO" if is_yuno_sd else active_bird.name.upper()
                    t_surf = render_outlined_text(disp_ttl, get_font(18, bold=True), (112, 255, 178), outline_width=2)
                elif active_bird.bird_key == "asta":
                    disp_ttl = "DEVIL UNION ASTA" if is_asta_du else active_bird.name.upper()
                    t_surf = render_outlined_text(disp_ttl, get_font(18, bold=True), (255, 68, 86), outline_width=2)
                elif active_bird.bird_key == "yami":
                    disp_ttl = "DEVIL UNION YAMI" if is_yami_du else active_bird.name.upper()
                    yc = (255, 224, 96) if is_yami_du else (208, 138, 255)
                    t_surf = render_outlined_text(disp_ttl, get_font(18, bold=True), yc, outline_width=2)
                elif active_bird.bird_key == "noelle":
                    disp_ttl = {
                        "normal": "NOELLE SILVA",
                        "valkyrie": "WATER VALKYRIE NOELLE",
                        "undine": "SPIRIT DIVE: UNDINE",
                        "leviathan": "SPIRIT DIVE: LEVIATHAN",
                    }.get(noelle_form, "NOELLE SILVA")
                    nc = (255, 218, 86) if noelle_form == "leviathan" else ((84, 252, 244) if noelle_form == "undine" else (96, 226, 255))
                    t_surf = render_outlined_text(disp_ttl, get_font(17, bold=True), nc, outline_width=2)
                else:
                    t_surf = render_outlined_text(active_bird.name.upper(), get_font(18, bold=True), (208, 138, 255), outline_width=2)
                surface.blit(t_surf, (card_rect.x + 90, card_rect.y + 10))
                str_txt = get_font(11, bold=True).render("Cosmic Bird X Black Clover", True, GOLD)
            else:
                title = f"{active_bird.name.upper()}  ({active_bird.classification})"
                t_surf = render_outlined_text(title, get_font(18, bold=True), WHITE, outline_width=2)
                surface.blit(t_surf, (card_rect.x + 90, card_rect.y + 10))
                str_txt = get_font(12, bold=True).render(f"Strength: {active_bird.strength_hint}", True, (186, 226, 255))
            # Crisp Color-Coded Bird Tier + Point Cost Pill cleanly aligned at top-right of Active Bird Card!
            t_pill_r = draw_tier_pill(surface, card_rect.right - 10, card_rect.y + 10, active_bird.bird_key, align_right=True, font_size=10)
            title_end_x = card_rect.x + 90 + t_surf.get_width() + 10
            if title_end_x + str_txt.get_width() <= t_pill_r.left - 8:
                surface.blit(str_txt, (t_pill_r.left - 8 - str_txt.get_width(), card_rect.y + 13))

            if active_bird.bird_key == "yami":
                ab_line = (
                    "Dark-Light Magic (2 Cards): Final Equinox (2 Gigantic Slashes) • Death Thrust (Double Blowout)!"
                    if is_yami_du
                    else "Dark Magic (2 Cards): Equinox • Black Moon (5s) | Click Yami -> DEVIL UNION: ADRAMELECH!"
                )
            elif active_bird.bird_key == "yuno":
                ab_line = (
                    "Ability (Spirit Dive): 4 Cards — Euros (3 Arrows) • Zypher (Sword) • Boreas (Axe) • Storm!"
                    if is_yuno_sd
                    else "Ability (Wind Magic): Swift White Bow! Click Yuno on Slingshot for SPIRIT DIVE (4 Cards)!"
                )
            elif active_bird.bird_key == "asta":
                ab_line = (
                    "Ability (Devil Union): 3 Cards — Infinite Slash Equinox • Black Meteor • Black Hurricane!"
                    if is_asta_du
                    else "Ability (Anti-Magic): Demon Slayer Sword! Click Asta on Slingshot for DEVIL UNION (3 Cards)!"
                )
            elif active_bird.bird_key == "noelle":
                ab_line = {
                    "valkyrie": "Water Valkyrie (2 Cards): Water Lancer (Piercing Lance) • Sea Dragon's Roar (Water Dragon)!",
                    "undine": "Spirit Dive Undine (2 Cards): Water Tsunami (Giant Wave) • Water Bubbles (3s Sky Pop Fall)!",
                    "leviathan": "Spirit Dive Leviathan (2 Cards): Water Dragon Dance (4s Loop) • Ultimate Leviathan (10s Blitz)!",
                }.get(
                    noelle_form,
                    "Water Magic: Click Noelle on Slingshot to choose 3 Forms (Valkyrie • Undine • Leviathan)!",
                )
            else:
                ab_line = f"Ability ({active_bird.ability_name}): {active_bird.ability_hint}"
            max_ab_w = card_rect.w - 102
            ab_txt = get_font(13, bold=False).render(ab_line, True, (240, 242, 248))
            if ab_txt.get_width() > max_ab_w:
                ab_txt = get_font(12, bold=False).render(ab_line, True, (240, 242, 248))
            if ab_txt.get_width() > max_ab_w:
                ab_txt = get_font(11, bold=False).render(ab_line, True, (240, 242, 248))
            surface.blit(ab_txt, (card_rect.x + 90, card_rect.y + 42))

            if bird_airborne and active_bird.can_activate_ability():
                pill = pygame.Rect(card_rect.x + 90, card_rect.y + 66, 304, 24)
                _draw_golden_card(surface, pill, (255, 224, 78), (218, 128, 16), border_col=WHITE, hovered=False, anim_time=anim_time * 1.5, shine=True, radius=8)
                p_txt = get_font(12, bold=True).render("PRESS [SPACE] OR CLICK TO ACTIVATE!", True, (24, 16, 6))
                surface.blit(p_txt, p_txt.get_rect(center=pill.center))
            elif bird_airborne and active_bird.ability_used:
                used_txt = get_font(13, bold=True).render("Ability triggered!", True, (148, 242, 162))
                surface.blit(used_txt, (card_rect.x + 90, card_rect.y + 70))
            elif (not bird_airborne) and active_bird.bird_key == "yami" and not is_yami_du:
                elx_q = int((potions or {}).get("union_elixir", 0))
                yd_rect = pygame.Rect(card_rect.x + 90, card_rect.y + 65, 446, 25)
                if elx_q > 0:
                    _draw_golden_card(surface, yd_rect, (158, 56, 232), (82, 22, 138), border_col=GOLD, hovered=yd_rect.collidepoint(mouse_pos), anim_time=anim_time * 1.4, shine=True, radius=8)
                    p_txt = get_font(11, bold=True).render(f"CLICK YAMI -> DEVIL UNION: ADRAMELECH! (Elixir x{elx_q})", True, (255, 246, 196))
                else:
                    _draw_golden_card(surface, yd_rect, (96, 36, 52), (52, 18, 28), border_col=(255, 112, 118), hovered=yd_rect.collidepoint(mouse_pos), anim_time=anim_time, shine=False, radius=8)
                    p_txt = get_font(11, bold=True).render("LOCKED: NEED SPIRIT-DEVIL ELIXIR FOR DEVIL UNION (SHOP 450G)", True, (255, 198, 198))
                surface.blit(p_txt, p_txt.get_rect(center=yd_rect.center))
                active_btns.append(Button(yd_rect, "", action="yami_devil_union"))
            elif (not bird_airborne) and is_yami_du:
                yd_txt = get_font(12, bold=True).render("DEVIL UNION: ADRAMELECH ACTIVE! Launch for Dark-Light Magic (2 Cards)!", True, (255, 228, 108))
                surface.blit(yd_txt, (card_rect.x + 90, card_rect.y + 70))
            elif (not bird_airborne) and active_bird.bird_key == "yuno" and not is_yuno_sd:
                elx_q = int((potions or {}).get("union_elixir", 0))
                sd_rect = pygame.Rect(card_rect.x + 90, card_rect.y + 65, 434, 25)
                if elx_q > 0:
                    _draw_golden_card(surface, sd_rect, (48, 214, 132), (18, 128, 74), border_col=GOLD, hovered=sd_rect.collidepoint(mouse_pos), anim_time=anim_time * 1.4, shine=True, radius=8)
                    p_txt = get_font(11, bold=True).render(f"CLICK YUNO -> SPIRIT DIVE! (Uses 1 Elixir • Owned: x{elx_q})", True, (10, 26, 16))
                else:
                    _draw_golden_card(surface, sd_rect, (96, 36, 52), (52, 18, 28), border_col=(255, 112, 118), hovered=sd_rect.collidepoint(mouse_pos), anim_time=anim_time, shine=False, radius=8)
                    p_txt = get_font(11, bold=True).render("LOCKED: NEED SPIRIT-DEVIL ELIXIR FOR SPIRIT DIVE (SHOP 450G)", True, (255, 198, 198))
                surface.blit(p_txt, p_txt.get_rect(center=sd_rect.center))
                active_btns.append(Button(sd_rect, "", action="yuno_spirit_dive"))
            elif (not bird_airborne) and is_yuno_sd:
                sd_txt = get_font(12, bold=True).render("SPIRIT DIVE ACTIVE! Pull & launch for 4-Card Spirit Selection!", True, (118, 255, 188))
                surface.blit(sd_txt, (card_rect.x + 90, card_rect.y + 70))
            elif (not bird_airborne) and active_bird.bird_key == "asta" and not is_asta_du:
                elx_q = int((potions or {}).get("union_elixir", 0))
                du_rect = pygame.Rect(card_rect.x + 90, card_rect.y + 65, 434, 25)
                if elx_q > 0:
                    _draw_golden_card(surface, du_rect, (226, 38, 56), (124, 14, 28), border_col=GOLD, hovered=du_rect.collidepoint(mouse_pos), anim_time=anim_time * 1.4, shine=True, radius=8)
                    p_txt = get_font(11, bold=True).render(f"CLICK ASTA -> DEVIL UNION! (Uses 1 Elixir • Owned: x{elx_q})", True, WHITE)
                else:
                    _draw_golden_card(surface, du_rect, (96, 36, 52), (52, 18, 28), border_col=(255, 112, 118), hovered=du_rect.collidepoint(mouse_pos), anim_time=anim_time, shine=False, radius=8)
                    p_txt = get_font(11, bold=True).render("LOCKED: NEED SPIRIT-DEVIL ELIXIR FOR DEVIL UNION (SHOP 450G)", True, (255, 198, 198))
                surface.blit(p_txt, p_txt.get_rect(center=du_rect.center))
                active_btns.append(Button(du_rect, "", action="asta_devil_union"))
            elif (not bird_airborne) and is_asta_du:
                du_txt = get_font(12, bold=True).render("DEVIL UNION ACTIVE! Pull & launch for 3-Card Anti-Magic Selection!", True, (255, 92, 108))
                surface.blit(du_txt, (card_rect.x + 90, card_rect.y + 70))
            elif (not bird_airborne) and active_bird.bird_key == "noelle":
                elx_q = int((potions or {}).get("union_elixir", 0))
                paid = bool(getattr(active_bird, "elixir_paid", False))
                n_rect = pygame.Rect(card_rect.x + 90, card_rect.y + 65, 446, 25)
                if noelle_form == "normal":
                    if elx_q > 0 or paid:
                        nt_c, nb_c = (48, 188, 248), (18, 96, 178)
                        n_lbl, n_tc = f"CLICK NOELLE -> 3 TRANSFORM CARDS! (Elixir x{elx_q})", WHITE
                    else:
                        nt_c, nb_c = (96, 36, 52), (52, 18, 28)
                        n_lbl, n_tc = "LOCKED: NEED SPIRIT-DEVIL ELIXIR TO SPIRIT DIVE (SHOP 450G)", (255, 198, 198)
                elif noelle_form == "valkyrie":
                    nt_c, nb_c = (52, 162, 238), (22, 84, 164)
                    n_lbl, n_tc = "VALKYRIE ARMOR ACTIVE! Launch for 2 Cards (Click to Switch)", WHITE
                elif noelle_form == "undine":
                    nt_c, nb_c = (36, 206, 208), (14, 118, 134)
                    n_lbl, n_tc = "SPIRIT DIVE UNDINE ACTIVE! Launch for 2 Cards (Click to Switch)", (10, 26, 36)
                else:
                    nt_c, nb_c = (42, 108, 224), (18, 46, 128)
                    n_lbl, n_tc = "SPIRIT DIVE LEVIATHAN ACTIVE! Launch for 2 Cards (Click to Switch)", (255, 232, 128)
                _draw_golden_card(surface, n_rect, nt_c, nb_c, border_col=GOLD if (elx_q > 0 or paid or noelle_form != "normal") else (255, 112, 118), hovered=n_rect.collidepoint(mouse_pos), anim_time=anim_time * 1.4, shine=(elx_q > 0 or paid or noelle_form != "normal"), radius=8)
                p_txt = get_font(11, bold=True).render(n_lbl, True, n_tc)
                surface.blit(p_txt, p_txt.get_rect(center=n_rect.center))
                active_btns.append(Button(n_rect, "", action="noelle_open_picker"))
            else:
                ready_txt = get_font(12, bold=False).render("Pull slingshot to aim — press [SPACE] or Left-Click mid-air for ability!", True, (206, 214, 232))
                surface.blit(ready_txt, (card_rect.x + 90, card_rect.y + 70))

        self.mute_btn.label = "MUTE" if sfx_muted else "SFX"
        self.mute_btn.color = (166, 66, 68) if sfx_muted else (46, 152, 108)
        for btn in self.hud_buttons:
            btn.draw(surface, mouse_pos, anim_time=anim_time)
            active_btns.append(btn)

        # Compact Live Forged-Gold Currency Wallet + Fullscreen Toggle + Radiant Shop Pill right beneath top-right HUD buttons!
        wal_r = pygame.Rect(SCREEN_WIDTH - 320, 62, 168, 34)
        _draw_golden_card(surface, wal_r, (32, 26, 44), (16, 12, 26), border_col=(214, 166, 48), hovered=False, anim_time=anim_time, radius=10, alpha=232)
        draw_gold_coin(surface, wal_r.x + 15, wal_r.centery, radius=7.5, anim_time=anim_time)
        gt = render_outlined_text(f"{gold:,}", get_font(12, bold=True), GOLD, outline_width=1)
        surface.blit(gt, (wal_r.x + 26, wal_r.centery - gt.get_height() // 2))
        pygame.draw.line(surface, (118, 96, 48), (wal_r.x + 92, wal_r.y + 6), (wal_r.x + 92, wal_r.bottom - 6), 1)
        draw_emerald_gem(surface, wal_r.x + 105, wal_r.centery, radius=7.5, anim_time=anim_time)
        et = render_outlined_text(f"{emeralds:,}", get_font(12, bold=True), (96, 255, 174), outline_width=1)
        surface.blit(et, (wal_r.x + 117, wal_r.centery - et.get_height() // 2))
        qfs = Button(
            pygame.Rect(SCREEN_WIDTH - 146, 62, 64, 34),
            "WIN" if is_fullscreen else "FULL",
            color=(46, 122, 184) if is_fullscreen else (64, 80, 122),
            font_size=12,
            action="toggle_fullscreen",
        )
        qfs.draw(surface, mouse_pos, anim_time=anim_time)
        active_btns.append(qfs)
        qshop = Button(pygame.Rect(SCREEN_WIDTH - 76, 62, 62, 34), "Shop", color=(226, 156, 24), font_size=13, action="open_shop", shine=True)
        qshop.draw(surface, mouse_pos, anim_time=anim_time)
        active_btns.append(qshop)

        # 2b. Battlefield Challenge #X/50 Badge (cleanly beneath top-left crest, clear of Boss Warbar!)
        mod_name = str(getattr(level, "modifier_name", "") or "")
        if mod_name:
            mod_id = int(getattr(level, "modifier_id", 0) or 0)
            mod_col = getattr(level, "modifier_color", (255, 204, 86))
            mod_desc = str(getattr(level, "modifier_desc", "") or "")
            pylon_live = any(p.alive and getattr(p, "shielded_by_pylon", False) for p in (pigs or ()))
            mcfg_l = getattr(level, "modifier_cfg", None) or {}
            if int(mcfg_l.get("shield_pylons", 0)) > 0 and not pylon_live:
                mod_line = f"CH#{mod_id}/50 • PYLON SHATTERED! Shield Broken!"
                mod_col = (128, 255, 178)
            else:
                tag_id = f"CH#{mod_id}/50 " if mod_id > 0 else ""
                mod_line = f"{tag_id}{mod_name} • {mod_desc}" if mod_desc else f"{tag_id}{mod_name}"
            mod_r = pygame.Rect(14, 114, 314, 26)
            _draw_golden_card(
                surface,
                mod_r,
                (30, 22, 46),
                (16, 12, 28),
                border_col=mod_col,
                hovered=False,
                anim_time=anim_time * 1.2,
                radius=8,
                alpha=234,
            )
            pygame.draw.circle(surface, mod_col, (mod_r.x + 12, mod_r.centery), 4)
            m_s = render_outlined_text(mod_line, get_font(10, bold=True), mod_col, outline_width=1)
            if m_s.get_width() > mod_r.w - 24:
                m_s = render_outlined_text(mod_line, get_font(9, bold=True), mod_col, outline_width=1)
            if m_s.get_width() > mod_r.w - 24:
                short_m = f"CH#{mod_id}/50 • {mod_name}" if mod_id > 0 else mod_name
                m_s = render_outlined_text(short_m, get_font(10, bold=True), mod_col, outline_width=1)
            surface.blit(m_s, (mod_r.x + 22, mod_r.centery - m_s.get_height() // 2))

        # 2b-ii. Live 3-Star Tasks Checklist Panel (cleanly at x=14..328, y=144..220 — ZERO overlap with Boss Warbar x=349+!)
        if star_tasks:
            tr_box = pygame.Rect(14, 144, 314, 74)
            _draw_golden_card(
                surface,
                tr_box,
                (24, 20, 42),
                (13, 10, 24),
                border_col=(186, 146, 56),
                hovered=False,
                anim_time=anim_time,
                radius=10,
                alpha=226,
            )
            for ti, t_item in enumerate(star_tasks[:3]):
                ry = tr_box.y + 6 + ti * 22
                is_done = bool(t_item.get("completed", False))
                is_fail = bool(t_item.get("failed", False))
                draw_star(surface, tr_box.x + 14, ry + 9, 6.8, filled=is_done, scale=1.05 if is_done else 0.95)
                t_col = (146, 255, 168) if is_done else ((226, 118, 128) if is_fail else (232, 238, 250))
                lbl = str(t_item.get("short") or t_item.get("title") or "")
                prog = str(t_item.get("progress", ""))
                p_col = (118, 255, 158) if is_done else ((255, 112, 122) if is_fail else GOLD)
                p_s = get_font(10, bold=True).render(prog, True, p_col)
                surface.blit(p_s, (tr_box.right - 10 - p_s.get_width(), ry + 3))
                max_lw = tr_box.w - 36 - p_s.get_width() - 8
                l_s = get_font(11, bold=is_done).render(lbl, True, t_col)
                if l_s.get_width() > max_lw:
                    l_s = get_font(10, bold=is_done).render(lbl, True, t_col)
                surface.blit(l_s, (tr_box.x + 26, ry + 2))

        # 2c. Live Destruction COMBO Streak Pill (cleanly beneath top-right wallet, clear of Boss Warbar!)
        if combo_count >= 2:
            if combo_count >= 6:
                c_top, c_bot, c_bd, c_tag = (232, 34, 96), (118, 12, 58), (255, 232, 92), "COSMIC GOD!"
            elif combo_count >= 4:
                c_top, c_bot, c_bd, c_tag = (242, 92, 28), (138, 28, 14), (255, 218, 86), "CATACLYSM!"
            elif combo_count >= 3:
                c_top, c_bot, c_bd, c_tag = (218, 134, 24), (124, 58, 10), (255, 236, 132), "RAMPAGE!"
            else:
                c_top, c_bot, c_bd, c_tag = (68, 146, 238), (28, 72, 148), (156, 236, 255), "COMBO!"
            cmb_r = pygame.Rect(SCREEN_WIDTH - 244, 102, 230, 30)
            _draw_golden_card(
                surface,
                cmb_r,
                c_top,
                c_bot,
                border_col=c_bd,
                hovered=False,
                anim_time=anim_time * 2.2,
                shine=True,
                radius=10,
                alpha=242,
            )
            pct_b = int(round((combo_mult - 1.0) * 100.0))
            cmb_txt = render_outlined_text(f"{combo_count}x {c_tag} (+{pct_b}%)", get_font(12, bold=True), WHITE, outline_width=1)
            surface.blit(cmb_txt, cmb_txt.get_rect(center=cmb_r.center))

        if not bird_airborne:
            if cam_x > 160:
                self.pan_left_btn.draw(surface, mouse_pos, anim_time=anim_time)
                active_btns.append(self.pan_left_btn)
            if cam_x < cam_max_x - 160:
                self.pan_right_btn.draw(surface, mouse_pos, anim_time=anim_time)
                active_btns.append(self.pan_right_btn)

        # 3. EPIC GODLY TOP-CENTER BOSS / MINI-BOSS WARBAR (with golden wing endcaps & flowing sheen!)
        if pigs:
            featured_boss = None
            for p_ent in pigs:
                if getattr(p_ent, "alive", False) and getattr(p_ent, "is_boss", False):
                    featured_boss = p_ent
                    break
            if featured_boss is None:
                for p_ent in pigs:
                    if getattr(p_ent, "alive", False) and getattr(p_ent, "is_miniboss", False):
                        featured_boss = p_ent
                        break
            if featured_boss is not None:
                is_colossal = bool(getattr(featured_boss, "is_boss", False))
                is_enraged = bool(getattr(featured_boss, "enraged", False))
                is_shielded = bool(getattr(featured_boss, "shielded_by_pylon", False))
                b_did = int(getattr(featured_boss, "boss_design_id", 0))
                bcfg = get_boss_design(b_did)
                b_w = 582 if is_colossal else 476
                b_h = 56 if is_colossal else 46
                b_rect = pygame.Rect(SCREEN_WIDTH // 2 - b_w // 2, 118, b_w, b_h)
                e_aura = tuple(bcfg.get("enrage_aura", (255, 52, 68)))
                e_core = tuple(bcfg.get("enrage_core", (255, 206, 86)))
                bd_c = e_aura if is_enraged else (bcfg["aura_color"] if is_colossal else (255, 192, 62))

                # Sculpted golden battle-wing endcaps flanking the Boss Health Bar!
                for sd in (-1, 1):
                    wx = b_rect.left if sd < 0 else b_rect.right
                    w_pts = [(wx, b_rect.y + 8), (wx + sd * 24, b_rect.centery - 6), (wx + sd * 14, b_rect.centery + 8), (wx, b_rect.bottom - 8)]
                    pygame.draw.polygon(surface, e_core if is_enraged else (GOLD if is_colossal else (224, 158, 42)), w_pts)
                    pygame.draw.polygon(surface, (68, 36, 8), w_pts, 1)

                _draw_golden_card(
                    surface,
                    b_rect,
                    (66, 12, 22) if is_enraged else ((46, 14, 24) if is_colossal else (36, 22, 52)),
                    (32, 6, 14) if is_enraged else ((22, 8, 16) if is_colossal else (18, 12, 32)),
                    border_col=bd_c,
                    hovered=False,
                    anim_time=anim_time * (1.8 if is_enraged else 1.0),
                    radius=13,
                    alpha=240,
                )

                # Boss live portrait medallion with rotating war halo!
                med_x = b_rect.x + 30
                med_y = b_rect.centery
                draw_rotating_halo(surface, med_x, med_y, 23 if is_colossal else 19, color=bd_c, anim_time=anim_time, spokes=8, speed=2.2 if is_enraged else 1.35)
                pygame.draw.circle(surface, (16, 8, 16), (med_x, med_y), 21 if is_colossal else 17)
                pygame.draw.circle(surface, e_core if is_enraged else GOLD, (med_x, med_y), 21 if is_colossal else 17, 2)
                draw_boss_pig_artwork(
                    surface,
                    med_x,
                    med_y + 1,
                    14.5 if is_colossal else 12.0,
                    boss_design_id=b_did,
                    is_miniboss=(not is_colossal),
                    anim_phase=anim_time * (2.2 if is_enraged else 1.4),
                    enraged=is_enraged,
                )

                b_name = getattr(featured_boss, "display_name", bcfg["name"])
                e_form = str(bcfg.get("enrage_form_name", "AWAKENED"))
                cur_hp = max(0.0, float(getattr(featured_boss, "hp", 0.0)))
                max_hp = max(1.0, float(getattr(featured_boss, "max_hp", 1.0)))
                trail_hp = max(cur_hp, float(getattr(featured_boss, "hp_trail", cur_hp)))
                ratio = max(0.0, min(1.0, cur_hp / max_hp))
                tr_ratio = max(ratio, min(1.0, trail_hp / max_hp))

                tag_sfx = f" • {e_form}!" if is_enraged else (" [SHIELDED]" if is_shielded else "")
                lbl_str = f"BOSS #{b_did + 1}/100 • {b_name.upper()}{tag_sfx}" if is_colossal else f"MINI-BOSS #{b_did + 1} • {b_name.upper()}{tag_sfx}"
                lbl_col = e_core if is_enraged else (GOLD if is_colossal else (255, 218, 122))
                lbl_s = render_outlined_text(lbl_str, get_font(12 if is_colossal else 11, bold=True), lbl_col, outline_width=1)
                if lbl_s.get_width() > b_rect.w - 235:
                    lbl_s = render_outlined_text(lbl_str, get_font(10, bold=True), lbl_col, outline_width=1)
                surface.blit(lbl_s, (b_rect.x + 60, b_rect.y + 6))

                hp_txt = render_outlined_text(
                    f"{int(math.ceil(cur_hp)):,} / {int(max_hp):,} HP  ({int(ratio * 100)}%)",
                    get_font(12, bold=True),
                    WHITE,
                    outline_width=1,
                )
                surface.blit(hp_txt, (b_rect.right - 12 - hp_txt.get_width(), b_rect.y + 6))

                hp_r = pygame.Rect(b_rect.x + 60, b_rect.y + (29 if is_colossal else 25), b_rect.w - 72, 18 if is_colossal else 14)
                if is_enraged or ratio < 0.25:
                    pr = 0.5 + 0.5 * math.sin(anim_time * 12.0)
                    ft_c = (255, int(68 + 64 * pr), int(52 + 42 * pr))
                    fb_c = (182, 14, 24)
                elif is_colossal:
                    ft_c, fb_c = (255, 76, 86), (176, 18, 34)
                else:
                    ft_c, fb_c = (255, 178, 56), (206, 92, 16)
                draw_animated_energy_bar(
                    surface,
                    hp_r,
                    ratio,
                    fill_top=ft_c,
                    fill_bot=fb_c,
                    border_col=(255, 86, 86) if is_enraged else (GOLD if is_colossal else bd_c),
                    anim_time=anim_time * (1.8 if is_enraged else 1.25),
                    trail_ratio=tr_ratio,
                    segments=4,
                    radius=6,
                )

        # 3.9 LIVE FPS COUNTER & 4-TIER GRAPHICS SELECTOR (Bottom-left underground strip x=14..294, y=641..683!)
        fps_i = max(0, int(round(fps)))
        fps_col = (96, 255, 168) if fps_i >= 52 else ((255, 214, 78) if fps_i >= 35 else (255, 96, 108))
        fps_r = pygame.Rect(14, SCREEN_HEIGHT - 79, 122, 42)
        _draw_golden_card(surface, fps_r, (20, 26, 42), (12, 16, 28), border_col=fps_col, hovered=False, anim_time=anim_time, radius=10, alpha=232)
        pygame.draw.circle(surface, fps_col, (fps_r.x + 14, fps_r.y + 15), 4)
        f_main = render_outlined_text(f"{fps_i} FPS", get_font(14, bold=True), fps_col, outline_width=1)
        surface.blit(f_main, (fps_r.x + 24, fps_r.y + 4))
        f_sub = get_font(10, bold=True).render(f"FRAME  {frame_ms:.1f}ms", True, (186, 206, 232))
        surface.blit(f_sub, (fps_r.x + 12, fps_r.y + 24))

        gcfg = get_graphics_cfg(graphics_quality)
        g_col = gcfg["color"]
        gfx_r = pygame.Rect(142, SCREEN_HEIGHT - 79, 152, 42)
        g_hov = gfx_r.collidepoint(mouse_pos)
        dr_g = _draw_golden_card(
            surface,
            gfx_r,
            (34, 28, 54),
            (18, 14, 34),
            border_col=WHITE if g_hov else g_col,
            hovered=g_hov,
            anim_time=anim_time,
            shine=g_hov,
            radius=10,
            alpha=236,
        )
        g_hdr = get_font(9, bold=True).render("GRAPHICS (TAP)", True, (188, 204, 232))
        surface.blit(g_hdr, (dr_g.x + 11, dr_g.y + 4))
        g_val = render_outlined_text(gcfg["label"], get_font(13, bold=True), g_col, outline_width=1)
        surface.blit(g_val, (dr_g.x + 11, dr_g.y + 18))
        # Mini 4-bar signal indicator for LOW / MED / HIGH / ULTRA
        q_idx = GRAPHICS_QUALITIES.index(graphics_quality) if graphics_quality in GRAPHICS_QUALITIES else 2
        for bi in range(4):
            bh = 6 + bi * 4
            bx = dr_g.right - 34 + bi * 7
            by = dr_g.bottom - 8 - bh
            bcol = g_col if bi <= q_idx else (56, 62, 82)
            pygame.draw.rect(surface, bcol, (bx, by, 5, bh), border_radius=2)
        active_btns.append(Button(gfx_r, "", action="cycle_graphics"))

        # 4. CLEAN GILDED POTION BAG BUTTON ONLY (All potions live inside the Bag — zero HUD clutter!)
        if potions is not None:
            act_p = active_potions or set()
            py0 = SCREEN_HEIGHT - 79
            slot_h = 42
            total_owned_pots = sum(max(0, int(v)) for v in potions.values())
            act_cnt = len(act_p)

            bag_r = pygame.Rect(304, py0, 214, slot_h)
            bag_hov = bag_r.collidepoint(mouse_pos)
            dr_b = _draw_golden_card(
                surface,
                bag_r,
                (176, 112, 24) if total_owned_pots > 0 else (48, 42, 72),
                (92, 52, 10) if total_owned_pots > 0 else (24, 20, 42),
                border_col=WHITE if bag_hov else GOLD,
                hovered=bag_hov,
                anim_time=anim_time,
                shine=(total_owned_pots > 0),
                radius=10,
                alpha=244,
            )
            # Crisp satchel icon on left of POTION BAG button
            pygame.draw.rect(surface, (255, 224, 118), (dr_b.x + 12, dr_b.y + 13, 20, 18), border_radius=4)
            pygame.draw.rect(surface, (82, 46, 10), (dr_b.x + 12, dr_b.y + 13, 20, 18), 2, border_radius=4)
            pygame.draw.arc(surface, GOLD, (dr_b.x + 15, dr_b.y + 7, 14, 10), 0.0, math.pi, 2)
            bt1 = render_outlined_text("POTION BAG  [B]", get_font(13, bold=True), WHITE, outline_width=1)
            sub_b = f"{total_owned_pots} OWNED  •  {act_cnt} ACTIVE" if act_cnt > 0 else f"{total_owned_pots} POTIONS OWNED (TAP)"
            bt2 = get_font(10, bold=True).render(sub_b, True, (148, 255, 178) if act_cnt > 0 else (255, 244, 178))
            surface.blit(bt1, (dr_b.x + 40, dr_b.y + 4))
            surface.blit(bt2, (dr_b.x + 40, dr_b.y + 23))
            active_btns.append(Button(bag_r, "", action="toggle_potion_bag"))

        bar_rect = pygame.Rect(14, SCREEN_HEIGHT - 32, SCREEN_WIDTH - 28, 24)
        draw_panel(surface, bar_rect, alpha=198, radius=8, border_col=(168, 128, 44))
        controls = "Drag: Shoot  |  Space/Click: Ability  |  [B]: Open Potion Bag  |  Arrows/Drag: Pan  |  R: Restart  |  G: Guide  |  F11: Fullscreen  |  Esc: Pause"
        c_txt = get_font(12, bold=False).render(controls, True, (226, 234, 246))
        surface.blit(c_txt, c_txt.get_rect(center=bar_rect.center))

        return active_btns

    def draw_title_screen(
        self,
        surface: pygame.Surface,
        levels: list[Level],
        best_stars: dict[int, int],
        endless_best_wave: int,
        endless_best_score: int,
        anim_time: float,
        mouse_pos: tuple[int, int],
        sfx_muted: bool = False,
        gold: int = 0,
        emeralds: int = 0,
        equipped_slingshot: str = "royal_oak",
        unlocked_collabs: list[str] | None = None,
        spotlight_key: str | None = None,
        is_fullscreen: bool = False,
        reset_confirm: bool = False,
        fps: float = 60.0,
        frame_ms: float = 16.6,
        graphics_quality: str = DEFAULT_GRAPHICS_QUALITY,
        hud_potion_page: int = 0,
        boss_raid_best_stage: int = 0,
    ) -> list[Button]:
        """GODLY GOLDEN AAA REAL-GAME MAIN LOBBY UI!"""
        # ------------------------------------------------------------------
        # 1. ATMOSPHERIC ROYAL OBSIDIAN-GOLD VEIL + VOLUMETRIC GOD-RAYS + STARDUST
        # ------------------------------------------------------------------
        draw_godly_backdrop(surface, anim_time, accent=GOLD, ray_center=(640, 124), stars=30, darkness=172, rays=True)

        buttons: list[Button] = []
        total_stars = sum(best_stars.values())
        max_stars = len(levels) * 3
        owned_collabs = list(unlocked_collabs) if unlocked_collabs is not None else list(COLLAB_CHARACTER_KEYS)
        owned_collab_cnt = sum(1 for k in COLLAB_CHARACTER_KEYS if k in owned_collabs)

        # ------------------------------------------------------------------
        # 2. TOP REAL-GAME LOBBY BAR (Commander Crest + Reset Left | Gold/Emerald/Fullscreen/Audio Right)
        # ------------------------------------------------------------------
        prof_r = pygame.Rect(22, 14, 342, 46)
        _draw_golden_card(surface, prof_r, (34, 28, 52), (18, 14, 30), border_col=(218, 168, 48), hovered=False, anim_time=anim_time, radius=13, alpha=236)
        pygame.draw.circle(surface, (46, 32, 14), (prof_r.x + 26, prof_r.centery), 17)
        pygame.draw.circle(surface, GOLD, (prof_r.x + 26, prof_r.centery), 17, 2)
        _draw_golden_crown_icon(surface, prof_r.x + 26, prof_r.centery + 1, scale=0.72)
        p_t1 = render_outlined_text("COSMIC COMMANDER", get_font(13, bold=True), (255, 232, 134), outline_width=1)
        surface.blit(p_t1, (prof_r.x + 52, prof_r.y + 6))
        draw_star(surface, prof_r.x + 58, prof_r.y + 33, 6.5, filled=True)
        wave_str = f"W{endless_best_wave}" if endless_best_wave > 0 else "W1"
        p_t2 = get_font(11, bold=True).render(f"{total_stars}/{max_stars} Stars  •  Best Endless {wave_str}", True, (218, 228, 246))
        surface.blit(p_t2, (prof_r.x + 70, prof_r.y + 25))

        # Top-Left 2-Click Reset Save Pill (cleanly clears local profile back to zero!)
        rst_r = pygame.Rect(372, 15, 108, 44)
        r_hov = rst_r.collidepoint(mouse_pos)
        _draw_golden_card(
            surface,
            rst_r,
            (218, 42, 54) if reset_confirm else (66, 32, 46),
            (132, 16, 26) if reset_confirm else (34, 16, 26),
            border_col=GOLD if reset_confirm else ((255, 132, 132) if r_hov else (164, 92, 104)),
            hovered=r_hov,
            anim_time=anim_time,
            shine=reset_confirm,
            radius=12,
        )
        rt = render_outlined_text("CONFIRM?" if reset_confirm else "RESET SAVE", get_font(11, bold=True), GOLD if reset_confirm else (246, 212, 218), outline_width=1)
        surface.blit(rt, rt.get_rect(center=(rst_r.centerx, rst_r.centery - (2 if r_hov else 0))))
        buttons.append(Button(rst_r, "", action="reset_save"))

        # Top-Center 4-Tier Graphics Quality Selector Pill (LOW / MEDIUM / HIGH / ULTRA HIGH)
        gcfg = get_graphics_cfg(graphics_quality)
        g_col = gcfg["color"]
        gfx_r = pygame.Rect(488, 15, 140, 44)
        gx_hov = gfx_r.collidepoint(mouse_pos)
        dr_gx = _draw_golden_card(
            surface,
            gfx_r,
            (36, 28, 58),
            (18, 14, 34),
            border_col=WHITE if gx_hov else g_col,
            hovered=gx_hov,
            anim_time=anim_time,
            shine=gx_hov,
            radius=12,
            alpha=238,
        )
        surface.blit(get_font(9, bold=True).render("GRAPHICS", True, (194, 208, 236)), (dr_gx.x + 11, dr_gx.y + 5))
        gv_s = render_outlined_text(gcfg["label"], get_font(12, bold=True), g_col, outline_width=1)
        surface.blit(gv_s, (dr_gx.x + 11, dr_gx.y + 19))
        q_idx = GRAPHICS_QUALITIES.index(graphics_quality) if graphics_quality in GRAPHICS_QUALITIES else 2
        for bi in range(4):
            bh = 6 + bi * 4
            bx = dr_gx.right - 33 + bi * 7
            by = dr_gx.bottom - 9 - bh
            pygame.draw.rect(surface, g_col if bi <= q_idx else (56, 62, 82), (bx, by, 5, bh), border_radius=2)
        buttons.append(Button(gfx_r, "", action="cycle_graphics"))

        # Top-Center Live FPS Counter Pill (60 FPS + frame ms!)
        fps_i = max(0, int(round(fps)))
        fps_col = (96, 255, 168) if fps_i >= 52 else ((255, 214, 78) if fps_i >= 35 else (255, 96, 108))
        fps_r = pygame.Rect(634, 15, 94, 44)
        _draw_golden_card(surface, fps_r, (20, 26, 44), (12, 16, 28), border_col=fps_col, hovered=False, anim_time=anim_time, radius=12, alpha=236)
        pygame.draw.circle(surface, fps_col, (fps_r.x + 13, fps_r.y + 15), 4)
        ft_s = render_outlined_text(f"{fps_i} FPS", get_font(13, bold=True), fps_col, outline_width=1)
        surface.blit(ft_s, (fps_r.x + 22, fps_r.y + 5))
        fms_s = get_font(10, bold=True).render(f"{frame_ms:.1f} ms", True, (186, 206, 232))
        surface.blit(fms_s, (fps_r.x + 14, fps_r.y + 25))

        # Top-Right Gold Currency Pill (Clickable -> Shop!)
        gold_r = pygame.Rect(736, 15, 148, 44)
        g_hov = gold_r.collidepoint(mouse_pos)
        _draw_golden_card(surface, gold_r, (42, 34, 22), (22, 16, 12), border_col=GOLD, hovered=g_hov, anim_time=anim_time, radius=13, alpha=238)
        draw_gold_coin(surface, gold_r.x + 20, gold_r.centery - (2 if g_hov else 0), radius=10.5, anim_time=anim_time)
        gt = render_outlined_text(f"{gold:,}", get_font(15, bold=True), GOLD, outline_width=1)
        surface.blit(gt, (gold_r.x + 36, gold_r.centery - gt.get_height() // 2 - (2 if g_hov else 0)))
        plus_g = pygame.Rect(gold_r.right - 25, gold_r.centery - 10 - (2 if g_hov else 0), 19, 19)
        pygame.draw.rect(surface, (224, 154, 24), plus_g, border_radius=6)
        surface.blit(get_font(13, bold=True).render("+", True, (24, 16, 4)), (plus_g.x + 5, plus_g.y - 1))
        buttons.append(Button(gold_r, "", action="open_shop"))

        # Top-Right Emerald Currency Pill (Clickable -> Collab Wheel!)
        em_r = pygame.Rect(892, 15, 132, 44)
        e_hov = em_r.collidepoint(mouse_pos)
        _draw_golden_card(surface, em_r, (18, 46, 36), (12, 24, 22), border_col=(78, 246, 164), hovered=e_hov, anim_time=anim_time, radius=13, alpha=238)
        draw_emerald_gem(surface, em_r.x + 20, em_r.centery - (2 if e_hov else 0), radius=10.5, anim_time=anim_time)
        et = render_outlined_text(f"{emeralds:,}", get_font(15, bold=True), (104, 255, 178), outline_width=1)
        surface.blit(et, (em_r.x + 36, em_r.centery - et.get_height() // 2 - (2 if e_hov else 0)))
        plus_e = pygame.Rect(em_r.right - 25, em_r.centery - 10 - (2 if e_hov else 0), 19, 19)
        pygame.draw.rect(surface, (36, 186, 114), plus_e, border_radius=6)
        surface.blit(get_font(13, bold=True).render("+", True, (10, 26, 16)), (plus_e.x + 5, plus_e.y - 1))
        buttons.append(Button(em_r, "", action="open_shop_wheel"))

        # Top-Right Fullscreen UI Toggle Pill (F11 / Click!)
        fs_r = pygame.Rect(1032, 15, 108, 44)
        f_hov = fs_r.collidepoint(mouse_pos)
        _draw_golden_card(
            surface,
            fs_r,
            (46, 126, 194) if is_fullscreen else (54, 66, 106),
            (22, 62, 114) if is_fullscreen else (26, 32, 58),
            border_col=(136, 234, 255) if is_fullscreen else GOLD,
            hovered=f_hov,
            anim_time=anim_time,
            radius=13,
        )
        fy_off = -2 if f_hov else 0
        # Mini crisp fullscreen corner-bracket icon inside left of button
        ix0, iy0 = fs_r.x + 12, fs_r.centery - 6 + fy_off
        ic = (168, 242, 255) if is_fullscreen else GOLD
        for bx, by, sx_f, sy_f in ((ix0, iy0, 1, 1), (ix0 + 12, iy0, -1, 1), (ix0, iy0 + 12, 1, -1), (ix0 + 12, iy0 + 12, -1, -1)):
            pygame.draw.line(surface, ic, (bx, by), (bx + sx_f * 4, by), 2)
            pygame.draw.line(surface, ic, (bx, by), (bx, by + sy_f * 4), 2)
        ft = render_outlined_text("WIN" if is_fullscreen else "FULL", get_font(13, bold=True), WHITE, outline_width=1)
        fsub = get_font(9, bold=True).render("[F11]", True, (214, 234, 255))
        surface.blit(ft, (fs_r.x + 31, fs_r.y + 8 + fy_off))
        surface.blit(fsub, (fs_r.x + 31, fs_r.y + 25 + fy_off))
        buttons.append(Button(fs_r, "", action="toggle_fullscreen"))

        # Top-Right Audio Toggle Pill
        aud_r = pygame.Rect(1148, 15, 110, 44)
        a_hov = aud_r.collidepoint(mouse_pos)
        _draw_golden_card(
            surface,
            aud_r,
            (156, 46, 52) if sfx_muted else (36, 136, 86),
            (86, 22, 28) if sfx_muted else (18, 72, 46),
            border_col=(255, 148, 148) if sfx_muted else GOLD,
            hovered=a_hov,
            anim_time=anim_time,
            radius=13,
        )
        at = render_outlined_text("SFX: OFF" if sfx_muted else "SFX: ON", get_font(13, bold=True), WHITE, outline_width=1)
        surface.blit(at, at.get_rect(center=(aud_r.centerx, aud_r.centery - (2 if a_hov else 0))))
        buttons.append(Button(aud_r, "", action="toggle_mute"))

        # ------------------------------------------------------------------
        # 3. GODLY SCULPTED 3D GOLDEN CREST & TITLE LOGO ("COSMIC BIRDS")
        # ------------------------------------------------------------------
        lcx, lcy = SCREEN_WIDTH // 2, 108
        # Sculpted twin golden wing feathers sweeping out from behind the title!
        for side in (-1, 1):
            for fi, (span_x, dy_w, thick) in enumerate(((295, -20, 7), (268, -4, 6), (234, 11, 5))):
                p0 = (lcx + side * 145, lcy + dy_w + 4)
                p1 = (lcx + side * (span_x - 36), lcy + dy_w - 14 + fi * 5)
                p2 = (lcx + side * span_x, lcy + dy_w - 6 + fi * 7)
                p3 = (lcx + side * (span_x - 44), lcy + dy_w + thick + fi * 4)
                col_w = (255, 222, 92) if fi == 0 else ((226, 166, 38) if fi == 1 else (178, 118, 22))
                pygame.draw.polygon(surface, col_w, [p0, p1, p2, p3])
                pygame.draw.polygon(surface, (96, 56, 8), [p0, p1, p2, p3], 1)

        # Rotating golden sacred ring behind center of title
        ring_r = 54
        pygame.draw.circle(surface, (186, 134, 28), (lcx, lcy - 2), ring_r, 2)
        for di in range(8):
            da = anim_time * 0.55 + di * (math.tau / 8.0)
            pygame.draw.circle(surface, (255, 240, 152), (int(lcx + math.cos(da) * ring_r), int(lcy - 2 + math.sin(da) * ring_r)), 3)

        # 3D Layered Metallic Gold Title Typography!
        t_font = get_font(62, bold=True)
        t_extrude = render_outlined_text("COSMIC BIRDS", t_font, (132, 76, 8), outline_color=(18, 10, 6), outline_width=6)
        t_gold = render_outlined_text("COSMIC BIRDS", t_font, (255, 218, 78), outline_color=(72, 38, 6), outline_width=4)
        t_hi = t_font.render("COSMIC BIRDS", True, (255, 250, 212))
        tr = t_gold.get_rect(center=(lcx, lcy))
        surface.blit(t_extrude, tr.move(0, 5))
        surface.blit(t_gold, tr)
        # Upper metallic sheen mask on top half of letters
        hi_clip = pygame.Surface((t_hi.get_width(), t_hi.get_height() // 2), pygame.SRCALPHA)
        hi_clip.blit(t_hi, (0, 0))
        hi_clip.set_alpha(132)
        surface.blit(hi_clip, (tr.x + 4, tr.y + 3))

        # Ornate Royal Gold Ribbon Banner beneath Logo (Creator Credit)
        rib = pygame.Rect(lcx - 168, 150, 336, 28)
        pygame.draw.polygon(surface, (148, 96, 16), [(rib.left - 18, rib.centery), (rib.left + 8, rib.top), (rib.left + 8, rib.bottom)])
        pygame.draw.polygon(surface, (148, 96, 16), [(rib.right + 18, rib.centery), (rib.right - 8, rib.top), (rib.right - 8, rib.bottom)])
        pygame.draw.rect(surface, (24, 18, 36), rib, border_radius=8)
        pygame.draw.rect(surface, GOLD, rib, 2, border_radius=8)
        for rx_s in (rib.left + 14, rib.right - 14):
            pygame.draw.polygon(surface, (255, 242, 152), [(rx_s, rib.centery - 5), (rx_s + 5, rib.centery), (rx_s, rib.centery + 5), (rx_s - 5, rib.centery)])
        rib_t = get_font(13, bold=True).render("MADE BY EDRIAN MAGAN", True, (255, 234, 138))
        surface.blit(rib_t, rib_t.get_rect(center=rib.center))

        # ------------------------------------------------------------------
        # 4. MAIN TWO-ZONE REAL-GAME LOBBY STAGE (y = 194..540)
        # ------------------------------------------------------------------
        # --- LEFT ZONE: GODLY CELESTIAL SANCTUARY HERO STAGE ---
        stage_r = pygame.Rect(24, 194, 816, 344)
        _draw_golden_card(surface, stage_r, (24, 20, 42), (14, 12, 26), border_col=(224, 174, 52), hovered=False, anim_time=anim_time, radius=18, alpha=224)
        _draw_golden_corner_filigree(surface, stage_r, color=GOLD, size=18)

        # Pick live Spotlight Collab Hero (player-clicked OR smooth auto-cycle across all 6 Collabs!)
        if spotlight_key in COLLAB_CHARACTER_KEYS:
            spot_k = spotlight_key
        else:
            spot_k = COLLAB_CHARACTER_KEYS[int(anim_time // 4.2) % len(COLLAB_CHARACTER_KEYS)]
        spot_info = next((d for d in COLLAB_CHARACTER_INFO if d["key"] == spot_k), COLLAB_CHARACTER_INFO[0])
        noelle_cycle = ("valkyrie", "undine", "leviathan")[int(anim_time // 2.1) % 3]

        # Left Half of Stage (x=34..364): HUGE ANIMATED SPOTLIGHT CHAMPION PEDESTAL!
        sp_cx = 199
        # Vertical golden sanctuary light beam pouring onto pedestal
        beam_s = pygame.Surface((280, 324), pygame.SRCALPHA)
        pygame.draw.polygon(beam_s, (255, 214, 84, 24), [(92, 0), (188, 0), (258, 255), (22, 255)])
        pygame.draw.polygon(beam_s, (*spot_info["accent"], 22), [(114, 0), (166, 0), (220, 245), (60, 245)])
        surface.blit(beam_s, (sp_cx - 140, stage_r.y + 8))

        # Series Banner above Spotlight Hero
        ser_t = render_outlined_text(spot_info["series"].upper(), get_font(11, bold=True), GOLD, outline_width=1)
        surface.blit(ser_t, ser_t.get_rect(center=(sp_cx, stage_r.y + 24)))

        # Glowing 3D Golden Celestial Sanctuary Pedestal beneath Hero!
        ped_y = stage_r.y + 216
        ped_s = pygame.Surface((270, 90), pygame.SRCALPHA)
        pygame.draw.ellipse(ped_s, (255, 206, 62, 52), (10, 18, 250, 56))
        pygame.draw.ellipse(ped_s, (42, 30, 14, 232), (28, 24, 214, 44))
        pygame.draw.ellipse(ped_s, GOLD, (28, 24, 214, 44), 3)
        pygame.draw.ellipse(ped_s, (255, 242, 168, 210), (48, 31, 174, 30), 2)
        pygame.draw.ellipse(ped_s, (*spot_info["accent"], 120), (68, 36, 134, 20), 2)
        surface.blit(ped_s, (sp_cx - 135, ped_y - 42))
        # Orbiting golden rune sparks around pedestal rim
        for oi in range(8):
            oa = anim_time * 1.45 + oi * (math.tau / 8.0)
            ox = int(sp_cx + math.cos(oa) * 102)
            oy = int(ped_y + math.sin(oa) * 20)
            pygame.draw.circle(surface, (255, 244, 172) if oi % 2 == 0 else spot_info["accent"], (ox, oy), 3)

        # Rotating Sacred Golden Halo behind Spotlight Hero
        h_cy = stage_r.y + 140 + int(math.sin(anim_time * 2.8) * 5.0)
        halo_s = pygame.Surface((188, 188), pygame.SRCALPHA)
        pygame.draw.circle(halo_s, (*spot_info["accent"], 32), (94, 94), 86)
        pygame.draw.circle(halo_s, (255, 214, 72, 46), (94, 94), 72, 3)
        for hi in range(12):
            ha = anim_time * 0.65 + hi * (math.tau / 12.0)
            p_in = (94 + math.cos(ha) * 66, 94 + math.sin(ha) * 66)
            p_out = (94 + math.cos(ha) * 80, 94 + math.sin(ha) * 80)
            pygame.draw.line(halo_s, (255, 236, 138, 155), p_in, p_out, 2)
        surface.blit(halo_s, (sp_cx - 94, h_cy - 94))

        # HUGE Live Animated Featured Collab Hero!
        draw_bird_artwork(
            surface,
            spot_k,
            sp_cx,
            h_cy,
            40.0,
            state={
                "wing_flap": math.sin(anim_time * 5.2) * 16.0,
                "war_cry": True,
                "six_eyes": spot_k == "gojo",
                "dark_magic": spot_k == "yami",
                "spirit_dive": spot_k == "yuno",
                "devil_union": spot_k in ("asta", "yami"),
                "noelle_form": noelle_cycle if spot_k == "noelle" else "normal",
                "anim_t": anim_time,
            },
        )

        # Hero Nameplate + Signature Skill + OWNED Badge
        nm_big = render_outlined_text(spot_info["name"].upper(), get_font(22, bold=True), spot_info["accent"], outline_color=(12, 8, 22), outline_width=3)
        sk_sub = get_font(12, bold=True).render(spot_info["skill"], True, (242, 238, 224))
        surface.blit(nm_big, nm_big.get_rect(center=(sp_cx, stage_r.y + 258)))
        surface.blit(sk_sub, sk_sub.get_rect(center=(sp_cx, stage_r.y + 283)))

        spot_owned = spot_k in owned_collabs
        own_pill = pygame.Rect(sp_cx - 122, stage_r.y + 300, 244, 28)
        pygame.draw.rect(surface, (20, 98, 56) if spot_owned else (56, 28, 48), own_pill, border_radius=10)
        pygame.draw.rect(surface, BIRD_TIER_CONFIG["Legendary"]["color"] if spot_owned else (216, 118, 178), own_pill, 2, border_radius=10)
        own_lbl = "LEGENDARY (5 PT)  •  OWNED" if spot_owned else "LEGENDARY (5 PT)  •  SPIN WHEEL"
        own_t = get_font(11, bold=True).render(own_lbl, True, BIRD_TIER_CONFIG["Legendary"]["color"] if spot_owned else (255, 198, 226))
        surface.blit(own_t, own_t.get_rect(center=own_pill.center))

        # Vertical Golden Filigree Divider inside Sanctuary Stage
        pygame.draw.line(surface, (176, 134, 42), (366, stage_r.y + 18), (366, stage_r.bottom - 18), 2)
        pygame.draw.polygon(surface, GOLD, [(366, stage_r.centery - 7), (372, stage_r.centery), (366, stage_r.centery + 7), (360, stage_r.centery)])

        # Right Half of Stage (x=378..826): 6 OWNED COLLAB LEGENDS + 6 DIVINE GUARDIANS!
        hdr_c = render_outlined_text(
            f"COLLAB LEGENDS  ({owned_collab_cnt}/{len(COLLAB_CHARACTER_KEYS)} OWNED  •  CLICK TO INSPECT)",
            get_font(12, bold=True),
            GOLD,
            outline_width=1,
        )
        surface.blit(hdr_c, (382, stage_r.y + 14))

        mcw, mch, mgx, mgy = 143, 76, 7, 8
        for idx, info in enumerate(COLLAB_CHARACTER_INFO):
            row = idx // 3
            col = idx % 3
            mr = pygame.Rect(380 + col * (mcw + mgx), stage_r.y + 36 + row * (mch + mgy), mcw, mch)
            ckey = info["key"]
            is_sel = ckey == spot_k
            m_hov = mr.collidepoint(mouse_pos)
            draw_panel(surface, mr, alpha=238 if (is_sel or m_hov) else 204, radius=11)
            bd = GOLD if is_sel else (info["accent"] if m_hov else (96, 86, 66))
            pygame.draw.rect(surface, bd, mr, 3 if is_sel else (2 if m_hov else 1), border_radius=11)

            # Mini portrait circle on left of card
            px_m, py_m = mr.x + 30, mr.centery
            pygame.draw.circle(surface, (16, 14, 30), (px_m, py_m), 23)
            pygame.draw.circle(surface, info["accent"], (px_m, py_m), 23, 2 if is_sel else 1)
            draw_bird_artwork(
                surface,
                ckey,
                px_m,
                py_m + int(math.sin(anim_time * 4.2 + idx) * 2.0),
                14.5,
                state={
                    "six_eyes": ckey == "gojo",
                    "dark_magic": ckey == "yami",
                    "spirit_dive": ckey == "yuno",
                    "devil_union": ckey == "asta",
                    "noelle_form": noelle_cycle if ckey == "noelle" else "normal",
                    "anim_t": anim_time + idx * 0.4,
                },
            )
            short_nm = {"gojo": "Gojo Satoru", "sukuna": "Sukuna", "yami": "Yami", "yuno": "Yuno", "asta": "Asta", "noelle": "Noelle"}.get(ckey, info["name"])
            short_sr = "X JJK" if ckey in ("gojo", "sukuna") else "X Black Clover"
            nt = render_outlined_text(short_nm, get_font(12, bold=True), info["accent"] if is_sel else WHITE, outline_width=1)
            st = get_font(9, bold=True).render(short_sr, True, GOLD)
            surface.blit(nt, (mr.x + 58, mr.y + 12))
            surface.blit(st, (mr.x + 58, mr.y + 30))
            ck_owned = ckey in owned_collabs
            ob = pygame.Rect(mr.x + 58, mr.y + 47, 45, 17)
            pygame.draw.rect(surface, (24, 118, 66) if ck_owned else (66, 32, 48), ob, border_radius=5)
            surface.blit(get_font(9, bold=True).render("OWNED" if ck_owned else "LOCKED", True, (226, 255, 234) if ck_owned else (242, 172, 196)), (ob.x + (4 if ck_owned else 3), ob.y + 2))
            tp = pygame.Rect(mr.x + 106, mr.y + 47, 32, 17)
            pygame.draw.rect(surface, (52, 38, 10), tp, border_radius=5)
            pygame.draw.rect(surface, BIRD_TIER_CONFIG["Legendary"]["color"], tp, 1, border_radius=5)
            surface.blit(get_font(9, bold=True).render("5PT", True, BIRD_TIER_CONFIG["Legendary"]["color"]), (tp.x + 6, tp.y + 2))
            buttons.append(Button(mr, "", action=f"lobby_spotlight:{ckey}"))

        # Bottom Row inside Stage: 6 DIVINE GUARDIANS Medallion Parade!
        pygame.draw.line(surface, (112, 88, 36), (382, stage_r.y + 206), (822, stage_r.y + 206), 1)
        hdr_d = render_outlined_text(f"DIVINE GUARDIANS  •  {len(BIRD_ORDER)} TOTAL COSMIC BIRDS", get_font(12, bold=True), (255, 224, 128), outline_width=1)
        surface.blit(hdr_d, (382, stage_r.y + 214))

        divine_row = ("solaris", "seraph", "zeus", "hades", "athena", "chronos")
        for di, dkey in enumerate(divine_row):
            dx = 414 + di * 74
            dy = stage_r.y + 268
            pygame.draw.circle(surface, (22, 18, 36), (dx, dy), 26)
            pygame.draw.circle(surface, (218, 168, 48), (dx, dy), 26, 2)
            draw_bird_artwork(
                surface,
                dkey,
                dx,
                dy + int(math.sin(anim_time * 3.4 + di * 0.7) * 2.5),
                16.0,
                state={"wing_flap": math.sin(anim_time * 5.2 + di) * 12.0, "anim_t": anim_time + di * 0.4},
            )
            dn = get_font(10, bold=True).render(BIRD_CLASSES[dkey].name, True, (244, 228, 172))
            surface.blit(dn, dn.get_rect(center=(dx, stage_r.y + 310)))

        # --- RIGHT ZONE: GODLY GOLDEN COMMAND DOCK (x=856..1256, y=194..538) ---
        # 1. PRIMARY 24K LIQUID-GOLD HERO CTA: PLAY CAMPAIGN!
        camp_r = pygame.Rect(856, 194, 400, 86)
        c_hov = camp_r.collidepoint(mouse_pos)
        cr_d = _draw_golden_card(
            surface,
            camp_r,
            (255, 224, 78),
            (214, 132, 14),
            border_col=(255, 248, 182),
            hovered=c_hov,
            anim_time=anim_time,
            shine=True,
            radius=16,
            alpha=255,
        )
        pygame.draw.circle(surface, (86, 46, 6), (cr_d.x + 48, cr_d.centery), 27)
        pygame.draw.circle(surface, (255, 242, 162), (cr_d.x + 48, cr_d.centery), 27, 2)
        _draw_golden_crown_icon(surface, cr_d.x + 48, cr_d.centery + 1, scale=1.02)
        ct1 = render_outlined_text("PLAY CAMPAIGN", get_font(25, bold=True), WHITE, outline_color=(72, 36, 4), outline_width=3)
        surface.blit(ct1, (cr_d.x + 88, cr_d.y + 13))
        draw_star(surface, cr_d.x + 96, cr_d.y + 58, 7.5, filled=True)
        ct2 = render_outlined_text(f"500 Levels  •  {total_stars}/{max_stars} Stars", get_font(13, bold=True), (255, 248, 214), outline_color=(64, 32, 4), outline_width=1)
        surface.blit(ct2, (cr_d.x + 110, cr_d.y + 50))
        buttons.append(Button(camp_r, "", action="campaign_map"))

        # 2. CRIMSON-OBSIDIAN & GOLD CTA: ENDLESS 100-BOSS RAID (Boss ONLY • 100E + 5,000G / Boss!)
        raid_r = pygame.Rect(856, 288, 400, 80)
        rd_hov = raid_r.collidepoint(mouse_pos)
        rr_d = _draw_golden_card(
            surface,
            raid_r,
            (188, 30, 52),
            (84, 10, 26),
            border_col=(255, 198, 72),
            hovered=rd_hov,
            anim_time=anim_time + 0.4,
            shine=True,
            radius=15,
        )
        pygame.draw.circle(surface, (42, 8, 16), (rr_d.x + 46, rr_d.centery), 25)
        pygame.draw.circle(surface, (255, 148, 68), (rr_d.x + 46, rr_d.centery), 25, 2)
        raid_did = boss_raid_best_stage % len(BOSS_DESIGNS)
        draw_boss_pig_artwork(surface, rr_d.x + 46, rr_d.centery + 1, 15.5, boss_design_id=raid_did, anim_phase=anim_time * 1.8, enraged=True)
        rt1 = render_outlined_text("BOSS RAID (100+)", get_font(22, bold=True), (255, 224, 118), outline_color=(36, 4, 10), outline_width=3)
        rsub = f"Boss Only • +100E +5kG • Best Lv.{boss_raid_best_stage}" if boss_raid_best_stage > 0 else "100+ Endless Bosses • +100E +5,000G / Boss!"
        rt2 = get_font(12, bold=True).render(rsub, True, (255, 226, 222))
        surface.blit(rt1, (rr_d.x + 84, rr_d.y + 13))
        surface.blit(rt2, (rr_d.x + 84, rr_d.y + 47))
        buttons.append(Button(raid_r, "", action="open_boss_raid"))

        # 3. SECONDARY ROYAL AMETHYST-GOLD CTA: ENDLESS SIEGE!
        end_r = pygame.Rect(856, 376, 400, 74)
        en_hov = end_r.collidepoint(mouse_pos)
        er_d = _draw_golden_card(
            surface,
            end_r,
            (132, 54, 206),
            (58, 20, 108),
            border_col=GOLD,
            hovered=en_hov,
            anim_time=anim_time + 0.8,
            shine=True,
            radius=15,
        )
        pygame.draw.circle(surface, (36, 14, 68), (er_d.x + 46, er_d.centery), 23)
        pygame.draw.circle(surface, GOLD, (er_d.x + 46, er_d.centery), 23, 2)
        tx_e, ty_e = er_d.x + 46, er_d.centery
        pygame.draw.rect(surface, GOLD, (tx_e - 10, ty_e - 5, 20, 15), border_radius=2)
        for mx_e in (-10, -2, 6):
            pygame.draw.rect(surface, (255, 244, 168), (tx_e + mx_e, ty_e - 11, 5, 7))
        pygame.draw.rect(surface, (36, 14, 68), (tx_e - 3, ty_e + 2, 6, 8), border_radius=2)
        et1 = render_outlined_text("ENDLESS SIEGE", get_font(21, bold=True), WHITE, outline_color=(28, 10, 56), outline_width=2)
        esub = f"Unlimited Waves  •  Best W{endless_best_wave}" if endless_best_wave > 0 else "80 Walls  •  Mini-Bosses + Chests!"
        et2 = get_font(12, bold=True).render(esub, True, (242, 224, 255))
        surface.blit(et1, (er_d.x + 84, er_d.y + 12))
        surface.blit(et2, (er_d.x + 84, er_d.y + 43))
        buttons.append(Button(end_r, "", action="open_endless_select"))

        # 4. TWIN GILDED FEATURE CARDS: COSMIC SHOP & 56-BIRD GUIDE!
        shop_r = pygame.Rect(856, 458, 194, 80)
        sh_hov = shop_r.collidepoint(mouse_pos)
        sr_d = _draw_golden_card(
            surface,
            shop_r,
            (28, 134, 86),
            (14, 62, 42),
            border_col=GOLD,
            hovered=sh_hov,
            anim_time=anim_time,
            radius=14,
        )
        draw_gold_coin(surface, sr_d.centerx - 14, sr_d.y + 20, radius=10.0, anim_time=anim_time)
        draw_emerald_gem(surface, sr_d.centerx + 14, sr_d.y + 20, radius=10.0, anim_time=anim_time)
        sh1 = render_outlined_text("COSMIC SHOP", get_font(17, bold=True), (255, 236, 138), outline_color=(10, 32, 20), outline_width=2)
        sh2 = get_font(10, bold=True).render("50 Slings • 14 Potions • Wheel", True, (224, 252, 234))
        surface.blit(sh1, sh1.get_rect(center=(sr_d.centerx, sr_d.y + 46)))
        surface.blit(sh2, sh2.get_rect(center=(sr_d.centerx, sr_d.y + 66)))
        buttons.append(Button(shop_r, "", action="open_shop"))

        guide_r = pygame.Rect(1062, 458, 194, 80)
        gd_hov = guide_r.collidepoint(mouse_pos)
        gr_d = _draw_golden_card(
            surface,
            guide_r,
            (38, 106, 192),
            (18, 46, 98),
            border_col=GOLD,
            hovered=gd_hov,
            anim_time=anim_time,
            radius=14,
        )
        draw_star(surface, gr_d.centerx, gr_d.y + 20, 11.5, filled=True)
        gd1 = render_outlined_text(f"{len(BIRD_ORDER)}-BIRD GUIDE", get_font(16, bold=True), WHITE, outline_color=(12, 24, 54), outline_width=2)
        gd2 = get_font(10, bold=True).render("Inspect All Bird Skills", True, (212, 236, 255))
        surface.blit(gd1, gd1.get_rect(center=(gr_d.centerx, gr_d.y + 46)))
        surface.blit(gd2, gd2.get_rect(center=(gr_d.centerx, gr_d.y + 66)))
        buttons.append(Button(guide_r, "", action="guide"))

        # ------------------------------------------------------------------
        # 5. BOTTOM GODLY FILIGREE SHOWCASE DOCK (3 Seamless Gilded Bays!)
        # ------------------------------------------------------------------
        dock_r = pygame.Rect(24, 554, SCREEN_WIDTH - 48, 146)
        _draw_golden_card(surface, dock_r, (26, 20, 40), (14, 10, 24), border_col=(214, 162, 44), hovered=False, anim_time=anim_time, radius=16, alpha=230)
        _draw_golden_corner_filigree(surface, dock_r, color=GOLD, size=14)

        # Bay 1 (Left): YOUR ACTIVE 3D SLINGSHOT SKIN (Clickable -> Slingshots Shop!)
        bay1 = pygame.Rect(dock_r.x + 10, dock_r.y + 8, 316, dock_r.h - 16)
        b1_hov = bay1.collidepoint(mouse_pos)
        if b1_hov:
            pygame.draw.rect(surface, (46, 38, 66), bay1, border_radius=12)
            pygame.draw.rect(surface, GOLD, bay1, 1, border_radius=12)
        sk_info = get_slingshot_skin(equipped_slingshot)
        # Miniature pedestal stage for your equipped slingshot!
        pygame.draw.rect(surface, (14, 18, 34), (bay1.x + 8, bay1.y + 6, 110, bay1.h - 12), border_radius=10)
        pygame.draw.rect(surface, sk_info["tier_color"], (bay1.x + 8, bay1.y + 6, 110, bay1.h - 12), 1, border_radius=10)
        pygame.draw.rect(surface, (42, 114, 48), (bay1.x + 16, bay1.bottom - 20, 94, 10), border_radius=4)
        draw_slingshot_skin_preview(surface, bay1.x + 63, bay1.bottom - 16, equipped_slingshot, anim_time=anim_time, scale=0.60)
        surface.blit(render_outlined_text("ACTIVE SLINGSHOT", get_font(11, bold=True), GOLD, outline_width=1), (bay1.x + 128, bay1.y + 12))
        sk_fs = 14
        sk_nm = render_outlined_text(sk_info["name"], get_font(sk_fs, bold=True), WHITE, outline_width=1)
        while sk_nm.get_width() > 180 and sk_fs > 10:
            sk_fs -= 1
            sk_nm = render_outlined_text(sk_info["name"], get_font(sk_fs, bold=True), WHITE, outline_width=1)
        surface.blit(sk_nm, (bay1.x + 128, bay1.y + 34))
        surface.blit(get_font(11, bold=True).render(f"#{sk_info['id'] + 1:02d}/50  •  {sk_info['tier']}", True, sk_info["tier_color"]), (bay1.x + 128, bay1.y + 58))
        s_cta = pygame.Rect(bay1.x + 128, bay1.y + 84, 174, 28)
        pygame.draw.rect(surface, (186, 122, 20) if b1_hov else (142, 92, 16), s_cta, border_radius=8)
        pygame.draw.rect(surface, GOLD, s_cta, 1, border_radius=8)
        s_ct = get_font(11, bold=True).render("50 SKINS IN SHOP  >", True, WHITE)
        surface.blit(s_ct, s_ct.get_rect(center=s_cta.center))
        buttons.append(Button(bay1, "", action="open_shop"))

        # Vertical Gold Divider 1
        pygame.draw.line(surface, (158, 118, 36), (bay1.right + 8, dock_r.y + 16), (bay1.right + 8, dock_r.bottom - 16), 2)

        # Bay 2 (Center): BOSS RAIDS, ESCORTS & GOLD/EMERALD CHESTS!
        bay2 = pygame.Rect(bay1.right + 18, dock_r.y + 8, 558, dock_r.h - 16)
        boss_preview_id = int(anim_time // 2.4) % 10
        # Mini-Boss & Colossal Boss rotating live medallions on left (strictly inside bay2.x..bay2.x+144)
        pygame.draw.circle(surface, (30, 16, 28), (bay2.x + 38, bay2.centery + 4), 28)
        pygame.draw.circle(surface, (255, 184, 58), (bay2.x + 38, bay2.centery + 4), 28, 2)
        draw_boss_pig_artwork(surface, bay2.x + 38, bay2.centery + 6, 18.5, boss_design_id=(boss_preview_id + 3) % 10, is_miniboss=True, anim_phase=anim_time)
        pygame.draw.circle(surface, (38, 12, 22), (bay2.x + 106, bay2.centery + 2), 34)
        pygame.draw.circle(surface, GOLD, (bay2.x + 106, bay2.centery + 2), 34, 2)
        draw_boss_pig_artwork(surface, bay2.x + 106, bay2.centery + 4, 24.5, boss_design_id=boss_preview_id, is_miniboss=False, anim_phase=anim_time)

        # Royal Boss Chest animated preview on right of center bay (strictly inside bay2.right-90..bay2.right)
        _draw_mini_royal_chest(surface, bay2.right - 48, bay2.centery + 4, anim_time)

        # Clean 306px text column strictly centered between medallion (x+146) and chest (right-92)!
        b2_cx = bay2.x + 306
        b2_hdr = render_outlined_text("BOSS RAIDS & TREASURE CHESTS", get_font(15, bold=True), GOLD, outline_width=2)
        surface.blit(b2_hdr, b2_hdr.get_rect(center=(b2_cx, bay2.y + 24)))
        l_b1 = get_font(11, bold=True).render("Mini-Bosses (Lv 5+) & Colossal Boss + Escorts", True, (240, 242, 250))
        l_b2 = get_font(11, bold=False).render("Defeat Bosses to burst Gold & Emerald Chests!", True, (186, 232, 255))
        l_b3 = get_font(11, bold=True).render("Use [1]-[6] Buff & Debuff Potions in Battle!", True, (148, 252, 168))
        surface.blit(l_b1, l_b1.get_rect(center=(b2_cx, bay2.y + 54)))
        surface.blit(l_b2, l_b2.get_rect(center=(b2_cx, bay2.y + 78)))
        surface.blit(l_b3, l_b3.get_rect(center=(b2_cx, bay2.y + 104)))

        # Vertical Gold Divider 2
        pygame.draw.line(surface, (158, 118, 36), (bay2.right + 8, dock_r.y + 16), (bay2.right + 8, dock_r.bottom - 16), 2)

        # Bay 3 (Right): 0.5% EMERALD COLLAB SPIN WHEEL SHORTCUT!
        bay3 = pygame.Rect(bay2.right + 18, dock_r.y + 8, dock_r.right - (bay2.right + 28), dock_r.h - 16)
        b3_hov = bay3.collidepoint(mouse_pos)
        if b3_hov:
            pygame.draw.rect(surface, (36, 24, 62), bay3, border_radius=12)
            pygame.draw.rect(surface, (112, 255, 178), bay3, 1, border_radius=12)
        _draw_mini_spin_wheel(surface, bay3.x + 54, bay3.centery + 2, radius=40, anim_time=anim_time)
        surface.blit(render_outlined_text("0.5% COLLAB WHEEL", get_font(14, bold=True), (112, 255, 178), outline_width=1), (bay3.x + 112, bay3.y + 14))
        surface.blit(get_font(12, bold=True).render(f"{owned_collab_cnt}/{len(COLLAB_CHARACTER_KEYS)} Collab Birds Owned", True, GOLD), (bay3.x + 112, bay3.y + 38))
        surface.blit(get_font(11, bold=False).render("Spin with 5 Emeralds for Jackpots!", True, (218, 228, 246)), (bay3.x + 112, bay3.y + 60))
        w_cta = pygame.Rect(bay3.x + 112, bay3.y + 84, 178, 28)
        pygame.draw.rect(surface, (152, 52, 212) if b3_hov else (112, 38, 166), w_cta, border_radius=8)
        pygame.draw.rect(surface, GOLD, w_cta, 1, border_radius=8)
        w_ct = get_font(11, bold=True).render("OPEN COLLAB WHEEL  >", True, WHITE)
        surface.blit(w_ct, w_ct.get_rect(center=w_cta.center))
        buttons.append(Button(bay3, "", action="open_shop_wheel"))

        return buttons

    def draw_endless_selector(
        self,
        surface: pygame.Surface,
        wave: int,
        max_points: int,
        selected_squad: list[str],
        page: int,
        endless_best_wave: int,
        endless_best_score: int,
        allow_wave_pick: bool,
        mouse_pos: tuple[int, int],
        anim_time: float = 0.0,
        unlocked_limited: list[str] | None = None,
        selector_mode: str = "endless",
        campaign_level: Level | None = None,
        flash_msg: str = "",
        selected_category: str = "all",
    ) -> list[Button]:
        """Godly Golden War-Room: Unified Campaign & Endless 56-Bird Point-Budget Squad Builder (NO DUPLICATES)!"""
        is_camp = (selector_mode == "campaign") and (campaign_level is not None)
        used_pts = get_squad_points(selected_squad)
        rem_pts = max(0, max_points - used_pts)

        if is_camp and campaign_level is not None:
            is_boss_w = bool(campaign_level.is_boss_level)
            is_mb_w = bool(campaign_level.is_miniboss_level)
            dur_w = campaign_level.durability_scale
            pwr_w = get_bird_damage_scale_for_level(campaign_level.number, dur_w, is_endless=False)
            wd_id = campaign_level.wall_design_id
            wd_name = campaign_level.wall_design_name
            tpigs = len(campaign_level.pigs)
            cx_hdr = SCREEN_WIDTH // 2
            bd_acc = (255, 108, 84) if is_boss_w else ((255, 198, 72) if is_mb_w else GOLD)
            draw_godly_backdrop(surface, anim_time, accent=bd_acc, ray_center=(cx_hdr, 56), stars=24, darkness=210)
            self.sel_back_btn.label = "< MAP"
            if is_boss_w:
                hdr = render_outlined_text(
                    f"CAMPAIGN LVL {campaign_level.number} BOSS RAID — {campaign_level.boss_name.upper()}!",
                    get_font(20, bold=True),
                    (255, 132, 98),
                    outline_width=2,
                )
                sub_txt = f"Colossal Boss ({int(campaign_level.boss_hp):,} HP) + Escorts & Royal Chest  •  Budget: {max_points} PTS (No Duplicates)"
                sub_col = (255, 224, 132)
            elif is_mb_w:
                hdr = render_outlined_text(
                    f"CAMPAIGN LVL {campaign_level.number} MINI-BOSS: {campaign_level.boss_name.upper()} • W#{wd_id}",
                    get_font(18, bold=True),
                    GOLD,
                    outline_width=2,
                )
                sub_txt = f"Mini-Boss ({int(campaign_level.boss_hp):,} HP) + {max(0, tpigs - 1)} Pigs • Armor {dur_w:.2f}x  •  Budget: {max_points} PTS (No Duplicates)"
                sub_col = (232, 238, 252)
            else:
                hdr = render_outlined_text(
                    f"CAMPAIGN LVL {campaign_level.number} • {campaign_level.name.upper()} ({campaign_level.stories}F)",
                    get_font(19, bold=True),
                    GOLD,
                    outline_width=2,
                )
                sub_txt = f"W#{wd_id} {wd_name} • Armor {dur_w:.2f}x > Pwr {pwr_w:.2f}x • {tpigs} Pigs  •  Budget: {max_points} PTS (No Duplicates)"
                sub_col = (224, 232, 248)
        elif selector_mode == "boss_raid":
            b_did = (max(1, wave) - 1) % len(BOSS_DESIGNS)
            asc = (max(1, wave) - 1) // len(BOSS_DESIGNS)
            bcfg = get_boss_design(b_did)
            bhp = int(get_boss_raid_hp(wave))
            r_arm = round(1.0 / max(0.25, get_boss_raid_armor_mult(wave)), 2)
            cx_hdr = SCREEN_WIDTH // 2 - 58 if allow_wave_pick else SCREEN_WIDTH // 2
            draw_godly_backdrop(surface, anim_time, accent=(255, 76, 86), ray_center=(cx_hdr, 56), stars=26, darkness=214)
            self.sel_back_btn.label = "< BACK"
            asc_s = f" (ASC {asc + 1})" if asc > 0 else ""
            hdr = render_outlined_text(
                f"BOSS RAID LV.{wave} — BOSS #{b_did + 1}/100: {bcfg['name'].upper()}{asc_s}",
                get_font(19, bold=True),
                (255, 132, 98),
                outline_width=2,
            )
            sub_txt = f"BOSS ONLY (No Walls/Minions) • {bhp:,} HP • Armor {r_arm:.2f}x • +100E +5,000G • Budget: {max_points} PTS"
            sub_col = (255, 224, 132)
        else:
            era_name, _, _, _ = get_wave_era(wave)
            is_boss_w = (wave % 10 == 0)
            is_mb_w = (wave % 5 == 0) and not is_boss_w
            dur_w = get_wall_durability_scale(wave, is_endless=True)
            pwr_w = get_bird_damage_scale_for_level(wave, dur_w, is_endless=True)
            wd_id = get_wall_design_id_for_level(wave)
            wd = get_wall_design(wd_id)
            tpigs = get_target_pig_count(wave)
            cx_hdr = SCREEN_WIDTH // 2 - 58 if allow_wave_pick else SCREEN_WIDTH // 2
            bd_acc = (255, 108, 84) if is_boss_w else ((255, 198, 72) if is_mb_w else (196, 118, 255))
            draw_godly_backdrop(surface, anim_time, accent=bd_acc, ray_center=(cx_hdr, 56), stars=24, darkness=210)
            self.sel_back_btn.label = "< BACK"
            if is_boss_w:
                b_did = (((max(1, wave // 10) - 1) * 2) * 11) % len(BOSS_DESIGNS)
                bcfg = get_boss_design(b_did)
                bhp = int(get_boss_hp(wave, is_endless=True))
                hdr = render_outlined_text(f"ENDLESS W{wave} BOSS RAID — {bcfg['name'].upper()}!", get_font(20, bold=True), (255, 132, 98), outline_width=2)
                sub_txt = f"Colossal Boss #{b_did + 1}/100: {bhp:,} HP + Escorts & Royal Chest  •  Budget: {max_points} PTS (No Duplicates)"
                sub_col = (255, 224, 132)
            elif is_mb_w:
                mb_did = ((max(0, wave // 10) * 2 + 1) * 11) % len(BOSS_DESIGNS)
                mb_cfg = get_boss_design(mb_did)
                mhp = int(get_miniboss_hp(wave, is_endless=True))
                hdr = render_outlined_text(f"ENDLESS W{wave} MINI-BOSS: {mb_cfg['miniboss_name'].upper()} • W#{wd_id} {wd['name']}", get_font(18, bold=True), GOLD, outline_width=2)
                sub_txt = f"Mini-Boss ({mhp:,} HP) + {max(1, tpigs - 1)} Pigs • Armor {dur_w:.2f}x  •  Budget: {max_points} PTS (No Duplicates)"
                sub_col = (232, 238, 252)
            else:
                hdr = render_outlined_text(f"ENDLESS W{wave} • W#{wd_id} {wd['name']} ({era_name})", get_font(19, bold=True), (232, 178, 255), outline_width=2)
                rec = f"Best: W{endless_best_wave}" if endless_best_wave > 0 else "Unlimited Waves"
                sub_txt = f"Armor {dur_w:.2f}x > Pwr {pwr_w:.2f}x • {tpigs} Pigs • {rec}  •  Budget: {max_points} PTS (No Duplicates)"
                sub_col = (224, 232, 248)

        buttons: list[Button] = [self.sel_back_btn, self.sel_random_btn, self.sel_clear_btn, self.sel_launch_btn]
        self.sel_back_btn.draw(surface, mouse_pos, anim_time=anim_time)

        sub = get_font(12, bold=True).render(sub_txt, True, sub_col)
        surface.blit(hdr, hdr.get_rect(center=(cx_hdr, 24)))
        surface.blit(sub, sub.get_rect(center=(cx_hdr, 50)))

        # Unlimited Wave / Boss Raid Stage Step Controls
        if allow_wave_pick and not is_camp:
            if selector_mode == "boss_raid":
                w_prev = Button(pygame.Rect(SCREEN_WIDTH - 246, 16, 48, 36), "-1", color=(168, 38, 56), font_size=16, action="sel_wave_prev")
                w_lbl = Button(pygame.Rect(SCREEN_WIDTH - 194, 16, 108, 36), f"LV.{wave} (+10)", color=(112, 24, 42), font_size=13, action="sel_wave_jump25", shine=True)
                w_next = Button(pygame.Rect(SCREEN_WIDTH - 82, 16, 48, 36), "+1", color=(168, 38, 56), font_size=16, action="sel_wave_next")
            else:
                w_prev = Button(pygame.Rect(SCREEN_WIDTH - 246, 16, 48, 36), "-5", color=(112, 62, 178), font_size=16, action="sel_wave_prev")
                w_lbl = Button(pygame.Rect(SCREEN_WIDTH - 194, 16, 108, 36), f"WAVE {wave}", color=(72, 48, 122), font_size=15, action="sel_wave_jump25", shine=True)
                w_next = Button(pygame.Rect(SCREEN_WIDTH - 82, 16, 48, 36), "+5", color=(112, 62, 178), font_size=16, action="sel_wave_next")
            for wb in (w_prev, w_lbl, w_next):
                wb.draw(surface, mouse_pos, anim_time=anim_time)
                buttons.append(wb)

        # 1. Forged Gold Point-Budget Squad Tray Panel (NO DUPLICATES!)
        tray_rect = pygame.Rect(34, 68, SCREEN_WIDTH - 466, 70)
        _draw_golden_card(surface, tray_rect, (30, 24, 48), (16, 12, 28), border_col=GOLD, hovered=False, anim_time=anim_time, radius=14, alpha=232)

        # Left Point-Budget Meter (POINTS used/max + animated energy bar + unique count)
        pts_col = (118, 255, 168) if used_pts == max_points else GOLD
        cnt_txt = render_outlined_text(f"POINTS  {used_pts} / {max_points}", get_font(15, bold=True), pts_col, outline_width=1)
        surface.blit(cnt_txt, (tray_rect.x + 12, tray_rect.y + 6))

        pbar_r = pygame.Rect(tray_rect.x + 12, tray_rect.y + 29, 166, 13)
        draw_animated_energy_bar(
            surface,
            pbar_r,
            used_pts / max(1, max_points),
            fill_top=(96, 248, 164) if used_pts == max_points else (255, 224, 78),
            fill_bot=(24, 152, 86) if used_pts == max_points else (212, 132, 18),
            border_col=pts_col,
            anim_time=anim_time,
            segments=0,
            radius=6,
        )
        rem_lbl = f"{len(selected_squad)} UNIQUE  •  {rem_pts} PT LEFT"
        surface.blit(get_font(10, bold=True).render(rem_lbl, True, (206, 224, 246)), (tray_rect.x + 12, tray_rect.y + 47))
        pygame.draw.line(surface, (148, 114, 42), (tray_rect.x + 188, tray_rect.y + 9), (tray_rect.x + 188, tray_rect.bottom - 9), 1)

        # Right side of tray: Equipped unique bird tiles (click to remove!)
        slot_x0 = tray_rect.x + 198
        avail_w = tray_rect.right - slot_x0 - 10
        if selected_squad:
            n_eq = len(selected_squad)
            tile_w = 50 if n_eq <= 11 else max(34, (avail_w - 4) // n_eq - 3)
            step_x = min(tile_w + 5, avail_w // max(1, n_eq))
            for i, bkey in enumerate(selected_squad):
                sr = pygame.Rect(slot_x0 + i * step_x, tray_rect.y + 9, tile_w, 52)
                hovered = sr.collidepoint(mouse_pos)
                t_col = get_bird_tier_color(bkey)
                t_pts = get_bird_points(bkey)
                pygame.draw.rect(surface, (58, 26, 36) if hovered else (22, 20, 38), sr, border_radius=9)
                pygame.draw.rect(surface, UI_RED if hovered else t_col, sr, 2, border_radius=9)
                draw_bird_artwork(
                    surface,
                    bkey,
                    sr.centerx,
                    sr.centery - 4,
                    13.5 if tile_w >= 44 else 11.0,
                    state={"wing_flap": math.sin(anim_time * 5.0 + i) * 10.0, "anim_t": anim_time + i * 0.5},
                )
                # Tiny corner point badge on tile
                cp_r = pygame.Rect(sr.right - 20, sr.y + 2, 18, 13)
                pygame.draw.rect(surface, (16, 14, 28), cp_r, border_radius=4)
                pygame.draw.rect(surface, t_col, cp_r, 1, border_radius=4)
                cp_t = get_font(8, bold=True).render(f"{t_pts}P", True, t_col)
                surface.blit(cp_t, cp_t.get_rect(center=cp_r.center))
                tr_nm = get_font(8 if tile_w < 44 else 9, bold=True).render(BIRD_CLASSES[bkey].name[:7], True, t_col)
                surface.blit(tr_nm, tr_nm.get_rect(center=(sr.centerx, sr.bottom - 7)))
                buttons.append(Button(sr, "", action=f"sel_remove:{i}"))
        else:
            empty_t = get_font(12, bold=True).render(
                f"Click birds below to build a unique squad up to {max_points} PTS (No duplicate birds)!",
                True,
                (176, 192, 224),
            )
            surface.blit(empty_t, empty_t.get_rect(center=(slot_x0 + avail_w // 2, tray_rect.centery)))

        self.sel_random_btn.draw(surface, mouse_pos, anim_time=anim_time)
        self.sel_clear_btn.draw(surface, mouse_pos, anim_time=anim_time)
        if selector_mode == "boss_raid":
            self.sel_launch_btn.label = f"RAID LV.{wave}!" if selected_squad else "AUTO RAID!"
        elif is_camp and campaign_level is not None:
            self.sel_launch_btn.label = f"PLAY LVL {campaign_level.number}!" if selected_squad else "AUTO PLAY!"
        else:
            self.sel_launch_btn.label = f"PLAY WAVE {wave}!" if selected_squad else "AUTO PLAY!"
        self.sel_launch_btn.shine = True
        self.sel_launch_btn.draw(surface, mouse_pos, anim_time=anim_time)

        # 2. Dedicated Always-Visible Tier Category Filter Tabs (ALL | LEGENDARY | EXOTIC | EPIC | RARE | COMMON)
        cur_cat = selected_category if selected_category in BIRD_TIER_CATEGORIES else "all"
        cat_y, cat_h, cat_gap = 144, 34, 10
        cat_x = 34
        for ci, cat_key in enumerate(BIRD_TIER_CATEGORIES):
            is_act = (cat_key == cur_cat)
            cw = 136 if cat_key == "all" else 205
            cr = pygame.Rect(cat_x, cat_y, cw, cat_h)
            cat_x += cw + cat_gap
            c_hov = cr.collidepoint(mouse_pos)
            cat_cnt = len(filter_birds_by_tier(BIRD_ORDER, cat_key))
            if cat_key == "all":
                t_col = GOLD
                top_c = (78, 56, 22) if is_act else (32, 28, 52)
                bot_c = (44, 30, 12) if is_act else (18, 16, 32)
                lbl_c = f"ALL ({cat_cnt})"
            else:
                ti = BIRD_TIER_CONFIG[cat_key]
                t_col = ti["color"]
                top_c = tuple(min(255, int(c * 0.58 + 26)) for c in t_col) if is_act else ti["bg_top"]
                bot_c = tuple(max(0, int(c * 0.30)) for c in t_col) if is_act else ti["bg_bot"]
                lbl_c = f"{cat_key.upper()} • {ti['points']}PT ({cat_cnt})"
            bd_c = WHITE if is_act else (t_col if c_hov else tuple(int(c * 0.78) for c in t_col))
            dr_tab = _draw_golden_card(
                surface,
                cr,
                top_c,
                bot_c,
                border_col=bd_c,
                hovered=c_hov,
                anim_time=anim_time + ci * 0.2,
                shine=is_act,
                radius=10,
                alpha=246 if is_act else 224,
            )
            # Crisp colored tier diamond indicator + label
            txt_c = render_outlined_text(lbl_c, get_font(12, bold=True), WHITE if is_act else t_col, outline_color=(12, 10, 20), outline_width=1)
            tx_tot = txt_c.get_width() + 14
            tx0 = dr_tab.centerx - tx_tot // 2
            dy_c = dr_tab.centery
            pygame.draw.polygon(surface, t_col, [(tx0 + 4, dy_c - 4), (tx0 + 8, dy_c), (tx0 + 4, dy_c + 4), (tx0, dy_c)])
            surface.blit(txt_c, (tx0 + 13, dy_c - txt_c.get_height() // 2))
            buttons.append(Button(cr, "", action=f"sel_cat:{cat_key}"))

        # 3. Gilded Hovered Bird Spotlight / Flash Feedback Strip
        info_rect = pygame.Rect(34, 184, SCREEN_WIDTH - 68, 34)
        info_bd = (255, 112, 92) if flash_msg else (204, 158, 48)
        _draw_golden_card(
            surface,
            info_rect,
            (58, 22, 32) if flash_msg else (28, 22, 46),
            (28, 10, 18) if flash_msg else (16, 12, 28),
            border_col=info_bd,
            hovered=False,
            anim_time=anim_time,
            radius=10,
            alpha=232,
        )

        # 4. Filtered Paginated Grid (up to 10 birds per page)
        filtered_keys = filter_birds_by_tier(BIRD_ORDER, cur_cat)
        num_pages = max(1, (len(filtered_keys) + 9) // 10)
        page_idx = page % num_pages
        start_i = page_idx * 10
        slice_keys = filtered_keys[start_i : start_i + 10]

        equipped_set = set(selected_squad)
        global_index_map = {k: idx + 1 for idx, k in enumerate(BIRD_ORDER)}

        cols = 5
        card_w = 230
        card_h = 186
        gap_x = 15
        gap_y = 11
        sx0 = (SCREEN_WIDTH - (cols * card_w + (cols - 1) * gap_x)) // 2
        sy0 = 226

        hovered_key: str | None = None
        unl_set = set(unlocked_limited or [])
        for local_i, bkey in enumerate(slice_keys):
            g_num = global_index_map.get(bkey, start_i + local_i + 1)
            cls = BIRD_CLASSES[bkey]
            t_info = get_bird_tier_info(bkey)
            t_name = t_info["name"]
            t_col = t_info["color"]
            t_pts = t_info["points"]
            is_limited_wheel = bkey in LIMITED_CHARACTER_KEYS
            is_locked = is_limited_wheel and (bkey not in unl_set)
            is_gojo = bkey == "gojo"
            is_sukuna = bkey == "sukuna"
            is_yami = bkey == "yami"
            is_yuno = bkey == "yuno"
            is_asta = bkey == "asta"
            is_noelle = bkey == "noelle"
            is_bc = is_yami or is_yuno or is_asta or is_noelle
            is_collab = is_gojo or is_sukuna or is_bc or is_limited_wheel
            is_equipped = bkey in equipped_set
            can_afford = (not is_equipped) and (used_pts + t_pts <= max_points) and (len(selected_squad) < 16)

            col = local_i % cols
            row = local_i // cols
            crect = pygame.Rect(sx0 + col * (card_w + gap_x), sy0 + row * (card_h + gap_y), card_w, card_h)
            hov = crect.collidepoint(mouse_pos)
            if hov:
                hovered_key = bkey

            buttons.append(Button(crect, "", action="open_shop_wheel" if is_locked else f"sel_add:{bkey}"))

            if is_gojo:
                c_top, c_bot = (42, 34, 78), (18, 14, 40)
            elif is_sukuna:
                c_top, c_bot = (66, 20, 32), (30, 8, 16)
            elif is_yami:
                c_top, c_bot = (46, 22, 74), (18, 10, 34)
            elif is_yuno:
                c_top, c_bot = (16, 56, 40), (8, 26, 20)
            elif is_asta:
                c_top, c_bot = (56, 14, 24), (20, 6, 12)
            elif is_noelle:
                c_top, c_bot = (14, 48, 88), (8, 20, 44)
            else:
                c_top, c_bot = t_info["bg_top"], t_info["bg_bot"]

            border = (118, 255, 168) if is_equipped else (WHITE if hov else t_col)
            draw_r = _draw_golden_card(
                surface,
                crect,
                c_top,
                c_bot,
                border_col=border,
                hovered=hov,
                anim_time=anim_time + local_i * 0.25,
                shine=(is_collab and hov) or is_equipped,
                radius=13,
                alpha=238,
            )

            # Top-Left: Compact # / Collab tag | Top-Right: Crisp Colored Tier + Point Cost Pill (ZERO OVERLAP!)
            if is_bc:
                draw_star(surface, draw_r.x + 12, draw_r.y + 15, 5.5, filled=not is_locked)
                surface.blit(get_font(9, bold=True).render("X CLOVER", True, (96, 255, 178) if not is_locked else (212, 168, 255)), (draw_r.x + 20, draw_r.y + 10))
            elif is_gojo or is_sukuna:
                draw_star(surface, draw_r.x + 12, draw_r.y + 15, 5.5, filled=not is_locked)
                jc = (148, 242, 255) if is_gojo else (255, 134, 138)
                surface.blit(get_font(9, bold=True).render("X JJK", True, jc), (draw_r.x + 20, draw_r.y + 10))
            else:
                surface.blit(get_font(11, bold=True).render(f"#{g_num}", True, (186, 198, 224)), (draw_r.x + 10, draw_r.y + 9))

            draw_tier_pill(surface, draw_r.right - 8, draw_r.y + 7, bkey, align_right=True, font_size=9)

            # Animated bird portrait circle framed cleanly by its Tier Color!
            px, py = draw_r.centerx, draw_r.y + 58
            if is_collab or is_equipped or hov or t_name == "Legendary":
                draw_rotating_halo(surface, px, py, 31, color=t_col, anim_time=anim_time + local_i * 0.3, spokes=8, speed=1.1 if hov else 0.7)
            circ_bg = (16, 18, 38) if is_gojo else ((28, 10, 18) if is_sukuna else ((14, 8, 28) if is_yami else ((8, 28, 20) if is_yuno else ((18, 6, 12) if is_asta else ((10, 24, 48) if is_noelle else (16, 18, 32))))))
            pygame.draw.circle(surface, circ_bg, (px, py), 27)
            pygame.draw.circle(surface, (118, 255, 168) if is_equipped else t_col, (px, py), 27, 2)
            blink_now = (not hov) and (((anim_time + local_i * 0.73) % 3.8) < 0.13)
            n_preview_form = ("normal", "valkyrie", "undine", "leviathan")[int((anim_time + (1.6 if hov else 0.0)) // 1.7) % 4]
            draw_bird_artwork(
                surface,
                bkey,
                px,
                py + (int(math.sin(anim_time * 8.0) * 2.5) if hov else 0),
                min(18.5, cls.base_radius * 0.85),
                state={
                    "wing_flap": math.sin(anim_time * (16.0 if hov else 5.0) + local_i) * (22.0 if hov else 10.0),
                    "war_cry": hov,
                    "six_eyes": is_gojo and (hov or (anim_time % 3.5) > 2.0),
                    "dark_magic": is_yami and (hov or (anim_time % 3.4) > 1.8),
                    "spirit_dive": is_yuno and (hov or (anim_time % 3.6) > 1.8),
                    "devil_union": (is_asta or is_yami) and (hov or (anim_time % 3.6) > 1.8),
                    "noelle_form": n_preview_form if is_noelle else "normal",
                    "blink": blink_now,
                    "anim_t": anim_time + local_i * 0.4,
                },
            )

            # Name, Ability, Strength
            if is_gojo:
                name_s = render_outlined_text(cls.name, get_font(15, bold=True), (158, 244, 255), outline_width=1)
                ab_s = get_font(12, bold=True).render("Domain Expansion (3 Arts)", True, (224, 136, 255))
                str_s = get_font(10, bold=True).render("Void • Barriers • Hollow Purple", True, (186, 232, 255))
            elif is_sukuna:
                name_s = render_outlined_text(cls.name, get_font(15, bold=True), (255, 118, 128), outline_width=1)
                ab_s = get_font(12, bold=True).render("Domain Expansion (2 Arts)", True, (255, 168, 62))
                str_s = get_font(10, bold=True).render("Malevolent Shrine • Divine Flame", True, (255, 198, 186))
            elif is_yami:
                name_s = render_outlined_text(cls.name, get_font(15, bold=True), (255, 224, 108), outline_width=1)
                ab_s = get_font(11, bold=True).render("Dark Magic / Devil Union: Adramelech", True, (216, 138, 255))
                str_s = get_font(10, bold=True).render("Final Equinox • Death Thrust • Black Moon", True, (242, 218, 255))
            elif is_yuno:
                name_s = render_outlined_text(cls.name, get_font(14, bold=True), (112, 255, 178), outline_width=1)
                ab_s = get_font(11, bold=True).render("Wind Magic / Spirit Dive (4 Cards)", True, GOLD)
                str_s = get_font(10, bold=True).render("Euros • Zypher • Boreas • Storm", True, (176, 255, 214))
            elif is_asta:
                name_s = render_outlined_text(cls.name, get_font(15, bold=True), (255, 78, 92), outline_width=1)
                ab_s = get_font(11, bold=True).render("Anti-Magic / Devil Union (3 Cards)", True, GOLD)
                str_s = get_font(10, bold=True).render("Equinox • Black Meteor • Hurricane", True, (255, 164, 174))
            elif is_noelle:
                name_s = render_outlined_text(cls.name, get_font(15, bold=True), (88, 228, 255), outline_width=1)
                ab_s = get_font(11, bold=True).render("Water Magic • 3 Transform Cards!", True, GOLD)
                str_s = get_font(10, bold=True).render("Valkyrie • Undine • Leviathan", True, (156, 244, 255))
            else:
                name_s = render_outlined_text(f"{cls.name} ({cls.classification})", get_font(14, bold=True), WHITE, outline_width=1)
                ab_s = get_font(12, bold=True).render(cls.ability_name, True, t_col)
                str_s = get_font(11, bold=False).render(cls.strength_hint, True, (186, 224, 252))
            surface.blit(name_s, name_s.get_rect(center=(draw_r.centerx, draw_r.y + 102)))
            surface.blit(ab_s, ab_s.get_rect(center=(draw_r.centerx, draw_r.y + 122)))
            surface.blit(str_s, str_s.get_rect(center=(draw_r.centerx, draw_r.y + 141)))

            # Subtle dim overlay if unaffordable (drawn on a separate SRCALPHA surface!)
            if (not is_locked) and (not is_equipped) and (not can_afford):
                dim_c = pygame.Surface((draw_r.w, draw_r.h), pygame.SRCALPHA)
                pygame.draw.rect(dim_c, (10, 10, 20, 88), (0, 0, draw_r.w, draw_r.h), border_radius=13)
                surface.blit(dim_c, draw_r.topleft)

            # Crisp Bottom Status Pill (EQUIPPED / + EQUIP X PT / NEED X PT / LOCKED)
            cta_r = pygame.Rect(draw_r.x + 10, draw_r.bottom - 28, draw_r.w - 20, 21)
            if is_locked:
                lk_o = pygame.Surface((draw_r.w, draw_r.h), pygame.SRCALPHA)
                pygame.draw.rect(lk_o, (10, 12, 24, 118), (0, 0, draw_r.w, draw_r.h), border_radius=13)
                surface.blit(lk_o, draw_r.topleft)
                pygame.draw.rect(surface, (46, 28, 72), cta_r, border_radius=7)
                pygame.draw.rect(surface, (186, 122, 255), cta_r, 1, border_radius=7)
                a_s = get_font(10, bold=True).render("WIN IN COLLAB WHEEL!", True, (242, 212, 255))
            elif is_equipped:
                pygame.draw.rect(surface, (22, 118, 66), cta_r, border_radius=7)
                pygame.draw.rect(surface, (132, 255, 178), cta_r, 1, border_radius=7)
                a_s = get_font(10, bold=True).render("EQUIPPED  (CLICK TO REMOVE)", True, WHITE)
            elif can_afford:
                pygame.draw.rect(surface, (28, 42, 62), cta_r, border_radius=7)
                pygame.draw.rect(surface, t_col, cta_r, 1, border_radius=7)
                a_s = get_font(10, bold=True).render(f"+ EQUIP  ({t_pts} PT)", True, (156, 252, 176))
            else:
                pygame.draw.rect(surface, (42, 22, 30), cta_r, border_radius=7)
                pygame.draw.rect(surface, (154, 78, 86), cta_r, 1, border_radius=7)
                a_s = get_font(10, bold=True).render(f"NEED {t_pts} PT  ({rem_pts} LEFT)", True, (246, 152, 152))
            surface.blit(a_s, a_s.get_rect(center=cta_r.center))

        # Populate spotlight / flash / active category status bar
        if flash_msg:
            fl_s = render_outlined_text(flash_msg, get_font(13, bold=True), (255, 224, 138), outline_width=1)
            surface.blit(fl_s, fl_s.get_rect(center=info_rect.center))
        elif hovered_key is not None:
            cls = BIRD_CLASSES[hovered_key]
            ht_info = get_bird_tier_info(hovered_key)
            ht_tag = f"[{ht_info['name'].upper()} • {ht_info['points']} PT]"
            if hovered_key == "gojo":
                sp_txt = f"{ht_tag} GOJO SATORU — Domain Expansion (3 Arts): Infinite Void | Modified Barriers | Hollow Purple!"
                sp_col = (158, 244, 255)
            elif hovered_key == "sukuna":
                sp_txt = f"{ht_tag} CURSED SUKUNA — Domain Expansion (2 Arts): Malevolent Shrine (10s Storm) | Divine Flame (Fuga)!"
                sp_col = (255, 128, 132)
            elif hovered_key == "yami":
                sp_txt = f"{ht_tag} YAMI — Normal: Equinox | 5s Black Moon • Click on Slingshot -> DEVIL UNION: ADRAMELECH!"
                sp_col = (255, 228, 128)
            elif hovered_key == "yuno":
                sp_txt = f"{ht_tag} YUNO GRINBERRYALL — Swift White Bow | Click on Slingshot -> SPIRIT DIVE (Euros, Zypher, Boreas, Storm)!"
                sp_col = (116, 255, 184)
            elif hovered_key == "asta":
                sp_txt = f"{ht_tag} ASTA — Demon Slayer Sword | Click on Slingshot -> DEVIL UNION (Infinite Slash, Meteor, Hurricane)!"
                sp_col = (255, 92, 108)
            elif hovered_key == "noelle":
                sp_txt = f"{ht_tag} NOELLE SILVA — Click on Slingshot for 3 Forms: Water Valkyrie | Spirit Dive Undine | Spirit Dive Leviathan!"
                sp_col = (108, 238, 255)
            else:
                sp_txt = f"{ht_tag} {cls.name.upper()} ({cls.classification}) — {cls.ability_name}: {cls.ability_hint} • [{cls.strength_hint}]"
                sp_col = ht_info["color"]
            sp_fs = 12
            sp_s = get_font(sp_fs, bold=True).render(sp_txt, True, sp_col)
            while sp_s.get_width() > info_rect.w - 28 and sp_fs > 10:
                sp_fs -= 1
                sp_s = get_font(sp_fs, bold=True).render(sp_txt, True, sp_col)
            surface.blit(sp_s, sp_s.get_rect(center=info_rect.center))
        else:
            st_num = campaign_level.number if (is_camp and campaign_level is not None) else wave
            ch_prev = get_challenge_for_level(st_num, is_endless=(not is_camp))
            ch_col = tuple(ch_prev.get("color", GOLD))
            if is_camp and campaign_level is not None and getattr(campaign_level, "star_tasks", None):
                t_shorts = " | ".join(f"*{t['short']}" for t in campaign_level.star_tasks[:3])
                idle_txt = f"CHALLENGE #{ch_prev['id']}/50: {ch_prev['name']} ({ch_prev['desc']})   •   3-STAR TASKS: {t_shorts}"
            else:
                idle_txt = f"CHALLENGE #{ch_prev['id']}/50: {ch_prev['name']} — {ch_prev['desc']}   •   Hover any bird for skills!"
            id_fs = 12
            id_s = get_font(id_fs, bold=True).render(idle_txt, True, ch_col)
            while id_s.get_width() > info_rect.w - 24 and id_fs > 9:
                id_fs -= 1
                id_s = get_font(id_fs, bold=True).render(idle_txt, True, ch_col)
            if id_s.get_width() > info_rect.w - 24:
                short_idle = f"CHALLENGE #{ch_prev['id']}/50: {ch_prev['name']} — {ch_prev['desc']}"
                id_s = get_font(11, bold=True).render(short_idle, True, ch_col)
            surface.blit(id_s, id_s.get_rect(center=info_rect.center))

        # 5. Dynamic Filtered Page Selector Bar
        cx = SCREEN_WIDTH // 2
        btn_w = 50
        gap_p = 8
        total_pw = num_pages * btn_w + (num_pages - 1) * gap_p
        px0 = cx - total_pw // 2
        prev_b = Button(pygame.Rect(px0 - 130, 628, 118, 42), "< PREV", color=(76, 92, 126), font_size=16, action="sel_prev")
        next_b = Button(pygame.Rect(px0 + total_pw + 12, 628, 118, 42), "NEXT >", color=(76, 92, 126), font_size=16, action="sel_next")
        prev_b.draw(surface, mouse_pos, anim_time=anim_time)
        next_b.draw(surface, mouse_pos, anim_time=anim_time)
        buttons.extend([prev_b, next_b])

        for p in range(num_pages):
            pr = pygame.Rect(px0 + p * (btn_w + gap_p), 628, btn_w, 42)
            col = (214, 146, 24) if (p == page_idx and is_camp) else ((156, 68, 224) if p == page_idx else (52, 62, 86))
            pb = Button(pr, f"{p + 1}", color=col, font_size=18, action=f"sel_page:{p}", shine=(p == page_idx))
            pb.draw(surface, mouse_pos, anim_time=anim_time)
            buttons.append(pb)

        return buttons

    def draw_campaign_map(
        self,
        surface: pygame.Surface,
        levels: list[Level],
        best_stars: dict[int, int],
        best_scores: dict[int, int],
        mouse_pos: tuple[int, int],
        page: int = 0,
        anim_time: float = 0.0,
        max_unlocked_level: int | None = None,
    ) -> list[Button]:
        """GODLY GOLDEN 500-LEVEL CAMPAIGN CHRONICLE MAP WITH STRICT SEQUENTIAL PROGRESSION LOCKS!"""
        draw_godly_backdrop(surface, anim_time, accent=GOLD, ray_center=(640, 62), stars=28, darkness=204)

        total_levels = len(levels)
        max_unl = int(max_unlocked_level) if max_unlocked_level is not None else min(total_levels, (max(best_stars.keys()) if best_stars else 0) + 1)
        total_pages = max(1, (total_levels + 9) // 10)
        page_idx = max(0, min(total_pages - 1, int(page)))
        start_idx = page_idx * 10
        end_idx = min(total_levels, start_idx + 10)
        chapter_title = get_campaign_chapter_name(start_idx + 1)
        total_stars = sum(best_stars.values())

        draw_godly_header_banner(
            surface,
            SCREEN_WIDTH // 2,
            34,
            f"CAMPAIGN CHRONICLE  —  {total_levels} LEVELS",
            f"{chapter_title.upper()}  •  Levels {start_idx + 1}-{end_idx} (Page {page_idx + 1}/{total_pages})  •  {total_stars:,}/{total_levels * 3:,} Stars  •  Click Level to Pick Squad!",
            anim_time=anim_time,
            accent=GOLD,
            title_size=30,
        )

        buttons: list[Button] = [self.campaign_back_btn, self.campaign_guide_btn]
        self.campaign_back_btn.draw(surface, mouse_pos, anim_time=anim_time)
        self.campaign_guide_btn.draw(surface, mouse_pos, anim_time=anim_time)

        # Crisp 2x5 Grid (10 levels per page × 50 pages = 500 Levels!)
        card_w = 228
        card_h = 224
        gap_x = 16
        gap_y = 18
        total_w = 5 * card_w + 4 * gap_x
        start_x = (SCREEN_WIDTH - total_w) // 2
        start_y = 104

        # Animated Golden Journey Connectors flowing between cards!
        for row_c in range(2):
            cy_p = start_y + row_c * (card_h + gap_y) + card_h // 2
            for col_c in range(4):
                x0_p = start_x + col_c * (card_w + gap_x) + card_w
                x1_p = x0_p + gap_x
                pygame.draw.line(surface, (156, 114, 32), (x0_p, cy_p), (x1_p, cy_p), 4)
                pulse_x = int(x0_p + ((anim_time * 32.0 + col_c * 4.0) % max(1, gap_x)))
                pygame.draw.circle(surface, (255, 244, 174), (pulse_x, cy_p), 3)

        for local_i in range(end_idx - start_idx):
            idx = start_idx + local_i
            lvl = levels[idx]
            row = local_i // 5
            col = local_i % 5
            rect = pygame.Rect(start_x + col * (card_w + gap_x), start_y + row * (card_h + gap_y), card_w, card_h)
            is_locked_lvl = lvl.number > max_unl
            hovered = (not is_locked_lvl) and rect.collidepoint(mouse_pos)
            if not is_locked_lvl:
                buttons.append(Button(rect, "", action=f"level:{idx}"))

            is_boss = bool(lvl.is_boss_level)
            is_mb = bool(lvl.is_miniboss_level)
            lvl_budget = get_squad_point_budget(lvl.number, is_boss=is_boss, is_miniboss=is_mb)

            if is_boss:
                bcfg = get_boss_design(lvl.boss_design_id)
                pulse_b = 0.5 + 0.5 * math.sin(anim_time * 5.2 + idx)
                c_top, c_bot = (78, 22, 34), (36, 10, 18)
                border = (255, int(132 + 98 * pulse_b), int(58 + 38 * pulse_b)) if hovered else bcfg["aura_color"]
            elif is_mb:
                c_top, c_bot = (66, 42, 86), (28, 16, 46)
                border = (255, 236, 128) if hovered else (255, 186, 56)
            else:
                c_top, c_bot = (34, 30, 58), (18, 16, 32)
                border = (255, 236, 128) if hovered else (188, 148, 56)

            draw_r = _draw_golden_card(
                surface,
                rect,
                c_top,
                c_bot,
                border_col=border,
                hovered=hovered,
                anim_time=anim_time + local_i * 0.2,
                shine=(is_boss or is_mb or hovered),
                radius=15,
                alpha=238,
            )
            if is_boss or is_mb:
                _draw_golden_corner_filigree(surface, draw_r, color=GOLD, size=10)

            if is_boss:
                # COLOSSAL BOSS RAID CARD (Every 10th Level: BOSS + ESCORTS + ROYAL CHEST!)
                badge_r = pygame.Rect(draw_r.x + 12, draw_r.y + 8, draw_r.w - 24, 22)
                pygame.draw.rect(surface, (196, 32, 46), badge_r, border_radius=7)
                pygame.draw.rect(surface, GOLD, badge_r, 1, border_radius=7)
                b_tag = get_font(10, bold=True).render(f"BOSS RAID LV.{lvl.number} • CHEST!", True, WHITE)
                surface.blit(b_tag, b_tag.get_rect(center=badge_r.center))

                nm_s = render_outlined_text(lvl.boss_name[:24], get_font(13, bold=True), GOLD, outline_width=1)
                surface.blit(nm_s, nm_s.get_rect(center=(draw_r.centerx, draw_r.y + 44)))

                # Live Colossal Boss Portrait with rotating crimson-gold halo!
                draw_rotating_halo(surface, draw_r.centerx, draw_r.y + 98, 34, color=border, anim_time=anim_time + idx * 0.2, spokes=10, speed=1.15)
                draw_boss_pig_artwork(
                    surface,
                    draw_r.centerx,
                    draw_r.y + 98 + (int(math.sin(anim_time * 5.0 + idx) * 3) if hovered else 0),
                    24.0,
                    boss_design_id=lvl.boss_design_id,
                    is_miniboss=False,
                    anim_phase=anim_time + idx * 0.4,
                )

                earned = best_stars.get(lvl.number, 0)
                for s in range(3):
                    sc_st = (1.0 + 0.1 * math.sin(anim_time * 4.0 + s)) if (s < earned) else 1.0
                    draw_star(surface, draw_r.centerx + (s - 1) * 32, draw_r.y + 150, 12, filled=(s < earned), scale=sc_st)

                hp_s = render_outlined_text(f"HP: {int(lvl.boss_hp):,}", get_font(14, bold=True), (255, 146, 122), outline_width=1)
                surface.blit(hp_s, hp_s.get_rect(center=(draw_r.centerx, draw_r.y + 180)))
                sub_b = get_font(10, bold=True).render(f"BUDGET {lvl_budget} PTS • ROYAL CHEST", True, (255, 224, 142))
                surface.blit(sub_b, sub_b.get_rect(center=(draw_r.centerx, draw_r.y + 204)))
            else:
                if is_mb:
                    num_lbl = f"LVL {lvl.number} • MINI-BOSS!"
                    num_col = (255, 206, 78)
                    disp_title = lvl.boss_name[:22] if lvl.boss_name else lvl.name[:22]
                else:
                    num_lbl = f"LEVEL {lvl.number} • {lvl.stories}F"
                    num_col = GOLD
                    disp_title = lvl.name[:23]
                num_s = render_outlined_text(num_lbl, get_font(13, bold=True), num_col, outline_width=1)
                name_s = render_outlined_text(disp_title, get_font(13, bold=True), WHITE, outline_width=1)
                surface.blit(num_s, num_s.get_rect(center=(draw_r.centerx, draw_r.y + 20)))
                surface.blit(name_s, name_s.get_rect(center=(draw_r.centerx, draw_r.y + 42)))

                if is_mb:
                    draw_rotating_halo(surface, draw_r.x + 42, draw_r.y + 92, 25, color=GOLD, anim_time=anim_time + idx * 0.2, spokes=8, speed=1.0)
                    draw_boss_pig_artwork(
                        surface,
                        draw_r.x + 42,
                        draw_r.y + 92,
                        18.0,
                        boss_design_id=lvl.boss_design_id,
                        is_miniboss=True,
                        anim_phase=anim_time + idx * 0.3,
                    )
                    preview = lvl.birds[:4]
                    ix0 = draw_r.x + 88
                    for j, bkey in enumerate(preview):
                        draw_bird_artwork(
                            surface,
                            bkey,
                            ix0 + j * 34,
                            draw_r.y + 92 + (int(math.sin(anim_time * 6.0 + j) * 2) if hovered else 0),
                            11.5,
                            state={"wing_flap": math.sin(anim_time * 6.0 + j) * 12.0, "anim_t": anim_time + j * 0.35},
                        )
                else:
                    preview = lvl.birds[:6]
                    step_i = 32 if len(preview) <= 5 else 29
                    ix0 = draw_r.centerx - (len(preview) - 1) * step_i // 2
                    for j, bkey in enumerate(preview):
                        draw_bird_artwork(
                            surface,
                            bkey,
                            ix0 + j * step_i,
                            draw_r.y + 90 + (int(math.sin(anim_time * 6.0 + j) * 2) if hovered else 0),
                            11.5,
                            state={"wing_flap": math.sin(anim_time * 6.0 + j) * 12.0, "anim_t": anim_time + j * 0.35},
                        )

                earned = best_stars.get(lvl.number, 0)
                for s in range(3):
                    sc_st = (1.0 + 0.1 * math.sin(anim_time * 4.0 + s)) if (s < earned) else 1.0
                    draw_star(surface, draw_r.centerx + (s - 1) * 32, draw_r.y + 138, 12, filled=(s < earned), scale=sc_st)

                best = best_scores.get(lvl.number, 0)
                meta = f"Best: {best:,} • {lvl_budget} PTS" if best > 0 else f"{len(lvl.pigs)} Pigs • Budget {lvl_budget} PTS • {lvl.durability_scale:.2f}x"
                m_s = get_font(11, bold=True).render(meta, True, (224, 232, 248))
                surface.blit(m_s, m_s.get_rect(center=(draw_r.centerx, draw_r.y + 172)))

                wd_lbl = f"BOSS CHEST • W#{lvl.wall_design_id}" if is_mb else f"W#{lvl.wall_design_id}: {lvl.wall_design_name[:18]}"
                th = get_font(11, bold=True).render(wd_lbl, True, (255, 214, 118) if is_mb else (178, 218, 250))
                surface.blit(th, th.get_rect(center=(draw_r.centerx, draw_r.y + 196)))

            if is_locked_lvl:
                lk_s = pygame.Surface((draw_r.w, draw_r.h), pygame.SRCALPHA)
                pygame.draw.rect(lk_s, (10, 10, 22, 178), (0, 0, draw_r.w, draw_r.h), border_radius=15)
                surface.blit(lk_s, draw_r.topleft)
                # Crisp padlock icon in center
                lx, ly = draw_r.centerx, draw_r.centery - 10
                pygame.draw.arc(surface, (196, 206, 232), (lx - 13, ly - 24, 26, 24), 0.0, math.pi, 4)
                pygame.draw.rect(surface, (62, 68, 96), (lx - 18, ly - 10, 36, 28), border_radius=6)
                pygame.draw.rect(surface, (196, 206, 232), (lx - 18, ly - 10, 36, 28), 2, border_radius=6)
                pygame.draw.circle(surface, GOLD, (lx, ly + 3), 4)
                l_t1 = render_outlined_text("LOCKED", get_font(15, bold=True), (255, 138, 138), outline_width=1)
                l_t2 = get_font(11, bold=True).render(f"PASS LVL {lvl.number - 1} FIRST", True, (218, 226, 246))
                surface.blit(l_t1, l_t1.get_rect(center=(draw_r.centerx, ly + 36)))
                surface.blit(l_t2, l_t2.get_rect(center=(draw_r.centerx, ly + 56)))

        # Bottom Forged Gold Pagination Controls
        cx = SCREEN_WIDTH // 2
        nav_y = 584
        b_m50 = Button(pygame.Rect(cx - 344, nav_y, 96, 40), "<< -50", color=(74, 82, 118), font_size=15, action="camp_m50")
        b_prev = Button(pygame.Rect(cx - 240, nav_y, 122, 40), "< PREV 10", color=(66, 94, 140), font_size=15, action="camp_prev")
        b_next = Button(pygame.Rect(cx + 118, nav_y, 122, 40), "NEXT 10 >", color=(66, 94, 140), font_size=15, action="camp_next")
        b_p50 = Button(pygame.Rect(cx + 248, nav_y, 96, 40), "+50 >>", color=(74, 82, 118), font_size=15, action="camp_p50")
        for nb in (b_m50, b_prev, b_next, b_p50):
            nb.draw(surface, mouse_pos, anim_time=anim_time)
            buttons.append(nb)

        pill = pygame.Rect(cx - 108, nav_y, 216, 40)
        _draw_golden_card(surface, pill, (36, 28, 54), (18, 14, 30), border_col=GOLD, hovered=False, anim_time=anim_time, radius=11, alpha=238)
        p_lbl = render_outlined_text(f"PAGE {page_idx + 1} / {total_pages}", get_font(16, bold=True), GOLD, outline_width=1)
        surface.blit(p_lbl, p_lbl.get_rect(center=pill.center))

        # Row 2: 10 Chapter Quick-Jump Medallions (Chapters 1–10 covering all 500 levels!)
        ch_w = 114
        ch_gap = 8
        ch_x0 = (SCREEN_WIDTH - (10 * ch_w + 9 * ch_gap)) // 2
        cur_ch = page_idx // 5
        for ci, (lo, hi, _) in enumerate(CAMPAIGN_CHAPTERS):
            cr = pygame.Rect(ch_x0 + ci * (ch_w + ch_gap), 636, ch_w, 40)
            col_c = (212, 142, 24) if ci == cur_ch else (44, 42, 72)
            cb = Button(cr, f"Ch{ci + 1}: {lo}-{hi}", color=col_c, font_size=12, action=f"camp_page:{ci * 5}", shine=(ci == cur_ch))
            cb.draw(surface, mouse_pos, anim_time=anim_time)
            buttons.append(cb)

        return buttons

    def draw_bird_guide(self, surface: pygame.Surface, page: int, mouse_pos: tuple[int, int], anim_time: float = 0.0) -> list[Button]:
        """GODLY GOLDEN CELESTIAL CODEX — ALL 56 BIRD CLASSIFICATIONS!"""
        draw_godly_backdrop(surface, anim_time, accent=(118, 218, 255), ray_center=(640, 56), stars=26, darkness=208)

        panel = pygame.Rect(30, 20, SCREEN_WIDTH - 60, 680)
        _draw_golden_card(surface, panel, (24, 20, 42), (12, 10, 24), border_col=GOLD, hovered=False, anim_time=anim_time, radius=20, alpha=234)
        _draw_golden_corner_filigree(surface, panel, color=GOLD, size=18)

        num_pages = max(1, (len(BIRD_ORDER) + 9) // 10)
        page_idx = page % num_pages
        start_i = page_idx * 10
        slice_keys = BIRD_ORDER[start_i : start_i + 10]

        draw_godly_header_banner(
            surface,
            SCREEN_WIDTH // 2,
            48,
            f"COSMIC BIRDS CODEX  ({len(BIRD_ORDER)} CLASSES)",
            f"Page {page_idx + 1}/{num_pages}  •  Common 1PT (Gray)  •  Rare 2PT (Blue)  •  Epic 3PT (Green)  •  Exotic 4PT (Purple)  •  Legendary 5PT (Yellow)",
            anim_time=anim_time,
            accent=GOLD,
            title_size=26,
        )

        # Crisp 2x5 Grid (10 birds per page × 6 pages = 56 birds!)
        cols = 2
        card_w = 580
        card_h = 92
        gap_x = 18
        gap_y = 10
        sx0 = (SCREEN_WIDTH - (cols * card_w + gap_x)) // 2
        sy0 = 110

        noelle_guide_form = ("normal", "valkyrie", "undine", "leviathan")[int(anim_time // 1.9) % 4]
        for local_i, bkey in enumerate(slice_keys):
            g_num = start_i + local_i + 1
            cls = BIRD_CLASSES[bkey]
            is_gojo = bkey == "gojo"
            is_sukuna = bkey == "sukuna"
            is_yami = bkey == "yami"
            is_yuno = bkey == "yuno"
            is_asta = bkey == "asta"
            is_noelle = bkey == "noelle"
            is_bc = is_yami or is_yuno or is_asta or is_noelle
            is_collab = is_gojo or is_sukuna or is_bc
            is_div = bkey in ("solaris", "seraph", "zeus", "hades", "athena", "chronos", "aether")
            col = local_i % cols
            row = local_i // cols
            rx = sx0 + col * (card_w + gap_x)
            ry = sy0 + row * (card_h + gap_y)
            crect = pygame.Rect(rx, ry, card_w, card_h)
            hov_c = crect.collidepoint(mouse_pos)

            t_info_g = get_bird_tier_info(bkey)
            t_col_g = t_info_g["color"]
            c_top = (38, 30, 68) if is_gojo else ((58, 18, 30) if is_sukuna else ((38, 20, 62) if is_yami else ((16, 50, 38) if is_yuno else ((48, 14, 24) if is_asta else ((16, 42, 76) if is_noelle else t_info_g["bg_top"])))))
            c_bot = (18, 14, 36) if is_gojo else ((26, 8, 16) if is_sukuna else ((18, 10, 32) if is_yami else ((8, 24, 18) if is_yuno else ((22, 6, 12) if is_asta else ((8, 20, 42) if is_noelle else t_info_g["bg_bot"])))))
            c_bd = t_col_g
            dr_c = _draw_golden_card(surface, crect, c_top, c_bot, border_col=WHITE if hov_c else c_bd, hovered=hov_c, anim_time=anim_time + local_i * 0.25, shine=(is_collab and hov_c), radius=12, alpha=238)

            px, py = dr_c.x + 44, dr_c.y + card_h // 2
            if is_collab or is_div or hov_c:
                draw_rotating_halo(surface, px, py, 33, color=c_bd, anim_time=anim_time + local_i * 0.3, spokes=8, speed=1.0)
            p_bg = (16, 18, 38) if is_gojo else ((28, 10, 18) if is_sukuna else ((14, 8, 28) if is_yami else ((8, 26, 20) if is_yuno else ((18, 6, 12) if is_asta else ((10, 24, 48) if is_noelle else (20, 22, 38))))))
            pygame.draw.circle(surface, p_bg, (px, py), 29)
            pygame.draw.circle(surface, c_bd, (px, py), 29, 2)
            blink_now = ((anim_time + local_i * 0.81) % 3.9) < 0.13
            draw_bird_artwork(
                surface,
                bkey,
                px,
                py,
                min(19.0, cls.base_radius * 0.86),
                state={
                    "wing_flap": math.sin(anim_time * 5.4 + local_i * 0.7) * 12.0,
                    "six_eyes": is_gojo and (anim_time % 3.6) > 1.8,
                    "dark_magic": is_yami and (anim_time % 3.6) > 1.8,
                    "spirit_dive": is_yuno and (anim_time % 3.6) > 1.8,
                    "devil_union": (is_asta or is_yami) and (anim_time % 3.6) > 1.8,
                    "noelle_form": noelle_guide_form if is_noelle else "normal",
                    "blink": blink_now,
                    "anim_t": anim_time + local_i * 0.45,
                },
            )

            # Crisp Color-Coded Tier + Point Cost Pill in Top-Right of Codex Card!
            gt_pill = draw_tier_pill(surface, dr_c.right - 10, dr_c.y + 8, bkey, align_right=True, font_size=10)

            if is_bc:
                ttl = f"{g_num}. {cls.name}  •  Cosmic Bird X Black Clover"
            elif is_collab:
                ttl = f"{g_num}. {cls.name}  •  Cosmic Bird X Jujutsu Kaisen"
            else:
                ttl = f"{g_num}. {cls.name} ({cls.classification})"
            t_c = (148, 242, 255) if is_gojo else ((255, 118, 128) if is_sukuna else ((214, 148, 255) if is_yami else ((112, 255, 178) if is_yuno else ((255, 78, 92) if is_asta else ((88, 228, 255) if is_noelle else (GOLD if is_div else WHITE))))))
            name_surf = render_outlined_text(ttl, get_font(13 if is_collab else 15, bold=True), t_c, outline_width=1)
            surface.blit(name_surf, (dr_c.x + 86, dr_c.y + 10 if is_collab else dr_c.y + 8))
            if not is_collab:
                str_surf = get_font(12, bold=True).render(f"• {cls.strength_hint}", True, (166, 222, 255))
                if dr_c.x + 86 + name_surf.get_width() + 8 + str_surf.get_width() <= gt_pill.left - 8:
                    surface.blit(str_surf, (dr_c.x + 86 + name_surf.get_width() + 8, dr_c.y + 10))

            ab_c = (218, 146, 255) if is_gojo else ((255, 148, 56) if is_sukuna else GOLD)
            ab_surf = get_font(13, bold=True).render(f"Ability ({cls.ability_name}):", True, ab_c)
            surface.blit(ab_surf, (dr_c.x + 86, dr_c.y + 36))

            hint_surf = get_font(11 if is_bc else (12 if is_collab else 13), bold=False).render(cls.ability_hint, True, (232, 236, 248))
            surface.blit(hint_surf, (dr_c.x + 86, dr_c.y + 58))

        cx = SCREEN_WIDTH // 2
        btn_w = 46
        gap_p = 8
        total_pw = num_pages * btn_w + (num_pages - 1) * gap_p
        px0 = cx - total_pw // 2 - 42
        self.guide_prev_btn.rect = pygame.Rect(px0 - 126, 634, 116, 42)
        self.guide_next_btn.rect = pygame.Rect(px0 + total_pw + 10, 634, 116, 42)
        self.guide_close_btn.rect = pygame.Rect(px0 + total_pw + 138, 634, 150, 42)
        btns = [self.guide_prev_btn, self.guide_next_btn, self.guide_close_btn]
        for btn in btns:
            btn.draw(surface, mouse_pos, anim_time=anim_time)
        for p in range(num_pages):
            pr = pygame.Rect(px0 + p * (btn_w + gap_p), 634, btn_w, 42)
            col = (214, 146, 24) if p == page_idx else (48, 46, 76)
            pb = Button(pr, f"{p + 1}", color=col, font_size=17, action=f"guide_page:{p}", shine=(p == page_idx))
            pb.draw(surface, mouse_pos, anim_time=anim_time)
            btns.append(pb)
        return btns

    def draw_pause_screen(
        self,
        surface: pygame.Surface,
        level: Level,
        mode: str,
        mouse_pos: tuple[int, int],
        anim_time: float = 0.0,
        is_fullscreen: bool = False,
        graphics_quality: str = DEFAULT_GRAPHICS_QUALITY,
        fps: float = 60.0,
        frame_ms: float = 16.6,
    ) -> list[Button]:
        """GODLY GOLDEN SANCTUARY PAUSE DIALOG WITH 4-TIER GRAPHICS SELECTOR & LIVE FPS!"""
        draw_godly_backdrop(surface, anim_time, accent=GOLD, ray_center=(SCREEN_WIDTH // 2, 240), stars=20, darkness=176, rays=True)

        cx = SCREEN_WIDTH // 2
        panel = pygame.Rect(cx - 228, 96, 456, 514)
        _draw_golden_card(surface, panel, (28, 22, 48), (14, 10, 26), border_col=GOLD, hovered=False, anim_time=anim_time, radius=20, alpha=240)
        _draw_golden_corner_filigree(surface, panel, color=GOLD, size=16)

        # Floating Golden Crown Medallion crest atop the Pause Sanctuary!
        draw_rotating_halo(surface, cx, 94, 28, color=GOLD, anim_time=anim_time, spokes=10, speed=0.9)
        pygame.draw.circle(surface, (36, 22, 12), (cx, 94), 22)
        pygame.draw.circle(surface, GOLD, (cx, 94), 22, 2)
        _draw_golden_crown_icon(surface, cx, 96, scale=0.86)

        hdr = render_outlined_text("PAUSED", get_font(30, bold=True), GOLD, outline_color=(24, 14, 6), outline_width=3)
        sub_str = f"Endless • {level.name}" if mode == "endless" else f"Level {level.number}: {level.name}"
        sub = get_font(12, bold=True).render(sub_str, True, (232, 236, 248))
        surface.blit(hdr, hdr.get_rect(center=(cx, 138)))
        surface.blit(sub, sub.get_rect(center=(cx, 166)))

        # 4-Tier Graphics Quality Selector Row + Live FPS Readout inside Pause Sanctuary!
        fps_i = max(0, int(round(fps)))
        fps_col = (96, 255, 168) if fps_i >= 52 else ((255, 214, 78) if fps_i >= 35 else (255, 96, 108))
        g_lbl = get_font(11, bold=True).render("GRAPHICS QUALITY", True, (214, 224, 246))
        f_lbl = render_outlined_text(f"{fps_i} FPS • {frame_ms:.1f}ms", get_font(11, bold=True), fps_col, outline_width=1)
        surface.blit(g_lbl, (panel.x + 26, 184))
        surface.blit(f_lbl, (panel.right - 26 - f_lbl.get_width(), 184))

        gfx_btns: list[Button] = []
        row_x = panel.x + 24
        row_w = panel.w - 48
        gap_g = 6
        bw = (row_w - gap_g * 3) // 4
        for gi, qkey in enumerate(GRAPHICS_QUALITIES):
            qcfg = GRAPHICS_QUALITY_CFG[qkey]
            qcol = qcfg["color"]
            is_sel = (qkey == graphics_quality)
            qr = pygame.Rect(row_x + gi * (bw + gap_g), 204, bw, 34)
            q_hov = qr.collidepoint(mouse_pos)
            _draw_golden_card(
                surface,
                qr,
                (int(qcol[0] * 0.34), int(qcol[1] * 0.34), int(qcol[2] * 0.34)) if is_sel else (34, 30, 54),
                (int(qcol[0] * 0.16), int(qcol[1] * 0.16), int(qcol[2] * 0.16)) if is_sel else (18, 16, 32),
                border_col=WHITE if (is_sel or q_hov) else qcol,
                hovered=q_hov,
                anim_time=anim_time + gi * 0.25,
                shine=is_sel,
                radius=9,
                alpha=244 if is_sel else 212,
            )
            qt = render_outlined_text(qcfg["label"], get_font(10 if qkey == "ultra" else 11, bold=True), qcol if is_sel else (218, 224, 240), outline_width=1)
            surface.blit(qt, qt.get_rect(center=(qr.centerx, qr.centery - (1 if q_hov else 0))))
            gfx_btns.append(Button(qr, "", action=f"set_graphics:{qkey}"))

        self.pause_buttons[0].shine = True
        self.pause_buttons[1].label = "WINDOWED  (F11)" if is_fullscreen else "FULLSCREEN  (F11)"
        self.pause_buttons[1].color = (38, 138, 178) if is_fullscreen else (54, 96, 162)
        self.pause_buttons[2].shine = True
        self.pause_buttons[5].label = "EDIT BIRD SQUAD"
        for bi, btn in enumerate(self.pause_buttons):
            btn.rect = pygame.Rect(cx - 144, 250 + bi * 49, 288, 40)
            btn.draw(surface, mouse_pos, anim_time=anim_time)
        return gfx_btns + list(self.pause_buttons)

    def draw_potion_bag_overlay(
        self,
        surface: pygame.Surface,
        potions: dict[str, int],
        active_potions: set[str],
        bag_filter: str,
        bag_page: int,
        anim_time: float,
        mouse_pos: tuple[int, int],
    ) -> list[Button]:
        """GODLY IN-GAME POTION BAG OVERLAY — displays ALL owned Buff & Debuff Potions with 1-click USE!"""
        draw_godly_backdrop(surface, anim_time, accent=GOLD, ray_center=(SCREEN_WIDTH // 2, 180), stars=18, darkness=188, rays=True)
        buttons: list[Button] = []

        panel = pygame.Rect(88, 56, SCREEN_WIDTH - 176, SCREEN_HEIGHT - 112)
        _draw_golden_card(surface, panel, (26, 22, 48), (14, 10, 26), border_col=GOLD, hovered=False, anim_time=anim_time, radius=20, alpha=244)
        _draw_golden_corner_filigree(surface, panel, color=GOLD, size=18)

        owned_all = [p for p in POTIONS if int(potions.get(p["key"], 0)) > 0]
        owned_buffs = [p for p in owned_all if p["kind"] == "BUFF"]
        owned_debuffs = [p for p in owned_all if p["kind"] == "DEBUFF"]
        total_qty = sum(int(potions.get(p["key"], 0)) for p in owned_all)

        hdr = render_outlined_text(f"COSMIC POTION BAG  ({len(owned_all)} TYPES • {total_qty} OWNED)", get_font(24, bold=True), GOLD, outline_width=2)
        surface.blit(hdr, (panel.x + 26, panel.y + 18))

        close_b = Button(pygame.Rect(panel.right - 146, panel.y + 16, 122, 36), "CLOSE [B]", color=(164, 52, 62), font_size=14, action="toggle_potion_bag")
        close_b.draw(surface, mouse_pos, anim_time=anim_time)
        buttons.append(close_b)

        # Filter Tabs: ALL OWNED | BUFF POTIONS | DEBUFF POTIONS
        flt = bag_filter if bag_filter in ("all", "BUFF", "DEBUFF") else "all"
        tab_defs = [
            ("all",    f"ALL OWNED ({len(owned_all)})",     GOLD),
            ("BUFF",   f"BUFF POTIONS ({len(owned_buffs)})", (118, 248, 168)),
            ("DEBUFF", f"DEBUFF POTIONS ({len(owned_debuffs)})", (255, 162, 78)),
        ]
        for ti, (tkey, tlbl, tcol) in enumerate(tab_defs):
            tr = pygame.Rect(panel.x + 26 + ti * 232, panel.y + 64, 220, 34)
            is_sel = (tkey == flt)
            t_hov = tr.collidepoint(mouse_pos)
            _draw_golden_card(
                surface,
                tr,
                (64, 48, 22) if is_sel else (34, 28, 56),
                (32, 22, 10) if is_sel else (18, 14, 34),
                border_col=WHITE if (is_sel or t_hov) else tcol,
                hovered=t_hov,
                anim_time=anim_time,
                shine=is_sel,
                radius=10,
                alpha=242,
            )
            tt = render_outlined_text(tlbl, get_font(12, bold=True), WHITE if is_sel else tcol, outline_width=1)
            surface.blit(tt, tt.get_rect(center=tr.center))
            buttons.append(Button(tr, "", action=f"bag_filter:{tkey}"))

        # Filtered list & pagination (3x3 = 9 owned potions per page)
        shown = owned_all if flt == "all" else (owned_buffs if flt == "BUFF" else owned_debuffs)
        per_pg = 9
        num_pages = max(1, (len(shown) + per_pg - 1) // per_pg)
        p_idx = int(bag_page) % num_pages
        pg_items = shown[p_idx * per_pg : (p_idx + 1) * per_pg]

        if not pg_items:
            em1 = render_outlined_text("YOUR POTION BAG IS EMPTY!", get_font(24, bold=True), (255, 206, 128), outline_width=2)
            em2 = get_font(14, bold=True).render("Buy Buff & Debuff Potions (200 total!) in the Cosmic Shop or win them from Mystery Card Pulls!", True, (206, 222, 248))
            surface.blit(em1, em1.get_rect(center=(panel.centerx, panel.centery - 18)))
            surface.blit(em2, em2.get_rect(center=(panel.centerx, panel.centery + 18)))
        else:
            cols = 3
            cw = (panel.w - 76) // cols
            ch = 132
            gx, gy = 12, 12
            x0 = panel.x + 26
            y0 = panel.y + 112
            for idx, pot in enumerate(pg_items):
                r_i, c_i = idx // cols, idx % cols
                cr = pygame.Rect(x0 + c_i * (cw + gx), y0 + r_i * (ch + gy), cw, ch)
                pkey = pot["key"]
                qty = int(potions.get(pkey, 0))
                is_act = pkey in active_potions
                c_hov = cr.collidepoint(mouse_pos)
                _draw_golden_card(
                    surface,
                    cr,
                    (54, 42, 22) if is_act else (34, 28, 56),
                    (28, 20, 10) if is_act else (18, 14, 34),
                    border_col=GOLD if is_act else (WHITE if c_hov else pot["color"]),
                    hovered=c_hov,
                    anim_time=anim_time + idx * 0.25,
                    shine=is_act,
                    radius=12,
                    alpha=242,
                )
                draw_potion_flask(surface, cr.x + 34, cr.centery, pkey, radius=21.0, anim_time=anim_time + idx * 0.4)
                nm = render_outlined_text(pot["name"][:22], get_font(13, bold=True), pot["glow"], outline_width=1)
                surface.blit(nm, (cr.x + 66, cr.y + 10))
                # Qty + Kind pill
                qp = pygame.Rect(cr.right - 68, cr.y + 8, 60, 20)
                pygame.draw.rect(surface, (28, 92, 58) if pot["kind"] == "BUFF" else (112, 42, 62), qp, border_radius=6)
                pygame.draw.rect(surface, GOLD, qp, 1, border_radius=6)
                qt = get_font(11, bold=True).render(f"x{qty}", True, WHITE)
                surface.blit(qt, qt.get_rect(center=qp.center))

                sub_s = get_font(11, bold=True).render(f"{pot['kind']} • {pot['short']}", True, (226, 238, 255))
                surface.blit(sub_s, (cr.x + 66, cr.y + 34))
                desc_s = get_font(10, bold=False).render(pot["desc"][:46] + ("..." if len(pot["desc"]) > 46 else ""), True, (192, 208, 234))
                surface.blit(desc_s, (cr.x + 66, cr.y + 54))

                ub = Button(
                    pygame.Rect(cr.x + 66, cr.bottom - 38, cr.w - 78, 28),
                    "ACTIVE!" if is_act else f"USE POTION ({qty} LEFT)",
                    color=(186, 134, 24) if is_act else ((38, 164, 92) if pot["kind"] == "BUFF" else (196, 86, 38)),
                    font_size=11,
                    action=f"use_potion:{pkey}",
                    shine=(not is_act),
                )
                ub.draw(surface, mouse_pos, anim_time=anim_time)
                buttons.append(ub)

        # Bottom Pagination Controls for Bag
        nav_y = panel.bottom - 50
        p_prev = Button(pygame.Rect(panel.x + 26, nav_y, 118, 36), "< PREV", color=(68, 76, 118), font_size=14, action="bag_prev")
        p_next = Button(pygame.Rect(panel.right - 144, nav_y, 118, 36), "NEXT >", color=(68, 76, 118), font_size=14, action="bag_next")
        p_prev.draw(surface, mouse_pos, anim_time=anim_time)
        p_next.draw(surface, mouse_pos, anim_time=anim_time)
        buttons.extend([p_prev, p_next])
        pg_t = render_outlined_text(f"PAGE {p_idx + 1} / {num_pages}", get_font(15, bold=True), GOLD, outline_width=1)
        surface.blit(pg_t, pg_t.get_rect(center=(panel.centerx, nav_y + 18)))

        return buttons

    def draw_victory_screen(
        self,
        surface: pygame.Surface,
        level: Level,
        mode: str,
        destruction_score: int,
        bonus_score: int,
        unused_birds: int,
        stars: int,
        endless_total_score: int,
        next_wave_bonus_birds: int,
        is_last_level: bool,
        elapsed: float,
        mouse_pos: tuple[int, int],
        gold_earned: int = 0,
        emeralds_earned: int = 0,
        chest_opened: bool = False,
        star_tasks: list[dict] | None = None,
        already_claimed: bool = False,
    ) -> list[Button]:
        """GODLY GOLDEN VICTORY CELEBRATION WITH ANIMATED SUNBURST, BOUNCING STARS & LOOT VAULT!"""
        v_acc = (224, 148, 255) if (mode == "endless" and not level.is_boss_level) else GOLD
        draw_godly_backdrop(surface, elapsed, accent=v_acc, ray_center=(SCREEN_WIDTH // 2, 210), stars=38, darkness=186, rays=True)

        # Animated celebratory golden & emerald confetti sparkles drawn directly (zero 3.7MB SRCALPHA copy!)
        for ci in range(28):
            cx_c = int((ci * 97.3 + math.sin(elapsed * 2.1 + ci) * 34.0) % SCREEN_WIDTH)
            cy_c = int((elapsed * (44.0 + (ci % 5) * 14.0) + ci * 41.0) % SCREEN_HEIGHT)
            col_c = (255, 224, 82) if ci % 3 == 0 else ((92, 255, 178) if ci % 3 == 1 else (255, 148, 228))
            pygame.draw.polygon(surface, col_c, [(cx_c, cy_c - 4), (cx_c + 4, cy_c), (cx_c, cy_c + 4), (cx_c - 4, cy_c)])

        panel = pygame.Rect(SCREEN_WIDTH // 2 - 294, 84, 588, 574)
        _draw_golden_card(surface, panel, (30, 24, 52), (14, 10, 28), border_col=GOLD, hovered=False, anim_time=elapsed, radius=22, alpha=242)
        _draw_golden_corner_filigree(surface, panel, color=GOLD, size=20)

        # Rotating Golden Victory Crown Crest atop panel!
        draw_rotating_halo(surface, SCREEN_WIDTH // 2, 84, 38, color=GOLD, anim_time=elapsed, spokes=12, speed=1.15)
        pygame.draw.circle(surface, (46, 28, 10), (SCREEN_WIDTH // 2, 84), 28)
        pygame.draw.circle(surface, GOLD, (SCREEN_WIDTH // 2, 84), 28, 3)
        _draw_golden_crown_icon(surface, SCREEN_WIDTH // 2, 86, scale=1.08)

        if level.is_boss_level:
            hdr = render_outlined_text("COLOSSAL BOSS DEFEATED!", get_font(34, bold=True), GOLD, outline_color=(28, 12, 6), outline_width=3)
            sub = render_outlined_text(f"{level.boss_name} ({int(level.boss_hp):,} HP) Conquered!", get_font(17, bold=True), (255, 208, 142), outline_width=2)
        elif mode == "endless":
            hdr = render_outlined_text(f"WAVE {level.number} CLEARED!", get_font(40, bold=True), (232, 168, 255), outline_color=(24, 10, 44), outline_width=3)
            sub = render_outlined_text(f"{level.name} ({level.stories}F • W#{level.wall_design_id})", get_font(16, bold=True), WHITE, outline_width=2)
        else:
            hdr = render_outlined_text("LEVEL COMPLETE!", get_font(40, bold=True), GOLD, outline_color=(28, 14, 6), outline_width=3)
            sub = render_outlined_text(f"Level {level.number}/{CAMPAIGN_LEVEL_COUNT}: {level.name}", get_font(17, bold=True), WHITE, outline_width=2)
        surface.blit(hdr, hdr.get_rect(center=(SCREEN_WIDTH // 2, 144)))
        surface.blit(sub, sub.get_rect(center=(SCREEN_WIDTH // 2, 182)))

        star_positions = [
            (SCREEN_WIDTH // 2 - 118, 266, 40),
            (SCREEN_WIDTH // 2, 248, 48),
            (SCREEN_WIDTH // 2 + 118, 266, 40),
        ]
        for idx, (sx, sy, rad) in enumerate(star_positions):
            earned = idx < stars
            pop_t = max(0.0, min(1.0, (elapsed - idx * 0.24) / 0.28))
            if earned and pop_t > 0.0:
                draw_rotating_halo(surface, sx, sy, rad + 10, color=GOLD, anim_time=elapsed + idx * 0.7, spokes=8, speed=1.2)
                if pop_t < 0.95:
                    ring_r = int(rad + pop_t * 36)
                    rs = pygame.Surface((ring_r * 2 + 8, ring_r * 2 + 8), pygame.SRCALPHA)
                    pygame.draw.circle(rs, (255, 232, 118, int(190 * (1.0 - pop_t))), (ring_r + 4, ring_r + 4), ring_r, 3)
                    surface.blit(rs, (sx - ring_r - 4, sy - ring_r - 4))
                scale = 0.2 + 0.8 * pop_t + math.sin(pop_t * math.pi) * 0.24 + (0.04 * math.sin(elapsed * 4.5 + idx) if pop_t >= 1.0 else 0.0)
                draw_star(surface, sx, sy, rad, filled=True, scale=scale)
            else:
                draw_star(surface, sx, sy, rad, filled=False, scale=1.0)

        wave_total = destruction_score + bonus_score
        box = pygame.Rect(SCREEN_WIDTH // 2 - 256, 314, 512, 156)
        _draw_golden_card(surface, box, (26, 22, 44), (16, 14, 30), border_col=(186, 144, 52), hovered=False, anim_time=elapsed, radius=14, alpha=236)

        # 3 STAR TASKS BREAKDOWN (Stars earned by Tasks — NOT score points!)
        task_hdr = get_font(11, bold=True).render(f"STAR TASKS COMPLETED  ({stars}/3 STARS)", True, GOLD)
        surface.blit(task_hdr, (box.x + 16, box.y + 8))
        ch_id = int(getattr(level, "modifier_id", 0) or 0)
        ch_nm = str(getattr(level, "modifier_name", "") or "")
        if ch_nm:
            ch_lbl = f"CH#{ch_id}/50: {ch_nm}" if ch_id > 0 else ch_nm
            ch_s = get_font(10, bold=True).render(ch_lbl, True, getattr(level, "modifier_color", GOLD))
            surface.blit(ch_s, (box.right - 16 - ch_s.get_width(), box.y + 9))

        t_rows = list(star_tasks or [])[:3]
        if not t_rows:
            t_rows = [{"title": "Defeat All Evil Enemies", "completed": True, "progress": "DONE"}]
        for ti, tr in enumerate(t_rows):
            ry = box.y + 26 + ti * 25
            done_t = bool(tr.get("completed", False))
            draw_star(surface, box.x + 26, ry + 10, 8.0, filled=done_t, scale=1.05 if done_t else 0.92)
            t_txt_col = (156, 255, 174) if done_t else (228, 138, 148)
            title_s = get_font(13, bold=done_t).render(str(tr.get("title", "")), True, t_txt_col)
            surface.blit(title_s, (box.x + 42, ry + 3))
            badge_str = "DONE (+1*)" if done_t else f"MISSED ({tr.get('progress', '')})"
            badge_col = (108, 255, 152) if done_t else (255, 118, 128)
            b_surf = get_font(11, bold=True).render(badge_str, True, badge_col)
            surface.blit(b_surf, (box.right - 16 - b_surf.get_width(), ry + 4))

        pygame.draw.line(surface, (162, 124, 42), (box.x + 16, box.y + 104), (box.right - 16, box.y + 104), 2)
        tot_lbl = "ENDLESS TOTAL" if mode == "endless" else "STAGE SCORE"
        tot_val = endless_total_score if mode == "endless" else wave_total
        sc_sub = f"Destruction {destruction_score:,}  +  Unused Birds ({unused_birds}): +{bonus_score:,}"
        surface.blit(get_font(11, bold=False).render(sc_sub, True, (198, 212, 236)), (box.x + 16, box.y + 111))
        surface.blit(get_font(16, bold=True).render(tot_lbl, True, GOLD), (box.x + 16, box.y + 128))
        tot_surf = render_outlined_text(f"{tot_val:,}", get_font(22, bold=True), GOLD, outline_width=2)
        surface.blit(tot_surf, (box.right - 16 - tot_surf.get_width(), box.y + 118))

        # Radiant Animated Gold & Emerald Loot Vault Strip!
        rew_r = pygame.Rect(SCREEN_WIDTH // 2 - 248, 476, 496, 42)
        _draw_golden_card(
            surface,
            rew_r,
            (32, 66, 52) if chest_opened else (32, 28, 52),
            (16, 36, 32) if chest_opened else (18, 16, 34),
            border_col=GOLD if chest_opened else (92, 214, 152),
            hovered=False,
            anim_time=elapsed,
            shine=True,
            radius=12,
            alpha=244,
        )
        if already_claimed:
            cl_txt = render_outlined_text("ALREADY FINISHED — REWARDS ALREADY CLAIMED (+0 G / +0 EMERALD)", get_font(12, bold=True), (192, 206, 232), outline_width=1)
            surface.blit(cl_txt, cl_txt.get_rect(center=rew_r.center))
        else:
            r_tag = "BOSS CHEST LOOT:" if chest_opened else "REWARDS EARNED:"
            surface.blit(get_font(12, bold=True).render(r_tag, True, GOLD if chest_opened else (216, 234, 250)), (rew_r.x + 14, rew_r.y + 14))
            draw_gold_coin(surface, rew_r.x + 162, rew_r.centery, radius=9.5, anim_time=elapsed)
            surface.blit(render_outlined_text(f"+{gold_earned:,} G", get_font(15, bold=True), GOLD, outline_width=1), (rew_r.x + 176, rew_r.y + 11))
            draw_emerald_gem(surface, rew_r.x + 286, rew_r.centery, radius=9.5, anim_time=elapsed)
            em_lbl = f"+{emeralds_earned:,} EMERALD  ({stars}* = +{stars * 5}E)"
            surface.blit(render_outlined_text(em_lbl, get_font(13, bold=True), (96, 255, 174), outline_width=1), (rew_r.x + 300, rew_r.y + 12))

        if mode == "endless":
            self.victory_buttons[0].label = f"WAVE {level.number + 1} (N)"
            self.victory_buttons[0].action = "next"
            self.victory_buttons[1].label = "EDIT SQUAD (56)"
            self.victory_buttons[1].action = "edit_next_wave_squad"
            self.victory_buttons[1].color = (146, 72, 212)
        else:
            self.victory_buttons[0].label = "PLAY AGAIN" if is_last_level else "NEXT LEVEL (N)"
            self.victory_buttons[0].action = "next"
            self.victory_buttons[1].label = "REPLAY  (R)"
            self.victory_buttons[1].action = "restart"
            self.victory_buttons[1].color = (224, 134, 38)

        self.victory_buttons[0].shine = True
        for btn in self.victory_buttons:
            btn.draw(surface, mouse_pos, anim_time=elapsed)
        return list(self.victory_buttons)

    def draw_gameover_screen(
        self,
        surface: pygame.Surface,
        level: Level,
        mode: str,
        score: int,
        endless_total_score: int,
        endless_best_wave: int,
        endless_best_score: int,
        remaining_pigs: int,
        anim_time: float,
        mouse_pos: tuple[int, int],
    ) -> list[Button]:
        """DRAMATIC GODLY CRIMSON-GOLD FALLEN FORTRESS DEFEAT MODAL!"""
        draw_godly_backdrop(surface, anim_time, accent=(238, 62, 74), ray_center=(SCREEN_WIDTH // 2, 260), stars=24, darkness=198, rays=True)

        panel = pygame.Rect(SCREEN_WIDTH // 2 - 270, 118, 540, 476)
        _draw_golden_card(surface, panel, (44, 16, 26), (18, 8, 16), border_col=(244, 92, 86), hovered=False, anim_time=anim_time, radius=22, alpha=244)
        _draw_golden_corner_filigree(surface, panel, color=GOLD, size=18)

        if mode == "endless":
            hdr = render_outlined_text("ENDLESS RUN OVER!", get_font(38, bold=True), (255, 96, 98), outline_color=(24, 6, 12), outline_width=3)
            waves_cleared = max(0, level.number - 1)
            sub = get_font(17, bold=True).render(f"Waves Cleared: {waves_cleared}  •  Fell on Wave {level.number} ({level.stories}F)", True, (242, 232, 236))
        else:
            hdr = render_outlined_text("LEVEL FAILED!", get_font(42, bold=True), (255, 96, 98), outline_color=(24, 6, 12), outline_width=3)
            sub = get_font(17, bold=True).render(f"Level {level.number}: {level.name} ({level.stories} Stories)", True, (242, 232, 236))
        surface.blit(hdr, hdr.get_rect(center=(SCREEN_WIDTH // 2, 174)))
        surface.blit(sub, sub.get_rect(center=(SCREEN_WIDTH // 2, 214)))

        # Rotating Crimson-Gold War Halo behind the triumphant Boss / Mini-Boss / Emperor Pig!
        draw_rotating_halo(surface, SCREEN_WIDTH // 2, 320, 56, color=(255, 86, 82), anim_time=anim_time, spokes=12, speed=-0.95)
        pygame.draw.circle(surface, (28, 10, 18), (SCREEN_WIDTH // 2, 320), 48)
        pygame.draw.circle(surface, GOLD, (SCREEN_WIDTH // 2, 320), 48, 2)
        if level.is_boss_level:
            draw_boss_pig_artwork(surface, SCREEN_WIDTH // 2, 322, 40.0, boss_design_id=level.boss_design_id, is_miniboss=False, anim_phase=anim_time)
        elif level.is_miniboss_level:
            draw_boss_pig_artwork(surface, SCREEN_WIDTH // 2, 322, 36.0, boss_design_id=level.boss_design_id, is_miniboss=True, anim_phase=anim_time)
        else:
            draw_pig_artwork(surface, "emperor", SCREEN_WIDTH // 2, 322, 40.0, anim_phase=anim_time)

        if mode == "endless":
            final_tot = endless_total_score + score
            info = render_outlined_text(f"Final Run Score: {final_tot:,}", get_font(20, bold=True), GOLD, outline_width=1)
            rec = get_font(15, bold=True).render(f"All-Time Best: Wave {endless_best_wave}  •  {endless_best_score:,} pts", True, (198, 228, 255))
            surface.blit(info, info.get_rect(center=(SCREEN_WIDTH // 2, 418)))
            surface.blit(rec, rec.get_rect(center=(SCREEN_WIDTH // 2, 450)))
            self.gameover_buttons[0].label = "PICK SQUAD (R)"
            self.gameover_buttons[0].action = "open_endless_select"
        else:
            info = render_outlined_text(f"Pigs Remaining: {remaining_pigs}   •   Score: {score:,}", get_font(18, bold=True), (246, 240, 232), outline_width=1)
            tip = get_font(13, bold=False).render("Tip: Use Buff/Debuff Potions [1]-[6] or Collab Birds to smash tough armor!", True, (255, 218, 146))
            surface.blit(info, info.get_rect(center=(SCREEN_WIDTH // 2, 420)))
            surface.blit(tip, tip.get_rect(center=(SCREEN_WIDTH // 2, 452)))
            self.gameover_buttons[0].label = "TRY AGAIN (R)"
            self.gameover_buttons[0].action = "restart"

        self.gameover_buttons[0].shine = True
        for btn in self.gameover_buttons:
            btn.draw(surface, mouse_pos, anim_time=anim_time)
        return list(self.gameover_buttons)

    def draw_noelle_transform_picker(
        self,
        surface: pygame.Surface,
        current_form: str,
        anim_time: float,
        mouse_pos: tuple[int, int],
    ) -> list[Button]:
        """Luxury SSR/UR Grimoire Tarot 3-Card Transformation Selector Overlay for Noelle Silva!"""
        dim = getattr(self, "_noelle_dim_surf", None)
        if dim is None:
            dim = fast_convert_alpha(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA))
            self._noelle_dim_surf = dim
        dim.fill((3, 9, 28, 206))
        # Shimmering underwater caustic light shafts + rising golden/aqua starlight motes across backdrop!
        for si in range(6):
            sx_r = int(((si * 255 + anim_time * 30.0) % (SCREEN_WIDTH + 260)) - 130)
            pygame.draw.polygon(dim, (48, 192, 255, 24), [(sx_r, 0), (sx_r + 78, 0), (sx_r + 185, SCREEN_HEIGHT), (sx_r + 78, SCREEN_HEIGHT)])
        for mi in range(36):
            mx = int((mi * 89 + math.sin(anim_time * 1.9 + mi) * 34) % SCREEN_WIDTH)
            my = int((SCREEN_HEIGHT - ((anim_time * (36 + (mi % 5) * 14) + mi * 53) % SCREEN_HEIGHT)))
            mc = (255, 224, 98, 134) if mi % 4 == 0 else ((98, 252, 246, 138) if mi % 2 == 0 else (126, 228, 255, 132))
            pygame.draw.circle(dim, mc, (mx, my), 2 + (mi % 3))
        surface.blit(dim, (0, 0))

        # Ornate Royal Grimoire Modal Frame
        panel = pygame.Rect((SCREEN_WIDTH - 1126) // 2, 74, 1126, 572)
        p_surf = pygame.Surface((panel.w, panel.h), pygame.SRCALPHA)
        for row_i in range(0, panel.h, 4):
            f = row_i / float(panel.h)
            rr = int(6 + 10 * (1.0 - f))
            gg = int(14 + 26 * (1.0 - f))
            bb = int(38 + 38 * (1.0 - f))
            pygame.draw.rect(p_surf, (rr, gg, bb, 244), (0, row_i, panel.w, 4))
        mask_s = pygame.Surface((panel.w, panel.h), pygame.SRCALPHA)
        pygame.draw.rect(mask_s, (255, 255, 255, 255), (0, 0, panel.w, panel.h), border_radius=24)
        p_surf.blit(mask_s, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        surface.blit(p_surf, panel.topleft)
        pygame.draw.rect(surface, (78, 224, 255), panel, 3, border_radius=24)
        pygame.draw.rect(surface, (255, 218, 92), panel.inflate(-10, -10), 1, border_radius=19)

        # Sculpted Golden Corner Filigree L-Brackets + Diamond Gems on Modal Frame
        for cx_b, cy_b, dx_b, dy_b in (
            (panel.x + 14, panel.y + 14, 1, 1),
            (panel.right - 14, panel.y + 14, -1, 1),
            (panel.x + 14, panel.bottom - 14, 1, -1),
            (panel.right - 14, panel.bottom - 14, -1, -1),
        ):
            pygame.draw.lines(surface, (255, 220, 96), False, [(cx_b, cy_b + dy_b * 26), (cx_b, cy_b), (cx_b + dx_b * 26, cy_b)], 3)
            gx_c, gy_c = cx_b + dx_b * 6, cy_b + dy_b * 6
            pygame.draw.polygon(surface, (148, 246, 255), [(gx_c, gy_c - 5), (gx_c + 5, gy_c), (gx_c, gy_c + 5), (gx_c - 5, gy_c)])
            pygame.draw.polygon(surface, WHITE, [(gx_c, gy_c - 5), (gx_c + 5, gy_c), (gx_c, gy_c + 5), (gx_c - 5, gy_c)], 1)

        # Arched Royal Crest Header
        hdr = render_outlined_text(
            "NOELLE SILVA  —  ROYAL WATER GRIMOIRE",
            get_font(28, bold=True),
            (136, 244, 255),
            outline_color=(6, 16, 44),
            outline_width=3,
        )
        sub = get_font(13, bold=True).render(
            "LIMITED • Cosmic Bird X Black Clover  •  Select a Transformation Card (or press [1], [2], [3])",
            True,
            (255, 224, 108),
        )
        surface.blit(hdr, hdr.get_rect(center=(SCREEN_WIDTH // 2, panel.y + 32)))
        for dir_w in (-1, 1):
            wx0 = SCREEN_WIDTH // 2 + dir_w * 320
            wx1 = SCREEN_WIDTH // 2 + dir_w * 488
            pygame.draw.line(surface, (255, 218, 92), (wx0, panel.y + 32), (wx1, panel.y + 32), 2)
            pygame.draw.polygon(surface, (132, 242, 255), [(wx0, panel.y + 27), (wx0 + dir_w * 6, panel.y + 32), (wx0, panel.y + 37), (wx0 - dir_w * 6, panel.y + 32)])
        surface.blit(sub, sub.get_rect(center=(SCREEN_WIDTH // 2, panel.y + 62)))

        cards = [
            {
                "key": "valkyrie",
                "hotkey": "1",
                "rarity": "SSR • VALKYRIE",
                "title": "WATER VALKYRIE ARMOR",
                "c_top": (18, 84, 162),
                "c_mid": (10, 40, 92),
                "c_bot": (6, 16, 44),
                "border": (82, 224, 255),
                "accent": (188, 248, 255),
                "glow": (44, 186, 255),
                "gold": (255, 224, 112),
                "skills": [
                    ("water_lancer", "Water Lancer", "Colossal Piercing Valkyrie Lance + Spear Barrage"),
                    ("sea_dragons_roar", "Sea Dragon's Roar", "Roaring Hydro-Torrent Dragon + Tidal Beam Nova"),
                ],
                "cta": "[1] AWAKEN VALKYRIE",
            },
            {
                "key": "undine",
                "hotkey": "2",
                "rarity": "SSR • SAINT STAGE",
                "title": "SPIRIT DIVE: MODEL UNDINE",
                "c_top": (12, 108, 128),
                "c_mid": (8, 54, 74),
                "c_bot": (4, 22, 38),
                "border": (68, 252, 242),
                "accent": (255, 238, 156),
                "glow": (54, 246, 238),
                "gold": (255, 234, 140),
                "skills": [
                    ("water_tsunami", "Water Tsunami", "Cataclysmic Hokusai Ocean Wave + Undine Surge"),
                    ("water_bubbles", "Water Bubbles", "Lifts 1/2 Enemies 3s -> POP & Explosive Crash"),
                ],
                "cta": "[2] AWAKEN UNDINE",
            },
            {
                "key": "leviathan",
                "hotkey": "3",
                "rarity": "UR • SEA-GOD",
                "title": "SPIRIT DIVE: MODEL LEVIATHAN",
                "c_top": (22, 56, 148),
                "c_mid": (12, 28, 86),
                "c_bot": (6, 12, 42),
                "border": (255, 214, 76),
                "accent": (128, 240, 255),
                "glow": (42, 168, 255),
                "gold": (255, 218, 82),
                "skills": [
                    ("water_dragon_dance", "Water Dragon Dance", "4s Looping Devouring Sea-God Dragon Storm"),
                    ("ultimate_leviathan", "Ultimate: Leviathan", "Up to 10s Back-to-Back Shadow Blitz + Nova"),
                ],
                "cta": "[3] AWAKEN LEVIATHAN",
            },
        ]

        card_w, card_h, gap = 342, 404, 22
        sx0 = SCREEN_WIDTH // 2 - (card_w * 3 + gap * 2) // 2
        sy0 = panel.y + 84
        buttons: list[Button] = []

        for idx, info in enumerate(cards):
            crect = pygame.Rect(sx0 + idx * (card_w + gap), sy0, card_w, card_h)
            hov = crect.collidepoint(mouse_pos)
            is_cur = current_form == info["key"]
            draw_r = crect.move(0, -8 if hov else 0)
            buttons.append(Button(crect, "", action=f"noelle_form:{info['key']}"))

            # Soft outer luminous card aura halo + drop shadow
            sh_out = pygame.Surface((card_w + 34, card_h + 34), pygame.SRCALPHA)
            pygame.draw.rect(sh_out, (0, 4, 14, 132), (17, 21, card_w, card_h), border_radius=20)
            if hov or is_cur:
                pygame.draw.rect(sh_out, (*info["border"], 72 if hov else 54), (7, 7, card_w + 20, card_h + 20), border_radius=24)
                pygame.draw.rect(sh_out, (*info["gold"], 44), (2, 2, card_w + 30, card_h + 30), border_radius=27)
            surface.blit(sh_out, (draw_r.x - 17, draw_r.y - 17))

            # Build per-card luxury clipped foil canvas
            cs = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
            boost = 18 if hov else 0
            for y_row in range(0, card_h, 3):
                f = y_row / float(card_h)
                if f < 0.45:
                    t = f / 0.45
                    c0, c1 = info["c_top"], info["c_mid"]
                else:
                    t = (f - 0.45) / 0.55
                    c0, c1 = info["c_mid"], info["c_bot"]
                rr = max(0, min(255, int(c0[0] + (c1[0] - c0[0]) * t) + boost))
                gg = max(0, min(255, int(c0[1] + (c1[1] - c0[1]) * t) + boost))
                bb = max(0, min(255, int(c0[2] + (c1[2] - c0[2]) * t) + boost))
                pygame.draw.rect(cs, (rr, gg, bb, 250), (0, y_row, card_w, 3))

            # Custom Full-Bleed Elemental Watermark Art INSIDE Each Card!
            w_cx, w_cy = card_w // 2, 134
            if info["key"] == "valkyrie":
                for sd in (-1, 1):
                    for wi in range(5):
                        ang_w = -0.92 + wi * 0.30
                        wl = 154 - wi * 16
                        tx_w = w_cx + sd * math.cos(ang_w) * wl
                        ty_w = w_cy + math.sin(ang_w) * wl
                        mx_w = w_cx + sd * math.cos(ang_w) * (wl * 0.55)
                        my_w = w_cy + math.sin(ang_w) * (wl * 0.55) - 16
                        pygame.draw.polygon(cs, (124, 232, 255, 24), [(w_cx, w_cy + 12), (mx_w, my_w - 10), (tx_w, ty_w), (mx_w, my_w + 12)])
                pygame.draw.polygon(cs, (218, 250, 255, 26), [(w_cx, 18), (w_cx - 16, 108), (w_cx, 248), (w_cx + 16, 108)])
            elif info["key"] == "undine":
                pygame.draw.circle(cs, (112, 254, 246, 26), (w_cx, w_cy), 116, 3)
                pygame.draw.circle(cs, (255, 238, 154, 24), (w_cx, w_cy), 88, 2)
                for rk in range(12):
                    ra = anim_time * 0.5 + rk * (math.tau / 12.0)
                    pygame.draw.line(cs, (152, 254, 250, 24), (w_cx + math.cos(ra) * 30, w_cy + math.sin(ra) * 30), (w_cx + math.cos(ra) * 114, w_cy + math.sin(ra) * 114), 1)
                for bx_i, by_i, br_i in ((48, 86, 14), (292, 92, 18), (64, 210, 11), (280, 198, 13)):
                    pygame.draw.circle(cs, (128, 254, 250, 28), (bx_i, by_i), br_i, 2)
            else:
                s_pts = [(24 + (k / 15.0) * (card_w - 48), 118 + math.sin((k / 15.0) * math.tau * 1.4 - anim_time * 1.5) * 56) for k in range(16)]
                pygame.draw.lines(cs, (64, 198, 255, 28), False, s_pts, 22)
                pygame.draw.lines(cs, (255, 218, 82, 32), False, s_pts, 3)
                for lx0, ly0, lx1, ly1 in ((46, 28, 84, 104), (296, 36, 248, 118), (38, 168, 92, 214)):
                    pygame.draw.lines(cs, (255, 220, 88, 42), False, [(lx0, ly0), ((lx0 + lx1) // 2 + 12, (ly0 + ly1) // 2), (lx1, ly1)], 2)

            # Animated Diagonal Holographic Foil Shimmer Wave gliding across the card!
            sh_x = int(((anim_time * 155.0 + idx * 185.0) % (card_w + 260)) - 130)
            pygame.draw.polygon(cs, (255, 255, 255, 22 if not hov else 36), [(sh_x, 0), (sh_x + 48, 0), (sh_x - 76, card_h), (sh_x - 124, card_h)])
            pygame.draw.polygon(cs, (*info["accent"], 14), [(0, 0), (card_w, 0), (card_w, 120), (0, 174)])

            # Rounded card clip mask
            cmask = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
            pygame.draw.rect(cmask, (255, 255, 255, 255), (0, 0, card_w, card_h), border_radius=18)
            cs.blit(cmask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

            # Ornate Double-Layered Filigree Metallic Frame + 4 Sculpted Corner L-Brackets!
            bd_col = info["gold"] if (hov or is_cur) else info["border"]
            pygame.draw.rect(cs, bd_col, (0, 0, card_w, card_h), 4 if (hov or is_cur) else 2, border_radius=18)
            pygame.draw.rect(cs, (*info["accent"], 156), (7, 7, card_w - 14, card_h - 14), 1, border_radius=13)
            for bx_c, by_c, dx_c, dy_c in ((11, 11, 1, 1), (card_w - 11, 11, -1, 1), (11, card_h - 11, 1, -1), (card_w - 11, card_h - 11, -1, -1)):
                pygame.draw.lines(cs, info["gold"], False, [(bx_c, by_c + dy_c * 16), (bx_c, by_c), (bx_c + dx_c * 16, by_c)], 2)
                pygame.draw.polygon(cs, WHITE, [(bx_c + dx_c * 4, by_c + dy_c * 4 - 3), (bx_c + dx_c * 4 + 3, by_c + dy_c * 4), (bx_c + dx_c * 4, by_c + dy_c * 4 + 3), (bx_c + dx_c * 4 - 3, by_c + dy_c * 4)])

            # Top Heraldic Crest Ribbon (Diamond Hotkey Gem + Rarity Banner + Equipped Badge)
            hk_cx, hk_cy = 32, 30
            hk_dia = [(hk_cx, hk_cy - 14), (hk_cx + 14, hk_cy), (hk_cx, hk_cy + 14), (hk_cx - 14, hk_cy)]
            pygame.draw.polygon(cs, info["gold"] if hov else info["border"], hk_dia)
            pygame.draw.polygon(cs, WHITE, hk_dia, 2)
            hk_t = get_font(13, bold=True).render(info["hotkey"], True, (8, 18, 42))
            cs.blit(hk_t, hk_t.get_rect(center=(hk_cx, hk_cy)))

            rar_pill = pygame.Rect(56, 19, 152, 22)
            pygame.draw.rect(cs, (6, 16, 40, 212), rar_pill, border_radius=11)
            pygame.draw.rect(cs, (*info["gold"], 196), rar_pill, 1, border_radius=11)
            rar_t = get_font(10, bold=True).render(info["rarity"], True, info["gold"])
            cs.blit(rar_t, rar_t.get_rect(center=rar_pill.center))

            if is_cur:
                act_r = pygame.Rect(card_w - 86, 19, 70, 22)
                pygame.draw.rect(cs, UI_GREEN, act_r, border_radius=11)
                pygame.draw.rect(cs, WHITE, act_r, 1, border_radius=11)
                act_t = get_font(9, bold=True).render("EQUIPPED", True, WHITE)
                cs.blit(act_t, act_t.get_rect(center=act_r.center))

            # Radiant Double-Ringed Rotating Arcane Magic Pedestal + Live Animated Noelle Portrait!
            pcx, pcy = card_w // 2, 126
            pygame.draw.circle(cs, (*info["glow"], 54 if hov else 38), (pcx, pcy), 78)
            pygame.draw.circle(cs, (6, 16, 40, 228), (pcx, pcy), 64)
            pygame.draw.circle(cs, (*info["border"], 235), (pcx, pcy), 66, 3)
            pygame.draw.circle(cs, (*info["gold"], 188), (pcx, pcy), 71, 1)
            rot = anim_time * (2.2 if hov else 1.0) * (1 if idx % 2 == 0 else -1)
            for off_s in (0.0, math.pi / 3.0):
                tri = [(pcx + math.cos(rot + off_s + k * (math.tau / 3.0)) * 59, pcy + math.sin(rot + off_s + k * (math.tau / 3.0)) * 59) for k in range(3)]
                pygame.draw.polygon(cs, (*info["accent"], 114), tri, 1)
            for rk in range(12):
                ra = -rot * 0.7 + rk * (math.tau / 12.0)
                pygame.draw.circle(cs, (*info["gold"], 196), (int(pcx + math.cos(ra) * 68), int(pcy + math.sin(ra) * 68)), 2)

            draw_bird_artwork(
                cs,
                "noelle",
                pcx,
                pcy + int(math.sin(anim_time * 7.5 + idx) * 3.5),
                27.5,
                state={
                    "noelle_form": info["key"],
                    "wing_flap": math.sin(anim_time * 10.5 + idx) * 18.0,
                    "war_cry": hov,
                    "anim_t": anim_time + idx * 0.6,
                },
            )

            # Embossed Title Ribbon + Centered Diamond Jewel Divider!
            ttl_s = render_outlined_text(info["title"], get_font(15, bold=True), info["border"], outline_color=(6, 14, 38), outline_width=2)
            cs.blit(ttl_s, ttl_s.get_rect(center=(card_w // 2, 208)))
            pygame.draw.line(cs, (*info["gold"], 182), (26, 224), (card_w // 2 - 14, 224), 2)
            pygame.draw.line(cs, (*info["gold"], 182), (card_w // 2 + 14, 224), (card_w - 26, 224), 2)
            pygame.draw.polygon(cs, info["accent"], [(card_w // 2, 218), (card_w // 2 + 7, 224), (card_w // 2, 230), (card_w // 2 - 7, 224)])
            pygame.draw.polygon(cs, WHITE, [(card_w // 2, 218), (card_w // 2 + 7, 224), (card_w // 2, 230), (card_w // 2 - 7, 224)], 1)

            # 2 Glassmorphic Skill Plaques with Custom Drawn Miniature Skill Emblems!
            for s_i, (sk_key, sk_name, sk_desc) in enumerate(info["skills"]):
                sy_b = 236 + s_i * 54
                s_box = pygame.Rect(16, sy_b, card_w - 32, 48)
                pygame.draw.rect(cs, (6, 14, 34, 224), s_box, border_radius=11)
                pygame.draw.rect(cs, (*info["border"], 196), s_box, 1, border_radius=11)
                pygame.draw.rect(cs, info["border"], (s_box.x, s_box.y + 7, 4, s_box.h - 14), border_radius=2)

                # Miniature Glowing Circular Skill Medallion (30x30) with custom vector artwork!
                mcx, mcy = s_box.x + 24, s_box.centery
                pygame.draw.circle(cs, (*info["glow"], 54), (mcx, mcy), 15)
                pygame.draw.circle(cs, (*info["border"], 220), (mcx, mcy), 15, 1)
                if sk_key == "water_lancer":
                    pygame.draw.line(cs, (108, 232, 255), (mcx - 10, mcy + 8), (mcx + 9, mcy - 7), 3)
                    pygame.draw.polygon(cs, WHITE, [(mcx + 12, mcy - 10), (mcx + 3, mcy - 9), (mcx + 7, mcy - 1)])
                    pygame.draw.line(cs, info["gold"], (mcx - 3, mcy - 5), (mcx + 3, mcy + 5), 2)
                elif sk_key == "sea_dragons_roar":
                    pygame.draw.arc(cs, (84, 224, 255), (mcx - 11, mcy - 9, 22, 18), 0.1, math.pi + 0.6, 3)
                    pygame.draw.polygon(cs, WHITE, [(mcx + 10, mcy - 3), (mcx + 3, mcy - 7), (mcx + 4, mcy + 2)])
                    pygame.draw.circle(cs, info["gold"], (mcx + 6, mcy - 4), 2)
                elif sk_key == "water_tsunami":
                    pygame.draw.arc(cs, (58, 248, 240), (mcx - 11, mcy - 10, 22, 20), 0.15, math.pi * 1.15, 4)
                    pygame.draw.arc(cs, WHITE, (mcx - 8, mcy - 9, 18, 16), 0.25, math.pi * 0.9, 2)
                elif sk_key == "water_bubbles":
                    for bx_m, by_m, br_m in ((-5, 3, 5), (3, -4, 6), (6, 5, 4)):
                        pygame.draw.circle(cs, (72, 248, 244, 140), (mcx + bx_m, mcy + by_m), br_m)
                        pygame.draw.circle(cs, WHITE, (mcx + bx_m, mcy + by_m), br_m, 1)
                elif sk_key == "water_dragon_dance":
                    d_pts = [(mcx - 10 + k * 4, mcy + math.sin(k * 1.2 + anim_time * 6.0) * 6.0) for k in range(6)]
                    pygame.draw.lines(cs, (54, 208, 255), False, d_pts, 4)
                    pygame.draw.lines(cs, info["gold"], False, d_pts, 2)
                else:
                    for x0, y0, x1, y1 in ((-9, -6, 9, 6), (-8, 7, 9, -6), (0, -10, 0, 10)):
                        pygame.draw.line(cs, (76, 220, 255), (mcx + x0, mcy + y0), (mcx + x1, mcy + y1), 3)
                        pygame.draw.line(cs, info["gold"], (mcx + x0, mcy + y0), (mcx + x1, mcy + y1), 1)

                sn_t = get_font(12, bold=True).render(sk_name, True, info["accent"])
                sd_t = get_font(10, bold=False).render(sk_desc, True, (224, 240, 255))
                cs.blit(sn_t, (s_box.x + 46, s_box.y + 6))
                cs.blit(sd_t, (s_box.x + 46, s_box.y + 26))

            # Luxury Beveled Metallic Awakening CTA Strip!
            cta_r = pygame.Rect(20, card_h - 48, card_w - 40, 34)
            cta_fill = info["gold"] if hov else (20, 62, 126)
            pygame.draw.rect(cs, cta_fill, cta_r, border_radius=11)
            cta_gl = pygame.Surface((cta_r.w - 6, cta_r.h // 2 - 2), pygame.SRCALPHA)
            pygame.draw.rect(cta_gl, (255, 255, 255, 58 if not hov else 92), (0, 0, cta_gl.get_width(), cta_gl.get_height()), border_radius=8)
            cs.blit(cta_gl, (cta_r.x + 3, cta_r.y + 2))
            pygame.draw.rect(cs, WHITE if hov else info["border"], cta_r, 2, border_radius=11)
            cta_t = get_font(12, bold=True).render(info["cta"], True, (10, 20, 42) if hov else WHITE)
            cs.blit(cta_t, cta_t.get_rect(center=cta_r.center))

            surface.blit(cs, draw_r.topleft)

        close_btn = Button(
            pygame.Rect(SCREEN_WIDTH // 2 - 160, panel.bottom - 54, 320, 40),
            "CLOSE / KEEP CURRENT FORM  (Esc)",
            color=(68, 86, 122),
            font_size=14,
            action="noelle_picker_close",
        )
        close_btn.draw(surface, mouse_pos)
        buttons.append(close_btn)
        return buttons
