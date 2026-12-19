"""32 additional playable Bird subclasses (Birds 19–50) expanding the roster to 50 classes."""

from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

import pygame
import pymunk

from constants import GOLD, GRAVITY, GROUND_Y, WHITE
from cosmic_skills import CosmicSignatureFX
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
                    ent.body.apply_impulse_at_world_point((740.0 * dt * 28.0, -240.0 * dt * 28.0), ent.body.position)
                    dmg = 185.0 * self.get_tier_damage_mult() * dt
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
            for i in range(7):
                ang = math.radians(-54 + i * 18)
                spd = 430.0 + (i % 2) * 145.0
                p = SpecialProjectile(self.space, px + math.cos(ang) * 16, py + math.sin(ang) * 16, vx * 0.45 + math.cos(ang) * spd, vy * 0.3 + math.sin(ang) * spd - 125, kind="cluster")
                game.projectiles.append(p)
            game.tier_skills.append(CosmicSignatureFX("amber", px, py, duration=0.68, color=(255, 168, 52)))
            game.particles.spawn_ring(px, py, 108.0, (255, 168, 52), duration=0.30, width=7, fill_alpha=68)
            game.particles.spawn_text(px, py - 34, "CLUSTER BOMBARD x7!", (255, 198, 76), size=23)

    # 21. Jade (Ninja)
    class JadeBird(base_bird_cls):
        bird_key = "jade"
        name = "Kage"
        classification = "Ninja"
        ability_name = "Shuriken Fan"
        ability_hint = "Throws 7 razor-sharp spinning jade shurikens with wind crescents!"
        strength_hint = "Slices Glass, Wood & Pigs"
        base_radius = 18.0
        base_mass = 2.4
        primary_color = (34, 158, 108)
        material_multipliers = {"glass": 2.4, "wood": 2.2, "stone": 1.2, "reinforced": 1.1, "iron": 1.0, "tnt": 1.6}

        def _do_ability(self, game: Game) -> None:
            if self.space is None or self.body is None:
                return
            px, py = self.get_pos()
            vx, vy = self.get_velocity()
            base_ang = math.atan2(vy, vx) if math.hypot(vx, vy) > 15 else 0.0
            for deg in (-21, -14, -7, 0, 7, 14, 21):
                ang = base_ang + math.radians(deg)
                s = SpecialProjectile(self.space, px + math.cos(ang) * 18, py + math.sin(ang) * 18, math.cos(ang) * 1280.0, math.sin(ang) * 1280.0, kind="shuriken")
                game.projectiles.append(s)
            self.body.velocity = (-vx * 0.35, -340.0)
            self.body.angular_velocity = -18.0
            game.tier_skills.append(CosmicSignatureFX("jade", px, py, duration=0.65, color=(64, 236, 156)))
            game.particles.spawn_slash_arc(px, py, radius=92.0, angle=base_ang, color=(72, 242, 164), duration=0.30)
            game.particles.spawn_ring(px, py, 85.0, (92, 236, 174), duration=0.25, width=5, fill_alpha=58)
            game.particles.spawn_text(px, py - 32, "SHURIKEN STORM x7!", (128, 248, 192), size=23)

    # 22. Cobalt (Magnet)
    class CobaltBird(base_bird_cls):
        bird_key = "cobalt"
        name = "Magnus"
        classification = "Magnet"
        ability_name = "Iron Pull"
        ability_hint = "Projects magnetic flux waves yanking Iron, Stone & armored Pigs violently inward!"
        strength_hint = "Crushes Iron & Knight/Helmet Pigs"
        base_radius = 20.0
        base_mass = 3.5
        primary_color = (44, 78, 198)
        material_multipliers = {"glass": 1.1, "wood": 1.1, "stone": 2.1, "reinforced": 2.4, "iron": 3.0, "tnt": 1.4}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            tm = self.get_tier_damage_mult()
            r_sq = 340.0 * 340.0
            pulled = 0
            affectable = game.get_affectable_pigs((px, py))
            for blk in list(game.blocks):
                if not blk.alive:
                    continue
                dx, dy = px - float(blk.body.position.x), py - float(blk.body.position.y)
                d_sq = dx * dx + dy * dy
                if 25.0 < d_sq <= r_sq:
                    dist = math.sqrt(d_sq)
                    mult = 2.2 if blk.material in ("iron", "reinforced", "titanium") else 1.25
                    blk.body.apply_impulse_at_world_point(((dx / dist) * 1480.0 * mult, (dy / dist) * 1480.0 * mult - 280.0), blk.body.position)
                    if blk.take_damage(105.0 * mult * tm):
                        game._destroy_block(blk)
                    pulled += 1
            for pig in list(game.pigs):
                if not pig.alive or id(pig) not in affectable:
                    continue
                dx, dy = px - float(pig.body.position.x), py - float(pig.body.position.y)
                d_sq = dx * dx + dy * dy
                if 25.0 < d_sq <= r_sq:
                    dist = math.sqrt(d_sq)
                    mult = 2.1 if pig.tier in ("helmet", "knight", "king") else 1.15
                    pig.body.apply_impulse_at_world_point(((dx / dist) * 1040.0 * mult, (dy / dist) * 1040.0 * mult - 220.0), pig.body.position)
                    if pig.take_damage(115.0 * mult * tm):
                        game._destroy_pig(pig)
                    pulled += 1
            game.tier_skills.append(CosmicSignatureFX("cobalt", px, py, duration=0.82, color=(98, 148, 255)))
            game.particles.spawn_ring(px, py, 330.0, (98, 148, 255), duration=0.40, width=9, fill_alpha=65)
            game.particles.add_shake(14.0)
            game.particles.spawn_text(px, py - 34, f"MAGNETIC CRUSH! ({pulled})", (136, 178, 255), size=24)

    # 23. Scarlet (Phoenix)
    class ScarletBird(base_bird_cls):
        bird_key = "scarlet"
        name = "Ignis"
        classification = "Phoenix"
        ability_name = "Rebirth Flame"
        ability_hint = "Unfurls blazing Phoenix Wings in fire, then resurrects for a second fiery dive!"
        strength_hint = "Strikes TWICE with Phoenix Flame"
        base_radius = 20.0
        base_mass = 3.2
        primary_color = (236, 56, 38)
        material_multipliers = {"glass": 1.8, "wood": 2.4, "stone": 1.6, "reinforced": 1.5, "iron": 1.3, "tnt": 1.9}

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
                game.trigger_explosion(px, py, radius=245.0, force=1950.0, damage=240.0, shake=18.0, label="PHOENIX REBIRTH!", tier_mult=self.get_tier_damage_mult())
                game.tier_skills.append(CosmicSignatureFX("scarlet", px, py, duration=0.95, color=(255, 118, 38)))
                if self.body is not None:
                    self.body.velocity = (490.0, -560.0)
                return True
            self.ability_used = True
            if self.body is not None:
                self.body.velocity = (1420.0, 260.0)
            game.tier_skills.append(CosmicSignatureFX("scarlet", px, py, duration=0.65, color=GOLD))
            game.particles.spawn_ring(px, py, 145.0, (255, 162, 42), duration=0.32, width=8, fill_alpha=78)
            game.particles.spawn_slash_arc(px, py, radius=145.0, angle=0.2, color=(255, 112, 32), duration=0.34)
            game.particles.spawn_text(px, py - 34, "PHOENIX TALON DIVE!", GOLD, size=24)
            return True

        def _do_ability(self, game: Game) -> None:
            pass

    # 24. Ivory (Ghost)
    class IvoryBird(base_bird_cls):
        bird_key = "ivory"
        name = "Phantom"
        classification = "Ghost"
        ability_name = "Phase Shift"
        ability_hint = "Turns spectral to phase through outer armor walls, then bursts in ectoplasm!"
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
            self.body.velocity = (max(660.0, vx * 1.15), vy * 0.5)
            game.tier_skills.append(CosmicSignatureFX("ivory", px, py, duration=0.62, color=(198, 238, 255)))
            game.particles.spawn_ring(px, py, 85.0, (198, 238, 255), duration=0.26, width=5, fill_alpha=55)
            game.particles.spawn_text(px, py - 34, "PHASE SHIFT!", (212, 242, 255), size=22)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if self.phase_timer > 0.0 and self.alive:
                self.phase_timer -= dt
                if self.phase_timer <= 0.0 and self.shape is not None:
                    self.shape.sensor = False
                    px, py = self.get_pos()
                    game.apply_radial_impulse(px, py, radius=190.0, force=1650.0, damage=185.0, chain_tnt=True, tier_mult=self.get_tier_damage_mult())
                    game.tier_skills.append(CosmicSignatureFX("ivory", px, py, duration=0.65, color=(176, 232, 255)))
                    game.particles.spawn_ring(px, py, 185.0, (176, 232, 255), duration=0.34, width=8, fill_alpha=75)
                    game.particles.add_shake(12.0)
                    game.particles.spawn_text(px, py - 34, "ECTOPLASM BLAST!", WHITE, size=23)

        def _visual_state(self) -> dict:
            return {"phasing": self.phase_timer > 0.0, "war_cry": self.launched and not self.has_collided}

    # 25. Indigo (Warp)
    class IndigoBird(base_bird_cls):
        bird_key = "indigo"
        name = "Vex"
        classification = "Warp"
        ability_name = "Astral Rift Blink"
        ability_hint = "Tears open twin spatial portals blinking 300px forward with an X-Cross Rift Slash!"
        strength_hint = "Skips front fortress shields"
        base_radius = 19.0
        base_mass = 3.0
        primary_color = (88, 62, 198)
        material_multipliers = {"glass": 1.6, "wood": 1.7, "stone": 1.7, "reinforced": 1.7, "iron": 1.6, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            if self.body is None:
                return
            px, py = self.get_pos()
            vx, vy = self.get_velocity()
            spd = max(1.0, math.hypot(vx, vy))
            dx, dy = vx / spd, vy / spd
            nx = max(120.0, min(2300.0, px + dx * 300.0))
            ny = max(80.0, min(GROUND_Y - 32.0, py + dy * 300.0))
            # Twin spatial warp portals + X-Cross Rift Slash (NO warp laser beam!)
            game.tier_skills.append(CosmicSignatureFX("indigo", px, py, duration=0.82, color=(164, 98, 255), targets=[(nx, ny)]))
            game.particles.spawn_ring(px, py, 82.0, (164, 98, 255), duration=0.28, width=6, fill_alpha=70)
            self.body.position = (nx, ny)
            self.body.velocity = (dx * max(940.0, spd * 1.25), dy * max(940.0, spd * 1.25))
            game.apply_radial_impulse(nx, ny, radius=195.0, force=1580.0, damage=175.0, chain_tnt=True)
            game.particles.spawn_ring(nx, ny, 195.0, (124, 242, 255), duration=0.36, width=8, fill_alpha=75)
            game.particles.add_shake(13.0)
            game.particles.spawn_text(nx, ny - 34, "ASTRAL RIFT BLINK!", (186, 152, 255), size=24)

    # 26. Coral (Harpoon)
    class CoralBird(base_bird_cls):
        bird_key = "coral"
        name = "Hook"
        classification = "Harpoon"
        ability_name = "Anchor Drop"
        ability_hint = "Drops a chained 16-ton Iron Pirate Anchor straight through roofs & vaults forward!"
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
            anchor = SpecialProjectile(self.space, px, py + 24.0, 0.0, 920.0, kind="anchor")
            game.projectiles.append(anchor)
            self.body.velocity = (max(490.0, vx * 1.25), min(-340.0, vy - 360.0))
            game.tier_skills.append(CosmicSignatureFX("coral", px, py + 16.0, duration=0.68, color=(186, 206, 224)))
            game.particles.spawn_ring(px, py + 14, 78.0, (176, 192, 212), duration=0.26, width=6, fill_alpha=60)
            game.particles.spawn_text(px, py - 34, "DREADNOUGHT ANCHOR!", (255, 164, 146), size=23)

    # 27. Olive (Mortar)
    class OliveBird(base_bird_cls):
        bird_key = "olive"
        name = "Sarge"
        classification = "Mortar"
        ability_name = "Artillery Barrage"
        ability_hint = "Fires a flare and lobs 5 high-arcing mortar shells over tall castle walls!"
        strength_hint = "Bombards inner courtyards"
        base_radius = 20.0
        base_mass = 3.6
        primary_color = (112, 132, 58)
        material_multipliers = {"glass": 1.5, "wood": 1.7, "stone": 1.9, "reinforced": 1.9, "iron": 1.6, "tnt": 1.6}

        def _do_ability(self, game: Game) -> None:
            if self.space is None:
                return
            px, py = self.get_pos()
            for i in range(5):
                m = SpecialProjectile(self.space, px + 16, py - 10, 290.0 + i * 105.0, -490.0 - i * 32.0, kind="mortar")
                game.projectiles.append(m)
            game.tier_skills.append(CosmicSignatureFX("olive", px, py, duration=0.68, color=(206, 224, 132)))
            game.particles.spawn_ring(px, py, 92.0, (255, 198, 92), duration=0.28, width=6, fill_alpha=60)
            game.particles.add_shake(8.0)
            game.particles.spawn_text(px, py - 34, "HOWITZER BARRAGE x5!", (206, 224, 132), size=23)

    # 28. Turquoise (Cyclone)
    class TurquoiseBird(base_bird_cls):
        bird_key = "turquoise"
        name = "Zephyr"
        classification = "Cyclone"
        ability_name = "Tornado Funnel"
        ability_hint = "Spawns a sweeping Sky-Dragon Cyclone spinning blocks & pigs skyward!"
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
            self.cyclone_timer = 1.65
            game.particles.spawn_ring(px, py, 135.0, (142, 248, 240), duration=0.34, width=7, fill_alpha=65)
            game.particles.spawn_text(px, py - 34, "SKY-DRAGON CYCLONE!", (152, 252, 244), size=24)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if not self.cyclone_active:
                return
            self.cyclone_timer -= dt
            self.cyclone_x += 360.0 * dt
            tm = self.get_tier_damage_mult()
            affectable = game.get_affectable_pigs((self.cyclone_x, GROUND_Y - 140.0))
            for ent in list(game.blocks) + list(game.pigs):
                if not ent.alive:
                    continue
                if hasattr(ent, "tier") and id(ent) not in affectable:
                    continue
                ex, ey = float(ent.body.position.x), float(ent.body.position.y)
                if abs(ex - self.cyclone_x) < 125.0 and ey > GROUND_Y - 390.0:
                    pull_x = (self.cyclone_x - ex) * 18.0 + math.sin(self.cyclone_timer * 18.0) * 680.0
                    ent.body.apply_force_at_world_point((pull_x * ent.body.mass, -GRAVITY * 2.15 * ent.body.mass), ent.body.position)
                    if hasattr(ent, "tier"):
                        if ent.take_damage(88.0 * tm * dt):
                            game._destroy_pig(ent)
                    else:
                        if ent.take_damage(98.0 * tm * dt):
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
        ability_name = "Battering Bull-Charge"
        ability_hint = "Manifests crimson bull horns, gains 14-ton mass & plows horizontally through walls!"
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
            self.ram_timer = 0.88
            self.body.mass = 14.0
            self.body.moment = pymunk.moment_for_circle(14.0, 0.0, self.radius)
            self.body.velocity = (1380.0, 20.0)
            game.tier_skills.append(CosmicSignatureFX("maroon", px, py, duration=0.72, color=(236, 62, 86)))
            game.particles.spawn_ring(px, py, 105.0, (216, 68, 92), duration=0.28, width=8, fill_alpha=70)
            game.particles.add_shake(11.0)
            game.particles.spawn_text(px, py - 36, "BULL-HORN CHARGE!", (255, 132, 148), size=24)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if self.ram_timer > 0.0 and self.alive and self.body is not None:
                self.ram_timer -= dt
                self.body.apply_force_at_world_point((2450.0 * self.body.mass, -GRAVITY * self.body.mass), self.body.position)

    # 30. Mint (Prism — OVERHAULED: Spinning Rainbow Crystal Chakrams, ZERO LASERS!)
    class MintBird(base_bird_cls):
        bird_key = "mint"
        name = "Iris"
        classification = "Prism"
        ability_name = "Prism Chakram Dance"
        ability_hint = "Launches 3 spinning Rainbow Crystal Chakrams curving across castle stories!"
        strength_hint = "Multi-story crystal chakram sweep"
        base_radius = 19.0
        base_mass = 2.7
        primary_color = (92, 232, 176)
        material_multipliers = {"glass": 2.2, "wood": 1.9, "stone": 1.7, "reinforced": 1.6, "iron": 1.5, "tnt": 1.8}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            vx, vy = self.get_velocity()
            base_ang = math.atan2(vy, vx) if math.hypot(vx, vy) > 15 else 0.0
            colors = [(255, 86, 148), (82, 252, 188), (92, 198, 255)]
            chakrams = []
            for deg, bend, col in zip((-20.0, 0.0, 20.0), (-1.0, 0.4, 1.0), colors):
                chakrams.append({
                    "ang": base_ang + math.radians(deg),
                    "bend": bend,
                    "col": col,
                    "x": px,
                    "y": py,
                    "trail": [(px, py)],
                    "hits": set(),
                })
            game.tier_skills.append(CosmicSignatureFX("mint", px, py, duration=0.92, color=(118, 252, 204), extra={"chakrams": chakrams}))
            game.particles.spawn_ring(px, py, 98.0, (118, 252, 204), duration=0.30, width=6, fill_alpha=65)
            game.particles.add_shake(10.0)
            game.particles.spawn_text(px, py - 36, "PRISM CHAKRAM x3!", (148, 255, 212), size=24)

    # 31. Ochre (Quicksand — OVERHAULED: Pharaoh Sand-Quake & Scarab Seal, ZERO LASERS!)
    class OchreBird(base_bird_cls):
        bird_key = "ochre"
        name = "Ramses"
        classification = "Quake"
        ability_name = "Pharaoh Sand-Quake"
        ability_hint = "Summons a golden sand-vortex & scarab seal crumbling ground foundations!"
        strength_hint = "Topples tall castles from below"
        base_radius = 20.0
        base_mass = 3.4
        primary_color = (212, 164, 68)
        material_multipliers = {"glass": 1.6, "wood": 1.8, "stone": 2.2, "reinforced": 2.4, "iron": 2.0, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            gx, gy = px + 75.0, GROUND_Y - 25.0
            game.apply_radial_impulse(gx, gy, radius=248.0, force=2050.0, damage=240.0, chain_tnt=True)
            game.tier_skills.append(CosmicSignatureFX("ochre", px, py, duration=0.88, color=(238, 192, 92), targets=[(gx, gy)]))
            game.particles.spawn_ring(gx, gy, 245.0, (238, 192, 92), duration=0.44, width=10, fill_alpha=75)
            game.particles.add_shake(18.0)
            game.particles.spawn_text(gx, gy - 65, "PHARAOH SAND-QUAKE!", (255, 218, 118), size=25)

    # 32. Plum (GravityFlip)
    class PlumBird(base_bird_cls):
        bird_key = "plum"
        name = "Cosmo"
        classification = "AntiGrav"
        ability_name = "Lunar Inversion"
        ability_hint = "Unveils a Crescent Moon flipping gravity upside-down in a 280px zone!"
        strength_hint = "Flings heavy Stone & Iron into orbit"
        base_radius = 20.0
        base_mass = 3.0
        primary_color = (136, 52, 128)
        material_multipliers = {"glass": 1.5, "wood": 1.5, "stone": 1.6, "reinforced": 1.6, "iron": 1.6, "tnt": 1.4}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            r_sq = 285.0 * 285.0
            count = 0
            affectable = game.get_affectable_pigs((px, py))
            for ent in list(game.blocks) + list(game.pigs):
                if ent.alive:
                    if hasattr(ent, "tier") and id(ent) not in affectable:
                        continue
                    dx, dy = float(ent.body.position.x) - px, float(ent.body.position.y) - py
                    if dx * dx + dy * dy <= r_sq:
                        ent.apply_anti_gravity(1.60)
                        ent.body.apply_impulse_at_world_point((random.uniform(-140, 140), -390.0 * ent.body.mass), ent.body.position)
                        count += 1
            game.tier_skills.append(CosmicSignatureFX("plum", px, py, duration=1.15, color=(218, 118, 246)))
            game.particles.spawn_ring(px, py, 280.0, (218, 112, 236), duration=0.44, width=9, fill_alpha=70)
            game.particles.add_shake(11.0)
            game.particles.spawn_text(px, py - 36, f"LUNAR INVERSION! ({count})", (238, 146, 255), size=23)

    # 33. Steel (Anvil)
    class SteelBird(base_bird_cls):
        bird_key = "steel"
        name = "Vulcan"
        classification = "Anvil"
        ability_name = "25-Ton Forge Anvil"
        ability_hint = "Stops mid-air & plummets straight down with a 25-ton steel crater crush!"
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
            self.body.mass = 20.0
            self.body.moment = pymunk.moment_for_circle(20.0, 0.0, self.radius)
            self.body.velocity = (0.0, 1600.0)
            game.particles.spawn_ring(px, py, 85.0, (214, 224, 238), duration=0.25, width=7, fill_alpha=70)
            game.particles.spawn_text(px, py - 36, "25-TON FORGE ANVIL!", WHITE, size=24)

        def on_collision(self, game: Game, other: object, impulse: float) -> None:
            was = self.anviling
            super().on_collision(game, other, impulse)
            if was:
                self.anviling = False
                px, py = self.get_pos()
                game.apply_radial_impulse(px, py, radius=195.0, force=2050.0, damage=245.0, chain_tnt=True, tier_mult=self.get_tier_damage_mult())
                game.tier_skills.append(CosmicSignatureFX("steel", px, py, duration=0.72, color=(206, 218, 234)))
                game.particles.spawn_ring(px, py, 195.0, (206, 218, 234), duration=0.38, width=10, fill_alpha=80)
                game.particles.add_shake(19.0)

    # 34. Ruby (Shatter)
    class RubyBird(base_bird_cls):
        bird_key = "ruby"
        name = "Ruby"
        classification = "Shatter"
        ability_name = "Crimson Rose Nova"
        ability_hint = "Blooms into a Ruby Rose-Crystal bursting outward into 10 piercing diamond daggers!"
        strength_hint = "360-degree crystal shrapnel"
        base_radius = 19.0
        base_mass = 2.9
        primary_color = (214, 26, 72)
        material_multipliers = {"glass": 2.6, "wood": 2.1, "stone": 1.8, "reinforced": 1.6, "iron": 1.5, "tnt": 1.8}

        def _do_ability(self, game: Game) -> None:
            if self.space is None:
                return
            px, py = self.get_pos()
            for i in range(10):
                ang = i * math.tau / 10.0
                s = SpecialProjectile(self.space, px + math.cos(ang) * 18, py + math.sin(ang) * 18, math.cos(ang) * 1180.0, math.sin(ang) * 1180.0, kind="ruby")
                game.projectiles.append(s)
            game.apply_radial_impulse(px, py, radius=195.0, force=1450.0, damage=175.0, chain_tnt=True)
            game.tier_skills.append(CosmicSignatureFX("ruby", px, py, duration=0.82, color=(255, 68, 118)))
            game.particles.spawn_ring(px, py, 145.0, (255, 72, 118), duration=0.34, width=8, fill_alpha=75)
            game.particles.add_shake(13.0)
            game.particles.spawn_text(px, py - 34, "CRIMSON ROSE NOVA!", (255, 126, 158), size=24)

    # 35. Sapphire (Glacial Fang Avalanche — OVERHAULED, ZERO LASERS!)
    class SapphireBird(base_bird_cls):
        bird_key = "sapphire"
        name = "Boreas"
        classification = "Glacier"
        ability_name = "Glacial Fang Avalanche"
        ability_hint = "Erupts 7 sculpted Glacier Crystal Fangs turning ALL armor into brittle Glass!"
        strength_hint = "Freezes Iron & Reinforced walls"
        base_radius = 19.0
        base_mass = 2.9
        primary_color = (34, 96, 218)
        material_multipliers = {"glass": 2.6, "wood": 1.6, "stone": 1.5, "reinforced": 1.5, "iron": 1.5, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            fangs = []
            start_x = max(460.0, px + 60.0)
            for i in range(7):
                fx = min(2260.0, start_x + i * 82.0)
                fangs.append({
                    "x": fx,
                    "y": float(GROUND_Y),
                    "h": 175.0 + (i % 3) * 48.0,
                    "w": 26.0 + (i % 2) * 8.0,
                    "tilt": (i - 3) * 0.06,
                    "t0": i * 0.075,
                    "hit": False,
                })
            game.tier_skills.append(CosmicSignatureFX("sapphire", px, py, duration=1.18, color=(112, 228, 255), extra={"fangs": fangs}))
            game.particles.spawn_ring(px, py, 130.0, (112, 228, 255), duration=0.34, width=7, fill_alpha=68)
            game.particles.add_shake(11.0)
            game.particles.spawn_text(px + 120.0, py - 34, "GLACIAL FANG AVALANCHE!", (152, 238, 255), size=24)

    # 36. Emerald (Vine — Coiling Bramble Vines & Briar Leaves!)
    class EmeraldBird(base_bird_cls):
        bird_key = "emerald"
        name = "Thorn"
        classification = "Vine"
        ability_name = "World-Root Bramble"
        ability_hint = "Coils thorny emerald vines around elevated blocks & pigs, slamming them downward!"
        strength_hint = "Smashes upper stories downward"
        base_radius = 19.0
        base_mass = 3.0
        primary_color = (26, 156, 68)
        material_multipliers = {"glass": 1.6, "wood": 2.0, "stone": 1.8, "reinforced": 1.7, "iron": 1.5, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            tm = self.get_tier_damage_mult()
            r_sq = 305.0 * 305.0
            affectable = game.get_affectable_pigs((px, py))
            vine_tgts: list[tuple[float, float]] = []
            for ent in list(game.blocks) + list(game.pigs):
                if not ent.alive:
                    continue
                if hasattr(ent, "tier") and id(ent) not in affectable:
                    continue
                ex, ey = float(ent.body.position.x), float(ent.body.position.y)
                if (ex - px) ** 2 + (ey - py) ** 2 <= r_sq:
                    if len(vine_tgts) < 8:
                        vine_tgts.append((ex, ey))
                    ent.body.apply_impulse_at_world_point((0.0, 1580.0 * ent.body.mass * 0.45), ent.body.position)
                    if hasattr(ent, "tier"):
                        if ent.take_damage(118.0 * tm):
                            game._destroy_pig(ent)
                    else:
                        if ent.take_damage(128.0 * tm):
                            game._destroy_block(ent)
            game.tier_skills.append(CosmicSignatureFX("emerald", px, py, duration=0.88, color=(72, 236, 112), targets=vine_tgts))
            game.particles.spawn_ring(px, py, 265.0, (72, 224, 108), duration=0.36, width=8, fill_alpha=60)
            game.particles.add_shake(12.0)
            game.particles.spawn_text(px, py - 34, "WORLD-ROOT BRAMBLE!", (118, 246, 142), size=24)

    # 37. Topaz (Spark — Geodesic Hexagonal EMP Dome!)
    class TopazBird(base_bird_cls):
        bird_key = "topaz"
        name = "Spark"
        classification = "EMP"
        ability_name = "EMP Overcharge Dome"
        ability_hint = "Unleashes an electromagnetic hex-dome detonating ALL TNT & frying armored Pigs!"
        strength_hint = "Instant TNT & Armor killer"
        base_radius = 19.0
        base_mass = 2.9
        primary_color = (246, 178, 26)
        material_multipliers = {"glass": 1.5, "wood": 1.5, "stone": 1.8, "reinforced": 2.0, "iron": 2.8, "tnt": 3.0}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            tm = self.get_tier_damage_mult()
            r_sq = 340.0 * 340.0
            affectable = game.get_affectable_pigs((px, py))
            for blk in list(game.blocks):
                if not blk.alive:
                    continue
                bx, by = float(blk.body.position.x), float(blk.body.position.y)
                if (bx - px) ** 2 + (by - py) ** 2 <= r_sq:
                    if blk.material == "tnt":
                        game.particles.spawn_lightning((px, py), (bx, by), color=GOLD, duration=0.34)
                        game._destroy_block(blk)
                    elif blk.material in ("iron", "titanium", "reinforced"):
                        if blk.take_damage(230.0 * tm):
                            game._destroy_block(blk)
            for pig in list(game.pigs):
                if not pig.alive or id(pig) not in affectable:
                    continue
                bx, by = float(pig.body.position.x), float(pig.body.position.y)
                if (bx - px) ** 2 + (by - py) ** 2 <= r_sq:
                    dmg = (210.0 if pig.tier in ("helmet", "knight", "king") else 125.0) * tm
                    game.particles.spawn_lightning((px, py), (bx, by), color=GOLD, duration=0.34)
                    if pig.take_damage(dmg):
                        game._destroy_pig(pig)
            game.tier_skills.append(CosmicSignatureFX("topaz", px, py, duration=0.84, color=GOLD))
            game.particles.spawn_ring(px, py, 340.0, GOLD, duration=0.42, width=10, fill_alpha=72)
            game.particles.add_shake(15.0)
            game.particles.spawn_text(px, py - 36, "EMP OVERCHARGE DOME!", GOLD, size=25)

    # 38. Bronze (Cannon)
    class BronzeBird(base_bird_cls):
        bird_key = "bronze"
        name = "Drake"
        classification = "Cannon"
        ability_name = "Galleon Broadside"
        ability_hint = "Fires 4 heavy iron cannonballs with smoke blasts to smash Iron & Stone!"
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
            for deg in (-11.0, -3.5, 3.5, 11.0):
                ang = ang0 + math.radians(deg)
                c = SpecialProjectile(self.space, px + math.cos(ang) * 24, py + math.sin(ang) * 24, math.cos(ang) * 1300.0, math.sin(ang) * 1300.0, kind="cannon")
                game.projectiles.append(c)
            self.body.velocity = (vx - math.cos(ang0) * 320.0, vy - 180.0)
            game.tier_skills.append(CosmicSignatureFX("bronze", px, py, duration=0.66, color=(246, 198, 128)))
            game.particles.spawn_ring(px, py, 102.0, (255, 198, 92), duration=0.28, width=7, fill_alpha=70)
            game.particles.add_shake(12.0)
            game.particles.spawn_text(px, py - 36, "BROADSIDE SALVO x4!", (246, 198, 128), size=24)

    # 39. Pearl (Clone)
    class PearlBird(base_bird_cls):
        bird_key = "pearl"
        name = "Mirage"
        classification = "Swarm"
        ability_name = "Mirror Swarm"
        ability_hint = "Shatters in a kaleidoscope flash into 5 agile mirror-birds fanning across castles!"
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
            spd = max(580.0, math.hypot(vx, vy) * 1.12)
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
            game.tier_skills.append(CosmicSignatureFX("pearl", px, py, duration=0.68, color=(224, 218, 255)))
            game.particles.spawn_ring(px, py, 105.0, WHITE, duration=0.28, width=6, fill_alpha=68)
            game.particles.spawn_text(px, py - 34, "MIRROR SWARM x5!", WHITE, size=23)

    # 40. Charcoal (Napalm)
    class CharcoalBird(base_bird_cls):
        bird_key = "charcoal"
        name = "Pyro"
        classification = "Napalm"
        ability_name = "Rolling Ember Carpet"
        ability_hint = "Ignites in furnace flames dropping 6 rolling firebombs across castle roofs!"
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
            self.bombs_left = 6
            self._drop_cd = 0.0
            self.body.velocity = (max(690.0, self.body.velocity.x), min(-80.0, self.body.velocity.y))
            game.tier_skills.append(CosmicSignatureFX("charcoal", px, py, duration=0.72, color=(255, 148, 46)))
            game.particles.spawn_text(px, py - 34, "EMBER FIRESTORM x6!", (255, 148, 46), size=24)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if self.bombs_left > 0 and self.alive and self.space is not None:
                self._drop_cd -= dt
                if self._drop_cd <= 0.0:
                    self._drop_cd = 0.10
                    self.bombs_left -= 1
                    px, py = self.get_pos()
                    game.projectiles.append(SpecialProjectile(self.space, px, py + 22, 60.0, 560.0, kind="napalm"))

    # 41. Lavender (Telekinesis — OVERHAULED: Psychic Mind-Eye Rune Rings, ZERO LASERS!)
    class LavenderBird(base_bird_cls):
        bird_key = "lavender"
        name = "Esper"
        classification = "Psychic"
        ability_name = "Telekinetic Psi-Storm"
        ability_hint = "Locks psychic rune halos onto the nearest 8 blocks & pigs and hurls them rightward!"
        strength_hint = "Turns front blocks into weapons"
        base_radius = 19.0
        base_mass = 2.8
        primary_color = (174, 132, 236)
        material_multipliers = {"glass": 1.6, "wood": 1.6, "stone": 1.7, "reinforced": 1.7, "iron": 1.6, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            tm = self.get_tier_damage_mult()
            near: list[tuple[float, object]] = []
            affectable = game.get_affectable_pigs((px, py))
            for ent in list(game.blocks) + list(game.pigs):
                if ent.alive:
                    if hasattr(ent, "tier") and id(ent) not in affectable:
                        continue
                    d = math.hypot(float(ent.body.position.x) - px, float(ent.body.position.y) - py)
                    if d <= 295.0:
                        near.append((d, ent))
            near.sort(key=lambda x: x[0])
            psi_tgts: list[tuple[float, float]] = []
            for _, ent in near[:8]:
                ex, ey = float(ent.body.position.x), float(ent.body.position.y)
                psi_tgts.append((ex, ey))
                ent.body.apply_impulse_at_world_point((1580.0 * ent.body.mass * 0.45, -390.0 * ent.body.mass * 0.45), ent.body.position)
                if hasattr(ent, "tier"):
                    if ent.take_damage(95.0 * tm):
                        game._destroy_pig(ent)
                else:
                    if ent.take_damage(105.0 * tm):
                        game._destroy_block(ent)
            game.tier_skills.append(CosmicSignatureFX("lavender", px, py, duration=0.82, color=(216, 158, 255), targets=psi_tgts))
            game.particles.spawn_ring(px, py, 270.0, (216, 158, 255), duration=0.36, width=7, fill_alpha=60)
            game.particles.add_shake(12.0)
            game.particles.spawn_text(px, py - 34, "TELEKINETIC PSI-STORM!", (232, 186, 255), size=24)

    # 42. Saffron (Sonic)
    class SaffronBird(base_bird_cls):
        bird_key = "saffron"
        name = "Echo"
        classification = "Sonic"
        ability_name = "Resonance Sonic Bell"
        ability_hint = "Emits 3 concentric golden harmonic waves shattering ALL Glass in 340px!"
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
            game.tier_skills.append(CosmicSignatureFX("saffron", px, py, duration=0.88, color=GOLD))
            game.particles.spawn_text(px, py - 34, "RESONANCE SONIC BELL!", GOLD, size=24)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if self.pulses_left > 0 and self.alive:
                self._pulse_cd -= dt
                if self._pulse_cd <= 0.0:
                    self._pulse_cd = 0.22
                    self.pulses_left -= 1
                    px, py = self.get_pos()
                    game.apply_radial_impulse(px, py, radius=335.0, force=1060.0, damage=82.0, chain_tnt=True, tier_mult=self.get_tier_damage_mult())
                    for blk in list(game.blocks):
                        if blk.alive and blk.material == "glass":
                            if math.hypot(float(blk.body.position.x) - px, float(blk.body.position.y) - py) <= 345.0:
                                game._destroy_block(blk)
                    game.particles.spawn_ring(px, py, 330.0, (255, 226, 98), duration=0.32, width=7, fill_alpha=55)
                    game.particles.add_shake(8.5)

    # 43. Rose (Charm — OVERHAULED: Fluttering Rose-Heart Vortex, ZERO LASERS!)
    class RoseBird(base_bird_cls):
        bird_key = "rose"
        name = "Cupid"
        classification = "Charm"
        ability_name = "Rose-Heart Vortex"
        ability_hint = "Blooms fluttering rose hearts drawing nearby Pigs together into a dazzling blast!"
        strength_hint = "Anti-Pig specialist"
        base_radius = 18.0
        base_mass = 2.4
        primary_color = (232, 74, 122)
        material_multipliers = {"glass": 1.6, "wood": 1.4, "stone": 1.1, "reinforced": 1.0, "iron": 1.0, "tnt": 1.5}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            tm = self.get_tier_damage_mult()
            r_sq = 340.0 * 340.0
            affectable = game.get_affectable_pigs((px, py))
            for pig in list(game.pigs):
                if not pig.alive or id(pig) not in affectable:
                    continue
                bx, by = float(pig.body.position.x), float(pig.body.position.y)
                if (bx - px) ** 2 + (by - py) ** 2 <= r_sq:
                    pig.body.apply_impulse_at_world_point(((px - bx) * 3.8, (py - by) * 3.8 - 320.0), pig.body.position)
                    if pig.take_damage(195.0 * tm):
                        game._destroy_pig(pig)
            game.tier_skills.append(CosmicSignatureFX("rose", px, py, duration=0.84, color=(255, 118, 174)))
            game.particles.spawn_ring(px, py, 295.0, (255, 126, 178), duration=0.38, width=9, fill_alpha=70)
            game.particles.add_shake(10.0)
            game.particles.spawn_text(px, py - 34, "ROSE-HEART VORTEX!", (255, 152, 198), size=24)

    # 44. Slate (Wrecking)
    class SlateBird(base_bird_cls):
        bird_key = "slate"
        name = "Crusher"
        classification = "Wrecking"
        ability_name = "Iron Pendulum Swing"
        ability_hint = "Whips along a steel chain arc as a 14-ton demolition wrecking ball!"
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
            self.swing_timer = 0.76
            self.body.mass = 13.5
            self.body.moment = pymunk.moment_for_circle(13.5, 0.0, self.radius)
            self.body.velocity = (840.0, 760.0)
            game.tier_skills.append(CosmicSignatureFX("slate", px, py, duration=0.72, color=(186, 202, 224)))
            game.particles.spawn_ring(px, py, 105.0, (168, 182, 202), duration=0.28, width=8, fill_alpha=65)
            game.particles.add_shake(12.0)
            game.particles.spawn_text(px, py - 36, "WRECKING PENDULUM!", (206, 218, 234), size=24)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if self.swing_timer > 0.0 and self.alive and self.body is not None:
                self.swing_timer -= dt
                t = 1.0 - self.swing_timer / 0.76
                ang = math.radians(52.0 - t * 68.0)
                self.body.apply_force_at_world_point((math.cos(ang) * 2650.0 * self.body.mass, math.sin(ang) * 1800.0 * self.body.mass), self.body.position)

    # 45. Copper (Sawblade)
    class CopperBird(base_bird_cls):
        bird_key = "copper"
        name = "Ripper"
        classification = "Sawblade"
        ability_name = "Sawblade Whirlwind"
        ability_hint = "Spins up a toothed copper sawblade halo tearing horizontally through beams!"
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
            self.saw_timer = 0.90
            self.body.velocity = (1140.0, 0.0)
            game.tier_skills.append(CosmicSignatureFX("copper", px, py, duration=0.72, color=(248, 138, 64)))
            game.particles.spawn_ring(px, py, 92.0, (244, 156, 98), duration=0.26, width=6, fill_alpha=65)
            game.particles.spawn_text(px, py - 34, "SAWBLADE WHIRLWIND!", (255, 182, 118), size=24)

        def update(self, dt: float, game: Game) -> None:
            super().update(dt, game)
            if self.saw_timer > 0.0 and self.alive and self.body is not None:
                self.saw_timer -= dt
                self.body.velocity = (1100.0, 0.0)
                px, py = self.get_pos()
                tm = self.get_tier_damage_mult()
                affectable = game.get_affectable_pigs((px, py))
                for blk in list(game.blocks):
                    if blk.alive and math.hypot(float(blk.body.position.x) - px, float(blk.body.position.y) - py) <= max(blk.width, blk.height) * 0.55 + 34:
                        if blk.take_damage(680.0 * tm * dt):
                            game._destroy_block(blk)
                for pig in list(game.pigs):
                    if pig.alive and id(pig) in affectable and math.hypot(float(pig.body.position.x) - px, float(pig.body.position.y) - py) <= pig.radius + 34:
                        if pig.take_damage(540.0 * tm * dt):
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
        ability_name = "Cyber Plasma Core"
        ability_hint = "Launches a gyro-ringed Plasma Core zapping armor before a massive pulse blast!"
        strength_hint = "Melts Iron & crowds in transit"
        base_radius = 19.0
        base_mass = 2.8
        primary_color = (34, 224, 174)
        material_multipliers = {"glass": 1.8, "wood": 1.8, "stone": 2.1, "reinforced": 2.3, "iron": 2.6, "tnt": 1.8}

        def _do_ability(self, game: Game) -> None:
            if self.space is None:
                return
            px, py = self.get_pos()
            vx, vy = self.get_velocity()
            ang = math.atan2(vy, vx) if math.hypot(vx, vy) > 15 else 0.0
            orb = SpecialProjectile(self.space, px + math.cos(ang) * 24, py + math.sin(ang) * 24, math.cos(ang) * 640.0, math.sin(ang) * 640.0, kind="plasma")
            game.projectiles.append(orb)
            game.apply_radial_impulse(px, py, radius=195.0, force=1550.0, damage=155.0, chain_tnt=True)
            game.tier_skills.append(CosmicSignatureFX("neon", px, py, duration=0.88, color=(72, 255, 224)))
            game.particles.spawn_ring(px, py, 130.0, (72, 255, 224), duration=0.32, width=7, fill_alpha=72)
            game.particles.spawn_text(px, py - 34, "CYBER PLASMA CORE!", (118, 255, 232), size=24)

    # 47. Frost (Blizzard)
    class FrostBird(base_bird_cls):
        bird_key = "frost"
        name = "Rime"
        classification = "Blizzard"
        ability_name = "Blizzard Icicle Tempest"
        ability_hint = "Summons an arctic cloud canopy raining 9 razor icicle spears across castles!"
        strength_hint = "Wide overhead icicle bombardment"
        base_radius = 19.0
        base_mass = 2.8
        primary_color = (162, 226, 255)
        material_multipliers = {"glass": 2.5, "wood": 1.8, "stone": 1.6, "reinforced": 1.5, "iron": 1.3, "tnt": 1.6}

        def _do_ability(self, game: Game) -> None:
            if self.space is None:
                return
            px, py = self.get_pos()
            center_x = px + 150.0
            for i in range(9):
                hx = center_x - 200.0 + i * 50.0
                hy = max(30.0, py - 245.0 - (i % 3) * 42.0)
                game.projectiles.append(SpecialProjectile(self.space, hx, hy, 95.0, 940.0, kind="hail"))
            game.tier_skills.append(CosmicSignatureFX("frost", center_x, 120.0, duration=0.95, color=(176, 238, 255), targets=[(center_x, 120.0)]))
            game.particles.spawn_ring(px, py, 135.0, (176, 238, 255), duration=0.36, width=7, fill_alpha=68)
            game.particles.spawn_text(px, py - 34, "BLIZZARD ICICLES x9!", (196, 244, 255), size=24)

    # 48. Magma (Eruption — OVERHAULED: 4 Roaring Sculpted Volcanic Lava Plumes, ZERO LASERS!)
    class MagmaBird(base_bird_cls):
        bird_key = "magma"
        name = "Caldera"
        classification = "Eruption"
        ability_name = "Volcano Eruption"
        ability_hint = "Cracks the earth to erupt 4 towering molten lava geyser plumes beneath castles!"
        strength_hint = "Destroys foundations & Iron bases"
        base_radius = 22.0
        base_mass = 4.8
        primary_color = (224, 68, 24)
        material_multipliers = {"glass": 2.0, "wood": 2.5, "stone": 2.6, "reinforced": 2.7, "iron": 2.7, "tnt": 2.1}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            geysers: list[tuple[float, float]] = []
            for dx in (-150.0, -35.0, 80.0, 195.0):
                gx = max(360.0, min(2300.0, px + dx))
                geysers.append((gx, float(GROUND_Y)))
                game.trigger_explosion(gx, GROUND_Y - 26.0, radius=185.0, force=1850.0, damage=195.0, shake=17.0, label="")
            game.tier_skills.append(CosmicSignatureFX("magma", px, float(GROUND_Y), duration=1.05, color=(255, 118, 28), targets=geysers))
            game.particles.spawn_text(px + 30, py - 40, "VOLCANO ERUPTION!", (255, 152, 58), size=26)

    # 49. Shadow (Reaper — Eclipse Twin Shadow-Scythe Cleave!)
    class ShadowBird(base_bird_cls):
        bird_key = "shadow"
        name = "Nyx"
        classification = "Reaper"
        ability_name = "Umbral Eclipse Cleave"
        ability_hint = "Blinks above the highest enemy as twin crimson shadow-scythes & slams down!"
        strength_hint = "Assassinates Kings, Emperors & Bosses"
        base_radius = 20.0
        base_mass = 4.2
        primary_color = (56, 48, 76)
        material_multipliers = {"glass": 2.0, "wood": 2.2, "stone": 2.3, "reinforced": 2.5, "iron": 2.4, "tnt": 1.6}

        def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
            super().__init__(x, y)
            self.cleaving = False

        def _do_ability(self, game: Game) -> None:
            if self.body is None:
                return
            px, py = self.get_pos()
            target_x, target_y = px + 220.0, max(90.0, py - 60.0)
            exposed_pigs = [p for p in game.pigs if p.alive and not game.is_pig_inside_wall(p)]
            alive_pigs = exposed_pigs if exposed_pigs else [p for p in game.pigs if p.alive]
            if alive_pigs:
                prio = {"boss": 6, "miniboss": 5, "emperor": 4, "king": 3, "knight": 2, "helmet": 1, "minion": 0}
                best = max(alive_pigs, key=lambda p: (prio.get(p.tier, 0), -float(p.body.position.y)))
                target_x = float(best.body.position.x)
                target_y = max(65.0, float(best.body.position.y) - 140.0)
                roof_blocks = [b for b in game.blocks if b.alive and abs(float(b.body.position.x) - target_x) <= b.width * 0.5 + 18.0 and float(b.body.position.y) < float(best.body.position.y)]
                if roof_blocks:
                    highest_y = min(float(b.body.position.y) - b.height * 0.5 for b in roof_blocks)
                    target_y = min(target_y, max(52.0, highest_y - 68.0))
            game.particles.spawn_ring(px, py, 85.0, (148, 36, 178), duration=0.28, width=6, fill_alpha=75)
            self.body.position = (target_x, target_y)
            self.body.mass = 10.5
            self.body.moment = pymunk.moment_for_circle(10.5, 0.0, self.radius)
            self.body.velocity = (0.0, 1540.0)
            self.cleaving = True
            game.tier_skills.append(CosmicSignatureFX("shadow", target_x, target_y + 45.0, duration=0.88, color=(236, 42, 78), targets=[(target_x, target_y + 55.0)]))
            game.particles.spawn_ring(target_x, target_y, 95.0, (236, 42, 68), duration=0.30, width=7, fill_alpha=75)
            game.particles.spawn_text(target_x, target_y - 34, "UMBRAL ECLIPSE CLEAVE!", (255, 96, 118), size=25)

        def on_collision(self, game: Game, other: object, impulse: float) -> None:
            was = self.cleaving
            super().on_collision(game, other, impulse)
            if was:
                self.cleaving = False
                px, py = self.get_pos()
                game.apply_radial_impulse(px, py, radius=210.0, force=1850.0, damage=225.0, chain_tnt=True, tier_mult=self.get_tier_damage_mult())
                game.tier_skills.append(CosmicSignatureFX("shadow", px, py, duration=0.72, color=(236, 42, 78), targets=[(px, py)]))
                game.particles.spawn_ring(px, py, 200.0, (218, 46, 92), duration=0.36, width=9, fill_alpha=80)
                game.particles.add_shake(18.0)

    # 50. Aether (Nova — OVERHAULED: 12-Petal Golden-Violet Supernova Lotus + Zodiac Astrolabe, ZERO LASERS!)
    class AetherBird(base_bird_cls):
        bird_key = "aether"
        name = "Aether"
        classification = "Nova"
        ability_name = "Celestial Supernova"
        ability_hint = "Unfurls a 12-Petal Golden-Violet Astral Supernova Lotus shattering ALL armor!"
        strength_hint = "Ultimate Exotic Nova Destroyer"
        base_radius = 23.0
        base_mass = 5.5
        primary_color = (255, 224, 108)
        material_multipliers = {"glass": 3.0, "wood": 3.0, "stone": 3.0, "reinforced": 3.2, "iron": 3.2, "tnt": 2.5}

        def _do_ability(self, game: Game) -> None:
            px, py = self.get_pos()
            game.trigger_explosion(px, py, radius=370.0, force=2850.0, damage=310.0, shake=26.0, label="CELESTIAL SUPERNOVA!")
            game.tier_skills.append(CosmicSignatureFX("aether", px, py, duration=1.12, color=GOLD))
            game.particles.spawn_screen_flash((255, 226, 118), alpha=82, duration=0.26)
            game.particles.spawn_ring(px, py, 385.0, WHITE, duration=0.50, width=12, fill_alpha=90)
            game.particles.spawn_ring(px, py, 275.0, (186, 98, 255), duration=0.40, width=10, fill_alpha=84)

    classes = [
        AzureBird, AmberBird, JadeBird, CobaltBird, ScarletBird, IvoryBird, IndigoBird, CoralBird,
        OliveBird, TurquoiseBird, MaroonBird, MintBird, OchreBird, PlumBird, SteelBird, RubyBird,
        SapphireBird, EmeraldBird, TopazBird, BronzeBird, PearlBird, CharcoalBird, LavenderBird,
        SaffronBird, RoseBird, SlateBird, CopperBird, NeonBird, FrostBird, MagmaBird, ShadowBird,
        AetherBird,
    ]
    return {cls.bird_key: cls for cls in classes}
