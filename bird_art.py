"""Procedural artwork renderer for the 32 extended Bird classes (Birds 19–50)."""

from __future__ import annotations

import math
import pygame

from constants import GOLD, WHITE


def shade_color(color: tuple[int, int, int], delta: int) -> tuple[int, int, int]:
    return (
        max(0, min(255, color[0] + delta)),
        max(0, min(255, color[1] + delta)),
        max(0, min(255, color[2] + delta)),
    )


def _draw_shaded_circle(
    img: pygame.Surface,
    mid: int,
    r: int,
    base: tuple[int, int, int],
    belly: tuple[int, int, int] | None,
    outline: tuple[int, int, int] = (22, 22, 28),
    alpha: int = 255,
    wing_flap: float = 0.0,
) -> None:
    deep = shade_color(base, -58)
    dark = shade_color(base, -28)
    light = shade_color(base, 44)
    spec = shade_color(base, 88)

    if alpha < 255:
        body_s = pygame.Surface((r * 2 + 8, r * 2 + 8), pygame.SRCALPHA)
        c = r + 4
        pygame.draw.circle(body_s, (*dark, alpha), (c, c), r)
        pygame.draw.circle(body_s, (*base, alpha), (c - 1, c - 1), int(r * 0.92))
        pygame.draw.ellipse(body_s, (*spec, min(255, alpha + 40)), (c - int(r * 0.52), c - int(r * 0.72), int(r * 0.64), int(r * 0.28)))
        pygame.draw.circle(body_s, (*outline, alpha), (c, c), r, 2)
        img.blit(body_s, (mid - c, mid - c))
        return

    pygame.draw.circle(img, deep, (mid, mid), r)
    pygame.draw.circle(img, dark, (mid - 1, mid - 1), int(r * 0.96))
    pygame.draw.circle(img, base, (mid - max(1, r // 11), mid - max(1, r // 10)), int(r * 0.90))
    pygame.draw.circle(img, shade_color(base, 20), (mid - int(r * 0.16), mid - int(r * 0.22)), int(r * 0.62))
    if belly is not None:
        bw = int(r * 1.32)
        bh = int(r * 0.76)
        mask = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (r + 2, r + 2), r - 1)
        b_surf = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
        b_local = pygame.Rect(r + 2 - bw // 2, r + 2 + int(r * 0.22), bw, bh)
        pygame.draw.ellipse(b_surf, (*shade_color(belly, -22), 255), b_local)
        pygame.draw.ellipse(b_surf, (*belly, 255), b_local.inflate(-2, -4))
        for ox in (-int(r * 0.34), 0, int(r * 0.34)):
            pygame.draw.circle(b_surf, (*belly, 255), (r + 2 + ox, b_local.y + 3), max(3, int(r * 0.18)))
        b_surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        img.blit(b_surf, (mid - r - 2, mid - r - 2))
    pygame.draw.ellipse(img, light, (mid - int(r * 0.60), mid - int(r * 0.79), int(r * 0.80), int(r * 0.34)))
    pygame.draw.ellipse(img, spec, (mid - int(r * 0.44), mid - int(r * 0.70), int(r * 0.38), int(r * 0.15)))
    pygame.draw.circle(img, WHITE, (mid - int(r * 0.32), mid - int(r * 0.64)), max(1, r // 10))
    pygame.draw.arc(img, light, (mid - r + 3, mid - r + 3, (r - 3) * 2, (r - 3) * 2), math.pi * 1.48, math.pi * 1.88, 2)
    pygame.draw.circle(img, outline, (mid, mid), r, 2)
    # Lush 3-plume articulated flapping wing along left flank!
    w = max(12, int(r * 0.84))
    h = max(8, int(r * 0.54))
    w_surf = pygame.Surface((w * 2 + 12, h * 2 + 12), pygame.SRCALPHA)
    mx, my = w_surf.get_width() // 2, w_surf.get_height() // 2
    for ox, oy, fw, fh, col_f in (
        (-int(w * 0.14), int(h * 0.16), int(w * 0.78), int(h * 0.54), shade_color(base, -48)),
        (-int(w * 0.06), 0, int(w * 0.94), int(h * 0.68), shade_color(base, 18)),
        (int(w * 0.04), -int(h * 0.14), int(w * 0.84), int(h * 0.56), shade_color(base, 38)),
    ):
        fr = pygame.Rect(mx - fw // 2 + ox, my - fh // 2 + oy, fw, fh)
        pygame.draw.ellipse(w_surf, col_f, fr)
        pygame.draw.ellipse(w_surf, outline, fr, 2)
    pygame.draw.ellipse(w_surf, shade_color(base, 64), (mx - int(w * 0.24), my - int(h * 0.34), max(5, int(w * 0.50)), max(3, int(h * 0.24))))
    rot_w = pygame.transform.rotate(w_surf, wing_flap) if abs(wing_flap) > 0.5 else w_surf
    lift_y = -int(wing_flap * 0.16)
    img.blit(rot_w, rot_w.get_rect(center=(mid - int(r * 0.58), mid + int(r * 0.20) + lift_y)))


def _draw_beak(
    img: pygame.Surface,
    x: int,
    y: int,
    length: int,
    height: int,
    top_col: tuple[int, int, int],
    open_mouth: bool = False,
) -> None:
    outline = (22, 22, 28)
    bot_col = shade_color(top_col, -44)
    gap = 3 if open_mouth else 0
    if open_mouth:
        pygame.draw.polygon(img, (124, 24, 32), [(x, y + 1), (x + int(length * 0.8), y + 2), (x + 2, y + height // 2 + gap)])
    upper = [(x, y - height // 2), (x + length, y + 1 - gap // 2), (x, y + 2 - gap // 2)]
    lower = [(x + 1, y + 1 + gap // 2), (x + int(length * 0.82), y + 3 + gap // 2), (x + 1, y + height // 2 + 2 + gap)]
    pygame.draw.polygon(img, top_col, upper)
    pygame.draw.line(img, shade_color(top_col, 48), (x + 2, y - height // 2 + 2), (x + int(length * 0.7), y - 1), 2)
    pygame.draw.polygon(img, bot_col, lower)
    pygame.draw.polygon(img, outline, upper, 2)
    pygame.draw.polygon(img, outline, lower, 2)


# Rich visual descriptor table for all 32 extended birds (19–50)
EXTRA_BIRD_STYLES: dict[str, dict] = {
    "azure":     {"body": (24, 134, 232),  "belly": (186, 234, 255), "beak": (252, 184, 36), "acc": "wave",       "eye": "normal",  "brow": (16, 72, 148)},
    "amber":     {"body": (228, 128, 28),  "belly": (252, 222, 168), "beak": (246, 178, 42), "acc": "grenade",    "eye": "normal",  "brow": (92, 42, 14)},
    "jade":      {"body": (34, 158, 108),  "belly": (192, 240, 214), "beak": (244, 186, 42), "acc": "ninja",      "eye": "fierce",  "brow": (18, 22, 28)},
    "cobalt":    {"body": (44, 78, 198),   "belly": (186, 206, 252), "beak": (188, 198, 214),"acc": "magnet",     "eye": "normal",  "brow": (24, 36, 98)},
    "scarlet":   {"body": (236, 56, 38),   "belly": (255, 204, 104), "beak": (255, 196, 44), "acc": "phoenix",    "eye": "glow_g",  "brow": (164, 22, 14)},
    "ivory":     {"body": (222, 236, 248), "belly": None,            "beak": (166, 198, 224),"acc": "ghost",      "eye": "glow_c",  "brow": None},
    "indigo":    {"body": (68, 46, 168),   "belly": (184, 174, 246), "beak": (232, 182, 62), "acc": "portal",     "eye": "glow_m",  "brow": (36, 22, 92)},
    "coral":     {"body": (242, 102, 86),  "belly": (255, 224, 212), "beak": (118, 132, 148),"acc": "pirate",     "eye": "eyepatch","brow": (48, 26, 24)},
    "olive":     {"body": (112, 132, 58),  "belly": (208, 218, 166), "beak": (238, 174, 36), "acc": "camo",       "eye": "normal",  "brow": (48, 62, 24)},
    "turquoise": {"body": (44, 206, 192),  "belly": (206, 252, 248), "beak": (252, 192, 48), "acc": "cyclone",    "eye": "normal",  "brow": (18, 108, 104)},
    "maroon":    {"body": (132, 32, 54),   "belly": (206, 152, 162), "beak": (212, 162, 46), "acc": "horns",      "eye": "fierce",  "brow": (36, 14, 20)},
    "mint":      {"body": (92, 232, 176),  "belly": (224, 255, 244), "beak": (255, 216, 102),"acc": "prism",      "eye": "glow_c",  "brow": (32, 132, 96)},
    "ochre":     {"body": (212, 164, 68),  "belly": (248, 232, 184), "beak": (236, 146, 28), "acc": "pharaoh",    "eye": "normal",  "brow": (92, 62, 18)},
    "plum":      {"body": (136, 52, 128),  "belly": (224, 176, 220), "beak": (238, 176, 54), "acc": "crescent",   "eye": "glow_m",  "brow": (58, 18, 56)},
    "steel":     {"body": (144, 156, 174), "belly": (208, 216, 228), "beak": (108, 118, 134),"acc": "anvil",      "eye": "fierce",  "brow": (42, 48, 58)},
    "ruby":      {"body": (214, 26, 72),   "belly": (255, 164, 186), "beak": (255, 196, 68), "acc": "gem",        "eye": "glow_r",  "brow": (102, 12, 34)},
    "sapphire":  {"body": (34, 96, 218),   "belly": (176, 214, 255), "beak": (146, 226, 255),"acc": "ice_visor",  "eye": "visor_c", "brow": None},
    "emerald":   {"body": (26, 156, 68),   "belly": (176, 242, 186), "beak": (242, 184, 42), "acc": "leaves",     "eye": "normal",  "brow": (14, 82, 32)},
    "topaz":     {"body": (246, 178, 26),  "belly": (255, 240, 174), "beak": (255, 132, 24), "acc": "spark",      "eye": "glow_g",  "brow": (128, 72, 12)},
    "bronze":    {"body": (176, 114, 56),  "belly": (232, 196, 154), "beak": (96, 102, 114), "acc": "cannon",     "eye": "goggles", "brow": None},
    "pearl":     {"body": (236, 232, 246), "belly": (255, 255, 255), "beak": (248, 184, 78), "acc": "pearl",      "eye": "normal",  "brow": (128, 116, 156)},
    "charcoal":  {"body": (58, 54, 62),    "belly": (118, 92, 84),   "beak": (255, 128, 32), "acc": "pyro",       "eye": "visor_o", "brow": None},
    "lavender":  {"body": (174, 132, 236), "belly": (234, 220, 255), "beak": (246, 192, 68), "acc": "psychic",    "eye": "glow_m",  "brow": (86, 52, 144)},
    "saffron":   {"body": (248, 196, 44),  "belly": (255, 242, 188), "beak": (228, 96, 36),  "acc": "sonic",      "eye": "normal",  "brow": (148, 78, 16)},
    "rose":      {"body": (232, 74, 122),  "belly": (255, 206, 222), "beak": (252, 186, 58), "acc": "heart",      "eye": "normal",  "brow": (132, 32, 68)},
    "slate":     {"body": (78, 88, 104),   "belly": (146, 158, 174), "beak": (232, 172, 42), "acc": "chain",      "eye": "fierce",  "brow": (28, 34, 44)},
    "copper":    {"body": (204, 104, 58),  "belly": (244, 198, 164), "beak": (182, 192, 206),"acc": "sawblade",   "eye": "fierce",  "brow": (94, 42, 18)},
    "neon":      {"body": (34, 224, 174),  "belly": (184, 255, 232), "beak": (242, 255, 68), "acc": "cyber",      "eye": "visor_n", "brow": None},
    "frost":     {"body": (212, 240, 255), "belly": (252, 255, 255), "beak": (244, 168, 46), "acc": "scarf",      "eye": "normal",  "brow": (52, 118, 176)},
    "magma":     {"body": (224, 68, 24),   "belly": (255, 194, 64),  "beak": (255, 214, 58), "acc": "volcano",    "eye": "glow_g",  "brow": (108, 22, 12)},
    "shadow":    {"body": (30, 26, 40),    "belly": (62, 54, 78),    "beak": (152, 144, 168),"acc": "reaper",     "eye": "glow_r",  "brow": (224, 34, 48)},
    "aether":    {"body": (246, 242, 228), "belly": (255, 248, 204), "beak": (255, 206, 54), "acc": "celestial",  "eye": "glow_g",  "brow": (216, 168, 34)},
}


def draw_extra_bird(
    img: pygame.Surface,
    bird_key: str,
    mid: int,
    r: int,
    state: dict,
) -> bool:
    """Render any of the 32 extended birds (19–50) onto img. Returns True if handled."""
    style = EXTRA_BIRD_STYLES.get(bird_key)
    if style is None:
        return False

    outline = (22, 22, 28)
    base = style["body"]
    belly = style["belly"]
    acc = style["acc"]
    war_cry = bool(state.get("war_cry", False))
    phasing = bool(state.get("phasing", False))
    wing_flap = float(state.get("wing_flap", 0.0))
    blink = bool(state.get("blink", False))
    dizzy = bool(state.get("dizzy", False))
    squint = float(state.get("squint", 0.0))
    anim_t = float(state.get("anim_t", 0.0))

    tail_wag = int(round(math.sin(anim_t * 8.0) * 3.0))
    crest_bob = int(round(math.sin(anim_t * 5.6) * 2.0))

    # --- 1. Back wings / back silhouettes ---
    if acc == "phoenix":
        # Live flapping blazing phoenix flame wings!
        wf = int(round(math.sin(anim_t * 11.0) * 5.0))
        pygame.draw.polygon(img, (255, 112, 24), [(mid - r + 2, mid), (mid - r - 18, mid - 15 + wf), (mid - r - 12, mid + 2), (mid - r - 16, mid + 12 - wf // 2)])
        pygame.draw.polygon(img, GOLD, [(mid - r + 2, mid + 1), (mid - r - 11, mid - 7 + wf), (mid - r - 8, mid + 6)])
    elif acc == "celestial":
        # Radiant pulsing golden angel wings & soft two-stage celestial glow
        gp = 1.0 + math.sin(anim_t * 5.0) * 0.06
        glow = pygame.Surface((r * 4, r * 4), pygame.SRCALPHA)
        pygame.draw.circle(glow, (255, 222, 76, 46), (r * 2, r * 2), int(r * 1.36 * gp))
        pygame.draw.circle(glow, (255, 240, 148, 78), (r * 2, r * 2), int(r * 1.18 * gp))
        img.blit(glow, (mid - r * 2, mid - r * 2))
        af = int(round(math.sin(anim_t * 7.5) * 4.5))
        pygame.draw.polygon(img, (255, 250, 224), [(mid - r + 2, mid), (mid - r - 18, mid - 14 + af), (mid - r - 14, mid + 2), (mid - r - 12, mid + 11 - af // 2)])
        pygame.draw.polygon(img, GOLD, [(mid - r + 2, mid), (mid - r - 18, mid - 14 + af), (mid - r - 14, mid + 2), (mid - r - 12, mid + 11 - af // 2)], 2)
    elif acc == "ninja":
        # Fluttering dual crimson ninja headband tails whipping in the wind!
        nw1 = int(round(math.sin(anim_t * 12.0) * 4.0))
        nw2 = int(round(math.cos(anim_t * 12.0) * 3.5))
        pygame.draw.polygon(img, (216, 36, 44), [(mid - r + 3, mid - 7), (mid - r - 17, mid - 13 + nw1), (mid - r - 12, mid - 4 + nw1 // 2)])
        pygame.draw.polygon(img, (186, 24, 34), [(mid - r + 3, mid - 4), (mid - r - 15, mid + 2 + nw2), (mid - r - 9, mid + 5 + nw2 // 2)])
    elif acc == "sawblade":
        # Continuously spinning circular sawblade crest (slow hum idle -> blazing hyper-RPM active!)
        ang_off = float(state.get("saw_spin", 0.0)) + anim_t * 4.2
        pts = []
        for i in range(16):
            a = ang_off + i * math.pi / 8.0
            rad = r + (8 if i % 2 == 0 else 2)
            pts.append((mid + math.cos(a) * rad, mid + math.sin(a) * rad))
        pygame.draw.polygon(img, (192, 202, 218), pts)
        pygame.draw.polygon(img, outline, pts, 2)
    else:
        # Lively animated dual-plume cosmic tail feathers!
        p_upper = [(mid - r + 2, mid - 2), (mid - r - 15, mid - 11 + tail_wag), (mid - r - 6, mid + 1 + tail_wag // 2)]
        p_lower = [(mid - r + 2, mid + 2), (mid - r - 12, mid + 7 + tail_wag // 2), (mid - r - 5, mid + 9)]
        pygame.draw.polygon(img, shade_color(base, -54), p_lower)
        pygame.draw.polygon(img, outline, p_lower, 1)
        pygame.draw.polygon(img, shade_color(base, -24), p_upper)
        pygame.draw.polygon(img, outline, p_upper, 1)

    # --- 2. Main Body ---
    if acc == "ghost":
        g_alpha = (135 if phasing else 198) + int(round(math.sin(anim_t * 5.0) * 22))
        _draw_shaded_circle(img, mid, r, base, None, alpha=max(90, min(235, g_alpha)))
        # Undulating spectral lower ghost wisps!
        for gi, ox in enumerate((-8, 0, 8)):
            gw = int(round(math.sin(anim_t * 8.0 + gi * 1.6) * 3.0))
            pygame.draw.circle(img, (206, 228, 246), (mid + ox, mid + r - 2 + gw), 5)
    elif acc == "gem":
        # Faceted ruby diamond/hexagon body with orbiting crystal shards & twinkling diamond glints!
        pts = [(mid + math.cos(math.pi / 6 + i * math.pi / 3) * r, mid + math.sin(math.pi / 6 + i * math.pi / 3) * r) for i in range(6)]
        pygame.draw.polygon(img, base, pts)
        pygame.draw.polygon(img, (255, 118, 152), [pts[3], pts[4], pts[5], (mid, mid)])
        pygame.draw.polygon(img, (255, 206, 222), [pts[4], pts[5], (mid - 2, mid - 3)])
        pygame.draw.polygon(img, outline, pts, 2)
        # Orbiting faceted ruby shards & twinkling diamond glints!
        for ri in range(3):
            ra = anim_t * 3.8 + ri * (math.tau / 3.0)
            rx_s = mid + int(math.cos(ra) * (r + 8))
            ry_s = mid + int(math.sin(ra) * (r + 5))
            pygame.draw.polygon(img, (255, 108, 148), [(rx_s, ry_s - 4), (rx_s + 3, ry_s), (rx_s, ry_s + 4), (rx_s - 3, ry_s)])
            pygame.draw.circle(img, WHITE, (rx_s, ry_s - 1), 1)
        g_phase = math.sin(anim_t * 6.5)
        gx = mid + (-int(r * 0.45) if g_phase >= 0 else int(r * 0.36))
        gy = mid + (-int(r * 0.48) if g_phase >= 0 else -int(r * 0.42))
        pygame.draw.line(img, WHITE, (gx - 4, gy), (gx + 4, gy), 2)
        pygame.draw.line(img, WHITE, (gx, gy - 4), (gx, gy + 4), 2)
    elif acc == "anvil":
        # Heavy square-shouldered armored steel body with sweeping metallic sheen!
        _draw_shaded_circle(img, mid, r, base, belly, wing_flap=wing_flap)
        glint_x = mid - r + int(((anim_t * 24.0) % (r * 2)))
        if mid - r + 5 < glint_x < mid + r - 5:
            pygame.draw.line(img, (238, 246, 255), (glint_x, mid - r + 5), (glint_x - 4, mid + 2), 2)
        for bx, by in ((mid - r + 6, mid - 5), (mid - r + 6, mid + 7), (mid + r - 8, mid + 7)):
            pygame.draw.circle(img, (56, 64, 76), (bx, by), 3)
            pygame.draw.circle(img, WHITE, (bx - 1, by - 1), 1)
    else:
        _draw_shaded_circle(img, mid, r, base, belly, alpha=145 if phasing else 255, wing_flap=wing_flap)

    # --- 3. Animated Signature Accessories / Crests / Headgear ---
    if acc == "wave":
        wv = int(round(math.sin(anim_t * 7.0) * 2.5))
        pts = [(mid - 10, mid - r + 3), (mid - 6 + wv, mid - r - 12), (mid + 8 + wv, mid - r - 14), (mid + 12 + wv // 2, mid - r - 5), (mid + 2, mid - r - 4), (mid + 6, mid - r + 3)]
        pygame.draw.polygon(img, (132, 226, 255), pts)
        pygame.draw.polygon(img, WHITE, [(mid - 4 + wv, mid - r - 10), (mid + 8 + wv, mid - r - 12), (mid + 10 + wv // 2, mid - r - 7)])
        pygame.draw.polygon(img, (18, 86, 168), pts, 2)
        # Jumping sea-foam droplets!
        dp = (anim_t * 2.2) % 1.0
        pygame.draw.circle(img, WHITE, (mid + 12 + int(dp * 6), mid - r - 10 - int(math.sin(dp * math.pi) * 7)), 2)
    elif acc == "grenade":
        pygame.draw.circle(img, GOLD, (mid, mid - r - 9 + crest_bob // 2), 6, 2)
        pygame.draw.rect(img, (72, 78, 88), (mid - 4, mid - r - 4, 8, 6))
        pygame.draw.line(img, (68, 42, 24), (mid - r + 4, mid - 8), (mid + 6, mid + r - 4), 4)
        # Live flickering ignition spark on grenade pin!
        if math.sin(anim_t * 18.0) > -0.2:
            pygame.draw.circle(img, (255, 134, 34), (mid + 5, mid - r - 13), 3)
            pygame.draw.circle(img, (255, 246, 148), (mid + 5, mid - r - 13), 1)
    elif acc == "ninja":
        pygame.draw.rect(img, (216, 36, 44), (mid - r + 1, mid - int(r * 0.52), (r - 1) * 2, 7), border_radius=2)
        pygame.draw.rect(img, (192, 204, 218), (mid - 4, mid - int(r * 0.52), 11, 7), border_radius=1)
        pygame.draw.rect(img, outline, (mid - 4, mid - int(r * 0.52), 11, 7), 1)
    elif acc == "magnet":
        pygame.draw.arc(img, (226, 42, 46), (mid - 11, mid - r - 15, 22, 22), 0.0, math.pi, 5)
        pygame.draw.rect(img, (214, 224, 238), (mid - 11, mid - r - 4, 5, 6))
        pygame.draw.rect(img, (214, 224, 238), (mid + 6, mid - r - 4, 5, 6))
        # Pulsing cyan magnetic field wave rippling over horseshoe poles!
        mp = (anim_t * 2.4) % 1.0
        mr = int(11 + mp * 10)
        pygame.draw.arc(img, (124, 218, 255), (mid - mr, mid - r - mr - 4, mr * 2, mr * 2), 0.25, math.pi - 0.25, 2)
    elif acc == "phoenix":
        pf = int(round(math.sin(anim_t * 14.0) * 3.0))
        crest = [(mid - 8, mid - r + 3), (mid - 14 + pf, mid - r - 14), (mid, mid - r - 6), (mid + 4 - pf, mid - r - 19 - abs(pf // 2)), (mid + 11, mid - r + 3)]
        pygame.draw.polygon(img, (255, 198, 44), crest)
        pygame.draw.polygon(img, (176, 42, 16), crest, 2)
    elif acc == "portal":
        # Pulsing rotating arcane warp ring + orbiting cyan spark!
        pw = 24 + int(round(math.sin(anim_t * 6.5) * 4))
        pygame.draw.ellipse(img, (164, 96, 255), (mid - pw // 2, mid - r - 13, pw, 10), 3)
        pygame.draw.ellipse(img, (112, 244, 255), (mid - pw // 3, mid - r - 11, max(8, (pw * 2) // 3), 6), 2)
        pa = anim_t * 7.0
        pygame.draw.circle(img, WHITE, (mid + int(math.cos(pa) * 12), mid - r - 8 + int(math.sin(pa) * 4)), 2)
    elif acc == "pirate":
        pygame.draw.arc(img, (44, 38, 48), (mid - r, mid - r - 2, r * 2, r), 0.0, math.pi, 9)
        pygame.draw.circle(img, WHITE, (mid + 2, mid - r + 5), 3)
        if math.sin(anim_t * 5.0) > 0.45:
            pygame.draw.circle(img, GOLD, (mid - 7, mid - r + 4), 2)
    elif acc == "camo":
        pygame.draw.ellipse(img, (68, 86, 42), (mid - r, mid - r - 4, r * 2, int(r * 0.72)))
        pygame.draw.ellipse(img, (38, 48, 22), (mid - r, mid - r - 4, r * 2, int(r * 0.72)), 2)
        pygame.draw.line(img, (46, 58, 28), (mid - r + 2, mid - int(r * 0.44)), (mid + r - 2, mid - int(r * 0.44)), 3)
        # Swaying tactical helmet leaf sprig!
        ls = int(round(math.sin(anim_t * 6.0) * 3.0))
        pygame.draw.ellipse(img, (118, 176, 58), (mid - 4 + ls, mid - r - 13, 9, 6))
    elif acc == "cyclone":
        # Rapidly swirling 3-ring tornado funnel swaying left/right!
        for i, w_s in enumerate((18, 13, 8)):
            sw = int(round(math.sin(anim_t * 14.0 + i * 1.4) * (4 - i)))
            pygame.draw.ellipse(img, (212, 252, 255), (mid - w_s // 2 + sw, mid - r - 15 + i * 4, w_s, 5), 2)
    elif acc == "horns":
        pygame.draw.arc(img, (238, 222, 186), (mid - r - 9, mid - r - 8, 18, 22), math.pi * 0.2, math.pi * 1.4, 5)
        pygame.draw.arc(img, (238, 222, 186), (mid + r - 9, mid - r - 8, 18, 22), -math.pi * 0.4, math.pi * 0.8, 5)
        # Animated bull snort steam puff!
        hp = (anim_t * 1.8) % 1.0
        pygame.draw.circle(img, (238, 236, 236), (mid + r + 5 + int(hp * 8), mid + 1 - int(hp * 10)), max(2, int(4 - hp * 2.5)))
    elif acc == "prism":
        # Cycling rainbow spectrum prism crest!
        tri = [(mid, mid - r - 16), (mid + 10, mid - r + 2), (mid - 10, mid - r + 2)]
        pygame.draw.polygon(img, (224, 255, 248), tri)
        ph = anim_t * 4.5
        c_a = (int(160 + 95 * math.sin(ph)), int(160 + 95 * math.sin(ph + 2.1)), int(160 + 95 * math.sin(ph + 4.2)))
        c_b = (int(160 + 95 * math.sin(ph + 2.5)), int(160 + 95 * math.sin(ph + 4.6)), int(160 + 95 * math.sin(ph + 0.5)))
        pygame.draw.line(img, c_a, (mid - 6, mid - r), (mid, mid - r - 12), 2)
        pygame.draw.line(img, c_b, (mid + 6, mid - r), (mid, mid - r - 12), 2)
        pygame.draw.polygon(img, (42, 138, 118), tri, 2)
    elif acc == "pharaoh":
        pygame.draw.polygon(img, GOLD, [(mid - 13, mid - r + 5), (mid - 10, mid - r - 12), (mid + 10, mid - r - 12), (mid + 13, mid - r + 5)])
        for sy_p in (-9, -5, -1):
            pygame.draw.line(img, (34, 88, 196), (mid - 10, mid - r + sy_p), (mid + 10, mid - r + sy_p), 2)
        pygame.draw.polygon(img, outline, [(mid - 13, mid - r + 5), (mid - 10, mid - r - 12), (mid + 10, mid - r - 12), (mid + 13, mid - r + 5)], 2)
        # Pulsing emerald forehead jewel!
        jr = 3 + (1 if math.sin(anim_t * 6.0) > 0.2 else 0)
        pygame.draw.circle(img, (62, 246, 152), (mid, mid - r - 4), jr)
    elif acc == "crescent":
        cb = int(round(math.sin(anim_t * 4.5) * 2.0))
        pygame.draw.circle(img, (238, 182, 255), (mid, mid - r - 9 + cb), 8)
        pygame.draw.circle(img, (136, 52, 128), (mid + 4, mid - r - 11 + cb), 6)
        # Orbiting anti-gravity starlets!
        for ci in range(2):
            ca = anim_t * 4.0 + ci * math.pi
            pygame.draw.circle(img, WHITE, (mid + int(math.cos(ca) * 14), mid - r - 9 + int(math.sin(ca) * 5)), 2)
    elif acc == "leaves":
        for li, (lx, ly) in enumerate(((-8, -r - 7), (0, -r - 12), (8, -r - 7))):
            sw = int(round(math.sin(anim_t * 6.5 + li * 1.1) * 2.5))
            pygame.draw.ellipse(img, (72, 218, 92), (mid + lx - 5 + sw, mid + ly, 10, 12))
            pygame.draw.ellipse(img, (18, 92, 34), (mid + lx - 5 + sw, mid + ly, 10, 12), 2)
    elif acc == "spark":
        pygame.draw.lines(img, (255, 248, 108), False, [(mid - 6, mid - r + 2), (mid - 11, mid - r - 12), (mid - 4, mid - r - 8)], 3)
        pygame.draw.lines(img, (255, 248, 108), False, [(mid + 6, mid - r + 2), (mid + 11, mid - r - 12), (mid + 4, mid - r - 8)], 3)
        # Crackling EMP lightning arc jumping between twin rods!
        if math.sin(anim_t * 22.0) > -0.2:
            zy = mid - r - 11 + int(math.sin(anim_t * 40.0) * 3)
            pygame.draw.lines(img, (136, 244, 255), False, [(mid - 10, mid - r - 11), (mid, zy), (mid + 10, mid - r - 11)], 2)
    elif acc == "cannon":
        pygame.draw.rect(img, (62, 68, 78), (mid - 6, mid - r - 10, 20, 10), border_radius=3)
        pygame.draw.rect(img, GOLD, (mid - 4, mid - r - 10, 4, 10))
        pygame.draw.rect(img, outline, (mid - 6, mid - r - 10, 20, 10), 2, border_radius=3)
        # Rising white cannon smoke wisp from muzzle!
        sm_p = (anim_t * 1.5) % 1.0
        pygame.draw.circle(img, (226, 230, 236), (mid + 15 + int(sm_p * 7), mid - r - 6 - int(sm_p * 11)), max(2, int(4.5 - sm_p * 2.5)))
    elif acc == "pearl":
        # Gently orbiting luminous pearls floating above head!
        for pi in range(3):
            pa = anim_t * 3.2 + pi * (math.tau / 3.0)
            px_o = int(math.cos(pa) * 11)
            py_o = -r - 8 + int(math.sin(pa) * 4)
            pygame.draw.circle(img, WHITE, (mid + px_o, mid + py_o), 4)
            pygame.draw.circle(img, (162, 148, 204), (mid + px_o, mid + py_o), 4, 1)
    elif acc == "psychic":
        # Expanding telekinetic mind-wave rings!
        pp = (anim_t * 2.2) % 1.0
        rw = int(14 + pp * 18)
        rh = int(5 + pp * 6)
        pygame.draw.ellipse(img, (238, 152, 255), (mid - rw // 2, mid - r - 11 - int(pp * 6), rw, rh), 2)
        pygame.draw.circle(img, (255, 198, 255), (mid + 3, mid - int(r * 0.56)), 4)
        pygame.draw.circle(img, (124, 24, 186), (mid + 3, mid - int(r * 0.56)), 2)
    elif acc == "sonic":
        # Continuously expanding golden soundwave arcs!
        for s_i in range(2):
            sp = (anim_t * 2.6 + s_i * 0.5) % 1.0
            rad_s = int(6 + sp * 13)
            pygame.draw.arc(img, (255, 244, 148), (mid - rad_s, mid - r - rad_s - 2, rad_s * 2, rad_s * 2), 0.4, math.pi - 0.4, 2)
    elif acc == "heart":
        # Beating heart crest + rising mini heart sparkle!
        hb = 1 if math.sin(anim_t * 8.0) > 0.35 else 0
        pygame.draw.circle(img, (255, 118, 168), (mid - 4, mid - r - 8), 5 + hb)
        pygame.draw.circle(img, (255, 118, 168), (mid + 4, mid - r - 8), 5 + hb)
        pygame.draw.polygon(img, (255, 118, 168), [(mid - 9 - hb, mid - r - 6), (mid + 9 + hb, mid - r - 6), (mid, mid - r + 3 + hb)])
        hp = (anim_t * 1.4) % 1.0
        pygame.draw.circle(img, (255, 196, 224), (mid + int(math.sin(anim_t * 5.0) * 6), mid - r - 12 - int(hp * 10)), 2)
    elif acc == "chain":
        # Swinging iron wrecking-chain link!
        cs = int(round(math.sin(anim_t * 6.5) * 4.0))
        pygame.draw.ellipse(img, (162, 172, 188), (mid - 6 + cs, mid - r - 14, 12, 14), 3)
        pygame.draw.circle(img, (108, 118, 134), (mid + cs // 2, mid - r - 1), 4)
    elif acc == "scarf":
        # Cozy crimson arctic scarf with wind-fluttering tail & falling micro-snowflakes!
        sw = int(round(math.sin(anim_t * 9.5) * 4.0))
        pygame.draw.arc(img, (226, 48, 62), (mid - r + 1, mid - 2, (r - 1) * 2, r + 4), math.pi + 0.25, math.tau - 0.25, 6)
        pygame.draw.polygon(img, (226, 48, 62), [(mid - 10, mid + r - 3), (mid - 18 + sw, mid + r + 8), (mid - 7 + sw // 2, mid + r + 7)])
        fp = (anim_t * 1.6) % 1.0
        pygame.draw.circle(img, WHITE, (mid + 12, mid - r - 10 + int(fp * 18)), 2)
    elif acc == "volcano":
        pygame.draw.polygon(img, (68, 44, 42), [(mid - 11, mid - r + 4), (mid - 7, mid - r - 9), (mid + 7, mid - r - 9), (mid + 11, mid - r + 4)])
        vp = int(round(math.sin(anim_t * 12.0) * 1.5))
        pygame.draw.circle(img, (255, 148, 32), (mid, mid - r - 10), 6 + vp)
        pygame.draw.circle(img, (255, 236, 112), (mid, mid - r - 11), max(2, 3 + vp))
        # Bubbling erupting lava droplet popping from crater!
        ep = (anim_t * 2.4) % 1.0
        pygame.draw.circle(img, (255, 182, 48), (mid + int(math.sin(anim_t * 3.0) * 6), mid - r - 12 - int(math.sin(ep * math.pi) * 9)), 2)
    elif acc == "pyro":
        # Rising embers above Charcoal's smoky crown!
        for ei in range(2):
            ep = (anim_t * 2.0 + ei * 0.5) % 1.0
            pygame.draw.circle(img, (255, 142, 36) if ei == 0 else (255, 224, 92), (mid - 6 + ei * 12 + int(math.sin(anim_t * 8.0 + ei) * 3), mid - r - 3 - int(ep * 14)), 2)
    elif acc == "ice_visor":
        # Drifting frost crystals around Sapphire's cryo crown!
        for fi in range(2):
            fa = anim_t * 3.8 + fi * math.pi
            fx_i = mid + int(math.cos(fa) * (r + 7))
            fy_i = mid - r - 5 + int(math.sin(fa) * 4)
            pygame.draw.circle(img, (196, 246, 255), (fx_i, fy_i), 2)
    elif acc == "cyber":
        # Orbiting neon-green plasma ring above Neon's head!
        na = anim_t * 6.2
        pygame.draw.ellipse(img, (86, 255, 212), (mid - 11, mid - r - 11, 22, 7), 2)
        pygame.draw.circle(img, (238, 255, 92), (mid + int(math.cos(na) * 11), mid - r - 8 + int(math.sin(na) * 3)), 3)
    elif acc == "reaper":
        hood = [(mid - r - 2, mid + 3), (mid - r - 5, mid - 12), (mid - 4, mid - r - 14 + crest_bob // 2), (mid + r + 2, mid - 8), (mid + r - 2, mid + 2)]
        pygame.draw.polygon(img, (22, 18, 32), hood)
        pygame.draw.polygon(img, (118, 38, 138), hood, 2)
        # Orbiting dark-crimson reaper wisp!
        ra = anim_t * 4.8
        pygame.draw.circle(img, (228, 42, 68), (mid + int(math.cos(ra) * (r + 7)), mid - 4 + int(math.sin(ra) * 8)), 3)
    elif acc == "celestial":
        # Floating bobbing golden halo + orbiting starlight sparkles!
        hb = int(round(math.sin(anim_t * 4.8) * 2.5))
        pygame.draw.ellipse(img, GOLD, (mid - 14, mid - r - 16 + hb, 28, 9), 3)
        pygame.draw.ellipse(img, WHITE, (mid - 11, mid - r - 15 + hb, 22, 6), 1)
        for si in range(2):
            sa = anim_t * 3.6 + si * math.pi
            sx_s = mid + int(math.cos(sa) * (r + 8))
            sy_s = mid - 6 + int(math.sin(sa) * 10)
            pygame.draw.circle(img, GOLD, (sx_s, sy_s), 3)
            pygame.draw.circle(img, WHITE, (sx_s, sy_s), 1)

    # --- 4. Eyes / Animated Scanning Visors / Eyepatch ---
    eye_mode = style["eye"]
    er = max(4, int(r * 0.25))
    if eye_mode in ("visor_c", "visor_o", "visor_n"):
        vcol = (98, 224, 255) if eye_mode == "visor_c" else ((255, 118, 28) if eye_mode == "visor_o" else (142, 255, 62))
        visor = pygame.Rect(mid - 7, mid - 9, int(r * 1.15), 11)
        pygame.draw.rect(img, vcol, visor, border_radius=5)
        pygame.draw.line(img, WHITE, (visor.x + 3, visor.y + 3), (visor.right - 4, visor.y + 3), 2)
        # Animated scanning bright beam dot sweeping across visor!
        scan_x = visor.x + 4 + int((0.5 + 0.5 * math.sin(anim_t * 6.5)) * max(1, visor.w - 8))
        pygame.draw.circle(img, WHITE, (scan_x, visor.centery), 3)
        pygame.draw.rect(img, outline, visor, 2, border_radius=5)
    elif eye_mode == "goggles":
        for gx in (mid - 1, mid + int(r * 0.46)):
            pygame.draw.circle(img, (198, 146, 44), (gx, mid - 2), er + 2)
            pygame.draw.circle(img, outline, (gx, mid - 2), er + 2, 2)
            pygame.draw.circle(img, (238, 248, 255), (gx, mid - 2), er)
            pygame.draw.circle(img, outline, (gx + 1, mid - 2), max(2, er // 2))
    else:
        sclera = WHITE
        iris = (20, 22, 28)
        if eye_mode == "glow_g":
            sclera, iris = (255, 244, 158), (196, 78, 14)
        elif eye_mode == "glow_c":
            sclera, iris = (212, 252, 255), (22, 118, 186)
        elif eye_mode == "glow_m":
            sclera, iris = (255, 218, 255), (156, 22, 188)
        elif eye_mode == "glow_r":
            sclera, iris = (255, 76, 76), (255, 232, 128)

        for idx_e, ex in enumerate((mid - 1, mid + int(r * 0.45))):
            if eye_mode == "eyepatch" and idx_e == 0:
                pygame.draw.line(img, outline, (mid - r + 2, mid - 8), (mid + 8, mid - 12), 2)
                pygame.draw.circle(img, (28, 28, 34), (ex, mid - 2), er + 1)
            elif blink and not dizzy:
                pygame.draw.arc(img, outline, (ex - er, mid - 4, er * 2, 7), 0.15, math.pi - 0.15, 2)
            else:
                pygame.draw.circle(img, sclera, (ex, mid - 2), er)
                pygame.draw.circle(img, outline, (ex, mid - 2), er, 1)
                if dizzy:
                    d = max(2, er - 2)
                    pygame.draw.line(img, outline, (ex - d, mid - 2 - d), (ex + d, mid - 2 + d), 2)
                    pygame.draw.line(img, outline, (ex - d, mid - 2 + d), (ex + d, mid - 2 - d), 2)
                else:
                    pygame.draw.circle(img, iris, (ex + 2, mid - 2), max(2, int(er * 0.48)))
                    pygame.draw.circle(img, WHITE, (ex + 1, mid - 3), max(1, er // 4))
                    pygame.draw.circle(img, WHITE, (ex + 3, mid - 1), 1)
                    if squint > 0.22:
                        pygame.draw.rect(img, outline, (ex - er, mid - 2 - er, er * 2, max(2, int(er * min(0.75, squint * 0.72)))))

    brow_col = style["brow"]
    if brow_col is not None:
        w_b = 4 if eye_mode == "fierce" else 3
        pygame.draw.line(img, brow_col, (mid - 11, mid - 12), (mid + 4, mid - 5), w_b)
        pygame.draw.line(img, brow_col, (mid + 16, mid - 12), (mid + 5, mid - 5), w_b)

    # --- 5. Articulated Beak ---
    _draw_beak(img, mid + 4, mid + 5, r + 4, 10, style["beak"], open_mouth=war_cry)
    return True
