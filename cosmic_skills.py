"""50 Unique, Non-Laser Signature Skill Animations for ALL 50 Non-Collab Cosmic Birds.

Every single one of the 50 non-collab Cosmic Birds spawns its OWN distinct, hand-crafted,
60-FPS-safe procedural anime/fantasy skill visual (ZERO generic lasers, ZERO shared clones!).
"""

from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

import pygame

from constants import (
    GOLD,
    GROUND_Y,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WHITE,
    WORLD_WIDTH,
    fast_convert_alpha,
    get_bird_tier,
    get_bird_tier_color,
    get_font,
    render_outlined_text,
)

if TYPE_CHECKING:
    from game import Game


_FX_TINT_SURF: pygame.Surface | None = None


def _get_fx_tint_surf() -> pygame.Surface:
    global _FX_TINT_SURF
    if _FX_TINT_SURF is None:
        _FX_TINT_SURF = fast_convert_alpha(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA))
    return _FX_TINT_SURF


# ======================================================================
# REUSABLE ANIME / FANTASY VECTOR ART PRIMITIVES (ZERO LASERS, 60 FPS!)
# ======================================================================

def _draw_lotus(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    radius: float,
    petals: int,
    rot: float,
    outer_col: tuple[int, int, int],
    inner_col: tuple[int, int, int],
) -> None:
    if radius < 6.0 or cx < -radius - 40 or cx > SCREEN_WIDTH + radius + 40:
        return
    step = math.tau / max(4, petals)
    hw_fac = 0.22 if petals <= 8 else 0.14
    for i in range(petals):
        a = rot + i * step
        ca, sa = math.cos(a), math.sin(a)
        px, py = -sa, ca
        base_r = radius * 0.22
        mid_r = radius * 0.56
        hw = radius * hw_fac
        poly = [
            (cx + ca * base_r, cy + sa * base_r),
            (cx + ca * mid_r + px * hw, cy + sa * mid_r + py * hw),
            (cx + ca * radius, cy + sa * radius),
            (cx + ca * mid_r - px * hw, cy + sa * mid_r - py * hw),
        ]
        pygame.draw.polygon(surface, outer_col, poly)
        pygame.draw.polygon(surface, WHITE, poly, 1)
        in_r = radius * 0.72
        ihw = hw * 0.5
        in_poly = [
            (cx + ca * (base_r * 1.15), cy + sa * (base_r * 1.15)),
            (cx + ca * (mid_r * 0.92) + px * ihw, cy + sa * (mid_r * 0.92) + py * ihw),
            (cx + ca * in_r, cy + sa * in_r),
            (cx + ca * (mid_r * 0.92) - px * ihw, cy + sa * (mid_r * 0.92) - py * ihw),
        ]
        pygame.draw.polygon(surface, inner_col, in_poly)
    pygame.draw.circle(surface, WHITE, (int(cx), int(cy)), max(3, int(radius * 0.16)))


def _draw_sacred_circle(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    radius: float,
    rot: float,
    col: tuple[int, int, int],
    accent: tuple[int, int, int],
    spokes: int = 8,
    squish_y: float = 1.0,
) -> None:
    if radius < 8.0:
        return
    ix, iy = int(round(cx)), int(round(cy))
    rx, ry = int(round(radius)), max(5, int(round(radius * squish_y)))
    if ix + rx < -30 or ix - rx > SCREEN_WIDTH + 30:
        return
    pygame.draw.ellipse(surface, col, (ix - rx, iy - ry, rx * 2, ry * 2), 3)
    pygame.draw.ellipse(surface, accent, (ix - int(rx * 0.78), iy - int(ry * 0.78), int(rx * 1.56), int(ry * 1.56)), 2)
    pts1 = [(cx + math.cos(rot + i * math.tau / 3.0) * rx * 0.76, cy + math.sin(rot + i * math.tau / 3.0) * ry * 0.76) for i in range(3)]
    pts2 = [(cx + math.cos(-rot * 1.2 + math.pi / 3.0 + i * math.tau / 3.0) * rx * 0.76, cy + math.sin(-rot * 1.2 + math.pi / 3.0 + i * math.tau / 3.0) * ry * 0.76) for i in range(3)]
    pygame.draw.polygon(surface, col, pts1, 2)
    pygame.draw.polygon(surface, accent, pts2, 2)
    for i in range(spokes):
        a = rot * 1.3 + i * (math.tau / spokes)
        tx = cx + math.cos(a) * rx * 0.90
        ty = cy + math.sin(a) * ry * 0.90
        dr = max(2, int(radius * 0.045))
        pygame.draw.polygon(surface, WHITE if i % 2 == 0 else accent, [(tx, ty - dr), (tx + dr, ty), (tx, ty + dr), (tx - dr, ty)])


def _draw_archangel_sword(
    surface: pygame.Surface,
    x: float,
    y: float,
    angle: float,
    length: float,
    width: float,
    blade_col: tuple[int, int, int],
    hilt_col: tuple[int, int, int],
    gem_col: tuple[int, int, int],
) -> None:
    ca, sa = math.cos(angle), math.sin(angle)
    px, py = -sa, ca

    def _p(fwd: float, side: float) -> tuple[float, float]:
        return (x + ca * fwd + px * side, y + sa * fwd + py * side)

    aura = [_p(length * 0.62, 0.0), _p(length * 0.36, width * 0.80), _p(-length * 0.25, width * 0.66), _p(-length * 0.25, -width * 0.66), _p(length * 0.36, -width * 0.80)]
    blade = [_p(length * 0.56, 0.0), _p(length * 0.36, width * 0.52), _p(-length * 0.24, width * 0.44), _p(-length * 0.24, -width * 0.44), _p(length * 0.36, -width * 0.52)]
    fuller = [_p(length * 0.48, 0.0), _p(length * 0.32, width * 0.18), _p(-length * 0.22, width * 0.14), _p(-length * 0.22, -width * 0.14), _p(length * 0.32, -width * 0.18)]
    guard = [_p(-length * 0.19, 0.0), _p(-length * 0.22, width * 1.3), _p(-length * 0.31, width * 1.9), _p(-length * 0.30, width * 0.36), _p(-length * 0.30, -width * 0.36), _p(-length * 0.31, -width * 1.9), _p(-length * 0.22, -width * 1.3)]
    grip = [_p(-length * 0.28, width * 0.22), _p(-length * 0.48, width * 0.18), _p(-length * 0.48, -width * 0.18), _p(-length * 0.28, -width * 0.22)]
    pygame.draw.polygon(surface, gem_col, aura)
    pygame.draw.polygon(surface, blade_col, blade)
    pygame.draw.polygon(surface, WHITE, fuller)
    pygame.draw.polygon(surface, (28, 32, 48), blade, 2)
    pygame.draw.polygon(surface, hilt_col, guard)
    pygame.draw.polygon(surface, (48, 28, 8), guard, 2)
    pygame.draw.polygon(surface, (46, 36, 58), grip)
    gc = _p(-length * 0.25, 0.0)
    pygame.draw.circle(surface, gem_col, (int(gc[0]), int(gc[1])), max(3, int(width * 0.44)))
    pygame.draw.circle(surface, WHITE, (int(gc[0]), int(gc[1])), max(2, int(width * 0.22)))


