"""Procedural multi-layer parallax sky, clouds, mountains, hills, and terrain renderer."""

from __future__ import annotations

import math
import random
import pygame

from constants import GROUND_Y, SCREEN_HEIGHT, SCREEN_WIDTH, THEMES, WORLD_WIDTH, fast_convert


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

    def set_theme(self, theme_name: str) -> None:
        if theme_name != self.theme_name:
            self.theme_name = theme_name
            self.theme = THEMES.get(theme_name, THEMES["meadow"])
            self.sky_surface = self._build_sky_surface(self.theme, dark_moon=(theme_name == "black_moon"))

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
        pulse = 1.0 + 0.04 * math.sin(anim_time * 4.2)
        moon_s = pygame.Surface((320, 320), pygame.SRCALPHA)
        mc = 160

        # Ominous violet-obsidian Dark Moon eclipse corona
        pygame.draw.circle(moon_s, (86, 36, 186, 56), (mc, mc), int(134 * pulse))
        pygame.draw.circle(moon_s, (148, 68, 255, 98), (mc, mc), int(102 * pulse))
        pygame.draw.circle(moon_s, (214, 154, 255, 162), (mc, mc), int(78 * pulse))
        # Solid pitch-black DARK MOON body replacing the normal sun/moon!
        pygame.draw.circle(moon_s, (7, 4, 16, 255), (mc, mc), 70)
        # Subtle obsidian lunar craters across the dark moon face
        for cx_o, cy_o, cr in ((-22, -16, 14), (24, 12, 18), (-10, 24, 10), (16, -24, 9)):
            pygame.draw.circle(moon_s, (19, 13, 36, 210), (mc + cx_o, mc + cy_o), cr)
            pygame.draw.circle(moon_s, (54, 30, 92, 150), (mc + cx_o, mc + cy_o), cr, 1)
        # Razor silver-violet eclipse rim + ghostly dark crescent + rotating Dark Magic rune arcs
        pygame.draw.circle(moon_s, (226, 188, 255, 242), (mc, mc), 71, 3)
        pygame.draw.arc(moon_s, (255, 248, 255, 250), (mc - 72, mc - 72, 144, 144), 0.35, 2.35, 4)
        for ri in range(8):
            ra = anim_time * 1.15 + ri * (math.tau / 8.0)
            pygame.draw.arc(moon_s, (186, 102, 255, 188), (mc - 92, mc - 92, 184, 184), ra, ra + 0.34, 2)
        surface.blit(moon_s, (mx - mc, my - mc))

    def _draw_scene_with_theme(
        self,
        surface: pygame.Surface,
        cam_x: float,
        theme: dict,
        sky_surf: pygame.Surface,
        dark_moon: bool = False,
        anim_time: float = 0.0,
    ) -> None:
        # 1. Sky gradient + sun/moon (or twinkling stars + pitch-black Dark Moon!)
        surface.blit(sky_surf, (0, 0))
        if dark_moon:
            self._draw_dark_moon_celestial(surface, theme, anim_time)

        # 2. Fluffy parallax clouds (0.16x)
        cloud_col = theme["cloud_color"]
        for cx, cy, scale, _ in self.clouds:
            sx = cx - cam_x * 0.16
            if -160 <= sx <= SCREEN_WIDTH + 160:
                self._draw_cloud(surface, sx, cy, scale, cloud_col)

        # 3. Far mountain ridge (0.24x)
        self._draw_mountains(surface, cam_x * 0.24, theme["mountain_far"], base_y=GROUND_Y - 115, amp=95, freq=0.0031, phase=0.2)
        # 4. Near mountain ridge (0.34x)
        self._draw_mountains(surface, cam_x * 0.34, theme["mountain_near"], base_y=GROUND_Y - 75, amp=68, freq=0.0044, phase=1.8)

        # 5. Rolling back hills (0.48x)
        self._draw_hill_layer(surface, cam_x * 0.48, theme["hill_back"], base_y=GROUND_Y - 46, amp1=44, amp2=22, f1=0.0036, f2=0.0079, phase=0.4)

        # 6. Rolling front hills + silhouette trees (0.65x)
        hill_off = cam_x * 0.65
        self._draw_hill_layer(surface, hill_off, theme["hill_front"], base_y=GROUND_Y - 18, amp1=34, amp2=18, f1=0.0042, f2=0.0085, phase=0.5)
        tree_dark = tuple(max(0, c - 26) for c in theme["hill_front"])
        tree_mid = tuple(max(0, c - 12) for c in theme["hill_front"])
        trunk_col = (20, 14, 28) if dark_moon else (92, 62, 38)
        for tx, ty, sc in self.hill_trees:
            sx = tx - hill_off
            if -60 <= sx <= SCREEN_WIDTH + 60:
                trunk_h = int(18 * sc)
                pygame.draw.rect(surface, trunk_col, (int(sx - 3 * sc), int(ty - trunk_h), max(3, int(6 * sc)), trunk_h + 6))
                pygame.draw.circle(surface, tree_dark, (int(sx - 9 * sc), int(ty - trunk_h - 4 * sc)), int(14 * sc))
                pygame.draw.circle(surface, tree_dark, (int(sx + 10 * sc), int(ty - trunk_h - 3 * sc)), int(13 * sc))
                pygame.draw.circle(surface, tree_mid, (int(sx), int(ty - trunk_h - 14 * sc)), int(16 * sc))

        # 7. Foreground ground terrain (1.0x)
        self._draw_ground(surface, cam_x, theme=theme, dark_moon=dark_moon)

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
        puffs = [
            (-36, 8, 22),
            (-16, -4, 28),
            (12, -8, 31),
            (38, 4, 24),
            (6, 12, 24),
        ]
        shade = tuple(max(0, c - 18) for c in color)
        for ox, oy, r in puffs:
            pygame.draw.circle(surface, shade, (int(sx + ox * scale), int(sy + (oy + 5) * scale)), int(r * scale))
        for ox, oy, r in puffs:
            pygame.draw.circle(surface, color, (int(sx + ox * scale), int(sy + oy * scale)), int(r * scale))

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

    def _draw_ground(self, surface: pygame.Surface, cam_x: float, theme: dict | None = None, dark_moon: bool = False) -> None:
        th = theme or self.theme
        dirt_top = th["dirt_top"]
        dirt_bot = th["dirt_bottom"]
        grass_top = th["grass_top"]
        grass_edge = th["grass_edge"]

        # Layered soil
        soil_rect = pygame.Rect(0, GROUND_Y, SCREEN_WIDTH, SCREEN_HEIGHT - GROUND_Y)
        pygame.draw.rect(surface, dirt_top, soil_rect)
        deep_rect = pygame.Rect(0, GROUND_Y + 38, SCREEN_WIDTH, SCREEN_HEIGHT - GROUND_Y - 38)
        pygame.draw.rect(surface, dirt_bot, deep_rect)

        # Soil pebbles
        pebble_col = tuple(max(0, c - 12 if dark_moon else c - 22) for c in dirt_top)
        for px, py, pw, ph in self.pebbles:
            sx = px - cam_x
            if -20 <= sx <= SCREEN_WIDTH + 20:
                pygame.draw.ellipse(surface, pebble_col, (int(sx), py, pw, ph))

        # Lush grass strip + scalloped lip (dark moonlit obsidian turf during Black Moon!)
        pygame.draw.rect(surface, grass_edge, (0, GROUND_Y, SCREEN_WIDTH, 20))
        pygame.draw.rect(surface, grass_top, (0, GROUND_Y, SCREEN_WIDTH, 13))
        rim_col = (56, 36, 98) if dark_moon else tuple(min(255, c + 28) for c in grass_top)
        pygame.draw.line(surface, rim_col, (0, GROUND_Y), (SCREEN_WIDTH, GROUND_Y), 2)

        # Grass tufts along the top
        for gx, gh in self.grass_tufts:
            sx = int(gx - cam_x)
            if -20 <= sx <= SCREEN_WIDTH + 20:
                pygame.draw.polygon(
                    surface,
                    grass_top,
                    [(sx - 5, GROUND_Y + 1), (sx - 1, GROUND_Y - gh), (sx + 3, GROUND_Y + 1)],
                )
                pygame.draw.polygon(
                    surface,
                    grass_edge,
                    [(sx + 1, GROUND_Y + 1), (sx + 6, GROUND_Y - gh + 2), (sx + 8, GROUND_Y + 1)],
                )

        # Tiny wildflowers (soft eerie moonlit violet blossoms during Black Moon!)
        for fx, fcol in self.flowers:
            sx = int(fx - cam_x)
            if -10 <= sx <= SCREEN_WIDTH + 10:
                pygame.draw.line(surface, grass_edge, (sx, GROUND_Y), (sx, GROUND_Y - 7), 2)
                if dark_moon:
                    pygame.draw.circle(surface, (118, 82, 178), (sx, GROUND_Y - 8), 3)
                    pygame.draw.circle(surface, (196, 162, 255), (sx, GROUND_Y - 8), 1)
                else:
                    pygame.draw.circle(surface, fcol, (sx, GROUND_Y - 8), 3)
                    pygame.draw.circle(surface, (255, 224, 64), (sx, GROUND_Y - 8), 1)
