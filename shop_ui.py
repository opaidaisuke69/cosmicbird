"""Cosmic Birds Shop UI: 50 Buyable Slingshot Skins (Gold), Buff/Debuff Potions (Gold) & 0.5% Emerald Collab Wheel!"""

from __future__ import annotations

import math
import pygame

from birds import draw_bird_artwork
from constants import (
    GOLD,
    GOLD_DARK,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    UI_BLUE,
    UI_GREEN,
    UI_RED,
    WHITE,
    get_font,
    render_outlined_text,
)
from shop_data import (
    BUFF_POTIONS,
    COLLAB_CHARACTER_INFO,
    DEBUFF_POTIONS,
    GACHA_PITY_MAX,
    POTIONS,
    WHEEL_SEGMENTS,
    WHEEL_SPIN10_COST_EMERALDS,
    WHEEL_SPIN_COST_EMERALDS,
    draw_emerald_gem,
    draw_gold_coin,
    draw_potion_flask,
)
from slingshot_skins import SLINGSHOT_SKINS, draw_slingshot_skin_preview, get_slingshot_skin
from ui import (
    Button,
    draw_godly_backdrop,
    draw_golden_card,
    draw_golden_corner_filigree,
    draw_panel,
    draw_rotating_halo,
    draw_star,
)