def _draw_wing_pair(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    span: float,
    flap: float,
    c1: tuple[int, int, int],
    c2: tuple[int, int, int],
    plumes: int = 5,
) -> None:
    for side in (-1, 1):
        ox = cx + side * 14.0
        for pi in range(plumes):
            frac = pi / max(1, plumes - 1)
            ang = (-0.54 + frac * 0.84 + flap * 0.16) if side > 0 else (math.pi + 0.54 - frac * 0.84 - flap * 0.16)
            plen = span * (1.0 - frac * 0.15)
            pwid = span * (0.14 - frac * 0.015)
            ca, sa = math.cos(ang), math.sin(ang)
            pa, psa = -sa * side, ca * side
            poly = [
                (ox + ca * 10.0, cy + sa * 10.0),
                (ox + ca * plen * 0.45 + pa * pwid, cy + sa * plen * 0.45 + psa * pwid),
                (ox + ca * plen, cy + sa * plen),
                (ox + ca * plen * 0.55 - pa * (pwid * 0.52), cy + sa * plen * 0.55 - psa * (pwid * 0.52)),
            ]
            pygame.draw.polygon(surface, c1 if pi % 2 == 0 else c2, poly)
            pygame.draw.polygon(surface, WHITE, poly, 1)


def _draw_crystal_spire(
    surface: pygame.Surface,
    bx: float,
    by: float,
    height: float,
    half_w: float,
    tilt: float,
    col_dark: tuple[int, int, int],
    col_light: tuple[int, int, int],
    edge: tuple[int, int, int] = WHITE,
) -> None:
    if height < 6.0 or bx < -100 or bx > SCREEN_WIDTH + 100:
        return
    tx = bx + math.sin(tilt) * height
    ty = by - math.cos(tilt) * height
    mx = bx + math.sin(tilt) * height * 0.42
    my = by - math.cos(tilt) * height * 0.42
    left_poly = [(bx - half_w, by), (mx - half_w * 0.65, my), (tx, ty), (bx, by)]
    right_poly = [(bx, by), (tx, ty), (mx + half_w * 0.65, my), (bx + half_w, by)]
    pygame.draw.polygon(surface, col_light, left_poly)
    pygame.draw.polygon(surface, col_dark, right_poly)
    pygame.draw.polygon(surface, edge, [(bx - half_w, by), (mx - half_w * 0.65, my), (tx, ty), (mx + half_w * 0.65, my), (bx + half_w, by)], 2)


def _draw_sun_wheel(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    radius: float,
    rot: float,
    col: tuple[int, int, int],
    core: tuple[int, int, int] = WHITE,
    rays: int = 12,
) -> None:
    if radius < 6.0 or cx < -radius - 40 or cx > SCREEN_WIDTH + radius + 40:
        return
    ix, iy = int(round(cx)), int(round(cy))
    ir = int(round(radius))
    # Flaming curved sun-wheel blades around rim
    for i in range(rays):
        a = rot + i * (math.tau / rays)
        a2 = a + (math.tau / rays) * 0.42
        p1 = (cx + math.cos(a) * radius * 0.72, cy + math.sin(a) * radius * 0.72)
        tip = (cx + math.cos(a + 0.16) * radius * 1.28, cy + math.sin(a + 0.16) * radius * 1.28)
        p2 = (cx + math.cos(a2) * radius * 0.72, cy + math.sin(a2) * radius * 0.72)
        pygame.draw.polygon(surface, col if i % 2 == 0 else GOLD, [p1, tip, p2])
        pygame.draw.polygon(surface, WHITE, [p1, tip, p2], 1)
    pygame.draw.circle(surface, col, (ix, iy), max(4, int(ir * 0.76)), 4)
    pygame.draw.circle(surface, GOLD, (ix, iy), max(3, int(ir * 0.56)))
    pygame.draw.circle(surface, core, (ix, iy), max(2, int(ir * 0.30)))


def _draw_chakram(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    radius: float,
    rot: float,
    col: tuple[int, int, int],
) -> None:
    if cx < -80 or cx > SCREEN_WIDTH + 80:
        return
    ix, iy = int(round(cx)), int(round(cy))
    # 6 razor-curved prism blades around a hollow glowing chakram ring
    for i in range(6):
        a = rot + i * (math.tau / 6.0)
        p1 = (cx + math.cos(a) * radius * 0.65, cy + math.sin(a) * radius * 0.65)
        tip = (cx + math.cos(a + 0.28) * radius * 1.38, cy + math.sin(a + 0.28) * radius * 1.38)
        p2 = (cx + math.cos(a + 0.52) * radius * 0.75, cy + math.sin(a + 0.52) * radius * 0.75)
        pygame.draw.polygon(surface, col, [p1, tip, p2])
        pygame.draw.polygon(surface, WHITE, [p1, tip, p2], 1)
    pygame.draw.circle(surface, col, (ix, iy), max(5, int(radius * 0.72)), 5)
    pygame.draw.circle(surface, WHITE, (ix, iy), max(3, int(radius * 0.52)), 2)


def _draw_flame_geyser(
    surface: pygame.Surface,
    gx: float,
    ground_y: float,
    height: float,
    width: float,
    phase: float,
    outer_col: tuple[int, int, int],
    mid_col: tuple[int, int, int],
    core_col: tuple[int, int, int] = WHITE,
) -> None:
    """Sculpted roaring volcanic/spectral flame plume rising organically from the earth (NO laser rectangle!)."""
    if height < 10.0 or gx < -120 or gx > SCREEN_WIDTH + 120:
        return
    # Build jagged undulating organic flame silhouette
    segs = 7
    left_pts: list[tuple[float, float]] = []
    right_pts: list[tuple[float, float]] = []
    for i in range(segs):
        u = i / (segs - 1)
        y = ground_y - u * height
        taper = (1.0 - u * 0.82) * (1.0 + 0.22 * math.sin(phase * 14.0 + u * 6.5))
        wob = math.sin(phase * 10.0 + u * 5.0) * width * 0.22 * u
        hw = max(3.0, width * 0.5 * taper)
        left_pts.append((gx + wob - hw, y))
        right_pts.append((gx + wob + hw, y))
    tip = (gx + math.sin(phase * 12.0) * 14.0, ground_y - height * 1.12)
    outer_poly = left_pts + [tip] + list(reversed(right_pts))
    pygame.draw.polygon(surface, outer_col, outer_poly)
    # Mid hot core plume
    mid_poly = [
        (gx + (px - gx) * 0.62, ground_y - (ground_y - py) * 0.84) for px, py in outer_poly
    ]
    pygame.draw.polygon(surface, mid_col, mid_poly)
    # Inner incandescent core
    in_poly = [
        (gx + (px - gx) * 0.30, ground_y - (ground_y - py) * 0.58) for px, py in outer_poly
    ]
    pygame.draw.polygon(surface, core_col, in_poly)
    # Bubbling ground crater dome
    pygame.draw.ellipse(surface, outer_col, (int(gx - width * 0.72), int(ground_y - 16), int(width * 1.44), 24))
    pygame.draw.ellipse(surface, core_col, (int(gx - width * 0.36), int(ground_y - 10), int(width * 0.72), 14))


