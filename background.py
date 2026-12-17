"""Procedural multi-layer parallax sky, clouds, mountains, hills, and terrain renderer."""

from __future__ import annotations

import math
import random
import pygame

from constants import GROUND_Y, SCREEN_HEIGHT, SCREEN_WIDTH, THEMES, WORLD_WIDTH, fast_convert, fast_convert_alpha


class ParallaxBackground:
    """Renders a crisp layered procedural landscape with smooth horizontal parallax."""

    def __init__(self, theme_name: str = "meadow") -> None:
        self.theme_name = theme_name
        self.theme = THEMES.get(theme_name, THEMES["meadow"])
        self.sky_surface = self._build_sky_surface(self.theme, dark_moon=False)
        self._black_moon_theme = THEMES["black_moon"]
        self._dark_sky_surface = self._build_sky_surface(self._black_moon_theme, dark_moon=True)
        self._dark_bg_surface = fast_convert(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)))

        rng = random.Random(42)
        self._night_stars: list[tuple[int, int, float, float]] = [
            (rng.randint(14, SCREEN_WIDTH - 14), rng.randint(14, GROUND_Y - 85), rng.uniform(1.1, 3.1), rng.uniform(0.0, math.tau))
            for _ in range(82)
        ]
        # Drifting cloud descriptors: (x, y, scale, speed)
        self.clouds: list[list[float]] = [
            [rng.uniform(0, WORLD_WIDTH), rng.uniform(55, 225), rng.uniform(0.75, 1.35), rng.uniform(6.0, 15.0)]
            for _ in range(11)
        ]

        # Pre-baked decorative trees on midground hills
        self.hill_trees: list[tuple[float, float, float]] = [
            (x, GROUND_Y - 18 - 44 * math.sin(x * 0.0042 + 0.5) - 24 * math.cos(x * 0.0085), rng.uniform(0.75, 1.25))
            for x in range(120, WORLD_WIDTH + 200, 175)
        ]

        # Foreground grass tufts, wildflowers, and underground pebbles
        self.grass_tufts: list[tuple[int, int]] = [
            (x, rng.randint(6, 12)) for x in range(18, WORLD_WIDTH - 10, 26)
        ]
        self.flowers: list[tuple[int, tuple[int, int, int]]] = [
            (
                rng.randint(30, WORLD_WIDTH - 30),
                rng.choice([(255, 232, 92), (255, 126, 146), (255, 255, 255), (178, 214, 255)]),
            )
            for _ in range(28)
        ]
        self.pebbles: list[tuple[int, int, int, int]] = [
            (
                rng.randint(15, WORLD_WIDTH - 15),
                rng.randint(GROUND_Y + 26, SCREEN_HEIGHT - 12),
                rng.randint(5, 13),
                rng.randint(3, 7),
            )
            for _ in range(55)
        ]

        # Pre-baked parallax strips, ground strips, clouds & dark moon sprite for locked 60 FPS panning!
        self._ground_cache: dict[tuple[str, bool], pygame.Surface] = {}
        self._parallax_cache: dict[tuple[str, bool], list[tuple[pygame.Surface, float, int]]] = {}
        self._cloud_cache: dict[tuple[int, tuple[int, int, int]], pygame.Surface] = {}
        self._dark_moon_body_surf: pygame.Surface | None = None
        self._static_frame_surf: pygame.Surface | None = None
        self._static_frame_key: tuple | None = None
        self._last_cam_key: tuple | None = None
        self._ground_top_pad: int = 20

    def set_theme(self, theme_name: str) -> None:
        if theme_name != self.theme_name:
            self.theme_name = theme_name
            self.theme = THEMES.get(theme_name, THEMES["meadow"])
            self.sky_surface = self._build_sky_surface(self.theme, dark_moon=(theme_name == "black_moon"))
            self._static_frame_key = None
            self._last_cam_key = None

    def _build_sky_surface(self, theme: dict, dark_moon: bool = False) -> pygame.Surface:
        surf = pygame.Surface((SCREEN_WIDTH, GROUND_Y + 4))
        top = theme["sky_top"]
        bot = theme["sky_bottom"]
        h = surf.get_height()
        for y in range(h):
            t = y / max(1, h - 1)
            r = int(top[0] + (bot[0] - top[0]) * t)
            g = int(top[1] + (bot[1] - top[1]) * t)
            b = int(top[2] + (bot[2] - top[2]) * t)
            pygame.draw.line(surf, (r, g, b), (0, y), (SCREEN_WIDTH, y))

        if not dark_moon:
            # Radiant sun / moon glow
            sx = int(SCREEN_WIDTH * theme["sun_pos"][0])
            sy = int(SCREEN_HEIGHT * theme["sun_pos"][1])
            glow_surf = pygame.Surface((260, 260), pygame.SRCALPHA)
            glow_col = theme["sun_glow"]
            for rad, alpha in ((125, 24), (92, 42), (62, 72)):
                pygame.draw.circle(glow_surf, (*glow_col, alpha), (130, 130), rad)
            pygame.draw.circle(glow_surf, (*theme["sun_color"], 240), (130, 130), 38)
            surf.blit(glow_surf, (sx - 130, sy - 130))
        return fast_convert(surf)

    def _draw_dark_moon_celestial(self, surface: pygame.Surface, theme: dict, anim_time: float) -> None:
        """Draw twinkling night stars + colossal pitch-black DARK MOON replacing the normal sun/moon."""
        for sx, sy, sr, ph in self._night_stars:
            tw = 0.52 + 0.48 * math.sin(anim_time * 3.8 + ph)
            br = int(155 + 95 * tw)
            col = (br, max(120, br - 8), 255) if (int(ph * 10) % 3 != 0) else (min(255, br + 12), int(br * 0.68), 255)
            pygame.draw.circle(surface, col, (sx, sy), max(1, int(sr * (0.72 + 0.35 * tw))))
            if sr > 2.4:
                pygame.draw.line(surface, col, (sx - 4, sy), (sx + 4, sy), 1)
                pygame.draw.line(surface, col, (sx, sy - 4), (sx, sy + 4), 1)

        mx = int(SCREEN_WIDTH * theme["sun_pos"][0])
        my = int(SCREEN_HEIGHT * theme["sun_pos"][1])
        mc = 160
        if self._dark_moon_body_surf is None:
            moon_s = pygame.Surface((320, 320), pygame.SRCALPHA)
            # Ominous violet-obsidian Dark Moon eclipse corona
            pygame.draw.circle(moon_s, (86, 36, 186, 56), (mc, mc), 134)
            pygame.draw.circle(moon_s, (148, 68, 255, 98), (mc, mc), 102)
            pygame.draw.circle(moon_s, (214, 154, 255, 162), (mc, mc), 78)
            # Solid pitch-black DARK MOON body replacing the normal sun/moon!
            pygame.draw.circle(moon_s, (7, 4, 16, 255), (mc, mc), 70)
            # Subtle obsidian lunar craters across the dark moon face
            for cx_o, cy_o, cr in ((-22, -16, 14), (24, 12, 18), (-10, 24, 10), (16, -24, 9)):
                pygame.draw.circle(moon_s, (19, 13, 36, 210), (mc + cx_o, mc + cy_o), cr)
                pygame.draw.circle(moon_s, (54, 30, 92, 150), (mc + cx_o, mc + cy_o), cr, 1)
            # Razor silver-violet eclipse rim + ghostly dark crescent
            pygame.draw.circle(moon_s, (226, 188, 255, 242), (mc, mc), 71, 3)
            pygame.draw.arc(moon_s, (255, 248, 255, 250), (mc - 72, mc - 72, 144, 144), 0.35, 2.35, 4)
            self._dark_moon_body_surf = fast_convert_alpha(moon_s)
        surface.blit(self._dark_moon_body_surf, (mx - mc, my - mc))
        # Live 60FPS rotating Dark Magic rune arcs directly onto surface
        rune_rect = (mx - 92, my - 92, 184, 184)
        for ri in range(8):
            ra = anim_time * 1.15 + ri * (math.tau / 8.0)
            pygame.draw.arc(surface, (186, 102, 255), rune_rect, ra, ra + 0.34, 2)

    def _build_parallax_layers(self, theme: dict, dark_moon: bool) -> list[tuple[pygame.Surface, float, int]]:
        """Pre-bake all 4 parallax mountain/hill/tree layers into display-native alpha strips (blazing fast cropped blits!)."""
        max_cam = max(0, WORLD_WIDTH - SCREEN_WIDTH)
        layers: list[tuple[pygame.Surface, float, int]] = []

        # 1. Far Mountains (parallax 0.24)
        w1 = SCREEN_WIDTH + int(math.ceil(max_cam * 0.24)) + 48
        top1 = GROUND_Y - 265
        h1 = GROUND_Y + 4 - top1
        s1 = pygame.Surface((w1, h1), pygame.SRCALPHA)
        pts1: list[tuple[int, int]] = [(0, h1)]
        for wx in range(0, w1 + 32, 32):
            hh = abs(math.sin(wx * 0.0031 + 0.2)) * 95.0 + abs(math.cos(wx * 0.0031 * 1.7 + 0.42)) * (95.0 * 0.45)
            pts1.append((wx, int((GROUND_Y - 115 - hh) - top1)))
        pts1.append((w1, h1))
        pygame.draw.polygon(s1, (*theme["mountain_far"], 255), pts1)
        layers.append((fast_convert_alpha(s1), 0.24, top1))

        # 2. Near Mountains (parallax 0.34)
        w2 = SCREEN_WIDTH + int(math.ceil(max_cam * 0.34)) + 48
        top2 = GROUND_Y - 185
        h2 = GROUND_Y + 4 - top2
        s2 = pygame.Surface((w2, h2), pygame.SRCALPHA)
        pts2: list[tuple[int, int]] = [(0, h2)]
        for wx in range(0, w2 + 32, 32):
            hh = abs(math.sin(wx * 0.0044 + 1.8)) * 68.0 + abs(math.cos(wx * 0.0044 * 1.7 + 3.78)) * (68.0 * 0.45)
            pts2.append((wx, int((GROUND_Y - 75 - hh) - top2)))
        pts2.append((w2, h2))
        pygame.draw.polygon(s2, (*theme["mountain_near"], 255), pts2)
        layers.append((fast_convert_alpha(s2), 0.34, top2))

        # 3. Back Hills (parallax 0.48)
        w3 = SCREEN_WIDTH + int(math.ceil(max_cam * 0.48)) + 48
        top3 = GROUND_Y - 122
        h3 = GROUND_Y + 4 - top3
        s3 = pygame.Surface((w3, h3), pygame.SRCALPHA)
        pts3: list[tuple[int, int]] = [(0, h3)]
        for wx in range(0, w3 + 24, 24):
            y = (GROUND_Y - 46) - 44.0 * math.sin(wx * 0.0036 + 0.4) - 22.0 * math.cos(wx * 0.0079)
            pts3.append((wx, int(y - top3)))
        pts3.append((w3, h3))
        pygame.draw.polygon(s3, (*theme["hill_back"], 255), pts3)
        layers.append((fast_convert_alpha(s3), 0.48, top3))

        # 4. Front Hills + Decorative Trees (parallax 0.65)
        w4 = SCREEN_WIDTH + int(math.ceil(max_cam * 0.65)) + 64
        top4 = GROUND_Y - 160
        h4 = GROUND_Y + 4 - top4
        s4 = pygame.Surface((w4, h4), pygame.SRCALPHA)
        pts4: list[tuple[int, int]] = [(0, h4)]
        for wx in range(0, w4 + 24, 24):
            y = (GROUND_Y - 18) - 34.0 * math.sin(wx * 0.0042 + 0.5) - 18.0 * math.cos(wx * 0.0085)
            pts4.append((wx, int(y - top4)))
        pts4.append((w4, h4))
        pygame.draw.polygon(s4, (*theme["hill_front"], 255), pts4)
        tree_dark = (*tuple(max(0, c - 26) for c in theme["hill_front"]), 255)
        tree_mid = (*tuple(max(0, c - 12) for c in theme["hill_front"]), 255)
        trunk_col = (20, 14, 28, 255) if dark_moon else (92, 62, 38, 255)
        for tx, ty, sc in self.hill_trees:
            if -40 <= tx <= w4 + 40:
                ly = ty - top4
                trunk_h = int(18 * sc)
                pygame.draw.rect(s4, trunk_col, (int(tx - 3 * sc), int(ly - trunk_h), max(3, int(6 * sc)), trunk_h + 6))
                pygame.draw.circle(s4, tree_dark, (int(tx - 9 * sc), int(ly - trunk_h - 4 * sc)), int(14 * sc))
                pygame.draw.circle(s4, tree_dark, (int(tx + 10 * sc), int(ly - trunk_h - 3 * sc)), int(13 * sc))
                pygame.draw.circle(s4, tree_mid, (int(tx), int(ly - trunk_h - 14 * sc)), int(16 * sc))
        layers.append((fast_convert_alpha(s4), 0.65, top4))
        return layers

    def _draw_scene_with_theme(
        self,
        surface: pygame.Surface,
        cam_x: float,
        theme: dict,
        sky_surf: pygame.Surface,
        dark_moon: bool = False,
        anim_time: float = 0.0,
    ) -> None:
        pk = ("black_moon" if dark_moon else self.theme_name, dark_moon)
        layers = self._parallax_cache.get(pk)
        if layers is None:
            if len(self._parallax_cache) > 10:
                self._parallax_cache.clear()
            layers = self._build_parallax_layers(theme, dark_moon)
            self._parallax_cache[pk] = layers

        # Hybrid 1-blit fast-path: when camera is stationary, blit ONE cached opaque frame (0.3ms!)
        # When camera pans, blit the RLE parallax strips directly (zero wasted cache compositing!)
        if not dark_moon:
            cam_i = int(round(cam_x))
            fk = (self.theme_name, cam_i)
            if self._static_frame_surf is not None and self._static_frame_key == fk:
                surface.blit(self._static_frame_surf, (0, 0))
            elif self._last_cam_key == fk:
                if self._static_frame_surf is None:
                    self._static_frame_surf = fast_convert(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)))
                s = self._static_frame_surf
                s.blit(sky_surf, (0, 0))
                for strip, factor, top_y in layers:
                    off_x = max(0, min(strip.get_width() - SCREEN_WIDTH, int(round(cam_i * factor))))
                    s.blit(strip, (0, top_y), area=pygame.Rect(off_x, 0, SCREEN_WIDTH, strip.get_height()))
                self._draw_ground(s, cam_i, theme=theme, dark_moon=False)
                self._static_frame_key = fk
                surface.blit(s, (0, 0))
            else:
                self._last_cam_key = fk
                surface.blit(sky_surf, (0, 0))
                for strip, factor, top_y in layers:
                    off_x = max(0, min(strip.get_width() - SCREEN_WIDTH, int(round(cam_x * factor))))
                    surface.blit(strip, (0, top_y), area=pygame.Rect(off_x, 0, SCREEN_WIDTH, strip.get_height()))
                self._draw_ground(surface, cam_x, theme=theme, dark_moon=False)
            cloud_col = theme["cloud_color"]
            for cx, cy, scale, _ in self.clouds:
                sx = cx - cam_x * 0.16
                if -160 <= sx <= SCREEN_WIDTH + 160:
                    self._draw_cloud(surface, sx, cy, scale, cloud_col)
            return

        surface.blit(sky_surf, (0, 0))
        self._draw_dark_moon_celestial(surface, theme, anim_time)
        cloud_col = theme["cloud_color"]
        for cx, cy, scale, _ in self.clouds:
            sx = cx - cam_x * 0.16
            if -160 <= sx <= SCREEN_WIDTH + 160:
                self._draw_cloud(surface, sx, cy, scale, cloud_col)
        for strip, factor, top_y in layers:
            off_x = max(0, min(strip.get_width() - SCREEN_WIDTH, int(round(cam_x * factor))))
            surface.blit(strip, (0, top_y), area=pygame.Rect(off_x, 0, SCREEN_WIDTH, strip.get_height()))
        self._draw_ground(surface, cam_x, theme=theme, dark_moon=True)

    def update(self, dt: float) -> None:
        for cloud in self.clouds:
            cloud[0] += cloud[3] * dt
            if cloud[0] > WORLD_WIDTH + 180:
                cloud[0] = -180.0

    def draw(
        self,
        surface: pygame.Surface,
        cam_x: float,
        dark_moon_env: float = 0.0,
        anim_time: float = 0.0,
    ) -> None:
        if dark_moon_env >= 0.99:
            self._draw_scene_with_theme(surface, cam_x, self._black_moon_theme, self._dark_sky_surface, dark_moon=True, anim_time=anim_time)
            return

        self._draw_scene_with_theme(surface, cam_x, self.theme, self.sky_surface, dark_moon=(self.theme_name == "black_moon"), anim_time=anim_time)

        if dark_moon_env > 0.01:
            self._draw_scene_with_theme(self._dark_bg_surface, cam_x, self._black_moon_theme, self._dark_sky_surface, dark_moon=True, anim_time=anim_time)
            self._dark_bg_surface.set_alpha(max(0, min(255, int(255 * dark_moon_env))))
            surface.blit(self._dark_bg_surface, (0, 0))

    def _draw_cloud(self, surface: pygame.Surface, sx: float, sy: float, scale: float, color: tuple[int, int, int]) -> None:
        sq = int(round(scale * 10.0))
        ck = (sq, color)
        cs = self._cloud_cache.get(ck)
        if cs is None:
            sc = sq / 10.0
            puffs = [
                (-36, 8, 22),
                (-16, -4, 28),
                (12, -8, 31),
                (38, 4, 24),
                (6, 12, 24),
            ]
            w = int(math.ceil(156 * sc)) + 16
            h = int(math.ceil(96 * sc)) + 16
            mx, my = w // 2, h // 2
            raw = pygame.Surface((w, h), pygame.SRCALPHA)
            shade = tuple(max(0, c - 18) for c in color)
            for ox, oy, r in puffs:
                pygame.draw.circle(raw, (*shade, 255), (int(mx + ox * sc), int(my + (oy + 5) * sc)), int(r * sc))
            for ox, oy, r in puffs:
                pygame.draw.circle(raw, (*color, 255), (int(mx + ox * sc), int(my + oy * sc)), int(r * sc))
            cs = fast_convert_alpha(raw)
            if len(self._cloud_cache) > 64:
                self._cloud_cache.clear()
            self._cloud_cache[ck] = cs
        surface.blit(cs, (int(sx - cs.get_width() // 2), int(sy - cs.get_height() // 2)))

    def _draw_mountains(
        self,
        surface: pygame.Surface,
        offset: float,
        color: tuple[int, int, int],
        base_y: float,
        amp: float,
        freq: float,
        phase: float,
    ) -> None:
        pts: list[tuple[int, int]] = [(0, GROUND_Y + 4)]
        step = 32
        for sx in range(0, SCREEN_WIDTH + step, step):
            wx = sx + offset
            # Triangular-ish layered mountain peaks
            h = (
                abs(math.sin(wx * freq + phase)) * amp
                + abs(math.cos(wx * freq * 1.7 + phase * 2.1)) * (amp * 0.45)
            )
            pts.append((sx, int(base_y - h)))
        pts.append((SCREEN_WIDTH, GROUND_Y + 4))
        pygame.draw.polygon(surface, color, pts)

    def _draw_hill_layer(
        self,
        surface: pygame.Surface,
        offset: float,
        color: tuple[int, int, int],
        base_y: float,
        amp1: float,
        amp2: float,
        f1: float,
        f2: float,
        phase: float,
    ) -> None:
        pts: list[tuple[int, int]] = [(0, GROUND_Y + 4)]
        step = 24
        for sx in range(0, SCREEN_WIDTH + step, step):
            wx = sx + offset
            y = base_y - amp1 * math.sin(wx * f1 + phase) - amp2 * math.cos(wx * f2)
            pts.append((sx, int(y)))
        pts.append((SCREEN_WIDTH, GROUND_Y + 4))
        pygame.draw.polygon(surface, color, pts)

    def _build_ground_strip(self, th: dict, dark_moon: bool) -> pygame.Surface:
        pad = self._ground_top_pad
        strip_h = (SCREEN_HEIGHT - GROUND_Y) + pad
        strip = pygame.Surface((WORLD_WIDTH, strip_h), pygame.SRCALPHA)
        dirt_top = th["dirt_top"]
        dirt_bot = th["dirt_bottom"]
        grass_top = th["grass_top"]
        grass_edge = th["grass_edge"]

        pygame.draw.rect(strip, (*dirt_top, 255), (0, pad, WORLD_WIDTH, SCREEN_HEIGHT - GROUND_Y))
        pygame.draw.rect(strip, (*dirt_bot, 255), (0, pad + 38, WORLD_WIDTH, SCREEN_HEIGHT - GROUND_Y - 38))
        pebble_col = tuple(max(0, c - 12 if dark_moon else c - 22) for c in dirt_top)
        for px, py, pw, ph in self.pebbles:
            pygame.draw.ellipse(strip, (*pebble_col, 255), (int(px), int(py - GROUND_Y + pad), pw, ph))

        pygame.draw.rect(strip, (*grass_edge, 255), (0, pad, WORLD_WIDTH, 20))
        pygame.draw.rect(strip, (*grass_top, 255), (0, pad, WORLD_WIDTH, 13))
        rim_col = (56, 36, 98) if dark_moon else tuple(min(255, c + 28) for c in grass_top)
        pygame.draw.line(strip, (*rim_col, 255), (0, pad), (WORLD_WIDTH, pad), 2)

        for gx, gh in self.grass_tufts:
            ix = int(gx)
            pygame.draw.polygon(strip, (*grass_top, 255), [(ix - 5, pad + 1), (ix - 1, pad - gh), (ix + 3, pad + 1)])
            pygame.draw.polygon(strip, (*grass_edge, 255), [(ix + 1, pad + 1), (ix + 6, pad - gh + 2), (ix + 8, pad + 1)])

        for fx, fcol in self.flowers:
            ix = int(fx)
            pygame.draw.line(strip, (*grass_edge, 255), (ix, pad), (ix, pad - 7), 2)
            if dark_moon:
                pygame.draw.circle(strip, (118, 82, 178, 255), (ix, pad - 8), 3)
                pygame.draw.circle(strip, (196, 162, 255, 255), (ix, pad - 8), 1)
            else:
                pygame.draw.circle(strip, (*fcol, 255), (ix, pad - 8), 3)
                pygame.draw.circle(strip, (255, 224, 64, 255), (ix, pad - 8), 1)

        return fast_convert_alpha(strip)

    def _draw_ground(self, surface: pygame.Surface, cam_x: float, theme: dict | None = None, dark_moon: bool = False) -> None:
        th = theme or self.theme
        gk = ("black_moon" if dark_moon else self.theme_name, dark_moon)
        strip = self._ground_cache.get(gk)
        if strip is None:
            strip = self._build_ground_strip(th, dark_moon)
            if len(self._ground_cache) > 12:
                self._ground_cache.clear()
            self._ground_cache[gk] = strip
        src_x = max(0, min(WORLD_WIDTH - SCREEN_WIDTH, int(round(cam_x))))
        surface.blit(strip, (0, GROUND_Y - self._ground_top_pad), area=pygame.Rect(src_x, 0, SCREEN_WIDTH, strip.get_height()))
