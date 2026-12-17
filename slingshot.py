"""Slingshot pullback aiming, elastic bands, parabolic trajectory preview, and bird queue."""

from __future__ import annotations

import math
import pygame

from birds import Bird, create_bird
from slingshot_skins import (
    draw_slingshot_back_layer,
    draw_slingshot_front_layer,
    get_slingshot_skin,
)
from constants import (
    FIXED_DT,
    GOLD,
    GRAVITY,
    GROUND_Y,
    SLINGSHOT_ANCHOR_X,
    SLINGSHOT_ANCHOR_Y,
    SLINGSHOT_GRAB_RADIUS,
    SLINGSHOT_LAUNCH_POWER,
    SLINGSHOT_MAX_PULL,
    SLINGSHOT_MIN_PULL,
    SLINGSHOT_X,
    SPACE_DAMPING,
    WHITE,
    get_font,
    render_outlined_text,
)


class Slingshot:
    """Interactive slingshot with elastic bands, accurate trajectory preview, and queued birds."""

    def __init__(self) -> None:
        self.anchor = (SLINGSHOT_ANCHOR_X, SLINGSHOT_ANCHOR_Y)
        self.back_fork_tip = (SLINGSHOT_X + 15.0, SLINGSHOT_ANCHOR_Y - 3.0)
        self.front_fork_tip = (SLINGSHOT_X - 15.0, SLINGSHOT_ANCHOR_Y + 3.0)

        self.queue: list[Bird] = []
        self.loaded_bird: Bird | None = None
        self.dragging: bool = False
        self.pouch_pos: tuple[float, float] = self.anchor
        self.last_trail: list[tuple[float, float]] = []
        self._last_stretch_sound_dist: float = 0.0
        self._drag_start_world: tuple[float, float] = self.anchor
        self._drag_move_dist: float = 0.0
        self.last_was_short_click: bool = False

        # Smooth hop-in animation from grass queue into pouch
        self.loading_bird: Bird | None = None
        self.hop_start: tuple[float, float] = (0.0, 0.0)
        self.hop_timer: float = 0.0
        self.hop_duration: float = 0.34

        # Equipped Slingshot Skin (1 of 50 buyable designs!) & active Titan Sling Tonic buff
        self.skin_key: str = "royal_oak"
        self.launch_power_mult: float = 1.0
        self.anim_time: float = 0.0

    def set_skin(self, skin_key: str) -> None:
        self.skin_key = get_slingshot_skin(skin_key)["key"]

    def add_bonus_birds(self, bird_keys: list[str]) -> list[Bird]:
        """Append reinforcement birds directly into the slingshot queue (used by Reinforce Elixir)."""
        added: list[Bird] = []
        for key in bird_keys:
            bird = create_bird(key)
            self.queue.append(bird)
            added.append(bird)
        self._reposition_queue_targets()
        if self.loaded_bird is None and self.loading_bird is None:
            self.load_next_bird()
        return added

    def reset_with_lineup(self, bird_keys: list[str]) -> None:
        self.queue.clear()
        self.loaded_bird = None
        self.loading_bird = None
        self.dragging = False
        self.pouch_pos = self.anchor
        self.last_trail = []
        self._last_stretch_sound_dist = 0.0

        for idx, key in enumerate(bird_keys):
            bird = create_bird(key)
            qx, qy = self._queue_slot_pos(idx, bird.radius)
            bird.x, bird.y = qx, qy
            self.queue.append(bird)

        # Immediately seat the first bird in the slingshot
        if self.queue:
            self.loaded_bird = self.queue.pop(0)
            self.loaded_bird.x, self.loaded_bird.y = self.anchor
            self._reposition_queue_targets()

    def _queue_slot_pos(self, index: int, radius: float) -> tuple[float, float]:
        count = max(1, len(self.queue))
        spacing = min(50.0, 215.0 / max(4, count))
        qx = max(28.0, SLINGSHOT_X - 78.0 - index * spacing)
        qy = GROUND_Y - radius
        return (qx, qy)

    def _reposition_queue_targets(self) -> None:
        count = max(1, len(self.queue))
        spacing = min(50.0, 215.0 / max(4, count))
        for idx, bird in enumerate(self.queue):
            bird.x = max(28.0, SLINGSHOT_X - 78.0 - idx * spacing)
            bird.y = GROUND_Y - bird.radius

    def load_next_bird(self) -> bool:
        """Start hopping the next queued bird into the slingshot pouch."""
        if self.loaded_bird is not None or self.loading_bird is not None:
            return True
        if not self.queue:
            return False
        self.loading_bird = self.queue.pop(0)
        self.hop_start = (self.loading_bird.x, self.loading_bird.y)
        self.hop_timer = 0.0
        self.pouch_pos = self.anchor
        self._reposition_queue_targets()
        return True

    @property
    def is_ready(self) -> bool:
        return self.loaded_bird is not None and self.loading_bird is None

    @property
    def remaining_count(self) -> int:
        extra = 1 if (self.loaded_bird is not None or self.loading_bird is not None) else 0
        return len(self.queue) + extra

    def get_active_preview_bird(self) -> Bird | None:
        if self.loaded_bird is not None:
            return self.loaded_bird
        if self.loading_bird is not None:
            return self.loading_bird
        if self.queue:
            return self.queue[0]
        return None

    def try_start_drag(self, world_pos: tuple[float, float]) -> bool:
        if not self.is_ready or self.loaded_bird is None:
            return False
        dx = world_pos[0] - self.pouch_pos[0]
        dy = world_pos[1] - self.pouch_pos[1]
        if dx * dx + dy * dy <= SLINGSHOT_GRAB_RADIUS * SLINGSHOT_GRAB_RADIUS:
            self.dragging = True
            self._last_stretch_sound_dist = 0.0
            self._drag_start_world = world_pos
            self._drag_move_dist = 0.0
            self.last_was_short_click = False
            self.update_drag(world_pos)
            return True
        return False

    def update_drag(self, world_pos: tuple[float, float]) -> bool:
        """Update pouch position and bird aim tension; returns True if elastic creak cue should fire."""
        if not self.dragging or self.loaded_bird is None:
            return False
        move_d = math.hypot(world_pos[0] - self._drag_start_world[0], world_pos[1] - self._drag_start_world[1])
        if move_d > self._drag_move_dist:
            self._drag_move_dist = move_d
        dx = world_pos[0] - self.anchor[0]
        dy = world_pos[1] - self.anchor[1]
        dist = math.hypot(dx, dy)
        if dist > SLINGSHOT_MAX_PULL:
            scale = SLINGSHOT_MAX_PULL / dist
            dx *= scale
            dy *= scale
        px = self.anchor[0] + dx
        py = min(GROUND_Y - self.loaded_bird.radius - 4.0, self.anchor[1] + dy)
        self.pouch_pos = (px, py)
        self.loaded_bird.x, self.loaded_bird.y = self.pouch_pos
        pull_dist = math.hypot(self.anchor[0] - px, self.anchor[1] - py)
        self.loaded_bird.aim_tension = min(1.0, pull_dist / SLINGSHOT_MAX_PULL)
        if abs(pull_dist - self._last_stretch_sound_dist) >= 18.0:
            self._last_stretch_sound_dist = pull_dist
            return True
        return False

    def get_launch_velocity(self) -> tuple[float, float]:
        dx = self.anchor[0] - self.pouch_pos[0]
        dy = self.anchor[1] - self.pouch_pos[1]
        pwr = SLINGSHOT_LAUNCH_POWER * self.launch_power_mult
        return (dx * pwr, dy * pwr)

    def get_pull_ratio(self) -> float:
        dist = math.hypot(self.anchor[0] - self.pouch_pos[0], self.anchor[1] - self.pouch_pos[1])
        return min(1.0, dist / SLINGSHOT_MAX_PULL)

    def release_drag(self) -> tuple[Bird, tuple[float, float], tuple[float, float]] | None:
        """Release pullback; returns (bird, launch_pos, velocity) or None if pull was too short or a quick click."""
        if not self.dragging or self.loaded_bird is None:
            self.dragging = False
            self.last_was_short_click = False
            return None

        self.dragging = False
        self._last_stretch_sound_dist = 0.0
        pull_dist = math.hypot(self.anchor[0] - self.pouch_pos[0], self.anchor[1] - self.pouch_pos[1])
        if pull_dist < SLINGSHOT_MIN_PULL or self._drag_move_dist < 14.0:
            self.last_was_short_click = self._drag_move_dist < 18.0
            self.pouch_pos = self.anchor
            self.loaded_bird.x, self.loaded_bird.y = self.anchor
            self.loaded_bird.aim_tension = 0.0
            return None

        self.last_was_short_click = False
        bird = self.loaded_bird
        bird.aim_tension = 0.0
        launch_pos = self.pouch_pos
        launch_vel = self.get_launch_velocity()
        self.loaded_bird = None
        self.pouch_pos = self.anchor
        return (bird, launch_pos, launch_vel)

    def cancel_drag(self) -> None:
        self.dragging = False
        self._last_stretch_sound_dist = 0.0
        self.pouch_pos = self.anchor
        if self.loaded_bird is not None:
            self.loaded_bird.x, self.loaded_bird.y = self.anchor
            self.loaded_bird.aim_tension = 0.0

    def compute_trajectory_points(self, num_dots: int = 24, dot_dt: float = 0.055) -> list[tuple[float, float]]:
        """Simulate exact Pymunk parabolic motion for an accurate dotted aiming arc."""
        if not self.dragging or self.loaded_bird is None:
            return []
        pull_dist = math.hypot(self.anchor[0] - self.pouch_pos[0], self.anchor[1] - self.pouch_pos[1])
        if pull_dist < SLINGSHOT_MIN_PULL:
            return []

        x, y = self.pouch_pos
        vx, vy = self.get_launch_velocity()
        pts: list[tuple[float, float]] = []

        substeps_per_dot = max(1, int(round(dot_dt / FIXED_DT)))
        damp_step = SPACE_DAMPING ** FIXED_DT
        for _ in range(num_dots):
            for _ in range(substeps_per_dot):
                vy += GRAVITY * FIXED_DT
                vx *= damp_step
                vy *= damp_step
                x += vx * FIXED_DT
                y += vy * FIXED_DT
            if y >= GROUND_Y - 4:
                break
            pts.append((x, y))
        return pts

    def update(self, dt: float) -> None:
        self.anim_time += dt
        # Live breathing, blinking, wing rustle & hop animations for all waiting/loaded birds
        for idx, bird in enumerate(self.queue):
            bird.tick_idle_animation(dt * (0.92 + (idx % 3) * 0.08))
        if self.loaded_bird is not None:
            self.loaded_bird.tick_idle_animation(dt)

        # Hop-in animation to seat next bird into pouch
        if self.loading_bird is not None:
            self.loading_bird.tick_idle_animation(dt * 1.4)
            self.hop_timer += dt
            t = min(1.0, self.hop_timer / self.hop_duration)
            sx, sy = self.hop_start
            ex, ey = self.anchor
            arc_h = 85.0
            nx = sx + (ex - sx) * t
            ny = sy + (ey - sy) * t - math.sin(t * math.pi) * arc_h
            self.loading_bird.x, self.loading_bird.y = nx, ny
            if t >= 1.0:
                self.loaded_bird = self.loading_bird
                self.loading_bird = None
                self.loaded_bird.x, self.loaded_bird.y = self.anchor
                self.loaded_bird.impact_squash_timer = 0.16
                self.pouch_pos = self.anchor

    def draw_back(self, surface: pygame.Surface, cam_x: float) -> None:
        """Draw ghost trail, queued birds, slingshot base/back fork, and back rubber band."""
        # Previous shot faint ghost trail so player can refine aim (cached dot sprite!)
        if self.last_trail:
            dot = getattr(self, "_trail_dot_surf", None)
            if dot is None:
                dot = pygame.Surface((8, 8), pygame.SRCALPHA)
                pygame.draw.circle(dot, (255, 255, 255, 78), (4, 4), 3)
                if pygame.display.get_surface() is not None:
                    try:
                        dot = dot.convert_alpha()
                    except pygame.error:
                        pass
                self._trail_dot_surf = dot
            sw = surface.get_width()
            for idx, (tx, ty) in enumerate(self.last_trail):
                if idx % 2 == 0:
                    sx = int(tx - cam_x)
                    if -20 <= sx <= sw + 20:
                        surface.blit(dot, (sx - 4, int(ty) - 4))

        # Queued birds waiting on the grass with subtle periodic hop & crisp character Name tags
        tag_font = get_font(11, bold=True)
        divine_keys = ("solaris", "seraph", "zeus", "hades", "athena", "chronos", "aether")
        row_spans: list[list[tuple[int, int]]] = [[], []]
        for idx, bird in enumerate(self.queue):
            hop = max(0.0, math.sin(bird.idle_phase * 1.4 - idx * 1.1)) ** 6 * 12.0
            orig_y = bird.y
            bird.y = orig_y - hop
            bird.draw(surface, cam_x)
            bird.y = orig_y
            # Staggered character Name tags below queued birds with automatic collision avoidance
            sx = int(bird.x - cam_x)
            if -40 <= sx <= surface.get_width() + 40:
                lbl_col = (
                    (148, 242, 255)
                    if bird.bird_key == "gojo"
                    else (
                        (255, 112, 124)
                        if bird.bird_key == "sukuna"
                        else (
                            (204, 136, 255)
                            if bird.bird_key == "yami"
                            else (
                                (112, 255, 178)
                                if bird.bird_key == "yuno"
                                else (
                                    (255, 78, 92)
                                    if bird.bird_key == "asta"
                                    else ((88, 226, 255) if bird.bird_key == "noelle" else (GOLD if bird.bird_key in divine_keys else WHITE))
                                )
                            )
                        )
                    )
                )
                label = render_outlined_text(bird.name, tag_font, lbl_col, outline_width=1)
                lw = label.get_width()
                x0, x1 = sx - lw // 2 - 4, sx + lw // 2 + 4
                pref_order = (0, 1) if idx % 2 == 0 else (1, 0)
                for row_i in pref_order:
                    if not any(not (x1 < a or x0 > b) for a, b in row_spans[row_i]):
                        row_spans[row_i].append((x0, x1))
                        y_tag = int(GROUND_Y + (13 if row_i == 0 else 26))
                        surface.blit(label, label.get_rect(center=(sx, y_tag)))
                        break

        # Upgraded 3D-shaded Slingshot (supports all 50 buyable designs + Titan Sling Tonic golden glow!)
        bx = SLINGSHOT_X - cam_x
        by = float(GROUND_Y)
        ax = SLINGSHOT_ANCHOR_X - cam_x
        ay = SLINGSHOT_ANCHOR_Y
        pouch_sx = self.pouch_pos[0] - cam_x
        pouch_sy = self.pouch_pos[1]
        b_tip = (self.back_fork_tip[0] - cam_x, self.back_fork_tip[1])
        skin = get_slingshot_skin(self.skin_key)
        titan_buff = self.launch_power_mult > 1.05

        draw_slingshot_back_layer(
            surface,
            bx,
            by,
            ax,
            ay,
            b_tip,
            (pouch_sx, pouch_sy),
            self.get_pull_ratio(),
            skin,
            anim_time=self.anim_time,
            scale=1.0,
            titan_buff=titan_buff,
        )

        # Draw hopping bird if mid-hop
        if self.loading_bird is not None:
            self.loading_bird.draw(surface, cam_x)

    def draw_loaded_bird(self, surface: pygame.Surface, cam_x: float) -> None:
        if self.loaded_bird is not None:
            self.loaded_bird.draw(surface, cam_x)
            # Crisp character Name badge right on the loaded slingshot bird!
            bx = int(self.loaded_bird.x - cam_x)
            if -60 <= bx <= surface.get_width() + 60:
                is_div = self.loaded_bird.bird_key in ("solaris", "seraph", "zeus", "hades", "athena", "chronos", "aether")
                is_yuno_sd = self.loaded_bird.bird_key == "yuno" and getattr(self.loaded_bird, "spirit_dive", False)
                is_asta_du = self.loaded_bird.bird_key == "asta" and getattr(self.loaded_bird, "devil_union", False)
                noelle_form = getattr(self.loaded_bird, "noelle_form", "normal") if self.loaded_bird.bird_key == "noelle" else "normal"
                lbl_c = (
                    (148, 242, 255)
                    if self.loaded_bird.bird_key == "gojo"
                    else (
                        (255, 112, 124)
                        if self.loaded_bird.bird_key == "sukuna"
                        else (
                            (204, 136, 255)
                            if self.loaded_bird.bird_key == "yami"
                            else (
                                (112, 255, 178)
                                if self.loaded_bird.bird_key == "yuno"
                                else (
                                    (255, 78, 92)
                                    if self.loaded_bird.bird_key == "asta"
                                    else (
                                        ((255, 218, 86) if noelle_form == "leviathan" else ((84, 252, 244) if noelle_form == "undine" else (96, 226, 255)))
                                        if self.loaded_bird.bird_key == "noelle"
                                        else (GOLD if is_div else WHITE)
                                    )
                                )
                            )
                        )
                    )
                )
                if is_yuno_sd:
                    disp_nm = "Spirit Dive Yuno"
                elif is_asta_du:
                    disp_nm = "Devil Union Asta"
                elif self.loaded_bird.bird_key == "noelle":
                    disp_nm = {
                        "normal": "Noelle Silva",
                        "valkyrie": "Water Valkyrie Noelle",
                        "undine": "Spirit Dive: Undine",
                        "leviathan": "Spirit Dive: Leviathan",
                    }.get(noelle_form, "Noelle Silva")
                else:
                    disp_nm = self.loaded_bird.name
                nm = render_outlined_text(disp_nm, get_font(13, bold=True), lbl_c, outline_width=2)
                ny = int(self.loaded_bird.y + self.loaded_bird.radius + 18) if self.dragging else int(self.loaded_bird.y - self.loaded_bird.radius - 34)
                surface.blit(nm, nm.get_rect(center=(bx, ny)))

                # Crisp floating slingshot prompt when Normal Yuno, Asta, or Noelle is ready to transform!
                if self.loaded_bird.bird_key == "yuno" and not is_yuno_sd and not self.dragging:
                    pulse_y = int(math.sin(self.loaded_bird.anim_time * 6.5) * 3.0)
                    pill_w, pill_h = 152, 20
                    py_p = ny - 22 + pulse_y
                    pill = pygame.Surface((pill_w, pill_h), pygame.SRCALPHA)
                    pygame.draw.rect(pill, (8, 38, 26, 224), (0, 0, pill_w, pill_h), border_radius=7)
                    pygame.draw.rect(pill, (88, 252, 168, 240), (0, 0, pill_w, pill_h), 2, border_radius=7)
                    pt = get_font(10, bold=True).render("CLICK -> SPIRIT DIVE!", True, (158, 255, 204))
                    pill.blit(pt, pt.get_rect(center=(pill_w // 2, pill_h // 2)))
                    surface.blit(pill, pill.get_rect(center=(bx, py_p)))
                elif self.loaded_bird.bird_key == "asta" and not is_asta_du and not self.dragging:
                    pulse_y = int(math.sin(self.loaded_bird.anim_time * 7.0) * 3.0)
                    pill_w, pill_h = 156, 20
                    py_p = ny - 22 + pulse_y
                    pill = pygame.Surface((pill_w, pill_h), pygame.SRCALPHA)
                    pygame.draw.rect(pill, (24, 6, 12, 232), (0, 0, pill_w, pill_h), border_radius=7)
                    pygame.draw.rect(pill, (252, 42, 64, 245), (0, 0, pill_w, pill_h), 2, border_radius=7)
                    pt = get_font(10, bold=True).render("CLICK -> DEVIL UNION!", True, (255, 118, 132))
                    pill.blit(pt, pt.get_rect(center=(pill_w // 2, pill_h // 2)))
                    surface.blit(pill, pill.get_rect(center=(bx, py_p)))
                elif self.loaded_bird.bird_key == "noelle" and not self.dragging:
                    pulse_y = int(math.sin(self.loaded_bird.anim_time * 6.8) * 3.0)
                    pill_txt = "CLICK -> 3 TRANSFORM CARDS!" if noelle_form == "normal" else "CLICK -> SWITCH FORM!"
                    pill_w, pill_h = (182 if noelle_form == "normal" else 148), 20
                    py_p = ny - 22 + pulse_y
                    pill = pygame.Surface((pill_w, pill_h), pygame.SRCALPHA)
                    bg_p = (8, 28, 58, 232) if noelle_form != "leviathan" else (12, 22, 54, 234)
                    bd_p = (255, 214, 78, 245) if noelle_form == "leviathan" else ((78, 250, 244, 245) if noelle_form == "undine" else (84, 222, 255, 245))
                    pygame.draw.rect(pill, bg_p, (0, 0, pill_w, pill_h), border_radius=7)
                    pygame.draw.rect(pill, bd_p, (0, 0, pill_w, pill_h), 2, border_radius=7)
                    pt = get_font(10, bold=True).render(pill_txt, True, (222, 250, 255) if noelle_form != "leviathan" else (255, 228, 118))
                    pill.blit(pt, pt.get_rect(center=(pill_w // 2, pill_h // 2)))
                    surface.blit(pill, pill.get_rect(center=(bx, py_p)))

    def draw_front(self, surface: pygame.Surface, cam_x: float) -> None:
        """Draw upgraded sculpted pouch, front elastic band, 3D front fork, and trajectory preview."""
        bx = SLINGSHOT_X - cam_x
        by = float(GROUND_Y)
        ax = SLINGSHOT_ANCHOR_X - cam_x
        ay = SLINGSHOT_ANCHOR_Y

        pouch_sx = self.pouch_pos[0] - cam_x
        pouch_sy = self.pouch_pos[1]
        pull_ratio = self.get_pull_ratio()
        f_tip = (self.front_fork_tip[0] - cam_x, self.front_fork_tip[1])
        b_tip = (self.back_fork_tip[0] - cam_x, self.back_fork_tip[1])
        skin = get_slingshot_skin(self.skin_key)
        titan_buff = self.launch_power_mult > 1.05

        pouch_edge: tuple[float, float] | None = None
        if self.dragging or self.loaded_bird is not None:
            dx = self.anchor[0] - self.pouch_pos[0]
            dy = self.anchor[1] - self.pouch_pos[1]
            dist = max(1.0, math.hypot(dx, dy))
            ux, uy = dx / dist, dy / dist
            r_off = (self.loaded_bird.radius * 0.94) if (self.dragging and self.loaded_bird) else 0.0
            pouch_edge = (pouch_sx - ux * r_off, pouch_sy - uy * r_off)

        draw_slingshot_front_layer(
            surface,
            bx,
            by,
            ax,
            ay,
            f_tip,
            b_tip,
            pouch_edge,
            pull_ratio,
            skin,
            anim_time=self.anim_time,
            scale=1.0,
            titan_buff=titan_buff,
        )

        # Dotted parabolic trajectory preview while aiming (extended Golden Sniper Sight with Titan Sling Tonic!)
        if self.dragging:
            n_dots = 48 if titan_buff else 34
            pts = self.compute_trajectory_points(num_dots=n_dots, dot_dt=0.050)
            n = max(1, len(pts))
            dot_col = GOLD if titan_buff else WHITE
            for i, (tx, ty) in enumerate(pts):
                sx = int(tx - cam_x)
                sy = int(ty)
                if -20 <= sx <= surface.get_width() + 20 and -20 <= sy <= surface.get_height() + 20:
                    fade = 1.0 - (i / n) * 0.70
                    rad = max(2, int(round(6.2 - (i / n) * 3.4)))
                    alpha = int(245 * fade)
                    dot = pygame.Surface((rad * 2 + 6, rad * 2 + 6), pygame.SRCALPHA)
                    c = rad + 3
                    pygame.draw.circle(dot, (24, 28, 38, int(alpha * 0.68)), (c, c), rad + 1)
                    pygame.draw.circle(dot, (*dot_col, alpha), (c, c), rad)
                    surface.blit(dot, (sx - c, sy - c))

            # Subtle pull power readout cleanly above the slingshot fork
            pct = int(round(pull_ratio * 100 * self.launch_power_mult))
            if pull_ratio >= 0.14:
                pwr_col = GOLD if (pct >= 85 or titan_buff) else WHITE
                lbl_pwr = f"TITAN POWER {pct}%" if titan_buff else f"POWER {pct}%"
                pwr = render_outlined_text(lbl_pwr, get_font(15, bold=True), pwr_col, outline_width=2)
                surface.blit(pwr, pwr.get_rect(center=(int(ax), int(ay - 48))))
