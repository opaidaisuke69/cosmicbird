"""Particle effects, shockwave rings, floating score popups, and screen shake."""

from __future__ import annotations

import math
import random
import pygame

from constants import (
    DEFAULT_GRAPHICS_QUALITY,
    GOLD,
    GROUND_Y,
    IS_ANDROID,
    MATERIALS,
    WHITE,
    fast_convert_alpha,
    get_font,
    get_graphics_cfg,
    render_outlined_text,
)

# Cache fading circle particle dots by (color, r, alpha_bucket) to avoid per-particle SRCALPHA allocations
_CIRCLE_PARTICLE_CACHE: dict[tuple[tuple[int, int, int], int, int], pygame.Surface] = {}
_CIRCLE_PARTICLE_CACHE_MAX = 512


class Particle:
    """Single procedural visual particle (splinter, shard, dust, feather, spark, smoke)."""

    __slots__ = (
        "x",
        "y",
        "vx",
        "vy",
        "size",
        "color",
        "life",
        "max_life",
        "gravity",
        "drag",
        "shape",
        "angle",
        "spin",
        "grow",
    )

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        size: float,
        color: tuple[int, int, int],
        life: float,
        gravity: float = 540.0,
        drag: float = 0.985,
        shape: str = "circle",
        spin: float = 0.0,
        grow: float = 0.0,
    ) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.size = size
        self.color = color
        self.life = life
        self.max_life = max(0.01, life)
        self.gravity = gravity
        self.drag = drag
        self.shape = shape
        self.angle = random.uniform(0.0, math.tau)
        self.spin = spin
        self.grow = grow

    def update(self, dt: float) -> bool:
        self.life -= dt
        if self.life <= 0.0:
            return False
        self.vy += self.gravity * dt
        damp = self.drag ** (dt * 60.0)
        self.vx *= damp
        self.vy *= damp
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.spin * dt
        self.size = max(1.0, self.size + self.grow * dt)
        # Soft ground bounce for solid debris
        if self.shape in ("splinter", "shard", "chunk", "crown", "helmet") and self.y > GROUND_Y - 2:
            self.y = GROUND_Y - 2
            self.vy *= -0.40
            self.vx *= 0.68
            self.spin *= 0.62
        return True

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        sx = self.x - cam_x
        sy = self.y
        if sx < -80 or sx > surface.get_width() + 80 or sy < -80 or sy > surface.get_height() + 80:
            return
        ratio = max(0.0, min(1.0, self.life / self.max_life))
        alpha = int(255 * (ratio ** 0.7))
        if alpha <= 4:
            return

        r = max(1, int(self.size))
        if self.shape == "circle":
            if alpha >= 245:
                pygame.draw.circle(surface, self.color, (int(sx), int(sy)), r)
            else:
                ab = alpha >> 4
                ck = (self.color, r, ab)
                dot = _CIRCLE_PARTICLE_CACHE.get(ck)
                if dot is None:
                    if len(_CIRCLE_PARTICLE_CACHE) >= _CIRCLE_PARTICLE_CACHE_MAX:
                        for old_k in list(_CIRCLE_PARTICLE_CACHE.keys())[: _CIRCLE_PARTICLE_CACHE_MAX // 4]:
                            _CIRCLE_PARTICLE_CACHE.pop(old_k, None)
                    tmp = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
                    pygame.draw.circle(tmp, (*self.color, min(255, ab * 16 + 8)), (r + 1, r + 1), r)
                    dot = fast_convert_alpha(tmp)
                    _CIRCLE_PARTICLE_CACHE[ck] = dot
                surface.blit(dot, (int(sx - r - 1), int(sy - r - 1)))
        elif self.shape == "splinter":
            length = max(4.0, self.size * 2.4)
            width = max(2.0, self.size * 0.65)
            self._draw_rotated_poly(
                surface,
                sx,
                sy,
                [
                    (-length * 0.5, -width * 0.5),
                    (length * 0.5, -width * 0.4),
                    (length * 0.5, width * 0.5),
                    (-length * 0.5, width * 0.4),
                ],
                alpha,
            )
        elif self.shape == "shard":
            s = self.size * 1.4
            self._draw_rotated_poly(
                surface,
                sx,
                sy,
                [(-s, -s * 0.25), (s * 0.2, -s * 0.8), (s, s * 0.3), (-s * 0.3, s * 0.7)],
                alpha,
                outline=(235, 252, 255),
            )
        elif self.shape == "chunk":
            s = self.size * 1.15
            self._draw_rotated_poly(
                surface,
                sx,
                sy,
                [(-s, -s * 0.5), (0, -s), (s * 0.9, -s * 0.3), (s * 0.6, s * 0.8), (-s * 0.7, s * 0.7)],
                alpha,
                outline=(52, 56, 64),
            )
        elif self.shape == "feather":
            s = self.size
            self._draw_rotated_poly(
                surface,
                sx,
                sy,
                [(-s * 1.4, 0), (-s * 0.2, -s * 0.65), (s * 1.4, 0), (-s * 0.2, s * 0.65)],
                alpha,
            )
        elif self.shape == "star":
            pts = []
            outer = self.size * 1.4
            inner = self.size * 0.58
            for i in range(10):
                ang = self.angle + i * math.pi / 5.0
                rad = outer if i % 2 == 0 else inner
                pts.append((math.cos(ang) * rad, math.sin(ang) * rad))
            self._draw_rotated_poly(surface, sx, sy, pts, alpha, rotate=False)
        elif self.shape == "crown":
            s = self.size
            pts = [
                (-s, s * 0.55),
                (-s * 1.1, -s * 0.65),
                (-s * 0.4, 0.0),
                (0.0, -s * 1.05),
                (s * 0.4, 0.0),
                (s * 1.1, -s * 0.65),
                (s, s * 0.55),
            ]
            self._draw_rotated_poly(surface, sx, sy, pts, alpha, outline=(146, 92, 14))
        elif self.shape == "helmet":
            s = self.size
            pts = [
                (-s * 1.15, s * 0.35),
                (-s * 0.95, -s * 0.55),
                (-s * 0.35, -s * 0.95),
                (s * 0.35, -s * 0.95),
                (s * 0.95, -s * 0.55),
                (s * 1.15, s * 0.35),
            ]
            self._draw_rotated_poly(surface, sx, sy, pts, alpha, outline=(38, 44, 54))

    def _draw_rotated_poly(
        self,
        surface: pygame.Surface,
        sx: float,
        sy: float,
        local_pts: list[tuple[float, float]],
        alpha: int,
        outline: tuple[int, int, int] | None = None,
        rotate: bool = True,
    ) -> None:
        ca = math.cos(self.angle) if rotate else 1.0
        sa = math.sin(self.angle) if rotate else 0.0
        pts = [(sx + px * ca - py * sa, sy + px * sa + py * ca) for px, py in local_pts]
        if alpha >= 235:
            pygame.draw.polygon(surface, self.color, pts)
            if outline:
                pygame.draw.polygon(surface, outline, pts, 1)
            return
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        min_x, max_x = int(min(xs)) - 2, int(max(xs)) + 2
        min_y, max_y = int(min(ys)) - 2, int(max(ys)) + 2
        w, h = max(2, max_x - min_x), max(2, max_y - min_y)
        tmp = pygame.Surface((w, h), pygame.SRCALPHA)
        rel_pts = [(p[0] - min_x, p[1] - min_y) for p in pts]
        pygame.draw.polygon(tmp, (*self.color, alpha), rel_pts)
        if outline:
            pygame.draw.polygon(tmp, (*outline, alpha), rel_pts, 1)
        surface.blit(tmp, (min_x, min_y))


class BlockDebris:
    """Actual broken block slab/fragment spinning outward with material trim & ground bounces."""

    __slots__ = (
        "x", "y", "vx", "vy", "w", "h", "angle", "spin",
        "fill", "border", "highlight", "life", "max_life", "bounces", "material",
    )

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        w: float,
        h: float,
        angle: float,
        spin: float,
        material: str,
        life: float = 0.85,
    ) -> None:
        cfg = MATERIALS.get(material, MATERIALS["wood"])
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.w = max(8.0, w)
        self.h = max(7.0, h)
        self.angle = angle
        self.spin = spin
        self.material = material
        self.fill = cfg["fill"]
        self.border = cfg["border"]
        self.highlight = cfg["highlight"]
        self.life = life
        self.max_life = max(0.05, life)
        self.bounces = 0

    def update(self, dt: float) -> bool:
        self.life -= dt
        if self.life <= 0.0:
            return False
        self.vy += 760.0 * dt
        damp = 0.992 ** (dt * 60.0)
        self.vx *= damp
        self.vy *= damp
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.spin * dt
        half_r = max(self.w, self.h) * 0.36
        if self.y + half_r > GROUND_Y:
            self.y = GROUND_Y - half_r
            self.vy *= -0.36
            self.vx *= 0.68
            self.spin *= 0.62
            self.bounces += 1
        return True

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        sx = self.x - cam_x
        sy = self.y
        if sx < -90 or sx > surface.get_width() + 90 or sy < -90 or sy > surface.get_height() + 90:
            return
        ratio = max(0.0, min(1.0, self.life / self.max_life))
        alpha = 255 if ratio > 0.35 else int(255 * (ratio / 0.35))
        if alpha <= 6:
            return

        hw, hh = self.w * 0.5, self.h * 0.5
        # Jagged broken polygon slab (fractured edge on one side!)
        local_pts = [
            (-hw, -hh),
            (hw * 0.85, -hh),
            (hw, -hh * 0.2),
            (hw * 0.72, hh * 0.45),
            (hw * 0.95, hh),
            (-hw * 0.85, hh),
            (-hw, hh * 0.25),
        ]
        ca, sa = math.cos(self.angle), math.sin(self.angle)
        pts = [(sx + px * ca - py * sa, sy + px * sa + py * ca) for px, py in local_pts]
        hi_pts = [pts[0], pts[1], pts[2]]
        base_alpha = int(alpha * (0.78 if self.material == "glass" else 1.0))

        if base_alpha >= 245:
            pygame.draw.polygon(surface, self.fill, pts)
            pygame.draw.lines(surface, self.highlight, False, hi_pts, 2)
            pygame.draw.polygon(surface, self.border, pts, 2)
        else:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            mx, Mx = int(min(xs)) - 3, int(max(xs)) + 3
            my, My = int(min(ys)) - 3, int(max(ys)) + 3
            tmp = pygame.Surface((max(4, Mx - mx), max(4, My - my)), pygame.SRCALPHA)
            rel = [(p[0] - mx, p[1] - my) for p in pts]
            pygame.draw.polygon(tmp, (*self.fill, base_alpha), rel)
            pygame.draw.lines(tmp, (*self.highlight, base_alpha), False, [rel[0], rel[1], rel[2]], 2)
            pygame.draw.polygon(tmp, (*self.border, base_alpha), rel, 2)
            surface.blit(tmp, (mx, my))