def draw_currency_wallet(
    surface: pygame.Surface,
    x: int,
    y: int,
    gold: int,
    emeralds: int,
    anim_time: float = 0.0,
    compact: bool = False,
) -> pygame.Rect:
    """Draw a sleek forged-gold unified Gold + Emerald wallet pill at (x, y)."""
    pw = 252 if compact else 284
    ph = 36 if compact else 42
    rect = pygame.Rect(x, y, pw, ph)
    draw_golden_card(surface, rect, (36, 28, 52), (18, 14, 30), border_col=GOLD, hovered=False, anim_time=anim_time, radius=13, alpha=238)

    gx = rect.x + (18 if compact else 22)
    cy = rect.centery
    draw_gold_coin(surface, gx, cy, radius=9.5 if compact else 11.0, anim_time=anim_time)
    gf = get_font(14 if compact else 16, bold=True)
    gt = render_outlined_text(f"{gold:,}", gf, GOLD, outline_width=1)
    surface.blit(gt, (gx + 15, cy - gt.get_height() // 2))

    div_x = rect.x + int(pw * 0.54)
    pygame.draw.line(surface, (148, 116, 46), (div_x, rect.y + 7), (div_x, rect.bottom - 7), 1)

    ex = div_x + (18 if compact else 20)
    draw_emerald_gem(surface, ex, cy, radius=9.5 if compact else 11.0, anim_time=anim_time)
    et = render_outlined_text(f"{emeralds:,}", gf, (96, 255, 174), outline_width=1)
    surface.blit(et, (ex + 15, cy - et.get_height() // 2))
    return rect


def draw_shop_screen(
    surface: pygame.Surface,
    *,
    active_tab: str,
    skin_page: int,
    selected_skin_key: str,
    owned_slingshots: list[str],
    equipped_slingshot: str,
    potions: dict[str, int],
    unlocked_limited: list[str],
    campaign_champion: str | None,
    gold: int,
    emeralds: int,
    wheel_angle: float,
    wheel_spinning: bool,
    wheel_last_msg: str,
    wheel_last_jackpot: bool,
    wheel_spins: int,
    shop_flash_msg: str,
    anim_time: float,
    mouse_pos: tuple[int, int],
    potion_page: int = 0,
    debuff_page: int = 0,
    pity_counter: int = 0,
    collab_selector_tickets: int = 0,
    pull_cards: list[dict] | None = None,
) -> list[Button]:
    """Render the Godly Golden 3-tab Cosmic Shop (50 Slingshots | Buff/Debuff Potions | 0.5% Emerald Collab Wheel)."""
    tab_acc = GOLD if active_tab == "slingshots" else ((82, 248, 162) if active_tab == "potions" else (196, 118, 255))
    draw_godly_backdrop(surface, anim_time, accent=tab_acc, ray_center=(640, 74), stars=26, darkness=218)

    buttons: list[Button] = []

    # --- TOP HEADER BAR ---
    back_btn = Button(pygame.Rect(24, 16, 124, 42), "< BACK", color=(84, 82, 116), font_size=16, action="shop_close")
    back_btn.draw(surface, mouse_pos, anim_time=anim_time)
    buttons.append(back_btn)

    title = render_outlined_text("COSMIC SHOP", get_font(30, bold=True), GOLD, outline_color=(28, 14, 6), outline_width=3)
    surface.blit(title, (166, 17))

    # 3 Forged Navigation Tabs centered cleanly!
    tab_specs = [
        ("slingshots", "SLINGSHOTS (50)", (226, 146, 32)),
        ("potions", f"POTIONS ({len(POTIONS)})", (48, 172, 98)),
        ("wheel", "CARD PULLS (0.5%)", (162, 62, 224)),
    ]
    tx = 398
    for t_key, t_lbl, t_col in tab_specs:
        is_act = active_tab == t_key
        tw = 192 if t_key == "potions" else (186 if t_key == "wheel" else 166)
        tb = Button(
            pygame.Rect(tx, 16, tw, 42),
            t_lbl,
            color=t_col if is_act else (42, 40, 68),
            font_size=13,
            action=f"shop_tab:{t_key}",
            shine=is_act,
        )
        tb.draw(surface, mouse_pos, anim_time=anim_time)
        if is_act:
            pygame.draw.rect(surface, (255, 248, 198), tb.rect.move(0, -2 if tb.hovered else 0), 2, border_radius=11)
        buttons.append(tb)
        tx += tw + 10

    # Top-right Forged Gold & Emerald Currency Wallet
    draw_currency_wallet(surface, SCREEN_WIDTH - 304, 16, gold, emeralds, anim_time=anim_time, compact=False)

    # Subtle transient feedback toast right below top bar if present
    if shop_flash_msg:
        ft = render_outlined_text(shop_flash_msg, get_font(14, bold=True), (146, 255, 192), outline_width=2)
        surface.blit(ft, ft.get_rect(center=(SCREEN_WIDTH // 2, 74)))

    # ==================================================================
    # TAB 1: 50 BUYABLE SLINGSHOT SKINS (GOLD)
    # ==================================================================
    if active_tab == "slingshots":
        per_page = 10
        num_pages = max(1, (len(SLINGSHOT_SKINS) + per_page - 1) // per_page)
        p_idx = skin_page % num_pages
        page_skins = SLINGSHOT_SKINS[p_idx * per_page : (p_idx + 1) * per_page]

        # Left 2x5 Forged Gold Slingshot Gallery Grid
        grid_x0, grid_y0 = 26, 88
        cw, ch, gx, gy = 160, 260, 12, 14
        for idx, sk in enumerate(page_skins):
            row = idx // 5
            col = idx % 5
            rect = pygame.Rect(grid_x0 + col * (cw + gx), grid_y0 + row * (ch + gy), cw, ch)
            hov = rect.collidepoint(mouse_pos)
            is_sel = sk["key"] == selected_skin_key
            is_eq = sk["key"] == equipped_slingshot
            is_own = sk["key"] in owned_slingshots

            bd_col = GOLD if is_sel else ((82, 248, 152) if is_eq else (sk["tier_color"] if hov else (126, 108, 72)))
            dr = draw_golden_card(
                surface,
                rect,
                (40, 32, 62) if (is_sel or hov) else (28, 24, 46),
                (18, 14, 32),
                border_col=bd_col,
                hovered=hov,
                anim_time=anim_time + idx * 0.2,
                shine=(is_sel or is_eq),
                radius=14,
                alpha=236 if (hov or is_sel) else 222,
            )

            # Tier & index top strip
            id_t = get_font(10, bold=True).render(f"#{sk['id'] + 1:02d} • {sk['tier']}", True, sk["tier_color"])
            surface.blit(id_t, (dr.x + 10, dr.y + 8))

            # Animated miniature slingshot preview!
            draw_slingshot_skin_preview(surface, dr.centerx, dr.y + 170, sk["key"], anim_time=anim_time + idx * 0.25, scale=0.66)

            # Skin name (auto-fit font so all 50 names render in full without clipping!)
            nm_fs = 12
            nm_s = render_outlined_text(sk["name"], get_font(nm_fs, bold=True), WHITE, outline_width=1)
            while nm_s.get_width() > dr.w - 12 and nm_fs > 9:
                nm_fs -= 1
                nm_s = render_outlined_text(sk["name"], get_font(nm_fs, bold=True), WHITE, outline_width=1)
            surface.blit(nm_s, nm_s.get_rect(center=(dr.centerx, dr.y + 204)))

            # Status / Price pill at bottom
            pill_r = pygame.Rect(dr.x + 12, dr.bottom - 38, dr.w - 24, 28)
            if is_eq:
                pygame.draw.rect(surface, (28, 146, 78), pill_r, border_radius=8)
                pygame.draw.rect(surface, (152, 255, 192), pill_r, 1, border_radius=8)
                pt = get_font(12, bold=True).render("EQUIPPED", True, WHITE)
                surface.blit(pt, pt.get_rect(center=pill_r.center))
            elif is_own:
                pygame.draw.rect(surface, (42, 108, 186), pill_r, border_radius=8)
                pygame.draw.rect(surface, GOLD, pill_r, 1, border_radius=8)
                pt = get_font(12, bold=True).render("OWNED • EQUIP", True, WHITE)
                surface.blit(pt, pt.get_rect(center=pill_r.center))
            else:
                can_buy = gold >= sk["price"]
                pygame.draw.rect(surface, (72, 54, 18) if can_buy else (52, 24, 30), pill_r, border_radius=8)
                pygame.draw.rect(surface, GOLD if can_buy else (156, 68, 72), pill_r, 1, border_radius=8)
                draw_gold_coin(surface, pill_r.x + 16, pill_r.centery, radius=7.5, anim_time=anim_time)
                pt = get_font(12, bold=True).render(f"{sk['price']:,} G", True, GOLD if can_buy else (238, 128, 128))
                surface.blit(pt, (pill_r.x + 28, pill_r.centery - pt.get_height() // 2))

            buttons.append(Button(rect, "", action=f"shop_select_skin:{sk['key']}"))

        # Right-Side Big Animated Slingshot Studio Preview!
        studio = pygame.Rect(888, 88, 366, 534)
        sel_sk = get_slingshot_skin(selected_skin_key)
        draw_golden_card(surface, studio, (30, 24, 52), (14, 10, 26), border_col=sel_sk["tier_color"], hovered=False, anim_time=anim_time, radius=18, alpha=240)
        draw_golden_corner_filigree(surface, studio, color=GOLD, size=14)

        hdr_st = render_outlined_text(f"SKIN #{sel_sk['id'] + 1:02d} / 50", get_font(14, bold=True), sel_sk["tier_color"], outline_width=1)
        nm_st = render_outlined_text(sel_sk["name"].upper(), get_font(21, bold=True), WHITE, outline_width=2)
        surface.blit(hdr_st, hdr_st.get_rect(center=(studio.centerx, studio.y + 24)))
        surface.blit(nm_st, nm_st.get_rect(center=(studio.centerx, studio.y + 52)))

        # Celestial Pedestal showcase stage with rotating halo!
        stage_r = pygame.Rect(studio.x + 22, studio.y + 76, studio.w - 44, 294)
        pygame.draw.rect(surface, (14, 16, 36), stage_r, border_radius=16)
        pygame.draw.rect(surface, GOLD, stage_r, 1, border_radius=16)
        draw_rotating_halo(surface, stage_r.centerx, stage_r.centery - 6, 108, color=sel_sk["tier_color"], anim_time=anim_time, spokes=12, speed=0.55)
        pygame.draw.rect(surface, (42, 118, 48), (stage_r.x + 10, stage_r.bottom - 34, stage_r.w - 20, 24), border_radius=8)
        draw_slingshot_skin_preview(surface, stage_r.centerx, stage_r.bottom - 26, sel_sk["key"], anim_time=anim_time, scale=1.24)

        # Specs & Collection counter
        own_cnt = len(owned_slingshots)
        st_lbl = sel_sk["style"].replace("_", " ").title()
        ef_lbl = sel_sk["effect"].replace("_", " ").title()
        s_info = get_font(13, bold=True).render(f"Tier: {sel_sk['tier']}  •  Frame: {st_lbl}", True, (232, 236, 250))
        e_info = get_font(13, bold=False).render(f"Visual Effect: {ef_lbl}  •  Collection: {own_cnt}/50", True, (192, 220, 248))
        surface.blit(s_info, s_info.get_rect(center=(studio.centerx, stage_r.bottom + 24)))
        surface.blit(e_info, e_info.get_rect(center=(studio.centerx, stage_r.bottom + 48)))

        # Big Buy / Equip CTA button
        is_eq_s = sel_sk["key"] == equipped_slingshot
        is_own_s = sel_sk["key"] in owned_slingshots
        cta_r = pygame.Rect(studio.x + 32, studio.bottom - 76, studio.w - 64, 52)
        if is_eq_s:
            cta_btn = Button(cta_r, "EQUIPPED", color=(38, 146, 82), font_size=20, action="shop_noop", shine=True)
        elif is_own_s:
            cta_btn = Button(cta_r, "EQUIP SLINGSHOT", color=UI_BLUE, font_size=19, action=f"shop_equip_skin:{sel_sk['key']}", shine=True)
        else:
            can_b = gold >= sel_sk["price"]
            cta_btn = Button(
                cta_r,
                f"BUY  ({sel_sk['price']:,} GOLD)",
                color=(226, 158, 28) if can_b else (126, 52, 58),
                font_size=18,
                action=f"shop_buy_skin:{sel_sk['key']}",
                shine=can_b,
            )
        cta_btn.draw(surface, mouse_pos, anim_time=anim_time)
        buttons.append(cta_btn)

        # Bottom Pagination Controls for all 50 Slingshot Skins (5 pages)
        py_nav = 640
        p_prev = Button(pygame.Rect(26, py_nav, 118, 42), "< PREV", color=(68, 76, 112), font_size=15, action="shop_skin_prev")
        p_next = Button(pygame.Rect(756, py_nav, 118, 42), "NEXT >", color=(68, 76, 112), font_size=15, action="shop_skin_next")
        p_prev.draw(surface, mouse_pos, anim_time=anim_time)
        p_next.draw(surface, mouse_pos, anim_time=anim_time)
        buttons.extend([p_prev, p_next])
        for pi in range(num_pages):
            pb_r = pygame.Rect(240 + pi * 88, py_nav + 2, 76, 38)
            pb = Button(
                pb_r,
                f"P{pi + 1} ({pi * 10 + 1}-{min(50, (pi + 1) * 10)})",
                color=(214, 146, 24) if pi == p_idx else (44, 44, 72),
                font_size=11,
                action=f"shop_skin_page:{pi}",
                shine=(pi == p_idx),
            )
            pb.draw(surface, mouse_pos, anim_time=anim_time)
            buttons.append(pb)

    # ==================================================================
    # TAB 2: POTIONS (100 PLAYER BUFFS + 100 ENEMY DEBUFFS — GOLD!)
    # ==================================================================
    elif active_tab == "potions":
        per_pg = 4
        n_buff_pages = max(1, (len(BUFF_POTIONS) + per_pg - 1) // per_pg)
        n_debuff_pages = max(1, (len(DEBUFF_POTIONS) + per_pg - 1) // per_pg)
        bp_idx = int(potion_page) % n_buff_pages
        dp_idx = int(debuff_page) % n_debuff_pages
        buffs_page = BUFF_POTIONS[bp_idx * per_pg : (bp_idx + 1) * per_pg]
        debuffs_page = DEBUFF_POTIONS[dp_idx * per_pg : (dp_idx + 1) * per_pg]

        for col_i, (col_title, col_accent, plist, act_pfx) in enumerate((
            (f"BUFF POTIONS ({len(BUFF_POTIONS)} • PG {bp_idx + 1}/{n_buff_pages})", (255, 212, 72), buffs_page, "shop_potion"),
            (f"DEBUFF POTIONS ({len(DEBUFF_POTIONS)} • PG {dp_idx + 1}/{n_debuff_pages})", (148, 252, 92), debuffs_page, "shop_debuff"),
        )):
            px = 28 + col_i * 622
            panel_r = pygame.Rect(px, 90, 602, 558)
            draw_golden_card(surface, panel_r, (28, 22, 46), (14, 10, 26), border_col=col_accent, hovered=False, anim_time=anim_time, radius=18, alpha=234)
            draw_golden_corner_filigree(surface, panel_r, color=GOLD, size=14)

            ht = render_outlined_text(col_title, get_font(14, bold=True), col_accent, outline_width=2)
            surface.blit(ht, (panel_r.x + 18, panel_r.y + 15))
            nav_specs = [
                ("-5", f"{act_pfx}_prev5", panel_r.right - 206, 44),
                ("<",  f"{act_pfx}_prev",  panel_r.right - 158, 42),
                (">",  f"{act_pfx}_next",  panel_r.right - 112, 42),
                ("+5", f"{act_pfx}_next5", panel_r.right - 66,  48),
            ]
            for nlbl, nact, nx, nw in nav_specs:
                nb = Button(pygame.Rect(nx, panel_r.y + 10, nw, 28), nlbl, color=(68, 76, 118), font_size=11, action=nact)
                nb.draw(surface, mouse_pos, anim_time=anim_time)
                buttons.append(nb)

            n_cards = max(1, len(plist))
            gap_y = 8
            card_h = min(150, (panel_r.h - 56 - (n_cards - 1) * gap_y) // n_cards)
            compact = card_h < 130
            for pi, pot in enumerate(plist):
                card_r = pygame.Rect(panel_r.x + 16, panel_r.y + 46 + pi * (card_h + gap_y), panel_r.w - 32, card_h)
                draw_golden_card(surface, card_r, (34, 28, 56), (18, 14, 32), border_col=pot["color"], hovered=False, anim_time=anim_time, radius=14, alpha=238)

                # Potion flask medallion with rotating arcane halo!
                fx, fy = card_r.x + (48 if compact else 56), card_r.centery
                med_r = 32 if compact else 39
                draw_rotating_halo(surface, fx, fy, med_r + 3, color=pot["color"], anim_time=anim_time + pi * 0.5, spokes=8, speed=0.85)
                pygame.draw.circle(surface, (18, 18, 36), (fx, fy), med_r)
                pygame.draw.circle(surface, pot["color"], (fx, fy), med_r, 2)
                draw_potion_flask(surface, fx, fy + 2, pot["key"], radius=22.0 if compact else 27.0, anim_time=anim_time + pi * 0.7)

                # Hotkey badge
                hk_r = pygame.Rect(card_r.x + 10, card_r.y + 8, 24, 20)
                pygame.draw.rect(surface, (36, 32, 62), hk_r, border_radius=6)
                pygame.draw.rect(surface, col_accent, hk_r, 1, border_radius=6)
                surface.blit(get_font(11, bold=True).render(f"[{pot['hotkey']}]", True, WHITE), (hk_r.x + 4, hk_r.y + 2))

                # Name, owned badge & clear description
                owned_q = potions.get(pot["key"], 0)
                tx_x = card_r.x + (94 if compact else 112)
                nm = render_outlined_text(f"{pot['name']}  ({pot['short']})", get_font(14 if compact else 16, bold=True), pot["glow"], outline_width=1)
                surface.blit(nm, (tx_x, card_r.y + (8 if compact else 14)))

                own_pill = pygame.Rect(card_r.right - 98, card_r.y + (8 if compact else 12), 86, 22)
                pygame.draw.rect(surface, (28, 86, 56) if owned_q > 0 else (42, 42, 64), own_pill, border_radius=8)
                pygame.draw.rect(surface, GOLD if owned_q > 0 else (94, 102, 128), own_pill, 1, border_radius=8)
                ot = get_font(11, bold=True).render(f"OWNED: {owned_q}", True, WHITE)
                surface.blit(ot, ot.get_rect(center=own_pill.center))

                # Wrap description into 2 clean lines
                desc_f = get_font(11 if compact else 12, bold=False)
                words = pot["desc"].split()
                line1, line2 = "", ""
                max_dw = card_r.right - tx_x - 14
                for w_tok in words:
                    cand = (line1 + " " + w_tok).strip()
                    if desc_f.size(cand)[0] <= max_dw and not line2:
                        line1 = cand
                    else:
                        line2 = (line2 + " " + w_tok).strip()
                dy1 = card_r.y + (32 if compact else 44)
                surface.blit(desc_f.render(line1, True, (232, 238, 250)), (tx_x, dy1))
                if line2:
                    surface.blit(desc_f.render(line2, True, (210, 224, 244)), (tx_x, dy1 + (15 if compact else 18)))

                # Buy x1 & Buy x5 (10% discount!) Gold buttons
                p1 = pot["price"]
                p5 = int(pot["price"] * 5 * 0.90)
                bh = 31 if compact else 36
                by_btn = card_r.bottom - bh - (8 if compact else 12)
                b1 = Button(
                    pygame.Rect(tx_x, by_btn, 198, bh),
                    f"BUY x1  ({p1:,} G)",
                    color=(224, 154, 26) if gold >= p1 else (112, 48, 54),
                    font_size=13 if compact else 14,
                    action=f"shop_buy_potion:{pot['key']}:1",
                    shine=(gold >= p1),
                )
                b5 = Button(
                    pygame.Rect(tx_x + 210, by_btn, 232, bh),
                    f"BUY x5  ({p5:,} G • -10%)",
                    color=(46, 168, 94) if gold >= p5 else (112, 48, 54),
                    font_size=13 if compact else 14,
                    action=f"shop_buy_potion:{pot['key']}:5",
                    shine=(gold >= p5),
                )
                b1.draw(surface, mouse_pos, anim_time=anim_time)
                b5.draw(surface, mouse_pos, anim_time=anim_time)
                buttons.extend([b1, b5])

        tip_r = pygame.Rect(28, 662, SCREEN_WIDTH - 56, 36)
        draw_golden_card(surface, tip_r, (30, 24, 48), (16, 12, 28), border_col=GOLD, hovered=False, anim_time=anim_time, radius=10, alpha=232)
        tt = get_font(12, bold=True).render(
            "TIP: Use Buff/Debuff Potions via bottom bar or [1]-[7]! Spirit-Devil Elixir is REQUIRED to trigger Spirit Dive & Devil Union!",
            True,
            (218, 240, 255),
        )
        surface.blit(tt, tt.get_rect(center=tip_r.center))

    # ==================================================================
    # TAB 3: SURPRISING CARD PULLS (0.5% COLLAB + 250-PULL PITY SELECTOR!)
    # ==================================================================
    else:
        # Left Panel: INTERACTIVE MYSTERY CARD PULL BANNER + 250-PULL PITY!
        w_panel = pygame.Rect(26, 88, 596, 610)
        draw_golden_card(surface, w_panel, (24, 22, 52), (12, 10, 28), border_col=(186, 118, 255), hovered=False, anim_time=anim_time, radius=18, alpha=240)
        draw_golden_corner_filigree(surface, w_panel, color=GOLD, size=15)

        wh_t = render_outlined_text("COSMIC MYSTERY CARD PULLS", get_font(21, bold=True), (255, 224, 112), outline_width=2)
        ws_t = get_font(12, bold=True).render(
            f"0.5% COLLAB CARD • 250 PULLS = GUARANTEED COLLAB CHOICE!  (Total: {wheel_spins})",
            True,
            (186, 236, 255),
        )
        surface.blit(wh_t, wh_t.get_rect(center=(w_panel.centerx, w_panel.y + 22)))
        surface.blit(ws_t, ws_t.get_rect(center=(w_panel.centerx, w_panel.y + 44)))

        # 250-PULL PITY GAUGE BAR!
        pity_clamped = max(0, min(GACHA_PITY_MAX, int(pity_counter)))
        pity_ratio = pity_clamped / float(max(1, GACHA_PITY_MAX))
        pbar_bg = pygame.Rect(w_panel.x + 22, w_panel.y + 60, w_panel.w - 44, 24)
        pygame.draw.rect(surface, (18, 16, 36), pbar_bg, border_radius=8)
        if pity_ratio > 0.0:
            fw = max(8, int((pbar_bg.w - 4) * pity_ratio))
            pygame.draw.rect(surface, (238, 168, 36) if collab_selector_tickets == 0 else (72, 246, 152), (pbar_bg.x + 2, pbar_bg.y + 2, fw, pbar_bg.h - 4), border_radius=6)
        pygame.draw.rect(surface, GOLD, pbar_bg, 2, border_radius=8)
        pt_str = (
            f"SELECTOR TICKETS READY: {collab_selector_tickets} — PICK ANY COLLAB BIRD ON RIGHT!"
            if collab_selector_tickets > 0
            else f"PITY GUARANTEE:  {pity_clamped} / {GACHA_PITY_MAX}  ({GACHA_PITY_MAX - pity_clamped} pulls to FREE Collab Choice!)"
        )
        pt_s = render_outlined_text(pt_str, get_font(11, bold=True), WHITE, outline_width=1)
        surface.blit(pt_s, pt_s.get_rect(center=pbar_bg.center))

        # CARD PULL STAGE (y = w_panel.y + 92 .. w_panel.y + 452 -> height 360)
        stage_r = pygame.Rect(w_panel.x + 18, w_panel.y + 92, w_panel.w - 36, 358)
        pygame.draw.rect(surface, (14, 12, 30), stage_r, border_radius=14)
        pygame.draw.rect(surface, (112, 84, 168), stage_r, 1, border_radius=14)

        cards = list(pull_cards or ())
        unrevealed_cnt = sum(1 for c in cards if not c.get("revealed", False))

        if not cards:
            # Dramatic 3-Card Fanned Mystery Showcase before first pull!
            for ci, (dx, dy, col_c, sub_c) in enumerate((
                (-126, 18, (76, 182, 255), "200 POTIONS"),
                (126, 18, (72, 242, 152), "GOLD & GEMS"),
                (0, -4, GOLD, "0.5% COLLAB"),
            )):
                cr_m = pygame.Rect(stage_r.centerx + dx - 72, stage_r.centery + dy - 108, 144, 204)
                draw_golden_card(surface, cr_m, (42, 30, 76), (18, 12, 38), border_col=col_c, hovered=False, anim_time=anim_time + ci * 0.5, shine=(ci == 2), radius=14, alpha=244)
                draw_rotating_halo(surface, cr_m.centerx, cr_m.centery - 16, 44, color=col_c, anim_time=anim_time + ci * 0.4, spokes=8, speed=0.9)
                q_s = render_outlined_text("?", get_font(56, bold=True), col_c, outline_width=3)
                surface.blit(q_s, q_s.get_rect(center=(cr_m.centerx, cr_m.centery - 18)))
                st_m = render_outlined_text(sub_c, get_font(12, bold=True), WHITE, outline_width=1)
                surface.blit(st_m, st_m.get_rect(center=(cr_m.centerx, cr_m.bottom - 30)))
            hint_m = get_font(12, bold=True).render("Pull 1x or 10x Mystery Cards — Flip cards to reveal your surprises!", True, (226, 214, 255))
            surface.blit(hint_m, hint_m.get_rect(center=(stage_r.centerx, stage_r.bottom - 18)))
        else:
            # Render 1 Giant Mystery Card OR 5x2 Grid of 10 Mystery Cards!
            n_c = len(cards)
            if n_c == 1:
                c_rects = [pygame.Rect(stage_r.centerx - 94, stage_r.centery - 134, 188, 268)]
            else:
                cw_g, ch_g, gx_g, gy_g = 104, 154, 8, 12
                x0_g = stage_r.centerx - (5 * cw_g + 4 * gx_g) // 2
                y0_g = stage_r.y + 18
                c_rects = [
                    pygame.Rect(x0_g + (idx % 5) * (cw_g + gx_g), y0_g + (idx // 5) * (ch_g + gy_g), cw_g, ch_g)
                    for idx in range(n_c)
                ]

            for idx, (card, cr_c) in enumerate(zip(cards, c_rects)):
                is_rev = bool(card.get("revealed", False))
                c_hov = cr_c.collidepoint(mouse_pos)
                c_col = tuple(card.get("color", GOLD))
                c_glow = tuple(card.get("glow", WHITE))
                rar = str(card.get("rarity", "COMMON"))
                is_mythic = (rar == "MYTHIC")
                if not is_rev:
                    # Sealed Mystery Card Back (pulsing suspenseful aura!)
                    draw_golden_card(
                        surface,
                        cr_c,
                        (56, 36, 98) if is_mythic else (38, 30, 68),
                        (20, 14, 42),
                        border_col=GOLD if (is_mythic or c_hov) else (164, 126, 232),
                        hovered=c_hov,
                        anim_time=anim_time + idx * 0.25,
                        shine=(is_mythic or c_hov),
                        radius=11,
                        alpha=246,
                    )
                    q_sz = 52 if n_c == 1 else 34
                    q_s = render_outlined_text("?", get_font(q_sz, bold=True), GOLD if is_mythic else (228, 198, 255), outline_width=2)
                    surface.blit(q_s, q_s.get_rect(center=(cr_c.centerx, cr_c.centery - 10)))
                    tp_s = get_font(11 if n_c == 1 else 9, bold=True).render("TAP TO FLIP!", True, GOLD if c_hov else (206, 218, 248))
                    surface.blit(tp_s, tp_s.get_rect(center=(cr_c.centerx, cr_c.bottom - 20)))
                    buttons.append(Button(cr_c, "", action=f"shop_flip_card:{idx}"))
                else:
                    # REVEALED SURPRISE CARD!
                    draw_golden_card(
                        surface,
                        cr_c,
                        (int(c_col[0] * 0.42 + 24), int(c_col[1] * 0.42 + 18), int(c_col[2] * 0.42 + 32)),
                        (18, 14, 34),
                        border_col=GOLD if is_mythic else c_col,
                        hovered=False,
                        anim_time=anim_time + idx * 0.2,
                        shine=(is_mythic or rar in ("EXOTIC", "LEGENDARY")),
                        radius=11,
                        alpha=248,
                    )
                    # Rarity badge at top
                    r_t = get_font(10 if n_c == 1 else 8, bold=True).render(rar, True, c_glow)
                    surface.blit(r_t, r_t.get_rect(center=(cr_c.centerx, cr_c.y + 13)))
                    # Center Reward Artwork!
                    icy = cr_c.centery - (14 if n_c == 1 else 10)
                    rtype = card.get("reward_type", "gold")
                    if rtype == "collab_selector":
                        draw_rotating_halo(surface, cr_c.centerx, icy, 42 if n_c == 1 else 26, color=GOLD, anim_time=anim_time, spokes=10, speed=1.4)
                        draw_star(surface, cr_c.centerx, icy, 26.0 if n_c == 1 else 16.0, filled=True)
                    elif rtype in ("buff_potion", "debuff_potion") and card.get("potion_key"):
                        draw_potion_flask(surface, cr_c.centerx, icy, card["potion_key"], radius=28.0 if n_c == 1 else 19.0, anim_time=anim_time + idx)
                    elif rtype == "emerald":
                        draw_emerald_gem(surface, cr_c.centerx, icy, radius=28.0 if n_c == 1 else 18.0, anim_time=anim_time + idx)
                    else:
                        draw_gold_coin(surface, cr_c.centerx, icy, radius=28.0 if n_c == 1 else 18.0, anim_time=anim_time + idx)
                    # Reward Title & Subtext
                    ttl_s = render_outlined_text(str(card.get("title", ""))[:15], get_font(13 if n_c == 1 else 9, bold=True), WHITE, outline_width=1)
                    sub_s = get_font(10 if n_c == 1 else 8, bold=True).render(str(card.get("sub", ""))[:16], True, c_glow)
                    surface.blit(ttl_s, ttl_s.get_rect(center=(cr_c.centerx, cr_c.bottom - (36 if n_c == 1 else 25))))
                    surface.blit(sub_s, sub_s.get_rect(center=(cr_c.centerx, cr_c.bottom - (18 if n_c == 1 else 12))))

        # Result / Reveal All Ribbon directly below card stage
        res_r = pygame.Rect(w_panel.x + 18, w_panel.y + 458, w_panel.w - 36, 44)
        draw_panel(surface, res_r, alpha=236, radius=11)
        pygame.draw.rect(surface, GOLD if (wheel_last_jackpot or collab_selector_tickets > 0) else (92, 118, 174), res_r, 2, border_radius=11)
        if unrevealed_cnt > 0:
            rev_btn = Button(pygame.Rect(res_r.right - 152, res_r.y + 5, 144, 34), f"REVEAL ALL ({unrevealed_cnt})", color=(216, 148, 28), font_size=12, action="shop_flip_all", shine=True)
            rev_btn.draw(surface, mouse_pos, anim_time=anim_time)
            buttons.append(rev_btn)
            rm = f"Tap any Mystery Card to reveal! ({unrevealed_cnt} sealed)"
            surface.blit(get_font(12, bold=True).render(rm, True, (242, 232, 255)), (res_r.x + 14, res_r.centery - 8))
        else:
            r_msg = wheel_last_msg if wheel_last_msg else "Pull Mystery Cards for Gold, Emeralds, 200 Potions & 0.5% Collab Selector!"
            rt = get_font(11 if len(r_msg) > 58 else 12, bold=True).render(r_msg, True, GOLD if wheel_last_jackpot else (228, 240, 255))
            surface.blit(rt, rt.get_rect(center=res_r.center))

        # PULL 1x (5 Emeralds) & PULL 10x (45 Emeralds) Buttons!
        can_1 = (emeralds >= WHEEL_SPIN_COST_EMERALDS)
        can_10 = (emeralds >= WHEEL_SPIN10_COST_EMERALDS)
        sp1 = Button(
            pygame.Rect(w_panel.x + 22, w_panel.bottom - 76, 266, 54),
            f"PULL 1x CARD  ({WHEEL_SPIN_COST_EMERALDS} EMERALDS)",
            color=(32, 182, 108) if can_1 else (76, 84, 98),
            font_size=15,
            action="shop_spin_1",
            shine=can_1,
        )
        sp10 = Button(
            pygame.Rect(w_panel.x + 308, w_panel.bottom - 76, 266, 54),
            f"PULL 10x CARDS  ({WHEEL_SPIN10_COST_EMERALDS} EMERALDS)",
            color=(172, 62, 232) if can_10 else (76, 84, 98),
            font_size=15,
            action="shop_spin_10",
            shine=can_10,
        )
        sp1.draw(surface, mouse_pos, anim_time=anim_time)
        sp10.draw(surface, mouse_pos, anim_time=anim_time)
        buttons.extend([sp1, sp10])

        # Right Panel: ALL 6 ANIME COLLAB BIRDS + DIRECT SELECTION UNLOCK WHEN TICKET > 0!
        c_panel = pygame.Rect(638, 88, 616, 610)
        has_ticket = collab_selector_tickets > 0
        draw_golden_card(surface, c_panel, (34, 24, 56) if has_ticket else (28, 22, 48), (14, 10, 26), border_col=(92, 255, 174) if has_ticket else GOLD, hovered=False, anim_time=anim_time, radius=18, alpha=238)
        draw_golden_corner_filigree(surface, c_panel, color=GOLD, size=15)

        owned_cnt = sum(1 for info in COLLAB_CHARACTER_INFO if info["key"] in unlocked_limited)
        ch_t = render_outlined_text(
            f"SELECT YOUR COLLAB BIRD! (TICKETS: {collab_selector_tickets})" if has_ticket else f"COLLAB BIRDS COLLECTION  ({owned_cnt} / {len(COLLAB_CHARACTER_INFO)} OWNED)",
            get_font(18 if has_ticket else 19, bold=True),
            (104, 255, 178) if has_ticket else GOLD,
            outline_width=2,
        )
        cs_t = get_font(12, bold=True).render(
            "CHOOSE any Locked Collab Bird below to UNLOCK immediately (Guaranteed Selection)!" if has_ticket else "250 Pulls OR 0.5% Collab Card grants a Selector Ticket to PICK any Collab Bird!",
            True,
            (255, 242, 168) if has_ticket else (218, 232, 250),
        )
        surface.blit(ch_t, ch_t.get_rect(center=(c_panel.centerx, c_panel.y + 24)))
        surface.blit(cs_t, cs_t.get_rect(center=(c_panel.centerx, c_panel.y + 48)))

        cw_c, ch_c, gap_x, gap_y = 188, 252, 12, 16
        noelle_f = ("valkyrie", "undine", "leviathan")[int(anim_time // 2.0) % 3]
        for idx, info in enumerate(COLLAB_CHARACTER_INFO):
            row = idx // 3
            col = idx % 3
            cr = pygame.Rect(c_panel.x + 14 + col * (cw_c + gap_x), c_panel.y + 68 + row * (ch_c + gap_y), cw_c, ch_c)
            ckey = info["key"]
            is_unl = ckey in unlocked_limited
            is_champ = campaign_champion == ckey

            draw_golden_card(
                surface,
                cr,
                (38, 30, 62) if (is_champ or (has_ticket and not is_unl)) else (30, 24, 50),
                (16, 12, 30),
                border_col=(92, 255, 174) if (has_ticket and not is_unl) else (GOLD if is_champ else (info["accent"] if is_unl else (74, 82, 108))),
                hovered=False,
                anim_time=anim_time + idx * 0.3,
                shine=(is_champ or (has_ticket and not is_unl)),
                radius=14,
                alpha=242 if (is_unl or has_ticket) else 204,
            )

            own_b = pygame.Rect(cr.right - 64, cr.y + 8, 56, 18)
            pygame.draw.rect(surface, (24, 124, 68) if is_unl else ((188, 128, 24) if has_ticket else (56, 36, 68)), own_b, border_radius=6)
            pygame.draw.rect(surface, GOLD if (is_unl or has_ticket) else (132, 92, 168), own_b, 1, border_radius=6)
            ob_t = get_font(9, bold=True).render("OWNED" if is_unl else ("PICK!" if has_ticket else "0.5%"), True, WHITE)
            surface.blit(ob_t, ob_t.get_rect(center=own_b.center))

            pcx, pcy = cr.centerx, cr.y + 74
            if is_unl or has_ticket:
                draw_rotating_halo(surface, pcx, pcy, 42, color=GOLD if (is_champ or has_ticket) else info["accent"], anim_time=anim_time + idx * 0.4, spokes=10, speed=0.95)
            pygame.draw.circle(surface, (18, 16, 38), (pcx, pcy), 38)
            pygame.draw.circle(surface, info["accent"] if (is_unl or has_ticket) else (72, 78, 98), (pcx, pcy), 38, 2)
            draw_bird_artwork(
                surface,
                ckey,
                pcx,
                pcy + int(math.sin(anim_time * 4.5 + idx) * 2.6),
                20.0,
                state={
                    "war_cry": is_unl or has_ticket,
                    "six_eyes": ckey == "gojo",
                    "dark_magic": ckey == "yami",
                    "spirit_dive": ckey == "yuno",
                    "devil_union": ckey in ("asta", "yami") and (anim_time % 4.0) > 2.0,
                    "noelle_form": noelle_f if ckey == "noelle" else "normal",
                    "wing_flap": math.sin(anim_time * 6.0 + idx) * 14.0,
                    "anim_t": anim_time + idx * 0.5,
                },
            )
            if not is_unl and not has_ticket:
                lk = pygame.Surface((80, 80), pygame.SRCALPHA)
                pygame.draw.circle(lk, (10, 12, 24, 132), (40, 40), 39)
                surface.blit(lk, (pcx - 40, pcy - 40))

            nm_fs = 14
            nm = render_outlined_text(info["name"], get_font(nm_fs, bold=True), info["accent"] if (is_unl or has_ticket) else (178, 188, 210), outline_width=1)
            while nm.get_width() > cr.w - 14 and nm_fs > 10:
                nm_fs -= 1
                nm = render_outlined_text(info["name"], get_font(nm_fs, bold=True), info["accent"] if (is_unl or has_ticket) else (178, 188, 210), outline_width=1)
            sr_short = "X Jujutsu Kaisen" if "Jujutsu" in info["series"] else "X Black Clover"
            sr_t = get_font(10, bold=True).render(sr_short, True, GOLD if (is_unl or has_ticket) else (156, 166, 190))
            sk_t = get_font(10, bold=True).render(info["skill"], True, (226, 236, 250))
            surface.blit(nm, nm.get_rect(center=(cr.centerx, cr.y + 128)))
            surface.blit(sr_t, sr_t.get_rect(center=(cr.centerx, cr.y + 146)))
            surface.blit(sk_t, sk_t.get_rect(center=(cr.centerx, cr.y + 163)))

            df = get_font(9, bold=False)
            wds = info["desc"].split()
            l1, l2 = "", ""
            for wt in wds:
                cand = (l1 + " " + wt).strip()
                if df.size(cand)[0] <= cr.w - 16 and not l2:
                    l1 = cand
                else:
                    l2 = (l2 + " " + wt).strip()
            surface.blit(df.render(l1, True, (206, 218, 238)), df.render(l1, True, WHITE).get_rect(center=(cr.centerx, cr.y + 181)))
            if l2:
                surface.blit(df.render(l2, True, (186, 200, 224)), df.render(l2, True, WHITE).get_rect(center=(cr.centerx, cr.y + 195)))

            btn_r = pygame.Rect(cr.x + 12, cr.bottom - 40, cr.w - 24, 30)
            if is_unl:
                cb = Button(
                    btn_r,
                    "ACTIVE LEAD (ON)" if is_champ else "SET AS LEAD",
                    color=(38, 158, 84) if is_champ else (56, 118, 204),
                    font_size=11,
                    action=f"shop_toggle_champ:{ckey}",
                )
                cb.draw(surface, mouse_pos, anim_time=anim_time)
                buttons.append(cb)
            elif has_ticket:
                ub = Button(
                    btn_r,
                    "UNLOCK CHOICE!",
                    color=(218, 152, 24),
                    font_size=12,
                    action=f"shop_claim_collab:{ckey}",
                    shine=True,
                )
                ub.draw(surface, mouse_pos, anim_time=anim_time)
                buttons.append(ub)
            else:
                pygame.draw.rect(surface, (36, 28, 52), btn_r, border_radius=8)
                pygame.draw.rect(surface, (112, 86, 148), btn_r, 1, border_radius=8)
                lt = get_font(10, bold=True).render("LOCKED • 0.5% / 250 PT", True, (206, 172, 242))
                surface.blit(lt, lt.get_rect(center=btn_r.center))

    return buttons
