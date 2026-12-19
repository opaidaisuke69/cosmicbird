"""Destructible structural blocks, enhanced 3D-styled pig tiers, and special bird sub-projectiles."""

from __future__ import annotations

import math
import random
import pygame
import pymunk

from boss_art import BOSS_DESIGNS, draw_boss_pig_artwork, get_boss_design
from constants import (
    COLLISION_BLOCK,
    COLLISION_EGG,
    COLLISION_PIG,
    COLLISION_PROJECTILE,
    GOLD,
    GRAVITY,
    GROUND_Y,
    IS_ANDROID,
    MATERIALS,
    PIG_TYPES,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WHITE,
    WORLD_WIDTH,
    fast_convert,
    fast_convert_alpha,
    get_font,
    render_outlined_text,
)
from wall_designs import draw_wall_design_block, get_wall_design

# Cache procedural block sprites by (material, wall_design_id, int_w, int_h, damage_tier)
_BLOCK_SPRITE_CACHE: dict[tuple[str, int, int, int, int], pygame.Surface] = {}


def _build_block_surface(
    material: str,
    width: int,
    height: int,
    damage_tier: int,
    wall_design_id: int = 0,
) -> pygame.Surface:
    """Procedurally generate a crisp, textured block sprite for a given material, 1..80 wall design & damage level."""
    did = int(wall_design_id) if material != "tnt" else 0
    key = (material, did, width, height, damage_tier)
    if key in _BLOCK_SPRITE_CACHE:
        return _BLOCK_SPRITE_CACHE[key]
    if len(_BLOCK_SPRITE_CACHE) > 950:
        _BLOCK_SPRITE_CACHE.clear()

    cfg = MATERIALS[material]
    w, h = max(8, width), max(8, height)
    surf = pygame.Surface((w, h), pygame.SRCALPHA)

    if did >= 1:
        design = get_wall_design(did)
        draw_wall_design_block(surf, design, w, h)
        border = design["border"]
        crack_col = design["crack_color"]
        pygame.draw.rect(surf, (*border, 255), pygame.Rect(0, 0, w, h), 2, border_radius=3)
        if damage_tier >= 1:
            rng = random.Random(w * 101 + h * 53 + damage_tier * 13 + did * 7)
            num_cracks = 2 if damage_tier == 1 else 5
            for _ in range(num_cracks):
                cx = rng.uniform(w * 0.18, w * 0.82)
                cy = rng.uniform(h * 0.18, h * 0.82)
                pts = [(cx, cy)]
                ang = rng.uniform(0.0, math.tau)
                segs = 3 if damage_tier == 1 else 5
                step_len = max(6.0, min(w, h) * 0.32)
                for _ in range(segs):
                    ang += rng.uniform(-0.85, 0.85)
                    cx = max(2.0, min(w - 3.0, cx + math.cos(ang) * step_len))
                    cy = max(2.0, min(h - 3.0, cy + math.sin(ang) * step_len))
                    pts.append((cx, cy))
                if len(pts) >= 2:
                    pygame.draw.lines(surf, crack_col, False, pts, 2 if damage_tier == 2 else 1)
                    if damage_tier == 2 and len(pts) >= 3:
                        bx, by = pts[1]
                        ba = ang + rng.choice([-1.1, 1.1])
                        bx2 = max(2.0, min(w - 3.0, bx + math.cos(ba) * step_len * 0.85))
                        by2 = max(2.0, min(h - 3.0, by + math.sin(ba) * step_len * 0.85))
                        pygame.draw.line(surf, crack_col, (bx, by), (bx2, by2), 1)
        surf = fast_convert_alpha(surf)
        _BLOCK_SPRITE_CACHE[key] = surf
        return surf

    fill = cfg["fill"]
    alpha = cfg["fill_alpha"]
    border = cfg["border"]
    highlight = cfg["highlight"]

    rect = pygame.Rect(0, 0, w, h)
    pygame.draw.rect(surf, (*fill, alpha), rect, border_radius=3)

    if material == "glass":
        glare = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.polygon(
            glare,
            (255, 255, 255, 105),
            [(int(w * 0.1), 0), (int(w * 0.34), 0), (0, int(h * 0.6)), (0, int(h * 0.25))],
        )
        pygame.draw.polygon(
            glare,
            (255, 255, 255, 70),
            [(int(w * 0.55), 0), (int(w * 0.72), 0), (int(w * 0.25), h), (int(w * 0.08), h)],
        )
        surf.blit(glare, (0, 0))
        pygame.draw.rect(surf, (*highlight, 195), rect.inflate(-4, -4), 2, border_radius=2)

    elif material == "wood":
        grain = cfg["grain"]
        horizontal = w >= h
        pygame.draw.line(surf, highlight, (2, 2), (w - 3, 2), 2)
        pygame.draw.line(surf, highlight, (2, 2), (2, h - 3), 2)
        if horizontal:
            step = max(6, h // 4)
            for gy in range(step, h - 3, step):
                pygame.draw.line(surf, grain, (4, gy), (w - 5, gy), 1)
            if w > 55 and h >= 16:
                pygame.draw.ellipse(surf, grain, (w // 2 - 9, h // 2 - 3, 18, 6), 1)
        else:
            step = max(6, w // 4)
            for gx in range(step, w - 3, step):
                pygame.draw.line(surf, grain, (gx, 4), (gx, h - 5), 1)
            if h > 55 and w >= 16:
                pygame.draw.ellipse(surf, grain, (w // 2 - 3, h // 2 - 9, 6, 18), 1)
        if w >= 20 and h >= 20:
            for nx, ny in ((5, 5), (w - 6, 5), (5, h - 6), (w - 6, h - 6)):
                pygame.draw.circle(surf, border, (nx, ny), 2)

    elif material == "stone":
        shadow = cfg["shadow"]
        pygame.draw.line(surf, highlight, (2, 2), (w - 3, 2), 3)
        pygame.draw.line(surf, highlight, (2, 2), (2, h - 3), 3)
        pygame.draw.line(surf, shadow, (2, h - 3), (w - 3, h - 3), 3)
        pygame.draw.line(surf, shadow, (w - 3, 2), (w - 3, h - 3), 3)
        if w >= h * 1.8 and w >= 60:
            seams = max(2, w // 42)
            for i in range(1, seams):
                sx = int(w * i / seams)
                pygame.draw.line(surf, shadow, (sx, 3), (sx, h - 4), 2)
                pygame.draw.line(surf, highlight, (sx + 2, 4), (sx + 2, h - 5), 1)
        elif h >= w * 1.8 and h >= 60:
            seams = max(2, h // 42)
            for i in range(1, seams):
                sy = int(h * i / seams)
                pygame.draw.line(surf, shadow, (3, sy), (w - 4, sy), 2)
                pygame.draw.line(surf, highlight, (4, sy + 2), (w - 5, sy + 2), 1)
        rng = random.Random(w * 31 + h * 17)
        for _ in range(max(4, (w * h) // 260)):
            px, py = rng.randint(4, w - 5), rng.randint(4, h - 5)
            col = shadow if rng.random() < 0.6 else highlight
            pygame.draw.circle(surf, col, (px, py), 1)

    elif material == "reinforced":
        shadow = cfg["shadow"]
        # Deep fortress stonework with iron corner reinforcement brackets
        pygame.draw.line(surf, highlight, (2, 2), (w - 3, 2), 3)
        pygame.draw.line(surf, highlight, (2, 2), (2, h - 3), 3)
        pygame.draw.line(surf, shadow, (2, h - 3), (w - 3, h - 3), 3)
        pygame.draw.line(surf, shadow, (w - 3, 2), (w - 3, h - 3), 3)
        if w >= h * 1.6 and w >= 50:
            seams = max(2, w // 36)
            for i in range(1, seams):
                sx = int(w * i / seams)
                pygame.draw.line(surf, border, (sx, 3), (sx, h - 4), 2)
                pygame.draw.line(surf, highlight, (sx + 2, 4), (sx + 2, h - 5), 1)
        elif h >= w * 1.6 and h >= 50:
            seams = max(2, h // 36)
            for i in range(1, seams):
                sy = int(h * i / seams)
                pygame.draw.line(surf, border, (3, sy), (w - 4, sy), 2)
                pygame.draw.line(surf, highlight, (4, sy + 2), (w - 5, sy + 2), 1)
        # Iron corner brackets + golden rivets
        br_col = (56, 66, 82)
        for cx_b, cy_b in ((2, 2), (w - 9, 2), (2, h - 9), (w - 9, h - 9)):
            pygame.draw.rect(surf, br_col, (cx_b, cy_b, 7, 7))
            pygame.draw.circle(surf, (188, 198, 214), (cx_b + 3, cy_b + 3), 1)

    elif material == "iron":
        shadow = cfg["shadow"]
        # Heavy riveted steel armor beam with diagonal metallic glare
        pygame.draw.line(surf, highlight, (2, 2), (w - 3, 2), 3)
        pygame.draw.line(surf, highlight, (2, 2), (2, h - 3), 3)
        pygame.draw.line(surf, shadow, (2, h - 3), (w - 3, h - 3), 3)
        pygame.draw.line(surf, shadow, (w - 3, 2), (w - 3, h - 3), 3)
        sheen = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.polygon(sheen, (255, 255, 255, 48), [(int(w * 0.14), 0), (int(w * 0.42), 0), (int(w * 0.12), h), (0, h)])
        pygame.draw.polygon(sheen, (255, 255, 255, 34), [(int(w * 0.62), 0), (int(w * 0.78), 0), (int(w * 0.48), h), (int(w * 0.34), h)])
        surf.blit(sheen, (0, 0))
        # Inner steel seam & metallic bolts
        if w >= 18 and h >= 18:
            pygame.draw.rect(surf, shadow, rect.inflate(-8, -8), 1)
            for bx, by in ((6, 6), (w - 7, 6), (6, h - 7), (w - 7, h - 7)):
                pygame.draw.circle(surf, border, (bx, by), 3)
                pygame.draw.circle(surf, highlight, (bx - 1, by - 1), 1)
        if w >= 72:
            pygame.draw.circle(surf, border, (w // 2, h // 2), 3)
            pygame.draw.circle(surf, highlight, (w // 2 - 1, h // 2 - 1), 1)
        elif h >= 72:
            pygame.draw.circle(surf, border, (w // 2, h // 2), 3)
            pygame.draw.circle(surf, highlight, (w // 2 - 1, h // 2 - 1), 1)

    elif material == "obsidian_block":
        shadow = cfg["shadow"]
        # Volcanic carved obsidian with glowing molten-lava energy seams
        pygame.draw.line(surf, highlight, (2, 2), (w - 3, 2), 2)
        pygame.draw.line(surf, highlight, (2, 2), (2, h - 3), 2)
        pygame.draw.line(surf, shadow, (2, h - 3), (w - 3, h - 3), 3)
        pygame.draw.line(surf, shadow, (w - 3, 2), (w - 3, h - 3), 3)
        lava = (255, 114, 34)
        lava_hot = (255, 214, 88)
        if w >= h * 1.4:
            pygame.draw.line(surf, lava, (6, h // 2), (w - 7, h // 2), 2)
            pygame.draw.line(surf, lava_hot, (10, h // 2), (w - 11, h // 2), 1)
        elif h >= w * 1.4:
            pygame.draw.line(surf, lava, (w // 2, 6), (w // 2, h - 7), 2)
            pygame.draw.line(surf, lava_hot, (w // 2, 10), (w // 2, h - 11), 1)
        else:
            pygame.draw.rect(surf, lava, rect.inflate(-10, -10), 2, border_radius=2)
        for ex, ey in ((5, 5), (w - 6, 5), (5, h - 6), (w - 6, h - 6)):
            pygame.draw.circle(surf, lava, (ex, ey), 2)

    elif material == "titanium":
        shadow = cfg["shadow"]
        # Sleek brushed titanium alloy with diagonal specular sheen & glowing cyan plasma bolts
        pygame.draw.line(surf, highlight, (2, 2), (w - 3, 2), 3)
        pygame.draw.line(surf, highlight, (2, 2), (2, h - 3), 3)
        pygame.draw.line(surf, shadow, (2, h - 3), (w - 3, h - 3), 3)
        pygame.draw.line(surf, shadow, (w - 3, 2), (w - 3, h - 3), 3)
        sheen = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.polygon(sheen, (255, 255, 255, 72), [(int(w * 0.10), 0), (int(w * 0.36), 0), (int(w * 0.08), h), (0, h)])
        pygame.draw.polygon(sheen, (132, 242, 255, 55), [(int(w * 0.56), 0), (int(w * 0.72), 0), (int(w * 0.44), h), (int(w * 0.30), h)])
        surf.blit(sheen, (0, 0))
        if w >= 20 and h >= 20:
            pygame.draw.rect(surf, (62, 88, 114), rect.inflate(-8, -8), 2, border_radius=2)
            for bx, by in ((6, 6), (w - 7, 6), (6, h - 7), (w - 7, h - 7)):
                pygame.draw.circle(surf, (38, 62, 86), (bx, by), 3)
                pygame.draw.circle(surf, (112, 246, 255), (bx, by), 2)

    elif material == "mythril":
        shadow = cfg["shadow"]
        # Celestial purple-gold Mythril fortress block with golden trim & glowing star core!
        pygame.draw.rect(surf, (134, 92, 204), rect.inflate(-4, -4), border_radius=2)
        pygame.draw.rect(surf, GOLD, rect.inflate(-4, -4), 2, border_radius=2)
        sheen = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.polygon(sheen, (255, 246, 186, 68), [(int(w * 0.15), 0), (int(w * 0.42), 0), (int(w * 0.12), h), (0, h)])
        surf.blit(sheen, (0, 0))
        # Center celestial diamond glyph
        cx_m, cy_m = w // 2, h // 2
        if w >= 22 and h >= 14:
            pygame.draw.polygon(surf, GOLD, [(cx_m, cy_m - 4), (cx_m + 5, cy_m), (cx_m, cy_m + 4), (cx_m - 5, cy_m)])
            pygame.draw.circle(surf, WHITE, (cx_m, cy_m), 1)
        for bx, by in ((5, 5), (w - 6, 5), (5, h - 6), (w - 6, h - 6)):
            pygame.draw.circle(surf, GOLD, (bx, by), 2)

    elif material == "tnt":
        wood_frame = (204, 140, 68)
        wood_dark = (124, 72, 26)
        pygame.draw.rect(surf, wood_frame, rect, border_radius=3)
        inner = rect.inflate(-8, -8)
        pygame.draw.rect(surf, fill, inner)
        pygame.draw.line(surf, wood_frame, (4, 4), (w - 5, h - 5), 4)
        pygame.draw.line(surf, wood_frame, (w - 5, 4), (4, h - 5), 4)
        pygame.draw.rect(surf, wood_dark, inner, 2)
        badge_h = max(16, int(h * 0.44))
        badge_rect = pygame.Rect(3, (h - badge_h) // 2, w - 6, badge_h)
        pygame.draw.rect(surf, (248, 240, 212), badge_rect, border_radius=2)
        pygame.draw.rect(surf, border, badge_rect, 2, border_radius=2)
        font_sz = max(11, min(18, int(min(w, h) * 0.34)))
        txt = get_font(font_sz, bold=True).render("TNT", True, (186, 26, 20))
        surf.blit(txt, txt.get_rect(center=badge_rect.center))

    pygame.draw.rect(surf, (*border, 255), rect, 2, border_radius=3)

    if damage_tier >= 1:
        crack_col = cfg["crack_color"]
        rng = random.Random(w * 101 + h * 53 + damage_tier * 13)
        num_cracks = 2 if damage_tier == 1 else 5
        for _ in range(num_cracks):
            cx = rng.uniform(w * 0.18, w * 0.82)
            cy = rng.uniform(h * 0.18, h * 0.82)
            pts = [(cx, cy)]
            ang = rng.uniform(0.0, math.tau)
            segs = 3 if damage_tier == 1 else 5
            step_len = max(6.0, min(w, h) * 0.32)
            for _ in range(segs):
                ang += rng.uniform(-0.85, 0.85)
                cx = max(2.0, min(w - 3.0, cx + math.cos(ang) * step_len))
                cy = max(2.0, min(h - 3.0, cy + math.sin(ang) * step_len))
                pts.append((cx, cy))
            if len(pts) >= 2:
                pygame.draw.lines(surf, crack_col, False, pts, 2 if damage_tier == 2 else 1)
                if damage_tier == 2 and len(pts) >= 3:
                    bx, by = pts[1]
                    ba = ang + rng.choice([-1.1, 1.1])
                    bx2 = max(2.0, min(w - 3.0, bx + math.cos(ba) * step_len * 0.85))
                    by2 = max(2.0, min(h - 3.0, by + math.sin(ba) * step_len * 0.85))
                    pygame.draw.line(surf, crack_col, (bx, by), (bx2, by2), 1)

    surf = fast_convert_alpha(surf)
    _BLOCK_SPRITE_CACHE[key] = surf
    return surf


def _draw_soap_bubble(surface: pygame.Surface, sx: float, sy: float, radius: float, phase: float) -> None:
    """Draw a shimmering translucent pink soap bubble around a lifted block or pig."""
    r = max(14, int(radius + math.sin(phase * 6.0) * 2.0))
    sz = r * 2 + 8
    b_surf = pygame.Surface((sz, sz), pygame.SRCALPHA)
    c = sz // 2
    pygame.draw.circle(b_surf, (255, 148, 212, 62), (c, c), r)
    pygame.draw.circle(b_surf, (255, 194, 234, 185), (c, c), r, 2)
    pygame.draw.arc(b_surf, (176, 240, 255, 175), (c - r + 4, c - r + 4, (r - 4) * 2, (r - 4) * 2), 0.3, 1.4, 2)
    pygame.draw.ellipse(b_surf, (255, 255, 255, 215), (c - int(r * 0.52), c - int(r * 0.62), max(6, int(r * 0.42)), max(4, int(r * 0.24))))
    surface.blit(b_surf, (int(sx - c), int(sy - c)))


class Block:
    """Destructible rigid-body castle block (glass, wood, stone, or explosive TNT)."""

    def __init__(
        self,
        space: pymunk.Space,
        x: float,
        y: float,
        width: float,
        height: float,
        material: str = "wood",
        angle: float = 0.0,
        durability_scale: float = 1.0,
        wall_design_id: int = 0,
    ) -> None:
        self.space = space
        self.width = float(width)
        self.height = float(height)
        self.material = material
        self.wall_design_id = int(wall_design_id) if material != "tnt" else 0
        self.cfg = MATERIALS[material]
        self.alive = True
        self.hit_flash = 0.0
        self.detonated = False
        self.bubble_timer = 0.0
        self.bubble_phase = random.uniform(0.0, math.tau)
        self.water_bubble_drop_armed = False
        self.acid_timer = 0.0
        self.anti_grav_timer = 0.0
        self.level_damage_boost = 1.0
        self.armor_shattered = False
        self.cryo_brittle = False
        self.is_shield_pylon = False

        area = self.width * self.height
        mass = max(0.35, area * self.cfg["density"])
        moment = pymunk.moment_for_box(mass, (self.width, self.height))

        self.body = pymunk.Body(mass, moment)
        self.body.position = (x, y)
        self.body.angle = angle

        self.shape = pymunk.Poly.create_box(self.body, (self.width, self.height), radius=0.0)
        self.shape.friction = self.cfg["friction"]
        self.shape.elasticity = self.cfg["elasticity"]
        self.shape.collision_type = COLLISION_BLOCK
        self.shape.entity = self  # type: ignore[attr-defined]

        space.add(self.body, self.shape)

        if material == "tnt":
            self.max_hp = float(self.cfg["hp"])
        else:
            size_factor = max(0.72, min(1.45, math.sqrt(area / 2200.0)))
            self.max_hp = float(self.cfg["hp"]) * size_factor * max(1.0, durability_scale)
        self.hp = self.max_hp
        self.score_value = int(self.cfg["score"])

    @property
    def damage_tier(self) -> int:
        ratio = self.hp / max(1.0, self.max_hp)
        if ratio <= 0.38:
            return 2
        if ratio <= 0.72:
            return 1
        return 0

    def convert_to_glass(self) -> bool:
        """Freeze a wood or stone block into fragile glass/ice (Cyan Cryo ability)."""
        if not self.alive or self.material in ("glass", "tnt"):
            return False
        self.material = "glass"
        self.wall_design_id = 0
        self.cfg = MATERIALS["glass"]
        self.shape.friction = self.cfg["friction"]
        area = self.width * self.height
        size_factor = max(0.72, min(1.45, math.sqrt(area / 2200.0)))
        self.max_hp = float(self.cfg["hp"]) * size_factor
        self.hp = min(self.hp, self.max_hp)
        self.hit_flash = 0.22
        return True

    def apply_bubble(self, duration: float = 1.9) -> None:
        if self.alive:
            self.bubble_timer = max(self.bubble_timer, duration)

    def apply_acid(self, duration: float = 2.6) -> None:
        if self.alive:
            self.acid_timer = max(self.acid_timer, duration)

    def apply_anti_gravity(self, duration: float = 1.6) -> None:
        if self.alive:
            self.anti_grav_timer = max(self.anti_grav_timer, duration)

    def take_damage(self, amount: float) -> bool:
        if not self.alive or amount <= 0.0:
            return False
        debuff_mult = 1.0
        if self.armor_shattered:
            debuff_mult *= 1.45
        if self.cryo_brittle:
            debuff_mult *= 1.35
        self.hp -= amount * self.cfg["damage_scale"] * self.level_damage_boost * debuff_mult
        self.hit_flash = 0.11
        if self.hp <= 0.0:
            self.hp = 0.0
            return True
        return False

    def remove_from_space(self) -> None:
        if self.alive:
            self.alive = False
            if self.shape in self.space.shapes:
                self.space.remove(self.shape)
            if self.body in self.space.bodies:
                self.space.remove(self.body)

    def step_physics_effects(self, dt: float) -> bool:
        """Run per-substep bubble buoyancy and acid corrosion; returns True if block dissolved."""
        if not self.alive:
            return False
        if self.bubble_timer > 0.0:
            self.bubble_timer = max(0.0, self.bubble_timer - dt)
            self.bubble_phase += dt * 3.0
            # Gentle upward buoyancy lift in WORLD space
            lift_ay = -GRAVITY * 1.24 - self.body.velocity.y * 1.8
            wobble_ax = math.sin(self.bubble_phase * 2.2) * 140.0 - self.body.velocity.x * 1.2
            self.body.apply_force_at_world_point(
                (wobble_ax * self.body.mass, lift_ay * self.body.mass),
                self.body.position,
            )
        if self.anti_grav_timer > 0.0:
            self.anti_grav_timer = max(0.0, self.anti_grav_timer - dt)
            self.body.apply_force_at_world_point((0.0, -GRAVITY * 1.95 * self.body.mass), self.body.position)
        if self.acid_timer > 0.0:
            self.acid_timer = max(0.0, self.acid_timer - dt)
            if self.take_damage(34.0 * dt):
                return True
        return False

    def update(self, dt: float) -> None:
        if self.hit_flash > 0.0:
            self.hit_flash = max(0.0, self.hit_flash - dt)

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if not self.alive:
            return
        pos = self.body.position
        sx = pos.x - cam_x
        sy = pos.y
        pad = max(self.width, self.height) + 24
        if sx < -pad or sx > SCREEN_WIDTH + pad:
            return

        base_surf = _build_block_surface(
            self.material,
            int(round(self.width)),
            int(round(self.height)),
            self.damage_tier,
            wall_design_id=self.wall_design_id,
        )
        angle_deg = -math.degrees(self.body.angle)
        img = base_surf if abs(angle_deg) < 0.25 else pygame.transform.rotate(base_surf, angle_deg)

        if self.anti_grav_timer > 0.0:
            ag_img = img.copy()
            ag_img.fill((48, 12, 68, 0), special_flags=pygame.BLEND_RGBA_ADD)
            img = ag_img
        if self.acid_timer > 0.0:
            acid_img = img.copy()
            acid_img.fill((12, 58, 12, 0), special_flags=pygame.BLEND_RGBA_ADD)
            img = acid_img
        if self.armor_shattered:
            sh_img = img.copy()
            sh_img.fill((58, 26, 6, 0), special_flags=pygame.BLEND_RGBA_ADD)
            img = sh_img
        if self.cryo_brittle:
            cr_img = img.copy()
            cr_img.fill((16, 48, 72, 0), special_flags=pygame.BLEND_RGBA_ADD)
            img = cr_img
        if self.hit_flash > 0.0:
            flash_img = img.copy()
            flash_img.fill((65, 65, 65, 0), special_flags=pygame.BLEND_RGBA_ADD)
            img = flash_img

        rect = img.get_rect(center=(int(round(sx)), int(round(sy))))
        surface.blit(img, rect)

        if self.is_shield_pylon:
            icx, icy = int(round(sx)), int(round(sy))
            pygame.draw.rect(surface, (108, 248, 242), rect.inflate(4, 4), 2, border_radius=4)
            pygame.draw.polygon(surface, (186, 98, 255), [(icx, icy - 10), (icx + 8, icy), (icx, icy + 10), (icx - 8, icy)])
            pygame.draw.polygon(surface, WHITE, [(icx, icy - 6), (icx + 4, icy), (icx, icy + 6), (icx - 4, icy)])

        if self.bubble_timer > 0.0:
            b_rad = math.hypot(self.width, self.height) * 0.56
            _draw_soap_bubble(surface, sx, sy, b_rad, self.bubble_phase)


_PIG_ART_CACHE: dict[tuple, pygame.Surface] = {}
_PIG_ART_CACHE_MAX = 360


def draw_pig_artwork(
    surface: pygame.Surface,
    tier: str,
    cx: float,
    cy: float,
    radius: float,
    angle_rad: float = 0.0,
    damage_stage: int = 0,
    is_blinking: bool = False,
    panic: bool = False,
    look_offset: tuple[float, float] = (0.0, 0.0),
    anim_phase: float = 0.0,
    hit_flash: float = 0.0,
    frost_tint: float = 0.0,
    knocked_out: bool = False,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
) -> None:
    """Enhanced multi-shaded procedural pig renderer for Minion, Helmet, Knight, King & Emperor tiers (sprite-cached!)."""
    r = max(10, int(round(radius)))
    lx_q = int(round(look_offset[0] * 3.0))
    ly_q = int(round(look_offset[1] * 3.0))
    anim_q = (int(anim_phase * 10.0) % 24) if (panic or damage_stage >= 2) else 0
    flash_b = hit_flash > 0.03
    frost_b = frost_tint > 0.0
    pk = (tier, r, damage_stage, bool(is_blinking), bool(panic), lx_q, ly_q, anim_q, bool(knocked_out), frost_b, flash_b)

    pig_surf = _PIG_ART_CACHE.get(pk)
    if pig_surf is None:
        q_look = (lx_q / 3.0, ly_q / 3.0)
        q_anim = anim_q * 0.1
        # 1.5x supersampled HD anti-aliasing for silky-smooth pig outlines (cached -> 0 extra FPS cost!)
        r_hi = int(round(r * 1.5))
        raw_hi = _render_pig_base_surface(
            tier,
            r_hi,
            damage_stage,
            is_blinking,
            panic,
            q_look,
            q_anim,
            0.75 if flash_b else 0.0,
            1.0 if frost_b else 0.0,
            knocked_out,
        )
        tgt_sz = max(18, int(round(raw_hi.get_width() * (r / float(r_hi)))))
        pig_surf = fast_convert_alpha(pygame.transform.smoothscale(raw_hi, (tgt_sz, tgt_sz)))
        if len(_PIG_ART_CACHE) >= _PIG_ART_CACHE_MAX:
            for old_k in list(_PIG_ART_CACHE.keys())[: _PIG_ART_CACHE_MAX // 4]:
                _PIG_ART_CACHE.pop(old_k, None)
        _PIG_ART_CACHE[pk] = pig_surf

    img = pig_surf
    if abs(scale_x - 1.0) > 0.02 or abs(scale_y - 1.0) > 0.02:
        nw = max(4, int(round(img.get_width() * scale_x)))
        nh = max(4, int(round(img.get_height() * scale_y)))
        img = pygame.transform.smoothscale(img, (nw, nh))
    angle_deg = -math.degrees(angle_rad)
    if abs(angle_deg) >= 0.3:
        img = pygame.transform.rotate(img, angle_deg)
    surface.blit(img, img.get_rect(center=(int(round(cx)), int(round(cy)))))


def _render_pig_base_surface(
    tier: str,
    r: int,
    damage_stage: int,
    is_blinking: bool,
    panic: bool,
    look_offset: tuple[float, float],
    anim_phase: float,
    hit_flash: float,
    frost_tint: float,
    knocked_out: bool,
) -> pygame.Surface:
    """Render sinister, battle-scarred EVIL war-boar pigs (Goblin Boar, Iron Raider, Dread Executioner, Tyrant Warlord & Abyssal Overlord!)."""
    cfg = PIG_TYPES.get(tier, PIG_TYPES["minion"])
    canvas_sz = int(r * 4.4) + 18
    mid = canvas_sz // 2
    pig_surf = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)

    body_col = cfg["body_color"]
    shade_col = cfg["body_shade"]
    snout_col = cfg["snout_color"]
    outline = cfg["outline"]
    deep_shade = (max(0, shade_col[0] - 22), max(0, shade_col[1] - 28), max(0, shade_col[2] - 14))
    rim_hi = (min(255, body_col[0] + 44), min(255, body_col[1] + 38), min(255, body_col[2] + 34))

    # 0. Subtle sinister crimson-violet dark aura behind Tyrant King & Abyssal Emperor!
    if tier == "emperor" and not knocked_out:
        pygame.draw.circle(pig_surf, (152, 22, 62, 68), (mid, mid), int(r * 1.38))
        pygame.draw.circle(pig_surf, (238, 36, 72, 118), (mid, mid), int(r * 1.18), 2)
    elif tier == "king" and not knocked_out:
        pygame.draw.circle(pig_surf, (196, 36, 36, 52), (mid, mid), int(r * 1.24))

    # 1. Pointed, battle-notched evil goblin-boar ears (NO cute round ears!)
    ear_wig = int(math.sin(anim_phase * 14.0) * 2) if panic else 0
    for side in (-1, 1):
        e_pts = [
            (mid + int(side * r * 0.56), mid - int(r * 0.48)),
            (mid + int(side * r * 1.04), mid - int(r * 0.90) + ear_wig * side),
            (mid + int(side * r * 0.92), mid - int(r * 0.54) + ear_wig * side),
            (mid + int(side * r * 0.84), mid - int(r * 0.34)),
        ]
        pygame.draw.polygon(pig_surf, shade_col, e_pts)
        pygame.draw.polygon(pig_surf, body_col, [e_pts[0], (mid + int(side * r * 0.94), mid - int(r * 0.80) + ear_wig * side), (mid + int(side * r * 0.80), mid - int(r * 0.44))])
        pygame.draw.polygon(pig_surf, outline, e_pts, 2)
        if tier in ("knight", "king", "emperor"):
            # Dark iron war-earring piercing
            pygame.draw.circle(pig_surf, (168, 178, 196), (mid + int(side * r * 0.92), mid - int(r * 0.62)), max(2, r // 9), 1)

    # 2. Brutal shadowed 3D war-boar head (NO rosy cheeks, NO cute freckles!)
    pygame.draw.circle(pig_surf, deep_shade, (mid, mid), r)
    pygame.draw.circle(pig_surf, shade_col, (mid - 1, mid - 1), int(r * 0.95))
    pygame.draw.circle(pig_surf, body_col, (mid - int(r * 0.06), mid - int(r * 0.08)), int(r * 0.88))
    # Harsh cold top-rim edge light instead of glossy pastel bubble
    pygame.draw.arc(pig_surf, rim_hi, (mid - r + 3, mid - r + 3, (r - 3) * 2, (r - 3) * 2), 0.5, 2.3, 2)
    pygame.draw.circle(pig_surf, outline, (mid, mid), r, 2)

    # 3. Battle scars, war-paint stripes & dark wounds (NO cute band-aids!)
    if tier in ("helmet", "knight", "king", "emperor"):
        # Jagged battle scar across cheek/eye
        sc_col = (146, 22, 34) if tier in ("king", "emperor") else (42, 62, 26)
        pygame.draw.line(pig_surf, sc_col, (mid - int(r * 0.56), mid - int(r * 0.36)), (mid - int(r * 0.28), mid + int(r * 0.32)), max(2, r // 11))
    if damage_stage >= 1:
        # Jagged crimson-black battle gash across forehead/cheek
        pygame.draw.line(pig_surf, (158, 18, 32), (mid + int(r * 0.24), mid - int(r * 0.46)), (mid + int(r * 0.62), mid - int(r * 0.14)), max(2, r // 10))
        pygame.draw.circle(pig_surf, (92, 24, 54, 185), (mid + int(r * 0.44), mid - int(r * 0.06)), max(4, int(r * 0.24)))
    if damage_stage >= 2:
        pygame.draw.circle(pig_surf, (78, 16, 48, 205), (mid - int(r * 0.44), mid + int(r * 0.16)), max(4, int(r * 0.24)))
        pygame.draw.line(pig_surf, (176, 20, 36), (mid - int(r * 0.52), mid + int(r * 0.04)), (mid - int(r * 0.28), mid + int(r * 0.34)), 2)

    # 4. Sunken evil eyes with glowing amber/crimson sclera & vertical demon slit pupils!
    eye_r = max(4, int(r * 0.25))
    eye_y = mid - int(r * 0.09)
    lx, ly = look_offset
    if tier == "emperor":
        sclera_col = (255, 36, 62)
    elif tier == "king":
        sclera_col = (255, 112, 32)
    elif tier == "knight":
        sclera_col = (255, 58, 42)
    else:
        sclera_col = (255, 214, 58)

    for side in (-1, 1):
        ex = mid + int(side * r * 0.44)
        if knocked_out:
            pygame.draw.circle(pig_surf, (224, 220, 210), (ex, eye_y), eye_r + 1)
            pygame.draw.circle(pig_surf, outline, (ex, eye_y), eye_r + 1, 1)
            d_x = max(3, eye_r - 1)
            pygame.draw.line(pig_surf, (18, 12, 18), (ex - d_x, eye_y - d_x), (ex + d_x, eye_y + d_x), 3)
            pygame.draw.line(pig_surf, (18, 12, 18), (ex - d_x, eye_y + d_x), (ex + d_x, eye_y - d_x), 3)
        elif damage_stage >= 2 and side == 1:
            pygame.draw.circle(pig_surf, (68, 24, 48), (ex, eye_y), eye_r + 1)
            pygame.draw.line(pig_surf, (18, 10, 18), (ex - eye_r + 1, eye_y - 3), (ex + eye_r - 1, eye_y + 3), 2)
            pygame.draw.line(pig_surf, (18, 10, 18), (ex - eye_r + 1, eye_y + 3), (ex + eye_r - 1, eye_y - 3), 2)
        elif is_blinking and not panic:
            pygame.draw.line(pig_surf, (14, 18, 12), (ex - eye_r, eye_y), (ex + eye_r, eye_y), 2)
        else:
            # Deep sunken dark eye socket + sinister glowing eye + sharp vertical slit pupil!
            pygame.draw.circle(pig_surf, (14, 10, 16), (ex, eye_y), eye_r + 2)
            pygame.draw.circle(pig_surf, sclera_col, (ex, eye_y), eye_r)
            px = int(ex + lx * (eye_r * 0.32))
            py = int(eye_y + ly * (eye_r * 0.32))
            slit_w = max(2, int(eye_r * 0.32))
            slit_h = max(4, int(eye_r * 1.45))
            pygame.draw.ellipse(pig_surf, (14, 4, 10), (px - slit_w // 2, py - slit_h // 2, slit_w, slit_h))
            pygame.draw.circle(pig_surf, WHITE, (px - 1, py - max(1, eye_r // 3)), 1)

        # Deep angry V-furrowed evil brow ridge on ALL tiers!
        brow_poly = [
            (mid + int(side * r * 0.72), eye_y - eye_r - 3),
            (mid + int(side * r * 0.14), eye_y - 1),
            (mid + int(side * r * 0.18), eye_y - 6),
            (mid + int(side * r * 0.70), eye_y - eye_r - 8),
        ]
        pygame.draw.polygon(pig_surf, (16, 22, 12), brow_poly)

    # 5. Brutal dark war-boar snout with flared nostrils
    snout_w = int(r * 0.72)
    snout_h = int(r * 0.48)
    snout_rect = pygame.Rect(mid - snout_w // 2, mid - snout_h // 2 + int(r * 0.10), snout_w, snout_h)
    pygame.draw.ellipse(pig_surf, deep_shade, snout_rect.move(0, 3))
    pygame.draw.ellipse(pig_surf, snout_col, snout_rect)
    pygame.draw.ellipse(pig_surf, outline, snout_rect, 2)
    ny = snout_rect.centery
    pygame.draw.ellipse(pig_surf, (14, 20, 10), (mid - int(snout_w * 0.32), ny - 3, max(3, int(snout_w * 0.22)), max(4, int(snout_h * 0.50))))
    pygame.draw.ellipse(pig_surf, (14, 20, 10), (mid + int(snout_w * 0.10), ny - 3, max(3, int(snout_w * 0.22)), max(4, int(snout_h * 0.48))))

    # 6. Snarling fanged mouth + protruding curved boar tusks on EVERY tier! (NO fancy curly mustache!)
    mouth_y = mid + int(r * 0.52)
    if knocked_out:
        pygame.draw.ellipse(pig_surf, (58, 12, 20), (mid - 7, mouth_y - 4, 14, 10))
        pygame.draw.ellipse(pig_surf, (164, 48, 66), (mid - 3, mouth_y + 1, 7, 7))
        pygame.draw.ellipse(pig_surf, outline, (mid - 7, mouth_y - 4, 14, 10), 1)
    else:
        mw = int(r * (0.48 if panic or damage_stage >= 1 else 0.42))
        mh = max(5, int(r * (0.24 if panic or damage_stage >= 1 else 0.16)))
        m_poly = [
            (mid - mw, mouth_y + 2),
            (mid - int(mw * 0.5), mouth_y - mh // 2),
            (mid + int(mw * 0.5), mouth_y - mh // 2),
            (mid + mw, mouth_y + 2),
            (mid + int(mw * 0.6), mouth_y + mh),
            (mid - int(mw * 0.6), mouth_y + mh),
        ]
        pygame.draw.polygon(pig_surf, (34, 8, 14), m_poly)
        pygame.draw.polygon(pig_surf, outline, m_poly, 1)
        # Razor jagged fangs
        for fi in (-1, 0, 1):
            fx = mid + int(fi * mw * 0.42)
            pygame.draw.polygon(pig_surf, (238, 232, 212), [(fx - 2, mouth_y - mh // 2), (fx + 2, mouth_y - mh // 2), (fx, mouth_y + 2)])
        # Twin upward-curving evil boar tusks!
        t_h = int(r * (0.36 if tier in ("king", "emperor") else 0.26))
        for side in (-1, 1):
            tusk = [
                (mid + int(side * r * 0.24), mouth_y + 3),
                (mid + int(side * r * 0.48), mouth_y - t_h),
                (mid + int(side * r * 0.38), mouth_y + 4),
            ]
            pygame.draw.polygon(pig_surf, (242, 236, 214), tusk)
            pygame.draw.polygon(pig_surf, outline, tusk, 1)

    # 7. BRUTAL EVIL TIER WAR-GEAR (Spiked Iron, Horned Dread-Helm, Jagged Obsidian War-Crowns — NO fancy velvet!)
    if tier == "helmet":
        # Spiked dark iron raider war-helm with nasal guard & battle gouges!
        h_col = cfg["helmet_color"]
        h_light = cfg["helmet_light"]
        h_dark = cfg["helmet_dark"]
        dome_rect = pygame.Rect(mid - r - 3, mid - r - 6, (r + 3) * 2, int(r * 1.46))
        h_surf = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
        pygame.draw.ellipse(h_surf, h_dark, dome_rect)
        pygame.draw.ellipse(h_surf, h_col, dome_rect.inflate(-3, -3))
        pygame.draw.ellipse(h_surf, h_light, (mid - int(r * 0.68), mid - r - 2, int(r * 0.72), int(r * 0.30)))
        brow_cut = mid - int(r * 0.24)
        h_surf.fill((0, 0, 0, 0), (0, brow_cut, canvas_sz, canvas_sz - brow_cut))
        pygame.draw.rect(h_surf, h_dark, (mid - r - 5, brow_cut - 6, (r + 5) * 2, 9), border_radius=2)
        # Nasal iron guard bar + crimson war-stripe
        pygame.draw.rect(h_surf, h_col, (mid - 3, brow_cut - 5, 6, int(r * 0.36)))
        pygame.draw.rect(h_surf, h_dark, (mid - 3, brow_cut - 5, 6, int(r * 0.36)), 1)
        pygame.draw.line(h_surf, (186, 24, 38), (mid, mid - r - 3), (mid, brow_cut - 6), 3)
        for rx_o in (-int(r * 0.65), int(r * 0.65)):
            pygame.draw.circle(h_surf, (186, 196, 212), (mid + rx_o, brow_cut - 2), 2)
        pig_surf.blit(h_surf, (0, 0))
        # Sharp iron top spike!
        sp = [(mid, mid - r - int(r * 0.56)), (mid - 5, mid - r - 2), (mid + 5, mid - r - 2)]
        pygame.draw.polygon(pig_surf, (192, 202, 218), sp)
        pygame.draw.polygon(pig_surf, (18, 22, 30), sp, 2)

    elif tier == "knight":
        # Blackened Executioner Dread-Helm with TWIN CURVED HORNS & spiked jaw cheek-plates!
        h_col = cfg["helmet_color"]
        h_light = cfg["helmet_light"]
        h_dark = cfg["helmet_dark"]
        # Twin wicked iron horns sweeping upward from helm temples!
        for side in (-1, 1):
            horn = [
                (mid + side * int(r * 0.52), mid - r + 2),
                (mid + side * int(r * 1.12), mid - r - int(r * 0.16)),
                (mid + side * int(r * 1.18), mid - r - int(r * 0.72)),
                (mid + side * int(r * 0.84), mid - r - int(r * 0.24)),
                (mid + side * int(r * 0.38), mid - r - 4),
            ]
            pygame.draw.polygon(pig_surf, (216, 206, 188), horn)
            pygame.draw.polygon(pig_surf, (22, 14, 18), horn, 2)
        dome_rect = pygame.Rect(mid - r - 3, mid - r - 6, (r + 3) * 2, int(r * 1.46))
        h_surf = pygame.Surface((canvas_sz, canvas_sz), pygame.SRCALPHA)
        pygame.draw.ellipse(h_surf, h_dark, dome_rect)
        pygame.draw.ellipse(h_surf, h_col, dome_rect.inflate(-3, -3))
        pygame.draw.ellipse(h_surf, h_light, (mid - int(r * 0.60), mid - r - 2, int(r * 0.72), int(r * 0.28)))
        brow_cut = mid - int(r * 0.22)
        h_surf.fill((0, 0, 0, 0), (0, brow_cut, canvas_sz, canvas_sz - brow_cut))
        pygame.draw.rect(h_surf, (18, 20, 28), (mid - r - 5, brow_cut - 6, (r + 5) * 2, 9), border_radius=2)
        pygame.draw.rect(h_surf, (206, 26, 44), (mid - 2, mid - r - 5, 4, brow_cut - (mid - r - 5) + 4))
        # Jagged armored cheek-blades
        for side in (-1, 1):
            chk = [(mid + side * (r + 2), brow_cut), (mid + side * (r - 5), brow_cut), (mid + side * (r - 7), mid + int(r * 0.62)), (mid + side * (r + 3), mid + int(r * 0.44))]
            pygame.draw.polygon(h_surf, h_dark, chk)
            pygame.draw.polygon(h_surf, h_light, chk, 1)
        pig_surf.blit(h_surf, (0, 0))

    elif tier in ("king", "emperor"):
        # BRUTAL BLACKENED-IRON & BLOOD-RUBY SPIKED WAR-CROWN + HORNED GORGET (NO cute velvet/pearls!)
        is_emp = tier == "emperor"
        tilt = 0.14 if damage_stage >= 1 else 0.0
        crown_base_y = mid - r + 4
        cw = int(r * (1.48 if is_emp else 1.34))
        ch = int(r * (1.06 if is_emp else 0.86))

        if is_emp:
            # Twin dark demonic horns jutting behind the Obsidian War-Crown + spiked obsidian collar!
            for side in (-1, 1):
                eh = [
                    (mid + side * int(r * 0.46), crown_base_y),
                    (mid + side * int(r * 1.18), crown_base_y - int(r * 0.24)),
                    (mid + side * int(r * 1.24), crown_base_y - int(r * 0.96)),
                    (mid + side * int(r * 0.84), crown_base_y - int(r * 0.36)),
                    (mid + side * int(r * 0.32), crown_base_y - 4),
                ]
                pygame.draw.polygon(pig_surf, (26, 12, 24), eh)
                pygame.draw.polygon(pig_surf, (238, 34, 62), eh, 2)
            # Spiked obsidian-crimson battle gorget below chin
            pygame.draw.arc(pig_surf, (28, 16, 36), (mid - r - 2, mid + int(r * 0.16), (r + 2) * 2, int(r * 0.96)), math.pi + 0.18, math.tau - 0.18, 6)
            pygame.draw.arc(pig_surf, (226, 34, 58), (mid - r - 2, mid + int(r * 0.16), (r + 2) * 2, int(r * 0.96)), math.pi + 0.22, math.tau - 0.22, 2)

        pts = [
            (mid - cw // 2, crown_base_y),
            (mid - int(cw * 0.62), crown_base_y - ch),
            (mid - int(cw * 0.34), crown_base_y - int(ch * 0.36)),
            (mid - int(cw * 0.22), crown_base_y - int(ch * 0.92)),
            (mid - int(cw * 0.08), crown_base_y - int(ch * 0.44)),
            (mid, crown_base_y - int(ch * 1.28)),
            (mid + int(cw * 0.08), crown_base_y - int(ch * 0.44)),
            (mid + int(cw * 0.22), crown_base_y - int(ch * 0.92)),
            (mid + int(cw * 0.34), crown_base_y - int(ch * 0.36)),
            (mid + int(cw * 0.62), crown_base_y - ch),
            (mid + cw // 2, crown_base_y),
        ]
        if tilt != 0.0:
            ca, sa = math.cos(tilt), math.sin(tilt)
            pts = [(mid + (px - mid) * ca - (py - crown_base_y) * sa, crown_base_y + (px - mid) * sa + (py - crown_base_y) * ca) for px, py in pts]
        crown_fill = (32, 24, 42) if is_emp else (54, 48, 56)
        crown_rim = (242, 42, 68) if is_emp else (216, 158, 42)
        pygame.draw.polygon(pig_surf, crown_fill, pts)
        pygame.draw.polygon(pig_surf, crown_rim, pts, 2)
        # Blood-crimson glowing core gem set in blackened iron
        gem_r = 5 if is_emp else 4
        pygame.draw.polygon(
            pig_surf,
            (255, 32, 56),
            [(mid, crown_base_y - int(ch * 0.46) - gem_r), (mid + gem_r, crown_base_y - int(ch * 0.46)), (mid, crown_base_y - int(ch * 0.46) + gem_r), (mid - gem_r, crown_base_y - int(ch * 0.46))],
        )
        pygame.draw.circle(pig_surf, (255, 224, 186), (mid, crown_base_y - int(ch * 0.46)), 1)

    if frost_tint > 0.0:
        pig_surf.fill((0, 48, 86, 0), special_flags=pygame.BLEND_RGBA_ADD)
    if hit_flash > 0.0:
        flash_v = min(135, int(75 + hit_flash * 220))
        pig_surf.fill((flash_v, flash_v, flash_v, 0), special_flags=pygame.BLEND_RGBA_ADD)

    return pig_surf


class DyingPigEffect:
    """2-stage cartoon pig death animation: knock-out X-eyes swell & wobble -> BIG comic POP!"""

    def __init__(
        self,
        x: float,
        y: float,
        radius: float,
        tier: str,
        score_value: int,
        angle: float = 0.0,
        vx: float = 0.0,
        vy: float = 0.0,
        duration: float = 0.24,
        boss_design_id: int = 0,
    ) -> None:
        self.x = float(x)
        self.y = float(y)
        self.radius = float(radius)
        self.tier = tier
        self.boss_design_id = int(boss_design_id)
        self.score_value = int(score_value)
        self.angle = float(angle)
        self.vx = float(vx) * 0.22
        self.vy = min(40.0, float(vy) * 0.22 - 45.0)
        self.elapsed = 0.0
        self.duration = max(0.12, float(duration))
        self.alive = True

    def update(self, dt: float) -> bool:
        """Advance Stage 1 knock-out swell; returns True on the exact frame it should POP!"""
        if not self.alive:
            return False
        self.elapsed += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += 7.5 * dt
        if self.elapsed >= self.duration:
            self.alive = False
            return True
        return False

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if not self.alive:
            return
        sx = self.x - cam_x
        sy = self.y
        if sx < -120 or sx > SCREEN_WIDTH + 120:
            return
        t = min(1.0, self.elapsed / self.duration)
        swell = 1.0 + 0.44 * (t ** 1.3)
        wobble = math.sin(t * 26.0) * 0.14
        sc_x = swell * (1.0 + wobble)
        sc_y = swell * (1.0 - wobble)
        if self.tier in ("boss", "miniboss"):
            draw_boss_pig_artwork(
                surface,
                sx,
                sy,
                self.radius * swell,
                boss_design_id=self.boss_design_id,
                is_miniboss=(self.tier == "miniboss"),
                angle_rad=self.angle,
                damage_stage=2,
                panic=True,
                anim_phase=self.elapsed * 14.0,
                hit_flash=0.35 * t,
                knocked_out=True,
            )
            return
        draw_pig_artwork(
            surface,
            self.tier,
            sx,
            sy,
            self.radius,
            angle_rad=self.angle,
            damage_stage=2,
            panic=True,
            anim_phase=self.elapsed * 14.0,
            hit_flash=0.28 * t,
            knocked_out=True,
            scale_x=sc_x,
            scale_y=sc_y,
        )


class TimeVanishEffect:
    """Ethereal time-erasure animation: entity glows cyan-gold, spirals inward, shrinks & vanishes into hourglass sand!"""

    def __init__(
        self,
        kind: str,  # "pig" or "chronos"
        x: float,
        y: float,
        radius: float,
        tier: str = "minion",
        score_value: int = 0,
        angle: float = 0.0,
        duration: float = 0.42,
    ) -> None:
        self.kind = kind
        self.x = float(x)
        self.y = float(y)
        self.radius = float(radius)
        self.tier = tier
        self.score_value = int(score_value)
        self.angle = float(angle)
        self.elapsed = 0.0
        self.duration = max(0.18, float(duration))
        self.alive = True

    def update(self, dt: float) -> bool:
        """Advance temporal vanish spiral; returns True on the exact frame it dissolves completely."""
        if not self.alive:
            return False
        self.elapsed += dt
        self.angle += (12.0 + 18.0 * (self.elapsed / self.duration)) * dt
        self.y -= 28.0 * dt
        if self.elapsed >= self.duration:
            self.alive = False
            return True
        return False

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if not self.alive:
            return
        sx = int(round(self.x - cam_x))
        sy = int(round(self.y))
        if sx < -140 or sx > SCREEN_WIDTH + 140:
            return

        t = min(1.0, self.elapsed / self.duration)
        scale = max(0.06, (1.0 - t) ** 1.45)
        alpha = int(255 * max(0.0, (1.0 - t) ** 0.72))

        # 1. Collapsing cyan-gold temporal clock ring sucking inward around the vanishing entity
        ring_r = max(4, int(self.radius * 2.35 * (1.0 - t * 0.82)))
        rsz = ring_r * 2 + 16
        rsurf = pygame.Surface((rsz, rsz), pygame.SRCALPHA)
        rc = rsz // 2
        pygame.draw.circle(rsurf, (64, 242, 236, int(72 * (1.0 - t))), (rc, rc), ring_r)
        pygame.draw.circle(rsurf, (255, 226, 96, int(225 * (1.0 - t * 0.4))), (rc, rc), ring_r, 3)
        pygame.draw.circle(rsurf, (158, 255, 250, int(210 * (1.0 - t * 0.4))), (rc, rc), max(2, int(ring_r * 0.65)), 2)
        # Mini collapsing clock hands
        a1 = -t * 18.0
        a2 = t * 28.0
        pygame.draw.line(rsurf, (255, 255, 255, alpha), (rc, rc), (rc + int(math.cos(a1) * ring_r * 0.72), rc + int(math.sin(a1) * ring_r * 0.72)), 2)
        pygame.draw.line(rsurf, (255, 224, 96, alpha), (rc, rc), (rc + int(math.cos(a2) * ring_r * 0.50), rc + int(math.sin(a2) * ring_r * 0.50)), 2)
        surface.blit(rsurf, (sx - rc, sy - rc))

        # 2. Shrinking, spiraling translucent entity dissolving into cyan-gold light
        if alpha > 8:
            box = int(self.radius * 4.6) + 20
            tmp = pygame.Surface((box, box), pygame.SRCALPHA)
            mid = box // 2
            if self.kind == "pig":
                draw_pig_artwork(
                    tmp,
                    self.tier,
                    mid,
                    mid,
                    self.radius,
                    angle_rad=self.angle,
                    damage_stage=1,
                    panic=True,
                    anim_phase=self.elapsed * 16.0,
                    hit_flash=0.35 * t,
                    frost_tint=1.0,
                )
            else:
                from birds import draw_bird_artwork

                draw_bird_artwork(
                    tmp,
                    "chronos",
                    mid,
                    mid,
                    self.radius,
                    angle_rad=self.angle,
                    state={"war_cry": True, "anim_t": self.elapsed * 12.0},
                )
            nw = max(2, int(round(box * scale)))
            nh = max(2, int(round(box * scale)))
            scaled = pygame.transform.smoothscale(tmp, (nw, nh))
            scaled.set_alpha(alpha)
            surface.blit(scaled, scaled.get_rect(center=(sx, sy)))

        # 3. Pinpoint temporal star flare right as the entity disappears!
        if t > 0.62:
            flare_t = (t - 0.62) / 0.38
            star_r = int(self.radius * (1.35 * math.sin(flare_t * math.pi)))
            if star_r > 2:
                pygame.draw.line(surface, WHITE, (sx - star_r, sy), (sx + star_r, sy), 3)
                pygame.draw.line(surface, WHITE, (sx, sy - star_r), (sx, sy + star_r), 3)
                pygame.draw.circle(surface, (158, 255, 250), (sx, sy), max(2, star_r // 3))


class Pig:
    """Fortress pig enemy (Minion, Helmet, Knight, King, Emperor, Mini-Boss, or 10-Design Colossal Boss!)."""

    def __init__(
        self,
        space: pymunk.Space,
        x: float,
        y: float,
        tier: str = "minion",
        hp_override: float | None = None,
        boss_design_id: int = 0,
        boss_level: int = 1,
        pig_hp_scale: float = 1.0,
        boss_damage_scale: float = 1.0,
        is_endless: bool = False,
        radius_override: float | None = None,
    ) -> None:
        self.space = space
        self.tier = tier
        self.cfg = PIG_TYPES[tier]
        self.is_boss = tier == "boss"
        self.is_miniboss = tier == "miniboss"
        self.is_endless = bool(is_endless)
        self.boss_design_id = int(boss_design_id) % len(BOSS_DESIGNS)
        self.boss_level = max(1, int(boss_level))
        self.boss_damage_scale = max(1.0, float(boss_damage_scale))
        self.enraged = False
        self._just_enraged = False
        self.enrage_hp_ratio = 0.50
        self.shielded_by_pylon = False
        if self.is_boss or self.is_miniboss:
            bcfg = get_boss_design(self.boss_design_id)
            self.display_name = bcfg["name"] if self.is_boss else bcfg["miniboss_name"]
            self.boss_title = bcfg["title"]
            self.enrage_form_name = str(bcfg.get("enrage_form_name", "AWAKENED ENRAGE"))
            self.enrage_aura_color = tuple(bcfg.get("enrage_aura", (255, 36, 58)))
            self.enrage_core_color = tuple(bcfg.get("enrage_core", (255, 206, 78)))
        else:
            self.display_name = str(self.cfg["name"])
            self.boss_title = ""
            self.enrage_form_name = ""
            self.enrage_aura_color = (255, 36, 58)
            self.enrage_core_color = (255, 206, 78)
        self.radius = float(radius_override) if (radius_override is not None and radius_override > 0.0) else float(self.cfg["radius"])
        self.alive = True
        self.hit_flash = 0.0
        self.frost_timer = 0.0
        self.bubble_timer = 0.0
        self.bubble_phase = random.uniform(0.0, math.tau)
        self.water_bubble_drop_armed = False
        self.acid_timer = 0.0
        self.anti_grav_timer = 0.0
        self.venom_cursed = False
        self.barrier_suspended = False
        self.barrier_anchor: tuple[float, float] = (float(x), float(y))
        self.barrier_phase = random.uniform(0.0, math.tau)
        self.anim_phase = random.uniform(0.0, math.tau)
        self.blink_timer = random.uniform(1.2, 4.5)
        self.is_blinking = False
        self.panic = False
        self.look_offset: tuple[float, float] = (0.0, 0.0)
        self._turn_dmg_taken: float = 0.0
        self._boss_idle_reset: float = 0.0

        mass = float(self.cfg["mass"])
        if self.is_boss or self.is_miniboss:
            # Keep Colossal Bosses & Mini-Bosses solidly upright so heavy Mini-Bosses never crush castle frames!
            moment = float("inf")
        else:
            # Restored classic rolling circular physics for all regular enemies!
            moment = pymunk.moment_for_circle(mass, 0.0, self.radius)
        self.body = pymunk.Body(mass, moment)
        self.body.position = (x, y)

        self.shape = pymunk.Circle(self.body, self.radius)
        self.shape.friction = 1.55 if (self.is_boss or self.is_miniboss) else 0.68
        self.shape.elasticity = 0.05 if (self.is_boss or self.is_miniboss) else 0.18
        self.shape.collision_type = COLLISION_PIG
        self.shape.entity = self  # type: ignore[attr-defined]

        space.add(self.body, self.shape)

        if hp_override is not None and hp_override > 0.0:
            self.max_hp = float(hp_override)
        else:
            self.max_hp = float(self.cfg["hp"]) * max(1.0, float(pig_hp_scale))
        self.hp = self.max_hp
        self.hp_trail = self.max_hp
        self.raid_armor_mult: float = 1.0
        self.score_value = int(self.cfg["score"]) * (max(1, self.boss_level // 10) if self.is_boss else 1)

    @property
    def damage_stage(self) -> int:
        ratio = self.hp / max(1.0, self.max_hp)
        if ratio <= 0.34:
            return 2
        if ratio <= 0.68:
            return 1
        return 0

    def apply_bubble(self, duration: float = 1.9) -> None:
        if self.alive and not self.is_boss:
            self.bubble_timer = max(self.bubble_timer, duration)

    def apply_acid(self, duration: float = 2.4) -> None:
        if self.alive:
            self.acid_timer = max(self.acid_timer, duration)

    def apply_frost(self, duration: float = 2.2) -> None:
        if self.alive:
            self.frost_timer = max(self.frost_timer, duration)

    def apply_anti_gravity(self, duration: float = 1.6) -> None:
        if self.alive and not self.is_boss:
            self.anti_grav_timer = max(self.anti_grav_timer, duration)

    def apply_barrier_suspension(self) -> None:
        """Lock this pig in mid-air inside Gojo's Modified Barrier stasis field so it never falls."""
        if self.alive and not self.is_boss:
            self.barrier_suspended = True
            self.barrier_anchor = (float(self.body.position.x), float(self.body.position.y))
            self.body.velocity = (0.0, 0.0)
            self.body.angular_velocity = 0.0
            self.body.angle = 0.0

    def reset_turn_damage(self) -> None:
        self._turn_dmg_taken = 0.0
        self._boss_idle_reset = 0.0

    def take_damage(self, amount: float, *, raw_percent: bool = False) -> bool:
        if not self.alive or amount <= 0.0:
            return False
        dmg = float(amount) * (1.45 if self.venom_cursed else 1.0)
        if self.shielded_by_pylon:
            dmg *= 0.65
        # Enhanced natural armor durability on higher-tier Evil War-Boar enemies & Campaign Bosses!
        if not raw_percent and not (self.is_boss or self.is_miniboss):
            _tier_armor = {"helmet": 0.90, "knight": 0.82, "king": 0.76, "emperor": 0.70}
            dmg *= _tier_armor.get(self.tier, 1.0)
        if (self.is_boss or self.is_miniboss) and not self.is_endless:
            # Extra Campaign Boss & Mini-Boss natural armored carapace!
            dmg *= 0.84 if self.is_boss else 0.88
        if (not raw_percent) and getattr(self, "raid_armor_mult", 1.0) < 0.999:
            # Escalating Gigantic Boss Raid Durability / Carapace Armor (higher raid stage = tougher boss!)
            dmg *= max(0.24, float(self.raid_armor_mult))
        if self.enraged and (self.is_boss or self.is_miniboss):
            # Heavy Phase-2 Enrage Armor (extra fortified on Campaign Bosses & Mini-Bosses!)
            if not self.is_endless:
                dmg *= 0.58 if self.is_boss else 0.64
            else:
                dmg *= 0.66 if self.is_boss else 0.72
        if self.is_boss:
            # Strategic Boss Armor (NO zero-damage hard wall!):
            # - Scales flat raw bird/debris hits so ALL 56 birds contribute meaningfully.
            # - Caps single instant burst hits (26%) so no single-frame strike 1-shots a full Boss.
            # - Uses a smoothly recovering soft armor threshold + guaranteed continuous floor so
            #   sustained multi-hit skills (Malevolent Shrine, Ultimate Leviathan, Water Dragon Dance,
            #   Black Hurricane, Spirit Storm, Twin Final Equinox / Death Thrust) ALWAYS keep dealing
            #   real visible damage on EVERY hit instead of freezing at 0 after the first few hits!
            if (not raw_percent) and dmg < self.max_hp * 0.22:
                dmg = min(self.max_hp * 0.22, dmg * self.boss_damage_scale)
            dmg = min(dmg, self.max_hp * 0.26)
            soft_cap = self.max_hp * 0.34
            rem_cap = max(0.0, soft_cap - self._turn_dmg_taken)
            if dmg > rem_cap:
                overflow = dmg - rem_cap
                sustained = max(overflow * 0.14, min(overflow, self.max_hp * 0.0055))
                dmg = rem_cap + sustained
            self._turn_dmg_taken = min(self.max_hp * 0.60, self._turn_dmg_taken + dmg)
            self._boss_idle_reset = 0.0
        elif self.is_miniboss:
            if (not raw_percent) and dmg < self.max_hp * 0.45:
                dmg = min(self.max_hp * 0.45, dmg * min(2.4, 0.65 + self.boss_damage_scale * 0.35))
            dmg = min(dmg, self.max_hp * 0.44)
            soft_cap = self.max_hp * 0.56
            rem_cap = max(0.0, soft_cap - self._turn_dmg_taken)
            if dmg > rem_cap:
                overflow = dmg - rem_cap
                sustained = max(overflow * 0.32, min(overflow, self.max_hp * 0.012))
                dmg = rem_cap + sustained
            self._turn_dmg_taken = min(self.max_hp * 0.80, self._turn_dmg_taken + dmg)
            self._boss_idle_reset = 0.0
        self.hp -= dmg
        self.hit_flash = 0.16 if (self.is_boss or self.is_miniboss) else 0.14
        if (self.is_boss or self.is_miniboss) and (not self.enraged) and 0.0 < self.hp <= self.max_hp * self.enrage_hp_ratio:
            self.enraged = True
            self._just_enraged = True
            # Phase-2 Enrage Durability Surge: fortify Boss with extra enraged armor-shield HP on awakening!
            shield_pct = (0.18 if self.is_boss else 0.15) if not self.is_endless else (0.12 if self.is_boss else 0.10)
            self.hp = min(self.max_hp * 0.72, self.hp + self.max_hp * shield_pct)
            self.hp_trail = max(self.hp_trail, self.hp)
        if self.hp <= 0.0:
            self.hp = 0.0
            return True
        return False

    def remove_from_space(self) -> None:
        if self.alive:
            self.alive = False
            if self.shape in self.space.shapes:
                self.space.remove(self.shape)
            if self.body in self.space.bodies:
                self.space.remove(self.body)

    def step_physics_effects(self, dt: float) -> bool:
        if not self.alive:
            return False
        # Preserve Pymunk sleeping islands (critical for 60 FPS mobile!) — moment=inf already guarantees 0 rotation!
        if (
            self.body.is_sleeping
            and self.bubble_timer <= 0.0
            and self.anti_grav_timer <= 0.0
            and self.acid_timer <= 0.0
            and not self.barrier_suspended
        ):
            return False
        vx, vy = float(self.body.velocity.x), float(self.body.velocity.y)
        if self.is_boss:
            px, py = float(self.body.position.x), float(self.body.position.y)
            clamped_x = max(1240.0, min(WORLD_WIDTH - 140.0, px))
            if clamped_x != px:
                self.body.position = (clamped_x, py)
                vx = -vx * 0.25
            if abs(vx) > 2.5:
                vx = vx * (0.86 ** (dt * 60.0))
                if abs(vx) < 8.0:
                    vx = 0.0
                self.body.velocity = (vx, vy)
        elif self.is_miniboss:
            # Ground-anchored Mini-Boss stability so it NEVER rolls into or crushes adjacent castle frames!
            if 2.5 < abs(vx) < 130.0:
                vx = vx * (0.82 ** (dt * 60.0))
                if abs(vx) < 8.0:
                    vx = 0.0
                self.body.velocity = (vx, vy)
        if self.bubble_timer > 0.0:
            self.bubble_timer = max(0.0, self.bubble_timer - dt)
            self.bubble_phase += dt * 3.2
            lift_ay = -GRAVITY * 1.28 - self.body.velocity.y * 1.8
            wobble_ax = math.sin(self.bubble_phase * 2.4) * 150.0 - self.body.velocity.x * 1.2
            self.body.apply_force_at_world_point(
                (wobble_ax * self.body.mass, lift_ay * self.body.mass),
                self.body.position,
            )
        if self.anti_grav_timer > 0.0:
            self.anti_grav_timer = max(0.0, self.anti_grav_timer - dt)
            self.body.apply_force_at_world_point((0.0, -GRAVITY * 1.95 * self.body.mass), self.body.position)
        elif self.barrier_suspended:
            self.barrier_phase += dt * 2.8
            ax, ay = self.barrier_anchor
            target_y = ay + math.sin(self.barrier_phase) * 3.2
            dx = ax - float(self.body.position.x)
            dy = target_y - float(self.body.position.y)
            fx = (dx * 52.0 - float(self.body.velocity.x) * 12.0) * self.body.mass
            fy = (-GRAVITY + dy * 64.0 - float(self.body.velocity.y) * 13.0) * self.body.mass
            self.body.apply_force_at_world_point((fx, fy), self.body.position)
            self.body.angular_velocity *= 0.84
        if self.acid_timer > 0.0:
            self.acid_timer = max(0.0, self.acid_timer - dt)
            acid_dps = (self.max_hp * 0.045) if (self.is_boss or self.is_miniboss) else 34.0
            if self.take_damage(acid_dps * dt):
                return True
        return False

    def update(self, dt: float, threat_pos: tuple[float, float] | None = None) -> None:
        self.anim_phase += dt
        if self.hp_trail > self.hp:
            self.hp_trail = max(self.hp, self.hp_trail - max(self.max_hp * 0.28, (self.hp_trail - self.hp) * 3.2) * dt)
        if self.hit_flash > 0.0:
            self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.is_boss or self.is_miniboss:
            # Continuously recover Boss armor heat every frame so sustained multi-hit skills never stall!
            decay_rate = 0.065 if self.is_boss else 0.18
            self._turn_dmg_taken = max(0.0, self._turn_dmg_taken - self.max_hp * decay_rate * dt)
            self._boss_idle_reset += dt
            if self._boss_idle_reset >= 1.5:
                self._turn_dmg_taken = max(0.0, self._turn_dmg_taken - self.max_hp * 0.32 * dt)
        if self.frost_timer > 0.0:
            self.frost_timer = max(0.0, self.frost_timer - dt)
        self.blink_timer -= dt
        if self.blink_timer <= 0.0:
            if self.is_blinking:
                self.is_blinking = False
                self.blink_timer = random.uniform(2.2, 5.2)
            else:
                self.is_blinking = True
                self.blink_timer = 0.12

        self.panic = False
        if threat_pos is not None:
            dx = threat_pos[0] - float(self.body.position.x)
            dy = threat_pos[1] - float(self.body.position.y)
            dist = math.hypot(dx, dy)
            if dist > 1.0:
                self.look_offset = (dx / dist, dy / dist)
            if dist < (320.0 if self.is_boss else 240.0):
                self.panic = True
        else:
            self.look_offset = (-0.25, 0.0)

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if not self.alive:
            return
        pos = self.body.position
        sx = pos.x - cam_x
        sy = pos.y
        r = int(self.radius)
        if sx < -r * 3.8 or sx > SCREEN_WIDTH + r * 3.8:
            return

        if self.is_boss or self.is_miniboss:
            draw_boss_pig_artwork(
                surface,
                sx,
                sy,
                self.radius,
                boss_design_id=self.boss_design_id,
                is_miniboss=self.is_miniboss,
                angle_rad=float(self.body.angle),
                damage_stage=self.damage_stage,
                panic=self.panic or self.bubble_timer > 0.0,
                look_offset=self.look_offset,
                anim_phase=self.anim_phase,
                hit_flash=self.hit_flash,
                frost_tint=self.frost_timer,
                enraged=self.enraged,
            )
            bw = 156 if self.is_boss else 98
            bh = 11 if self.is_boss else 8
            bx = int(sx - bw // 2)
            by = int(sy - r * (2.06 if self.enraged else 1.72) - bh)
            hp_ratio = max(0.0, min(1.0, self.hp / max(1.0, self.max_hp)))
            tr_ratio = max(hp_ratio, min(1.0, self.hp_trail / max(1.0, self.max_hp)))
            pygame.draw.rect(surface, (14, 16, 28), (bx - 2, by - 2, bw + 4, bh + 4), border_radius=5)
            if tr_ratio > 0.0:
                pygame.draw.rect(surface, (255, 236, 172), (bx, by, max(2, int(bw * tr_ratio)), bh), border_radius=3)
            en_c = self.enrage_aura_color if self.enraged else ((242, 46, 62) if self.is_boss else (255, 152, 36))
            if hp_ratio > 0.0:
                pygame.draw.rect(surface, en_c, (bx, by, max(2, int(bw * hp_ratio)), bh), border_radius=3)
            pygame.draw.rect(surface, self.enrage_core_color if self.enraged else GOLD, (bx - 2, by - 2, bw + 4, bh + 4), 2 if self.enraged else 1, border_radius=5)
            en_tag = " [AWAKENED!]" if self.enraged else ""
            tag_str = (
                f"BOSS #{self.boss_design_id + 1}{en_tag} {int(math.ceil(self.hp)):,}"
                if self.is_boss
                else f"MINI-BOSS{en_tag} {int(math.ceil(self.hp)):,}"
            )
            tag_s = render_outlined_text(
                tag_str,
                get_font(12 if self.is_boss else 10, bold=True),
                self.enrage_core_color if self.enraged else (GOLD if self.is_boss else (255, 206, 98)),
                outline_width=1,
            )
            surface.blit(tag_s, tag_s.get_rect(center=(int(sx), by - 10)))
        else:
            draw_pig_artwork(
                surface,
                self.tier,
                sx,
                sy,
                self.radius,
                angle_rad=float(self.body.angle),
                damage_stage=self.damage_stage,
                is_blinking=self.is_blinking,
                panic=self.panic or self.bubble_timer > 0.0,
                look_offset=self.look_offset,
                anim_phase=self.anim_phase,
                hit_flash=self.hit_flash,
                frost_tint=self.frost_timer,
            )

        if self.shielded_by_pylon:
            sr = int(self.radius * 1.24 + math.sin(self.anim_phase * 6.0) * 2.0)
            pygame.draw.circle(surface, (112, 224, 255), (int(sx), int(sy)), sr, 2)
            pygame.draw.circle(surface, (186, 104, 255), (int(sx), int(sy)), max(4, sr - 3), 1)

        if self.bubble_timer > 0.0:
            _draw_soap_bubble(surface, sx, sy, self.radius * 1.55, self.bubble_phase)
        if self.venom_cursed:
            # Orbiting bubbling Venom Curse aura (+45% damage taken!)
            vr = int(self.radius * 1.24)
            vs = pygame.Surface((vr * 2 + 16, vr * 2 + 16), pygame.SRCALPHA)
            vc = vr + 8
            pygame.draw.circle(vs, (132, 246, 56, 78), (vc, vc), vr, 3)
            for bi in range(4):
                ba = self.anim_phase * 3.4 + bi * (math.tau / 4.0)
                bx_v = vc + int(math.cos(ba) * vr)
                by_v = vc + int(math.sin(ba) * vr)
                pygame.draw.circle(vs, (152, 255, 72, 215) if bi % 2 == 0 else (206, 86, 255, 215), (bx_v, by_v), 4)
            surface.blit(vs, (int(sx - vc), int(sy - vc)))
        if self.barrier_suspended:
            self._draw_barrier_stasis(surface, sx, sy)

    def _draw_barrier_stasis(self, surface: pygame.Surface, sx: float, sy: float) -> None:
        """God-tier 3D crystalline hexagonal Gojo Limitless stasis prism suspending the pig in mid-air."""
        hr = int(self.radius * 1.82)
        sz = hr * 2 + 44
        mid = sz // 2
        surf = pygame.Surface((sz, sz), pygame.SRCALPHA)
        rot = self.barrier_phase * 0.55
        pulse = 0.84 + 0.16 * math.sin(self.barrier_phase * 2.8)

        # Soft outer holographic aquamarine-cyan aura
        pygame.draw.circle(surf, (42, 198, 255, int(34 * pulse)), (mid, mid), int(hr * 1.18))
        pygame.draw.circle(surf, (96, 248, 232, int(48 * pulse)), (mid, mid), int(hr * 0.96))

        # 3D Hexagonal Prism — outer rotating crystal shell + tilted equatorial crystal ring
        hex_pts = [
            (mid + math.cos(rot + i * (math.tau / 6.0)) * hr, mid + math.sin(rot + i * (math.tau / 6.0)) * hr)
            for i in range(6)
        ]
        in_pts = [
            (mid + math.cos(-rot * 1.35 + i * (math.tau / 6.0)) * (hr * 0.74), mid + math.sin(-rot * 1.35 + i * (math.tau / 6.0)) * (hr * 0.74))
            for i in range(6)
        ]
        # Translucent prismatic facets (alternating upper/lower crystal sheen)
        pygame.draw.polygon(surf, (38, 148, 224, int(42 * pulse)), hex_pts)
        pygame.draw.polygon(surf, (132, 252, 244, int(28 * pulse)), [hex_pts[0], hex_pts[1], (mid, mid), hex_pts[5]])
        pygame.draw.polygon(surf, (168, 128, 255, int(24 * pulse)), [hex_pts[2], hex_pts[3], (mid, mid)])

        # 3D internal crystalline strut edges connecting outer & inner hexagons
        for i in range(6):
            pygame.draw.line(surf, (124, 244, 255, int(112 * pulse)), hex_pts[i], in_pts[i], 1)

        # Crisp luminous outer & counter-rotating inner hexagon borders
        pygame.draw.polygon(surf, (122, 252, 238, int(228 * pulse)), hex_pts, 2)
        pygame.draw.polygon(surf, (232, 255, 255, int(175 * pulse)), hex_pts, 1)
        pygame.draw.polygon(surf, (172, 134, 255, int(168 * pulse)), in_pts, 1)

        # Glowing diamond vertex runes around the prism
        for vx, vy in hex_pts:
            pygame.draw.polygon(
                surf,
                (238, 255, 255, 240),
                [(vx, vy - 3.5), (vx + 3.5, vy), (vx, vy + 3.5), (vx - 3.5, vy)],
            )

        # Tilted anti-gravity levitation rings shimmering beneath the suspended pig
        ring_y = mid + int(self.radius * 0.88)
        for rw, rh, ra in ((int(hr * 1.44), 12, 210), (int(hr * 1.04), 8, 170)):
            pygame.draw.ellipse(surf, (118, 252, 236, int(ra * pulse)), (mid - rw // 2, ring_y - rh // 2, rw, rh), 2)
        # Rising miniature anti-gravity light wisps
        for wi in range(3):
            wy_off = ((self.barrier_phase * 28.0 + wi * 14.0) % max(14.0, self.radius * 1.6))
            wx_off = int(math.sin(self.barrier_phase * 2.2 + wi * 2.1) * self.radius * 0.65)
            pygame.draw.line(
                surf,
                (176, 255, 248, int(165 * pulse)),
                (mid + wx_off, int(ring_y - wy_off)),
                (mid + wx_off, int(ring_y - wy_off - 7)),
                1,
            )

        # Crisp miniature Limitless ∞ seal floating cleanly above the prism apex
        _draw_infinity_symbol(surf, mid, max(9, mid - hr - 8), max(8.0, self.radius * 0.36), max(4.5, self.radius * 0.20), (146, 252, 244, int(230 * pulse)), width=2)
        surface.blit(surf, (int(sx - mid), int(sy - mid)))


class EggBomb:
    """Radiant Golden Aegis Orb dropped straight down by Athena (Wisdom)."""

    def __init__(
        self,
        space: pymunk.Space,
        x: float,
        y: float,
        vy: float = 540.0,
        vx: float = 0.0,
        explosion_radius: float = 195.0,
        explosion_force: float = 1850.0,
        explosion_damage: float = 250.0,
    ) -> None:
        self.space = space
        self.radius = 14.0
        self.alive = True
        self.detonated = False
        self.explosion_radius = explosion_radius
        self.explosion_force = explosion_force
        self.explosion_damage = explosion_damage

        mass = 2.8
        moment = pymunk.moment_for_circle(mass, 0.0, self.radius)
        self.body = pymunk.Body(mass, moment)
        self.body.position = (x, y)
        self.body.velocity = (vx, vy)

        self.shape = pymunk.Circle(self.body, self.radius)
        self.shape.friction = 0.5
        self.shape.elasticity = 0.1
        self.shape.collision_type = COLLISION_EGG
        self.shape.filter = pymunk.ShapeFilter(group=9003)
        self.shape.entity = self  # type: ignore[attr-defined]
        space.add(self.body, self.shape)

    def remove_from_space(self) -> None:
        if self.alive:
            self.alive = False
            if self.shape in self.space.shapes:
                self.space.remove(self.shape)
            if self.body in self.space.bodies:
                self.space.remove(self.body)

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if not self.alive:
            return
        sx = int(round(self.body.position.x - cam_x))
        sy = int(round(self.body.position.y))
        egg_rect = pygame.Rect(sx - 13, sy - 14, 26, 28)
        glow = pygame.Surface((42, 42), pygame.SRCALPHA)
        pygame.draw.circle(glow, (255, 226, 92, 85), (21, 21), 19)
        surface.blit(glow, (sx - 21, sy - 21))
        pygame.draw.ellipse(surface, (255, 218, 68), egg_rect)
        pygame.draw.ellipse(surface, (255, 246, 178), egg_rect.inflate(-5, -6))
        pygame.draw.line(surface, (212, 46, 54), (sx - 10, sy + 1), (sx + 10, sy + 1), 3)
        pygame.draw.circle(surface, WHITE, (sx, sy + 1), 4)
        pygame.draw.ellipse(surface, (148, 102, 18), egg_rect, 2)
        pygame.draw.ellipse(surface, WHITE, (sx - 6, sy - 9, 5, 6))


class SpecialProjectile:
    """Secondary physics projectile supporting acid, meteor, cluster, shuriken, anchor, mortar, cannon, ruby, napalm, plasma, and hail."""

    _SPECS: dict[str, tuple[float, float]] = {
        "acid": (9.0, 1.1),
        "meteor": (11.0, 2.4),
        "cluster": (9.5, 1.6),
        "shuriken": (10.0, 2.2),
        "anchor": (17.0, 14.0),
        "mortar": (11.0, 2.6),
        "ruby": (9.0, 2.0),
        "cannon": (14.0, 8.5),
        "napalm": (10.5, 1.8),
        "plasma": (16.0, 2.0),
        "hail": (10.0, 2.5),
        "solar_meteor": (15.0, 4.5),
        "big_solar_meteor": (28.0, 9.0),
        "massive_solar_meteor": (54.0, 22.0),
        "aegis_spear": (11.0, 3.6),
        "soul_orb": (14.0, 3.2),
    }

    def __init__(
        self,
        space: pymunk.Space,
        x: float,
        y: float,
        vx: float,
        vy: float,
        kind: str = "acid",
    ) -> None:
        self.space = space
        self.kind = kind
        self.radius, mass = self._SPECS.get(kind, (10.0, 1.8))
        self.alive = True
        self.detonated = False
        self.life = 0.0
        self.bounces = 0

        moment = pymunk.moment_for_circle(mass, 0.0, self.radius)
        self.body = pymunk.Body(mass, moment)
        self.body.position = (x, y)
        self.body.velocity = (vx, vy)
        if kind in ("shuriken", "ruby"):
            self.body.angular_velocity = 22.0

        self.shape = pymunk.Circle(self.body, self.radius)
        self.shape.friction = 0.4
        self.shape.elasticity = 0.65 if kind == "cluster" else (0.35 if kind in ("cannon", "anchor") else 0.12)
        self.shape.collision_type = COLLISION_PROJECTILE
        self.shape.filter = pymunk.ShapeFilter(group=9002)
        self.shape.entity = self  # type: ignore[attr-defined]
        space.add(self.body, self.shape)

    def remove_from_space(self) -> None:
        if self.alive:
            self.alive = False
            if self.shape in self.space.shapes:
                self.space.remove(self.shape)
            if self.body in self.space.bodies:
                self.space.remove(self.body)

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if not self.alive:
            return
        sx = int(round(self.body.position.x - cam_x))
        sy = int(round(self.body.position.y))
        if sx < -60 or sx > SCREEN_WIDTH + 60:
            return
        k = self.kind
        if k == "acid":
            pygame.draw.circle(surface, (76, 188, 36), (sx, sy), 10)
            pygame.draw.circle(surface, (164, 252, 68), (sx - 1, sy - 1), 7)
            pygame.draw.circle(surface, (232, 255, 192), (sx - 3, sy - 3), 3)
            pygame.draw.circle(surface, (36, 98, 18), (sx, sy), 10, 2)
        elif k in ("meteor", "napalm"):
            pygame.draw.circle(surface, (255, 118, 28), (sx, sy), 13)
            pygame.draw.circle(surface, (68, 42, 46), (sx, sy), 9)
            pygame.draw.circle(surface, (255, 224, 92), (sx - 2, sy - 2), 4)
            pygame.draw.circle(surface, (255, 84, 24), (sx, sy), 11, 2)
        elif k in ("cluster", "mortar"):
            pygame.draw.circle(surface, (46, 52, 62), (sx, sy), 11)
            pygame.draw.circle(surface, (255, 148, 38), (sx + 4, sy - 9), 4)
            pygame.draw.circle(surface, (255, 240, 142), (sx + 4, sy - 9), 2)
            pygame.draw.circle(surface, (18, 22, 28), (sx, sy), 11, 2)
        elif k == "shuriken":
            ang = float(self.body.angle)
            pts = []
            for i in range(8):
                a = ang + i * math.pi / 4.0
                rad = 13 if i % 2 == 0 else 5
                pts.append((sx + math.cos(a) * rad, sy + math.sin(a) * rad))
            pygame.draw.polygon(surface, (214, 224, 238), pts)
            pygame.draw.polygon(surface, (36, 44, 56), pts, 2)
            pygame.draw.circle(surface, (28, 34, 42), (sx, sy), 3)
        elif k == "anchor":
            pygame.draw.circle(surface, (52, 62, 78), (sx, sy - 11), 6, 3)
            pygame.draw.line(surface, (62, 74, 92), (sx, sy - 7), (sx, sy + 14), 5)
            pygame.draw.line(surface, (62, 74, 92), (sx - 11, sy - 2), (sx + 11, sy - 2), 4)
            pygame.draw.arc(surface, (42, 50, 64), (sx - 16, sy - 4, 32, 22), math.pi, math.tau, 5)
            pygame.draw.circle(surface, (164, 178, 198), (sx - 2, sy - 1), 2)
        elif k == "cannon":
            pygame.draw.circle(surface, (38, 42, 52), (sx, sy), 14)
            pygame.draw.circle(surface, (112, 122, 138), (sx - 4, sy - 4), 5)
            pygame.draw.circle(surface, (16, 18, 24), (sx, sy), 14, 2)
        elif k == "ruby":
            pts = [(sx, sy - 12), (sx + 9, sy), (sx, sy + 12), (sx - 9, sy)]
            pygame.draw.polygon(surface, (236, 36, 78), pts)
            pygame.draw.polygon(surface, (255, 162, 184), [(sx, sy - 10), (sx + 4, sy - 2), (sx - 3, sy - 2)])
            pygame.draw.polygon(surface, (118, 14, 36), pts, 2)
        elif k == "plasma":
            glow = pygame.Surface((48, 48), pygame.SRCALPHA)
            pygame.draw.circle(glow, (72, 255, 228, 80), (24, 24), 22)
            pygame.draw.circle(glow, (148, 255, 244, 185), (24, 24), 14)
            pygame.draw.circle(glow, (255, 255, 255, 240), (24, 24), 7)
            surface.blit(glow, (sx - 24, sy - 24))
        elif k == "hail":
            pts = [(sx, sy + 13), (sx - 7, sy - 6), (sx, sy - 13), (sx + 7, sy - 6)]
            pygame.draw.polygon(surface, (146, 232, 255), pts)
            pygame.draw.polygon(surface, WHITE, [(sx, sy - 10), (sx - 3, sy - 3), (sx + 2, sy - 3)])
            pygame.draw.polygon(surface, (46, 128, 182), pts, 2)
        elif k == "solar_meteor":
            glow = pygame.Surface((56, 56), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 196, 42, 95), (28, 28), 26)
            pygame.draw.circle(glow, (255, 242, 138, 190), (28, 28), 16)
            pygame.draw.circle(glow, (255, 255, 255, 245), (28, 28), 8)
            surface.blit(glow, (sx - 28, sy - 28))
            pygame.draw.circle(surface, (255, 134, 24), (sx, sy), 15, 2)
        elif k in ("big_solar_meteor", "massive_solar_meteor"):
            is_massive = k == "massive_solar_meteor"
            rad = 54 if is_massive else 28
            vx_m, vy_m = float(self.body.velocity.x), float(self.body.velocity.y)
            spd = max(1.0, math.hypot(vx_m, vy_m))
            dx, dy = vx_m / spd, vy_m / spd
            px_v, py_v = -dy, dx

            # 1. Roaring atmospheric re-entry fire-plume tail behind the meteor!
            tail_len = 225.0 if is_massive else 118.0
            for t_scale, w_fac, col in (
                (1.00, 1.05, (238, 62, 20)),
                (0.76, 0.76, (255, 142, 28)),
                (0.48, 0.46, (255, 232, 108)),
            ):
                tip = (sx - dx * tail_len * t_scale, sy - dy * tail_len * t_scale)
                fl = (sx + px_v * rad * w_fac, sy + py_v * rad * w_fac)
                fr = (sx - px_v * rad * w_fac, sy - py_v * rad * w_fac)
                pygame.draw.polygon(surface, col, [tip, fl, fr])

            # 2. Radiant outer solar corona + rotating flame spikes
            halo_r = int(rad * 1.72)
            glow = pygame.Surface((halo_r * 2 + 8, halo_r * 2 + 8), pygame.SRCALPHA)
            gc = halo_r + 4
            pygame.draw.circle(glow, (255, 136, 22, 85), (gc, gc), halo_r)
            pygame.draw.circle(glow, (255, 212, 62, 135), (gc, gc), int(rad * 1.28))
            spikes = 12 if is_massive else 8
            sp_pts = []
            rot = self.life * (5.5 if is_massive else 7.5)
            for i in range(spikes * 2):
                a = rot + i * (math.pi / spikes)
                sr = int(rad * (1.45 if i % 2 == 0 else 1.04))
                sp_pts.append((gc + int(math.cos(a) * sr), gc + int(math.sin(a) * sr)))
            pygame.draw.polygon(glow, (255, 176, 36, 175), sp_pts)
            surface.blit(glow, (sx - gc, sy - gc))

            # 3. Cracked volcanic-solar core + incandescent magma fissures
            pygame.draw.circle(surface, (82, 34, 24), (sx, sy), rad)
            pygame.draw.circle(surface, (156, 56, 22), (sx + int(dx * rad * 0.08), sy + int(dy * rad * 0.08)), int(rad * 0.88))
            pygame.draw.circle(surface, (255, 152, 32), (sx + int(dx * rad * 0.14), sy + int(dy * rad * 0.14)), int(rad * 0.68))
            pygame.draw.circle(surface, (255, 236, 128), (sx + int(dx * rad * 0.18), sy + int(dy * rad * 0.18)), int(rad * 0.44))
            pygame.draw.circle(surface, WHITE, (sx + int(dx * rad * 0.24), sy + int(dy * rad * 0.24)), int(rad * 0.22))
            # Glowing lava crack lines across rock crust
            for ci in range(5 if is_massive else 3):
                ca = rot * 0.3 + ci * (math.tau / (5 if is_massive else 3))
                p1 = (sx + int(math.cos(ca) * rad * 0.28), sy + int(math.sin(ca) * rad * 0.28))
                p2 = (sx + int(math.cos(ca + 0.35) * rad * 0.88), sy + int(math.sin(ca + 0.35) * rad * 0.88))
                pygame.draw.line(surface, (255, 234, 112), p1, p2, 3 if is_massive else 2)
            pygame.draw.circle(surface, (255, 212, 72), (sx, sy), rad, 4 if is_massive else 3)
        elif k == "aegis_spear":
            vx, vy = float(self.body.velocity.x), float(self.body.velocity.y)
            ang = math.atan2(vy, vx) if math.hypot(vx, vy) > 10.0 else 0.7
            ca, sa = math.cos(ang), math.sin(ang)
            px_v, py_v = -sa, ca
            tip = (sx + ca * 20, sy + sa * 20)
            tail = (sx - ca * 18, sy - sa * 18)
            fl = (sx + ca * 4 + px_v * 6, sy + sa * 4 + py_v * 6)
            fr = (sx + ca * 4 - px_v * 6, sy + sa * 4 - py_v * 6)
            pygame.draw.line(surface, (255, 224, 92), tail, tip, 4)
            pygame.draw.polygon(surface, (255, 246, 178), [tip, fl, (sx + ca * 9, sy + sa * 9), fr])
            pygame.draw.polygon(surface, (164, 108, 18), [tip, fl, (sx + ca * 9, sy + sa * 9), fr], 2)
        elif k == "soul_orb":
            glow = pygame.Surface((52, 52), pygame.SRCALPHA)
            pygame.draw.circle(glow, (64, 198, 255, 92), (26, 26), 24)
            pygame.draw.circle(glow, (132, 238, 255, 195), (26, 26), 14)
            pygame.draw.circle(glow, (242, 252, 255, 245), (26, 26), 7)
            surface.blit(glow, (sx - 26, sy - 26))
            pygame.draw.circle(surface, (78, 42, 168), (sx, sy), 14, 2)


class CastleFlag:
    """Physics-anchored castle flag that moves/tilts with its roof block and tumbles when destroyed."""

    def __init__(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int] = (224, 48, 52),
        trim: tuple[int, int, int] = GOLD,
        pole_h: float = 44.0,
        blocks: list[Block] | None = None,
        phase_offset: float = 0.0,
    ) -> None:
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.angle = 0.0
        self.ang_vel = 0.0
        self.color = color
        self.trim = trim
        self.pole_h = float(pole_h)
        self.phase_offset = phase_offset
        self.alive = True
        self.attached = False
        self.anchor_block: Block | None = None
        self.local_dx = 0.0
        self.local_dy = 0.0
        self.fade_timer = 0.0
        self.hit_ground = False

        if blocks:
            best_blk: Block | None = None
            best_dist = 999999.0
            for blk in blocks:
                if not blk.alive:
                    continue
                bx, by = float(blk.body.position.x), float(blk.body.position.y)
                top_y = by - blk.height * 0.5
                if abs(bx - self.x) <= blk.width * 0.55 + 10.0 and abs(top_y - self.y) <= 22.0:
                    d = abs(top_y - self.y) * 2.5 + abs(bx - self.x)
                    if d < best_dist:
                        best_dist = d
                        best_blk = blk
            if best_blk is not None:
                self.anchor_block = best_blk
                self.attached = True
                bx = float(best_blk.body.position.x)
                by = float(best_blk.body.position.y)
                # Snap flag base flush onto the supporting block's exact top surface!
                self.local_dx = max(-best_blk.width * 0.44, min(best_blk.width * 0.44, self.x - bx))
                self.local_dy = -best_blk.height * 0.5
                self.x = bx + self.local_dx
                self.y = by + self.local_dy

    def detach(self, vx: float = 0.0, vy: float = 0.0) -> None:
        if not self.attached:
            return
        self.attached = False
        self.anchor_block = None
        self.vx = vx + random.uniform(-95.0, 95.0)
        self.vy = min(-60.0, vy - random.uniform(75.0, 145.0))
        self.ang_vel = random.uniform(-6.5, 6.5)
        if abs(self.ang_vel) < 2.2:
            self.ang_vel = 3.2 if self.ang_vel >= 0 else -3.2

    def update(self, dt: float, ground_y: float) -> bool:
        """Update flag attachment or tumble physics; returns True when flag should spawn breakup sparks."""
        if not self.alive:
            return False

        if self.attached:
            blk = self.anchor_block
            if blk is None or not blk.alive:
                self.detach()
                return False
            ang = ((float(blk.body.angle) + math.pi) % math.tau) - math.pi
            spd = float(blk.body.velocity.length)
            if abs(ang) > 0.78 or spd > 360.0:
                self.detach(float(blk.body.velocity.x), float(blk.body.velocity.y))
                return False
            ca, sa = math.cos(ang), math.sin(ang)
            bx, by = float(blk.body.position.x), float(blk.body.position.y)
            self.x = bx + self.local_dx * ca - self.local_dy * sa
            self.y = by + self.local_dx * sa + self.local_dy * ca
            self.angle = ang
            return False

        # Detached tumbling flag physics
        if not self.hit_ground:
            self.vy += GRAVITY * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.angle += self.ang_vel * dt
            if self.y >= ground_y - 4.0:
                self.y = ground_y - 4.0
                self.hit_ground = True
                self.vx *= 0.25
                self.vy = 0.0
                self.ang_vel = 0.0
                self.fade_timer = 0.65
                return True
        else:
            self.fade_timer -= dt
            if self.fade_timer <= 0.0:
                self.alive = False
        return False

    def draw(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        bx = self.x - cam_x
        by = self.y
        if bx < -100 or bx > SCREEN_WIDTH + 100:
            return

        alpha = 255
        if self.hit_ground:
            alpha = int(255 * max(0.0, min(1.0, self.fade_timer / 0.65)))
            if alpha <= 6:
                return

        ca, sa = math.cos(self.angle), math.sin(self.angle)
        # Pole vector points along local (0, -1) rotated by self.angle
        up_x, up_y = sa, -ca
        rt_x, rt_y = ca, sa

        def to_world(lx: float, ly: float) -> tuple[int, int]:
            return (int(round(bx + lx * rt_x - ly * up_x)), int(round(by + lx * rt_y - ly * up_y)))

        top_x = bx + up_x * self.pole_h
        top_y = by + up_y * self.pole_h

        # Mounting iron base bracket bolted onto the roof
        base_l = to_world(-6.0, 0.0)
        base_r = to_world(6.0, 0.0)
        base_tl = to_world(-4.0, -5.0)
        base_tr = to_world(4.0, -5.0)
        pygame.draw.polygon(surface, (52, 58, 72), [base_l, base_r, base_tr, base_tl])
        pygame.draw.polygon(surface, (28, 32, 42), [base_l, base_r, base_tr, base_tl], 1)

        # Metallic shaded flagpole + specular sheen
        pygame.draw.line(surface, (36, 42, 54), (int(round(bx)), int(round(by))), (int(round(top_x)), int(round(top_y))), 4)
        pygame.draw.line(surface, (158, 170, 190), (int(round(bx - 1)), int(round(by))), (int(round(top_x - 1)), int(round(top_y))), 1)

        # Golden spearhead finial atop flagpole
        fin_tip = (int(round(top_x + up_x * 9)), int(round(top_y + up_y * 9)))
        fin_l = (int(round(top_x - rt_x * 3.5 + up_x * 2)), int(round(top_y - rt_y * 3.5 + up_y * 2)))
        fin_r = (int(round(top_x + rt_x * 3.5 + up_x * 2)), int(round(top_y + rt_y * 3.5 + up_y * 2)))
        pygame.draw.polygon(surface, self.trim, [fin_tip, fin_r, (int(round(top_x)), int(round(top_y))), fin_l])
        pygame.draw.polygon(surface, (148, 96, 16), [fin_tip, fin_r, (int(round(top_x)), int(round(top_y))), fin_l], 1)

        # Smooth multi-wave fluttering swallowtail pennant cloth!
        wind_spd = 6.2 if self.attached else 11.5
        t_w = anim_time * wind_spd + self.phase_offset
        flag_len = 42.0
        flag_h = 20.0
        segs = 5
        top_edge: list[tuple[int, int]] = []
        bot_edge: list[tuple[int, int]] = []
        shade_top: list[tuple[int, int]] = []
        shade_bot: list[tuple[int, int]] = []
        for i in range(segs + 1):
            u = i / segs
            wave = math.sin(t_w - u * 3.4) * (4.8 * u)
            lx = 2.0 + u * flag_len
            ly_top = -self.pole_h + 3.0 + wave
            ly_bot = -self.pole_h + 3.0 + flag_h * (1.0 - 0.28 * u) + wave
            top_edge.append(to_world(lx, ly_top))
            bot_edge.append(to_world(lx, ly_bot))
            shade_top.append(to_world(lx, (ly_top + ly_bot) * 0.52))
            shade_bot.append(to_world(lx, ly_bot))

        # Swallowtail V-notch at trailing edge
        notch_wave = math.sin(t_w - 2.9) * 3.6
        notch_pt = to_world(2.0 + flag_len * 0.80, -self.pole_h + 3.0 + flag_h * 0.42 + notch_wave)
        poly = top_edge + [notch_pt] + list(reversed(bot_edge))

        dark_col = (max(0, self.color[0] - 46), max(0, self.color[1] - 46), max(0, self.color[2] - 46))
        if alpha >= 245:
            pygame.draw.polygon(surface, self.color, poly)
            # Lower cloth shadow fold
            shade_poly = shade_top + [notch_pt] + list(reversed(shade_bot))
            pygame.draw.polygon(surface, dark_col, shade_poly)
            pygame.draw.polygon(surface, self.trim, poly, 2)
            # Royal emblem diamond near hoist
            em_c = to_world(13.0, -self.pole_h + 12.0 + math.sin(t_w - 1.0) * 1.4)
            em_pts = [
                (em_c[0], em_c[1] - 4),
                (em_c[0] + 4, em_c[1]),
                (em_c[0], em_c[1] + 4),
                (em_c[0] - 4, em_c[1]),
            ]
            pygame.draw.polygon(surface, self.trim, em_pts)
        else:
            xs = [p[0] for p in poly]
            ys = [p[1] for p in poly]
            mx, Mx = min(xs) - 4, max(xs) + 4
            my, My = min(ys) - 4, max(ys) + 4
            tmp = pygame.Surface((max(4, Mx - mx), max(4, My - my)), pygame.SRCALPHA)
            rel = [(p[0] - mx, p[1] - my) for p in poly]
            pygame.draw.polygon(tmp, (*self.color, alpha), rel)
            pygame.draw.polygon(tmp, (*self.trim, alpha), rel, 2)
            surface.blit(tmp, (mx, my))


class ChronoSphere:
    """Expanding 1.5s Chrono Sphere around Chronos — expands smoothly then erases Chronos & all pigs inside from time!"""

    def __init__(
        self,
        x: float,
        y: float,
        owner_bird: object | None = None,
        duration: float = 1.5,
        start_radius: float = 44.0,
        max_radius: float = 365.0,
        damage: float = 240.0,
        force: float = 0.0,
    ) -> None:
        self.x = float(x)
        self.y = float(y)
        self.owner_bird = owner_bird
        self.duration = max(0.2, float(duration))
        self.elapsed = 0.0
        self.start_radius = float(start_radius)
        self.max_radius = float(max_radius)
        self.cur_radius = float(start_radius)
        self.damage = float(damage)
        self.force = float(force)
        self.alive = True
        self.triggered_vanish = False
        self.collapse_elapsed = 0.0
        self.collapse_duration = 0.34
        self._tick_pulse = 0.0
        self.hour_angle = 0.0
        self.minute_angle = 0.0
        self._hand_hit_cd: dict[tuple[int, int], float] = {}
        self.locked_pigs: list[Pig] = []

    def detonate(self, game: object) -> None:
        """At 1.5s: erase Chronos & every pig inside the Chrono Sphere from time (no fiery explosion!)."""
        if not self.alive or self.triggered_vanish:
            return
        self.triggered_vanish = True
        sx, sy = self.x, self.y

        # Snapshot ALL alive pigs caught inside the Chrono Sphere (bypasses walls!)
        r_sq = self.max_radius * self.max_radius
        pigs_inside: list[Pig] = []
        for pig in list(game.pigs):  # type: ignore[attr-defined]
            if not pig.alive:
                continue
            dx = float(pig.body.position.x) - sx
            dy = float(pig.body.position.y) - sy
            if dx * dx + dy * dy <= r_sq:
                pigs_inside.append(pig)

        # 1. Dissolve Chronos himself smoothly out of time!
        if self.owner_bird is not None and getattr(self.owner_bird, "alive", False):
            self.owner_bird.exploded = True  # type: ignore[attr-defined]
            self.owner_bird.expanding_sphere = False  # type: ignore[attr-defined]
            self.owner_bird.remove_from_space()  # type: ignore[attr-defined]
        game.time_vanishes.append(TimeVanishEffect("chronos", sx, sy, 21.0, duration=0.42))  # type: ignore[attr-defined]
        game.sounds.play("star_ping", volume=0.95, cooldown=0.0)  # type: ignore[attr-defined]
        game.particles.spawn_time_disappear(sx, sy, radius=46.0, is_chronos=True)  # type: ignore[attr-defined]
        game.particles.spawn_text(sx, sy - 42, "TIME VANISH!", (148, 255, 248), size=28, duration=1.15)  # type: ignore[attr-defined]

        # 2. Dissolve regular pigs caught inside the Chrono Sphere (Mini-Bosses & Big Bosses are IMMUNE to Vanish!)
        for pig in pigs_inside:
            if not pig.alive:
                continue
            px, py = float(pig.body.position.x), float(pig.body.position.y)
            rad = pig.radius
            if getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False):
                game.particles.spawn_ring(px, py, rad * 1.9, GOLD, duration=0.42, width=5, fill_alpha=54)  # type: ignore[attr-defined]
                game.particles.spawn_text(px, py - rad - 18, "IMMUNE TO VANISH!", GOLD, size=22, duration=1.15)  # type: ignore[attr-defined]
                continue
            game.particles.spawn_beam((sx, sy), (px, py), color=(132, 255, 248), width=10, duration=0.32)  # type: ignore[attr-defined]
            score_val = pig.score_value
            tier = pig.tier
            ang = float(pig.body.angle)
            pig.remove_from_space()
            game.score += score_val  # type: ignore[attr-defined]
            game.time_vanishes.append(  # type: ignore[attr-defined]
                TimeVanishEffect("pig", px, py, rad, tier=tier, score_value=score_val, angle=ang, duration=0.42)
            )
            game.particles.spawn_text(px, py - rad - 10, "VANISHED!", (158, 255, 250), size=20, duration=0.90)  # type: ignore[attr-defined]

        # 3. Clean temporal erosion on blocks inside the sphere (dissolves walls & erases TNT without fireballs!)
        for blk in list(game.blocks):  # type: ignore[attr-defined]
            if not blk.alive:
                continue
            dx = float(blk.body.position.x) - sx
            dy = float(blk.body.position.y) - sy
            if dx * dx + dy * dy <= r_sq:
                if blk.take_damage(self.damage):
                    if blk.material == "tnt":
                        blk.detonated = True
                    game._destroy_block(blk)  # type: ignore[attr-defined]

        self.locked_pigs.clear()

    def update(self, dt: float, game: object, ground_y: float, world_w: float) -> None:
        if not self.alive:
            return
        # Phase 2 (after 1.5s): swift inward clockwork collapse to 0px as everything vanishes!
        if self.triggered_vanish:
            self.collapse_elapsed += dt
            c_t = min(1.0, self.collapse_elapsed / self.collapse_duration)
            self.cur_radius = self.max_radius * ((1.0 - c_t) ** 2.2)
            if self.collapse_elapsed >= self.collapse_duration:
                self.alive = False
            return

        self.elapsed += dt
        progress = min(1.0, self.elapsed / self.duration)
        # Smooth dramatic expansion across the full 1.5 seconds!
        eased = 1.0 - (1.0 - progress) ** 1.65
        self.cur_radius = self.start_radius + (self.max_radius - self.start_radius) * eased
        self.hour_angle = -(progress ** 1.4) * 16.0
        self.minute_angle = (progress ** 1.4) * 28.0

        r_sq = self.cur_radius * self.cur_radius
        sx, sy = self.x, self.y

        # Tick down per-entity clock-hand slash cooldowns
        for key in list(self._hand_hit_cd.keys()):
            self._hand_hit_cd[key] -= dt
            if self._hand_hit_cd[key] <= 0.0:
                del self._hand_hit_cd[key]

        # Sweeping Celestial Clock Hands SLASH & DAMAGE blocks and pigs BEFORE the 1.5s vanish!
        hands = (
            # (hand_idx, angle, length, sweep_dir, slash_col, blk_dmg, pig_dmg)
            (0, self.hour_angle, self.cur_radius * 0.62, -1.0, (148, 255, 250), 215.0, 68.0),
            (1, self.minute_angle, self.cur_radius * 0.92, 1.0, GOLD, 175.0, 52.0),
        )
        for h_idx, ang, h_len, sweep_dir, slash_col, blk_dmg, pig_dmg in hands:
            dx_h, dy_h = math.cos(ang), math.sin(ang)
            tan_x, tan_y = -dy_h * sweep_dir, dx_h * sweep_dir

            for blk in list(game.blocks):  # type: ignore[attr-defined]
                if not blk.alive or (h_idx, id(blk)) in self._hand_hit_cd:
                    continue
                bx, by = float(blk.body.position.x), float(blk.body.position.y)
                rx, ry = bx - sx, by - sy
                proj = rx * dx_h + ry * dy_h
                if 0.0 <= proj <= h_len:
                    perp = abs(rx * -dy_h + ry * dx_h)
                    if perp <= max(blk.width, blk.height) * 0.46 + 12.0:
                        self._hand_hit_cd[(h_idx, id(blk))] = 0.14
                        blk.body.apply_impulse_at_world_point((tan_x * 460.0, tan_y * 460.0 - 90.0), blk.body.position)
                        game.particles.spawn_ring(bx, by, 30.0, slash_col, duration=0.18, width=3, fill_alpha=55)  # type: ignore[attr-defined]
                        if blk.take_damage(blk_dmg):
                            if blk.material == "tnt":
                                blk.detonated = True
                            game._destroy_block(blk)  # type: ignore[attr-defined]
                        else:
                            game.sounds.play_material_hit(blk.material, 0.55)  # type: ignore[attr-defined]

            for pig in list(game.pigs):  # type: ignore[attr-defined]
                if not pig.alive or (h_idx, id(pig)) in self._hand_hit_cd:
                    continue
                if getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False):
                    # Mini-Bosses & Big Bosses are immune to Chronos's Time Vanish Sphere!
                    continue
                px, py = float(pig.body.position.x), float(pig.body.position.y)
                rx, ry = px - sx, py - sy
                proj = rx * dx_h + ry * dy_h
                if 0.0 <= proj <= h_len:
                    perp = abs(rx * -dy_h + ry * dx_h)
                    if perp <= pig.radius + 14.0:
                        self._hand_hit_cd[(h_idx, id(pig))] = 0.18
                        game.particles.spawn_ring(px, py, pig.radius * 1.65, slash_col, duration=0.20, width=4, fill_alpha=65)  # type: ignore[attr-defined]
                        if pig.take_damage(pig_dmg):
                            score_val = pig.score_value
                            rad = pig.radius
                            tier = pig.tier
                            p_ang = float(pig.body.angle)
                            pig.remove_from_space()
                            game.score += score_val  # type: ignore[attr-defined]
                            game.sounds.play("star_ping", volume=0.75, cooldown=0.05)  # type: ignore[attr-defined]
                            game.time_vanishes.append(  # type: ignore[attr-defined]
                                TimeVanishEffect("pig", px, py, rad, tier=tier, score_value=score_val, angle=p_ang, duration=0.38)
                            )
                            game.particles.spawn_text(px, py - rad - 10, "TIME SLASH!", slash_col, size=19, duration=0.82)  # type: ignore[attr-defined]
                        else:
                            game.sounds.play("pig_hurt", volume=0.68, cooldown=0.10)  # type: ignore[attr-defined]

        # Track regular alive pigs inside the expanding Chrono Sphere (Bosses & Mini-Bosses resist vanish locks!)
        self.locked_pigs = []
        for pig in list(game.pigs):  # type: ignore[attr-defined]
            if not pig.alive or getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False):
                continue
            dx = float(pig.body.position.x) - sx
            dy = float(pig.body.position.y) - sy
            if dx * dx + dy * dy <= r_sq:
                self.locked_pigs.append(pig)

        # Periodic temporal pulse ring & clock-tick energy as it charges to 1.5s
        self._tick_pulse += dt
        if self._tick_pulse >= 0.25:
            self._tick_pulse = 0.0
            game.particles.spawn_ring(sx, sy, self.cur_radius, (112, 252, 244), duration=0.22, width=4, fill_alpha=24)  # type: ignore[attr-defined]
            game.particles.spawn_feathers(sx, sy, random.choice([GOLD, (92, 248, 240)]), count=2)  # type: ignore[attr-defined]

        if self.elapsed >= self.duration:
            self.detonate(game)

    def draw(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        sx = int(round(self.x - cam_x))
        sy = int(round(self.y))
        r = max(4, int(round(self.cur_radius)))
        if sx < -r - 40 or sx > SCREEN_WIDTH + r + 40:
            return

        if self.triggered_vanish:
            # Collapsing temporal implosion ring rewinding inward to nothing!
            c_t = min(1.0, self.collapse_elapsed / self.collapse_duration)
            fade = max(0.0, 1.0 - c_t)
            sz = r * 2 + 16
            sphere_s = pygame.Surface((sz, sz), pygame.SRCALPHA)
            c = sz // 2
            pygame.draw.circle(sphere_s, (128, 255, 248, int(90 * fade)), (c, c), r)
            pygame.draw.circle(sphere_s, (255, 244, 178, int(240 * fade)), (c, c), r, max(2, int(8 * fade)))
            surface.blit(sphere_s, (sx - c, sy - c))
            return

        progress = min(1.0, self.elapsed / self.duration)
        # 1. Expanding translucent Chrono Sphere dome + Celestial Clockface rim!
        sz = r * 2 + 20
        sphere_s = pygame.Surface((sz, sz), pygame.SRCALPHA)
        c = sz // 2
        hot = max(0.0, (progress - 0.72) / 0.28)
        fill_a = int(42 + 46 * progress + 55 * hot)
        pygame.draw.circle(sphere_s, (42, 206, 204, fill_a), (c, c), r)
        if r > 40:
            pygame.draw.circle(sphere_s, (148, 255, 248, int(85 + 75 * hot)), (c, c), int(r * 0.72), 2)
            pygame.draw.circle(sphere_s, (255, 226, 108, int(90 + 95 * hot)), (c, c), int(r * 0.42), 2)
        rim_col = (255, 250, 212, 240) if (hot > 0.35 and int(self.elapsed * 24) % 2 == 0) else (255, 222, 86, 230)
        pygame.draw.circle(sphere_s, rim_col, (c, c), r, 6)
        pygame.draw.circle(sphere_s, (112, 255, 246, 200), (c, c), max(4, r - 6), 2)

        spin = progress * 3.6
        for i in range(12):
            a = spin + i * (math.tau / 12.0)
            p0 = (c + int(math.cos(a) * max(4, r - 18)), c + int(math.sin(a) * max(4, r - 18)))
            p1 = (c + int(math.cos(a) * max(4, r - 3)), c + int(math.sin(a) * max(4, r - 3)))
            pygame.draw.line(sphere_s, (255, 242, 152, 225), p0, p1, 3)

        # Blazing Celestial Clock-Blade Hands with sweeping slash trails!
        h_ang = self.hour_angle
        m_ang = self.minute_angle
        for ang, h_len, sweep_dir, col_outer, col_core, blade_w in (
            (h_ang, r * 0.62, -1.0, (132, 255, 250, 235), (255, 255, 255, 245), 9.0),
            (m_ang, r * 0.92, 1.0, (255, 218, 72, 240), (255, 252, 216, 250), 7.5),
        ):
            # Translucent sweeping energy wake behind the spinning hand
            trail_pts = [(c, c)]
            for step in range(6):
                ta = ang - sweep_dir * (step * 0.11)
                trail_pts.append((c + int(math.cos(ta) * h_len), c + int(math.sin(ta) * h_len)))
            if len(trail_pts) >= 3:
                pygame.draw.polygon(sphere_s, (col_outer[0], col_outer[1], col_outer[2], 58), trail_pts)

            # Tapered blazing clock-hand sword blade
            ca, sa = math.cos(ang), math.sin(ang)
            px_v, py_v = -sa, ca
            tip = (c + int(ca * h_len), c + int(sa * h_len))
            mid_pt = (c + int(ca * h_len * 0.28), c + int(sa * h_len * 0.28))
            bl = (mid_pt[0] + int(px_v * blade_w), mid_pt[1] + int(py_v * blade_w))
            br = (mid_pt[0] - int(px_v * blade_w), mid_pt[1] - int(py_v * blade_w))
            pygame.draw.polygon(sphere_s, col_outer, [(c, c), bl, tip, br])
            pygame.draw.line(sphere_s, col_core, (c, c), tip, 3)
            pygame.draw.circle(sphere_s, col_core, tip, 5)

        arc_rect = pygame.Rect(c - r - 5, c - r - 5, (r + 5) * 2, (r + 5) * 2)
        pygame.draw.arc(sphere_s, (148, 255, 248, 235), arc_rect, math.pi * 0.5, math.pi * 0.5 + math.tau * progress, 4)

        surface.blit(sphere_s, (sx - c, sy - c))

        # 2. Glowing time-tether & target lock-on rings on EVERY pig caught inside the Chrono Sphere!
        for pig in self.locked_pigs:
            if not pig.alive:
                continue
            psx = int(round(float(pig.body.position.x) - cam_x))
            psy = int(round(float(pig.body.position.y)))
            pygame.draw.line(surface, (112, 255, 246), (sx, sy), (psx, psy), 3)
            pygame.draw.line(surface, WHITE, (sx, sy), (psx, psy), 1)
            lr = int(pig.radius + 9 + math.sin(anim_time * 18.0) * 3.0)
            pygame.draw.circle(surface, GOLD, (psx, psy), lr, 3)
            pygame.draw.circle(surface, (112, 255, 246), (psx, psy), lr + 4, 2)


class AthenaArrow:
    """Wall-penetrating Golden Arrow (Rain of Arrows & Colossal Olympian Great Arrow finale)."""

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        is_great: bool = False,
    ) -> None:
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.is_great = bool(is_great)
        self.pierce_left = 99 if is_great else 4
        self.hit_block_ids: set[int] = set()
        self.hit_pig_ids: set[int] = set()
        self.alive = True
        self.life = 0.0
        self.stuck_timer = 0.0
        self.stuck = False
        self.trail: list[tuple[float, float]] = [(self.x, self.y)]

    def update(self, dt: float, game: object, ground_y: float, world_w: float) -> None:
        if not self.alive:
            return
        self.life += dt
        if self.stuck:
            self.stuck_timer -= dt
            if self.stuck_timer <= 0.0:
                self.alive = False
            return

        # Slight acceleration for dramatic plunging feel
        self.vy += (GRAVITY * (0.45 if self.is_great else 0.25)) * dt
        prev_x, prev_y = self.x, self.y
        self.x += self.vx * dt
        self.y += self.vy * dt

        self.trail.append((self.x, self.y))
        max_trail = 10 if self.is_great else 5
        if len(self.trail) > max_trail:
            self.trail.pop(0)

        # Swept-segment piercing test along (prev -> cur) so high-speed arrows NEVER skip thin roofs!
        hit_pad_x = 34.0 if self.is_great else 12.0
        hit_pad_y = 26.0 if self.is_great else 12.0
        blk_dmg = 440.0 if self.is_great else 185.0
        pig_dmg = 460.0 if self.is_great else 245.0

        seg_dx = self.x - prev_x
        seg_dy = self.y - prev_y
        seg_len_sq = max(1.0, seg_dx * seg_dx + seg_dy * seg_dy)

        # 1. Penetrate STRAIGHT THROUGH walls & roofs!
        affectable_pigs = game.get_affectable_pigs((prev_x, prev_y))  # type: ignore[attr-defined]
        for blk in list(game.blocks):  # type: ignore[attr-defined]
            if not blk.alive or id(blk) in self.hit_block_ids:
                continue
            bx, by = float(blk.body.position.x), float(blk.body.position.y)
            t = max(0.0, min(1.0, ((bx - prev_x) * seg_dx + (by - prev_y) * seg_dy) / seg_len_sq))
            cx = prev_x + seg_dx * t
            cy = prev_y + seg_dy * t
            if abs(cx - bx) <= blk.width * 0.5 + hit_pad_x and abs(cy - by) <= blk.height * 0.5 + hit_pad_y:
                self.hit_block_ids.add(id(blk))
                self.pierce_left -= 1
                imp_x = (self.vx * 0.55) if not self.is_great else (random.uniform(-420.0, 420.0))
                imp_y = 680.0 if self.is_great else 280.0
                blk.body.apply_impulse_at_world_point((imp_x, imp_y), blk.body.position)
                game.particles.spawn_ring(cx, cy, 72.0 if self.is_great else 28.0, GOLD, duration=0.22, width=5 if self.is_great else 3, fill_alpha=60)  # type: ignore[attr-defined]
                if blk.take_damage(blk_dmg):
                    game._destroy_block(blk)  # type: ignore[attr-defined]
                else:
                    game.sounds.play_material_hit(blk.material, 0.78 if self.is_great else 0.45)  # type: ignore[attr-defined]
                if self.is_great:
                    game.particles.add_shake(12.0)  # type: ignore[attr-defined]
                if self.pierce_left <= 0:
                    self.alive = False
                    return

        # 2. Pierce exposed pigs along the arrow's path (respecting intact wall shielding!)
        for pig in list(game.pigs):  # type: ignore[attr-defined]
            if not pig.alive or id(pig) in self.hit_pig_ids:
                continue
            px, py = float(pig.body.position.x), float(pig.body.position.y)
            t = max(0.0, min(1.0, ((px - prev_x) * seg_dx + (py - prev_y) * seg_dy) / seg_len_sq))
            cx = prev_x + seg_dx * t
            cy = prev_y + seg_dy * t
            if math.hypot(cx - px, cy - py) <= pig.radius + hit_pad_x:
                if id(pig) not in affectable_pigs:
                    continue
                self.hit_pig_ids.add(id(pig))
                if pig.take_damage(pig_dmg):
                    game._destroy_pig(pig)  # type: ignore[attr-defined]

        # 3. Ground impact!
        if self.y >= ground_y - 4.0:
            self.y = ground_y - 4.0
            if self.is_great:
                self.stuck = True
                self.stuck_timer = 0.65
                game.trigger_explosion(  # type: ignore[attr-defined]
                    self.x,
                    self.y - 12.0,
                    radius=330.0,
                    force=2850.0,
                    damage=390.0,
                    shake=26.0,
                    label="OLYMPIAN GREAT ARROW!",
                )
                game.particles.spawn_beam((self.x, 0.0), (self.x, ground_y), color=GOLD, width=28, duration=0.45)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.x, self.y - 10.0, 345.0, WHITE, duration=0.45, width=10, fill_alpha=85)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.x, self.y - 10.0, 240.0, GOLD, duration=0.38, width=8, fill_alpha=75)  # type: ignore[attr-defined]
            else:
                game.particles.spawn_impact_dust(self.x, self.y, intensity=0.9)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.x, self.y, 30.0, GOLD, duration=0.18, width=3, fill_alpha=45)  # type: ignore[attr-defined]
                self.stuck = True
                self.stuck_timer = 0.25
        elif self.x < -120 or self.x > world_w + 120 or self.life > 3.5:
            self.alive = False

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if not self.alive:
            return
        sx = self.x - cam_x
        sy = self.y
        if sx < -140 or sx > SCREEN_WIDTH + 140:
            return

        ang = math.atan2(self.vy, self.vx) if math.hypot(self.vx, self.vy) > 1.0 else math.pi * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        px_v, py_v = -sa, ca

        # Glowing motion trail streak
        if len(self.trail) >= 2 and not self.stuck:
            t_pts = [(int(tx - cam_x), int(ty)) for tx, ty in self.trail]
            pygame.draw.lines(surface, (255, 224, 96), False, t_pts, 12 if self.is_great else 4)
            pygame.draw.lines(surface, WHITE, False, t_pts, 5 if self.is_great else 2)

        if self.is_great:
            # COLOSSAL OLYMPIAN GREAT ARROW (138px gleaming golden spear-arrow!)
            shaft_len = 136.0
            tip = (sx + ca * 26.0, sy + sa * 26.0)
            tail = (sx - ca * shaft_len, sy - sa * shaft_len)
            # Soft radiant aura around the colossal arrowhead
            aura = pygame.Surface((120, 120), pygame.SRCALPHA)
            pygame.draw.circle(aura, (255, 222, 86, 105), (60, 60), 54)
            pygame.draw.circle(aura, (255, 250, 212, 165), (60, 60), 30)
            surface.blit(aura, (int(tip[0] - 60), int(tip[1] - 60)))

            # Heavy golden shaft + white core sheen
            pygame.draw.line(surface, (156, 98, 16), tail, tip, 14)
            pygame.draw.line(surface, GOLD, tail, tip, 10)
            pygame.draw.line(surface, (255, 250, 210), tail, tip, 4)

            # Giant sculpted broadhead spear-tip
            h_back = (sx - ca * 24.0, sy - sa * 24.0)
            h_l = (h_back[0] + px_v * 24.0, h_back[1] + py_v * 24.0)
            h_r = (h_back[0] - px_v * 24.0, h_back[1] - py_v * 24.0)
            h_notch = (sx - ca * 12.0, sy - sa * 12.0)
            head_pts = [tip, h_l, h_notch, h_r]
            pygame.draw.polygon(surface, (255, 244, 168), head_pts)
            pygame.draw.polygon(surface, (164, 98, 14), head_pts, 3)

            # Crimson & gold winged Olympian fletching at tail!
            for side in (-1.0, 1.0):
                f1 = (tail[0] + ca * 4.0, tail[1] + sa * 4.0)
                f2 = (tail[0] - ca * 14.0 + px_v * side * 24.0, tail[1] - sa * 14.0 + py_v * side * 24.0)
                f3 = (tail[0] + ca * 26.0 + px_v * side * 18.0, tail[1] + sa * 26.0 + py_v * side * 18.0)
                f4 = (tail[0] + ca * 34.0, tail[1] + sa * 34.0)
                pygame.draw.polygon(surface, (226, 46, 54), [f1, f2, f3, f4])
                pygame.draw.polygon(surface, GOLD, [f1, f2, f3, f4], 2)
        else:
            # Sleek glowing wall-piercing Golden War Arrow!
            shaft_len = 46.0
            tip = (sx + ca * 12.0, sy + sa * 12.0)
            tail = (sx - ca * shaft_len, sy - sa * shaft_len)
            pygame.draw.line(surface, (164, 102, 18), tail, tip, 5)
            pygame.draw.line(surface, GOLD, tail, tip, 3)
            pygame.draw.line(surface, WHITE, tail, tip, 1)
            # Razor golden arrowhead
            hb = (sx - ca * 4.0, sy - sa * 4.0)
            hl = (hb[0] + px_v * 7.0, hb[1] + py_v * 7.0)
            hr = (hb[0] - px_v * 7.0, hb[1] - py_v * 7.0)
            pygame.draw.polygon(surface, (255, 248, 188), [tip, hl, (sx - ca * 1.0, sy - sa * 1.0), hr])
            pygame.draw.polygon(surface, (152, 92, 14), [tip, hl, (sx - ca * 1.0, sy - sa * 1.0), hr], 1)
            # Feather fletching
            for side in (-1.0, 1.0):
                p0 = (tail[0] + ca * 2.0, tail[1] + sa * 2.0)
                p1 = (tail[0] - ca * 5.0 + px_v * side * 7.0, tail[1] - sa * 5.0 + py_v * side * 7.0)
                p2 = (tail[0] + ca * 10.0 + px_v * side * 5.0, tail[1] + sa * 10.0 + py_v * side * 5.0)
                p3 = (tail[0] + ca * 13.0, tail[1] + sa * 13.0)
                pygame.draw.polygon(surface, (232, 54, 58), [p0, p1, p2, p3])


class VoidVanishEffect:
    """Gojo Limitless / Hollow Purple cosmic pig-erasure animation (shrinks into glowing singularity)."""

    def __init__(
        self,
        x: float,
        y: float,
        radius: float,
        tier: str,
        score_value: int,
        purple: bool = False,
        angle: float = 0.0,
    ) -> None:
        self.x = float(x)
        self.y = float(y)
        self.radius = float(radius)
        self.tier = tier
        self.score_value = int(score_value)
        self.purple = bool(purple)
        self.angle = float(angle)
        self.elapsed = 0.0
        self.duration = 0.44
        self.alive = True

    def update(self, dt: float) -> bool:
        if not self.alive:
            return False
        self.elapsed += dt
        self.angle += (11.5 if self.purple else 9.0) * dt
        self.y -= 24.0 * dt
        if self.elapsed >= self.duration:
            self.alive = False
            return True
        return False

    def draw(self, surface: pygame.Surface, cam_x: float) -> None:
        if not self.alive:
            return
        sx = int(round(self.x - cam_x))
        sy = int(round(self.y))
        if sx < -160 or sx > SCREEN_WIDTH + 160:
            return
        t = min(1.0, self.elapsed / max(0.01, self.duration))
        c_main = (196, 76, 255) if self.purple else (112, 232, 255)
        c_sub = (255, 138, 255) if self.purple else (164, 146, 255)

        # Collapsing cosmic singularity rings
        ring_r = max(4, int(self.radius * (2.5 - t * 1.9)))
        ring_s = pygame.Surface((ring_r * 2 + 16, ring_r * 2 + 16), pygame.SRCALPHA)
        rc = ring_r + 8
        a_ring = int(235 * (1.0 - t * 0.4))
        pygame.draw.circle(ring_s, (*c_main, int(a_ring * 0.45)), (rc, rc), ring_r)
        pygame.draw.circle(ring_s, (*c_main, a_ring), (rc, rc), ring_r, 3)
        pygame.draw.circle(ring_s, (*c_sub, a_ring), (rc, rc), max(3, int(ring_r * 0.65)), 2)
        surface.blit(ring_s, (sx - rc, sy - rc))

        # Shrinking pig sprite drawn into the Limitless void
        scale = max(0.08, (1.0 - t) ** 1.45)
        alpha = max(0, int(255 * ((1.0 - t) ** 1.15)))
        if alpha > 8:
            box = int(self.radius * 4.4) + 20
            mid = box // 2
            tmp = pygame.Surface((box, box), pygame.SRCALPHA)
            draw_pig_artwork(
                tmp,
                self.tier,
                mid,
                mid,
                self.radius,
                angle_rad=self.angle,
                damage_stage=1,
                panic=True,
                anim_phase=self.elapsed * 18.0,
                hit_flash=0.5 * t,
                frost_tint=0.0 if self.purple else 1.0,
            )
            nw = max(2, int(round(box * scale)))
            nh = max(2, int(round(box * scale)))
            scaled = pygame.transform.smoothscale(tmp, (nw, nh))
            scaled.set_alpha(alpha)
            surface.blit(scaled, scaled.get_rect(center=(sx, sy)))

        # Blinding pinpoint cosmic flash right as the pig vanishes!
        if t > 0.56:
            ft = (t - 0.56) / 0.44
            star_r = int(self.radius * 1.65 * math.sin(ft * math.pi))
            if star_r > 2:
                pygame.draw.line(surface, WHITE, (sx - star_r, sy), (sx + star_r, sy), 3)
                pygame.draw.line(surface, WHITE, (sx, sy - star_r), (sx, sy + star_r), 3)
                pygame.draw.circle(surface, c_main, (sx, sy), max(3, star_r // 3))


def _draw_infinity_symbol(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    color: tuple[int, int, int] | tuple[int, int, int, int],
    width: int = 3,
) -> None:
    """Draw a smooth procedural mathematical infinity lemniscate (∞)."""
    pts: list[tuple[float, float]] = []
    steps = 36
    for i in range(steps + 1):
        t = (i / steps) * math.tau
        denom = 1.0 + math.sin(t) ** 2
        x = cx + (rx * math.cos(t)) / denom
        y = cy + (ry * math.sin(t) * math.cos(t)) / denom
        pts.append((x, y))
    if len(pts) >= 2:
        pygame.draw.lines(surface, color, True, pts, width)


def _draw_jjk_collab_header(
    surface: pygame.Surface,
    cx: float,
    cy: float,
    accent: tuple[int, int, int],
    alpha: int = 255,
) -> None:
    """Draw the sleek glowing 'COSMIC BIRD X JUJUTSU KAISEN' collab badge atop overhead Domain cards."""
    if alpha <= 8:
        return
    txt = render_outlined_text(
        "COSMIC BIRD X JUJUTSU KAISEN",
        get_font(12, bold=True),
        WHITE,
        outline_color=(14, 12, 26),
        outline_width=2,
    )
    pw = txt.get_width() + 26
    ph = 24
    pill = pygame.Surface((pw + 8, ph + 8), pygame.SRCALPHA)
    r = pygame.Rect(4, 4, pw, ph)
    pygame.draw.rect(pill, (*accent, int(72 * (alpha / 255.0))), r.inflate(6, 6), border_radius=12)
    pygame.draw.rect(pill, (12, 10, 26, int(236 * (alpha / 255.0))), r, border_radius=10)
    pygame.draw.rect(pill, (*accent, int(240 * (alpha / 255.0))), r, 2, border_radius=10)
    # Tiny glowing corner diamonds
    pygame.draw.circle(pill, (*GOLD, alpha), (12, ph // 2 + 4), 2)
    pygame.draw.circle(pill, (*GOLD, alpha), (pw - 4, ph // 2 + 4), 2)
    if alpha < 255:
        txt.set_alpha(alpha)
    pill.blit(txt, txt.get_rect(center=r.center))
    surface.blit(pill, pill.get_rect(center=(int(cx), int(cy))))


_FS_RGB_POOL: dict[int, pygame.Surface] = {}
_FS_RGBA_POOL: dict[int, pygame.Surface] = {}
_FS_RGB_RING_IDX = 0
_FS_RGBA_RING_IDX = 0
_FX_SPRITE_CACHE: dict[tuple, pygame.Surface] = {}
_SHRINE_TOTEM_CACHE: pygame.Surface | None = None
_SKILL_CARD_SHELL_CACHE: dict[tuple, pygame.Surface] = {}
_SKILL_CARD_SHELL_CACHE_MAX = 160


def _get_fs_rgb(slot: int = 0) -> pygame.Surface:
    s = _FS_RGB_POOL.get(slot)
    if s is None:
        s = fast_convert(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)))
        _FS_RGB_POOL[slot] = s
    s.set_alpha(None)
    return s


def _get_fs_rgba(slot: int = 0) -> pygame.Surface:
    s = _FS_RGBA_POOL.get(slot)
    if s is None:
        s = fast_convert_alpha(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA))
        _FS_RGBA_POOL[slot] = s
    s.set_alpha(255)
    s.fill((0, 0, 0, 0))
    return s


def _next_fs_rgb() -> pygame.Surface:
    """Return a display-native reusable 1280x720 RGB scratch surface from an 8-slot ring pool."""
    global _FS_RGB_RING_IDX
    slot = 10 + (_FS_RGB_RING_IDX & 7)
    _FS_RGB_RING_IDX += 1
    return _get_fs_rgb(slot)


def _next_fs_rgba() -> pygame.Surface:
    """Return a cleared display-native reusable 1280x720 SRCALPHA scratch surface from an 8-slot ring pool."""
    global _FS_RGBA_RING_IDX
    slot = 10 + (_FS_RGBA_RING_IDX & 7)
    _FS_RGBA_RING_IDX += 1
    return _get_fs_rgba(slot)


def _get_fx_cloud_sprite(w: int, h: int, c1: tuple[int, int, int, int], c2: tuple[int, int, int, int] | None = None) -> pygame.Surface:
    """Return a cached display-native cloud/mist ellipse sprite (avoids full-screen SRCALPHA passes)."""
    key = ("cld", w, h, c1, c2)
    s = _FX_SPRITE_CACHE.get(key)
    if s is None:
        if len(_FX_SPRITE_CACHE) >= 96:
            _FX_SPRITE_CACHE.clear()
        raw = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(raw, c1, (0, 0, w, h))
        if c2 is not None and w > 52 and h > 4:
            pygame.draw.ellipse(raw, c2, (24, h // 2, w - 48, h // 2))
        s = fast_convert_alpha(raw)
        _FX_SPRITE_CACHE[key] = s
    return s


def _blit_fs_tint(surface: pygame.Surface, rgb: tuple[int, int, int], alpha: int) -> None:
    if alpha <= 2:
        return
    s = _get_fs_rgb(99)
    s.fill(rgb)
    s.set_alpha(max(0, min(255, int(alpha))))
    surface.blit(s, (0, 0))


def _draw_ornate_skill_card_shell(
    w: int,
    h: int,
    pad: int,
    accent: tuple[int, int, int],
    bg_col: tuple[int, int, int],
    highlighted: bool,
    locked_winner: bool,
    anim_time: float,
    card_seed: int = 0,
    emblem_y_frac: float = 0.37,
    rarity_label: str = "",
    show_pointer: bool = False,
) -> tuple[pygame.Surface, int, int, int, int]:
    """Build an ultra-ornate SSR/UR Anime Grimoire Tarot Card Shell (base shell cached -> 40x faster on mobile!).
    Returns (card_surface, mx, my, ex, ey).
    """
    cw, ch = w + pad * 2, h + pad * 2
    mx, my = cw // 2, ch // 2
    ex, ey = mx, pad + int(h * emblem_y_frac)
    br_col = GOLD if (highlighted or locked_winner) else accent

    # Cache the heavy static foil gradient + diamond lattice + gothic arch + velvet plaque + bevel frame!
    skey = (w, h, pad, accent, bg_col, bool(highlighted), bool(locked_winner), round(emblem_y_frac, 3), rarity_label)
    base_shell = _SKILL_CARD_SHELL_CACHE.get(skey)
    if base_shell is None:
        raw_s = pygame.Surface((cw, ch), pygame.SRCALPHA)
        pygame.draw.rect(raw_s, (0, 2, 12, 148), (pad + 4, pad + 6, w, h), border_radius=14)
        if highlighted or locked_winner:
            ga_out = 104 if locked_winner else 64
            ga_in = 178 if locked_winner else 118
            pygame.draw.rect(raw_s, (*accent, ga_out), (pad - 14, pad - 14, w + 28, h + 28), border_radius=20)
            pygame.draw.rect(raw_s, (*(GOLD if locked_winner else accent), ga_in), (pad - 7, pad - 7, w + 14, h + 14), border_radius=16)

        body = pygame.Surface((w, h), pygame.SRCALPHA)
        c_top = (
            min(255, int(bg_col[0] * 0.45 + accent[0] * 0.55)),
            min(255, int(bg_col[1] * 0.45 + accent[1] * 0.55)),
            min(255, int(bg_col[2] * 0.45 + accent[2] * 0.55)),
        )
        c_bot = (max(3, bg_col[0] // 2), max(4, bg_col[1] // 2), max(10, bg_col[2] // 2))
        step_y = max(2, h // 24)
        for yr in range(0, h, step_y):
            f = yr / float(max(1, h))
            if f < 0.44:
                t = f / 0.44
                c0, c1 = c_top, bg_col
            else:
                t = (f - 0.44) / 0.56
                c0, c1 = bg_col, c_bot
            rr = max(0, min(255, int(c0[0] + (c1[0] - c0[0]) * t)))
            gg = max(0, min(255, int(c0[1] + (c1[1] - c0[1]) * t)))
            bb = max(0, min(255, int(c0[2] + (c1[2] - c0[2]) * t)))
            pygame.draw.rect(body, (rr, gg, bb, 250), (0, yr, w, step_y))

        lat_step = max(14, w // 7)
        for lx_l in range(-h, w + h, lat_step):
            pygame.draw.line(body, (*accent, 20), (lx_l, 0), (lx_l + h, h), 1)
            pygame.draw.line(body, (*accent, 16), (lx_l + h, 0), (lx_l, h), 1)
        pygame.draw.polygon(body, (255, 255, 255, 20 if not highlighted else 32), [(0, 0), (w, 0), (w, int(h * 0.30)), (0, int(h * 0.48))])

        mask = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, w, h), border_radius=13)
        body.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        raw_s.blit(body, (pad, pad))

        arch_w = int(w * 0.78)
        arch_top = pad + max(10, int(h * 0.11))
        arch_bot = pad + int(h * 0.61)
        arch_pts = [
            (mx - arch_w // 2, arch_bot),
            (mx - arch_w // 2, arch_top + int(arch_w * 0.28)),
            (mx - int(arch_w * 0.34), arch_top + int(arch_w * 0.10)),
            (mx, arch_top),
            (mx + int(arch_w * 0.34), arch_top + int(arch_w * 0.10)),
            (mx + arch_w // 2, arch_top + int(arch_w * 0.28)),
            (mx + arch_w // 2, arch_bot),
        ]
        pygame.draw.polygon(raw_s, (4, 8, 22, 224), arch_pts)
        ray_r = max(16, int(min(arch_w, arch_bot - arch_top) * 0.46))
        for r_k in range(12):
            r_a = r_k * (math.tau / 12.0)
            pygame.draw.line(raw_s, (*accent, 64 if (highlighted or locked_winner) else 32), (ex, ey), (ex + math.cos(r_a) * ray_r, ey + math.sin(r_a) * ray_r), 2 if r_k % 2 == 0 else 1)
        pygame.draw.polygon(raw_s, (*br_col, 212 if (highlighted or locked_winner) else 142), arch_pts, 2)

        er_ped = max(14, int(min(w, h) * 0.24))
        pygame.draw.circle(raw_s, (*accent, 58 if (highlighted or locked_winner) else 30), (ex, ey), int(er_ped * 1.22))
        pygame.draw.circle(raw_s, (*accent, 226 if highlighted else 156), (ex, ey), er_ped, 2)
        for off_s in (0.0, math.pi / 3.0):
            tri = [(ex + math.cos(off_s + k * (math.tau / 3.0)) * (er_ped * 0.90), ey + math.sin(off_s + k * (math.tau / 3.0)) * (er_ped * 0.90)) for k in range(3)]
            pygame.draw.polygon(raw_s, (*br_col, 118), tri, 1)

        div_y = arch_bot + 2
        plaque_r = pygame.Rect(pad + 9, div_y + 3, w - 18, max(20, (pad + h - 9) - (div_y + 3)))
        pygame.draw.rect(raw_s, (5, 9, 24, 226), plaque_r, border_radius=8)
        pygame.draw.rect(raw_s, (*br_col, 196 if (highlighted or locked_winner) else 128), plaque_r, 1, border_radius=8)

        body_r = pygame.Rect(pad, pad, w, h)
        inner_r = body_r.inflate(-8, -8)
        pygame.draw.rect(raw_s, (*accent, 186 if (highlighted or locked_winner) else 124), inner_r, 1, border_radius=9)
        bcol = GOLD if locked_winner else (accent if highlighted else (92, 112, 148))
        bw = 4 if locked_winner else (3 if highlighted else 2)
        pygame.draw.rect(raw_s, bcol, body_r, bw, border_radius=13)
        if locked_winner or highlighted:
            pygame.draw.rect(raw_s, WHITE, body_r.inflate(-2, -2), 1, border_radius=12)

        blen = max(8, int(min(w, h) * 0.12))
        for bx_c, by_c, dx_c, dy_c in (
            (pad + 6, pad + 6, 1, 1),
            (pad + w - 6, pad + 6, -1, 1),
            (pad + 6, pad + h - 6, 1, -1),
            (pad + w - 6, pad + h - 6, -1, -1),
        ):
            pygame.draw.lines(raw_s, br_col, False, [(bx_c, by_c + dy_c * blen), (bx_c, by_c), (bx_c + dx_c * blen, by_c)], 2)
            gx, gy = bx_c + dx_c * 3, by_c + dy_c * 3
            pygame.draw.polygon(raw_s, WHITE if locked_winner else br_col, [(gx, gy - 3), (gx + 3, gy), (gx, gy + 3), (gx - 3, gy)])

        pygame.draw.line(raw_s, (*br_col, 196), (pad + 10, div_y), (mx - 9, div_y), 2)
        pygame.draw.line(raw_s, (*br_col, 196), (mx + 9, div_y), (pad + w - 10, div_y), 2)
        pygame.draw.polygon(raw_s, WHITE if locked_winner else br_col, [(mx, div_y - 5), (mx + 5, div_y), (mx, div_y + 5), (mx - 5, div_y)])
        pygame.draw.polygon(raw_s, br_col, [(pad + 2, div_y - 4), (pad + 9, div_y), (pad + 2, div_y + 4)])
        pygame.draw.polygon(raw_s, br_col, [(pad + w - 2, div_y - 4), (pad + w - 9, div_y), (pad + w - 2, div_y + 4)])

        if rarity_label:
            rf = get_font(max(7, min(10, int(w * 0.068))), bold=True)
            is_sel = rarity_label == "SELECTED!"
            rt = rf.render(rarity_label, True, (12, 16, 36) if is_sel else (GOLD if (highlighted or locked_winner) else accent))
            pr = rt.get_rect(center=(mx, pad + 8)).inflate(16, 5)
            pygame.draw.rect(raw_s, GOLD if is_sel else (6, 10, 26, 232), pr, border_radius=7)
            pygame.draw.rect(raw_s, WHITE if is_sel else (*br_col, 220), pr, 1, border_radius=7)
            raw_s.blit(rt, rt.get_rect(center=pr.center))

        base_shell = fast_convert_alpha(raw_s)
        if len(_SKILL_CARD_SHELL_CACHE) >= _SKILL_CARD_SHELL_CACHE_MAX:
            for old_k in list(_SKILL_CARD_SHELL_CACHE.keys())[: _SKILL_CARD_SHELL_CACHE_MAX // 4]:
                _SKILL_CARD_SHELL_CACHE.pop(old_k, None)
        _SKILL_CARD_SHELL_CACHE[skey] = base_shell

    card_s = base_shell.copy()
    if locked_winner:
        for ri in range(12):
            ra = anim_time * 4.6 + ri * (math.tau / 12.0)
            r_out = max(w, h) * (0.80 if ri % 2 == 0 else 0.62)
            p1 = (mx + math.cos(ra) * (w * 0.36), my + math.sin(ra) * (h * 0.36))
            p2 = (mx + math.cos(ra) * r_out, my + math.sin(ra) * r_out)
            pygame.draw.line(card_s, (255, 246, 186, 238) if ri % 2 == 0 else (*accent, 218), p1, p2, 3 if ri % 2 == 0 else 2)
    if show_pointer and (highlighted or locked_winner):
        bob = int(math.sin(anim_time * 14.0) * 3.0)
        py_arr = pad - 12 + bob
        arrow = [(mx, py_arr + 8), (mx - 9, py_arr - 3), (mx, py_arr), (mx + 9, py_arr - 3)]
        pygame.draw.polygon(card_s, GOLD, arrow)
        pygame.draw.polygon(card_s, WHITE, arrow, 1)

    return card_s, mx, my, ex, ey


class GojoDomainEffect:
    """Cinematic Domain Expansion controller for Gojo Satoru's 3 Overpowered Skills:
    - infinite_void: Summons Limitless cosmos & vanishes half of all alive pigs.
    - modified_barriers: Removes ALL castle blocks cleanly while suspending all pigs in mid-air stasis.
    - hollow_purple: Summons Blue & Red orbs, fuses them into a gigantic Hollow Purple sphere, and fires a colossal laser!
    """

    SKILL_ORDER: tuple[str, str, str] = ("infinite_void", "modified_barriers", "hollow_purple")

    def __init__(
        self,
        gojo_bird: object,
        skill_key: str,
        origin_x: float,
        origin_y: float,
        game: object,
    ) -> None:
        self.gojo_bird = gojo_bird
        self.skill_key = skill_key  # "infinite_void" | "modified_barriers" | "hollow_purple"
        self.origin_x = max(240.0, min(WORLD_WIDTH - 240.0, float(origin_x)))
        # Keep Gojo low enough that the collab badge + 3 floating Domain cards NEVER clip behind top HUD or Boss HP Bar!
        self.origin_y = max(392.0, min(GROUND_Y - 115.0, float(origin_y)))
        self.elapsed = 0.0
        self.alive = True

        # Overhead Card Random Picker timing: 0.00->0.88s roulette spin, 0.88->1.30s jackpot lock-in!
        self.select_spin_dur = 0.88
        self.select_lock_dur = 0.42
        self.select_total = self.select_spin_dur + self.select_lock_dur
        self.target_card_idx = self.SKILL_ORDER.index(skill_key) if skill_key in self.SKILL_ORDER else 0
        # Build a 13-step cycling roulette sequence ending EXACTLY on target_card_idx!
        total_steps = 13
        start_idx = (self.target_card_idx - (total_steps - 1)) % 3
        self.picker_sequence = [(start_idx + i) % 3 for i in range(total_steps)]
        self.picker_step_idx = 0
        self.picker_active_idx = self.picker_sequence[0]
        self.picker_locked = False
        self.domain_burst_fired = False

        self.act_duration = (
            2.60 if skill_key == "infinite_void"
            else (2.32 if skill_key == "modified_barriers" else 3.05)
        )
        self.duration = self.select_total + self.act_duration

        # Shared castle bounds for dramatic framing & sweeps
        live_pigs = [p for p in game.pigs if p.alive]  # type: ignore[attr-defined]
        live_blocks = [b for b in game.blocks if b.alive]  # type: ignore[attr-defined]
        all_xs = [float(b.body.position.x) for b in live_blocks] + [float(p.body.position.x) for p in live_pigs]
        self.castle_min_x = min(all_xs) if all_xs else max(1100.0, self.origin_x + 260.0)
        self.castle_max_x = max(all_xs) if all_xs else min(WORLD_WIDTH - 120.0, self.origin_x + 900.0)
        self.castle_cx = (self.castle_min_x + self.castle_max_x) * 0.5
        if live_pigs:
            pig_ys = [float(p.body.position.y) for p in live_pigs]
            self.pig_cx = sum(float(p.body.position.x) for p in live_pigs) / len(live_pigs)
            self.pig_cy = (min(pig_ys) + max(pig_ys)) * 0.5
        else:
            self.pig_cx = self.castle_cx
            self.pig_cy = GROUND_Y - 190.0

        # Pre-generate dense cosmic starfield & radial warp streaks for Infinite Void & Hollow Purple!
        rng = random.Random(int(self.origin_x * 17 + self.origin_y * 31) + 777)
        self.stars: list[tuple[float, float, float, float]] = [
            (rng.uniform(0.0, SCREEN_WIDTH), rng.uniform(0.0, SCREEN_HEIGHT), rng.uniform(1.2, 3.8), rng.uniform(0.0, math.tau))
            for _ in range(110)
        ]
        self.warp_rays: list[tuple[float, float, float, int]] = [
            (rng.uniform(0.0, math.tau), rng.uniform(0.18, 1.0), rng.uniform(48.0, 175.0), rng.randint(0, 2))
            for _ in range(72)
        ]

        # Sakuga flash timers for Infinite Void, Modified Barriers & Hollow Purple!
        self.void_flash = 0.0
        self.barrier_flash = 0.0
        self.purple_flash = 0.0

        # Infinite Void state: pick half of regular alive pigs ONLY (Mini-Bosses & Big Bosses are IMMUNE to Vanish!)
        self.void_targets: list[object] = []
        self.void_erased = False
        if skill_key == "infinite_void" and live_pigs:
            regular_pigs = [
                p for p in live_pigs
                if not (getattr(p, "is_boss", False) or getattr(p, "is_miniboss", False))
            ]
            if regular_pigs:
                random.shuffle(regular_pigs)
                vanish_count = max(1, len(regular_pigs) // 2)
                self.void_targets = regular_pigs[:vanish_count]

        # Modified Barriers state
        self.pigs_locked = False
        self.locked_pigs: list[object] = []
        self.barrier_sfx_played = False
        self.barrier_finished = False
        self.scan_x = self.castle_min_x - 120.0

        # Hollow Purple state
        self.purple_dir = 1.0 if self.pig_cx >= self.origin_x - 60.0 else -1.0
        self.purple_muzzle_x = max(150.0, min(WORLD_WIDTH - 150.0, self.origin_x + self.purple_dir * 78.0))
        self.purple_muzzle_y = max(215.0, min(GROUND_Y - 165.0, self.origin_y))
        aim_dx = (self.pig_cx - self.purple_muzzle_x)
        if abs(aim_dx) < 180.0:
            aim_dx = self.purple_dir * 600.0
        aim_dy = self.pig_cy - self.purple_muzzle_y
        raw_ang = math.atan2(aim_dy, aim_dx)
        if self.purple_dir > 0.0:
            self.beam_angle = max(-0.55, min(0.55, raw_ang))
        else:
            rel = ((raw_ang - math.pi + math.pi) % math.tau) - math.pi
            self.beam_angle = math.pi + max(-0.55, min(0.55, rel))
        self.beam_reach = 0.0
        self.charge_sfx_played = False
        self.fusion_flashed = False
        self.beam_sfx_played = False
        self.purple_aftershock_fired = False
        self.purple_hit_blocks: set[int] = set()
        self.purple_hit_pigs: set[int] = set()
        self._trail_blue: list[tuple[float, float]] = []
        self._trail_red: list[tuple[float, float]] = []

    def camera_focus_x(self) -> float:
        """Ideal world X focus so the camera frames the overhead card picker & full Domain Expansion."""
        if self.elapsed < self.select_total:
            # Frame Gojo cleanly center-left so all 3 overhead picker cards are in crisp focus!
            return self.origin_x
        t_act = self.elapsed - self.select_total
        if self.skill_key == "infinite_void":
            if t_act < 0.50:
                p = t_act / 0.50
                return self.origin_x + (self.castle_cx - self.origin_x) * p
            return self.castle_cx
        if self.skill_key == "modified_barriers":
            if t_act < 0.48:
                p = t_act / 0.48
                return self.origin_x + (self.castle_min_x - self.origin_x) * p
            return max(self.castle_min_x, min(self.castle_max_x, self.scan_x))
        # Hollow Purple: frame Gojo during Blue+Red fusion, then frame BOTH the colossal Origin Sphere & Castle in one epic shot!
        if t_act < 1.60:
            return self.origin_x + self.purple_dir * 165.0
        t_pan = min(1.0, (t_act - 1.60) / 0.45)
        start_x = self.origin_x + self.purple_dir * 165.0
        # Keep the Origin Singularity Sphere visible (~210px from left edge) while showcasing the entire castle beam!
        target_x = min(self.castle_cx, self.purple_muzzle_x + self.purple_dir * 450.0) if self.purple_dir > 0.0 else max(self.castle_cx, self.purple_muzzle_x + self.purple_dir * 450.0)
        return start_x + (target_x - start_x) * t_pan

    def _hover_gojo(self, dt: float) -> None:
        gb = self.gojo_bird
        if getattr(gb, "alive", False) and getattr(gb, "body", None) is not None:
            cur_x = float(gb.body.position.x)
            cur_y = float(gb.body.position.y)
            target_y = self.origin_y + math.sin(self.elapsed * 5.0) * 5.0
            nx = cur_x + (self.origin_x - cur_x) * min(1.0, dt * 10.0)
            ny = cur_y + (target_y - cur_y) * min(1.0, dt * 10.0)
            gb.body.position = (nx, ny)
            gb.body.velocity = (0.0, 0.0)
            gb.body.angular_velocity = 0.0
            gb.body.angle = 0.0
            gb.x, gb.y = nx, ny

    def _blue_red_positions(self) -> tuple[tuple[float, float], tuple[float, float]]:
        """Return world (blue_pos, red_pos) during Hollow Purple charge & spiraling fusion."""
        t_act = max(0.0, self.elapsed - self.select_total)
        mx, my = self.purple_muzzle_x, self.purple_muzzle_y
        if t_act < 1.18:
            # Materializing and hovering dynamically on opposite flanks of Gojo!
            t = max(0.0, min(1.0, (t_act - 0.42) / 0.76))
            sep = 112.0 - t * 10.0
            bob = math.sin(self.elapsed * 7.5) * 9.0
            bx = self.origin_x - sep
            by = self.origin_y - 26.0 + bob
            rx = self.origin_x + sep
            ry = self.origin_y - 26.0 - bob
            return (bx, by), (rx, ry)
        # Rapid spiral convergence into the fusion point (mx, my)!
        t = max(0.0, min(1.0, (t_act - 1.18) / 0.46))
        eased = t * t
        radius = 104.0 * (1.0 - eased)
        spin = math.pi + eased * math.pi * 2.4
        cx = self.origin_x + (mx - self.origin_x) * eased
        cy = (self.origin_y - 26.0) + (my - (self.origin_y - 26.0)) * eased
        bx = cx + math.cos(spin) * radius
        by = cy + math.sin(spin) * radius * 0.62
        rx = cx - math.cos(spin) * radius
        ry = cy - math.sin(spin) * radius * 0.62
        return (bx, by), (rx, ry)

    def update(self, dt: float, game: object) -> None:
        if not self.alive:
            return
        self.elapsed += dt
        self._hover_gojo(dt)
        if self.void_flash > 0.0:
            self.void_flash = max(0.0, self.void_flash - dt)
        if self.barrier_flash > 0.0:
            self.barrier_flash = max(0.0, self.barrier_flash - dt)
        if self.purple_flash > 0.0:
            self.purple_flash = max(0.0, self.purple_flash - dt)

        # PHASE 0: Overhead Random Card Picker Roulette (0.00s -> 1.30s)
        if self.elapsed < self.select_spin_dur:
            u = min(1.0, self.elapsed / max(0.01, self.select_spin_dur))
            # Smooth decelerating roulette easing (fast start -> suspenseful slow-down onto winner!)
            eased_u = 1.0 - (1.0 - u) ** 2.15
            new_step = min(len(self.picker_sequence) - 1, int(eased_u * (len(self.picker_sequence) - 1)))
            if new_step != self.picker_step_idx:
                self.picker_step_idx = new_step
                self.picker_active_idx = self.picker_sequence[new_step]
                game.sounds.play("ui_click", volume=0.72, cooldown=0.025)  # type: ignore[attr-defined]
            return

        # Lock-in Jackpot Flash at t = select_spin_dur!
        if not self.picker_locked:
            self.picker_locked = True
            self.picker_step_idx = len(self.picker_sequence) - 1
            self.picker_active_idx = self.target_card_idx
            accent = (
                (116, 234, 255)
                if self.skill_key == "infinite_void"
                else ((108, 248, 214) if self.skill_key == "modified_barriers" else (212, 92, 255))
            )
            cy_card = self.origin_y - 108.0
            game.sounds.play("star_ping", volume=0.95, cooldown=0.0)  # type: ignore[attr-defined]
            game.particles.spawn_ring(self.origin_x, cy_card, 145.0, WHITE, duration=0.34, width=8, fill_alpha=105)  # type: ignore[attr-defined]
            game.particles.spawn_ring(self.origin_x, cy_card, 215.0, accent, duration=0.42, width=8, fill_alpha=75)  # type: ignore[attr-defined]
            game.particles.spawn_feathers(self.origin_x, cy_card, accent, count=14)  # type: ignore[attr-defined]
            game.particles.add_shake(10.0)  # type: ignore[attr-defined]

        if self.elapsed < self.select_total:
            return

        # PHASE 1+: Execute Selected Domain Expansion!
        t_act = self.elapsed - self.select_total
        if not self.domain_burst_fired:
            self.domain_burst_fired = True
            accent = (
                (116, 234, 255)
                if self.skill_key == "infinite_void"
                else ((108, 248, 214) if self.skill_key == "modified_barriers" else (206, 84, 255))
            )
            if self.skill_key == "infinite_void":
                self.void_flash = 0.24
            elif self.skill_key == "modified_barriers":
                self.barrier_flash = 0.18
            game.particles.spawn_ring(self.origin_x, self.origin_y, 280.0, WHITE, duration=0.40, width=10, fill_alpha=95)  # type: ignore[attr-defined]
            game.particles.spawn_ring(self.origin_x, self.origin_y, 410.0, accent, duration=0.48, width=10, fill_alpha=75)  # type: ignore[attr-defined]
            game.particles.add_shake(18.0)  # type: ignore[attr-defined]

        if self.skill_key == "infinite_void":
            # Gently hold targeted pigs shivering inside cosmic Limitless rings before erasure!
            if 0.45 <= t_act < 1.48:
                for p in self.void_targets:
                    if getattr(p, "alive", False) and getattr(p, "body", None) is not None:
                        p.panic = True
                        p.body.apply_force_at_world_point((0.0, -GRAVITY * 1.02 * p.body.mass), p.body.position)
                        p.body.velocity = (float(p.body.velocity.x) * 0.90, float(p.body.velocity.y) * 0.90)

            # At t_act=1.48s: ERASE half of all regular pigs simultaneously into Limitless Void stardust!
            if t_act >= 1.48 and not self.void_erased:
                self.void_erased = True
                self.void_flash = 0.30
                game.sounds.play("gojo_void", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.add_shake(24.0)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.castle_cx, self.pig_cy, 560.0, (116, 234, 255), duration=0.55, width=13, fill_alpha=82)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.castle_cx, self.pig_cy, 380.0, WHITE, duration=0.42, width=9, fill_alpha=98)  # type: ignore[attr-defined]
                erased_n = 0
                for pig in list(self.void_targets):
                    if not getattr(pig, "alive", False):
                        continue
                    if getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False):
                        continue
                    px, py = float(pig.body.position.x), float(pig.body.position.y)
                    rad = pig.radius
                    tier = pig.tier
                    sval = pig.score_value
                    ang = float(pig.body.angle)
                    pig.remove_from_space()
                    game.score += sval  # type: ignore[attr-defined]
                    game.void_vanishes.append(VoidVanishEffect(px, py, rad, tier, sval, purple=False, angle=ang))  # type: ignore[attr-defined]
                    erased_n += 1
                # Show clear golden ward feedback on any Mini-Boss or Big Boss resisting Infinite Void vanish!
                for bp in list(game.pigs):  # type: ignore[attr-defined]
                    if getattr(bp, "alive", False) and (getattr(bp, "is_boss", False) or getattr(bp, "is_miniboss", False)):
                        bpx, bpy = float(bp.body.position.x), float(bp.body.position.y)
                        game.particles.spawn_ring(bpx, bpy, bp.radius * 1.9, GOLD, duration=0.45, width=5, fill_alpha=54)  # type: ignore[attr-defined]
                        game.particles.spawn_text(bpx, bpy - bp.radius - 18, "IMMUNE TO VANISH!", GOLD, size=22, duration=1.20)  # type: ignore[attr-defined]
                lbl = f"UNLIMITED VOID! ({erased_n} ERASED)" if erased_n > 0 else "UNLIMITED VOID — BOSS IMMUNE!"
                game.particles.spawn_text(self.castle_cx, max(275.0, self.pig_cy - 65.0), lbl, (148, 242, 255), size=30, duration=1.35)  # type: ignore[attr-defined]

        elif self.skill_key == "modified_barriers":
            # Step 1 (t_act=0.36s): Lock EVERY alive pig in glowing Hexagonal Stasis Prisms BEFORE any block moves!
            if t_act >= 0.36 and not self.pigs_locked:
                self.pigs_locked = True
                for pig in list(game.pigs):  # type: ignore[attr-defined]
                    if pig.alive:
                        pig.apply_barrier_suspension()
                        if pig not in self.locked_pigs:
                            self.locked_pigs.append(pig)
                        px, py = float(pig.body.position.x), float(pig.body.position.y)
                        game.particles.spawn_ring(px, py, pig.radius * 2.6, (108, 248, 232), duration=0.36, width=6, fill_alpha=62)  # type: ignore[attr-defined]
                game.sounds.play("star_ping", volume=0.92, cooldown=0.0)  # type: ignore[attr-defined]

            # Step 2 (0.50s -> 1.38s): Sweep Curved Spatial Barrier Wave across castle & dematerialize ALL blocks cleanly!
            if t_act >= 0.50 and not self.barrier_finished:
                if not self.barrier_sfx_played:
                    self.barrier_sfx_played = True
                    game.sounds.play("gojo_barrier", volume=0.98, cooldown=0.0)  # type: ignore[attr-defined]
                    game.particles.add_shake(14.0)  # type: ignore[attr-defined]
                sweep_t = min(1.0, (t_act - 0.50) / 0.86)
                self.scan_x = (self.castle_min_x - 110.0) + (self.castle_max_x - self.castle_min_x + 280.0) * sweep_t

                for pig in game.pigs:  # type: ignore[attr-defined]
                    if pig.alive and not pig.barrier_suspended:
                        pig.apply_barrier_suspension()
                        if pig not in self.locked_pigs:
                            self.locked_pigs.append(pig)

                for blk in list(game.blocks):  # type: ignore[attr-defined]
                    if not blk.alive:
                        continue
                    bx, by = float(blk.body.position.x), float(blk.body.position.y)
                    if bx <= self.scan_x or sweep_t >= 1.0:
                        bw, bh = blk.width, blk.height
                        sval = blk.score_value
                        blk.remove_from_space()
                        game.score += sval  # type: ignore[attr-defined]
                        game.particles.spawn_barrier_dissolve(bx, by, bw, bh)  # type: ignore[attr-defined]

                for flg in list(game.flags):  # type: ignore[attr-defined]
                    if flg.alive and (flg.x <= self.scan_x or sweep_t >= 1.0):
                        flg.alive = False
                        game.particles.spawn_ring(flg.x, flg.y - 16.0, 28.0, (124, 244, 255), duration=0.24, width=3, fill_alpha=50)  # type: ignore[attr-defined]

                if sweep_t >= 1.0:
                    self.barrier_finished = True
                    self.barrier_flash = 0.22
                    game.particles.add_shake(16.0)  # type: ignore[attr-defined]
                    game.particles.spawn_ring(self.castle_cx, GROUND_Y - 180.0, 460.0, (108, 248, 232), duration=0.48, width=10, fill_alpha=64)  # type: ignore[attr-defined]
                    game.particles.spawn_text(self.castle_cx, 290.0, "BARRIERS PURGED!", (128, 252, 236), size=28, duration=1.15)  # type: ignore[attr-defined]

        elif self.skill_key == "hollow_purple":
            # Stage 2: Lapse Blue & Reversal Red manifestation + spiral collision!
            if 0.38 <= t_act < 1.66:
                if not self.charge_sfx_played:
                    self.charge_sfx_played = True
                    game.sounds.play("gojo_purple_charge", volume=0.96, cooldown=0.0)  # type: ignore[attr-defined]
                bpos, rpos = self._blue_red_positions()
                self._trail_blue.append(bpos)
                self._trail_red.append(rpos)
                if len(self._trail_blue) > 18:
                    self._trail_blue.pop(0)
                if len(self._trail_red) > 18:
                    self._trail_red.pop(0)
                if random.random() < 0.62:
                    game.particles.spawn_lightning(bpos, rpos, color=random.choice([(92, 198, 255), (255, 76, 98), (218, 108, 255), WHITE]))  # type: ignore[attr-defined]

            # Stage 3 (t_act=1.66s): MAPPA Sakuga Fusion Flash into Gigantic Hollow Purple Imaginary-Mass Sphere!
            if t_act >= 1.66 and not self.fusion_flashed:
                self.fusion_flashed = True
                self.purple_flash = 0.30
                mx, my = self.purple_muzzle_x, self.purple_muzzle_y
                game.particles.add_shake(28.0)  # type: ignore[attr-defined]
                game.particles.spawn_ring(mx, my, 330.0, WHITE, duration=0.40, width=13, fill_alpha=125)  # type: ignore[attr-defined]
                game.particles.spawn_ring(mx, my, 260.0, (192, 68, 255), duration=0.46, width=12, fill_alpha=98)  # type: ignore[attr-defined]
                game.particles.spawn_ring(mx, my, 185.0, (255, 92, 248), duration=0.36, width=9, fill_alpha=88)  # type: ignore[attr-defined]
                lbl_x = mx + self.purple_dir * 380.0
                game.particles.spawn_text(lbl_x, max(288.0, my - 118.0), "IMAGINARY TECHNIQUE: HOLLOW PURPLE!", (234, 152, 255), size=28, duration=1.35)  # type: ignore[attr-defined]

            # Stage 4 (t_act=1.74s -> 3.05s): GIGANTIC HOLLOW PURPLE IMAGINARY-MASS ANNIHILATION LASER!
            if t_act >= 1.74:
                if not self.beam_sfx_played:
                    self.beam_sfx_played = True
                    game.sounds.play("gojo_purple_beam", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                self.beam_reach = min(2600.0, self.beam_reach + 4600.0 * dt)
                if t_act < 2.68:
                    game.particles.add_shake(15.0)  # type: ignore[attr-defined]

                mx, my = self.purple_muzzle_x, self.purple_muzzle_y
                dx = math.cos(self.beam_angle)
                dy = math.sin(self.beam_angle)
                if t_act <= 2.68:
                    for blk in list(game.blocks):  # type: ignore[attr-defined]
                        if not blk.alive or id(blk) in self.purple_hit_blocks:
                            continue
                        bx, by = float(blk.body.position.x), float(blk.body.position.y)
                        proj = (bx - mx) * dx + (by - my) * dy
                        if -80.0 <= proj <= self.beam_reach:
                            perp = abs(-(bx - mx) * dy + (by - my) * dx)
                            if perp <= 210.0 + max(blk.width, blk.height) * 0.35:
                                self.purple_hit_blocks.add(id(blk))
                                sval = blk.score_value
                                blk.remove_from_space()
                                game.score += sval  # type: ignore[attr-defined]
                                game.particles.spawn_hollow_purple_impact(bx, by, radius=max(28.0, blk.width * 0.28))  # type: ignore[attr-defined]

                    for pig in list(game.pigs):  # type: ignore[attr-defined]
                        if not pig.alive or id(pig) in self.purple_hit_pigs:
                            continue
                        px, py = float(pig.body.position.x), float(pig.body.position.y)
                        proj = (px - mx) * dx + (py - my) * dy
                        if -90.0 <= proj <= self.beam_reach:
                            perp = abs(-(px - mx) * dy + (py - my) * dx)
                            if perp <= 255.0 + pig.radius:
                                self.purple_hit_pigs.add(id(pig))
                                rad = pig.radius
                                if getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False):
                                    chunk = pig.max_hp * (0.28 if pig.is_boss else 0.48)
                                    game.particles.spawn_hollow_purple_impact(px, py, radius=rad * 1.55)  # type: ignore[attr-defined]
                                    game.particles.spawn_text(px, py - rad - 18, f"PURPLE -{int(chunk):,}!", (228, 132, 255), size=25, duration=1.15)  # type: ignore[attr-defined]
                                    if pig.take_damage(chunk, raw_percent=True):
                                        game._destroy_pig(pig)  # type: ignore[attr-defined]
                                    continue
                                tier = pig.tier
                                sval = pig.score_value
                                ang = float(pig.body.angle)
                                pig.remove_from_space()
                                game.score += sval  # type: ignore[attr-defined]
                                game.void_vanishes.append(VoidVanishEffect(px, py, rad, tier, sval, purple=True, angle=ang))  # type: ignore[attr-defined]
                                game.particles.spawn_hollow_purple_impact(px, py, radius=rad * 1.55)  # type: ignore[attr-defined]

                # Secondary Imaginary-Mass Spatial Rupture Wave at t_act=2.24s (deals clean aftershock to surviving Bosses!)
                if t_act >= 2.24 and not self.purple_aftershock_fired:
                    self.purple_aftershock_fired = True
                    game.particles.add_shake(20.0)  # type: ignore[attr-defined]
                    game.particles.spawn_ring(self.castle_cx, self.pig_cy, 440.0, (212, 86, 255), duration=0.45, width=11, fill_alpha=72)  # type: ignore[attr-defined]
                    for pig in list(game.pigs):  # type: ignore[attr-defined]
                        if pig.alive and (getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False)):
                            px, py = float(pig.body.position.x), float(pig.body.position.y)
                            proj = (px - mx) * dx + (py - my) * dy
                            perp = abs(-(px - mx) * dy + (py - my) * dx)
                            if -90.0 <= proj <= self.beam_reach and perp <= 275.0 + pig.radius:
                                aft = pig.max_hp * (0.14 if pig.is_boss else 0.24)
                                game.particles.spawn_hollow_purple_impact(px, py, radius=pig.radius * 1.4)  # type: ignore[attr-defined]
                                if pig.take_damage(aft, raw_percent=True):
                                    game._destroy_pig(pig)  # type: ignore[attr-defined]

        if self.elapsed >= self.duration:
            self.alive = False

    def _envelope(self) -> float:
        """Smooth [0, 1] fade-in / fade-out envelope for the active Domain backdrop (after card pick)."""
        if self.elapsed < self.select_total:
            return 0.0
        t_act = self.elapsed - self.select_total
        if t_act < 0.32:
            return t_act / 0.32
        rem = self.duration - self.elapsed
        if rem < 0.45:
            return max(0.0, rem / 0.45)
        return 1.0

    def draw_backdrop(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        """Draw God-Tier MAPPA Domain Expansion cosmos transformation BEHIND castles & birds.
        Uses opaque RGB canvas + BLEND_RGB_ADD + separate SRCALPHA layers (ZERO SRCALPHA alpha-overwrite cutouts!).
        """
        if not self.alive:
            return

        # Subtle dramatic cursed-energy dim during the overhead random card picker phase!
        if self.elapsed < self.select_total:
            sel_env = min(1.0, self.elapsed / 0.22)
            _blit_fs_tint(surface, (6, 10, 28), int(124 * sel_env))
            return

        env = self._envelope()
        if env <= 0.01:
            return
        t_act = self.elapsed - self.select_total

        sky = _get_fs_rgb(0)
        add_s = _get_fs_rgb(1)
        add_s.fill((0, 0, 0))

        def _fill_grad(c_top: tuple[int, int, int], c_mid: tuple[int, int, int], c_bot: tuple[int, int, int], target: pygame.Surface | None = None) -> None:
            dst = sky if target is None else target
            step = 8
            for gy in range(0, SCREEN_HEIGHT, step):
                f = gy / float(SCREEN_HEIGHT)
                if f < 0.52:
                    u = f / 0.52
                    c0, c1 = c_top, c_mid
                else:
                    u = (f - 0.52) / 0.48
                    c0, c1 = c_mid, c_bot
                cr = int(c0[0] + (c1[0] - c0[0]) * u)
                cg = int(c0[1] + (c1[1] - c0[1]) * u)
                cb = int(c0[2] + (c1[2] - c0[2]) * u)
                pygame.draw.rect(dst, (cr, cg, cb), (0, gy, SCREEN_WIDTH, step))

        def _add_soft_glow(cx: int, cy: int, rx: int, ry: int, col: tuple[int, int, int], steps: int = 14, target: pygame.Surface | None = None) -> None:
            dst = add_s if target is None else target
            eff_steps = max(8, steps // 2) if IS_ANDROID else steps
            for si in range(eff_steps, 0, -1):
                u = si / float(eff_steps)
                fall = (1.0 - u) ** 2.1
                c = (
                    min(255, int(col[0] * fall)),
                    min(255, int(col[1] * fall)),
                    min(255, int(col[2] * fall)),
                )
                if c[0] + c[1] + c[2] <= 2:
                    continue
                rrx = max(2, int(rx * u))
                rry = max(2, int(ry * u))
                pygame.draw.ellipse(dst, c, (cx - rrx, cy - rry, rrx * 2, rry * 2))

        if self.skill_key == "infinite_void":
            # Cache the heavy static cosmic gradient + 5 silky additive nebulae ONCE per cast!
            neb_base = getattr(self, "_cached_void_nebula", None)
            if neb_base is None:
                neb_base = fast_convert(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)))
                _fill_grad((2, 4, 15), (9, 14, 42), (3, 5, 18), target=neb_base)
                neb_add = _get_fs_rgb(2)
                neb_add.fill((0, 0, 0))
                _add_soft_glow(int(SCREEN_WIDTH * 0.18), 215, 360, 175, (28, 72, 165), steps=18, target=neb_add)
                _add_soft_glow(int(SCREEN_WIDTH * 0.80), 230, 390, 190, (22, 118, 188), steps=18, target=neb_add)
                _add_soft_glow(int(SCREEN_WIDTH * 0.48), 360, 440, 210, (78, 34, 152), steps=18, target=neb_add)
                _add_soft_glow(int(SCREEN_WIDTH * 0.34), 475, 310, 140, (108, 32, 134), steps=16, target=neb_add)
                _add_soft_glow(int(SCREEN_WIDTH * 0.66), 145, 290, 130, (32, 146, 206), steps=16, target=neb_add)
                neb_base.blit(neb_add, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
                self._cached_void_nebula = neb_base
            sky.blit(neb_base, (0, 0))

            bh_x = int(max(250, min(SCREEN_WIDTH - 250, self.castle_cx - cam_x)))
            bh_y = 330
            bh_grow = min(1.0, t_act / 0.34)
            bh_ease = 1.0 - (1.0 - bh_grow) ** 3
            bh_r = int((96 + math.sin(anim_time * 3.8) * 5.0) * bh_ease)

            # 3. 72 light-speed cosmic information warp streaks radiating across the entire universe!
            for ang0, r_frac, length, c_idx in self.warp_rays:
                ang = ang0 + anim_time * (0.14 if c_idx == 0 else (-0.11 if c_idx == 1 else 0.08))
                phase = (r_frac + anim_time * 0.48) % 1.0
                r1 = max(bh_r * 1.15, 65.0) + phase * 620.0
                r2 = r1 + length * (0.45 + 0.95 * phase)
                p1 = (int(bh_x + math.cos(ang) * r1), int(bh_y + math.sin(ang) * r1))
                p2 = (int(bh_x + math.cos(ang) * r2), int(bh_y + math.sin(ang) * r2))
                w_fade = max(0.0, min(1.0, math.sin(phase * math.pi)))
                if c_idx == 0:
                    wc = (int(95 * w_fade), int(218 * w_fade), int(255 * w_fade))
                elif c_idx == 1:
                    wc = (int(176 * w_fade), int(124 * w_fade), int(255 * w_fade))
                else:
                    wc = (int(225 * w_fade), int(248 * w_fade), int(255 * w_fade))
                pygame.draw.line(add_s, wc, p1, p2, 2 if phase > 0.45 else 1)

            # 4. 110 twinkling cosmic stars + 4-point celestial sparkles on brightest stars
            for si, (sx, sy, sr, ph) in enumerate(self.stars):
                tw = max(0.05, min(1.0, 0.52 + 0.48 * math.sin(anim_time * 4.8 + ph)))
                if si % 3 == 0:
                    sc = (int(168 * tw), int(238 * tw), int(255 * tw))
                elif si % 3 == 1:
                    sc = (int(208 * tw), int(158 * tw), int(255 * tw))
                else:
                    sc = (int(248 * tw), int(252 * tw), int(255 * tw))
                ix, iy = int(sx), int(sy)
                rad_s = max(1, int(sr * (0.75 + 0.35 * tw)))
                pygame.draw.circle(add_s, sc, (ix, iy), rad_s)
                if sr >= 3.0 and tw > 0.72:
                    sp = int(sr * 2.8 * tw)
                    pygame.draw.line(add_s, sc, (ix - sp, iy), (ix + sp, iy), 1)
                    pygame.draw.line(add_s, sc, (ix, iy - sp), (ix, iy + sp), 1)

            # 5. COLOSSAL MAPPA EVENT HORIZON SINGULARITY + 3D RELATIVISTIC ACCRETION TORUS!
            if bh_r > 8:
                # 24-step silky smooth additive photon halo (outer cyan -> orchid -> ice white!)
                _add_soft_glow(bh_x, bh_y, int(bh_r * 3.15), int(bh_r * 2.65), (42, 168, 255), steps=24)
                _add_soft_glow(bh_x, bh_y, int(bh_r * 2.05), int(bh_r * 1.85), (144, 88, 255), steps=20)
                _add_soft_glow(bh_x, bh_y, int(bh_r * 1.38), int(bh_r * 1.38), (218, 246, 255), steps=14)

                # 64 rapid flickering sensory-overload rays firing from the photon horizon
                for ri in range(64):
                    ang = anim_time * 0.42 + ri * (math.tau / 64.0)
                    r1 = bh_r * 1.03
                    r2 = bh_r * (1.58 + 0.72 * abs(math.sin(anim_time * 4.5 + ri * 1.7)))
                    p1 = (int(bh_x + math.cos(ang) * r1), int(bh_y + math.sin(ang) * r1))
                    p2 = (int(bh_x + math.cos(ang) * r2), int(bh_y + math.sin(ang) * r2))
                    rc = (128, 224, 255) if ri % 2 == 0 else (188, 134, 255)
                    pygame.draw.line(add_s, rc, p1, p2, 2 if ri % 4 == 0 else 1)

                # Composite additive cosmic glow onto opaque sky BEFORE drawing the pitch-black Event Horizon!
                sky.blit(add_s, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

                # 3D Tilted Luminous Accretion Torus helper (tilt = -14 deg)
                tilt = -0.24
                ct, st = math.cos(tilt), math.sin(tilt)

                def _draw_accretion_arc(t_start: float, t_end: float, rx_m: float, ry_m: float, col: tuple[int, int, int], width: int) -> None:
                    pts_a: list[tuple[int, int]] = []
                    steps_a = 28
                    for k in range(steps_a + 1):
                        u = t_start + (t_end - t_start) * (k / steps_a)
                        lx = math.cos(u) * (bh_r * rx_m)
                        ly = math.sin(u) * (bh_r * ry_m)
                        wx = bh_x + lx * ct - ly * st
                        wy = bh_y + lx * st + ly * ct
                        pts_a.append((int(wx), int(wy)))
                    if len(pts_a) >= 2:
                        pygame.draw.lines(sky, col, False, pts_a, width)

                # BACK HALF of accretion disk + upper/lower relativistic gravitational-lensing light arcs!
                _draw_accretion_arc(math.pi, math.tau, 2.55, 0.56, (56, 158, 245), 9)
                _draw_accretion_arc(math.pi, math.tau, 2.22, 0.46, (152, 118, 255), 6)
                _draw_accretion_arc(math.pi, math.tau, 1.92, 0.36, (226, 248, 255), 3)
                # Upper & lower gravitational lensing halos bending light around the black sphere!
                pygame.draw.arc(sky, (148, 232, 255), (bh_x - int(bh_r * 1.24), bh_y - int(bh_r * 1.24), int(bh_r * 2.48), int(bh_r * 2.48)), 0.18, math.pi - 0.18, 5)
                pygame.draw.arc(sky, (186, 148, 255), (bh_x - int(bh_r * 1.18), bh_y - int(bh_r * 1.18), int(bh_r * 2.36), int(bh_r * 2.36)), math.pi + 0.18, math.tau - 0.18, 4)

                # ABSOLUTE PITCH-BLACK EVENT HORIZON CORE + blinding white photon horizon!
                pygame.draw.circle(sky, (2, 3, 9), (bh_x, bh_y), bh_r)
                pygame.draw.circle(sky, (118, 232, 255), (bh_x, bh_y), bh_r + 3, 4)
                pygame.draw.circle(sky, WHITE, (bh_x, bh_y), bh_r + 1, 2)

                # Luminous ∞ Limitless Sigil pulsing inside the black void
                _draw_infinity_symbol(sky, bh_x, bh_y, bh_r * 0.66, bh_r * 0.38, (92, 214, 255), width=5)
                _draw_infinity_symbol(sky, bh_x, bh_y, bh_r * 0.66, bh_r * 0.38, WHITE, width=2)

                # FRONT HALF of the 3D relativistic accretion torus sweeping in front of the black hole!
                _draw_accretion_arc(0.0, math.pi, 2.55, 0.56, (72, 198, 255), 10)
                _draw_accretion_arc(0.0, math.pi, 2.22, 0.46, (182, 146, 255), 6)
                _draw_accretion_arc(0.0, math.pi, 1.92, 0.36, WHITE, 3)
            else:
                sky.blit(add_s, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        elif self.skill_key == "modified_barriers":
            # 1. Deep Sapphire-Teal Geodesic Barrier Sanctuary gradient
            _fill_grad((3, 12, 30), (9, 30, 64), (5, 18, 40))

            # 2. Additive luminous 3D Spherical Barrier Dome glow & subtle meridian ribs!
            dome_cx = SCREEN_WIDTH // 2
            dome_cy = SCREEN_HEIGHT + 220
            _add_soft_glow(dome_cx, 120, 640, 260, (24, 152, 196), steps=24)
            _add_soft_glow(int(max(120, min(SCREEN_WIDTH - 120, self.scan_x - cam_x))), 350, 260, 420, (36, 198, 214), steps=22)

            # Curved 3D geodesic dome latitude hoops (delicate architectural sheen!)
            for hoop_r, hcol in ((860, (16, 78, 112)), (740, (22, 102, 136)), (610, (28, 124, 152)), (480, (22, 96, 132))):
                pygame.draw.circle(add_s, hcol, (dome_cx, dome_cy), hoop_r, 1)
            # Subtle curved 3D dome meridian ribs converging overhead!
            for mi in range(-5, 6):
                top_x = dome_cx + mi * 120
                bot_x = dome_cx + mi * 240
                mid_x = (top_x + bot_x) * 0.5 + mi * 26
                pts_m = [
                    (int(top_x * (1 - u) ** 2 + 2 * mid_x * (1 - u) * u + bot_x * u ** 2), int(-20 + (SCREEN_HEIGHT + 40) * u))
                    for u in (k / 14.0 for k in range(15))
                ]
                pygame.draw.lines(add_s, (18, 86, 122), False, pts_m, 1)

            sky.blit(add_s, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

            # 3. Separate SRCALPHA hexagonal crystalline honeycomb lattice + vertical Limitless streams!
            hex_s = _next_fs_rgba()
            hex_r = 56
            dx_h = int(hex_r * 1.72)
            dy_h = int(hex_r * 1.48)
            shift = int((anim_time * 28.0) % dx_h)
            scan_sx = self.scan_x - cam_x
            for row, gy in enumerate(range(-hex_r, SCREEN_HEIGHT + hex_r, dy_h)):
                off = (dx_h // 2) if (row % 2 == 1) else 0
                for gx in range(-dx_h + off - shift, SCREEN_WIDTH + dx_h, dx_h):
                    dist_scan = abs(gx - scan_sx)
                    boost = max(0.0, 1.0 - dist_scan / 240.0)
                    pts = [(gx + math.cos(i * math.tau / 6.0) * (hex_r - 4), gy + math.sin(i * math.tau / 6.0) * (hex_r - 4)) for i in range(6)]
                    if boost > 0.15:
                        pygame.draw.polygon(hex_s, (78, 246, 236, int(36 * boost)), pts)
                    pygame.draw.polygon(hex_s, (108, 246, 242, int(44 + 125 * boost)), pts, 2 if boost > 0.35 else 1)
                    if (row + gx) % 5 == 0:
                        pygame.draw.circle(hex_s, (172, 255, 252, int(85 + 115 * boost)), (int(pts[0][0]), int(pts[0][1])), 2)

            # Vertical translucent Limitless spatial data-streams drifting upward
            for sx, sy, sr, ph in self.stars[:42]:
                ry = (sy - anim_time * (88.0 + sr * 18.0)) % SCREEN_HEIGHT
                pygame.draw.line(hex_s, (116, 248, 236, 92), (int(sx), int(ry)), (int(sx), int(ry + 22 + sr * 5)), 2 if sr > 2.5 else 1)
            sky.blit(hex_s, (0, 0))

        elif self.skill_key == "hollow_purple":
            mx = int(self.purple_muzzle_x - cam_x)
            my = int(self.purple_muzzle_y)
            if t_act < 1.66:
                # SPLIT LIMITLESS COSMOS: Blazing LAPSE: BLUE (left) vs REVERSAL: RED (right)!
                _fill_grad((5, 6, 22), (12, 9, 34), (5, 5, 18))
                intensity = min(1.0, max(0.25, (t_act - 0.18) / 1.35))
                bpos, rpos = self._blue_red_positions()
                bx_s = int(max(90, min(SCREEN_WIDTH - 90, bpos[0] - cam_x)))
                by_s = int(bpos[1])
                rx_s = int(max(90, min(SCREEN_WIDTH - 90, rpos[0] - cam_x)))
                ry_s = int(rpos[1])

                # Opposing Blue & Red colossal cosmic nebulae converging toward the fusion nexus (silky 28-step glow!)
                _add_soft_glow(bx_s, by_s, 450, 350, (int(28 * intensity), int(124 * intensity), int(245 * intensity)), steps=28)
                _add_soft_glow(rx_s, ry_s, 450, 350, (int(240 * intensity), int(34 * intensity), int(64 * intensity)), steps=28)
                # Growing amethyst fusion spark right at the center nexus!
                if t_act > 0.95:
                    f_p = max(0.0, min(1.0, (t_act - 0.95) / 0.71))
                    _add_soft_glow(mx, my, max(8, int(210 * f_p)), max(8, int(210 * f_p)), (int(176 * f_p), int(56 * f_p), int(248 * f_p)), steps=22)

                # Dynamic RADIAL gravitational streaks: imploding INTO Blue & exploding OUTWARD from Red!
                for ang0, r_frac, length, c_idx in self.warp_rays[:52]:
                    is_blue = (c_idx % 2 == 0)
                    ox_s, oy_s = (bx_s, by_s) if is_blue else (rx_s, ry_s)
                    ph_r = ((1.0 - (r_frac + anim_time * 0.72) % 1.0) if is_blue else ((r_frac + anim_time * 0.72) % 1.0))
                    r1 = 56.0 + ph_r * 340.0
                    r2 = r1 + length * 0.55
                    ang_s = ang0 + (anim_time * 0.85 if is_blue else -anim_time * 0.55)
                    p1 = (int(ox_s + math.cos(ang_s) * r1), int(oy_s + math.sin(ang_s) * r1))
                    p2 = (int(ox_s + math.cos(ang_s) * r2), int(oy_s + math.sin(ang_s) * r2))
                    fade_r = max(0.0, min(1.0, math.sin(ph_r * math.pi)))
                    col = (int(68 * fade_r), int(186 * fade_r), int(255 * fade_r)) if is_blue else (int(255 * fade_r), int(68 * fade_r), int(92 * fade_r))
                    pygame.draw.line(add_s, col, p1, p2, 2)
                sky.blit(add_s, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            else:
                # ABYSSAL HOLLOW PURPLE IMAGINARY-MASS COSMOS!
                _fill_grad((14, 3, 34), (32, 6, 64), (10, 2, 24))
                fade_p = 1.0 if t_act < 2.55 else max(0.0, (self.act_duration - t_act) / max(0.01, self.act_duration - 2.55))
                _add_soft_glow(mx, my, 480, 410, (int(172 * fade_p), int(46 * fade_p), int(245 * fade_p)), steps=26)
                _add_soft_glow(SCREEN_WIDTH // 2, int(my), 700, 260, (int(116 * fade_p), int(24 * fade_p), int(198 * fade_p)), steps=24)

                # Radial violet reality-warping distortion rays + supersonic directional erasure streaks!
                ca, sa = math.cos(self.beam_angle), math.sin(self.beam_angle)
                for ang0, r_frac, length, c_idx in self.warp_rays:
                    ang = ang0 + anim_time * 0.28
                    r1 = 90.0 + ((r_frac + anim_time * 0.9) % 1.0) * 580.0
                    r2 = r1 + length * 1.1
                    p1 = (int(mx + math.cos(ang) * r1), int(my + math.sin(ang) * r1))
                    p2 = (int(mx + math.cos(ang) * r2), int(my + math.sin(ang) * r2))
                    rc = (182, 64, 255) if c_idx == 0 else ((238, 118, 255) if c_idx == 1 else (112, 168, 255))
                    pygame.draw.line(add_s, rc, p1, p2, 2)
                for sx, sy, sr, ph in self.stars[:58]:
                    shift_s = (sx + anim_time * 920.0 * self.purple_dir) % SCREEN_WIDTH
                    slen = 44.0 + sr * 18.0
                    p1 = (int(shift_s), int(sy))
                    p2 = (int(shift_s + ca * slen), int(sy + sa * slen))
                    pygame.draw.line(add_s, (206, 98, 255), p1, p2, 2)
                sky.blit(add_s, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        sky.set_alpha(max(0, min(255, int(248 * env))))
        surface.blit(sky, (0, 0))

    def _draw_single_domain_card(
        self,
        surface: pygame.Surface,
        cx: float,
        cy: float,
        card_idx: int,
        scale: float,
        highlighted: bool,
        locked_winner: bool,
        alpha: int,
        anim_time: float,
    ) -> None:
        """Render one ornate floating Domain Tarot Card with custom procedural skill emblem."""
        if alpha <= 6:
            return
        w = int(round(90 * scale))
        h = int(round(120 * scale))
        pad = 28

        specs = [
            ((116, 234, 255), (14, 22, 56), "INFINITE", "VOID", "DOMAIN"),
            ((104, 248, 214), (12, 38, 52), "MODIFIED", "BARRIERS", "LIMITLESS"),
            ((216, 98, 255), (38, 14, 62), "HOLLOW", "PURPLE", "IMAGINARY"),
        ]
        accent, bg_col, line1, line2, rarity = specs[card_idx]
        card_s, mx, my, ex, ey = _draw_ornate_skill_card_shell(
            w, h, pad, accent, bg_col, highlighted, locked_winner, anim_time,
            card_seed=card_idx + 1, emblem_y_frac=0.39, rarity_label="" if locked_winner else rarity,
            show_pointer=(highlighted and not locked_winner),
        )
        er = max(13, int(21 * scale))
        if card_idx == 0:
            # INFINITE VOID emblem: mini glowing Black Hole + Cyan ∞ Infinity
            pygame.draw.circle(card_s, (86, 206, 255, 115), (ex, ey), int(er * 1.12))
            pygame.draw.circle(card_s, (236, 252, 255), (ex, ey), int(er * 0.88), 2)
            pygame.draw.circle(card_s, (4, 6, 18), (ex, ey), int(er * 0.78))
            _draw_infinity_symbol(card_s, ex, ey, er * 0.56, er * 0.34, (148, 244, 255), width=2)
        elif card_idx == 1:
            # MODIFIED BARRIERS emblem: glowing rotating Hexagon Stasis Cage + floating mini pig!
            rot = anim_time * 1.8
            h_pts = [(ex + math.cos(rot + i * math.tau / 6.0) * er, ey + math.sin(rot + i * math.tau / 6.0) * er) for i in range(6)]
            pygame.draw.polygon(card_s, (42, 168, 186, 85), h_pts)
            pygame.draw.polygon(card_s, (118, 252, 224), h_pts, 2)
            # Cute floating green pig icon inside stasis cage
            pr = max(5, int(er * 0.44))
            pygame.draw.circle(card_s, (124, 214, 74), (ex, ey), pr)
            pygame.draw.circle(card_s, (34, 78, 22), (ex, ey), pr, 1)
            pygame.draw.ellipse(card_s, (172, 238, 112), (ex - pr // 2, ey - pr // 4, pr, max(4, int(pr * 0.65))))
        else:
            # HOLLOW PURPLE emblem: Blue + Red orbs fusing into blazing Hollow Purple core!
            off = max(5, int(er * 0.48))
            r_sub = max(5, int(er * 0.52))
            pygame.draw.circle(card_s, (54, 178, 255, 205), (ex - off, ey), r_sub)
            pygame.draw.circle(card_s, (255, 58, 76, 205), (ex + off, ey), r_sub)
            pygame.draw.circle(card_s, (198, 68, 255), (ex, ey), int(er * 0.62))
            pygame.draw.circle(card_s, WHITE, (ex, ey), max(3, int(er * 0.30)))

        # Crisp 2-line Card Name at bottom of card
        f_sz = max(9, int(round(11 * scale)))
        fnt = get_font(f_sz, bold=True)
        t1 = render_outlined_text(line1, fnt, WHITE if (highlighted or locked_winner) else (196, 212, 232), outline_width=1)
        t2 = render_outlined_text(line2, fnt, accent, outline_width=1)
        card_s.blit(t1, t1.get_rect(center=(mx, pad + int(h * 0.72))))
        card_s.blit(t2, t2.get_rect(center=(mx, pad + int(h * 0.87))))

        if alpha < 255:
            card_s.set_alpha(max(0, min(255, alpha)))
        surface.blit(card_s, (int(cx - mx), int(cy - my)))

    def _draw_overhead_card_picker(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        """Draw the 3 floating Domain Skill Cards + roulette pointer directly above Gojo Satoru's head!"""
        # Keep visible throughout select phase + brief 0.22s burst dissolve into Domain Expansion!
        if self.elapsed > self.select_total + 0.22:
            return

        gx = self.origin_x - cam_x
        gy = self.origin_y
        base_x = max(168.0, min(SCREEN_WIDTH - 168.0, gx))
        base_y = max(284.0, gy - 106.0)

        # Smooth entry pop (0.00 -> 0.16s) & exit dissolve after Domain starts (select_total -> +0.22s)
        pop_in = min(1.0, self.elapsed / 0.16)
        pop_eased = 1.0 - (1.0 - pop_in) ** 3
        if self.elapsed > self.select_total:
            exit_t = min(1.0, (self.elapsed - self.select_total) / 0.22)
        else:
            exit_t = 0.0

        # Lock-in progress (0.0 during spin, 0.0->1.0 during lock hold!)
        if self.picker_locked:
            lock_t = min(1.0, max(0.0, (self.elapsed - self.select_spin_dur) / max(0.01, self.select_lock_dur)))
        else:
            lock_t = 0.0

        # Glowing cursed-energy tether beams rising from Gojo's head to the floating card fan (direct draw, zero 3.7MB copy!)
        if exit_t < 0.85:
            tf = pop_eased * (1.0 - exit_t)
            for idx_c in range(3):
                if self.picker_locked and idx_c != self.target_card_idx:
                    continue
                off_x = (idx_c - 1) * 96.0 * pop_eased * (1.0 - lock_t if self.picker_locked else 1.0)
                is_hi = (idx_c == self.picker_active_idx)
                tcol = (int(142 * tf), int(242 * tf), int(255 * tf)) if is_hi else (int(96 * tf), int(120 * tf), int(186 * tf))
                pygame.draw.line(surface, tcol, (int(gx), int(gy - 22)), (int(base_x + off_x), int(base_y + 42)), 3 if is_hi else 1)

        # Draw un-highlighted cards first, then active/winning card cleanly on top!
        draw_order = [i for i in range(3) if i != self.picker_active_idx] + [self.picker_active_idx]
        pointer_pos: tuple[float, float] | None = None

        for i in draw_order:
            is_active = (i == self.picker_active_idx)
            is_winner_locked = self.picker_locked and (i == self.target_card_idx)
            arch_dy = 10.0 if i != 1 else 0.0
            bob = math.sin(anim_time * 6.0 + i * 1.4) * 3.5

            if self.picker_locked:
                if is_winner_locked:
                    # Winning card glides smoothly to dead-center above Gojo's head and zooms up!
                    glide = 1.0 - (1.0 - lock_t) ** 3
                    cx = base_x + (i - 1) * 96.0 * (1.0 - glide)
                    cy = base_y + arch_dy * (1.0 - glide) - 14.0 - glide * 6.0 + bob * 0.5
                    scale = (1.12 + 0.18 * glide) * (1.0 + 0.28 * exit_t)
                    alpha = int(255 * (1.0 - exit_t))
                    pointer_pos = (cx, cy - 58.0 * scale)
                else:
                    # Unchosen cards drift gently outward & fade away!
                    cx = base_x + (i - 1) * (96.0 + 36.0 * lock_t)
                    cy = base_y + arch_dy + 14.0 * lock_t
                    scale = 0.94 - 0.14 * lock_t
                    alpha = int(210 * max(0.0, 1.0 - lock_t * 1.45))
            else:
                cx = base_x + (i - 1) * 96.0 * pop_eased
                cy = base_y + arch_dy - (12.0 if is_active else 0.0) + bob
                scale = (1.10 if is_active else 0.94) * (0.4 + 0.6 * pop_eased)
                alpha = int((255 if is_active else 192) * pop_eased)
                if is_active:
                    pointer_pos = (cx, cy - 58.0 * scale)

            self._draw_single_domain_card(
                surface,
                cx,
                cy,
                i,
                scale,
                highlighted=is_active,
                locked_winner=is_winner_locked,
                alpha=alpha,
                anim_time=anim_time,
            )

        # Crisp bouncing golden downward pointer (▼) & status caption above the cards!
        if pointer_pos is not None and exit_t < 0.7:
            px, py = int(pointer_pos[0]), int(pointer_pos[1]) - int(abs(math.sin(anim_time * 14.0)) * 5.0)
            p_pts = [(px, py + 9), (px - 10, py - 5), (px + 10, py - 5)]
            pygame.draw.polygon(surface, (18, 22, 36), [(px, py + 12), (px - 13, py - 7), (px + 13, py - 7)])
            pygame.draw.polygon(surface, GOLD if not self.picker_locked else WHITE, p_pts)
            pygame.draw.polygon(surface, (118, 234, 255), p_pts, 2)

            # Collab badge right on top of the floating card picker (cleanly below Boss HP Bar y=118..172)!
            hdr_alpha = int(255 * pop_eased * (1.0 - exit_t))
            hdr_y = max(186, int(base_y - 104))
            _draw_jjk_collab_header(surface, base_x, hdr_y, (124, 232, 255), alpha=hdr_alpha)

            if self.picker_locked:
                lbl_s = render_outlined_text("DOMAIN SELECTED!", get_font(14, bold=True), GOLD, outline_width=2)
                surface.blit(lbl_s, lbl_s.get_rect(center=(int(base_x), max(hdr_y + 22, py - 20))))
            else:
                lbl_s = render_outlined_text("SELECTING DOMAIN...", get_font(13, bold=True), (148, 242, 255), outline_width=2)
                surface.blit(lbl_s, lbl_s.get_rect(center=(int(base_x), hdr_y + 20)))

    def draw_foreground(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        """Draw God-Tier MAPPA Gojo VFX: Overhead Card Picker, Infinite Void info-overload ribbons & sakuga flashes,
        Modified Barriers curved spatial erasure plasma curtain & 3D hex stasis locks, Hollow Purple Blue+Red spiral
        convergence & colossal tapered Imaginary-Mass Annihilation Beam, plus zero-overlap Domain Expansion banner!
        """
        if not self.alive:
            return

        # 0. Radiant Six Eyes Limitless Aura & Rotating ∞ Halo around hovering Gojo!
        gx = int(self.origin_x - cam_x)
        gy = int(self.origin_y)
        env = self._envelope()
        t_act = max(0.0, self.elapsed - self.select_total)
        aura_env = min(1.0, self.elapsed / 0.22) if self.elapsed < self.select_total else env
        if -160 <= gx <= SCREEN_WIDTH + 160 and aura_env > 0.02:
            ar = int(58 + math.sin(anim_time * 12.0) * 7)
            aura = pygame.Surface((ar * 2 + 24, ar * 2 + 24), pygame.SRCALPHA)
            ac = ar + 12
            acol = (206, 78, 255) if (self.skill_key == "hollow_purple" and t_act >= 1.62) else ((104, 248, 232) if self.skill_key == "modified_barriers" else (112, 232, 255))
            pygame.draw.circle(aura, (*acol, int(44 * aura_env)), (ac, ac), int(ar * 1.06))
            pygame.draw.circle(aura, (*acol, int(138 * aura_env)), (ac, ac), ar, 3)
            pygame.draw.circle(aura, (255, 255, 255, int(195 * aura_env)), (ac, ac), int(ar * 0.72), 2)
            # Orbiting Limitless diamond motes
            for mi in range(6):
                ma = anim_time * 4.2 + mi * (math.tau / 6.0)
                mx_a = ac + math.cos(ma) * ar
                my_a = ac + math.sin(ma) * ar
                pygame.draw.polygon(aura, (238, 252, 255, int(225 * aura_env)), [(mx_a, my_a - 4), (mx_a + 4, my_a), (mx_a, my_a + 4), (mx_a - 4, my_a)])
            surface.blit(aura, (gx - ac, gy - ac))

        # 0b. Overhead Random Card Picker floating right above Gojo Satoru's head!
        self._draw_overhead_card_picker(surface, cam_x, anim_time)
        if self.elapsed < self.select_total:
            return

        # 1. SKILL-SPECIFIC GOD-TIER FOREGROUND VFX!
        if self.skill_key == "infinite_void":
            bh_x = max(250.0, min(SCREEN_WIDTH - 250.0, self.castle_cx - cam_x))
            bh_y = 330.0

            # 1a. Curved Prismatic Information-Overload Ribbons & 3D Limitless Lock-On Halos!
            if 0.36 <= t_act < 1.54:
                lock_t = min(1.0, (t_act - 0.36) / 0.32)
                tighten = 1.0 - 0.36 * max(0.0, (t_act - 0.96) / 0.56)
                rib_s = _next_fs_rgba()
                for idx_p, pig in enumerate(self.void_targets):
                    if not getattr(pig, "alive", False):
                        continue
                    px = float(pig.body.position.x) - cam_x
                    py = float(pig.body.position.y)
                    if not (-140 <= px <= SCREEN_WIDTH + 140):
                        continue

                    # Smooth curved quadratic Bézier Information-Overload Ribbon from Event Horizon -> Pig!
                    mid_x = (bh_x + px) * 0.5 + math.sin(anim_time * 4.2 + idx_p * 1.9) * 84.0
                    mid_y = (bh_y + py) * 0.5 - 68.0 + math.cos(anim_time * 3.6 + idx_p) * 38.0
                    b_pts: list[tuple[int, int]] = []
                    segs = 18
                    for si in range(segs + 1):
                        u = si / float(segs)
                        bx_c = (1 - u) ** 2 * bh_x + 2 * (1 - u) * u * mid_x + u ** 2 * px
                        by_c = (1 - u) ** 2 * bh_y + 2 * (1 - u) * u * mid_y + u ** 2 * py
                        b_pts.append((int(bx_c), int(by_c)))
                    if len(b_pts) >= 2:
                        pygame.draw.lines(rib_s, (72, 198, 255, int(112 * lock_t)), False, b_pts, 11)
                        pygame.draw.lines(rib_s, (168, 124, 255, int(168 * lock_t)), False, b_pts, 5)
                        pygame.draw.lines(rib_s, (242, 252, 255, int(235 * lock_t)), False, b_pts, 2)
                        # Animated light-speed sensory packets racing down the curve into the pig!
                        for pk in range(3):
                            pu = (anim_time * 2.4 + idx_p * 0.27 + pk / 3.0) % 1.0
                            pkx = int((1 - pu) ** 2 * bh_x + 2 * (1 - pu) * pu * mid_x + pu ** 2 * px)
                            pky = int((1 - pu) ** 2 * bh_y + 2 * (1 - pu) * pu * mid_y + pu ** 2 * py)
                            pygame.draw.circle(rib_s, (255, 255, 255, int(245 * lock_t)), (pkx, pky), 4)

                    # 3D Tilted Counter-Rotating Crystalline Limitless Lock-On Halos around doomed pig!
                    rr = pig.radius * (2.25 * tighten + 0.18 * math.sin(anim_time * 16.0 + idx_p)) * lock_t
                    if rr > 6.0:
                        for tilt_h, hcol, h_w in ((anim_time * 2.8 + idx_p, (118, 238, 255, 220), 3), (-anim_time * 3.4 - idx_p, (192, 134, 255, 200), 2)):
                            cth, sth = math.cos(tilt_h), math.sin(tilt_h)
                            h_pts = []
                            for k in range(20):
                                a = k * (math.tau / 20.0)
                                lx = math.cos(a) * rr
                                ly = math.sin(a) * (rr * 0.44)
                                h_pts.append((px + lx * cth - ly * sth, py + lx * sth + ly * cth))
                            pygame.draw.polygon(rib_s, hcol, h_pts, h_w)
                        pygame.draw.circle(rib_s, (232, 252, 255, int(195 * lock_t)), (int(px), int(py)), int(rr * 0.88), 2)
                        _draw_infinity_symbol(rib_s, px, py - pig.radius - 19.0, 16.0, 9.0, (172, 248, 255, int(240 * lock_t)), width=2)
                surface.blit(rib_s, (0, 0))

            # 1b. MAPPA Black-and-White Sakuga Impact Frame Flash!
            if self.void_flash > 0.005:
                ff = min(1.0, self.void_flash / 0.24)
                fs = _next_fs_rgba()
                fs.fill((236, 250, 255, int(138 * ff)))
                for li in range(32):
                    ang = li * (math.tau / 32.0) + anim_time * 0.9
                    r1 = 110.0 + (li % 3) * 35.0
                    r2 = 760.0
                    p1 = (int(bh_x + math.cos(ang) * r1), int(bh_y + math.sin(ang) * r1))
                    p2 = (int(bh_x + math.cos(ang) * r2), int(bh_y + math.sin(ang) * r2))
                    col_l = (6, 8, 20, int(195 * ff)) if li % 2 == 0 else (255, 255, 255, int(235 * ff))
                    pygame.draw.line(fs, col_l, p1, p2, 4 if li % 3 == 0 else 2)
                surface.blit(fs, (0, 0))

        elif self.skill_key == "modified_barriers":
            # 2a. Active Limitless Stasis Lock-On Tethers & Crystalline Prism Rings on every locked pig!
            if t_act >= 0.36 and self.locked_pigs:
                lock_beam_a = max(0.0, 1.0 - max(0.0, t_act - 0.52) / 0.48)
                t_surf = _next_fs_rgba()
                for idx_p, pig in enumerate(self.locked_pigs):
                    if not getattr(pig, "alive", False):
                        continue
                    px = float(pig.body.position.x) - cam_x
                    py = float(pig.body.position.y)
                    if not (-140 <= px <= SCREEN_WIDTH + 140):
                        continue
                    if lock_beam_a > 0.04 and -160 <= gx <= SCREEN_WIDTH + 160:
                        mid_x = (gx + px) * 0.5
                        mid_y = min(gy, py) - 52.0 - (idx_p % 3) * 18.0
                        t_pts = [
                            (int((1 - u) ** 2 * gx + 2 * (1 - u) * u * mid_x + u ** 2 * px), int((1 - u) ** 2 * gy + 2 * (1 - u) * u * mid_y + u ** 2 * py))
                            for u in (k / 14.0 for k in range(15))
                        ]
                        pygame.draw.lines(t_surf, (88, 248, 232, int(125 * lock_beam_a)), False, t_pts, 6)
                        pygame.draw.lines(t_surf, (238, 255, 255, int(215 * lock_beam_a)), False, t_pts, 2)
                    # Extra glowing Limitless outer ring pulse while Modified Barriers is active!
                    pr = int(pig.radius * (2.15 + 0.14 * math.sin(anim_time * 9.0 + idx_p)))
                    pygame.draw.circle(t_surf, (108, 252, 238, int(110 * env)), (int(px), int(py)), pr, 2)
                surface.blit(t_surf, (0, 0))

            # 2b. Curved Forward-Bowing Spatial Erasure Plasma Curtain sweeping across the castle!
            if 0.48 <= t_act <= 1.44:
                sx_w = self.scan_x - cam_x
                if -180 <= sx_w <= SCREEN_WIDTH + 180:
                    wave_s = _next_fs_rgba()
                    n_y = 26
                    front_pts: list[tuple[float, float]] = []
                    back_pts: list[tuple[float, float]] = []
                    mid_pts: list[tuple[float, float]] = []
                    for i in range(n_y + 1):
                        u = i / float(n_y)
                        wy = u * SCREEN_HEIGHT
                        bow = math.sin(u * math.pi) * 66.0
                        fx = sx_w + bow
                        front_pts.append((fx, wy))
                        mid_pts.append((fx - 26.0, wy))
                        back_pts.append((fx - 122.0, wy))

                    # Translucent trailing spatial-dissolution wake polygon
                    wake_poly = front_pts + list(reversed(back_pts))
                    mid_poly = front_pts + list(reversed(mid_pts))
                    pygame.draw.polygon(wave_s, (44, 192, 242, 62), wake_poly)
                    pygame.draw.polygon(wave_s, (112, 248, 242, 128), mid_poly)

                    # Shimmering crystalline hex plates sliding along the bowed plasma front!
                    for hi in range(15):
                        hy = ((hi * 52.0 + anim_time * 185.0) % (SCREEN_HEIGHT + 60)) - 30.0
                        u_h = max(0.0, min(1.0, hy / float(SCREEN_HEIGHT)))
                        hx = sx_w + math.sin(u_h * math.pi) * 66.0 - 12.0
                        hr = 19.0
                        h_pts = [(hx + math.cos(anim_time * 2.2 + k * math.tau / 6.0) * hr, hy + math.sin(anim_time * 2.2 + k * math.tau / 6.0) * hr) for k in range(6)]
                        pygame.draw.polygon(wave_s, (148, 255, 250, 92), h_pts)
                        pygame.draw.polygon(wave_s, (235, 255, 255, 232), h_pts, 2)

                    # Blazing razor leading plasma arc!
                    pygame.draw.lines(wave_s, (108, 252, 244, 218), False, front_pts, 14)
                    pygame.draw.lines(wave_s, (224, 255, 255, 248), False, front_pts, 7)
                    pygame.draw.lines(wave_s, (255, 255, 255, 255), False, front_pts, 3)
                    surface.blit(wave_s, (0, 0))

            # 2c. Crisp Crystalline Purge Completion Flash!
            if self.barrier_flash > 0.005:
                bf = min(1.0, self.barrier_flash / 0.22)
                bfs = _next_fs_rgba()
                bfs.fill((168, 255, 246, int(112 * bf)))
                surface.blit(bfs, (0, 0))

        elif self.skill_key == "hollow_purple":
            mx = self.purple_muzzle_x - cam_x
            my = self.purple_muzzle_y

            # Stage 2 & 3: Summon LAPSE: BLUE and REVERSAL: RED -> Spiral Convergence!
            if 0.40 <= t_act < 1.66:
                bpos, rpos = self._blue_red_positions()
                grow = min(1.0, (t_act - 0.40) / 0.36)
                orb_r = int(48 * (1.0 - (1.0 - grow) ** 2))

                # Tapered luminous comet ribbons trailing behind Blue & Red!
                tr_s = _next_fs_rgba()
                for trail, c_out, c_in in (
                    (self._trail_blue, (44, 158, 255), (206, 246, 255)),
                    (self._trail_red, (252, 42, 68), (255, 212, 218)),
                ):
                    n_tr = len(trail)
                    if n_tr >= 2:
                        for ti in range(n_tr - 1):
                            frac = (ti + 1) / float(n_tr)
                            p0 = (int(trail[ti][0] - cam_x), int(trail[ti][1]))
                            p1 = (int(trail[ti + 1][0] - cam_x), int(trail[ti + 1][1]))
                            pygame.draw.line(tr_s, (*c_out, int(185 * frac)), p0, p1, max(2, int(24 * frac)))
                            pygame.draw.line(tr_s, (*c_in, int(245 * frac)), p0, p1, max(1, int(9 * frac)))
                surface.blit(tr_s, (0, 0))

                # Crackling Violet-White Imaginary Lightning Bridges arcing between Blue & Red!
                bx_s, by_s = int(bpos[0] - cam_x), int(bpos[1])
                rx_s, ry_s = int(rpos[0] - cam_x), int(rpos[1])
                if t_act > 0.65:
                    arc_s = _next_fs_rgba()
                    for ai in range(3):
                        a_pts = [(bx_s, by_s)]
                        for k in range(1, 7):
                            u = k / 7.0
                            jit = math.sin(anim_time * 42.0 + k * 2.7 + ai * 4.1) * (24.0 * math.sin(u * math.pi))
                            ax_c = bx_s + (rx_s - bx_s) * u + jit * 0.4
                            ay_c = by_s + (ry_s - by_s) * u + jit
                            a_pts.append((int(ax_c), int(ay_c)))
                        a_pts.append((rx_s, ry_s))
                        col_a = (206, 98, 255, 225) if ai == 0 else ((118, 212, 255, 195) if ai == 1 else (255, 108, 128, 195))
                        pygame.draw.lines(arc_s, col_a, False, a_pts, 5 if ai == 0 else 3)
                        pygame.draw.lines(arc_s, (255, 255, 255, 235), False, a_pts, 1)
                    surface.blit(arc_s, (0, 0))

                # Draw LAPSE: BLUE Imploding Singularity Orb
                if orb_r > 4 and -150 <= bx_s <= SCREEN_WIDTH + 150:
                    bs = pygame.Surface((orb_r * 5, orb_r * 5), pygame.SRCALPHA)
                    bc = int(orb_r * 2.5)
                    for si in range(7, 0, -1):
                        u = si / 7.0
                        pygame.draw.circle(bs, (38, 148, 255, int(110 * ((1.0 - u) ** 1.4) + 24)), (bc, bc), int(orb_r * (0.85 + 1.45 * u)))
                    pygame.draw.circle(bs, (132, 228, 255, 240), (bc, bc), int(orb_r * 0.96))
                    pygame.draw.circle(bs, WHITE, (bc, bc), max(5, int(orb_r * 0.56)))
                    # 6 curved logarithmic inward gravity suction arms!
                    for i in range(6):
                        a_base = anim_time * 7.5 + i * (math.tau / 6.0)
                        arm = []
                        for k in range(10):
                            uk = k / 9.0
                            rr_a = orb_r * (2.05 * (1.0 - uk) + 0.35 * uk)
                            ang_a = a_base + uk * 1.45
                            arm.append((bc + math.cos(ang_a) * rr_a, bc + math.sin(ang_a) * rr_a))
                        pygame.draw.lines(bs, (176, 242, 255, 228), False, arm, 3)
                    surface.blit(bs, (bx_s - bc, by_s - bc))
                    if t_act < 1.32:
                        bl = render_outlined_text("LAPSE: BLUE", get_font(15, bold=True), (124, 232, 255), outline_width=2)
                        surface.blit(bl, bl.get_rect(center=(bx_s, by_s - orb_r - 22)))

                # Draw REVERSAL: RED Exploding Repulsion Singularity Orb
                if orb_r > 4 and -150 <= rx_s <= SCREEN_WIDTH + 150:
                    rs = pygame.Surface((orb_r * 5, orb_r * 5), pygame.SRCALPHA)
                    rc = int(orb_r * 2.5)
                    for si in range(7, 0, -1):
                        u = si / 7.0
                        pygame.draw.circle(rs, (248, 36, 62, int(115 * ((1.0 - u) ** 1.4) + 24)), (rc, rc), int(orb_r * (0.85 + 1.45 * u)))
                    pygame.draw.circle(rs, (255, 138, 148, 240), (rc, rc), int(orb_r * 0.96))
                    pygame.draw.circle(rs, WHITE, (rc, rc), max(5, int(orb_r * 0.56)))
                    # 16 jagged explosive crimson outward flares!
                    sp = []
                    for i in range(16):
                        a = -anim_time * 9.5 + i * (math.pi / 8.0)
                        rad = orb_r * (1.88 if i % 2 == 0 else 1.06)
                        sp.append((rc + math.cos(a) * rad, rc + math.sin(a) * rad))
                    pygame.draw.polygon(rs, (255, 108, 122, 224), sp, 3)
                    pygame.draw.circle(rs, (255, 210, 216, 215), (rc, rc), int(orb_r * (1.2 + 0.45 * ((anim_time * 3.0) % 1.0))), 2)
                    surface.blit(rs, (rx_s - rc, ry_s - rc))
                    if t_act < 1.32:
                        rl = render_outlined_text("REVERSAL: RED", get_font(15, bold=True), (255, 118, 128), outline_width=2)
                        surface.blit(rl, rl.get_rect(center=(rx_s, ry_s - orb_r - 22)))

                # Growing incandescent Hollow Purple Convergence Spark right at their fusion point!
                if t_act > 1.15 and -160 <= mx <= SCREEN_WIDTH + 160:
                    cp = (t_act - 1.15) / 0.51
                    cr = int(56 * cp)
                    if cr > 4:
                        pygame.draw.circle(surface, (206, 78, 255), (int(mx), int(my)), cr)
                        pygame.draw.circle(surface, WHITE, (int(mx), int(my)), max(3, int(cr * 0.52)))
                        fl = int(cr * 2.2)
                        pygame.draw.line(surface, WHITE, (int(mx - fl), int(my)), (int(mx + fl), int(my)), 3)
                        pygame.draw.line(surface, WHITE, (int(mx), int(my - fl)), (int(mx), int(my + fl)), 3)

            # Stage 4: COLOSSAL HOLLOW PURPLE IMAGINARY-MASS ANNIHILATION BEAM + ORIGIN SINGULARITY!
            if t_act >= 1.62:
                fade_b = 1.0 if t_act < 2.52 else max(0.0, (self.act_duration - t_act) / max(0.01, self.act_duration - 2.52))
                pulse = 1.0 + 0.08 * math.sin(anim_time * 38.0)
                ca, sa = math.cos(self.beam_angle), math.sin(self.beam_angle)
                px_v, py_v = -sa, ca

                # 4a. COLOSSAL TAPERED MULTI-LAYER HOLLOW PURPLE ANNIHILATION BEAM!
                if self.beam_reach > 20.0 and fade_b > 0.02:
                    reach_vis = min(self.beam_reach, 2200.0)
                    beam_s = _next_fs_rgba()

                    # Build smoothly contoured beam profile (flared nozzle neck seamlessly embracing origin sphere!)
                    def _beam_poly(base_hw: float) -> list[tuple[float, float]]:
                        n_p = 20
                        top_p: list[tuple[float, float]] = []
                        bot_p: list[tuple[float, float]] = []
                        for k in range(n_p + 1):
                            u = k / float(n_p)
                            d = u * reach_vis
                            # Smooth bell flare from 0.45x at origin center -> 1.0x at 130px -> gentle 1.18x cosmic widening!
                            neck = min(1.0, d / 135.0)
                            w_mult = (0.42 + 0.58 * (1.0 - (1.0 - neck) ** 2)) * (1.0 + 0.18 * u)
                            hw = base_hw * w_mult
                            cx_b = mx + ca * d
                            cy_b = my + sa * d
                            top_p.append((cx_b + px_v * hw, cy_b + py_v * hw))
                            bot_p.append((cx_b - px_v * hw, cy_b - py_v * hw))
                        return top_p + list(reversed(bot_p))

                    # Billowing pitch-black & abyssal-violet matter-erasure clouds churning along outer beam edges!
                    for ci in range(28):
                        cd = ((ci * 78.0 + anim_time * 740.0) % max(140.0, reach_vis))
                        side = 1.0 if ci % 2 == 0 else -1.0
                        neck = min(1.0, cd / 135.0)
                        c_off = (108.0 + 26.0 * math.sin(anim_time * 9.0 + ci)) * (0.55 + 0.45 * neck) * fade_b
                        ccx = int(mx + ca * cd + px_v * c_off * side)
                        ccy = int(my + sa * cd + py_v * c_off * side)
                        if -90 <= ccx <= SCREEN_WIDTH + 90:
                            cr_c = int((34 + (ci % 4) * 11) * fade_b)
                            pygame.draw.circle(beam_s, (16, 4, 34, int(142 * fade_b)), (ccx, ccy), cr_c)
                            pygame.draw.circle(beam_s, (148, 36, 232, int(92 * fade_b)), (ccx, ccy), int(cr_c * 0.72), 2)

                    # 5 Smooth Concentric Luminous Annihilation Beam Layers!
                    for half_w, col, alpha in (
                        (152.0 * fade_b * pulse, (108, 18, 208), int(96 * fade_b)),
                        (102.0 * fade_b * pulse, (186, 48, 255), int(186 * fade_b)),
                        (58.0 * fade_b * pulse, (234, 128, 255), int(232 * fade_b)),
                        (33.0 * fade_b * pulse, (252, 206, 255), int(248 * fade_b)),
                        (18.0 * fade_b, WHITE, int(255 * fade_b)),
                    ):
                        pygame.draw.polygon(beam_s, (*col, alpha), _beam_poly(half_w))

                    # Conical spatial-erasure blowout plume fanning dramatically at the far end!
                    ex = mx + ca * min(reach_vis, SCREEN_WIDTH + 220.0)
                    ey = my + sa * min(reach_vis, SCREEN_WIDTH + 220.0)
                    if -260 <= ex <= SCREEN_WIDTH + 260:
                        plume_r = int(195 * fade_b * pulse)
                        pygame.draw.circle(beam_s, (164, 46, 255, int(125 * fade_b)), (int(ex), int(ey)), plume_r)
                        pygame.draw.circle(beam_s, (242, 168, 255, int(195 * fade_b)), (int(ex), int(ey)), int(plume_r * 0.58))

                    # 3D Tilted Translucent Mach Shock-Discs racing down the annihilation barrel!
                    for ri in range(9):
                        dist_r = ((ri * 175.0 + anim_time * 1080.0) % max(220.0, min(1680.0, reach_vis)))
                        if dist_r < 80.0:
                            continue
                        rcx = mx + ca * dist_r
                        rcy = my + sa * dist_r
                        if -150 <= rcx <= SCREEN_WIDTH + 150:
                            r_pts = []
                            r_in = []
                            scale_r = 0.85 + 0.35 * (dist_r / 1500.0)
                            for k in range(22):
                                a = k * (math.tau / 22.0)
                                rx_l = math.cos(a) * (28.0 * fade_b * scale_r)
                                ry_l = math.sin(a) * (132.0 * fade_b * scale_r)
                                r_pts.append((rcx + ca * rx_l + px_v * ry_l, rcy + sa * rx_l + py_v * ry_l))
                                r_in.append((rcx + ca * (rx_l * 0.72) + px_v * (ry_l * 0.72), rcy + sa * (rx_l * 0.72) + py_v * (ry_l * 0.72)))
                            pygame.draw.polygon(beam_s, (218, 128, 255, int(165 * fade_b)), r_pts, 4)
                            pygame.draw.polygon(beam_s, (255, 236, 255, int(230 * fade_b)), r_in, 2)

                    # TRIPLE COUNTER-SPIRALING HELICES: Lapse Blue, Reversal Red & Hollow Purple!
                    n_seg = 96
                    seg_step = min(reach_vis, 1850.0) / n_seg
                    h_blue: list[tuple[int, int]] = []
                    h_red: list[tuple[int, int]] = []
                    h_purp: list[tuple[int, int]] = []
                    for i in range(n_seg + 1):
                        d = i * seg_step
                        neck = min(1.0, d / 135.0)
                        amp = (84.0 * fade_b) * (0.45 + 0.55 * neck)
                        w_b = math.sin(d * 0.020 - anim_time * 30.0) * amp
                        w_r = math.sin(d * 0.020 - anim_time * 30.0 + math.pi) * amp
                        w_p = math.sin(d * 0.036 - anim_time * 42.0 + 1.2) * (amp * 0.58)
                        h_blue.append((int(mx + ca * d + px_v * w_b), int(my + sa * d + py_v * w_b)))
                        h_red.append((int(mx + ca * d + px_v * w_r), int(my + sa * d + py_v * w_r)))
                        h_purp.append((int(mx + ca * d + px_v * w_p), int(my + sa * d + py_v * w_p)))
                    if len(h_blue) >= 2:
                        pygame.draw.lines(beam_s, (82, 212, 255, int(235 * fade_b)), False, h_blue, max(2, int(6 * fade_b)))
                        pygame.draw.lines(beam_s, (255, 84, 114, int(235 * fade_b)), False, h_red, max(2, int(6 * fade_b)))
                        pygame.draw.lines(beam_s, (244, 178, 255, int(245 * fade_b)), False, h_purp, max(2, int(5 * fade_b)))

                    # Crackling imaginary-mass lightning arcs whipping along the beam envelope!
                    for li in range(4):
                        l_pts = []
                        side = 1.0 if li % 2 == 0 else -1.0
                        for k in range(14):
                            d = 85.0 + k * (min(reach_vis, 1550.0) / 14.0)
                            off_l = side * (62.0 + 54.0 * math.sin(anim_time * 36.0 + k * 2.3 + li * 3.1)) * fade_b
                            l_pts.append((int(mx + ca * d + px_v * off_l), int(my + sa * d + py_v * off_l)))
                        if len(l_pts) >= 2:
                            pygame.draw.lines(beam_s, (238, 176, 255, int(210 * fade_b)), False, l_pts, 2)
                            pygame.draw.lines(beam_s, (255, 255, 255, int(235 * fade_b)), False, l_pts, 1)

                    surface.blit(beam_s, (0, 0))

                # 4b. COLOSSAL HOLLOW PURPLE ORIGIN SINGULARITY SPHERE + 3D GRAVITATIONAL RINGS & DIAMOND FLARE!
                sph_r = int(104 * fade_b * pulse)
                if sph_r > 8 and -220 <= mx <= SCREEN_WIDTH + 220:
                    box = sph_r * 5
                    ss = pygame.Surface((box, box), pygame.SRCALPHA)
                    sc = box // 2
                    # Smooth multi-step ultraviolet-orchid bloom
                    for si in range(8, 0, -1):
                        u = si / 8.0
                        pygame.draw.circle(ss, (156, 36, 245, int(92 * ((1.0 - u) ** 1.45) * fade_b + 18 * fade_b)), (sc, sc), int(sph_r * (0.95 + 1.35 * u)))
                    pygame.draw.circle(ss, (216, 86, 255, int(228 * fade_b)), (sc, sc), int(sph_r * 1.14))
                    pygame.draw.circle(ss, (252, 224, 255, int(248 * fade_b)), (sc, sc), int(sph_r * 0.90))
                    # Pitch-black imaginary-mass void heart + incandescent white horizon rim!
                    pygame.draw.circle(ss, (12, 3, 28, int(252 * fade_b)), (sc, sc), int(sph_r * 0.56))
                    pygame.draw.circle(ss, (255, 255, 255, int(255 * fade_b)), (sc, sc), int(sph_r * 0.60), 4)

                    # Two intersecting 3D tilted gravitational-lensing orbital rings (Blue-Violet & Red-Orchid!)
                    for tilt_r, r_col in ((0.42 + anim_time * 1.4, (116, 212, 255, int(225 * fade_b))), (-0.52 - anim_time * 1.2, (255, 114, 178, int(225 * fade_b)))):
                        ctr, str_v = math.cos(tilt_r), math.sin(tilt_r)
                        ring_pts = []
                        for k in range(28):
                            a = k * (math.tau / 28.0)
                            lx = math.cos(a) * (sph_r * 1.56)
                            ly = math.sin(a) * (sph_r * 0.44)
                            ring_pts.append((sc + lx * ctr - ly * str_v, sc + lx * str_v + ly * ctr))
                        pygame.draw.polygon(ss, r_col, ring_pts, 3)

                    # Crackling radial plasma spikes + blazing 8-point razor diamond flare!
                    for i in range(16):
                        a = anim_time * 6.5 + i * (math.tau / 16.0)
                        p1 = (sc + int(math.cos(a) * sph_r * 0.64), sc + int(math.sin(a) * sph_r * 0.64))
                        p2 = (sc + int(math.cos(a + 0.12) * sph_r * (1.72 if i % 2 == 0 else 1.32)), sc + int(math.sin(a + 0.12) * sph_r * (1.72 if i % 2 == 0 else 1.32)))
                        pygame.draw.line(ss, (244, 192, 255, int(230 * fade_b)), p1, p2, 3 if i % 2 == 0 else 2)
                    for fl_ang, fl_len, fl_w in ((0.0, sph_r * 1.85, 9), (math.pi * 0.5, sph_r * 1.65, 9), (math.pi * 0.25, sph_r * 1.15, 5), (-math.pi * 0.25, sph_r * 1.15, 5)):
                        cf, sf = math.cos(fl_ang), math.sin(fl_ang)
                        pf, qf = -sf, cf
                        star_poly = [
                            (sc + cf * fl_len, sc + sf * fl_len),
                            (sc + pf * fl_w, sc + qf * fl_w),
                            (sc - cf * fl_len, sc - sf * fl_len),
                            (sc - pf * fl_w, sc - qf * fl_w),
                        ]
                        pygame.draw.polygon(ss, (255, 255, 255, int(235 * fade_b)), star_poly)
                    surface.blit(ss, (int(mx - sc), int(my - sc)))

            # 4c. MAPPA Black-and-White Sakuga Fusion Impact Frame Flash!
            if self.purple_flash > 0.005:
                pf = min(1.0, self.purple_flash / 0.30)
                pfs = _next_fs_rgba()
                pfs.fill((246, 224, 255, int(172 * pf)))
                for li in range(40):
                    ang = li * (math.tau / 40.0) + anim_time * 1.1
                    r1 = 78.0 + (li % 3) * 32.0
                    r2 = 820.0
                    p1 = (int(mx + math.cos(ang) * r1), int(my + math.sin(ang) * r1))
                    p2 = (int(mx + math.cos(ang) * r2), int(my + math.sin(ang) * r2))
                    col_l = (14, 4, 28, int(215 * pf)) if li % 2 == 0 else (255, 255, 255, int(245 * pf))
                    pygame.draw.line(pfs, col_l, p1, p2, 5 if li % 4 == 0 else 2)
                surface.blit(pfs, (0, 0))

        # 2. DRAMATIC ANIME "DOMAIN EXPANSION" CUT-IN BANNER (bar_y = 178 -> 100% CLEANLY BELOW TOP HUD & BOSS HP BAR!)
        if t_act < 1.48:
            bt = t_act
            b_alpha = (
                min(1.0, bt / 0.16)
                if bt < 0.16
                else (1.0 if bt < 1.06 else max(0.0, (1.48 - bt) / 0.42))
            )
            bar_h = 74
            bar_y = 178
            bar = pygame.Surface((SCREEN_WIDTH, bar_h), pygame.SRCALPHA)
            bar.fill((7, 9, 26, int(226 * b_alpha)))
            accent = (
                (116, 238, 255)
                if self.skill_key == "infinite_void"
                else ((108, 252, 226) if self.skill_key == "modified_barriers" else (218, 96, 255))
            )
            pygame.draw.rect(bar, (*accent, int(32 * b_alpha)), (0, 0, SCREEN_WIDTH, bar_h // 2))
            pygame.draw.line(bar, (*accent, int(245 * b_alpha)), (0, 2), (SCREEN_WIDTH, 2), 3)
            pygame.draw.line(bar, (255, 255, 255, int(195 * b_alpha)), (0, 6), (SCREEN_WIDTH, 6), 1)
            pygame.draw.line(bar, (*accent, int(245 * b_alpha)), (0, bar_h - 3), (SCREEN_WIDTH, bar_h - 3), 3)
            pygame.draw.line(bar, (255, 255, 255, int(195 * b_alpha)), (0, bar_h - 7), (SCREEN_WIDTH, bar_h - 7), 1)
            # Dynamic anime horizontal speed lines inside banner
            for li in range(12):
                ly = 8 + li * 5
                lx0 = int((anim_time * 1050 + li * 167) % SCREEN_WIDTH)
                pygame.draw.line(bar, (*accent, int(68 * b_alpha)), (lx0, ly), (lx0 + 165, ly), 2)
            surface.blit(bar, (0, bar_y))

            title = render_outlined_text("DOMAIN EXPANSION", get_font(28, bold=True), WHITE, outline_color=(14, 16, 42), outline_width=3)
            sub_map = {
                "infinite_void": "INFINITE VOID  —  LIMITLESS COSMIC HALVING!",
                "modified_barriers": "MODIFIED BARRIERS  —  BLOCKS ERASED • PIGS SUSPENDED!",
                "hollow_purple": "IMAGINARY TECHNIQUE: HOLLOW PURPLE!",
            }
            sub_t = render_outlined_text(sub_map[self.skill_key], get_font(16, bold=True), accent, outline_color=(10, 12, 28), outline_width=2)
            title.set_alpha(int(255 * b_alpha))
            sub_t.set_alpha(int(255 * b_alpha))
            surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, bar_y + 24)))
            surface.blit(sub_t, sub_t.get_rect(center=(SCREEN_WIDTH // 2, bar_y + 54)))

            # Flanking signature symbols on the Domain banner
            if self.skill_key == "infinite_void":
                _draw_infinity_symbol(surface, SCREEN_WIDTH // 2 - 245, bar_y + 37, 30, 17, accent, width=3)
                _draw_infinity_symbol(surface, SCREEN_WIDTH // 2 + 245, bar_y + 37, 30, 17, accent, width=3)
                _draw_infinity_symbol(surface, SCREEN_WIDTH // 2 - 245, bar_y + 37, 30, 17, WHITE, width=1)
                _draw_infinity_symbol(surface, SCREEN_WIDTH // 2 + 245, bar_y + 37, 30, 17, WHITE, width=1)
            elif self.skill_key == "modified_barriers":
                for sx_h in (SCREEN_WIDTH // 2 - 275, SCREEN_WIDTH // 2 + 275):
                    pts = [(sx_h + math.cos(anim_time * 2.2 + i * math.tau / 6.0) * 21, bar_y + 37 + math.sin(anim_time * 2.2 + i * math.tau / 6.0) * 21) for i in range(6)]
                    pts2 = [(sx_h + math.cos(-anim_time * 2.8 + i * math.tau / 6.0) * 14, bar_y + 37 + math.sin(-anim_time * 2.8 + i * math.tau / 6.0) * 14) for i in range(6)]
                    pygame.draw.polygon(surface, accent, pts, 3)
                    pygame.draw.polygon(surface, WHITE, pts2, 1)
            else:
                pygame.draw.circle(surface, (62, 184, 255), (SCREEN_WIDTH // 2 - 262, bar_y + 37), 15)
                pygame.draw.circle(surface, WHITE, (SCREEN_WIDTH // 2 - 262, bar_y + 37), 8)
                pygame.draw.circle(surface, (255, 62, 82), (SCREEN_WIDTH // 2 + 262, bar_y + 37), 15)
                pygame.draw.circle(surface, WHITE, (SCREEN_WIDTH // 2 + 262, bar_y + 37), 8)


class SukunaDomainEffect:
    """Cinematic Domain Expansion controller for Cosmic Bird X Jujutsu Kaisen Cursed Sukuna (2 Arts):
    - malevolent_shrine: Summons the real JJK Fukuma Mizushi Skull-Shrine totem & unleashes a relentless 10.0s Cleave & Dismantle slash storm everywhere across pigs, bosses & walls!
    - divine_flame: Ignites Sukuna's 'Open (Fuga)' Furnace, forms a real anime Molten Fire-Bow & fires a gigantic Flame Arrow culminating in a Shibuya Thermobaric Pillar!
    """

    SKILL_ORDER: tuple[str, str] = ("malevolent_shrine", "divine_flame")

    def __init__(
        self,
        sukuna_bird: object,
        skill_key: str,
        origin_x: float,
        origin_y: float,
        game: object,
    ) -> None:
        self.sukuna_bird = sukuna_bird
        self.skill_key = skill_key  # "malevolent_shrine" | "divine_flame"
        self.origin_x = max(240.0, min(WORLD_WIDTH - 240.0, float(origin_x)))
        # Keep Sukuna low enough that the collab badge + 2 floating Domain cards NEVER clip behind top HUD!
        self.origin_y = max(326.0, min(GROUND_Y - 115.0, float(origin_y)))
        self.elapsed = 0.0
        self.alive = True

        # Overhead 2-Card Random Picker timing: 0.00->0.88s roulette spin, 0.88->1.30s jackpot lock-in!
        self.select_spin_dur = 0.88
        self.select_lock_dur = 0.42
        self.select_total = self.select_spin_dur + self.select_lock_dur
        self.target_card_idx = self.SKILL_ORDER.index(skill_key) if skill_key in self.SKILL_ORDER else 0
        total_steps = 11
        start_idx = (self.target_card_idx - (total_steps - 1)) % 2
        self.picker_sequence = [(start_idx + i) % 2 for i in range(total_steps)]
        self.picker_step_idx = 0
        self.picker_active_idx = self.picker_sequence[0]
        self.picker_locked = False
        self.domain_burst_fired = False

        # Malevolent Shrine: 0.35s dramatic Skull-Shrine rise -> EXACT 10.00s relentless Cleave & Dismantle storm (0.35->10.35s) + 0.45s fade!
        # Divine Flame (Fuga): 0.42s Furnace Ignition -> 0.76s Molten Bow Draw -> Arrow Pierce + 1.25s Shibuya Thermobaric Pillar!
        self.act_duration = 10.80 if skill_key == "malevolent_shrine" else 3.25
        self.duration = self.select_total + self.act_duration

        # Castle geometry & pig centroid
        live_pigs = [p for p in game.pigs if p.alive]  # type: ignore[attr-defined]
        live_blocks = [b for b in game.blocks if b.alive]  # type: ignore[attr-defined]
        all_xs = [float(b.body.position.x) for b in live_blocks] + [float(p.body.position.x) for p in live_pigs]
        self.castle_min_x = min(all_xs) if all_xs else max(1100.0, self.origin_x + 260.0)
        self.castle_max_x = max(all_xs) if all_xs else min(WORLD_WIDTH - 120.0, self.origin_x + 900.0)
        self.castle_cx = (self.castle_min_x + self.castle_max_x) * 0.5
        if live_pigs:
            pig_xs = [float(p.body.position.x) for p in live_pigs]
            pig_ys = [float(p.body.position.y) for p in live_pigs]
            self.pig_cx = sum(pig_xs) / len(pig_xs)
            self.pig_cy = (min(pig_ys) + max(pig_ys)) * 0.5
            self.shrine_cx = (min(pig_xs) + max(pig_xs)) * 0.5
        else:
            self.pig_cx = self.castle_cx
            self.pig_cy = GROUND_Y - 190.0
            self.shrine_cx = self.castle_cx

        # Pre-generate embers & stacked skull mound geometry for real Shibuya Malevolent Shrine!
        rng = random.Random(int(self.origin_x * 19 + self.origin_y * 29) + 666)
        self.embers: list[tuple[float, float, float, float]] = [
            (rng.uniform(0.0, SCREEN_WIDTH), rng.uniform(0.0, SCREEN_HEIGHT), rng.uniform(1.5, 4.2), rng.uniform(0.0, math.tau))
            for _ in range(72)
        ]

        # BUFFED 10.0-SECOND MALEVOLENT SHRINE STATE (relentless Cleave, Dismantle & Waffle Grid storm EVERYWHERE!)
        self.shrine_sfx_played = False
        self.shrine_flash = 0.0
        self.slash_start_t = 0.35
        self.slash_duration = 10.00
        self.slash_end_t = self.slash_start_t + self.slash_duration
        self.slash_interval = 0.062  # ~16 ferocious multi-slash beats per second across 10.0s!
        self.max_slash_beats = 162
        self.slash_timer = self.slash_interval  # Fire beat #1 immediately when Skull-Shrine rises!
        self.slash_ticks = 0
        self.total_slashes_spawned = 0
        self._init_pig_count = max(1, len(live_pigs))
        self._init_block_count = max(1, len(live_blocks))
        # Active visual slashes: [x1, y1, x2, y2, elapsed, max_life, width, style_tag (0=dismantle_white, 1=cleave_crimson, 2=giant_sweep), is_pig_hit]
        self.slashes: list[list[float]] = []

        # Divine Flame (Fuga — "Open") state!
        self.flame_dir = 1.0 if self.pig_cx >= self.origin_x - 60.0 else -1.0
        self.bow_x = max(150.0, min(WORLD_WIDTH - 150.0, self.origin_x + self.flame_dir * 76.0))
        self.bow_y = max(220.0, min(GROUND_Y - 150.0, self.origin_y))
        aim_dx = self.pig_cx - self.bow_x
        if abs(aim_dx) < 180.0:
            aim_dx = self.flame_dir * 600.0
        aim_dy = self.pig_cy - self.bow_y
        raw_ang = math.atan2(aim_dy, aim_dx)
        if self.flame_dir > 0.0:
            self.arrow_angle = max(-0.48, min(0.48, raw_ang))
        else:
            rel = ((raw_ang - math.pi + math.pi) % math.tau) - math.pi
            self.arrow_angle = math.pi + max(-0.48, min(0.48, rel))
        self.draw_sfx_played = False
        self.open_callout_fired = False
        self.arrow_fired = False
        self.arrow_alive = False
        self.arrow_x = self.bow_x
        self.arrow_y = self.bow_y
        self.arrow_trail: list[tuple[float, float]] = []
        self.flame_hit_blocks: set[int] = set()
        self.flame_hit_pigs: set[int] = set()
        self.pillar_triggered = False
        self.pillar_x = self.castle_cx
        self.pillar_timer = 0.0
        self.flame_flash = 0.0

    def camera_focus_x(self) -> float:
        if self.elapsed < self.select_total:
            return self.origin_x
        t_act = self.elapsed - self.select_total
        if self.skill_key == "malevolent_shrine":
            if t_act < self.slash_start_t:
                p = t_act / max(0.01, self.slash_start_t)
                eased = 1.0 - (1.0 - p) * (1.0 - p)
                return self.origin_x + (self.shrine_cx - self.origin_x) * eased
            return self.shrine_cx
        # Divine Flame: frame Sukuna drawing the Flame Bow, then track the gigantic Flame Arrow piercing the castle!
        if not self.arrow_fired:
            return self.origin_x + self.flame_dir * 155.0
        if self.pillar_triggered:
            return self.pillar_x
        return max(self.origin_x, min(self.castle_max_x, self.arrow_x)) if self.flame_dir > 0 else min(self.origin_x, max(self.castle_min_x, self.arrow_x))

    def _hover_sukuna(self, dt: float) -> None:
        sb = self.sukuna_bird
        if getattr(sb, "alive", False) and getattr(sb, "body", None) is not None:
            cur_x = float(sb.body.position.x)
            cur_y = float(sb.body.position.y)
            target_y = self.origin_y + math.sin(self.elapsed * 5.2) * 5.0
            nx = cur_x + (self.origin_x - cur_x) * min(1.0, dt * 10.0)
            ny = cur_y + (target_y - cur_y) * min(1.0, dt * 10.0)
            sb.body.position = (nx, ny)
            sb.body.velocity = (0.0, 0.0)
            sb.body.angular_velocity = 0.0
            sb.body.angle = 0.0
            sb.x, sb.y = nx, ny

    def _spawn_slash_arc(
        self,
        cx: float,
        cy: float,
        length: float = 84.0,
        is_pig: bool = False,
        angle: float | None = None,
        style_tag: float | None = None,
    ) -> float:
        ang = random.uniform(-math.pi, math.pi) if angle is None else angle
        half = length * random.uniform(0.46, 0.58)
        dx, dy = math.cos(ang) * half, math.sin(ang) * half
        if style_tag is None:
            st = 1.0 if (is_pig or random.random() < 0.48) else 0.0
        else:
            st = style_tag
        life = random.uniform(0.28, 0.38) if st >= 2.0 else (random.uniform(0.24, 0.34) if is_pig else random.uniform(0.20, 0.30))
        width = random.uniform(10.0, 15.0) if st >= 2.0 else (random.uniform(7.5, 11.5) if is_pig else random.uniform(5.0, 8.2))
        self.slashes.append([
            cx - dx, cy - dy, cx + dx, cy + dy,
            0.0,
            life,
            width,
            st,
            1.0 if is_pig else 0.0,
        ])
        self.total_slashes_spawned += 1
        return ang

    def _spawn_waffle_grid(self, cx: float, cy: float, span: float = 115.0, is_pig: bool = False) -> None:
        """Spawn Sukuna's iconic Spiderweb / Waffle Grid Cleave (3x3 intersecting lattice cuts)!"""
        base_ang = random.uniform(-0.45, 0.45)
        perp_ang = base_ang + math.pi * 0.5
        ca, sa = math.cos(base_ang), math.sin(base_ang)
        pa, qa = math.cos(perp_ang), math.sin(perp_ang)
        step = span * 0.28
        for idx_g in (-1, 0, 1):
            ox, oy = pa * (idx_g * step), qa * (idx_g * step)
            self._spawn_slash_arc(cx + ox, cy + oy, length=span * 1.15, is_pig=is_pig, angle=base_ang, style_tag=1.0)
            ox2, oy2 = ca * (idx_g * step), sa * (idx_g * step)
            self._spawn_slash_arc(cx + ox2, cy + oy2, length=span * 1.15, is_pig=is_pig, angle=perp_ang, style_tag=0.0)

    def update(self, dt: float, game: object) -> None:
        if not self.alive:
            return
        self.elapsed += dt
        self._hover_sukuna(dt)

        # Advance active slash fade timers (cap active list nicely for silky 60fps even during hyper-dense 10s storm!)
        if self.slashes:
            kept = []
            for sl in self.slashes:
                sl[4] += dt
                if sl[4] < sl[5]:
                    kept.append(sl)
            if len(kept) > 220:
                kept = kept[-220:]
            self.slashes = kept

        if self.pillar_timer > 0.0:
            self.pillar_timer = max(0.0, self.pillar_timer - dt)
        if self.shrine_flash > 0.0:
            self.shrine_flash = max(0.0, self.shrine_flash - dt)
        if self.flame_flash > 0.0:
            self.flame_flash = max(0.0, self.flame_flash - dt)

        # PHASE 0: Overhead 2-Card Random Picker Roulette (0.00s -> 1.30s)
        if self.elapsed < self.select_spin_dur:
            u = min(1.0, self.elapsed / max(0.01, self.select_spin_dur))
            eased_u = 1.0 - (1.0 - u) ** 2.10
            new_step = min(len(self.picker_sequence) - 1, int(eased_u * (len(self.picker_sequence) - 1)))
            if new_step != self.picker_step_idx:
                self.picker_step_idx = new_step
                self.picker_active_idx = self.picker_sequence[new_step]
                game.sounds.play("ui_click", volume=0.72, cooldown=0.025)  # type: ignore[attr-defined]
            return

        if not self.picker_locked:
            self.picker_locked = True
            self.picker_step_idx = len(self.picker_sequence) - 1
            self.picker_active_idx = self.target_card_idx
            accent = (242, 46, 66) if self.skill_key == "malevolent_shrine" else (255, 136, 32)
            cy_card = self.origin_y - 110.0
            game.sounds.play("star_ping", volume=0.95, cooldown=0.0)  # type: ignore[attr-defined]
            game.particles.spawn_ring(self.origin_x, cy_card, 145.0, WHITE, duration=0.34, width=8, fill_alpha=105)  # type: ignore[attr-defined]
            game.particles.spawn_ring(self.origin_x, cy_card, 220.0, accent, duration=0.42, width=8, fill_alpha=78)  # type: ignore[attr-defined]
            game.particles.spawn_feathers(self.origin_x, cy_card, accent, count=14)  # type: ignore[attr-defined]
            game.particles.add_shake(11.0)  # type: ignore[attr-defined]

        if self.elapsed < self.select_total:
            return

        # PHASE 1+: Execute Selected Sukuna Domain Expansion!
        t_act = self.elapsed - self.select_total
        if not self.domain_burst_fired:
            self.domain_burst_fired = True
            accent = (242, 42, 62) if self.skill_key == "malevolent_shrine" else (255, 132, 28)
            game.particles.spawn_ring(self.origin_x, self.origin_y, 260.0, WHITE, duration=0.38, width=10, fill_alpha=95)  # type: ignore[attr-defined]
            game.particles.spawn_ring(self.origin_x, self.origin_y, 390.0, accent, duration=0.46, width=10, fill_alpha=80)  # type: ignore[attr-defined]
            game.particles.add_shake(18.0)  # type: ignore[attr-defined]

        if self.skill_key == "malevolent_shrine":
            if not self.shrine_sfx_played:
                self.shrine_sfx_played = True
                self.shrine_flash = 0.26
                game.sounds.play("sukuna_shrine", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.shrine_cx, GROUND_Y - 12.0, 440.0, (238, 28, 48), duration=0.52, width=12, fill_alpha=82)  # type: ignore[attr-defined]

            # BUFFED UP TO 10.00 SECONDS OF RELENTLESS CLEAVE, DISMANTLE & WAFFLE GRID SLASH STORM — ENDS CLEANLY ONCE ALL ENEMIES ARE DEFEATED!
            has_live_enemies = any(p.alive for p in game.pigs)  # type: ignore[attr-defined]
            if not has_live_enemies and t_act >= self.slash_start_t:
                self.slash_end_t = min(self.slash_end_t, t_act)
                self.duration = min(self.duration, self.elapsed + 0.42)
            elif self.slash_start_t <= t_act <= self.slash_end_t and self.slash_ticks < self.max_slash_beats:
                self.slash_timer += dt
                tick_interval = self.slash_interval  # 162 ferocious beats packed across 10.00 seconds!
                while self.slash_timer >= tick_interval and self.slash_ticks < self.max_slash_beats:
                    self.slash_timer -= tick_interval
                    live_pigs = [p for p in game.pigs if p.alive]  # type: ignore[attr-defined]
                    if not live_pigs:
                        # All enemies are gone — finish Malevolent Shrine promptly!
                        self.slash_end_t = min(self.slash_end_t, t_act)
                        self.duration = min(self.duration, self.elapsed + 0.42)
                        break
                    self.slash_ticks += 1
                    live_blocks = [b for b in game.blocks if b.alive]  # type: ignore[attr-defined]

                    is_waffle_beat = (self.slash_ticks % 5 == 0)
                    if is_waffle_beat:
                        game.sounds.play("sukuna_cleave_heavy", volume=0.88, cooldown=0.14)  # type: ignore[attr-defined]
                        game.particles.add_shake(9.5)  # type: ignore[attr-defined]
                    else:
                        game.sounds.play("sukuna_slash", volume=0.78, cooldown=0.06)  # type: ignore[attr-defined]
                        game.particles.add_shake(6.0)  # type: ignore[attr-defined]

                    # 1. DIRECT PIG & BOSS CLEAVE EVERYWHERE: relentless adaptive slashes across all live enemies!
                    if live_pigs:
                        n_p = len(live_pigs)
                        batch_p = min(n_p, max(6, min(18, (n_p * 2 + 1) // 3)))
                        target_pigs = random.sample(live_pigs, k=batch_p)
                        for idx_p, pig in enumerate(target_pigs):
                            if not pig.alive:
                                continue
                            px, py = float(pig.body.position.x), float(pig.body.position.y)
                            pig.panic = True
                            is_boss_p = bool(getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False))
                            slash_len = pig.radius * (3.6 if is_boss_p else 3.25)
                            if is_waffle_beat and (is_boss_p or idx_p == 0):
                                self._spawn_waffle_grid(px, py, span=max(96.0, pig.radius * 3.4), is_pig=True)
                            else:
                                ang1 = self._spawn_slash_arc(px, py, length=slash_len, is_pig=True, style_tag=1.0)
                                self._spawn_slash_arc(
                                    px, py,
                                    length=slash_len * 0.94,
                                    is_pig=True,
                                    angle=ang1 + math.pi * 0.5 + random.uniform(-0.24, 0.24),
                                    style_tag=0.0,
                                )
                            # BUFFED Adaptive Cleave Damage: shreds regular garrisons across 10s, while continuously carving Mini-Bosses & Big Bosses on EVERY beat!
                            if getattr(pig, "is_boss", False):
                                pig_dmg = max(14.0, pig.max_hp * 0.0052 * random.uniform(0.92, 1.18))
                                killed = pig.take_damage(pig_dmg, raw_percent=True)
                            elif getattr(pig, "is_miniboss", False):
                                pig_dmg = max(12.0, pig.max_hp * 0.011 * random.uniform(0.92, 1.18))
                                killed = pig.take_damage(pig_dmg, raw_percent=True)
                            else:
                                pig_dmg = max(14.0, pig.max_hp * 0.145 * random.uniform(0.88, 1.35))
                                killed = pig.take_damage(pig_dmg)
                            if killed:
                                self._spawn_waffle_grid(px, py, span=max(88.0, pig.radius * 3.0), is_pig=True)
                                game._destroy_pig(pig)  # type: ignore[attr-defined]
                                game.particles.spawn_sukuna_slash_burst(px, py, radius=pig.radius * 1.45)  # type: ignore[attr-defined]
                            elif random.random() < 0.34:
                                game.particles.spawn_sukuna_slash_burst(px, py, radius=pig.radius * 0.85)  # type: ignore[attr-defined]

                    # 2. DIRECT WALL DISMANTLE EVERYWHERE: shreds fortified multi-story walls across the entire fortress!
                    if live_blocks:
                        n_b = len(live_blocks)
                        batch_b = min(n_b, max(7, min(22, (n_b + 2) // 3)))
                        target_blocks = random.sample(live_blocks, k=batch_b)
                        for idx_b, blk in enumerate(target_blocks):
                            if not blk.alive:
                                continue
                            bx, by = float(blk.body.position.x), float(blk.body.position.y)
                            blk_len = max(44.0, min(118.0, max(blk.width, blk.height) * 1.08))
                            if is_waffle_beat and idx_b < 2:
                                self._spawn_waffle_grid(bx, by, span=max(84.0, blk_len * 1.05), is_pig=False)
                            else:
                                ang_b = self._spawn_slash_arc(bx, by, length=blk_len, is_pig=False, style_tag=0.0 if idx_b % 2 == 0 else 1.0)
                                if idx_b < 5:
                                    self._spawn_slash_arc(
                                        bx, by,
                                        length=blk_len * 0.88,
                                        is_pig=False,
                                        angle=ang_b + math.pi * 0.5 + random.uniform(-0.28, 0.28),
                                        style_tag=1.0 if idx_b % 2 == 0 else 0.0,
                                    )
                            eff_mult = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                            # BUFFED Wall Dismantle damage: tears through durable high-wave walls relentlessly over 10 seconds!
                            wall_dmg = max(38.0, (blk.max_hp * 0.135 * random.uniform(0.88, 1.35)) / eff_mult)
                            if blk.take_damage(wall_dmg):
                                game._destroy_block(blk)  # type: ignore[attr-defined]
                                game.particles.spawn_sukuna_slash_burst(bx, by, radius=max(18.0, min(34.0, blk.width * 0.30)))  # type: ignore[attr-defined]
                            elif random.random() < 0.22:
                                game.particles.spawn_sukuna_slash_burst(bx, by, radius=15.0)  # type: ignore[attr-defined]

                    # 3. DOMAIN-WIDE SHIBUYA CLEAVE & DISMANTLE STORM EVERYWHERE (massive sweeping sky/ground vacuum cuts for the FULL 10.0 seconds!)
                    span_lo = max(80.0, min(self.castle_min_x - 240.0, self.shrine_cx - 560.0))
                    span_hi = min(WORLD_WIDTH - 60.0, max(self.castle_max_x + 240.0, self.shrine_cx + 560.0))
                    # Spawn 5–8 extra razor-fast vacuum Dismantle & Cleave ribbons tearing everywhere across the entire Domain!
                    n_dom_cuts = 8 if (not live_pigs and not live_blocks) else 5
                    for di in range(n_dom_cuts):
                        dx_s = random.uniform(span_lo, span_hi)
                        dy_s = random.uniform(145.0, GROUND_Y - 12.0)
                        d_len = random.uniform(135.0, 320.0) if di == 0 else random.uniform(68.0, 185.0)
                        st_d = 2.0 if (di == 0 and self.slash_ticks % 2 == 0) else (1.0 if di % 2 == 0 else 0.0)
                        self._spawn_slash_arc(dx_s, dy_s, length=d_len, is_pig=False, style_tag=st_d)
                    if is_waffle_beat:
                        wx_g = random.uniform(span_lo + 120.0, max(span_lo + 140.0, span_hi - 120.0))
                        wy_g = random.uniform(240.0, GROUND_Y - 80.0)
                        self._spawn_waffle_grid(wx_g, wy_g, span=random.uniform(140.0, 210.0), is_pig=False)
                        game.particles.spawn_sukuna_slash_burst(wx_g, wy_g, radius=32.0)  # type: ignore[attr-defined]
                        if self.slash_ticks % 27 == 0:
                            self.shrine_flash = 0.14
                            game.particles.spawn_ring(self.shrine_cx, GROUND_Y - 16.0, 420.0, (242, 32, 54), duration=0.40, width=8, fill_alpha=46)  # type: ignore[attr-defined]

                    # If that beat eliminated the final enemy, stop Malevolent Shrine right away!
                    if not any(p.alive for p in game.pigs):  # type: ignore[attr-defined]
                        self.slash_end_t = min(self.slash_end_t, t_act)
                        self.duration = min(self.duration, self.elapsed + 0.42)
                        break

        elif self.skill_key == "divine_flame":
            # Stage 0 (t_act: 0.00 -> 0.42s): "■ (OPEN)" Furnace Orb Ignition!
            # Stage 1 (t_act: 0.42 -> 1.18s): Sculpt Real Anime Fuga Molten Flame Bow & Draw Gigantic Flame Arrow!
            if t_act < 1.18:
                if not self.draw_sfx_played:
                    self.draw_sfx_played = True
                    game.sounds.play("sukuna_flame_draw", volume=0.98, cooldown=0.0)  # type: ignore[attr-defined]
                if t_act >= 0.10 and not self.open_callout_fired:
                    self.open_callout_fired = True
                    game.particles.spawn_text(self.bow_x, self.bow_y - 134.0, "■  OPEN — FUGA!", (255, 224, 108), size=26, duration=0.95)  # type: ignore[attr-defined]
                    game.particles.spawn_ring(self.bow_x, self.bow_y, 175.0, (255, 138, 28), duration=0.38, width=8, fill_alpha=72)  # type: ignore[attr-defined]
                if random.random() < 0.72:
                    game.particles.spawn_feathers(
                        self.bow_x + random.uniform(-44, 44),
                        self.bow_y + random.uniform(-82, 82),
                        random.choice([(255, 128, 26), (255, 232, 118), (242, 46, 38), WHITE]),
                        count=1,
                    )

            # Stage 2 (t_act >= 1.18s): RELEASE GIGANTIC FUGA MOLTEN FLAME ARROW PIERCING ALL WALLS & PIGS!
            if t_act >= 1.18 and not self.arrow_fired:
                self.arrow_fired = True
                self.arrow_alive = True
                self.flame_flash = 0.22
                self.arrow_x = self.bow_x
                self.arrow_y = self.bow_y
                self.arrow_trail = [(self.arrow_x, self.arrow_y)]
                game.sounds.play("sukuna_flame_fire", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.add_shake(24.0)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.bow_x, self.bow_y, 240.0, (255, 142, 34), duration=0.38, width=11, fill_alpha=95)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.bow_x, self.bow_y, 150.0, WHITE, duration=0.28, width=8, fill_alpha=115)  # type: ignore[attr-defined]
                game.particles.spawn_text(self.bow_x, self.bow_y - 78.0, "DIVINE FLAME — KAMINO FUGA!", (255, 224, 96), size=29, duration=1.35)  # type: ignore[attr-defined]

            if self.arrow_alive:
                prev_x, prev_y = self.arrow_x, self.arrow_y
                spd = 2420.0
                self.arrow_x += math.cos(self.arrow_angle) * spd * dt
                self.arrow_y += math.sin(self.arrow_angle) * spd * dt
                self.arrow_trail.append((self.arrow_x, self.arrow_y))
                if len(self.arrow_trail) > 18:
                    self.arrow_trail.pop(0)
                game.particles.add_shake(11.0)  # type: ignore[attr-defined]
                if random.random() < 0.92:
                    game.particles.spawn_divine_flame_impact(self.arrow_x, self.arrow_y, radius=26.0)  # type: ignore[attr-defined]

                # Swept-segment UNSTOPPABLE PIERCE across EVERY wall & EVERY pig along the gigantic arrow!
                seg_dx = self.arrow_x - prev_x
                seg_dy = self.arrow_y - prev_y
                seg_len_sq = max(1.0, seg_dx * seg_dx + seg_dy * seg_dy)

                for blk in list(game.blocks):  # type: ignore[attr-defined]
                    if not blk.alive or id(blk) in self.flame_hit_blocks:
                        continue
                    bx, by = float(blk.body.position.x), float(blk.body.position.y)
                    u = max(0.0, min(1.0, ((bx - prev_x) * seg_dx + (by - prev_y) * seg_dy) / seg_len_sq))
                    cx, cy = prev_x + seg_dx * u, prev_y + seg_dy * u
                    if math.hypot(bx - cx, by - cy) <= 175.0 + max(blk.width, blk.height) * 0.38:
                        self.flame_hit_blocks.add(id(blk))
                        sval = blk.score_value
                        blk.remove_from_space()
                        game.score += sval  # type: ignore[attr-defined]
                        game.particles.spawn_divine_flame_impact(bx, by, radius=max(30.0, blk.width * 0.30))  # type: ignore[attr-defined]

                for pig in list(game.pigs):  # type: ignore[attr-defined]
                    if not pig.alive or id(pig) in self.flame_hit_pigs:
                        continue
                    px, py = float(pig.body.position.x), float(pig.body.position.y)
                    u = max(0.0, min(1.0, ((px - prev_x) * seg_dx + (py - prev_y) * seg_dy) / seg_len_sq))
                    cx, cy = prev_x + seg_dx * u, prev_y + seg_dy * u
                    if math.hypot(px - cx, py - cy) <= 205.0 + pig.radius:
                        self.flame_hit_pigs.add(id(pig))
                        if getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False):
                            if pig.take_damage(pig.max_hp * (0.35 if pig.is_boss else 0.56)):
                                game._destroy_pig(pig)  # type: ignore[attr-defined]
                        else:
                            game._destroy_pig(pig)  # type: ignore[attr-defined]
                        game.particles.spawn_divine_flame_impact(px, py, radius=pig.radius * 1.7)  # type: ignore[attr-defined]

                # Detonate cataclysmic Shibuya Thermobaric Flame Pillar after piercing through the castle!
                passed_castle = (
                    (self.flame_dir > 0 and self.arrow_x >= self.castle_max_x + 45.0)
                    or (self.flame_dir < 0 and self.arrow_x <= self.castle_min_x - 45.0)
                    or self.arrow_y >= GROUND_Y - 18.0
                    or self.arrow_x > WORLD_WIDTH + 60.0
                    or self.arrow_x < -60.0
                )
                if passed_castle:
                    self.arrow_alive = False
                    if not self.pillar_triggered:
                        self.pillar_triggered = True
                        self.pillar_x = max(220.0, min(WORLD_WIDTH - 140.0, self.castle_cx))
                        self.pillar_timer = 1.25
                        self.flame_flash = 0.28
                        game.sounds.play("sukuna_flame_boom", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                        game.particles.add_shake(30.0)  # type: ignore[attr-defined]
                        game.particles.spawn_ring(self.pillar_x, GROUND_Y - 60.0, 480.0, (255, 118, 24), duration=0.62, width=15, fill_alpha=105)  # type: ignore[attr-defined]
                        game.particles.spawn_ring(self.pillar_x, GROUND_Y - 60.0, 350.0, (255, 232, 98), duration=0.50, width=11, fill_alpha=105)  # type: ignore[attr-defined]
                        game.particles.spawn_ring(self.pillar_x, GROUND_Y - 60.0, 225.0, WHITE, duration=0.38, width=9, fill_alpha=120)  # type: ignore[attr-defined]
                        # Final scorching furnace shockwave hitting remaining nearby walls & pigs!
                        for blk in list(game.blocks):  # type: ignore[attr-defined]
                            if blk.alive and abs(float(blk.body.position.x) - self.pillar_x) <= 340.0:
                                if blk.take_damage(520.0):
                                    game._destroy_block(blk)  # type: ignore[attr-defined]
                        for pig in list(game.pigs):  # type: ignore[attr-defined]
                            if pig.alive and abs(float(pig.body.position.x) - self.pillar_x) <= 350.0:
                                if pig.take_damage(440.0):
                                    game._destroy_pig(pig)  # type: ignore[attr-defined]

        if self.elapsed >= self.duration:
            self.alive = False

    def _envelope(self) -> float:
        if self.elapsed < self.select_total:
            return 0.0
        t_act = self.elapsed - self.select_total
        if t_act < 0.30:
            return t_act / 0.30
        rem = self.duration - self.elapsed
        if rem < 0.38:
            return max(0.0, rem / 0.38)
        return 1.0

    def _draw_malevolent_totem(self, surface: pygame.Surface, cx: float, rise_t: float, env: float, anim_time: float) -> None:
        """Draw the REAL Jujutsu Kaisen Anime 'Fukuma Mizushi' (Malevolent Shrine) — cached HD skull-shrine sculpture + live 60FPS rotating cursed seal & floating flames!"""
        global _SHRINE_TOTEM_CACHE
        if cx < -340 or cx > SCREEN_WIDTH + 340 or rise_t <= 0.01:
            return
        totem_h = 435
        y_off = int((1.0 - rise_t) * totem_h)
        base_y = int(GROUND_Y + 8 + y_off)
        icx = int(cx)
        sw, sh_h = 620, 490
        mc = sw // 2
        by = sh_h - 18

        if _SHRINE_TOTEM_CACHE is None:
            sh = pygame.Surface((sw, sh_h), pygame.SRCALPHA)
            al = lambda v: max(0, min(255, int(v)))

            def _shrine_horn(x0: float, y0: float, cpx: float, cpy: float, x1: float, y1: float, bw: float, segs: int = 10) -> list[tuple[float, float]]:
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
                    w = bw * ((1.0 - t) ** 0.84)
                    left_p.append((px + nx * w, py + ny * w))
                    right_p.append((px - nx * w, py - ny * w))
                return left_p + list(reversed(right_p[:-1]))

            def _draw_skull(
                sx: float,
                sy: float,
                rx: float,
                ry: float,
                shade: float = 1.0,
                red_eyes: bool = False,
                horned: bool = False,
                horn_scale: float = 1.0,
            ) -> None:
                b_hi = (int(238 * shade), int(224 * shade), int(206 * shade), al(250))
                b_lo = (int(176 * shade), int(156 * shade), int(144 * shade), al(250))
                b_out = (22, 10, 16, al(250))
                if horned:
                    for side_h in (-1.0, 1.0):
                        hp = _shrine_horn(
                            sx + side_h * rx * 0.72, sy - ry * 0.48,
                            sx + side_h * rx * 1.95 * horn_scale, sy - ry * 0.85 * horn_scale,
                            sx + side_h * rx * 1.68 * horn_scale, sy - ry * 2.25 * horn_scale,
                            bw=max(3.0, rx * 0.28 * horn_scale),
                        )
                        pygame.draw.polygon(sh, b_hi, hp)
                        pygame.draw.polygon(sh, b_out, hp, 2)
                cr_rect = (int(sx - rx), int(sy - ry), max(4, int(rx * 2)), max(4, int(ry * 1.65)))
                pygame.draw.ellipse(sh, b_hi, cr_rect)
                jaw_pts = [
                    (sx - rx * 0.72, sy + ry * 0.16),
                    (sx + rx * 0.72, sy + ry * 0.16),
                    (sx + rx * 0.50, sy + ry * 0.92),
                    (sx - rx * 0.50, sy + ry * 0.92),
                ]
                pygame.draw.polygon(sh, b_lo, jaw_pts)
                pygame.draw.ellipse(sh, b_out, cr_rect, max(1, int(rx * 0.10)))
                pygame.draw.polygon(sh, b_out, jaw_pts, max(1, int(rx * 0.10)))
                er = max(2, int(rx * 0.26))
                for es in (-1.0, 1.0):
                    ex_s = int(sx + es * rx * 0.38)
                    ey_s = int(sy - ry * 0.08)
                    pygame.draw.circle(sh, (14, 4, 10, al(252)), (ex_s, ey_s), er)
                    if red_eyes:
                        pygame.draw.circle(sh, (255, 34, 54, al(252)), (ex_s, ey_s), max(1, er - 1))
                        pygame.draw.circle(sh, (255, 224, 178, al(252)), (ex_s, ey_s), max(1, er // 2))
                pygame.draw.polygon(sh, (20, 8, 14, al(248)), [(sx, sy + ry * 0.12), (sx - rx * 0.14, sy + ry * 0.42), (sx + rx * 0.14, sy + ry * 0.42)])
                if rx >= 10.0:
                    for ti in (-2, -1, 0, 1, 2):
                        tx_t = sx + ti * (rx * 0.18)
                        pygame.draw.line(sh, (28, 12, 18, al(235)), (tx_t, sy + ry * 0.58), (tx_t, sy + ry * 0.88), 1)

            # 1. Blood-red Domain Aura & Ground Blood Pool
            pygame.draw.circle(sh, (156, 10, 26, al(78)), (mc, by - 195), 218)
            pygame.draw.circle(sh, (226, 22, 42, al(98)), (mc, by - 195), 152)
            pygame.draw.ellipse(sh, (142, 10, 24, al(186)), (mc - 245, by - 26, 490, 42))
            pygame.draw.ellipse(sh, (218, 28, 44, al(168)), (mc - 195, by - 16, 390, 24))
            for mi in range(7):
                mx_m = mc - 180 + mi * 60
                pygame.draw.circle(sh, (186, 18, 34, al(72)), (int(mx_m), by - 22 - (mi % 2) * 14), 42 + (mi % 3) * 10)

            # 2. COLOSSAL TIERED MOUND OF STACKED BLEACHED SKULLS (Authentic Fukuma Mizushi Bone Altar!)
            mound_poly = [
                (mc - 218, by - 4), (mc - 178, by - 58), (mc - 122, by - 92),
                (mc + 122, by - 92), (mc + 178, by - 58), (mc + 218, by - 4),
            ]
            pygame.draw.polygon(sh, (26, 10, 18, al(250)), mound_poly)
            skull_rows = [
                (by - 78, 9, 102, 12.5, 11.0, 0.72),
                (by - 54, 13, 148, 13.5, 12.0, 0.84),
                (by - 28, 17, 194, 14.5, 12.5, 0.96),
            ]
            for row_y, n_sk, half_span, srx, sry, shd in skull_rows:
                for ki in range(n_sk):
                    u = (ki / float(max(1, n_sk - 1))) * 2.0 - 1.0
                    sx_k = mc + u * half_span + math.sin(ki * 2.7 + row_y) * 5.0
                    sy_k = row_y + abs(u) * 10.0 + math.cos(ki * 3.1) * 3.5
                    _draw_skull(sx_k, sy_k, srx, sry, shade=shd, red_eyes=(ki == n_sk // 2 and row_y == by - 54))

            # 3. GARGANTUAN SKELETAL DEMON-JAW SHRINE TORSO & GAPING FANGED MAW ARCHWAY!
            for side in (-1.0, 1.0):
                rib_out = _shrine_horn(mc + side * 124, by - 78, mc + side * 146, by - 166, mc + side * 104, by - 242, bw=16.0)
                pygame.draw.polygon(sh, (214, 198, 184, al(248)), rib_out)
                pygame.draw.polygon(sh, (24, 10, 16, al(252)), rib_out, 2)
                pygame.draw.rect(sh, (112, 14, 28, al(250)), (int(mc + side * 88 - 11), by - 236, 22, 164))
                pygame.draw.rect(sh, (20, 8, 14, al(252)), (int(mc + side * 88 - 11), by - 236, 22, 164), 2)

            torso = [(mc - 92, by - 74), (mc - 82, by - 238), (mc + 82, by - 238), (mc + 92, by - 74)]
            pygame.draw.polygon(sh, (22, 8, 16, al(252)), torso)
            pygame.draw.polygon(sh, (198, 26, 44, al(242)), torso, 3)

            maw_pts = [
                (mc - 62, by - 76), (mc - 68, by - 148), (mc - 46, by - 204),
                (mc, by - 220), (mc + 46, by - 204), (mc + 68, by - 148), (mc + 62, by - 76),
            ]
            pygame.draw.polygon(sh, (10, 2, 8, al(254)), maw_pts)
            pygame.draw.ellipse(sh, (218, 22, 44, al(168)), (mc - 42, by - 196, 84, 118))
            pygame.draw.ellipse(sh, (255, 84, 72, al(186)), (mc - 22, by - 176, 44, 82))
            pygame.draw.ellipse(sh, (255, 226, 198, al(212)), (mc - 9, by - 156, 18, 46))
            for fi in range(-4, 5):
                fx = mc + fi * 13.5
                curve_y = abs(fi) * 4.2
                f_len = 24.0 - abs(fi) * 2.2
                pygame.draw.polygon(sh, (242, 232, 218, al(252)), [(fx - 5.5, by - 208 + curve_y), (fx + 5.5, by - 208 + curve_y), (fx, by - 208 + curve_y + f_len)])
                pygame.draw.polygon(sh, (28, 12, 18, al(252)), [(fx - 5.5, by - 208 + curve_y), (fx + 5.5, by - 208 + curve_y), (fx, by - 208 + curve_y + f_len)], 1)
                pygame.draw.polygon(sh, (234, 222, 208, al(252)), [(fx - 5.5, by - 76 - curve_y * 0.4), (fx + 5.5, by - 76 - curve_y * 0.4), (fx, by - 76 - curve_y * 0.4 - f_len * 0.86)])
                pygame.draw.polygon(sh, (28, 12, 18, al(252)), [(fx - 5.5, by - 76 - curve_y * 0.4), (fx + 5.5, by - 76 - curve_y * 0.4), (fx, by - 76 - curve_y * 0.4 - f_len * 0.86)], 1)
            pygame.draw.polygon(sh, (232, 216, 198, al(246)), maw_pts, 4)

            for ex, ey, er in ((-28, by - 224, 7), (28, by - 224, 7), (-20, by - 208, 5), (20, by - 208, 5)):
                pygame.draw.circle(sh, (255, 28, 48, al(254)), (mc + ex, ey), er)
                pygame.draw.circle(sh, (255, 232, 196, al(254)), (mc + ex, ey), max(2, er // 2))

            # 4. MULTI-TIER UPTURNED PAGODA ROOFS + 4 DEMON BULL-HORNS + 4 CHAINED SKULLS
            roof1 = [
                (mc - 198, by - 232), (mc - 244, by - 266), (mc - 148, by - 268),
                (mc - 96, by - 302), (mc + 96, by - 302),
                (mc + 148, by - 268), (mc + 244, by - 266), (mc + 198, by - 232),
            ]
            pygame.draw.polygon(sh, (28, 12, 22, al(254)), roof1)
            pygame.draw.polygon(sh, (226, 30, 50, al(248)), roof1, 3)
            for rti in range(-5, 6):
                pygame.draw.line(sh, (76, 22, 36, al(220)), (mc + rti * 18, by - 300), (mc + rti * 34, by - 238), 2)

            roof2 = [
                (mc - 146, by - 302), (mc - 188, by - 338), (mc - 96, by - 340),
                (mc, by - 388), (mc + 96, by - 340),
                (mc + 188, by - 338), (mc + 146, by - 302),
            ]
            pygame.draw.polygon(sh, (34, 12, 24, al(254)), roof2)
            pygame.draw.polygon(sh, (255, 56, 72, al(252)), roof2, 3)
            for rti in range(-4, 5):
                pygame.draw.line(sh, (92, 24, 40, al(220)), (mc + rti * 14, by - 376 + abs(rti) * 8), (mc + rti * 28, by - 306), 2)

            for side in (-1.0, 1.0):
                h_low = _shrine_horn(mc + side * 214, by - 258, mc + side * 274, by - 294, mc + side * 252, by - 368, bw=13.5)
                pygame.draw.polygon(sh, (234, 222, 204, al(252)), h_low)
                pygame.draw.polygon(sh, (26, 10, 18, al(252)), h_low, 2)
                h_hi = _shrine_horn(mc + side * 164, by - 330, mc + side * 212, by - 364, mc + side * 194, by - 422, bw=11.0)
                pygame.draw.polygon(sh, (240, 228, 210, al(252)), h_hi)
                pygame.draw.polygon(sh, (26, 10, 18, al(252)), h_hi, 2)
                ax1, ay1 = mc + side * 204, by - 236
                pygame.draw.line(sh, (196, 36, 52, al(240)), (ax1, ay1), (ax1, ay1 + 42), 2)
                _draw_skull(ax1, ay1 + 52, 13.0, 12.0, shade=0.95, red_eyes=True, horned=True, horn_scale=0.82)
                ax2, ay2 = mc + side * 150, by - 304
                pygame.draw.line(sh, (196, 36, 52, al(240)), (ax2, ay2), (ax2, ay2 + 28), 2)
                _draw_skull(ax2, ay2 + 36, 10.5, 9.5, shade=0.92, red_eyes=True, horned=True, horn_scale=0.75)

            _draw_skull(mc, by - 404, 24.0, 21.0, shade=1.0, red_eyes=True, horned=True, horn_scale=1.35)
            for side in (-1.0, 1.0):
                _draw_skull(mc + side * 138, by - 88, 21.0, 18.0, shade=0.98, red_eyes=True, horned=True, horn_scale=1.12)
            _SHRINE_TOTEM_CACHE = fast_convert_alpha(sh)

        # Live 60FPS rotating Buddhist cursed seal behind the cached Shrine
        arc_rect = (icx - 196, base_y - 391, 392, 392)
        for i in range(12):
            a = anim_time * 1.15 + i * (math.tau / 12.0)
            pygame.draw.arc(surface, (235, 42, 62), arc_rect, a, a + 0.30, 3)

        _SHRINE_TOTEM_CACHE.set_alpha(max(0, min(255, int(255 * env))))
        surface.blit(_SHRINE_TOTEM_CACHE, (icx - mc, base_y - by))

        # 4 Floating Crimson Cursed-Flame Braziers (cached tiny wisp sprite!)
        wisp = _FX_SPRITE_CACHE.get("shrine_wisp")
        if wisp is None:
            wr = pygame.Surface((36, 36), pygame.SRCALPHA)
            pygame.draw.circle(wr, (226, 26, 46, 136), (18, 18), 16)
            pygame.draw.circle(wr, (255, 92, 72, 205), (18, 18), 9)
            pygame.draw.circle(wr, (255, 240, 212, 245), (18, 18), 4)
            wisp = fast_convert_alpha(wr)
            _FX_SPRITE_CACHE["shrine_wisp"] = wisp
        wisp.set_alpha(max(0, min(255, int(255 * env))))
        for side in (-1.0, 1.0):
            for bi, (bx_o, by_o) in enumerate(((238, 178), (188, 390))):
                fbx = int(icx + side * bx_o) - 18
                fby = int(base_y - by_o + math.sin(anim_time * 5.2 + side + bi * 1.7) * 9.0) - 18
                surface.blit(wisp, (fbx, fby))

    def draw_backdrop(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        if self.elapsed < self.select_total:
            sel_env = min(1.0, self.elapsed / 0.22)
            _blit_fs_tint(surface, (20, 4, 12), int(128 * sel_env))
            return

        env = self._envelope()
        if env <= 0.01:
            return
        t_act = self.elapsed - self.select_total

        if self.skill_key == "malevolent_shrine":
            # Cached Shibuya Blood-Night Sky + Additive Blood Eclipse + Rays (eliminates 4 full-screen allocs/frame!)
            gy_i = int(GROUND_Y)
            ex = int(max(220, min(SCREEN_WIDTH - 220, self.shrine_cx - cam_x)))
            ey = 204
            ex_q = (ex // 8) * 8
            cached_base = getattr(self, "_shrine_sky_base", None)
            if cached_base is None or getattr(self, "_shrine_sky_ex", None) != ex_q:
                base = fast_convert(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)))
                bands = 32
                for bi in range(bands):
                    f0 = bi / float(bands)
                    f1 = (bi + 1) / float(bands)
                    y0 = int(f0 * gy_i)
                    y1 = int(f1 * gy_i) + 1
                    fm = ((f0 + f1) * 0.5) ** 1.65
                    pygame.draw.rect(base, (int(7 + 102 * fm), int(1 + 10 * fm), int(5 + 15 * fm)), (0, y0, SCREEN_WIDTH, max(1, y1 - y0)))
                pygame.draw.rect(base, (22, 3, 8), (0, gy_i, SCREEN_WIDTH, SCREEN_HEIGHT - gy_i))
                pygame.draw.line(base, (148, 16, 30), (0, gy_i), (SCREEN_WIDTH, gy_i), 2)
                add_l = _get_fs_rgb(1)
                add_l.fill((0, 0, 0))
                for k_gl in range(16, 0, -1):
                    u_g = k_gl / 16.0
                    rad_g = int(98 + u_g * 220)
                    v = (1.0 - u_g) ** 1.85
                    pygame.draw.circle(add_l, (int(116 * v), int(14 * v), int(22 * v)), (ex_q, ey), rad_g)
                for ri_ray in range(7):
                    ang_r = -math.pi * 0.14 + (ri_ray / 6.0) * math.pi * 1.28
                    p1_r = (ex_q + math.cos(ang_r - 0.045) * 100, ey + math.sin(ang_r - 0.045) * 100)
                    p2_r = (ex_q + math.cos(ang_r + 0.045) * 100, ey + math.sin(ang_r + 0.045) * 100)
                    p3_r = (ex_q + math.cos(ang_r + 0.085) * 620, ey + math.sin(ang_r + 0.085) * 620)
                    p4_r = (ex_q + math.cos(ang_r - 0.085) * 620, ey + math.sin(ang_r - 0.085) * 620)
                    pygame.draw.polygon(add_l, (28, 3, 6), [p1_r, p2_r, p3_r, p4_r])
                base.blit(add_l, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
                pygame.draw.circle(base, (242, 42, 62), (ex_q, ey), 102)
                pygame.draw.circle(base, (7, 1, 4), (ex_q, ey), 96)
                pygame.draw.circle(base, (255, 118, 126), (ex_q, ey), 97, 2)
                self._shrine_sky_base = base
                self._shrine_sky_ex = ex_q
                cached_base = base

            sky = _get_fs_rgb(0)
            sky.blit(cached_base, (0, 0))

            # Soft Dark Shibuya Storm Clouds (cached small sprites — zero 3.7MB full-screen SRCALPHA blit!)
            for ci_c in range(7):
                cx_c = int(((ci_c * 235 - cam_x * 0.14 - anim_time * (14 + (ci_c % 3) * 5)) % (SCREEN_WIDTH + 320)) - 160)
                cy_c = 68 + (ci_c % 3) * 34
                cw_c = 210 + (ci_c % 3) * 64
                ch_c = 42 + (ci_c % 2) * 16
                sky.blit(_get_fx_cloud_sprite(cw_c, ch_c, (10, 1, 5, 132), (74, 10, 22, 64)), (cx_c, cy_c))

            # Distant Sliced Shibuya Ruined Skyline Silhouettes along the horizon with glowing crimson Cleave cut-scars!
            par_x = cam_x * 0.22
            skyline_specs = (
                (-80, 74, 154, -22), (8, 62, 212, 26), (86, 84, 136, -18), (186, 56, 182, 20),
                (260, 92, 118, -14), (374, 66, 168, 24), (456, 78, 134, -20), (558, 58, 148, 16),
                (634, 82, 126, -18), (742, 64, 194, 28), (824, 88, 142, -22), (932, 68, 218, 24),
                (1018, 76, 152, -16), (1112, 84, 192, 22), (1212, 64, 144, -20), (1292, 90, 178, 18),
                (1398, 72, 164, -24), (1488, 86, 132, 16),
            )
            for bx_w, bw_s, bh_s, slant in skyline_specs:
                sx_b = int(bx_w - (par_x % 380))
                if sx_b + bw_s < -40 or sx_b > SCREEN_WIDTH + 40:
                    continue
                b_poly = [
                    (sx_b, gy_i),
                    (sx_b, gy_i - bh_s + max(0, slant)),
                    (sx_b + bw_s, gy_i - bh_s - min(0, slant)),
                    (sx_b + bw_s, gy_i),
                ]
                pygame.draw.polygon(sky, (14, 2, 7), b_poly)
                pygame.draw.line(sky, (176, 22, 38), b_poly[1], b_poly[2], 2)
                if bh_s > 165:
                    cut_y = gy_i - int(bh_s * 0.48)
                    pygame.draw.line(sky, (226, 28, 48), (sx_b - 6, cut_y + 14), (sx_b + bw_s + 6, cut_y - 16), 2)

            # Soft Rolling Crimson Ground Blood-Mist (cached small sprite!) & Rising Shibuya Cursed Embers!
            mist_sp = _get_fx_cloud_sprite(216, 56, (148, 14, 28, 74))
            for mi in range(12):
                mx_m = int(((mi * 135 + anim_time * (22 + (mi % 3) * 8)) % (SCREEN_WIDTH + 220)) - 110)
                my_m = gy_i - 6 + (mi % 3) * 7
                sky.blit(mist_sp, (mx_m - 108, my_m - 28))

            for sx, sy, sr, ph in self.embers:
                ry = (sy - anim_time * 112.0) % gy_i
                rx_a = (sx + math.sin(anim_time * 2.4 + ph) * 18.0) % SCREEN_WIDTH
                br = 0.50 + 0.50 * math.sin(anim_time * 5.2 + ph)
                col = (int(255 * br), int(56 * br), int(72 * br)) if int(ph * 10) % 3 != 0 else (int(245 * br), int(214 * br), int(206 * br))
                pygame.draw.circle(sky, col, (int(rx_a), int(ry)), max(1, int(sr)))

            sky.set_alpha(max(0, min(255, int(248 * env))))
            surface.blit(sky, (0, 0))

            # Draw colossal rising REAL Fukuma Mizushi Skull-Shrine centered behind the targeted battlefield!
            rise_t = min(1.0, t_act / max(0.01, self.slash_start_t))
            rise_eased = 1.0 - (1.0 - rise_t) ** 3
            self._draw_malevolent_totem(surface, self.shrine_cx - cam_x, rise_eased, env, anim_time)

        elif self.skill_key == "divine_flame":
            # Cached MAPPA Shibuya "Kamino Fuga" Volcanic Furnace Sky + pooled additive glow & small cached clouds/mist!
            gy_i = int(GROUND_Y)
            fuga_base = getattr(self, "_fuga_sky_base", None)
            if fuga_base is None:
                fb = fast_convert(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)))
                bands = 32
                for bi in range(bands):
                    f0 = bi / float(bands)
                    f1 = (bi + 1) / float(bands)
                    y0 = int(f0 * gy_i)
                    y1 = int(f1 * gy_i) + 1
                    fm = ((f0 + f1) * 0.5) ** 1.55
                    pygame.draw.rect(fb, (int(8 + 164 * fm), int(2 + 48 * (fm ** 1.32)), int(3 + 10 * fm)), (0, y0, SCREEN_WIDTH, max(1, y1 - y0)))
                pygame.draw.rect(fb, (26, 7, 4), (0, gy_i, SCREEN_WIDTH, SCREEN_HEIGHT - gy_i))
                pygame.draw.line(fb, (238, 108, 24), (0, gy_i), (SCREEN_WIDTH, gy_i), 2)
                self._fuga_sky_base = fb
                fuga_base = fb

            sky = _get_fs_rgb(0)
            sky.blit(fuga_base, (0, 0))

            # True Additive Feathered Molten Furnace Glow + Heat-Shafts in ONE pooled additive pass!
            glow_cx = int(max(120, min(SCREEN_WIDTH - 120, (self.pillar_x if self.pillar_triggered else self.bow_x) - cam_x)))
            glow_cy = int(gy_i - 140 if self.pillar_triggered else self.bow_y)
            glow_scale = 1.40 if self.pillar_triggered else 1.05
            add_f = _get_fs_rgb(1)
            add_f.fill((0, 0, 0))
            for k_gl in range(14, 0, -1):
                u_g = k_gl / 14.0
                rad_g = int((45 + u_g * 310) * glow_scale)
                v = (1.0 - u_g) ** 1.85
                boost = 1.35 if self.pillar_triggered else 1.0
                pygame.draw.circle(
                    add_f,
                    (min(255, int(118 * v * boost)), min(255, int(52 * v * boost)), min(255, int(14 * v * boost))),
                    (glow_cx, glow_cy),
                    rad_g,
                )
            for hi_r in range(6):
                rx0 = int((hi_r * 225 + math.sin(anim_time * 1.4 + hi_r) * 28) % (SCREEN_WIDTH + 160) - 80)
                pygame.draw.polygon(add_f, (24, 11, 3), [(rx0 + 95, 0), (rx0 + 175, 0), (rx0 + 48, gy_i), (rx0 - 52, gy_i)])
            sky.blit(add_f, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

            # Billowing Dark Volcanic Ash/Smoke Clouds (cached small sprites!)
            for ci_c in range(7):
                cx_c = int(((ci_c * 240 - cam_x * 0.14 + anim_time * (18 + (ci_c % 3) * 6)) % (SCREEN_WIDTH + 340)) - 170)
                cy_c = 58 + (ci_c % 3) * 36
                cw_c = 225 + (ci_c % 3) * 64
                ch_c = 46 + (ci_c % 2) * 16
                sky.blit(_get_fx_cloud_sprite(cw_c, ch_c, (12, 4, 3, 146), (132, 36, 10, 58)), (cx_c, cy_c))

            # Backlit Charred Shibuya Ruined Skyline silhouetted cleanly against the glowing molten furnace horizon!
            par_x = cam_x * 0.22
            ruin_specs = (
                (-70, 78, 146, -16), (24, 64, 198, 22), (104, 86, 128, -14), (204, 62, 174, 18),
                (282, 92, 114, -12), (392, 68, 162, 20), (476, 82, 130, -18), (576, 60, 148, 14),
                (654, 86, 122, -16), (760, 68, 188, 24), (846, 88, 138, -20), (952, 70, 208, 22),
                (1040, 78, 146, -14), (1136, 84, 184, 20), (1236, 66, 138, -18), (1318, 92, 172, 16),
                (1424, 74, 158, -20),
            )
            for bx_w, bw_s, bh_s, slant in ruin_specs:
                sx_b = int(bx_w - (par_x % 380))
                if sx_b + bw_s < -40 or sx_b > SCREEN_WIDTH + 40:
                    continue
                b_poly = [
                    (sx_b, gy_i),
                    (sx_b, gy_i - bh_s + max(0, slant)),
                    (sx_b + bw_s, gy_i - bh_s - min(0, slant)),
                    (sx_b + bw_s, gy_i),
                ]
                pygame.draw.polygon(sky, (16, 5, 4), b_poly)
                pygame.draw.line(sky, (255, 148, 36), b_poly[1], b_poly[2], 2)

            # Soft Scorching Ground Heat-Mist (cached small sprite!) & Rising Furnace Ember Storm!
            hmist_sp = _get_fx_cloud_sprite(216, 52, (226, 72, 18, 72))
            for mi in range(12):
                mx_m = int(((mi * 135 - anim_time * (26 + (mi % 3) * 8)) % (SCREEN_WIDTH + 220)) - 110)
                my_m = gy_i - 6 + (mi % 3) * 6
                sky.blit(hmist_sp, (mx_m - 108, my_m - 26))

            for sx, sy, sr, ph in self.embers:
                ry = (sy - anim_time * 210.0) % gy_i
                rx_e = (sx + math.sin(anim_time * 4.8 + ph) * 28.0) % SCREEN_WIDTH
                br = 0.50 + 0.50 * math.sin(anim_time * 6.5 + ph)
                col = (int(255 * br), int(242 * br), int(148 * br)) if (int(ph * 10) % 3 == 0) else ((int(255 * br), int(142 * br), int(32 * br)) if (int(ph * 10) % 2 == 0) else (int(242 * br), int(52 * br), int(26 * br)))
                pygame.draw.line(sky, col, (int(rx_e), int(ry)), (int(rx_e - math.cos(anim_time * 3.0 + ph) * 4.0), int(ry + 12 + sr * 4)), 2)

            sky.set_alpha(max(0, min(255, int(246 * env))))
            surface.blit(sky, (0, 0))

    def _draw_single_sukuna_card(
        self,
        surface: pygame.Surface,
        cx: float,
        cy: float,
        card_idx: int,
        scale: float,
        highlighted: bool,
        locked_winner: bool,
        alpha: int,
        anim_time: float,
    ) -> None:
        if alpha <= 6:
            return
        w = int(round(98 * scale))
        h = int(round(124 * scale))
        pad = 28

        specs = [
            ((248, 52, 72), (38, 10, 20), "MALEVOLENT", "SHRINE", "CURSED"),
            ((255, 146, 36), (44, 18, 10), "DIVINE", "FLAME", "FUGA"),
        ]
        accent, bg_col, line1, line2, rarity = specs[card_idx]
        card_s, mx, my, ex, ey = _draw_ornate_skill_card_shell(
            w, h, pad, accent, bg_col, highlighted, locked_winner, anim_time,
            card_seed=card_idx + 11, emblem_y_frac=0.39, rarity_label="" if locked_winner else rarity,
            show_pointer=(highlighted and not locked_winner),
        )
        er = max(14, int(22 * scale))
        if card_idx == 0:
            # MALEVOLENT SHRINE emblem: horned Fukuma Mizushi Skull-Shrine + crossed Cleave slashes!
            pygame.draw.circle(card_s, (226, 28, 48, 96), (ex, ey), int(er * 1.12))
            roof = [(ex - er, ey - 1), (ex - int(er * 0.56), ey - int(er * 0.62)), (ex + int(er * 0.56), ey - int(er * 0.62)), (ex + er, ey - 1)]
            pygame.draw.polygon(card_s, (22, 8, 16), roof)
            pygame.draw.polygon(card_s, (248, 46, 68), roof, 2)
            # Mini upturned shrine horns + crowning bone skull!
            for hs in (-1, 1):
                pygame.draw.line(card_s, (238, 224, 206), (ex + hs * int(er * 0.85), ey - 3), (ex + hs * int(er * 1.05), ey - int(er * 0.68)), 2)
            pygame.draw.circle(card_s, (240, 228, 210), (ex, ey - int(er * 0.72)), max(3, int(er * 0.24)))
            pygame.draw.rect(card_s, (156, 20, 36), (ex - int(er * 0.52), ey - 1, int(er * 1.04), int(er * 0.70)))
            pygame.draw.circle(card_s, (12, 2, 8), (ex, ey + int(er * 0.34)), max(3, int(er * 0.30)))
            # Crossed gleaming white-crimson Cleave slashes!
            pygame.draw.line(card_s, WHITE, (ex - er, ey - er + 5), (ex + er, ey + er - 3), 2)
            pygame.draw.line(card_s, (255, 86, 102), (ex + er, ey - er + 5), (ex - er, ey + er - 3), 2)
        else:
            # DIVINE FLAME emblem: sculpted blazing Flame Recurve Bow + piercing molten Arrow!
            # Soft furnace glow halo
            pygame.draw.circle(card_s, (226, 56, 20, 58), (ex, ey), int(er * 1.15))
            # Sculpted fiery recurve bow arc
            b_pts = []
            for k in range(13):
                u = (k / 12.0) * 2.0 - 1.0
                fx = ex - 2 + (1.0 - u * u) * (er * 0.72) - (0.28 * (u ** 4) * er)
                fy = ey + u * (er * 0.96)
                b_pts.append((fx, fy))
            # Taut glowing bowstring drawn back
            str_nock = (ex - int(er * 0.72), ey)
            pygame.draw.line(card_s, (255, 226, 134), b_pts[0], str_nock, 1)
            pygame.draw.line(card_s, (255, 226, 134), b_pts[-1], str_nock, 1)
            pygame.draw.lines(card_s, (226, 42, 34), False, b_pts, 6)
            pygame.draw.lines(card_s, (255, 156, 36), False, b_pts, 3)
            pygame.draw.lines(card_s, (255, 248, 198), False, b_pts, 1)
            # Piercing glowing flame arrow
            tip_e = (ex + er + 4, ey)
            pygame.draw.line(card_s, (255, 124, 24), str_nock, tip_e, 5)
            pygame.draw.line(card_s, WHITE, str_nock, tip_e, 2)
            pygame.draw.polygon(card_s, (255, 168, 42), [tip_e, (ex + int(er * 0.35), ey - 7), (ex + int(er * 0.56), ey), (ex + int(er * 0.35), ey + 7)])
            pygame.draw.polygon(card_s, WHITE, [tip_e, (ex + int(er * 0.52), ey - 3), (ex + int(er * 0.65), ey), (ex + int(er * 0.52), ey + 3)])

        fnt = get_font(max(9, int(round(11 * scale))), bold=True)
        t1 = render_outlined_text(line1, fnt, WHITE if (highlighted or locked_winner) else (222, 198, 202), outline_width=1)
        t2 = render_outlined_text(line2, fnt, accent, outline_width=1)
        card_s.blit(t1, t1.get_rect(center=(mx, pad + int(h * 0.72))))
        card_s.blit(t2, t2.get_rect(center=(mx, pad + int(h * 0.87))))

        if alpha < 255:
            card_s.set_alpha(max(0, min(255, alpha)))
        surface.blit(card_s, (int(cx - mx), int(cy - my)))

    def _draw_overhead_card_picker(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if self.elapsed > self.select_total + 0.22:
            return
        gx = self.origin_x - cam_x
        gy = self.origin_y
        base_x = max(168.0, min(SCREEN_WIDTH - 168.0, gx))
        base_y = max(218.0, gy - 110.0)

        pop_in = min(1.0, self.elapsed / 0.16)
        pop_eased = 1.0 - (1.0 - pop_in) ** 3
        exit_t = min(1.0, (self.elapsed - self.select_total) / 0.22) if self.elapsed > self.select_total else 0.0
        lock_t = min(1.0, max(0.0, (self.elapsed - self.select_spin_dur) / max(0.01, self.select_lock_dur))) if self.picker_locked else 0.0

        # Glowing crimson-gold energy tethers connecting Sukuna's head up to the 2 floating Domain cards (direct draw!)
        if exit_t < 0.85:
            tf = pop_eased * (1.0 - exit_t)
            for idx_c in range(2):
                if self.picker_locked and idx_c != self.target_card_idx:
                    continue
                off_x = (-66.0 if idx_c == 0 else 66.0) * pop_eased * (1.0 - lock_t if self.picker_locked else 1.0)
                is_hi = (idx_c == self.picker_active_idx)
                tcol = (int(255 * tf), int(86 * tf), int(86 * tf)) if is_hi else (int(128 * tf), int(42 * tf), int(54 * tf))
                pygame.draw.line(surface, tcol, (int(gx), int(gy - 22)), (int(base_x + off_x), int(base_y + 42)), 3 if is_hi else 1)

        draw_order = [1 - self.picker_active_idx, self.picker_active_idx]
        pointer_pos: tuple[float, float] | None = None
        for i in draw_order:
            is_active = (i == self.picker_active_idx)
            is_winner_locked = self.picker_locked and (i == self.target_card_idx)
            side_sign = -1.0 if i == 0 else 1.0
            bob = math.sin(anim_time * 6.2 + i * 2.1) * 3.5

            if self.picker_locked:
                if is_winner_locked:
                    glide = 1.0 - (1.0 - lock_t) ** 3
                    cx = base_x + side_sign * 66.0 * (1.0 - glide)
                    cy = base_y - 12.0 - glide * 6.0 + bob * 0.5
                    scale = (1.12 + 0.18 * glide) * (1.0 + 0.28 * exit_t)
                    alpha = int(255 * (1.0 - exit_t))
                    pointer_pos = (cx, cy - 60.0 * scale)
                else:
                    cx = base_x + side_sign * (66.0 + 42.0 * lock_t)
                    cy = base_y + 14.0 * lock_t
                    scale = 0.94 - 0.14 * lock_t
                    alpha = int(210 * max(0.0, 1.0 - lock_t * 1.45))
            else:
                cx = base_x + side_sign * 66.0 * pop_eased
                cy = base_y - (12.0 if is_active else 0.0) + bob
                scale = (1.10 if is_active else 0.94) * (0.4 + 0.6 * pop_eased)
                alpha = int((255 if is_active else 192) * pop_eased)
                if is_active:
                    pointer_pos = (cx, cy - 60.0 * scale)

            self._draw_single_sukuna_card(surface, cx, cy, i, scale, is_active, is_winner_locked, alpha, anim_time)

        if pointer_pos is not None and exit_t < 0.7:
            px, py = int(pointer_pos[0]), int(pointer_pos[1]) - int(abs(math.sin(anim_time * 14.0)) * 5.0)
            p_pts = [(px, py + 9), (px - 10, py - 5), (px + 10, py - 5)]
            pygame.draw.polygon(surface, (20, 8, 14), [(px, py + 12), (px - 13, py - 7), (px + 13, py - 7)])
            pygame.draw.polygon(surface, GOLD if not self.picker_locked else WHITE, p_pts)
            pygame.draw.polygon(surface, (248, 58, 76), p_pts, 2)

            hdr_alpha = int(255 * pop_eased * (1.0 - exit_t))
            hdr_y = max(122, int(base_y - 114))
            _draw_jjk_collab_header(surface, base_x, hdr_y, (248, 58, 76), alpha=hdr_alpha)

            if self.picker_locked:
                lbl_s = render_outlined_text("DOMAIN SELECTED!", get_font(14, bold=True), GOLD, outline_width=2)
                surface.blit(lbl_s, lbl_s.get_rect(center=(int(base_x), max(hdr_y + 22, py - 20))))
            else:
                lbl_s = render_outlined_text("SELECTING DOMAIN...", get_font(13, bold=True), (255, 118, 128), outline_width=2)
                surface.blit(lbl_s, lbl_s.get_rect(center=(int(base_x), hdr_y + 20)))

    def _draw_flame_bow_and_arrow(self, surface: pygame.Surface, cam_x: float, anim_time: float, t_act: float) -> None:
        """Render REAL Jujutsu Kaisen Anime 'Kamino Fuga' (Divine Flame):
        - Stage 0 (0.00->0.42s): '■ (OPEN)' Molten Furnace Orb ignition condensing scorching plasma!
        - Stage 1 (0.42->1.18s): Sculpted roaring multi-layer plasma Fire-Bow stretching organically + taut white-gold bowstring + gigantic Fuga Arrow!
        - Stage 2 (1.18s+): Unstoppable Dragon-Breath Piercing Fire Arrow + Colossal Shibuya Thermobaric Mushroom Pillar!"""
        bx = self.bow_x - cam_x
        by = self.bow_y
        ca, sa = math.cos(self.arrow_angle), math.sin(self.arrow_angle)
        px_v, py_v = -sa, ca

        # 0. STAGE 0 (0.00 -> 0.48s): "■ (OPEN)" FURNACE PLASMA ORB IGNITION right in front of Sukuna!
        if t_act < 0.50 and -260 <= bx <= SCREEN_WIDTH + 260:
            open_u = min(1.0, t_act / 0.42)
            open_fade = 1.0 if t_act < 0.36 else max(0.0, (0.50 - t_act) / 0.14)
            fs = _next_fs_rgba()
            # Imploding scorching fire spirals sucking inward into Sukuna's hands!
            for si in range(14):
                ang_s = si * (math.tau / 14.0) + anim_time * 5.2
                r_out = 210.0 * (1.0 - open_u * 0.72)
                r_in = max(14.0, 42.0 * (1.0 - open_u * 0.5))
                p0 = (bx + math.cos(ang_s) * r_out, by + math.sin(ang_s) * r_out)
                pm = (bx + math.cos(ang_s + 0.22) * ((r_out + r_in) * 0.54), by + math.sin(ang_s + 0.22) * ((r_out + r_in) * 0.54))
                p1 = (bx + math.cos(ang_s + 0.36) * r_in, by + math.sin(ang_s + 0.36) * r_in)
                sc_f = (255, 236, 128, int(196 * open_fade)) if si % 2 == 0 else (255, 96, 26, int(206 * open_fade))
                pygame.draw.lines(fs, sc_f, False, [p0, pm, p1], 3 if si % 2 == 0 else 2)
            orb_r = max(10, int((16 + 34 * open_u) * open_fade))
            pygame.draw.circle(fs, (186, 24, 18, int(112 * open_fade)), (int(bx), int(by)), int(orb_r * 2.25))
            pygame.draw.circle(fs, (255, 118, 22, int(186 * open_fade)), (int(bx), int(by)), int(orb_r * 1.48))
            pygame.draw.circle(fs, (16, 4, 6, int(238 * open_fade)), (int(bx), int(by)), orb_r + 3)
            pygame.draw.circle(fs, (255, 226, 98, int(248 * open_fade)), (int(bx), int(by)), orb_r)
            pygame.draw.circle(fs, (255, 255, 248, int(252 * open_fade)), (int(bx), int(by)), max(5, int(orb_r * 0.58)))
            surface.blit(fs, (0, 0))

        # 1. STAGE 1 (0.34 -> 1.54s): REAL ANIME SCULPTED MOLTEN PLASMA FIRE-BOW!
        bow_in = min(1.0, max(0.0, (t_act - 0.32) / 0.22))
        bow_fade = bow_in * (1.0 if t_act < 1.20 else max(0.0, 1.0 - (t_act - 1.20) / 0.34))
        if bow_fade > 0.02 and -280 <= bx <= SCREEN_WIDTH + 280:
            draw_t = min(1.0, max(0.0, (t_act - 0.42) / 0.72)) if not self.arrow_fired else max(0.0, 1.0 - (t_act - 1.18) / 0.14)
            bs = _next_fs_rgba()

            # Soft glowing volcanic heat-haze aura + subtle furnace rune ring at the grip!
            grip_x = bx + ca * 44.0
            grip_y = by + sa * 44.0
            seal_r = max(8, int((52 + 18 * draw_t) * bow_fade))
            pygame.draw.circle(bs, (226, 48, 18, max(0, min(255, int(52 * bow_fade)))), (int(grip_x), int(grip_y)), int(seal_r * 1.65))
            pygame.draw.circle(bs, (255, 168, 42, max(0, min(255, int(146 * bow_fade)))), (int(grip_x), int(grip_y)), seal_r, 2)
            for ri in range(8):
                a0 = anim_time * 3.4 + ri * (math.tau / 8.0)
                p1 = (grip_x + math.cos(a0) * seal_r * 0.78, grip_y + math.sin(a0) * seal_r * 0.78)
                p2 = (grip_x + math.cos(a0) * seal_r * 1.18, grip_y + math.sin(a0) * seal_r * 1.18)
                pygame.draw.line(bs, (255, 232, 128, max(0, min(255, int(172 * bow_fade)))), p1, p2, 2)

            # Build REAL ANIME Organic Swept Molten Plasma Recurve Fire-Bow (flexes dramatically as draw_t increases!)
            bow_h = 148.0 * (0.28 + 0.72 * bow_in) * (1.0 - 0.07 * draw_t)
            bow_fwd = 62.0 + draw_t * 16.0
            halo_out, halo_in = [], []
            outer_edge, inner_edge, mid_out, mid_in, spine_pts = [], [], [], [], []
            steps = 36
            for i in range(steps + 1):
                u = (i / float(steps)) * 2.0 - 1.0  # -1 (top fiery tip) -> +1 (bottom fiery tip)
                au = abs(u)
                # Iconic JJK Sukuna Fire-Bow double-curved reflex silhouette (bows forward, curves back under string tension, hooks dramatically at fiery tips!)
                bend_back = draw_t * 28.0 * (au ** 2.2)
                recurve_hook = 22.0 * (au ** 3) * (1.0 - au) * 4.2 - 14.0 * (au ** 4)
                fwd = (1.0 - u * u) * bow_fwd + recurve_hook - bend_back - 8.0
                lat = u * bow_h
                wiggle = math.sin(anim_time * 26.0 + u * 9.5) * 4.2 * au
                # Thick burning grip -> smoothly tapers to blazing whip-like flame horn-tips!
                thick = max(2.2, (1.0 - au * 0.80) * 19.0 * bow_fade)
                cx_p = bx + ca * (fwd + wiggle) + px_v * lat
                cy_p = by + sa * (fwd + wiggle) + py_v * lat
                spine_pts.append((cx_p, cy_p))
                halo_out.append((cx_p + ca * (thick * 2.15), cy_p + sa * (thick * 2.15)))
                halo_in.append((cx_p - ca * (thick * 1.85), cy_p - sa * (thick * 1.85)))
                outer_edge.append((cx_p + ca * thick, cy_p + sa * thick))
                inner_edge.append((cx_p - ca * thick * 0.84, cy_p - sa * thick * 0.84))
                mid_out.append((cx_p + ca * (thick * 0.56), cy_p + sa * (thick * 0.56)))
                mid_in.append((cx_p - ca * (thick * 0.48), cy_p - sa * (thick * 0.48)))

            tip_top = spine_pts[0]
            tip_bot = spine_pts[-1]
            pull_back = -10.0 - draw_t * 64.0
            nock = (bx + ca * pull_back, by + sa * pull_back)

            # Taut Incandescent White-Gold Plasma Bowstring!
            for s_w, s_rgba in (
                (max(3, int(9 * bow_fade)), (255, 92, 22, int(112 * bow_fade))),
                (max(2, int(4 * bow_fade)), (255, 214, 82, int(238 * bow_fade))),
                (max(1, int(2 * bow_fade)), (255, 255, 248, int(255 * bow_fade))),
            ):
                pygame.draw.line(bs, s_rgba, tip_top, nock, s_w)
                pygame.draw.line(bs, s_rgba, tip_bot, nock, s_w)

            # Layer 1: Wide Translucent Heat-Bloom Halo + Roaring Back-Swept Flame Crests along the whole bow!
            pygame.draw.polygon(bs, (226, 38, 22, max(0, min(255, int(76 * bow_fade)))), halo_out + list(reversed(halo_in)))
            # 20 Organic flickering fire tongues licking backward along both limbs!
            for fi in range(2, steps - 1, 2):
                p_b = spine_pts[fi]
                u_f = (fi / float(steps)) * 2.0 - 1.0
                fl_len = (24.0 + 36.0 * abs(u_f) + math.sin(anim_time * 30.0 + fi * 1.7) * 14.0) * bow_fade
                fl_w = (7.0 + 6.0 * (1.0 - abs(u_f))) * bow_fade
                f_tip = (p_b[0] - ca * fl_len + px_v * (u_f * 14.0), p_b[1] - sa * fl_len + py_v * (u_f * 14.0))
                f_poly = [f_tip, (p_b[0] + px_v * fl_w, p_b[1] + py_v * fl_w), (p_b[0] + ca * 8.0, p_b[1] + sa * 8.0), (p_b[0] - px_v * fl_w, p_b[1] - py_v * fl_w)]
                pygame.draw.polygon(bs, (238, 46, 26, max(0, min(255, int(168 * bow_fade)))), f_poly)
                f_in = [(p_b[0] - ca * (fl_len * 0.56) + px_v * (u_f * 8.0), p_b[1] - sa * (fl_len * 0.56) + py_v * (u_f * 8.0)), (p_b[0] + px_v * (fl_w * 0.52), p_b[1] + py_v * (fl_w * 0.52)), (p_b[0] - px_v * (fl_w * 0.52), p_b[1] - py_v * (fl_w * 0.52))]
                pygame.draw.polygon(bs, (255, 198, 62, max(0, min(255, int(218 * bow_fade)))), f_in)

            # Layer 2: Multi-Layer Sculpted Molten Plasma Bow Body (Crimson -> Solar Orange -> White-Gold Core!)
            pygame.draw.polygon(bs, (214, 28, 28, max(0, min(255, int(236 * bow_fade)))), outer_edge + list(reversed(inner_edge)))
            pygame.draw.polygon(bs, (255, 128, 22, max(0, min(255, int(246 * bow_fade)))), mid_out + list(reversed(mid_in)))
            pygame.draw.lines(bs, (255, 236, 126, max(0, min(255, int(252 * bow_fade)))), False, spine_pts, max(3, int(7 * bow_fade)))
            pygame.draw.lines(bs, (255, 255, 250, max(0, min(255, int(255 * bow_fade)))), False, spine_pts, max(1, int(3 * bow_fade)))

            # Layer 3: Sweeping Long Roaring Fiery Horn-Plumes whipping dramatically off top & bottom bow tips!
            for side_sign, tip in ((-1.0, tip_top), (1.0, tip_bot)):
                for fi, (flen, fw, fcol, fal) in enumerate((
                    (82.0, 18.0, (226, 36, 28), 186),
                    (58.0, 12.0, (255, 134, 24), 228),
                    (34.0, 6.0, (255, 248, 178), 252),
                )):
                    wave = math.sin(anim_time * 24.0 + fi * 1.4 + side_sign) * 9.0
                    f_tip = (
                        tip[0] - ca * flen * bow_fade + px_v * (side_sign * 22.0 + wave),
                        tip[1] - sa * flen * bow_fade + py_v * (side_sign * 22.0 + wave),
                    )
                    f_l = (tip[0] + px_v * fw * bow_fade, tip[1] + py_v * fw * bow_fade)
                    f_r = (tip[0] - px_v * fw * bow_fade, tip[1] - py_v * fw * bow_fade)
                    pygame.draw.polygon(bs, (*fcol, max(0, min(255, int(fal * bow_fade)))), [f_tip, f_l, (tip[0] + ca * 10.0, tip[1] + sa * 10.0), f_r])

            # Blazing tension star-spark right at the drawn bowstring nock!
            if draw_t > 0.10:
                nr = max(4, int((10 + 16 * draw_t) * bow_fade))
                pygame.draw.circle(bs, (255, 152, 32, max(0, min(255, int(146 * bow_fade)))), (int(nock[0]), int(nock[1])), nr)
                pygame.draw.circle(bs, (255, 255, 244, max(0, min(255, int(248 * bow_fade)))), (int(nock[0]), int(nock[1])), max(3, nr // 2))
            surface.blit(bs, (0, 0))

            # Nocked Colossal Fuga Flame Arrow blazing fiercer as Sukuna reaches full draw!
            if not self.arrow_fired and t_act >= 0.40:
                a_len = 152.0 + draw_t * 116.0
                a_tail = nock
                a_tip = (nock[0] + ca * a_len, nock[1] + sa * a_len)
                self._draw_giant_flame_arrow_body(surface, a_tail, a_tip, ca, sa, px_v, py_v, scale=0.78 + 0.44 * draw_t, anim_time=anim_time)

        # 2. GIGANTIC FIRED FUGA FLAME ARROW PIERCING STRAIGHT THROUGH CASTLE WALLS & PIGS!
        if self.arrow_alive:
            ax = self.arrow_x - cam_x
            ay = self.arrow_y

            # Roaring multi-layer SRCALPHA dragon-breath plasma wake behind the Fuga arrow!
            ws = _next_fs_rgba()
            wake_len = 430.0
            for w_len, max_hw, col, alpha in (
                (wake_len, 78.0, (196, 22, 22), 118),
                (wake_len * 0.86, 52.0, (255, 114, 22), 192),
                (wake_len * 0.66, 28.0, (255, 224, 88), 236),
                (wake_len * 0.44, 12.0, (255, 255, 246), 254),
            ):
                top_w, bot_w = [], []
                w_segs = 22
                for si in range(w_segs + 1):
                    f = si / float(w_segs)
                    d = f * w_len
                    taper = (1.0 - f) ** 1.08
                    rip = math.sin(f * 15.0 - anim_time * 36.0) * (13.0 * f * taper)
                    hw = max(1.0, max_hw * taper * (0.86 + 0.14 * math.sin(f * 22.0 - anim_time * 42.0)))
                    cx_w = ax - ca * d + px_v * rip
                    cy_w = ay - sa * d + py_v * rip
                    top_w.append((cx_w + px_v * hw, cy_w + py_v * hw))
                    bot_w.append((cx_w - px_v * hw, cy_w - py_v * hw))
                pygame.draw.polygon(ws, (*col, alpha), top_w + list(reversed(bot_w)))

            # 4 Swept Translucent Mach Fire Shock-Cones slicing off the colossal spearhead!
            for ci, (cdist, chalf, ccol) in enumerate((
                (8.0, 68.0, (255, 248, 178)),
                (62.0, 92.0, (255, 168, 38)),
                (128.0, 108.0, (242, 62, 32)),
                (198.0, 118.0, (186, 24, 28)),
            )):
                apex = (ax + ca * (36.0 - cdist), ay + sa * (36.0 - cdist))
                p_u = (apex[0] - ca * 56.0 + px_v * chalf, apex[1] - sa * 56.0 + py_v * chalf)
                p_d = (apex[0] - ca * 56.0 - px_v * chalf, apex[1] - sa * 56.0 - py_v * chalf)
                pygame.draw.lines(ws, (*ccol, 224 - ci * 28), False, [p_u, apex, p_d], max(2, 6 - ci))
                if ci < 2:
                    pygame.draw.lines(ws, (255, 255, 255, 236), False, [p_u, apex, p_d], 2)
            surface.blit(ws, (0, 0))

            a_tail = (ax - ca * 240.0, ay - sa * 240.0)
            a_tip = (ax + ca * 54.0, ay + sa * 54.0)
            self._draw_giant_flame_arrow_body(surface, a_tail, a_tip, ca, sa, px_v, py_v, scale=1.34, anim_time=anim_time)

        # 3. COLOSSAL SHIBUYA "KAMINO FUGA" THERMOBARIC INFERNO PILLAR (Nuclear-Fire Mushroom Column + Dark Smoke Collars + Ground Fire Skirts!)
        if self.pillar_timer > 0.0:
            pt = min(1.0, self.pillar_timer / 1.25)
            p_env = min(1.0, (1.25 - self.pillar_timer) / 0.14) * min(1.0, pt / 0.34)
            px_s = int(self.pillar_x - cam_x)
            if -440 <= px_s <= SCREEN_WIDTH + 440 and p_env > 0.02:
                surf_w = 820
                surf_h = int(GROUND_Y) + 24
                ps = pygame.Surface((surf_w, surf_h), pygame.SRCALPHA)
                mc = surf_w // 2
                gy = int(GROUND_Y)

                # Outer dark volcanic soot/smoke atmospheric mantle & billowing crimson-orange-white furnace column!
                for base_w, col, alpha, freq, amp in (
                    (330.0, (42, 10, 12), int(124 * p_env), 0.015, 32.0),
                    (275.0, (206, 26, 24), int(146 * p_env), 0.018, 28.0),
                    (192.0, (255, 114, 22), int(196 * p_env), 0.024, 22.0),
                    (118.0, (255, 224, 82), int(236 * p_env), 0.032, 14.0),
                    (52.0, (255, 255, 248), int(252 * p_env), 0.044, 7.0),
                ):
                    left_pts, right_pts = [], []
                    n_y = 28
                    for yi in range(n_y + 1):
                        f = yi / float(n_y)
                        yy = f * gy
                        top_flare = 1.65 * ((1.0 - f) ** 2.4)
                        bot_flare = 1.25 * (f ** 3.0)
                        profile = 0.70 + top_flare + bot_flare
                        wave_l = math.sin(yy * freq + anim_time * 20.0) * amp
                        wave_r = math.cos(yy * freq * 1.13 + anim_time * 23.0) * amp
                        hw = max(6.0, base_w * 0.5 * (0.65 + 0.35 * p_env) * profile)
                        left_pts.append((mc - hw + wave_l, yy))
                        right_pts.append((mc + hw + wave_r, yy))
                    pygame.draw.polygon(ps, (*col, max(0, min(255, alpha))), left_pts + list(reversed(right_pts)))

                # Iconic Shibuya Thermobaric Condensation Shock-Collars & Swirling Smoke Rings climbing the fire column!
                for ri in range(3):
                    ry_c = int(gy * (0.24 + ri * 0.24) - (1.0 - pt) * 75.0)
                    rrx = int((178 + ri * 38) * (0.85 + 0.30 * (1.0 - pt)))
                    rry = max(14, int(rrx * 0.19))
                    pygame.draw.ellipse(ps, (255, 232, 128, max(0, min(255, int(186 * p_env)))), (mc - rrx, ry_c - rry, rrx * 2, rry * 2), 4)
                    pygame.draw.ellipse(ps, (255, 255, 248, max(0, min(255, int(218 * p_env)))), (mc - int(rrx * 0.88), ry_c - int(rry * 0.85), int(rrx * 1.76), int(rry * 1.70)), 2)

                # Ground scorching shockwave fire-skirts tearing outward across the arena floor!
                skirt_w = int(370 * (1.28 - pt * 0.42))
                skirt_h = max(16, int(68 * p_env))
                pygame.draw.ellipse(ps, (218, 36, 22, max(0, min(255, int(146 * p_env)))), (mc - skirt_w, gy - skirt_h, skirt_w * 2, skirt_h * 2))
                pygame.draw.ellipse(ps, (255, 134, 24, max(0, min(255, int(196 * p_env)))), (mc - int(skirt_w * 0.78), gy - int(skirt_h * 0.76), int(skirt_w * 1.56), int(skirt_h * 1.52)))
                pygame.draw.ellipse(ps, (255, 248, 168, max(0, min(255, int(238 * p_env)))), (mc - int(skirt_w * 0.48), gy - int(skirt_h * 0.48), int(skirt_w * 0.96), int(skirt_h * 0.96)))

                surface.blit(ps, (px_s - mc, 0))

        # 4. MAPPA BLACK-AND-WHITE SAKUGA IGNITION FLASH on Fuga Release & Shibuya Pillar Detonation!
        if self.flame_flash > 0.0:
            fl_u = min(1.0, self.flame_flash / 0.28)
            fs_fl = _next_fs_rgba()
            if fl_u > 0.56:
                fs_fl.fill((10, 3, 4, max(0, min(255, int(186 * fl_u)))))
                # Piercing incandescent white-gold ignition flash line!
                pygame.draw.line(fs_fl, (255, 142, 28, 238), (bx, by), (bx + ca * 1450.0, by + sa * 1450.0), 26)
                pygame.draw.line(fs_fl, (255, 255, 248, 255), (bx, by), (bx + ca * 1450.0, by + sa * 1450.0), 8)
            else:
                fs_fl.fill((255, 232, 142, max(0, min(255, int(124 * fl_u)))))
            surface.blit(fs_fl, (0, 0))

    def _draw_giant_flame_arrow_body(
        self,
        surface: pygame.Surface,
        tail: tuple[float, float],
        tip: tuple[float, float],
        ca: float,
        sa: float,
        px_v: float,
        py_v: float,
        scale: float,
        anim_time: float,
    ) -> None:
        """Sculpted demonic blazing Divine Flame Arrow — tapered fire shaft, twisting flame helices & razor flame spearhead!"""
        shaft_len = max(20.0, math.hypot(tip[0] - tail[0], tip[1] - tail[1]))

        # 1. Tapered blazing flame shaft polygon (glows fiercest toward the spearhead!)
        for hw_tail, hw_head, col in (
            (9.0 * scale, 15.0 * scale, (212, 32, 36)),
            (5.5 * scale, 10.0 * scale, (255, 134, 24)),
            (2.8 * scale, 5.5 * scale, (255, 236, 118)),
            (1.2 * scale, 2.6 * scale, WHITE),
        ):
            quad = [
                (tail[0] + px_v * hw_tail, tail[1] + py_v * hw_tail),
                (tip[0] - ca * 14.0 * scale + px_v * hw_head, tip[1] - sa * 14.0 * scale + py_v * hw_head),
                (tip[0] - ca * 14.0 * scale - px_v * hw_head, tip[1] - sa * 14.0 * scale - py_v * hw_head),
                (tail[0] - px_v * hw_tail, tail[1] - py_v * hw_tail),
            ]
            pygame.draw.polygon(surface, col, quad)

        # 2. Twisting molten fire helix ribbons coiling dynamically around the arrow shaft!
        h_pts1: list[tuple[int, int]] = []
        h_pts2: list[tuple[int, int]] = []
        for hi in range(22):
            f = hi / 21.0
            d = f * (shaft_len - 22.0 * scale)
            amp = (12.0 + 10.0 * f) * scale
            w = math.sin(f * 10.5 - anim_time * 28.0) * amp
            h_pts1.append((int(tail[0] + ca * d + px_v * w), int(tail[1] + sa * d + py_v * w)))
            h_pts2.append((int(tail[0] + ca * d - px_v * w), int(tail[1] + sa * d - py_v * w)))
        if len(h_pts1) >= 2:
            pygame.draw.lines(surface, (255, 112, 22), False, h_pts1, max(2, int(4 * scale)))
            pygame.draw.lines(surface, (255, 242, 148), False, h_pts2, max(1, int(3 * scale)))

        # 3. Sculpted Swept-Back Flame Spearhead (layered razor flames — ZERO bullseye circles!)
        fl_w = math.sin(anim_time * 30.0) * 4.0 * scale
        # Outer sweeping blazing crimson fire barbs
        b_out = (tip[0] - ca * 78.0 * scale, tip[1] - sa * 78.0 * scale)
        n_out = (tip[0] - ca * 42.0 * scale, tip[1] - sa * 42.0 * scale)
        l_out = (b_out[0] + px_v * (38.0 * scale + fl_w), b_out[1] + py_v * (38.0 * scale + fl_w))
        r_out = (b_out[0] - px_v * (38.0 * scale - fl_w), b_out[1] - py_v * (38.0 * scale - fl_w))
        pygame.draw.polygon(surface, (226, 36, 36), [tip, l_out, n_out, r_out])
        # Mid molten orange fire arrowhead
        b_mid = (tip[0] - ca * 58.0 * scale, tip[1] - sa * 58.0 * scale)
        n_mid = (tip[0] - ca * 34.0 * scale, tip[1] - sa * 34.0 * scale)
        l_mid = (b_mid[0] + px_v * 27.0 * scale, b_mid[1] + py_v * 27.0 * scale)
        r_mid = (b_mid[0] - px_v * 27.0 * scale, b_mid[1] - py_v * 27.0 * scale)
        pygame.draw.polygon(surface, (255, 142, 26), [tip, l_mid, n_mid, r_mid])
        # Incandescent pure white-gold razor core tip!
        b_in = (tip[0] - ca * 40.0 * scale, tip[1] - sa * 40.0 * scale)
        n_in = (tip[0] - ca * 24.0 * scale, tip[1] - sa * 24.0 * scale)
        l_in = (b_in[0] + px_v * 14.0 * scale, b_in[1] + py_v * 14.0 * scale)
        r_in = (b_in[0] - px_v * 14.0 * scale, b_in[1] - py_v * 14.0 * scale)
        pygame.draw.polygon(surface, (255, 250, 206), [tip, l_in, n_in, r_in])
        pygame.draw.polygon(surface, WHITE, [tip, (b_in[0] + ca * 12 * scale + px_v * 6 * scale, b_in[1] + sa * 12 * scale + py_v * 6 * scale), n_in, (b_in[0] + ca * 12 * scale - px_v * 6 * scale, b_in[1] + sa * 12 * scale - py_v * 6 * scale)])

        # 4. Sleek Serrated Flame-Feather Fletching at Tail!
        for side in (-1.0, 1.0):
            fw_j = math.sin(anim_time * 26.0 + side) * 4.0 * scale
            p0 = (tail[0] + ca * 6.0 * scale, tail[1] + sa * 6.0 * scale)
            p1 = (tail[0] - ca * 22.0 * scale + px_v * (side * 28.0 * scale + fw_j), tail[1] - sa * 22.0 * scale + py_v * (side * 28.0 * scale + fw_j))
            p2 = (tail[0] + ca * 8.0 * scale + px_v * (side * 16.0 * scale), tail[1] + sa * 8.0 * scale + py_v * (side * 16.0 * scale))
            p3 = (tail[0] + ca * 24.0 * scale + px_v * (side * 22.0 * scale - fw_j * 0.5), tail[1] + sa * 24.0 * scale + py_v * (side * 22.0 * scale - fw_j * 0.5))
            p4 = (tail[0] + ca * 44.0 * scale, tail[1] + sa * 44.0 * scale)
            pygame.draw.polygon(surface, (226, 46, 32), [p0, p1, p2, p3, p4])
            pygame.draw.lines(surface, (255, 224, 102), False, [p1, p2, p3, p4], 2)

    def draw_foreground(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        gx = int(self.origin_x - cam_x)
        gy = int(self.origin_y)
        env = self._envelope()
        t_act = max(0.0, self.elapsed - self.select_total)
        aura_env = min(1.0, self.elapsed / 0.22) if self.elapsed < self.select_total else env

        # 0. Menacing crimson King of Curses aura ring around hovering Sukuna!
        if -160 <= gx <= SCREEN_WIDTH + 160 and aura_env > 0.02:
            ar = int(54 + math.sin(anim_time * 13.0) * 8)
            aura = pygame.Surface((ar * 2 + 12, ar * 2 + 12), pygame.SRCALPHA)
            ac = ar + 6
            acol = (255, 134, 32) if (self.skill_key == "divine_flame" and self.elapsed >= self.select_total) else (242, 38, 58)
            pygame.draw.circle(aura, (*acol, int(105 * aura_env)), (ac, ac), ar, 4)
            pygame.draw.circle(aura, (255, 224, 212, int(175 * aura_env)), (ac, ac), int(ar * 0.72), 2)
            surface.blit(aura, (gx - ac, gy - ac))

        # 0b. Overhead 2-Card Random Picker + COSMIC BIRD X JUJUTSU KAISEN badge!
        self._draw_overhead_card_picker(surface, cam_x, anim_time)
        if self.elapsed < self.select_total:
            return

        # 1. SKILL-SPECIFIC FOREGROUND SPECIAL EFFECTS!
        if self.skill_key == "malevolent_shrine":
            # Render multi-layer SRCALPHA Dismantle (pure-white & scarlet) + Cleave (obsidian & blood-crimson) + Colossal Domain Sweeps!
            sl_surf = _next_fs_rgba()
            for pass_pig in (False, True):
                for sl in self.slashes:
                    x1, y1, x2, y2, el, ml, w_base, st_tag, is_pig = sl
                    if (is_pig > 0.5) != pass_pig:
                        continue
                    ft = max(0.0, 1.0 - el / max(0.01, ml))
                    if ft <= 0.02:
                        continue
                    sx1, sy1 = x1 - cam_x, y1
                    sx2, sy2 = x2 - cam_x, y2
                    if max(sx1, sx2) < -180 or min(sx1, sx2) > SCREEN_WIDTH + 180:
                        continue
                    dx = sx2 - sx1
                    dy = sy2 - sy1
                    dist = math.hypot(dx, dy)
                    if dist < 2.0:
                        continue
                    nx, ny = -dy / dist, dx / dist
                    mx_s, my_s = (sx1 + sx2) * 0.5, (sy1 + sy2) * 0.5

                    # Tapered anime diamond-blade slash (needle tips, wide incandescent core at exact hit point!)
                    hw_glow = max(3.5, (w_base * 1.15 + 5.0) * ft)
                    hw_out = max(2.2, (w_base * 0.62 + 3.0) * ft)
                    hw_mid = max(1.6, (w_base * 0.44) * ft)
                    hw_core = max(1.0, (w_base * 0.22) * ft)

                    poly_glow = [(sx1, sy1), (mx_s + nx * hw_glow, my_s + ny * hw_glow), (sx2, sy2), (mx_s - nx * hw_glow, my_s - ny * hw_glow)]
                    poly_out = [(sx1, sy1), (mx_s + nx * hw_out, my_s + ny * hw_out), (sx2, sy2), (mx_s - nx * hw_out, my_s - ny * hw_out)]
                    poly_mid = [(sx1, sy1), (mx_s + nx * hw_mid, my_s + ny * hw_mid), (sx2, sy2), (mx_s - nx * hw_mid, my_s - ny * hw_mid)]
                    poly_core = [(sx1, sy1), (mx_s + nx * hw_core, my_s + ny * hw_core), (sx2, sy2), (mx_s - nx * hw_core, my_s - ny * hw_core)]

                    al_g = max(0, min(255, int(102 * ft)))
                    al_s = max(0, min(255, int(248 * ft)))
                    if st_tag >= 2.0:
                        # Giant Domain-Wide Cleave Sweep (blazing scarlet + pitch-black core rim + pure white seam!)
                        pygame.draw.polygon(sl_surf, (238, 22, 46, al_g), poly_glow)
                        pygame.draw.polygon(sl_surf, (12, 2, 8, al_s), poly_out)
                        pygame.draw.polygon(sl_surf, (255, 42, 66, al_s), poly_mid)
                        pygame.draw.polygon(sl_surf, (255, 255, 255, al_s), poly_core)
                    elif st_tag >= 1.0 or pass_pig:
                        # Adaptive CLEAVE (obsidian-black outline + blood-crimson blade + white-hot core!)
                        pygame.draw.polygon(sl_surf, (226, 22, 48, al_g), poly_glow)
                        pygame.draw.polygon(sl_surf, (14, 3, 10, al_s), poly_out)
                        pygame.draw.polygon(sl_surf, (255, 34, 58, al_s), poly_mid)
                        pygame.draw.polygon(sl_surf, (255, 255, 255, al_s), poly_core)
                    else:
                        # Vacuum DISMANTLE (razor pure-white blade with scarlet-crimson edge halo!)
                        pygame.draw.polygon(sl_surf, (255, 48, 68, int(al_g * 0.85)), poly_glow)
                        pygame.draw.polygon(sl_surf, (218, 28, 48, al_s), poly_out)
                        pygame.draw.polygon(sl_surf, (255, 224, 228, al_s), poly_mid)
                        pygame.draw.polygon(sl_surf, (255, 255, 255, al_s), poly_core)

                    if pass_pig:
                        imx, imy = int(mx_s), int(my_s)
                        r_ring = max(6, int(10 + (1.0 - ft) * 18))
                        pygame.draw.circle(sl_surf, (255, 52, 72, al_s), (imx, imy), r_ring, max(1, int(3 * ft)))
                        sp = max(4, int(13 * ft))
                        sp_w = max(1.5, 3.4 * ft)
                        pygame.draw.polygon(sl_surf, (255, 255, 255, al_s), [(mx_s - sp, my_s), (mx_s, my_s - sp_w), (mx_s + sp, my_s), (mx_s, my_s + sp_w)])
                        pygame.draw.polygon(sl_surf, (255, 255, 255, al_s), [(mx_s, my_s - sp), (mx_s + sp_w, my_s), (mx_s, my_s + sp), (mx_s - sp_w, my_s)])
            surface.blit(sl_surf, (0, 0))

            # Dramatic Shibuya Crimson-Black Sakuga Impact Flash on Domain Opening & Waffle Grid Climaxes!
            if self.shrine_flash > 0.0:
                fl_s = min(1.0, self.shrine_flash / 0.26)
                fs = _next_fs_rgba()
                if fl_s > 0.55:
                    fs.fill((14, 2, 6, max(0, min(255, int(182 * fl_s)))))
                    for k_fl in range(6):
                        fy_l = 120 + k_fl * 96
                        pygame.draw.line(fs, (255, 38, 62, 235), (0, fy_l), (SCREEN_WIDTH, fy_l + (48 if k_fl % 2 == 0 else -48)), 6)
                        pygame.draw.line(fs, (255, 255, 255, 255), (0, fy_l), (SCREEN_WIDTH, fy_l + (48 if k_fl % 2 == 0 else -48)), 2)
                else:
                    fs.fill((255, 62, 78, max(0, min(255, int(92 * fl_s)))))
                surface.blit(fs, (0, 0))

            # Live 10.0s Malevolent Shrine Cleave & Dismantle Countdown Bar cleanly below Boss HP Bar & Cut-In Banner!
            banner_dur_ms = 1.54
            if self.slash_start_t <= t_act <= self.slash_end_t:
                rem = max(0.0, self.slash_end_t - t_act)
                ratio = rem / max(0.01, self.slash_duration)
                bw_bar = 312
                bx_bar = SCREEN_WIDTH // 2 - bw_bar // 2
                by_bar = 262 if t_act < banner_dur_ms else 182
                pygame.draw.rect(surface, (16, 4, 10), (bx_bar - 3, by_bar - 3, bw_bar + 6, 16), border_radius=7)
                pygame.draw.rect(surface, (238, 28, 52), (bx_bar, by_bar, max(2, int(bw_bar * ratio)), 10), border_radius=5)
                pygame.draw.rect(surface, (255, 198, 206), (bx_bar - 3, by_bar - 3, bw_bar + 6, 16), 2, border_radius=7)
                t_lbl = render_outlined_text(
                    f"MALEVOLENT SHRINE  {rem:.1f}s / 10.0s  •  SLASHES: {self.total_slashes_spawned}",
                    get_font(12, bold=True),
                    (255, 208, 214),
                    outline_width=1,
                )
                surface.blit(t_lbl, t_lbl.get_rect(center=(SCREEN_WIDTH // 2, by_bar + 23)))

        elif self.skill_key == "divine_flame":
            self._draw_flame_bow_and_arrow(surface, cam_x, anim_time, t_act)

        # 2. DRAMATIC ANIME "DOMAIN EXPANSION" CUT-IN BANNER (cleanly below Top-Center Boss/Mini-Boss HP Bar at bar_y=178!)
        banner_dur = 1.54 if self.skill_key == "malevolent_shrine" else 1.52
        if t_act < banner_dur:
            bt = t_act
            fade_start = banner_dur - 0.34
            b_alpha = min(1.0, bt / 0.14) if bt < 0.14 else (1.0 if bt < fade_start else max(0.0, (banner_dur - bt) / 0.34))
            bar_h = 74
            bar_y = 178
            bar = pygame.Surface((SCREEN_WIDTH, bar_h), pygame.SRCALPHA)
            bar.fill((18, 3, 8, max(0, min(255, int(234 * b_alpha)))))
            accent = (248, 46, 68) if self.skill_key == "malevolent_shrine" else (255, 148, 36)
            pygame.draw.line(bar, (*accent, max(0, min(255, int(248 * b_alpha)))), (0, 2), (SCREEN_WIDTH, 2), 3)
            pygame.draw.line(bar, (*accent, max(0, min(255, int(248 * b_alpha)))), (0, bar_h - 3), (SCREEN_WIDTH, bar_h - 3), 3)
            for li in range(10):
                ly = 8 + li * 6
                lx0 = int((anim_time * 950 + li * 167) % SCREEN_WIDTH)
                pygame.draw.line(bar, (*accent, max(0, min(255, int(68 * b_alpha)))), (lx0, ly), (lx0 + 160, ly), 2)
            surface.blit(bar, (0, bar_y))

            title = render_outlined_text("DOMAIN EXPANSION", get_font(28, bold=True), WHITE, outline_color=(28, 4, 12), outline_width=3)
            sub_txt = (
                "MALEVOLENT SHRINE  —  10.0s RELENTLESS CLEAVE & DISMANTLE STORM!"
                if self.skill_key == "malevolent_shrine"
                else "DIVINE FLAME (KAMINO FUGA)  —  MOLTEN FIRE-BOW & SHIBUYA PILLAR!"
            )
            sub_t = render_outlined_text(sub_txt, get_font(15, bold=True), accent, outline_color=(22, 6, 10), outline_width=2)
            title.set_alpha(max(0, min(255, int(255 * b_alpha))))
            sub_t.set_alpha(max(0, min(255, int(255 * b_alpha))))
            surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, bar_y + 24)))
            surface.blit(sub_t, sub_t.get_rect(center=(SCREEN_WIDTH // 2, bar_y + 54)))

            # Flanking crimson cursed slashes / flame emblems on the banner!
            for side in (-1, 1):
                fx = SCREEN_WIDTH // 2 + side * 345
                fy = bar_y + 36
                if self.skill_key == "malevolent_shrine":
                    pygame.draw.line(surface, accent, (fx - 18, fy - 14), (fx + 18, fy + 14), 4)
                    pygame.draw.line(surface, WHITE, (fx + 18, fy - 14), (fx - 18, fy + 14), 2)
                else:
                    pygame.draw.circle(surface, (255, 118, 28), (fx, fy), 14)
                    pygame.draw.circle(surface, (255, 242, 138), (fx, fy), 7)


class YamiDarkMagicEffect:
    """Cinematic DARK MAGIC & SUPREME DEVIL ADRAMELECH DARK-LIGHT MAGIC controller for Captain Yami Sukehiro!
    - Normal Yami (is_devil_union=False) — 2 Cards:
        * dimension_slash_equinox: Redesigned anime Mana Zone Horizon Lock-On -> Sakuga Impact -> Colossal Equinox Crescent & Astral Void Canyon!
        * black_moon: Night Eclipse + Mana Zone Dome + EXACT 5.00-second Relativistic Black Hole Singularity!
    - DEVIL UNION: SUPREME DEVIL ADRAMELECH (is_devil_union=True) — 2 Cards:
        * final_equinox: Dark-Light Magic: Dimension Slash Final Equinox — 2 gigantic continuous Light & Dark Magic Slashes forming an Eclipse X-Rift!
        * death_thrust: Dark-Light Magic: Death Thrust — Dark & Light Magic Sword compressed twin-helix cannon blowing out enemies TWO TIMES!
    """

    SKILL_ORDER: tuple[str, str] = ("dimension_slash_equinox", "black_moon")
    DEVIL_UNION_ORDER: tuple[str, str] = ("final_equinox", "death_thrust")

    def __init__(
        self,
        yami_bird: object,
        skill_key: str,
        origin_x: float,
        origin_y: float,
        game: object,
        is_devil_union: bool = False,
    ) -> None:
        self.yami_bird = yami_bird
        self.is_devil_union = bool(is_devil_union)
        self.skill_key = skill_key  # "dimension_slash_equinox" | "black_moon" | "final_equinox" | "death_thrust"
        self.active_order = self.DEVIL_UNION_ORDER if self.is_devil_union else self.SKILL_ORDER
        self.origin_x = max(240.0, min(WORLD_WIDTH - 240.0, float(origin_x)))
        # Keep Yami low enough that the LIMITED COLLAB badge + 2 floating cards NEVER clip behind top HUD!
        self.origin_y = max(326.0, min(GROUND_Y - 115.0, float(origin_y)))
        self.elapsed = 0.0
        self.alive = True

        # Overhead 2-Card Random Picker timing: 0.00->0.88s roulette spin, 0.88->1.30s jackpot lock-in!
        self.select_spin_dur = 0.88
        self.select_lock_dur = 0.42
        self.select_total = self.select_spin_dur + self.select_lock_dur
        self.target_card_idx = self.active_order.index(skill_key) if skill_key in self.active_order else 0
        total_steps = 11
        start_idx = (self.target_card_idx - (total_steps - 1)) % 2
        self.picker_sequence = [(start_idx + i) % 2 for i in range(total_steps)]
        self.picker_step_idx = 0
        self.picker_active_idx = self.picker_sequence[0]
        self.picker_locked = False
        self.magic_burst_fired = False

        # Skill timing budgets
        if skill_key == "dimension_slash_equinox":
            self.act_duration = 2.85
        elif skill_key == "black_moon":
            self.act_duration = 5.95
        elif skill_key == "final_equinox":
            self.act_duration = 3.85
        else:  # death_thrust
            self.act_duration = 3.70
        self.duration = self.select_total + self.act_duration

        # Castle geometry & pig centroid
        live_pigs = [p for p in game.pigs if p.alive]  # type: ignore[attr-defined]
        live_blocks = [b for b in game.blocks if b.alive]  # type: ignore[attr-defined]
        all_xs = [float(b.body.position.x) for b in live_blocks] + [float(p.body.position.x) for p in live_pigs]
        all_ys = [float(b.body.position.y) for b in live_blocks] + [float(p.body.position.y) for p in live_pigs]
        self.castle_min_x = min(all_xs) if all_xs else max(1100.0, self.origin_x + 260.0)
        self.castle_max_x = max(all_xs) if all_xs else min(WORLD_WIDTH - 120.0, self.origin_x + 900.0)
        self.castle_cx = (self.castle_min_x + self.castle_max_x) * 0.5
        if live_pigs:
            pig_xs = [float(p.body.position.x) for p in live_pigs]
            pig_ys = [float(p.body.position.y) for p in live_pigs]
            self.pig_cx = sum(pig_xs) / len(pig_xs)
            self.pig_cy = (min(pig_ys) + max(pig_ys)) * 0.5
        else:
            self.pig_cx = self.castle_cx
            self.pig_cy = GROUND_Y - 190.0

        # Pre-generate twinkling night stars & eclipse motes
        rng = random.Random(int(self.origin_x * 23 + self.origin_y * 37) + 777)
        self.stars: list[tuple[float, float, float, float]] = [
            (rng.uniform(12.0, SCREEN_WIDTH - 12.0), rng.uniform(12.0, GROUND_Y - 36.0), rng.uniform(1.2, 3.4), rng.uniform(0.0, math.tau))
            for _ in range(84)
        ]

        # 1. Dimension Slash Equinox (Redesigned) shared state
        self.slash_dir = 1.0 if self.castle_cx >= self.origin_x - 80.0 else -1.0
        self.katana_draw_sfx_played = False
        self.slash_unleashed = False
        self.equinox_final_swept = False
        self.wave_x = self.origin_x + self.slash_dir * 70.0
        self.wave_start_x = self.wave_x
        self.wave_end_x = (max(self.castle_max_x + 260.0, WORLD_WIDTH - 30.0) if self.slash_dir > 0 else min(self.castle_min_x - 260.0, 30.0))
        self.rift_y = max(230.0, min(GROUND_Y - 135.0, (min(all_ys) + max(all_ys)) * 0.5 if all_ys else GROUND_Y - 200.0))
        self.rift_slope = rng.uniform(-0.075, -0.025) if self.slash_dir > 0 else rng.uniform(0.025, 0.075)
        self.equinox_hit_blocks: set[int] = set()
        self.equinox_hit_pigs: set[int] = set()
        self.cut_flashes: list[list[float]] = []
        self.rift_shards: list[tuple[float, float, float, float, float]] = [
            (rng.uniform(0.04, 0.96), rng.uniform(-1.0, 1.0), rng.uniform(10.0, 28.0), rng.uniform(0.0, math.tau), rng.uniform(22.0, 68.0))
            for _ in range(44)
        ]
        self.equinox_impact_flash = 0.0

        # 2. Dark Magic: Black Moon (Night Eclipse + Mana Zone Dome + EXACT 5.00s Black Hole Singularity!)
        self.vortex_x = self.castle_cx
        self.vortex_y = max(215.0, min(GROUND_Y - 195.0, self.pig_cy - 38.0))
        self.vacuum_start_t = 0.30
        self.vacuum_duration = 5.00  # EXACT 5.00 SECONDS of Black Hole duration!
        self.vacuum_end_t = self.vacuum_start_t + self.vacuum_duration
        self.black_moon_sfx_played = False
        self.pull_sfx_played = False
        self.pull_sfx_timer = 0.0
        self.implosion_fired = False
        self.devoured_count = 0
        self.devoured_score = 0
        self.implosion_flash = 0.0

        # 3. DEVIL UNION Skill 1: Dark-Light Magic: Dimension Slash Final Equinox (2 Gigantic Continuous Light & Dark Slashes!)
        self.fe_slope_1 = -0.135 if self.slash_dir > 0 else 0.135   # Ascending Celestial Light Rift
        self.fe_slope_2 = 0.135 if self.slash_dir > 0 else -0.135   # Descending Abyssal Dark-Light Rift (forms Eclipse X!)
        self.fe_slash1_fired = False
        self.fe_slash1_done = False
        self.fe_wave1_x = self.wave_start_x
        self.fe_hit_blocks_1: set[int] = set()
        self.fe_hit_pigs_1: set[int] = set()
        self.fe_slash2_fired = False
        self.fe_slash2_done = False
        self.fe_wave2_x = self.wave_start_x
        self.fe_hit_blocks_2: set[int] = set()
        self.fe_hit_pigs_2: set[int] = set()
        self.fe_flash1 = 0.0
        self.fe_flash2 = 0.0

        # 4. DEVIL UNION Skill 2: Dark-Light Magic: Death Thrust (Double Blowout Super-Cannon!)
        dx_t = self.pig_cx - self.origin_x
        dy_t = self.pig_cy - self.origin_y
        raw_ang = math.atan2(dy_t, dx_t if abs(dx_t) > 10.0 else self.slash_dir * 400.0)
        if self.slash_dir > 0:
            self.thrust_angle = max(-0.24, min(0.26, raw_ang))
        else:
            if raw_ang < 0:
                self.thrust_angle = min(-math.pi + 0.24, raw_ang)
            else:
                self.thrust_angle = max(math.pi - 0.26, raw_ang)
        self.thrust_charge1_sfx = False
        self.thrust_charge2_sfx = False
        self.thrust1_fired = False
        self.thrust2_fired = False
        self.thrust_recoil_offset = 0.0
        self.thrust_flash = 0.0
        self.thrust_blast_len = max(920.0, abs(self.castle_max_x - self.origin_x) + 420.0 if self.slash_dir > 0 else abs(self.origin_x - self.castle_min_x) + 420.0)
        self.thrust_hit_blocks_1: set[int] = set()
        self.thrust_hit_pigs_1: set[int] = set()
        self.thrust_hit_blocks_2: set[int] = set()
        self.thrust_hit_pigs_2: set[int] = set()

    def _swallow_entity_into_void(self, entity: object, is_pig: bool, game: object) -> None:
        """Cleanly devour a block or regular pig straight into Yami's Black Hole singularity (Bosses & Mini-Bosses are IMMUNE!)."""
        if not getattr(entity, "alive", False):
            return
        if is_pig and (getattr(entity, "is_boss", False) or getattr(entity, "is_miniboss", False)):
            return
        ex, ey = float(entity.body.position.x), float(entity.body.position.y)  # type: ignore[attr-defined]
        was_pylon = (not is_pig) and bool(getattr(entity, "is_shield_pylon", False))
        entity.remove_from_space()  # type: ignore[attr-defined]
        score_val = int(getattr(entity, "score_value", 0))
        bounty = float(getattr(game, "_challenge_score_mult", 1.0))
        if hasattr(game, "_register_combo_hit"):
            mult = float(game._register_combo_hit(ex, ey, is_pig=is_pig))  # type: ignore[attr-defined]
        else:
            mult = 1.0
        award_sc = int(round(score_val * mult * bounty))
        game.score += award_sc  # type: ignore[attr-defined]
        self.devoured_count += 1
        self.devoured_score += award_sc
        if is_pig:
            game.level_shot_kills = int(getattr(game, "level_shot_kills", 0)) + 1  # type: ignore[attr-defined]
            game.level_max_shot_kills = max(int(getattr(game, "level_max_shot_kills", 0)), int(game.level_shot_kills))  # type: ignore[attr-defined]
            if entity in game.pigs:  # type: ignore[attr-defined]
                game.pigs.remove(entity)  # type: ignore[attr-defined]
            if self.devoured_count % 2 == 1:
                game.particles.spawn_yami_void_swallow(ex, ey, radius=float(entity.radius) * 1.45)  # type: ignore[attr-defined]
        else:
            game.level_blocks_destroyed = int(getattr(game, "level_blocks_destroyed", 0)) + 1  # type: ignore[attr-defined]
            if entity in game.blocks:  # type: ignore[attr-defined]
                game.blocks.remove(entity)  # type: ignore[attr-defined]
            if was_pylon:
                game.level_pylons_broken = int(getattr(game, "level_pylons_broken", 0)) + 1  # type: ignore[attr-defined]
                rem_pyl = sum(1 for b in game.blocks if b.alive and getattr(b, "is_shield_pylon", False))  # type: ignore[attr-defined]
                if rem_pyl == 0:
                    for p in game.pigs:  # type: ignore[attr-defined]
                        p.shielded_by_pylon = False
            if self.devoured_count % 3 == 1:
                game.particles.spawn_yami_void_swallow(ex, ey, radius=22.0)  # type: ignore[attr-defined]

    def _rift_y_at(self, wx: float, slope: float | None = None) -> float:
        sl = self.rift_slope if slope is None else slope
        return max(120.0, min(GROUND_Y - 32.0, self.rift_y + (wx - self.castle_cx) * sl))

    def camera_focus_x(self) -> float:
        if self.elapsed < self.select_total:
            return self.origin_x
        t_act = self.elapsed - self.select_total
        if self.skill_key == "dimension_slash_equinox":
            if not self.slash_unleashed:
                return self.origin_x + self.slash_dir * 145.0
            if t_act < 1.48:
                return max(self.origin_x, min(self.castle_cx + 120.0, self.wave_x)) if self.slash_dir > 0 else min(self.origin_x, max(self.castle_cx - 120.0, self.wave_x))
            return self.castle_cx
        if self.skill_key == "final_equinox":
            if not self.fe_slash1_fired:
                return self.origin_x + self.slash_dir * 155.0
            if not self.fe_slash1_done:
                return max(self.origin_x, min(self.castle_cx + 120.0, self.fe_wave1_x)) if self.slash_dir > 0 else min(self.origin_x, max(self.castle_cx - 120.0, self.fe_wave1_x))
            if self.fe_slash2_fired and not self.fe_slash2_done:
                return max(self.origin_x, min(self.castle_cx + 140.0, self.fe_wave2_x)) if self.slash_dir > 0 else min(self.origin_x, max(self.castle_cx - 140.0, self.fe_wave2_x))
            return self.castle_cx
        if self.skill_key == "death_thrust":
            if t_act < 0.62:
                return self.origin_x + self.slash_dir * 180.0
            return (self.origin_x + self.castle_cx) * 0.52 + self.slash_dir * 95.0
        # Black Moon: quickly glide to frame the Dark Moon & Black Hole above the castle!
        if t_act < self.vacuum_start_t:
            p = t_act / max(0.01, self.vacuum_start_t)
            eased = 1.0 - (1.0 - p) * (1.0 - p)
            return self.origin_x + (self.vortex_x - self.origin_x) * eased
        return self.vortex_x

    def _hover_yami(self, dt: float) -> None:
        yb = self.yami_bird
        if getattr(yb, "alive", False) and getattr(yb, "body", None) is not None:
            cur_x = float(yb.body.position.x)
            cur_y = float(yb.body.position.y)
            recoil_x = math.cos(self.thrust_angle) * self.thrust_recoil_offset if self.skill_key == "death_thrust" else 0.0
            recoil_y = math.sin(self.thrust_angle) * self.thrust_recoil_offset if self.skill_key == "death_thrust" else 0.0
            target_x = self.origin_x + recoil_x
            target_y = self.origin_y + recoil_y + math.sin(self.elapsed * 5.0) * 4.5
            nx = cur_x + (target_x - cur_x) * min(1.0, dt * 14.0)
            ny = cur_y + (target_y - cur_y) * min(1.0, dt * 14.0)
            yb.body.position = (nx, ny)
            yb.body.velocity = (0.0, 0.0)
            yb.body.angular_velocity = 0.0
            yb.body.angle = 0.0
            yb.x, yb.y = nx, ny

    def _apply_equinox_slash_to_entity(self, entity: object, is_pig: bool, game: object) -> None:
        eid = id(entity)
        if is_pig:
            if eid in self.equinox_hit_pigs or not entity.alive:  # type: ignore[attr-defined]
                return
            self.equinox_hit_pigs.add(eid)
            px, py = float(entity.body.position.x), float(entity.body.position.y)  # type: ignore[attr-defined]
            ry = self._rift_y_at(px)
            dist_rift = abs(py - ry)
            entity.panic = True  # type: ignore[attr-defined]
            if getattr(entity, "is_boss", False):
                dmg = max(240.0, float(entity.max_hp) * 0.24)  # type: ignore[attr-defined]
            elif getattr(entity, "is_miniboss", False):
                dmg = max(210.0, float(entity.max_hp) * 0.44)  # type: ignore[attr-defined]
            else:
                mult = 1.28 if dist_rift < 205.0 else 0.96
                dmg = max(160.0, float(entity.max_hp) * mult)  # type: ignore[attr-defined]
            self.cut_flashes.append([px, py, math.atan(self.rift_slope) + random.uniform(-0.18, 0.18), float(entity.radius) * 4.6, 0.0, 0.42, 0.0])  # type: ignore[attr-defined]
            if entity.take_damage(dmg):  # type: ignore[attr-defined]
                game._destroy_pig(entity)  # type: ignore[attr-defined]
            game.particles.spawn_yami_dark_slash_burst(px, py, radius=float(entity.radius) * 1.55)  # type: ignore[attr-defined]
        else:
            if eid in self.equinox_hit_blocks or not entity.alive:  # type: ignore[attr-defined]
                return
            self.equinox_hit_blocks.add(eid)
            bx, by = float(entity.body.position.x), float(entity.body.position.y)  # type: ignore[attr-defined]
            ry = self._rift_y_at(bx)
            dist_rift = abs(by - ry)
            eff_mult = max(0.25, float(entity.cfg["damage_scale"]) * float(entity.level_damage_boost))  # type: ignore[attr-defined]
            mult = 1.30 if dist_rift < 185.0 else 0.82
            dmg = max(260.0, (float(entity.max_hp) * mult) / eff_mult)  # type: ignore[attr-defined]
            self.cut_flashes.append([bx, by, math.atan(self.rift_slope) + random.uniform(-0.16, 0.16), max(58.0, max(entity.width, entity.height) * 1.20), 0.0, 0.36, 0.0])  # type: ignore[attr-defined]
            if entity.take_damage(dmg):  # type: ignore[attr-defined]
                game._destroy_block(entity)  # type: ignore[attr-defined]
                game.particles.spawn_yami_dark_slash_burst(bx, by, radius=max(22.0, min(38.0, float(entity.width) * 0.32)))  # type: ignore[attr-defined]
            else:
                entity.body.activate()  # type: ignore[attr-defined]
                entity.body.velocity = (self.slash_dir * random.uniform(180.0, 350.0), random.uniform(-240.0, -80.0))  # type: ignore[attr-defined]
                if random.random() < 0.45:
                    game.particles.spawn_yami_dark_slash_burst(bx, by, radius=18.0)  # type: ignore[attr-defined]

    def _apply_final_equinox_slash_to_entity(self, entity: object, is_pig: bool, slash_num: int, game: object) -> None:
        """Apply Slash #1 (Celestial Light) or Slash #2 (Abyssal Dark-Light Final Equinox) continuously to enemies & walls."""
        eid = id(entity)
        hit_set = (self.fe_hit_pigs_1 if slash_num == 1 else self.fe_hit_pigs_2) if is_pig else (self.fe_hit_blocks_1 if slash_num == 1 else self.fe_hit_blocks_2)
        if eid in hit_set or not getattr(entity, "alive", False):
            return
        hit_set.add(eid)
        slope = self.fe_slope_1 if slash_num == 1 else self.fe_slope_2
        mode_tag = 1.0 if slash_num == 1 else 2.0  # 1.0 = Light Gold, 2.0 = Dark-Light Eclipse
        burst_mode = "light" if slash_num == 1 else "eclipse"

        if is_pig:
            px, py = float(entity.body.position.x), float(entity.body.position.y)  # type: ignore[attr-defined]
            entity.panic = True  # type: ignore[attr-defined]
            if getattr(entity, "is_boss", False):
                dmg = max(380.0, float(entity.max_hp) * (0.27 if slash_num == 1 else 0.31))  # type: ignore[attr-defined]
            elif getattr(entity, "is_miniboss", False):
                dmg = max(320.0, float(entity.max_hp) * (0.44 if slash_num == 1 else 0.52))  # type: ignore[attr-defined]
            else:
                dmg = max(240.0, float(entity.max_hp) * (0.92 if slash_num == 1 else 1.45))  # type: ignore[attr-defined]
            self.cut_flashes.append([px, py, math.atan(slope) + random.uniform(-0.14, 0.14), float(entity.radius) * 5.2, 0.0, 0.46, mode_tag])  # type: ignore[attr-defined]
            if entity.take_damage(dmg):  # type: ignore[attr-defined]
                game._destroy_pig(entity)  # type: ignore[attr-defined]
            game.particles.spawn_yami_dark_light_burst(px, py, radius=float(entity.radius) * 1.65, mode=burst_mode)  # type: ignore[attr-defined]
        else:
            bx, by = float(entity.body.position.x), float(entity.body.position.y)  # type: ignore[attr-defined]
            eff_mult = max(0.25, float(entity.cfg["damage_scale"]) * float(entity.level_damage_boost))  # type: ignore[attr-defined]
            dmg = max(360.0, (float(entity.max_hp) * (0.95 if slash_num == 1 else 1.45)) / eff_mult)  # type: ignore[attr-defined]
            self.cut_flashes.append([bx, by, math.atan(slope) + random.uniform(-0.14, 0.14), max(66.0, max(entity.width, entity.height) * 1.32), 0.0, 0.40, mode_tag])  # type: ignore[attr-defined]
            if entity.take_damage(dmg):  # type: ignore[attr-defined]
                game._destroy_block(entity)  # type: ignore[attr-defined]
                game.particles.spawn_yami_dark_light_burst(bx, by, radius=max(24.0, min(42.0, float(entity.width) * 0.34)), mode=burst_mode)  # type: ignore[attr-defined]
            else:
                entity.body.activate()  # type: ignore[attr-defined]
                entity.body.velocity = (self.slash_dir * random.uniform(220.0, 420.0), random.uniform(-260.0, -90.0))  # type: ignore[attr-defined]
                if random.random() < 0.48:
                    game.particles.spawn_yami_dark_light_burst(bx, by, radius=22.0, mode=burst_mode)  # type: ignore[attr-defined]

    def _apply_death_thrust_blowout(self, blast_num: int, game: object) -> None:
        """Dark-Light Magic: Death Thrust — violently blows out castle walls & enemies TWICE with a twin-polarity compressed cannon!"""
        ca, sa = math.cos(self.thrust_angle), math.sin(self.thrust_angle)
        nx, ny = -sa, ca
        bore_half = 215.0 if blast_num == 1 else 310.0
        hit_blocks = self.thrust_hit_blocks_1 if blast_num == 1 else self.thrust_hit_blocks_2
        hit_pigs = self.thrust_hit_pigs_1 if blast_num == 1 else self.thrust_hit_pigs_2
        mode_tag = 1.0 if blast_num == 1 else 2.0

        # 1. Blow out blocks along the Death Thrust bore & blast shock cone!
        for blk in list(game.blocks):  # type: ignore[attr-defined]
            if not blk.alive or id(blk) in hit_blocks:
                continue
            bx, by = float(blk.body.position.x), float(blk.body.position.y)
            rx, ry = bx - self.origin_x, by - self.origin_y
            along = rx * ca + ry * sa
            perp = abs(rx * nx + ry * ny)
            if along >= -40.0 and (perp <= bore_half or blast_num == 2):
                hit_blocks.add(id(blk))
                eff_mult = max(0.25, float(blk.cfg["damage_scale"]) * float(blk.level_damage_boost))
                prox = 1.25 if perp <= bore_half else 0.72
                dmg = max(340.0, (float(blk.max_hp) * (0.88 if blast_num == 1 else 1.48) * prox) / eff_mult)
                if blk.take_damage(dmg):
                    game._destroy_block(blk)  # type: ignore[attr-defined]
                    game.particles.spawn_yami_dark_light_burst(bx, by, radius=max(24.0, min(40.0, float(blk.width) * 0.34)), mode="eclipse")  # type: ignore[attr-defined]
                else:
                    # Massive directional blowout knockback!
                    blk.body.activate()
                    kick = (480.0 if blast_num == 1 else 690.0) * (1.0 if perp <= bore_half else 0.6)
                    blk.body.velocity = (ca * kick + random.uniform(-90.0, 120.0), sa * kick - random.uniform(140.0, 310.0))
                    blk.body.angular_velocity = random.uniform(-8.0, 8.0)

        # 2. Blow out pigs (regular, Mini-Boss, Big Boss) along the Death Thrust super-cannon!
        for pig in list(game.pigs):  # type: ignore[attr-defined]
            if not pig.alive or id(pig) in hit_pigs:
                continue
            px, py = float(pig.body.position.x), float(pig.body.position.y)
            rx, ry = px - self.origin_x, py - self.origin_y
            along = rx * ca + ry * sa
            perp = abs(rx * nx + ry * ny)
            if along >= -40.0 and (perp <= bore_half + 45.0 or blast_num == 2):
                hit_pigs.add(id(pig))
                pig.panic = True
                if getattr(pig, "is_boss", False):
                    dmg = max(400.0, float(pig.max_hp) * (0.28 if blast_num == 1 else 0.32))
                elif getattr(pig, "is_miniboss", False):
                    dmg = max(340.0, float(pig.max_hp) * (0.46 if blast_num == 1 else 0.56))
                else:
                    dmg = max(260.0, float(pig.max_hp) * (0.86 if blast_num == 1 else 1.55))
                self.cut_flashes.append([px, py, self.thrust_angle + random.uniform(-0.22, 0.22), float(pig.radius) * 5.0, 0.0, 0.46, mode_tag])
                if pig.take_damage(dmg):
                    game._destroy_pig(pig)  # type: ignore[attr-defined]
                else:
                    pig.body.activate()
                    kick_p = 420.0 if blast_num == 1 else 620.0
                    pig.body.velocity = (ca * kick_p, sa * kick_p - random.uniform(130.0, 260.0))
                game.particles.spawn_yami_dark_light_burst(px, py, radius=float(pig.radius) * 1.75, mode="eclipse")  # type: ignore[attr-defined]

        # 3. Colossal Blowout Detonation Rings right at the castle impact centroid!
        bx_c = self.castle_cx
        by_c = self.pig_cy
        game.particles.spawn_ring(bx_c, by_c, 340.0 if blast_num == 1 else 470.0, (255, 224, 92), duration=0.46, width=12, fill_alpha=92)  # type: ignore[attr-defined]
        game.particles.spawn_ring(bx_c, by_c, 260.0 if blast_num == 1 else 380.0, (192, 68, 255), duration=0.40, width=10, fill_alpha=96)  # type: ignore[attr-defined]
        game.particles.spawn_ring(bx_c, by_c, 165.0 if blast_num == 1 else 245.0, WHITE, duration=0.30, width=8, fill_alpha=128)  # type: ignore[attr-defined]
        for _ in range(8 if blast_num == 1 else 13):
            game.particles.spawn_yami_dark_light_burst(
                bx_c + random.uniform(-160.0, 160.0),
                by_c + random.uniform(-120.0, 110.0),
                radius=34.0 if blast_num == 1 else 46.0,
                mode="eclipse",
            )  # type: ignore[attr-defined]

    def update(self, dt: float, game: object) -> None:
        if not self.alive:
            return
        self.elapsed += dt
        # Smooth spring return on Yami's Death Thrust recoil lunge
        if abs(self.thrust_recoil_offset) > 0.1:
            self.thrust_recoil_offset *= max(0.0, 1.0 - dt * 5.8)
        self._hover_yami(dt)

        if self.cut_flashes:
            kept = []
            for cf in self.cut_flashes:
                cf[4] += dt
                if cf[4] < cf[5]:
                    kept.append(cf)
            self.cut_flashes = kept
        if self.implosion_flash > 0.0:
            self.implosion_flash = max(0.0, self.implosion_flash - dt)
        if self.equinox_impact_flash > 0.0:
            self.equinox_impact_flash = max(0.0, self.equinox_impact_flash - dt)
        if self.fe_flash1 > 0.0:
            self.fe_flash1 = max(0.0, self.fe_flash1 - dt)
        if self.fe_flash2 > 0.0:
            self.fe_flash2 = max(0.0, self.fe_flash2 - dt)
        if self.thrust_flash > 0.0:
            self.thrust_flash = max(0.0, self.thrust_flash - dt)

        # PHASE 0: Overhead 2-Card Random Picker Roulette (0.00s -> 1.30s)
        if self.elapsed < self.select_spin_dur:
            u = min(1.0, self.elapsed / max(0.01, self.select_spin_dur))
            eased_u = 1.0 - (1.0 - u) ** 2.10
            new_step = min(len(self.picker_sequence) - 1, int(eased_u * (len(self.picker_sequence) - 1)))
            if new_step != self.picker_step_idx:
                self.picker_step_idx = new_step
                self.picker_active_idx = self.picker_sequence[new_step]
                game.sounds.play("ui_click", volume=0.72, cooldown=0.025)  # type: ignore[attr-defined]
            return

        if not self.picker_locked:
            self.picker_locked = True
            self.picker_step_idx = len(self.picker_sequence) - 1
            self.picker_active_idx = self.target_card_idx
            if self.is_devil_union:
                accent = (255, 224, 96) if self.skill_key == "final_equinox" else (196, 86, 255)
            else:
                accent = (196, 78, 255) if self.skill_key == "dimension_slash_equinox" else (142, 96, 255)
            cy_card = self.origin_y - 110.0
            game.sounds.play("star_ping", volume=0.95, cooldown=0.0)  # type: ignore[attr-defined]
            game.particles.spawn_ring(self.origin_x, cy_card, 154.0, WHITE, duration=0.34, width=8, fill_alpha=105)  # type: ignore[attr-defined]
            game.particles.spawn_ring(self.origin_x, cy_card, 238.0, accent, duration=0.42, width=8, fill_alpha=82)  # type: ignore[attr-defined]
            game.particles.spawn_feathers(self.origin_x, cy_card, accent, count=16)  # type: ignore[attr-defined]
            game.particles.add_shake(12.0)  # type: ignore[attr-defined]

        if self.elapsed < self.select_total:
            return

        # PHASE 1+: Execute Selected Dark Magic or Dark-Light Devil Union Spell!
        t_act = self.elapsed - self.select_total
        if not self.magic_burst_fired:
            self.magic_burst_fired = True
            if self.is_devil_union:
                game.particles.spawn_ring(self.origin_x, self.origin_y, 285.0, (255, 224, 96), duration=0.38, width=10, fill_alpha=95)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.origin_x, self.origin_y, 410.0, (192, 66, 255), duration=0.48, width=10, fill_alpha=86)  # type: ignore[attr-defined]
                game.particles.spawn_yami_dark_light_burst(self.origin_x, self.origin_y, radius=44.0, mode="eclipse")  # type: ignore[attr-defined]
                game.particles.add_shake(20.0)  # type: ignore[attr-defined]
            else:
                accent = (192, 66, 255) if self.skill_key == "dimension_slash_equinox" else (132, 86, 255)
                game.particles.spawn_ring(self.origin_x, self.origin_y, 260.0, WHITE, duration=0.36, width=9, fill_alpha=90)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.origin_x, self.origin_y, 385.0, accent, duration=0.46, width=10, fill_alpha=82)  # type: ignore[attr-defined]
                game.particles.add_shake(17.0)  # type: ignore[attr-defined]

        if self.skill_key == "dimension_slash_equinox":
            # Stage 1 (t_act: 0.00 -> 0.85s): Mana Zone Horizon Lock-On & Dark-Cloaked Katana Iaido!
            if t_act < 0.85:
                if not self.katana_draw_sfx_played:
                    self.katana_draw_sfx_played = True
                    game.sounds.play("yami_katana_draw", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                if random.random() < 0.78:
                    game.particles.spawn_feathers(
                        self.origin_x + random.uniform(-75.0, 80.0),
                        self.origin_y + random.uniform(-85.0, 50.0),
                        random.choice([(14, 6, 26), (176, 62, 255), (236, 174, 255), WHITE]),
                        count=1,
                    )

            # Stage 2 (t_act >= 0.85s): SAKUGA IMPACT + COLOSSAL REDESIGNED DIMENSION SLASH EQUINOX!
            if t_act >= 0.85 and not self.slash_unleashed:
                self.slash_unleashed = True
                self.equinox_impact_flash = 0.28
                self.wave_x = self.wave_start_x
                game.sounds.play("yami_equinox_slash", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.add_shake(32.0)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.origin_x + self.slash_dir * 52.0, self.origin_y, 320.0, (196, 72, 255), duration=0.46, width=12, fill_alpha=98)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.origin_x + self.slash_dir * 52.0, self.origin_y, 195.0, WHITE, duration=0.30, width=8, fill_alpha=136)  # type: ignore[attr-defined]
                game.particles.spawn_text(self.origin_x + self.slash_dir * 45.0, self.origin_y - 88.0, "DIMENSION SLASH: EQUINOX!", (236, 172, 255), size=31, duration=1.45)  # type: ignore[attr-defined]

            if self.slash_unleashed and not self.equinox_final_swept:
                prev_wx = self.wave_x
                spd = 2780.0
                self.wave_x += self.slash_dir * spd * dt
                x_lo = min(prev_wx, self.wave_x) - 62.0
                x_hi = max(prev_wx, self.wave_x) + 62.0
                for blk in list(game.blocks):  # type: ignore[attr-defined]
                    if blk.alive and x_lo <= float(blk.body.position.x) <= x_hi:
                        self._apply_equinox_slash_to_entity(blk, False, game)
                for pig in list(game.pigs):  # type: ignore[attr-defined]
                    if pig.alive and x_lo <= float(pig.body.position.x) <= x_hi:
                        self._apply_equinox_slash_to_entity(pig, True, game)
                if random.random() < 0.88:
                    game.particles.spawn_yami_dark_slash_burst(self.wave_x, self._rift_y_at(self.wave_x) + random.uniform(-145.0, 145.0), radius=32.0)  # type: ignore[attr-defined]
                reached_end = (self.slash_dir > 0 and self.wave_x >= self.wave_end_x) or (self.slash_dir < 0 and self.wave_x <= self.wave_end_x)
                if reached_end or t_act >= 1.56:
                    self.equinox_final_swept = True
                    for blk in list(game.blocks):  # type: ignore[attr-defined]
                        if blk.alive:
                            self._apply_equinox_slash_to_entity(blk, False, game)
                    for pig in list(game.pigs):  # type: ignore[attr-defined]
                        if pig.alive:
                            self._apply_equinox_slash_to_entity(pig, True, game)
                    game.particles.add_shake(24.0)  # type: ignore[attr-defined]

        elif self.skill_key == "final_equinox":
            # DEVIL UNION SKILL 1: DARK-LIGHT MAGIC — DIMENSION SLASH FINAL EQUINOX (2 GIGANTIC CONTINUOUS SLASHES!)
            if t_act < 0.72:
                if not self.katana_draw_sfx_played:
                    self.katana_draw_sfx_played = True
                    game.sounds.play("yami_katana_draw", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                if random.random() < 0.82:
                    game.particles.spawn_feathers(
                        self.origin_x + random.uniform(-80.0, 85.0),
                        self.origin_y + random.uniform(-90.0, 55.0),
                        random.choice([(255, 224, 96), WHITE, (186, 62, 255), (14, 6, 26)]),
                        count=1,
                    )

            # GIGANTIC SLASH #1 (t_act >= 0.72s): CELESTIAL LIGHT MAGIC DIMENSION SLASH!
            if t_act >= 0.72 and not self.fe_slash1_fired:
                self.fe_slash1_fired = True
                self.fe_flash1 = 0.26
                self.fe_wave1_x = self.wave_start_x
                game.sounds.play("yami_final_equinox_1", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.add_shake(30.0)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.origin_x + self.slash_dir * 52.0, self.origin_y, 340.0, (255, 224, 92), duration=0.45, width=12, fill_alpha=102)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.origin_x + self.slash_dir * 52.0, self.origin_y, 210.0, WHITE, duration=0.30, width=9, fill_alpha=140)  # type: ignore[attr-defined]
                game.particles.spawn_text(self.origin_x + self.slash_dir * 45.0, self.origin_y - 92.0, "LIGHT SLASH: FIRST EQUINOX!", (255, 236, 134), size=30, duration=1.20)  # type: ignore[attr-defined]

            if self.fe_slash1_fired and not self.fe_slash1_done:
                prev_x1 = self.fe_wave1_x
                self.fe_wave1_x += self.slash_dir * 2950.0 * dt
                x_lo, x_hi = min(prev_x1, self.fe_wave1_x) - 68.0, max(prev_x1, self.fe_wave1_x) + 68.0
                for blk in list(game.blocks):  # type: ignore[attr-defined]
                    if blk.alive and x_lo <= float(blk.body.position.x) <= x_hi:
                        self._apply_final_equinox_slash_to_entity(blk, False, 1, game)
                for pig in list(game.pigs):  # type: ignore[attr-defined]
                    if pig.alive and x_lo <= float(pig.body.position.x) <= x_hi:
                        self._apply_final_equinox_slash_to_entity(pig, True, 1, game)
                if random.random() < 0.88:
                    game.particles.spawn_yami_dark_light_burst(self.fe_wave1_x, self._rift_y_at(self.fe_wave1_x, self.fe_slope_1) + random.uniform(-165.0, 165.0), radius=34.0, mode="light")  # type: ignore[attr-defined]
                reached1 = (self.slash_dir > 0 and self.fe_wave1_x >= self.wave_end_x) or (self.slash_dir < 0 and self.fe_wave1_x <= self.wave_end_x)
                if reached1 or t_act >= 1.40:
                    self.fe_slash1_done = True
                    for blk in list(game.blocks):  # type: ignore[attr-defined]
                        if blk.alive:
                            self._apply_final_equinox_slash_to_entity(blk, False, 1, game)
                    for pig in list(game.pigs):  # type: ignore[attr-defined]
                        if pig.alive:
                            self._apply_final_equinox_slash_to_entity(pig, True, 1, game)

            # GIGANTIC SLASH #2 (t_act >= 1.48s — CONTINUOUS!): ABYSSAL DARK-LIGHT FINAL EQUINOX!
            if t_act >= 1.48 and not self.fe_slash2_fired:
                self.fe_slash2_fired = True
                self.fe_flash2 = 0.34
                self.fe_wave2_x = self.wave_start_x
                game.sounds.play("yami_final_equinox_2", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.add_shake(36.0)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.origin_x + self.slash_dir * 54.0, self.origin_y, 380.0, (192, 68, 255), duration=0.50, width=13, fill_alpha=106)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.origin_x + self.slash_dir * 54.0, self.origin_y, 260.0, (255, 224, 92), duration=0.40, width=10, fill_alpha=115)  # type: ignore[attr-defined]
                game.particles.spawn_text(self.castle_cx, self.rift_y - 95.0, "DARK-LIGHT FINAL EQUINOX!!", (255, 228, 118), size=34, duration=1.55)  # type: ignore[attr-defined]

            if self.fe_slash2_fired and not self.fe_slash2_done:
                prev_x2 = self.fe_wave2_x
                self.fe_wave2_x += self.slash_dir * 2900.0 * dt
                x_lo, x_hi = min(prev_x2, self.fe_wave2_x) - 76.0, max(prev_x2, self.fe_wave2_x) + 76.0
                for blk in list(game.blocks):  # type: ignore[attr-defined]
                    if blk.alive and x_lo <= float(blk.body.position.x) <= x_hi:
                        self._apply_final_equinox_slash_to_entity(blk, False, 2, game)
                for pig in list(game.pigs):  # type: ignore[attr-defined]
                    if pig.alive and x_lo <= float(pig.body.position.x) <= x_hi:
                        self._apply_final_equinox_slash_to_entity(pig, True, 2, game)
                if random.random() < 0.92:
                    game.particles.spawn_yami_dark_light_burst(self.fe_wave2_x, self._rift_y_at(self.fe_wave2_x, self.fe_slope_2) + random.uniform(-185.0, 185.0), radius=40.0, mode="eclipse")  # type: ignore[attr-defined]
                reached2 = (self.slash_dir > 0 and self.fe_wave2_x >= self.wave_end_x) or (self.slash_dir < 0 and self.fe_wave2_x <= self.wave_end_x)
                if reached2 or t_act >= 2.25:
                    self.fe_slash2_done = True
                    for blk in list(game.blocks):  # type: ignore[attr-defined]
                        if blk.alive:
                            self._apply_final_equinox_slash_to_entity(blk, False, 2, game)
                    for pig in list(game.pigs):  # type: ignore[attr-defined]
                        if pig.alive:
                            self._apply_final_equinox_slash_to_entity(pig, True, 2, game)
                    # Final Eclipse X-Cross Detonation right at the intersection of the 2 gigantic rifts!
                    game.particles.spawn_ring(self.castle_cx, self.rift_y, 440.0, (255, 224, 96), duration=0.52, width=13, fill_alpha=95)  # type: ignore[attr-defined]
                    game.particles.spawn_ring(self.castle_cx, self.rift_y, 340.0, (192, 68, 255), duration=0.46, width=11, fill_alpha=100)  # type: ignore[attr-defined]
                    game.particles.add_shake(28.0)  # type: ignore[attr-defined]

        elif self.skill_key == "death_thrust":
            # DEVIL UNION SKILL 2: DARK-LIGHT MAGIC — DEATH THRUST (TWO GIGANTIC DOUBLE-BLOWOUT CANNONS!)
            if t_act < 0.68:
                if not self.thrust_charge1_sfx:
                    self.thrust_charge1_sfx = True
                    game.sounds.play("yami_death_thrust_charge", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                if random.random() < 0.80:
                    game.particles.spawn_feathers(
                        self.origin_x + random.uniform(-85.0, 85.0),
                        self.origin_y + random.uniform(-85.0, 85.0),
                        random.choice([(192, 68, 255), (255, 224, 92), WHITE]),
                        count=1,
                    )

            # BLOWOUT #1 (t_act >= 0.68s): FIRST DARK-LIGHT DEATH THRUST!
            if t_act >= 0.68 and not self.thrust1_fired:
                self.thrust1_fired = True
                self.thrust_recoil_offset = 54.0
                self.thrust_flash = 0.26
                game.sounds.play("yami_death_thrust_1", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.add_shake(30.0)  # type: ignore[attr-defined]
                game.particles.spawn_text(self.origin_x + self.slash_dir * 80.0, self.origin_y - 90.0, "DEATH THRUST — BLOWOUT I!", (255, 228, 118), size=30, duration=1.15)  # type: ignore[attr-defined]
                self._apply_death_thrust_blowout(1, game)

            if 0.68 <= t_act < 1.54 and random.random() < 0.65:
                ca_t, sa_t = math.cos(self.thrust_angle), math.sin(self.thrust_angle)
                dist_s = random.uniform(120.0, min(self.thrust_blast_len, 1100.0))
                game.particles.spawn_yami_dark_light_burst(self.origin_x + ca_t * dist_s, self.origin_y + sa_t * dist_s + random.uniform(-65, 65), radius=22.0, mode="eclipse")  # type: ignore[attr-defined]

            # Recoil & Second Compression (t_act: 1.60 -> 2.02s)
            if 1.60 <= t_act < 2.02 and not self.thrust_charge2_sfx:
                self.thrust_charge2_sfx = True
                self.thrust_recoil_offset = -24.0
                game.sounds.play("yami_death_thrust_charge", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.origin_x, self.origin_y, 240.0, (255, 224, 96), duration=0.32, width=8, fill_alpha=88)  # type: ignore[attr-defined]

            # BLOWOUT #2 (t_act >= 2.02s): SECOND OVERDRIVE SUPREME DOUBLE BLOWOUT!
            if t_act >= 2.02 and not self.thrust2_fired:
                self.thrust2_fired = True
                self.thrust_recoil_offset = 72.0
                self.thrust_flash = 0.36
                game.sounds.play("yami_death_thrust_2", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.add_shake(38.0)  # type: ignore[attr-defined]
                game.particles.spawn_text(self.castle_cx, self.pig_cy - 108.0, "DEATH THRUST — SECOND BLOWOUT!!", (255, 238, 146), size=34, duration=1.50)  # type: ignore[attr-defined]
                self._apply_death_thrust_blowout(2, game)

            if 2.02 <= t_act < 3.08 and random.random() < 0.78:
                ca_t, sa_t = math.cos(self.thrust_angle), math.sin(self.thrust_angle)
                dist_s = random.uniform(120.0, min(self.thrust_blast_len, 1180.0))
                game.particles.spawn_yami_dark_light_burst(self.origin_x + ca_t * dist_s, self.origin_y + sa_t * dist_s + random.uniform(-95, 95), radius=28.0, mode="eclipse")  # type: ignore[attr-defined]

        elif self.skill_key == "black_moon":
            if not self.black_moon_sfx_played:
                self.black_moon_sfx_played = True
                game.sounds.play("yami_black_moon_open", volume=0.98, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.vortex_x, self.vortex_y, 320.0, (148, 88, 255), duration=0.52, width=10, fill_alpha=78)  # type: ignore[attr-defined]
                game.particles.spawn_text(self.vortex_x, self.vortex_y - 110.0, "MANA ZONE: BLACK MOON!", (208, 156, 255), size=30, duration=1.55)  # type: ignore[attr-defined]

            # HIGH-VELOCITY RELATIVISTIC BLACK HOLE VACUUM (t_act: 0.30s -> 5.30s) — violently rips enemies & walls straight into the singularity!
            if self.vacuum_start_t <= t_act <= self.vacuum_end_t:
                self.pull_sfx_timer -= dt
                if not self.pull_sfx_played or self.pull_sfx_timer <= 0.0:
                    self.pull_sfx_played = True
                    self.pull_sfx_timer = 1.35
                    game.sounds.play("yami_black_hole_pull", volume=0.95, cooldown=0.0)  # type: ignore[attr-defined]
                vac_prog = min(1.0, (t_act - self.vacuum_start_t) / max(0.01, self.vacuum_duration))
                game.particles.add_shake(3.4 + 4.2 * vac_prog)  # type: ignore[attr-defined]

                vx_c, vy_c = self.vortex_x, self.vortex_y
                pull_boost = 0.78 + 0.92 * (vac_prog ** 0.82)

                for blk in list(game.blocks):  # type: ignore[attr-defined]
                    if not blk.alive:
                        continue
                    bx, by = float(blk.body.position.x), float(blk.body.position.y)
                    dx, dy = vx_c - bx, vy_c - by
                    dist = math.hypot(dx, dy)
                    if dist < 80.0:
                        self._swallow_entity_into_void(blk, False, game)
                        continue
                    nx, ny = dx / max(1.0, dist), dy / max(1.0, dist)
                    tx, ty = -ny, nx
                    inward_spd = min(520.0, (215.0 + max(0.0, 1200.0 - dist) * 0.24) * pull_boost)
                    swirl_spd = min(195.0, (145.0 + 45.0 * (1.0 - vac_prog)) * (1.0 - min(0.70, dist / 1350.0)))
                    blk.body.activate()
                    blk.body.apply_force_at_world_point((0.0, -GRAVITY * blk.body.mass * 0.92), blk.body.position)
                    blend = min(1.0, dt * (4.2 + 4.0 * vac_prog))
                    cur_vx, cur_vy = float(blk.body.velocity.x), float(blk.body.velocity.y)
                    tgt_vx = nx * inward_spd + tx * swirl_spd
                    tgt_vy = ny * inward_spd + ty * swirl_spd - 30.0
                    blk.body.velocity = (cur_vx + (tgt_vx - cur_vx) * blend, cur_vy + (tgt_vy - cur_vy) * blend)
                    blk.body.angular_velocity = max(-5.6, min(5.6, float(blk.body.angular_velocity) + 4.0 * dt))
                    if dist < 175.0:
                        eff_mult = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                        if blk.take_damage((blk.max_hp * 0.62 * dt) / eff_mult):
                            self._swallow_entity_into_void(blk, False, game)

                for pig in list(game.pigs):  # type: ignore[attr-defined]
                    if not pig.alive:
                        continue
                    px, py = float(pig.body.position.x), float(pig.body.position.y)
                    dx, dy = vx_c - px, vy_c - py
                    dist = math.hypot(dx, dy)
                    # Vanish-Immune Bosses & Mini-Bosses resist being vanished, but suffer crushing dark gravity damage!
                    if getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False):
                        if dist < 560.0:
                            pig.panic = True
                            boss_dps = pig.max_hp * (0.048 if getattr(pig, "is_boss", False) else 0.082)
                            if pig.take_damage(boss_dps * dt, raw_percent=True):
                                game._destroy_pig(pig)  # type: ignore[attr-defined]
                        continue
                    pig.panic = True
                    pig.barrier_suspended = False
                    if dist < 86.0:
                        self._swallow_entity_into_void(pig, True, game)
                        continue
                    nx, ny = dx / max(1.0, dist), dy / max(1.0, dist)
                    tx, ty = -ny, nx
                    # Steady hypnotic anime Black Hole suction (lifts cleanly against gravity & pulls steadily into the core!)
                    inward_spd = min(585.0, (250.0 + max(0.0, 1250.0 - dist) * 0.28) * pull_boost)
                    swirl_spd = min(210.0, (155.0 + 48.0 * (1.0 - vac_prog)) * (1.0 - min(0.70, dist / 1350.0)))
                    pig.body.activate()
                    pig.body.apply_force_at_world_point((0.0, -GRAVITY * pig.body.mass * 1.04), pig.body.position)
                    blend = min(1.0, dt * (4.8 + 4.4 * vac_prog))
                    cur_vx, cur_vy = float(pig.body.velocity.x), float(pig.body.velocity.y)
                    tgt_vx = nx * inward_spd + tx * swirl_spd
                    tgt_vy = ny * inward_spd + ty * swirl_spd - 34.0
                    pig.body.velocity = (cur_vx + (tgt_vx - cur_vx) * blend, cur_vy + (tgt_vy - cur_vy) * blend)
                    # Gentle anti-snag lift if trapped under rubble so pigs still glide smoothly into the Black Hole!
                    if abs(cur_vx) < 85.0 and abs(cur_vy) < 85.0 and dist > 96.0:
                        step_d = min(dist - 82.0, 115.0 * dt * pull_boost)
                        pig.body.position = (px + nx * step_d, py + ny * step_d)
                    pig.body.angular_velocity = max(-6.8, min(6.8, float(pig.body.angular_velocity) + 5.2 * dt))
                    if dist < 180.0:
                        if pig.take_damage(pig.max_hp * 0.55 * dt):
                            self._swallow_entity_into_void(pig, True, game)

                # If every single block & non-boss pig is already devoured cleanly after 1.1s, jump straight to implosion!
                rem_nonboss = any(p.alive and not (getattr(p, "is_boss", False) or getattr(p, "is_miniboss", False)) for p in game.pigs)  # type: ignore[attr-defined]
                rem_blocks = any(b.alive for b in game.blocks)  # type: ignore[attr-defined]
                if (not rem_nonboss) and (not rem_blocks) and (t_act >= self.vacuum_start_t + 1.10) and not any(p.alive for p in game.pigs):  # type: ignore[attr-defined]
                    self.vacuum_end_t = min(self.vacuum_end_t, t_act)
                    self.duration = min(self.duration, self.elapsed + 0.65)

            # FINAL SINGULARITY IMPLOSION at end of Black Hole!
            if t_act >= self.vacuum_end_t and not self.implosion_fired:
                self.implosion_fired = True
                self.implosion_flash = 0.42
                vx_c, vy_c = self.vortex_x, self.vortex_y
                game.sounds.play("yami_black_hole_boom", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.add_shake(22.0)  # type: ignore[attr-defined]
                game.particles.spawn_ring(vx_c, vy_c, 340.0, (166, 76, 255), duration=0.48, width=11, fill_alpha=95)  # type: ignore[attr-defined]
                game.particles.spawn_ring(vx_c, vy_c, 220.0, WHITE, duration=0.34, width=8, fill_alpha=125)  # type: ignore[attr-defined]
                game.particles.spawn_ring(vx_c, vy_c, 440.0, (24, 10, 44), duration=0.52, width=10, fill_alpha=88)  # type: ignore[attr-defined]
                for _ in range(12):
                    ang = random.uniform(0.0, math.tau)
                    r_b = random.uniform(25.0, 145.0)
                    game.particles.spawn_yami_void_swallow(vx_c + math.cos(ang) * r_b, vy_c + math.sin(ang) * r_b, radius=26.0)  # type: ignore[attr-defined]

                for blk in list(game.blocks):  # type: ignore[attr-defined]
                    if not blk.alive:
                        continue
                    bx, by = float(blk.body.position.x), float(blk.body.position.y)
                    dist = math.hypot(bx - vx_c, by - vy_c)
                    if dist < 240.0:
                        self._swallow_entity_into_void(blk, False, game)
                    else:
                        blk.body.velocity = (float(blk.body.velocity.x) * 0.55, max(120.0, float(blk.body.velocity.y) + 165.0))
                for pig in list(game.pigs):  # type: ignore[attr-defined]
                    if not pig.alive:
                        continue
                    px, py = float(pig.body.position.x), float(pig.body.position.y)
                    dist = math.hypot(px - vx_c, py - vy_c)
                    if getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False):
                        if dist < 560.0:
                            imp_dmg = pig.max_hp * (0.14 if getattr(pig, "is_boss", False) else 0.22)
                            if pig.take_damage(imp_dmg, raw_percent=True):
                                game._destroy_pig(pig)  # type: ignore[attr-defined]
                        continue
                    if dist < 260.0:
                        self._swallow_entity_into_void(pig, True, game)
                    else:
                        pig.body.velocity = (float(pig.body.velocity.x) * 0.55, max(110.0, float(pig.body.velocity.y) + 150.0))
                if self.devoured_score > 0:
                    game.particles.spawn_text(vx_c, vy_c - 42.0, f"+{self.devoured_score:,} DEVOURED!", (224, 168, 255), size=30, duration=1.45)  # type: ignore[attr-defined]

        if self.elapsed >= self.duration:
            self.alive = False

    def _envelope(self) -> float:
        if self.elapsed < self.select_total:
            return 0.0
        t_act = self.elapsed - self.select_total
        if t_act < 0.24:
            return t_act / 0.24
        rem = self.duration - self.elapsed
        if rem < 0.42:
            return max(0.0, rem / 0.42)
        return 1.0

    def black_moon_theme_strength(self) -> float:
        """Return 0..1 blend strength for transforming the entire world background into the Dark Moon night theme."""
        if not self.alive or self.skill_key != "black_moon":
            return 0.0
        return self._envelope()

    def draw_backdrop(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        if self.elapsed < self.select_total:
            sel_env = min(1.0, self.elapsed / 0.22)
            veil = _next_fs_rgba()
            veil.fill((12, 5, 26, int(134 * sel_env)))
            surface.blit(veil, (0, 0))
            return

        env = self._envelope()
        if env <= 0.01:
            return
        t_act = self.elapsed - self.select_total

        if self.skill_key == "dimension_slash_equinox":
            # REDESIGNED ANIME EQUINOX BACKDROP: Deep Indigo-Abyss Twilight, Spatial Horizon Lock-On Laser Sightline & Double-Hexagram Mana Zone!
            sky = _next_fs_rgba()
            sky.fill((8, 3, 20, max(0, min(255, int(218 * env)))))
            # Atmospheric drifting cosmic violet stardust & horizontal spatial distortion ripples
            for sx, sy, sr, ph in self.stars:
                ry = (sy - anim_time * 82.0) % SCREEN_HEIGHT
                a = max(0, min(255, int(206 * env * (0.50 + 0.48 * math.sin(anim_time * 5.6 + ph)))))
                col = (218, 126, 255, a) if (int(ph * 10) % 2 == 0) else (138, 48, 242, a)
                pygame.draw.circle(sky, col, (int(sx), int(ry)), max(1, int(sr)))
            for ri_h in range(5):
                hy_w = int(140 + ri_h * 112 + math.sin(anim_time * 2.4 + ri_h) * 14)
                pygame.draw.line(sky, (148, 52, 242, max(0, min(255, int(38 * env)))), (0, hy_w), (SCREEN_WIDTH, hy_w), 2)

            yx = int(self.origin_x - cam_x)
            yy = int(self.origin_y)
            if -260 <= yx <= SCREEN_WIDTH + 260 and t_act < 1.48:
                ch_env = env * (1.0 if t_act < 0.96 else max(0.0, (1.48 - t_act) / 0.52))
                halo_r = int(162 + math.sin(anim_time * 14.0) * 14)
                pygame.draw.circle(sky, (16, 4, 38, max(0, min(255, int(136 * ch_env)))), (yx, yy), halo_r)
                pygame.draw.circle(sky, (186, 66, 255, max(0, min(255, int(214 * ch_env)))), (yx, yy), halo_r, 4)
                pygame.draw.circle(sky, (244, 198, 255, max(0, min(255, int(186 * ch_env)))), (yx, yy), int(halo_r * 0.78), 2)
                pygame.draw.circle(sky, (132, 38, 224, max(0, min(255, int(146 * ch_env)))), (yx, yy), int(halo_r * 0.52), 2)
                # Counter-rotating Double-Hexagram Mana Zone Runic Array!
                for off_s, rdir in ((0.0, 1.0), (math.pi / 3.0, -1.0)):
                    tri = [(yx + math.cos(anim_time * 2.2 * rdir + off_s + k * (math.tau / 3.0)) * (halo_r * 0.94), yy + math.sin(anim_time * 2.2 * rdir + off_s + k * (math.tau / 3.0)) * (halo_r * 0.94)) for k in range(3)]
                    pygame.draw.polygon(sky, (212, 114, 255, max(0, min(255, int(162 * ch_env)))), tri, 2)
                for ri in range(10):
                    ra = anim_time * 3.1 + ri * (math.tau / 10.0)
                    pygame.draw.arc(sky, (234, 152, 255, max(0, min(255, int(226 * ch_env)))), (yx - halo_r - 18, yy - halo_r - 18, (halo_r + 18) * 2, (halo_r + 18) * 2), ra, ra + 0.34, 3)

                # Converging Dark-Mana Condensation Streams + Spatial Horizon Cut Lock-On Sightline!
                if t_act < 0.85:
                    cu = t_act / 0.85
                    # Spatial Compression Rings collapsing inward onto Yami's katana!
                    for cr_i in range(3):
                        cp = (cu * 2.4 + cr_i * 0.33) % 1.0
                        cr_rad = max(16, int((1.0 - cp) * 320))
                        pygame.draw.circle(sky, (206, 98, 255, max(0, min(255, int(124 * cp * ch_env)))), (yx, yy), cr_rad, 2)
                    for ci in range(18):
                        ang_c = ci * (math.tau / 18.0) + cu * 2.8
                        r_out = 510.0 - cu * 210.0 + (ci % 3) * 42.0
                        r_in = max(32.0, 138.0 * (1.0 - cu * 0.68))
                        p1 = (yx + math.cos(ang_c) * r_out, yy + math.sin(ang_c) * r_out)
                        p2 = (yx + math.cos(ang_c + 0.14) * r_in, yy + math.sin(ang_c + 0.14) * r_in)
                        c_st = WHITE if ci % 6 == 0 else ((236, 174, 255) if ci % 3 == 0 else (176, 58, 255))
                        pygame.draw.line(sky, (*c_st, max(0, min(255, int(132 * cu * ch_env)))), p1, p2, 3 if ci % 2 == 0 else 1)

            # Razor-Sharp Dimensional Horizon Lock-On Sightline snapping across the entire castle BEFORE release!
            if 0.16 <= t_act < 0.85:
                lu = min(1.0, (t_act - 0.16) / 0.56)
                y_l = self._rift_y_at(cam_x)
                y_r = self._rift_y_at(cam_x + SCREEN_WIDTH)
                la_w = max(0, min(255, int((96 + 150 * lu) * env)))
                pygame.draw.line(sky, (168, 48, 255, int(la_w * 0.55)), (0, y_l), (SCREEN_WIDTH, y_r), int(12 + 8 * math.sin(anim_time * 32.0)))
                pygame.draw.line(sky, (232, 162, 255, la_w), (0, y_l), (SCREEN_WIDTH, y_r), 4)
                pygame.draw.line(sky, (255, 255, 255, la_w), (0, y_l), (SCREEN_WIDTH, y_r), 2)
                # Sliding glowing dimensional lock-on crosshairs racing down the horizon line!
                for k_ch in range(3):
                    ch_x = int(((anim_time * 880.0 + k_ch * 420.0) % (SCREEN_WIDTH + 80)) - 40)
                    ch_y = int(self._rift_y_at(cam_x + ch_x))
                    pygame.draw.circle(sky, (238, 176, 255, la_w), (ch_x, ch_y), 14, 2)
                    pygame.draw.line(sky, WHITE, (ch_x, ch_y - 22), (ch_x, ch_y + 22), 1)
            surface.blit(sky, (0, 0))

        elif self.skill_key == "final_equinox":
            # REAL BLACK CLOVER ANIME FINAL EQUINOX BACKDROP: High-Contrast Pitch-Dark Eclipse Heavens, Crystalline Light Shafts & Adramelech Spectral Silhouette!
            sky = _next_fs_rgba()
            sky.fill((5, 3, 14, max(0, min(255, int(224 * env)))))
            # Left Abyssal Dark-Violet atmospheric current + Right Crystalline Pure-White/Pale-Gold Light Magic shafts (NO muddy yellow!)
            for li_d in range(3):
                dx0 = int(45 + li_d * 140 + math.sin(anim_time * 1.4 + li_d) * 20)
                pygame.draw.polygon(
                    sky,
                    (118, 34, 212, max(0, min(255, int(26 * env)))),
                    [(dx0, 0), (dx0 + 82, 0), (dx0 - 65, GROUND_Y), (dx0 - 165, GROUND_Y)],
                )
            for gi in range(5):
                rx0 = int(SCREEN_WIDTH * 0.44 + gi * 175 + math.sin(anim_time * 1.6 + gi) * 24)
                pygame.draw.polygon(
                    sky,
                    (255, 250, 224, max(0, min(255, int(24 * env)))),
                    [(rx0, 0), (rx0 + 52, 0), (rx0 + 178, GROUND_Y), (rx0 + 112, GROUND_Y)],
                )
                pygame.draw.line(
                    sky,
                    (255, 252, 238, max(0, min(255, int(52 * env)))),
                    (rx0 + 26, 0),
                    (rx0 + 145, GROUND_Y),
                    2,
                )
            # Razor-Sharp Total Eclipse Moon blazing in upper sky (Pitch-Black Core + Pure-White Inner Corona + Subtle Pale-Gold Diamond Flare!)
            ex_m, ey_m = SCREEN_WIDTH // 2, 130
            pygame.draw.circle(sky, (148, 52, 242, max(0, min(255, int(54 * env)))), (ex_m, ey_m), 112)
            pygame.draw.circle(sky, (255, 244, 186, max(0, min(255, int(72 * env)))), (ex_m, ey_m), 80)
            pygame.draw.circle(sky, (4, 2, 10, max(0, min(255, int(252 * env)))), (ex_m, ey_m), 64)
            pygame.draw.circle(sky, (255, 253, 242, max(0, min(255, int(242 * env)))), (ex_m, ey_m), 66, 2)
            # Crisp 4-point celestial diamond flare on the Eclipse rim
            fl_r = int((42 + 8 * math.sin(anim_time * 7.0)) * env)
            fx_e, fy_e = ex_m + 46, ey_m - 44
            pygame.draw.line(sky, (255, 254, 242, max(0, min(255, int(235 * env)))), (fx_e - fl_r, fy_e), (fx_e + fl_r, fy_e), 2)
            pygame.draw.line(sky, (255, 254, 242, max(0, min(255, int(235 * env)))), (fx_e, fy_e - fl_r), (fx_e, fy_e + fl_r), 2)
            pygame.draw.circle(sky, (255, 255, 255, max(0, min(255, int(248 * env)))), (fx_e, fy_e), 4)

            for sx, sy, sr, ph in self.stars:
                ry = (sy - anim_time * 90.0) % SCREEN_HEIGHT
                a = max(0, min(255, int(218 * env * (0.48 + 0.50 * math.sin(anim_time * 5.8 + ph)))))
                col = (255, 250, 224, a) if (int(ph * 10) % 2 == 0) else (206, 118, 255, a)
                pygame.draw.circle(sky, col, (int(sx), int(ry)), max(1, int(sr)))

            # Rotating Twin-Polarity Qliphoth Seal behind Devil Union Yami!
            yx, yy = int(self.origin_x - cam_x), int(self.origin_y)
            if -260 <= yx <= SCREEN_WIDTH + 260 and t_act < 2.30:
                ch_env = env * (1.0 if t_act < 1.88 else max(0.0, (2.30 - t_act) / 0.42))
                hr = int(168 + math.sin(anim_time * 13.0) * 10)
                pygame.draw.circle(sky, (8, 3, 20, max(0, min(255, int(132 * ch_env)))), (yx, yy), hr)
                pygame.draw.arc(sky, (192, 74, 255, max(0, min(255, int(226 * ch_env)))), (yx - hr, yy - hr, hr * 2, hr * 2), math.pi * 0.5, math.pi * 1.5, 4)
                pygame.draw.arc(sky, (255, 248, 212, max(0, min(255, int(236 * ch_env)))), (yx - hr, yy - hr, hr * 2, hr * 2), -math.pi * 0.5, math.pi * 0.5, 4)
                pygame.draw.circle(sky, (255, 252, 238, max(0, min(255, int(112 * ch_env)))), (yx, yy), int(hr * 0.78), 1)
                for off_s, scol, rdir in ((0.0, (196, 86, 255), 1.0), (math.pi / 3.0, (255, 246, 198), -1.0)):
                    tri = [(yx + math.cos(anim_time * 2.2 * rdir + off_s + k * (math.tau / 3.0)) * (hr * 0.90), yy + math.sin(anim_time * 2.2 * rdir + off_s + k * (math.tau / 3.0)) * (hr * 0.90)) for k in range(3)]
                    pygame.draw.polygon(sky, (*scol, max(0, min(255, int(168 * ch_env)))), tri, 2)

            # TWO RAZOR-THIN INCANDESCENT ECLIPSE X-CROSS HORIZON LOCK-ON SIGHTLINES before each of the 2 gigantic continuous slashes!
            if 0.12 <= t_act < 0.72:
                lu1 = min(1.0, (t_act - 0.12) / 0.48)
                y1l, y1r = self._rift_y_at(cam_x, self.fe_slope_1), self._rift_y_at(cam_x + SCREEN_WIDTH, self.fe_slope_1)
                a1 = max(0, min(255, int((112 + 138 * lu1) * env)))
                pygame.draw.line(sky, (255, 236, 156, int(a1 * 0.42)), (0, y1l), (SCREEN_WIDTH, y1r), 10)
                pygame.draw.line(sky, (255, 253, 240, a1), (0, y1l), (SCREEN_WIDTH, y1r), 2)
                for k_ch in range(3):
                    ch_x = int(((anim_time * 1020.0 + k_ch * 420.0) % (SCREEN_WIDTH + 80)) - 40)
                    ch_y = int(self._rift_y_at(cam_x + ch_x, self.fe_slope_1))
                    pygame.draw.line(sky, (255, 252, 236, a1), (ch_x - 16, ch_y), (ch_x + 16, ch_y), 1)
                    pygame.draw.line(sky, (255, 240, 172, a1), (ch_x, ch_y - 16), (ch_x, ch_y + 16), 1)
            if 0.92 <= t_act < 1.48:
                lu2 = min(1.0, (t_act - 0.92) / 0.46)
                y2l, y2r = self._rift_y_at(cam_x, self.fe_slope_2), self._rift_y_at(cam_x + SCREEN_WIDTH, self.fe_slope_2)
                a2 = max(0, min(255, int((122 + 130 * lu2) * env)))
                pygame.draw.line(sky, (176, 54, 255, int(a2 * 0.50)), (0, y2l), (SCREEN_WIDTH, y2r), 12)
                pygame.draw.line(sky, (255, 244, 184, a2), (0, y2l), (SCREEN_WIDTH, y2r), 3)
                pygame.draw.line(sky, (255, 255, 255, a2), (0, y2l), (SCREEN_WIDTH, y2r), 1)
            surface.blit(sky, (0, 0))

        elif self.skill_key == "death_thrust":
            # REAL BLACK CLOVER EP.167 DARK-LIGHT DEATH THRUST BACKDROP: Pitch-Dark Eclipse Twilight, Imploding Mana Zone Sphere & High-Speed Air Streaks!
            sky = _next_fs_rgba()
            sky.fill((5, 3, 14, max(0, min(255, int(218 * env)))))
            firing = (0.68 <= t_act <= 1.62) or (2.02 <= t_act <= 3.24)
            for sx, sy, sr, ph in self.stars:
                rx_st = (sx - anim_time * (520.0 if firing else 68.0) * self.slash_dir) % SCREEN_WIDTH
                a = max(0, min(255, int((228 if firing else 186) * env * (0.48 + 0.48 * math.sin(anim_time * 6.0 + ph)))))
                col = (255, 250, 224, a) if (int(ph * 10) % 2 == 0) else (196, 92, 255, a)
                slen = (62 if firing else 14) * self.slash_dir
                pygame.draw.line(sky, col, (int(rx_st), int(sy)), (int(rx_st + slen), int(sy)), max(1, int(sr * 0.7)))

            yb = self.yami_bird
            yx = int((float(yb.x) if getattr(yb, "alive", False) else self.origin_x) - cam_x)
            yy = int(float(yb.y) if getattr(yb, "alive", False) else self.origin_y)
            ca_t, sa_t = math.cos(self.thrust_angle), math.sin(self.thrust_angle)
            # Iconic Episode-167 IMPLODING MANA ZONE SPHERE crushing down to Yami's sword tip before Blowout #1 & #2!
            if (0.04 <= t_act < 0.68) or (1.60 <= t_act < 2.02):
                is_second = t_act >= 1.60
                cu_m = max(0.0, min(1.0, (t_act - 1.60) / 0.42 if is_second else (t_act / 0.68)))
                tip_bx = int(yx + ca_t * 212.0)
                tip_by = int(yy + sa_t * 212.0)
                dome_r = max(36, int((410 if is_second else 340) * (1.0 - (cu_m ** 1.25) * 0.86)))
                pygame.draw.circle(sky, (14, 5, 34, max(0, min(255, int((62 + 52 * cu_m) * env)))), (tip_bx, tip_by), dome_r)
                pygame.draw.circle(sky, (186, 68, 255, max(0, min(255, int(156 * env)))), (tip_bx, tip_by), dome_r, 3)
                pygame.draw.circle(sky, (255, 248, 212, max(0, min(255, int(134 * env)))), (tip_bx, tip_by), max(12, int(dome_r * 0.86)), 1)
                # Curved Mana-Zone Gravity Suction Streams imploding inward from the dome edge straight to the blade tip!
                for si_m in range(14):
                    ang_m = si_m * (math.tau / 14.0) + anim_time * 3.4
                    r_o = dome_r * 1.12
                    r_i = max(18.0, dome_r * 0.18)
                    p_o = (tip_bx + math.cos(ang_m) * r_o, tip_by + math.sin(ang_m) * r_o)
                    p_m = (tip_bx + math.cos(ang_m + 0.16) * (r_o * 0.56), tip_by + math.sin(ang_m + 0.16) * (r_o * 0.56))
                    p_i = (tip_bx + math.cos(ang_m + 0.28) * r_i, tip_by + math.sin(ang_m + 0.28) * r_i)
                    sc_m = (255, 250, 224, max(0, min(255, int(146 * env)))) if si_m % 2 == 0 else (196, 86, 255, max(0, min(255, int(156 * env))))
                    pygame.draw.lines(sky, sc_m, False, [p_o, p_m, p_i], 2)
                # Razor-thin white-gold target bore lock-on hairline!
                ex_end = tip_bx + ca_t * 1450.0
                ey_end = tip_by + sa_t * 1450.0
                pygame.draw.line(sky, (255, 246, 188, max(0, min(255, int(92 * env)))), (tip_bx, tip_by), (ex_end, ey_end), 6)
                pygame.draw.line(sky, (255, 255, 255, max(0, min(255, int(228 * env)))), (tip_bx, tip_by), (ex_end, ey_end), 1)
            surface.blit(sky, (0, 0))

        elif self.skill_key == "black_moon":
            # Real Anime Yami MANA ZONE: BLACK MOON — Pitch-dark eclipsed moon sky + giant translucent Mana Zone Dome over the castle!
            mist = _next_fs_rgba()
            pygame.draw.rect(mist, (5, 2, 14, max(0, min(255, int(92 * env)))), (0, 0, SCREEN_WIDTH, 130))
            pygame.draw.rect(mist, (14, 5, 32, max(0, min(255, int(76 * env)))), (0, GROUND_Y - 140, SCREEN_WIDTH, 145))
            vx = int(self.vortex_x - cam_x)
            vy = int(self.vortex_y)
            if -460 <= vx <= SCREEN_WIDTH + 460:
                dome_r = int(385 * min(1.0, t_act / 0.36 + 0.18))
                pygame.draw.circle(mist, (16, 5, 34, max(0, min(255, int(74 * env)))), (vx, vy + 40), dome_r)
                pygame.draw.circle(mist, (142, 68, 246, max(0, min(255, int(132 * env)))), (vx, vy + 40), dome_r, 4)
                pygame.draw.circle(mist, (218, 168, 255, max(0, min(255, int(92 * env)))), (vx, vy + 40), int(dome_r * 0.96), 1)
                eq_rx = int(dome_r * 0.98)
                eq_ry = int(dome_r * 0.24)
                pygame.draw.ellipse(mist, (176, 98, 255, max(0, min(255, int(118 * env)))), (vx - eq_rx, vy + 40 - eq_ry, eq_rx * 2, eq_ry * 2), 2)
                for rk in range(12):
                    ra = anim_time * 0.85 + rk * (math.tau / 12.0)
                    pygame.draw.circle(mist, (236, 198, 255, max(0, min(255, int(172 * env)))), (int(vx + math.cos(ra) * eq_rx), int(vy + 40 + math.sin(ra) * eq_ry)), 3)
            for sx, sy, sr, ph in self.stars[:42]:
                ry = (sy - anim_time * 48.0) % GROUND_Y
                a = max(0, min(255, int(145 * env * (0.50 + 0.48 * math.sin(anim_time * 4.6 + ph)))))
                pygame.draw.circle(mist, (184, 106, 255, a), (int(sx), int(ry)), max(1, int(sr)))
            surface.blit(mist, (0, 0))

    def _draw_single_yami_card(
        self,
        surface: pygame.Surface,
        cx: float,
        cy: float,
        card_idx: int,
        scale: float,
        highlighted: bool,
        locked_winner: bool,
        alpha: int,
        anim_time: float,
    ) -> None:
        if alpha <= 6:
            return
        w = int(round(104 * scale))
        h = int(round(130 * scale))
        pad = 28

        if self.is_devil_union:
            specs = [
                ((255, 224, 92), (24, 10, 42), "FINAL", "EQUINOX", "DARK-LIGHT"),
                ((202, 86, 255), (20, 10, 38), "DEATH", "THRUST", "DOUBLE BLAST"),
            ]
        else:
            specs = [
                ((196, 78, 255), (26, 12, 46), "DIMENSION", "EQUINOX", "DARK MAGIC"),
                ((144, 102, 255), (14, 12, 36), "BLACK", "MOON", "MANA ZONE"),
            ]
        accent, bg_col, line1, line2, rarity = specs[card_idx]
        card_s, mx, my, ex, ey = _draw_ornate_skill_card_shell(
            w, h, pad, accent, bg_col, highlighted, locked_winner, anim_time,
            card_seed=card_idx + (41 if self.is_devil_union else 21), emblem_y_frac=0.39, rarity_label="" if locked_winner else rarity,
            show_pointer=(highlighted and not locked_winner),
        )
        er = max(14, int(22 * scale))
        if self.is_devil_union:
            if card_idx == 0:
                # FINAL EQUINOX emblem: Twin Crossed Celestial Light Gold + Abyssal Dark Violet Dimensional Slashes!
                pygame.draw.circle(card_s, (162, 54, 255, 86), (ex - 4, ey), int(er * 1.05))
                pygame.draw.circle(card_s, (255, 214, 72, 86), (ex + 4, ey), int(er * 1.05))
                # Light slash diagonal
                pygame.draw.line(card_s, (255, 224, 88), (ex - er, ey + int(er * 0.72)), (ex + er, ey - int(er * 0.72)), 7)
                pygame.draw.line(card_s, WHITE, (ex - er, ey + int(er * 0.72)), (ex + er, ey - int(er * 0.72)), 2)
                # Dark slash counter-diagonal
                pygame.draw.line(card_s, (12, 5, 24), (ex - er, ey - int(er * 0.72)), (ex + er, ey + int(er * 0.72)), 8)
                pygame.draw.line(card_s, (196, 78, 255), (ex - er, ey - int(er * 0.72)), (ex + er, ey + int(er * 0.72)), 4)
                pygame.draw.circle(card_s, WHITE, (ex, ey), max(3, int(5 * scale)))
            else:
                # DEATH THRUST emblem: Twin-Helix Dark-Light Sword Cannon with Stacked Sonic Rings!
                pygame.draw.circle(card_s, (168, 62, 255, 86), (ex, ey), int(er * 1.12))
                pygame.draw.line(card_s, (12, 5, 24), (ex - er, ey), (ex + er + 4, ey), 10)
                pygame.draw.line(card_s, (196, 78, 255), (ex - er, ey), (ex + er + 4, ey), 6)
                pygame.draw.line(card_s, (255, 224, 96), (ex - er, ey), (ex + er + 4, ey), 3)
                pygame.draw.line(card_s, WHITE, (ex - er, ey), (ex + er + 4, ey), 1)
                for rx_r, rc_r in ((-6, (255, 224, 96)), (4, (206, 102, 255))):
                    pygame.draw.ellipse(card_s, rc_r, (ex + rx_r - 5, ey - int(er * 0.72), 10, int(er * 1.44)), 2)
        else:
            if card_idx == 0:
                pygame.draw.circle(card_s, (162, 54, 255, 86), (ex, ey), int(er * 1.10))
                rift_pts = [(ex - er, ey + er * 0.55), (ex - er * 0.3, ey + er * 0.1), (ex + er * 0.2, ey - er * 0.15), (ex + er, ey - er * 0.65)]
                pygame.draw.lines(card_s, (14, 6, 26), False, rift_pts, 8)
                pygame.draw.lines(card_s, (196, 82, 255), False, rift_pts, 4)
                pygame.draw.lines(card_s, WHITE, False, rift_pts, 2)
                pygame.draw.line(card_s, (238, 194, 68), (ex - int(er * 0.52), ey + int(er * 0.14)), (ex - int(er * 0.22), ey + int(er * 0.52)), 3)
            else:
                pygame.draw.circle(card_s, (146, 86, 255, 96), (ex, ey), int(er * 1.12))
                pygame.draw.circle(card_s, (8, 5, 18), (ex, ey), int(er * 0.78))
                pygame.draw.circle(card_s, (226, 184, 255), (ex, ey), int(er * 0.80), 2)
                pygame.draw.ellipse(card_s, (192, 112, 255), (ex - int(er * 1.15), ey - int(er * 0.32), int(er * 2.30), int(er * 0.64)), 2)

        f1 = get_font(max(9, int(round(11 * scale))), bold=True)
        f2 = get_font(max(9, int(round(11 * scale))), bold=True)
        t1 = render_outlined_text(line1, f1, WHITE if (highlighted or locked_winner) else (216, 206, 236), outline_color=(14, 6, 24), outline_width=1)
        t2 = render_outlined_text(line2, f2, accent if not locked_winner else GOLD, outline_color=(14, 6, 24), outline_width=1)
        card_s.blit(t1, t1.get_rect(center=(mx, pad + int(h * 0.72))))
        card_s.blit(t2, t2.get_rect(center=(mx, pad + int(h * 0.88))))

        if alpha < 255:
            card_s.set_alpha(max(0, min(255, alpha)))
        surface.blit(card_s, card_s.get_rect(center=(int(cx), int(cy))))

    def _draw_overhead_card_picker(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if self.elapsed >= self.select_total + 0.16:
            return
        gx = self.origin_x - cam_x
        gy = self.origin_y
        if gx < -260 or gx > SCREEN_WIDTH + 260:
            return

        intro = min(1.0, self.elapsed / 0.18)
        intro_ease = 1.0 - (1.0 - intro) ** 3
        locked = self.elapsed >= self.select_spin_dur
        lock_t = max(0.0, (self.elapsed - self.select_spin_dur) / max(0.01, self.select_lock_dur)) if locked else 0.0
        post_fade = max(0.0, 1.0 - max(0.0, self.elapsed - self.select_total) / 0.16)

        spacing = 128.0 * intro_ease
        base_y = gy - 112.0 * intro_ease - 14.0

        for i in range(2):
            off = (i - 0.5) * 2.0
            cx = gx + off * (spacing * 0.58)
            cy = base_y + abs(off) * 5.0
            if locked and i != self.target_card_idx:
                continue
            if self.is_devil_union:
                l_col = ((255, 224, 96) if i == 0 else (212, 126, 255)) if i == self.picker_active_idx else (112, 76, 134)
            else:
                l_col = (212, 126, 255) if i == self.picker_active_idx else (96, 62, 148)
            pygame.draw.line(surface, l_col, (int(gx), int(gy - 24)), (int(cx), int(cy + 44)), 3 if i == self.picker_active_idx else 1)

        hdr_a = int(255 * intro_ease * post_fade)
        if hdr_a > 12:
            pill_w, pill_h = (394 if self.is_devil_union else 348), 26
            pill = pygame.Surface((pill_w, pill_h), pygame.SRCALPHA)
            pygame.draw.rect(pill, (16, 6, 32, int(238 * (hdr_a / 255.0))), (0, 0, pill_w, pill_h), border_radius=9)
            border_c = (255, 224, 96, hdr_a) if self.is_devil_union else (204, 118, 255, hdr_a)
            pygame.draw.rect(pill, border_c, (0, 0, pill_w, pill_h), 2, border_radius=9)
            if self.is_devil_union:
                if not locked:
                    lbl_txt = "DEVIL UNION: ADRAMELECH  •  DARK-LIGHT MAGIC"
                elif self.skill_key == "final_equinox":
                    lbl_txt = "DARK-LIGHT MAGIC: FINAL EQUINOX (2 SLASHES)!"
                else:
                    lbl_txt = "DARK-LIGHT MAGIC: DOUBLE DEATH THRUST!"
            else:
                lbl_txt = (
                    "LIMITED COLLAB  •  COSMIC BIRD X BLACK CLOVER"
                    if not locked
                    else ("DARK MAGIC: DIMENSION SLASH EQUINOX!" if self.skill_key == "dimension_slash_equinox" else "DARK MAGIC: BLACK MOON!")
                )
            lbl_c = GOLD if (locked or self.is_devil_union) else (218, 152, 255)
            lt = render_outlined_text(lbl_txt, get_font(12, bold=True), lbl_c, outline_color=(16, 6, 28), outline_width=1)
            pill.blit(lt, lt.get_rect(center=(pill_w // 2, pill_h // 2)))
            surface.blit(pill, pill.get_rect(center=(int(gx), int(base_y - 106))))

        order = [i for i in range(2) if i != self.picker_active_idx] + [self.picker_active_idx]
        for i in order:
            is_active = i == self.picker_active_idx
            is_winner_locked = locked and (i == self.target_card_idx)
            off = (i - 0.5) * 2.0
            cx = gx + off * (spacing * 0.58)
            cy = base_y + abs(off) * 5.0
            if locked:
                if is_winner_locked:
                    move_e = min(1.0, lock_t / 0.45)
                    move_e = 1.0 - (1.0 - move_e) ** 3
                    cx = cx + (gx - cx) * move_e
                    cy = cy + ((gy - 114.0) - cy) * move_e
                    scale = 1.08 + 0.16 * math.sin(min(1.0, lock_t) * math.pi * 0.8)
                    alpha = int(255 * post_fade)
                else:
                    scale = max(0.55, 0.86 - lock_t * 0.25)
                    alpha = int(max(0.0, 1.0 - lock_t * 2.4) * 185 * post_fade)
            else:
                bob = math.sin(anim_time * 8.0 + i * 1.9) * 3.0
                cy += (-10.0 if is_active else 2.0) + bob
                scale = (1.10 if is_active else 0.88) * intro_ease
                alpha = int((255 if is_active else 190) * intro_ease)
            self._draw_single_yami_card(surface, cx, cy, i, scale, is_active, is_winner_locked, alpha, anim_time)

        if not locked and intro_ease > 0.7:
            a_off = (self.picker_active_idx - 0.5) * 2.0
            px = int(gx + a_off * (spacing * 0.58))
            py = int(base_y - 84)
            pygame.draw.polygon(surface, GOLD, [(px - 8, py - 9), (px + 8, py - 9), (px, py + 2)])
            pygame.draw.polygon(surface, WHITE, [(px - 8, py - 9), (px + 8, py - 9), (px, py + 2)], 1)

    def _draw_katana(
        self,
        surface: pygame.Surface,
        hx: float,
        hy: float,
        angle: float,
        length: float,
        glow_strength: float,
        anim_time: float,
        mode: str = "dark",
    ) -> None:
        """Draw Yami's sculpted curved Katana in 'dark' (Dark-Cloaked), 'light' (Celestial Light), or 'dark_light' (Supreme Devil Adramelech Twin-Polarity) mode!"""
        ca, sa = math.cos(angle), math.sin(angle)
        px_v, py_v = -sa, ca
        curve_dir = 1.0 if self.slash_dir > 0 else -1.0

        # 1. Blazing Aura Sheath & Intertwining Energy Helices wrapping the blade!
        if glow_strength > 0.05:
            aura_pts = []
            for k in range(15):
                u = k / 14.0
                curv = math.sin(u * math.pi) * (14.0 * curve_dir)
                w_fl = (24.0 * (1.0 - u * 0.54) + math.sin(anim_time * 34.0 + k * 1.5) * 6.2) * glow_strength
                aura_pts.append((hx + ca * (u * length) + px_v * (curv + w_fl), hy + sa * (u * length) + py_v * (curv + w_fl)))
            for k in range(14, -1, -1):
                u = k / 14.0
                curv = math.sin(u * math.pi) * (14.0 * curve_dir)
                w_fl = (20.0 * (1.0 - u * 0.54) + math.cos(anim_time * 30.0 + k * 1.5) * 5.2) * glow_strength
                aura_pts.append((hx + ca * (u * length) + px_v * (curv - w_fl), hy + sa * (u * length) + py_v * (curv - w_fl)))
            if mode == "light":
                pygame.draw.polygon(surface, (255, 206, 62), aura_pts)
                pygame.draw.polygon(surface, (255, 252, 224), aura_pts, 3)
            elif mode == "dark_light":
                pygame.draw.polygon(surface, (12, 4, 24), aura_pts)
                pygame.draw.polygon(surface, (255, 224, 92), aura_pts, 3)
            else:
                pygame.draw.polygon(surface, (12, 4, 26), aura_pts)
                pygame.draw.polygon(surface, (192, 66, 255), aura_pts, 3)

            # Twin spiraling energy helices + crackling lightning coiling down the blade!
            h1, h2 = [], []
            for k in range(15):
                u = k / 14.0
                curv = math.sin(u * math.pi) * (14.0 * curve_dir)
                w_h = math.sin(u * 12.0 - anim_time * 28.0) * (15.0 * (1.0 - u * 0.35) * glow_strength)
                h1.append((hx + ca * (u * length) + px_v * (curv + w_h), hy + sa * (u * length) + py_v * (curv + w_h)))
                h2.append((hx + ca * (u * length) + px_v * (curv - w_h), hy + sa * (u * length) + py_v * (curv - w_h)))
            if mode == "dark_light":
                pygame.draw.lines(surface, (196, 74, 255), False, h1, 4)
                pygame.draw.lines(surface, (255, 226, 98), False, h2, 4)
                pygame.draw.lines(surface, WHITE, False, h2, 1)
            elif mode == "light":
                pygame.draw.lines(surface, (255, 238, 132), False, h1, 3)
                pygame.draw.lines(surface, WHITE, False, h2, 2)
            else:
                pygame.draw.lines(surface, (196, 78, 255), False, h1, 3)
                pygame.draw.lines(surface, (242, 188, 255), False, h2, 2)
                pygame.draw.lines(surface, WHITE, False, h2, 1)

        # 2. Curved Katana Blade (*Sori* spine + gleaming razor *Hamon* edge!)
        spine_pts, edge_pts = [], []
        for k in range(15):
            u = k / 14.0
            curv = math.sin(u * math.pi) * (14.0 * curve_dir)
            thick = 8.4 * (1.0 - u * 0.70) if k < 14 else 0.0
            spine_pts.append((hx + ca * (u * length) + px_v * (curv - thick * 0.45 * curve_dir), hy + sa * (u * length) + py_v * (curv - thick * 0.45 * curve_dir)))
            edge_pts.append((hx + ca * (u * length) + px_v * (curv + thick * 0.88 * curve_dir), hy + sa * (u * length) + py_v * (curv + thick * 0.88 * curve_dir)))
        blade_poly = spine_pts + list(reversed(edge_pts))
        if mode == "light":
            pygame.draw.polygon(surface, (255, 244, 178), blade_poly)
            pygame.draw.lines(surface, WHITE, False, edge_pts, 4)
        elif mode == "dark_light":
            pygame.draw.polygon(surface, (18, 12, 34), blade_poly)
            pygame.draw.lines(surface, (255, 226, 98), False, edge_pts, 4)
            pygame.draw.lines(surface, WHITE, False, edge_pts[1:], 2)
            pygame.draw.lines(surface, (196, 78, 255), False, spine_pts, 2)
        else:
            pygame.draw.polygon(surface, (22, 16, 40), blade_poly)
            pygame.draw.lines(surface, (232, 182, 255), False, edge_pts, 3)
            pygame.draw.lines(surface, WHITE, False, edge_pts[2:], 2)

        # 3. Ornate Golden Oval *Tsuba* Guard & Diamond-Wrapped *Tsuka* Hilt!
        hilt_end = (hx - ca * 44.0, hy - sa * 44.0)
        pygame.draw.line(surface, (12, 8, 20), (hx, hy), hilt_end, 9)
        for dk in range(1, 5):
            fu = dk / 5.0
            d_col = ((255, 224, 96) if dk % 2 == 0 else (186, 72, 255)) if mode == "dark_light" else ((255, 224, 96) if mode == "light" else (156, 66, 238))
            pygame.draw.circle(surface, d_col, (int(hx - ca * 44.0 * fu), int(hy - sa * 44.0 * fu)), 2)
        pygame.draw.circle(surface, (255, 224, 96) if mode != "dark" else (244, 202, 74), (int(hilt_end[0]), int(hilt_end[1])), 5)
        t1 = (hx + px_v * 16.0, hy + py_v * 16.0)
        t2 = (hx - px_v * 16.0, hy - py_v * 16.0)
        pygame.draw.line(surface, (42, 26, 10), t1, t2, 8)
        pygame.draw.line(surface, (255, 224, 96) if mode != "dark" else (246, 204, 78), t1, t2, 4)

    def _draw_cut_flashes(self, surface: pygame.Surface, cam_x: float) -> None:
        """Render crisp Dark, Celestial-Light, or Dark-Light Eclipse spatial cut scars on every struck target!"""
        for cf in self.cut_flashes:
            cx_f, cy_f, ang_f, ln_f, el_f, ml_f = cf[0], cf[1], cf[2], cf[3], cf[4], cf[5]
            mode_tag = cf[6] if len(cf) > 6 else 0.0
            ft = max(0.0, 1.0 - el_f / max(0.01, ml_f))
            sx_f = cx_f - cam_x
            if sx_f < -140 or sx_f > SCREEN_WIDTH + 140:
                continue
            ca_f, sa_f = math.cos(ang_f), math.sin(ang_f)
            nx_f, ny_f = -sa_f, ca_f
            half_f = ln_f * 0.56
            p1 = (sx_f - ca_f * half_f, cy_f - sa_f * half_f)
            p2 = (sx_f + ca_f * half_f, cy_f + sa_f * half_f)
            hw = max(2.0, 9.5 * ft)
            if mode_tag == 1.0:
                c_out, c_mid = (242, 168, 28), (255, 232, 112)
            elif mode_tag == 2.0:
                c_out, c_mid = (12, 4, 24), (255, 222, 92)
            else:
                c_out, c_mid = (12, 4, 24), (198, 72, 255)
            pygame.draw.polygon(surface, c_out, [p1, (sx_f + nx_f * (hw + 4.0), cy_f + ny_f * (hw + 4.0)), p2, (sx_f - nx_f * (hw + 4.0), cy_f - ny_f * (hw + 4.0))])
            pygame.draw.polygon(surface, c_mid, [p1, (sx_f + nx_f * hw, cy_f + ny_f * hw), p2, (sx_f - nx_f * hw, cy_f - ny_f * hw)])
            pygame.draw.polygon(surface, WHITE, [p1, (sx_f + nx_f * (hw * 0.40), cy_f + ny_f * (hw * 0.40)), p2, (sx_f - nx_f * (hw * 0.40), cy_f - ny_f * (hw * 0.40))])

    def _draw_dimensional_rift(
        self,
        surface: pygame.Surface,
        cam_x: float,
        anim_time: float,
        x_a: float,
        x_b: float,
        slope: float,
        rift_fade: float,
        t_since: float,
        style: str = "dark",
    ) -> None:
        """Draw a real Black Clover anime Dimensional Spatial Rift (tapered needle ends, SRCALPHA aura bloom, star-void canyon / incandescent Light Magic seam, ink wisps & space-glass shards)!"""
        if rift_fade <= 0.02:
            return
        vx_lo = max(x_a, cam_x - 110.0)
        vx_hi = min(x_b, cam_x + SCREEN_WIDTH + 110.0)
        if vx_hi <= vx_lo + 8.0:
            return

        total_span = max(80.0, x_b - x_a)
        seg_step = 30.0
        n_seg = max(6, int((vx_hi - vx_lo) / seg_step) + 1)
        halo_top, halo_bot = [], []
        top_pts, bot_pts, mid_pts, neb_top, neb_bot = [], [], [], [], []
        open_scale = 34.0 if style == "dark_light" else (30.0 if style == "dark" else 22.0)

        for si in range(n_seg + 1):
            wx = vx_lo + (vx_hi - vx_lo) * (si / n_seg)
            wy = self._rift_y_at(wx, slope)
            # Smoothly taper both ends of the dimensional cut to razor needle tips!
            d_left = max(0.0, wx - x_a)
            d_right = max(0.0, x_b - wx)
            taper_l = min(1.0, d_left / min(180.0, total_span * 0.32)) ** 0.72
            taper_r = min(1.0, d_right / min(110.0, total_span * 0.25)) ** 0.65
            taper = max(0.06, taper_l * taper_r)

            jag = (math.sin(wx * 0.026 + (1.4 if style != "light" else 3.1)) * 12.0 + math.cos(wx * 0.062) * 5.2) * taper
            open_w = (open_scale + 9.0 * math.sin(wx * 0.021 + anim_time * 9.0)) * rift_fade * taper
            halo_w = open_w * (2.35 if style == "light" else 1.85) + 10.0 * rift_fade * taper
            sx_r = wx - cam_x
            halo_top.append((sx_r, wy + jag - halo_w))
            halo_bot.append((sx_r, wy + jag + halo_w))
            top_pts.append((sx_r, wy + jag - open_w))
            bot_pts.append((sx_r, wy + jag + open_w))
            neb_top.append((sx_r, wy + jag - open_w * 0.54))
            neb_bot.append((sx_r, wy + jag + open_w * 0.54))
            mid_pts.append((sx_r, wy + jag))

        halo_poly = halo_top + list(reversed(halo_bot))
        rift_poly = top_pts + list(reversed(bot_pts))
        neb_poly = neb_top + list(reversed(neb_bot))

        # 1. Translucent Multi-Layer SRCALPHA Dimensional Bloom Layer (gives true anime glow compositing!)
        rs = _next_fs_rgba()
        if style == "light":
            # Adramelech Celestial Light-Magic Spatial Seam: soft pale-gold bloom + incandescent pearl-white interior + perpendicular light rays!
            pygame.draw.polygon(rs, (255, 232, 134, max(0, min(255, int(68 * rift_fade)))), halo_poly)
            pygame.draw.polygon(rs, (255, 248, 206, max(0, min(255, int(196 * rift_fade)))), rift_poly)
            pygame.draw.polygon(rs, (255, 255, 252, max(0, min(255, int(246 * rift_fade)))), neb_poly)
            # Radiant thin Light Magic shafts bursting perpendicularly through the spatial tear!
            for ki_r in range(18):
                fu_r = (ki_r + 0.5) / 18.0
                wx_r = vx_lo + (vx_hi - vx_lo) * fu_r
                sx_r = wx_r - cam_x
                wy_r = self._rift_y_at(wx_r, slope) + math.sin(wx_r * 0.026 + 3.1) * 10.0
                r_len = (46.0 + 38.0 * math.sin(ki_r * 2.7 + anim_time * 7.0)) * rift_fade
                a_ray = max(0, min(255, int(112 * rift_fade)))
                pygame.draw.line(rs, (255, 248, 204, a_ray), (sx_r - r_len * 0.28, wy_r - r_len), (sx_r + r_len * 0.28, wy_r + r_len), 2)
                pygame.draw.line(rs, (255, 255, 255, int(a_ray * 1.4)), (sx_r - r_len * 0.14, wy_r - r_len * 0.5), (sx_r + r_len * 0.14, wy_r + r_len * 0.5), 1)
            pygame.draw.lines(rs, (255, 234, 146, max(0, min(255, int(218 * rift_fade)))), False, top_pts, max(2, int(5 * rift_fade)))
            pygame.draw.lines(rs, (255, 234, 146, max(0, min(255, int(218 * rift_fade)))), False, bot_pts, max(2, int(5 * rift_fade)))
            pygame.draw.lines(rs, (255, 255, 255, max(0, min(255, int(252 * rift_fade)))), False, mid_pts, max(2, int(4 * rift_fade)))
            # Crisp 4-point celestial diamond glints along the Light seam!
            for k_st in range(16):
                fu = (k_st + 0.5) / 16.0
                wx_st = vx_lo + (vx_hi - vx_lo) * fu
                wy_st = self._rift_y_at(wx_st, slope) + math.sin(wx_st * 0.026 + 3.1) * 10.0 + math.sin(k_st * 4.3 + anim_time * 5.0) * (10.0 * rift_fade)
                sx_st = int(wx_st - cam_x)
                sl = int((9 + 5 * math.sin(anim_time * 9.0 + k_st)) * rift_fade)
                pygame.draw.line(rs, (255, 255, 255, int(245 * rift_fade)), (sx_st - sl, int(wy_st)), (sx_st + sl, int(wy_st)), 2)
                pygame.draw.line(rs, (255, 248, 206, int(235 * rift_fade)), (sx_st, int(wy_st) - sl), (sx_st, int(wy_st) + sl), 2)
        else:
            # Deep Star-Filled Cosmic Void Canyon (Dark OR Dark-Light Eclipse!)
            if style == "dark_light":
                pygame.draw.polygon(rs, (156, 48, 248, max(0, min(255, int(74 * rift_fade)))), halo_poly)
                # Subtle golden-white celestial rim glow along the upper edge!
                pygame.draw.lines(rs, (255, 244, 178, max(0, min(255, int(118 * rift_fade)))), False, halo_top, max(4, int(12 * rift_fade)))
            else:
                pygame.draw.polygon(rs, (142, 40, 236, max(0, min(255, int(78 * rift_fade)))), halo_poly)
            # Billowing Black Ink-Smoke Wisps peeling softly off the dimensional seam!
            for iw in range(16):
                fu_w = (iw + 0.4) / 16.0
                wx_w = vx_lo + (vx_hi - vx_lo) * fu_w
                sx_w = wx_w - cam_x
                side_w = -1.0 if iw % 2 == 0 else 1.0
                wy_w = self._rift_y_at(wx_w, slope) + side_w * (22.0 + math.sin(anim_time * 6.0 + iw * 1.9) * 12.0) * rift_fade
                rad_w = max(4, int((15 + 7 * math.sin(iw * 2.3 + anim_time * 5.0)) * rift_fade))
                pygame.draw.circle(rs, (8, 3, 18, max(0, min(255, int(134 * rift_fade)))), (int(sx_w), int(wy_w)), rad_w)
                rim_w = (255, 242, 172, int(92 * rift_fade)) if (style == "dark_light" and side_w < 0) else (186, 78, 255, int(96 * rift_fade))
                pygame.draw.circle(rs, rim_w, (int(sx_w), int(wy_w)), rad_w, 1)

            # Deepest Obsidian Void Core + Inner Astral Nebula
            pygame.draw.polygon(rs, (4, 1, 10, max(0, min(255, int(248 * rift_fade)))), rift_poly)
            pygame.draw.polygon(rs, (32, 8, 68, max(0, min(255, int(186 * rift_fade)))) if style == "dark" else (42, 12, 78, max(0, min(255, int(196 * rift_fade)))), neb_poly)
            # Twinkling cosmic stars INSIDE the torn dimension!
            for k_st in range(26):
                fu = (k_st + 0.35) / 26.0
                wx_st = vx_lo + (vx_hi - vx_lo) * fu
                wy_st = self._rift_y_at(wx_st, slope) + math.sin(wx_st * 0.026 + 1.4) * 11.0 + math.sin(k_st * 5.1 + anim_time * 3.4) * (13.0 * rift_fade)
                sa_st = max(0, min(255, int(238 * rift_fade)))
                sc_c = ((255, 248, 206, sa_st) if k_st % 3 == 0 else ((232, 168, 255, sa_st) if k_st % 2 == 0 else (255, 255, 255, sa_st))) if style == "dark_light" else ((236, 184, 255, sa_st) if k_st % 2 == 0 else (255, 255, 255, sa_st))
                pygame.draw.circle(rs, sc_c, (int(wx_st - cam_x), int(wy_st)), 2 if k_st % 3 != 0 else 3)

            # 8 Crackling Dimensional Lightning Bridges snapping vertically across the open void canyon!
            rng_lb = random.Random(int(anim_time * 18.0) * 521 + (9 if style == "dark" else 47))
            for li in range(8):
                idx_p = max(1, min(n_seg - 1, int((li + 0.5) / 8.0 * n_seg)))
                pt_t = top_pts[idx_p]
                pt_b = bot_pts[idx_p]
                b_pts = [
                    pt_t,
                    ((pt_t[0] + pt_b[0]) * 0.5 + rng_lb.uniform(-14, 14), pt_t[1] + (pt_b[1] - pt_t[1]) * 0.34),
                    ((pt_t[0] + pt_b[0]) * 0.5 + rng_lb.uniform(-14, 14), pt_t[1] + (pt_b[1] - pt_t[1]) * 0.67),
                    pt_b,
                ]
                la_b = max(0, min(255, int(235 * rift_fade)))
                l_col = (255, 242, 168, la_b) if (style == "dark_light" and li % 2 == 0) else (206, 98, 255, la_b)
                pygame.draw.lines(rs, l_col, False, b_pts, max(1, int(3 * rift_fade)))
                pygame.draw.lines(rs, (255, 255, 255, la_b), False, b_pts, 1)

            # Crisp Razor-Edged Rift Borders (Dark-Light: Pearl-Gold top + Electric Violet bottom!)
            edge_a = max(0, min(255, int(242 * rift_fade)))
            edge_top_c = (255, 244, 178, edge_a) if style == "dark_light" else (204, 78, 255, edge_a)
            edge_bot_c = (196, 72, 255, edge_a)
            pygame.draw.lines(rs, edge_top_c, False, top_pts, max(2, int(6 * rift_fade)))
            pygame.draw.lines(rs, edge_bot_c, False, bot_pts, max(2, int(6 * rift_fade)))
            pygame.draw.lines(rs, (255, 255, 255, edge_a), False, top_pts, max(1, int(2 * rift_fade)))
            pygame.draw.lines(rs, (252, 238, 255, max(0, min(255, int(218 * rift_fade)))), False, mid_pts, max(1, int(2 * rift_fade)))

        # 2. 44 Tumbling Shimmering Dimensional Glass-Shard Prisms peeling outward from the cut!
        for idx_sh, (fu, side_d, sz_s, rot_s, spd_s) in enumerate(self.rift_shards):
            wx_sh = x_a + (x_b - x_a) * fu
            sx_sh = wx_sh - cam_x
            if sx_sh < -45 or sx_sh > SCREEN_WIDTH + 45:
                continue
            wy_sh = self._rift_y_at(wx_sh, slope) + side_d * (28.0 + t_since * spd_s)
            ang_sh = rot_s + t_since * 2.8 * side_d
            tri_sh = [
                (sx_sh + math.cos(ang_sh) * sz_s, wy_sh + math.sin(ang_sh) * sz_s),
                (sx_sh + math.cos(ang_sh + 2.2) * (sz_s * 0.62), wy_sh + math.sin(ang_sh + 2.2) * (sz_s * 0.62)),
                (sx_sh + math.cos(ang_sh - 2.1) * (sz_s * 0.68), wy_sh + math.sin(ang_sh - 2.1) * (sz_s * 0.68)),
            ]
            sh_a = max(0, min(255, int(214 * rift_fade)))
            if style == "light":
                pygame.draw.polygon(rs, (255, 250, 218, int(sh_a * 0.78)), tri_sh)
                pygame.draw.polygon(rs, (255, 255, 255, sh_a), tri_sh, 1)
            elif style == "dark_light":
                f_c = (255, 246, 194, int(sh_a * 0.78)) if idx_sh % 2 == 0 else (10, 4, 24, int(sh_a * 0.88))
                r_c = (255, 255, 244, sh_a) if idx_sh % 2 == 0 else (206, 102, 255, sh_a)
                pygame.draw.polygon(rs, f_c, tri_sh)
                pygame.draw.polygon(rs, r_c, tri_sh, 1)
            else:
                pygame.draw.polygon(rs, (10, 4, 24, int(sh_a * 0.86)), tri_sh)
                pygame.draw.polygon(rs, (226, 152, 255, sh_a), tri_sh, 1)
                pygame.draw.line(rs, (255, 255, 255, int(sh_a * 0.75)), tri_sh[0], tri_sh[1], 1)
        surface.blit(rs, (0, 0))

    def _draw_equinox_crescent_wave(
        self,
        surface: pygame.Surface,
        wsx: float,
        wsy: float,
        wave_h: float,
        anim_time: float,
        style: str = "dark",
    ) -> None:
        """Render a REAL Black Clover Anime Razor-Tapered Crescent Slash Wave with multi-layer SRCALPHA bloom, needle-sharp tips, billowing ink-smoke/light-feather trails, Mach cones & lightning!"""
        if wsx < -420 or wsx > SCREEN_WIDTH + 420:
            return
        d = self.slash_dir
        n_pts = 29
        front_pts, razor_back, blade_back, aura_back, wake_pts = [], [], [], [], []
        for k in range(n_pts):
            u = (k / float(n_pts - 1)) * 2.0 - 1.0  # -1 (top needle tip) -> +1 (bottom needle tip)
            base_c = max(0.0, 1.0 - u * u)
            # Sweeping curved anime crescent profile — tapers cleanly to TRUE RAZOR NEEDLE TIPS (thickness = 0 at u=±1)!
            bow = (base_c ** 0.92) * 168.0 * d
            env_t = base_c ** 0.82
            flame_j = math.sin(u * 18.0 + anim_time * 38.0) * 22.0 + math.cos(u * 11.0 - anim_time * 26.0) * 14.0
            fx = wsx + bow
            fy = wsy + u * wave_h
            front_pts.append((fx, fy))
            razor_back.append((fx - (env_t ** 1.25) * 34.0 * d, fy))
            blade_back.append((fx - (env_t ** 1.08) * 86.0 * d, fy))
            aura_back.append((fx - (env_t ** 0.92) * (156.0 + flame_j * 0.45) * d, fy))
            wake_pts.append((fx - (env_t ** 0.85) * (275.0 + flame_j) * d, fy))

        cw = _next_fs_rgba()

        # 1. Wide Translucent Speed-Streaked Energy Wake & Outer Bloom Mantle!
        wake_poly = blade_back + list(reversed(wake_pts))
        aura_poly = front_pts + list(reversed(aura_back))
        blade_poly = front_pts + list(reversed(blade_back))
        razor_poly = front_pts + list(reversed(razor_back))

        if style == "light":
            # Adramelech Celestial Light Crescent: ethereal pale-gold mist wake -> pearl-gold aura -> blinding pure-white incandescent razor crescent!
            pygame.draw.polygon(cw, (255, 232, 134, 58), wake_poly)
            pygame.draw.polygon(cw, (255, 240, 162, 128), aura_poly)
            pygame.draw.polygon(cw, (255, 250, 224, 228), blade_poly)
            pygame.draw.polygon(cw, (255, 255, 255, 252), razor_poly)
            # Sweeping radiant Light-Feather streaks streaming behind the crescent!
            for si in range(16):
                idx_s = 2 + int(si / 15.0 * (n_pts - 5))
                p0 = blade_back[idx_s]
                flen = (95.0 + 75.0 * math.sin(si * 2.1 + anim_time * 22.0)) * (1.0 - abs((idx_s / (n_pts - 1)) * 2.0 - 1.0) * 0.55)
                p1 = (p0[0] - d * flen, p0[1] + math.sin(si * 3.3) * 8.0)
                pygame.draw.line(cw, (255, 246, 198, 148), p0, p1, 3 if si % 2 == 0 else 2)
                pygame.draw.line(cw, (255, 255, 255, 212), p0, (p0[0] - d * flen * 0.52, p0[1]), 1)
            pygame.draw.lines(cw, (255, 246, 186, 235), False, blade_back, 3)
            pygame.draw.lines(cw, (255, 255, 255, 255), False, front_pts, 6)

        elif style == "dark_light":
            # Final Equinox Twin-Polarity Crescent: Abyssal Pitch-Black Void Ink Core + Electric Violet Trailing Flame + Blinding Pure-White/Pale-Gold Light Magic Razor Edge!
            pygame.draw.polygon(cw, (118, 28, 226, 76), wake_poly)
            pygame.draw.polygon(cw, (176, 54, 255, 146), aura_poly)
            # Billowing pitch-black ink-smoke plumes & celestial light-feathers peeling backward!
            for si in range(18):
                idx_s = 2 + int(si / 17.0 * (n_pts - 5))
                p0 = blade_back[idx_s]
                u_s = (idx_s / float(n_pts - 1)) * 2.0 - 1.0
                env_s = max(0.2, 1.0 - u_s * u_s)
                flen = (120.0 + 82.0 * math.sin(si * 2.4 + anim_time * 24.0)) * env_s
                if si % 2 == 0:
                    # Black ink-smoke brush streak with violet rim
                    ink_poly = [
                        (p0[0], p0[1] - 7.0 * env_s),
                        (p0[0] - d * flen, p0[1] + math.sin(si * 3.1) * 9.0),
                        (p0[0], p0[1] + 7.0 * env_s),
                    ]
                    pygame.draw.polygon(cw, (8, 3, 20, 196), ink_poly)
                    pygame.draw.line(cw, (196, 82, 255, 168), p0, ink_poly[1], 2)
                else:
                    # Incandescent pale-gold / pure-white light streak
                    p1 = (p0[0] - d * flen * 0.92, p0[1] - math.sin(si * 2.7) * 7.0)
                    pygame.draw.line(cw, (255, 244, 178, 178), p0, p1, 3)
                    pygame.draw.line(cw, (255, 255, 255, 228), p0, (p0[0] - d * flen * 0.50, p0[1]), 1)
            # Pitch-Black Abyssal Core Blade + Razor Incandescent White-Gold Leading Edge!
            pygame.draw.polygon(cw, (5, 2, 14, 246), blade_poly)
            pygame.draw.polygon(cw, (255, 248, 206, 236), razor_poly)
            pygame.draw.lines(cw, (196, 72, 255, 242), False, blade_back, 4)
            pygame.draw.lines(cw, (255, 236, 142, 248), False, razor_back, 3)
            pygame.draw.lines(cw, (255, 255, 255, 255), False, front_pts, 6)

        else:
            # Normal Yami Dimension Slash Equinox: Pure Pitch-Black Dark-Matter Crescent + Royal-Violet Flame Aura + Billowing Ink-Smoke Trails + Razor White Edge!
            pygame.draw.polygon(cw, (112, 28, 218, 72), wake_poly)
            pygame.draw.polygon(cw, (176, 52, 255, 148), aura_poly)
            for si in range(16):
                idx_s = 2 + int(si / 15.0 * (n_pts - 5))
                p0 = blade_back[idx_s]
                u_s = (idx_s / float(n_pts - 1)) * 2.0 - 1.0
                env_s = max(0.2, 1.0 - u_s * u_s)
                flen = (112.0 + 72.0 * math.sin(si * 2.3 + anim_time * 22.0)) * env_s
                ink_poly = [
                    (p0[0], p0[1] - 6.5 * env_s),
                    (p0[0] - d * flen, p0[1] + math.sin(si * 3.1) * 9.0),
                    (p0[0], p0[1] + 6.5 * env_s),
                ]
                pygame.draw.polygon(cw, (8, 3, 20, 198), ink_poly)
                pygame.draw.line(cw, (206, 98, 255, 168), p0, ink_poly[1], 2)
            pygame.draw.polygon(cw, (5, 2, 14, 248), blade_poly)
            pygame.draw.polygon(cw, (168, 52, 252, 215), razor_poly)
            pygame.draw.lines(cw, (206, 86, 255, 246), False, blade_back, 4)
            pygame.draw.lines(cw, (255, 255, 255, 255), False, front_pts, 6)
            pygame.draw.lines(cw, (242, 196, 255, 240), False, razor_back, 2)

        # 2. Swept Mach Dimensional Shock-Cones peeling off top & bottom needle crescent tips!
        for tip_pt, y_sgn in ((front_pts[0], -1.0), (front_pts[-1], 1.0)):
            c_m = (255, 244, 184, 228) if style != "dark" else (218, 132, 255, 228)
            pygame.draw.line(cw, c_m, tip_pt, (tip_pt[0] - d * 155.0, tip_pt[1] + y_sgn * 34.0), 3)
            pygame.draw.line(cw, (255, 255, 255, 248), tip_pt, (tip_pt[0] - d * 105.0, tip_pt[1] + y_sgn * 18.0), 2)

        # 3. Crackling Reverse Spatial Lightning whipping off the crescent wave!
        rng_w = random.Random(int(anim_time * 20.0) * 823 + 11)
        for li in range(6):
            idx_l = rng_w.randint(4, n_pts - 5)
            p_start = razor_back[idx_l]
            lpts = [p_start]
            for s in range(1, 6):
                lpts.append((p_start[0] - d * s * 38.0, p_start[1] + rng_w.uniform(-22.0, 22.0)))
            lc = (255, 242, 168, 238) if (style == "light" or (style == "dark_light" and li % 2 == 0)) else (212, 108, 255, 238)
            pygame.draw.lines(cw, lc, False, lpts, 3)
            pygame.draw.lines(cw, (255, 255, 255, 248), False, lpts, 1)

        surface.blit(cw, (0, 0))

    def _draw_equinox_effects(self, surface: pygame.Surface, cam_x: float, anim_time: float, t_act: float) -> None:
        """REAL BLACK CLOVER ANIME YAMI: DIMENSION SLASH EQUINOX!"""
        yx = self.origin_x - cam_x
        yy = self.origin_y
        env = self._envelope()

        # 1. Katana Iaido Horizon Charge -> Explosive 260° Dual-Blade Dark-Matter Swing!
        if t_act < 1.44 and -260 <= yx <= SCREEN_WIDTH + 260:
            if t_act < 0.85:
                u = t_act / 0.85
                eased = 1.0 - (1.0 - u) ** 2.4
                ang_base = (-0.54 - 1.88 * eased) if self.slash_dir > 0 else (math.pi + 0.54 + 1.88 * eased)
                hx = yx + self.slash_dir * 30.0
                hy = yy - 8.0
                self._draw_katana(surface, hx, hy, ang_base, 178.0, 0.60 + 0.78 * eased, anim_time, mode="dark")
                if t_act > 0.30:
                    cu_b = (t_act - 0.30) / 0.55
                    for k_r in range(3):
                        pos_f = 0.25 + k_r * 0.30
                        bx_r = hx + math.cos(ang_base) * (178.0 * pos_f)
                        by_r = hy + math.sin(ang_base) * (178.0 * pos_f)
                        rr_b = max(6, int((28 - 14 * cu_b) * (1.15 - k_r * 0.22)))
                        pygame.draw.circle(surface, (216, 118, 255), (int(bx_r), int(by_r)), rr_b, 2)
                if t_act > 0.48:
                    g_u = (t_act - 0.48) / 0.37
                    pulse_g = math.sin(g_u * math.pi)
                    tip_x = hx + math.cos(ang_base) * 166.0
                    tip_y = hy + math.sin(ang_base) * 166.0
                    sp = int(20 + pulse_g * 48)
                    pygame.draw.line(surface, (206, 92, 255), (int(tip_x - sp), int(tip_y)), (int(tip_x + sp), int(tip_y)), 4)
                    pygame.draw.line(surface, WHITE, (int(tip_x), int(tip_y - sp)), (int(tip_x), int(tip_y + sp)), 3)
                    pygame.draw.circle(surface, WHITE, (int(tip_x), int(tip_y)), max(5, int(12 * pulse_g)))
                    eg_sp = int(16 + pulse_g * 28)
                    pygame.draw.line(surface, (236, 168, 255), (int(yx - eg_sp), int(yy - 5)), (int(yx + eg_sp), int(yy - 5)), 3)
                    pygame.draw.line(surface, WHITE, (int(yx + 4), int(yy - 5 - eg_sp * 0.5)), (int(yx + 4), int(yy - 5 + eg_sp * 0.5)), 2)
            else:
                su = min(1.0, (t_act - 0.85) / 0.22)
                s_ease = 1.0 - (1.0 - su) ** 3
                ang_start = -2.42 if self.slash_dir > 0 else (math.pi + 2.42)
                ang_end = 1.56 if self.slash_dir > 0 else (math.pi - 1.56)
                cur_ang = ang_start + (ang_end - ang_start) * s_ease
                hx = yx + self.slash_dir * 36.0
                hy = yy + 4.0
                arc_fade = max(0.0, 1.0 - max(0.0, t_act - 0.89) / 0.48)
                if arc_fade > 0.04:
                    arc_s = pygame.Surface((450, 450), pygame.SRCALPHA)
                    ac = 225
                    steps_a = 24
                    outer_arc, mid_arc, inner_arc = [], [], []
                    for k in range(steps_a + 1):
                        f = k / steps_a
                        a = ang_start + (cur_ang - ang_start) * f
                        r_o = 196.0
                        r_m = 196.0 - 42.0 * (math.sin(f * math.pi) ** 1.1)
                        r_i = 196.0 - 82.0 * (math.sin(f * math.pi) ** 0.9)
                        outer_arc.append((ac + math.cos(a) * r_o, ac + math.sin(a) * r_o))
                        mid_arc.append((ac + math.cos(a) * r_m, ac + math.sin(a) * r_m))
                        inner_arc.append((ac + math.cos(a) * r_i, ac + math.sin(a) * r_i))
                    cres_outer = outer_arc + list(reversed(inner_arc))
                    cres_core = outer_arc + list(reversed(mid_arc))
                    if len(cres_outer) >= 3:
                        pygame.draw.polygon(arc_s, (168, 52, 248, max(0, min(255, int(124 * arc_fade)))), cres_outer)
                        pygame.draw.polygon(arc_s, (6, 2, 16, max(0, min(255, int(236 * arc_fade)))), cres_core)
                        pygame.draw.lines(arc_s, (206, 86, 255, max(0, min(255, int(242 * arc_fade)))), False, mid_arc, 3)
                        pygame.draw.lines(arc_s, (255, 252, 255, max(0, min(255, int(252 * arc_fade)))), False, outer_arc, 5)
                    surface.blit(arc_s, (int(hx - ac), int(hy - ac)))
                self._draw_katana(surface, hx, hy, cur_ang, 178.0, max(0.0, 1.0 - (t_act - 0.85) / 0.55), anim_time, mode="dark")

        # 2. COSMIC ASTRAL VOID CANYON + COLOSSAL 370px EQUINOX CRESCENT WAVE + SPACE RE-STITCH!
        if self.slash_unleashed:
            rift_fade = env * (1.0 if t_act < 2.28 else max(0.0, (2.85 - t_act) / 0.57))
            x_a = min(self.wave_start_x, self.wave_x)
            x_b = max(self.wave_start_x, self.wave_x)
            self._draw_dimensional_rift(surface, cam_x, anim_time, x_a, x_b, self.rift_slope, rift_fade, max(0.0, t_act - 0.85), style="dark")
            if not self.equinox_final_swept:
                self._draw_equinox_crescent_wave(surface, self.wave_x - cam_x, self._rift_y_at(self.wave_x), 370.0, anim_time, style="dark")
            self._draw_cut_flashes(surface, cam_x)

        # 3. TABATA MANGA BLACK-AND-WHITE SAKUGA IMPACT FRAME (Pitch-black screen + radial manga speed-lines + blinding edge-to-edge spatial cut!)
        if self.equinox_impact_flash > 0.0:
            fl_e = self.equinox_impact_flash / 0.28
            fl_s = _next_fs_rgba()
            if fl_e > 0.56:
                fl_s.fill((4, 2, 12, max(0, min(255, int(206 * fl_e)))))
                y_l = self._rift_y_at(cam_x)
                y_r = self._rift_y_at(cam_x + SCREEN_WIDTH)
                for sl_i in range(16):
                    sx_l = int((sl_i + 0.5) / 16.0 * SCREEN_WIDTH)
                    sy_c = int(y_l + (y_r - y_l) * (sx_l / float(SCREEN_WIDTH)))
                    side_sl = -1 if sl_i % 2 == 0 else 1
                    pygame.draw.line(fl_s, (255, 255, 255, int(112 * fl_e)), (sx_l, sy_c + side_sl * 14), (sx_l - 65 * self.slash_dir, sy_c + side_sl * 185), 2)
                pygame.draw.line(fl_s, (198, 78, 255, 245), (0, y_l), (SCREEN_WIDTH, y_r), 18)
                pygame.draw.line(fl_s, (255, 255, 255, 255), (0, y_l), (SCREEN_WIDTH, y_r), 6)
            else:
                fl_s.fill((228, 178, 255, max(0, min(255, int(92 * fl_e)))))
            surface.blit(fl_s, (0, 0))

    def _draw_final_equinox_effects(self, surface: pygame.Surface, cam_x: float, anim_time: float, t_act: float) -> None:
        """REAL BLACK CLOVER ANIME DEVIL UNION SKILL 1: DARK-LIGHT MAGIC — DIMENSION SLASH FINAL EQUINOX (2 GIGANTIC CONTINUOUS LIGHT & DARK SLASHES)!"""
        yx = self.origin_x - cam_x
        yy = self.origin_y
        env = self._envelope()

        # 1. Yami's Light-Speed Continuous Dual-Swing Choreography (Charge -> Light Slash #1 -> Light-Speed Afterimage Dash -> Reverse Abyssal Dark-Light Slash #2!)
        if t_act < 2.28 and -260 <= yx <= SCREEN_WIDTH + 260:
            hx = yx + self.slash_dir * 34.0
            hy = yy
            # Light-speed afterimage trail streaks pulsing around Devil Union Yami between Slash #1 & Slash #2!
            if 0.68 <= t_act <= 1.78:
                ls = _next_fs_rgba()
                for ai in range(3):
                    ox_a = -self.slash_dir * (24 + ai * 26)
                    oy_a = (ai - 1) * 10
                    al_a = max(0, min(255, int((92 - ai * 26) * env)))
                    pygame.draw.circle(ls, (255, 248, 212, al_a), (int(yx + ox_a), int(yy + oy_a)), 24 - ai * 4, 2)
                    pygame.draw.line(ls, (255, 252, 238, al_a), (int(yx + ox_a - self.slash_dir * 52), int(yy + oy_a)), (int(yx + ox_a + self.slash_dir * 18), int(yy + oy_a)), 2)
                surface.blit(ls, (0, 0))

            if t_act < 0.72:
                u = t_act / 0.72
                eased = 1.0 - (1.0 - u) ** 2.3
                ang = (1.15 + 0.95 * eased) if self.slash_dir > 0 else (math.pi - 1.15 - 0.95 * eased)
                self._draw_katana(surface, hx, hy, ang, 190.0, 0.75 + 0.72 * eased, anim_time, mode="dark_light")
                if t_act > 0.34:
                    pu = math.sin(((t_act - 0.34) / 0.38) * math.pi)
                    tx = hx + math.cos(ang) * 178.0
                    ty = hy + math.sin(ang) * 178.0
                    sp = int(26 + pu * 58)
                    pygame.draw.line(surface, (255, 248, 206), (int(tx - sp), int(ty)), (int(tx + sp), int(ty)), 4)
                    pygame.draw.line(surface, (196, 78, 255), (int(tx), int(ty - sp)), (int(tx), int(ty + sp)), 4)
                    pygame.draw.circle(surface, WHITE, (int(tx), int(ty)), max(5, int(12 * pu)))
            elif t_act < 1.48:
                # GIGANTIC SLASH #1 SWING (Upward Adramelech Celestial Light Magic Arc!)
                su1 = min(1.0, (t_act - 0.72) / 0.22)
                s_e = 1.0 - (1.0 - su1) ** 3
                a0 = 2.10 if self.slash_dir > 0 else (math.pi - 2.10)
                a1 = -2.28 if self.slash_dir > 0 else (math.pi + 2.28)
                cur_a = a0 + (a1 - a0) * s_e
                af1 = max(0.0, 1.0 - max(0.0, t_act - 0.76) / 0.44)
                if af1 > 0.04:
                    arc_s = pygame.Surface((470, 470), pygame.SRCALPHA)
                    ac = 235
                    oa, ma, ia = [], [], []
                    for k in range(25):
                        f = k / 24.0
                        a = a0 + (cur_a - a0) * f
                        oa.append((ac + math.cos(a) * 208.0, ac + math.sin(a) * 208.0))
                        ma.append((ac + math.cos(a) * (208.0 - 38.0 * (math.sin(f * math.pi) ** 1.15)), ac + math.sin(a) * (208.0 - 38.0 * (math.sin(f * math.pi) ** 1.15))))
                        ia.append((ac + math.cos(a) * (208.0 - 82.0 * (math.sin(f * math.pi) ** 0.90)), ac + math.sin(a) * (208.0 - 82.0 * (math.sin(f * math.pi) ** 0.90))))
                    pygame.draw.polygon(arc_s, (255, 236, 152, max(0, min(255, int(118 * af1)))), oa + list(reversed(ia)))
                    pygame.draw.polygon(arc_s, (255, 253, 240, max(0, min(255, int(232 * af1)))), oa + list(reversed(ma)))
                    pygame.draw.lines(arc_s, (255, 255, 255, max(0, min(255, int(255 * af1)))), False, oa, 5)
                    surface.blit(arc_s, (int(hx - ac), int(hy - ac)))
                self._draw_katana(surface, hx, hy, cur_a, 192.0, 1.08, anim_time, mode="light" if t_act < 1.15 else "dark_light")
            else:
                # GIGANTIC SLASH #2 SWING (Reverse Downward Abyssal Dark-Light Final Equinox Arc!)
                su2 = min(1.0, (t_act - 1.48) / 0.22)
                s_e = 1.0 - (1.0 - su2) ** 3
                a0 = -2.28 if self.slash_dir > 0 else (math.pi + 2.28)
                a1 = 1.72 if self.slash_dir > 0 else (math.pi - 1.72)
                cur_a = a0 + (a1 - a0) * s_e
                af2 = max(0.0, 1.0 - max(0.0, t_act - 1.52) / 0.56)
                if af2 > 0.04:
                    arc_s = pygame.Surface((490, 490), pygame.SRCALPHA)
                    ac = 245
                    oa, ma, ia = [], [], []
                    for k in range(25):
                        f = k / 24.0
                        a = a0 + (cur_a - a0) * f
                        oa.append((ac + math.cos(a) * 222.0, ac + math.sin(a) * 222.0))
                        ma.append((ac + math.cos(a) * (222.0 - 46.0 * (math.sin(f * math.pi) ** 1.1)), ac + math.sin(a) * (222.0 - 46.0 * (math.sin(f * math.pi) ** 1.1))))
                        ia.append((ac + math.cos(a) * (222.0 - 94.0 * (math.sin(f * math.pi) ** 0.88)), ac + math.sin(a) * (222.0 - 94.0 * (math.sin(f * math.pi) ** 0.88))))
                    pygame.draw.polygon(arc_s, (172, 52, 255, max(0, min(255, int(134 * af2)))), oa + list(reversed(ia)))
                    pygame.draw.polygon(arc_s, (6, 2, 16, max(0, min(255, int(242 * af2)))), oa + list(reversed(ma)))
                    pygame.draw.lines(arc_s, (204, 82, 255, max(0, min(255, int(244 * af2)))), False, ma, 3)
                    pygame.draw.lines(arc_s, (255, 246, 192, max(0, min(255, int(252 * af2)))), False, oa, 5)
                    pygame.draw.lines(arc_s, (255, 255, 255, max(0, min(255, int(255 * af2)))), False, oa, 2)
                    surface.blit(arc_s, (int(hx - ac), int(hy - ac)))
                self._draw_katana(surface, hx, hy, cur_a, 198.0, max(0.0, 1.2 - (t_act - 1.48) / 0.65), anim_time, mode="dark_light")

        # 2. GIGANTIC RIFT #1 (CELESTIAL LIGHT) + GIGANTIC RIFT #2 (ABYSSAL DARK-LIGHT) FORMING AN ECLIPSE X-CROSS!
        rift_fade = env * (1.0 if t_act < 3.20 else max(0.0, (3.85 - t_act) / 0.65))
        if self.fe_slash1_fired:
            x1a, x1b = min(self.wave_start_x, self.fe_wave1_x), max(self.wave_start_x, self.fe_wave1_x)
            self._draw_dimensional_rift(surface, cam_x, anim_time, x1a, x1b, self.fe_slope_1, rift_fade, max(0.0, t_act - 0.72), style="light")
            if not self.fe_slash1_done:
                self._draw_equinox_crescent_wave(surface, self.fe_wave1_x - cam_x, self._rift_y_at(self.fe_wave1_x, self.fe_slope_1), 415.0, anim_time, style="light")

        if self.fe_slash2_fired:
            x2a, x2b = min(self.wave_start_x, self.fe_wave2_x), max(self.wave_start_x, self.fe_wave2_x)
            self._draw_dimensional_rift(surface, cam_x, anim_time, x2a, x2b, self.fe_slope_2, rift_fade, max(0.0, t_act - 1.48), style="dark_light")
            if not self.fe_slash2_done:
                self._draw_equinox_crescent_wave(surface, self.fe_wave2_x - cam_x, self._rift_y_at(self.fe_wave2_x, self.fe_slope_2), 465.0, anim_time, style="dark_light")

            # RAZOR-SHARP COSMIC ECLIPSE X-CROSS RUPTURE right where Light Slash #1 & Dark-Light Slash #2 intersect!
            ix_s = int(self.castle_cx - cam_x)
            iy_s = int(self.rift_y)
            if -260 <= ix_s <= SCREEN_WIDTH + 260 and rift_fade > 0.05:
                st_r = int((64 + 14 * math.sin(anim_time * 15.0)) * rift_fade)
                eb = pygame.Surface((st_r * 5 + 32, st_r * 5 + 32), pygame.SRCALPHA)
                ec = st_r * 5 // 2 + 16
                # Subtle outer violet & pale-gold atmospheric halo + razor-clean diamond cross-star rays!
                pygame.draw.circle(eb, (156, 48, 246, max(0, min(255, int(74 * rift_fade)))), (ec, ec), int(st_r * 1.48))
                pygame.draw.circle(eb, (255, 246, 198, max(0, min(255, int(92 * rift_fade)))), (ec, ec), int(st_r * 1.02))
                for k_ray in range(8):
                    ra = anim_time * 1.8 + k_ray * (math.tau / 8.0)
                    rlen = st_r * (2.35 if k_ray % 2 == 0 else 1.42)
                    rw = max(2.0, st_r * (0.14 if k_ray % 2 == 0 else 0.09))
                    ca_r, sa_r = math.cos(ra), math.sin(ra)
                    nx_r, ny_r = -sa_r, ca_r
                    col_r = (255, 250, 224, int(238 * rift_fade)) if k_ray % 2 == 0 else (206, 102, 255, int(232 * rift_fade))
                    pygame.draw.polygon(eb, col_r, [
                        (ec + ca_r * rlen, ec + sa_r * rlen),
                        (ec + nx_r * rw, ec + ny_r * rw),
                        (ec - ca_r * (rlen * 0.25), ec - sa_r * (rlen * 0.25)),
                        (ec - nx_r * rw, ec - ny_r * rw),
                    ])
                # Pitch-black Eclipse Singularity Eye + Pure-White Corona!
                pygame.draw.circle(eb, (4, 2, 10, max(0, min(255, int(252 * rift_fade)))), (ec, ec), int(st_r * 0.56))
                pygame.draw.circle(eb, (255, 255, 252, max(0, min(255, int(250 * rift_fade)))), (ec, ec), int(st_r * 0.59), 2)
                pygame.draw.ellipse(eb, (255, 246, 194, max(0, min(255, int(192 * rift_fade)))), (ec - int(st_r * 1.52), ec - int(st_r * 0.34), int(st_r * 3.04), int(st_r * 0.68)), 2)
                surface.blit(eb, (ix_s - ec, iy_s - ec))

        self._draw_cut_flashes(surface, cam_x)

        # 3. DUAL TABATA MANGA SAKUGA IMPACT FRAMES (Crystalline Light Flash #1 -> Pitch-Black & Pure-White/Gold Final Equinox Flash #2!)
        if self.fe_flash1 > 0.0:
            fl1 = self.fe_flash1 / 0.26
            fs = _next_fs_rgba()
            fs.fill((255, 252, 236, max(0, min(255, int(142 * fl1)))))
            y1l, y1r = self._rift_y_at(cam_x, self.fe_slope_1), self._rift_y_at(cam_x + SCREEN_WIDTH, self.fe_slope_1)
            pygame.draw.line(fs, (255, 240, 168, 248), (0, y1l), (SCREEN_WIDTH, y1r), 18)
            pygame.draw.line(fs, (255, 255, 255, 255), (0, y1l), (SCREEN_WIDTH, y1r), 7)
            surface.blit(fs, (0, 0))
        if self.fe_flash2 > 0.0:
            fl2 = self.fe_flash2 / 0.34
            fs = _next_fs_rgba()
            if fl2 > 0.54:
                fs.fill((4, 2, 10, max(0, min(255, int(218 * fl2)))))
                y2l, y2r = self._rift_y_at(cam_x, self.fe_slope_2), self._rift_y_at(cam_x + SCREEN_WIDTH, self.fe_slope_2)
                # Dramatic manga black-and-white speed-lines slicing perpendicular to the Final Equinox tear!
                for sl_i in range(18):
                    sx_l = int((sl_i + 0.5) / 18.0 * SCREEN_WIDTH)
                    sy_c = int(y2l + (y2r - y2l) * (sx_l / float(SCREEN_WIDTH)))
                    side_sl = -1 if sl_i % 2 == 0 else 1
                    col_sl = (255, 252, 234, int(136 * fl2)) if sl_i % 2 == 0 else (206, 112, 255, int(124 * fl2))
                    pygame.draw.line(fs, col_sl, (sx_l, sy_c + side_sl * 14), (sx_l - 75 * self.slash_dir, sy_c + side_sl * 210), 2)
                pygame.draw.line(fs, (192, 68, 255, 245), (0, y2l), (SCREEN_WIDTH, y2r), 22)
                pygame.draw.line(fs, (255, 246, 186, 255), (0, y2l), (SCREEN_WIDTH, y2r), 10)
                pygame.draw.line(fs, (255, 255, 255, 255), (0, y2l), (SCREEN_WIDTH, y2r), 4)
            else:
                fs.fill((255, 248, 224, max(0, min(255, int(112 * fl2)))))
            surface.blit(fs, (0, 0))

    def _draw_death_thrust_effects(self, surface: pygame.Surface, cam_x: float, anim_time: float, t_act: float) -> None:
        """REAL BLACK CLOVER EP.167 ANIME DEVIL UNION SKILL 2: DARK-LIGHT MAGIC — DEATH THRUST (HOLLOW VOID-BORE DOUBLE BLOWOUT)!"""
        yb = self.yami_bird
        yx = (float(yb.x) if getattr(yb, "alive", False) else self.origin_x) - cam_x
        yy = float(yb.y) if getattr(yb, "alive", False) else self.origin_y
        ca, sa = math.cos(self.thrust_angle), math.sin(self.thrust_angle)
        nx, ny = -sa, ca

        active_blast = 0
        blast_u = 0.0
        if 0.68 <= t_act <= 1.62:
            active_blast = 1
            blast_u = (t_act - 0.68) / 0.94
        elif 2.02 <= t_act <= 3.24:
            active_blast = 2
            blast_u = (t_act - 2.02) / 1.22

        # 1. Light-Speed Lunge Afterimages behind Devil Union Yami + Dark-Light Sword!
        sword_len = 194.0
        hx = yx + ca * 20.0
        hy = yy + sa * 20.0
        tip_x = hx + ca * sword_len
        tip_y = hy + sa * sword_len
        if active_blast > 0:
            ls_s = _next_fs_rgba()
            for ai in range(3):
                ox_a = -ca * (28.0 + ai * 28.0)
                oy_a = -sa * (28.0 + ai * 28.0)
                al_a = max(0, min(255, int((98 - ai * 28) * min(1.0, (1.0 - blast_u) / 0.25))))
                pygame.draw.circle(ls_s, (255, 250, 218, al_a), (int(yx + ox_a), int(yy + oy_a)), 24 - ai * 4, 2)
                pygame.draw.line(ls_s, (255, 252, 238, al_a), (int(yx + ox_a - ca * 48), int(yy + oy_a - sa * 48)), (int(yx + ox_a + ca * 16), int(yy + oy_a + sa * 16)), 2)
            surface.blit(ls_s, (0, 0))
        self._draw_katana(surface, hx, hy, self.thrust_angle, sword_len, 1.15, anim_time, mode="dark_light")

        # 2. EPISODE-167 CONDENSED MANA ZONE SINGULARITY AT SWORD TIP (Charge #1: 0.00->0.68s & Overdrive Charge #2: 1.60->2.02s!)
        if t_act < 0.68 or (1.60 <= t_act < 2.02):
            is_second = t_act >= 1.60
            cu = (t_act - 1.60) / 0.42 if is_second else (t_act / 0.68)
            cu = max(0.0, min(1.0, cu))
            cs = _next_fs_rgba()
            # Imploding pressure rings collapsing tightly onto the Dark-Light sword point!
            for ri in range(4):
                rp = (cu * 2.4 + ri * 0.25) % 1.0
                rad_c = max(10, int((1.0 - rp) * (225 if is_second else 175)))
                col_c = (255, 248, 206, int(196 * rp)) if ri % 2 == 0 else (196, 82, 255, int(196 * rp))
                pygame.draw.circle(cs, col_c, (int(tip_x), int(tip_y)), rad_c, 2)
            # Dense Pitch-Black Singularity Core tightly ringed in blinding Pure-White/Pale-Gold Light plasma!
            core_r = int((14 + 30 * cu) * (1.26 if is_second else 1.0))
            pygame.draw.circle(cs, (168, 54, 252, 118), (int(tip_x), int(tip_y)), core_r + 22)
            pygame.draw.circle(cs, (255, 248, 206, 178), (int(tip_x), int(tip_y)), core_r + 11)
            pygame.draw.circle(cs, (4, 1, 10, 252), (int(tip_x), int(tip_y)), core_r)
            pygame.draw.circle(cs, (255, 255, 255, 252), (int(tip_x), int(tip_y)), core_r + 1, 2)
            # Razor 4-point celestial cross glint at the dead center of the singularity!
            gl = int(core_r * 2.15)
            pygame.draw.line(cs, (255, 255, 255, 245), (int(tip_x - gl), int(tip_y)), (int(tip_x + gl), int(tip_y)), 2)
            pygame.draw.line(cs, (255, 250, 218, 245), (int(tip_x), int(tip_y - gl)), (int(tip_x), int(tip_y + gl)), 2)
            surface.blit(cs, (0, 0))

        # 3. ACTIVE REAL BLACK CLOVER HOLLOW VOID-BORE DEATH THRUST CANNON (#1: 0.68->1.62s | #2 OVERDRIVE: 2.02->3.24s!)
        if active_blast > 0:
            b_env = min(1.0, blast_u / 0.09) * min(1.0, (1.0 - blast_u) / 0.26)
            extend = min(1.0, blast_u / 0.12)
            beam_len = self.thrust_blast_len * extend
            base_hw = (86.0 if active_blast == 1 else 124.0) * (0.90 + 0.10 * math.sin(anim_time * 44.0)) * b_env
            end_x = tip_x + ca * beam_len
            end_y = tip_y + sa * beam_len

            bs = _next_fs_rgba()

            def _bore_quad(hw_start: float, hw_end: float) -> list[tuple[float, float]]:
                # Smoothly flare out of Yami's Dark-Light sword tip over the first ~85px (no hard vertical rectangle slab at muzzle!)
                neck_d = min(beam_len * 0.22, 86.0)
                nx_k = tip_x + ca * neck_d
                ny_k = tip_y + sa * neck_d
                hw_tip = max(2.0, hw_start * 0.26)
                return [
                    (tip_x + nx * hw_tip, tip_y + ny * hw_tip),
                    (nx_k + nx * hw_start, ny_k + ny * hw_start),
                    (end_x + nx * hw_end, end_y + ny * hw_end),
                    (end_x - nx * hw_end, end_y - ny * hw_end),
                    (nx_k - nx * hw_start, ny_k - ny * hw_start),
                    (tip_x - nx * hw_tip, tip_y - ny * hw_tip),
                ]

            # A. Translucent Atmospheric Pressure Shock-Sheath (soft violet aura -> incandescent pale-gold/white Light sheath!)
            pygame.draw.polygon(bs, (132, 34, 232, max(0, min(255, int(68 * b_env)))), _bore_quad(base_hw * 1.48, base_hw * 1.88))
            pygame.draw.polygon(bs, (255, 246, 198, max(0, min(255, int(118 * b_env)))), _bore_quad(base_hw * 1.06, base_hw * 1.30))

            # B. Billowing Pitch-Black Ink-Smoke Vortex Turbulence shearing off BOTH edges of the void bore!
            n_smk = 20 if active_blast == 1 else 26
            for si in range(n_smk):
                f_s = ((si / float(n_smk)) + blast_u * 2.2) % 1.0
                d_s = f_s * beam_len
                side_s = -1.0 if si % 2 == 0 else 1.0
                hw_at = base_hw * (0.82 + 0.24 * f_s)
                sx_s = tip_x + ca * d_s + nx * (side_s * hw_at)
                sy_s = tip_y + sa * d_s + ny * (side_s * hw_at)
                rad_s = max(6, int(base_hw * (0.28 + 0.16 * math.sin(si * 2.7 + anim_time * 16.0)) * (0.75 + 0.45 * f_s)))
                pygame.draw.circle(bs, (6, 2, 16, max(0, min(255, int(172 * b_env)))), (int(sx_s), int(sy_s)), rad_s)
                rim_s = (255, 246, 196, int(136 * b_env)) if side_s < 0 else (196, 82, 255, int(146 * b_env))
                pygame.draw.circle(bs, rim_s, (int(sx_s), int(sy_s)), rad_s, 2)

            # C. THE ICONIC BLACK CLOVER HOLLOW PITCH-BLACK VOID CORE BORE tightly sheathed in blazing White-Gold Light Plasma!
            # Outer razor white-gold plasma walls
            pygame.draw.polygon(bs, (255, 252, 232, max(0, min(255, int(236 * b_env)))), _bore_quad(base_hw * 0.84, base_hw * 1.02))
            # Pitch-Black Abyssal Void Tunnel punched straight through reality!
            void_hw0 = max(4.0, base_hw * 0.66)
            void_hw1 = max(4.0, base_hw * 0.82)
            void_quad = _bore_quad(void_hw0, void_hw1)
            pygame.draw.polygon(bs, (3, 1, 9, max(0, min(255, int(250 * b_env)))), void_quad)
            # Subtle deep violet internal suction streaks rushing inside the pitch-black void tunnel
            for vi in range(4):
                v_off = ((vi - 1.5) / 2.2) * void_hw0 * 0.72
                v_off1 = ((vi - 1.5) / 2.2) * void_hw1 * 0.72
                pygame.draw.line(
                    bs,
                    (156, 52, 246, max(0, min(255, int(134 * b_env)))),
                    (tip_x + nx * v_off, tip_y + ny * v_off),
                    (end_x + nx * v_off1, end_y + ny * v_off1),
                    2,
                )
            # Blinding razor-white Light Magic plasma rim lines & dead-center Light Spear Core!
            pygame.draw.lines(bs, (255, 255, 255, max(0, min(255, int(252 * b_env)))), False, [void_quad[0], void_quad[1], void_quad[2]], max(2, int(5 * b_env)))
            pygame.draw.lines(bs, (255, 255, 255, max(0, min(255, int(252 * b_env)))), False, [void_quad[5], void_quad[4], void_quad[3]], max(2, int(5 * b_env)))
            pygame.draw.polygon(bs, (255, 252, 234, max(0, min(255, int(228 * b_env)))), _bore_quad(max(2.0, base_hw * 0.14), max(2.0, base_hw * 0.10)))
            pygame.draw.line(bs, (255, 255, 255, max(0, min(255, int(255 * b_env)))), (tip_x, tip_y), (end_x, end_y), max(2, int(4 * b_env)))

            # D. Twisting Organic DARK & LIGHT Vortex Ribbons coiling around the Hollow Void Bore!
            h_dark, h_light = [], []
            n_h = 38
            for hi in range(n_h + 1):
                f = hi / n_h
                d_h = f * beam_len
                amp = base_hw * (0.86 + 0.26 * f)
                w = math.sin(f * 15.0 - anim_time * 46.0) * amp
                h_dark.append((tip_x + ca * d_h + nx * w, tip_y + sa * d_h + ny * w))
                h_light.append((tip_x + ca * d_h - nx * w, tip_y + sa * d_h - ny * w))
            if len(h_dark) >= 2:
                pygame.draw.lines(bs, (12, 4, 24, max(0, min(255, int(228 * b_env)))), False, h_dark, max(3, int(9 * b_env)))
                pygame.draw.lines(bs, (202, 86, 255, max(0, min(255, int(242 * b_env)))), False, h_dark, max(2, int(4 * b_env)))
                pygame.draw.lines(bs, (255, 244, 178, max(0, min(255, int(244 * b_env)))), False, h_light, max(2, int(5 * b_env)))
                pygame.draw.lines(bs, (255, 255, 255, max(0, min(255, int(252 * b_env)))), False, h_light, max(1, int(2 * b_env)))

            # E. Translucent 3D Tilted Sonic-Boom Mach Shock-Discs bursting down the bore tunnel!
            n_rings = 7 if active_blast == 1 else 10
            for ri in range(n_rings):
                rp = ((blast_u * 2.5 + ri / float(n_rings)) % 1.0)
                rd = rp * beam_len
                rx_c = tip_x + ca * rd
                ry_c = tip_y + sa * rd
                r_lat = base_hw * (1.24 + rp * 0.48)
                r_ax = max(7.0, 20.0 * b_env)
                ring_pts = []
                for k in range(21):
                    th = (k / 20.0) * math.tau
                    px_r = rx_c + ca * (math.cos(th) * r_ax) + nx * (math.sin(th) * r_lat)
                    py_r = ry_c + sa * (math.cos(th) * r_ax) + ny * (math.sin(th) * r_lat)
                    ring_pts.append((px_r, py_r))
                disc_col = (255, 248, 206, max(0, min(255, int(34 * b_env)))) if ri % 2 == 0 else (186, 72, 255, max(0, min(255, int(36 * b_env))))
                rim_col = (255, 250, 218, max(0, min(255, int(236 * b_env)))) if ri % 2 == 0 else (214, 118, 255, max(0, min(255, int(236 * b_env))))
                pygame.draw.polygon(bs, disc_col, ring_pts)
                pygame.draw.polygon(bs, rim_col, ring_pts, max(2, int(3 * b_env)))
                pygame.draw.polygon(bs, (255, 255, 255, max(0, min(255, int(246 * b_env)))), ring_pts, 1)

            # F. DIRECTIONAL CONICAL BLOWOUT PLUME ERUPTING BEHIND THE ENEMY CASTLE (True Episode-167 Punch-Through Blowout!)
            ix_c = self.castle_cx - cam_x
            iy_c = self.pig_cy
            if -320 <= ix_c <= SCREEN_WIDTH + 320:
                p_scale = (1.0 if active_blast == 1 else 1.38) * b_env
                # Swept multi-layer conical blowout plume erupting straight out the back of the castle along (ca, sa)!
                for c_len, c_rad, c_rgba in (
                    (380.0 * p_scale, 235.0 * p_scale, (132, 34, 228, int(84 * b_env))),
                    (310.0 * p_scale, 172.0 * p_scale, (255, 244, 178, int(118 * b_env))),
                    (240.0 * p_scale, 118.0 * p_scale, (6, 2, 16, int(196 * b_env))),
                    (195.0 * p_scale, 76.0 * p_scale, (255, 254, 244, int(232 * b_env))),
                ):
                    px_tip = ix_c - ca * (38.0 * p_scale)
                    py_tip = iy_c - sa * (38.0 * p_scale)
                    px_far = ix_c + ca * c_len
                    py_far = iy_c + sa * c_len
                    cone_poly = [
                        (px_tip + nx * (c_rad * 0.16), py_tip + ny * (c_rad * 0.16)),
                        (px_far + nx * c_rad, py_far + ny * c_rad),
                        (px_far + ca * (c_rad * 0.34), py_far + sa * (c_rad * 0.34)),
                        (px_far - nx * c_rad, py_far - ny * c_rad),
                        (px_tip - nx * (c_rad * 0.16), py_tip - ny * (c_rad * 0.16)),
                    ]
                    pygame.draw.polygon(bs, c_rgba, cone_poly)
                # Erupting shock-streaks & pitch-black blowout clouds exploding behind the enemies!
                for k_bl in range(10):
                    spread_a = self.thrust_angle + ((k_bl / 9.0) - 0.5) * 1.15
                    bl_len = (165.0 + 135.0 * math.sin(k_bl * 2.3 + anim_time * 18.0)) * p_scale
                    bp0 = (ix_c, iy_c)
                    bp1 = (ix_c + math.cos(spread_a) * bl_len, iy_c + math.sin(spread_a) * bl_len)
                    bcol_s = (255, 250, 218, int(236 * b_env)) if k_bl % 2 == 0 else (206, 98, 255, int(228 * b_env))
                    pygame.draw.line(bs, bcol_s, bp0, bp1, 4 if k_bl % 3 == 0 else 2)
                    pygame.draw.line(bs, (255, 255, 255, int(248 * b_env)), bp0, (ix_c + math.cos(spread_a) * (bl_len * 0.52), iy_c + math.sin(spread_a) * (bl_len * 0.52)), 1)

            # G. Crackling Dark-Light Lightning Arcs snapping around the Void Bore!
            rng_dt = random.Random(int(anim_time * 22.0) * 919 + active_blast * 37)
            for li in range(5 if active_blast == 1 else 7):
                lpts = []
                for s in range(9):
                    f = s / 8.0
                    d_l = f * beam_len
                    off_l = rng_dt.uniform(-base_hw * 1.28, base_hw * 1.28)
                    lpts.append((tip_x + ca * d_l + nx * off_l, tip_y + sa * d_l + ny * off_l))
                lc = (255, 246, 186, int(242 * b_env)) if li % 2 == 0 else (206, 98, 255, int(242 * b_env))
                pygame.draw.lines(bs, lc, False, lpts, 3)
                pygame.draw.lines(bs, (255, 255, 255, int(250 * b_env)), False, lpts, 1)

            surface.blit(bs, (0, 0))

            # H. Sculpted Anime Muzzle Star-Flare & Swept-Back V-Cone Blast Fins at the Dark-Light Sword Tip!
            mf_sz = max(56, int(base_hw * 3.8))
            mfs = pygame.Surface((mf_sz, mf_sz), pygame.SRCALPHA)
            mc_f = mf_sz // 2
            pygame.draw.circle(mfs, (168, 52, 252, max(0, min(255, int(82 * b_env)))), (mc_f, mc_f), max(8, int(base_hw * 1.25)))
            pygame.draw.circle(mfs, (255, 248, 206, max(0, min(255, int(146 * b_env)))), (mc_f, mc_f), max(6, int(base_hw * 0.72)))
            pygame.draw.circle(mfs, (4, 1, 10, max(0, min(255, int(236 * b_env)))), (mc_f, mc_f), max(4, int(base_hw * 0.34)))
            pygame.draw.circle(mfs, (255, 255, 255, max(0, min(255, int(252 * b_env)))), (mc_f, mc_f), max(4, int(base_hw * 0.36)), 2)
            for k_sp in range(8):
                sa_sp = anim_time * 3.2 + k_sp * (math.tau / 8.0)
                sp_len = base_hw * (1.76 if k_sp % 2 == 0 else 1.15)
                sp_w = max(2.5, base_hw * (0.14 if k_sp % 2 == 0 else 0.09))
                sp_ca, sp_sa = math.cos(sa_sp), math.sin(sa_sp)
                sp_nx, sp_ny = -sp_sa, sp_ca
                sp_col = (255, 250, 218, int(238 * b_env)) if k_sp % 2 == 0 else (206, 98, 255, int(232 * b_env))
                pygame.draw.polygon(mfs, sp_col, [
                    (mc_f + sp_ca * sp_len, mc_f + sp_sa * sp_len),
                    (mc_f + sp_nx * sp_w, mc_f + sp_ny * sp_w),
                    (mc_f - sp_ca * (sp_len * 0.26), mc_f - sp_sa * (sp_len * 0.26)),
                    (mc_f - sp_nx * sp_w, mc_f - sp_ny * sp_w),
                ])
            surface.blit(mfs, (int(tip_x - mc_f), int(tip_y - mc_f)))
            # Swept-back twin Dark-Light V-Cone Blast Fins flaring off the sword tip!
            for c_dist, c_span, c_col, c_w in (
                (10.0, base_hw * 1.46, (255, 248, 206), 4),
                (-36.0, base_hw * 1.72, (196, 82, 255), 3),
            ):
                apex = (tip_x + ca * c_dist, tip_y + sa * c_dist)
                p_up = (apex[0] - ca * 82.0 + nx * c_span, apex[1] - sa * 82.0 + ny * c_span)
                p_dn = (apex[0] - ca * 82.0 - nx * c_span, apex[1] - sa * 82.0 - ny * c_span)
                pygame.draw.lines(surface, c_col, False, [p_up, apex, p_dn], c_w)
                pygame.draw.lines(surface, WHITE, False, [p_up, apex, p_dn], 2)
            # Re-draw crisp Dark-Light Sword tip spearheading cleanly into the muzzle flare!
            self._draw_katana(surface, hx, hy, self.thrust_angle, sword_len, 1.25, anim_time, mode="dark_light")

        self._draw_cut_flashes(surface, cam_x)

        # 4. TABATA MANGA BLACK-AND-WHITE SAKUGA IMPACT FRAME on Blowout #1 & Blowout #2!
        if self.thrust_flash > 0.0:
            fl_t = min(1.0, self.thrust_flash / 0.30)
            fs = _next_fs_rgba()
            if fl_t > 0.56:
                fs.fill((4, 2, 10, max(0, min(255, int(202 * fl_t)))))
                pygame.draw.line(fs, (196, 78, 255, 238), (tip_x, tip_y), (tip_x + ca * 1500.0, tip_y + sa * 1500.0), 34)
                pygame.draw.line(fs, (255, 250, 212, 250), (tip_x, tip_y), (tip_x + ca * 1500.0, tip_y + sa * 1500.0), 16)
                pygame.draw.line(fs, (255, 255, 255, 255), (tip_x, tip_y), (tip_x + ca * 1500.0, tip_y + sa * 1500.0), 6)
            else:
                fs.fill((255, 250, 224, max(0, min(255, int(108 * fl_t)))))
            surface.blit(fs, (0, 0))

    def _draw_black_hole(self, surface: pygame.Surface, cam_x: float, anim_time: float, t_act: float) -> None:
        vx = self.vortex_x - cam_x
        vy = self.vortex_y
        env = self._envelope()
        if vx < -420 or vx > SCREEN_WIDTH + 420 or env <= 0.01:
            return

        # Keep Yami visibly holding his Dark-Cloaked Katana skyward while channeling the 5-second Black Moon!
        yx = self.origin_x - cam_x
        yy = self.origin_y
        if -180 <= yx <= SCREEN_WIDTH + 180 and t_act <= self.vacuum_end_t + 0.15:
            self._draw_katana(surface, yx + 18.0, yy - 6.0, -math.pi * 0.44 + math.sin(anim_time * 3.0) * 0.06, 122.0, 0.85, anim_time, mode="dark")

        # Smooth growth during 0.30s summon -> intense throbbing singularity across EXACT 5.00s -> collapse!
        if t_act < self.vacuum_start_t:
            scale = max(0.08, t_act / max(0.01, self.vacuum_start_t))
        elif t_act <= self.vacuum_end_t:
            vac_u = (t_act - self.vacuum_start_t) / max(0.01, self.vacuum_duration)
            scale = 0.96 + 0.28 * vac_u + min(0.28, self.devoured_count * 0.008) + 0.06 * math.sin(anim_time * 16.0)
        else:
            c_u = min(1.0, (t_act - self.vacuum_end_t) / 0.45)
            scale = max(0.0, (1.0 - c_u) ** 2.2 * 1.38)

        if scale > 0.03:
            sz = 640
            bh = pygame.Surface((sz, sz), pygame.SRCALPHA)
            bc = sz // 2

            r_halo = int(206 * scale)
            pygame.draw.circle(bh, (22, 6, 52, max(0, min(255, int(88 * env)))), (bc, bc), r_halo)
            pygame.draw.circle(bh, (98, 36, 218, max(0, min(255, int(102 * env)))), (bc, bc), int(146 * scale))

            for si in range(24):
                base_a = anim_time * 2.4 + si * (math.tau / 24.0)
                pts = []
                for k in range(9):
                    f = k / 8.0
                    rad = (275.0 * (1.0 - f) + 38.0 * f) * scale
                    ang = base_a + f * 1.95
                    pts.append((bc + math.cos(ang) * rad, bc + math.sin(ang) * rad * 0.82))
                a_s = max(0, min(255, int((156 if si % 3 == 0 else (205 if si % 2 == 0 else 175)) * env)))
                col_s = (16, 6, 32, a_s) if si % 3 == 0 else ((182, 84, 255, a_s) if si % 2 == 0 else (238, 212, 255, a_s))
                pygame.draw.lines(bh, col_s, False, pts, 4 if si % 3 == 0 else 2)

            for rx_s, ry_s, dcol, dw in (
                (176, 54, (96, 30, 218, max(0, min(255, int(186 * env)))), 12),
                (142, 42, (186, 78, 255, max(0, min(255, int(224 * env)))), 8),
                (112, 32, (248, 224, 255, max(0, min(255, int(242 * env)))), 4),
            ):
                rw = max(10, int(rx_s * 2 * scale))
                rh = max(8, int(ry_s * 2 * scale))
                pygame.draw.arc(bh, dcol, (bc - rw // 2, bc - rh // 2, rw, rh), 0.0, math.pi, dw)

            core_r = max(10, int(58 * scale))
            lens_r = int(core_r * 1.38)
            pygame.draw.circle(bh, (176, 86, 255, max(0, min(255, int(196 * env)))), (bc, bc), lens_r, max(4, int(9 * scale)))
            pygame.draw.circle(bh, (246, 232, 255, max(0, min(255, int(236 * env)))), (bc, bc), int(core_r * 1.18), max(2, int(4 * scale)))

            pygame.draw.circle(bh, (218, 146, 255, max(0, min(255, int(242 * env)))), (bc, bc), core_r + 6)
            pygame.draw.circle(bh, (255, 250, 255, max(0, min(255, int(252 * env)))), (bc, bc), core_r + 2)
            pygame.draw.circle(bh, (4, 1, 10, max(0, min(255, int(255 * env)))), (bc, bc), core_r)

            for rx_s, ry_s, dcol, dw in (
                (176, 54, (118, 42, 238, max(0, min(255, int(206 * env)))), 12),
                (142, 42, (206, 94, 255, max(0, min(255, int(238 * env)))), 8),
                (112, 32, (255, 240, 255, max(0, min(255, int(252 * env)))), 4),
            ):
                rw = max(10, int(rx_s * 2 * scale))
                rh = max(8, int(ry_s * 2 * scale))
                pygame.draw.arc(bh, dcol, (bc - rw // 2, bc - rh // 2, rw, rh), math.pi, math.tau, dw)

            rng_bh = random.Random(int(anim_time * 16.0) * 613 + 31)
            for bi in range(4):
                la = rng_bh.uniform(0.0, math.tau)
                lpts = []
                for k in range(6):
                    rr = (core_r + 8.0) + k * (34.0 * scale)
                    aa = la + rng_bh.uniform(-0.18, 0.18)
                    lpts.append((bc + math.cos(aa) * rr, bc + math.sin(aa) * rr))
                pygame.draw.lines(bh, (16, 6, 32, max(0, min(255, int(218 * env)))), False, lpts, 5)
                pygame.draw.lines(bh, (204, 106, 255, max(0, min(255, int(238 * env)))), False, lpts, 2)
                pygame.draw.lines(bh, (255, 248, 255, max(0, min(255, int(230 * env)))), False, lpts, 1)

            surface.blit(bh, (int(vx - bc), int(vy - bc)))

        if self.implosion_flash > 0.0:
            fl = self.implosion_flash / 0.42
            fl_s = _next_fs_rgba()
            fl_s.fill((196, 126, 255, max(0, min(255, int(124 * fl)))))
            surface.blit(fl_s, (0, 0))

        # Live 5.0s Black Moon Singularity Countdown Bar cleanly below Boss HP bar & Banner!
        if self.vacuum_start_t <= t_act <= self.vacuum_end_t:
            rem = max(0.0, self.vacuum_end_t - t_act)
            ratio = rem / max(0.01, self.vacuum_duration)
            bw_bar = 286
            bx_bar = SCREEN_WIDTH // 2 - bw_bar // 2
            by_bar = 262 if t_act < 1.50 else 182
            pygame.draw.rect(surface, (10, 4, 22), (bx_bar - 3, by_bar - 3, bw_bar + 6, 16), border_radius=7)
            pygame.draw.rect(surface, (168, 72, 255), (bx_bar, by_bar, max(2, int(bw_bar * ratio)), 10), border_radius=5)
            pygame.draw.rect(surface, (236, 198, 255), (bx_bar - 3, by_bar - 3, bw_bar + 6, 16), 2, border_radius=7)
            t_lbl = render_outlined_text(
                f"BLACK HOLE  {rem:.1f}s / 5.0s  •  DEVOURED: {self.devoured_count}",
                get_font(12, bold=True),
                (232, 198, 255),
                outline_width=1,
            )
            surface.blit(t_lbl, t_lbl.get_rect(center=(SCREEN_WIDTH // 2, by_bar + 23)))

    def draw_foreground(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        yb = self.yami_bird
        gx = int((float(yb.x) if getattr(yb, "alive", False) else self.origin_x) - cam_x)
        gy = int(float(yb.y) if getattr(yb, "alive", False) else self.origin_y)
        env = self._envelope()
        t_act = max(0.0, self.elapsed - self.select_total)
        aura_env = min(1.0, self.elapsed / 0.22) if self.elapsed < self.select_total else env

        # 0. Swirling Aura Ring around hovering Yami (Twin Dark-Light Eclipse in Devil Union, Obsidian-Violet in Normal!)
        if -160 <= gx <= SCREEN_WIDTH + 160 and aura_env > 0.02:
            ar = int(60 + math.sin(anim_time * 12.5) * 8)
            aura = pygame.Surface((ar * 2 + 16, ar * 2 + 16), pygame.SRCALPHA)
            ac = ar + 8
            if self.is_devil_union:
                pygame.draw.circle(aura, (12, 4, 24, int(116 * aura_env)), (ac, ac), ar)
                pygame.draw.arc(aura, (196, 78, 255, int(218 * aura_env)), (ac - ar, ac - ar, ar * 2, ar * 2), anim_time * 3.0, anim_time * 3.0 + math.pi, 4)
                pygame.draw.arc(aura, (255, 224, 96, int(228 * aura_env)), (ac - ar, ac - ar, ar * 2, ar * 2), anim_time * 3.0 + math.pi, anim_time * 3.0 + math.tau, 4)
                pygame.draw.circle(aura, (255, 248, 218, int(196 * aura_env)), (ac, ac), int(ar * 0.72), 2)
            else:
                acol = (188, 72, 255) if self.skill_key == "dimension_slash_equinox" else (142, 96, 255)
                pygame.draw.circle(aura, (16, 6, 30, int(110 * aura_env)), (ac, ac), ar)
                pygame.draw.circle(aura, (*acol, int(165 * aura_env)), (ac, ac), ar, 4)
                pygame.draw.circle(aura, (238, 212, 255, int(190 * aura_env)), (ac, ac), int(ar * 0.72), 2)
            surface.blit(aura, (gx - ac, gy - ac))

        # 0b. Overhead 2-Card Picker!
        self._draw_overhead_card_picker(surface, cam_x, anim_time)
        if self.elapsed < self.select_total:
            return

        # 1. SKILL-SPECIFIC FOREGROUND SPECIAL EFFECTS!
        if self.skill_key == "dimension_slash_equinox":
            self._draw_equinox_effects(surface, cam_x, anim_time, t_act)
        elif self.skill_key == "final_equinox":
            self._draw_final_equinox_effects(surface, cam_x, anim_time, t_act)
        elif self.skill_key == "death_thrust":
            self._draw_death_thrust_effects(surface, cam_x, anim_time, t_act)
        elif self.skill_key == "black_moon":
            self._draw_black_hole(surface, cam_x, anim_time, t_act)

        # 2. DRAMATIC ANIME CUT-IN BANNER (cleanly below Boss/Mini-Boss HP bar at bar_y=178!) + SLEEK LETTERBOX BARS!
        lb_h = int(20 * env)
        if lb_h >= 2:
            lb_s = _next_fs_rgba()
            pygame.draw.rect(lb_s, (8, 3, 18, max(0, min(255, int(208 * env)))), (0, 0, SCREEN_WIDTH, lb_h))
            pygame.draw.rect(lb_s, (8, 3, 18, max(0, min(255, int(208 * env)))), (0, SCREEN_HEIGHT - lb_h, SCREEN_WIDTH, lb_h))
            if self.is_devil_union:
                pygame.draw.line(lb_s, (255, 224, 96, max(0, min(255, int(236 * env)))), (0, lb_h), (SCREEN_WIDTH // 2, lb_h), 2)
                pygame.draw.line(lb_s, (198, 82, 255, max(0, min(255, int(236 * env)))), (SCREEN_WIDTH // 2, lb_h), (SCREEN_WIDTH, lb_h), 2)
                pygame.draw.line(lb_s, (198, 82, 255, max(0, min(255, int(236 * env)))), (0, SCREEN_HEIGHT - lb_h), (SCREEN_WIDTH // 2, SCREEN_HEIGHT - lb_h), 2)
                pygame.draw.line(lb_s, (255, 224, 96, max(0, min(255, int(236 * env)))), (SCREEN_WIDTH // 2, SCREEN_HEIGHT - lb_h), (SCREEN_WIDTH, SCREEN_HEIGHT - lb_h), 2)
            else:
                accent_lb = (198, 82, 255) if self.skill_key == "dimension_slash_equinox" else (152, 110, 255)
                pygame.draw.line(lb_s, (*accent_lb, max(0, min(255, int(230 * env)))), (0, lb_h), (SCREEN_WIDTH, lb_h), 2)
                pygame.draw.line(lb_s, (*accent_lb, max(0, min(255, int(230 * env)))), (0, SCREEN_HEIGHT - lb_h), (SCREEN_WIDTH, SCREEN_HEIGHT - lb_h), 2)
            surface.blit(lb_s, (0, 0))

        banner_dur = 1.54
        if t_act < banner_dur:
            bt = t_act
            fade_start = banner_dur - 0.34
            b_alpha = min(1.0, bt / 0.14) if bt < 0.14 else (1.0 if bt < fade_start else max(0.0, (banner_dur - bt) / 0.34))
            bar_h = 74
            bar_y = 178
            bar = pygame.Surface((SCREEN_WIDTH, bar_h), pygame.SRCALPHA)
            bar.fill((12, 4, 24, max(0, min(255, int(234 * b_alpha)))))
            if self.is_devil_union:
                accent = (255, 224, 96) if self.skill_key == "final_equinox" else (206, 98, 255)
                pygame.draw.line(bar, (198, 82, 255, max(0, min(255, int(248 * b_alpha)))), (0, 2), (SCREEN_WIDTH // 2, 2), 3)
                pygame.draw.line(bar, (255, 224, 96, max(0, min(255, int(248 * b_alpha)))), (SCREEN_WIDTH // 2, 2), (SCREEN_WIDTH, 2), 3)
                pygame.draw.line(bar, (255, 224, 96, max(0, min(255, int(248 * b_alpha)))), (0, bar_h - 3), (SCREEN_WIDTH // 2, bar_h - 3), 3)
                pygame.draw.line(bar, (198, 82, 255, max(0, min(255, int(248 * b_alpha)))), (SCREEN_WIDTH // 2, bar_h - 3), (SCREEN_WIDTH, bar_h - 3), 3)
            else:
                accent = (198, 82, 255) if self.skill_key == "dimension_slash_equinox" else (152, 110, 255)
                pygame.draw.line(bar, (*accent, max(0, min(255, int(248 * b_alpha)))), (0, 2), (SCREEN_WIDTH, 2), 3)
                pygame.draw.line(bar, (*accent, max(0, min(255, int(248 * b_alpha)))), (0, bar_h - 3), (SCREEN_WIDTH, bar_h - 3), 3)
            for li in range(10):
                ly = 8 + li * 6
                lx0 = int((anim_time * 920 + li * 173) % SCREEN_WIDTH)
                l_c = ((255, 224, 96) if li % 2 == 0 else (198, 82, 255)) if self.is_devil_union else accent
                pygame.draw.line(bar, (*l_c, max(0, min(255, int(68 * b_alpha)))), (lx0, ly), (lx0 + 160, ly), 2)
            surface.blit(bar, (0, bar_y))

            hdr_title = "DARK-LIGHT MAGIC  •  ADRAMELECH" if self.is_devil_union else "DARK MAGIC"
            title = render_outlined_text(hdr_title, get_font(26 if self.is_devil_union else 28, bold=True), GOLD if self.is_devil_union else WHITE, outline_color=(24, 6, 44), outline_width=3)
            sub_map = {
                "dimension_slash_equinox": "DIMENSION SLASH: EQUINOX  —  DARK-CLOAKED REALITY REND!",
                "black_moon": "MANA ZONE: BLACK MOON  —  ECLIPSE & 5.0s BLACK HOLE SINGULARITY!",
                "final_equinox": "DIMENSION SLASH: FINAL EQUINOX  —  2 GIGANTIC CONTINUOUS LIGHT & DARK SLASHES!",
                "death_thrust": "DARK-LIGHT DEATH THRUST  —  SUPREME DOUBLE-BLOWOUT SWORD CANNON!",
            }
            sub_t = render_outlined_text(sub_map.get(self.skill_key, ""), get_font(15 if self.is_devil_union else 16, bold=True), WHITE if self.is_devil_union else accent, outline_color=(14, 6, 24), outline_width=2)
            title.set_alpha(int(255 * b_alpha))
            sub_t.set_alpha(int(255 * b_alpha))
            surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, bar_y + 24)))
            surface.blit(sub_t, sub_t.get_rect(center=(SCREEN_WIDTH // 2, bar_y + 54)))

            for side in (-1, 1):
                fx = SCREEN_WIDTH // 2 + side * (365 if self.is_devil_union else 340)
                fy = bar_y + 36
                if self.skill_key == "final_equinox":
                    pygame.draw.line(surface, (255, 224, 96), (fx - 20, fy + 15), (fx + 20, fy - 15), 5)
                    pygame.draw.line(surface, (196, 78, 255), (fx - 20, fy - 15), (fx + 20, fy + 15), 5)
                    pygame.draw.circle(surface, WHITE, (fx, fy), 5)
                elif self.skill_key == "death_thrust":
                    pygame.draw.line(surface, (196, 78, 255), (fx - 22, fy), (fx + 22, fy), 7)
                    pygame.draw.line(surface, (255, 224, 96), (fx - 22, fy), (fx + 22, fy), 3)
                    pygame.draw.circle(surface, WHITE, (fx + 14 * side, fy), 5)
                elif self.skill_key == "dimension_slash_equinox":
                    pygame.draw.line(surface, accent, (fx - 20, fy + 14), (fx + 20, fy - 14), 5)
                    pygame.draw.line(surface, WHITE, (fx - 18, fy + 12), (fx + 18, fy - 12), 2)
                else:
                    pygame.draw.circle(surface, (186, 128, 255), (fx, fy), 14)
                    pygame.draw.circle(surface, (10, 6, 22), (fx, fy), 11)
                    pygame.draw.circle(surface, WHITE, (fx, fy), 13, 1)


class YunoWindMagicEffect:
    """Cinematic WIND MAGIC & SPIRIT DIVE controller for LIMITED COLLAB — Cosmic Bird X Black Clover: Yuno Grinberryall!
    - Normal Yuno (is_spirit_dive=False):
        * swift_white_bow: Casts a big white wind bow & launches a massive white wind arrow straight toward the pigs!
    - Spirit Dive Yuno (is_spirit_dive=True — activated by clicking Yuno on the slingshot!): 4-Card Random Selection:
        1. spirit_of_euros: Casts an emerald Spirit Wind Bow firing 3 consecutive massive green wind arrows!
        2. spirit_of_zypher: Forges a long gleaming green Spirit Greatsword & slashes through the enemy formation!
        3. spirit_of_boreas: Conjures a massive green Spirit Battle-Axe & chops straight down through the castle!
        4. spirit_storm: Absorbs surrounding mana & fires a massive high-powered spiraling beam of emerald wind!
    """

    SPIRIT_ORDER: tuple[str, str, str, str] = (
        "spirit_of_euros",
        "spirit_of_zypher",
        "spirit_of_boreas",
        "spirit_storm",
    )

    def __init__(
        self,
        yuno_bird: object,
        skill_key: str,
        origin_x: float,
        origin_y: float,
        game: object,
        is_spirit_dive: bool = False,
    ) -> None:
        self.yuno_bird = yuno_bird
        self.skill_key = skill_key
        self.is_spirit_dive = bool(is_spirit_dive)
        self.origin_x = max(240.0, min(WORLD_WIDTH - 240.0, float(origin_x)))
        # Keep Yuno cleanly below top HUD so the 4 floating Spirit Dive cards never clip!
        self.origin_y = max(326.0, min(GROUND_Y - 125.0, float(origin_y)))
        self.elapsed = 0.0
        self.alive = True

        # Overhead 4-Card Roulette ONLY for Spirit Dive Yuno! Normal Yuno fires Swift White Bow directly!
        if self.is_spirit_dive:
            self.select_spin_dur = 1.00
            self.select_lock_dur = 0.44
            self.select_total = self.select_spin_dur + self.select_lock_dur
            self.target_card_idx = self.SPIRIT_ORDER.index(skill_key) if skill_key in self.SPIRIT_ORDER else 0
            total_steps = 15
            start_idx = (self.target_card_idx - (total_steps - 1)) % 4
            self.picker_sequence = [(start_idx + i) % 4 for i in range(total_steps)]
            self.picker_step_idx = 0
            self.picker_active_idx = self.picker_sequence[0]
            self.picker_locked = False
        else:
            self.select_spin_dur = 0.0
            self.select_lock_dur = 0.0
            self.select_total = 0.0
            self.target_card_idx = 0
            self.picker_sequence = [0]
            self.picker_step_idx = 0
            self.picker_active_idx = 0
            self.picker_locked = True

        self.magic_burst_fired = False

        durations = {
            "swift_white_bow": 1.88,
            "spirit_of_euros": 2.68,
            "spirit_of_zypher": 2.28,
            "spirit_of_boreas": 2.34,
            "spirit_storm": 2.58,
        }
        self.act_duration = durations.get(skill_key, 2.20)
        self.duration = self.select_total + self.act_duration

        # Castle geometry & pig centroid
        live_pigs = [p for p in game.pigs if p.alive]  # type: ignore[attr-defined]
        live_blocks = [b for b in game.blocks if b.alive]  # type: ignore[attr-defined]
        all_xs = [float(b.body.position.x) for b in live_blocks] + [float(p.body.position.x) for p in live_pigs]
        all_ys = [float(b.body.position.y) for b in live_blocks] + [float(p.body.position.y) for p in live_pigs]
        self.castle_min_x = min(all_xs) if all_xs else max(1100.0, self.origin_x + 260.0)
        self.castle_max_x = max(all_xs) if all_xs else min(WORLD_WIDTH - 120.0, self.origin_x + 900.0)
        self.castle_cx = (self.castle_min_x + self.castle_max_x) * 0.5
        self.castle_top_y = min(all_ys) if all_ys else GROUND_Y - 260.0
        if live_pigs:
            pig_xs = [float(p.body.position.x) for p in live_pigs]
            pig_ys = [float(p.body.position.y) for p in live_pigs]
            self.pig_cx = sum(pig_xs) / len(pig_xs)
            self.pig_cy = (min(pig_ys) + max(pig_ys)) * 0.5
        else:
            self.pig_cx = self.castle_cx
            self.pig_cy = GROUND_Y - 190.0

        self.dir = 1.0 if self.pig_cx >= self.origin_x - 80.0 else -1.0
        self.bow_x = max(140.0, min(WORLD_WIDTH - 140.0, self.origin_x + self.dir * 72.0))
        self.bow_y = max(210.0, min(GROUND_Y - 140.0, self.origin_y))

        # Pre-generate wind motes / mana absorption particles
        rng = random.Random(int(self.origin_x * 17 + self.origin_y * 31) + 888)
        self.wind_motes: list[tuple[float, float, float, float]] = [
            (rng.uniform(0.0, SCREEN_WIDTH), rng.uniform(30.0, GROUND_Y - 20.0), rng.uniform(1.6, 4.2), rng.uniform(0.0, math.tau))
            for _ in range(62)
        ]
        # Mana orbs converging into Yuno for Spirit Storm: (start_ang, start_dist, speed_mult, col_idx)
        self.mana_orbs: list[tuple[float, float, float, int]] = [
            (rng.uniform(0.0, math.tau), rng.uniform(180.0, 560.0), rng.uniform(0.75, 1.35), i % 3)
            for i in range(64)
        ]

        # 1. Bow & Arrow Projectiles state (used by Swift White Bow [1 big arrow] & Spirit of Euros [3 massive arrows]!)
        # Each arrow dict: x, y, ang, spd, trail, hit_blocks, hit_pigs, alive, massive, pierce_left
        self.arrows: list[dict] = []
        self.bow_shots_fired = 0
        self.bow_aim_angle = self._aim_angle_to(self.pig_cx, self.pig_cy)
        self.white_bow_sfx_played = False
        # Muzzle 4-leaf wind bursts: [x, y, ang, age, max_age]
        self.bow_muzzle_flashes: list[list[float]] = []

        # 2. Spirit of Zypher (Long Green Spirit Sword — 3 sweeping greatsword slashes + wind-step afterimages!)
        self.zypher_anchor_x = max(250.0, min(WORLD_WIDTH - 250.0, self.castle_min_x - 145.0 if self.dir > 0 else self.castle_max_x + 145.0))
        self.zypher_anchor_y = max(245.0, min(GROUND_Y - 150.0, self.pig_cy))
        self.zypher_slashes_done = 0
        # Traveling emerald sword waves: [x, y, ang, half_h, elapsed, max_life, dir]
        self.sword_waves: list[list[float]] = []
        # Glowing emerald wind-step afterimages: [x, y, age, max_age]
        self.zypher_afterimages: list[list[float]] = []
        # Impact cross-slash flashes right on struck blocks/pigs: [x, y, ang, age, max_age]
        self.zypher_hit_flashes: list[list[float]] = []

        # 3. Spirit of Boreas (Massive Green Spirit Halberd-Axe — overhead hoist & colossal vertical chop!)
        self.boreas_x = self.castle_cx
        self.boreas_y = max(268.0, min(GROUND_Y - 220.0, self.castle_top_y + 38.0))
        self.boreas_chop_sfx_played = False
        self.boreas_impacted = False
        self.boreas_chop_flash = 0.0
        self.boreas_tornado_timer = 0.0

        # 4. Spirit Storm (Mana Absorption -> Massive High-Powered Spiraling Wind Beam!)
        self.storm_charge_sfx_played = False
        self.storm_beam_fired = False
        self.storm_beam_tick = 0.0
        self.storm_angle = self._aim_angle_to(self.pig_cx, self.pig_cy)
        self.storm_end_x = WORLD_WIDTH + 120.0 if self.dir > 0 else -120.0

    def _aim_angle_to(self, tx: float, ty: float) -> float:
        dx = tx - self.bow_x
        if abs(dx) < 160.0:
            dx = self.dir * 600.0
        dy = ty - self.bow_y
        raw = math.atan2(dy, dx)
        if self.dir > 0.0:
            return max(-0.52, min(0.52, raw))
        rel = ((raw - math.pi + math.pi) % math.tau) - math.pi
        return math.pi + max(-0.52, min(0.52, rel))

    def _pick_live_pig_aim(self, game: object, shot_idx: int) -> float:
        live_pigs = [p for p in game.pigs if p.alive]  # type: ignore[attr-defined]
        if not live_pigs:
            return self._aim_angle_to(self.castle_cx, self.pig_cy + (shot_idx - 1) * 48.0)
        # Spread 3 consecutive Euros shots cleanly across front, mid, and top/rear pigs!
        ordered = sorted(live_pigs, key=lambda p: (float(p.body.position.x), float(p.body.position.y)))
        pick_i = int((shot_idx / 3.0) * len(ordered)) % len(ordered)
        tgt = ordered[pick_i]
        return self._aim_angle_to(float(tgt.body.position.x), float(tgt.body.position.y))

    def camera_focus_x(self) -> float:
        if self.elapsed < self.select_total:
            return self.origin_x
        t_act = self.elapsed - self.select_total
        if self.skill_key == "swift_white_bow":
            # Frame BOTH Normal Yuno + sculpted Swan-Wing White Bow & the castle ahead cleanly!
            if t_act < 0.56:
                return self.origin_x + self.dir * 265.0
            active_arrs = [a for a in self.arrows if a["alive"]]
            if active_arrs:
                lead_x = active_arrs[0]["x"]
                mid_f = self.origin_x + self.dir * 320.0
                if self.dir > 0:
                    return max(mid_f, min(self.castle_cx, (mid_f + lead_x) * 0.5))
                return min(mid_f, max(self.castle_cx, (mid_f + lead_x) * 0.5))
            return self.castle_cx
        if self.skill_key == "spirit_of_euros":
            # Keep Spirit Dive Yuno + colossal Spirit Bow of Euros cleanly visible across all 3 consecutive arrows!
            if t_act < 1.44:
                # Place Yuno/Bow around ~260px inside left/right edge while showing incoming castle & all 3 arrows!
                span_target = (self.origin_x + self.castle_cx) * 0.52
                max_shift = 370.0
                if self.dir > 0:
                    return min(self.origin_x + max_shift, max(self.origin_x + 210.0, span_target))
                return max(self.origin_x - max_shift, min(self.origin_x - 210.0, span_target))
            active_arrs = [a for a in self.arrows if a["alive"]]
            if active_arrs:
                lead_x = max(a["x"] for a in active_arrs) if self.dir > 0 else min(a["x"] for a in active_arrs)
                return max(self.origin_x, min(self.castle_max_x, lead_x)) if self.dir > 0 else min(self.origin_x, max(self.castle_min_x, lead_x))
            return self.castle_cx
        if self.skill_key == "spirit_of_zypher":
            # Frame BOTH Spirit Dive Yuno (with full 238px Zephyr Greatsword!) AND the fortress cleanly on-screen!
            p = min(1.0, t_act / 0.32)
            ease = 1.0 - (1.0 - p) ** 2
            ideal = (self.zypher_anchor_x + self.castle_cx) * 0.50
            if self.dir > 0:
                ideal = min(self.zypher_anchor_x + 350.0, max(self.zypher_anchor_x + 160.0, ideal))
            else:
                ideal = max(self.zypher_anchor_x - 350.0, min(self.zypher_anchor_x - 160.0, ideal))
            return self.origin_x + (ideal - self.origin_x) * ease
        if self.skill_key == "spirit_of_boreas":
            p = min(1.0, t_act / 0.34)
            return self.origin_x + (self.boreas_x - self.origin_x) * (1.0 - (1.0 - p) ** 2)
        # Spirit Storm: frame Yuno absorbing mana, then keep Yuno + roaring Magic Circle muzzle + entire spiraling beam framed!
        if t_act < 0.86:
            return self.origin_x + self.dir * 185.0
        p = min(1.0, (t_act - 0.86) / 0.72)
        beam_focus = self.origin_x + self.dir * (365.0 + 60.0 * p)
        if self.dir > 0:
            return min(beam_focus, max(self.origin_x + 310.0, self.castle_cx - 120.0))
        return max(beam_focus, min(self.origin_x - 310.0, self.castle_cx + 120.0))

    def _move_yuno_to(self, tx: float, ty: float, dt: float, rate: float = 10.0) -> None:
        yb = self.yuno_bird
        if getattr(yb, "alive", False) and getattr(yb, "body", None) is not None:
            cur_x = float(yb.body.position.x)
            cur_y = float(yb.body.position.y)
            nx = cur_x + (tx - cur_x) * min(1.0, dt * rate)
            ny = cur_y + (ty - cur_y) * min(1.0, dt * rate)
            yb.body.position = (nx, ny)
            yb.body.velocity = (0.0, 0.0)
            yb.body.angular_velocity = 0.0
            yb.body.angle = 0.0
            yb.x, yb.y = nx, ny

    def _spawn_arrow(self, angle: float, massive: bool, game: object) -> None:
        self.arrows.append({
            "x": self.bow_x,
            "y": self.bow_y,
            "ang": angle,
            "spd": 2520.0 if massive else 2220.0,
            "trail": [(self.bow_x, self.bow_y)],
            "hit_blocks": set(),
            "hit_pigs": set(),
            "alive": True,
            "massive": massive,
            "pierce_left": 18 if massive else 7,
        })
        self.bow_muzzle_flashes.append([self.bow_x, self.bow_y, angle, 0.0, 0.34 if massive else 0.28])
        sfx = "yuno_euros_shot" if massive else "yuno_white_bow"
        game.sounds.play(sfx, volume=0.98, cooldown=0.04)  # type: ignore[attr-defined]
        ring_col = (68, 248, 156) if massive else (232, 255, 246)
        game.particles.spawn_ring(self.bow_x, self.bow_y, 185.0 if massive else 135.0, ring_col, duration=0.30, width=8, fill_alpha=76)  # type: ignore[attr-defined]
        game.particles.add_shake(16.0 if massive else 10.5)  # type: ignore[attr-defined]

    def _update_arrows(self, dt: float, game: object) -> None:
        for arr in self.arrows:
            if not arr["alive"]:
                continue
            prev_x, prev_y = arr["x"], arr["y"]
            ang = arr["ang"]
            spd = arr["spd"]
            arr["x"] += math.cos(ang) * spd * dt
            arr["y"] += math.sin(ang) * spd * dt
            arr["trail"].append((arr["x"], arr["y"]))
            if len(arr["trail"]) > 22:
                arr["trail"].pop(0)

            massive = bool(arr["massive"])
            hit_r_blk = 76.0 if massive else 52.0
            hit_r_pig = 82.0 if massive else 58.0

            # Segment-point sweep against blocks & pigs so high-speed arrows NEVER tunnel!
            sx, sy = prev_x, prev_y
            ex, ey = arr["x"], arr["y"]
            sdx, sdy = ex - sx, ey - sy
            slen_sq = max(1.0, sdx * sdx + sdy * sdy)

            for blk in list(game.blocks):  # type: ignore[attr-defined]
                if not blk.alive or id(blk) in arr["hit_blocks"]:
                    continue
                bx, by = float(blk.body.position.x), float(blk.body.position.y)
                proj = max(0.0, min(1.0, ((bx - sx) * sdx + (by - sy) * sdy) / slen_sq))
                cx_p, cy_p = sx + sdx * proj, sy + sdy * proj
                if math.hypot(bx - cx_p, by - cy_p) <= hit_r_blk + max(blk.width, blk.height) * 0.35:
                    arr["hit_blocks"].add(id(blk))
                    eff_mult = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                    dmg = max(210.0, (blk.max_hp * (1.20 if massive else 0.92)) / eff_mult)
                    if blk.take_damage(dmg):
                        game._destroy_block(blk)  # type: ignore[attr-defined]
                    else:
                        blk.body.activate()
                        blk.body.velocity = (math.cos(ang) * 340.0, math.sin(ang) * 260.0 - 90.0)
                    game.particles.spawn_yuno_wind_burst(bx, by, radius=28.0 if massive else 20.0, emerald=massive)  # type: ignore[attr-defined]
                    arr["pierce_left"] -= 1

            for pig in list(game.pigs):  # type: ignore[attr-defined]
                if not pig.alive or id(pig) in arr["hit_pigs"]:
                    continue
                px, py = float(pig.body.position.x), float(pig.body.position.y)
                proj = max(0.0, min(1.0, ((px - sx) * sdx + (py - sy) * sdy) / slen_sq))
                cx_p, cy_p = sx + sdx * proj, sy + sdy * proj
                if math.hypot(px - cx_p, py - cy_p) <= hit_r_pig + pig.radius:
                    arr["hit_pigs"].add(id(pig))
                    pig.panic = True
                    dmg = max(165.0, pig.max_hp * (1.35 if massive else 1.10))
                    if pig.take_damage(dmg):
                        game._destroy_pig(pig)  # type: ignore[attr-defined]
                    game.particles.spawn_yuno_wind_burst(px, py, radius=pig.radius * 1.5, emerald=massive)  # type: ignore[attr-defined]

            out_of_bounds = (
                arr["x"] < -120.0
                or arr["x"] > WORLD_WIDTH + 120.0
                or arr["y"] > GROUND_Y - 8.0
                or arr["y"] < -240.0
                or arr["pierce_left"] <= 0
            )
            if out_of_bounds:
                arr["alive"] = False
                # Wind-vortex detonation shockwave at final impact point!
                ix = max(40.0, min(WORLD_WIDTH - 40.0, arr["x"]))
                iy = min(GROUND_Y - 12.0, arr["y"])
                blast_r = 185.0 if massive else 140.0
                game.particles.spawn_ring(ix, iy, blast_r, (68, 248, 156) if massive else (228, 255, 244), duration=0.38, width=8, fill_alpha=72)  # type: ignore[attr-defined]
                game.particles.spawn_yuno_wind_burst(ix, iy, radius=38.0 if massive else 26.0, emerald=massive)  # type: ignore[attr-defined]
                game.particles.add_shake(15.0 if massive else 10.0)  # type: ignore[attr-defined]
                for blk in list(game.blocks):  # type: ignore[attr-defined]
                    if not blk.alive:
                        continue
                    bx, by = float(blk.body.position.x), float(blk.body.position.y)
                    if math.hypot(bx - ix, by - iy) <= blast_r:
                        eff_mult = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                        if blk.take_damage(max(140.0, (blk.max_hp * (0.75 if massive else 0.55)) / eff_mult)):
                            game._destroy_block(blk)  # type: ignore[attr-defined]
                for pig in list(game.pigs):  # type: ignore[attr-defined]
                    if not pig.alive:
                        continue
                    px, py = float(pig.body.position.x), float(pig.body.position.y)
                    if math.hypot(px - ix, py - iy) <= blast_r:
                        if pig.take_damage(max(110.0, pig.max_hp * (0.85 if massive else 0.65))):
                            game._destroy_pig(pig)  # type: ignore[attr-defined]

    def update(self, dt: float, game: object) -> None:
        if not self.alive:
            return
        self.elapsed += dt

        if self.bow_muzzle_flashes:
            self.bow_muzzle_flashes = [
                [fx, fy, fa, ag + dt, ma]
                for fx, fy, fa, ag, ma in self.bow_muzzle_flashes
                if ag + dt < ma
            ]
        if self.sword_waves:
            kept = []
            for sw in self.sword_waves:
                sw[0] += sw[6] * 1520.0 * dt
                sw[4] += dt
                if sw[4] < sw[5]:
                    kept.append(sw)
            self.sword_waves = kept
        if self.zypher_afterimages:
            self.zypher_afterimages = [
                [ax, ay, ag + dt, ma]
                for ax, ay, ag, ma in self.zypher_afterimages
                if ag + dt < ma
            ]
        if self.zypher_hit_flashes:
            self.zypher_hit_flashes = [
                [hx, hy, ha, ag + dt, ma]
                for hx, hy, ha, ag, ma in self.zypher_hit_flashes
                if ag + dt < ma
            ]
        if self.boreas_chop_flash > 0.0:
            self.boreas_chop_flash = max(0.0, self.boreas_chop_flash - dt)
        if self.boreas_tornado_timer > 0.0:
            self.boreas_tornado_timer = max(0.0, self.boreas_tornado_timer - dt)

        # PHASE 0: Overhead 4-Card Spirit Dive Roulette (ONLY when Spirit Dived!)
        if self.is_spirit_dive:
            if self.elapsed < self.select_spin_dur:
                self._move_yuno_to(self.origin_x, self.origin_y + math.sin(self.elapsed * 5.2) * 4.5, dt)
                u = min(1.0, self.elapsed / max(0.01, self.select_spin_dur))
                eased_u = 1.0 - (1.0 - u) ** 2.15
                new_step = min(len(self.picker_sequence) - 1, int(eased_u * (len(self.picker_sequence) - 1)))
                if new_step != self.picker_step_idx:
                    self.picker_step_idx = new_step
                    self.picker_active_idx = self.picker_sequence[new_step]
                    game.sounds.play("ui_click", volume=0.72, cooldown=0.025)  # type: ignore[attr-defined]
                return

            if not self.picker_locked:
                self.picker_locked = True
                self.picker_step_idx = len(self.picker_sequence) - 1
                self.picker_active_idx = self.target_card_idx
                cy_card = self.origin_y - 110.0
                game.sounds.play("star_ping", volume=0.95, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.origin_x, cy_card, 148.0, WHITE, duration=0.34, width=8, fill_alpha=105)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.origin_x, cy_card, 224.0, (68, 248, 156), duration=0.42, width=8, fill_alpha=80)  # type: ignore[attr-defined]
                game.particles.spawn_feathers(self.origin_x, cy_card, (82, 252, 168), count=14)  # type: ignore[attr-defined]
                game.particles.add_shake(10.5)  # type: ignore[attr-defined]

            if self.elapsed < self.select_total:
                self._move_yuno_to(self.origin_x, self.origin_y + math.sin(self.elapsed * 5.2) * 4.5, dt)
                return

        # PHASE 1+: Execute Selected Yuno Wind Magic / Spirit Dive Skill!
        t_act = self.elapsed - self.select_total
        if not self.magic_burst_fired:
            self.magic_burst_fired = True
            accent = (72, 248, 158) if self.is_spirit_dive else (228, 255, 246)
            game.particles.spawn_ring(self.origin_x, self.origin_y, 240.0, WHITE, duration=0.34, width=9, fill_alpha=88)  # type: ignore[attr-defined]
            game.particles.spawn_ring(self.origin_x, self.origin_y, 340.0, accent, duration=0.42, width=9, fill_alpha=76)  # type: ignore[attr-defined]
            game.particles.add_shake(14.0 if self.is_spirit_dive else 9.0)  # type: ignore[attr-defined]

        # ------------------------------------------------------------------
        # NORMAL YUNO: SWIFT WHITE BOW (Big White Bow + 1 Big Arrow toward Pig!)
        # ------------------------------------------------------------------
        if self.skill_key == "swift_white_bow":
            self._move_yuno_to(self.origin_x, self.origin_y + math.sin(self.elapsed * 5.0) * 4.0, dt)
            if t_act < 0.50:
                self.bow_aim_angle = self._pick_live_pig_aim(game, 1)
                if not self.white_bow_sfx_played:
                    self.white_bow_sfx_played = True
                    game.sounds.play("ui_click", volume=0.55, cooldown=0.0)  # type: ignore[attr-defined]
            elif self.bow_shots_fired < 1:
                self.bow_shots_fired = 1
                self.bow_aim_angle = self._pick_live_pig_aim(game, 1)
                self._spawn_arrow(self.bow_aim_angle, massive=False, game=game)
                game.particles.spawn_text(self.bow_x, self.bow_y - 68.0, "SWIFT WHITE BOW!", (228, 255, 244), size=26, duration=1.15)  # type: ignore[attr-defined]
            self._update_arrows(dt, game)

        # ------------------------------------------------------------------
        # SPIRIT DIVE #1: SPIRIT OF EUROS (Green Wind Bow + 3 Consecutive Massive Arrows!)
        # ------------------------------------------------------------------
        elif self.skill_key == "spirit_of_euros":
            self._move_yuno_to(self.origin_x, self.origin_y + math.sin(self.elapsed * 6.0) * 4.5, dt)
            shot_times = (0.44, 0.80, 1.16)
            if self.bow_shots_fired < 3:
                self.bow_aim_angle = self._pick_live_pig_aim(game, self.bow_shots_fired)
                if t_act >= shot_times[self.bow_shots_fired]:
                    ang = self._pick_live_pig_aim(game, self.bow_shots_fired)
                    self.bow_aim_angle = ang
                    self._spawn_arrow(ang, massive=True, game=game)
                    if self.bow_shots_fired == 0:
                        game.particles.spawn_text(self.bow_x, self.bow_y - 76.0, "SPIRIT OF EUROS!", (108, 255, 178), size=29, duration=1.25)  # type: ignore[attr-defined]
                    self.bow_shots_fired += 1
            self._update_arrows(dt, game)

        # ------------------------------------------------------------------
        # SPIRIT DIVE #2: SPIRIT OF ZYPHER (Long Green Spirit Sword Slashing the Enemy!)
        # ------------------------------------------------------------------
        elif self.skill_key == "spirit_of_zypher":
            # Wind-step dynamically between 3 graceful flanking heights for the 3 greatsword cleaves!
            step_offs = ((-12.0, -34.0), (26.0, 26.0), (54.0, -8.0))
            st_i = min(2, self.zypher_slashes_done)
            tgt_zx = self.zypher_anchor_x + self.dir * step_offs[st_i][0]
            tgt_zy = max(210.0, min(GROUND_Y - 135.0, self.zypher_anchor_y + step_offs[st_i][1]))
            yb_cur_x = float(getattr(self.yuno_bird, "x", self.origin_x))
            yb_cur_y = float(getattr(self.yuno_bird, "y", self.origin_y))
            if math.hypot(tgt_zx - yb_cur_x, tgt_zy - yb_cur_y) > 22.0 and random.random() < 0.55:
                self.zypher_afterimages.append([yb_cur_x, yb_cur_y, 0.0, 0.26])
            self._move_yuno_to(tgt_zx, tgt_zy + math.sin(self.elapsed * 7.5) * 5.0, dt, rate=13.5)
            slash_times = (0.42, 0.84, 1.26)
            if self.zypher_slashes_done < 3 and t_act >= slash_times[self.zypher_slashes_done]:
                s_idx = self.zypher_slashes_done
                self.zypher_slashes_done += 1
                self.zypher_afterimages.append([yb_cur_x, yb_cur_y, 0.0, 0.34])
                game.sounds.play("yuno_zypher_slash", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.add_shake(18.0 if s_idx < 2 else 24.0)  # type: ignore[attr-defined]
                if s_idx == 0:
                    game.particles.spawn_text(self.castle_cx, self.zypher_anchor_y - 115.0, "SPIRIT OF ZYPHER!", (108, 255, 178), size=29, duration=1.25)  # type: ignore[attr-defined]
                # Spawn giant traveling emerald greatsword crescent wave slashing straight through enemy castle!
                wave_ang = (-0.28, 0.24, 0.0)[s_idx]
                self.sword_waves.append([
                    yb_cur_x + self.dir * 82.0,
                    yb_cur_y + (-30.0, 22.0, -4.0)[s_idx],
                    wave_ang,
                    205.0 if s_idx == 2 else 160.0,
                    0.0,
                    0.54,
                    self.dir,
                ])
                # Deal devastating emerald greatsword cleave damage across the enemy castle!
                dmg_ratio_b = 0.56 if s_idx == 2 else 0.42
                dmg_ratio_p = 0.62 if s_idx == 2 else 0.48
                flash_cnt = 0
                for blk in list(game.blocks):  # type: ignore[attr-defined]
                    if not blk.alive:
                        continue
                    bx, by = float(blk.body.position.x), float(blk.body.position.y)
                    eff_mult = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                    if blk.take_damage(max(135.0, (blk.max_hp * dmg_ratio_b) / eff_mult)):
                        game._destroy_block(blk)  # type: ignore[attr-defined]
                        game.particles.spawn_yuno_wind_burst(bx, by, radius=24.0, emerald=True)  # type: ignore[attr-defined]
                        if flash_cnt < 9:
                            self.zypher_hit_flashes.append([bx, by, wave_ang + random.uniform(-0.35, 0.35), 0.0, 0.32])
                            flash_cnt += 1
                    elif random.random() < 0.25:
                        blk.body.activate()
                        blk.body.velocity = (self.dir * random.uniform(110.0, 240.0), random.uniform(-160.0, -40.0))
                        game.particles.spawn_yuno_wind_burst(bx, by, radius=16.0, emerald=True)  # type: ignore[attr-defined]
                for pig in list(game.pigs):  # type: ignore[attr-defined]
                    if not pig.alive:
                        continue
                    px, py = float(pig.body.position.x), float(pig.body.position.y)
                    pig.panic = True
                    if pig.take_damage(max(85.0, pig.max_hp * dmg_ratio_p)):
                        game._destroy_pig(pig)  # type: ignore[attr-defined]
                        game.particles.spawn_yuno_wind_burst(px, py, radius=pig.radius * 1.45, emerald=True)  # type: ignore[attr-defined]
                        self.zypher_hit_flashes.append([px, py, wave_ang + 0.55, 0.0, 0.36])
                    elif random.random() < 0.40:
                        game.particles.spawn_yuno_wind_burst(px, py, radius=pig.radius * 0.9, emerald=True)  # type: ignore[attr-defined]
                        self.zypher_hit_flashes.append([px, py, wave_ang - 0.45, 0.0, 0.30])

        # ------------------------------------------------------------------
        # SPIRIT DIVE #3: SPIRIT OF BOREAS (Massive Green Spirit Axe Overhead Chop!)
        # ------------------------------------------------------------------
        elif self.skill_key == "spirit_of_boreas":
            if t_act < 0.62:
                self._move_yuno_to(self.boreas_x - self.dir * 72.0, self.boreas_y, dt, rate=10.5)
            else:
                self._move_yuno_to(self.boreas_x - self.dir * 58.0, self.boreas_y + 34.0, dt, rate=12.0)

            if t_act >= 0.80 and not self.boreas_impacted:
                self.boreas_impacted = True
                self.boreas_chop_flash = 0.46
                self.boreas_tornado_timer = 1.32
                game.sounds.play("yuno_boreas_chop", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.add_shake(28.0)  # type: ignore[attr-defined]
                cx_i = self.boreas_x
                cy_i = GROUND_Y - 120.0
                game.particles.spawn_ring(cx_i, GROUND_Y - 18.0, 420.0, (68, 248, 156), duration=0.52, width=12, fill_alpha=88)  # type: ignore[attr-defined]
                game.particles.spawn_ring(cx_i, cy_i, 290.0, WHITE, duration=0.36, width=9, fill_alpha=115)  # type: ignore[attr-defined]
                game.particles.spawn_text(cx_i, self.boreas_y - 78.0, "SPIRIT OF BOREAS!", (112, 255, 182), size=30, duration=1.35)  # type: ignore[attr-defined]
                # Titanic emerald Spirit Axe vertical cleave + ground-splitting cyclone shockwave!
                for blk in list(game.blocks):  # type: ignore[attr-defined]
                    if not blk.alive:
                        continue
                    bx, by = float(blk.body.position.x), float(blk.body.position.y)
                    dx_c = abs(bx - cx_i)
                    eff_mult = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                    ratio = 1.35 if dx_c < 230.0 else (0.95 if dx_c < 440.0 else 0.58)
                    if blk.take_damage(max(220.0, (blk.max_hp * ratio) / eff_mult)):
                        game._destroy_block(blk)  # type: ignore[attr-defined]
                        if random.random() < 0.45:
                            game.particles.spawn_yuno_wind_burst(bx, by, radius=26.0, emerald=True)  # type: ignore[attr-defined]
                    else:
                        blk.body.activate()
                        push = 1.0 if bx >= cx_i else -1.0
                        blk.body.velocity = (push * random.uniform(220.0, 420.0), random.uniform(-280.0, -90.0))
                for pig in list(game.pigs):  # type: ignore[attr-defined]
                    if not pig.alive:
                        continue
                    px, py = float(pig.body.position.x), float(pig.body.position.y)
                    dx_c = abs(px - cx_i)
                    pig.panic = True
                    ratio = 1.35 if dx_c < 250.0 else (1.00 if dx_c < 460.0 else 0.68)
                    if pig.take_damage(max(150.0, pig.max_hp * ratio)):
                        game._destroy_pig(pig)  # type: ignore[attr-defined]
                        game.particles.spawn_yuno_wind_burst(px, py, radius=pig.radius * 1.5, emerald=True)  # type: ignore[attr-defined]

        # ------------------------------------------------------------------
        # SPIRIT DIVE #4: SPIRIT STORM (Absorb Mana -> Massive Spiraling Beam of Wind!)
        # ------------------------------------------------------------------
        elif self.skill_key == "spirit_storm":
            self._move_yuno_to(self.origin_x, self.origin_y + math.sin(self.elapsed * 6.5) * 4.0, dt)
            if t_act < 0.86:
                if not self.storm_charge_sfx_played:
                    self.storm_charge_sfx_played = True
                    game.sounds.play("yuno_storm_charge", volume=0.98, cooldown=0.0)  # type: ignore[attr-defined]
                self.storm_angle = self._aim_angle_to(self.pig_cx, self.pig_cy)
                if random.random() < 0.55:
                    ang_m = random.uniform(0.0, math.tau)
                    r_m = random.uniform(90.0, 220.0)
                    game.particles.spawn_feathers(
                        self.origin_x + math.cos(ang_m) * r_m,
                        self.origin_y + math.sin(ang_m) * r_m,
                        random.choice([(68, 248, 156), (176, 255, 214), GOLD]),
                        count=1,
                    )
            elif t_act <= 2.12:
                if not self.storm_beam_fired:
                    self.storm_beam_fired = True
                    game.sounds.play("yuno_storm_beam", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                    game.particles.add_shake(24.0)  # type: ignore[attr-defined]
                    game.particles.spawn_ring(self.origin_x, self.origin_y, 260.0, (68, 248, 156), duration=0.40, width=10, fill_alpha=95)  # type: ignore[attr-defined]
                    game.particles.spawn_ring(self.origin_x, self.origin_y, 165.0, WHITE, duration=0.28, width=7, fill_alpha=125)  # type: ignore[attr-defined]
                    game.particles.spawn_text(self.origin_x + self.dir * 80.0, self.origin_y - 82.0, "SPIRIT STORM!", (116, 255, 188), size=32, duration=1.35)  # type: ignore[attr-defined]

                game.particles.add_shake(9.5)  # type: ignore[attr-defined]
                self.storm_beam_tick += dt
                if self.storm_beam_tick >= 0.08:
                    self.storm_beam_tick -= 0.08
                    ca, sa = math.cos(self.storm_angle), math.sin(self.storm_angle)
                    ox, oy = self.origin_x, self.origin_y
                    # Massive spiraling hurricane wind beam shreds everything in wide corridor!
                    for blk in list(game.blocks):  # type: ignore[attr-defined]
                        if not blk.alive:
                            continue
                        bx, by = float(blk.body.position.x), float(blk.body.position.y)
                        along = (bx - ox) * ca + (by - oy) * sa
                        if along < -40.0:
                            continue
                        perp = abs(-(bx - ox) * sa + (by - oy) * ca)
                        if perp <= 210.0:
                            eff_mult = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                            dmg = max(95.0, (blk.max_hp * (0.36 if perp < 125.0 else 0.22)) / eff_mult)
                            if blk.take_damage(dmg):
                                game._destroy_block(blk)  # type: ignore[attr-defined]
                                if random.random() < 0.35:
                                    game.particles.spawn_yuno_wind_burst(bx, by, radius=24.0, emerald=True)  # type: ignore[attr-defined]
                            else:
                                blk.body.activate()
                                blk.body.velocity = (ca * 320.0, sa * 240.0 - 75.0)
                    for pig in list(game.pigs):  # type: ignore[attr-defined]
                        if not pig.alive:
                            continue
                        px, py = float(pig.body.position.x), float(pig.body.position.y)
                        along = (px - ox) * ca + (py - oy) * sa
                        if along < -40.0:
                            continue
                        perp = abs(-(px - ox) * sa + (py - oy) * ca)
                        if perp <= 230.0:
                            pig.panic = True
                            dmg = max(65.0, pig.max_hp * (0.42 if perp < 140.0 else 0.26))
                            if pig.take_damage(dmg):
                                game._destroy_pig(pig)  # type: ignore[attr-defined]
                                game.particles.spawn_yuno_wind_burst(px, py, radius=pig.radius * 1.4, emerald=True)  # type: ignore[attr-defined]

        if self.elapsed >= self.duration:
            self.alive = False

    def _envelope(self) -> float:
        if self.elapsed < self.select_total:
            return 0.0
        t_act = self.elapsed - self.select_total
        if t_act < 0.22:
            return t_act / 0.22
        rem = self.duration - self.elapsed
        if rem < 0.36:
            return max(0.0, rem / 0.36)
        return 1.0

    def draw_backdrop(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        if self.elapsed < self.select_total:
            sel_env = min(1.0, self.elapsed / 0.22)
            veil = _next_fs_rgba()
            veil.fill((6, 26, 22, int(112 * sel_env)))
            surface.blit(veil, (0, 0))
            return

        env = self._envelope()
        if env <= 0.01:
            return

        sky = _next_fs_rgba()
        if self.is_spirit_dive:
            # Radiant Emerald Spirit Dive Wind Sanctuary sky tint + rushing emerald wind streaks!
            sky.fill((6, 30, 24, int(162 * env)))
            for mx, my, sr, ph in self.wind_motes:
                rx = (mx + anim_time * (210.0 if self.dir > 0 else -210.0)) % SCREEN_WIDTH
                ry = my + math.sin(anim_time * 4.5 + ph) * 14.0
                a = max(0, min(255, int(195 * env * (0.55 + 0.45 * math.sin(anim_time * 5.0 + ph)))))
                col = (98, 255, 178, a) if (int(ph * 10) % 3 != 0) else (244, 224, 118, a)
                pygame.draw.line(sky, col, (int(rx), int(ry)), (int(rx + self.dir * (18 + sr * 5)), int(ry)), max(1, int(sr * 0.6)))
        else:
            # Crisp light gale sky shimmer for Normal Yuno's Swift White Bow!
            sky.fill((12, 34, 42, int(92 * env)))
            for mx, my, sr, ph in self.wind_motes[:36]:
                rx = (mx + anim_time * 170.0) % SCREEN_WIDTH
                a = max(0, min(255, int(155 * env)))
                pygame.draw.line(sky, (226, 255, 244, a), (int(rx), int(my)), (int(rx + 22), int(my)), 1)
        surface.blit(sky, (0, 0))

    def _draw_four_leaf_magic_circle(
        self,
        surface: pygame.Surface,
        cx: float,
        cy: float,
        radius: float,
        rot: float,
        alpha: float = 1.0,
        emerald: bool = True,
        tilt_ang: float | None = None,
        foreshorten: float = 1.0,
    ) -> None:
        """Draw an authentic Black Clover spinning Four-Leaf Clover Wind Magic Circle (flat OR 3D-tilted!)."""
        a_f = max(0.0, min(1.0, float(alpha)))
        if a_f <= 0.03 or radius < 12.0:
            return
        if cx < -radius - 60 or cx > SCREEN_WIDTH + radius + 60:
            return

        pad = int(radius * 1.28) + 12
        sz = pad * 2
        ms = pygame.Surface((sz, sz), pygame.SRCALPHA)
        mc = float(pad)

        t_ca = math.cos(tilt_ang) if tilt_ang is not None else 1.0
        t_sa = math.sin(tilt_ang) if tilt_ang is not None else 0.0
        fs = max(0.18, min(1.0, float(foreshorten)))

        def proj(lx: float, ly: float) -> tuple[float, float]:
            px = lx * fs
            py = ly
            return (mc + px * t_ca - py * t_sa, mc + px * t_sa + py * t_ca)

        outer_c = (48, 242, 148) if emerald else (196, 255, 244)
        mid_c = (156, 255, 206) if emerald else WHITE
        gold_c = (246, 218, 92) if emerald else (164, 244, 224)

        # Soft concentric rune rings (36-point smooth projected circles)
        for r_fac, col, al, w in (
            (1.08, outer_c, int(46 * a_f), 8),
            (1.00, outer_c, int(218 * a_f), 3),
            (0.86, gold_c, int(192 * a_f), 2),
            (0.62, mid_c, int(156 * a_f), 2),
        ):
            ring_pts = [proj(math.cos(k * math.tau / 36.0) * radius * r_fac, math.sin(k * math.tau / 36.0) * radius * r_fac) for k in range(36)]
            pygame.draw.polygon(ms, (*col, max(0, min(255, al))), ring_pts, w)

        # 16 rotating Wind-Rune ticks between outer and inner rings
        for k in range(16):
            ang = rot + k * (math.tau / 16.0)
            p1 = proj(math.cos(ang) * radius * 0.86, math.sin(ang) * radius * 0.86)
            p2 = proj(math.cos(ang) * radius * 1.00, math.sin(ang) * radius * 1.00)
            pygame.draw.line(ms, (*mid_c, max(0, min(255, int(205 * a_f)))), p1, p2, 2 if k % 2 == 0 else 1)

        # Inscribed twin rotated sacred squares (8-point mystic geometry!)
        for sq_off, sq_col in ((0.0, outer_c), (math.pi * 0.25, gold_c)):
            sq_pts = [proj(math.cos(rot + sq_off + k * math.pi * 0.5) * radius * 0.84, math.sin(rot + sq_off + k * math.pi * 0.5) * radius * 0.84) for k in range(4)]
            pygame.draw.polygon(ms, (*sq_col, max(0, min(255, int(165 * a_f)))), sq_pts, 2)

        # Glowing central Four-Leaf Clover Emblem!
        cl_sz = radius * 0.44
        for k in range(4):
            ang = rot * 0.65 + k * (math.pi * 0.5) + math.pi * 0.25
            ca, sa = math.cos(ang), math.sin(ang)
            px_v, py_v = -sa, ca
            lcx, lcy = ca * (cl_sz * 0.56), sa * (cl_sz * 0.56)
            leaf = [
                proj(ca * (cl_sz * 0.08), sa * (cl_sz * 0.08)),
                proj(lcx - ca * (cl_sz * 0.14) + px_v * (cl_sz * 0.42), lcy - sa * (cl_sz * 0.14) + py_v * (cl_sz * 0.42)),
                proj(lcx + ca * (cl_sz * 0.46) + px_v * (cl_sz * 0.26), lcy + sa * (cl_sz * 0.46) + py_v * (cl_sz * 0.26)),
                proj(lcx + ca * (cl_sz * 0.28), lcy + sa * (cl_sz * 0.28)),
                proj(lcx + ca * (cl_sz * 0.46) - px_v * (cl_sz * 0.26), lcy + sa * (cl_sz * 0.46) - py_v * (cl_sz * 0.26)),
                proj(lcx - ca * (cl_sz * 0.14) - px_v * (cl_sz * 0.42), lcy - sa * (cl_sz * 0.14) - py_v * (cl_sz * 0.42)),
            ]
            pygame.draw.polygon(ms, (*outer_c, max(0, min(255, int(142 * a_f)))), leaf)
            pygame.draw.polygon(ms, (*WHITE, max(0, min(255, int(218 * a_f)))), leaf, 2)

        # Central bright sparkle
        pygame.draw.circle(ms, (*WHITE, max(0, min(255, int(210 * a_f)))), (int(mc), int(mc)), max(3, int(radius * 0.08)))
        surface.blit(ms, (int(cx - pad), int(cy - pad)))

    def _draw_single_yuno_card(
        self,
        surface: pygame.Surface,
        cx: float,
        cy: float,
        card_idx: int,
        scale: float,
        highlighted: bool,
        locked_winner: bool,
        alpha: int,
        anim_time: float,
    ) -> None:
        if alpha <= 6:
            return
        w = int(round(90 * scale))
        h = int(round(118 * scale))
        pad = 26

        specs = [
            ((78, 248, 158), (10, 38, 28), "SPIRIT OF", "EUROS", "4-LEAF"),
            ((112, 255, 198), (10, 42, 36), "SPIRIT OF", "ZYPHER", "4-LEAF"),
            ((64, 232, 134), (12, 40, 22), "SPIRIT OF", "BOREAS", "4-LEAF"),
            ((242, 218, 96), (14, 38, 30), "SPIRIT", "STORM", "SPIRIT DIVE"),
        ]
        accent, bg_col, line1, line2, rarity = specs[card_idx]
        card_s, mx, my, ex, ey = _draw_ornate_skill_card_shell(
            w, h, pad, accent, bg_col, highlighted, locked_winner, anim_time,
            card_seed=card_idx + 31, emblem_y_frac=0.39, rarity_label="" if locked_winner else rarity,
            show_pointer=(highlighted and not locked_winner),
        )
        er = max(13, int(20 * scale))
        if card_idx == 0:
            # EUROS: Sculpted Winged Emerald Spirit Bow + 3 razor emerald arrows!
            bpts = [(ex - int(er * 0.48) + int((1.0 - (u * u)) * er * 0.56), ey + int(u * er * 1.02)) for u in (-1.0, -0.5, 0.0, 0.5, 1.0)]
            pygame.draw.lines(card_s, (78, 252, 162), False, bpts, 4)
            pygame.draw.lines(card_s, WHITE, False, bpts[1:-1], 1)
            for oy in (-6, 0, 6):
                pygame.draw.line(card_s, (164, 255, 212), (ex - er + 4, ey + oy), (ex + er, ey + oy), 2)
                pygame.draw.polygon(card_s, WHITE, [(ex + er + 4, ey + oy), (ex + er - 3, ey + oy - 3), (ex + er - 3, ey + oy + 3)])
        elif card_idx == 1:
            # ZYPHER: Long Emerald Broadsword with winged gold crossguard & wind spiral!
            pygame.draw.line(card_s, (36, 224, 134), (ex - er + 3, ey + er - 3), (ex + er, ey - er), 7)
            pygame.draw.line(card_s, WHITE, (ex - er + 5, ey + er - 5), (ex + er, ey - er), 2)
            # Winged gold crossguard
            pygame.draw.line(card_s, GOLD, (ex - int(er * 0.72), ey + int(er * 0.08)), (ex - int(er * 0.06), ey + int(er * 0.74)), 4)
            pygame.draw.arc(card_s, (186, 255, 224), (ex - er // 2, ey - er // 2, er, er), 0.2, 2.8, 2)
        elif card_idx == 2:
            # BOREAS: Curved Bearded Emerald Halberd-Axe!
            pygame.draw.line(card_s, GOLD, (ex - 2, ey - er), (ex - 2, ey + er), 3)
            blade_pts = [
                (ex, ey - int(er * 0.45)),
                (ex + int(er * 0.65), ey - int(er * 0.88)),
                (ex + er + 2, ey - int(er * 0.25)),
                (ex + int(er * 0.92), ey + int(er * 0.48)),
                (ex + int(er * 0.38), ey + int(er * 0.68)),
                (ex, ey + int(er * 0.16)),
            ]
            pygame.draw.polygon(card_s, (56, 242, 146), blade_pts)
            pygame.draw.polygon(card_s, WHITE, blade_pts, 1)
            # Back counter-beak fluke
            pygame.draw.polygon(card_s, (82, 252, 166), [(ex - 3, ey - 5), (ex - int(er * 0.72), ey - 2), (ex - 3, ey + 4)])
        else:
            # SPIRIT STORM: Spiraling emerald-gold hurricane vortex cannon!
            pygame.draw.ellipse(card_s, (72, 248, 158, 185), (ex - er, ey - int(er * 0.48), er * 2, int(er * 0.96)), 3)
            pygame.draw.ellipse(card_s, (246, 222, 92, 200), (ex - int(er * 0.65), ey - int(er * 0.34), int(er * 1.3), int(er * 0.68)), 2)
            pygame.draw.line(card_s, WHITE, (ex - er, ey), (ex + er, ey), 4)
            pygame.draw.circle(card_s, GOLD, (ex - int(er * 0.58), ey), 6)
            pygame.draw.circle(card_s, WHITE, (ex - int(er * 0.58), ey), 3)

        f1 = get_font(max(8, int(round(10 * scale))), bold=True)
        f2 = get_font(max(9, int(round(11 * scale))), bold=True)
        t1 = render_outlined_text(line1, f1, WHITE if (highlighted or locked_winner) else (206, 236, 220), outline_color=(10, 26, 20), outline_width=1)
        t2 = render_outlined_text(line2, f2, accent if not locked_winner else GOLD, outline_color=(10, 26, 20), outline_width=1)
        card_s.blit(t1, t1.get_rect(center=(mx, pad + int(h * 0.72))))
        card_s.blit(t2, t2.get_rect(center=(mx, pad + int(h * 0.88))))

        if alpha < 255:
            card_s.set_alpha(max(0, min(255, alpha)))
        surface.blit(card_s, card_s.get_rect(center=(int(cx), int(cy))))

    def _draw_overhead_4card_picker(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.is_spirit_dive or self.elapsed >= self.select_total + 0.16:
            return
        gx = self.origin_x - cam_x
        gy = self.origin_y
        if gx < -320 or gx > SCREEN_WIDTH + 320:
            return

        intro = min(1.0, self.elapsed / 0.18)
        intro_ease = 1.0 - (1.0 - intro) ** 3
        locked = self.elapsed >= self.select_spin_dur
        lock_t = max(0.0, (self.elapsed - self.select_spin_dur) / max(0.01, self.select_lock_dur)) if locked else 0.0
        post_fade = max(0.0, 1.0 - max(0.0, self.elapsed - self.select_total) / 0.16)

        spacing = 94.0 * intro_ease
        base_y = gy - 112.0 * intro_ease - 14.0

        # Spinning 4-Leaf Magic Circle radiating behind Yuno during the 4-Card Roulette!
        self._draw_four_leaf_magic_circle(surface, gx, gy, 72.0 * intro_ease, anim_time * 2.2, alpha=0.72 * post_fade, emerald=True)

        # Glowing emerald-gold wind tethers rising from Spirit Dive Yuno's head to all 4 cards (direct draw!)
        for i in range(4):
            off = i - 1.5
            cx = gx + off * spacing
            cy = base_y + abs(off) * 7.0
            if locked and i != self.target_card_idx:
                continue
            is_act = i == self.picker_active_idx
            l_col = (int(118 * post_fade), int(255 * post_fade), int(188 * post_fade)) if is_act else (int(56 * post_fade), int(178 * post_fade), int(122 * post_fade))
            pygame.draw.line(surface, l_col, (int(gx), int(gy - 24)), (int(cx), int(cy + 42)), 4 if is_act else 2)
            if is_act:
                pygame.draw.line(surface, (int(242 * post_fade), int(255 * post_fade), int(248 * post_fade)), (int(gx), int(gy - 24)), (int(cx), int(cy + 42)), 1)

        # Header pill above all 4 Spirit Dive cards!
        hdr_a = int(255 * intro_ease * post_fade)
        if hdr_a > 12:
            pill_w, pill_h = 348, 26
            pill = pygame.Surface((pill_w, pill_h), pygame.SRCALPHA)
            pygame.draw.rect(pill, (10, 32, 24, int(238 * (hdr_a / 255.0))), (0, 0, pill_w, pill_h), border_radius=9)
            pygame.draw.rect(pill, (96, 255, 174, hdr_a), (0, 0, pill_w, pill_h), 2, border_radius=9)
            names_map = {
                "spirit_of_euros": "SPIRIT DIVE: SPIRIT OF EUROS!",
                "spirit_of_zypher": "SPIRIT DIVE: SPIRIT OF ZYPHER!",
                "spirit_of_boreas": "SPIRIT DIVE: SPIRIT OF BOREAS!",
                "spirit_storm": "SPIRIT DIVE: SPIRIT STORM!",
            }
            lbl_txt = "LIMITED COLLAB  •  COSMIC BIRD X BLACK CLOVER" if not locked else names_map.get(self.skill_key, "SPIRIT DIVE!")
            lbl_c = GOLD if locked else (132, 255, 192)
            lt = render_outlined_text(lbl_txt, get_font(12, bold=True), lbl_c, outline_color=(8, 22, 16), outline_width=1)
            pill.blit(lt, lt.get_rect(center=(pill_w // 2, pill_h // 2)))
            surface.blit(pill, pill.get_rect(center=(int(gx), int(base_y - 78))))

        order = [i for i in range(4) if i != self.picker_active_idx] + [self.picker_active_idx]
        for i in order:
            is_active = i == self.picker_active_idx
            is_winner_locked = locked and (i == self.target_card_idx)
            off = i - 1.5
            cx = gx + off * spacing
            cy = base_y + abs(off) * 7.0
            if locked:
                if is_winner_locked:
                    move_e = min(1.0, lock_t / 0.45)
                    move_e = 1.0 - (1.0 - move_e) ** 3
                    cx = cx + (gx - cx) * move_e
                    cy = cy + ((gy - 114.0) - cy) * move_e
                    scale = 1.12 + 0.16 * math.sin(min(1.0, lock_t) * math.pi * 0.8)
                    alpha = int(255 * post_fade)
                else:
                    scale = max(0.55, 0.86 - lock_t * 0.25)
                    alpha = int(max(0.0, 1.0 - lock_t * 2.4) * 185 * post_fade)
            else:
                bob = math.sin(anim_time * 8.0 + i * 1.4) * 3.0
                cy += (-10.0 if is_active else 2.0) + bob
                scale = (1.10 if is_active else 0.88) * intro_ease
                alpha = int((255 if is_active else 190) * intro_ease)
            self._draw_single_yuno_card(surface, cx, cy, i, scale, is_active, is_winner_locked, alpha, anim_time)

        if not locked and intro_ease > 0.7:
            a_off = self.picker_active_idx - 1.5
            px = int(gx + a_off * spacing)
            py = int(base_y - 62)
            pygame.draw.polygon(surface, GOLD, [(px - 7, py - 8), (px + 7, py - 8), (px, py + 2)])
            pygame.draw.polygon(surface, WHITE, [(px - 7, py - 8), (px + 7, py - 8), (px, py + 2)], 1)

    def _draw_wind_bow_and_arrows(self, surface: pygame.Surface, cam_x: float, anim_time: float, t_act: float, emerald: bool) -> None:
        bsx = self.bow_x - cam_x
        bsy = self.bow_y
        ca, sa = math.cos(self.bow_aim_angle), math.sin(self.bow_aim_angle)
        px_v, py_v = -sa, ca

        # 1. SCULPTED SWAN-WING WHITE WIND BOW (Normal) OR COLOSSAL SPIRIT OF EUROS BOW (Spirit Dive!)
        bow_vis = (t_act < 1.08) if not emerald else (t_act < 1.72)
        if bow_vis and -260 <= bsx <= SCREEN_WIDTH + 260:
            fade_out = 1.0 if ((not emerald and t_act < 0.78) or (emerald and t_act < 1.40)) else max(0.0, 1.0 - (t_act - (1.40 if emerald else 0.78)) / 0.30)
            scale = 1.32 if emerald else 1.12
            if not emerald:
                pull = min(1.0, t_act / 0.48) if self.bow_shots_fired == 0 else max(0.0, 1.0 - (t_act - 0.50) / 0.22)
            else:
                shot_times = (0.44, 0.80, 1.16)
                if self.bow_shots_fired < 3:
                    t0 = 0.0 if self.bow_shots_fired == 0 else shot_times[self.bow_shots_fired - 1]
                    t1 = shot_times[self.bow_shots_fired]
                    pull = min(1.0, max(0.0, (t_act - t0) / max(0.05, t1 - t0)))
                else:
                    pull = max(0.0, 1.0 - (t_act - 1.16) / 0.24)

            # 3D-Foreshortened Spinning Four-Leaf Clover Magic Circle floating right around the bow riser!
            mc_r = (118.0 if emerald else 86.0) * (0.94 + pull * 0.14)
            self._draw_four_leaf_magic_circle(
                surface,
                bsx + ca * (22.0 * scale),
                bsy + sa * (22.0 * scale),
                mc_r,
                anim_time * (2.6 if emerald else 2.0),
                alpha=0.88 * fade_out,
                emerald=emerald,
                tilt_ang=self.bow_aim_angle,
                foreshorten=0.38,
            )

            # Sculpted multi-layered feathered wing-bow surface (SRCALPHA for luminous translucent wind aura!)
            bw_s = _next_fs_rgba()
            bow_pts = []
            outer_wing_u, outer_wing_l = [], []
            for k in range(25):
                u = (k / 24.0) * 2.0 - 1.0
                # Graceful recurve arch curving forward then sweeping elegantly back at the winged tips!
                fwd = ((1.0 - u * u) * 62.0 - (u ** 4) * 34.0 + math.cos(u * math.pi * 1.5) * 8.0) * scale
                lat = u * 108.0 * scale
                pt = (bsx + ca * fwd + px_v * lat, bsy + sa * fwd + py_v * lat)
                bow_pts.append(pt)
                if u < -0.10:
                    outer_wing_u.append(pt)
                elif u > 0.10:
                    outer_wing_l.append(pt)

            nock = (bsx - ca * (16.0 + pull * 58.0 * scale), bsy - sa * (16.0 + pull * 58.0 * scale))
            a_f = fade_out
            glow_c = (48, 246, 152, int(86 * a_f)) if emerald else (186, 255, 244, int(92 * a_f))
            outer_c = (20, 152, 84, int(238 * a_f)) if emerald else (142, 226, 214, int(235 * a_f))
            mid_c = (86, 252, 168, int(245 * a_f)) if emerald else (238, 255, 252, int(248 * a_f))
            hi_c = (255, 255, 255, int(250 * a_f))
            gold_c = (246, 214, 82, int(245 * a_f))

            # Glowing taut condensed-wind bowstring + wind-tension halo at the nock!
            str_glow = (108, 255, 184, int(135 * a_f)) if emerald else (218, 255, 248, int(135 * a_f))
            pygame.draw.line(bw_s, str_glow, bow_pts[0], nock, 7)
            pygame.draw.line(bw_s, str_glow, bow_pts[-1], nock, 7)
            pygame.draw.line(bw_s, hi_c, bow_pts[0], nock, 2)
            pygame.draw.line(bw_s, hi_c, bow_pts[-1], nock, 2)

            # Sculpted swept feathered Spirit-Wing crest fins protruding off upper & lower bow limbs!
            for side in (-1.0, 1.0):
                for fi in range(3):
                    u_f = side * (0.34 + fi * 0.24)
                    fwd_f = ((1.0 - u_f * u_f) * 62.0 - (u_f ** 4) * 34.0) * scale
                    lat_f = u_f * 108.0 * scale
                    base_p = (bsx + ca * fwd_f + px_v * lat_f, bsy + sa * fwd_f + py_v * lat_f)
                    tip_p = (
                        base_p[0] - ca * ((28.0 + fi * 12.0) * scale) + px_v * (side * (24.0 + fi * 10.0) * scale),
                        base_p[1] - sa * ((28.0 + fi * 12.0) * scale) + py_v * (side * (24.0 + fi * 10.0) * scale),
                    )
                    back_p = (
                        base_p[0] - ca * (10.0 * scale) + px_v * (side * (16.0 * scale)),
                        base_p[1] - sa * (10.0 * scale) + py_v * (side * (16.0 * scale)),
                    )
                    fin_col = (56, 244, 152, int(175 * a_f)) if emerald else (218, 255, 248, int(185 * a_f))
                    pygame.draw.polygon(bw_s, fin_col, [base_p, tip_p, back_p])
                    pygame.draw.polygon(bw_s, hi_c, [base_p, tip_p, back_p], 1)

            # Soft outer glow + sculpted tapered main bow limbs!
            pygame.draw.lines(bw_s, glow_c, False, bow_pts, int(24 * scale))
            pygame.draw.lines(bw_s, outer_c, False, bow_pts, int(14 * scale))
            pygame.draw.lines(bw_s, mid_c, False, bow_pts[1:-1], int(8 * scale))
            pygame.draw.lines(bw_s, hi_c, False, bow_pts[3:-3], int(3 * scale))

            # Ornate Golden-Emerald Spirit Crown Crest at bow riser!
            grip = bow_pts[len(bow_pts) // 2]
            crest_pts = [
                (grip[0] + ca * (22.0 * scale), grip[1] + sa * (22.0 * scale)),
                (grip[0] + ca * (4.0 * scale) + px_v * (16.0 * scale), grip[1] + sa * (4.0 * scale) + py_v * (16.0 * scale)),
                (grip[0] - ca * (10.0 * scale), grip[1] - sa * (10.0 * scale)),
                (grip[0] + ca * (4.0 * scale) - px_v * (16.0 * scale), grip[1] + sa * (4.0 * scale) - py_v * (16.0 * scale)),
            ]
            pygame.draw.polygon(bw_s, gold_c if emerald else mid_c, crest_pts)
            pygame.draw.polygon(bw_s, hi_c, crest_pts, 2)
            pygame.draw.circle(bw_s, hi_c, (int(grip[0]), int(grip[1])), max(3, int(5 * scale)))

            # Glowing mana charge bloom at pulled nock!
            if pull > 0.15:
                nr = int((10 + pull * 16) * scale)
                pygame.draw.circle(bw_s, (108, 255, 184, int(120 * a_f * pull)) if emerald else (228, 255, 248, int(125 * a_f * pull)), (int(nock[0]), int(nock[1])), nr)
                pygame.draw.circle(bw_s, hi_c, (int(nock[0]), int(nock[1])), max(3, nr // 3))

            surface.blit(bw_s, (0, 0))

            # Draw nocked sculpted arrow while pulling back!
            if pull > 0.10 and ((not emerald and self.bow_shots_fired == 0) or (emerald and self.bow_shots_fired < 3)):
                tip = (nock[0] + ca * (152.0 * scale), nock[1] + sa * (152.0 * scale))
                self._draw_wind_arrow_body(surface, tip[0], tip[1], self.bow_aim_angle, scale=scale * (1.14 if emerald else 0.98), emerald=emerald, anim_time=anim_time)

        # 1b. Muzzle 4-Leaf Wind-Burst Shock Rings when each arrow fires!
        if self.bow_muzzle_flashes:
            mf_s = _next_fs_rgba()
            for fx, fy, fa, ag, ma in self.bow_muzzle_flashes:
                fsx = fx - cam_x
                if -200 <= fsx <= SCREEN_WIDTH + 200:
                    p = ag / max(0.01, ma)
                    rem = max(0.0, 1.0 - p)
                    fca, fsa = math.cos(fa), math.sin(fa)
                    fpx, fpy = -fsa, fca
                    rad_m = 46.0 + p * (115.0 if emerald else 84.0)
                    ring_p = [
                        (
                            fsx + fca * (math.cos(k * math.tau / 28.0) * rad_m * 0.30) + fpx * (math.sin(k * math.tau / 28.0) * rad_m),
                            fy + fsa * (math.cos(k * math.tau / 28.0) * rad_m * 0.30) + fpy * (math.sin(k * math.tau / 28.0) * rad_m),
                        )
                        for k in range(28)
                    ]
                    rc = (88, 255, 174, max(0, min(255, int(235 * rem)))) if emerald else (238, 255, 250, max(0, min(255, int(235 * rem))))
                    pygame.draw.polygon(mf_s, rc, ring_p, max(2, int(6 * rem)))
                    pygame.draw.polygon(mf_s, (255, 255, 255, max(0, min(255, int(245 * rem)))), ring_p, max(1, int(2 * rem)))
            surface.blit(mf_s, (0, 0))

        # 2. ACTIVE FLYING MASSIVE WIND ARROWS + ALPHA-BLENDED TORNADO SLIPSTREAM WAKES!
        for arr in self.arrows:
            if not arr["alive"]:
                continue
            asx = arr["x"] - cam_x
            asy = arr["y"]
            if len(arr["trail"]) >= 2:
                pts = [(tx - cam_x, ty) for tx, ty in arr["trail"]]
                n_p = len(pts)
                tr_s = _next_fs_rgba()
                for i in range(n_p - 1):
                    f = (i + 1) / float(n_p)
                    p0, p1 = pts[i], pts[i + 1]
                    a_o = max(0, min(255, int((152 if emerald else 128) * f)))
                    w_o = max(3, int((28 if emerald else 18) * f))
                    c_o = (44, 238, 144, a_o) if emerald else (178, 252, 240, a_o)
                    pygame.draw.line(tr_s, c_o, p0, p1, w_o)
                    pygame.draw.line(tr_s, (158, 255, 208, min(255, int(a_o * 1.25))) if emerald else (232, 255, 250, min(255, int(a_o * 1.25))), p0, p1, max(2, int(w_o * 0.52)))
                    pygame.draw.line(tr_s, (255, 255, 255, min(255, int(242 * f))), p0, p1, max(1, int(w_o * 0.22)))
                surface.blit(tr_s, (0, 0))
            if -260 <= asx <= SCREEN_WIDTH + 260:
                self._draw_wind_arrow_body(surface, asx, asy, arr["ang"], scale=1.42 if emerald else 1.18, emerald=emerald, anim_time=anim_time)

    def _draw_wind_arrow_body(self, surface: pygame.Surface, tip_x: float, tip_y: float, ang: float, scale: float, emerald: bool, anim_time: float) -> None:
        ca, sa = math.cos(ang), math.sin(ang)
        px_v, py_v = -sa, ca
        shaft_len = 144.0 * scale
        tail = (tip_x - ca * shaft_len, tip_y - sa * shaft_len)
        outer_c = (24, 178, 98) if emerald else (142, 226, 216)
        mid_c = (94, 255, 174) if emerald else (238, 255, 252)
        gold_c = (246, 218, 86) if emerald else (178, 246, 236)

        aw_s = _next_fs_rgba()

        # 1. Soft outer wind-cone slipstream glow enveloping the arrow!
        cone_poly = [
            (tip_x + ca * 14.0 * scale, tip_y + sa * 14.0 * scale),
            (tail[0] + px_v * 32.0 * scale, tail[1] + py_v * 32.0 * scale),
            (tail[0] - ca * 26.0 * scale, tail[1] - sa * 26.0 * scale),
            (tail[0] - px_v * 32.0 * scale, tail[1] - py_v * 32.0 * scale),
        ]
        pygame.draw.polygon(aw_s, (*outer_c, 68), cone_poly)

        # 2. Smooth Alpha-Blended DOUBLE-HELIX Translucent Gale Ribbons spiraling around the shaft!
        for ph_off, r_col, al_h in ((0.0, mid_c, 215), (math.pi, (255, 255, 255) if not emerald else gold_c, 185)):
            h_pts = []
            for k in range(26):
                u = k / 25.0
                dist_b = 14.0 * scale + u * (shaft_len - 12.0 * scale)
                rad_h = (6.0 + u * 16.0) * scale
                wob = math.sin(u * math.tau * 2.4 - anim_time * 30.0 + ph_off) * rad_h
                h_pts.append((tip_x - ca * dist_b + px_v * wob, tip_y - sa * dist_b + py_v * wob))
            pygame.draw.lines(aw_s, (*r_col, al_h), False, h_pts, max(2, int(3.5 * scale)))

        # 3. Three Tilted Translucent Mach Wind Shock Cones slicing through the air!
        for ci, frac in enumerate((0.22, 0.54, 0.84)):
            cx_r = tip_x - ca * (shaft_len * frac)
            cy_r = tip_y - sa * (shaft_len * frac)
            r_cone = (16.0 + ci * 8.0) * scale
            r_pts = [
                (
                    cx_r + ca * (math.cos(k * math.tau / 20.0) * r_cone * 0.28) + px_v * (math.sin(k * math.tau / 20.0) * r_cone),
                    cy_r + sa * (math.cos(k * math.tau / 20.0) * r_cone * 0.28) + py_v * (math.sin(k * math.tau / 20.0) * r_cone),
                )
                for k in range(20)
            ]
            pygame.draw.polygon(aw_s, (*mid_c, max(60, 175 - ci * 35)), r_pts, max(1, int(2.5 * scale)))

        # 4. Luminous Core Arrow Shaft!
        pygame.draw.line(aw_s, (*outer_c, 235), tail, (tip_x, tip_y), max(6, int(12 * scale)))
        pygame.draw.line(aw_s, (*mid_c, 248), tail, (tip_x, tip_y), max(4, int(7 * scale)))
        pygame.draw.line(aw_s, (255, 255, 255, 255), tail, (tip_x, tip_y), max(2, int(3 * scale)))

        # 5. Multi-Faceted Crystalline Barbed Wind Arrowhead!
        tip = (tip_x + ca * 8.0 * scale, tip_y + sa * 8.0 * scale)
        b_out = (tip_x - ca * 54.0 * scale, tip_y - sa * 54.0 * scale)
        n_out = (tip_x - ca * 30.0 * scale, tip_y - sa * 30.0 * scale)
        l_out = (b_out[0] + px_v * 30.0 * scale, b_out[1] + py_v * 30.0 * scale)
        r_out = (b_out[0] - px_v * 30.0 * scale, b_out[1] - py_v * 30.0 * scale)
        pygame.draw.polygon(aw_s, (*outer_c, 242), [tip, l_out, n_out, r_out])
        pygame.draw.polygon(aw_s, (*mid_c, 248), [tip, l_out, n_out, r_out], 2)
        l_in = (b_out[0] + ca * 12.0 * scale + px_v * 15.0 * scale, b_out[1] + sa * 12.0 * scale + py_v * 15.0 * scale)
        r_in = (b_out[0] + ca * 12.0 * scale - px_v * 15.0 * scale, b_out[1] + sa * 12.0 * scale - py_v * 15.0 * scale)
        pygame.draw.polygon(aw_s, (255, 255, 255, 248), [tip, l_in, n_out, r_in])
        pygame.draw.line(aw_s, (*gold_c, 235), n_out, (tip_x - ca * 6.0 * scale, tip_y - sa * 6.0 * scale), max(2, int(2.5 * scale)))

        # 6. Multi-Feather Swept Swan/Spirit Wing Fletching!
        for side in (-1.0, 1.0):
            for fi in range(2):
                off_s = fi * 14.0 * scale
                f_pts = [
                    (tail[0] + ca * (off_s + 4.0 * scale), tail[1] + sa * (off_s + 4.0 * scale)),
                    (tail[0] + ca * (off_s - 20.0 * scale) + px_v * (side * (26.0 - fi * 5.0) * scale), tail[1] + sa * (off_s - 20.0 * scale) + py_v * (side * (26.0 - fi * 5.0) * scale)),
                    (tail[0] + ca * (off_s + 26.0 * scale), tail[1] + sa * (off_s + 26.0 * scale)),
                ]
                pygame.draw.polygon(aw_s, (*mid_c, 215 - fi * 30), f_pts)
                pygame.draw.polygon(aw_s, (255, 255, 255, 235), f_pts, 1)

        surface.blit(aw_s, (0, 0))

    def _draw_zypher_sword(self, surface: pygame.Surface, cam_x: float, anim_time: float, t_act: float) -> None:
        yb = self.yuno_bird
        sx = float(yb.x) - cam_x  # type: ignore[attr-defined]
        sy = float(yb.y)  # type: ignore[attr-defined]

        # 0. Translucent Emerald Wind-Step Afterimage Silhouettes trailing behind Yuno!
        if self.zypher_afterimages:
            af_s = _next_fs_rgba()
            for ax, ay, ag, ma in self.zypher_afterimages:
                asx = ax - cam_x
                if -120 <= asx <= SCREEN_WIDTH + 120:
                    rem = max(0.0, 1.0 - ag / max(0.01, ma))
                    pygame.draw.circle(af_s, (62, 248, 156, max(0, min(255, int(92 * rem)))), (int(asx), int(ay)), 26)
                    pygame.draw.circle(af_s, (186, 255, 224, max(0, min(255, int(135 * rem)))), (int(asx), int(ay)), 19, 2)
                    # Swept wind-wing silhouette ghost
                    w_g = [(asx - 8, ay), (asx - 42, ay - 26), (asx - 32, ay + 12)]
                    pygame.draw.polygon(af_s, (78, 252, 168, max(0, min(255, int(115 * rem)))), w_g)
            surface.blit(af_s, (0, 0))

        # Subtle spinning 4-Leaf Magic Circle pulsing behind Spirit Dive Yuno while wielding Zephyr!
        self._draw_four_leaf_magic_circle(surface, sx, sy, 76.0, anim_time * 2.8, alpha=0.68, emerald=True)

        # Compute dynamic swing angle across the 3 dramatic greatsword slashes!
        slash_times = (0.42, 0.84, 1.26)
        ang = -1.68 if self.dir > 0 else (math.pi + 1.68)
        swing_prog = 0.0
        swing_dir = 1.0
        for idx, st_t in enumerate(slash_times):
            if st_t <= t_act < st_t + 0.36:
                swing_prog = min(1.0, (t_act - st_t) / 0.22)
                e = 1.0 - (1.0 - swing_prog) ** 3
                if idx % 2 == 0:
                    a0, a1 = (-2.18, 1.48) if self.dir > 0 else (math.pi + 2.18, math.pi - 1.48)
                else:
                    a0, a1 = (1.58, -2.08) if self.dir > 0 else (math.pi - 1.58, math.pi + 2.08)
                ang = a0 + (a1 - a0) * e
                swing_dir = 1.0 if a1 > a0 else -1.0
                break
            elif t_act >= st_t + 0.36:
                ang = (1.48 if idx % 2 == 0 else -2.08) if self.dir > 0 else (math.pi - 1.48 if idx % 2 == 0 else math.pi + 2.08)

        hx = sx + self.dir * 26.0
        hy = sy + 4.0
        ca, sa = math.cos(ang), math.sin(ang)
        px_v, py_v = -sa, ca
        blade_len = 238.0

        # 1. MULTI-LAYER ALPHA-BLENDED RAZOR-TAPERED CRESCENT SWING TRAIL!
        if 0.02 < swing_prog < 0.99:
            arc_s = pygame.Surface((560, 560), pygame.SRCALPHA)
            ac = 280
            a_back = ang - swing_dir * 1.62
            for rad_o, thick_m, col_a in (
                (252.0, 96.0, (24, 214, 122, 74)),
                (244.0, 68.0, (68, 250, 162, 138)),
                (240.0, 32.0, (216, 255, 236, 188)),
            ):
                outer_a, inner_a = [], []
                for k in range(21):
                    f = k / 20.0
                    a = a_back + (ang - a_back) * f
                    taper = math.sin(f * math.pi) ** 0.75 * (0.35 + 0.65 * f)
                    outer_a.append((ac + math.cos(a) * rad_o, ac + math.sin(a) * rad_o))
                    inner_a.append((ac + math.cos(a) * (rad_o - thick_m * taper), ac + math.sin(a) * (rad_o - thick_m * taper)))
                pygame.draw.polygon(arc_s, col_a, outer_a + list(reversed(inner_a)))
            # Blazing razor-white outer edge + wind-shear speed arcs!
            edge_a = [(ac + math.cos(a_back + (ang - a_back) * (k / 20.0)) * 244.0, ac + math.sin(a_back + (ang - a_back) * (k / 20.0)) * 244.0) for k in range(21)]
            pygame.draw.lines(arc_s, (255, 255, 255, 248), False, edge_a, 4)
            surface.blit(arc_s, (int(hx - ac), int(hy - ac)))

        # 2. AUTHENTIC BLACK CLOVER SPIRIT OF ZEPHYR LONG EMERALD BROADSWORD (238 px blade!)
        sw_s = _next_fs_rgba()
        tip = (hx + ca * blade_len, hy + sa * blade_len)
        sh_l = (hx + ca * 28.0 + px_v * 18.0, hy + sa * 28.0 + py_v * 18.0)
        sh_r = (hx + ca * 28.0 - px_v * 18.0, hy + sa * 28.0 - py_v * 18.0)
        mid_l = (hx + ca * (blade_len * 0.76) + px_v * 14.0, hy + sa * (blade_len * 0.76) + py_v * 14.0)
        mid_r = (hx + ca * (blade_len * 0.76) - px_v * 14.0, hy + sa * (blade_len * 0.76) - py_v * 14.0)

        # Soft outer condensed-wind blade aura
        aura_poly = [
            (hx + ca * 22.0 + px_v * 28.0, hy + sa * 22.0 + py_v * 28.0),
            (hx + ca * (blade_len * 0.78) + px_v * 24.0, hy + sa * (blade_len * 0.78) + py_v * 24.0),
            (hx + ca * (blade_len + 16.0), hy + sa * (blade_len + 16.0)),
            (hx + ca * (blade_len * 0.78) - px_v * 24.0, hy + sa * (blade_len * 0.78) - py_v * 24.0),
            (hx + ca * 22.0 - px_v * 28.0, hy + sa * 22.0 - py_v * 28.0),
        ]
        pygame.draw.polygon(sw_s, (54, 248, 156, 78), aura_poly)

        # Two-tone faceted emerald-jade broadsword body (light & shadow bevels!)
        ctr_base = (hx + ca * 26.0, hy + sa * 26.0)
        pygame.draw.polygon(sw_s, (16, 152, 84, 242), [ctr_base, sh_l, mid_l, tip])
        pygame.draw.polygon(sw_s, (42, 224, 134, 242), [ctr_base, sh_r, mid_r, tip])
        pygame.draw.polygon(sw_s, (168, 255, 214, 250), [sh_l, mid_l, tip, mid_r, sh_r], 2)
        # Blazing condensed-wind white center fuller
        pygame.draw.line(sw_s, (255, 255, 255, 248), ctr_base, (hx + ca * (blade_len - 10.0), hy + sa * (blade_len - 10.0)), 4)

        # Whirling translucent condensed-wind spiral ribbons twisting dynamically up the sword blade!
        for ph_b, b_col in ((0.0, (198, 255, 228, 215)), (math.pi, (112, 255, 184, 175))):
            sp_pts = []
            for k in range(22):
                u = k / 21.0
                d_b = 30.0 + u * (blade_len - 34.0)
                amp_b = (20.0 * (1.0 - u * 0.58))
                wob = math.sin(u * math.tau * 2.8 - anim_time * 28.0 + ph_b) * amp_b
                sp_pts.append((hx + ca * d_b + px_v * wob, hy + sa * d_b + py_v * wob))
            pygame.draw.lines(sw_s, b_col, False, sp_pts, 3)

        # Ornate Golden-Emerald Fairy-Wing Scroll Crossguard & Gem Pommel!
        hilt_end = (hx - ca * 50.0, hy - sa * 50.0)
        pygame.draw.line(sw_s, (18, 68, 46, 255), (hx, hy), hilt_end, 10)
        pygame.draw.line(sw_s, (246, 212, 78, 255), (hx, hy), hilt_end, 3)
        pygame.draw.circle(sw_s, (246, 212, 78, 255), (int(hilt_end[0]), int(hilt_end[1])), 8)
        pygame.draw.circle(sw_s, (78, 252, 166, 255), (int(hilt_end[0]), int(hilt_end[1])), 4)
        # Winged curved crossguard sweeping upward around the blade base!
        for side in (-1.0, 1.0):
            wing_g = [
                (hx + ca * 4.0, hy + sa * 4.0),
                (hx + ca * 14.0 + px_v * (side * 24.0), hy + sa * 14.0 + py_v * (side * 24.0)),
                (hx + ca * 34.0 + px_v * (side * 44.0), hy + sa * 34.0 + py_v * (side * 44.0)),
                (hx + ca * 42.0 + px_v * (side * 28.0), hy + sa * 42.0 + py_v * (side * 28.0)),
                (hx + ca * 26.0 + px_v * (side * 12.0), hy + sa * 26.0 + py_v * (side * 12.0)),
                (hx + ca * 24.0, hy + sa * 24.0),
            ]
            pygame.draw.polygon(sw_s, (46, 224, 136, 245), wing_g)
            pygame.draw.polygon(sw_s, (246, 214, 78, 255), wing_g, 2)
        # Emerald core jewel at center of crossguard
        gc_pt = (int(hx + ca * 14.0), int(hy + sa * 14.0))
        pygame.draw.circle(sw_s, (246, 214, 78, 255), gc_pt, 8)
        pygame.draw.circle(sw_s, (118, 255, 192, 255), gc_pt, 5)
        pygame.draw.circle(sw_s, WHITE, gc_pt, 2)
        surface.blit(sw_s, (0, 0))

        # 3. ALPHA-BLENDED RAZOR-TAPERED TRAVELING EMERALD SWORD CRESCENT WAVES!
        if self.sword_waves or self.zypher_hit_flashes:
            wv_s = _next_fs_rgba()
            for wx, wy, wang, wh, el, ml, wdir in self.sword_waves:
                ft = max(0.0, 1.0 - el / max(0.01, ml))
                wsx = wx - cam_x
                if -280 <= wsx <= SCREEN_WIDTH + 280:
                    for bow_m, trl_m, col_w in (
                        (92.0, -56.0, (28, 218, 126, max(0, min(255, int(78 * ft))))),
                        (82.0, -24.0, (66, 248, 158, max(0, min(255, int(156 * ft))))),
                        (76.0, 14.0, (218, 255, 238, max(0, min(255, int(218 * ft))))),
                    ):
                        f_pts, b_pts = [], []
                        for k in range(21):
                            u = (k / 20.0) * 2.0 - 1.0
                            taper = max(0.0, 1.0 - u * u)
                            bow = taper * bow_m * wdir
                            trl = taper * trl_m * wdir
                            # Slight diagonal tilt matching each slash wave's angle!
                            dx_t = math.sin(wang) * (u * wh * 0.45)
                            f_pts.append((wsx + bow + dx_t, wy + u * wh))
                            b_pts.append((wsx + trl + dx_t, wy + u * wh))
                        pygame.draw.polygon(wv_s, col_w, f_pts + list(reversed(b_pts)))
                    # Blazing pure-white leading razor edge
                    lead_pts = [
                        (wsx + (1.0 - ((k / 20.0) * 2.0 - 1.0) ** 2) * 82.0 * wdir + math.sin(wang) * (((k / 20.0) * 2.0 - 1.0) * wh * 0.45), wy + ((k / 20.0) * 2.0 - 1.0) * wh)
                        for k in range(21)
                    ]
                    pygame.draw.lines(wv_s, (255, 255, 255, max(0, min(255, int(250 * ft)))), False, lead_pts, max(2, int(5 * ft)))
                    # High-speed trailing emerald wind needles!
                    for ni in range(6):
                        nu = (ni / 5.0) * 1.5 - 0.75
                        ny = wy + nu * wh
                        nx0 = wsx + (1.0 - nu * nu) * 45.0 * wdir
                        nx1 = nx0 - wdir * (65.0 + (ni % 3) * 28.0)
                        pygame.draw.line(wv_s, (164, 255, 212, max(0, min(255, int(175 * ft)))), (nx0, ny), (nx1, ny), 2)

            # Gleaming emerald-white cross-slash flashes right on struck towers & pigs!
            for fx, fy, fa, ag, ma in self.zypher_hit_flashes:
                fsx = fx - cam_x
                if -120 <= fsx <= SCREEN_WIDTH + 120:
                    rem = max(0.0, 1.0 - ag / max(0.01, ma))
                    slen = 68.0 * (0.65 + 0.55 * (1.0 - rem))
                    fca, fsa = math.cos(fa), math.sin(fa)
                    p1 = (fsx - fca * slen, fy - fsa * slen)
                    p2 = (fsx + fca * slen, fy + fsa * slen)
                    pygame.draw.line(wv_s, (62, 248, 156, max(0, min(255, int(185 * rem)))), p1, p2, max(2, int(9 * rem)))
                    pygame.draw.line(wv_s, (255, 255, 255, max(0, min(255, int(248 * rem)))), p1, p2, max(1, int(3 * rem)))
            surface.blit(wv_s, (0, 0))

    def _draw_boreas_axe(self, surface: pygame.Surface, cam_x: float, anim_time: float, t_act: float) -> None:
        yb = self.yuno_bird
        sx = float(yb.x) - cam_x  # type: ignore[attr-defined]
        sy = float(yb.y)  # type: ignore[attr-defined]

        # 0. COLOSSAL SPINNING 4-LEAF MAGIC CIRCLE HIGH ABOVE THE FORTRESS!
        mc_a = min(1.0, t_act / 0.24) if t_act < 1.2 else max(0.0, 1.0 - (t_act - 1.2) / 0.55)
        self._draw_four_leaf_magic_circle(surface, sx + self.dir * 26.0, sy - 10.0, 128.0, anim_time * 2.2, alpha=0.82 * mc_a, emerald=True)

        # Overhead hoist (0.0 -> 0.62s) -> Titanic downward vertical chop (0.62 -> 0.86s) -> slam hold!
        if t_act < 0.62:
            u = t_act / 0.62
            e = 1.0 - (1.0 - u) ** 2.4
            ang = (-0.75 - 1.05 * e) if self.dir > 0 else (math.pi + 0.75 + 1.05 * e)
            swing_prog = 0.0
        else:
            swing_prog = min(1.0, (t_act - 0.62) / 0.24)
            e = swing_prog * swing_prog * (3.0 - 2.0 * swing_prog)
            a0, a1 = (-1.80, 1.04) if self.dir > 0 else (math.pi + 1.80, math.pi - 1.04)
            ang = a0 + (a1 - a0) * e

        hx, hy = sx + self.dir * 20.0, sy
        ca, sa = math.cos(ang), math.sin(ang)
        px_v, py_v = -sa, ca
        shaft_len = 234.0

        # 1. TWIN SOARING EMERALD CYCLONE TORNADO COLUMNS & GROUND-SPLITTING FISSURE ON IMPACT!
        if self.boreas_tornado_timer > 0.0:
            tu = self.boreas_tornado_timer / 1.32
            rise = min(1.0, (1.32 - self.boreas_tornado_timer) / 0.20)
            fade = min(1.0, tu / 0.42)
            env_t = rise * fade
            cx_imp = self.boreas_x - cam_x
            if -420 <= cx_imp <= SCREEN_WIDTH + 420 and env_t > 0.02:
                tor_s = _next_fs_rgba()
                # Twin towering emerald cyclone columns erupting skyward flanking the axe cleave!
                for side in (-1.0, 1.0):
                    tx_base = cx_imp + side * (86.0 + (1.0 - tu) * 145.0)
                    th = (390.0 + (1.0 - tu) * 130.0) * rise
                    top_y = GROUND_Y - th
                    # Translucent funnel silhouette
                    l_pts, r_pts = [], []
                    for k in range(14):
                        f = k / 13.0
                        yy = GROUND_Y - f * th
                        sway = math.sin(f * 5.0 - anim_time * 18.0 + side) * (12.0 + f * 18.0)
                        hw = (22.0 + f * 72.0) * env_t
                        l_pts.append((tx_base + sway - hw, yy))
                        r_pts.append((tx_base + sway + hw, yy))
                    pygame.draw.polygon(tor_s, (32, 224, 132, max(0, min(255, int(86 * env_t)))), l_pts + list(reversed(r_pts)))
                    # Swirling inner translucent emerald-white vortex rings ascending each tornado!
                    for ri in range(7):
                        rf = ((ri / 7.0) + anim_time * 1.8) % 1.0
                        ry = GROUND_Y - rf * th
                        sway = math.sin(rf * 5.0 - anim_time * 18.0 + side) * (12.0 + rf * 18.0)
                        rw = int((24.0 + rf * 76.0) * env_t)
                        rh = max(5, int(rw * 0.26))
                        ra = max(0, min(255, int(195 * env_t * math.sin(rf * math.pi))))
                        pygame.draw.ellipse(tor_s, (158, 255, 208, ra), (int(tx_base + sway - rw), int(ry - rh), max(4, rw * 2), max(4, rh * 2)), 3)
                        if ri % 2 == 0:
                            pygame.draw.ellipse(tor_s, (255, 255, 255, ra), (int(tx_base + sway - rw * 0.65), int(ry - rh * 0.65), max(4, int(rw * 1.3)), max(4, int(rh * 1.3))), 2)
                # Glowing ground-splitting emerald cyclone fissure at impact!
                fw = int(280.0 * env_t)
                pygame.draw.ellipse(tor_s, (56, 248, 156, max(0, min(255, int(158 * env_t)))), (int(cx_imp - fw), int(GROUND_Y - 22), max(8, fw * 2), 40))
                pygame.draw.ellipse(tor_s, (242, 255, 248, max(0, min(255, int(228 * env_t)))), (int(cx_imp - fw * 0.56), int(GROUND_Y - 12), max(6, int(fw * 1.12)), 20))
                surface.blit(tor_s, (0, 0))

        # 2. MULTI-LAYER ALPHA-BLENDED RAZOR VERTICAL CHOP CRESCENT TRAIL!
        if 0.04 < swing_prog <= 1.0 and t_act < 1.42:
            c_fade = max(0.0, 1.0 - max(0.0, t_act - 0.86) / 0.56)
            arc_s = pygame.Surface((620, 620), pygame.SRCALPHA)
            ac = 310
            a_st = -1.80 if self.dir > 0 else (math.pi + 1.80)
            for r_out, thick_m, col_c in (
                (274.0, 124.0, (22, 208, 118, max(0, min(255, int(76 * c_fade))))),
                (264.0, 86.0, (66, 248, 158, max(0, min(255, int(146 * c_fade))))),
                (258.0, 36.0, (224, 255, 240, max(0, min(255, int(204 * c_fade))))),
            ):
                out_p, in_p = [], []
                for k in range(25):
                    f = k / 24.0
                    a = a_st + (ang - a_st) * f
                    taper = math.sin(f * math.pi) ** 0.72 * (0.25 + 0.75 * f)
                    out_p.append((ac + math.cos(a) * r_out, ac + math.sin(a) * r_out))
                    in_p.append((ac + math.cos(a) * (r_out - thick_m * taper), ac + math.sin(a) * (r_out - thick_m * taper)))
                pygame.draw.polygon(arc_s, col_c, out_p + list(reversed(in_p)))
            lead_p = [(ac + math.cos(a_st + (ang - a_st) * (k / 24.0)) * 264.0, ac + math.sin(a_st + (ang - a_st) * (k / 24.0)) * 264.0) for k in range(25)]
            pygame.draw.lines(arc_s, (255, 255, 255, max(0, min(255, int(248 * c_fade)))), False, lead_p, 5)
            surface.blit(arc_s, (int(hx - ac), int(hy - ac)))

        # 3. AUTHENTIC BLACK CLOVER SPIRIT OF BOREAS SCULPTED CURVED BEARDED HALBERD-AXE!
        ax_s = _next_fs_rgba()
        butt = (hx - ca * 64.0, hy - sa * 64.0)
        head_c = (hx + ca * shaft_len, hy + sa * shaft_len)
        spear_tip = (hx + ca * (shaft_len + 62.0), hy + sa * (shaft_len + 62.0))

        # Ornate emerald-gold polearm shaft + decorative gold collars + crystalline butt-spike!
        pygame.draw.line(ax_s, (42, 238, 144, 78), butt, spear_tip, 22)
        pygame.draw.line(ax_s, (16, 94, 58, 255), butt, spear_tip, 12)
        pygame.draw.line(ax_s, (82, 250, 166, 255), butt, spear_tip, 6)
        pygame.draw.line(ax_s, (246, 214, 78, 255), butt, head_c, 2)
        for cf in (-44.0, 26.0, shaft_len - 52.0, shaft_len + 18.0):
            cp = (hx + ca * cf, hy + sa * cf)
            pygame.draw.line(ax_s, (246, 214, 78, 255), (cp[0] + px_v * 9.0, cp[1] + py_v * 9.0), (cp[0] - px_v * 9.0, cp[1] - py_v * 9.0), 4)
        # Crystalline butt-spike
        butt_spike = [
            (butt[0] + px_v * 8.0, butt[1] + py_v * 8.0),
            (butt[0] - ca * 24.0, butt[1] - sa * 24.0),
            (butt[0] - px_v * 8.0, butt[1] - py_v * 8.0),
        ]
        pygame.draw.polygon(ax_s, (246, 214, 78, 255), butt_spike)

        # Whirling condensed-wind spiral ribbon twisting up the halberd shaft!
        sh_w = []
        for k in range(20):
            u = k / 19.0
            ds = -28.0 + u * (shaft_len + 16.0)
            wob = math.sin(u * math.tau * 2.5 - anim_time * 24.0) * 16.0
            sh_w.append((hx + ca * ds + px_v * wob, hy + sa * ds + py_v * wob))
        pygame.draw.lines(ax_s, (186, 255, 224, 195), False, sh_w, 3)

        # SCULPTED CURVED BEARDED CRESCENT BATTLE-AXE BLADE (Leading edge faces FORWARD along the chop sweep!)
        s_main = 1.0 if self.dir > 0 else -1.0

        def axe_pt(along: float, out: float) -> tuple[float, float]:
            return (head_c[0] + ca * along + px_v * (s_main * out), head_c[1] + sa * along + py_v * (s_main * out))

        # Smooth 15-point convex sweeping cutting edge from upper horn (+74, 88) around belly (+6, 126) to bearded lower horn (-84, 96)!
        edge_pts = []
        for k in range(15):
            u = (k / 14.0) * 2.0 - 1.0  # -1 (upper horn) -> +1 (bearded lower horn)
            along_e = -5.0 - u * 79.0
            out_e = 124.0 - (u * u) * 32.0 + math.sin(u * 1.4) * 6.0
            edge_pts.append(axe_pt(along_e, out_e))

        # Concave lower neck curve returning from bearded lower horn to shaft
        neck_lo = [axe_pt(-64.0, 56.0), axe_pt(-46.0, 26.0), axe_pt(-38.0, 6.0)]
        # Concave upper neck curve going from shaft out to upper horn
        neck_hi = [axe_pt(28.0, 6.0), axe_pt(38.0, 28.0), axe_pt(56.0, 56.0)]
        blade_poly = neck_hi + edge_pts + neck_lo

        # Soft emerald outer wind-blade glow halo
        glow_edge = [axe_pt(-5.0 - ((k / 14.0) * 2.0 - 1.0) * 84.0, 134.0 - (((k / 14.0) * 2.0 - 1.0) ** 2) * 32.0) for k in range(15)]
        pygame.draw.polygon(ax_s, (54, 248, 156, 82), neck_hi + glow_edge + neck_lo)
        # Rich emerald-jade main axe blade body
        pygame.draw.polygon(ax_s, (18, 166, 92, 244), blade_poly)
        # Lighter luminous emerald-mint bevel along outer cutting face!
        inner_edge = [axe_pt(-5.0 - ((k / 14.0) * 2.0 - 1.0) * 66.0, 96.0 - (((k / 14.0) * 2.0 - 1.0) ** 2) * 26.0) for k in range(15)]
        pygame.draw.polygon(ax_s, (96, 255, 178, 228), edge_pts + list(reversed(inner_edge)))
        # Ornate glowing emerald-gold filigree cutout window inside the axe head!
        win_poly = [axe_pt(16.0, 34.0), axe_pt(4.0, 64.0), axe_pt(-26.0, 58.0), axe_pt(-14.0, 30.0)]
        pygame.draw.polygon(ax_s, (12, 82, 48, 210), win_poly)
        pygame.draw.polygon(ax_s, (246, 214, 78, 245), win_poly, 2)
        pygame.draw.polygon(ax_s, (164, 255, 212, 250), blade_poly, 2)
        # Blazing white razor wind-edge along the curved cutting arc!
        pygame.draw.lines(ax_s, (255, 255, 255, 252), False, edge_pts, 5)

        # Sleek curved swept-back War-Pick Counter-Beak Fluke on opposite side!
        fluke_poly = [
            axe_pt(20.0, -5.0),
            axe_pt(6.0, -34.0),
            axe_pt(-28.0, -76.0),
            axe_pt(-18.0, -34.0),
            axe_pt(-26.0, -5.0),
        ]
        pygame.draw.polygon(ax_s, (28, 188, 106, 245), fluke_poly)
        pygame.draw.polygon(ax_s, (246, 214, 78, 250), fluke_poly, 2)
        pygame.draw.line(ax_s, (255, 255, 255, 235), axe_pt(6.0, -34.0), axe_pt(-28.0, -76.0), 2)

        # Ornate Golden-Emerald Collar Emblem + Tall Faceted Spear-Crown Finial!
        sp_poly = [
            (head_c[0] + ca * 20.0 + px_v * 16.0, head_c[1] + sa * 20.0 + py_v * 16.0),
            spear_tip,
            (head_c[0] + ca * 20.0 - px_v * 16.0, head_c[1] + sa * 20.0 - py_v * 16.0),
            (head_c[0] + ca * 10.0, head_c[1] + sa * 10.0),
        ]
        pygame.draw.polygon(ax_s, (68, 248, 158, 245), sp_poly)
        pygame.draw.polygon(ax_s, (255, 255, 255, 250), sp_poly, 2)
        pygame.draw.line(ax_s, (255, 255, 255, 245), (head_c[0] + ca * 16.0, head_c[1] + sa * 16.0), spear_tip, 3)
        pygame.draw.circle(ax_s, (246, 214, 78, 255), (int(head_c[0]), int(head_c[1])), 10)
        pygame.draw.circle(ax_s, (124, 255, 192, 255), (int(head_c[0]), int(head_c[1])), 6)
        pygame.draw.circle(ax_s, WHITE, (int(head_c[0]), int(head_c[1])), 2)

        surface.blit(ax_s, (0, 0))

        # Ground-splitting emerald cyclone impact flash!
        if self.boreas_chop_flash > 0.0:
            fl = self.boreas_chop_flash / 0.46
            fl_s = _next_fs_rgba()
            fl_s.fill((118, 255, 192, max(0, min(255, int(84 * fl)))))
            surface.blit(fl_s, (0, 0))

    def _draw_spirit_storm(self, surface: pygame.Surface, cam_x: float, anim_time: float, t_act: float) -> None:
        ox = self.origin_x - cam_x
        oy = self.origin_y
        ca, sa = math.cos(self.storm_angle), math.sin(self.storm_angle)
        px_v, py_v = -sa, ca
        # Muzzle gathers slightly in front of Spirit Dive Yuno so Yuno remains clearly visible!
        mx_0 = ox + ca * 56.0
        my_0 = oy + sa * 56.0

        # =====================================================================
        # STAGE 1 (0.00 -> 0.86s): ANIME MANA ABSORPTION — 4-LEAF MAGIC CIRCLE
        # + CURVED SPIRALING MANA STREAMLINES INTO SWIRLING MINI-CYCLONE CORE!
        # =====================================================================
        if t_act < 0.86:
            u = t_act / 0.86
            # Colossal spinning 4-Leaf Emerald-Gold Magic Circle expanding behind Yuno!
            self._draw_four_leaf_magic_circle(surface, ox, oy, 82.0 + u * 74.0, anim_time * 3.0, alpha=0.88 * min(1.0, u / 0.18), emerald=True)

            st_s = _next_fs_rgba()

            # Inward-collapsing emerald suction rings pulling atmosphere into the cyclone core!
            for ri in range(4):
                rp = (u * 2.4 + ri * 0.25) % 1.0
                r_suck = max(14, int((1.0 - rp) * 260.0))
                a_suck = max(0, min(255, int(155 * math.sin(rp * math.pi))))
                pygame.draw.circle(st_s, (92, 255, 174, a_suck), (int(mx_0), int(my_0)), r_suck, 2)

            # Smooth curved spiraling alpha-blended Mana Streamlines & glowing orbs rushing INWARD!
            for ang_o, dist_o, spd_m, c_idx in self.mana_orbs:
                prog = (u * spd_m) % 1.0
                r_cur = dist_o * ((1.0 - prog) ** 1.35)
                a_cur = ang_o + prog * 2.45
                col_rgb = ((72, 248, 158), (186, 255, 224), (246, 218, 92))[c_idx]
                a_orb = max(0, min(255, int(235 * min(1.0, prog * 3.5) * min(1.0, (1.0 - prog) * 4.0 + 0.35))))
                # 5-point smooth curved streamline tail spiraling inward!
                s_pts = []
                for k in range(5):
                    pk = max(0.0, prog - k * 0.045)
                    rk = dist_o * ((1.0 - pk) ** 1.35)
                    ak = ang_o + pk * 2.45
                    s_pts.append((mx_0 + math.cos(ak) * rk, my_0 + math.sin(ak) * rk))
                pygame.draw.lines(st_s, (*col_rgb, max(0, min(255, int(a_orb * 0.65)))), False, s_pts, 3 if c_idx == 0 else 2)
                pygame.draw.circle(st_s, (*col_rgb, a_orb), (int(s_pts[0][0]), int(s_pts[0][1])), 5 if c_idx == 2 else 4)
                pygame.draw.circle(st_s, (255, 255, 255, a_orb), (int(s_pts[0][0]), int(s_pts[0][1])), 2)

            # Roaring swirling Mini-Cyclone Singularity gathering in front of Yuno!
            charge_r = int(20 + u * 48)
            pygame.draw.circle(st_s, (32, 220, 128, 86), (int(mx_0), int(my_0)), int(charge_r * 1.65))
            pygame.draw.circle(st_s, (108, 255, 184, 152), (int(mx_0), int(my_0)), int(charge_r * 1.12))
            pygame.draw.circle(st_s, (242, 255, 248, 235), (int(mx_0), int(my_0)), max(8, int(charge_r * 0.52)))
            # Spiraling vortex arms whirling tightly around the gathering storm core!
            for arm in range(4):
                arm_pts = []
                base_a = anim_time * 12.0 + arm * (math.pi * 0.5)
                for k in range(12):
                    f = k / 11.0
                    ra = base_a + f * 2.2
                    rr = charge_r * (0.25 + f * 1.25)
                    arm_pts.append((mx_0 + math.cos(ra) * rr, my_0 + math.sin(ra) * rr))
                pygame.draw.lines(st_s, (226, 255, 240, 215), False, arm_pts, 3)

            surface.blit(st_s, (0, 0))
            return

        # =====================================================================
        # STAGE 2 (0.86 -> 2.38s): COLOSSAL TRANSLUCENT SPIRALING HURRICANE
        # WIND CANNON (ZERO FLAT RECTANGLES OR FLAT OPAQUE CIRCLES!)
        # =====================================================================
        bt = t_act - 0.86
        beam_env = min(1.0, bt / 0.14) if bt < 0.14 else (1.0 if bt < 1.18 else max(0.0, (1.52 - bt) / 0.34))
        if beam_env <= 0.02:
            return

        # 1. Giant 3D-Tilted Spinning 4-Leaf Magic Circle right at the Hurricane Muzzle!
        self._draw_four_leaf_magic_circle(
            surface,
            mx_0,
            my_0,
            138.0 * beam_env,
            anim_time * 4.2,
            alpha=0.92 * beam_env,
            emerald=True,
            tilt_ang=self.storm_angle,
            foreshorten=0.34,
        )

        bm_s = _next_fs_rgba()
        beam_len = 2250.0
        n_seg = 42

        # 2. ORGANIC CONICAL FLARING TRANSLUCENT HURRICANE COLUMN (4 Alpha-Blended Layers!)
        # Starts narrow at Yuno's swirling cyclone muzzle and flares dynamically with turbulent wind-wall waves!
        for base_r, flare_r, wave_amp, col_rgb, al_b in (
            (38.0, 128.0, 14.0, (24, 196, 112), int(72 * beam_env)),
            (28.0, 92.0, 10.0, (68, 248, 158), int(128 * beam_env)),
            (18.0, 56.0, 6.0, (176, 255, 218), int(184 * beam_env)),
            (10.0, 24.0, 3.0, (255, 255, 255), int(236 * beam_env)),
        ):
            top_pts, bot_pts = [], []
            for k in range(n_seg):
                f = k / float(n_seg - 1)
                dist_b = f * beam_len
                # Smooth conical expansion out of muzzle (f^0.45) + rushing turbulent wind ripple!
                cone_f = f ** 0.42
                turb = math.sin(f * 26.0 - anim_time * 36.0) * wave_amp * (0.35 + 0.65 * cone_f)
                hw = (base_r + flare_r * cone_f + turb) * beam_env
                bx_c = mx_0 + ca * dist_b
                by_c = my_0 + sa * dist_b
                top_pts.append((bx_c + px_v * hw, by_c + py_v * hw))
                bot_pts.append((bx_c - px_v * hw, by_c - py_v * hw))
            pygame.draw.polygon(bm_s, (*col_rgb, max(0, min(255, al_b))), top_pts + list(reversed(bot_pts)))

        # 3. HIGH-SPEED INTERNAL SUPERSONIC WIND-SHEAR NEEDLES STREAMING THROUGH THE HURRICANE!
        for si in range(18):
            prog_s = ((anim_time * 3.4 + si * 0.137) % 1.0)
            dist_0 = prog_s * 1850.0
            dist_1 = dist_0 + (110.0 + (si % 4) * 55.0)
            lat_f = (((si * 37) % 100) / 50.0 - 1.0) * (96.0 * (0.35 + 0.65 * (prog_s ** 0.4))) * beam_env
            p0 = (mx_0 + ca * dist_0 + px_v * lat_f, my_0 + sa * dist_0 + py_v * lat_f)
            p1 = (mx_0 + ca * dist_1 + px_v * lat_f, my_0 + sa * dist_1 + py_v * lat_f)
            s_a = max(0, min(255, int(195 * beam_env * math.sin(prog_s * math.pi))))
            pygame.draw.line(bm_s, (238, 255, 248, s_a), p0, p1, 3 if si % 3 == 0 else 2)

        # 4. SMOOTH TRIPLE-HELIX TRANSLUCENT SPIRALING WIND RIBBONS (64-point smooth ribbons!)
        for ph_off, r_rgb, rw, r_al in (
            (0.0, (132, 255, 196), 11, int(195 * beam_env)),
            (math.tau / 3.0, (255, 255, 255), 7, int(235 * beam_env)),
            (2.0 * math.tau / 3.0, (248, 224, 102), 6, int(185 * beam_env)),
        ):
            h_pts = []
            for k in range(64):
                f = k / 63.0
                dist_b = f * 2150.0
                cone_f = f ** 0.42
                amp = (32.0 + 108.0 * cone_f + 16.0 * math.sin(f * 18.0 + anim_time * 16.0)) * beam_env
                wob = math.sin(f * math.tau * 5.2 - anim_time * 34.0 + ph_off) * amp
                h_pts.append((mx_0 + ca * dist_b + px_v * wob, my_0 + sa * dist_b + py_v * wob))
            pygame.draw.lines(bm_s, (*r_rgb, max(0, min(255, r_al))), False, h_pts, max(2, int(rw * beam_env)))

        # 5. 12 SMOOTH HIGH-RESOLUTION TILTED MACH WIND-FUNNEL RINGS (32-point smooth rings!)
        for ri in range(12):
            prog = ((anim_time * 2.45 + ri / 12.0) % 1.0)
            dist_b = 26.0 + prog * 1880.0
            rx = mx_0 + ca * dist_b
            ry = my_0 + sa * dist_b
            if rx < -220 or rx > SCREEN_WIDTH + 220:
                continue
            r_rad = (48.0 + (prog ** 0.55) * 118.0) * beam_env
            r_al = max(0, min(255, int(218 * beam_env * (1.0 - prog * 0.68))))
            ring_pts = [
                (
                    rx + ca * (math.cos(k * math.tau / 32.0) * r_rad * 0.26) + px_v * (math.sin(k * math.tau / 32.0) * r_rad),
                    ry + sa * (math.cos(k * math.tau / 32.0) * r_rad * 0.26) + py_v * (math.sin(k * math.tau / 32.0) * r_rad),
                )
                for k in range(32)
            ]
            pygame.draw.polygon(bm_s, (124, 255, 192, r_al), ring_pts, max(2, int(5 * beam_env)))
            pygame.draw.polygon(bm_s, (255, 255, 255, min(255, int(r_al * 0.9))), ring_pts, max(1, int(2 * beam_env)))

        # 6. CRACKLING EMERALD-GOLD SPIRIT LIGHTNING ARCS ALONG THE HURRICANE PERIMETER!
        for li in range(3):
            side_l = 1.0 if li % 2 == 0 else -1.0
            l_pts = []
            for k in range(18):
                f = k / 17.0
                dist_b = 40.0 + f * 1680.0
                jit = math.sin(k * 7.3 + anim_time * 42.0 + li * 5.1) * 26.0
                lat_l = side_l * ((44.0 + 102.0 * (f ** 0.45)) * beam_env + jit)
                l_pts.append((mx_0 + ca * dist_b + px_v * lat_l, my_0 + sa * dist_b + py_v * lat_l))
            l_col = (248, 228, 108, max(0, min(255, int(195 * beam_env)))) if li == 2 else (196, 255, 228, max(0, min(255, int(215 * beam_env))))
            pygame.draw.lines(bm_s, l_col, False, l_pts, 2)

        # 7. TRANSLUCENT CONICAL ROARING CYCLONE MUZZLE VORTEX (NO FLAT SOLID CIRCLE!)
        if -220 <= mx_0 <= SCREEN_WIDTH + 220:
            for mr_f, m_col in (
                (1.15, (48, 242, 152, max(0, min(255, int(88 * beam_env))))),
                (0.76, (158, 255, 208, max(0, min(255, int(152 * beam_env))))),
                (0.42, (255, 255, 255, max(0, min(255, int(235 * beam_env))))),
            ):
                mr_a = 86.0 * mr_f * beam_env
                v_pts = [
                    (
                        mx_0 + ca * (math.cos(k * math.tau / 28.0) * mr_a * 0.46) + px_v * (math.sin(k * math.tau / 28.0) * mr_a),
                        my_0 + sa * (math.cos(k * math.tau / 28.0) * mr_a * 0.46) + py_v * (math.sin(k * math.tau / 28.0) * mr_a),
                    )
                    for k in range(28)
                ]
                pygame.draw.polygon(bm_s, m_col, v_pts)
            # Sweeping forward muzzle cyclone flares blasting out of the 4-leaf magic circle!
            for fl_i in range(6):
                fa = anim_time * 14.0 + fl_i * (math.tau / 6.0)
                f_lat = math.sin(fa) * 68.0 * beam_env
                f_len = (95.0 + 45.0 * abs(math.cos(fa))) * beam_env
                p_start = (mx_0 + px_v * (f_lat * 0.35), my_0 + py_v * (f_lat * 0.35))
                p_end = (mx_0 + ca * f_len + px_v * f_lat, my_0 + sa * f_len + py_v * f_lat)
                pygame.draw.line(bm_s, (228, 255, 242, max(0, min(255, int(215 * beam_env)))), p_start, p_end, 3)

        surface.blit(bm_s, (0, 0))

    def draw_foreground(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        yb = self.yuno_bird
        gx = int(float(getattr(yb, "x", self.origin_x)) - cam_x)
        gy = int(float(getattr(yb, "y", self.origin_y)))
        env = self._envelope()
        t_act = max(0.0, self.elapsed - self.select_total)
        aura_env = min(1.0, self.elapsed / 0.22) if self.elapsed < self.select_total else env

        # 0. Radiant Emerald Wind Spirit Aura Ring around Yuno!
        if -160 <= gx <= SCREEN_WIDTH + 160 and aura_env > 0.02:
            ar = int((62 if self.is_spirit_dive else 46) + math.sin(anim_time * 13.0) * 6)
            aura = pygame.Surface((ar * 2 + 16, ar * 2 + 16), pygame.SRCALPHA)
            ac = ar + 8
            acol = (72, 248, 158) if self.is_spirit_dive else (220, 255, 244)
            pygame.draw.circle(aura, (*acol, max(0, min(255, int(118 * aura_env)))), (ac, ac), ar, 3)
            pygame.draw.circle(aura, (242, 255, 246, max(0, min(255, int(175 * aura_env)))), (ac, ac), int(ar * 0.74), 2)
            surface.blit(aura, (gx - ac, gy - ac))

        # 0b. Overhead 4-Card Spirit Dive Random Picker (ONLY for Spirit Dive Yuno!)
        self._draw_overhead_4card_picker(surface, cam_x, anim_time)
        if self.elapsed < self.select_total:
            return

        # 1. SKILL-SPECIFIC FOREGROUND SPECIAL EFFECTS!
        if self.skill_key == "swift_white_bow":
            self._draw_wind_bow_and_arrows(surface, cam_x, anim_time, t_act, emerald=False)
        elif self.skill_key == "spirit_of_euros":
            self._draw_wind_bow_and_arrows(surface, cam_x, anim_time, t_act, emerald=True)
        elif self.skill_key == "spirit_of_zypher":
            self._draw_zypher_sword(surface, cam_x, anim_time, t_act)
        elif self.skill_key == "spirit_of_boreas":
            self._draw_boreas_axe(surface, cam_x, anim_time, t_act)
        elif self.skill_key == "spirit_storm":
            self._draw_spirit_storm(surface, cam_x, anim_time, t_act)

        # 2. DRAMATIC ANIME "WIND MAGIC" / "SPIRIT DIVE" CUT-IN BANNER!
        banner_dur = 1.32
        if t_act < banner_dur:
            bt = t_act
            fade_start = banner_dur - 0.34
            b_alpha = min(1.0, bt / 0.14) if bt < 0.14 else (1.0 if bt < fade_start else max(0.0, (banner_dur - bt) / 0.34))
            bar_h = 74
            bar_y = 118
            bar = pygame.Surface((SCREEN_WIDTH, bar_h), pygame.SRCALPHA)
            bar.fill((8, 30, 22, int(226 * b_alpha)) if self.is_spirit_dive else (14, 34, 44, int(222 * b_alpha)))
            accent = (88, 252, 168) if self.is_spirit_dive else (224, 255, 246)
            pygame.draw.line(bar, (*accent, int(248 * b_alpha)), (0, 2), (SCREEN_WIDTH, 2), 3)
            pygame.draw.line(bar, (*accent, int(248 * b_alpha)), (0, bar_h - 3), (SCREEN_WIDTH, bar_h - 3), 3)
            for li in range(10):
                ly = 8 + li * 6
                lx0 = int((anim_time * 980 + li * 163) % SCREEN_WIDTH)
                pygame.draw.line(bar, (*accent, int(68 * b_alpha)), (lx0, ly), (lx0 + 160, ly), 2)
            surface.blit(bar, (0, bar_y))

            hdr_txt = "SPIRIT DIVE" if self.is_spirit_dive else "WIND MAGIC"
            sub_map = {
                "swift_white_bow": "SWIFT WHITE BOW  —  PIERCING WHITE WIND ARROW!",
                "spirit_of_euros": "SPIRIT OF EUROS  —  3 CONSECUTIVE MASSIVE WIND ARROWS!",
                "spirit_of_zypher": "SPIRIT OF ZYPHER  —  EMERALD WIND GREATSWORD SLASH!",
                "spirit_of_boreas": "SPIRIT OF BOREAS  —  MASSIVE GREEN SPIRIT AXE CHOP!",
                "spirit_storm": "SPIRIT STORM  —  MANA ABSORPTION & SPIRALING WIND BEAM!",
            }
            title = render_outlined_text(hdr_txt, get_font(28, bold=True), WHITE, outline_color=(8, 32, 22), outline_width=3)
            sub_t = render_outlined_text(sub_map.get(self.skill_key, "WIND MAGIC!"), get_font(16, bold=True), accent, outline_color=(8, 24, 18), outline_width=2)
            title.set_alpha(int(255 * b_alpha))
            sub_t.set_alpha(int(255 * b_alpha))
            surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, bar_y + 24)))
            surface.blit(sub_t, sub_t.get_rect(center=(SCREEN_WIDTH // 2, bar_y + 54)))

            # Flanking crisp 4-Leaf Clover emblems on the cut-in banner!
            for side in (-1, 1):
                fx = SCREEN_WIDTH // 2 + side * 345
                fy = bar_y + 37
                self._draw_four_leaf_magic_circle(surface, fx, fy, 22.0, anim_time * 2.4 * side, alpha=0.92 * b_alpha, emerald=self.is_spirit_dive)


class AstaAntiMagicEffect:
    """Cinematic ANTI-MAGIC & DEVIL UNION controller for LIMITED COLLAB — Cosmic Bird X Black Clover: Asta (with Liebe)!
    - Normal Asta (is_devil_union=False):
        * demon_slayer_sword: Casts the colossal Black Demon-Slayer Greatsword chopping straight down through the enemies!
    - Devil Union Mode Asta (is_devil_union=True — activated by clicking Asta on the slingshot!): 3-Card Random Selection:
        1. infinite_slash_equinox: Casts the Demon-Slasher Katana with a colossal black-crimson Anti-Magic slash cutting thru all enemies!
        2. black_meteor: Locks onto enemies & dashes straight through the fortress wielding the colossal Demon-Slayer Sword!
        3. black_hurricane: Summons a massive obsidian-black & crimson Anti-Magic tornado charging straight across the enemies!
    """

    DEVIL_ORDER: tuple[str, str, str] = (
        "infinite_slash_equinox",
        "black_meteor",
        "black_hurricane",
    )

    def __init__(
        self,
        asta_bird: object,
        skill_key: str,
        origin_x: float,
        origin_y: float,
        game: object,
        is_devil_union: bool = False,
    ) -> None:
        self.asta_bird = asta_bird
        self.skill_key = skill_key
        self.is_devil_union = bool(is_devil_union)
        self.origin_x = max(240.0, min(WORLD_WIDTH - 240.0, float(origin_x)))
        # Keep Asta cleanly below top HUD so the 3 floating Devil Union cards never clip!
        self.origin_y = max(326.0, min(GROUND_Y - 125.0, float(origin_y)))
        self.elapsed = 0.0
        self.alive = True

        # Overhead 3-Card Devil Union Roulette ONLY when Devil Union Mode is active!
        if self.is_devil_union:
            self.select_spin_dur = 1.00
            self.select_lock_dur = 0.44
            self.select_total = self.select_spin_dur + self.select_lock_dur
            self.target_card_idx = self.DEVIL_ORDER.index(skill_key) if skill_key in self.DEVIL_ORDER else 0
            total_steps = 14
            start_idx = (self.target_card_idx - (total_steps - 1)) % 3
            self.picker_sequence = [(start_idx + i) % 3 for i in range(total_steps)]
            self.picker_step_idx = 0
            self.picker_active_idx = self.picker_sequence[0]
            self.picker_locked = False
        else:
            self.select_spin_dur = 0.0
            self.select_lock_dur = 0.0
            self.select_total = 0.0
            self.target_card_idx = 0
            self.picker_sequence = [0]
            self.picker_step_idx = 0
            self.picker_active_idx = 0
            self.picker_locked = True

        self.magic_burst_fired = False

        durations = {
            "demon_slayer_sword": 2.18,
            "infinite_slash_equinox": 2.48,
            "black_meteor": 2.64,
            "black_hurricane": 2.68,
        }
        self.act_duration = durations.get(skill_key, 2.35)
        self.duration = self.select_total + self.act_duration

        # Castle geometry & pig centroid
        live_pigs = [p for p in game.pigs if p.alive]  # type: ignore[attr-defined]
        live_blocks = [b for b in game.blocks if b.alive]  # type: ignore[attr-defined]
        all_xs = [float(b.body.position.x) for b in live_blocks] + [float(p.body.position.x) for p in live_pigs]
        all_ys = [float(b.body.position.y) for b in live_blocks] + [float(p.body.position.y) for p in live_pigs]
        self.castle_min_x = min(all_xs) if all_xs else max(1100.0, self.origin_x + 260.0)
        self.castle_max_x = max(all_xs) if all_xs else min(WORLD_WIDTH - 120.0, self.origin_x + 900.0)
        self.castle_cx = (self.castle_min_x + self.castle_max_x) * 0.5
        self.castle_top_y = min(all_ys) if all_ys else GROUND_Y - 260.0
        if live_pigs:
            pig_xs = [float(p.body.position.x) for p in live_pigs]
            pig_ys = [float(p.body.position.y) for p in live_pigs]
            self.pig_cx = sum(pig_xs) / len(pig_xs)
            self.pig_cy = (min(pig_ys) + max(pig_ys)) * 0.5
        else:
            self.pig_cx = self.castle_cx
            self.pig_cy = GROUND_Y - 190.0

        self.dir = 1.0 if self.pig_cx >= self.origin_x - 80.0 else -1.0

        rng = random.Random(int(self.origin_x * 19 + self.origin_y * 37) + 555)
        self.ember_motes: list[tuple[float, float, float, float]] = [
            (rng.uniform(0.0, SCREEN_WIDTH), rng.uniform(35.0, GROUND_Y - 16.0), rng.uniform(1.8, 4.6), rng.uniform(0.0, math.tau))
            for _ in range(64)
        ]

        # 0. Normal Asta: Demon Slayer Sword (overhead chop above enemy castle!)
        self.slayer_x = self.castle_cx
        self.slayer_y = max(306.0, min(GROUND_Y - 210.0, self.castle_top_y + 62.0))
        self.slayer_impacted = False
        self.slayer_flash = 0.0
        self.slayer_shock_timer = 0.0

        # 1. Devil Union #1: Demon-Slasher Infinite Slash Equinox (Katana + massive traveling black-crimson Anti-Magic slash!)
        self.equinox_anchor_x = max(250.0, min(WORLD_WIDTH - 250.0, self.castle_min_x - 165.0 if self.dir > 0 else self.castle_max_x + 165.0))
        self.equinox_anchor_y = max(248.0, min(GROUND_Y - 155.0, self.pig_cy))
        self.equinox_fired = False
        self.equinox_wave_x = self.equinox_anchor_x
        self.equinox_wave_y = self.equinox_anchor_y
        self.equinox_wave_age = 0.0
        self.equinox_hit_blocks: set[int] = set()
        self.equinox_hit_pigs: set[int] = set()
        self.equinox_flashes: list[list[float]] = []  # [x, y, ang, age, max_age]
        self.equinox_screen_flash = 0.0

        # 2. Devil Union #2: Demon Black Meteor (Aerial Homing Lock-On -> Steep Shooting-Star Plunge -> Cataclysmic Crater!)
        self.meteor_start_x = max(210.0, min(WORLD_WIDTH - 210.0, self.castle_min_x - 245.0 if self.dir > 0 else self.castle_max_x + 245.0))
        self.meteor_start_y = 232.0
        self.meteor_target_x = max(260.0, min(WORLD_WIDTH - 260.0, self.castle_cx + self.dir * 55.0))
        self.meteor_target_y = GROUND_Y - 40.0
        # Curved quadratic control point arching high above front tower for a genuine anime homing meteor dive!
        self.meteor_ctrl_x = self.meteor_start_x + (self.meteor_target_x - self.meteor_start_x) * 0.42
        self.meteor_ctrl_y = max(172.0, self.meteor_start_y - 36.0)
        self.meteor_ang = math.atan2(self.meteor_target_y - self.meteor_start_y, self.meteor_target_x - self.meteor_start_x)
        self.meteor_cur_x = self.meteor_start_x
        self.meteor_cur_y = self.meteor_start_y
        self.meteor_launched = False
        self.meteor_detonated = False
        self.meteor_crater_timer = 0.0
        self.meteor_trail: list[tuple[float, float]] = []
        # World-space expanding supersonic Mach shock rings left behind along the meteor plunge: [x, y, ang, age, max_age]
        self.meteor_shock_rings: list[list[float]] = []
        self.meteor_ring_tick = 0.0
        # Glowing Obsidian-Crimson Devil Union afterimages trailing along the dive: [x, y, age, max_age]
        self.meteor_afterimages: list[list[float]] = []
        self.meteor_hit_blocks: set[int] = set()
        self.meteor_hit_pigs: set[int] = set()
        self.meteor_flash = 0.0

        # 3. Devil Union #3: Demon Black Hurricane (Massive advancing black-crimson Anti-Magic Tornado!)
        self.hurr_start_x = max(260.0, min(WORLD_WIDTH - 260.0, self.castle_min_x - 165.0 if self.dir > 0 else self.castle_max_x + 165.0))
        self.hurr_end_x = max(260.0, min(WORLD_WIDTH - 260.0, self.castle_max_x + 125.0 if self.dir > 0 else self.castle_min_x - 125.0))
        self.hurr_x = self.hurr_start_x
        self.hurr_started = False
        self.hurr_tick = 0.0

    def camera_focus_x(self) -> float:
        if self.elapsed < self.select_total:
            return self.origin_x
        t_act = self.elapsed - self.select_total
        if self.skill_key == "demon_slayer_sword":
            p = min(1.0, t_act / 0.34)
            return self.origin_x + (self.slayer_x - self.origin_x) * (1.0 - (1.0 - p) ** 2)
        if self.skill_key == "infinite_slash_equinox":
            p = min(1.0, t_act / 0.34)
            ease = 1.0 - (1.0 - p) ** 2
            ideal = (self.equinox_anchor_x + self.castle_cx) * 0.50
            if self.dir > 0:
                ideal = min(self.equinox_anchor_x + 365.0, max(self.equinox_anchor_x + 185.0, ideal))
            else:
                ideal = max(self.equinox_anchor_x - 365.0, min(self.equinox_anchor_x - 185.0, ideal))
            if self.equinox_fired and self.equinox_wave_age > 0.28:
                blend = min(1.0, (self.equinox_wave_age - 0.28) / 0.55)
                ideal = ideal + (self.castle_cx - ideal) * blend * 0.55
            return self.origin_x + (ideal - self.origin_x) * ease
        if self.skill_key == "black_meteor":
            # Keep BOTH aerial Asta & the locked-on enemy castle framed during charge, track the plunge, then frame the meteor crater!
            if not self.meteor_launched:
                p = min(1.0, t_act / 0.34)
                ideal = (self.meteor_start_x + self.meteor_target_x) * 0.50
                return self.origin_x + (ideal - self.origin_x) * (1.0 - (1.0 - p) ** 2)
            if not self.meteor_detonated:
                return (self.meteor_start_x + self.meteor_target_x) * 0.45 + (self.meteor_cur_x - self.meteor_start_x) * 0.35
            return self.meteor_target_x
        # Demon Black Hurricane: smoothly track the massive advancing black tornado!
        if not self.hurr_started:
            p = min(1.0, t_act / 0.36)
            tgt = (self.hurr_start_x + self.castle_cx) * 0.50
            return self.origin_x + (tgt - self.origin_x) * (1.0 - (1.0 - p) ** 2)
        return self.hurr_x + self.dir * 120.0

    def _move_asta_to(self, tx: float, ty: float, dt: float, rate: float = 11.0) -> None:
        ab = self.asta_bird
        if getattr(ab, "alive", False) and getattr(ab, "body", None) is not None:
            cur_x = float(ab.body.position.x)
            cur_y = float(ab.body.position.y)
            nx = cur_x + (tx - cur_x) * min(1.0, dt * rate)
            ny = cur_y + (ty - cur_y) * min(1.0, dt * rate)
            ab.body.position = (nx, ny)
            ab.body.velocity = (0.0, 0.0)
            ab.body.angular_velocity = 0.0
            ab.body.angle = 0.0
            ab.x, ab.y = nx, ny

    def update(self, dt: float, game: object) -> None:
        if not self.alive:
            return
        self.elapsed += dt

        if self.slayer_flash > 0.0:
            self.slayer_flash = max(0.0, self.slayer_flash - dt)
        if self.slayer_shock_timer > 0.0:
            self.slayer_shock_timer = max(0.0, self.slayer_shock_timer - dt)
        if self.equinox_screen_flash > 0.0:
            self.equinox_screen_flash = max(0.0, self.equinox_screen_flash - dt)
        if self.meteor_flash > 0.0:
            self.meteor_flash = max(0.0, self.meteor_flash - dt)
        if self.meteor_crater_timer > 0.0:
            self.meteor_crater_timer = max(0.0, self.meteor_crater_timer - dt)
        if self.meteor_shock_rings:
            self.meteor_shock_rings = [
                [rx, ry, ra, ag + dt, ma]
                for rx, ry, ra, ag, ma in self.meteor_shock_rings
                if ag + dt < ma
            ]
        if self.meteor_afterimages:
            self.meteor_afterimages = [
                [ax, ay, ag + dt, ma]
                for ax, ay, ag, ma in self.meteor_afterimages
                if ag + dt < ma
            ]
        if self.equinox_flashes:
            self.equinox_flashes = [
                [fx, fy, fa, ag + dt, ma]
                for fx, fy, fa, ag, ma in self.equinox_flashes
                if ag + dt < ma
            ]

        # PHASE 0: Overhead 3-Card Devil Union Roulette (ONLY when Devil Union Mode is active!)
        if self.is_devil_union:
            if self.elapsed < self.select_spin_dur:
                self._move_asta_to(self.origin_x, self.origin_y + math.sin(self.elapsed * 5.8) * 4.5, dt)
                u = min(1.0, self.elapsed / max(0.01, self.select_spin_dur))
                eased_u = 1.0 - (1.0 - u) ** 2.15
                new_step = min(len(self.picker_sequence) - 1, int(eased_u * (len(self.picker_sequence) - 1)))
                if new_step != self.picker_step_idx:
                    self.picker_step_idx = new_step
                    self.picker_active_idx = self.picker_sequence[new_step]
                    game.sounds.play("ui_click", volume=0.74, cooldown=0.025)  # type: ignore[attr-defined]
                return

            if not self.picker_locked:
                self.picker_locked = True
                self.picker_step_idx = len(self.picker_sequence) - 1
                self.picker_active_idx = self.target_card_idx
                cy_card = self.origin_y - 110.0
                game.sounds.play("star_ping", volume=0.95, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.origin_x, cy_card, 155.0, WHITE, duration=0.34, width=8, fill_alpha=105)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.origin_x, cy_card, 236.0, (248, 32, 54), duration=0.42, width=8, fill_alpha=88)  # type: ignore[attr-defined]
                game.particles.spawn_asta_antimagic_burst(self.origin_x, cy_card, radius=32.0, heavy=True)  # type: ignore[attr-defined]
                game.particles.add_shake(11.5)  # type: ignore[attr-defined]

            if self.elapsed < self.select_total:
                self._move_asta_to(self.origin_x, self.origin_y + math.sin(self.elapsed * 5.8) * 4.5, dt)
                return

        # PHASE 1+: Execute Selected Asta Anti-Magic / Devil Union Skill!
        t_act = self.elapsed - self.select_total
        if not self.magic_burst_fired:
            self.magic_burst_fired = True
            game.particles.spawn_ring(self.origin_x, self.origin_y, 245.0, (248, 32, 54), duration=0.36, width=9, fill_alpha=88)  # type: ignore[attr-defined]
            game.particles.spawn_ring(self.origin_x, self.origin_y, 175.0, (16, 10, 18), duration=0.30, width=7, fill_alpha=105)  # type: ignore[attr-defined]
            game.particles.add_shake(14.5 if self.is_devil_union else 9.5)  # type: ignore[attr-defined]

        # ------------------------------------------------------------------
        # NORMAL ASTA: DEMON SLAYER SWORD (Colossal Black Sword Overhead Chop!)
        # ------------------------------------------------------------------
        if self.skill_key == "demon_slayer_sword":
            if t_act < 0.56:
                self._move_asta_to(self.slayer_x - self.dir * 76.0, self.slayer_y, dt, rate=11.0)
            else:
                self._move_asta_to(self.slayer_x - self.dir * 60.0, self.slayer_y + 34.0, dt, rate=12.5)

            if t_act >= 0.74 and not self.slayer_impacted:
                self.slayer_impacted = True
                self.slayer_flash = 0.40
                self.slayer_shock_timer = 1.15
                game.sounds.play("asta_demon_slayer_chop", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.add_shake(24.0)  # type: ignore[attr-defined]
                cx_i = self.slayer_x
                game.particles.spawn_ring(cx_i, GROUND_Y - 18.0, 340.0, (242, 32, 54), duration=0.46, width=11, fill_alpha=88)  # type: ignore[attr-defined]
                game.particles.spawn_ring(cx_i, GROUND_Y - 110.0, 235.0, (16, 10, 18), duration=0.38, width=9, fill_alpha=112)  # type: ignore[attr-defined]
                game.particles.spawn_text(cx_i, self.slayer_y - 76.0, "DEMON SLAYER SWORD!", (255, 78, 92), size=28, duration=1.25)  # type: ignore[attr-defined]
                for blk in list(game.blocks):  # type: ignore[attr-defined]
                    if not blk.alive:
                        continue
                    bx, by = float(blk.body.position.x), float(blk.body.position.y)
                    dx_c = abs(bx - cx_i)
                    if dx_c > 360.0:
                        continue
                    eff_mult = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                    ratio = 1.15 if dx_c < 175.0 else 0.62
                    if blk.take_damage(max(180.0, (blk.max_hp * ratio) / eff_mult)):
                        game._destroy_block(blk)  # type: ignore[attr-defined]
                        if random.random() < 0.45:
                            game.particles.spawn_asta_antimagic_burst(bx, by, radius=22.0, heavy=False)  # type: ignore[attr-defined]
                    else:
                        blk.body.activate()
                        push = 1.0 if bx >= cx_i else -1.0
                        blk.body.velocity = (push * random.uniform(180.0, 340.0), random.uniform(-220.0, -70.0))
                for pig in list(game.pigs):  # type: ignore[attr-defined]
                    if not pig.alive:
                        continue
                    px, py = float(pig.body.position.x), float(pig.body.position.y)
                    dx_c = abs(px - cx_i)
                    if dx_c > 380.0:
                        continue
                    pig.panic = True
                    ratio = 1.20 if dx_c < 190.0 else 0.68
                    if pig.take_damage(max(120.0, pig.max_hp * ratio)):
                        game._destroy_pig(pig)  # type: ignore[attr-defined]
                        game.particles.spawn_asta_antimagic_burst(px, py, radius=pig.radius * 1.4, heavy=False)  # type: ignore[attr-defined]

        # ------------------------------------------------------------------
        # DEVIL UNION #1: DEMON-SLASHER INFINITE SLASH EQUINOX!
        # ------------------------------------------------------------------
        elif self.skill_key == "infinite_slash_equinox":
            self._move_asta_to(self.equinox_anchor_x, self.equinox_anchor_y + math.sin(self.elapsed * 7.0) * 5.0, dt, rate=12.0)
            if t_act >= 0.56 and not self.equinox_fired:
                self.equinox_fired = True
                self.equinox_wave_x = self.equinox_anchor_x + self.dir * 86.0
                self.equinox_wave_y = self.equinox_anchor_y
                self.equinox_wave_age = 0.0
                self.equinox_screen_flash = 0.38
                game.sounds.play("asta_equinox_slash", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                game.particles.add_shake(28.0)  # type: ignore[attr-defined]
                game.particles.spawn_ring(self.equinox_wave_x, self.equinox_wave_y, 280.0, (252, 32, 54), duration=0.42, width=10, fill_alpha=92)  # type: ignore[attr-defined]
                game.particles.spawn_text(self.castle_cx, self.equinox_anchor_y - 124.0, "INFINITE SLASH EQUINOX!", (255, 68, 86), size=31, duration=1.40)  # type: ignore[attr-defined]

            if self.equinox_fired:
                prev_wx = self.equinox_wave_x
                self.equinox_wave_age += dt
                wave_spd = 1780.0
                self.equinox_wave_x += self.dir * wave_spd * dt
                x_lo = min(prev_wx, self.equinox_wave_x) - 115.0
                x_hi = max(prev_wx, self.equinox_wave_x) + 115.0

                # Colossal Anti-Magic Equinox Wave cuts clean through EVERY wall & pig across the entire height!
                for blk in list(game.blocks):  # type: ignore[attr-defined]
                    if not blk.alive or id(blk) in self.equinox_hit_blocks:
                        continue
                    bx, by = float(blk.body.position.x), float(blk.body.position.y)
                    if x_lo <= bx <= x_hi:
                        self.equinox_hit_blocks.add(id(blk))
                        eff_mult = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                        if blk.take_damage(max(260.0, (blk.max_hp * 1.45) / eff_mult)):
                            game._destroy_block(blk)  # type: ignore[attr-defined]
                            if random.random() < 0.42:
                                game.particles.spawn_asta_antimagic_burst(bx, by, radius=26.0, heavy=True)  # type: ignore[attr-defined]
                            if len(self.equinox_flashes) < 18:
                                self.equinox_flashes.append([bx, by, random.uniform(-0.35, 0.35), 0.0, 0.40])
                        else:
                            blk.body.activate()
                            blk.body.velocity = (self.dir * 340.0, random.uniform(-200.0, -60.0))

                for pig in list(game.pigs):  # type: ignore[attr-defined]
                    if not pig.alive or id(pig) in self.equinox_hit_pigs:
                        continue
                    px, py = float(pig.body.position.x), float(pig.body.position.y)
                    if x_lo <= px <= x_hi:
                        self.equinox_hit_pigs.add(id(pig))
                        pig.panic = True
                        if pig.take_damage(max(200.0, pig.max_hp * 1.50)):
                            game._destroy_pig(pig)  # type: ignore[attr-defined]
                            game.particles.spawn_asta_antimagic_burst(px, py, radius=pig.radius * 1.6, heavy=True)  # type: ignore[attr-defined]
                            self.equinox_flashes.append([px, py, random.uniform(-0.45, 0.45), 0.0, 0.44])

        # ------------------------------------------------------------------
        # DEVIL UNION #2: DEMON BLACK METEOR (Aerial Homing Lock-On -> Curved Shooting-Star Plunge -> Crater Eruption!)
        # ------------------------------------------------------------------
        elif self.skill_key == "black_meteor":
            # Clear Asta's old dotted parabolic trail so ONLY the blazing Black Meteor flame wake shines!
            if hasattr(self.asta_bird, "trail_points") and self.asta_bird.trail_points:  # type: ignore[attr-defined]
                self.asta_bird.trail_points.clear()  # type: ignore[attr-defined]

            if t_act < 0.60:
                self._move_asta_to(self.meteor_start_x, self.meteor_start_y + math.sin(self.elapsed * 9.5) * 5.0, dt, rate=13.5)
                self.meteor_cur_x = float(getattr(self.asta_bird, "x", self.meteor_start_x))
                self.meteor_cur_y = float(getattr(self.asta_bird, "y", self.meteor_start_y))
                self.meteor_ang = math.atan2(self.meteor_target_y - self.meteor_cur_y, self.meteor_target_x - self.meteor_cur_x)
                if random.random() < 0.45:
                    ang_m = random.uniform(0.0, math.tau)
                    r_m = random.uniform(75.0, 175.0)
                    game.particles.spawn_feathers(
                        self.meteor_cur_x + math.cos(ang_m) * r_m,
                        self.meteor_cur_y + math.sin(ang_m) * r_m,
                        random.choice([(252, 34, 58), (18, 10, 20), (255, 118, 132)]),
                        count=1,
                    )  # type: ignore[attr-defined]
            else:
                if not self.meteor_launched:
                    self.meteor_launched = True
                    self.meteor_cur_x, self.meteor_cur_y = self.meteor_start_x, self.meteor_start_y
                    self.meteor_trail = [(self.meteor_start_x, self.meteor_start_y)]
                    self.meteor_shock_rings.append([self.meteor_start_x, self.meteor_start_y, self.meteor_ang, 0.0, 0.56])
                    game.sounds.play("asta_black_meteor", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                    game.particles.add_shake(24.0)  # type: ignore[attr-defined]
                    game.particles.spawn_ring(self.meteor_start_x, self.meteor_start_y, 240.0, (252, 34, 56), duration=0.38, width=10, fill_alpha=88)  # type: ignore[attr-defined]
                    game.particles.spawn_text(self.meteor_start_x + self.dir * 85.0, self.meteor_start_y - 68.0, "DEMON BLACK METEOR!", (255, 68, 86), size=30, duration=1.35)  # type: ignore[attr-defined]

                dash_t = t_act - 0.60
                dash_dur = 0.64
                if dash_t <= dash_dur:
                    prev_mx, prev_my = self.meteor_cur_x, self.meteor_cur_y
                    u = min(1.0, dash_t / dash_dur)
                    # Accelerating anime meteor plunge curve along quadratic homing bezier!
                    s = u * u * (2.4 - 1.4 * u)
                    s = min(1.0, s)
                    oms = 1.0 - s
                    nx = oms * oms * self.meteor_start_x + 2.0 * oms * s * self.meteor_ctrl_x + s * s * self.meteor_target_x
                    ny = oms * oms * self.meteor_start_y + 2.0 * oms * s * self.meteor_ctrl_y + s * s * self.meteor_target_y
                    if math.hypot(nx - prev_mx, ny - prev_my) > 2.0:
                        self.meteor_ang = math.atan2(ny - prev_my, nx - prev_mx)
                    self.meteor_cur_x, self.meteor_cur_y = nx, ny
                    self._move_asta_to(nx, ny, dt, rate=55.0)
                    self.meteor_trail.append((nx, ny))
                    if len(self.meteor_trail) > 34:
                        self.meteor_trail.pop(0)

                    # Popping supersonic world-space Mach shock rings & Devil Union afterimages along the dive!
                    self.meteor_ring_tick += dt
                    if self.meteor_ring_tick >= 0.11:
                        self.meteor_ring_tick -= 0.11
                        self.meteor_shock_rings.append([nx, ny, self.meteor_ang, 0.0, 0.48])
                        self.meteor_afterimages.append([prev_mx, prev_my, 0.0, 0.34])
                    game.particles.add_shake(13.0)  # type: ignore[attr-defined]

                    # Swept-segment collision crushing everything along the steep diagonal Black Meteor dive!
                    sdx, sdy = nx - prev_mx, ny - prev_my
                    slen_sq = max(1.0, sdx * sdx + sdy * sdy)
                    for blk in list(game.blocks):  # type: ignore[attr-defined]
                        if not blk.alive or id(blk) in self.meteor_hit_blocks:
                            continue
                        bx, by = float(blk.body.position.x), float(blk.body.position.y)
                        proj = max(0.0, min(1.0, ((bx - prev_mx) * sdx + (by - prev_my) * sdy) / slen_sq))
                        cx_p, cy_p = prev_mx + sdx * proj, prev_my + sdy * proj
                        if math.hypot(bx - cx_p, by - cy_p) <= 198.0:
                            self.meteor_hit_blocks.add(id(blk))
                            eff_mult = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                            if blk.take_damage(max(260.0, (blk.max_hp * 1.42) / eff_mult)):
                                game._destroy_block(blk)  # type: ignore[attr-defined]
                                if random.random() < 0.48:
                                    game.particles.spawn_asta_antimagic_burst(bx, by, radius=28.0, heavy=True)  # type: ignore[attr-defined]
                            else:
                                blk.body.activate()
                                blk.body.velocity = (math.cos(self.meteor_ang) * 480.0, -260.0)
                    for pig in list(game.pigs):  # type: ignore[attr-defined]
                        if not pig.alive or id(pig) in self.meteor_hit_pigs:
                            continue
                        px, py = float(pig.body.position.x), float(pig.body.position.y)
                        proj = max(0.0, min(1.0, ((px - prev_mx) * sdx + (py - prev_my) * sdy) / slen_sq))
                        cx_p, cy_p = prev_mx + sdx * proj, prev_my + sdy * proj
                        if math.hypot(px - cx_p, py - cy_p) <= 215.0:
                            self.meteor_hit_pigs.add(id(pig))
                            pig.panic = True
                            if pig.take_damage(max(200.0, pig.max_hp * 1.48)):
                                game._destroy_pig(pig)  # type: ignore[attr-defined]
                                game.particles.spawn_asta_antimagic_burst(px, py, radius=pig.radius * 1.65, heavy=True)  # type: ignore[attr-defined]
                else:
                    if not self.meteor_detonated:
                        self.meteor_detonated = True
                        self.meteor_flash = 0.46
                        self.meteor_crater_timer = 1.38
                        cx_d = self.meteor_target_x
                        cy_d = GROUND_Y - 36.0
                        self.meteor_cur_x, self.meteor_cur_y = cx_d - self.dir * 42.0, cy_d - 34.0
                        game.sounds.play("asta_demon_slayer_chop", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                        game.particles.add_shake(32.0)  # type: ignore[attr-defined]
                        game.particles.spawn_ring(cx_d, GROUND_Y - 14.0, 520.0, (252, 32, 54), duration=0.58, width=14, fill_alpha=92)  # type: ignore[attr-defined]
                        game.particles.spawn_ring(cx_d, GROUND_Y - 18.0, 360.0, (12, 6, 16), duration=0.46, width=11, fill_alpha=128)  # type: ignore[attr-defined]
                        for blk in list(game.blocks):  # type: ignore[attr-defined]
                            if not blk.alive:
                                continue
                            bx, by = float(blk.body.position.x), float(blk.body.position.y)
                            if math.hypot(bx - cx_d, by - cy_d) <= 490.0:
                                eff_mult = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                                if blk.take_damage(max(220.0, (blk.max_hp * 1.25) / eff_mult)):
                                    game._destroy_block(blk)  # type: ignore[attr-defined]
                                    if random.random() < 0.35:
                                        game.particles.spawn_asta_antimagic_burst(bx, by, radius=24.0, heavy=True)  # type: ignore[attr-defined]
                                else:
                                    blk.body.activate()
                                    push = 1.0 if bx >= cx_d else -1.0
                                    blk.body.velocity = (push * random.uniform(260.0, 460.0), random.uniform(-340.0, -140.0))
                        for pig in list(game.pigs):  # type: ignore[attr-defined]
                            if not pig.alive:
                                continue
                            px, py = float(pig.body.position.x), float(pig.body.position.y)
                            if math.hypot(px - cx_d, py - cy_d) <= 510.0:
                                pig.panic = True
                                if pig.take_damage(max(180.0, pig.max_hp * 1.35)):
                                    game._destroy_pig(pig)  # type: ignore[attr-defined]
                                    game.particles.spawn_asta_antimagic_burst(px, py, radius=pig.radius * 1.6, heavy=True)  # type: ignore[attr-defined]
                    # Keep Devil Union Asta planted dramatically beside his buried Demon-Slayer Sword in the meteor crater!
                    self._move_asta_to(self.meteor_target_x - self.dir * 52.0, GROUND_Y - 72.0, dt, rate=18.0)

        # ------------------------------------------------------------------
        # DEVIL UNION #3: DEMON BLACK HURRICANE (Massive Black Tornado hitting Enemies!)
        # ------------------------------------------------------------------
        elif self.skill_key == "black_hurricane":
            if t_act < 0.42:
                self._move_asta_to(self.hurr_start_x, GROUND_Y - 190.0 + math.sin(self.elapsed * 12.0) * 8.0, dt, rate=13.0)
                self.hurr_x = float(getattr(self.asta_bird, "x", self.hurr_start_x))
            else:
                if not self.hurr_started:
                    self.hurr_started = True
                    game.sounds.play("asta_black_hurricane", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                    game.particles.add_shake(24.0)  # type: ignore[attr-defined]
                    game.particles.spawn_ring(self.hurr_start_x, GROUND_Y - 110.0, 290.0, (252, 32, 54), duration=0.45, width=10, fill_alpha=90)  # type: ignore[attr-defined]
                    game.particles.spawn_text(self.castle_cx, GROUND_Y - 385.0, "DEMON BLACK HURRICANE!", (255, 68, 86), size=31, duration=1.45)  # type: ignore[attr-defined]

                ht = t_act - 0.42
                march_dur = 1.72
                u_h = min(1.0, ht / march_dur)
                self.hurr_x = self.hurr_start_x + (self.hurr_end_x - self.hurr_start_x) * u_h
                self._move_asta_to(self.hurr_x, GROUND_Y - 175.0 + math.sin(self.elapsed * 18.0) * 28.0, dt, rate=22.0)
                game.particles.add_shake(12.5)  # type: ignore[attr-defined]

                if ht <= march_dur + 0.14:
                    self.hurr_tick += dt
                    if self.hurr_tick >= 0.075:
                        self.hurr_tick -= 0.075
                        for blk in list(game.blocks):  # type: ignore[attr-defined]
                            if not blk.alive:
                                continue
                            bx, by = float(blk.body.position.x), float(blk.body.position.y)
                            dx_h = abs(bx - self.hurr_x)
                            if dx_h <= 255.0:
                                eff_mult = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                                ratio = 0.44 if dx_h < 145.0 else 0.24
                                if blk.take_damage(max(115.0, (blk.max_hp * ratio) / eff_mult)):
                                    game._destroy_block(blk)  # type: ignore[attr-defined]
                                    if random.random() < 0.32:
                                        game.particles.spawn_asta_antimagic_burst(bx, by, radius=24.0, heavy=True)  # type: ignore[attr-defined]
                                else:
                                    blk.body.activate()
                                    swirl_x = (self.hurr_x - bx) * 1.4 + self.dir * 185.0
                                    blk.body.velocity = (swirl_x, random.uniform(-340.0, -140.0))
                        for pig in list(game.pigs):  # type: ignore[attr-defined]
                            if not pig.alive:
                                continue
                            px, py = float(pig.body.position.x), float(pig.body.position.y)
                            dx_h = abs(px - self.hurr_x)
                            if dx_h <= 275.0:
                                pig.panic = True
                                ratio = 0.50 if dx_h < 155.0 else 0.28
                                if pig.take_damage(max(85.0, pig.max_hp * ratio)):
                                    game._destroy_pig(pig)  # type: ignore[attr-defined]
                                    game.particles.spawn_asta_antimagic_burst(px, py, radius=pig.radius * 1.5, heavy=True)  # type: ignore[attr-defined]

        if self.elapsed >= self.duration:
            self.alive = False

    def _envelope(self) -> float:
        if self.elapsed < self.select_total:
            return 0.0
        t_act = self.elapsed - self.select_total
        if t_act < 0.22:
            return t_act / 0.22
        rem = self.duration - self.elapsed
        if rem < 0.36:
            return max(0.0, rem / 0.36)
        return 1.0

    def _draw_five_leaf_antimagic_circle(
        self,
        surface: pygame.Surface,
        cx: float,
        cy: float,
        radius: float,
        rot: float,
        alpha: float = 1.0,
        tilt_ang: float | None = None,
        foreshorten: float = 1.0,
    ) -> None:
        """Draw Asta's spinning 5-Leaf Black Clover Anti-Magic Rune Circle (flat OR 3D-tilted!)."""
        a_f = max(0.0, min(1.0, float(alpha)))
        if a_f <= 0.03 or radius < 12.0:
            return
        if cx < -radius - 60 or cx > SCREEN_WIDTH + radius + 60:
            return

        pad = int(radius * 1.28) + 12
        sz = pad * 2
        ms = pygame.Surface((sz, sz), pygame.SRCALPHA)
        mc = float(pad)
        t_ca = math.cos(tilt_ang) if tilt_ang is not None else 1.0
        t_sa = math.sin(tilt_ang) if tilt_ang is not None else 0.0
        fs = max(0.18, min(1.0, float(foreshorten)))

        def proj(lx: float, ly: float) -> tuple[float, float]:
            px = lx * fs
            py = ly
            return (mc + px * t_ca - py * t_sa, mc + px * t_sa + py * t_ca)

        for r_fac, col, al, w in (
            (1.09, (226, 22, 46), int(58 * a_f), 10),
            (1.00, (14, 8, 18), int(235 * a_f), 6),
            (1.00, (252, 34, 56), int(235 * a_f), 2),
            (0.84, (255, 86, 102), int(185 * a_f), 2),
            (0.60, (18, 10, 22), int(210 * a_f), 3),
            (0.60, (248, 36, 58), int(175 * a_f), 1),
        ):
            ring_pts = [proj(math.cos(k * math.tau / 36.0) * radius * r_fac, math.sin(k * math.tau / 36.0) * radius * r_fac) for k in range(36)]
            pygame.draw.polygon(ms, (*col, max(0, min(255, al))), ring_pts, w)

        # 15 rotating Anti-Magic rune ticks
        for k in range(15):
            ang = rot + k * (math.tau / 15.0)
            p1 = proj(math.cos(ang) * radius * 0.84, math.sin(ang) * radius * 0.84)
            p2 = proj(math.cos(ang) * radius * 1.00, math.sin(ang) * radius * 1.00)
            pygame.draw.line(ms, (255, 118, 132, max(0, min(255, int(215 * a_f)))), p1, p2, 2)

        # Inscribed Pentagram star inside the 5-leaf Anti-Magic circle!
        star_pts = [proj(math.cos(rot + ((k * 2) % 5) * (math.tau / 5.0)) * radius * 0.83, math.sin(rot + ((k * 2) % 5) * (math.tau / 5.0)) * radius * 0.83) for k in range(5)]
        pygame.draw.polygon(ms, (248, 32, 54, max(0, min(255, int(175 * a_f)))), star_pts, 2)

        # Central 5-Leaf Black Clover!
        cl_sz = radius * 0.44
        for k in range(5):
            ang = rot * 0.7 + k * (math.tau / 5.0) - math.pi * 0.5
            ca, sa = math.cos(ang), math.sin(ang)
            px_v, py_v = -sa, ca
            lcx, lcy = ca * (cl_sz * 0.54), sa * (cl_sz * 0.54)
            leaf = [
                proj(ca * (cl_sz * 0.08), sa * (cl_sz * 0.08)),
                proj(lcx - ca * (cl_sz * 0.14) + px_v * (cl_sz * 0.36), lcy - sa * (cl_sz * 0.14) + py_v * (cl_sz * 0.36)),
                proj(lcx + ca * (cl_sz * 0.44) + px_v * (cl_sz * 0.22), lcy + sa * (cl_sz * 0.44) + py_v * (cl_sz * 0.22)),
                proj(lcx + ca * (cl_sz * 0.26), lcy + sa * (cl_sz * 0.26)),
                proj(lcx + ca * (cl_sz * 0.44) - px_v * (cl_sz * 0.22), lcy + sa * (cl_sz * 0.44) - py_v * (cl_sz * 0.22)),
                proj(lcx - ca * (cl_sz * 0.14) - px_v * (cl_sz * 0.36), lcy - sa * (cl_sz * 0.14) - py_v * (cl_sz * 0.36)),
            ]
            pygame.draw.polygon(ms, (16, 8, 18, max(0, min(255, int(205 * a_f)))), leaf)
            pygame.draw.polygon(ms, (255, 58, 76, max(0, min(255, int(235 * a_f)))), leaf, 2)

        surface.blit(ms, (int(cx - pad), int(cy - pad)))

    def _draw_black_red_bolt(
        self,
        surf: pygame.Surface,
        p0: tuple[float, float],
        p1: tuple[float, float],
        seed: int,
        width: int = 4,
        alpha: int = 235,
        jitter: float = 28.0,
    ) -> None:
        """Draw a jagged 3-layer Obsidian-Black & Blazing Crimson Anti-Magic Thunder Bolt."""
        a_cl = max(0, min(255, int(alpha)))
        if a_cl <= 8:
            return
        rng = random.Random(seed)
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        dist = max(1.0, math.hypot(dx, dy))
        nx, ny = -dy / dist, dx / dist
        segs = max(4, min(12, int(dist / 38.0)))
        pts = [p0]
        for k in range(1, segs):
            f = k / float(segs)
            off = rng.uniform(-jitter, jitter)
            pts.append((p0[0] + dx * f + nx * off, p0[1] + dy * f + ny * off))
        pts.append(p1)
        pygame.draw.lines(surf, (10, 6, 14, a_cl), False, pts, width + 4)
        pygame.draw.lines(surf, (252, 28, 52, a_cl), False, pts, max(2, width))
        pygame.draw.lines(surf, (255, 226, 232, min(255, a_cl)), False, pts, max(1, width // 3))

    def _draw_demon_slayer_sword(
        self,
        surf: pygame.Surface,
        hx: float,
        hy: float,
        ang: float,
        blade_len: float,
        anim_time: float,
        devil_union: bool = False,
        scale: float = 1.0,
    ) -> None:
        """Draw Asta's iconic weathered Black Clover Demon-Slayer Buster-Cleaver w/ Anti-Magic flame shroud & glowing glyphs!"""
        ca, sa = math.cos(ang), math.sin(ang)
        px_v, py_v = -sa, ca
        bw = (29.0 if devil_union else 25.0) * scale

        # 1. Organic billowing Obsidian-Black & Blazing Crimson Anti-Magic Flame Shroud licking off the blade!
        for mult_w, col_fl in (
            (1.92, (238, 22, 46, 74 if devil_union else 54)),
            (1.48, (14, 6, 18, 128 if devil_union else 92)),
        ):
            sh_l, sh_r = [], []
            for k in range(20):
                u = k / 19.0
                d = 26.0 * scale + u * (blade_len - 12.0 * scale)
                wave = math.sin(u * 18.0 - anim_time * 26.0) * (12.0 * scale)
                hw = bw * (mult_w - u * 0.35) + abs(wave) * (0.65 if devil_union else 0.45)
                sh_l.append((hx + ca * d + px_v * hw, hy + sa * d + py_v * hw))
                sh_r.append((hx + ca * d - px_v * hw, hy + sa * d - py_v * hw))
            tip_out = (hx + ca * (blade_len + 30.0 * scale), hy + sa * (blade_len + 30.0 * scale))
            pygame.draw.polygon(surf, col_fl, sh_l + [tip_out] + list(reversed(sh_r)))

        # 2. Colossal Weathered Broad Iron Buster-Cleaver Blade (Gunmetal metallic bevels + pitch-black center face!)
        tip = (hx + ca * blade_len, hy + sa * blade_len)
        base_c = (hx + ca * 28.0 * scale, hy + sa * 28.0 * scale)
        # Authentic weathered iron silhouette with subtle battle-nicks along the wide cutting bevels!
        bevel_l = [
            (base_c[0] + px_v * bw, base_c[1] + py_v * bw),
            (hx + ca * (blade_len * 0.38) + px_v * (bw * 0.98), hy + sa * (blade_len * 0.38) + py_v * (bw * 0.98)),
            (hx + ca * (blade_len * 0.41) + px_v * (bw * 0.85), hy + sa * (blade_len * 0.41) + py_v * (bw * 0.85)),
            (hx + ca * (blade_len * 0.44) + px_v * (bw * 0.96), hy + sa * (blade_len * 0.44) + py_v * (bw * 0.96)),
            (hx + ca * (blade_len * 0.78) + px_v * (bw * 0.88), hy + sa * (blade_len * 0.78) + py_v * (bw * 0.88)),
        ]
        bevel_r = [
            (hx + ca * (blade_len * 0.78) - px_v * (bw * 0.88), hy + sa * (blade_len * 0.78) - py_v * (bw * 0.88)),
            (hx + ca * (blade_len * 0.62) - px_v * (bw * 0.92), hy + sa * (blade_len * 0.62) - py_v * (bw * 0.92)),
            (hx + ca * (blade_len * 0.59) - px_v * (bw * 0.80), hy + sa * (blade_len * 0.59) - py_v * (bw * 0.80)),
            (hx + ca * (blade_len * 0.56) - px_v * (bw * 0.94), hy + sa * (blade_len * 0.56) - py_v * (bw * 0.94)),
            (base_c[0] - px_v * bw, base_c[1] - py_v * bw),
        ]
        outer_poly = bevel_l + [tip] + bevel_r
        # Metallic gunmetal-silver bevel edge (light upper facet, darker lower facet)
        pygame.draw.polygon(surf, (88, 86, 102, 252), outer_poly)
        pygame.draw.polygon(surf, (52, 50, 64, 252), [base_c, tip] + bevel_r)
        # Pitch-black weathered iron inner face!
        in_bw = bw * 0.64
        in_poly = [
            (base_c[0] + px_v * in_bw, base_c[1] + py_v * in_bw),
            (hx + ca * (blade_len * 0.74) + px_v * (in_bw * 0.80), hy + sa * (blade_len * 0.74) + py_v * (in_bw * 0.80)),
            (hx + ca * (blade_len * 0.88), hy + sa * (blade_len * 0.88)),
            (hx + ca * (blade_len * 0.74) - px_v * (in_bw * 0.80), hy + sa * (blade_len * 0.74) - py_v * (in_bw * 0.80)),
            (base_c[0] - px_v * in_bw, base_c[1] - py_v * in_bw),
        ]
        pygame.draw.polygon(surf, (14, 12, 20, 254), in_poly)
        # Crisp crimson Anti-Magic energy edge sheen + 3 glowing Anti-Magic arcane glyphs along the black fuller!
        pygame.draw.polygon(surf, (248, 36, 58, 232) if devil_union else (196, 36, 54, 215), outer_poly, max(2, int(2.2 * scale)))
        pygame.draw.line(surf, (248, 32, 54, 238), (hx + ca * 36.0 * scale, hy + sa * 36.0 * scale), (hx + ca * (blade_len - 26.0 * scale), hy + sa * (blade_len - 26.0 * scale)), max(2, int(3.5 * scale)))
        for gf in (0.28, 0.48, 0.68):
            gx_b = hx + ca * (blade_len * gf)
            gy_b = hy + sa * (blade_len * gf)
            gs = 7.5 * scale
            g_dia = [(gx_b + ca * gs, gy_b + sa * gs), (gx_b + px_v * (gs * 0.55), gy_b + py_v * (gs * 0.55)), (gx_b - ca * gs, gy_b - sa * gs), (gx_b - px_v * (gs * 0.55), gy_b - py_v * (gs * 0.55))]
            pygame.draw.polygon(surf, (255, 62, 82, 240), g_dia)
            pygame.draw.circle(surf, (255, 228, 232, 245), (int(gx_b), int(gy_b)), max(1, int(2.2 * scale)))

        # Sleek razor black-red lightning crackling along the cutting edge!
        tick_s = int(anim_time * 15.0)
        self._draw_black_red_bolt(surf, bevel_l[0], tip, tick_s * 131 + 17, width=max(2, int(2.5 * scale)), alpha=225, jitter=12.0 * scale)

        # Heavy Ornate Weathered Iron Four-Point Crossguard & Wrapped Two-Handed Hilt!
        hilt_end = (hx - ca * 60.0 * scale, hy - sa * 60.0 * scale)
        pygame.draw.line(surf, (16, 12, 20, 255), (hx, hy), hilt_end, max(8, int(11 * scale)))
        # Crossed leather hilt wrap straps
        for wf in (12.0, 24.0, 36.0, 48.0):
            wp = (hx - ca * wf * scale, hy - sa * wf * scale)
            pygame.draw.line(surf, (198, 34, 52, 245), (wp[0] + px_v * 5 * scale, wp[1] + py_v * 5 * scale), (wp[0] - px_v * 5 * scale, wp[1] - py_v * 5 * scale), max(2, int(2.4 * scale)))
        # Chunky beveled iron pommel
        pom_pts = [
            (hilt_end[0] + px_v * 9 * scale, hilt_end[1] + py_v * 9 * scale),
            (hilt_end[0] - ca * 12 * scale, hilt_end[1] - sa * 12 * scale),
            (hilt_end[0] - px_v * 9 * scale, hilt_end[1] - py_v * 9 * scale),
            (hilt_end[0] + ca * 6 * scale, hilt_end[1] + sa * 6 * scale),
        ]
        pygame.draw.polygon(surf, (44, 42, 54, 255), pom_pts)
        pygame.draw.polygon(surf, (242, 38, 58, 245), pom_pts, 2)
        # Ornate heavy iron crossguard with angled winged tips & central crimson rivet!
        gw = bw * 1.66
        g_pts = [
            (hx + ca * 6.0 * scale + px_v * (gw * 0.86), hy + sa * 6.0 * scale + py_v * (gw * 0.86)),
            (hx + ca * 18.0 * scale + px_v * gw, hy + sa * 18.0 * scale + py_v * gw),
            (hx + ca * 30.0 * scale + px_v * (gw * 0.88), hy + sa * 30.0 * scale + py_v * (gw * 0.88)),
            (hx + ca * 34.0 * scale, hy + sa * 34.0 * scale),
            (hx + ca * 30.0 * scale - px_v * (gw * 0.88), hy + sa * 30.0 * scale - py_v * (gw * 0.88)),
            (hx + ca * 18.0 * scale - px_v * gw, hy + sa * 18.0 * scale - py_v * gw),
            (hx + ca * 6.0 * scale - px_v * (gw * 0.86), hy + sa * 6.0 * scale - py_v * (gw * 0.86)),
        ]
        pygame.draw.polygon(surf, (28, 26, 36, 255), g_pts)
        pygame.draw.polygon(surf, (112, 108, 126, 245), g_pts, 2)
        gc_pt = (int(hx + ca * 19.0 * scale), int(hy + sa * 19.0 * scale))
        pygame.draw.circle(surf, (252, 38, 58, 255), gc_pt, max(3, int(5 * scale)))
        pygame.draw.circle(surf, (255, 228, 232, 255), gc_pt, max(1, int(2 * scale)))

    def _draw_demon_slasher_katana(
        self,
        surf: pygame.Surface,
        hx: float,
        hy: float,
        ang: float,
        blade_len: float,
        anim_time: float,
    ) -> None:
        """Draw Asta's inherited obsidian-black & blazing crimson Anti-Magic Demon-Slasher Katana!"""
        ca, sa = math.cos(ang), math.sin(ang)
        px_v, py_v = -sa, ca

        # Graceful curved katana spine + blazing crimson-black Anti-Magic flame edge!
        edge_pts, spine_pts, aura_pts = [], [], []
        for k in range(20):
            u = k / 19.0
            d = 18.0 + u * blade_len
            curve = (u * u) * 26.0 * (1.0 if self.dir > 0 else -1.0)
            w_b = 11.0 * (1.0 - u * 0.55)
            cx_k = hx + ca * d + px_v * curve
            cy_k = hy + sa * d + py_v * curve
            edge_pts.append((cx_k + px_v * w_b, cy_k + py_v * w_b))
            spine_pts.append((cx_k - px_v * (w_b * 0.55), cy_k - py_v * (w_b * 0.55)))
            fl = math.sin(u * 16.0 - anim_time * 30.0) * 14.0
            aura_pts.append((cx_k + px_v * (w_b + 18.0 + abs(fl)), cy_k + py_v * (w_b + 18.0 + abs(fl))))

        tip_p = (hx + ca * (blade_len + 26.0) + px_v * (28.0 * (1.0 if self.dir > 0 else -1.0)), hy + sa * (blade_len + 26.0) + py_v * (28.0 * (1.0 if self.dir > 0 else -1.0)))
        pygame.draw.polygon(surf, (242, 22, 46, 118), aura_pts + [tip_p] + list(reversed(spine_pts)))
        pygame.draw.polygon(surf, (12, 8, 18, 252), edge_pts + [tip_p] + list(reversed(spine_pts)))
        pygame.draw.lines(surf, (252, 34, 58, 255), False, edge_pts + [tip_p], 4)
        pygame.draw.lines(surf, (255, 232, 236, 250), False, edge_pts[2:] + [tip_p], 2)

        tick_k = int(anim_time * 16.0)
        self._draw_black_red_bolt(surf, (hx + ca * 24.0, hy + sa * 24.0), tip_p, tick_k * 211 + 9, width=3, alpha=235, jitter=16.0)

        # Katana Tsuba & Diamond-Wrapped Hilt!
        hilt_end = (hx - ca * 54.0, hy - sa * 54.0)
        pygame.draw.line(surf, (14, 10, 18, 255), (hx, hy), hilt_end, 9)
        pygame.draw.line(surf, (242, 32, 54, 255), (hx, hy), hilt_end, 3)
        t_p1 = (hx + ca * 14.0 + px_v * 20.0, hy + sa * 14.0 + py_v * 20.0)
        t_p2 = (hx + ca * 14.0 - px_v * 20.0, hy + sa * 14.0 - py_v * 20.0)
        pygame.draw.line(surf, (18, 12, 22, 255), t_p1, t_p2, 9)
        pygame.draw.line(surf, GOLD, t_p1, t_p2, 3)

    def draw_backdrop(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        if self.elapsed < self.select_total:
            sel_env = min(1.0, self.elapsed / 0.22)
            veil = _next_fs_rgba()
            veil.fill((16, 4, 10, int(138 * sel_env)))
            surface.blit(veil, (0, 0))
            return

        env = self._envelope()
        if env <= 0.01:
            return

        sky = _next_fs_rgba()
        if self.is_devil_union:
            # Intense Crimson-Obsidian Anti-Magic Sky Sanctuary + crackling black-red embers & distant lightning!
            sky.fill((18, 4, 10, int(176 * env)))
            for mx, my, sr, ph in self.ember_motes:
                rx = (mx + anim_time * (230.0 if self.dir > 0 else -230.0)) % SCREEN_WIDTH
                ry = my + math.sin(anim_time * 5.2 + ph) * 14.0
                a = max(0, min(255, int(215 * env * (0.50 + 0.50 * math.sin(anim_time * 6.0 + ph)))))
                col = (252, 36, 58, a) if (int(ph * 10) % 3 != 0) else (16, 10, 20, a)
                pygame.draw.line(sky, col, (int(rx), int(ry)), (int(rx + self.dir * (20 + sr * 5)), int(ry)), max(2, int(sr * 0.65)))
            # Subtle crackling background red-black Anti-Magic sky thunder!
            tick_bg = int(anim_time * 10.0)
            for bi in range(2):
                bx0 = ((bi * 540 + tick_bg * 97) % (SCREEN_WIDTH - 200)) + 100
                self._draw_black_red_bolt(sky, (bx0, 120), (bx0 + (80 if bi == 0 else -90), 340), tick_bg * 53 + bi * 19, width=2, alpha=int(95 * env), jitter=26.0)
        else:
            # Dramatic dark-crimson Anti-Magic tension veil for Normal Asta's Demon Slayer Sword!
            sky.fill((18, 8, 14, int(102 * env)))
            for mx, my, sr, ph in self.ember_motes[:32]:
                rx = (mx + anim_time * 165.0) % SCREEN_WIDTH
                a = max(0, min(255, int(165 * env)))
                pygame.draw.line(sky, (242, 46, 66, a), (int(rx), int(my)), (int(rx + 18), int(my)), 2)
        surface.blit(sky, (0, 0))

    def _draw_single_asta_card(
        self,
        surface: pygame.Surface,
        cx: float,
        cy: float,
        card_idx: int,
        scale: float,
        highlighted: bool,
        locked_winner: bool,
        alpha: int,
        anim_time: float,
    ) -> None:
        if alpha <= 6:
            return
        w = int(round(98 * scale))
        h = int(round(122 * scale))
        pad = 26

        specs = [
            ((252, 42, 64), (22, 8, 16), "INFINITE SLASH", "EQUINOX", "ANTI-MAGIC"),
            ((255, 88, 62), (26, 10, 14), "DEMON BLACK", "METEOR", "DEVIL UNION"),
            ((232, 34, 88), (20, 8, 22), "DEMON BLACK", "HURRICANE", "DEVIL UNION"),
        ]
        accent, bg_col, line1, line2, rarity = specs[card_idx]
        card_s, mx, my, ex, ey = _draw_ornate_skill_card_shell(
            w, h, pad, accent, bg_col, highlighted, locked_winner, anim_time,
            card_seed=card_idx + 41, emblem_y_frac=0.39, rarity_label="" if locked_winner else rarity,
            show_pointer=(highlighted and not locked_winner),
        )
        er = max(13, int(20 * scale))
        if card_idx == 0:
            # EQUINOX: Curved Obsidian-Crimson Katana + blazing crescent slash!
            pygame.draw.arc(card_s, (252, 42, 64), (ex - er, ey - er, er * 2, er * 2), -1.1, 1.1, 4)
            pygame.draw.line(card_s, (16, 10, 18), (ex - er + 2, ey + er - 3), (ex + er - 2, ey - er + 2), 6)
            pygame.draw.line(card_s, (255, 78, 92), (ex - er + 2, ey + er - 3), (ex + er - 2, ey - er + 2), 2)
            pygame.draw.line(card_s, GOLD, (ex - int(er * 0.52), ey + int(er * 0.14)), (ex - int(er * 0.12), ey + int(er * 0.54)), 3)
        elif card_idx == 1:
            # BLACK METEOR: Blazing black-crimson meteor comet + broad Demon-Slayer Sword!
            pygame.draw.polygon(card_s, (242, 32, 54), [(ex + er + 3, ey), (ex - er, ey - int(er * 0.65)), (ex - er + 6, ey), (ex - er, ey + int(er * 0.65))])
            pygame.draw.polygon(card_s, (16, 10, 18), [(ex + er, ey), (ex - int(er * 0.5), ey - int(er * 0.34)), (ex - int(er * 0.5), ey + int(er * 0.34))])
            pygame.draw.line(card_s, WHITE, (ex - int(er * 0.4), ey), (ex + er, ey), 2)
        else:
            # BLACK HURRICANE: Swirling towering obsidian-crimson tornado funnel!
            pygame.draw.polygon(card_s, (16, 10, 20), [(ex - er, ey - er + 3), (ex + er, ey - er + 3), (ex + 5, ey + er), (ex - 5, ey + er)])
            for yi, rw in ((-10, er), (-2, int(er * 0.72)), (6, int(er * 0.44))):
                pygame.draw.ellipse(card_s, (252, 42, 64), (ex - rw, ey + yi - 4, rw * 2, 8), 2)

        f1 = get_font(max(8, int(round(9 * scale))), bold=True)
        f2 = get_font(max(9, int(round(11 * scale))), bold=True)
        t1 = render_outlined_text(line1, f1, WHITE if (highlighted or locked_winner) else (238, 206, 212), outline_color=(14, 6, 10), outline_width=1)
        t2 = render_outlined_text(line2, f2, accent if not locked_winner else GOLD, outline_color=(14, 6, 10), outline_width=1)
        card_s.blit(t1, t1.get_rect(center=(mx, pad + int(h * 0.72))))
        card_s.blit(t2, t2.get_rect(center=(mx, pad + int(h * 0.88))))

        if alpha < 255:
            card_s.set_alpha(max(0, min(255, alpha)))
        surface.blit(card_s, card_s.get_rect(center=(int(cx), int(cy))))

    def _draw_overhead_3card_picker(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.is_devil_union or self.elapsed >= self.select_total + 0.16:
            return
        gx = self.origin_x - cam_x
        gy = self.origin_y
        if gx < -320 or gx > SCREEN_WIDTH + 320:
            return

        intro = min(1.0, self.elapsed / 0.18)
        intro_ease = 1.0 - (1.0 - intro) ** 3
        locked = self.elapsed >= self.select_spin_dur
        lock_t = max(0.0, (self.elapsed - self.select_spin_dur) / max(0.01, self.select_lock_dur)) if locked else 0.0
        post_fade = max(0.0, 1.0 - max(0.0, self.elapsed - self.select_total) / 0.16)

        spacing = 112.0 * intro_ease
        base_y = gy - 114.0 * intro_ease - 14.0

        # Spinning 5-Leaf Anti-Magic Circle radiating behind Devil Union Asta!
        self._draw_five_leaf_antimagic_circle(surface, gx, gy, 76.0 * intro_ease, -anim_time * 2.5, alpha=0.80 * post_fade)

        # Crackling crimson lightning tethers rising from Devil Union Asta to the 3 cards (direct draw!)
        tick_t = int(anim_time * 14.0)
        for i in range(3):
            off = i - 1.0
            cx = gx + off * spacing
            cy = base_y + abs(off) * 9.0
            if locked and i != self.target_card_idx:
                continue
            is_act = i == self.picker_active_idx
            a_t = max(0, min(255, int((230 if is_act else 110) * post_fade)))
            if is_act:
                self._draw_black_red_bolt(surface, (gx, gy - 24), (cx, cy + 44), tick_t * 37 + i, width=3, alpha=a_t, jitter=9.0)
            else:
                pygame.draw.line(surface, (int(168 * post_fade), int(36 * post_fade), int(52 * post_fade)), (int(gx), int(gy - 24)), (int(cx), int(cy + 44)), 2)

        # Header pill above the 3 Devil Union cards!
        hdr_a = int(255 * intro_ease * post_fade)
        if hdr_a > 12:
            pill_w, pill_h = 374, 26
            pill = pygame.Surface((pill_w, pill_h), pygame.SRCALPHA)
            pygame.draw.rect(pill, (18, 6, 12, int(242 * (hdr_a / 255.0))), (0, 0, pill_w, pill_h), border_radius=9)
            pygame.draw.rect(pill, (252, 42, 64, hdr_a), (0, 0, pill_w, pill_h), 2, border_radius=9)
            names_map = {
                "infinite_slash_equinox": "DEVIL UNION: INFINITE SLASH EQUINOX!",
                "black_meteor": "DEVIL UNION: DEMON BLACK METEOR!",
                "black_hurricane": "DEVIL UNION: DEMON BLACK HURRICANE!",
            }
            lbl_txt = "LIMITED COLLAB  •  COSMIC BIRD X BLACK CLOVER" if not locked else names_map.get(self.skill_key, "DEVIL UNION!")
            lbl_c = GOLD if locked else (255, 92, 108)
            lt = render_outlined_text(lbl_txt, get_font(12, bold=True), lbl_c, outline_color=(12, 4, 8), outline_width=1)
            pill.blit(lt, lt.get_rect(center=(pill_w // 2, pill_h // 2)))
            surface.blit(pill, pill.get_rect(center=(int(gx), int(base_y - 80))))

        order = [i for i in range(3) if i != self.picker_active_idx] + [self.picker_active_idx]
        for i in order:
            is_active = i == self.picker_active_idx
            is_winner_locked = locked and (i == self.target_card_idx)
            off = i - 1.0
            cx = gx + off * spacing
            cy = base_y + abs(off) * 9.0
            if locked:
                if is_winner_locked:
                    move_e = min(1.0, lock_t / 0.45)
                    move_e = 1.0 - (1.0 - move_e) ** 3
                    cx = cx + (gx - cx) * move_e
                    cy = cy + ((gy - 114.0) - cy) * move_e
                    scale = 1.12 + 0.16 * math.sin(min(1.0, lock_t) * math.pi * 0.8)
                    alpha = int(255 * post_fade)
                else:
                    scale = max(0.55, 0.86 - lock_t * 0.25)
                    alpha = int(max(0.0, 1.0 - lock_t * 2.4) * 185 * post_fade)
            else:
                bob = math.sin(anim_time * 8.4 + i * 1.6) * 3.2
                cy += (-10.0 if is_active else 2.0) + bob
                scale = (1.10 if is_active else 0.88) * intro_ease
                alpha = int((255 if is_active else 190) * intro_ease)
            self._draw_single_asta_card(surface, cx, cy, i, scale, is_active, is_winner_locked, alpha, anim_time)

        if not locked and intro_ease > 0.7:
            a_off = self.picker_active_idx - 1.0
            px = int(gx + a_off * spacing)
            py = int(base_y - 64)
            pygame.draw.polygon(surface, GOLD, [(px - 7, py - 8), (px + 7, py - 8), (px, py + 2)])
            pygame.draw.polygon(surface, WHITE, [(px - 7, py - 8), (px + 7, py - 8), (px, py + 2)], 1)

    def _draw_demon_slayer_chop(self, surface: pygame.Surface, cam_x: float, anim_time: float, t_act: float) -> None:
        ab = self.asta_bird
        sx = float(ab.x) - cam_x  # type: ignore[attr-defined]
        sy = float(ab.y)  # type: ignore[attr-defined]

        mc_a = min(1.0, t_act / 0.22) if t_act < 1.15 else max(0.0, 1.0 - (t_act - 1.15) / 0.50)
        self._draw_five_leaf_antimagic_circle(surface, sx + self.dir * 22.0, sy, 114.0, -anim_time * 2.4, alpha=0.82 * mc_a)

        # Hoist cleanly below the top banner (-1.58 rad) -> bone-rattling downward cleave (+1.08 rad)!
        if t_act < 0.56:
            u = t_act / 0.56
            e = 1.0 - (1.0 - u) ** 2.4
            ang = (-0.68 - 0.90 * e) if self.dir > 0 else (math.pi + 0.68 + 0.90 * e)
            swing_prog = 0.0
        else:
            swing_prog = min(1.0, (t_act - 0.56) / 0.22)
            e = swing_prog * swing_prog * (3.0 - 2.0 * swing_prog)
            a0, a1 = (-1.58, 1.08) if self.dir > 0 else (math.pi + 1.58, math.pi - 1.08)
            ang = a0 + (a1 - a0) * e

        hx, hy = sx + self.dir * 20.0, sy

        # 1. Ground-Splitting Anti-Magic Shockwave Fissure + Twin Erupting Black-Crimson Shock Plumes!
        if self.slayer_shock_timer > 0.0:
            tu = self.slayer_shock_timer / 1.15
            rise_s = min(1.0, (1.15 - self.slayer_shock_timer) / 0.16)
            fade = min(1.0, tu / 0.45) * rise_s
            cx_imp = self.slayer_x - cam_x
            if -380 <= cx_imp <= SCREEN_WIDTH + 380 and fade > 0.02:
                sh_s = _next_fs_rgba()
                # Twin erupting jagged obsidian-crimson Anti-Magic shock plumes flanking the slam!
                for side in (-1.0, 1.0):
                    px_p = cx_imp + side * (78.0 + (1.0 - tu) * 120.0)
                    ph_p = (260.0 + (1.0 - tu) * 110.0) * rise_s
                    pl_poly = [
                        (px_p - 52.0 * fade, GROUND_Y),
                        (px_p - 18.0 * fade + side * 24.0, GROUND_Y - ph_p * 0.65),
                        (px_p + side * 42.0, GROUND_Y - ph_p),
                        (px_p + 28.0 * fade + side * 12.0, GROUND_Y - ph_p * 0.45),
                        (px_p + 48.0 * fade, GROUND_Y),
                    ]
                    pygame.draw.polygon(sh_s, (238, 22, 46, max(0, min(255, int(74 * fade)))), pl_poly)
                    pygame.draw.polygon(sh_s, (14, 6, 16, max(0, min(255, int(195 * fade)))), [(x * 0.72 + px_p * 0.28, y) for x, y in pl_poly])
                fw = int(265.0 * fade)
                pygame.draw.ellipse(sh_s, (14, 6, 18, max(0, min(255, int(205 * fade)))), (int(cx_imp - fw), int(GROUND_Y - 24), max(8, fw * 2), 44))
                pygame.draw.ellipse(sh_s, (252, 32, 54, max(0, min(255, int(225 * fade)))), (int(cx_imp - fw * 0.74), int(GROUND_Y - 14), max(6, int(fw * 1.48)), 24))
                tick_sh = int(anim_time * 15.0)
                for bi in range(4):
                    ox_b = cx_imp + (bi - 1.5) * 105.0
                    self._draw_black_red_bolt(sh_s, (cx_imp, GROUND_Y - 12), (ox_b, GROUND_Y - 255.0 * fade), tick_sh * 71 + bi * 23, width=3, alpha=int(225 * fade), jitter=20.0)
                surface.blit(sh_s, (0, 0))

        # 2. Alpha-Blended Obsidian-Black Core + Blazing Crimson Rim Overhead Cleave Crescent!
        if 0.04 < swing_prog <= 1.0 and t_act < 1.32:
            c_fade = max(0.0, 1.0 - max(0.0, t_act - 0.80) / 0.52)
            arc_s = pygame.Surface((620, 620), pygame.SRCALPHA)
            ac = 310
            a_st = -1.58 if self.dir > 0 else (math.pi + 1.58)
            for r_out, thick_m, col_c in (
                (278.0, 118.0, (242, 22, 46, max(0, min(255, int(86 * c_fade))))),
                (268.0, 82.0, (12, 6, 16, max(0, min(255, int(218 * c_fade))))),
                (260.0, 34.0, (252, 34, 58, max(0, min(255, int(215 * c_fade))))),
            ):
                out_p, in_p = [], []
                for k in range(25):
                    f = k / 24.0
                    a = a_st + (ang - a_st) * f
                    taper = math.sin(f * math.pi) ** 0.72 * (0.25 + 0.75 * f)
                    out_p.append((ac + math.cos(a) * r_out, ac + math.sin(a) * r_out))
                    in_p.append((ac + math.cos(a) * (r_out - thick_m * taper), ac + math.sin(a) * (r_out - thick_m * taper)))
                pygame.draw.polygon(arc_s, col_c, out_p + list(reversed(in_p)))
            lead_p = [(ac + math.cos(a_st + (ang - a_st) * (k / 24.0)) * 264.0, ac + math.sin(a_st + (ang - a_st) * (k / 24.0)) * 264.0) for k in range(25)]
            pygame.draw.lines(arc_s, (255, 232, 236, max(0, min(255, int(248 * c_fade)))), False, lead_p, 4)
            surface.blit(arc_s, (int(hx - ac), int(hy - ac)))

        # 3. Colossal Weathered Demon-Slayer Buster-Cleaver!
        sw_s = _next_fs_rgba()
        self._draw_demon_slayer_sword(sw_s, hx, hy, ang, blade_len=240.0, anim_time=anim_time, devil_union=False, scale=1.06)
        surface.blit(sw_s, (0, 0))

        if self.slayer_flash > 0.0:
            fl = self.slayer_flash / 0.40
            fl_s = _next_fs_rgba()
            fl_s.fill((252, 42, 64, max(0, min(255, int(72 * fl)))))
            surface.blit(fl_s, (0, 0))

    def _draw_infinite_slash_equinox(self, surface: pygame.Surface, cam_x: float, anim_time: float, t_act: float) -> None:
        ab = self.asta_bird
        sx = float(ab.x) - cam_x  # type: ignore[attr-defined]
        sy = float(ab.y)  # type: ignore[attr-defined]

        # Giant spinning 5-Leaf Anti-Magic Circle radiating behind Devil Union Asta!
        mc_a = min(1.0, t_act / 0.22) if t_act < 1.7 else max(0.0, 1.0 - (t_act - 1.7) / 0.55)
        self._draw_five_leaf_antimagic_circle(surface, sx, sy, 108.0, -anim_time * 3.2, alpha=0.86 * mc_a)

        # Wind-up iaijutsu katana guard (0.0 -> 0.56s) -> Blinding sweep (0.56 -> 0.80s) -> Follow-through!
        if t_act < 0.56:
            u = t_act / 0.56
            e = 1.0 - (1.0 - u) ** 2.4
            ang = (-1.10 - 1.25 * e) if self.dir > 0 else (math.pi + 1.10 + 1.25 * e)
            swing_prog = 0.0
        else:
            swing_prog = min(1.0, (t_act - 0.56) / 0.20)
            e = 1.0 - (1.0 - swing_prog) ** 3
            a0, a1 = (-2.35, 1.38) if self.dir > 0 else (math.pi + 2.35, math.pi - 1.38)
            ang = a0 + (a1 - a0) * e

        hx, hy = sx + self.dir * 22.0, sy + 4.0
        fx_s = _next_fs_rgba()

        # 1. Blinding Katana Swing Arc during slash!
        if 0.02 < swing_prog < 1.0 and t_act < 1.02:
            cf = max(0.0, 1.0 - max(0.0, t_act - 0.74) / 0.28)
            a_st = -2.35 if self.dir > 0 else (math.pi + 2.35)
            for r_o, th_m, col_a in (
                (268.0, 96.0, (242, 22, 46, max(0, min(255, int(92 * cf))))),
                (260.0, 62.0, (10, 4, 14, max(0, min(255, int(228 * cf))))),
                (254.0, 22.0, (252, 34, 58, max(0, min(255, int(232 * cf))))),
            ):
                op, ip = [], []
                for k in range(23):
                    f = k / 22.0
                    a = a_st + (ang - a_st) * f
                    tp = math.sin(f * math.pi) ** 0.72
                    op.append((hx + math.cos(a) * r_o, hy + math.sin(a) * r_o))
                    ip.append((hx + math.cos(a) * (r_o - th_m * tp), hy + math.sin(a) * (r_o - th_m * tp)))
                pygame.draw.polygon(fx_s, col_a, op + list(reversed(ip)))

        # 2. Inherited Demon-Slasher Katana engulfed in blazing Anti-Magic!
        self._draw_demon_slasher_katana(fx_s, hx, hy, ang, blade_len=238.0, anim_time=anim_time)

        # 3. AUTHENTIC ANIME INFINITE SLASH EQUINOX — RAZOR-THIN SWEEPING BLACK-CORE / CRIMSON-AURA CRESCENT BLADE!
        if self.equinox_fired and self.equinox_wave_age < 1.48:
            wt = max(0.0, 1.0 - max(0.0, self.equinox_wave_age - 0.85) / 0.63)
            wsx = self.equinox_wave_x - cam_x
            wy = GROUND_Y - 270.0
            wh = 295.0
            if -450 <= wsx <= SCREEN_WIDTH + 450 and wt > 0.02:
                # 3a. Wispy curved black-smoke & blazing crimson Anti-Magic flame wakes trailing gracefully behind the crescent!
                for rib in range(5):
                    ru = (rib / 4.0) * 1.35 - 0.675
                    r_pts = []
                    lead_x = wsx + (1.0 - ru * ru) * 150.0 * self.dir
                    for k in range(12):
                        f = k / 11.0
                        rx = lead_x - self.dir * (f * (220.0 + (rib % 2) * 85.0))
                        ry = wy + ru * wh + math.sin(f * 6.5 - anim_time * 22.0 + rib * 1.4) * (18.0 * f)
                        r_pts.append((rx, ry))
                    a_r = max(0, min(255, int(155 * wt)))
                    pygame.draw.lines(fx_s, (12, 6, 18, a_r), False, r_pts, 10)
                    pygame.draw.lines(fx_s, (248, 28, 52, max(0, min(255, int(175 * wt)))), False, r_pts, 4)

                # 3b. RAZOR-SWEEPING CURVED CRESCENT EQUINOX BLADE (Sleek arched moon-crescent — NOT a fat oval!)
                for bow_m, back_off, turb_m, col_w in (
                    (178.0, 96.0, 16.0, (242, 22, 46, max(0, min(255, int(92 * wt))))),   # Raging outer crimson flame aura
                    (168.0, 56.0, 6.0, (8, 4, 14, max(0, min(255, int(248 * wt))))),      # Dominant PITCH-BLACK Anti-Magic Crescent Core!
                    (164.0, 22.0, 0.0, (252, 34, 58, max(0, min(255, int(235 * wt))))),   # Blazing crimson plasma cutting edge
                    (162.0, 8.0, 0.0, (255, 232, 238, max(0, min(255, int(250 * wt))))),  # Razor white-hot leading edge
                ):
                    f_pts, b_pts = [], []
                    for k in range(29):
                        u = (k / 28.0) * 2.0 - 1.0
                        # Graceful curved crescent arch tapering into sharp needle horns at top & bottom!
                        arch = (1.0 - u * u) ** 0.85
                        thick = (1.0 - u * u) ** 1.35 * back_off
                        fl_w = math.sin(u * 14.0 - anim_time * 28.0) * turb_m * (1.0 - u * u)
                        front_x = wsx + arch * bow_m * self.dir
                        back_x = front_x - (thick + abs(fl_w)) * self.dir
                        yy = wy + u * wh
                        f_pts.append((front_x, yy))
                        b_pts.append((back_x, yy))
                    pygame.draw.polygon(fx_s, col_w, f_pts + list(reversed(b_pts)))

                # 3c. Sleek diagonal crackling Black-Red Anti-Magic Thunderbolts arcing along the crescent curve!
                tick_eq = int(anim_time * 18.0)
                for bi in range(4):
                    u0 = (bi / 3.0) * 1.4 - 0.7
                    u1 = u0 + 0.34
                    p0 = (wsx + ((1.0 - u0 * u0) ** 0.85) * 160.0 * self.dir, wy + u0 * wh)
                    p1 = (wsx + ((1.0 - min(0.95, u1) ** 2) ** 0.85) * 105.0 * self.dir - self.dir * 85.0, wy + min(0.95, u1) * wh)
                    self._draw_black_red_bolt(fx_s, p0, p1, tick_eq * 97 + bi * 31, width=3, alpha=int(238 * wt), jitter=18.0)

        # Impact Anti-Magic cross-slashes sparking cleanly across sliced towers & pigs!
        for fx, fy, fa, ag, ma in self.equinox_flashes:
            fsx = fx - cam_x
            if -140 <= fsx <= SCREEN_WIDTH + 140:
                rem = max(0.0, 1.0 - ag / max(0.01, ma))
                slen = 88.0 * (0.65 + 0.55 * (1.0 - rem))
                fca, fsa = math.cos(fa), math.sin(fa)
                p1 = (fsx - fca * slen, fy - fsa * slen)
                p2 = (fsx + fca * slen, fy + fsa * slen)
                pygame.draw.line(fx_s, (10, 4, 16, max(0, min(255, int(232 * rem)))), p1, p2, max(4, int(12 * rem)))
                pygame.draw.line(fx_s, (252, 34, 58, max(0, min(255, int(245 * rem)))), p1, p2, max(2, int(6 * rem)))
                pygame.draw.line(fx_s, (255, 236, 240, max(0, min(255, int(250 * rem)))), p1, p2, max(1, int(2 * rem)))

        surface.blit(fx_s, (0, 0))

        if self.equinox_screen_flash > 0.0:
            fl = self.equinox_screen_flash / 0.38
            fl_s = _next_fs_rgba()
            fl_s.fill((252, 34, 58, max(0, min(255, int(86 * fl)))))
            surface.blit(fl_s, (0, 0))

    def _draw_black_meteor(self, surface: pygame.Surface, cam_x: float, anim_time: float, t_act: float) -> None:
        ax = self.meteor_cur_x - cam_x
        ay = self.meteor_cur_y
        ca, sa = math.cos(self.meteor_ang), math.sin(self.meteor_ang)
        px_v, py_v = -sa, ca
        tx_s = self.meteor_target_x - cam_x
        ty_s = self.meteor_target_y

        mt_s = _next_fs_rgba()

        # =====================================================================
        # STAGE 1 (0.00 -> 0.60s): SKY HOMING LOCK-ON & ANTI-MAGIC CHARGE!
        # =====================================================================
        if not self.meteor_launched:
            u = min(1.0, t_act / 0.60)
            # Giant spinning 5-Leaf Anti-Magic Circle radiating behind aerial Devil Union Asta!
            self._draw_five_leaf_antimagic_circle(surface, ax, ay, 92.0 + u * 44.0, -anim_time * 3.8, alpha=0.88)
            # 3D-Tilted Launch Gate Circle in front of the Demon-Slayer Sword!
            self._draw_five_leaf_antimagic_circle(
                surface,
                ax + ca * 78.0,
                ay + sa * 78.0,
                104.0 * (0.65 + 0.35 * u),
                anim_time * 4.4,
                alpha=0.82 * u,
                tilt_ang=self.meteor_ang,
                foreshorten=0.34,
            )

            # Pulsing Anti-Magic Homing Lock-On Reticle locked onto the enemy fortress heart!
            if -200 <= tx_s <= SCREEN_WIDTH + 200:
                ret_r = int(112.0 - 44.0 * (1.0 - (1.0 - u) ** 2))
                pygame.draw.circle(mt_s, (12, 6, 16, 175), (int(tx_s), int(ty_s)), ret_r, 6)
                pygame.draw.circle(mt_s, (252, 34, 58, 225), (int(tx_s), int(ty_s)), ret_r, 2)
                pygame.draw.circle(mt_s, (255, 198, 206, 185), (int(tx_s), int(ty_s)), max(14, int(ret_r * 0.45)), 2)
                for ki in range(4):
                    ka = anim_time * 3.6 + ki * (math.pi * 0.5)
                    p_in = (tx_s + math.cos(ka) * (ret_r * 0.58), ty_s + math.sin(ka) * (ret_r * 0.58))
                    p_out = (tx_s + math.cos(ka) * (ret_r + 24.0), ty_s + math.sin(ka) * (ret_r + 24.0))
                    pygame.draw.line(mt_s, (252, 36, 58, 235), p_in, p_out, 4)
                    pygame.draw.line(mt_s, (255, 228, 234, 245), p_in, p_out, 1)

            # Curved Crackling Anti-Magic Homing Mana Tether pulling from the castle straight into Asta's Sword Tip!
            sw_tip = (ax + ca * 244.0, ay + sa * 244.0)
            t_pts = []
            ctrl_sx = self.meteor_ctrl_x - cam_x
            ctrl_sy = self.meteor_ctrl_y
            for k in range(18):
                f = k / 17.0
                omf = 1.0 - f
                bx = omf * omf * sw_tip[0] + 2.0 * omf * f * ctrl_sx + f * f * tx_s
                by = omf * omf * sw_tip[1] + 2.0 * omf * f * ctrl_sy + f * f * ty_s
                t_pts.append((bx, by))
            pygame.draw.lines(mt_s, (14, 6, 18, int(165 * u)), False, t_pts, 8)
            pygame.draw.lines(mt_s, (252, 34, 58, int(215 * u)), False, t_pts, 3)
            self._draw_black_red_bolt(mt_s, (tx_s, ty_s), sw_tip, int(anim_time * 16.0) * 73 + 11, width=3, alpha=int(215 * u), jitter=18.0)

            # Colossal Demon-Slayer Greatsword aimed diagonally straight down at the locked-on fortress!
            self._draw_demon_slayer_sword(mt_s, ax + ca * 14.0, ay + sa * 14.0, self.meteor_ang, blade_len=238.0, anim_time=anim_time, devil_union=True, scale=1.08)
            surface.blit(mt_s, (0, 0))
            return

        # =====================================================================
        # STAGE 2 (0.60 -> 1.24s) & FADING WAKE: SUPERSONIC SHOOTING-STAR METEOR!
        # =====================================================================
        # 2a. Tapered Continuous Organic Wavy Black-and-Crimson Comet Tail Polygon!
        trail_fade = 1.0 if not self.meteor_detonated else max(0.0, (self.meteor_crater_timer - 0.55) / 0.83)
        if len(self.meteor_trail) >= 3 and trail_fade > 0.02:
            pts = [(tx - cam_x, ty) for tx, ty in self.meteor_trail]
            n_p = len(pts)
            # Compute smooth perpendicular normals along the curved meteor trajectory
            normals: list[tuple[float, float]] = []
            for i in range(n_p):
                p_prev = pts[max(0, i - 1)]
                p_next = pts[min(n_p - 1, i + 1)]
                dx, dy = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
                d = max(1.0, math.hypot(dx, dy))
                normals.append((-dy / d, dx / d))

            # 4 Smooth Translucent Layered Comet Flame Ribbons (Outer Crimson Aura -> Wide Pitch-Black Core -> Crimson Plasma -> White-Hot Spine!)
            for max_hw, turb_a, col_rgb, al_max in (
                (94.0, 18.0, (242, 22, 46), int(86 * trail_fade)),
                (68.0, 11.0, (10, 5, 16), int(228 * trail_fade)),
                (34.0, 5.0, (252, 36, 58), int(218 * trail_fade)),
                (12.0, 2.0, (255, 228, 234), int(242 * trail_fade)),
            ):
                top_r, bot_r = [], []
                for i in range(n_p):
                    f = i / float(n_p - 1)  # 0 = far tail tip, 1 = meteor head
                    wob = math.sin(f * 18.0 - anim_time * 34.0) * turb_a * f
                    hw = (f ** 1.15) * max_hw + wob * 0.5
                    nx, ny = normals[i]
                    top_r.append((pts[i][0] + nx * hw, pts[i][1] + ny * hw))
                    bot_r.append((pts[i][0] - nx * hw, pts[i][1] - ny * hw))
                pygame.draw.polygon(mt_s, (*col_rgb, max(0, min(255, al_max))), top_r + list(reversed(bot_r)))

            # Twin smooth helical crimson & white Anti-Magic flame streams spiraling down the curved comet tail!
            for ph_m, h_col, hw_l in ((0.0, (252, 38, 60, max(0, min(255, int(224 * trail_fade)))), 5), (math.pi, (255, 218, 226, max(0, min(255, int(198 * trail_fade)))), 2)):
                h_pts = []
                for i in range(n_p):
                    f = i / float(n_p - 1)
                    nx, ny = normals[i]
                    amp = (f ** 0.9) * 66.0
                    wob = math.sin(f * math.tau * 3.4 - anim_time * 36.0 + ph_m) * amp
                    h_pts.append((pts[i][0] + nx * wob, pts[i][1] + ny * wob))
                pygame.draw.lines(mt_s, h_col, False, h_pts, hw_l)

        # 2b. World-Space Expanding Supersonic Tilted Mach Shock Rings popped along the dive!
        for rx, ry, ra, ag, ma in self.meteor_shock_rings:
            rsx = rx - cam_x
            if -220 <= rsx <= SCREEN_WIDTH + 220:
                p = ag / max(0.01, ma)
                rem = max(0.0, 1.0 - p)
                rca, rsa = math.cos(ra), math.sin(ra)
                rpx, rpy = -rsa, rca
                rr = 42.0 + p * 124.0
                r_pts = [
                    (
                        rsx + rca * (math.cos(k * math.tau / 28.0) * rr * 0.28) + rpx * (math.sin(k * math.tau / 28.0) * rr),
                        ry + rsa * (math.cos(k * math.tau / 28.0) * rr * 0.28) + rpy * (math.sin(k * math.tau / 28.0) * rr),
                    )
                    for k in range(28)
                ]
                pygame.draw.polygon(mt_s, (14, 6, 18, max(0, min(255, int(185 * rem)))), r_pts, max(3, int(8 * rem)))
                pygame.draw.polygon(mt_s, (252, 34, 58, max(0, min(255, int(235 * rem)))), r_pts, max(2, int(4 * rem)))
                pygame.draw.polygon(mt_s, (255, 228, 234, max(0, min(255, int(215 * rem)))), r_pts, 1)

        # 2c. Swept Translucent Devil-Wing Speed-Chevron Afterimages trailing behind the meteor!
        for afx, afy, ag, ma in self.meteor_afterimages:
            asx = afx - cam_x
            if -140 <= asx <= SCREEN_WIDTH + 140:
                rem = max(0.0, 1.0 - ag / max(0.01, ma))
                tip_af = (asx + ca * 24.0, afy + sa * 24.0)
                wl = (asx - ca * 34.0 + px_v * 38.0, afy - sa * 34.0 + py_v * 38.0)
                wr = (asx - ca * 34.0 - px_v * 38.0, afy - sa * 34.0 - py_v * 38.0)
                nt = (asx - ca * 10.0, afy - sa * 10.0)
                pygame.draw.polygon(mt_s, (12, 6, 18, max(0, min(255, int(135 * rem)))), [tip_af, wl, nt, wr])
                pygame.draw.lines(mt_s, (252, 36, 58, max(0, min(255, int(195 * rem)))), False, [wl, tip_af, wr], 2)

        # 2d. UNIFIED BLACK METEOR SPEARHEAD (Colossal Demon-Slayer Sword + Smooth Parabolic Reentry Bow-Shock!)
        if not self.meteor_detonated and -340 <= ax <= SCREEN_WIDTH + 340:
            nose = (ax + ca * 268.0, ay + sa * 268.0)
            # Smooth translucent aerodynamic Parabolic Reentry Bow-Shock Wave wrapping the giant sword!
            for s_rad, s_back, s_col in (
                (118.0, 220.0, (242, 22, 46, 84)),
                (86.0, 185.0, (12, 6, 18, 168)),
                (54.0, 138.0, (252, 38, 60, 188)),
            ):
                arc_pts = []
                for k in range(21):
                    u = (k / 20.0) * 2.0 - 1.0
                    # Parabolic bow-shock curve hugging the sword tip cleanly!
                    back_d = (u * u) * s_back
                    lat_d = u * s_rad
                    arc_pts.append((nose[0] - ca * back_d + px_v * lat_d, nose[1] - sa * back_d + py_v * lat_d))
                # Close back smoothly behind the shock lip for a soft comet bow-shock shell
                inner_pts = []
                for k in range(20, -1, -1):
                    u = (k / 20.0) * 2.0 - 1.0
                    back_d = (u * u) * s_back + (1.0 - u * u) * 34.0 + 14.0
                    lat_d = u * (s_rad * 0.82)
                    inner_pts.append((nose[0] - ca * back_d + px_v * lat_d, nose[1] - sa * back_d + py_v * lat_d))
                pygame.draw.polygon(mt_s, s_col, arc_pts + inner_pts)
            # Blazing white-hot reentry bow-shock razor arc right in front of the Demon-Slayer Sword tip!
            bow_line = [
                (
                    nose[0] - ca * (((k / 20.0) * 2.0 - 1.0) ** 2 * 135.0) + px_v * (((k / 20.0) * 2.0 - 1.0) * 68.0),
                    nose[1] - sa * (((k / 20.0) * 2.0 - 1.0) ** 2 * 135.0) + py_v * (((k / 20.0) * 2.0 - 1.0) * 68.0),
                )
                for k in range(21)
            ]
            pygame.draw.lines(mt_s, (255, 232, 238, 245), False, bow_line, 4)

            # Colossal weathered Demon-Slayer Greatsword thrust straight at the meteor point!
            self._draw_demon_slayer_sword(mt_s, ax + ca * 10.0, ay + sa * 10.0, self.meteor_ang, blade_len=246.0, anim_time=anim_time, devil_union=True, scale=1.10)

            # Crackling black-red meteor thunderbolts ripping back from the reentry bow-shock!
            tick_m = int(anim_time * 18.0)
            for bi in range(4):
                side_b = 1.0 if bi % 2 == 0 else -1.0
                p1 = (nose[0] - ca * (195.0 + bi * 46.0) + px_v * (side_b * (78.0 + bi * 16.0)), nose[1] - sa * (195.0 + bi * 46.0) + py_v * (side_b * (78.0 + bi * 16.0)))
                self._draw_black_red_bolt(mt_s, nose, p1, tick_m * 89 + bi * 29, width=3, alpha=236, jitter=18.0)

        # =====================================================================
        # STAGE 3 (1.24 -> 2.64s): CATACLYSMIC BLACK METEOR IMPACT CRATER!
        # =====================================================================
        if self.meteor_detonated and self.meteor_crater_timer > 0.0:
            tu = self.meteor_crater_timer / 1.38
            el_c = 1.38 - self.meteor_crater_timer
            rise_c = min(1.0, el_c / 0.16)
            fade_c = min(1.0, tu / 0.42)
            env_c = rise_c * fade_c
            cx_c = self.meteor_target_x - cam_x
            if -520 <= cx_c <= SCREEN_WIDTH + 520 and env_c > 0.02:
                # 3a. Expanding Obsidian-Black & Blazing Crimson Hemisphere Shock Dome!
                dome_r = int(140.0 + (el_c ** 0.65) * 340.0)
                dome_a = max(0, min(255, int(195 * fade_c * max(0.0, 1.0 - el_c / 0.95))))
                if dome_a > 8:
                    dome_s = pygame.Surface((dome_r * 2 + 24, dome_r + 24), pygame.SRCALPHA)
                    dc = dome_r + 12
                    pygame.draw.circle(dome_s, (242, 22, 46, max(0, min(255, int(dome_a * 0.45)))), (dc, dome_r + 12), dome_r)
                    pygame.draw.circle(dome_s, (10, 5, 16, max(0, min(255, int(dome_a * 0.72)))), (dc, dome_r + 12), int(dome_r * 0.86))
                    pygame.draw.circle(dome_s, (252, 34, 58, dome_a), (dc, dome_r + 12), dome_r, 8)
                    pygame.draw.circle(dome_s, (255, 228, 234, dome_a), (dc, dome_r + 12), int(dome_r * 0.96), 3)
                    mt_s.blit(dome_s, (int(cx_c - dc), int(GROUND_Y - dome_r - 12)))

                # 3b. Towering Flaring Jagged Anti-Magic Volcanic Eruption Geyser + 6 Radial Shock Plumes!
                pil_h = (560.0 + el_c * 140.0) * rise_c
                for bw_p, tw_p, turb_p, col_p in (
                    (86.0, 215.0, 22.0, (242, 22, 46, max(0, min(255, int(82 * env_c))))),
                    (58.0, 152.0, 16.0, (10, 5, 16, max(0, min(255, int(218 * env_c))))),
                    (28.0, 74.0, 9.0, (252, 36, 58, max(0, min(255, int(172 * env_c))))),
                    (10.0, 24.0, 4.0, (255, 228, 234, max(0, min(255, int(205 * env_c))))),
                ):
                    lp, rp = [], []
                    for k in range(20):
                        f = k / 19.0
                        yy = GROUND_Y - f * pil_h
                        wob = math.sin(f * 16.0 - anim_time * 32.0) * turb_p * (0.3 + 0.7 * f)
                        hw = (bw_p + (tw_p - bw_p) * (f ** 1.25) + wob) * env_c
                        lp.append((cx_c - hw, yy))
                        rp.append((cx_c + hw, yy))
                    pygame.draw.polygon(mt_s, col_p, lp + list(reversed(rp)))

                for spi in range(6):
                    ang_sp = -math.pi * 0.14 - (spi / 5.0) * (math.pi * 0.72)
                    sp_len = (230.0 + (spi % 2) * 110.0 + el_c * 85.0) * rise_c
                    sca, ssa = math.cos(ang_sp), math.sin(ang_sp)
                    spx, spy = -ssa, sca
                    b_w = 28.0 * env_c
                    sp_poly = [
                        (cx_c + spx * b_w, GROUND_Y),
                        (cx_c + sca * sp_len, GROUND_Y + ssa * sp_len),
                        (cx_c - spx * b_w, GROUND_Y),
                    ]
                    pygame.draw.polygon(mt_s, (12, 6, 18, max(0, min(255, int(215 * env_c)))), sp_poly)
                    pygame.draw.polygon(mt_s, (252, 34, 58, max(0, min(255, int(225 * env_c)))), sp_poly, 2)

                # 3c. Cracked Glowing Molten-Crimson & Pitch-Black Meteor Crater!
                cw = int(310.0 * env_c)
                pygame.draw.ellipse(mt_s, (242, 22, 46, max(0, min(255, int(135 * env_c)))), (int(cx_c - cw - 18), int(GROUND_Y - 34), max(8, (cw + 18) * 2), 62))
                pygame.draw.ellipse(mt_s, (10, 5, 16, max(0, min(255, int(242 * env_c)))), (int(cx_c - cw), int(GROUND_Y - 26), max(8, cw * 2), 48))
                pygame.draw.ellipse(mt_s, (252, 36, 58, max(0, min(255, int(242 * env_c)))), (int(cx_c - cw), int(GROUND_Y - 26), max(8, cw * 2), 48), 4)
                pygame.draw.ellipse(mt_s, (255, 228, 234, max(0, min(255, int(215 * env_c)))), (int(cx_c - cw * 0.48), int(GROUND_Y - 12), max(6, int(cw * 0.96)), 20), 2)

                # 3d. Colossal Demon-Slayer Greatsword driven diagonally DEEP into the Meteor Impact Crater!
                buried_ang = 1.18 if self.dir > 0 else (math.pi - 1.18)
                hilt_x = cx_c - math.cos(buried_ang) * 165.0
                hilt_y = GROUND_Y - 18.0 - math.sin(buried_ang) * 165.0
                self._draw_demon_slayer_sword(mt_s, hilt_x, hilt_y, buried_ang, blade_len=210.0, anim_time=anim_time, devil_union=True, scale=1.08)

                # 3e. 8 Violent Black-and-Red Anti-Magic Thunderbolts blasting outward from the buried Sword!
                tick_c = int(anim_time * 16.0)
                for bi in range(8):
                    ba = -math.pi * 0.08 - (bi / 7.0) * (math.pi * 0.84)
                    blen = 210.0 + (bi % 3) * 85.0
                    p1 = (cx_c + math.cos(ba) * blen, GROUND_Y - 16.0 + math.sin(ba) * blen)
                    self._draw_black_red_bolt(mt_s, (cx_c, GROUND_Y - 18.0), p1, tick_c * 101 + bi * 37, width=3, alpha=int(242 * env_c), jitter=22.0)

        surface.blit(mt_s, (0, 0))

        if self.meteor_flash > 0.0:
            fl = self.meteor_flash / 0.46
            fl_s = _next_fs_rgba()
            fl_s.fill((252, 34, 58, max(0, min(255, int(98 * fl)))))
            surface.blit(fl_s, (0, 0))

    def _draw_black_hurricane(self, surface: pygame.Surface, cam_x: float, anim_time: float, t_act: float) -> None:
        hx = self.hurr_x - cam_x
        if not self.hurr_started:
            u = min(1.0, t_act / 0.42)
            ab = self.asta_bird
            sx = float(ab.x) - cam_x  # type: ignore[attr-defined]
            sy = float(ab.y)  # type: ignore[attr-defined]
            self._draw_five_leaf_antimagic_circle(surface, sx, sy, 80.0 + u * 68.0, -anim_time * 4.5, alpha=0.90)
            sp_s = _next_fs_rgba()
            self._draw_demon_slayer_sword(sp_s, sx, sy, anim_time * 24.0, blade_len=214.0, anim_time=anim_time, devil_union=True, scale=1.00)
            surface.blit(sp_s, (0, 0))
            return

        ht = t_act - 0.42
        rise = min(1.0, ht / 0.22)
        fade = 1.0 if ht < 1.75 else max(0.0, 1.0 - (ht - 1.75) / 0.48)
        env_h = rise * fade
        if env_h <= 0.02 or hx < -460 or hx > SCREEN_WIDTH + 460:
            return

        tor_s = _next_fs_rgba()
        th = 580.0 * rise

        # 1. BILLOWING DARK ANTI-MAGIC STORM CLOUD CROWN AT THE TOP OF THE HURRICANE!
        top_sway = math.sin(5.8 - anim_time * 16.0) * 28.0
        for ci, (ox_c, oy_c, rx_c, ry_c) in enumerate(((-155, -10, 145, 58), (0, -26, 210, 74), (155, -8, 145, 58))):
            cx_c = int(hx + top_sway + ox_c * env_h)
            cy_c = int(GROUND_Y - th + oy_c)
            pygame.draw.ellipse(tor_s, (226, 20, 44, max(0, min(255, int(68 * env_h)))), (cx_c - rx_c - 12, cy_c - ry_c - 8, (rx_c + 12) * 2, (ry_c + 8) * 2))
            pygame.draw.ellipse(tor_s, (10, 5, 16, max(0, min(255, int(222 * env_h)))), (cx_c - rx_c, cy_c - ry_c, rx_c * 2, ry_c * 2))

        # 2. BROODING ORGANIC PITCH-BLACK ANTI-MAGIC TORNADO FUNNEL (Turbulent undulating edges — dominant BLACK core!)
        for base_w, top_w, sway_m, turb_m, col_t in (
            (126.0, 320.0, 28.0, 22.0, (238, 22, 46, max(0, min(255, int(72 * env_h))))),
            (102.0, 265.0, 24.0, 16.0, (8, 4, 14, max(0, min(255, int(236 * env_h))))),
            (66.0, 178.0, 20.0, 10.0, (24, 8, 18, max(0, min(255, int(208 * env_h))))),
            (26.0, 72.0, 16.0, 6.0, (248, 30, 54, max(0, min(255, int(118 * env_h))))),
        ):
            l_pts, r_pts = [], []
            for k in range(28):
                f = k / 27.0
                yy = GROUND_Y - f * th
                sway = math.sin(f * 5.8 - anim_time * 16.0) * (sway_m * (0.25 + f * 0.95))
                turb = math.sin(f * 20.0 - anim_time * 32.0) * turb_m * (0.35 + 0.65 * f)
                hw = (base_w + (top_w - base_w) * (f ** 1.18) + turb) * env_h
                l_pts.append((hx + sway - hw, yy))
                r_pts.append((hx + sway + hw, yy))
            pygame.draw.polygon(tor_s, col_t, l_pts + list(reversed(r_pts)))

        # 3. SWEEPING DIAGONAL TAPERED ANTI-MAGIC VORTEX SHEAR BANDS & SPINNING SWORD-SLASH ARCS (NO rigid red hula-hoops!)
        for si in range(9):
            rf = ((si / 9.0) + anim_time * 1.65) % 1.0
            ry = GROUND_Y - rf * th
            sway = math.sin(rf * 5.8 - anim_time * 16.0) * (24.0 * (0.25 + rf * 0.95))
            rw = (102.0 + 205.0 * (rf ** 1.15)) * env_h
            sa_e = max(0, min(255, int(218 * env_h * math.sin(rf * math.pi))))
            # Sweeping slanted tapered crescent vortex band wrapping across the front of the black funnel!
            band_f, band_b = [], []
            tilt_y = 34.0 * (0.5 + rf)
            for k in range(15):
                u = (k / 14.0) * 2.0 - 1.0
                taper = max(0.0, 1.0 - u * u)
                bx = hx + sway + u * rw
                by = ry + u * tilt_y + (1.0 - u * u) * 22.0
                thk = (22.0 if si % 2 == 0 else 14.0) * taper * env_h
                band_f.append((bx, by - thk * 0.5))
                band_b.append((bx, by + thk * 0.5))
            b_col = (248, 30, 54, max(0, min(255, int(sa_e * 0.78)))) if si % 2 == 0 else (18, 8, 22, sa_e)
            pygame.draw.polygon(tor_s, b_col, band_f + list(reversed(band_b)))
            if si % 3 == 0:
                # Flashing razor-white Demon-Slayer spin-slash streak slicing across the hurricane!
                pygame.draw.lines(tor_s, (255, 228, 234, sa_e), False, band_f[2:-2], 2)

        # 4. TWIN SMOOTH SWEEPING CRIMSON & BLACK HELICAL STORM RIBBONS CLIMBING THE ENTIRE FUNNEL!
        for ph_h, r_col, r_w in (
            (0.0, (252, 34, 58, max(0, min(255, int(218 * env_h)))), 7),
            (math.pi, (14, 6, 18, max(0, min(255, int(235 * env_h)))), 11),
            (math.pi, (255, 186, 196, max(0, min(255, int(195 * env_h)))), 2),
        ):
            h_pts = []
            for k in range(38):
                f = k / 37.0
                yy = GROUND_Y - f * th
                sway = math.sin(f * 5.8 - anim_time * 16.0) * (24.0 * (0.25 + f * 0.95))
                rad_h = (108.0 + 210.0 * (f ** 1.15)) * env_h
                wob = math.sin(f * math.tau * 3.4 - anim_time * 28.0 + ph_h) * rad_h
                h_pts.append((hx + sway + wob, yy))
            pygame.draw.lines(tor_s, r_col, False, h_pts, r_w)

        # 5. 8 VIOLENT HIGH-CONTRAST BLACK-AND-RED ANTI-MAGIC THUNDERBOLTS RIPPING OUT OF THE TORNADO!
        tick_h = int(anim_time * 16.0)
        for bi in range(8):
            bf = 0.14 + (bi / 7.0) * 0.78
            side_b = 1.0 if bi % 2 == 0 else -1.0
            sway = math.sin(bf * 5.8 - anim_time * 16.0) * (24.0 * (0.25 + bf * 0.95))
            p0 = (hx + sway + side_b * (56.0 + bf * 100.0), GROUND_Y - bf * th)
            p1 = (hx + sway + side_b * (175.0 + bf * 165.0), GROUND_Y - max(10.0, (bf - 0.18) * th))
            self._draw_black_red_bolt(tor_s, p0, p1, tick_h * 113 + bi * 41, width=3, alpha=int(242 * env_h), jitter=22.0)

        # 6. Ground-Shredding Obsidian-Crimson Hurricane Vortex Base Crater!
        gw = int(245.0 * env_h)
        pygame.draw.ellipse(tor_s, (242, 24, 48, max(0, min(255, int(115 * env_h)))), (int(hx - gw - 16), int(GROUND_Y - 34), max(8, (gw + 16) * 2), 62))
        pygame.draw.ellipse(tor_s, (10, 5, 16, max(0, min(255, int(238 * env_h)))), (int(hx - gw), int(GROUND_Y - 26), max(8, gw * 2), 48))
        pygame.draw.ellipse(tor_s, (252, 34, 58, max(0, min(255, int(235 * env_h)))), (int(hx - gw), int(GROUND_Y - 26), max(8, gw * 2), 48), 3)
        pygame.draw.ellipse(tor_s, (255, 224, 228, max(0, min(255, int(200 * env_h)))), (int(hx - gw * 0.52), int(GROUND_Y - 12), max(6, int(gw * 1.04)), 22), 2)

        surface.blit(tor_s, (0, 0))

    def draw_foreground(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        ab = self.asta_bird
        gx = int(float(getattr(ab, "x", self.origin_x)) - cam_x)
        gy = int(float(getattr(ab, "y", self.origin_y)))
        env = self._envelope()
        t_act = max(0.0, self.elapsed - self.select_total)
        aura_env = min(1.0, self.elapsed / 0.22) if self.elapsed < self.select_total else env

        # 0. Blazing Black-Crimson Anti-Magic Aura Ring around Asta!
        if -160 <= gx <= SCREEN_WIDTH + 160 and aura_env > 0.02:
            ar = int((64 if self.is_devil_union else 48) + math.sin(anim_time * 14.0) * 6)
            aura = pygame.Surface((ar * 2 + 16, ar * 2 + 16), pygame.SRCALPHA)
            ac = ar + 8
            pygame.draw.circle(aura, (16, 8, 18, max(0, min(255, int(158 * aura_env)))), (ac, ac), ar, 6)
            pygame.draw.circle(aura, (252, 34, 56, max(0, min(255, int(218 * aura_env)))), (ac, ac), ar, 3)
            pygame.draw.circle(aura, (255, 220, 226, max(0, min(255, int(175 * aura_env)))), (ac, ac), int(ar * 0.72), 2)
            surface.blit(aura, (gx - ac, gy - ac))

        # 0b. Overhead 3-Card Devil Union Random Picker (ONLY for Devil Union Asta!)
        self._draw_overhead_3card_picker(surface, cam_x, anim_time)
        if self.elapsed < self.select_total:
            return

        # 1. SKILL-SPECIFIC FOREGROUND SPECIAL EFFECTS!
        if self.skill_key == "demon_slayer_sword":
            self._draw_demon_slayer_chop(surface, cam_x, anim_time, t_act)
        elif self.skill_key == "infinite_slash_equinox":
            self._draw_infinite_slash_equinox(surface, cam_x, anim_time, t_act)
        elif self.skill_key == "black_meteor":
            self._draw_black_meteor(surface, cam_x, anim_time, t_act)
        elif self.skill_key == "black_hurricane":
            self._draw_black_hurricane(surface, cam_x, anim_time, t_act)

        # 2. DRAMATIC ANIME "ANTI-MAGIC" / "DEVIL UNION" CUT-IN BANNER!
        banner_dur = 1.32
        if t_act < banner_dur:
            bt = t_act
            fade_start = banner_dur - 0.34
            b_alpha = min(1.0, bt / 0.14) if bt < 0.14 else (1.0 if bt < fade_start else max(0.0, (banner_dur - bt) / 0.34))
            bar_h = 74
            bar_y = 118
            bar = pygame.Surface((SCREEN_WIDTH, bar_h), pygame.SRCALPHA)
            bar.fill((18, 4, 10, int(234 * b_alpha)))
            accent = (252, 42, 64) if self.is_devil_union else (238, 68, 84)
            pygame.draw.line(bar, (*accent, int(250 * b_alpha)), (0, 2), (SCREEN_WIDTH, 2), 3)
            pygame.draw.line(bar, (*accent, int(250 * b_alpha)), (0, bar_h - 3), (SCREEN_WIDTH, bar_h - 3), 3)
            for li in range(10):
                ly = 8 + li * 6
                lx0 = int((anim_time * 1020 + li * 163) % SCREEN_WIDTH)
                pygame.draw.line(bar, (*accent, int(76 * b_alpha)), (lx0, ly), (lx0 + 165, ly), 2)
            surface.blit(bar, (0, bar_y))

            hdr_txt = "DEVIL UNION" if self.is_devil_union else "ANTI-MAGIC"
            sub_map = {
                "demon_slayer_sword": "DEMON SLAYER SWORD  —  COLOSSAL ANTI-MAGIC GREATSWORD CHOP!",
                "infinite_slash_equinox": "DEMON-SLASHER: INFINITE SLASH EQUINOX  —  BLACK ANTI-MAGIC SLASH!",
                "black_meteor": "DEMON BLACK METEOR  —  SUPERSONIC DEMON-SLAYER SWORD BLITZ!",
                "black_hurricane": "DEMON BLACK HURRICANE  —  MASSIVE ANTI-MAGIC TORNADO!",
            }
            title = render_outlined_text(hdr_txt, get_font(28, bold=True), WHITE, outline_color=(28, 4, 10), outline_width=3)
            sub_t = render_outlined_text(sub_map.get(self.skill_key, "ANTI-MAGIC!"), get_font(15, bold=True), accent, outline_color=(14, 4, 8), outline_width=2)
            title.set_alpha(int(255 * b_alpha))
            sub_t.set_alpha(int(255 * b_alpha))
            surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, bar_y + 24)))
            surface.blit(sub_t, sub_t.get_rect(center=(SCREEN_WIDTH // 2, bar_y + 54)))

            # Flanking crisp 5-Leaf Anti-Magic Circles on the cut-in banner!
            for side in (-1, 1):
                fx = SCREEN_WIDTH // 2 + side * 360
                fy = bar_y + 37
                self._draw_five_leaf_antimagic_circle(surface, fx, fy, 22.0, -anim_time * 2.6 * side, alpha=0.92 * b_alpha)


class NoelleWaterMagicEffect:
    """Cinematic WATER MAGIC & 3-FORM TRANSFORMATION controller for LIMITED COLLAB — Cosmic Bird X Black Clover: Noelle Silva!
    - Normal Noelle (form='normal'):
        * sea_dragons_surge: Royal Water Surge dragon-head blast into the castle front!
    - Form 1: Water Valkyrie Armor (form='valkyrie') — 2-Card Roulette:
        1. water_lancer: Colossal crystalline Water Lance piercing straight through all enemies & walls!
        2. sea_dragons_roar: Summons a roaring Oriental Water Dragon that strikes directly into the enemies!
    - Form 2: Spirit Dive Model Undine (form='undine') — 2-Card Roulette:
        1. water_tsunami: Gigantic curling multi-layered Water Tsunami sweeping across the entire fortress!
        2. water_bubbles: Captures HALF of live enemies in Undine Bubbles -> blows up to the sky for 3.0s -> POP -> enemies fall!
    - Form 3: Spirit Dive Model Leviathan (form='leviathan') — 2-Card Roulette:
        1. water_dragon_dance: Summons a Sea-God Leviathan Dragon waving & looping through all enemies like eating for 4.0s!
        2. ultimate_leviathan: Noelle strikes all enemies like shadows back-to-back up to 10.0s!
    """

    FORM_CARDS: dict[str, tuple[str, str]] = {
        "valkyrie": ("water_lancer", "sea_dragons_roar"),
        "undine": ("water_tsunami", "water_bubbles"),
        "leviathan": ("water_dragon_dance", "ultimate_leviathan"),
    }

    def __init__(
        self,
        noelle_bird: object,
        skill_key: str,
        origin_x: float,
        origin_y: float,
        game: object,
        form: str = "normal",
    ) -> None:
        self.noelle_bird = noelle_bird
        self.skill_key = skill_key
        self.form = form
        self.origin_x = max(240.0, min(WORLD_WIDTH - 240.0, float(origin_x)))
        self.origin_y = max(326.0, min(GROUND_Y - 125.0, float(origin_y)))
        self.elapsed = 0.0
        self.alive = True

        # Overhead 2-Card Roulette for all 3 transformed forms!
        cards = self.FORM_CARDS.get(form)
        if cards is not None:
            self.card_pair: tuple[str, str] = cards
            self.select_spin_dur = 0.92
            self.select_lock_dur = 0.42
            self.select_total = self.select_spin_dur + self.select_lock_dur
            self.target_card_idx = cards.index(skill_key) if skill_key in cards else 0
            total_steps = 12
            start_idx = (self.target_card_idx - (total_steps - 1)) % 2
            self.picker_sequence = [(start_idx + i) % 2 for i in range(total_steps)]
            self.picker_step_idx = 0
            self.picker_active_idx = self.picker_sequence[0]
            self.picker_locked = False
        else:
            self.card_pair = ("sea_dragons_surge", "sea_dragons_surge")
            self.select_spin_dur = 0.0
            self.select_lock_dur = 0.0
            self.select_total = 0.0
            self.target_card_idx = 0
            self.picker_sequence = [0]
            self.picker_step_idx = 0
            self.picker_active_idx = 0
            self.picker_locked = True

        self.magic_burst_fired = False

        durations = {
            "sea_dragons_surge": 2.04,
            "water_lancer": 2.54,          # 0.56s charge + 0.78s pierce + 1.20s smooth breach nova & mist settle!
            "sea_dragons_roar": 2.78,      # 0.56s summon + 0.96s dragon dive + 1.26s smooth ground-clipped tidal finale!
            "water_tsunami": 2.92,
            "water_bubbles": 4.88,         # 0.52s cast + 3.00s sky lift + pop + 1.36s fall watch!
            "water_dragon_dance": 5.02,    # 0.45s summon + 4.00s looping eating dance + 0.57s exit!
            "ultimate_leviathan": 11.15,   # 0.55s awaken + up to 10.00s back-to-back shadow strikes + 0.60s finale!
        }
        self.act_duration = durations.get(skill_key, 2.60)
        self.duration = self.select_total + self.act_duration

        # Castle geometry & live pig targets
        live_pigs = [p for p in game.pigs if p.alive]  # type: ignore[attr-defined]
        live_blocks = [b for b in game.blocks if b.alive]  # type: ignore[attr-defined]
        all_xs = [float(b.body.position.x) for b in live_blocks] + [float(p.body.position.x) for p in live_pigs]
        all_ys = [float(b.body.position.y) for b in live_blocks] + [float(p.body.position.y) for p in live_pigs]
        self.castle_min_x = min(all_xs) if all_xs else max(1080.0, self.origin_x + 260.0)
        self.castle_max_x = max(all_xs) if all_xs else min(WORLD_WIDTH - 120.0, self.origin_x + 880.0)
        self.castle_cx = (self.castle_min_x + self.castle_max_x) * 0.5
        self.castle_top_y = min(all_ys) if all_ys else GROUND_Y - 260.0
        if live_pigs:
            pig_xs = [float(p.body.position.x) for p in live_pigs]
            pig_ys = [float(p.body.position.y) for p in live_pigs]
            self.pig_cx = sum(pig_xs) / len(pig_xs)
            self.pig_cy = (min(pig_ys) + max(pig_ys)) * 0.5
        else:
            self.pig_cx = self.castle_cx
            self.pig_cy = GROUND_Y - 190.0

        self.dir = 1.0 if self.pig_cx >= self.origin_x - 80.0 else -1.0

        rng = random.Random(int(self.origin_x * 23 + self.origin_y * 41) + 777)
        self.water_motes: list[tuple[float, float, float, float]] = [
            (rng.uniform(0.0, SCREEN_WIDTH), rng.uniform(35.0, GROUND_Y - 16.0), rng.uniform(1.8, 4.8), rng.uniform(0.0, math.tau))
            for _ in range(60)
        ]

        # 0 & 1. WATER LANCER / NORMAL SURGE state
        self.lancer_start_x = max(210.0, min(WORLD_WIDTH - 210.0, self.castle_min_x - 240.0 if self.dir > 0 else self.castle_max_x + 240.0))
        self.lancer_end_x = max(210.0, min(WORLD_WIDTH - 210.0, self.castle_max_x + 220.0 if self.dir > 0 else self.castle_min_x - 220.0))
        self.lancer_breach_x = max(280.0, min(WORLD_WIDTH - 280.0, self.castle_cx + self.dir * min(90.0, (self.castle_max_x - self.castle_min_x) * 0.18)))
        self.lancer_y = max(246.0, min(GROUND_Y - 140.0, self.pig_cy))
        self.lancer_cur_x = self.lancer_start_x
        self.lancer_cur_y = self.lancer_y
        self.lancer_launched = False
        self.lancer_finished = False
        self.lancer_finish_elapsed = 0.0
        self.lancer_finish_dur = 1.20
        self.lancer_trail: list[tuple[float, float]] = []
        self.lancer_rings: list[list[float]] = []  # [x, y, age, max_age]
        self.lancer_ring_tick = 0.0
        self.lancer_hit_blocks: set[int] = set()
        self.lancer_hit_pigs: set[int] = set()
        self.lancer_shards: list[tuple[float, float, float, float, float]] = [
            (rng.uniform(-165.0, 165.0), rng.uniform(220.0, 520.0), rng.uniform(-140.0, 140.0), rng.uniform(5.0, 13.0), rng.uniform(0.0, math.tau))
            for _ in range(26)
        ]
        self.screen_flash = 0.0

        # 2. SEA DRAGON'S ROAR state
        self.roar_start_x = max(210.0, min(WORLD_WIDTH - 210.0, self.castle_min_x - 230.0 if self.dir > 0 else self.castle_max_x + 230.0))
        self.roar_start_y = max(215.0, min(GROUND_Y - 210.0, self.castle_top_y + 20.0))
        self.roar_target_x = self.pig_cx
        self.roar_target_y = max(260.0, min(GROUND_Y - 78.0, self.pig_cy + 18.0))
        self.roar_cur_x = self.roar_start_x
        self.roar_cur_y = self.roar_start_y
        self.roar_ang = math.atan2(self.roar_target_y - self.roar_start_y, self.roar_target_x - self.roar_start_x)
        self.roar_spine: list[tuple[float, float]] = [(self.roar_start_x - self.dir * i * 16.0, self.roar_start_y) for i in range(20)]
        self.roar_launched = False
        self.roar_detonated = False
        self.roar_impact_dur = 1.26
        self.roar_impact_timer = 0.0
        self.roar_hit_blocks: set[int] = set()
        self.roar_hit_pigs: set[int] = set()
        self.roar_droplets: list[tuple[float, float, float, float, float]] = [
            (rng.uniform(-240.0, 240.0), rng.uniform(260.0, 560.0), rng.uniform(-210.0, 210.0), rng.uniform(3.5, 9.5), rng.uniform(0.0, 0.20))
            for _ in range(34)
        ]

        # 3. WATER TSUNAMI state
        self.tsunami_start_x = max(180.0, min(WORLD_WIDTH - 180.0, self.castle_min_x - 260.0 if self.dir > 0 else self.castle_max_x + 260.0))
        self.tsunami_end_x = max(180.0, min(WORLD_WIDTH - 180.0, self.castle_max_x + 280.0 if self.dir > 0 else self.castle_min_x - 280.0))
        self.tsunami_x = self.tsunami_start_x
        self.tsunami_started = False
        self.tsunami_tick = 0.0
        self.tsunami_hit_blocks: set[int] = set()
        self.tsunami_hit_pigs: set[int] = set()

        # 4. WATER BUBBLES state (HALF of enemies -> lift to sky for EXACTLY 3.0 seconds -> POP -> fall!)
        self.bubble_entries: list[dict] = []
        self.bubbles_cast = False
        self.bubbles_captured = False
        self.bubbles_popped = False
        self.bubble_pop_rings: list[list[float]] = []  # [x, y, age, max_age]
        self.bubble_hold_duration = 3.00
        self.bubble_cast_dur = 0.52

        # 5. WATER DRAGON DANCE state (4.0 seconds looping sinusoidal devouring through ALL enemies!)
        self.dance_started = False
        self.dance_head_x = self.roar_start_x
        self.dance_head_y = max(210.0, self.castle_top_y)
        self.dance_ang = 0.0 if self.dir > 0 else math.pi
        self.dance_spine: list[tuple[float, float]] = [(self.dance_head_x - self.dir * i * 16.0, self.dance_head_y) for i in range(28)]
        self.dance_chomp = 0.0
        self.dance_bites: list[list[float]] = []  # [x, y, age, max_age]
        self.dance_cooldowns: dict[int, float] = {}
        self.dance_sfx_tick = 0.0

        # 6. ULTIMATE WATER MAGIC: LEVIATHAN state (Smooth, readable back-to-back shadow strikes up to 10.0 seconds!)
        self.ult_started = False
        self.ult_blitz_elapsed = 0.0
        self.ult_max_blitz = 10.0
        self.ult_strike_tick = 0.22
        self.ult_strike_count = 0
        self.ult_finishing = False
        self.ult_finish_elapsed = 0.0
        self.ult_finish_dur = 0.60
        self.ult_focus_x = self.castle_cx
        self.ult_cur_x = self.roar_start_x
        self.ult_cur_y = max(235.0, self.castle_top_y + 40.0)
        self.ult_dash_ex = self.ult_cur_x
        self.ult_dash_ey = self.ult_cur_y
        self.ult_target_idx = 0
        # Active visual shadow streaks & afterimage silhouettes:
        # shadow_streaks: [x0, y0, x1, y1, age, max_age]
        self.shadow_streaks: list[list[float]] = []
        # shadow_clones: [x, y, ang, age, max_age]
        self.shadow_clones: list[list[float]] = []
        # shadow_slashes: [x, y, ang, age, max_age]
        self.shadow_slashes: list[list[float]] = []

    def restore_bubble_sensors(self) -> None:
        """Safety cleanup guaranteeing no pig ever remains sensor=True if level resets or skill ends early."""
        for entry in self.bubble_entries:
            pig = entry.get("pig")
            if pig is not None and getattr(pig, "shape", None) is not None:
                pig.shape.sensor = False

    def camera_focus_x(self) -> float:
        if self.elapsed < self.select_total:
            return self.origin_x
        t_act = self.elapsed - self.select_total
        if self.skill_key in ("water_lancer", "sea_dragons_surge"):
            if not self.lancer_launched:
                p = min(1.0, t_act / 0.34)
                ideal = (self.lancer_start_x + self.castle_cx) * 0.50
                return self.origin_x + (ideal - self.origin_x) * (1.0 - (1.0 - p) ** 2)
            if self.lancer_finished:
                p_fin = min(1.0, self.lancer_finish_elapsed / 0.35)
                return self.lancer_end_x * (1.0 - p_fin) + self.lancer_breach_x * p_fin
            return self.lancer_cur_x + self.dir * 85.0
        if self.skill_key == "sea_dragons_roar":
            if not self.roar_launched:
                p = min(1.0, t_act / 0.34)
                ideal = (self.roar_start_x + self.roar_target_x) * 0.50
                return self.origin_x + (ideal - self.origin_x) * (1.0 - (1.0 - p) ** 2)
            if not self.roar_detonated:
                return (self.roar_cur_x + self.roar_target_x) * 0.50
            return self.roar_target_x
        if self.skill_key == "water_tsunami":
            if not self.tsunami_started:
                p = min(1.0, t_act / 0.34)
                ideal = (self.tsunami_start_x + self.castle_cx) * 0.50
                return self.origin_x + (ideal - self.origin_x) * (1.0 - (1.0 - p) ** 2)
            return self.tsunami_x + self.dir * 125.0
        if self.skill_key == "water_bubbles":
            p = min(1.0, t_act / 0.42)
            return self.origin_x + (self.castle_cx - self.origin_x) * (1.0 - (1.0 - p) ** 2)
        if self.skill_key == "water_dragon_dance":
            if not self.dance_started:
                p = min(1.0, t_act / 0.35)
                return self.origin_x + (self.castle_cx - self.origin_x) * (1.0 - (1.0 - p) ** 2)
            return self.castle_cx * 0.65 + self.dance_head_x * 0.35
        # Ultimate Water Magic: Leviathan
        p = min(1.0, t_act / 0.35)
        return self.origin_x + (self.ult_focus_x - self.origin_x) * (1.0 - (1.0 - p) ** 2)

    def _move_noelle_to(self, tx: float, ty: float, dt: float, rate: float = 12.0) -> None:
        nb = self.noelle_bird
        if getattr(nb, "alive", False) and getattr(nb, "body", None) is not None:
            cur_x = float(nb.body.position.x)
            cur_y = float(nb.body.position.y)
            nx = cur_x + (tx - cur_x) * min(1.0, dt * rate)
            ny = cur_y + (ty - cur_y) * min(1.0, dt * rate)
            nb.body.position = (nx, ny)
            nb.body.velocity = (0.0, 0.0)
            nb.body.angular_velocity = 0.0
            nb.body.angle = 0.0
            nb.x, nb.y = nx, ny

    def _clear_noelle_trail(self) -> None:
        nb = self.noelle_bird
        if hasattr(nb, "trail_points"):
            nb.trail_points.clear()  # type: ignore[attr-defined]

    def update(self, dt: float, game: object) -> None:
        if not self.alive:
            return
        self.elapsed += dt
        if self.screen_flash > 0.0:
            self.screen_flash = max(0.0, self.screen_flash - dt)

        # Keep Noelle hovering majestically during the 2-Card overhead roulette!
        if self.elapsed < self.select_total:
            self._move_noelle_to(self.origin_x, self.origin_y, dt, rate=18.0)
            if self.elapsed < self.select_spin_dur:
                u = self.elapsed / max(0.01, self.select_spin_dur)
                eased = 1.0 - (1.0 - u) ** 2.35
                step = min(len(self.picker_sequence) - 1, int(eased * len(self.picker_sequence)))
                if step != self.picker_step_idx:
                    self.picker_step_idx = step
                    self.picker_active_idx = self.picker_sequence[step]
                    game.sounds.play("card_tick", volume=0.72, cooldown=0.025)  # type: ignore[attr-defined]
            elif not self.picker_locked:
                self.picker_locked = True
                self.picker_active_idx = self.target_card_idx
                game.sounds.play("card_lock", volume=0.96, cooldown=0.0)  # type: ignore[attr-defined]
                mode = self.form if self.form in ("valkyrie", "undine", "leviathan") else "valkyrie"
                game.particles.spawn_noelle_water_burst(self.origin_x, self.origin_y - 98.0, radius=32.0, mode=mode)  # type: ignore[attr-defined]
                game.particles.add_shake(8.5)  # type: ignore[attr-defined]
            return

        # ------------------------------------------------------------------
        # PHASE 1: ROYAL WATER MAGIC ACTIVATION & SKILL EXECUTION!
        # ------------------------------------------------------------------
        t_act = self.elapsed - self.select_total

        if not self.magic_burst_fired:
            self.magic_burst_fired = True
            self._clear_noelle_trail()
            game.particles.add_shake(12.0)  # type: ignore[attr-defined]
            mode = self.form if self.form in ("valkyrie", "undine", "leviathan") else "valkyrie"
            game.particles.spawn_noelle_water_burst(self.origin_x, self.origin_y, radius=42.0, mode=mode)  # type: ignore[attr-defined]
            if self.skill_key == "sea_dragons_surge":
                game.particles.spawn_text(self.origin_x, self.origin_y - 54.0, "SEA DRAGON'S SURGE!", (108, 228, 255), size=26, duration=1.35)  # type: ignore[attr-defined]
            elif self.skill_key == "water_lancer":
                game.particles.spawn_text(self.origin_x, self.origin_y - 54.0, "WATER LANCER!", (118, 234, 255), size=30, duration=1.45)  # type: ignore[attr-defined]
            elif self.skill_key == "sea_dragons_roar":
                game.particles.spawn_text(self.origin_x, self.origin_y - 54.0, "SEA DRAGON'S ROAR!", (96, 224, 255), size=30, duration=1.45)  # type: ignore[attr-defined]
            elif self.skill_key == "water_tsunami":
                game.particles.spawn_text(self.origin_x, self.origin_y - 54.0, "WATER TSUNAMI!", (84, 252, 244), size=31, duration=1.50)  # type: ignore[attr-defined]
            elif self.skill_key == "water_bubbles":
                game.particles.spawn_text(self.origin_x, self.origin_y - 54.0, "UNDINE WATER BUBBLES!", (118, 255, 248), size=30, duration=1.55)  # type: ignore[attr-defined]
            elif self.skill_key == "water_dragon_dance":
                game.particles.spawn_text(self.origin_x, self.origin_y - 54.0, "WATER DRAGON DANCE!", (255, 218, 86), size=30, duration=1.55)  # type: ignore[attr-defined]
            elif self.skill_key == "ultimate_leviathan":
                game.particles.spawn_text(self.origin_x, self.origin_y - 54.0, "ULTIMATE: LEVIATHAN!", (255, 220, 92), size=32, duration=1.65)  # type: ignore[attr-defined]

        # Age dynamic FX lists
        for r_item in self.lancer_rings:
            r_item[2] += dt
        self.lancer_rings = [r_item for r_item in self.lancer_rings if r_item[2] < r_item[3]]
        for p_item in self.bubble_pop_rings:
            p_item[2] += dt
        self.bubble_pop_rings = [p_item for p_item in self.bubble_pop_rings if p_item[2] < p_item[3]]
        for b_item in self.dance_bites:
            b_item[2] += dt
        self.dance_bites = [b_item for b_item in self.dance_bites if b_item[2] < b_item[3]]
        for s_item in self.shadow_streaks:
            s_item[4] += dt
        self.shadow_streaks = [s_item for s_item in self.shadow_streaks if s_item[4] < s_item[5]]
        for c_item in self.shadow_clones:
            c_item[3] += dt
        self.shadow_clones = [c_item for c_item in self.shadow_clones if c_item[3] < c_item[4]]
        for sl_item in self.shadow_slashes:
            sl_item[3] += dt
        self.shadow_slashes = [sl_item for sl_item in self.shadow_slashes if sl_item[3] < sl_item[4]]

        # ------------------------------------------------------------------
        # SKILL 0 & 1: WATER LANCER (Valkyrie) / SEA DRAGON'S SURGE (Normal)
        # ------------------------------------------------------------------
        if self.skill_key in ("water_lancer", "sea_dragons_surge"):
            is_valk = self.skill_key == "water_lancer"
            charge_dur = 0.56 if is_valk else 0.36
            dash_dur = 0.78 if is_valk else 0.72
            if t_act < charge_dur:
                self._move_noelle_to(self.lancer_start_x, self.lancer_y, dt, rate=15.0)
                self.lancer_cur_x, self.lancer_cur_y = self.lancer_start_x, self.lancer_y
            else:
                if not self.lancer_launched:
                    self.lancer_launched = True
                    self.screen_flash = 0.34 if is_valk else 0.20
                    game.sounds.play("noelle_water_lancer", volume=1.0 if is_valk else 0.85, cooldown=0.0)  # type: ignore[attr-defined]
                    game.particles.add_shake(18.0 if is_valk else 11.0)  # type: ignore[attr-defined]
                    game.particles.spawn_noelle_water_burst(self.lancer_start_x, self.lancer_y, radius=46.0, mode="valkyrie")  # type: ignore[attr-defined]
                dash_t = t_act - charge_dur
                if dash_t <= dash_dur:
                    prev_x = self.lancer_cur_x
                    u = min(1.0, dash_t / dash_dur)
                    s = u * u * (2.2 - 1.2 * u)
                    nx = self.lancer_start_x + (self.lancer_end_x - self.lancer_start_x) * s
                    ny = self.lancer_y + math.sin(u * math.tau * 1.5) * (8.0 if is_valk else 14.0)
                    self.lancer_cur_x, self.lancer_cur_y = nx, ny
                    self._move_noelle_to(nx - self.dir * 52.0, ny, dt, rate=42.0)
                    self.lancer_trail.append((nx, ny))
                    if len(self.lancer_trail) > 36:
                        self.lancer_trail.pop(0)

                    self.lancer_ring_tick += dt
                    if self.lancer_ring_tick >= 0.095:
                        self.lancer_ring_tick -= 0.095
                        self.lancer_rings.append([nx, ny, 0.0, 0.46])
                    game.particles.add_shake(10.0 if is_valk else 6.0)  # type: ignore[attr-defined]

                    # Swept overpowered horizontal armor-piercing lance + 4 flanking spears corridor!
                    x_lo = min(prev_x, nx) - 90.0
                    x_hi = max(prev_x, nx) + 215.0
                    band_h = 330.0 if is_valk else 145.0
                    blk_mult = 1.65 if is_valk else 0.92
                    pig_mult = 1.72 if is_valk else 1.10
                    for blk in list(game.blocks):  # type: ignore[attr-defined]
                        if not blk.alive or id(blk) in self.lancer_hit_blocks:
                            continue
                        bx, by = float(blk.body.position.x), float(blk.body.position.y)
                        if x_lo <= bx <= x_hi and abs(by - ny) <= band_h:
                            self.lancer_hit_blocks.add(id(blk))
                            eff_m = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                            if blk.take_damage(max(290.0 if is_valk else 155.0, (blk.max_hp * blk_mult) / eff_m)):
                                game._destroy_block(blk)  # type: ignore[attr-defined]
                                if random.random() < 0.45:
                                    game.particles.spawn_noelle_water_burst(bx, by, radius=28.0, mode="valkyrie")  # type: ignore[attr-defined]
                            else:
                                blk.body.activate()
                                blk.body.velocity = (self.dir * 520.0, random.uniform(-260.0, -90.0))
                    for pig in list(game.pigs):  # type: ignore[attr-defined]
                        if not pig.alive or id(pig) in self.lancer_hit_pigs:
                            continue
                        px, py = float(pig.body.position.x), float(pig.body.position.y)
                        if x_lo <= px <= x_hi and abs(py - ny) <= band_h + 24.0:
                            self.lancer_hit_pigs.add(id(pig))
                            pig.panic = True
                            if pig.take_damage(max(240.0 if is_valk else 125.0, pig.max_hp * pig_mult)):
                                game._destroy_pig(pig)  # type: ignore[attr-defined]
                                game.particles.spawn_noelle_water_burst(px, py, radius=pig.radius * 1.75, mode="valkyrie")  # type: ignore[attr-defined]
                else:
                    if not self.lancer_finished:
                        self.lancer_finished = True
                        self.lancer_finish_elapsed = 0.0
                        self.screen_flash = 0.30 if is_valk else 0.16
                        bx_f = self.lancer_breach_x if is_valk else self.lancer_cur_x
                        game.particles.add_shake(20.0 if is_valk else 10.0)  # type: ignore[attr-defined]
                        game.particles.spawn_ring(bx_f, GROUND_Y - 155.0, 150.0, (78, 218, 255), duration=0.48, width=9, fill_alpha=64)  # type: ignore[attr-defined]
                        game.particles.spawn_ring(bx_f, GROUND_Y - 155.0, 105.0, (236, 252, 255), duration=0.36, width=6, fill_alpha=76)  # type: ignore[attr-defined]
                        game.particles.spawn_noelle_water_burst(bx_f, GROUND_Y - 65.0, radius=62.0, mode="valkyrie")  # type: ignore[attr-defined]
                    self.lancer_finish_elapsed += dt
                    # Smooth decelerating coast for the dissolving lances over the first 0.44s!
                    if self.lancer_finish_elapsed < 0.44:
                        coast_sp = 420.0 * max(0.0, 1.0 - self.lancer_finish_elapsed / 0.44)
                        self.lancer_cur_x += self.dir * coast_sp * dt
                    self._move_noelle_to(self.lancer_breach_x - self.dir * 120.0, min(self.lancer_y - 42.0, GROUND_Y - 220.0), dt, rate=8.0)

        # ------------------------------------------------------------------
        # SKILL 2 (VALKYRIE): SEA DRAGON'S ROAR (Water Dragon directly hitting Enemy!)
        # ------------------------------------------------------------------
        elif self.skill_key == "sea_dragons_roar":
            charge_dur = 0.56
            dive_dur = 0.96
            if t_act < charge_dur:
                self._move_noelle_to(self.roar_start_x, self.roar_start_y, dt, rate=14.0)
                # Undulate summoned Water Dragon coiling right behind/beside Valkyrie Noelle!
                for i in range(len(self.roar_spine)):
                    f = i / float(max(1, len(self.roar_spine) - 1))
                    sx = self.roar_start_x - self.dir * (f * 260.0)
                    sy = self.roar_start_y + math.sin(self.elapsed * 9.0 - f * 6.5) * (28.0 * (0.35 + f))
                    self.roar_spine[i] = (sx, sy)
                self.roar_cur_x, self.roar_cur_y = self.roar_spine[0]
            else:
                if not self.roar_launched:
                    self.roar_launched = True
                    # Re-lock onto live enemies' freshest center right at launch!
                    live_p = [p for p in game.pigs if p.alive]  # type: ignore[attr-defined]
                    if live_p:
                        self.roar_target_x = sum(float(p.body.position.x) for p in live_p) / len(live_p)
                        self.roar_target_y = max(240.0, min(GROUND_Y - 76.0, sum(float(p.body.position.y) for p in live_p) / len(live_p)))
                    self.screen_flash = 0.32
                    game.sounds.play("noelle_dragon_roar", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                    game.particles.add_shake(18.0)  # type: ignore[attr-defined]
                dive_t = t_act - charge_dur
                if dive_t <= dive_dur:
                    prev_x, prev_y = self.roar_cur_x, self.roar_cur_y
                    u = min(1.0, dive_t / dive_dur)
                    s = u * u * (2.3 - 1.3 * u)
                    nx = self.roar_start_x + (self.roar_target_x - self.roar_start_x) * s
                    ny = self.roar_start_y + (self.roar_target_y - self.roar_start_y) * s + math.sin(u * math.tau * 2.2) * (46.0 * (1.0 - 0.55 * u))
                    if math.hypot(nx - prev_x, ny - prev_y) > 2.0:
                        self.roar_ang = math.atan2(ny - prev_y, nx - prev_x)
                    self.roar_cur_x, self.roar_cur_y = nx, ny
                    self.roar_spine.insert(0, (nx, ny))
                    if len(self.roar_spine) > 22:
                        self.roar_spine.pop()
                    self._move_noelle_to(self.roar_start_x + self.dir * 34.0, self.roar_start_y - 16.0, dt, rate=10.0)
                    game.particles.add_shake(11.0)  # type: ignore[attr-defined]

                    # Dragon head + roaring Hydro-Beam torrent tear through blocks & pigs ahead of its jaws!
                    beam_tip_x = nx + math.cos(self.roar_ang) * 280.0
                    beam_tip_y = ny + math.sin(self.roar_ang) * 280.0
                    for blk in list(game.blocks):  # type: ignore[attr-defined]
                        if not blk.alive or id(blk) in self.roar_hit_blocks:
                            continue
                        bx, by = float(blk.body.position.x), float(blk.body.position.y)
                        if math.hypot(bx - nx, by - ny) <= 225.0 or math.hypot(bx - beam_tip_x, by - beam_tip_y) <= 175.0:
                            self.roar_hit_blocks.add(id(blk))
                            eff_m = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                            if blk.take_damage(max(290.0, (blk.max_hp * 1.65) / eff_m)):
                                game._destroy_block(blk)  # type: ignore[attr-defined]
                                if random.random() < 0.45:
                                    game.particles.spawn_noelle_water_burst(bx, by, radius=28.0, mode="valkyrie")  # type: ignore[attr-defined]
                    for pig in list(game.pigs):  # type: ignore[attr-defined]
                        if not pig.alive or id(pig) in self.roar_hit_pigs:
                            continue
                        px, py = float(pig.body.position.x), float(pig.body.position.y)
                        if math.hypot(px - nx, py - ny) <= 235.0 or math.hypot(px - beam_tip_x, py - beam_tip_y) <= 185.0:
                            self.roar_hit_pigs.add(id(pig))
                            pig.panic = True
                            if pig.take_damage(max(250.0, pig.max_hp * 1.72)):
                                game._destroy_pig(pig)  # type: ignore[attr-defined]
                                game.particles.spawn_noelle_water_burst(px, py, radius=pig.radius * 1.8, mode="valkyrie")  # type: ignore[attr-defined]
                else:
                    if not self.roar_detonated:
                        self.roar_detonated = True
                        self.roar_impact_timer = self.roar_impact_dur
                        self.screen_flash = 0.42
                        cx_r, cy_r = self.roar_target_x, self.roar_target_y
                        game.sounds.play("noelle_tsunami", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                        game.particles.add_shake(30.0)  # type: ignore[attr-defined]
                        game.particles.spawn_ring(cx_r, GROUND_Y - 175.0, 168.0, (54, 198, 255), duration=0.52, width=10, fill_alpha=68)  # type: ignore[attr-defined]
                        game.particles.spawn_ring(cx_r, GROUND_Y - 175.0, 118.0, (226, 250, 255), duration=0.38, width=7, fill_alpha=78)  # type: ignore[attr-defined]
                        game.particles.spawn_noelle_water_burst(cx_r, GROUND_Y - 70.0, radius=72.0, mode="valkyrie")  # type: ignore[attr-defined]
                        for blk in list(game.blocks):  # type: ignore[attr-defined]
                            if not blk.alive:
                                continue
                            bx, by = float(blk.body.position.x), float(blk.body.position.y)
                            if math.hypot(bx - cx_r, by - cy_r) <= 525.0:
                                eff_m = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                                if blk.take_damage(max(280.0, (blk.max_hp * 1.55) / eff_m)):
                                    game._destroy_block(blk)  # type: ignore[attr-defined]
                                else:
                                    blk.body.activate()
                                    push = 1.0 if bx >= cx_r else -1.0
                                    blk.body.velocity = (push * random.uniform(320.0, 560.0), random.uniform(-380.0, -160.0))
                        for pig in list(game.pigs):  # type: ignore[attr-defined]
                            if not pig.alive:
                                continue
                            px, py = float(pig.body.position.x), float(pig.body.position.y)
                            if math.hypot(px - cx_r, py - cy_r) <= 545.0:
                                pig.panic = True
                                if pig.take_damage(max(245.0, pig.max_hp * 1.65)):
                                    game._destroy_pig(pig)  # type: ignore[attr-defined]
                                    game.particles.spawn_noelle_water_burst(px, py, radius=pig.radius * 1.7, mode="valkyrie")  # type: ignore[attr-defined]
                    # Keep Noelle hovering majestically during the entire detonation & dissolve the dragon forward!
                    self._move_noelle_to(self.roar_target_x - self.dir * 260.0, max(195.0, self.roar_start_y - 24.0), dt, rate=5.5)
                    el_det = self.roar_impact_dur - self.roar_impact_timer
                    if el_det < 0.42:
                        drift = 220.0 * max(0.0, 1.0 - el_det / 0.42) * dt
                        self.roar_cur_x += math.cos(self.roar_ang) * drift
                        self.roar_cur_y = min(GROUND_Y - 12.0, self.roar_cur_y + math.sin(self.roar_ang) * drift)
                        self.roar_spine.insert(0, (self.roar_cur_x, self.roar_cur_y))
                        if len(self.roar_spine) > 22:
                            self.roar_spine.pop()
                    self.roar_impact_timer = max(0.0, self.roar_impact_timer - dt)

        # ------------------------------------------------------------------
        # SKILL 3 (UNDINE): WATER TSUNAMI (Gigantic Curling Wave sweeping all Enemies!)
        # ------------------------------------------------------------------
        elif self.skill_key == "water_tsunami":
            swell_dur = 0.52
            sweep_dur = 1.72
            if t_act < swell_dur:
                self._move_noelle_to(self.tsunami_start_x - self.dir * 86.0, GROUND_Y - 265.0, dt, rate=12.0)
                self.tsunami_x = self.tsunami_start_x
            else:
                if not self.tsunami_started:
                    self.tsunami_started = True
                    self.screen_flash = 0.30
                    game.sounds.play("noelle_tsunami", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                    game.particles.add_shake(20.0)  # type: ignore[attr-defined]
                sw_t = t_act - swell_dur
                u = min(1.0, sw_t / sweep_dur)
                prev_tx = self.tsunami_x
                self.tsunami_x = self.tsunami_start_x + (self.tsunami_end_x - self.tsunami_start_x) * (u ** 0.92)
                self._move_noelle_to(self.tsunami_x - self.dir * 120.0, GROUND_Y - 380.0 + math.sin(self.elapsed * 5.0) * 14.0, dt, rate=18.0)

                if sw_t <= sweep_dur + 0.18:
                    game.particles.add_shake(12.0)  # type: ignore[attr-defined]
                    self.tsunami_tick += dt
                    if self.tsunami_tick >= 0.06:
                        self.tsunami_tick = 0.0
                        x_lo = min(prev_tx, self.tsunami_x) - 185.0
                        x_hi = max(prev_tx, self.tsunami_x) + 185.0
                        for blk in list(game.blocks):  # type: ignore[attr-defined]
                            if not blk.alive:
                                continue
                            bx, by = float(blk.body.position.x), float(blk.body.position.y)
                            if x_lo <= bx <= x_hi and by >= GROUND_Y - 475.0:
                                eff_m = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                                dmg = max(145.0, (blk.max_hp * 0.62) / eff_m)
                                if blk.take_damage(dmg):
                                    game._destroy_block(blk)  # type: ignore[attr-defined]
                                    if random.random() < 0.34:
                                        game.particles.spawn_noelle_water_burst(bx, by, radius=24.0, mode="undine")  # type: ignore[attr-defined]
                                else:
                                    blk.body.activate()
                                    blk.body.velocity = (self.dir * random.uniform(380.0, 620.0), random.uniform(-340.0, -140.0))
                        for pig in list(game.pigs):  # type: ignore[attr-defined]
                            if not pig.alive:
                                continue
                            px, py = float(pig.body.position.x), float(pig.body.position.y)
                            if x_lo <= px <= x_hi and py >= GROUND_Y - 485.0:
                                pig.panic = True
                                if pig.take_damage(max(135.0, pig.max_hp * 0.72)):
                                    game._destroy_pig(pig)  # type: ignore[attr-defined]
                                    game.particles.spawn_noelle_water_burst(px, py, radius=pig.radius * 1.7, mode="undine")  # type: ignore[attr-defined]
                                else:
                                    pig.body.activate()
                                    pig.body.velocity = (self.dir * random.uniform(340.0, 560.0), random.uniform(-320.0, -160.0))

        # ------------------------------------------------------------------
        # SKILL 4 (UNDINE): WATER BUBBLES (Half of Enemies -> Sky Lift 3.0s -> POP -> Fall!)
        # ------------------------------------------------------------------
        elif self.skill_key == "water_bubbles":
            self._move_noelle_to(self.castle_min_x - self.dir * 130.0 if self.dir > 0 else self.castle_max_x + 130.0, 215.0 + math.sin(self.elapsed * 4.0) * 12.0, dt, rate=10.0)
            if not self.bubbles_cast:
                self.bubbles_cast = True
                game.sounds.play("noelle_bubble_cast", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                live_pigs = [p for p in game.pigs if p.alive]  # type: ignore[attr-defined]
                if live_pigs:
                    rng_b = random.Random(int(self.origin_x * 13 + len(live_pigs) * 97))
                    shuffled = list(live_pigs)
                    rng_b.shuffle(shuffled)
                    half_n = max(1, (len(shuffled) + 1) // 2)
                    chosen_pigs = shuffled[:half_n]
                    for idx, pig in enumerate(chosen_pigs):
                        px0, py0 = float(pig.body.position.x), float(pig.body.position.y)
                        # Distribute sky targets cleanly BELOW the top HUD card so every floating bubble is 100% visible!
                        sky_y = rng_b.uniform(138.0, 198.0)
                        sky_x = max(self.castle_min_x - 40.0, min(self.castle_max_x + 40.0, px0 + rng_b.uniform(-75.0, 75.0)))
                        self.bubble_entries.append({
                            "pig": pig,
                            "start_x": px0,
                            "start_y": py0,
                            "sky_x": sky_x,
                            "sky_y": sky_y,
                            "phase": rng_b.uniform(0.0, math.tau),
                            "radius": max(28.0, pig.radius * 1.85),
                        })

            cast_end = self.bubble_cast_dur
            pop_time = cast_end + self.bubble_hold_duration  # EXACTLY 3.00 seconds of sky ascent & float!
            if t_act < cast_end:
                # Homing translucent bubbles traveling from Noelle to the selected half of enemies!
                pass
            elif t_act < pop_time:
                if not self.bubbles_captured:
                    self.bubbles_captured = True
                    game.particles.add_shake(7.0)  # type: ignore[attr-defined]
                    for entry in self.bubble_entries:
                        pig = entry["pig"]
                        if pig.alive:
                            entry["start_x"] = float(pig.body.position.x)
                            entry["start_y"] = float(pig.body.position.y)
                            if not getattr(pig, "is_boss", False):
                                pig.shape.sensor = True  # Phase cleanly upward through ceilings into open sky!
                            pig.panic = True
                            game.particles.spawn_ring(entry["start_x"], entry["start_y"], entry["radius"] * 1.45, (86, 250, 244), duration=0.34, width=4, fill_alpha=56)  # type: ignore[attr-defined]
                # Smoothly lift trapped pigs HIGH into the sky and float/bob them for 3.0 full seconds!
                hold_u = min(1.0, (t_act - cast_end) / self.bubble_hold_duration)
                rise_u = 1.0 - (1.0 - min(1.0, hold_u / 0.52)) ** 2.6
                for entry in self.bubble_entries:
                    pig = entry["pig"]
                    if not pig.alive:
                        continue
                    pig.panic = True
                    if getattr(pig, "is_boss", False):
                        # Colossal Bosses resist full sky lift — trap in pressurized Aqua-Sphere slightly above ground!
                        ph = entry["phase"] + self.elapsed * 4.2
                        bx = entry["start_x"] + math.sin(ph) * 10.0
                        by = entry["start_y"] - 36.0 * rise_u + math.cos(ph * 1.4) * 6.0
                        pig.body.position = (bx, by)
                        pig.body.velocity = (0.0, 0.0)
                        pig.body.angular_velocity = math.sin(ph) * 0.4
                        continue
                    pig.shape.sensor = True
                    ph = entry["phase"] + self.elapsed * 3.8
                    bx = entry["start_x"] + (entry["sky_x"] - entry["start_x"]) * rise_u + math.sin(ph) * 16.0
                    by = entry["start_y"] + (entry["sky_y"] - entry["start_y"]) * rise_u + math.cos(ph * 1.3) * 9.0
                    pig.body.position = (bx, by)
                    pig.body.velocity = (0.0, 0.0)
                    pig.body.angular_velocity = math.sin(ph) * 2.2
            else:
                if not self.bubbles_popped:
                    self.bubbles_popped = True
                    self.screen_flash = 0.24
                    game.sounds.play("noelle_bubble_pop", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                    game.particles.add_shake(14.0)  # type: ignore[attr-defined]
                    game.particles.spawn_text(self.castle_cx, 126.0, "BUBBLES POP!", (126, 255, 248), size=32, duration=1.25)  # type: ignore[attr-defined]
                    for entry in self.bubble_entries:
                        pig = entry["pig"]
                        if not pig.alive:
                            continue
                        px, py = float(pig.body.position.x), float(pig.body.position.y)
                        pig.shape.sensor = False
                        pig.panic = True
                        pig.body.activate()
                        self.bubble_pop_rings.append([px, py, 0.0, 0.42])
                        game.particles.spawn_noelle_bubble_pop(px, py, radius=entry["radius"])  # type: ignore[attr-defined]
                        if getattr(pig, "is_boss", False):
                            # Detonate pressurized Aqua-Sphere directly on the Boss for heavy hydro burst damage!
                            if pig.take_damage(pig.max_hp * 0.30):
                                game._destroy_pig(pig)  # type: ignore[attr-defined]
                        else:
                            pig.water_bubble_drop_armed = True
                            # Drop naturally from the high sky with brisk falling velocity so they crash hard below!
                            pig.body.velocity = (random.uniform(-65.0, 65.0), random.uniform(165.0, 260.0))
                            pig.body.angular_velocity = random.uniform(-8.0, 8.0)

        # ------------------------------------------------------------------
        # SKILL 5 (LEVIATHAN): WATER DRAGON DANCE (Looping Eating Dragon for 4.0s!)
        # ------------------------------------------------------------------
        elif self.skill_key == "water_dragon_dance":
            summon_dur = 0.45
            dance_dur = 4.00  # EXACTLY 4.0 SECONDS of waving & looping devouring!
            if t_act < summon_dur:
                self._move_noelle_to(self.roar_start_x - self.dir * 38.0, 210.0, dt, rate=14.0)
                self.dance_head_x = self.roar_start_x
                self.dance_head_y = max(210.0, self.castle_top_y + 12.0)
                for i in range(len(self.dance_spine)):
                    f = i / float(max(1, len(self.dance_spine) - 1))
                    self.dance_spine[i] = (
                        self.dance_head_x - self.dir * f * 310.0,
                        self.dance_head_y + math.sin(self.elapsed * 8.5 - f * 6.0) * 28.0,
                    )
            else:
                if not self.dance_started:
                    self.dance_started = True
                    self.screen_flash = 0.28
                    game.sounds.play("noelle_dragon_dance", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                    game.particles.add_shake(16.0)  # type: ignore[attr-defined]
                dt_dance = t_act - summon_dur
                self._move_noelle_to(self.castle_cx - self.dir * 260.0, 182.0 + math.sin(self.elapsed * 4.2) * 14.0, dt, rate=6.0)

                if dt_dance <= dance_dur:
                    u = dt_dance / dance_dur
                    # Sweeping figure-8 / multi-loop sinusoidal wave threading ALL enemies across the fortress!
                    span_x = max(260.0, (self.castle_max_x - self.castle_min_x) * 0.58 + 115.0)
                    mid_y = max(255.0, min(GROUND_Y - 165.0, (self.castle_top_y + GROUND_Y - 60.0) * 0.5))
                    amp_y = max(95.0, min(195.0, (GROUND_Y - 70.0 - self.castle_top_y) * 0.48))
                    # Smooth multi-loop figure-8 curve + gentle attraction toward live pigs!
                    ang_x = u * math.tau * 2.25 - math.pi * 0.5
                    ang_y = u * math.tau * 4.50
                    target_x = self.castle_cx + math.sin(ang_x) * span_x
                    target_y = max(145.0, min(GROUND_Y - 56.0, mid_y + math.sin(ang_y) * amp_y))
                    live_p = [p for p in game.pigs if p.alive]  # type: ignore[attr-defined]
                    if live_p:
                        nearest = min(live_p, key=lambda p: math.hypot(float(p.body.position.x) - target_x, float(p.body.position.y) - target_y))
                        target_x = target_x * 0.68 + float(nearest.body.position.x) * 0.32
                        target_y = target_y * 0.68 + float(nearest.body.position.y) * 0.32
                    prev_x, prev_y = self.dance_head_x, self.dance_head_y
                    self.dance_head_x += (target_x - self.dance_head_x) * min(1.0, dt * 11.5)
                    self.dance_head_y += (target_y - self.dance_head_y) * min(1.0, dt * 11.5)
                    if math.hypot(self.dance_head_x - prev_x, self.dance_head_y - prev_y) > 2.0:
                        self.dance_ang = math.atan2(self.dance_head_y - prev_y, self.dance_head_x - prev_x)
                    self.dance_spine.insert(0, (self.dance_head_x, self.dance_head_y))
                    if len(self.dance_spine) > 30:
                        self.dance_spine.pop()

                    # Periodic roaring ocean-dance SFX
                    self.dance_sfx_tick += dt
                    if self.dance_sfx_tick >= 1.15:
                        self.dance_sfx_tick = 0.0
                        game.sounds.play("noelle_dragon_dance", volume=0.78, cooldown=0.2)  # type: ignore[attr-defined]

                    # Rhythmic Chomping / Eating damage along dragon head & front coils!
                    self.dance_chomp = max(0.0, self.dance_chomp - dt * 4.5)
                    for k_cd in list(self.dance_cooldowns.keys()):
                        self.dance_cooldowns[k_cd] -= dt
                        if self.dance_cooldowns[k_cd] <= 0.0:
                            del self.dance_cooldowns[k_cd]

                    hx, hy = self.dance_head_x, self.dance_head_y
                    ate_something = False
                    for blk in list(game.blocks):  # type: ignore[attr-defined]
                        if not blk.alive or id(blk) in self.dance_cooldowns:
                            continue
                        bx, by = float(blk.body.position.x), float(blk.body.position.y)
                        if math.hypot(bx - hx, by - hy) <= 178.0:
                            self.dance_cooldowns[id(blk)] = 0.30
                            eff_m = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                            if blk.take_damage(max(195.0, (blk.max_hp * 0.96) / eff_m)):
                                game._destroy_block(blk)  # type: ignore[attr-defined]
                                ate_something = True
                            else:
                                blk.body.activate()
                                blk.body.velocity = (math.cos(self.dance_ang) * 340.0, -240.0)
                    for pig in list(game.pigs):  # type: ignore[attr-defined]
                        if not pig.alive or id(pig) in self.dance_cooldowns:
                            continue
                        px, py = float(pig.body.position.x), float(pig.body.position.y)
                        if math.hypot(px - hx, py - hy) <= 192.0:
                            self.dance_cooldowns[id(pig)] = 0.28
                            pig.panic = True
                            ate_something = True
                            if pig.take_damage(max(185.0, pig.max_hp * 1.05)):
                                game._destroy_pig(pig)  # type: ignore[attr-defined]
                                game.particles.spawn_noelle_water_burst(px, py, radius=pig.radius * 1.8, mode="leviathan")  # type: ignore[attr-defined]
                            else:
                                pig.body.activate()
                                pig.body.velocity = (math.cos(self.dance_ang) * 280.0, -220.0)
                    if ate_something:
                        self.dance_chomp = 1.0
                        self.dance_bites.append([hx + math.cos(self.dance_ang) * 38.0, hy + math.sin(self.dance_ang) * 38.0, 0.0, 0.40])
                        game.particles.add_shake(9.5)  # type: ignore[attr-defined]
                else:
                    # Coiling gracefully upward into the sky at the end of the 4.0s devour dance!
                    self.dance_head_y -= dt * 520.0
                    self.dance_head_x += self.dir * dt * 180.0
                    self.dance_ang = math.atan2(-520.0, self.dir * 180.0)
                    self.dance_spine.insert(0, (self.dance_head_x, self.dance_head_y))
                    if len(self.dance_spine) > 30:
                        self.dance_spine.pop()

        # ------------------------------------------------------------------
        # SKILL 6 (LEVIATHAN): ULTIMATE WATER MAGIC LEVIATHAN (Back-to-back Shadow Strikes up to 10.0s!)
        # ------------------------------------------------------------------
        elif self.skill_key == "ultimate_leviathan":
            awaken_dur = 0.55
            if t_act < awaken_dur:
                self._move_noelle_to(self.roar_start_x, 225.0, dt, rate=12.0)
                self.ult_cur_x, self.ult_cur_y = self.roar_start_x, 225.0
                self.ult_dash_ex, self.ult_dash_ey = self.roar_start_x, 225.0
                self.ult_focus_x = self.castle_cx
            elif not self.ult_finishing:
                if not self.ult_started:
                    self.ult_started = True
                    self.screen_flash = 0.34
                    game.sounds.play("noelle_transform_leviathan", volume=0.92, cooldown=0.0)  # type: ignore[attr-defined]
                    game.particles.add_shake(16.0)  # type: ignore[attr-defined]
                self.ult_blitz_elapsed += dt
                self.ult_strike_tick += dt

                # Smoothly glide Noelle along her current shadow-dash trajectory every frame (not instant blinking!)
                self._move_noelle_to(self.ult_dash_ex, self.ult_dash_ey, dt, rate=12.5)

                live_pigs = [p for p in game.pigs if p.alive]  # type: ignore[attr-defined]
                live_blocks = [b for b in game.blocks if b.alive]  # type: ignore[attr-defined]

                # Smooth, readable back-to-back shadow strikes every 0.30s up to 10.0s!
                if self.ult_strike_tick >= 0.30:
                    self.ult_strike_tick -= 0.30
                    target_entity = None
                    tx, ty = self.castle_cx, GROUND_Y - 160.0
                    if live_pigs:
                        target_entity = live_pigs[self.ult_target_idx % len(live_pigs)]
                        self.ult_target_idx += 1
                        tx, ty = float(target_entity.body.position.x), float(target_entity.body.position.y)
                    elif live_blocks:
                        target_entity = live_blocks[self.ult_target_idx % len(live_blocks)]
                        self.ult_target_idx += 1
                        tx, ty = float(target_entity.body.position.x), float(target_entity.body.position.y)
                    else:
                        tx = self.castle_cx + random.uniform(-240.0, 240.0)
                        ty = random.uniform(max(190.0, self.castle_top_y), GROUND_Y - 64.0)

                    # Compute sharp back-to-back shadow dash vector slashing cleanly THROUGH the target!
                    dx = tx - self.ult_cur_x
                    dy = ty - self.ult_cur_y
                    if math.hypot(dx, dy) < 110.0:
                        rand_a = random.uniform(-math.pi, math.pi)
                        self.ult_cur_x = tx - math.cos(rand_a) * 235.0
                        self.ult_cur_y = max(135.0, min(GROUND_Y - 58.0, ty - math.sin(rand_a) * 180.0))
                        dx = tx - self.ult_cur_x
                        dy = ty - self.ult_cur_y
                    ang = math.atan2(dy, dx)
                    over = 155.0
                    ex = max(160.0, min(WORLD_WIDTH - 160.0, tx + math.cos(ang) * over))
                    ey = max(135.0, min(GROUND_Y - 58.0, ty + math.sin(ang) * over))

                    # Record curved sakuga shadow-dash streak, lingering shadow clones & starburst impact slash!
                    bend = 1.0 if (self.ult_strike_count % 2 == 0) else -1.0
                    self.shadow_streaks.append([self.ult_cur_x, self.ult_cur_y, ex, ey, 0.0, 1.15, bend])
                    self.shadow_clones.append([self.ult_cur_x, self.ult_cur_y, ang, 0.0, 1.05])
                    self.shadow_clones.append([ex, ey, ang, 0.0, 0.92])
                    self.shadow_slashes.append([tx, ty, ang, 0.0, 0.85])
                    if len(self.shadow_streaks) > 18:
                        self.shadow_streaks.pop(0)
                    if len(self.shadow_clones) > 14:
                        self.shadow_clones.pop(0)

                    self.ult_cur_x, self.ult_cur_y = ex, ey
                    self.ult_dash_ex, self.ult_dash_ey = ex, ey
                    self.ult_focus_x = self.ult_focus_x * 0.78 + tx * 0.22
                    self.ult_strike_count += 1

                    game.sounds.play("noelle_shadow_strike", volume=0.75, cooldown=0.10)  # type: ignore[attr-defined]
                    game.particles.add_shake(6.8)  # type: ignore[attr-defined]
                    game.particles.spawn_noelle_water_burst(tx, ty, radius=32.0, mode="leviathan")  # type: ignore[attr-defined]

                    # Focused draconic shadow-lance strike damaging the target pig & surrounding castle walls!
                    for pig in list(game.pigs):  # type: ignore[attr-defined]
                        if not pig.alive:
                            continue
                        px, py = float(pig.body.position.x), float(pig.body.position.y)
                        dist_p = math.hypot(px - tx, py - ty)
                        if pig is target_entity or dist_p <= 142.0:
                            pig.panic = True
                            dmg_p = max(115.0, pig.max_hp * (0.66 if pig is target_entity else 0.44))
                            if pig.take_damage(dmg_p):
                                game._destroy_pig(pig)  # type: ignore[attr-defined]
                                game.particles.spawn_noelle_water_burst(px, py, radius=pig.radius * 1.8, mode="leviathan")  # type: ignore[attr-defined]
                    for blk in list(game.blocks):  # type: ignore[attr-defined]
                        if not blk.alive:
                            continue
                        bx, by = float(blk.body.position.x), float(blk.body.position.y)
                        if math.hypot(bx - tx, by - ty) <= 162.0:
                            eff_m = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                            if blk.take_damage(max(210.0, (blk.max_hp * 0.88) / eff_m)):
                                game._destroy_block(blk)  # type: ignore[attr-defined]

                # Finish cleanly once 10.0s cap is hit OR all pigs are defeated after a gratifying >= 2.0s blitz!
                no_pigs_left = not any(p.alive for p in game.pigs)  # type: ignore[attr-defined]
                if self.ult_blitz_elapsed >= self.ult_max_blitz or (no_pigs_left and self.ult_blitz_elapsed >= 2.00):
                    self.ult_finishing = True
                    self.ult_finish_elapsed = 0.0
                    self.screen_flash = 0.50
                    game.sounds.play("noelle_leviathan_finale", volume=1.0, cooldown=0.0)  # type: ignore[attr-defined]
                    game.particles.add_shake(30.0)  # type: ignore[attr-defined]
                    game.particles.spawn_ring(self.castle_cx, GROUND_Y - 140.0, 580.0, (28, 166, 255), duration=0.62, width=15, fill_alpha=92)  # type: ignore[attr-defined]
                    game.particles.spawn_ring(self.castle_cx, GROUND_Y - 140.0, 410.0, (255, 214, 78), duration=0.50, width=10, fill_alpha=82)  # type: ignore[attr-defined]
                    game.particles.spawn_noelle_water_burst(self.castle_cx, GROUND_Y - 140.0, radius=72.0, mode="leviathan")  # type: ignore[attr-defined]
                    # Sea-God Leviathan Finisher Nova obliterates remaining castle ruins!
                    for blk in list(game.blocks):  # type: ignore[attr-defined]
                        if blk.alive and math.hypot(float(blk.body.position.x) - self.castle_cx, float(blk.body.position.y) - (GROUND_Y - 140.0)) <= 560.0:
                            eff_m = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                            if blk.take_damage(max(260.0, (blk.max_hp * 1.45) / eff_m)):
                                game._destroy_block(blk)  # type: ignore[attr-defined]
                    self._move_noelle_to(self.castle_cx, GROUND_Y - 210.0, 1.0, rate=60.0)
            else:
                self.ult_finish_elapsed += dt
                self._move_noelle_to(self.castle_cx, GROUND_Y - 210.0, dt, rate=10.0)
                if self.ult_finish_elapsed >= self.ult_finish_dur:
                    self.alive = False
                    return

        if self.elapsed >= self.duration:
            self.restore_bubble_sensors()
            self.alive = False

    # ------------------------------------------------------------------
    # PROCEDURAL WATER MAGIC ARTWORK HELPERS
    # ------------------------------------------------------------------

    def _draw_water_magic_circle(
        self,
        surface: pygame.Surface,
        cx: float,
        cy: float,
        radius: float,
        rot: float,
        alpha: float = 1.0,
        mode: str = "valkyrie",
        tilt_ang: float | None = None,
        foreshorten: float = 0.36,
    ) -> None:
        if radius < 6.0 or alpha <= 0.02:
            return
        r = int(radius)
        sz = r * 2 + 24
        mc = sz // 2
        surf = pygame.Surface((sz, sz), pygame.SRCALPHA)
        if mode == "undine":
            c_out, c_mid, c_in = (42, 232, 228), (255, 234, 146), (228, 255, 252)
        elif mode == "leviathan":
            c_out, c_mid, c_in = (20, 92, 218), (255, 214, 76), (112, 242, 255)
        else:
            c_out, c_mid, c_in = (38, 174, 255), (156, 236, 255), (242, 252, 255)

        def pt(rad_v: float, ang_v: float) -> tuple[float, float]:
            lx = math.cos(ang_v) * rad_v
            ly = math.sin(ang_v) * rad_v
            if tilt_ang is not None:
                lx *= foreshorten
                ct, st_v = math.cos(tilt_ang), math.sin(tilt_ang)
                return (mc + lx * ct - ly * st_v, mc + lx * st_v + ly * ct)
            return (mc + lx, mc + ly)

        a_out = max(0, min(255, int(218 * alpha)))
        a_mid = max(0, min(255, int(235 * alpha)))
        ring_out = [pt(r, k * math.tau / 36.0) for k in range(36)]
        ring_in = [pt(r * 0.80, k * math.tau / 36.0) for k in range(36)]
        pygame.draw.polygon(surf, (*c_out, a_out), ring_out, 4)
        pygame.draw.polygon(surf, (*c_mid, a_mid), ring_out, 2)
        pygame.draw.polygon(surf, (*c_in, int(a_mid * 0.85)), ring_in, 1)

        # Royal 6-Point Water-Crystal Star inside the circle!
        for off in (0.0, math.pi / 3.0):
            tri = [pt(r * 0.78, rot + off + i * (math.tau / 3.0)) for i in range(3)]
            pygame.draw.polygon(surf, (*c_mid, int(195 * alpha)), tri, 2)
        for ti in range(12):
            ta = -rot * 1.4 + ti * (math.tau / 12.0)
            pygame.draw.line(surf, (*c_in, int(185 * alpha)), pt(r * 0.80, ta), pt(r * 0.99, ta), 2)
        surface.blit(surf, (int(cx - mc), int(cy - mc)))

    def _draw_water_lance(
        self,
        surface: pygame.Surface,
        ox: float,
        oy: float,
        ang: float,
        length: float,
        anim_time: float,
        scale: float = 1.0,
        charging: bool = False,
    ) -> None:
        """Draw Noelle's Royal Seraphic Water Valkyrie Lance: faceted helical crystal spearhead, 4-plume winged crossguard,
        royal aquamarine gem, sculpted golden collars, prismatic Mach bow-shock & tip star flare!"""
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = -sa, ca

        def lp(along: float, across: float) -> tuple[float, float]:
            return (ox + ca * along + px * across, oy + sa * along + py * across)

        nose = lp(length * 1.06, 0.0)

        # 1. 4-Layer Translucent Prismatic Mach-Shock Bow Cone wrapping the colossal Water Lance!
        if not charging:
            for s_rad, s_back, s_col in (
                (124.0 * scale, 245.0 * scale, (16, 112, 236, 72)),
                (90.0 * scale, 198.0 * scale, (44, 196, 255, 114)),
                (56.0 * scale, 148.0 * scale, (148, 240, 255, 162)),
                (30.0 * scale, 96.0 * scale, (242, 254, 255, 206)),
            ):
                arc_out, arc_in = [], []
                for k in range(23):
                    u = (k / 22.0) * 2.0 - 1.0
                    bd = (u * u) * s_back
                    ld = u * s_rad
                    arc_out.append((nose[0] - ca * bd + px * ld, nose[1] - sa * bd + py * ld))
                    bd2 = bd + (1.0 - u * u) * 32.0 * scale + 12.0 * scale
                    arc_in.append((nose[0] - ca * bd2 + px * (ld * 0.78), nose[1] - sa * bd2 + py * (ld * 0.78)))
                pygame.draw.polygon(surface, s_col, arc_out + list(reversed(arc_in)))
            bow_razor = [
                (
                    nose[0] - ca * (((k / 22.0) * 2.0 - 1.0) ** 2 * 144.0 * scale) + px * (((k / 22.0) * 2.0 - 1.0) * 68.0 * scale),
                    nose[1] - sa * (((k / 22.0) * 2.0 - 1.0) ** 2 * 144.0 * scale) + py * (((k / 22.0) * 2.0 - 1.0) * 68.0 * scale),
                )
                for k in range(23)
            ]
            pygame.draw.lines(surface, (248, 254, 255, 244), False, bow_razor, max(2, int(3.4 * scale)))

        # 2. Trailing Silky Liquid-White Ribbon Banners & Sculpted Diamond Pommel at Rear!
        for sd_r, ph_b in ((-1.0, 0.0), (1.0, 1.8)):
            rib_tail = []
            for k in range(10):
                f = k / 9.0
                along_r = -54.0 * scale - f * (72.0 * scale)
                ac_r = sd_r * (6.0 + f * 24.0) * scale + math.sin(anim_time * 24.0 - f * 5.0 + ph_b) * (8.0 * f * scale)
                rib_tail.append(lp(along_r, ac_r))
            pygame.draw.lines(surface, (148, 240, 255, 192), False, rib_tail, max(2, int(4.0 * scale)))
            pygame.draw.lines(surface, (244, 254, 255, 232), False, rib_tail, max(1, int(1.6 * scale)))

        pommel = [lp(-72.0 * scale, 0.0), lp(-52.0 * scale, -12.0 * scale), lp(-38.0 * scale, 0.0), lp(-52.0 * scale, 12.0 * scale)]
        pygame.draw.polygon(surface, (36, 174, 252, 238), pommel)
        pygame.draw.polygon(surface, (255, 224, 108, 244), pommel, max(1, int(1.8 * scale)))

        # 3. Sculpted Tapered Royal Liquid-Crystal Shaft with Embossed Golden Collar Rings!
        shaft = [
            lp(-48.0 * scale, -7.5 * scale),
            lp(length * 0.54, -14.5 * scale),
            lp(length * 0.54, 14.5 * scale),
            lp(-48.0 * scale, 7.5 * scale),
        ]
        shaft_shad = [lp(-48.0 * scale, 0.0), lp(length * 0.54, 0.0), lp(length * 0.54, 14.5 * scale), lp(-48.0 * scale, 7.5 * scale)]
        shaft_hi = [lp(-44.0 * scale, -5.0 * scale), lp(length * 0.54, -9.0 * scale), lp(length * 0.54, -1.5 * scale), lp(-44.0 * scale, -1.0 * scale)]
        pygame.draw.polygon(surface, (26, 138, 246, 242), shaft)
        pygame.draw.polygon(surface, (14, 86, 206, 218), shaft_shad)
        pygame.draw.polygon(surface, (176, 244, 255, 236), shaft_hi)
        pygame.draw.polygon(surface, (238, 254, 255, 248), shaft, max(1, int(2.0 * scale)))
        for collar_f in (0.14, 0.34, 0.49):
            cw_c = (9.5 + collar_f * 11.0) * scale
            c_pts = [lp(length * collar_f - 4.0 * scale, -cw_c), lp(length * collar_f + 4.0 * scale, -cw_c), lp(length * collar_f + 4.0 * scale, cw_c), lp(length * collar_f - 4.0 * scale, cw_c)]
            pygame.draw.polygon(surface, (255, 222, 98, 242), c_pts)
            pygame.draw.polygon(surface, (255, 250, 222, 248), c_pts, 1)

        # 4. ORNATE 4-PLUME ANGELIC VALKYRIE WING CROSSGUARD + ROYAL AQUAMARINE CORE GEM!
        for side in (-1.0, 1.0):
            for fi, (base_f, arch_f, tip_f, sp_w) in enumerate((
                (0.52, 0.38, 0.24, 78.0),
                (0.55, 0.44, 0.32, 62.0),
                (0.58, 0.50, 0.40, 46.0),
                (0.60, 0.55, 0.48, 30.0),
            )):
                wg_out = [
                    lp(length * base_f, side * 11.0 * scale),
                    lp(length * arch_f, side * (sp_w * 0.68) * scale),
                    lp(length * tip_f, side * sp_w * scale),
                    lp(length * (base_f + 0.08), side * (sp_w * 0.42) * scale),
                ]
                wg_in = [
                    lp(length * (base_f + 0.01), side * 12.0 * scale),
                    lp(length * (arch_f + 0.02), side * (sp_w * 0.56) * scale),
                    lp(length * (tip_f + 0.03), side * (sp_w * 0.88) * scale),
                    lp(length * (base_f + 0.06), side * (sp_w * 0.34) * scale),
                ]
                pygame.draw.polygon(surface, (36, 178, 255, 206 + fi * 10), wg_out)
                pygame.draw.polygon(surface, (168, 244, 255, 218), wg_in)
                pygame.draw.polygon(surface, (242, 254, 255, 248), wg_out, max(1, int(1.8 * scale)))
                if fi == 0:
                    # Golden Royal Valkyrie Wing Filigree Spine Rib!
                    pygame.draw.line(surface, (255, 224, 98, 244), lp(length * base_f, side * 12.0 * scale), lp(length * (tip_f + 0.04), side * (sp_w * 0.86) * scale), max(2, int(2.4 * scale)))

        # Sculpted 3D-Faceted Helical Diamond-Crystal Spearhead!
        head_out = [
            lp(length * 0.52, -32.0 * scale),
            lp(length * 0.68, -26.0 * scale),
            lp(length * 0.86, -15.0 * scale),
            lp(length * 1.06, 0.0),
            lp(length * 0.86, 15.0 * scale),
            lp(length * 0.68, 26.0 * scale),
            lp(length * 0.52, 32.0 * scale),
            lp(length * 0.58, 0.0),
        ]
        head_top = [lp(length * 0.54, -26.0 * scale), lp(length * 0.84, -13.0 * scale), lp(length * 1.05, 0.0), lp(length * 0.58, 0.0)]
        head_bot = [lp(length * 0.54, 26.0 * scale), lp(length * 0.84, 13.0 * scale), lp(length * 1.05, 0.0), lp(length * 0.58, 0.0)]
        pygame.draw.polygon(surface, (42, 188, 255, 245), head_out)
        pygame.draw.polygon(surface, (186, 248, 255, 242), head_top)
        pygame.draw.polygon(surface, (18, 114, 232, 228), head_bot)
        pygame.draw.polygon(surface, (248, 254, 255, 252), head_out, max(2, int(2.2 * scale)))

        # 6 Animated Scrolling Helical Crystal Fluted Grooves rotating along the spearhead cone!
        scroll = (anim_time * 2.8) % 1.0
        for k in range(6):
            f0 = 0.55 + ((k + scroll) / 6.0) * 0.44
            f1 = min(1.03, f0 + 0.075)
            hw0 = max(2.0, (1.0 - (f0 - 0.52) / 0.54) * 28.0 * scale)
            hw1 = max(1.0, (1.0 - (f1 - 0.52) / 0.54) * 26.0 * scale)
            pygame.draw.line(surface, (246, 254, 255, 236), lp(length * f0, -hw0), lp(length * f1, hw1 * 0.82), max(1, int(2.2 * scale)))
            pygame.draw.line(surface, (16, 102, 218, 182), lp(length * (f0 + 0.01), -hw0 * 0.92), lp(length * (f1 + 0.01), hw1 * 0.72), max(1, int(1.4 * scale)))

        # Blinding White-Aqua Central Fuller Spine + Royal Core Gem at Crossguard!
        pygame.draw.line(surface, (255, 255, 255, 252), lp(-40.0 * scale, 0.0), lp(length * 1.04, 0.0), max(2, int(3.8 * scale)))
        gem_c = lp(length * 0.56, 0.0)
        gr_s = max(6.0, 12.5 * scale)
        gem_pts = [lp(length * 0.56 + gr_s * 1.25, 0.0), lp(length * 0.56, -gr_s * 0.82), lp(length * 0.56 - gr_s * 1.15, 0.0), lp(length * 0.56, gr_s * 0.82)]
        pygame.draw.polygon(surface, (96, 248, 255, 252), gem_pts)
        pygame.draw.polygon(surface, (255, 224, 98, 252), gem_pts, max(2, int(2.2 * scale)))
        pygame.draw.circle(surface, WHITE, (int(gem_c[0]), int(gem_c[1])), max(2, int(4.2 * scale)))

        # 5. Triple Counter-Spiraling High-Pressure Liquid Vortex + Golden-Aqua Mana Filaments!
        for ph_r, col_r, w_r in (
            (0.0, (244, 254, 255, 240), 3.4),
            (math.pi, (88, 228, 255, 226), 4.2),
            (math.pi * 0.5, (255, 232, 134, 196), 2.0),
        ):
            rib = []
            for k in range(26):
                f = k / 25.0
                along = -40.0 * scale + f * (length * 1.02)
                amp = (26.0 * (1.0 - f * 0.58) + 14.0 * math.sin(f * math.pi)) * scale
                wob = math.sin(f * math.tau * 3.8 - anim_time * 34.0 + ph_r) * amp
                rib.append(lp(along, wob))
            pygame.draw.lines(surface, col_r, False, rib, max(1, int(w_r * scale)))

        # 6. Dazzling 8-Point Prismatic Star Flare gleaming right at the razor Lance Tip!
        flare_r = (26.0 + 7.0 * math.sin(anim_time * 22.0)) * scale
        for fi in range(8):
            fa = anim_time * 4.5 + fi * (math.tau / 8.0)
            fr = flare_r if fi % 2 == 0 else flare_r * 0.48
            pygame.draw.line(surface, (255, 255, 255, 246) if fi % 2 == 0 else (126, 242, 255, 228), nose, (nose[0] + math.cos(fa) * fr, nose[1] + math.sin(fa) * fr), max(1, int((3.0 if fi % 2 == 0 else 1.8) * scale)))
        pygame.draw.circle(surface, (248, 254, 255, 250), (int(nose[0]), int(nose[1])), max(3, int(6.5 * scale)))

    def _draw_water_dragon(
        self,
        surface: pygame.Surface,
        spine_world: list[tuple[float, float]],
        head_ang: float,
        cam_x: float,
        anim_time: float,
        leviathan: bool = False,
        chomp: float = 0.0,
        alpha: float = 1.0,
    ) -> None:
        """Draw Majestic Black Clover Anime SEA DRAGON'S ROAR or SEA-GOD LEVIATHAN DRAGON:
        Layered luminous water-scales, continuous silky dorsal fin-wave crest, orbital neck rings,
        sculpted curved Oriental dragon skull, branched crystal sea-antlers, billowing liquid lion-mane & roaring jaws!"""
        if len(spine_world) < 3 or alpha <= 0.02:
            return
        pts = [(x - cam_x, y) for x, y in spine_world]
        n = len(pts)

        normals: list[tuple[float, float]] = []
        for i in range(n):
            p0 = pts[max(0, i - 1)]
            p1 = pts[min(n - 1, i + 1)]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            d = max(1.0, math.hypot(dx, dy))
            normals.append((-dy / d, dx / d))

        if leviathan:
            c_mist, c_deep, c_outer, c_body, c_core, c_accent = (10, 42, 146), (14, 68, 192), (24, 114, 238), (54, 206, 255), (206, 250, 255), (255, 218, 82)
        else:
            c_mist, c_deep, c_outer, c_body, c_core, c_accent = (18, 96, 214), (24, 134, 242), (46, 186, 255), (118, 236, 255), (240, 254, 255), (255, 246, 198)

        up_sign = 1.0 if math.cos(head_ang) >= 0.0 else -1.0

        # 1. CONTINUOUS SILKY UNDULATING DORSAL AQUA-FIN CREST WAVE flowing smoothly along the Dragon's spine!
        dorsal_base: list[tuple[float, float]] = []
        dorsal_tip: list[tuple[float, float]] = []
        for i in range(n):
            f = i / float(n - 1)
            nx, ny = normals[i]
            d_sign = -1.0 if ny >= 0.0 else 1.0
            body_w = 42.0 * (1.0 - f * 0.82)
            wave_f = 0.72 + 0.28 * math.sin(f * 26.0 - anim_time * 20.0)
            fin_h = (52.0 if leviathan else 44.0) * (1.0 - f * 0.78) * wave_f
            dorsal_base.append((pts[i][0] + nx * d_sign * (body_w * 0.65), pts[i][1] + ny * d_sign * (body_w * 0.65)))
            dorsal_tip.append((pts[i][0] + nx * d_sign * (body_w * 0.65 + fin_h), pts[i][1] + ny * d_sign * (body_w * 0.65 + fin_h)))
        pygame.draw.polygon(surface, (*c_body, max(0, min(255, int(156 * alpha)))), dorsal_base + list(reversed(dorsal_tip)))
        pygame.draw.lines(surface, (*c_accent, max(0, min(255, int(238 * alpha)))), False, dorsal_tip, 3)
        for i in range(1, n - 1, 2):
            pygame.draw.line(surface, (*c_core, max(0, min(255, int(192 * alpha)))), dorsal_base[i], dorsal_tip[i], 2)

        # 2. 5-LAYER SWIRLING TRANSLUCENT HYDRO-TORRENT BODY (Outer Foam Mist -> Deep Sapphire -> Turquoise -> Luminous Core!)
        for w_base, wob_a, col_rgb, al_max in (
            (74.0, 13.0, c_mist, int(86 * alpha)),
            (54.0, 9.0, c_deep, int(186 * alpha)),
            (40.0, 6.0, c_outer, int(224 * alpha)),
            (26.0, 4.0, c_body, int(238 * alpha)),
            (11.0, 2.0, c_core, int(248 * alpha)),
        ):
            top_p, bot_p = [], []
            for i in range(n):
                f = i / float(n - 1)
                taper = (1.0 - f * 0.85) * (0.88 + 0.12 * math.sin(f * 13.0 - anim_time * 22.0))
                hw = w_base * taper + math.sin(f * 18.0 - anim_time * 26.0) * wob_a * (1.0 - f * 0.6)
                nx, ny = normals[i]
                top_p.append((pts[i][0] + nx * hw, pts[i][1] + ny * hw))
                bot_p.append((pts[i][0] - nx * hw, pts[i][1] - ny * hw))
            pygame.draw.polygon(surface, (*col_rgb, max(0, min(255, al_max))), top_p + list(reversed(bot_p)))

        # 3. OVERLAPPING TRANSLUCENT CRESCENT WATER-SCALES shimmering smoothly down the torso!
        for i in range(1, n - 2, 2):
            f = i / float(n - 1)
            nx, ny = normals[i]
            p_cur = pts[i]
            p_next = pts[min(n - 1, i + 1)]
            sc_w = 26.0 * (1.0 - f * 0.78)
            if sc_w < 5.0:
                continue
            sc_poly = [
                (p_cur[0] + nx * sc_w, p_cur[1] + ny * sc_w),
                (p_next[0], p_next[1]),
                (p_cur[0] - nx * sc_w, p_cur[1] - ny * sc_w),
            ]
            pygame.draw.lines(surface, (*c_core, max(0, min(255, int(196 * alpha)))), False, sc_poly, 2)

        # 4. Twin Counter-Spiraling High-Resolution Frothing Water-Current Ribbons twisting down the Dragon's body!
        for ph_c, col_c, w_c in ((0.0, (*c_core, max(0, min(255, int(242 * alpha)))), 4), (math.pi, (*c_accent, max(0, min(255, int(226 * alpha)))), 3)):
            rib_pts = []
            for i in range(n):
                f = i / float(n - 1)
                nx, ny = normals[i]
                amp = 46.0 * (1.0 - f * 0.78)
                off = math.sin(f * math.tau * 3.8 - anim_time * 26.0 + ph_c) * amp
                rib_pts.append((pts[i][0] + nx * off, pts[i][1] + ny * off))
            pygame.draw.lines(surface, col_c, False, rib_pts, w_c)

        # 5. 3 Spinning 3D-Foreshortened Orbital Water-Current Rings encircling the Dragon's neck & torso!
        for r_idx in (2, min(n - 2, 6), min(n - 2, 11)):
            if r_idx < n - 1:
                rx_c, ry_c = pts[r_idx]
                nx, ny = normals[r_idx]
                f_r = r_idx / float(n - 1)
                rad_o = 56.0 * (1.0 - f_r * 0.52)
                tx, ty = ny, -nx
                ring_p = []
                for k in range(17):
                    a_o = (k / 16.0) * math.tau + anim_time * 8.0
                    ring_p.append((rx_c + nx * math.cos(a_o) * rad_o + tx * math.sin(a_o) * (rad_o * 0.30), ry_c + ny * math.cos(a_o) * rad_o + ty * math.sin(a_o) * (rad_o * 0.30)))
                pygame.draw.lines(surface, (*c_core, max(0, min(255, int(208 * alpha)))), True, ring_p, 3)
                pygame.draw.lines(surface, (*c_accent, max(0, min(255, int(196 * alpha)))), True, ring_p, 1)

        # 6. Crackling Sea-God Lightning arcing along Leviathan Dragon's Coils!
        if leviathan and n >= 8:
            rng_dl = random.Random(int(anim_time * 16.0) * 193 + 77)
            for li in range(2):
                l_pts = []
                for i in range(0, min(n, 16), 2):
                    nx, ny = normals[i]
                    jit = rng_dl.uniform(-46.0, 46.0) * (1.0 - i / 18.0)
                    l_pts.append((pts[i][0] + nx * jit, pts[i][1] + ny * jit))
                pygame.draw.lines(surface, (255, 224, 96, max(0, min(255, int(236 * alpha)))), False, l_pts, 3)
                pygame.draw.lines(surface, (238, 254, 255, max(0, min(255, int(246 * alpha)))), False, l_pts, 1)

        # 7. MAJESTIC SCULPTED ANIME ORIENTAL SEA-DRAGON HEAD!
        hx, hy = pts[0]
        ca, sa = math.cos(head_ang), math.sin(head_ang)
        px, py = -sa * up_sign, ca * up_sign

        def hp(along: float, across: float) -> tuple[float, float]:
            return (hx + ca * along + px * across, hy + sa * along + py * across)

        jaw_open = 0.42 + 0.58 * abs(math.sin(anim_time * 12.0)) * 0.40 + chomp * 0.58
        jaw_ang = jaw_open * 34.0

        # A. Billowing 9-Plume Translucent Liquid Lion-Dragon Mane flaring around the neck!
        for mi in range(9):
            m_ang = -1.36 + mi * 0.34
            m_wob = math.sin(anim_time * 17.0 + mi * 1.25) * 9.0
            mane_out = [
                hp(-10.0, m_ang * 22.0),
                hp(-52.0, m_ang * 44.0 + m_wob * 0.6),
                hp(-98.0, m_ang * 64.0 + m_wob * 1.3),
                hp(-46.0, m_ang * 30.0),
            ]
            mane_hi = [hp(-14.0, m_ang * 20.0), hp(-78.0, m_ang * 54.0 + m_wob), hp(-44.0, m_ang * 26.0)]
            pygame.draw.polygon(surface, (*c_outer, max(0, min(255, int(172 * alpha)))), mane_out)
            pygame.draw.polygon(surface, (*c_core, max(0, min(255, int(196 * alpha)))), mane_hi)
            pygame.draw.polygon(surface, (*c_core, max(0, min(255, int(224 * alpha)))), mane_out, 1)

        # B. Majestic Multi-Branched Swept Crystal Sea-Antlers + Dual-Pair Silky Oriental Whiskers!
        for side in (-1.0, 1.0):
            # Sleek curved swept crystal sea-antler with twin forks
            ant_main = [hp(-8.0, side * 16.0), hp(-48.0, side * 50.0), hp(-104.0, side * 62.0), hp(-64.0, side * 38.0), hp(-24.0, side * 22.0)]
            ant_f1 = [hp(-34.0, side * 40.0), hp(-62.0, side * 78.0), hp(-48.0, side * 48.0)]
            ant_f2 = [hp(-62.0, side * 52.0), hp(-92.0, side * 84.0), hp(-74.0, side * 56.0)]
            pygame.draw.polygon(surface, (*c_deep, max(0, min(255, int(226 * alpha)))), ant_main)
            pygame.draw.polygon(surface, (*c_accent, max(0, min(255, int(248 * alpha)))), ant_main, 2)
            pygame.draw.polygon(surface, (*c_core, max(0, min(255, int(236 * alpha)))), [hp(-12.0, side * 18.0), hp(-94.0, side * 59.0), hp(-52.0, side * 44.0)])
            pygame.draw.polygon(surface, (*c_accent, max(0, min(255, int(242 * alpha)))), ant_f1)
            pygame.draw.polygon(surface, (*c_accent, max(0, min(255, int(238 * alpha)))), ant_f2)

            # Long Dual-Pair Silky Undulating Dragon Whiskers streaming gracefully backward!
            for w_len, w_off, w_th in ((152.0, 14.0, 4), (112.0, 24.0, 2)):
                wh = []
                for k in range(12):
                    f = k / 11.0
                    wh.append(hp(66.0 - f * w_len, side * (w_off + f * 66.0 + math.sin(anim_time * 16.0 - f * 6.0 + side + w_off) * 14.0)))
                pygame.draw.lines(surface, (*c_core, max(0, min(255, int(242 * alpha)))), False, wh, w_th)

        # C. Super-Compressed Blazing Hydro-Plasma Roar Sphere inside Open Jaws!
        roar_c = hp(42.0, 3.0)
        roar_r = int(16.0 + jaw_open * 18.0)
        pygame.draw.circle(surface, (*c_outer, max(0, min(255, int(156 * alpha)))), (int(roar_c[0]), int(roar_c[1])), roar_r + 14)
        pygame.draw.circle(surface, (*c_core, max(0, min(255, int(242 * alpha)))), (int(roar_c[0]), int(roar_c[1])), roar_r)
        pygame.draw.circle(surface, (255, 255, 255, max(0, min(255, int(252 * alpha)))), (int(roar_c[0]), int(roar_c[1])), max(5, int(roar_r * 0.56)))

        # D. Sculpted Curved Oriental Dragon Upper Skull (Swept Brow -> Curved Nasal Ridge -> Curled Snout Tip -> Cheek Gill Fins!)
        upper = [
            hp(-36.0, -24.0),
            hp(-8.0, -38.0 - jaw_ang * 0.14),
            hp(24.0, -34.0 - jaw_ang * 0.24),
            hp(54.0, -22.0 - jaw_ang * 0.42),
            hp(86.0, -26.0 - jaw_ang * 0.58),
            hp(104.0, -14.0 - jaw_ang * 0.54),
            hp(94.0, 2.0 - jaw_ang * 0.38),
            hp(56.0, 5.0 - jaw_ang * 0.24),
            hp(14.0, 4.0 - jaw_ang * 0.12),
            hp(-26.0, 10.0),
        ]
        upper_hi = [
            hp(-28.0, -20.0), hp(0.0, -32.0 - jaw_ang * 0.14), hp(48.0, -18.0 - jaw_ang * 0.36),
            hp(96.0, -14.0 - jaw_ang * 0.50), hp(64.0, -2.0 - jaw_ang * 0.24), hp(-18.0, 2.0),
        ]
        lower = [
            hp(-24.0, 10.0),
            hp(28.0, 13.0 + jaw_ang * 0.32),
            hp(82.0, 18.0 + jaw_ang * 0.72),
            hp(72.0, 32.0 + jaw_ang * 0.56),
            hp(26.0, 34.0 + jaw_ang * 0.36),
            hp(-20.0, 28.0),
        ]
        # Sweeping Cheek-Gill Fin Crest & Chin Beard Tuft!
        cheek_fin = [hp(-16.0, -8.0), hp(-52.0, -34.0), hp(-68.0, -18.0), hp(-44.0, 2.0), hp(-62.0, 16.0), hp(-22.0, 22.0)]
        chin_beard = [hp(34.0, 32.0 + jaw_ang * 0.36), hp(8.0, 54.0 + jaw_ang * 0.34), hp(-16.0, 48.0 + jaw_ang * 0.22), hp(4.0, 28.0 + jaw_ang * 0.22)]
        pygame.draw.polygon(surface, (*c_body, max(0, min(255, int(214 * alpha)))), cheek_fin)
        pygame.draw.polygon(surface, (*c_core, max(0, min(255, int(238 * alpha)))), cheek_fin, 2)
        pygame.draw.polygon(surface, (*c_body, max(0, min(255, int(216 * alpha)))), chin_beard)
        pygame.draw.polygon(surface, (*c_core, max(0, min(255, int(236 * alpha)))), chin_beard, 1)

        pygame.draw.polygon(surface, (*c_deep, max(0, min(255, int(242 * alpha)))), upper)
        pygame.draw.polygon(surface, (*c_body, max(0, min(255, int(246 * alpha)))), upper_hi)
        pygame.draw.polygon(surface, (*c_accent, max(0, min(255, int(250 * alpha)))), upper, 2)
        pygame.draw.polygon(surface, (*c_deep, max(0, min(255, int(242 * alpha)))), lower)
        pygame.draw.polygon(surface, (*c_outer, max(0, min(255, int(238 * alpha)))), [hp(-16.0, 14.0), hp(74.0, 20.0 + jaw_ang * 0.64), hp(64.0, 28.0 + jaw_ang * 0.50), hp(-14.0, 22.0)])
        pygame.draw.polygon(surface, (*c_accent, max(0, min(255, int(246 * alpha)))), lower, 2)

        # E. Gleaming Curved Translucent Crystal Dragon Fangs!
        for fx_f, fl_f in ((32.0, 16.0), (48.0, 18.0), (66.0, 21.0), (84.0, 24.0)):
            f_up = [hp(fx_f - 4.5, 2.0 - jaw_ang * 0.28), hp(fx_f + 3.0, fl_f - jaw_ang * 0.22), hp(fx_f + 5.5, 2.0 - jaw_ang * 0.28)]
            f_dn = [hp(fx_f - 4.5, 16.0 + jaw_ang * 0.44), hp(fx_f + 2.5, 16.0 - fl_f * 0.85 + jaw_ang * 0.38), hp(fx_f + 5.5, 16.0 + jaw_ang * 0.44)]
            pygame.draw.polygon(surface, (248, 254, 255, max(0, min(255, int(250 * alpha)))), f_up)
            if fx_f < 80.0:
                pygame.draw.polygon(surface, (248, 254, 255, max(0, min(255, int(248 * alpha)))), f_dn)

        # F. Fierce Glowing Anime Slit-Pupil Dragon Eye + Sweeping Brow Ridge + Eye-Flame Trail!
        eye_p = hp(24.0, -18.0 - jaw_ang * 0.20)
        brow_p = [hp(4.0, -28.0 - jaw_ang * 0.16), hp(26.0, -24.0 - jaw_ang * 0.22), hp(44.0, -16.0 - jaw_ang * 0.26), hp(24.0, -16.0 - jaw_ang * 0.20)]
        pygame.draw.polygon(surface, (*c_mist, max(0, min(255, int(242 * alpha)))), brow_p)
        eye_tail = [eye_p, hp(-2.0, -28.0 - jaw_ang * 0.14), hp(-32.0, -24.0), hp(-54.0, -32.0)]
        eye_c = (255, 224, 86, max(0, min(255, int(252 * alpha)))) if leviathan else (162, 248, 255, max(0, min(255, int(252 * alpha))))
        pygame.draw.lines(surface, eye_c, False, eye_tail, 5)
        pygame.draw.lines(surface, (255, 255, 255, max(0, min(255, int(248 * alpha)))), False, eye_tail[:3], 2)
        pygame.draw.circle(surface, eye_c, (int(eye_p[0]), int(eye_p[1])), 9)
        pygame.draw.circle(surface, (255, 255, 255, max(0, min(255, int(252 * alpha)))), (int(eye_p[0]), int(eye_p[1])), 5)
        # Razor vertical anime slit pupil!
        pygame.draw.line(surface, (8, 24, 68, max(0, min(255, int(248 * alpha)))), hp(24.0, -23.0 - jaw_ang * 0.20), hp(24.0, -13.0 - jaw_ang * 0.20), 2)

    def _draw_noelle_shadow_silhouette(
        self,
        surface: pygame.Surface,
        sx: float,
        sy: float,
        ang: float,
        alpha: float,
    ) -> None:
        """Detailed Glowing Anime Leviathan Noelle Shadow-Clone Afterimage (Horns, Flowing Twin-Tails, Dragon Wings & Sea-God Lance)!"""
        if alpha <= 0.03:
            return
        ca, sa = math.cos(ang), math.sin(ang)
        up_s = 1.0 if ca >= 0.0 else -1.0
        px, py = -sa * up_s, ca * up_s

        def sp(along: float, across: float) -> tuple[float, float]:
            return (sx + ca * along + px * across, sy + sa * along + py * across)

        a_dark = max(0, min(255, int(186 * alpha)))
        a_cyan = max(0, min(255, int(226 * alpha)))
        a_gold = max(0, min(255, int(248 * alpha)))

        # 1. Sweeping 4-Ribbed Abyssal Sea-Dragon Wing Silhouettes!
        for side in (-1.0, 1.0):
            wing = [
                sp(-4.0, 0.0),
                sp(-24.0, side * 42.0),
                sp(-68.0, side * 66.0),
                sp(-52.0, side * 34.0),
                sp(-74.0, side * 26.0),
                sp(-36.0, side * 10.0),
            ]
            pygame.draw.polygon(surface, (12, 62, 198, a_dark), wing)
            pygame.draw.polygon(surface, (255, 218, 82, a_gold), wing, 2)
            # Flowing Translucent Silver-Aqua Anime Twin-Tail Shadows streaming back!
            tail = [sp(-2.0, side * 12.0), sp(-26.0, side * 24.0), sp(-58.0, side * 16.0), sp(-28.0, side * 8.0)]
            pygame.draw.polygon(surface, (124, 236, 255, a_cyan), tail)

        # 2. Translucent Shadow Head, Swept Leviathan Sea-Dragon Horns & Fierce Glowing Sea-God Eyes!
        pygame.draw.circle(surface, (20, 114, 238, a_dark), (int(sx), int(sy)), 21)
        pygame.draw.circle(surface, (112, 238, 255, a_cyan), (int(sx), int(sy)), 21, 2)
        for side in (-1.0, 1.0):
            horn = [sp(4.0, side * 10.0), sp(-8.0, side * 26.0), sp(-24.0, side * 34.0), sp(-4.0, side * 18.0)]
            pygame.draw.polygon(surface, (255, 216, 78, a_gold), horn)
        # Twin glowing golden-aqua anime shadow eyes!
        for ey_o in (-6.0, 6.0):
            ep = sp(9.0, ey_o)
            pygame.draw.circle(surface, (255, 232, 112, a_gold), (int(ep[0]), int(ep[1])), 4)
            pygame.draw.circle(surface, (255, 255, 255, a_gold), (int(ep[0]), int(ep[1])), 2)

        # 3. Blazing Sea-God Leviathan Water Lance thrusting straight through the target!
        lance_blade = [
            sp(-32.0, -3.5),
            sp(58.0, -9.0),
            sp(108.0, 0.0),
            sp(58.0, 9.0),
            sp(-32.0, 3.5),
        ]
        pygame.draw.polygon(surface, (46, 206, 255, a_cyan), lance_blade)
        pygame.draw.polygon(surface, (255, 232, 118, a_gold), [sp(-24.0, -2.0), sp(62.0, -4.5), sp(104.0, 0.0), sp(62.0, 4.5), sp(-24.0, 2.0)])
        pygame.draw.line(surface, (255, 255, 255, a_gold), sp(-20.0, 0.0), sp(104.0, 0.0), 2)

    def _draw_overhead_2card_picker(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if self.elapsed >= self.select_total or self.select_total <= 0.0:
            return
        bx_bird = int(self.origin_x - cam_x)
        by_bird = int(self.origin_y)
        cx = max(250, min(SCREEN_WIDTH - 250, bx_bird))
        cy = max(186, min(GROUND_Y - 180, by_bird - 134))

        intro = min(1.0, self.elapsed / 0.18)
        intro_ease = 1.0 - (1.0 - intro) ** 3

        meta_map: dict[str, tuple[str, str, str, tuple[int, int, int], tuple[int, int, int]]] = {
            "water_lancer": ("WATER LANCER", "Piercing Lance", "SSR • VALKYRIE", (78, 224, 255), (10, 36, 86)),
            "sea_dragons_roar": ("SEA DRAGON'S ROAR", "Roaring Dragon", "SSR • VALKYRIE", (118, 238, 255), (12, 42, 96)),
            "water_tsunami": ("WATER TSUNAMI", "Hokusai Wave", "SSR • UNDINE", (58, 250, 242), (8, 48, 68)),
            "water_bubbles": ("WATER BUBBLES", "3s Sky Pop Fall", "SSR • UNDINE", (162, 254, 250), (10, 52, 74)),
            "water_dragon_dance": ("WATER DRAGON DANCE", "4s Devour Loop", "UR • LEVIATHAN", (68, 218, 255), (10, 28, 78)),
            "ultimate_leviathan": ("ULTIMATE: LEVIATHAN", "10s Shadow Blitz", "UR • LEVIATHAN", (255, 218, 82), (14, 24, 72)),
        }
        hdr_map = {
            "valkyrie": ("WATER VALKYRIE ARMOR", (98, 232, 255), "valkyrie"),
            "undine": ("SPIRIT DIVE: MODEL UNDINE", (86, 254, 246), "undine"),
            "leviathan": ("SPIRIT DIVE: MODEL LEVIATHAN", (255, 220, 88), "leviathan"),
        }
        hdr_str, hdr_col, mode_k = hdr_map.get(self.form, ("ROYAL WATER MAGIC", (98, 232, 255), "valkyrie"))

        # 1. FLOATING ARCANE ROYAL SELECTOR STAGE behind the 2 cards (Rotating Magic Circle + Celestial Ribbon + Mana Tether!)
        stage = _next_fs_rgba()
        # Luminous vertical mana tether rising from Noelle straight up into the selector stage!
        teth_top = cy + 62
        if by_bird > teth_top:
            pygame.draw.polygon(stage, (*hdr_col, int(52 * intro_ease)), [(bx_bird - 10, by_bird - 18), (bx_bird + 10, by_bird - 18), (cx + 76, teth_top), (cx - 76, teth_top)])
            pygame.draw.line(stage, (242, 254, 255, int(196 * intro_ease)), (bx_bird, by_bird - 18), (cx, teth_top), 3)
        # Translucent celestial stage ribbon sweeping horizontally behind the cards
        rib_w = int(470 * intro_ease)
        rib_h = 112
        pygame.draw.rect(stage, (6, 16, 44, int(136 * intro_ease)), (cx - rib_w // 2, cy - rib_h // 2, rib_w, rib_h), border_radius=56)
        pygame.draw.rect(stage, (*hdr_col, int(124 * intro_ease)), (cx - rib_w // 2, cy - rib_h // 2, rib_w, rib_h), 2, border_radius=56)
        # Sparkling aqua-gold dust motes orbiting the selector stage
        for mi in range(14):
            ma = anim_time * 2.4 + mi * (math.tau / 14.0)
            mx_s = cx + math.cos(ma) * (215.0 * intro_ease)
            my_s = cy + math.sin(ma) * (88.0 * intro_ease)
            pygame.draw.circle(stage, (*(GOLD if mi % 3 == 0 else hdr_col), int(186 * intro_ease)), (int(mx_s), int(my_s)), 2 + (mi % 2))
        surface.blit(stage, (0, 0))
        self._draw_water_magic_circle(surface, cx, cy, 134.0 * intro_ease, anim_time * 1.4, alpha=0.42 * intro_ease, mode=mode_k)

        # 2. SCULPTED WINGED ROYAL GRIMOIRE CREST HEADER BANNER above the cards!
        hdr_t = render_outlined_text(hdr_str, get_font(15, bold=True), hdr_col, outline_color=(6, 14, 38), outline_width=2)
        h_pill = hdr_t.get_rect(center=(cx, cy - 138)).inflate(62, 16)
        hp_s = pygame.Surface((h_pill.w + 90, h_pill.h + 26), pygame.SRCALPHA)
        hmc_x, hmc_y = hp_s.get_width() // 2, hp_s.get_height() // 2
        # Tapered golden royal heraldic side-wings flanking the header crest!
        for sd_w in (-1, 1):
            wx_in = hmc_x + sd_w * (h_pill.w // 2 - 4)
            wx_out = hmc_x + sd_w * (h_pill.w // 2 + 40)
            wing_p = [(wx_in, hmc_y - 9), (wx_out, hmc_y - 2), (wx_in + sd_w * 12, hmc_y + 9)]
            pygame.draw.polygon(hp_s, (*GOLD, 218), wing_p)
            pygame.draw.polygon(hp_s, (255, 250, 224, 240), wing_p, 1)
        pr_loc = pygame.Rect(hmc_x - h_pill.w // 2, hmc_y - h_pill.h // 2, h_pill.w, h_pill.h)
        pygame.draw.rect(hp_s, (*hdr_col, 72), pr_loc.inflate(10, 10), border_radius=16)
        pygame.draw.rect(hp_s, (6, 14, 38, 244), pr_loc, border_radius=12)
        pygame.draw.rect(hp_s, (*hdr_col, 248), pr_loc, 2, border_radius=12)
        pygame.draw.rect(hp_s, (*GOLD, 182), pr_loc.inflate(-6, -6), 1, border_radius=9)
        # Twin spinning miniature 6-point water magic seals inside left & right ends of header pill!
        for scx_h in (pr_loc.x + 17, pr_loc.right - 17):
            pygame.draw.circle(hp_s, (*hdr_col, 220), (scx_h, hmc_y), 9, 1)
            for off_h in (0.0, math.pi / 3.0):
                htri = [(scx_h + math.cos(anim_time * 3.0 + off_h + k * (math.tau / 3.0)) * 8, hmc_y + math.sin(anim_time * 3.0 + off_h + k * (math.tau / 3.0)) * 8) for k in range(3)]
                pygame.draw.polygon(hp_s, (*GOLD, 225), htri, 1)
        hp_s.blit(hdr_t, hdr_t.get_rect(center=(hmc_x, hmc_y)))
        surface.blit(hp_s, hp_s.get_rect(center=h_pill.center))

        # 3. TWO LUXURY GRIMOIRE TAROT CARDS with Spotlight Dimming & Prismatic Lock-On Burst!
        base_w, base_h = 172, 160
        spacing = int(208 * intro_ease)
        # Draw unselected card first so the locked/active winning card always renders cleanly on top!
        draw_order = [0, 1] if self.picker_active_idx == 1 else [1, 0]
        for idx in draw_order:
            skey = self.card_pair[idx]
            title, sub, rarity, col, bg_c = meta_map.get(skey, (skey.upper(), "Water Magic", "ROYAL", (88, 214, 255), (12, 32, 72)))
            active = idx == self.picker_active_idx
            locked = active and self.picker_locked
            dim_other = self.picker_locked and not active
            sc_c = (1.15 if locked else (1.06 if active else (0.86 if dim_other else 0.94))) * (0.65 + 0.35 * intro_ease)
            w_c = int(round(base_w * sc_c))
            h_c = int(round(base_h * sc_c))
            pad = 34
            ccx = cx + (-spacing // 2 if idx == 0 else spacing // 2)
            ccy = cy - (12 if locked else (6 if active else (-4 if dim_other else 0)))

            # Expanding Prismatic Lock-On Ring Wave right behind the winning card!
            if locked:
                lock_u = min(1.0, max(0.0, (self.elapsed - self.select_spin_dur) / max(0.01, self.select_lock_dur)))
                lr_ring = int(78 + lock_u * 96)
                la_ring = max(0, min(255, int(232 * (1.0 - lock_u * 0.72))))
                ring_s = pygame.Surface((lr_ring * 2 + 12, lr_ring * 2 + 12), pygame.SRCALPHA)
                rc_i = lr_ring + 6
                pygame.draw.circle(ring_s, (*GOLD, la_ring), (rc_i, rc_i), lr_ring, 4)
                pygame.draw.circle(ring_s, (*col, la_ring), (rc_i, rc_i), int(lr_ring * 0.88), 2)
                surface.blit(ring_s, (ccx - rc_i, ccy - rc_i))

            card_s, mx, my, ex, ey = _draw_ornate_skill_card_shell(
                w_c, h_c, pad, col, bg_c, active, locked, anim_time,
                card_seed=idx + 51, emblem_y_frac=0.39,
                rarity_label="SELECTED!" if locked else rarity,
                show_pointer=(active and not locked),
            )

            # ULTRA-CRISP CUSTOM VECTOR EMBLEM INSIDE THE GOTHIC ARCH WINDOW FOR ALL 6 SKILLS!
            er = max(20, int(29 * sc_c))
            if skey == "water_lancer":
                pygame.draw.ellipse(card_s, (148, 242, 255, 195), (ex - 7, ey - int(er * 0.76), 14, int(er * 1.52)), 2)
                for oy_s in (-13, 13):
                    pygame.draw.line(card_s, (116, 232, 255), (ex - er + 4, ey + oy_s), (ex + int(er * 0.66), ey + oy_s), 2)
                    pygame.draw.polygon(card_s, WHITE, [(ex + int(er * 0.84), ey + oy_s), (ex + int(er * 0.46), ey + oy_s - 3), (ex + int(er * 0.46), ey + oy_s + 3)])
                for sd in (-1, 1):
                    pygame.draw.polygon(card_s, (56, 202, 255), [(ex - 2, ey), (ex - 15, ey + sd * 17), (ex + 6, ey + sd * 9)])
                    pygame.draw.line(card_s, GOLD, (ex - 2, ey), (ex - 13, ey + sd * 15), 2)
                pygame.draw.polygon(card_s, (42, 192, 255), [(ex - er, ey - 3), (ex + 7, ey - 8), (ex + er + 5, ey), (ex + 7, ey + 8), (ex - er, ey + 3)])
                pygame.draw.polygon(card_s, (196, 250, 255), [(ex - er + 2, ey - 2), (ex + 7, ey - 6), (ex + er + 4, ey), (ex - er + 2, ey)])
                pygame.draw.line(card_s, WHITE, (ex - er + 4, ey), (ex + er + 3, ey), 2)
                pygame.draw.polygon(card_s, GOLD, [(ex - 2, ey - 5), (ex + 4, ey), (ex - 2, ey + 5), (ex - 8, ey)])
                pygame.draw.circle(card_s, WHITE, (ex + er + 4, ey), 3)
            elif skey == "sea_dragons_roar":
                d_body = [(ex - er, ey + 11), (ex - 14, ey - 9), (ex + 1, ey - 3), (ex - 9, ey + 13)]
                pygame.draw.lines(card_s, (38, 178, 255), False, d_body, 9)
                pygame.draw.lines(card_s, WHITE, False, d_body, 2)
                pygame.draw.polygon(card_s, (132, 242, 255), [(ex - 8, ey - 7), (ex - 20, ey - 20), (ex - 3, ey - 11)])
                pygame.draw.polygon(card_s, (58, 208, 255), [(ex - 9, ey - 9), (ex + 11, ey - 13), (ex + 9, ey - 2), (ex - 7, ey)])
                pygame.draw.polygon(card_s, (34, 162, 248), [(ex - 7, ey + 2), (ex + 10, ey + 10), (ex + 5, ey + 14), (ex - 9, ey + 8)])
                pygame.draw.polygon(card_s, (168, 246, 255, 224), [(ex + 7, ey - 4), (ex + er + 5, ey - 13), (ex + er + 5, ey + 13), (ex + 7, ey + 4)])
                pygame.draw.line(card_s, WHITE, (ex + 7, ey), (ex + er + 5, ey), 3)
                pygame.draw.circle(card_s, GOLD, (ex - 1, ey - 7), 3)
            elif skey == "water_tsunami":
                w_poly = [
                    (ex - er, ey + 15), (ex - er + 8, ey - 5), (ex - 4, ey - 20), (ex + 15, ey - 18),
                    (ex + er + 1, ey - 4), (ex + 13, ey - 4), (ex + 7, ey + 5), (ex + er - 2, ey + 15),
                ]
                pygame.draw.polygon(card_s, (20, 148, 232), w_poly)
                pygame.draw.polygon(card_s, (78, 248, 244), [(ex - er + 5, ey + 15), (ex - 2, ey - 13), (ex + 13, ey - 12), (ex + 17, ey + 15)])
                pygame.draw.arc(card_s, WHITE, (ex - 15, ey - 20, 38, 30), -0.4, math.pi * 0.96, 4)
                pygame.draw.line(card_s, WHITE, (ex - er, ey + 15), (ex + er, ey + 15), 3)
            elif skey == "water_bubbles":
                for bx_b, by_b, rb_b in ((-14, 3, 11), (1, -10, 14), (16, 5, 10)):
                    pygame.draw.line(card_s, (98, 252, 248, 118), (ex + bx_b, ey + by_b + rb_b), (ex + bx_b, ey + 22), 4)
                    pygame.draw.circle(card_s, (66, 246, 242, 144), (ex + bx_b, ey + by_b), rb_b)
                    pygame.draw.circle(card_s, WHITE, (ex + bx_b, ey + by_b), rb_b, 2)
                    pygame.draw.circle(card_s, WHITE, (ex + bx_b - rb_b // 3, ey + by_b - rb_b // 3), max(2, rb_b // 4))
                    pygame.draw.ellipse(card_s, GOLD, (ex + bx_b - rb_b, ey + by_b + rb_b - 3, rb_b * 2, 5), 1)
            elif skey == "water_dragon_dance":
                d_pts = [(ex - er + (k / 11.0) * (er * 2.0), ey + math.sin((k / 11.0) * math.tau * 1.4 + anim_time * 8.0) * 15.0) for k in range(12)]
                pygame.draw.lines(card_s, (16, 86, 232), False, d_pts, 11)
                pygame.draw.lines(card_s, (68, 224, 255), False, d_pts, 6)
                pygame.draw.lines(card_s, GOLD, False, d_pts, 2)
                hx_i, hy_i = d_pts[-1]
                pygame.draw.polygon(card_s, GOLD, [(hx_i + 9, hy_i), (hx_i - 4, hy_i - 8), (hx_i - 4, hy_i + 8)])
                pygame.draw.circle(card_s, WHITE, (int(hx_i + 1), int(hy_i - 1)), 2)
            else:
                for sx0, sy0, sx1, sy1 in ((-er, -15, er, 15), (-er + 3, 16, er, -14), (-8, -er + 4, 8, er - 4)):
                    pygame.draw.line(card_s, (34, 158, 255), (ex + sx0, ey + sy0), (ex + sx1, ey + sy1), 6)
                    pygame.draw.line(card_s, GOLD, (ex + sx0, ey + sy0), (ex + sx1, ey + sy1), 3)
                    pygame.draw.line(card_s, WHITE, (ex + sx0, ey + sy0), (ex + sx1, ey + sy1), 1)
                for sp_i in range(8):
                    sa_i = anim_time * 3.0 + sp_i * (math.tau / 8.0)
                    sr_i = 16 if sp_i % 2 == 0 else 8
                    pygame.draw.line(card_s, GOLD if sp_i % 2 == 0 else WHITE, (ex, ey), (ex + math.cos(sa_i) * sr_i, ey + math.sin(sa_i) * sr_i), 2)
                pygame.draw.circle(card_s, WHITE, (ex, ey), 5)

            f_t = get_font(max(9, int(round((10 if len(title) > 15 else 11) * sc_c))), bold=True)
            f_s = get_font(max(8, int(round(9.5 * sc_c))), bold=True)
            ttl_s = render_outlined_text(title, f_t, WHITE if active else (196, 220, 242), outline_color=(6, 14, 38), outline_width=1)
            sub_s = f_s.render(sub, True, GOLD if locked else (col if active else (142, 176, 206)))
            card_s.blit(ttl_s, ttl_s.get_rect(center=(mx, pad + int(h_c * 0.74))))
            card_s.blit(sub_s, sub_s.get_rect(center=(mx, pad + int(h_c * 0.88))))
            if dim_other:
                card_s.set_alpha(128)
            surface.blit(card_s, card_s.get_rect(center=(ccx, ccy)))

    # ------------------------------------------------------------------
    # BACKDROP & FOREGROUND RENDERERS
    # ------------------------------------------------------------------

    def draw_backdrop(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        if self.elapsed < self.select_total:
            env = min(1.0, self.elapsed / 0.28) * 0.42
        else:
            t_act = self.elapsed - self.select_total
            fade_out = 1.0 if self.skill_key == "ultimate_leviathan" and not self.ult_finishing else min(1.0, max(0.0, (self.act_duration - t_act) / 0.45))
            if self.skill_key == "ultimate_leviathan" and self.ult_finishing:
                fade_out = max(0.0, 1.0 - self.ult_finish_elapsed / max(0.01, self.ult_finish_dur))
            env = min(1.0, t_act / 0.25) * fade_out

        bg = _next_fs_rgba()
        if self.form == "leviathan":
            bg.fill((4, 12, 40, max(0, min(255, int(156 * env)))))
            # Shimmering Underwater Oceanic Caustic God-Rays!
            for si in range(7):
                sx_c = int(((si * 215 + anim_time * 42.0) % (SCREEN_WIDTH + 240)) - 120)
                shaft = [(sx_c, 0), (sx_c + 70, 0), (sx_c + 165, GROUND_Y), (sx_c + 66, GROUND_Y)]
                pygame.draw.polygon(bg, (38, 182, 255, max(0, min(255, int(28 * env)))), shaft)
            # Colossal Faintly Glowing ABYSSAL LEVIATHAN SEA-DRAGON SPIRIT coiling across the stormy sky!
            sp_pts = []
            for k in range(28):
                f = k / 27.0
                lx_s = -80.0 + f * (SCREEN_WIDTH + 160.0)
                ly_s = 230.0 + math.sin(f * math.tau * 1.4 - anim_time * 1.6) * 84.0
                sp_pts.append((lx_s, ly_s))
            pygame.draw.lines(bg, (26, 134, 248, max(0, min(255, int(44 * env)))), False, sp_pts, 46)
            pygame.draw.lines(bg, (98, 232, 255, max(0, min(255, int(52 * env)))), False, sp_pts, 18)
            pygame.draw.lines(bg, (255, 216, 78, max(0, min(255, int(46 * env)))), False, sp_pts, 4)
            # Distant forked sky-to-ground sea-gold ocean lightning!
            rng_bg = random.Random(int(anim_time * 9.0) * 613 + 31)
            for bi in range(2):
                bx_l = rng_bg.uniform(120.0, SCREEN_WIDTH - 120.0)
                lpts = [(bx_l + rng_bg.uniform(-28.0, 28.0), (k / 9.0) * GROUND_Y) for k in range(10)]
                pygame.draw.lines(bg, (255, 224, 96, max(0, min(255, int(74 * env)))), False, lpts, 3)
                pygame.draw.lines(bg, (226, 252, 255, max(0, min(255, int(86 * env)))), False, lpts, 1)
        elif self.form == "undine":
            bg.fill((6, 36, 54, max(0, min(255, int(118 * env)))))
            for si in range(5):
                sx_c = int(((si * 280 - anim_time * 28.0) % (SCREEN_WIDTH + 220)) - 110)
                shaft = [(sx_c, 0), (sx_c + 60, 0), (sx_c + 140, GROUND_Y), (sx_c + 56, GROUND_Y)]
                pygame.draw.polygon(bg, (98, 252, 248, max(0, min(255, int(24 * env)))), shaft)
        else:
            bg.fill((8, 24, 58, max(0, min(255, int(108 * env)))))
            for si in range(4):
                sx_c = int(((si * 340 + anim_time * 26.0) % (SCREEN_WIDTH + 220)) - 110)
                shaft = [(sx_c, 0), (sx_c + 56, 0), (sx_c + 130, GROUND_Y), (sx_c + 52, GROUND_Y)]
                pygame.draw.polygon(bg, (78, 214, 255, max(0, min(255, int(20 * env)))), shaft)

        # Rising luminous aquatic mana droplets & starlight sparkles
        mote_col = (255, 218, 92) if self.form == "leviathan" else ((112, 254, 246) if self.form == "undine" else (126, 228, 255))
        for mx, my, mr, ph in self.water_motes:
            yy = (my - anim_time * (54.0 + mr * 12.0)) % GROUND_Y
            xx = (mx + math.sin(anim_time * 2.4 + ph) * 26.0) % SCREEN_WIDTH
            al = max(0, min(255, int((115 + 75 * math.sin(anim_time * 4.5 + ph)) * env)))
            pygame.draw.circle(bg, (*mote_col, al), (int(xx), int(yy)), max(1, int(mr)))
        surface.blit(bg, (0, 0))

    def draw_foreground(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        if not self.alive:
            return
        t_act = max(0.0, self.elapsed - self.select_total)

        # 0. Overhead 2-Card Roulette
        self._draw_overhead_2card_picker(surface, cam_x, anim_time)
        if self.elapsed < self.select_total:
            return

        fg = _next_fs_rgba()

        # 1. SKILL 0 & 1: WATER LANCER (Royal Seraphic Valkyrie Lance + 4 Winged Flanking Crystal Spears + Hydro-Nova!)
        if self.skill_key in ("water_lancer", "sea_dragons_surge"):
            is_valk = self.skill_key == "water_lancer"
            charge_dur = 0.56 if is_valk else 0.36
            ang = 0.0 if self.dir > 0 else math.pi
            lx = self.lancer_cur_x - cam_x
            ly = self.lancer_cur_y
            if not self.lancer_launched:
                u = min(1.0, t_act / charge_dur)
                self._draw_water_magic_circle(surface, lx, ly, 108.0 + u * 56.0, anim_time * 3.6, alpha=0.95, mode="valkyrie")
                self._draw_water_magic_circle(surface, lx + self.dir * 104.0, ly, 134.0 * (0.65 + 0.35 * u), -anim_time * 4.6, alpha=0.92 * u, mode="valkyrie", tilt_ang=ang, foreshorten=0.30)
                if is_valk:
                    # 4 Winged Flanking Valkyrie Crystal Spears forming chevron spearhead formation!
                    for dy_s in (-132.0, -66.0, 66.0, 132.0):
                        sx_fl = lx - self.dir * (42.0 + abs(dy_s) * 0.45)
                        sy_fl = ly + dy_s * u
                        pygame.draw.line(fg, (148, 240, 255, int(116 * u)), (lx, ly), (sx_fl, sy_fl), 2)
                        self._draw_water_lance(fg, sx_fl, sy_fl, ang, length=188.0, anim_time=anim_time + dy_s * 0.01, scale=0.66, charging=True)
                self._draw_water_lance(fg, lx, ly, ang, length=385.0 if is_valk else 235.0, anim_time=anim_time, scale=1.22 if is_valk else 0.88, charging=True)
            else:
                el_f = self.lancer_finish_elapsed if self.lancer_finished else 0.0
                fin_dur = max(0.01, self.lancer_finish_dur)
                # Trail collapses gracefully into a vanishing light thread after piercing instead of staying frozen!
                trail_w_sc = 1.0 if not self.lancer_finished else max(0.0, 1.0 - (el_f / 0.56)) ** 1.35
                trail_al = 1.0 if not self.lancer_finished else max(0.0, 1.0 - (el_f / 0.62))
                if len(self.lancer_trail) >= 3 and trail_al > 0.02:
                    pts = [(tx - cam_x, ty) for tx, ty in self.lancer_trail]
                    n_p = len(pts)
                    if is_valk:
                        for dy_s in (-132.0, -66.0, 66.0, 132.0):
                            lag_o = self.dir * (108.0 + abs(dy_s) * 0.62)
                            ft_top, ft_bot = [], []
                            for i in range(n_p):
                                f = i / float(n_p - 1)
                                hw_f = (f ** 1.05) * 18.0 * trail_w_sc
                                ft_top.append((pts[i][0] - lag_o, pts[i][1] + dy_s - hw_f))
                                ft_bot.append((pts[i][0] - lag_o, pts[i][1] + dy_s + hw_f))
                            pygame.draw.polygon(fg, (62, 208, 255, max(0, min(255, int(118 * trail_al)))), ft_top + list(reversed(ft_bot)))
                            c_mid_line = [(pts[i][0] - lag_o, pts[i][1] + dy_s) for i in range(n_p)]
                            pygame.draw.lines(fg, (238, 254, 255, max(0, min(255, int(196 * trail_al)))), False, c_mid_line, max(1, int(3 * trail_w_sc)))

                    for max_hw, col_rgb, al_max in (
                        (146.0 if is_valk else 62.0, (14, 108, 236), int(86 * trail_al)),
                        (94.0 if is_valk else 38.0, (56, 208, 255), int(196 * trail_al)),
                        (38.0 if is_valk else 16.0, (238, 254, 255), int(246 * trail_al)),
                    ):
                        top_r, bot_r = [], []
                        for i in range(n_p):
                            f = i / float(n_p - 1)
                            wob = math.sin(f * 16.0 - anim_time * 32.0) * 14.0 * f
                            hw = ((f ** 1.06) * max_hw + wob * 0.44) * trail_w_sc
                            top_r.append((pts[i][0], pts[i][1] - hw))
                            bot_r.append((pts[i][0], pts[i][1] + hw))
                        pygame.draw.polygon(fg, (*col_rgb, max(0, min(255, al_max))), top_r + list(reversed(bot_r)))
                    for ph_h, hc, hw_l in (
                        (0.0, (242, 254, 255, max(0, min(255, int(238 * trail_al)))), 4),
                        (math.pi, (88, 224, 255, max(0, min(255, int(224 * trail_al)))), 4),
                        (math.pi * 0.5, (255, 228, 126, max(0, min(255, int(192 * trail_al)))), 2),
                    ):
                        h_pts = [(pts[i][0], pts[i][1] + math.sin((i / float(n_p - 1)) * math.tau * 3.8 - anim_time * 38.0 + ph_h) * ((i / float(n_p - 1)) * 88.0 * trail_w_sc)) for i in range(n_p)]
                        pygame.draw.lines(fg, hc, False, h_pts, max(1, int(hw_l * max(0.35, trail_w_sc))))
                    if is_valk and trail_w_sc > 0.15:
                        for ci in range(4, n_p - 2, max(2, n_p // 4)):
                            cx_v, cy_v = pts[ci]
                            cf = ci / float(n_p - 1)
                            chev = [
                                (cx_v + self.dir * 38.0, cy_v),
                                (cx_v - self.dir * 52.0, cy_v - 68.0 * cf * trail_w_sc),
                                (cx_v - self.dir * 18.0, cy_v),
                                (cx_v - self.dir * 52.0, cy_v + 68.0 * cf * trail_w_sc),
                            ]
                            pygame.draw.polygon(fg, (152, 242, 255, max(0, min(255, int(146 * cf * trail_al)))), chev)
                            pygame.draw.lines(fg, (246, 254, 255, max(0, min(255, int(196 * cf * trail_al)))), False, chev[1:4], 2)

                # Double-Ringed Royal Magic Sonic Boom Gates!
                for rx, ry, ag, ma in self.lancer_rings:
                    rsx = rx - cam_x
                    if -280 <= rsx <= SCREEN_WIDTH + 280:
                        p = ag / max(0.01, ma)
                        rem = max(0.0, 1.0 - p)
                        rr = 58.0 + p * 172.0
                        pygame.draw.ellipse(fg, (76, 224, 255, max(0, min(255, int(242 * rem)))), (int(rsx - rr * 0.28), int(ry - rr), max(6, int(rr * 0.56)), int(rr * 2)), max(2, int(8 * rem)))
                        pygame.draw.ellipse(fg, (255, 226, 114, max(0, min(255, int(218 * rem)))), (int(rsx - rr * 0.22), int(ry - rr * 0.84), max(4, int(rr * 0.44)), int(rr * 1.68)), 2)
                        pygame.draw.ellipse(fg, (248, 254, 255, max(0, min(255, int(236 * rem)))), (int(rsx - rr * 0.25), int(ry - rr * 0.94), max(4, int(rr * 0.50)), int(rr * 1.88)), 2)

                # Central Lance + 4 Flanking Spears: full during dash, then smoothly coast & dissolve into crystal mist over 0.42s!
                lance_al = 1.0 if not self.lancer_finished else max(0.0, 1.0 - (el_f / 0.42))
                if lance_al > 0.03:
                    l_tgt = fg if lance_al >= 0.98 else _next_fs_rgba()
                    if is_valk:
                        for dy_s in (-132.0, -66.0, 66.0, 132.0):
                            lag_x = lx - self.dir * (112.0 + abs(dy_s) * 0.62)
                            self._draw_water_lance(l_tgt, lag_x, ly + dy_s, ang, length=212.0, anim_time=anim_time + dy_s * 0.01, scale=0.68, charging=False)
                    self._draw_water_lance(l_tgt, lx - self.dir * 96.0, ly, ang, length=415.0 if is_valk else 255.0, anim_time=anim_time, scale=1.28 if is_valk else 0.92, charging=False)
                    if l_tgt is not fg:
                        l_tgt.set_alpha(max(0, min(255, int(255 * lance_al))))
                        fg.blit(l_tgt, (0, 0))

                # SMOOTH GROUND-CLIPPED HYDRO-NOVA BREAKTHROUGH FINALE right over the Castle Breach Zone!
                if self.lancer_finished and is_valk:
                    fin_u = min(1.0, el_f / fin_dur)
                    rise_u = 1.0 - (1.0 - min(1.0, el_f / 0.24)) ** 3
                    settle_u = 1.0 - max(0.0, (el_f - 0.62) / max(0.01, fin_dur - 0.62)) ** 1.55
                    env_f = min(1.0, el_f / 0.12) * max(0.0, 1.0 - max(0.0, (fin_u - 0.56) / 0.44) ** 1.35)
                    if env_f > 0.02:
                        ex_l = self.lancer_breach_x - cam_x
                        g_clip = pygame.Surface((SCREEN_WIDTH, int(GROUND_Y) + 4), pygame.SRCALPHA)

                        # A. Ground-Clipped Expanding Hydro-Nova Hemisphere Dome (ZERO bleed below ground!)
                        dome_r = int(85.0 + (el_f ** 0.68) * 340.0)
                        pygame.draw.circle(g_clip, (22, 144, 246, max(0, min(255, int(92 * env_f)))), (int(ex_l), int(GROUND_Y)), dome_r)
                        pygame.draw.circle(g_clip, (124, 236, 255, max(0, min(255, int(226 * env_f)))), (int(ex_l), int(GROUND_Y)), dome_r, 7)
                        pygame.draw.circle(g_clip, (255, 234, 146, max(0, min(255, int(196 * env_f)))), (int(ex_l), int(GROUND_Y)), int(dome_r * 0.88), 2)

                        # B. Triple Organic Tapered-Crown Hydro-Spire Plumes (ZERO flat tops!) + Sculpted Spray Ribbons!
                        for gx_n, g_sc_n, delay_n in ((0.0, 1.0, 0.0), (-154.0, 0.68, 0.06), (154.0, 0.68, 0.06)):
                            el_g = max(0.0, el_f - delay_n)
                            r_g = 1.0 - (1.0 - min(1.0, el_g / 0.24)) ** 3
                            cur_h = (470.0 * g_sc_n) * r_g * (0.22 + 0.78 * settle_u)
                            if cur_h < 16.0:
                                continue
                            px_g = ex_l + gx_n
                            # Tapered turbulent water spire peaking smoothly into a pointed foaming crown!
                            for w_sc, col_n in (
                                (1.00, (20, 138, 246, max(0, min(255, int(134 * env_f))))),
                                (0.64, (86, 224, 255, max(0, min(255, int(196 * env_f))))),
                                (0.28, (244, 254, 255, max(0, min(255, int(238 * env_f))))),
                            ):
                                lp_n, rp_n = [], []
                                for k in range(20):
                                    f = k / 19.0
                                    yy = GROUND_Y + 2 - f * cur_h
                                    # Organic flaring base -> pinched waist -> tapering spire peak (0 width at tip!)
                                    prof = (1.18 * (1.0 - f) ** 0.75 + 0.42 * math.sin(f * math.pi) ** 1.4) * (1.0 - f ** 3.2)
                                    wob_n = math.sin(f * 15.0 - anim_time * 26.0 + gx_n * 0.02) * 11.0 * math.sin(f * math.pi)
                                    hw = max(0.0, (76.0 * g_sc_n * w_sc * prof + wob_n * w_sc) * (0.55 + 0.45 * env_f))
                                    lp_n.append((px_g - hw, yy))
                                    rp_n.append((px_g + hw, yy))
                                pygame.draw.polygon(g_clip, col_n, lp_n + [(px_g, GROUND_Y - cur_h - 14.0 * g_sc_n * w_sc)] + list(reversed(rp_n)))

                            # Sculpted Filled Curved Splash Tendrils arching organically out of the spire shoulder!
                            for sd_f in (-1.0, 1.0):
                                for ti, (sh_f, reach_m, arc_h) in enumerate(((0.76, 128.0, 56.0), (0.56, 152.0, 42.0))):
                                    out_t, in_t = [], []
                                    y_sh = GROUND_Y - cur_h * sh_f
                                    for k in range(11):
                                        u_a = k / 10.0
                                        ax = px_g + sd_f * (16.0 * g_sc_n + u_a * (reach_m * g_sc_n))
                                        ay = y_sh - math.sin(u_a * math.pi * 0.75) * (arc_h * g_sc_n) + (u_a ** 2.1) * (104.0 * g_sc_n)
                                        th = (14.0 - ti * 3.0) * g_sc_n * (1.0 - u_a) ** 1.25 * env_f
                                        out_t.append((ax, ay - th))
                                        in_t.append((ax, ay + th * 0.65))
                                    pygame.draw.polygon(g_clip, (124, 238, 255, max(0, min(255, int(196 * env_f)))), out_t + list(reversed(in_t)))
                                    pygame.draw.lines(g_clip, (248, 254, 255, max(0, min(255, int(234 * env_f)))), False, out_t, 2)

                        # Billowing White-Foam Ground Collar Surf hugging GROUND_Y across the breach!
                        surf_pts = [(ex_l - 285.0 + (k / 24.0) * 570.0, GROUND_Y - abs(math.sin((k / 24.0) * math.pi)) * (36.0 + 18.0 * math.sin(k * 1.9 - anim_time * 18.0)) * env_f) for k in range(25)]
                        pygame.draw.polygon(g_clip, (226, 252, 255, max(0, min(255, int(212 * env_f)))), [(ex_l - 295.0, GROUND_Y + 2)] + surf_pts + [(ex_l + 295.0, GROUND_Y + 2)])

                        # C. 26 Ballistic Faceted Aqua-Crystal Shards & Sparkling Mist Droplets raining back down!
                        for ox_s, vy_s, vx_s, sz_s, rot_s in self.lancer_shards:
                            sx_d = ex_l + ox_s * 0.35 + vx_s * el_f
                            sy_d = GROUND_Y - 24.0 - vy_s * el_f + 460.0 * (el_f * el_f)
                            if sy_d <= GROUND_Y + 2:
                                r_sh = sz_s * (0.45 + 0.55 * env_f)
                                a_sh = rot_s + el_f * 7.5
                                sh_poly = [
                                    (sx_d + math.cos(a_sh) * r_sh, sy_d + math.sin(a_sh) * r_sh),
                                    (sx_d + math.cos(a_sh + 1.57) * (r_sh * 0.55), sy_d + math.sin(a_sh + 1.57) * (r_sh * 0.55)),
                                    (sx_d - math.cos(a_sh) * r_sh, sy_d - math.sin(a_sh) * r_sh),
                                    (sx_d - math.cos(a_sh + 1.57) * (r_sh * 0.55), sy_d - math.sin(a_sh + 1.57) * (r_sh * 0.55)),
                                ]
                                pygame.draw.polygon(g_clip, (156, 244, 255, max(0, min(255, int(236 * env_f)))), sh_poly)
                                pygame.draw.polygon(g_clip, (255, 255, 255, max(0, min(255, int(248 * env_f)))), sh_poly, 1)

                        fg.blit(g_clip, (0, 0))
                        # D. Rotating 3D Royal Magic Seal + Concentric Ground Water-Ripple Rings across GROUND_Y!
                        self._draw_water_magic_circle(surface, ex_l, GROUND_Y - 10.0, 225.0 * (0.45 + 0.55 * rise_u), anim_time * 3.8, alpha=0.88 * env_f, mode="valkyrie", tilt_ang=math.pi * 0.5, foreshorten=0.28)
                        for rip_i in range(3):
                            ru = (el_f * 1.15 + rip_i * 0.28) % 1.0
                            rx_r = int(68 + ru * 285)
                            ry_r = max(6, int(rx_r * 0.14))
                            ra_r = max(0, min(255, int(224 * (1.0 - ru) * env_f)))
                            pygame.draw.ellipse(fg, (168, 244, 255, ra_r), (int(ex_l - rx_r), int(GROUND_Y - ry_r), rx_r * 2, ry_r * 2), 3)

        # 2. SKILL 2: SEA DRAGON'S ROAR (Majestic Roaring Dragon + Smooth Hydro-Cannon + Ground-Clipped Hokusai Tidal Finale!)
        elif self.skill_key == "sea_dragons_roar":
            if not self.roar_launched:
                u = min(1.0, t_act / 0.56)
                self._draw_water_magic_circle(surface, self.roar_start_x - cam_x, self.roar_start_y, 118.0 + u * 66.0, anim_time * 3.6, alpha=0.94, mode="valkyrie")
                self._draw_water_magic_circle(surface, self.roar_start_x - cam_x + math.cos(self.roar_ang) * 90.0, self.roar_start_y + math.sin(self.roar_ang) * 90.0, 128.0 * u, -anim_time * 4.2, alpha=0.88 * u, mode="valkyrie", tilt_ang=self.roar_ang, foreshorten=0.30)
                self._draw_water_dragon(fg, self.roar_spine, self.roar_ang, cam_x, anim_time, leviathan=False, chomp=0.78, alpha=min(1.0, u * 1.35))
            else:
                el_d = (self.roar_impact_dur - self.roar_impact_timer) if self.roar_detonated else 0.0
                # Dragon & Hydro-Cannon stay visible during dive AND smoothly dissolve into mist on impact (ZERO 1-frame pop!)
                beam_a = 1.0 if not self.roar_detonated else max(0.0, 1.0 - el_d / 0.28)
                dragon_a = 1.0 if not self.roar_detonated else max(0.0, 1.0 - el_d / 0.44)

                if beam_a > 0.03:
                    hx_r = self.roar_cur_x - cam_x
                    hy_r = self.roar_cur_y
                    ca_r, sa_r = math.cos(self.roar_ang), math.sin(self.roar_ang)
                    px_r, py_r = -sa_r, ca_r
                    beam_len = 375.0 * (1.0 - (1.0 - beam_a) * 0.35)

                    # A. 4-Layer Smooth Rounded Hydro-Torrent Water Cannon
                    for b_hw, b_col_rgb, b_al in (
                        (86.0, (18, 122, 242), int(88 * beam_a)),
                        (58.0, (54, 202, 255), int(192 * beam_a)),
                        (32.0, (148, 244, 255), int(228 * beam_a)),
                        (14.0, (248, 254, 255), int(250 * beam_a)),
                    ):
                        t_b, b_b = [], []
                        for k in range(28):
                            f = k / 27.0
                            along = 46.0 + f * beam_len
                            swell = 0.50 + 0.58 * math.sin(min(1.0, f * 1.35) * math.pi * 0.5)
                            tip_taper = 1.0 - max(0.0, (f - 0.82) / 0.18) ** 2 * 0.72
                            wob = math.sin(f * 18.0 - anim_time * 34.0) * 6.5 * f
                            hw = (b_hw * swell * tip_taper + wob * 0.35) * (0.45 + 0.55 * beam_a)
                            t_b.append((hx_r + ca_r * along + px_r * hw, hy_r + sa_r * along + py_r * hw))
                            b_b.append((hx_r + ca_r * along - px_r * hw, hy_r + sa_r * along - py_r * hw))
                        pygame.draw.polygon(fg, (*b_col_rgb, max(0, min(255, b_al))), t_b + list(reversed(b_b)))

                    # B. 3 Smooth 32-Point Counter-Rotating Helical Water-Spray Ribbons
                    for ph_b, r_rgb, r_al, r_w in (
                        (0.0, (246, 254, 255), int(242 * beam_a), 4),
                        (math.tau / 3.0, (118, 238, 255), int(224 * beam_a), 4),
                        (2.0 * math.tau / 3.0, (255, 238, 164), int(196 * beam_a), 2),
                    ):
                        h_b = []
                        for k in range(32):
                            f = k / 31.0
                            along = 48.0 + f * beam_len
                            amp_b = (32.0 + 34.0 * math.sin(f * math.pi * 0.85)) * (1.0 - max(0.0, (f - 0.85) / 0.15) * 0.6)
                            off = math.sin(f * math.tau * 3.2 - anim_time * 38.0 + ph_b) * amp_b
                            h_b.append((hx_r + ca_r * along + px_r * off, hy_r + sa_r * along + py_r * off))
                        pygame.draw.lines(fg, (*r_rgb, max(0, min(255, r_al))), False, h_b, r_w)

                    # C. Flaring 3D-Foreshortened Roaring Shock-Mouth Rings
                    for mr_i in range(4):
                        mf = (mr_i * 0.25 + (anim_time * 3.2) % 0.25)
                        ma_l = 48.0 + mf * (beam_len * 0.88)
                        m_rad = 44.0 + mf * 56.0
                        mcx = hx_r + ca_r * ma_l
                        mcy = hy_r + sa_r * ma_l
                        m_al = max(0, min(255, int(232 * (1.0 - mf * 0.68) * beam_a)))
                        r_ring = []
                        for k in range(21):
                            a_m = (k / 20.0) * math.tau
                            r_ring.append((mcx + px_r * math.cos(a_m) * m_rad + ca_r * math.sin(a_m) * (m_rad * 0.26), mcy + py_r * math.cos(a_m) * m_rad + sa_r * math.sin(a_m) * (m_rad * 0.26)))
                        pygame.draw.lines(fg, (132, 240, 255, m_al), True, r_ring, 4)
                        pygame.draw.lines(fg, (248, 254, 255, m_al), True, r_ring, 2)

                    # D. Curved White-Foam Splash Crown at beam tip
                    tip_x = hx_r + ca_r * (46.0 + beam_len)
                    tip_y = hy_r + sa_r * (46.0 + beam_len)
                    for sp_i in range(7):
                        sa_sp = -1.15 + sp_i * 0.38
                        sp_l = 52.0 + (sp_i % 3) * 18.0
                        c_dir = self.roar_ang + sa_sp
                        sp_poly = [
                            (tip_x - ca_r * 18.0, tip_y - sa_r * 18.0),
                            (tip_x + math.cos(c_dir - 0.18) * (sp_l * 0.6), tip_y + math.sin(c_dir - 0.18) * (sp_l * 0.6)),
                            (tip_x + math.cos(c_dir) * sp_l, tip_y + math.sin(c_dir) * sp_l),
                            (tip_x + math.cos(c_dir + 0.18) * (sp_l * 0.55), tip_y + math.sin(c_dir + 0.18) * (sp_l * 0.55)),
                        ]
                        pygame.draw.polygon(fg, (238, 254, 255, max(0, min(255, int(228 * beam_a)))), sp_poly)

                if dragon_a > 0.03:
                    self._draw_water_dragon(fg, self.roar_spine, self.roar_ang, cam_x, anim_time, leviathan=False, chomp=1.0, alpha=dragon_a)

                # SMOOTH GROUND-CLIPPED OCEANIC TIDAL FINALE AFTER DETONATION (ZERO below-ground bleed!)
                if self.roar_detonated and self.roar_impact_timer > 0.0:
                    imp_dur = max(0.01, self.roar_impact_dur)
                    tu = self.roar_impact_timer / imp_dur
                    el = imp_dur - self.roar_impact_timer
                    rise_u = 1.0 - (1.0 - min(1.0, el / 0.25)) ** 3
                    settle_u = 1.0 - max(0.0, (el - 0.68) / max(0.01, imp_dur - 0.68)) ** 1.55
                    env = min(1.0, el / 0.14) * min(1.0, (tu / 0.48) ** 1.25)
                    if env > 0.02:
                        cx_r = self.roar_target_x - cam_x
                        g_clip = pygame.Surface((SCREEN_WIDTH, int(GROUND_Y) + 4), pygame.SRCALPHA)

                        # A. Ground-Clipped Colossal 500px Oceanic Shock Hemisphere Dome (strictly above GROUND_Y!)
                        dr = int(115.0 + (el ** 0.64) * 385.0)
                        pygame.draw.circle(g_clip, (22, 146, 248, max(0, min(255, int(94 * env)))), (int(cx_r), int(GROUND_Y)), dr)
                        pygame.draw.circle(g_clip, (132, 238, 255, max(0, min(255, int(238 * env)))), (int(cx_r), int(GROUND_Y)), dr, 8)
                        pygame.draw.circle(g_clip, (255, 236, 152, max(0, min(255, int(208 * env)))), (int(cx_r), int(GROUND_Y)), int(dr * 0.89), 3)

                        # B. 3 Organic Tapered-Crown Oceanic Spire Plumes (ZERO flat tops!) + Height-Synced Helical Ribbons + Filled Splash Plumes!
                        for gx_o, g_sc, g_del in ((0.0, 1.0, 0.0), (-168.0, 0.68, 0.06), (168.0, 0.68, 0.06)):
                            el_g = max(0.0, el - g_del)
                            rg_u = 1.0 - (1.0 - min(1.0, el_g / 0.24)) ** 3
                            cur_h = (490.0 * g_sc) * rg_u * (0.20 + 0.80 * settle_u)
                            if cur_h < 16.0:
                                continue
                            px_g = cx_r + gx_o
                            for w_sc, col_g in (
                                (1.00, (18, 134, 244, max(0, min(255, int(134 * env))))),
                                (0.64, (78, 222, 255, max(0, min(255, int(196 * env))))),
                                (0.28, (244, 254, 255, max(0, min(255, int(238 * env))))),
                            ):
                                lp, rp = [], []
                                for k in range(20):
                                    f = k / 19.0
                                    yy = GROUND_Y + 2 - f * cur_h
                                    prof = (1.22 * (1.0 - f) ** 0.72 + 0.44 * math.sin(f * math.pi) ** 1.35) * (1.0 - f ** 3.2)
                                    wob = math.sin(f * 15.0 - anim_time * 28.0 + gx_o * 0.02) * 12.0 * math.sin(f * math.pi)
                                    hw = max(0.0, (82.0 * g_sc * w_sc * prof + wob * w_sc) * (0.55 + 0.45 * env))
                                    lp.append((px_g - hw, yy))
                                    rp.append((px_g + hw, yy))
                                pygame.draw.polygon(g_clip, col_g, lp + [(px_g, GROUND_Y - cur_h - 16.0 * g_sc * w_sc)] + list(reversed(rp)))
                            # Height-Synced Tapered White-Foam Helical Ribbon climbing smoothly WITH cur_h!
                            g_rib = [
                                (px_g + math.sin((k / 21.0) * math.tau * 2.5 - anim_time * 26.0) * (58.0 * (1.0 - (k / 21.0) ** 1.6)) * g_sc * (0.55 + 0.45 * env),
                                 GROUND_Y - (k / 21.0) * (cur_h * 0.92))
                                for k in range(22)
                            ]
                            pygame.draw.lines(g_clip, (246, 254, 255, max(0, min(255, int(226 * env)))), False, g_rib, 3)
                            # Filled Tapered Curved Splash Plumes arching organically outward from spire shoulders!
                            for sd_c in (-1.0, 1.0):
                                for ti, (sh_f, reach_m, arc_h) in enumerate(((0.76, 134.0, 58.0), (0.54, 158.0, 44.0))):
                                    out_c, in_c = [], []
                                    y_sh = GROUND_Y - cur_h * sh_f
                                    for k in range(11):
                                        u_a = k / 10.0
                                        ax = px_g + sd_c * (18.0 * g_sc + u_a * (reach_m * g_sc))
                                        ay = y_sh - math.sin(u_a * math.pi * 0.75) * (arc_h * g_sc) + (u_a ** 2.1) * (108.0 * g_sc)
                                        th = (15.0 - ti * 3.0) * g_sc * (1.0 - u_a) ** 1.25 * env
                                        out_c.append((ax, ay - th))
                                        in_c.append((ax, ay + th * 0.65))
                                    pygame.draw.polygon(g_clip, (124, 238, 255, max(0, min(255, int(196 * env)))), out_c + list(reversed(in_c)))
                                    pygame.draw.lines(g_clip, (248, 254, 255, max(0, min(255, int(236 * env)))), False, out_c, 2)

                        # C. Sharp Sweeping Hokusai Twin Outward Crash Waves + Organic Foam Claws!
                        for d_w in (-1.0, 1.0):
                            w_front = 128.0 + (el ** 0.82) * 320.0
                            w_h = 205.0 * rise_u * (0.24 + 0.76 * settle_u)
                            if w_h > 14.0:
                                w_pts: list[tuple[float, float]] = [(cx_r, GROUND_Y + 2)]
                                for k in range(12):
                                    u_w = k / 11.0
                                    ux = cx_r + d_w * (u_w * (w_front - 30.0))
                                    uy = GROUND_Y - w_h * (u_w ** 1.65)
                                    w_pts.append((ux, uy))
                                # Swept acute curling crest!
                                w_pts.append((cx_r + d_w * (w_front + 24.0), GROUND_Y - w_h * 1.04))
                                w_pts.append((cx_r + d_w * (w_front + 68.0), GROUND_Y - w_h * 0.72))
                                w_pts.append((cx_r + d_w * (w_front + 34.0), GROUND_Y - w_h * 0.64))
                                w_pts.append((cx_r + d_w * (w_front + 10.0), GROUND_Y - w_h * 0.36))
                                w_pts.append((cx_r + d_w * (w_front + 54.0), GROUND_Y + 2))
                                pygame.draw.polygon(g_clip, (24, 152, 246, max(0, min(255, int(172 * env)))), w_pts)
                                pygame.draw.polygon(g_clip, (96, 236, 255, max(0, min(255, int(196 * env)))), [(p[0], p[1] + (GROUND_Y - p[1]) * 0.25) for p in w_pts])
                                # 4 Organic Pointed Hokusai Foam Claws tearing off each curling wave lip!
                                for cl_i in range(4):
                                    bx_w = cx_r + d_w * (w_front + 18.0 + cl_i * 14.0)
                                    by_w = GROUND_Y - w_h * (0.98 - cl_i * 0.08)
                                    claw_w = [
                                        (bx_w - d_w * 12.0, by_w - 8.0),
                                        (bx_w + d_w * 28.0, by_w + 4.0),
                                        (bx_w + d_w * 46.0, by_w + 26.0),
                                        (bx_w + d_w * 14.0, by_w + 18.0),
                                    ]
                                    pygame.draw.polygon(g_clip, (246, 254, 255, max(0, min(255, int(238 * env)))), claw_w)

                        # Billowing White-Foam Ground Collar Surf hugging GROUND_Y!
                        surf_r = [(cx_r - 360.0 + (k / 28.0) * 720.0, GROUND_Y - abs(math.sin((k / 28.0) * math.pi)) * (38.0 + 18.0 * math.sin(k * 1.8 - anim_time * 18.0)) * env) for k in range(29)]
                        pygame.draw.polygon(g_clip, (226, 252, 255, max(0, min(255, int(214 * env)))), [(cx_r - 370.0, GROUND_Y + 2)] + surf_r + [(cx_r + 370.0, GROUND_Y + 2)])

                        # D. 34 Ballistic Cascading White-Aqua Water Droplets & Spray Arcs!
                        for ox_d, vy_d, vx_d, r_d, del_d in self.roar_droplets:
                            td = max(0.0, el - del_d)
                            if td <= 0.0:
                                continue
                            dx_p = cx_r + ox_d * 0.45 + vx_d * td
                            dy_p = GROUND_Y - 22.0 - vy_d * td + 520.0 * (td * td)
                            if dy_p <= GROUND_Y + 2:
                                pygame.draw.circle(g_clip, (164, 244, 255, max(0, min(255, int(226 * env)))), (int(dx_p), int(dy_p)), max(2, int(r_d * env)))
                                pygame.draw.circle(g_clip, (255, 255, 255, max(0, min(255, int(246 * env)))), (int(dx_p), int(dy_p)), max(1, int(r_d * 0.5 * env)))

                        fg.blit(g_clip, (0, 0))
                        # E. Giant Rotating Royal Water Magic Floor Seal + Concentric Ground Surf Ripples!
                        self._draw_water_magic_circle(surface, cx_r, GROUND_Y - 10.0, 265.0 * (0.45 + 0.55 * rise_u), anim_time * 4.0, alpha=0.92 * env, mode="valkyrie", tilt_ang=math.pi * 0.5, foreshorten=0.28)
                        for rip_i in range(4):
                            ru = (el * 1.2 + rip_i * 0.24) % 1.0
                            rx_r = int(85 + ru * 345)
                            ry_r = max(6, int(rx_r * 0.14))
                            ra_r = max(0, min(255, int(232 * (1.0 - ru) * env)))
                            pygame.draw.ellipse(fg, (186, 248, 255, ra_r), (int(cx_r - rx_r), int(GROUND_Y - ry_r), rx_r * 2, ry_r * 2), 3)

        # 3. SKILL 3: WATER TSUNAMI (Cataclysmic Multi-Layered Hokusai Wave — ZERO Polka-Dot Foam Balls!)
        elif self.skill_key == "water_tsunami":
            swell_u = min(1.0, t_act / 0.52)
            fade_u = min(1.0, max(0.0, (self.act_duration - t_act) / 0.55))
            wave_h = 490.0 * (0.25 + 0.75 * (1.0 - (1.0 - swell_u) ** 2)) * fade_u
            wx = self.tsunami_x - cam_x
            d = self.dir
            if wave_h > 18.0:
                def _tsunami_poly(bx_w: float, wh_w: float) -> list[tuple[float, float]]:
                    pts_w: list[tuple[float, float]] = [(bx_w - d * 390.0, GROUND_Y + 6)]
                    for k in range(16):
                        u = k / 15.0
                        ux = bx_w - d * 365.0 + d * u * 425.0
                        uy = GROUND_Y - wh_w * (math.sin(u * math.pi * 0.5) ** 1.22) + math.sin(u * 9.0 - anim_time * 13.0) * 7.0
                        pts_w.append((ux, uy))
                    for k in range(1, 11):
                        a = -math.pi * 0.5 + (k / 10.0) * (math.pi * 0.84)
                        cx_l = bx_w + d * (72.0 + math.cos(a) * 128.0)
                        cy_l = GROUND_Y - wh_w * 0.72 + math.sin(a) * (wh_w * 0.31)
                        pts_w.append((cx_l, cy_l))
                    for k in range(9):
                        u = k / 8.0
                        ix = bx_w + d * (134.0 - math.sin(u * math.pi) * 68.0 + u * 72.0)
                        iy = GROUND_Y - wh_w * 0.62 * (1.0 - u) + 6.0 * u
                        pts_w.append((ix, iy))
                    pts_w.append((bx_w + d * 206.0, GROUND_Y + 6))
                    return pts_w

                # Secondary Trailing Ocean Swell Wave rolling right behind the main mega-tsunami!
                pygame.draw.polygon(fg, (10, 56, 148, max(0, min(255, int(146 * fade_u)))), _tsunami_poly(wx - d * 195.0, wave_h * 0.78))

                # 3 Translucent Deep-Ocean-to-Saint-Turquoise Main Tsunami Layers!
                for layer_sc, dx_off, col_w in (
                    (1.06, -d * 34.0, (12, 72, 178, max(0, min(255, int(182 * fade_u))))),
                    (1.00, 0.0, (28, 178, 242, max(0, min(255, int(224 * fade_u))))),
                    (0.84, d * 26.0, (86, 246, 248, max(0, min(255, int(194 * fade_u))))),
                ):
                    pygame.draw.polygon(fg, col_w, _tsunami_poly(wx + dx_off, wave_h * layer_sc))

                # Internal Glowing Underwater Caustic Mesh & Swirling Current Ribbons inside the wave!
                for ci in range(5):
                    c_pts = []
                    for k in range(14):
                        u = k / 13.0
                        cx_c = wx - d * (295.0 - ci * 44.0) + d * u * (375.0 - ci * 22.0)
                        cy_c = GROUND_Y - (wave_h * (0.24 + ci * 0.15)) * (math.sin(u * math.pi * 0.62) ** 1.15) + math.sin(u * 10.0 - anim_time * 18.0 + ci) * 9.0
                        c_pts.append((cx_c, cy_c))
                    pygame.draw.lines(fg, (218, 254, 255, max(0, min(255, int(172 * fade_u)))), False, c_pts, 4)

                # Smooth Curling White Sea-Foam Crest Ribbon + Sweeping Organic Hokusai Foam Claws & Spray Tendrils!
                crest_outer, crest_inner = [], []
                for k in range(20):
                    a = -math.pi * 0.76 + (k / 19.0) * (math.pi * 1.10)
                    wob = math.sin(k * 2.2 - anim_time * 18.0) * 11.0
                    crest_outer.append((wx + d * (70.0 + math.cos(a) * (138.0 + wob)), GROUND_Y - wave_h * 0.71 + math.sin(a) * (wave_h * 0.33 + wob * 0.65)))
                    crest_inner.append((wx + d * (68.0 + math.cos(a) * 98.0), GROUND_Y - wave_h * 0.70 + math.sin(a) * (wave_h * 0.24)))
                pygame.draw.polygon(fg, (240, 254, 255, max(0, min(255, int(246 * fade_u)))), crest_outer + list(reversed(crest_inner)))

                # Organic Sweeping Curved Hokusai Spray Claws & Foam Tendrils (ZERO polka-dot circles!)
                for cl_i in range(9):
                    a_cl = -math.pi * 0.46 + cl_i * 0.19
                    bx_c = wx + d * (70.0 + math.cos(a_cl) * 126.0)
                    by_c = GROUND_Y - wave_h * 0.71 + math.sin(a_cl) * (wave_h * 0.31)
                    sp_len = 36.0 + (cl_i % 3) * 18.0
                    wob_c = math.sin(anim_time * 16.0 + cl_i * 1.4) * 10.0
                    claw = [
                        (bx_c - d * 10.0, by_c - 12.0),
                        (bx_c + d * (sp_len * 0.55), by_c - 4.0 + wob_c * 0.5),
                        (bx_c + d * sp_len, by_c + 24.0 + wob_c),
                        (bx_c + d * (sp_len * 0.38), by_c + 16.0 + wob_c * 0.4),
                        (bx_c - d * 12.0, by_c + 14.0),
                    ]
                    pygame.draw.polygon(fg, (244, 254, 255, max(0, min(255, int(236 * fade_u)))), claw)
                    # Fine mist droplets whipping forward off each Hokusai claw tip!
                    pygame.draw.line(fg, (238, 254, 255, max(0, min(255, int(218 * fade_u)))), claw[2], (claw[2][0] + d * 18.0, claw[2][1] + 12.0), 2)

                # Continuous Jagged Billowing Base Surf Ribbon rushing along the ground!
                surf_top, surf_bot = [], []
                for k in range(22):
                    f = k / 21.0
                    gx_s = wx - d * 240.0 + d * f * 480.0
                    sh = (22.0 + 18.0 * math.sin(f * math.pi) + math.sin(f * 26.0 - anim_time * 24.0) * 10.0) * fade_u
                    surf_top.append((gx_s, GROUND_Y - sh))
                    surf_bot.append((gx_s, GROUND_Y + 4.0))
                pygame.draw.polygon(fg, (226, 254, 255, max(0, min(255, int(224 * fade_u)))), surf_top + list(reversed(surf_bot)))

                # Glowing Saint Undine Seal pulsing on the ground beneath the tsunami!
                self._draw_water_magic_circle(surface, wx + d * 42.0, GROUND_Y - 10.0, 146.0, anim_time * 3.0, alpha=0.78 * fade_u, mode="undine", tilt_ang=math.pi * 0.5, foreshorten=0.22)

        # 4. SKILL 4: WATER BUBBLES (Homing Ribbons -> 3.0s Saint Undine Sky Spheres w/ Lift Columns -> POP & Fall Trails!)
        elif self.skill_key == "water_bubbles":
            nb_x = float(getattr(self.noelle_bird, "x", self.origin_x)) - cam_x
            nb_y = float(getattr(self.noelle_bird, "y", self.origin_y))
            cast_end = self.bubble_cast_dur
            pop_time = cast_end + self.bubble_hold_duration
            if t_act < cast_end:
                u = min(1.0, t_act / max(0.01, cast_end))
                self._draw_water_magic_circle(surface, nb_x, nb_y, 84.0 + u * 42.0, anim_time * 3.2, alpha=0.90, mode="undine")
                for entry in self.bubble_entries:
                    pig = entry["pig"]
                    if not pig.alive:
                        continue
                    tx = float(pig.body.position.x) - cam_x
                    ty = float(pig.body.position.y)
                    bx = nb_x + (tx - nb_x) * u
                    by = nb_y + (ty - nb_y) * u - math.sin(u * math.pi) * 72.0
                    br = int(12.0 + u * (entry["radius"] - 12.0))
                    # Curved shimmering aqua-gold homing water stream from Undine Noelle to each pig!
                    rib_pts = [(nb_x + (bx - nb_x) * (k / 7.0), nb_y + (by - nb_y) * (k / 7.0) - math.sin((k / 7.0) * math.pi) * 28.0) for k in range(8)]
                    pygame.draw.lines(fg, (76, 250, 246, 156), False, rib_pts, 4)
                    pygame.draw.lines(fg, (255, 240, 168, 172), False, rib_pts, 1)
                    pygame.draw.circle(fg, (78, 248, 244, 124), (int(bx), int(by)), br)
                    pygame.draw.circle(fg, (226, 255, 255, 244), (int(bx), int(by)), br, 2)
                    pygame.draw.circle(fg, WHITE, (int(bx - br * 0.34), int(by - br * 0.34)), max(2, br // 4))
            elif not self.bubbles_popped:
                rem_s = max(0.0, pop_time - t_act)
                swell_near_pop = rem_s < 0.62
                wob_amp = 1.0 + (0.20 * math.sin(anim_time * 36.0) if swell_near_pop else 0.04 * math.sin(anim_time * 7.0))
                for entry in self.bubble_entries:
                    pig = entry["pig"]
                    if not pig.alive:
                        continue
                    bx = float(pig.body.position.x) - cam_x
                    by = float(pig.body.position.y)
                    br = int(entry["radius"] * wob_amp)
                    # Shimmering Translucent Vertical Aqua-Pearl Lift Light Column rising beneath each captured pig!
                    col_w = max(8, int(br * 0.56))
                    pygame.draw.polygon(
                        fg,
                        (72, 246, 244, 34),
                        [(bx - col_w, by + br * 0.4), (bx + col_w, by + br * 0.4), (bx + col_w * 1.4, GROUND_Y), (bx - col_w * 1.4, GROUND_Y)],
                    )
                    # Rotating Saint Undine Halo Ring floating directly underneath each giant bubble!
                    hrx = int(br * 1.18)
                    hry = max(5, int(br * 0.30))
                    pygame.draw.ellipse(fg, (255, 236, 152, 205), (int(bx - hrx), int(by + br * 0.82 - hry), hrx * 2, hry * 2), 2)
                    # Hyper-detailed Iridescent Undine Aqua-Pearl Water Sphere!
                    pygame.draw.circle(fg, (46, 224, 238, 84), (int(bx), int(by)), br)
                    a_sw = anim_time * 4.4 + entry["phase"]
                    pygame.draw.arc(fg, (164, 254, 252, 182), (int(bx - br * 0.84), int(by - br * 0.84), int(br * 1.68), int(br * 1.68)), a_sw, a_sw + 1.5, 3)
                    pygame.draw.arc(fg, (255, 212, 250, 192), (int(bx - br * 0.90), int(by - br * 0.90), int(br * 1.80), int(br * 1.80)), -a_sw * 1.2, -a_sw * 1.2 + 1.7, 2)
                    rim_c = (255, 236, 138, 250) if swell_near_pop else (178, 254, 254, 232)
                    pygame.draw.circle(fg, rim_c, (int(bx), int(by)), br, 3)
                    if swell_near_pop:
                        pygame.draw.circle(fg, (255, 242, 168, 165), (int(bx), int(by)), br + 6, 2)
                    pygame.draw.arc(fg, (255, 255, 255, 250), (int(bx - br * 0.72), int(by - br * 0.72), int(br * 1.44), int(br * 1.44)), 2.05, 3.05, 4)
                    pygame.draw.circle(fg, (255, 255, 255, 248), (int(bx - br * 0.34), int(by - br * 0.36)), max(3, br // 5))
                cd_lbl = render_outlined_text(f"UNDINE SKY LIFT — POP IN {rem_s:.1f}s!", get_font(17, bold=True), (255, 238, 148) if swell_near_pop else (132, 255, 248), outline_color=(10, 30, 46), outline_width=2)
                surface.blit(cd_lbl, cd_lbl.get_rect(center=(SCREEN_WIDTH // 2, 246)))
            else:
                # Blazing Aqua-White Falling Comet Streaks trailing behind plummeting pigs after the 3.0s POP!
                for entry in self.bubble_entries:
                    pig = entry["pig"]
                    if not pig.alive or not getattr(pig, "water_bubble_drop_armed", False):
                        continue
                    bx = float(pig.body.position.x) - cam_x
                    by = float(pig.body.position.y)
                    vy = max(0.0, float(pig.body.velocity.y))
                    t_len = min(135.0, 28.0 + vy * 0.18)
                    pygame.draw.polygon(fg, (78, 248, 244, 145), [(bx - 14, by), (bx, by - t_len), (bx + 14, by)])
                    pygame.draw.line(fg, (242, 254, 255, 224), (bx, by), (bx, by - t_len * 0.85), 3)
            # Expanding Iridescent Bubble Pop Star-Rings!
            for px_r, py_r, ag, ma in self.bubble_pop_rings:
                p = ag / max(0.01, ma)
                rem = max(0.0, 1.0 - p)
                rr = int(28.0 + p * 98.0)
                sx_p = int(px_r - cam_x)
                pygame.draw.circle(fg, (112, 255, 248, max(0, min(255, int(245 * rem)))), (sx_p, int(py_r)), rr, max(2, int(6 * rem)))
                pygame.draw.circle(fg, (255, 224, 250, max(0, min(255, int(224 * rem)))), (sx_p, int(py_r)), int(rr * 0.78), 2)
                pygame.draw.circle(fg, (255, 238, 148, max(0, min(255, int(215 * rem)))), (sx_p, int(py_r)), int(rr * 0.56), 2)

        # 5. SKILL 5: WATER DRAGON DANCE (4.0s Overpowered Looping Devouring Leviathan Dragon Storm!)
        elif self.skill_key == "water_dragon_dance":
            fade_d = min(1.0, max(0.0, (self.act_duration - t_act) / 0.50))
            if not self.dance_started:
                u = min(1.0, t_act / 0.45)
                self._draw_water_magic_circle(surface, self.roar_start_x - cam_x, self.dance_head_y, 108.0 + u * 58.0, -anim_time * 3.8, alpha=0.94, mode="leviathan")
            else:
                # Subtle Colossal Sea-God Leviathan Magic Array rotating over the fortress during the 4.0s dance!
                self._draw_water_magic_circle(surface, self.castle_cx - cam_x, GROUND_Y - 220.0, 225.0, anim_time * 1.4, alpha=0.32 * fade_d, mode="leviathan")
            # Luminous Multi-Layered Sapphire-Cyan-Gold Serpentine Wake Ribbon!
            if len(self.dance_spine) >= 4:
                w_pts = [(x - cam_x, y) for x, y in self.dance_spine]
                pygame.draw.lines(fg, (14, 72, 212, max(0, min(255, int(112 * fade_d)))), False, w_pts, 34)
                pygame.draw.lines(fg, (54, 214, 255, max(0, min(255, int(168 * fade_d)))), False, w_pts, 14)
                pygame.draw.lines(fg, (255, 220, 86, max(0, min(255, int(215 * fade_d)))), False, w_pts, 4)
            self._draw_water_dragon(fg, self.dance_spine, self.dance_ang, cam_x, anim_time, leviathan=True, chomp=self.dance_chomp, alpha=fade_d)
            # Glowing Aqua-Gold Fang-Chomp Explosion Rings + Forked Bite Lightning!
            for bx, by, ag, ma in self.dance_bites:
                p = ag / max(0.01, ma)
                rem = max(0.0, 1.0 - p)
                rr = int(32.0 + p * 96.0)
                bx_s = bx - cam_x
                pygame.draw.circle(fg, (255, 218, 86, max(0, min(255, int(244 * rem)))), (int(bx_s), int(by)), rr, max(2, int(7 * rem)))
                pygame.draw.circle(fg, (78, 236, 255, max(0, min(255, int(235 * rem)))), (int(bx_s), int(by)), int(rr * 0.72), 3)
                pygame.draw.arc(fg, (255, 238, 138, max(0, min(255, int(248 * rem)))), (int(bx_s - rr * 0.65), int(by - rr * 0.65), int(rr * 1.3), int(rr * 1.3)), 0.3, math.pi - 0.3, 5)
                pygame.draw.arc(fg, (255, 238, 138, max(0, min(255, int(248 * rem)))), (int(bx_s - rr * 0.65), int(by - rr * 0.65), int(rr * 1.3), int(rr * 1.3)), math.pi + 0.3, math.tau - 0.3, 5)
                # 4 Radial Golden Sea-Lightning Sparks snapping off the devour bite!
                for bi in range(4):
                    ba = bi * (math.pi * 0.5) + p * 1.6
                    q0 = (bx_s + math.cos(ba) * (rr * 0.4), by + math.sin(ba) * (rr * 0.4))
                    q1 = (bx_s + math.cos(ba + 0.14) * (rr * 1.15), by + math.sin(ba + 0.14) * (rr * 1.15))
                    pygame.draw.line(fg, (255, 232, 118, max(0, min(255, int(242 * rem)))), q0, q1, 3)

        # 6. SKILL 6: ULTIMATE WATER MAGIC LEVIATHAN (Curved Sakuga Shadow Blitz up to 10.0s + Sea-God Nova!)
        elif self.skill_key == "ultimate_leviathan":
            if not self.ult_started:
                u = min(1.0, t_act / 0.55)
                self._draw_water_magic_circle(surface, self.roar_start_x - cam_x, 225.0, 112.0 + u * 68.0, anim_time * 4.4, alpha=0.95, mode="leviathan")
            # Curved Razor-Tapered Anime Crescent Hydro-Lance Shadow-Dash Ribbons crisscrossing all enemies!
            for s_rec in self.shadow_streaks:
                x0, y0, x1, y1, ag, ma = s_rec[0], s_rec[1], s_rec[2], s_rec[3], s_rec[4], s_rec[5]
                bend = s_rec[6] if len(s_rec) > 6 else 1.0
                rem = max(0.0, 1.0 - ag / max(0.01, ma))
                sx0, sy0 = x0 - cam_x, y0
                sx1, sy1 = x1 - cam_x, y1
                dx_s, dy_s = sx1 - sx0, sy1 - sy0
                d_s = max(1.0, math.hypot(dx_s, dy_s))
                nx_s, ny_s = -dy_s / d_s, dx_s / d_s
                arc_h = min(68.0, d_s * 0.18) * bend
                ctrl_x = (sx0 + sx1) * 0.5 + nx_s * arc_h
                ctrl_y = (sy0 + sy1) * 0.5 + ny_s * arc_h
                spine_b = []
                for k in range(11):
                    f = k / 10.0
                    omf = 1.0 - f
                    spine_b.append((omf * omf * sx0 + 2.0 * omf * f * ctrl_x + f * f * sx1, omf * omf * sy0 + 2.0 * omf * f * ctrl_y + f * f * sy1))
                for hw_max, col_b in (
                    (26.0 * rem, (14, 76, 224, max(0, min(255, int(148 * rem))))),
                    (13.0 * rem, (58, 228, 255, max(0, min(255, int(238 * rem))))),
                    (4.5 * rem, (255, 236, 134, max(0, min(255, int(250 * rem))))),
                ):
                    t_c, b_c = [], []
                    for k, (px_k, py_k) in enumerate(spine_b):
                        f = k / 10.0
                        hw = hw_max * math.sin(f * math.pi)
                        t_c.append((px_k + nx_s * hw, py_k + ny_s * hw))
                        b_c.append((px_k - nx_s * hw, py_k - ny_s * hw))
                    pygame.draw.polygon(fg, col_b, t_c + list(reversed(b_c)))
            # Detailed Translucent Glowing Leviathan Noelle Shadow-Clone Afterimages!
            for cx_cl, cy_cl, ang_cl, ag, ma in self.shadow_clones:
                rem = max(0.0, 1.0 - ag / max(0.01, ma))
                self._draw_noelle_shadow_silhouette(fg, cx_cl - cam_x, cy_cl, ang_cl, alpha=rem)
            # Blazing 8-Point Sea-God Starburst & X-Cross Razor Impact Slashes!
            for sx_i, sy_i, ang_i, ag, ma in self.shadow_slashes:
                p = ag / max(0.01, ma)
                rem = max(0.0, 1.0 - p)
                sx_s = sx_i - cam_x
                slen = 66.0 + p * 60.0
                for off_a in (-0.48, 0.48, 0.0, math.pi * 0.5):
                    ca_s, sa_s = math.cos(ang_i + off_a), math.sin(ang_i + off_a)
                    px_s, py_s = -sa_s, ca_s
                    mult_l = 1.0 if abs(off_a) < 0.6 else 0.58
                    hw_x = (10.5 if abs(off_a) < 0.6 else 5.5) * rem
                    x_poly = [
                        (sx_s - ca_s * slen * mult_l, sy_i - sa_s * slen * mult_l),
                        (sx_s + px_s * hw_x, sy_i + py_s * hw_x),
                        (sx_s + ca_s * slen * mult_l, sy_i + sa_s * slen * mult_l),
                        (sx_s - px_s * hw_x, sy_i - py_s * hw_x),
                    ]
                    pygame.draw.polygon(fg, (42, 202, 255, max(0, min(255, int(228 * rem)))), x_poly)
                    pygame.draw.line(fg, (255, 238, 138, max(0, min(255, int(250 * rem)))), x_poly[0], x_poly[2], max(2, int(3.5 * rem)))
                pygame.draw.circle(fg, (255, 246, 198, max(0, min(255, int(235 * rem)))), (int(sx_s), int(sy_i)), max(3, int(14 * rem)))
            # Live Shadow-Blitz Combo Counter during the up-to-10s flurry!
            if self.ult_started and not self.ult_finishing:
                c_txt = render_outlined_text(
                    f"ULTIMATE LEVIATHAN SHADOW BLITZ  •  {self.ult_strike_count} STRIKES  ({self.ult_blitz_elapsed:.1f}s / 10.0s)",
                    get_font(15, bold=True),
                    (255, 226, 108),
                    outline_color=(10, 24, 62),
                    outline_width=2,
                )
                surface.blit(c_txt, c_txt.get_rect(center=(SCREEN_WIDTH // 2, 206)))
            elif self.ult_finishing:
                # Grand ABYSSAL SEA-GOD LEVIATHAN NOVA Finisher (Expanding Ocean Dome + Flaring Pillar + 8 Radial Bolts!)
                fu = 1.0 - self.ult_finish_elapsed / max(0.01, self.ult_finish_dur)
                cx_f = self.castle_cx - cam_x
                dome_r = int(160.0 + (1.0 - fu) * 380.0)
                pygame.draw.circle(fg, (16, 78, 214, max(0, min(255, int(112 * fu)))), (int(cx_f), int(GROUND_Y - 40.0)), dome_r)
                pygame.draw.circle(fg, (255, 220, 86, max(0, min(255, int(242 * fu)))), (int(cx_f), int(GROUND_Y - 40.0)), dome_r, 8)
                self._draw_water_magic_circle(surface, cx_f, GROUND_Y - 175.0, 220.0 + (1.0 - fu) * 165.0, -anim_time * 4.5, alpha=0.95 * fu, mode="leviathan")
                for bw_f, tw_f, col_f in (
                    (88.0, 220.0, (16, 84, 218, max(0, min(255, int(138 * fu))))),
                    (42.0, 112.0, (72, 232, 255, max(0, min(255, int(204 * fu))))),
                    (16.0, 40.0, (255, 228, 118, max(0, min(255, int(242 * fu))))),
                ):
                    lp_f, rp_f = [], []
                    for k in range(16):
                        f = k / 15.0
                        yy = GROUND_Y - f * 600.0
                        hw = (bw_f + (tw_f - bw_f) * (f ** 1.25)) * fu
                        lp_f.append((cx_f - hw, yy))
                        rp_f.append((cx_f + hw, yy))
                    pygame.draw.polygon(fg, col_f, lp_f + list(reversed(rp_f)))
                for bi in range(8):
                    ba = -math.pi * 0.08 - (bi / 7.0) * (math.pi * 0.84)
                    blen = 230.0 + (bi % 3) * 95.0
                    p1 = (cx_f + math.cos(ba) * blen, GROUND_Y - 40.0 + math.sin(ba) * blen)
                    pygame.draw.line(fg, (255, 224, 96, max(0, min(255, int(244 * fu)))), (cx_f, GROUND_Y - 40.0), p1, 4)
                    pygame.draw.line(fg, (240, 254, 255, max(0, min(255, int(248 * fu)))), (cx_f, GROUND_Y - 40.0), p1, 2)

        surface.blit(fg, (0, 0))

        # Screen flash on climactic impact
        if self.screen_flash > 0.0:
            fl = min(1.0, self.screen_flash / 0.42)
            fl_s = _next_fs_rgba()
            fc = (255, 224, 118) if self.form == "leviathan" else ((112, 255, 248) if self.form == "undine" else (112, 228, 255))
            fl_s.fill((*fc, max(0, min(255, int(82 * fl)))))
            surface.blit(fl_s, (0, 0))

        # DRAMATIC ANIME CUT-IN BANNER!
        banner_dur = 1.32
        if t_act < banner_dur:
            bt = t_act
            fade_start = banner_dur - 0.34
            b_alpha = min(1.0, bt / 0.14) if bt < 0.14 else (1.0 if bt < fade_start else max(0.0, (banner_dur - bt) / 0.34))
            bar_h = 74
            bar_y = 118
            bar = pygame.Surface((SCREEN_WIDTH, bar_h), pygame.SRCALPHA)
            if self.form == "leviathan":
                bar_bg, accent, hdr_txt = (8, 20, 56), (255, 216, 82), "SPIRIT DIVE: MODEL LEVIATHAN"
            elif self.form == "undine":
                bar_bg, accent, hdr_txt = (6, 38, 52), (82, 252, 244), "SPIRIT DIVE: MODEL UNDINE"
            elif self.form == "valkyrie":
                bar_bg, accent, hdr_txt = (10, 32, 68), (88, 224, 255), "WATER VALKYRIE ARMOR"
            else:
                bar_bg, accent, hdr_txt = (10, 28, 62), (108, 224, 255), "WATER CREATION MAGIC"
            bar.fill((*bar_bg, int(234 * b_alpha)))
            pygame.draw.line(bar, (*accent, int(250 * b_alpha)), (0, 2), (SCREEN_WIDTH, 2), 3)
            pygame.draw.line(bar, (*accent, int(250 * b_alpha)), (0, bar_h - 3), (SCREEN_WIDTH, bar_h - 3), 3)
            for li in range(10):
                ly = 8 + li * 6
                lx0 = int((anim_time * 980 + li * 163) % SCREEN_WIDTH)
                pygame.draw.line(bar, (*accent, int(74 * b_alpha)), (lx0, ly), (lx0 + 165, ly), 2)
            surface.blit(bar, (0, bar_y))

            sub_map = {
                "sea_dragons_surge": "SEA DRAGON'S SURGE  —  ROYAL WATER BLAST!",
                "water_lancer": "WATER LANCER  —  COLOSSAL ARMOR-PIERCING WATER LANCE!",
                "sea_dragons_roar": "SEA DRAGON'S ROAR  —  DIRECT HOMING WATER DRAGON STRIKE!",
                "water_tsunami": "WATER TSUNAMI  —  GIGANTIC CURLING OCEAN TSUNAMI!",
                "water_bubbles": "WATER BUBBLES  —  3.0s SKY LIFT & SYNCHRONIZED FALL POP!",
                "water_dragon_dance": "WATER DRAGON DANCE  —  4.0s LOOPING DEVOURING DRAGON!",
                "ultimate_leviathan": "ULTIMATE WATER MAGIC: LEVIATHAN  —  10s BACK-TO-BACK SHADOW BLITZ!",
            }
            title = render_outlined_text(hdr_txt, get_font(26, bold=True), WHITE, outline_color=(8, 18, 42), outline_width=3)
            sub_t = render_outlined_text(sub_map.get(self.skill_key, "WATER MAGIC!"), get_font(15, bold=True), accent, outline_color=(8, 16, 36), outline_width=2)
            title.set_alpha(int(255 * b_alpha))
            sub_t.set_alpha(int(255 * b_alpha))
            surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, bar_y + 24)))
            surface.blit(sub_t, sub_t.get_rect(center=(SCREEN_WIDTH // 2, bar_y + 54)))

            mode_c = self.form if self.form in ("valkyrie", "undine", "leviathan") else "valkyrie"
            for side in (-1, 1):
                self._draw_water_magic_circle(surface, SCREEN_WIDTH // 2 + side * 380, bar_y + 37, 22.0, anim_time * 2.6 * side, alpha=0.92 * b_alpha, mode=mode_c)



class BossChest:
    """Animated Treasure Chest guarded by Mini-Bosses & Colossal Bosses; bursts open with Gold & Emerald loot on Boss defeat!"""

    def __init__(
        self,
        x: float,
        y: float,
        is_colossal: bool = False,
        gold_reward: int = 800,
        emerald_reward: int = 6,
    ) -> None:
        self.x = float(x)
        self.y = float(y)
        self.is_colossal = bool(is_colossal)
        self.gold_reward = int(gold_reward)
        self.emerald_reward = int(emerald_reward)
        self.opened: bool = False
        self.claimed: bool = False
        self.open_timer: float = 0.0
        self.anim_phase: float = random.uniform(0.0, math.tau)
        # Animated erupting treasure items: [x, y, vx, vy, is_emerald, life, max_life]
        self.loot_pops: list[list[float]] = []

    def unlock_and_open(self, game: object | None = None) -> tuple[int, int]:
        """Burst open the Boss Treasure Chest and shower Gold Coins & Emerald Gems! Returns (gold, emeralds)."""
        if self.opened:
            return (0, 0)
        self.opened = True
        self.claimed = True
        self.open_timer = 0.0

        # Spawn fountain of gleaming Gold Coins & Emerald Gems bursting out of the lid!
        n_coins = 18 if self.is_colossal else 12
        n_gems = 10 if self.is_colossal else 6
        for i in range(n_coins + n_gems):
            is_em = i >= n_coins
            ang = random.uniform(-math.pi * 0.82, -math.pi * 0.18)
            spd = random.uniform(220.0, 490.0 if self.is_colossal else 390.0)
            self.loot_pops.append([
                self.x + random.uniform(-16.0, 16.0),
                self.y - (36.0 if self.is_colossal else 26.0),
                math.cos(ang) * spd,
                math.sin(ang) * spd,
                1.0 if is_em else 0.0,
                0.0,
                random.uniform(1.15, 1.85),
            ])

        if game is not None:
            pts = getattr(game, "particles", None)
            if pts is not None:
                pts.spawn_ring(self.x, self.y - 26.0, 175.0 if self.is_colossal else 120.0, GOLD, duration=0.52, width=8, fill_alpha=82)
                pts.spawn_ring(self.x, self.y - 26.0, 125.0 if self.is_colossal else 86.0, (68, 252, 152), duration=0.44, width=6, fill_alpha=74)
                pts.spawn_text(self.x, self.y - (92.0 if self.is_colossal else 74.0), f"+{self.gold_reward:,} GOLD!", GOLD, size=25 if self.is_colossal else 21, duration=1.85)
                pts.spawn_text(self.x, self.y - (64.0 if self.is_colossal else 48.0), f"+{self.emerald_reward} EMERALDS!", (78, 255, 164), size=24 if self.is_colossal else 20, duration=1.85)
            snds = getattr(game, "sounds", None)
            if snds is not None:
                snds.play("chest_open", volume=0.98, cooldown=0.0)
        return (self.gold_reward, self.emerald_reward)

    def update(self, dt: float) -> None:
        self.anim_phase += dt
        if self.opened:
            self.open_timer += dt
        alive_pops: list[list[float]] = []
        for p in self.loot_pops:
            p[5] += dt
            if p[5] < p[6]:
                p[3] += 620.0 * dt
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                if p[1] > GROUND_Y - 8.0:
                    p[1] = GROUND_Y - 8.0
                    p[3] = -abs(p[3]) * 0.42
                    p[2] *= 0.72
                alive_pops.append(p)
        self.loot_pops = alive_pops

    def draw(self, surface: pygame.Surface, cam_x: float, anim_time: float) -> None:
        from shop_data import draw_emerald_gem, draw_gold_coin

        sx = self.x - cam_x
        sy = self.y
        if sx < -140 or sx > SCREEN_WIDTH + 140:
            return

        sc = 1.32 if self.is_colossal else 0.96
        cw = int(64 * sc)
        ch = int(42 * sc)
        ix, iy = int(round(sx)), int(round(sy))

        # 1. Radiant Gold-Emerald Halo + Sunbeams (intensifies dramatically when opened!)
        gl_r = int((76 if self.opened else 54) * sc)
        gs = pygame.Surface((gl_r * 2 + 20, gl_r * 2 + 20), pygame.SRCALPHA)
        gc = gl_r + 10
        pulse = 0.78 + 0.22 * math.sin(anim_time * 4.2 + self.anim_phase)
        if self.opened:
            # Sky-piercing golden & emerald treasure sunbeams!
            for ri in range(10):
                ang = -math.pi * 0.92 + (ri / 9.0) * math.pi * 0.84 + math.sin(anim_time * 2.0 + ri) * 0.04
                col_r = (255, 224, 86, int(115 * pulse)) if ri % 2 == 0 else (68, 252, 158, int(105 * pulse))
                p1 = (gc, gc)
                p2 = (gc + math.cos(ang - 0.07) * gl_r, gc + math.sin(ang - 0.07) * gl_r)
                p3 = (gc + math.cos(ang + 0.07) * gl_r, gc + math.sin(ang + 0.07) * gl_r)
                pygame.draw.polygon(gs, col_r, [p1, p2, p3])
        else:
            pygame.draw.circle(gs, (255, 214, 68, int(36 * pulse)), (gc, gc), int(gl_r * 0.92))
            pygame.draw.circle(gs, (56, 246, 146, int(44 * pulse)), (gc, gc), int(gl_r * 0.62))
        surface.blit(gs, (ix - gc, iy - int(ch * 0.58) - gc))

        # Ground shadow
        pygame.draw.ellipse(surface, (20, 28, 22), (ix - cw // 2 - 6, iy - 5, cw + 12, 12))

        # Subtle eager wobble while locked, spring bounce right when opened
        wob_y = 0
        if self.opened and self.open_timer < 0.35:
            wob_y = -int(math.sin((self.open_timer / 0.35) * math.pi) * 14 * sc)
        elif not self.opened:
            wob_y = -int(max(0.0, math.sin(anim_time * 3.4 + self.anim_phase)) ** 5 * 4 * sc)

        body_top = iy - int(ch * 0.62) + wob_y
        body_h = int(ch * 0.64)
        body_rect = pygame.Rect(ix - cw // 2, body_top, cw, body_h)

        # Palette: Royal Obsidian-Gold Vault (Colossal Boss) vs Gilded Iron-Wood (Mini-Boss)
        wood_c = (44, 24, 62) if self.is_colossal else (112, 62, 28)
        wood_hi = (88, 48, 124) if self.is_colossal else (158, 94, 46)
        trim_c = GOLD if self.is_colossal else (228, 184, 66)
        trim_dk = (128, 78, 10) if self.is_colossal else (84, 58, 22)
        out_c = (18, 12, 26)

        # Chest lower body
        pygame.draw.rect(surface, wood_c, body_rect, border_radius=max(4, int(6 * sc)))
        pygame.draw.rect(surface, wood_hi, (body_rect.x + 4, body_rect.y + 3, body_rect.w - 8, max(4, body_rect.h // 3)), border_radius=3)
        # Heavy vertical golden bands
        bw = max(5, int(7 * sc))
        for bx_off in (-int(cw * 0.34), int(cw * 0.34)):
            br_r = pygame.Rect(ix + bx_off - bw // 2, body_rect.y, bw, body_rect.h)
            pygame.draw.rect(surface, trim_c, br_r, border_radius=2)
            pygame.draw.rect(surface, trim_dk, br_r, 1, border_radius=2)
        pygame.draw.rect(surface, trim_c, (body_rect.x, body_rect.y, body_rect.w, max(4, int(5 * sc))), border_radius=2)
        pygame.draw.rect(surface, out_c, body_rect, 2, border_radius=max(4, int(6 * sc)))

        # Chest Lid (Closed domed vault vs Sprung-open golden treasure interior!)
        lid_h = int(ch * 0.44)
        if self.opened:
            open_t = min(1.0, self.open_timer / 0.24)
            # Gleaming overflowing gold & emerald pile inside open chest!
            pile_r = pygame.Rect(body_rect.x + 5, body_rect.y - int(8 * sc * open_t), body_rect.w - 10, int(14 * sc))
            pygame.draw.ellipse(surface, GOLD, pile_r)
            pygame.draw.ellipse(surface, (255, 248, 178), pile_r.inflate(-8, -4))
            draw_emerald_gem(surface, ix - int(10 * sc), body_rect.y - int(3 * sc), radius=6.5 * sc, anim_time=anim_time)
            draw_emerald_gem(surface, ix + int(11 * sc), body_rect.y - int(2 * sc), radius=6.0 * sc, anim_time=anim_time + 0.5)
            # Tilted open lid behind chest
            lid_rect = pygame.Rect(ix - cw // 2 - int(3 * sc), body_top - int(lid_h * (0.95 + 0.35 * open_t)), cw + int(6 * sc), int(lid_h * 0.85))
            pygame.draw.rect(surface, wood_hi, lid_rect, border_radius=max(5, int(8 * sc)))
            pygame.draw.rect(surface, trim_c, lid_rect, max(2, int(3 * sc)), border_radius=max(5, int(8 * sc)))
            pygame.draw.rect(surface, out_c, lid_rect, 2, border_radius=max(5, int(8 * sc)))
        else:
            lid_rect = pygame.Rect(ix - cw // 2 - 2, body_top - lid_h + 4, cw + 4, lid_h)
            pygame.draw.rect(surface, wood_hi, lid_rect, border_radius=max(6, int(10 * sc)))
            pygame.draw.rect(surface, trim_c, (lid_rect.x + 4, lid_rect.y + 2, lid_rect.w - 8, max(3, int(4 * sc))), border_radius=2)
            for bx_off in (-int(cw * 0.34), int(cw * 0.34)):
                pygame.draw.rect(surface, trim_c, (ix + bx_off - bw // 2, lid_rect.y, bw, lid_rect.h), border_radius=2)
            pygame.draw.rect(surface, out_c, lid_rect, 2, border_radius=max(6, int(10 * sc)))
            # Center Emerald Jewel Clasp + Gold Lock Frame!
            clasp_r = pygame.Rect(ix - int(9 * sc), body_top - int(6 * sc), int(18 * sc), int(18 * sc))
            pygame.draw.rect(surface, trim_c, clasp_r, border_radius=4)
            pygame.draw.rect(surface, out_c, clasp_r, 2, border_radius=4)
            draw_emerald_gem(surface, clasp_r.centerx, clasp_r.centery, radius=6.2 * sc, anim_time=anim_time)

            # Floating crown on Colossal Boss Vault Chest!
            if self.is_colossal:
                cy_cr = lid_rect.y - int(8 * sc)
                cr_pts = [
                    (ix - 14, cy_cr + 6), (ix - 17, cy_cr - 6), (ix - 6, cy_cr),
                    (ix, cy_cr - 10), (ix + 6, cy_cr), (ix + 17, cy_cr - 6), (ix + 14, cy_cr + 6),
                ]
                pygame.draw.polygon(surface, GOLD, cr_pts)
                pygame.draw.polygon(surface, out_c, cr_pts, 2)

            # Crisp label above locked Boss Chest showing Gold & Emerald loot!
            lbl = "ROYAL BOSS CHEST" if self.is_colossal else "BOSS CHEST"
            lt = render_outlined_text(lbl, get_font(11 if self.is_colossal else 10, bold=True), GOLD if self.is_colossal else (142, 252, 186), outline_width=1)
            surface.blit(lt, lt.get_rect(center=(ix, lid_rect.y - (22 if self.is_colossal else 12))))

        # 2. Erupting Gold Coins & Emerald Gems flying out of the opened chest!
        for p in self.loot_pops:
            px, py = p[0] - cam_x, p[1]
            if -40 <= px <= SCREEN_WIDTH + 40:
                if p[4] > 0.5:
                    draw_emerald_gem(surface, px, py, radius=8.5 if self.is_colossal else 7.0, anim_time=anim_time + p[5] * 4.0)
                else:
                    draw_gold_coin(surface, px, py, radius=8.0 if self.is_colossal else 6.8, anim_time=anim_time + p[5] * 5.0)