class ShockwaveRing:
    """Expanding shockwave / explosion ring visual effect."""

    def __init__(
        self,
        x: float,
        y: float,
        max_radius: float,
        color: tuple[int, int, int],
        duration: float = 0.35,
        width: int = 8,
        fill_alpha: int = 75,
    ) -> None:
        self.x = x
        self.y = y
        self.max_radius = max_radius
        self.color = color
        self.duration = duration
        self.elapsed = 0.0
        self.width = width
        self.fill_alpha = fill_alpha

    def update(self, dt: float) -> bool:
        self.elapsed += dt
        return self.elapsed < self.duration

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        t = min(1.0, self.elapsed / max(0.01, self.duration))
        eased = 1.0 - (1.0 - t) ** 3
        radius = max(4, int(self.max_radius * eased))
        alpha = int(255 * (1.0 - t))
        if alpha <= 4:
            return
        size = radius * 2 + 16
        tmp = pygame.Surface((size, size), pygame.SRCALPHA)
        center = (size // 2, size // 2)
        if self.fill_alpha > 0:
            fa = int(self.fill_alpha * (1.0 - t))
            if fa > 2:
                pygame.draw.circle(tmp, (*self.color, fa), center, radius)
        ring_w = max(1, int(self.width * (1.0 - t * 0.65)))
        pygame.draw.circle(tmp, (*self.color, alpha), center, radius, ring_w)
        surface.blit(tmp, (int(self.x - cam_x - size // 2), int(self.y - size // 2)))


class FloatingText:
    """Floating score / status popup that rises and fades."""

    def __init__(
        self,
        x: float,
        y: float,
        text: str,
        color: tuple[int, int, int] = GOLD,
        size: int = 24,
        duration: float = 1.15,
    ) -> None:
        self.x = x
        self.y = y
        self.text = text
        self.vy = -58.0
        self.duration = duration
        self.elapsed = 0.0
        self.surf = render_outlined_text(text, get_font(size, bold=True), color, outline_width=2)

    def update(self, dt: float) -> bool:
        self.elapsed += dt
        self.y += self.vy * dt
        self.vy *= 0.96 ** (dt * 60.0)
        return self.elapsed < self.duration

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        t = self.elapsed / max(0.01, self.duration)
        alpha = 255 if t < 0.6 else int(255 * max(0.0, (1.0 - t) / 0.4))
        if alpha >= 250:
            img = self.surf
        else:
            img = self.surf.copy()
            img.set_alpha(alpha)
        rect = img.get_rect(center=(int(self.x - cam_x), int(self.y)))
        surface.blit(img, rect)


class ParticleSystem:
    """Manages particles, shockwaves, lightning/beam FX, floating texts, and screen shake."""

    def __init__(self) -> None:
        self.particles: list[Particle] = []
        self.debris: list[BlockDebris] = []
        self.rings: list[ShockwaveRing] = []
        self.texts: list[FloatingText] = []
        self.beams: list[dict] = []
        self.bolts: list[dict] = []
        self.pillars: list[dict] = []
        self.slashes: list[dict] = []
        self.vortexes: list[dict] = []
        self.flashes: list[dict] = []
        self._flash_surf: pygame.Surface | None = None
        self.shake_intensity: float = 0.0
        self.shake_offset: tuple[int, int] = (0, 0)
        self.graphics_quality: str = DEFAULT_GRAPHICS_QUALITY
        self.max_particles: int = 200 if IS_ANDROID else 480
        self.max_debris: int = 48 if IS_ANDROID else 110
        self.particle_mult: float = 0.68 if IS_ANDROID else 1.0
        self.set_graphics_quality(DEFAULT_GRAPHICS_QUALITY)

    def set_graphics_quality(self, quality: str) -> None:
        cfg = get_graphics_cfg(quality)
        self.graphics_quality = str(cfg["key"])
        self.max_particles = int(cfg["max_particles"])
        self.max_debris = int(cfg["max_debris"])
        self.particle_mult = float(cfg["particle_mult"])

    def clear(self) -> None:
        self.particles.clear()
        self.debris.clear()
        self.rings.clear()
        self.texts.clear()
        self.beams.clear()
        self.bolts.clear()
        self.pillars.clear()
        self.slashes.clear()
        self.vortexes.clear()
        self.flashes.clear()
        self.shake_intensity = 0.0
        self.shake_offset = (0, 0)

    def spawn_sky_pillar(
        self,
        x: float,
        color: tuple[int, int, int] = GOLD,
        width: int = 58,
        duration: float = 0.56,
        top_y: float = 0.0,
    ) -> None:
        """Spawn a towering animated sky-to-ground Cosmic Energy Pillar with shockwave base!"""
        self.pillars.append(
            {"x": float(x), "color": color, "width": int(width), "top_y": float(top_y), "elapsed": 0.0, "duration": float(duration)}
        )
        self.spawn_ring(x, GROUND_Y - 12.0, width * 2.2, color, duration=min(0.45, duration), width=8, fill_alpha=72)

    def spawn_slash_arc(
        self,
        x: float,
        y: float,
        radius: float = 115.0,
        angle: float = 0.0,
        color: tuple[int, int, int] = GOLD,
        duration: float = 0.34,
    ) -> None:
        """Spawn a razor curved anime energy crescent slash!"""
        self.slashes.append(
            {"x": float(x), "y": float(y), "radius": float(radius), "angle": float(angle), "color": color, "elapsed": 0.0, "duration": float(duration)}
        )

    def spawn_vortex(
        self,
        x: float,
        y: float,
        radius: float = 190.0,
        color: tuple[int, int, int] = (182, 86, 255),
        duration: float = 0.58,
    ) -> None:
        """Spawn a swirling concentric Cosmic Vortex / Singularity animation!"""
        self.vortexes.append(
            {"x": float(x), "y": float(y), "radius": float(radius), "color": color, "elapsed": 0.0, "duration": float(duration)}
        )

    def spawn_screen_flash(
        self,
        color: tuple[int, int, int] = WHITE,
        alpha: int = 85,
        duration: float = 0.24,
    ) -> None:
        """Spawn a brief high-impact screen flash for Exotic & Legendary Cosmic Ultimates."""
        self.flashes.append({"color": color, "alpha": int(alpha), "elapsed": 0.0, "duration": float(duration)})

    def spawn_cosmic_tier_burst(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int],
        tier: str,
    ) -> None:
        """Spawn crisp tier-scaled animated skill activation bursts for Cosmic Birds (60FPS mobile safe!)."""
        cnt_map = {"Common": 10, "Rare": 14, "Epic": 18, "Exotic": 24, "Legendary": 30}
        rad_map = {"Common": 115.0, "Rare": 165.0, "Epic": 225.0, "Exotic": 295.0, "Legendary": 370.0}
        cnt = cnt_map.get(tier, 12)
        if IS_ANDROID:
            cnt = max(8, int(cnt * 0.72))
        rad = rad_map.get(tier, 140.0)
        self.spawn_ring(x, y, rad, color, duration=0.38, width=8, fill_alpha=68)
        self.spawn_ring(x, y, rad * 0.62, WHITE, duration=0.26, width=4, fill_alpha=88)
        for _ in range(cnt):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(140.0, 480.0 if tier in ("Exotic", "Legendary") else 340.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-10.0, 10.0),
                    y + random.uniform(-10.0, 10.0),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - random.uniform(10.0, 75.0),
                    size=random.uniform(3.6, 8.2 if tier in ("Exotic", "Legendary") else 6.2),
                    color=random.choice([color, WHITE, GOLD if tier == "Legendary" else color]),
                    life=random.uniform(0.28, 0.62),
                    gravity=-30.0 if tier in ("Exotic", "Legendary") else 120.0,
                    drag=0.91,
                    shape=random.choice(["star", "shard", "circle"]),
                    spin=random.uniform(-16.0, 16.0),
                )
            )
        if tier == "Exotic":
            self.spawn_vortex(x, y, radius=rad * 0.78, color=color, duration=0.52)
            self.spawn_screen_flash(color, alpha=64, duration=0.20)
        elif tier == "Legendary":
            self.spawn_vortex(x, y, radius=rad * 0.90, color=GOLD, duration=0.65)
            self.spawn_screen_flash(GOLD, alpha=92, duration=0.26)

    def spawn_beam(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        color: tuple[int, int, int] = (255, 224, 72),
        width: int = 16,
        duration: float = 0.32,
    ) -> None:
        self.beams.append(
            {"start": start, "end": end, "color": color, "width": width, "elapsed": 0.0, "duration": duration}
        )

    def spawn_lightning(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        color: tuple[int, int, int] = (108, 244, 255),
        duration: float = 0.34,
    ) -> None:
        """Create a jagged multi-segment electric lightning bolt between two world points."""
        sx, sy = start
        ex, ey = end
        segs = 7
        pts = [(sx, sy)]
        dx, dy = ex - sx, ey - sy
        dist = max(1.0, math.hypot(dx, dy))
        px, py = -dy / dist, dx / dist
        for i in range(1, segs):
            t = i / segs
            jitter = random.uniform(-20.0, 20.0)
            pts.append((sx + dx * t + px * jitter, sy + dy * t + py * jitter))
        pts.append((ex, ey))
        self.bolts.append({"pts": pts, "color": color, "elapsed": 0.0, "duration": duration})

    def add_shake(self, amount: float) -> None:
        self.shake_intensity = min(28.0, max(self.shake_intensity, amount))

    def spawn_text(
        self,
        x: float,
        y: float,
        text: str,
        color: tuple[int, int, int] = GOLD,
        size: int = 24,
        duration: float = 1.15,
    ) -> None:
        self.texts.append(FloatingText(x, y, text, color, size, duration))

    def spawn_ring(
        self,
        x: float,
        y: float,
        max_radius: float,
        color: tuple[int, int, int],
        duration: float = 0.35,
        width: int = 8,
        fill_alpha: int = 70,
    ) -> None:
        self.rings.append(ShockwaveRing(x, y, max_radius, color, duration, width, fill_alpha))

    def spawn_block_destroy(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        angle: float,
        material: str,
        vx: float = 0.0,
        vy: float = 0.0,
    ) -> None:
        """Rich block-shatter destruction animation: broken tumbling slabs + fracture flash + material burst!"""
        cfg = MATERIALS.get(material, MATERIALS["wood"])
        # 1. Fracture flash shockwave ring tailored to material
        ring_col = cfg["highlight"]
        if material == "obsidian_block":
            ring_col = (255, 134, 42)
        elif material == "mythril":
            ring_col = GOLD
        elif material == "glass":
            ring_col = (212, 248, 255)
        span_r = max(24.0, min(62.0, math.hypot(width, height) * 0.55))
        self.spawn_ring(x, y, span_r, ring_col, duration=0.22, width=5, fill_alpha=85)

        # 2. Split the block's geometry into 4–6 spinning broken slabs inheriting velocity!
        cols = 3 if width >= 72.0 else 2
        rows = 3 if height >= 72.0 else 2
        if cols * rows > 6:
            if width >= height:
                cols, rows = 3, 2
            else:
                cols, rows = 2, 3
        piece_w = max(9.0, (width / cols) * 0.92)
        piece_h = max(8.0, (height / rows) * 0.92)
        ca, sa = math.cos(angle), math.sin(angle)

        for r_i in range(rows):
            for c_i in range(cols):
                lx = ((c_i + 0.5) / cols - 0.5) * width
                ly = ((r_i + 0.5) / rows - 0.5) * height
                wx = x + lx * ca - ly * sa
                wy = y + lx * sa + ly * ca
                out_ang = math.atan2(wy - y, wx - x) + random.uniform(-0.45, 0.45)
                kick = random.uniform(115.0, 275.0)
                pvx = vx * 0.42 + math.cos(out_ang) * kick
                pvy = vy * 0.42 + math.sin(out_ang) * kick - random.uniform(65.0, 155.0)
                self.debris.append(
                    BlockDebris(
                        wx,
                        wy,
                        pvx,
                        pvy,
                        piece_w * random.uniform(0.82, 1.08),
                        piece_h * random.uniform(0.82, 1.08),
                        angle + random.uniform(-0.25, 0.25),
                        random.uniform(-11.0, 11.0),
                        material,
                        life=random.uniform(0.68, 1.08),
                    )
                )

        # 3. Material-specific extra sparks / molten embers / celestial stars
        if material in ("iron", "titanium"):
            for _ in range(10):
                ang = random.uniform(0.0, math.tau)
                spd = random.uniform(180.0, 420.0)
                self.particles.append(
                    Particle(
                        x, y, math.cos(ang) * spd, math.sin(ang) * spd - 60.0,
                        size=random.uniform(2.5, 4.5),
                        color=random.choice([GOLD, WHITE, (148, 242, 255)]),
                        life=random.uniform(0.28, 0.55),
                        gravity=540.0, drag=0.96, shape="circle",
                    )
                )
        elif material == "obsidian_block":
            for _ in range(12):
                ang = random.uniform(0.0, math.tau)
                spd = random.uniform(120.0, 340.0)
                self.particles.append(
                    Particle(
                        x, y, math.cos(ang) * spd, math.sin(ang) * spd - 90.0,
                        size=random.uniform(3.5, 6.5),
                        color=random.choice([(255, 114, 34), (255, 212, 72), (242, 62, 24)]),
                        life=random.uniform(0.42, 0.78),
                        gravity=320.0, drag=0.95, shape="circle",
                    )
                )
        elif material == "mythril":
            for _ in range(8):
                ang = random.uniform(0.0, math.tau)
                spd = random.uniform(130.0, 320.0)
                self.particles.append(
                    Particle(
                        x, y, math.cos(ang) * spd, math.sin(ang) * spd - 70.0,
                        size=random.uniform(5.0, 8.0),
                        color=random.choice([GOLD, (206, 132, 255), WHITE]),
                        life=random.uniform(0.45, 0.85),
                        gravity=220.0, drag=0.95, shape="star", spin=random.uniform(-9.0, 9.0),
                    )
                )

        # 4. Crisp material splinters/shards/dust burst
        self.spawn_material_burst(x, y, material, count=16 if material != "glass" else 22)

    def spawn_material_burst(self, x: float, y: float, material: str, count: int = 16) -> None:
        cfg = MATERIALS.get(material, MATERIALS["wood"])
        colors = cfg["particle_colors"]
        shape_map = {
            "glass": "shard",
            "wood": "splinter",
            "stone": "chunk",
            "reinforced": "chunk",
            "iron": "shard",
            "obsidian_block": "chunk",
            "titanium": "shard",
            "mythril": "shard",
            "tnt": "splinter",
        }
        shape = shape_map.get(material, "splinter")
        for _ in range(count):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(80.0, 340.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-10, 10),
                    y + random.uniform(-10, 10),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - random.uniform(40, 150),
                    size=random.uniform(4.0, 8.5),
                    color=random.choice(colors),
                    life=random.uniform(0.45, 0.95),
                    gravity=640.0,
                    drag=0.985,
                    shape=shape,
                    spin=random.uniform(-12.0, 12.0),
                )
            )
        # Subtle dust puff
        for _ in range(5):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(20.0, 95.0)
            self.particles.append(
                Particle(
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 20.0,
                    size=random.uniform(7.0, 13.0),
                    color=(224, 224, 228) if material == "glass" else (202, 194, 182),
                    life=random.uniform(0.3, 0.55),
                    gravity=-30.0,
                    drag=0.93,
                    shape="circle",
                    grow=10.0,
                )
            )

    def spawn_feathers(self, x: float, y: float, color: tuple[int, int, int], count: int = 10) -> None:
        for _ in range(count):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(45.0, 195.0)
            self.particles.append(
                Particle(
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 40.0,
                    size=random.uniform(5.0, 8.5),
                    color=color,
                    life=random.uniform(0.65, 1.35),
                    gravity=95.0,
                    drag=0.94,
                    shape="feather",
                    spin=random.uniform(-6.0, 6.0),
                )
            )

    def spawn_bird_death_poof(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int],
        radius: float = 20.0,
    ) -> None:
        """Dramatic cartoon explosion animation when a bird dies — purely visual, ZERO damage!"""
        # Expanding bright comic pop rings
        self.spawn_ring(x, y, radius * 3.4, WHITE, duration=0.28, width=8, fill_alpha=125)
        self.spawn_ring(x, y, radius * 4.4, color, duration=0.38, width=6, fill_alpha=65)
        self.spawn_ring(x, y, radius * 2.2, GOLD, duration=0.22, width=5, fill_alpha=85)

        # Billowing white & tinted cartoon explosion cloud puffs
        light_tint = (min(255, color[0] + 95), min(255, color[1] + 95), min(255, color[2] + 95))
        for _ in range(16):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(40.0, 185.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-10, 10),
                    y + random.uniform(-10, 10),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 30.0,
                    size=random.uniform(12.0, 23.0),
                    color=random.choice([WHITE, (246, 248, 252), light_tint]),
                    life=random.uniform(0.42, 0.82),
                    gravity=-55.0,
                    drag=0.91,
                    shape="circle",
                    grow=18.0,
                )
            )

        # Burst of fluttering bird feathers scattering everywhere
        for _ in range(18):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(80.0, 275.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-8, 8),
                    y + random.uniform(-8, 8),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 65.0,
                    size=random.uniform(6.0, 10.5),
                    color=random.choice([color, light_tint]),
                    life=random.uniform(0.85, 1.55),
                    gravity=85.0,
                    drag=0.935,
                    shape="feather",
                    spin=random.uniform(-9.0, 9.0),
                )
            )

        # Comic stars & bright spark motes
        for _ in range(9):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(110.0, 260.0)
            self.particles.append(
                Particle(
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 55.0,
                    size=random.uniform(5.5, 9.0),
                    color=random.choice([GOLD, WHITE, light_tint]),
                    life=random.uniform(0.45, 0.85),
                    gravity=240.0,
                    drag=0.95,
                    shape="star",
                    spin=random.uniform(-10.0, 10.0),
                )
            )

        self.spawn_text(x, y - radius - 10, "POOF!", WHITE, size=20, duration=0.75)

    def spawn_pig_pop(self, x: float, y: float, radius: float = 20.0, tier: str = "minion") -> None:
        self.spawn_ring(x, y, radius * 3.4, (235, 255, 210), duration=0.32, width=7, fill_alpha=85)
        self.spawn_ring(x, y, radius * 2.1, WHITE, duration=0.22, width=5, fill_alpha=110)
        if tier in ("king", "emperor"):
            self.spawn_ring(x, y, radius * 4.4, GOLD, duration=0.40, width=8, fill_alpha=68)
        for _ in range(18):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(40.0, 175.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-8, 8),
                    y + random.uniform(-8, 8),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 30.0,
                    size=random.uniform(11.0, 22.0),
                    color=random.choice([(245, 252, 240), (196, 244, 168), (255, 255, 255), (146, 224, 96)]),
                    life=random.uniform(0.42, 0.82),
                    gravity=-52.0,
                    drag=0.91,
                    shape="circle",
                    grow=16.0,
                )
            )
        # Actual spinning headgear (Helmet / Knight Helm / Royal Crown!) flying into the air!
        if tier in ("helmet", "knight"):
            self.particles.append(
                Particle(
                    x, y - radius * 0.7,
                    random.uniform(-160.0, 160.0), -random.uniform(280.0, 410.0),
                    size=max(9.0, radius * 0.56),
                    color=(188, 198, 214) if tier == "knight" else (142, 156, 172),
                    life=1.25, gravity=640.0, drag=0.985, shape="helmet", spin=random.uniform(-11.0, 11.0),
                )
            )
            if tier == "knight":
                self.spawn_feathers(x, y - radius, (226, 44, 54), count=7)
        elif tier in ("king", "emperor"):
            self.particles.append(
                Particle(
                    x, y - radius * 0.85,
                    random.uniform(-150.0, 150.0), -random.uniform(310.0, 440.0),
                    size=max(11.0, radius * 0.56),
                    color=GOLD,
                    life=1.35, gravity=620.0, drag=0.985, shape="crown", spin=random.uniform(-10.0, 10.0),
                )
            )
            if tier == "emperor":
                self.spawn_feathers(x, y, (148, 42, 192), count=10)
        # Extra crown/helmet glint shards for elite pigs
        if tier in ("helmet", "knight", "king", "emperor"):
            shard_col = GOLD if tier in ("king", "emperor") else (186, 198, 214)
            for _ in range(8):
                ang = random.uniform(0.0, math.tau)
                spd = random.uniform(110.0, 260.0)
                self.particles.append(
                    Particle(
                        x,
                        y - radius * 0.5,
                        math.cos(ang) * spd,
                        math.sin(ang) * spd - 85.0,
                        size=random.uniform(5.0, 8.5),
                        color=shard_col,
                        life=random.uniform(0.55, 0.95),
                        gravity=560.0,
                        drag=0.97,
                        shape="shard",
                        spin=random.uniform(-12.0, 12.0),
                    )
                )
        for _ in range(11):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(95.0, 255.0)
            self.particles.append(
                Particle(
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 55.0,
                    size=random.uniform(6.0, 9.5),
                    color=random.choice([GOLD, (255, 244, 150), WHITE, (152, 244, 98)]),
                    life=random.uniform(0.48, 0.88),
                    gravity=270.0,
                    drag=0.96,
                    shape="star",
                    spin=random.uniform(-9.0, 9.0),
                )
            )
        pop_lbl = "ROYAL POP!" if tier in ("king", "emperor") else "POP!"
        self.spawn_text(x, y - radius - 8, pop_lbl, (218, 255, 178) if tier not in ("king", "emperor") else GOLD, size=22, duration=0.82)

    def spawn_explosion(self, x: float, y: float, radius: float = 190.0, shake: float = 18.0) -> None:
        self.add_shake(shake)
        self.spawn_ring(x, y, radius * 1.05, (255, 168, 52), duration=0.38, width=12, fill_alpha=90)
        self.spawn_ring(x, y, radius * 0.72, (255, 242, 172), duration=0.25, width=7, fill_alpha=110)

        # Fiery core particles
        for _ in range(28):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(90.0, radius * 2.8)
            self.particles.append(
                Particle(
                    x + random.uniform(-12, 12),
                    y + random.uniform(-12, 12),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 40.0,
                    size=random.uniform(8.0, 20.0),
                    color=random.choice(
                        [(255, 236, 120), (255, 156, 42), (242, 74, 34), (255, 112, 32)]
                    ),
                    life=random.uniform(0.32, 0.72),
                    gravity=140.0,
                    drag=0.93,
                    shape="circle",
                    grow=-8.0,
                )
            )
        # Rising smoke billows
        for _ in range(18):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(30.0, 140.0)
            shade = random.randint(52, 108)
            self.particles.append(
                Particle(
                    x + random.uniform(-18, 18),
                    y + random.uniform(-18, 18),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 70.0,
                    size=random.uniform(14.0, 26.0),
                    color=(shade, shade, shade + 6),
                    life=random.uniform(0.6, 1.25),
                    gravity=-85.0,
                    drag=0.94,
                    shape="circle",
                    grow=16.0,
                )
            )
        # Hot flying sparks
        for _ in range(18):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(180.0, 480.0)
            self.particles.append(
                Particle(
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 80.0,
                    size=random.uniform(2.5, 4.5),
                    color=random.choice([GOLD, WHITE, (255, 132, 42)]),
                    life=random.uniform(0.35, 0.8),
                    gravity=520.0,
                    drag=0.97,
                    shape="circle",
                )
            )

    def spawn_time_disappear(
        self,
        x: float,
        y: float,
        radius: float = 28.0,
        is_chronos: bool = False,
    ) -> None:
        """Ethereal cyan-gold time-erasure dissolve (hourglass dust, glowing stars & time rings — NO fiery blast!)."""
        ring_r = radius * (3.2 if is_chronos else 2.4)
        self.spawn_ring(x, y, ring_r, (128, 255, 248), duration=0.40, width=7 if is_chronos else 5, fill_alpha=55)
        self.spawn_ring(x, y, ring_r * 0.65, GOLD, duration=0.30, width=5 if is_chronos else 3, fill_alpha=45)
        self.spawn_ring(x, y, ring_r * 0.35, WHITE, duration=0.20, width=4, fill_alpha=95)

        # Shimmering golden hourglass sand & cyan ether motes drifting weightlessly upward
        dust_count = 26 if is_chronos else 16
        for _ in range(dust_count):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(25.0, 145.0 if is_chronos else 105.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-radius * 0.6, radius * 0.6),
                    y + random.uniform(-radius * 0.6, radius * 0.6),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - random.uniform(25.0, 75.0),
                    size=random.uniform(3.0, 7.0),
                    color=random.choice([(132, 255, 248), GOLD, (255, 244, 178), WHITE, (64, 212, 216)]),
                    life=random.uniform(0.55, 1.15),
                    gravity=-65.0,
                    drag=0.93,
                    shape="circle",
                    grow=-2.2,
                )
            )
        # Twinkling temporal stars fading gently into thin air
        star_count = 14 if is_chronos else 8
        for _ in range(star_count):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(45.0, 185.0 if is_chronos else 135.0)
            self.particles.append(
                Particle(
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 35.0,
                    size=random.uniform(5.0, 8.5),
                    color=random.choice([GOLD, (148, 255, 248), WHITE]),
                    life=random.uniform(0.50, 0.95),
                    gravity=-30.0,
                    drag=0.94,
                    shape="star",
                    spin=random.uniform(-9.0, 9.0),
                )
            )

    def spawn_void_vanish(
        self,
        x: float,
        y: float,
        radius: float = 24.0,
        purple: bool = False,
    ) -> None:
        """Gojo Limitless Infinite Void / Hollow Purple cosmic erasure sparkle burst."""
        c_outer = (192, 74, 255) if purple else (106, 224, 255)
        c_mid = (242, 132, 255) if purple else (168, 134, 255)
        palette = (
            [(198, 76, 255), (255, 112, 246), WHITE, (124, 42, 228), (156, 212, 255)]
            if purple
            else [(118, 232, 255), WHITE, (164, 146, 255), (72, 182, 255), (224, 248, 255)]
        )
        self.spawn_ring(x, y, radius * 3.1, c_outer, duration=0.42, width=7, fill_alpha=68)
        self.spawn_ring(x, y, radius * 1.9, c_mid, duration=0.30, width=5, fill_alpha=65)
        self.spawn_ring(x, y, radius * 1.0, WHITE, duration=0.20, width=4, fill_alpha=110)

        for _ in range(18):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(35.0, 195.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-radius * 0.5, radius * 0.5),
                    y + random.uniform(-radius * 0.5, radius * 0.5),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - random.uniform(10.0, 55.0),
                    size=random.uniform(3.0, 7.5),
                    color=random.choice(palette),
                    life=random.uniform(0.48, 1.02),
                    gravity=-48.0,
                    drag=0.93,
                    shape="circle",
                    grow=-2.4,
                )
            )
        for _ in range(10):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(60.0, 220.0)
            self.particles.append(
                Particle(
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 20.0,
                    size=random.uniform(5.0, 9.0),
                    color=random.choice([WHITE, c_outer, c_mid]),
                    life=random.uniform(0.42, 0.85),
                    gravity=-20.0,
                    drag=0.94,
                    shape="star",
                    spin=random.uniform(-11.0, 11.0),
                )
            )

    def spawn_barrier_dissolve(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
    ) -> None:
        """Gojo Modified Barriers clean spatial block dematerialization into aquamarine-cyan crystal shards."""
        span = max(width, height)
        self.spawn_ring(x, y, max(30.0, span * 0.64), (108, 252, 238), duration=0.30, width=4, fill_alpha=48)
        self.spawn_ring(x, y, max(18.0, span * 0.36), WHITE, duration=0.20, width=2, fill_alpha=56)
        count = max(5, min(11, int(span / 15.0)))
        for _ in range(count):
            px = x + random.uniform(-width * 0.45, width * 0.45)
            py = y + random.uniform(-height * 0.45, height * 0.45)
            self.particles.append(
                Particle(
                    px,
                    py,
                    random.uniform(-68.0, 68.0),
                    random.uniform(-138.0, -42.0),
                    size=random.uniform(3.6, 7.2),
                    color=random.choice([(104, 252, 236), (118, 212, 255), (174, 152, 255), (228, 255, 255), WHITE]),
                    life=random.uniform(0.42, 0.78),
                    gravity=-82.0,
                    drag=0.92,
                    shape=random.choice(["shard", "shard", "star"]),
                    spin=random.uniform(-8.5, 8.5),
                )
            )

    def spawn_hollow_purple_impact(self, x: float, y: float, radius: float = 34.0) -> None:
        """Blazing ultraviolet, electric orchid, pitch-black, and white matter-erasure burst along Hollow Purple."""
        self.spawn_ring(x, y, radius * 1.85, (186, 56, 255), duration=0.28, width=5, fill_alpha=46)
        self.spawn_ring(x, y, radius * 1.08, WHITE, duration=0.18, width=3, fill_alpha=58)
        for _ in range(7):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(95.0, 365.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-radius * 0.3, radius * 0.3),
                    y + random.uniform(-radius * 0.3, radius * 0.3),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    size=random.uniform(4.2, 9.4),
                    color=random.choice([(198, 66, 255), (255, 138, 255), WHITE, (92, 206, 255), (255, 86, 122), (24, 6, 46)]),
                    life=random.uniform(0.28, 0.58),
                    gravity=-18.0,
                    drag=0.91,
                    shape=random.choice(["star", "star", "shard"]),
                    spin=random.uniform(-15.0, 15.0),
                )
            )

    def spawn_sukuna_slash_burst(self, x: float, y: float, radius: float = 24.0) -> None:
        """Fierce crimson, pitch-black, and white Cleave & Dismantle slash sparks."""
        self.spawn_ring(x, y, radius * 2.05, (238, 28, 52), duration=0.26, width=5, fill_alpha=54)
        self.spawn_ring(x, y, radius * 1.05, WHITE, duration=0.16, width=3, fill_alpha=68)
        for _ in range(8):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(125.0, 380.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-radius * 0.4, radius * 0.4),
                    y + random.uniform(-radius * 0.4, radius * 0.4),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    size=random.uniform(3.8, 8.2),
                    color=random.choice([(248, 32, 54), (255, 118, 128), WHITE, (16, 6, 14)]),
                    life=random.uniform(0.24, 0.50),
                    gravity=170.0,
                    drag=0.90,
                    shape="shard",
                    spin=random.uniform(-18.0, 18.0),
                )
            )

    def spawn_divine_flame_impact(self, x: float, y: float, radius: float = 30.0) -> None:
        """Crisp blazing molten fire sparks, shards & rising hearth embers from Sukuna's Kamino Fuga Divine Flame."""
        self.spawn_ring(x, y, radius * 1.65, (255, 128, 24), duration=0.26, width=5, fill_alpha=42)
        self.spawn_ring(x, y, radius * 0.92, (255, 246, 178), duration=0.18, width=3, fill_alpha=68)
        for _ in range(11):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(110.0, 370.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-12.0, 12.0),
                    y + random.uniform(-12.0, 12.0),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - random.uniform(55.0, 130.0),
                    size=random.uniform(3.8, 8.2),
                    color=random.choice([(255, 86, 20), (255, 158, 34), (255, 244, 148), WHITE, (218, 32, 34)]),
                    life=random.uniform(0.30, 0.68),
                    gravity=-135.0,
                    drag=0.91,
                    shape=random.choice(["shard", "star", "circle"]),
                    spin=random.uniform(-15.0, 15.0),
                    grow=-2.0,
                )
            )

    def spawn_yami_dark_slash_burst(self, x: float, y: float, radius: float = 28.0) -> None:
        """Pitch-black & blazing royal-violet spatial shards from Yami's Dimension Slash Equinox."""
        self.spawn_ring(x, y, radius * 1.95, (186, 68, 255), duration=0.30, width=5, fill_alpha=56)
        self.spawn_ring(x, y, radius * 1.12, WHITE, duration=0.18, width=3, fill_alpha=72)
        for _ in range(9):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(115.0, 390.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-8.0, 8.0),
                    y + random.uniform(-8.0, 8.0),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    size=random.uniform(3.8, 8.6),
                    color=random.choice([(14, 6, 28), (146, 44, 242), (224, 112, 255), WHITE, (98, 28, 188)]),
                    life=random.uniform(0.28, 0.58),
                    gravity=-25.0,
                    drag=0.90,
                    shape=random.choice(["shard", "star"]),
                    spin=random.uniform(-18.0, 18.0),
                )
            )

    def spawn_yami_dark_light_burst(self, x: float, y: float, radius: float = 34.0, mode: str = "eclipse") -> None:
        """Twin-Polarity Dark-Light Magic bursts for Supreme Devil Adramelech Yami (Final Equinox & Double Death Thrust!)."""
        if mode == "light":
            self.spawn_ring(x, y, radius * 2.15, (255, 224, 96), duration=0.32, width=6, fill_alpha=68)
            self.spawn_ring(x, y, radius * 1.25, WHITE, duration=0.22, width=4, fill_alpha=95)
            palette = [(255, 232, 118), (255, 198, 56), WHITE, (255, 246, 198), (232, 196, 255)]
        else:
            self.spawn_ring(x, y, radius * 2.25, (186, 66, 255), duration=0.34, width=6, fill_alpha=64)
            self.spawn_ring(x, y, radius * 1.55, (255, 222, 92), duration=0.28, width=5, fill_alpha=66)
            self.spawn_ring(x, y, radius * 0.95, WHITE, duration=0.20, width=3, fill_alpha=105)
            palette = [(12, 5, 24), (176, 56, 255), (255, 224, 96), WHITE, (238, 174, 255), (255, 192, 54)]
        for _ in range(12):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(130.0, 440.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-10.0, 10.0),
                    y + random.uniform(-10.0, 10.0),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - random.uniform(10.0, 55.0),
                    size=random.uniform(4.2, 9.2),
                    color=random.choice(palette),
                    life=random.uniform(0.30, 0.68),
                    gravity=-35.0,
                    drag=0.90,
                    shape=random.choice(["shard", "star", "circle"]),
                    spin=random.uniform(-18.0, 18.0),
                )
            )

    def spawn_yami_void_swallow(self, x: float, y: float, radius: float = 26.0) -> None:
        """Obsidian-violet singularity implosion ring & stardust when Yami's Black Moon devours a target."""
        self.spawn_ring(x, y, radius * 1.65, (154, 76, 255), duration=0.25, width=4, fill_alpha=58)
        for _ in range(7):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(75.0, 240.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-6.0, 6.0),
                    y + random.uniform(-6.0, 6.0),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    size=random.uniform(3.2, 7.0),
                    color=random.choice([(14, 6, 26), (132, 62, 255), (222, 164, 255), WHITE]),
                    life=random.uniform(0.24, 0.50),
                    gravity=-40.0,
                    drag=0.91,
                    shape=random.choice(["circle", "star"]),
                    spin=random.uniform(-14.0, 14.0),
                    grow=-2.5,
                )
            )

    def spawn_yuno_wind_burst(self, x: float, y: float, radius: float = 28.0, emerald: bool = True) -> None:
        """Crisp emerald-mint or pure white-silver gale bursts from Yuno's Wind Magic & Spirit Dive skills."""
        ring_col = (68, 248, 156) if emerald else (228, 255, 244)
        self.spawn_ring(x, y, radius * 1.85, ring_col, duration=0.28, width=5, fill_alpha=46)
        if emerald:
            self.spawn_ring(x, y, radius * 1.15, (244, 224, 108), duration=0.20, width=3, fill_alpha=38)
        palette = (
            [(46, 236, 142), (146, 255, 202), WHITE, (246, 222, 92)]
            if emerald
            else [WHITE, (212, 255, 240), (126, 244, 188)]
        )
        for _ in range(10):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(130.0, 410.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-10.0, 10.0),
                    y + random.uniform(-10.0, 10.0),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - random.uniform(20.0, 80.0),
                    size=random.uniform(3.8, 8.4),
                    color=random.choice(palette),
                    life=random.uniform(0.24, 0.56),
                    gravity=-75.0,
                    drag=0.90,
                    shape=random.choice(["shard", "star", "spark"]),
                    spin=random.uniform(-18.0, 18.0),
                )
            )

    def spawn_asta_antimagic_burst(self, x: float, y: float, radius: float = 30.0, heavy: bool = True) -> None:
        """Explosive obsidian-black & blazing crimson Anti-Magic sparks from Asta's Devil Union & Demon-Slayer skills."""
        self.spawn_ring(x, y, radius * 1.95, (238, 28, 52), duration=0.30, width=6, fill_alpha=54)
        self.spawn_ring(x, y, radius * 1.28, (18, 10, 18), duration=0.24, width=5, fill_alpha=72)
        palette = [(16, 12, 20), (242, 26, 48), (255, 96, 112), (255, 234, 238)]
        count = 12 if heavy else 8
        for _ in range(count):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(140.0, 440.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-10.0, 10.0),
                    y + random.uniform(-10.0, 10.0),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - random.uniform(25.0, 95.0),
                    size=random.uniform(4.0, 9.0),
                    color=random.choice(palette),
                    life=random.uniform(0.24, 0.56),
                    gravity=-45.0,
                    drag=0.89,
                    shape=random.choice(["shard", "spark", "star"]),
                    spin=random.uniform(-20.0, 20.0),
                )
            )

    def spawn_noelle_water_burst(self, x: float, y: float, radius: float = 30.0, mode: str = "valkyrie") -> None:
        """Luminous Royal Water / Saint Undine / Abyssal Leviathan splash bursts for Noelle Silva!"""
        if mode == "undine":
            r_col1, r_col2 = (54, 246, 236), (255, 236, 152)
            palette = [(48, 242, 234), (168, 255, 252), WHITE, (255, 232, 146)]
        elif mode == "leviathan":
            r_col1, r_col2 = (28, 156, 255), (255, 212, 74)
            palette = [(18, 86, 212), (48, 214, 255), (255, 214, 78), (222, 248, 255)]
        else:
            r_col1, r_col2 = (56, 194, 255), (214, 246, 255)
            palette = [(42, 168, 255), (128, 228, 255), WHITE, (196, 242, 255)]
        self.spawn_ring(x, y, radius * 1.92, r_col1, duration=0.30, width=6, fill_alpha=52)
        self.spawn_ring(x, y, radius * 1.24, r_col2, duration=0.22, width=4, fill_alpha=46)
        count = 13 if mode == "leviathan" else 11
        for _ in range(count):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(135.0, 420.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-10.0, 10.0),
                    y + random.uniform(-10.0, 10.0),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - random.uniform(35.0, 115.0),
                    size=random.uniform(3.8, 8.6),
                    color=random.choice(palette),
                    life=random.uniform(0.26, 0.60),
                    gravity=220.0 if mode != "undine" else -40.0,
                    drag=0.90,
                    shape=random.choice(["circle", "shard", "star", "spark"]),
                    spin=random.uniform(-18.0, 18.0),
                )
            )

    def spawn_noelle_bubble_pop(self, x: float, y: float, radius: float = 36.0) -> None:
        """Iridescent sky-high Undine Water Bubble pop rings and sparkling mist spray!"""
        self.spawn_ring(x, y, radius * 2.15, (86, 250, 244), duration=0.34, width=6, fill_alpha=64)
        self.spawn_ring(x, y, radius * 1.45, (255, 224, 250), duration=0.24, width=3, fill_alpha=52)
        palette = [(92, 250, 246), (204, 254, 255), (255, 212, 248), WHITE, (255, 236, 152)]
        for _ in range(14):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(110.0, 320.0)
            self.particles.append(
                Particle(
                    x + random.uniform(-8.0, 8.0),
                    y + random.uniform(-8.0, 8.0),
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - random.uniform(15.0, 70.0),
                    size=random.uniform(3.2, 7.6),
                    color=random.choice(palette),
                    life=random.uniform(0.28, 0.62),
                    gravity=140.0,
                    drag=0.92,
                    shape=random.choice(["circle", "star", "spark"]),
                    spin=random.uniform(-14.0, 14.0),
                )
            )

    def spawn_impact_dust(self, x: float, y: float, intensity: float = 1.0) -> None:
        count = max(3, min(10, int(4 * intensity)))
        for _ in range(count):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(25.0, 90.0 * min(2.0, intensity))
            self.particles.append(
                Particle(
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 20.0,
                    size=random.uniform(4.0, 9.0),
                    color=(226, 222, 214),
                    life=random.uniform(0.22, 0.45),
                    gravity=-20.0,
                    drag=0.92,
                    shape="circle",
                    grow=8.0,
                )
            )

    def update(self, dt: float) -> None:
        self.particles = [p for p in self.particles if p.update(dt)]
        max_p = self.max_particles
        if len(self.particles) > max_p:
            self.particles = self.particles[-max_p:]
        self.debris = [d for d in self.debris if d.update(dt)]
        max_d = self.max_debris
        if len(self.debris) > max_d:
            self.debris = self.debris[-max_d:]
        self.rings = [r for r in self.rings if r.update(dt)]
        self.texts = [t for t in self.texts if t.update(dt)]
        for b in self.beams:
            b["elapsed"] += dt
        self.beams = [b for b in self.beams if b["elapsed"] < b["duration"]]
        for l in self.bolts:
            l["elapsed"] += dt
        self.bolts = [l for l in self.bolts if l["elapsed"] < l["duration"]]
        for pl in self.pillars:
            pl["elapsed"] += dt
        self.pillars = [pl for pl in self.pillars if pl["elapsed"] < pl["duration"]]
        for sl in self.slashes:
            sl["elapsed"] += dt
        self.slashes = [sl for sl in self.slashes if sl["elapsed"] < sl["duration"]]
        for vx in self.vortexes:
            vx["elapsed"] += dt
        self.vortexes = [vx for vx in self.vortexes if vx["elapsed"] < vx["duration"]]
        for fl in self.flashes:
            fl["elapsed"] += dt
        self.flashes = [fl for fl in self.flashes if fl["elapsed"] < fl["duration"]]
        if self.shake_intensity > 0.25:
            self.shake_offset = (
                int(random.uniform(-self.shake_intensity, self.shake_intensity)),
                int(random.uniform(-self.shake_intensity, self.shake_intensity)),
            )
            self.shake_intensity *= 0.86 ** (dt * 60.0)
        else:
            self.shake_intensity = 0.0
            self.shake_offset = (0, 0)

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        sw, sh = surface.get_size()
        # 1. Brief dramatic cosmic screen flashes (reusable single RGB surface — zero per-frame alloc!)
        for fl in self.flashes:
            t = 1.0 - min(1.0, fl["elapsed"] / max(0.01, fl["duration"]))
            a = int(fl["alpha"] * t)
            if a > 3:
                if self._flash_surf is None or self._flash_surf.get_size() != (sw, sh):
                    s = pygame.Surface((sw, sh))
                    if pygame.display.get_surface() is not None:
                        try:
                            s = s.convert()
                        except pygame.error:
                            pass
                    self._flash_surf = s
                self._flash_surf.fill(fl["color"])
                self._flash_surf.set_alpha(a)
                surface.blit(self._flash_surf, (0, 0))

        # 2. Towering Cosmic Sky Pillars (Seraph, Zeus, Caldera, Epic/Exotic/Legendary Ultimates!)
        for pl in self.pillars:
            sx = int(pl["x"] - cam_x)
            if sx < -140 or sx > sw + 140:
                continue
            p = min(1.0, pl["elapsed"] / max(0.01, pl["duration"]))
            env = min(1.0, p / 0.16) * (1.0 - max(0.0, (p - 0.35) / 0.65))
            if env <= 0.02:
                continue
            w_out = max(6, int(pl["width"] * (1.18 - 0.35 * p) * env))
            w_mid = max(3, int(w_out * 0.58))
            w_in = max(2, int(w_out * 0.26))
            col = pl["color"]
            y_top = int(pl["top_y"])
            y_bot = int(GROUND_Y)
            # Outer tinted energy halo + mid beam + white-hot core + rising energy bands!
            dim_c = (int(col[0] * 0.55), int(col[1] * 0.55), int(col[2] * 0.55))
            pygame.draw.rect(surface, dim_c, (sx - w_out // 2, y_top, w_out, max(1, y_bot - y_top)))
            pygame.draw.rect(surface, col, (sx - w_mid // 2, y_top, w_mid, max(1, y_bot - y_top)))
            pygame.draw.rect(surface, WHITE, (sx - w_in // 2, y_top, w_in, max(1, y_bot - y_top)))
            # Impact base ground flare
            br = max(8, int(w_out * 1.15))
            pygame.draw.ellipse(surface, col, (sx - br, y_bot - 16, br * 2, 28), 3)
            pygame.draw.ellipse(surface, WHITE, (sx - br // 2, y_bot - 10, br, 16))

        # 3. Swirling Cosmic Vortexes / Singularities!
        for vx in self.vortexes:
            sx, sy = int(vx["x"] - cam_x), int(vx["y"])
            if sx < -260 or sx > sw + 260:
                continue
            p = min(1.0, vx["elapsed"] / max(0.01, vx["duration"]))
            t = 1.0 - p
            rad = max(12, int(vx["radius"] * (0.35 + 0.72 * p)))
            col = vx["color"]
            for ri in range(3):
                rr = max(8, int(rad * (1.0 - ri * 0.26)))
                a0 = vx["elapsed"] * (6.5 + ri * 2.5) + ri * 1.4
                pygame.draw.arc(surface, col if ri != 1 else WHITE, (sx - rr, sy - rr, rr * 2, rr * 2), a0, a0 + 2.3, max(2, int((5 - ri) * t)))
                pygame.draw.arc(surface, col, (sx - rr, sy - rr, rr * 2, rr * 2), a0 + math.pi, a0 + math.pi + 2.0, max(1, int((4 - ri) * t)))

        for ring in self.rings:
            ring.draw(surface, cam_x)

        # 4. Multi-Layer Anime Energy Beams with Muzzle & Impact Star-Flares!
        for b in self.beams:
            t = 1.0 - min(1.0, b["elapsed"] / max(0.01, b["duration"]))
            sx, sy = int(b["start"][0] - cam_x), int(b["start"][1])
            ex, ey = int(b["end"][0] - cam_x), int(b["end"][1])
            col = b["color"]
            w_halo = max(4, int(b["width"] * t * 2.1))
            w_outer = max(2, int(b["width"] * t * 1.35))
            w_inner = max(1, int(b["width"] * t * 0.55))
            dim_c = (int(col[0] * 0.45), int(col[1] * 0.45), int(col[2] * 0.45))
            pygame.draw.line(surface, dim_c, (sx, sy), (ex, ey), w_halo)
            pygame.draw.line(surface, col, (sx, sy), (ex, ey), w_outer)
            pygame.draw.line(surface, WHITE, (sx, sy), (ex, ey), w_inner)
            # Muzzle & impact 4-point star flares
            fr = max(5, int(b["width"] * t * 1.45))
            for fx, fy in ((sx, sy), (ex, ey)):
                if -60 <= fx <= sw + 60:
                    pygame.draw.circle(surface, col, (fx, fy), fr)
                    pygame.draw.circle(surface, WHITE, (fx, fy), max(2, fr // 2))
                    pygame.draw.line(surface, WHITE, (fx - fr * 2, fy), (fx + fr * 2, fy), max(1, int(2 * t)))
                    pygame.draw.line(surface, WHITE, (fx, fy - fr * 2), (fx, fy + fr * 2), max(1, int(2 * t)))

        # 5. Live Jittering Chain Lightning Bolts with Glowing Plasma Nodes!
        for l in self.bolts:
            t = 1.0 - min(1.0, l["elapsed"] / max(0.01, l["duration"]))
            raw_pts = l["pts"]
            n_pt = len(raw_pts)
            pts = []
            for idx_p, (px, py) in enumerate(raw_pts):
                jx = random.uniform(-4.5, 4.5) * t if 0 < idx_p < n_pt - 1 else 0.0
                jy = random.uniform(-4.5, 4.5) * t if 0 < idx_p < n_pt - 1 else 0.0
                pts.append((int(px - cam_x + jx), int(py + jy)))
            if n_pt >= 2:
                pygame.draw.lines(surface, l["color"], False, pts, max(3, int(8 * t)))
                pygame.draw.lines(surface, WHITE, False, pts, max(1, int(3 * t)))
                pygame.draw.circle(surface, l["color"], pts[-1], max(3, int(9 * t)))
                pygame.draw.circle(surface, WHITE, pts[-1], max(2, int(4 * t)))

        # 6. Razor Anime Crescent Energy Slashes!
        for sl in self.slashes:
            sx, sy = int(sl["x"] - cam_x), int(sl["y"])
            if sx < -260 or sx > sw + 260:
                continue
            p = min(1.0, sl["elapsed"] / max(0.01, sl["duration"]))
            t = 1.0 - p
            rad = max(14, int(sl["radius"] * (0.65 + 0.55 * p)))
            a_mid = sl["angle"]
            a0, a1 = a_mid - 1.15, a_mid + 1.15
            rect = (sx - rad, sy - rad, rad * 2, rad * 2)
            pygame.draw.arc(surface, sl["color"], rect, a0, a1, max(3, int(12 * t)))
            pygame.draw.arc(surface, WHITE, rect, a0 + 0.15, a1 - 0.15, max(1, int(4 * t)))

        for d in self.debris:
            d.draw(surface, cam_x)
        for p in self.particles:
            p.draw(surface, cam_x)
        for text in self.texts:
            text.draw(surface, cam_x)