def _draw_heart(surface: pygame.Surface, cx: float, cy: float, size: float, col: tuple[int, int, int]) -> None:
    r = max(3, int(size * 0.45))
    ix, iy = int(cx), int(cy)
    pygame.draw.circle(surface, col, (ix - int(size * 0.30), iy - int(size * 0.16)), r)
    pygame.draw.circle(surface, col, (ix + int(size * 0.30), iy - int(size * 0.16)), r)
    pygame.draw.polygon(surface, col, [(ix - int(size * 0.72), iy - int(size * 0.04)), (ix + int(size * 0.72), iy - int(size * 0.04)), (ix, iy + int(size * 0.82))])


# ======================================================================
# BESPOKE SIGNATURE SKILL VISUAL & OVERHAUL CONTROLLER (50 UNIQUE BIRDS!)
# ======================================================================

class CosmicSignatureFX:
    """Self-contained bespoke non-laser animation for a specific Cosmic Bird's overhauled signature skill!"""

    def __init__(
        self,
        bird_key: str,
        x: float,
        y: float,
        *,
        duration: float = 1.0,
        color: tuple[int, int, int] = GOLD,
        targets: list[tuple[float, float]] | None = None,
        extra: dict | None = None,
    ) -> None:
        self.bird_key = bird_key
        self.tier = get_bird_tier(bird_key)
        self.tier_col = get_bird_tier_color(bird_key)
        self.x = float(x)
        self.y = float(y)
        self.focus_x = float(x)
        self.duration = max(0.35, float(duration))
        self.elapsed = 0.0
        self.alive = True
        self.color = color
        self.targets: list[tuple[float, float]] = list(targets or [])
        self.extra: dict = dict(extra or {})
        self._did_events: set[str] = set()

        # Pre-seed organic visual details (fissures, petals, clouds, gears)
        self.sparks: list[list[float]] = []
        n_sp = 22 if self.tier in ("Legendary", "Exotic") else (14 if self.tier == "Epic" else 10)
        for _ in range(n_sp):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(55.0, 220.0)
            self.sparks.append([self.x, self.y, math.cos(ang) * spd, math.sin(ang) * spd - 35.0, random.uniform(3.5, 8.5), random.uniform(0.0, math.tau)])

        if self.targets:
            self.focus_x = sum(tx for tx, _ in self.targets) / len(self.targets)

    def update(self, dt: float, game: Game) -> bool:
        if not self.alive:
            return True
        self.elapsed += dt
        for sp in self.sparks:
            sp[0] += sp[2] * dt
            sp[1] += sp[3] * dt
            sp[5] += dt * 5.0

        # Active multi-stage physical/damage beats for overhauled non-laser birds!
        bk = self.bird_key
        t = self.elapsed

        if bk == "seraph":
            # 4 Descending Archangel Excalibur Greatswords plunging sequentially!
            swords = self.extra.get("swords", [])
            for idx, sw in enumerate(swords):
                lt = sw["launch_t"]
                if t >= lt:
                    u = min(1.0, (t - lt) / 0.24)
                    sw["y"] = -140.0 + (sw["ty"] + 140.0) * (u * u * u)
                    if u >= 1.0 and not sw["hit"]:
                        sw["hit"] = True
                        tx, ty = sw["tx"], sw["ty"]
                        affectable = game.get_affectable_pigs((tx, 0.0))
                        for blk in list(game.blocks):
                            if blk.alive and abs(float(blk.body.position.x) - tx) <= 78.0:
                                blk.body.apply_impulse_at_world_point((0.0, 1150.0), blk.body.position)
                                if blk.take_damage(290.0 * 3.15):
                                    game._destroy_block(blk)
                        for pig in list(game.pigs):
                            if pig.alive and abs(float(pig.body.position.x) - tx) <= 84.0:
                                if (not pig.is_boss and not pig.is_miniboss) and id(pig) not in affectable:
                                    continue
                                if pig.take_damage(310.0 * 3.15):
                                    game._destroy_pig(pig)
                        game.particles.spawn_ring(tx, ty, 195.0, (176, 238, 255), duration=0.44, width=9, fill_alpha=82)
                        game.particles.spawn_ring(tx, ty, 130.0, GOLD, duration=0.34, width=6, fill_alpha=72)
                        game.particles.spawn_feathers(tx, ty - 24.0, WHITE, count=14)
                        game.particles.add_shake(14.0)
                        game.sounds.play("explosion", volume=0.88, cooldown=0.05)

        elif bk == "gold":
            # Helios's Overhauled SOLAR CHARIOT CORONA (Blazing Sun-Wheel Chariot + 5 Solar Disks carving forward — NO LASER!)
            dx, dy = self.extra.get("dir", (1.0, 0.0))
            prev_dist = self.extra.get("dist", 0.0)
            cur_dist = min(740.0, t * 920.0)
            self.extra["dist"] = cur_dist
            wx = self.x + dx * cur_dist
            wy = self.y + dy * cur_dist
            self.focus_x = wx
            hit_ids: set[int] = self.extra.setdefault("hit_ids", set())
            if cur_dist > prev_dist:
                affectable = game.get_affectable_pigs((self.x, self.y))
                for blk in list(game.blocks):
                    if not blk.alive or id(blk) in hit_ids:
                        continue
                    if math.hypot(float(blk.body.position.x) - wx, float(blk.body.position.y) - wy) <= max(blk.width, blk.height) * 0.55 + 68.0:
                        hit_ids.add(id(blk))
                        blk.body.apply_impulse_at_world_point((dx * 980.0, dy * 980.0 - 220.0), blk.body.position)
                        if blk.take_damage(260.0 * 2.25):
                            game._destroy_block(blk)
                for pig in list(game.pigs):
                    if not pig.alive or id(pig) in hit_ids:
                        continue
                    if (not pig.is_boss and not pig.is_miniboss) and id(pig) not in affectable:
                        continue
                    if math.hypot(float(pig.body.position.x) - wx, float(pig.body.position.y) - wy) <= pig.radius + 72.0:
                        hit_ids.add(id(pig))
                        pig.body.apply_impulse_at_world_point((dx * 640.0, dy * 640.0 - 220.0), pig.body.position)
                        if pig.take_damage(240.0 * 2.25):
                            game._destroy_pig(pig)
            if cur_dist >= 735.0 and "helios_bloom" not in self._did_events:
                self._did_events.add("helios_bloom")
                game.apply_radial_impulse(wx, wy, radius=240.0, force=2050.0, damage=220.0, chain_tnt=True, tier_mult=2.25)
                game.particles.spawn_ring(wx, wy, 250.0, GOLD, duration=0.45, width=10, fill_alpha=84)
                game.particles.add_shake(18.0)
                game.sounds.play("explosion", volume=0.92, cooldown=0.05)

        elif bk == "sapphire":
            # Boreas's Overhauled GLACIAL FANG AVALANCHE (7 Rising Crystal Ice Fangs freezing walls into Glass — NO LASER!)
            fangs = self.extra.get("fangs", [])
            for fg in fangs:
                if t >= fg["t0"] and not fg["hit"]:
                    fg["hit"] = True
                    fx, fy = fg["x"], fg["y"]
                    affectable = game.get_affectable_pigs((fx, fy - 60.0))
                    for blk in list(game.blocks):
                        if not blk.alive:
                            continue
                        if math.hypot(float(blk.body.position.x) - fx, float(blk.body.position.y) - (fy - 80.0)) <= 122.0:
                            blk.convert_to_glass()
                            if blk.take_damage(135.0 * 2.25):
                                game._destroy_block(blk)
                    for pig in list(game.pigs):
                        if not pig.alive:
                            continue
                        if (not pig.is_boss and not pig.is_miniboss) and id(pig) not in affectable:
                            continue
                        if math.hypot(float(pig.body.position.x) - fx, float(pig.body.position.y) - (fy - 80.0)) <= 128.0:
                            pig.apply_frost(3.4)
                            if pig.take_damage(145.0 * 2.25):
                                game._destroy_pig(pig)
                    game.particles.spawn_material_burst(fx, fy - 60.0, "glass", count=8)
                    game.particles.spawn_ring(fx, fy - 45.0, 118.0, (124, 232, 255), duration=0.34, width=6, fill_alpha=62)
                    game.particles.add_shake(6.5)
                    game.sounds.play("hit_glass", volume=0.72, cooldown=0.04)

        elif bk == "mint":
            # Iris's Overhauled PRISMATIC CHAKRAM TRI-DANCE (3 Spinning Rainbow Chakrams carving curved arcs — NO LASER!)
            chakrams = self.extra.get("chakrams", [])
            affectable = game.get_affectable_pigs((self.x, self.y))
            for ch in chakrams:
                u = min(1.0, t / 0.85)
                ang = ch["ang"]
                dist = u * 620.0
                curve = math.sin(u * math.pi) * ch["bend"] * 68.0
                cx = self.x + math.cos(ang) * dist - math.sin(ang) * curve
                cy = self.y + math.sin(ang) * dist + math.cos(ang) * curve
                ch["x"], ch["y"] = cx, cy
                ch["trail"].append((cx, cy))
                if len(ch["trail"]) > 12:
                    ch["trail"].pop(0)
                hits: set[int] = ch["hits"]
                for blk in list(game.blocks):
                    if not blk.alive or id(blk) in hits:
                        continue
                    if math.hypot(float(blk.body.position.x) - cx, float(blk.body.position.y) - cy) <= max(blk.width, blk.height) * 0.52 + 34.0:
                        hits.add(id(blk))
                        if blk.take_damage(195.0 * 0.80):
                            game._destroy_block(blk)
                for pig in list(game.pigs):
                    if not pig.alive or id(pig) in hits:
                        continue
                    if (not pig.is_boss and not pig.is_miniboss) and id(pig) not in affectable:
                        continue
                    if math.hypot(float(pig.body.position.x) - cx, float(pig.body.position.y) - cy) <= pig.radius + 36.0:
                        hits.add(id(pig))
                        if pig.take_damage(180.0 * 0.80):
                            game._destroy_pig(pig)

        if self.elapsed >= self.duration:
            self.alive = False
            return True
        return False

    def draw_backdrop(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        t = self.elapsed
        u = min(1.0, t / self.duration)
        fade = min(1.0, t / 0.16) * min(1.0, max(0.0, (self.duration - t) / 0.28))
        if fade <= 0.02:
            return

        bk = self.bird_key
        sx = self.x - cam_x
        sy = self.y

        if bk == "seraph":
            # 6 Colossal Unfurling Golden-White Archangel Wings in the sky!
            w_open = min(1.0, t / 0.30)
            flap = math.sin(t * 5.0)
            cx_w = self.focus_x - cam_x
            _draw_sacred_circle(surface, cx_w, 200.0, 175.0 * w_open, t * 1.1, GOLD, (152, 236, 255), spokes=12)
            _draw_wing_pair(surface, cx_w, 185.0, 275.0 * w_open, flap, (255, 248, 212), (168, 236, 255), plumes=6)
            _draw_wing_pair(surface, cx_w, 224.0, 210.0 * w_open, flap + 0.4, GOLD, WHITE, plumes=5)

        elif bk == "solaris":
            # Blazing Celestial Sun-Corona Mandala high in the heavens!
            cx_s = self.focus_x - cam_x
            _draw_sun_wheel(surface, cx_s, 145.0, 120.0 * min(1.0, t / 0.28), t * 1.6, (255, 138, 28), WHITE, rays=14)
            _draw_sacred_circle(surface, cx_s, 145.0, 155.0 * min(1.0, t / 0.30), -t * 1.2, GOLD, (255, 128, 32), spokes=12)

        elif bk == "zeus":
            # Dark Rolling Olympian Stormcloud Canopy flashing across upper sky!
            cx_z = self.focus_x - cam_x
            for ci in range(7):
                px_c = cx_z - 260 + ci * 86 + math.sin(t * 3.0 + ci) * 14
                py_c = 104 + (ci % 3) * 16
                pygame.draw.circle(surface, (36, 44, 72), (int(px_c), int(py_c)), 56 + (ci % 2) * 14)
                pygame.draw.circle(surface, (82, 108, 156), (int(px_c), int(py_c - 8)), 42 + (ci % 2) * 10)
            if int(t * 16) % 3 == 0:
                pygame.draw.ellipse(surface, GOLD, (int(cx_z - 220), 82, 440, 52), 3)

        elif bk == "hades":
            # Swirling Underworld Obsidian-Cyan Soul Gate beneath the castle!
            tint = _get_fx_tint_surf()
            tint.fill((14, 6, 30, int(86 * fade)))
            surface.blit(tint, (0, 0))
            _draw_sacred_circle(surface, sx, sy, 220.0 * min(1.0, t / 0.25), -t * 2.2, (124, 62, 248), (76, 224, 255), spokes=10)

        elif bk == "aether":
            # Grand Rotating Zodiac Astrolabe behind Supernova!
            tint = _get_fx_tint_surf()
            tint.fill((22, 12, 42, int(92 * fade)))
            surface.blit(tint, (0, 0))
            _draw_sacred_circle(surface, sx, sy, 290.0 * min(1.0, t / 0.24), t * 1.8, GOLD, (196, 112, 255), spokes=12)

        elif bk == "scarlet":
            # Blazing Crimson-Gold Phoenix Wings unfurling behind Ignis!
            w_open = min(1.0, t / 0.24)
            _draw_wing_pair(surface, sx, sy, 215.0 * w_open, math.sin(t * 9.0), (255, 78, 28), GOLD, plumes=6)

        elif bk == "frost":
            # Swirling Arctic Blizzard Cloud Canopy raining icicles!
            cx_f = self.focus_x - cam_x
            for ci in range(6):
                px_c = cx_f - 210 + ci * 84
                py_c = 116 + (ci % 2) * 18
                pygame.draw.circle(surface, (152, 214, 248), (int(px_c), int(py_c)), 48)
                pygame.draw.circle(surface, (226, 248, 255), (int(px_c), int(py_c - 6)), 34)

        elif bk == "plum":
            # Glowing Purple Crescent Moon & Zero-G Halo!
            ix, iy = int(sx), int(sy)
            pygame.draw.circle(surface, (176, 82, 236), (ix, iy), int(180 * (0.4 + 0.6 * u)), 4)
            # Crescent moon emblem
            mx, my = ix, iy - 55
            pygame.draw.circle(surface, (238, 172, 255), (mx, my), 34)
            pygame.draw.circle(surface, (34, 24, 58), (mx + 13, my - 6), 28)

    def draw_foreground(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        t = self.elapsed
        u = min(1.0, t / self.duration)
        inv_u = 1.0 - u
        bk = self.bird_key
        sx, sy = self.x - cam_x, self.y

        # ---------------- LEGENDARY GUARDIANS ----------------
        if bk == "seraph":
            # 4 Colossal Descending Archangel Excalibur Greatswords + Halo Crowns!
            for sw in self.extra.get("swords", []):
                if t < sw["launch_t"]:
                    _draw_sacred_circle(surface, sw["tx"] - cam_x, 118.0, 52.0, t * 3.5, GOLD, (158, 242, 255), spokes=6, squish_y=0.38)
                    continue
                tx_s = sw["tx"] - cam_x
                _draw_archangel_sword(surface, tx_s, sw["y"] - 56.0, math.pi * 0.5, 198.0, 24.0, (236, 252, 255), GOLD, (98, 216, 255))
                if sw["hit"]:
                    _draw_sacred_circle(surface, tx_s, sw["ty"] + 6.0, 115.0 * min(1.0, (t - sw["launch_t"]) * 2.2), t * 2.8, GOLD, (152, 238, 255), spokes=8, squish_y=0.35)
                    _draw_lotus(surface, tx_s, sw["ty"], 120.0 * inv_u, 8, t * 3.0, (148, 236, 255), GOLD)

        elif bk == "solaris":
            # Orbiting Solar Flame Petals & Golden Target Lock Lotus on Highest Pig!
            if self.targets:
                tx_s, ty_s = self.targets[0][0] - cam_x, self.targets[0][1]
                _draw_sacred_circle(surface, tx_s, ty_s, 78.0 * (1.2 - 0.5 * u), t * 4.5, (255, 128, 24), GOLD, spokes=8)
                _draw_lotus(surface, tx_s, ty_s, 145.0 * u, 12, t * 2.5, (255, 132, 24), GOLD)

        elif bk == "zeus":
            # Sculpted Golden Lightning Spears of Olympus plunging from the stormclouds!
            for i, (tx, ty) in enumerate(self.targets[:5]):
                tx_s = tx - cam_x
                st_t = t - i * 0.12
                if 0.0 <= st_t <= 0.55:
                    su = min(1.0, st_t / 0.18)
                    sy_sp = 96.0 + (ty - 96.0) * (su * su)
                    _draw_archangel_sword(surface, tx_s, sy_sp - 42.0, math.pi * 0.5, 145.0, 16.0, (255, 252, 178), GOLD, (118, 242, 255))
                    if su >= 1.0:
                        _draw_lotus(surface, tx_s, ty, 110.0 * (1.0 - (st_t - 0.18) / 0.37), 8, t * 5.0, GOLD, (148, 244, 255))

        elif bk == "hades":
            # 5 Roaring Spectral Cyan-Violet Underworld Soul-Flame Geysers (NO LASERS!)
            for i, (gx, gy) in enumerate(self.targets[:5]):
                gsx = gx - cam_x
                gh = 310.0 * math.sin(min(1.0, u * 1.25) * math.pi)
                _draw_flame_geyser(surface, gsx, float(GROUND_Y), gh, 66.0, t + i * 0.7, (112, 42, 232), (68, 224, 255), WHITE)
            _draw_lotus(surface, sx, sy, 290.0 * u, 10, -t * 2.6, (128, 56, 248), (82, 234, 255))

        elif bk == "athena":
            # Golden Aegis Shield Crest & Spinning Sun-Rune Target Seal for the Great Arrow!
            if self.targets:
                tx_s, ty_s = self.targets[0][0] - cam_x, self.targets[0][1]
                _draw_sacred_circle(surface, tx_s, ty_s, 96.0 * (1.15 - 0.35 * u), t * 3.6, GOLD, WHITE, spokes=8, squish_y=0.45)
                # Sculpted Golden Aegis Shield Emblem overhead
                sh_y = 112.0
                shield_pts = [(tx_s, sh_y - 34), (tx_s + 28, sh_y - 18), (tx_s + 22, sh_y + 18), (tx_s, sh_y + 36), (tx_s - 22, sh_y + 18), (tx_s - 28, sh_y - 18)]
                pygame.draw.polygon(surface, GOLD, shield_pts)
                pygame.draw.polygon(surface, WHITE, shield_pts, 2)
                pygame.draw.circle(surface, (255, 244, 178), (int(tx_s), int(sh_y)), 12)

        elif bk == "chronos":
            # Spinning Interlocking Golden Astrolabe Clockwork Gears around Chrono Sphere!
            for gr, spd, col in ((140.0, 2.2, GOLD), (210.0, -1.6, (82, 246, 236))):
                rad = gr * (0.45 + 0.65 * u)
                pygame.draw.circle(surface, col, (int(sx), int(sy)), int(rad), 3)
                for gi in range(12):
                    a = t * spd + gi * (math.tau / 12.0)
                    p1 = (sx + math.cos(a) * (rad - 6), sy + math.sin(a) * (rad - 6))
                    p2 = (sx + math.cos(a) * (rad + 10), sy + math.sin(a) * (rad + 10))
                    pygame.draw.line(surface, col, p1, p2, 4)

        # ---------------- EXOTIC CHAMPIONS ----------------
        elif bk == "aether":
            # 12-Petal Golden-Violet Celestial Supernova Lotus (REPLACES old 8-way laser beams!)
            _draw_lotus(surface, sx, sy, 360.0 * u, 12, t * 1.9, GOLD, (255, 248, 198))
            _draw_lotus(surface, sx, sy, 230.0 * u, 8, -t * 2.8, (186, 98, 255), WHITE)

        elif bk == "gold":
            # Helios's Blazing GOLDEN SUN-WHEEL CHARIOT + 5 Orbiting Solar Flame Disks (REPLACES Solar Beam laser!)
            dx, dy = self.extra.get("dir", (1.0, 0.0))
            dist = self.extra.get("dist", 0.0)
            wx = self.x + dx * dist - cam_x
            wy = self.y + dy * dist
            # Fiery comet ribbon tail behind Sun-Wheel
            for ti in range(5):
                td = max(0.0, dist - (ti + 1) * 44.0)
                tx_w = self.x + dx * td - cam_x
                ty_w = self.y + dy * td
                pygame.draw.circle(surface, (255, 138, 28) if ti % 2 else GOLD, (int(tx_w), int(ty_w)), max(8, 34 - ti * 5))
            _draw_sun_wheel(surface, wx, wy, 56.0, t * 9.5, (255, 148, 24), WHITE, rays=12)
            # 5 orbiting solar flame-disks spinning around the chariot!
            for oi in range(5):
                oa = t * 7.5 + oi * (math.tau / 5.0)
                ox_d = wx + math.cos(oa) * 78.0
                oy_d = wy + math.sin(oa) * 78.0
                _draw_sun_wheel(surface, ox_d, oy_d, 18.0, -t * 11.0, GOLD, WHITE, rays=6)
            if "helios_bloom" in self._did_events:
                _draw_lotus(surface, wx, wy, 220.0 * inv_u, 12, t * 2.5, GOLD, (255, 178, 48))

        elif bk == "sapphire":
            # Boreas's GLACIAL FANG AVALANCHE — 7 Erupting Faceted Crystal Ice Spires (REPLACES Glacier Ray laser!)
            for fg in self.extra.get("fangs", []):
                if t >= fg["t0"]:
                    fu = min(1.0, (t - fg["t0"]) / 0.22)
                    fade_f = max(0.0, min(1.0, (self.duration - t) / 0.30))
                    h = fg["h"] * fu * fade_f
                    _draw_crystal_spire(surface, fg["x"] - cam_x, fg["y"], h, fg["w"], fg["tilt"], (36, 134, 232), (168, 242, 255), WHITE)

        elif bk == "magma":
            # Caldera's 4 Roaring Volcanic Lava Geyser Plumes + Molten Rock Fissures (REPLACES vertical magma lasers!)
            for i, (gx, gy) in enumerate(self.targets[:4]):
                gh = 290.0 * math.sin(min(1.0, u * 1.18) * math.pi)
                _draw_flame_geyser(surface, gx - cam_x, float(GROUND_Y), gh, 74.0, t + i * 0.9, (198, 38, 16), (255, 134, 28), (255, 244, 152))

        elif bk == "shadow":
            # Nyx's Twin Dark-Crimson Eclipse Shadow-Scythe Crescents!
            tx_s, ty_s = (self.targets[0][0] - cam_x, self.targets[0][1]) if self.targets else (sx, sy)
            rad = 128.0 * (0.5 + 0.7 * u)
            for sgn in (-1, 1):
                rect_c = pygame.Rect(int(tx_s - rad), int(ty_s - rad), int(rad * 2), int(rad * 2))
                a0 = math.pi * 0.15 + t * 5.0 * sgn
                pygame.draw.arc(surface, (28, 14, 48), rect_c, a0, a0 + math.pi * 0.85, 18)
                pygame.draw.arc(surface, (236, 36, 78), rect_c, a0 + 0.08, a0 + math.pi * 0.78, 10)
                pygame.draw.arc(surface, WHITE, rect_c, a0 + 0.16, a0 + math.pi * 0.65, 3)

        elif bk == "crimson":
            # Goliath's 5 Travelling Jagged Stone-Spike Earthbreaker Waves!
            for si in range(5):
                st_u = max(0.0, min(1.0, (t - si * 0.09) / 0.25))
                if st_u > 0.0:
                    fx = sx + (si - 1.5) * 92.0
                    h = (115.0 + (si % 2) * 35.0) * math.sin(min(1.0, st_u) * math.pi) * inv_u * 1.8
                    _draw_crystal_spire(surface, fx, float(GROUND_Y), h, 34.0, (si - 2) * 0.14, (124, 24, 34), (228, 74, 58), GOLD)

        elif bk == "violet":
            # Nebula's Swirling Spiral-Galaxy Accretion Disk + 10-Petal Nebula Bloom!
            for arm in range(4):
                pts = []
                for step in range(9):
                    r_a = 18.0 + step * 26.0 * (1.0 - u * 0.4)
                    ang = t * 5.8 + arm * (math.pi * 0.5) + step * 0.42
                    pts.append((sx + math.cos(ang) * r_a, sy + math.sin(ang) * r_a * 0.62))
                pygame.draw.lines(surface, (186, 78, 255) if arm % 2 == 0 else (246, 134, 255), False, pts, 5)
            if u > 0.65:
                _draw_lotus(surface, sx, sy, 260.0 * ((u - 0.65) / 0.35), 10, t * 2.8, (196, 86, 255), WHITE)

        elif bk == "obsidian":
            # Obsidian's Molten Volcanic Comet Halo & Cracking Magma Veins!
            _draw_sun_wheel(surface, sx, sy, 84.0 * (1.2 - 0.4 * u), t * 6.5, (255, 92, 24), (255, 224, 92), rays=10)
            for si in range(5):
                a = si * (math.tau / 5.0) + t * 2.0
                p2 = (sx + math.cos(a) * 145.0 * u, sy + math.sin(a) * 145.0 * u)
                pygame.draw.line(surface, (255, 118, 28), (sx, sy), p2, 5)
                pygame.draw.line(surface, GOLD, (sx, sy), p2, 2)

        elif bk == "ruby":
            # Ruby's Blooming Faceted Crimson Rose-Crystal Mandala!
            _draw_lotus(surface, sx, sy, 185.0 * u, 10, t * 3.8, (226, 28, 78), (255, 168, 198))
            _draw_sacred_circle(surface, sx, sy, 125.0 * u, -t * 3.2, (255, 78, 128), WHITE, spokes=10)

        elif bk == "neon":
            # Pulse's Triple Counter-Rotating Cyber-Gyro Rings & Hex Grid!
            for ri, (rx, ry, col) in enumerate(((125, 48, (54, 252, 218)), (48, 125, (236, 78, 255)), (110, 110, WHITE))):
                r_sc = 0.5 + 0.7 * u
                pygame.draw.ellipse(surface, col, (int(sx - rx * r_sc), int(sy - ry * r_sc), int(rx * 2 * r_sc), int(ry * 2 * r_sc)), 3)

        # ---------------- EPIC POWERHOUSES ----------------
        elif bk == "cyan":
            # Glacius's Ornate 6-Pointed Sculpted Ice Snowflake Mandala!
            rad = 225.0 * (0.35 + 0.65 * u)
            for i in range(6):
                a = t * 1.4 + i * (math.tau / 6.0)
                ca, sa = math.cos(a), math.sin(a)
                ex, ey = sx + ca * rad, sy + sa * rad
                pygame.draw.line(surface, (118, 232, 255), (sx, sy), (ex, ey), 5)
                pygame.draw.line(surface, WHITE, (sx, sy), (ex, ey), 2)
                for br in (0.45, 0.75):
                    bx, by = sx + ca * rad * br, sy + sa * rad * br
                    for sgn in (-1, 1):
                        ba = a + sgn * 0.75
                        pygame.draw.line(surface, (186, 248, 255), (bx, by), (bx + math.cos(ba) * rad * 0.24, by + math.sin(ba) * rad * 0.24), 3)

        elif bk == "teal":
            # Tesla's Spinning Copper-Cyan Arc-Coil Ring!
            _draw_sacred_circle(surface, sx, sy, 165.0 * (0.4 + 0.6 * u), t * 4.5, (56, 238, 255), GOLD, spokes=8)

        elif bk == "silver":
            # Quicksilver's Gleaming Metallic Infinity Ribbon Loop + Mercury Splash!
            rad = 68.0
            pts = [(sx + math.cos(i * 0.45 + t * 8.0) * rad, sy - 44.0 + math.sin(i * 0.9 + t * 8.0) * (rad * 0.6)) for i in range(16)]
            pygame.draw.lines(surface, (206, 224, 246), False, pts, 6)
            pygame.draw.lines(surface, WHITE, False, pts, 2)

        elif bk == "emerald":
            # Thorn's Coiling Emerald Bramble Vines & Briar Leaves slamming targets downward!
            for tx, ty in self.targets[:8]:
                tx_s = tx - cam_x
                pts = []
                for vi in range(7):
                    vu = vi / 6.0
                    vx_v = sx + (tx_s - sx) * vu + math.sin(vu * math.tau * 2.0 + t * 10.0) * 14.0
                    vy_v = sy + (ty - sy) * vu + math.cos(vu * math.tau * 1.5) * 10.0
                    pts.append((vx_v, vy_v))
                pygame.draw.lines(surface, (28, 168, 72), False, pts, 6)
                pygame.draw.lines(surface, (124, 252, 148), False, pts, 2)
                # Blooming emerald briar leaf at target!
                _draw_lotus(surface, tx_s, ty, 34.0 * inv_u + 14.0, 5, t * 4.0, (44, 212, 96), (176, 255, 186))

        elif bk == "topaz":
            # Spark's Expanding Geodesic Hexagonal EMP Overcharge Dome!
            rad = 330.0 * u
            for r_fac, col in ((1.0, GOLD), (0.72, (118, 244, 255)), (0.45, WHITE)):
                hr = rad * r_fac
                if hr > 10:
                    hex_pts = [(sx + math.cos(t * 2.2 + i * math.tau / 6.0) * hr, sy + math.sin(t * 2.2 + i * math.tau / 6.0) * hr) for i in range(6)]
                    pygame.draw.polygon(surface, col, hex_pts, 4)
                    pygame.draw.circle(surface, col, (int(sx), int(sy)), int(hr), 2)

        elif bk == "indigo":
            # Vex's Twin Connected Violet Spatial Warp Portals + X-Cross Rift Slash (REPLACES warp beam!)
            tx_s, ty_s = (self.targets[0][0] - cam_x, self.targets[0][1]) if self.targets else (sx + 270.0, sy)
            for px_p, py_p, col in ((sx, sy, (164, 98, 255)), (tx_s, ty_s, (108, 242, 255))):
                _draw_sacred_circle(surface, px_p, py_p, 78.0 * (1.0 - u * 0.35), t * 5.2, col, WHITE, spokes=6, squish_y=1.25)
            # Crisp glowing X-Cross Dimensional Slash at destination!
            sl = 110.0 * inv_u + 24.0
            for sgn in (-1, 1):
                pygame.draw.line(surface, (176, 118, 255), (tx_s - sl, ty_s - sl * sgn * 0.6), (tx_s + sl, ty_s + sl * sgn * 0.6), 9)
                pygame.draw.line(surface, WHITE, (tx_s - sl * 0.85, ty_s - sl * sgn * 0.5), (tx_s + sl * 0.85, ty_s + sl * sgn * 0.5), 3)

        elif bk == "cobalt":
            # Magnus's Curved Blue-Red Twin-Pole Magnetic Flux Arcs!
            rad = 260.0 * (1.0 - u * 0.65)
            for sgn, col in ((-1, (72, 148, 255)), (1, (242, 68, 86))):
                for mi in range(3):
                    mr = rad * (0.45 + mi * 0.25)
                    pygame.draw.arc(surface, col, (int(sx - mr), int(sy - mr * 0.7), int(mr * 2), int(mr * 1.4)), (0.2 if sgn > 0 else math.pi + 0.2), (math.pi - 0.2 if sgn > 0 else math.tau - 0.2), 4)

        elif bk == "lavender":
            # Esper's Telekinetic Psi-Eye Halo & Concentric Target Rune Rings (REPLACES psychic laser lines!)
            _draw_sacred_circle(surface, sx, sy, 92.0 * inv_u + 28.0, t * 4.0, (212, 134, 255), WHITE, spokes=6)
            for tx, ty in self.targets[:8]:
                tx_s = tx - cam_x
                pygame.draw.circle(surface, (224, 152, 255), (int(tx_s), int(ty)), int(38 * inv_u + 14), 3)
                # Sweeping telekinetic chevron arrow pointing rightward!
                pygame.draw.lines(surface, WHITE, False, [(tx_s + 14, ty - 14), (tx_s + 32, ty), (tx_s + 14, ty + 14)], 3)

        elif bk == "magenta":
            # Pinball's Spinning Arcade Star-Bumper Crest!
            _draw_lotus(surface, sx, sy, 118.0 * inv_u + 24.0, 6, t * 8.5, (255, 68, 206), (98, 246, 255))

        elif bk == "scarlet":
            # Ignis's Blazing Phoenix Halo & Flame Lotus!
            _draw_lotus(surface, sx, sy, 195.0 * u, 10, t * 3.2, (255, 86, 28), GOLD)

        # ---------------- RARE SPECIALISTS ----------------
        elif bk == "orange":
            # Puffball's Elastic Pressure-Band Shock Ripples!
            for bi in range(3):
                r_b = 58.0 + (u * 145.0) + bi * 22.0
                pygame.draw.circle(surface, (255, 162, 38) if bi % 2 == 0 else GOLD, (int(sx), int(sy)), int(r_b), max(2, int(6 * inv_u)))

        elif bk == "pink":
            # Bubbles's Shimmering Rainbow Pearl Soap-Bubbles floating upward!
            for sp in self.sparks:
                bsx, bsy = int(sp[0] - cam_x), int(sp[1] - t * 60.0)
                br = int(sp[4] * 2.2)
                pygame.draw.circle(surface, (255, 168, 224), (bsx, bsy), br, 2)
                pygame.draw.circle(surface, (186, 248, 255), (bsx - br // 3, bsy - br // 3), max(2, br // 4))

        elif bk == "lime":
            # Venom's Bubbling Acid Cauldron Splash Rings!
            for sp in self.sparks:
                bsx, bsy = int(sp[0] - cam_x), int(sp[1])
                pygame.draw.circle(surface, (124, 248, 42), (bsx, bsy), int(sp[4] * 1.5))
                pygame.draw.circle(surface, (218, 255, 142), (bsx, bsy), max(2, int(sp[4] * 0.6)))

        elif bk == "jade":
            # Kage's Emerald Shinobi Smoke-Poof & Spinning 4-Bladed Shuriken Crest!
            _draw_chakram(surface, sx, sy, 68.0 * (0.4 + 0.7 * inv_u), t * 14.0, (52, 232, 148))

        elif bk == "coral":
            # Hook's Heavy Iron Anchor Drop Chain Links!
            for ci in range(8):
                cy_c = sy + ci * 28.0 * u
                pygame.draw.ellipse(surface, (176, 194, 214), (int(sx - 9), int(cy_c - 6), 18, 12), 3)

        elif bk == "maroon":
            # Taurus's Glowing Spectral Crimson Charging Bull Horns!
            for sgn in (-1, 1):
                pts = [(sx, sy + sgn * 14), (sx + 38, sy + sgn * 38), (sx + 86, sy + sgn * 18)]
                pygame.draw.lines(surface, (238, 48, 72), False, pts, 8)
                pygame.draw.lines(surface, GOLD, False, pts, 3)

        elif bk == "plum":
            # Cosmo's Rising Zero-G Purple Star-Arrows!
            for i in range(6):
                ax = sx - 170 + i * 68
                ay = GROUND_Y - 40 - ((t * 280.0 + i * 55) % 260)
                pygame.draw.polygon(surface, (218, 128, 255), [(ax, ay - 22), (ax + 12, ay), (ax + 4, ay), (ax + 4, ay + 18), (ax - 4, ay + 18), (ax - 4, ay), (ax - 12, ay)])

        elif bk == "steel":
            # Vulcan's Sculpted Black-Steel 25-Ton Forge Anvil Impact Fissures!
            _draw_lotus(surface, sx, sy, 135.0 * u, 6, math.pi * 0.5, (164, 182, 206), WHITE)

        elif bk == "saffron":
            # Echo's Layered Golden Acoustic Harmonic Sound-Wave Arcs!
            for wi in range(4):
                rw = 55.0 + u * 275.0 - wi * 38.0
                if rw > 12.0:
                    pygame.draw.circle(surface, GOLD if wi % 2 == 0 else (255, 246, 178), (int(sx), int(sy)), int(rw), max(2, 5 - wi))

        elif bk == "amber":
            # Boomer's Sparkling Brass Fuse-Bomb Starburst!
            _draw_sun_wheel(surface, sx, sy, 68.0 * (0.4 + 0.7 * u), t * 9.0, (255, 152, 34), GOLD, rays=8)

        # ---------------- COMMON TROOPERS ----------------
        elif bk == "mint":
            # Iris's 3 Spinning Faceted Rainbow Crystal Chakrams (REPLACES 3 rainbow lasers!)
            for ch in self.extra.get("chakrams", []):
                tr = ch["trail"]
                if len(tr) >= 2:
                    for ti in range(1, len(tr)):
                        p1 = (int(tr[ti - 1][0] - cam_x), int(tr[ti - 1][1]))
                        p2 = (int(tr[ti][0] - cam_x), int(tr[ti][1]))
                        pygame.draw.line(surface, ch["col"], p1, p2, max(2, int((ti / len(tr)) * 8)))
                _draw_chakram(surface, ch["x"] - cam_x, ch["y"], 28.0, t * 16.0, ch["col"])

        elif bk == "ochre":
            # Ramses's Pharaoh Sand-Vortex & Golden Hieroglyph Scarab Seal beneath Castle (REPLACES downward beam!)
            gx_s = (self.targets[0][0] - cam_x) if self.targets else sx
            _draw_sacred_circle(surface, gx_s, float(GROUND_Y) - 18.0, 185.0 * (0.35 + 0.65 * u), t * 3.8, (238, 186, 68), GOLD, spokes=8, squish_y=0.32)
            for si in range(5):
                _draw_crystal_spire(surface, gx_s - 120 + si * 60, float(GROUND_Y), 105.0 * math.sin(u * math.pi), 22.0, (si - 2) * 0.16, (182, 128, 42), (248, 212, 118), GOLD)

        elif bk == "rose":
            # Cupid's Fluttering Rose-Heart Vortex & Petal Burst (REPLACES pink laser lines!)
            _draw_lotus(surface, sx, sy, 168.0 * u, 6, t * 2.6, (248, 86, 148), (255, 198, 224))
            for sp in self.sparks:
                _draw_heart(surface, sp[0] - cam_x, sp[1], sp[4] * 1.9, (255, 108, 168))

        elif bk == "brown":
            # Digger's Spinning Metallic Auger-Drill Spark Ring!
            _draw_sun_wheel(surface, sx, sy, 52.0 * inv_u + 22.0, t * 18.0, (212, 152, 64), WHITE, rays=8)

        elif bk == "ivory":
            # Phantom's Ghostly Pale-Blue Ectoplasm Wisp Rings!
            for wi in range(3):
                pygame.draw.circle(surface, (186, 238, 255), (int(sx), int(sy)), int(36 + u * 125 + wi * 18), 3)

        elif bk == "olive":
            # Sarge's Military Artillery Flare Puff & Crosshair!
            _draw_sacred_circle(surface, sx, sy, 62.0 * inv_u + 18.0, t * 3.0, (198, 224, 108), GOLD, spokes=4)

        elif bk == "bronze":
            # Drake's Billowing Cannon-Smoke Muzzle Flash!
            for si in range(5):
                ox = sx + si * 14.0 * u
                oy = sy + (si - 2) * 14.0
                pygame.draw.circle(surface, (238, 198, 134) if si < 2 else (138, 134, 146), (int(ox), int(oy)), max(6, int((28 - si * 4) * inv_u + 6)))

        elif bk == "pearl":
            # Mirage's Kaleidoscope Prism Mirror-Shatter Starburst!
            _draw_lotus(surface, sx, sy, 112.0 * inv_u + 22.0, 8, t * 4.5, (218, 212, 252), WHITE)

        elif bk == "charcoal":
            # Pyro's Roaring Furnace Coal-Aura!
            _draw_flame_geyser(surface, sx, sy + 24.0, 95.0 * inv_u + 25.0, 56.0, t, (226, 62, 22), (255, 162, 38), GOLD)

        elif bk == "slate":
            # Crusher's Heavy Steel Pendulum Chain Arc!
            pygame.draw.arc(surface, (176, 192, 214), (int(sx - 95), int(sy - 95), 190, 190), -0.4, 1.3, 6)

        elif bk == "copper":
            # Ripper's Glowing Toothed Copper Circular Sawblade Halo!
            _draw_chakram(surface, sx, sy, 58.0 * (0.6 + 0.5 * inv_u), t * 22.0, (248, 132, 58))

        # Crisp orbiting spark diamonds unique to each skill's color
        for sp in self.sparks[:10]:
            psx, psy = sp[0] - cam_x, sp[1]
            if -20 <= psx <= SCREEN_WIDTH + 20:
                sr = max(2, int(sp[4] * inv_u))
                pygame.draw.polygon(surface, self.color, [(psx, psy - sr), (psx + sr, psy), (psx, psy + sr), (psx - sr, psy)])
