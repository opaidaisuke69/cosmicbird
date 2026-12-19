"""32 additional playable Bird subclasses (Birds 19–50) expanding the roster to 50 classes."""

from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

import pygame
import pymunk

from constants import GOLD, GRAVITY, GROUND_Y, WHITE
from entities import SpecialProjectile

if TYPE_CHECKING:
    from game import Game


def build_extra_bird_classes(base_bird_cls: type) -> dict[str, type]:
    """Build and return all 32 extended Bird subclasses (19–50) cleanly inheriting from Bird."""

    # 19. Azure (Tsunami)
    class AzureBird(base_bird_cls):
        bird_key = "azure"
        name = "Nereus"
        classification = "Tsunami"
        ability_name = "Tidal Surge"
        ability_hint = "Unleashes a sweeping tidal wave rolling right through castles"
        strength_hint = "Bowls over ground supports"
        base_radius = 20.0
        base_mass = 3.2
        primary_color = (24, 134, 232)
        material_multipliers = {"glass": 1.6, "wood": 1.8, "stone": 1.3, "reinforced": 1.1, "iron": 0.9, "tnt": 1.4}

        def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
            super().__init__(x, y)
            self.wave_active = False
            self.wave_x = 0.0
            self.wave_timer = 0.0

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            self.wave_active = True
            self.wave_x = px
            self.wave_timer = 1.15
            game.particles.spawn_ring(px, GROUND_Y - 50, 140.0, (72, 198, 255), duration=0.35, width=9, fill_alpha=70)
            game.particles.add_shake(10.0)
            game.particles.spawn_text(px, py - 34, "TIDAL SURGE!", (112, 224, 255), size=24)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if not self.wave_active:
                return
            self.wave_timer -= dt
            self.wave_x += 780.0 * dt
            affectable = game.get_affectable_pigs((self.wave_x, GROUND_Y - 90.0))
            for ent in list(game.blocks) + list(game.pigs):
                if not ent.alive:
                    continue
                if hasattr(ent, "tier") and id(ent) not in affectable:
                    continue
                ex, ey = float(ent.body.position.x), float(ent.body.position.y)
                if abs(ex - self.wave_x) < 75.0 and ey > GROUND_Y - 210.0:
                    ent.body.apply_impulse_at_world_point((680.0 * dt * 28.0, -220.0 * dt * 28.0), ent.body.position)
                    dmg = 165.0 * dt
                    if hasattr(ent, "tier"):
                        if ent.take_damage(dmg):
                            game._destroy_pig(ent)
                    else:
                        if ent.take_damage(dmg):
                            game._destroy_block(ent)
            if random.random() < 0.45:
                game.particles.spawn_feathers(self.wave_x, GROUND_Y - random.uniform(25, 130), (132, 226, 255), count=1)
            if self.wave_timer <= 0.0:
                self.wave_active = False

        def is_settled(self) -> bool:
            return False if self.wave_active else super().is_settled()

        def draw(self, surface: pygame.Surface, cam_x: float) -> None:
            super().draw(surface, cam_x)
            if self.wave_active:
                wx = int(self.wave_x - cam_x)
                # Multi-crest curling foaming Tsunami Wave with crashing spray!
                wave_s = pygame.Surface((190, 210), pygame.SRCALPHA)
                crest_pts = [
                    (12, 205), (24, 118), (58, 42), (118, 12), (168, 34),
                    (144, 62), (176, 86), (138, 118), (182, 165), (168, 205),
                ]
                pygame.draw.polygon(wave_s, (18, 108, 218, 178), crest_pts)
                pygame.draw.polygon(wave_s, (62, 194, 255, 192), [(32, 205), (46, 126), (78, 56), (128, 24), (162, 42), (134, 88), (160, 205)])
                pygame.draw.polygon(wave_s, (224, 252, 255, 232), [(92, 28), (124, 12), (168, 34), (144, 56), (116, 40)])
                for fi in range(6):
                    fx = 128 + int(math.sin(self.wave_timer * 14.0 + fi * 1.4) * 26)
                    fy = 30 + fi * 24
                    pygame.draw.circle(wave_s, (238, 255, 255, 224), (fx, fy), 5 + (fi % 3) * 2)
                surface.blit(wave_s, (wx - 90, int(GROUND_Y - 204)))

    # 20. Amber (Cluster)
    class AmberBird(base_bird_cls):
        bird_key = "amber"
        name = "Boomer"
        classification = "Cluster"
        ability_name = "Cluster Bomb"
        ability_hint = "Scatters 6 bouncing mini-bomblets that explode on impact"
        strength_hint = "Wide area carpet blasts"
        base_radius = 20.0
        base_mass = 3.2
        primary_color = (228, 128, 28)
        material_multipliers = {"glass": 1.6, "wood": 1.6, "stone": 1.6, "reinforced": 1.5, "iron": 1.3, "tnt": 1.6}

        def _do_ability(self, game: Game) -> None:
            if self.space is None:
                return
            px, py = self.get_pos()
            vx, vy = self.get_velocity()
            for i in range(6):
                ang = math.radians(-50 + i * 24)
                spd = 420.0 + (i % 2) * 140.0
                p = SpecialProjectile(self.space, px + math.cos(ang) * 16, py + math.sin(ang) * 16, vx * 0.45 + math.cos(ang) * spd, vy * 0.3 + math.sin(ang) * spd - 120, kind="cluster")
                game.projectiles.append(p)
            game.particles.spawn_ring(px, py, 95.0, (255, 168, 52), duration=0.28, width=6, fill_alpha=65)
            game.particles.spawn_text(px, py - 34, "CLUSTER x6!", (255, 192, 72), size=23)

    # 21. Jade (Ninja)
    class JadeBird(base_bird_cls):
        bird_key = "jade"
        name = "Kage"
        classification = "Ninja"
        ability_name = "Shuriken Fan"
        ability_hint = "Throws 5 razor-sharp shuriken blades straight ahead"
        strength_hint = "Slices Glass, Wood & Pigs"
        base_radius = 18.0
        base_mass = 2.4
        primary_color = (34, 158, 108)
        material_multipliers = {"glass": 2.4, "wood": 2.2, "stone": 1.1, "reinforced": 1.0, "iron": 0.9, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            if self.space is None or self.body is None:
                return
            px, py = self.get_pos()
            vx, vy = self.get_velocity()
            base_ang = math.atan2(vy, vx) if math.hypot(vx, vy) > 15 else 0.0
            for deg in (-16, -8, 0, 8, 16):
                ang = base_ang + math.radians(deg)
                s = SpecialProjectile(self.space, px + math.cos(ang) * 18, py + math.sin(ang) * 18, math.cos(ang) * 1240.0, math.sin(ang) * 1240.0, kind="shuriken")
                game.projectiles.append(s)
            self.body.velocity = (-vx * 0.35, -340.0)
            self.body.angular_velocity = -18.0
            game.particles.spawn_ring(px, py, 75.0, (92, 236, 174), duration=0.22, width=5, fill_alpha=55)
            game.particles.spawn_text(px, py - 32, "SHURIKEN x5!", (128, 248, 192), size=22)

    # 22. Cobalt (Magnet)
    class CobaltBird(base_bird_cls):
        bird_key = "cobalt"
        name = "Magnus"
        classification = "Magnet"
        ability_name = "Iron Pull"
        ability_hint = "Yanks Iron plates, Stone & armored Pigs violently inward"
        strength_hint = "Crushes Iron & Knight/Helmet Pigs"
        base_radius = 20.0
        base_mass = 3.5
        primary_color = (44, 78, 198)
        material_multipliers = {"glass": 1.1, "wood": 1.1, "stone": 2.1, "reinforced": 2.4, "iron": 3.0, "tnt": 1.4}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            r_sq = 310.0 * 310.0
            pulled = 0
            affectable = game.get_affectable_pigs((px, py))
            for blk in list(game.blocks):
                if not blk.alive:
                    continue
                dx, dy = px - float(blk.body.position.x), py - float(blk.body.position.y)
                d_sq = dx * dx + dy * dy
                if 25.0 < d_sq <= r_sq:
                    dist = math.sqrt(d_sq)
                    mult = 2.1 if blk.material in ("iron", "reinforced") else 1.15
                    blk.body.apply_impulse_at_world_point(((dx / dist) * 1350.0 * mult, (dy / dist) * 1350.0 * mult - 260.0), blk.body.position)
                    if blk.take_damage(95.0 * mult):
                        game._destroy_block(blk)
                    pulled += 1
            for pig in list(game.pigs):
                if not pig.alive or id(pig) not in affectable:
                    continue
                dx, dy = px - float(pig.body.position.x), py - float(pig.body.position.y)
                d_sq = dx * dx + dy * dy
                if 25.0 < d_sq <= r_sq:
                    dist = math.sqrt(d_sq)
                    mult = 2.0 if pig.tier in ("helmet", "knight") else 1.0
                    pig.body.apply_impulse_at_world_point(((dx / dist) * 980.0 * mult, (dy / dist) * 980.0 * mult - 220.0), pig.body.position)
                    if pig.take_damage(105.0 * mult):
                        game._destroy_pig(pig)
                    pulled += 1
            game.particles.spawn_ring(px, py, 300.0, (98, 148, 255), duration=0.38, width=8, fill_alpha=60)
            game.particles.add_shake(12.0)
            game.particles.spawn_text(px, py - 34, f"IRON PULL! ({pulled})", (136, 178, 255), size=23)

    # 23. Scarlet (Phoenix)
    class ScarletBird(base_bird_cls):
        bird_key = "scarlet"
        name = "Ignis"
        classification = "Phoenix"
        ability_name = "Rebirth Flame"
        ability_hint = "Erupts in fire and resurrects upward with a second fiery dash!"
        strength_hint = "Strikes TWICE with fire"
        base_radius = 20.0
        base_mass = 3.2
        primary_color = (236, 56, 38)
        material_multipliers = {"glass": 1.8, "wood": 2.4, "stone": 1.5, "reinforced": 1.4, "iron": 1.2, "tnt": 1.9}

        def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
            super().__init__(x, y)
            self.reborn = False

        def can_activate_ability(self) -> bool:
            if not self.reborn:
                return self.launched and self.alive and (not self.has_collided or self.time_since_collision < 0.7)
            return self.launched and self.alive and not self.ability_used

        def activate_ability(self, game: Game) -> bool:
            if not self.can_activate_ability():
                return False
            px, py = self.get_pos()
            self.ability_pop_timer = 0.24
            game.sounds.play_ability_for_bird("scarlet")
            if not self.reborn:
                self.reborn = True
                self.has_collided = False
                game.trigger_explosion(px, py, radius=210.0, force=1750.0, damage=225.0, shake=16.0, label="PHOENIX REBIRTH!")
                self._apply_tier_cosmic_overpower(game)
                if self.body is not None:
                    self.body.velocity = (480.0, -560.0)
                return True
            self.ability_used = True
            if self.body is not None:
                self.body.velocity = (1380.0, 260.0)
            game.particles.spawn_ring(px, py, 130.0, (255, 162, 42), duration=0.30, width=8, fill_alpha=78)
            game.particles.spawn_slash_arc(px, py, radius=130.0, angle=0.2, color=(255, 112, 32), duration=0.34)
            game.particles.spawn_text(px, py - 34, "SOLAR PHOENIX DASH!", GOLD, size=24)
            return True

        def _do_ability(self, game: Game) -> None:
            pass

    # 24. Ivory (Ghost)
    class IvoryBird(base_bird_cls):
        bird_key = "ivory"
        name = "Phantom"
        classification = "Ghost"
        ability_name = "Phase Shift"
        ability_hint = "Phases straight through armor walls, then explodes inside!"
        strength_hint = "Bypasses Iron & Stone walls"
        base_radius = 19.0
        base_mass = 2.8
        primary_color = (206, 228, 248)
        material_multipliers = {"glass": 1.6, "wood": 1.6, "stone": 1.7, "reinforced": 1.8, "iron": 1.8, "tnt": 1.5}

        def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
            super().__init__(x, y)
            self.phase_timer = 0.0

        def _do_ability(self, game: Game) -> None:
            if self.shape is None or self.body is None:
                return
            px, py = self.get_pos()
            self.phase_timer = 0.55
            self.shape.sensor = True
            vx, vy = self.get_velocity()
            self.body.velocity = (max(640.0, vx * 1.15), vy * 0.5)
            game.particles.spawn_ring(px, py, 80.0, (198, 238, 255), duration=0.26, width=5, fill_alpha=55)
            game.particles.spawn_text(px, py - 34, "PHASE SHIFT!", (212, 242, 255), size=22)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if self.phase_timer > 0.0 and self.alive:
                self.phase_timer -= dt
                if self.phase_timer <= 0.0 and self.shape is not None:
                    self.shape.sensor = False
                    px, py = self.get_pos()
                    game.apply_radial_impulse(px, py, radius=175.0, force=1550.0, damage=165.0, chain_tnt=True)
                    game.particles.spawn_ring(px, py, 175.0, (176, 232, 255), duration=0.34, width=8, fill_alpha=75)
                    game.particles.add_shake(12.0)
                    game.particles.spawn_text(px, py - 34, "HAUNT BLAST!", WHITE, size=23)

        def _visual_state(self) -> dict:
            return {"phasing": self.phase_timer > 0.0, "war_cry": self.launched and not self.has_collided}

    # 25. Indigo (Warp)
    class IndigoBird(base_bird_cls):
        bird_key = "indigo"
        name = "Vex"
        classification = "Warp"
        ability_name = "Blink Strike"
        ability_hint = "Teleports 270px forward past outer shields with dual portal blasts"
        strength_hint = "Skips front fortress shields"
        base_radius = 19.0
        base_mass = 3.0
        primary_color = (88, 62, 198)
        material_multipliers = {"glass": 1.6, "wood": 1.7, "stone": 1.6, "reinforced": 1.6, "iron": 1.5, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            if self.body is None:
                return
            px, py = self.get_pos()
            vx, vy = self.get_velocity()
            spd = max(1.0, math.hypot(vx, vy))
            dx, dy = vx / spd, vy / spd
            nx = max(120.0, min(2300.0, px + dx * 270.0))
            ny = max(80.0, min(GROUND_Y - 32.0, py + dy * 270.0))
            game.particles.spawn_ring(px, py, 72.0, (164, 98, 255), duration=0.28, width=6, fill_alpha=70)
            game.particles.spawn_beam((px, py), (nx, ny), color=(158, 108, 255), width=10, duration=0.25)
            self.body.position = (nx, ny)
            self.body.velocity = (dx * max(920.0, spd * 1.25), dy * max(920.0, spd * 1.25))
            game.apply_radial_impulse(nx, ny, radius=160.0, force=1380.0, damage=145.0, chain_tnt=True)
            game.particles.spawn_ring(nx, ny, 160.0, (124, 242, 255), duration=0.34, width=8, fill_alpha=75)
            game.particles.add_shake(11.0)
            game.particles.spawn_text(nx, ny - 34, "BLINK STRIKE!", (186, 152, 255), size=23)

    # 26. Coral (Harpoon)
    class CoralBird(base_bird_cls):
        bird_key = "coral"
        name = "Hook"
        classification = "Harpoon"
        ability_name = "Anchor Drop"
        ability_hint = "Drops a 14-ton Iron Anchor straight through roofs & vaults forward"
        strength_hint = "Crushes Iron & Stone roofs"
        base_radius = 20.0
        base_mass = 3.4
        primary_color = (242, 102, 86)
        material_multipliers = {"glass": 1.6, "wood": 1.8, "stone": 2.1, "reinforced": 2.2, "iron": 2.2, "tnt": 1.4}

        def _do_ability(self, game: Game) -> None:
            if self.space is None or self.body is None:
                return
            px, py = self.get_pos()
            vx, vy = self.get_velocity()
            anchor = SpecialProjectile(self.space, px, py + 24.0, 0.0, 880.0, kind="anchor")
            game.projectiles.append(anchor)
            self.body.velocity = (max(480.0, vx * 1.25), min(-340.0, vy - 360.0))
            game.particles.spawn_ring(px, py + 14, 72.0, (176, 192, 212), duration=0.24, width=6, fill_alpha=60)
            game.particles.spawn_text(px, py - 34, "ANCHOR DROP!", (255, 164, 146), size=23)

    # 27. Olive (Mortar)
    class OliveBird(base_bird_cls):
        bird_key = "olive"
        name = "Sarge"
        classification = "Mortar"
        ability_name = "Artillery Barrage"
        ability_hint = "Lobs 4 high-arcing mortar shells over tall castle walls"
        strength_hint = "Bombards inner courtyards"
        base_radius = 20.0
        base_mass = 3.6
        primary_color = (112, 132, 58)
        material_multipliers = {"glass": 1.5, "wood": 1.7, "stone": 1.9, "reinforced": 1.9, "iron": 1.6, "tnt": 1.6}

        def _do_ability(self, game: Game) -> None:
            if self.space is None:
                return
            px, py = self.get_pos()
            for i in range(4):
                m = SpecialProjectile(self.space, px + 16, py - 10, 320.0 + i * 115.0, -480.0 - i * 35.0, kind="mortar")
                game.projectiles.append(m)
            game.particles.spawn_ring(px, py, 85.0, (255, 198, 92), duration=0.26, width=6, fill_alpha=60)
            game.particles.add_shake(7.0)
            game.particles.spawn_text(px, py - 34, "ARTILLERY x4!", (206, 224, 132), size=23)

    # 28. Turquoise (Cyclone)
    class TurquoiseBird(base_bird_cls):
        bird_key = "turquoise"
        name = "Zephyr"
        classification = "Cyclone"
        ability_name = "Tornado Funnel"
        ability_hint = "Spawns a sweeping tornado spinning blocks & pigs skyward"
        strength_hint = "Dismantles tall towers"
        base_radius = 19.0
        base_mass = 2.7
        primary_color = (44, 206, 192)
        material_multipliers = {"glass": 1.8, "wood": 1.8, "stone": 1.3, "reinforced": 1.1, "iron": 1.0, "tnt": 1.4}

        def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
            super().__init__(x, y)
            self.cyclone_active = False
            self.cyclone_x = 0.0
            self.cyclone_timer = 0.0

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            self.cyclone_active = True
            self.cyclone_x = px
            self.cyclone_timer = 1.5
            game.particles.spawn_ring(px, py, 120.0, (142, 248, 240), duration=0.32, width=7, fill_alpha=60)
            game.particles.spawn_text(px, py - 34, "CYCLONE!", (152, 252, 244), size=24)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if not self.cyclone_active:
                return
            self.cyclone_timer -= dt
            self.cyclone_x += 340.0 * dt
            affectable = game.get_affectable_pigs((self.cyclone_x, GROUND_Y - 140.0))
            for ent in list(game.blocks) + list(game.pigs):
                if not ent.alive:
                    continue
                if hasattr(ent, "tier") and id(ent) not in affectable:
                    continue
                ex, ey = float(ent.body.position.x), float(ent.body.position.y)
                if abs(ex - self.cyclone_x) < 115.0 and ey > GROUND_Y - 380.0:
                    pull_x = (self.cyclone_x - ex) * 18.0 + math.sin(self.cyclone_timer * 18.0) * 650.0
                    ent.body.apply_force_at_world_point((pull_x * ent.body.mass, -GRAVITY * 2.1 * ent.body.mass), ent.body.position)
                    if hasattr(ent, "tier"):
                        if ent.take_damage(75.0 * dt):
                            game._destroy_pig(ent)
                    else:
                        if ent.take_damage(85.0 * dt):
                            game._destroy_block(ent)
            if self.cyclone_timer <= 0.0:
                self.cyclone_active = False

        def is_settled(self) -> bool:
            return False if self.cyclone_active else super().is_settled()

        def draw(self, surface: pygame.Surface, cam_x: float) -> None:
            super().draw(surface, cam_x)
            if self.cyclone_active:
                tx = int(self.cyclone_x - cam_x)
                # Animated translucent multi-ring cyclone vortex cone with spinning wind bands!
                tw_s = pygame.Surface((220, 390), pygame.SRCALPHA)
                cx_t = 110
                cone_pts = [(cx_t - 96, 18), (cx_t + 96, 18), (cx_t + 18, 376), (cx_t - 18, 376)]
                pygame.draw.polygon(tw_s, (48, 212, 204, 62), cone_pts)
                pygame.draw.polygon(tw_s, (168, 252, 248, 86), [(cx_t - 58, 18), (cx_t + 58, 18), (cx_t + 10, 376), (cx_t - 10, 376)])
                for i in range(10):
                    w = 26 + i * 18
                    y = 368 - i * 37
                    wob = int(math.sin(self.cyclone_timer * 22.0 + i * 0.9) * 14)
                    pygame.draw.ellipse(tw_s, (186, 255, 250, 205), (cx_t - w // 2 + wob, y, w, 18), 3)
                    pygame.draw.ellipse(tw_s, (255, 255, 255, 165), (cx_t - w // 3 + wob, y + 3, max(8, int(w * 0.66)), 10), 1)
                surface.blit(tw_s, (tx - cx_t, int(GROUND_Y - 380)))

    # 29. Maroon (Ram)
    class MaroonBird(base_bird_cls):
        bird_key = "maroon"
        name = "Taurus"
        classification = "Ram"
        ability_name = "Siege Ram"
        ability_hint = "Gains 12-ton mass & rams horizontally straight through walls!"
        strength_hint = "Unstoppable Stone/Iron plow"
        base_radius = 23.0
        base_mass = 5.0
        primary_color = (132, 32, 54)
        material_multipliers = {"glass": 2.2, "wood": 2.4, "stone": 2.6, "reinforced": 2.7, "iron": 2.5, "tnt": 1.6}

        def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
            super().__init__(x, y)
            self.ram_timer = 0.0

        def _do_ability(self, game: Game) -> None:
            if self.body is None:
                return
            px, py = self.get_pos()
            self.ram_timer = 0.85
            self.body.mass = 12.5
            self.body.moment = pymunk.moment_for_circle(12.5, 0.0, self.radius)
            self.body.velocity = (1340.0, 20.0)
            game.particles.spawn_ring(px, py, 95.0, (216, 68, 92), duration=0.25, width=8, fill_alpha=70)
            game.particles.add_shake(10.0)
            game.particles.spawn_text(px, py - 36, "SIEGE RAM!", (255, 132, 148), size=24)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if self.ram_timer > 0.0 and self.alive and self.body is not None:
                self.ram_timer -= dt
                self.body.apply_force_at_world_point((2400.0 * self.body.mass, -GRAVITY * self.body.mass), self.body.position)

    # 30. Mint (Prism)
    class MintBird(base_bird_cls):
        bird_key = "mint"
        name = "Iris"
        classification = "Prism"
        ability_name = "Prism Refract"
        ability_hint = "Fires 3 diverging rainbow laser beams slicing across stories"
        strength_hint = "Multi-story beam sweep"
        base_radius = 19.0
        base_mass = 2.7
        primary_color = (92, 232, 176)
        material_multipliers = {"glass": 2.2, "wood": 1.9, "stone": 1.7, "reinforced": 1.6, "iron": 1.5, "tnt": 1.8}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            vx, vy = self.get_velocity()
            base_ang = math.atan2(vy, vx) if math.hypot(vx, vy) > 15 else 0.0
            colors = [(255, 86, 138), (92, 252, 188), (92, 198, 255)]
            for deg, col in zip((-22.0, 0.0, 22.0), colors):
                ang = base_ang + math.radians(deg)
                dx, dy = math.cos(ang), math.sin(ang)
                beam_len = 560.0
                affectable = game.get_affectable_pigs((px, py))
                game.particles.spawn_beam((px, py), (px + dx * beam_len, py + dy * beam_len), color=col, width=12, duration=0.38)
                for blk in list(game.blocks):
                    if not blk.alive:
                        continue
                    bx, by = float(blk.body.position.x), float(blk.body.position.y)
                    proj = (bx - px) * dx + (by - py) * dy
                    if 0.0 <= proj <= beam_len and math.hypot(bx - (px + dx * proj), by - (py + dy * proj)) <= max(blk.width, blk.height) * 0.5 + 18:
                        if blk.take_damage(155.0):
                            game._destroy_block(blk)
                for pig in list(game.pigs):
                    if not pig.alive or id(pig) not in affectable:
                        continue
                    bx, by = float(pig.body.position.x), float(pig.body.position.y)
                    proj = (bx - px) * dx + (by - py) * dy
                    if 0.0 <= proj <= beam_len and math.hypot(bx - (px + dx * proj), by - (py + dy * proj)) <= pig.radius + 22:
                        if pig.take_damage(145.0):
                            game._destroy_pig(pig)
            game.particles.add_shake(11.0)
            game.particles.spawn_text(px, py - 36, "PRISM x3!", (148, 255, 212), size=24)

    # 31. Ochre (Quicksand)
    class OchreBird(base_bird_cls):
        bird_key = "ochre"
        name = "Ramses"
        classification = "Quake"
        ability_name = "Foundation Collapse"
        ability_hint = "Shatters ground-floor castle foundations directly underneath"
        strength_hint = "Topples tall castles from below"
        base_radius = 20.0
        base_mass = 3.4
        primary_color = (212, 164, 68)
        material_multipliers = {"glass": 1.6, "wood": 1.8, "stone": 2.2, "reinforced": 2.4, "iron": 2.0, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            gx, gy = px + 60.0, GROUND_Y - 25.0
            game.apply_radial_impulse(gx, gy, radius=235.0, force=1950.0, damage=220.0, chain_tnt=True)
            game.particles.spawn_ring(gx, gy, 235.0, (238, 192, 92), duration=0.42, width=10, fill_alpha=75)
            game.particles.spawn_beam((px, py), (gx, gy), color=(238, 192, 92), width=10, duration=0.24)
            game.particles.add_shake(18.0)
            game.particles.spawn_text(gx, gy - 65, "FOUNDATION CRUSH!", (255, 218, 118), size=25)

    # 32. Plum (GravityFlip)
    class PlumBird(base_bird_cls):
        bird_key = "plum"
        name = "Cosmo"
        classification = "AntiGrav"
        ability_name = "Reverse Gravity"
        ability_hint = "Flips gravity upside-down in a 250px zone, launching towers skyward!"
        strength_hint = "Flings heavy Stone & Iron into orbit"
        base_radius = 20.0
        base_mass = 3.0
        primary_color = (136, 52, 128)
        material_multipliers = {"glass": 1.5, "wood": 1.5, "stone": 1.6, "reinforced": 1.6, "iron": 1.6, "tnt": 1.4}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            r_sq = 255.0 * 255.0
            count = 0
            affectable = game.get_affectable_pigs((px, py))
            for ent in list(game.blocks) + list(game.pigs):
                if ent.alive:
                    if hasattr(ent, "tier") and id(ent) not in affectable:
                        continue
                    dx, dy = float(ent.body.position.x) - px, float(ent.body.position.y) - py
                    if dx * dx + dy * dy <= r_sq:
                        ent.apply_anti_gravity(1.45)
                        ent.body.apply_impulse_at_world_point((random.uniform(-140, 140), -360.0 * ent.body.mass), ent.body.position)
                        count += 1
            game.particles.spawn_ring(px, py, 255.0, (218, 112, 236), duration=0.42, width=9, fill_alpha=70)
            game.particles.add_shake(10.0)
            game.particles.spawn_text(px, py - 36, f"ANTI-GRAVITY! ({count})", (238, 146, 255), size=23)

    # 33. Steel (Anvil)
    class SteelBird(base_bird_cls):
        bird_key = "steel"
        name = "Vulcan"
        classification = "Anvil"
        ability_name = "20-Ton Anvil"
        ability_hint = "Stops mid-air & plummets straight down with colossal 20-ton crush"
        strength_hint = "Obliterates Iron & Reinforced roofs"
        base_radius = 22.0
        base_mass = 5.5
        primary_color = (144, 156, 174)
        material_multipliers = {"glass": 2.4, "wood": 2.6, "stone": 3.0, "reinforced": 3.2, "iron": 3.2, "tnt": 1.8}

        def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
            super().__init__(x, y)
            self.anviling = False

        def _do_ability(self, game: Game) -> None:
            if self.body is None:
                return
            px, py = self.get_pos()
            self.anviling = True
            self.body.mass = 18.0
            self.body.moment = pymunk.moment_for_circle(18.0, 0.0, self.radius)
            self.body.velocity = (0.0, 1560.0)
            game.particles.spawn_ring(px, py, 78.0, (214, 224, 238), duration=0.25, width=7, fill_alpha=70)
            game.particles.spawn_text(px, py - 36, "20-TON ANVIL!", WHITE, size=24)

        def on_collision(self, game: Game, other: object, impulse: float) -> None:
            was = self.anviling
            super().on_collision(game, other, impulse)
            if was:
                self.anviling = False
                px, py = self.get_pos()
                game.apply_radial_impulse(px, py, radius=175.0, force=1850.0, damage=225.0, chain_tnt=True)
                game.particles.spawn_ring(px, py, 175.0, (206, 218, 234), duration=0.35, width=10, fill_alpha=80)
                game.particles.add_shake(18.0)

    # 34. Ruby (Shatter)
    class RubyBird(base_bird_cls):
        bird_key = "ruby"
        name = "Ruby"
        classification = "Shatter"
        ability_name = "Crystal Nova"
        ability_hint = "Detonates outward into 8 high-velocity piercing ruby shards"
        strength_hint = "360-degree crystal shrapnel"
        base_radius = 19.0
        base_mass = 2.9
        primary_color = (214, 26, 72)
        material_multipliers = {"glass": 2.6, "wood": 2.0, "stone": 1.6, "reinforced": 1.4, "iron": 1.2, "tnt": 1.6}

        def _do_ability(self, game: Game) -> None:
            if self.space is None:
                return
            px, py = self.get_pos()
            for i in range(8):
                ang = i * math.tau / 8.0
                s = SpecialProjectile(self.space, px + math.cos(ang) * 18, py + math.sin(ang) * 18, math.cos(ang) * 1120.0, math.sin(ang) * 1120.0, kind="ruby")
                game.projectiles.append(s)
            game.particles.spawn_ring(px, py, 110.0, (255, 72, 118), duration=0.30, width=7, fill_alpha=70)
            game.particles.add_shake(9.0)
            game.particles.spawn_text(px, py - 34, "CRYSTAL NOVA!", (255, 126, 158), size=23)

    # 35. Sapphire (Frostbeam)
    class SapphireBird(base_bird_cls):
        bird_key = "sapphire"
        name = "Boreas"
        classification = "Frostbeam"
        ability_name = "Glacier Ray"
        ability_hint = "Fires a piercing cryo ray turning ALL armor along it into brittle Glass!"
        strength_hint = "Freezes Iron & Reinforced walls"
        base_radius = 19.0
        base_mass = 2.9
        primary_color = (34, 96, 218)
        material_multipliers = {"glass": 2.6, "wood": 1.5, "stone": 1.4, "reinforced": 1.4, "iron": 1.4, "tnt": 1.4}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            vx, vy = self.get_velocity()
            spd = max(1.0, math.hypot(vx, vy))
            dx, dy = vx / spd, vy / spd
            beam_len = 620.0
            game.particles.spawn_beam((px, py), (px + dx * beam_len, py + dy * beam_len), color=(112, 224, 255), width=20, duration=0.40)
            froze = 0
            affectable = game.get_affectable_pigs((px, py))
            for blk in list(game.blocks):
                if not blk.alive:
                    continue
                bx, by = float(blk.body.position.x), float(blk.body.position.y)
                proj = (bx - px) * dx + (by - py) * dy
                if 0.0 <= proj <= beam_len and math.hypot(bx - (px + dx * proj), by - (py + dy * proj)) <= max(blk.width, blk.height) * 0.52 + 28:
                    if blk.convert_to_glass():
                        froze += 1
                    if blk.take_damage(85.0):
                        game._destroy_block(blk)
            for pig in list(game.pigs):
                if not pig.alive or id(pig) not in affectable:
                    continue
                bx, by = float(pig.body.position.x), float(pig.body.position.y)
                proj = (bx - px) * dx + (by - py) * dy
                if 0.0 <= proj <= beam_len and math.hypot(bx - (px + dx * proj), by - (py + dy * proj)) <= pig.radius + 30:
                    pig.apply_frost(3.0)
                    if pig.take_damage(95.0):
                        game._destroy_pig(pig)
            game.particles.add_shake(9.0)
            game.particles.spawn_text(px, py - 34, f"GLACIER RAY! ({froze})", (152, 238, 255), size=23)

    # 36. Emerald (Vine)
    class EmeraldBird(base_bird_cls):
        bird_key = "emerald"
        name = "Thorn"
        classification = "Vine"
        ability_name = "Bramble Slam"
        ability_hint = "Lashes nearby elevated blocks & pigs sharply DOWNWARD to crush floors"
        strength_hint = "Smashes upper stories downward"
        base_radius = 19.0
        base_mass = 3.0
        primary_color = (26, 156, 68)
        material_multipliers = {"glass": 1.6, "wood": 2.0, "stone": 1.7, "reinforced": 1.6, "iron": 1.4, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            r_sq = 270.0 * 270.0
            affectable = game.get_affectable_pigs((px, py))
            for ent in list(game.blocks) + list(game.pigs):
                if not ent.alive:
                    continue
                if hasattr(ent, "tier") and id(ent) not in affectable:
                    continue
                ex, ey = float(ent.body.position.x), float(ent.body.position.y)
                if (ex - px) ** 2 + (ey - py) ** 2 <= r_sq:
                    game.particles.spawn_lightning((px, py), (ex, ey), color=(72, 224, 108), duration=0.28)
                    ent.body.apply_impulse_at_world_point((0.0, 1450.0 * ent.body.mass * 0.45), ent.body.position)
                    if hasattr(ent, "tier"):
                        if ent.take_damage(105.0):
                            game._destroy_pig(ent)
                    else:
                        if ent.take_damage(115.0):
                            game._destroy_block(ent)
            game.particles.spawn_ring(px, py, 240.0, (72, 224, 108), duration=0.34, width=8, fill_alpha=60)
            game.particles.add_shake(11.0)
            game.particles.spawn_text(px, py - 34, "BRAMBLE SLAM!", (118, 246, 142), size=23)

    # 37. Topaz (Spark)
    class TopazBird(base_bird_cls):
        bird_key = "topaz"
        name = "Spark"
        classification = "EMP"
        ability_name = "EMP Detonator"
        ability_hint = "Massive EMP blast instantly detonating ALL TNT & frying armored Pigs!"
        strength_hint = "Instant TNT & Armor killer"
        base_radius = 19.0
        base_mass = 2.9
        primary_color = (246, 178, 26)
        material_multipliers = {"glass": 1.5, "wood": 1.5, "stone": 1.8, "reinforced": 2.0, "iron": 2.8, "tnt": 3.0}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            r_sq = 320.0 * 320.0
            affectable = game.get_affectable_pigs((px, py))
            for blk in list(game.blocks):
                if not blk.alive:
                    continue
                bx, by = float(blk.body.position.x), float(blk.body.position.y)
                if (bx - px) ** 2 + (by - py) ** 2 <= r_sq:
                    if blk.material == "tnt":
                        game.particles.spawn_lightning((px, py), (bx, by), color=GOLD, duration=0.32)
                        game._destroy_block(blk)
                    elif blk.material == "iron":
                        if blk.take_damage(240.0):
                            game._destroy_block(blk)
            for pig in list(game.pigs):
                if not pig.alive or id(pig) not in affectable:
                    continue
                bx, by = float(pig.body.position.x), float(pig.body.position.y)
                if (bx - px) ** 2 + (by - py) ** 2 <= r_sq:
                    dmg = 210.0 if pig.tier in ("helmet", "knight") else 115.0
                    game.particles.spawn_lightning((px, py), (bx, by), color=GOLD, duration=0.32)
                    if pig.take_damage(dmg):
                        game._destroy_pig(pig)
            game.particles.spawn_ring(px, py, 320.0, GOLD, duration=0.40, width=10, fill_alpha=70)
            game.particles.add_shake(14.0)
            game.particles.spawn_text(px, py - 36, "EMP BURST!", GOLD, size=25)

    # 38. Bronze (Cannon)
    class BronzeBird(base_bird_cls):
        bird_key = "bronze"
        name = "Drake"
        classification = "Cannon"
        ability_name = "Broadside Salvo"
        ability_hint = "Fires 3 heavy iron cannonballs straight ahead to smash Iron & Stone"
        strength_hint = "Heavy armor siege battery"
        base_radius = 21.0
        base_mass = 4.4
        primary_color = (176, 114, 56)
        material_multipliers = {"glass": 1.8, "wood": 2.0, "stone": 2.5, "reinforced": 2.6, "iron": 2.6, "tnt": 1.6}

        def _do_ability(self, game: Game) -> None:
            if self.space is None or self.body is None:
                return
            px, py = self.get_pos()
            vx, vy = self.get_velocity()
            ang0 = math.atan2(vy, vx) if math.hypot(vx, vy) > 15 else 0.0
            for deg in (-9.0, 0.0, 9.0):
                ang = ang0 + math.radians(deg)
                c = SpecialProjectile(self.space, px + math.cos(ang) * 24, py + math.sin(ang) * 24, math.cos(ang) * 1280.0, math.sin(ang) * 1280.0, kind="cannon")
                game.projectiles.append(c)
            self.body.velocity = (vx - math.cos(ang0) * 320.0, vy - 180.0)
            game.particles.spawn_ring(px, py, 95.0, (255, 198, 92), duration=0.28, width=7, fill_alpha=70)
            game.particles.add_shake(12.0)
            game.particles.spawn_text(px, py - 36, "BROADSIDE x3!", (246, 198, 128), size=24)

    # 39. Pearl (Clone)
    class PearlBird(base_bird_cls):
        bird_key = "pearl"
        name = "Mirage"
        classification = "Swarm"
        ability_name = "Mirror Swarm"
        ability_hint = "Splits into 5 agile glowing birds in a wide 5-way barrage!"
        strength_hint = "Blankets entire tall castles"
        base_radius = 16.0
        base_mass = 2.0
        primary_color = (224, 218, 244)
        material_multipliers = {"glass": 2.5, "wood": 1.8, "stone": 1.1, "reinforced": 1.0, "iron": 0.9, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            if self.body is None or self.space is None:
                return
            px, py = self.get_pos()
            vx, vy = self.get_velocity()
            spd = max(560.0, math.hypot(vx, vy) * 1.1)
            base_ang = math.atan2(vy, vx)
            grp = 9005
            if self.shape is not None:
                self.shape.filter = pymunk.ShapeFilter(group=grp)
            self.body.velocity = (math.cos(base_ang) * spd, math.sin(base_ang) * spd)
            for deg in (-22.0, -11.0, 11.0, 22.0):
                ang = base_ang + math.radians(deg)
                cl = PearlBird(px, py)
                cl.radius = 13.5
                cl.mass = 1.65
                cl.ability_used = True
                cl.is_clone = True
                cl.launch(self.space, (px + math.cos(ang) * 16, py + math.sin(ang) * 16), (math.cos(ang) * spd, math.sin(ang) * spd), collision_group=grp)
                game.active_birds.append(cl)
            game.particles.spawn_ring(px, py, 95.0, WHITE, duration=0.26, width=6, fill_alpha=65)
            game.particles.spawn_text(px, py - 34, "SWARM x5!", WHITE, size=23)

    # 40. Charcoal (Napalm)
    class CharcoalBird(base_bird_cls):
        bird_key = "charcoal"
        name = "Pyro"
        classification = "Napalm"
        ability_name = "Firestorm"
        ability_hint = "Drops a rolling carpet of 5 firebombs across castle roofs"
        strength_hint = "Carpet-bombs multi-wing forts"
        base_radius = 20.0
        base_mass = 3.5
        primary_color = (74, 68, 78)
        material_multipliers = {"glass": 1.7, "wood": 2.5, "stone": 1.8, "reinforced": 1.7, "iron": 1.5, "tnt": 2.0}

        def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
            super().__init__(x, y)
            self.bombs_left = 0
            self._drop_cd = 0.0

        def _do_ability(self, game: Game) -> None:
            if self.body is None:
                return
            px, py = self.get_pos()
            self.bombs_left = 5
            self._drop_cd = 0.0
            self.body.velocity = (max(680.0, self.body.velocity.x), min(-80.0, self.body.velocity.y))
            game.particles.spawn_text(px, py - 34, "FIRESTORM!", (255, 148, 46), size=24)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if self.bombs_left > 0 and self.alive and self.space is not None:
                self._drop_cd -= dt
                if self._drop_cd <= 0.0:
                    self._drop_cd = 0.11
                    self.bombs_left -= 1
                    px, py = self.get_pos()
                    game.projectiles.append(SpecialProjectile(self.space, px, py + 22, 60.0, 560.0, kind="napalm"))

    # 41. Lavender (Telekinesis)
    class LavenderBird(base_bird_cls):
        bird_key = "lavender"
        name = "Esper"
        classification = "Psychic"
        ability_name = "Psychic Fling"
        ability_hint = "Hurls the nearest 6 castle blocks & pigs violently rightward!"
        strength_hint = "Turns front blocks into weapons"
        base_radius = 19.0
        base_mass = 2.8
        primary_color = (174, 132, 236)
        material_multipliers = {"glass": 1.6, "wood": 1.6, "stone": 1.7, "reinforced": 1.7, "iron": 1.6, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            near: list[tuple[float, object]] = []
            affectable = game.get_affectable_pigs((px, py))
            for ent in list(game.blocks) + list(game.pigs):
                if ent.alive:
                    if hasattr(ent, "tier") and id(ent) not in affectable:
                        continue
                    d = math.hypot(float(ent.body.position.x) - px, float(ent.body.position.y) - py)
                    if d <= 265.0:
                        near.append((d, ent))
            near.sort(key=lambda x: x[0])
            for _, ent in near[:6]:
                ex, ey = float(ent.body.position.x), float(ent.body.position.y)
                game.particles.spawn_beam((px, py), (ex, ey), color=(216, 158, 255), width=8, duration=0.25)
                ent.body.apply_impulse_at_world_point((1450.0 * ent.body.mass * 0.45, -360.0 * ent.body.mass * 0.45), ent.body.position)
                if hasattr(ent, "tier"):
                    if ent.take_damage(85.0):
                        game._destroy_pig(ent)
                else:
                    if ent.take_damage(95.0):
                        game._destroy_block(ent)
            game.particles.spawn_ring(px, py, 240.0, (216, 158, 255), duration=0.34, width=7, fill_alpha=60)
            game.particles.add_shake(10.0)
            game.particles.spawn_text(px, py - 34, "PSYCHIC FLING!", (232, 186, 255), size=23)

    # 42. Saffron (Sonic)
    class SaffronBird(base_bird_cls):
        bird_key = "saffron"
        name = "Echo"
        classification = "Sonic"
        ability_name = "Triple Sonic"
        ability_hint = "Emits 3 rapid wide shockwaves shattering ALL Glass in 320px!"
        strength_hint = "Total Glass annihilation & rattle"
        base_radius = 19.0
        base_mass = 2.9
        primary_color = (248, 196, 44)
        material_multipliers = {"glass": 3.0, "wood": 1.6, "stone": 1.3, "reinforced": 1.1, "iron": 1.0, "tnt": 1.6}

        def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
            super().__init__(x, y)
            self.pulses_left = 0
            self._pulse_cd = 0.0

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            self.pulses_left = 3
            self._pulse_cd = 0.0
            game.particles.spawn_text(px, py - 34, "HYPER SONIC!", GOLD, size=24)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if self.pulses_left > 0 and self.alive:
                self._pulse_cd -= dt
                if self._pulse_cd <= 0.0:
                    self._pulse_cd = 0.22
                    self.pulses_left -= 1
                    px, py = self.get_pos()
                    game.apply_radial_impulse(px, py, radius=310.0, force=980.0, damage=72.0, chain_tnt=True)
                    # Instant shatter on fragile glass within sonic dome!
                    for blk in list(game.blocks):
                        if blk.alive and blk.material == "glass":
                            if math.hypot(float(blk.body.position.x) - px, float(blk.body.position.y) - py) <= 320.0:
                                game._destroy_block(blk)
                    game.particles.spawn_ring(px, py, 310.0, (255, 226, 98), duration=0.30, width=7, fill_alpha=55)
                    game.particles.add_shake(8.0)

    # 43. Rose (Charm)
    class RoseBird(base_bird_cls):
        bird_key = "rose"
        name = "Cupid"
        classification = "Charm"
        ability_name = "Pig Cluster"
        ability_hint = "Draws nearby Pigs together & blasts them with a dazzling shockwave!"
        strength_hint = "Anti-Pig specialist"
        base_radius = 18.0
        base_mass = 2.4
        primary_color = (232, 74, 122)
        material_multipliers = {"glass": 1.6, "wood": 1.4, "stone": 1.1, "reinforced": 1.0, "iron": 1.0, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            r_sq = 320.0 * 320.0
            affectable = game.get_affectable_pigs((px, py))
            for pig in list(game.pigs):
                if not pig.alive or id(pig) not in affectable:
                    continue
                bx, by = float(pig.body.position.x), float(pig.body.position.y)
                if (bx - px) ** 2 + (by - py) ** 2 <= r_sq:
                    game.particles.spawn_beam((px, py), (bx, by), color=(255, 132, 182), width=7, duration=0.28)
                    pig.body.apply_impulse_at_world_point(((px - bx) * 3.5, (py - by) * 3.5 - 320.0), pig.body.position)
                    if pig.take_damage(165.0):
                        game._destroy_pig(pig)
            game.particles.spawn_ring(px, py, 280.0, (255, 126, 178), duration=0.38, width=9, fill_alpha=70)
            game.particles.add_shake(10.0)
            game.particles.spawn_text(px, py - 34, "CHARM BLAST!", (255, 152, 198), size=24)

    # 44. Slate (Wrecking)
    class SlateBird(base_bird_cls):
        bird_key = "slate"
        name = "Crusher"
        classification = "Wrecking"
        ability_name = "Wrecking Swing"
        ability_hint = "Whips into a 11-ton downward-forward wrecking-ball arc!"
        strength_hint = "Sweeps entire castle floors"
        base_radius = 23.0
        base_mass = 5.2
        primary_color = (78, 88, 104)
        material_multipliers = {"glass": 2.3, "wood": 2.5, "stone": 2.7, "reinforced": 2.8, "iron": 2.6, "tnt": 1.6}

        def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
            super().__init__(x, y)
            self.swing_timer = 0.0

        def _do_ability(self, game: Game) -> None:
            if self.body is None:
                return
            px, py = self.get_pos()
            self.swing_timer = 0.72
            self.body.mass = 11.5
            self.body.moment = pymunk.moment_for_circle(11.5, 0.0, self.radius)
            self.body.velocity = (820.0, 740.0)
            game.particles.spawn_ring(px, py, 95.0, (168, 182, 202), duration=0.28, width=8, fill_alpha=65)
            game.particles.add_shake(12.0)
            game.particles.spawn_text(px, py - 36, "WRECKING BALL!", (206, 218, 234), size=24)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if self.swing_timer > 0.0 and self.alive and self.body is not None:
                self.swing_timer -= dt
                # Curving pendulum sweep: dives then sweeps powerfully rightward!
                t = 1.0 - self.swing_timer / 0.72
                ang = math.radians(52.0 - t * 68.0)
                self.body.apply_force_at_world_point((math.cos(ang) * 2600.0 * self.body.mass, math.sin(ang) * 1800.0 * self.body.mass), self.body.position)

    # 45. Copper (Sawblade)
    class CopperBird(base_bird_cls):
        bird_key = "copper"
        name = "Ripper"
        classification = "Sawblade"
        ability_name = "Buzzsaw Slice"
        ability_hint = "Revs into a high-speed horizontal buzzsaw slicing through beams!"
        strength_hint = "Cuts Wood, Glass & Iron beams"
        base_radius = 20.0
        base_mass = 4.2
        primary_color = (204, 104, 58)
        material_multipliers = {"glass": 2.4, "wood": 2.8, "stone": 2.1, "reinforced": 2.2, "iron": 2.5, "tnt": 1.6}

        def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
            super().__init__(x, y)
            self.saw_timer = 0.0

        def _do_ability(self, game: Game) -> None:
            if self.body is None:
                return
            px, py = self.get_pos()
            self.saw_timer = 0.85
            self.body.velocity = (1120.0, 0.0)
            game.particles.spawn_ring(px, py, 85.0, (244, 156, 98), duration=0.26, width=6, fill_alpha=65)
            game.particles.spawn_text(px, py - 34, "BUZZSAW!", (255, 182, 118), size=24)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if self.saw_timer > 0.0 and self.alive and self.body is not None:
                self.saw_timer -= dt
                self.body.velocity = (1080.0, 0.0)
                px, py = self.get_pos()
                affectable = game.get_affectable_pigs((px, py))
                for blk in list(game.blocks):
                    if blk.alive and math.hypot(float(blk.body.position.x) - px, float(blk.body.position.y) - py) <= max(blk.width, blk.height) * 0.55 + 32:
                        if blk.take_damage(620.0 * dt):
                            game._destroy_block(blk)
                for pig in list(game.pigs):
                    if pig.alive and id(pig) in affectable and math.hypot(float(pig.body.position.x) - px, float(pig.body.position.y) - py) <= pig.radius + 32:
                        if pig.take_damage(480.0 * dt):
                            game._destroy_pig(pig)

        def is_settled(self) -> bool:
            return False if (self.alive and self.saw_timer > 0.0) else super().is_settled()

        def _visual_state(self) -> dict:
            return {"saw_spin": self.flight_time * (28.0 if self.saw_timer > 0 else 4.0), "war_cry": self.saw_timer > 0}

    # 46. Neon (Plasma)
    class NeonBird(base_bird_cls):
        bird_key = "neon"
        name = "Pulse"
        classification = "Plasma"
        ability_name = "Plasma Orb"
        ability_hint = "Launches a glowing Plasma Orb that zaps nearby armor then explodes"
        strength_hint = "Melts Iron & crowds in transit"
        base_radius = 19.0
        base_mass = 2.8
        primary_color = (34, 224, 174)
        material_multipliers = {"glass": 1.8, "wood": 1.8, "stone": 2.0, "reinforced": 2.2, "iron": 2.5, "tnt": 1.7}

        def _do_ability(self, game: Game) -> None:
            if self.space is None:
                return
            px, py = self.get_pos()
            vx, vy = self.get_velocity()
            ang = math.atan2(vy, vx) if math.hypot(vx, vy) > 15 else 0.0
            orb = SpecialProjectile(self.space, px + math.cos(ang) * 24, py + math.sin(ang) * 24, math.cos(ang) * 620.0, math.sin(ang) * 620.0, kind="plasma")
            game.projectiles.append(orb)
            game.particles.spawn_ring(px, py, 95.0, (72, 255, 224), duration=0.28, width=7, fill_alpha=70)
            game.particles.spawn_text(px, py - 34, "PLASMA ORB!", (118, 255, 232), size=24)

    # 47. Frost (Blizzard)
    class FrostBird(base_bird_cls):
        bird_key = "frost"
        name = "Rime"
        classification = "Blizzard"
        ability_name = "Hailstorm"
        ability_hint = "Summons 7 razor icicles raining down from the sky across a wide zone!"
        strength_hint = "Wide overhead icicle bombardment"
        base_radius = 19.0
        base_mass = 2.8
        primary_color = (162, 226, 255)
        material_multipliers = {"glass": 2.5, "wood": 1.8, "stone": 1.5, "reinforced": 1.4, "iron": 1.2, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            if self.space is None:
                return
            px, py = self.get_pos()
            center_x = px + 140.0
            for i in range(7):
                hx = center_x - 165.0 + i * 55.0
                hy = max(30.0, py - 240.0 - (i % 3) * 45.0)
                game.projectiles.append(SpecialProjectile(self.space, hx, hy, 95.0, 920.0, kind="hail"))
            game.particles.spawn_ring(px, py, 120.0, (176, 238, 255), duration=0.34, width=7, fill_alpha=65)
            game.particles.spawn_text(px, py - 34, "HAILSTORM x7!", (196, 244, 255), size=24)

    # 48. Magma (Eruption)
    class MagmaBird(base_bird_cls):
        bird_key = "magma"
        name = "Caldera"
        classification = "Eruption"
        ability_name = "Volcano Erupt"
        ability_hint = "Triggers 3 rising magma geyser blasts erupting from beneath castles!"
        strength_hint = "Destroys foundations & Iron bases"
        base_radius = 22.0
        base_mass = 4.8
        primary_color = (224, 68, 24)
        material_multipliers = {"glass": 2.0, "wood": 2.5, "stone": 2.5, "reinforced": 2.6, "iron": 2.6, "tnt": 2.0}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            for dx in (-110.0, 30.0, 170.0):
                gx = max(350.0, min(2300.0, px + dx))
                game.trigger_explosion(gx, GROUND_Y - 22.0, radius=165.0, force=1750.0, damage=210.0, shake=16.0, label="")
                game.particles.spawn_beam((gx, GROUND_Y), (gx, GROUND_Y - 220.0), color=(255, 118, 28), width=18, duration=0.40)
            game.particles.spawn_text(px + 30, py - 40, "VOLCANO ERUPT!", (255, 152, 58), size=26)

    # 49. Shadow (Reaper)
    class ShadowBird(base_bird_cls):
        bird_key = "shadow"
        name = "Nyx"
        classification = "Reaper"
        ability_name = "Shadow Cleave"
        ability_hint = "Teleports directly above the highest Pig & slams down!"
        strength_hint = "Assassinates Kings & Emperors"
        base_radius = 20.0
        base_mass = 4.2
        primary_color = (56, 48, 76)
        material_multipliers = {"glass": 2.0, "wood": 2.2, "stone": 2.2, "reinforced": 2.4, "iron": 2.2, "tnt": 1.6}

        def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
            super().__init__(x, y)
            self.cleaving = False

        def _do_ability(self, game: Game) -> None:
            if self.body is None:
                return
            px, py = self.get_pos()
            target_x, target_y = px + 220.0, max(90.0, py - 60.0)
            # Lock onto highest-value exposed Pig (or above the castle roof over an enclosed Pig!)
            exposed_pigs = [p for p in game.pigs if p.alive and not game.is_pig_inside_wall(p)]
            alive_pigs = exposed_pigs if exposed_pigs else [p for p in game.pigs if p.alive]
            if alive_pigs:
                prio = {"emperor": 4, "king": 3, "knight": 2, "helmet": 1, "minion": 0}
                best = max(alive_pigs, key=lambda p: (prio.get(p.tier, 0), -float(p.body.position.y)))
                target_x = float(best.body.position.x)
                target_y = max(65.0, float(best.body.position.y) - 140.0)
                # Never teleport inside an intact castle wall — stay above the topmost roof!
                roof_blocks = [b for b in game.blocks if b.alive and abs(float(b.body.position.x) - target_x) <= b.width * 0.5 + 18.0 and float(b.body.position.y) < float(best.body.position.y)]
                if roof_blocks:
                    highest_y = min(float(b.body.position.y) - b.height * 0.5 for b in roof_blocks)
                    target_y = min(target_y, max(52.0, highest_y - 68.0))
            game.particles.spawn_ring(px, py, 75.0, (148, 36, 178), duration=0.28, width=6, fill_alpha=75)
            self.body.position = (target_x, target_y)
            self.body.mass = 9.0
            self.body.moment = pymunk.moment_for_circle(9.0, 0.0, self.radius)
            self.body.velocity = (0.0, 1480.0)
            self.cleaving = True
            game.particles.spawn_ring(target_x, target_y, 85.0, (236, 42, 68), duration=0.30, width=7, fill_alpha=75)
            game.particles.spawn_text(target_x, target_y - 34, "SHADOW CLEAVE!", (255, 96, 118), size=24)

        def on_collision(self, game: Game, other: object, impulse: float) -> None:
            was = self.cleaving
            super().on_collision(game, other, impulse)
            if was:
                self.cleaving = False
                px, py = self.get_pos()
                game.apply_radial_impulse(px, py, radius=165.0, force=1650.0, damage=220.0, chain_tnt=True)
                game.particles.spawn_ring(px, py, 165.0, (218, 46, 92), duration=0.34, width=9, fill_alpha=80)
                game.particles.add_shake(15.0)

    # 50. Aether (Nova)
    class AetherBird(base_bird_cls):
        bird_key = "aether"
        name = "Aether"
        classification = "Nova"
        ability_name = "Celestial Supernova"
        ability_hint = "Cataclysmic 320px golden Supernova blasting ALL armor & pigs!"
        strength_hint = "Ultimate Legendary Destroyer"
        base_radius = 23.0
        base_mass = 5.5
        primary_color = (255, 224, 108)
        material_multipliers = {"glass": 3.0, "wood": 3.0, "stone": 3.0, "reinforced": 3.2, "iron": 3.2, "tnt": 2.5}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            game.trigger_explosion(px, py, radius=320.0, force=2650.0, damage=340.0, shake=26.0, label="SUPERNOVA!")
            game.particles.spawn_ring(px, py, 340.0, WHITE, duration=0.46, width=12, fill_alpha=95)
            game.particles.spawn_ring(px, py, 240.0, GOLD, duration=0.36, width=10, fill_alpha=90)
            for ang_deg in range(0, 360, 45):
                ang = math.radians(ang_deg)
                game.particles.spawn_beam((px, py), (px + math.cos(ang) * 280, py + math.sin(ang) * 280), color=GOLD, width=10, duration=0.36)

    classes = [
        AzureBird, AmberBird, JadeBird, CobaltBird, ScarletBird, IvoryBird, IndigoBird, CoralBird,
        OliveBird, TurquoiseBird, MaroonBird, MintBird, OchreBird, PlumBird, SteelBird, RubyBird,
        SapphireBird, EmeraldBird, TopazBird, BronzeBird, PearlBird, CharcoalBird, LavenderBird,
        SaffronBird, RoseBird, SlateBird, CopperBird, NeonBird, FrostBird, MagmaBird, ShadowBird,
        AetherBird,
    ]
    return {cls.bird_key: cls for cls in classes}
