"""Main Game controller: Campaign (10 durable castles), Endless 50-Bird Squad Builder & Pymunk Physics."""

from __future__ import annotations

import math
import random
import pygame
import pymunk

from background import ParallaxBackground
from birds import BIRD_ORDER, Bird
from challenges import (
    adapt_star_tasks_for_squad,
    compute_stars_from_tasks,
    evaluate_star_tasks,
)
from constants import (
    CAMERA_FOLLOW_SMOOTH,
    CAMERA_MAX_X,
    CAMERA_PAN_SPEED,
    COLLISION_GROUND,
    DEFAULT_GRAPHICS_QUALITY,
    FPS,
    GOLD,
    GRAPHICS_QUALITIES,
    GRAVITY,
    GROUND_Y,
    IS_ANDROID,
    MATERIALS,
    MIN_COLLISION_IMPULSE,
    PHYSICS_SUBSTEPS,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SETTLE_GRACE_SECONDS,
    SPACE_DAMPING,
    SPACE_ITERATIONS,
    UNUSED_BIRD_BONUS,
    WORLD_WIDTH,
    BIRD_TIER_CATEGORIES,
    build_random_squad_for_budget,
    fast_convert,
    filter_birds_by_tier,
    get_bird_points,
    get_bird_tier,
    get_graphics_cfg,
    get_squad_point_budget,
    get_squad_points,
    sanitize_squad_for_budget,
)
from entities import (
    AstaAntiMagicEffect,
    AthenaArrow,
    Block,
    BossChest,
    CastleFlag,
    ChronoSphere,
    DyingPigEffect,
    EggBomb,
    GojoDomainEffect,
    NoelleWaterMagicEffect,
    Pig,
    SpecialProjectile,
    SukunaDomainEffect,
    TimeVanishEffect,
    VoidVanishEffect,
    YamiDarkMagicEffect,
    YunoWindMagicEffect,
)
from levels import (
    CAMPAIGN_LEVEL_COUNT,
    ENDLESS_MAX_WAVE,
    ENDLESS_MILESTONES,
    Level,
    generate_boss_raid_level,
    generate_endless_level,
    get_bird_damage_scale_for_level,
    get_boss_raid_point_budget,
    get_campaign_levels,
    get_endless_squad_size,
    load_save_data,
    reset_save_data,
    write_save_data,
)
from particles import ParticleSystem
from shop_data import (
    BOSS_RAID_EMERALD_REWARD,
    BOSS_RAID_GOLD_REWARD,
    BUFF_POTIONS,
    DEBUFF_POTIONS,
    GACHA_PITY_MAX,
    LIMITED_CHARACTER_INFO,
    LIMITED_CHARACTER_KEYS,
    POTION_BY_KEY,
    POTION_ORDER,
    POTIONS,
    WHEEL_SEGMENTS,
    WHEEL_SPIN10_COST_EMERALDS,
    WHEEL_SPIN_COST_EMERALDS,
    compute_boss_kill_rewards,
    compute_level_clear_rewards,
    roll_emerald_wheel,
    roll_gacha_card_pull,
)
from shop_ui import draw_shop_screen
from slingshot import Slingshot
from slingshot_skins import SLINGSHOT_SKIN_BY_KEY, SLINGSHOT_SKINS
from sounds import SoundManager
from ui import Button, UIManager


class Game:
    """Cosmic Birds — Cosmic Bird X Jujutsu Kaisen, 6 Divine Guardians, 52 Birds, Campaign & Endless."""

    def __init__(self, headless: bool = False) -> None:
        if not pygame.get_init():
            pygame.mixer.pre_init(frequency=22050, size=-16, channels=2, buffer=512)
            pygame.init()
        self.headless = headless
        saved = load_save_data()
        self.is_fullscreen: bool = True if IS_ANDROID else bool(saved.get("fullscreen", False))
        if headless:
            self.screen = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        else:
            pygame.display.set_caption("Cosmic Birds — Made by Edrian Magan")
            self._apply_display_mode(self.is_fullscreen)
        self.world_surface = fast_convert(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)))
        self.clock = pygame.time.Clock()
        self.running = True

        self.levels = get_campaign_levels()
        self.current_level_idx: int = 0
        self.campaign_page: int = 0
        self.active_level: Level = self.levels[0]

        # Mode & persistent records + Gold/Emerald Shop Economy!
        self.mode: str = "campaign"  # "campaign" or "endless"
        self.best_stars: dict[int, int] = saved["campaign_stars"]
        self.best_scores: dict[int, int] = saved["campaign_scores"]
        self.campaign_claimed_levels: set[int] = set(saved.get("campaign_claimed_levels", ())) | set(self.best_stars.keys())
        self.endless_claimed_waves: set[int] = set(saved.get("endless_claimed_waves", ()))
        self.campaign_claimed_bosses: set[int] = set(saved.get("campaign_claimed_bosses", ())) | set(self.campaign_claimed_levels)
        self.endless_claimed_bosses: set[int] = set(saved.get("endless_claimed_bosses", ())) | set(self.endless_claimed_waves)
        self.endless_best_wave: int = saved["endless_best_wave"]
        self.endless_best_score: int = saved["endless_best_score"]

        # Persistent Currency, 50 Slingshot Skins, Potions & 0.5% Emerald Wheel Collab Characters
        self.gold: int = int(saved["gold"])
        self.emeralds: int = int(saved["emeralds"])
        self.owned_slingshots: list[str] = list(saved["owned_slingshots"])
        self.equipped_slingshot: str = str(saved["equipped_slingshot"])
        self.potions: dict[str, int] = dict(saved["potions"])
        self.unlocked_limited: list[str] = list(saved["unlocked_limited"])
        self.campaign_champion: str | None = saved["campaign_champion"]
        self.wheel_spins: int = int(saved["wheel_spins"])

        # Shop UI & Animated 0.5% Emerald Wheel State
        self.state_before_shop: str = "title"
        self.shop_tab: str = "slingshots"  # "slingshots" | "potions" | "wheel"
        self.shop_skin_page: int = 0
        self.shop_potion_page: int = 0
        self.shop_debuff_page: int = 0
        self.hud_potion_page: int = 0
        self.potion_bag_open: bool = False
        self.bag_filter: str = "all"
        self.bag_page: int = 0
        self.pity_counter: int = int(saved.get("pity_counter", 0))
        self.collab_selector_tickets: int = int(saved.get("collab_selector_tickets", 0))
        self.pull_cards: list[dict] = []
        self.potion_buffs: dict[str, float] = {
            "bird_dmg": 1.0, "skill_dmg": 1.0, "boss_dmg": 1.0,
            "force_mult": 1.0, "blast_radius": 1.0, "combo_mult": 1.0,
        }
        self.shop_selected_skin: str = self.equipped_slingshot
        self.boss_raid_best_stage: int = int(saved.get("boss_raid_best_stage", 0))
        self.boss_raid_stage: int = max(1, self.boss_raid_best_stage + 1)
        self.boss_raid_claimed_stages: set[int] = set(int(x) for x in saved.get("boss_raid_claimed_stages", ()))
        self.boss_raid_selected_squad: list[str] = list(saved.get("boss_raid_squad", saved["campaign_squad"]))
        self.boss_raid_select_for_next: bool = False
        self.shop_flash_msg: str = ""
        self.shop_flash_timer: float = 0.0
        self.wheel_angle: float = 0.0
        self.wheel_spinning: bool = False
        self.wheel_spin_timer: float = 0.0
        self.wheel_spin_dur: float = 2.65
        self.wheel_start_angle: float = 0.0
        self.wheel_target_angle: float = 0.0
        self.wheel_pending_rolls: list[int] = []
        self.wheel_last_msg: str = ""
        self.wheel_last_jackpot: bool = False
        self._wheel_last_peg: int = 0
        self.lobby_spotlight_key: str | None = None
        self._reset_confirm_timer: float = 0.0

        # Active Battle Potions & Level Currency Loot Tracking
        self.active_potions: set[str] = set()
        self.level_gold_earned: int = 0
        self.level_emeralds_earned: int = 0
        self.level_chest_opened: bool = False
        self.chests: list[BossChest] = []
        # Dynamic Challenge Mechanics: Destruction Combo Multiplier & Micro Hit-Stop
        self.combo_count: int = 0
        self.combo_timer: float = 0.0
        self.combo_mult: float = 1.0
        self.hitstop_timer: float = 0.0

        # Unified Campaign & Endless Squad Builder (Point Budget + NO DUPLICATES!)
        self.selector_mode: str = "endless"  # "campaign" or "endless"
        self.selector_category: str = "all"  # "all", "Legendary", "Exotic", "Epic", "Rare", "Common"
        self.campaign_select_level_idx: int = 0
        self.campaign_selected_squad: list[str] = list(saved["campaign_squad"])
        self._active_campaign_custom_squad: list[str] | None = None
        self.selector_flash_msg: str = ""
        self.selector_flash_timer: float = 0.0

        self.endless_wave: int = 1
        self.endless_total_score: int = 0
        self.endless_bonus_birds: int = 0
        self.endless_selected_squad: list[str] = list(saved["endless_squad"])
        self.endless_select_page: int = 0
        self.endless_select_for_next_wave: bool = False
        self.endless_start_milestone_idx: int = 0

        self.background = ParallaxBackground("meadow")
        self.particles = ParticleSystem()
        gq = str(saved.get("graphics_quality", DEFAULT_GRAPHICS_QUALITY)).lower()
        self.graphics_quality: str = gq if gq in GRAPHICS_QUALITIES else DEFAULT_GRAPHICS_QUALITY
        self.particles.set_graphics_quality(self.graphics_quality)
        self.live_fps: float = float(FPS)
        self.live_frame_ms: float = 1000.0 / float(FPS)
        self._fps_accum_t: float = 0.0
        self._fps_accum_frames: int = 0
        self.slingshot = Slingshot()
        self.slingshot.set_skin(self.equipped_slingshot)
        self.sounds = SoundManager(enabled=(not headless))
        self.ui = UIManager()
        self._ambient_spark_timer: float = 0.0

        # Physics world & entities
        self.space: pymunk.Space = pymunk.Space()
        self.blocks: list[Block] = []
        self.pigs: list[Pig] = []
        self.dying_pigs: list[DyingPigEffect] = []
        self.time_vanishes: list[TimeVanishEffect] = []
        self.void_vanishes: list[VoidVanishEffect] = []
        self.flags: list[CastleFlag] = []
        self.active_birds: list[Bird] = []
        self.eggs: list[EggBomb] = []
        self.projectiles: list[SpecialProjectile] = []
        self.chrono_spheres: list[ChronoSphere] = []
        self.athena_arrows: list[AthenaArrow] = []
        self.gojo_domains: list[GojoDomainEffect] = []
        self._gojo_skill_bag: list[str] = []
        self._gojo_forced_skill: str | None = None
        self.sukuna_domains: list[SukunaDomainEffect] = []
        self._sukuna_skill_bag: list[str] = []
        self._sukuna_forced_skill: str | None = None
        self.yami_dark_magics: list[YamiDarkMagicEffect] = []
        self._yami_skill_bag: list[str] = []
        self._yami_forced_skill: str | None = None
        self.yuno_wind_magics: list[YunoWindMagicEffect] = []
        self._yuno_skill_bag: list[str] = []
        self._yuno_forced_skill: str | None = None
        self.asta_anti_magics: list[AstaAntiMagicEffect] = []
        self._asta_skill_bag: list[str] = []
        self._asta_forced_skill: str | None = None
        self.noelle_water_magics: list[NoelleWaterMagicEffect] = []
        self._noelle_skill_bags: dict[str, list[str]] = {}
        self._noelle_forced_skill: str | None = None
        self.noelle_picker_open: bool = False
        self.tier_skills: list = []
        self._active_ability_tier_mult: float = 1.0
        self.bird_damage_scale: float = 1.0

        # Deferred collision queues (processed safely AFTER space.step)
        self._pending_damage: list[tuple[Block | Pig, float]] = []
        self._pending_bird_impacts: list[tuple[Bird, object, float]] = []
        self._pending_egg_detonations: list[EggBomb] = []
        self._pending_proj_impacts: list[SpecialProjectile] = []
        self._pending_bubble_crashes: list[tuple[float, float]] = []
        self._delayed_tnt: list[tuple[float, Block]] = []
        self._pre_impact_speed: dict[tuple[int, int], float] = {}

        # State machine: title, campaign, endless_select, playing, paused, guide, victory, gameover
        self.state: str = "title"
        self.state_before_guide: str = "title"
        self.state_before_selector: str = "title"
        self.guide_page: int = 0
        self.turn_phase: str = "aiming"  # aiming, flying, settling, victory_bonus
        self.anim_time: float = 0.0
        self.settle_grace_timer: float = 0.0
        self.settle_wait_timer: float = 0.0
        self.victory_elapsed: float = 0.0
        self.bonus_timer: float = 0.0

        self.score: int = 0
        self.destruction_score: int = 0
        self.bonus_score: int = 0
        self.unused_birds_awarded: int = 0

        self.cam_x: float = 0.0
        self.cam_target_x: float = 0.0
        self.cam_manual_override: bool = False
        self.intro_pan_timer: float = 0.0
        self.panning_sky: bool = False
        self.pan_last_mouse_x: int = 0

        self._active_ui_buttons: list[Button] = []
        self._menu_cache_surf: pygame.Surface | None = None
        self._menu_cache_key: tuple | None = None
        self._menu_cached_btns: list[Button] = []

        # Scenic title backdrop & Lobby theme music
        self._load_level(0, start_playing=False)
        self._sync_lobby_music()

    def _sync_lobby_music(self) -> None:
        """Play upbeat lobby theme in menu/lobby/shop screens and fade out cleanly during gameplay."""
        in_lobby = (
            self.state in ("title", "campaign", "endless_select")
            or (self.state == "guide" and self.state_before_guide in ("title", "campaign", "endless_select"))
            or (self.state == "shop" and self.state_before_shop in ("title", "campaign", "endless_select", "victory"))
        )
        if in_lobby:
            self.sounds.start_lobby_music(volume=0.58, fade_ms=450)
        else:
            self.sounds.stop_lobby_music(fade_ms=400)

    @property
    def current_level(self) -> Level:
        return self.active_level

    def _apply_display_mode(self, fullscreen: bool) -> None:
        """Apply scaled Fullscreen or resizable Windowed display keeping exact 1280x720 logical coordinates!"""
        if self.headless:
            return
        if IS_ANDROID:
            # Lock Android strictly to hardware-scaled fullscreen landscape (never resizable/portrait!)
            flags_try = (pygame.FULLSCREEN | pygame.SCALED, pygame.FULLSCREEN, pygame.SCALED)
        else:
            flags_try = (
                (pygame.FULLSCREEN | pygame.SCALED, pygame.FULLSCREEN)
                if fullscreen
                else (pygame.RESIZABLE | pygame.SCALED, 0)
            )
        for fl in flags_try:
            for use_vsync in (1, 0):
                try:
                    self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), fl, vsync=use_vsync)
                    return
                except (pygame.error, TypeError):
                    continue
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

    def toggle_fullscreen(self) -> None:
        """Toggle between Fullscreen & Windowed UI modes seamlessly (UI button or F11 / Alt+Enter)."""
        if IS_ANDROID:
            return
        self.is_fullscreen = not self.is_fullscreen
        self._apply_display_mode(self.is_fullscreen)
        self._save_records()

    def reset_local_save(self) -> None:
        """Reset this PC's local save back to zero score, 0 stars, starter Gold/Emeralds & clean 12-pt squads."""
        fresh = reset_save_data()
        self.best_stars = dict(fresh["campaign_stars"])
        self.best_scores = dict(fresh["campaign_scores"])
        self.campaign_claimed_levels = set(fresh.get("campaign_claimed_levels", ()))
        self.endless_claimed_waves = set(fresh.get("endless_claimed_waves", ()))
        self.campaign_claimed_bosses = set(fresh.get("campaign_claimed_bosses", ()))
        self.endless_claimed_bosses = set(fresh.get("endless_claimed_bosses", ()))
        self.endless_best_wave = int(fresh["endless_best_wave"])
        self.endless_best_score = int(fresh["endless_best_score"])
        self.campaign_selected_squad = list(fresh["campaign_squad"])
        self.endless_selected_squad = list(fresh["endless_squad"])
        self.boss_raid_selected_squad = list(fresh["boss_raid_squad"])
        self.boss_raid_best_stage = int(fresh["boss_raid_best_stage"])
        self.boss_raid_stage = 1
        self.boss_raid_claimed_stages = set()
        self._active_campaign_custom_squad = None
        self.gold = int(fresh["gold"])
        self.emeralds = int(fresh["emeralds"])
        self.owned_slingshots = list(fresh["owned_slingshots"])
        self.equipped_slingshot = str(fresh["equipped_slingshot"])
        self.slingshot.set_skin(self.equipped_slingshot)
        self.potions = dict(fresh["potions"])
        self.unlocked_limited = list(fresh["unlocked_limited"])
        self.campaign_champion = fresh["campaign_champion"]
        self.wheel_spins = 0
        self.pity_counter = 0
        self.collab_selector_tickets = 0
        self.pull_cards = []
        self._reset_confirm_timer = 0.0

    def _save_records(self) -> None:
        if not self.headless:
            write_save_data(
                self.best_stars,
                self.best_scores,
                self.endless_best_wave,
                self.endless_best_score,
                self.endless_selected_squad,
                campaign_squad=self.campaign_selected_squad,
                boss_raid_squad=self.boss_raid_selected_squad,
                boss_raid_best_stage=self.boss_raid_best_stage,
                boss_raid_claimed_stages=self.boss_raid_claimed_stages,
                gold=self.gold,
                emeralds=self.emeralds,
                owned_slingshots=self.owned_slingshots,
                equipped_slingshot=self.equipped_slingshot,
                potions=self.potions,
                unlocked_limited=self.unlocked_limited,
                campaign_champion=self.campaign_champion,
                wheel_spins=self.wheel_spins,
                pity_counter=self.pity_counter,
                collab_selector_tickets=self.collab_selector_tickets,
                fullscreen=self.is_fullscreen,
                campaign_claimed_levels=self.campaign_claimed_levels,
                endless_claimed_waves=self.endless_claimed_waves,
                campaign_claimed_bosses=self.campaign_claimed_bosses,
                endless_claimed_bosses=self.endless_claimed_bosses,
                graphics_quality=self.graphics_quality,
            )

    def set_graphics_quality(self, quality: str) -> None:
        """Switch live Graphics Quality tier (low / medium / high / ultra) and persist."""
        q = str(quality).lower()
        if q not in GRAPHICS_QUALITIES:
            q = DEFAULT_GRAPHICS_QUALITY
        if q == self.graphics_quality:
            return
        self.graphics_quality = q
        self.particles.set_graphics_quality(q)
        self._menu_cache_key = None
        if hasattr(self.ui, "_hud_cache_key"):
            self.ui._hud_cache_key = None
        self._save_records()

    def cycle_graphics_quality(self) -> None:
        idx = GRAPHICS_QUALITIES.index(self.graphics_quality) if self.graphics_quality in GRAPHICS_QUALITIES else 2
        nxt = GRAPHICS_QUALITIES[(idx + 1) % len(GRAPHICS_QUALITIES)]
        self.set_graphics_quality(nxt)

    def is_stage_reward_claimed(self) -> bool:
        """True if the current Campaign level, Endless wave, or Boss Raid stage was ALREADY finished."""
        lv_num = self.current_level.number if self.active_level is not None else 1
        if self.mode == "boss_raid":
            return lv_num in self.boss_raid_claimed_stages
        if self.mode == "endless":
            return lv_num in self.endless_claimed_waves
        return lv_num in self.campaign_claimed_levels

    def is_boss_reward_claimed(self) -> bool:
        """True if the current stage's Boss/Mini-Boss bounty was ALREADY claimed."""
        if self.is_stage_reward_claimed():
            return True
        lv_num = self.current_level.number if self.active_level is not None else 1
        if self.mode == "boss_raid":
            return lv_num in self.boss_raid_claimed_stages
        if self.mode == "endless":
            return lv_num in self.endless_claimed_bosses
        return lv_num in self.campaign_claimed_bosses

    def _init_physics_space(self) -> None:
        self.space = pymunk.Space()
        self.space.gravity = (0.0, GRAVITY)
        self.space.iterations = 18 if IS_ANDROID else SPACE_ITERATIONS
        self.space.damping = SPACE_DAMPING
        self.space.sleep_time_threshold = 0.45
        self.space.idle_speed_threshold = 8.0

        ground = pymunk.Segment(
            self.space.static_body,
            (-400.0, float(GROUND_Y + 4)),
            (float(WORLD_WIDTH + 400), float(GROUND_Y + 4)),
            4.0,
        )
        ground.friction = 0.96
        ground.elasticity = 0.14
        ground.collision_type = COLLISION_GROUND
        self.space.add(ground)

        if hasattr(self.space, "on_collision"):
            self.space.on_collision(None, None, pre_solve=self._on_pre_solve, post_solve=self._on_post_solve)
        else:
            handler = self.space.add_default_collision_handler()
            handler.pre_solve = self._on_pre_solve
            handler.post_solve = self._on_post_solve

    def get_bird_damage_scale(self, lvl: Level | None = None) -> float:
        """Nerfed bird additional damage scaling: Wall Armor is ALWAYS strictly higher than Bird Power on level >= 2!"""
        lv = lvl or self.active_level
        return get_bird_damage_scale_for_level(lv.number, lv.durability_scale, is_endless=lv.is_endless)

    def _setup_level_instance(
        self,
        lvl: Level,
        start_playing: bool = True,
        custom_birds: list[str] | None = None,
    ) -> None:
        self.active_level = lvl
        self.bird_damage_scale = self.get_bird_damage_scale(lvl)
        self._init_physics_space()
        mcfg = getattr(lvl, "modifier_cfg", None) or {}
        self._challenge_cfg = dict(mcfg)
        self._challenge_bird_dmg_mult = float(mcfg.get("bird_dmg_mult", 1.0))
        self._challenge_skill_dmg_mult = float(mcfg.get("skill_dmg_mult", 1.0))
        self._challenge_score_mult = float(mcfg.get("score_mult", 1.0))
        self._challenge_combo_gold_mult = float(mcfg.get("combo_gold_mult", 1.0))
        self._challenge_tnt_mult = float(mcfg.get("tnt_mult", 1.0))
        self._challenge_launch_mult = float(mcfg.get("launch_power_mult", 1.0))
        self._challenge_hazard_timer = 2.6
        self._challenge_regen_timer = 2.4
        # Apply Dynamic Battlefield Gravity Modifier (e.g. Zero-G 0.60x, Low-G 0.76x, Crushing 1.24x, Singularity 1.42x!)
        self.space.gravity = (0.0, GRAVITY * float(getattr(lvl, "gravity_mult", 1.0)))
        self.particles.clear()
        self.background.set_theme(lvl.theme)

        self.blocks, self.pigs = lvl.spawn(self.space)
        for blk in self.blocks:
            blk.level_damage_boost = self.bird_damage_scale
        # Activate Cursed Shield Pylons if present on this stage!
        init_pylons = sum(1 for b in self.blocks if getattr(b, "is_shield_pylon", False) and b.alive)
        has_pylon = init_pylons > 0
        for p in self.pigs:
            p.shielded_by_pylon = has_pylon
        self.combo_count = 0
        self.combo_timer = 0.0
        self.combo_mult = 1.0
        self.hitstop_timer = 0.0
        self.dying_pigs.clear()
        self.time_vanishes.clear()
        self.void_vanishes.clear()
        self.flags = [
            CastleFlag(
                ban.x,
                ban.y,
                color=ban.color,
                trim=ban.trim,
                pole_h=ban.pole_h,
                blocks=self.blocks,
                phase_offset=idx * 1.35,
            )
            for idx, ban in enumerate(lvl.banners)
        ]
        self.chests = [
            BossChest(
                ch.x,
                ch.y,
                is_colossal=ch.is_colossal,
                gold_reward=ch.gold_reward,
                emerald_reward=ch.emerald_reward,
            )
            for ch in getattr(lvl, "chests", [])
        ]
        self.active_potions.clear()
        self.potion_bag_open = False
        self.potion_buffs = {
            "bird_dmg": 1.0, "skill_dmg": 1.0, "boss_dmg": 1.0,
            "force_mult": 1.0, "blast_radius": 1.0, "combo_mult": 1.0,
        }
        self.slingshot.launch_power_mult = self._challenge_launch_mult
        self.slingshot.set_skin(self.equipped_slingshot)
        self.level_gold_earned = 0
        self.level_emeralds_earned = 0
        self.level_chest_opened = False
        self.active_birds.clear()
        self.eggs.clear()
        self.projectiles.clear()
        self.chrono_spheres.clear()
        self.athena_arrows.clear()
        self.gojo_domains.clear()
        self.sukuna_domains.clear()
        self.yami_dark_magics.clear()
        self.yuno_wind_magics.clear()
        self.asta_anti_magics.clear()
        for nwm in self.noelle_water_magics:
            nwm.restore_bubble_sensors()
        self.noelle_water_magics.clear()
        self.noelle_picker_open = False
        self.tier_skills.clear()
        self._active_ability_tier_mult = 1.0
        self._pending_damage.clear()
        self._pending_bird_impacts.clear()
        self._pending_egg_detonations.clear()
        self._pending_proj_impacts.clear()
        self._pending_bubble_crashes.clear()
        self._delayed_tnt.clear()

        lineup = list(dict.fromkeys(custom_birds)) if custom_birds else list(lvl.birds)
        if (
            custom_birds is None
            and (not lvl.is_endless)
            and self.campaign_champion
            and self.campaign_champion in self.unlocked_limited
            and self.campaign_champion not in lineup
        ):
            lineup.insert(0, self.campaign_champion)
        self.slingshot.reset_with_lineup(lineup)
        self.sounds.preload_birds(lineup)

        # Initialize Task-Based 3-Star Mission Tracker (replaces score-based stars!)
        self.active_star_tasks: list[dict] = adapt_star_tasks_for_squad(
            list(getattr(lvl, "star_tasks", []) or []),
            squad_size=max(1, len(lineup)),
            initial_pylons=init_pylons,
        )
        self.level_initial_blocks = len(self.blocks)
        self.level_blocks_destroyed = 0
        self.level_initial_pigs = len(self.pigs)
        self.level_max_combo = 0
        self.level_skills_used = 0
        self.level_potions_used = 0
        self.level_elapsed = 0.0
        self.level_launches = 0
        self.level_shot_kills = 0
        self.level_max_shot_kills = 0
        self.level_tnt_detonated = 0
        self.level_direct_boss_hits = 0
        self.level_enraged_boss_slain = False
        self.level_initial_pylons = init_pylons
        self.level_pylons_broken = 0
        self._final_unused_birds = 0
        self._victory_task_results: list[dict] = []
        self._victory_stars = 1
        self._victory_already_claimed = False

        self.score = 0
        self.destruction_score = 0
        self.bonus_score = 0
        self.unused_birds_awarded = 0
        self.settle_grace_timer = SETTLE_GRACE_SECONDS
        self.settle_wait_timer = 0.0
        self.victory_elapsed = 0.0
        self.bonus_timer = 0.0
        self.turn_phase = "aiming"

        if start_playing:
            self.state = "playing"
            self.cam_x = min(CAMERA_MAX_X, 820.0)
            self.cam_target_x = 0.0
            self.intro_pan_timer = 0.85
            self.cam_manual_override = False
        else:
            self.state = "title"
            self.cam_x = 240.0
            self.cam_target_x = 240.0
        self._sync_lobby_music()

    def _get_available_birds(self) -> list[str]:
        return [k for k in BIRD_ORDER if (k not in LIMITED_CHARACTER_KEYS) or (k in self.unlocked_limited)]

    def get_live_star_task_results(self, victory: bool = False) -> list[dict]:
        """Compute live or final status for all 3 Star Tasks (1 Star per completed task — NOT points!)."""
        if victory and self._victory_task_results:
            return self._victory_task_results
        rem_pigs = sum(1 for p in self.pigs if p.alive)
        if victory or self.turn_phase == "victory_bonus":
            unused_b = int(self._final_unused_birds)
        elif self.turn_phase == "aiming" and rem_pigs > 0:
            unused_b = max(0, int(self.slingshot.remaining_count) - 1)
        else:
            unused_b = int(self.slingshot.remaining_count)
        stats = {
            "initial_pigs": self.level_initial_pigs,
            "remaining_pigs": 0 if victory else rem_pigs,
            "initial_blocks": self.level_initial_blocks,
            "blocks_destroyed": self.level_blocks_destroyed,
            "max_combo": self.level_max_combo,
            "skills_used": self.level_skills_used,
            "potions_used": self.level_potions_used,
            "elapsed": self.level_elapsed,
            "unused_birds": unused_b,
            "max_shot_kills": self.level_max_shot_kills,
            "tnt_detonated": self.level_tnt_detonated,
            "direct_boss_hits": self.level_direct_boss_hits,
            "enraged_boss_slain": self.level_enraged_boss_slain,
            "initial_pylons": self.level_initial_pylons,
            "pylons_broken": self.level_pylons_broken,
        }
        return evaluate_star_tasks(self.active_star_tasks, stats, victory=victory)

    def _get_selector_context(self) -> tuple[str, int, bool, bool, int, list[str]]:
        """Return (mode, level_or_wave_num, is_boss, is_miniboss, max_points, squad_ref) for unified Squad Selector."""
        avail = self._get_available_birds()
        if self.selector_mode == "boss_raid":
            target_stage = self.boss_raid_stage + 1 if self.boss_raid_select_for_next else self.boss_raid_stage
            max_pts = get_boss_raid_point_budget(target_stage, available_birds=avail)
            return ("boss_raid", target_stage, True, False, max_pts, self.boss_raid_selected_squad)
        if self.selector_mode == "campaign":
            lvl = self.levels[self.campaign_select_level_idx % len(self.levels)]
            max_pts = get_squad_point_budget(
                lvl.number,
                is_boss=bool(lvl.is_boss_level),
                is_miniboss=bool(lvl.is_miniboss_level),
                bonus_points=0,
                available_birds=avail,
            )
            return ("campaign", lvl.number, bool(lvl.is_boss_level), bool(lvl.is_miniboss_level), max_pts, self.campaign_selected_squad)
        target_wave = self.endless_wave + 1 if self.endless_select_for_next_wave else self.endless_wave
        is_boss = (target_wave % 10 == 0)
        is_mb = (target_wave % 5 == 0) and not is_boss
        max_pts = get_squad_point_budget(
            target_wave,
            is_boss=is_boss,
            is_miniboss=is_mb,
            bonus_points=self.endless_bonus_birds * 2,
            available_birds=avail,
        )
        return ("endless", target_wave, is_boss, is_mb, max_pts, self.endless_selected_squad)

    def get_max_unlocked_campaign_level(self) -> int:
        """Highest Campaign level unlocked (must pass Level N to unlock Level N+1!)."""
        cleared = set(self.best_stars.keys()) | set(self.campaign_claimed_levels)
        return min(len(self.levels), (max(cleared) if cleared else 0) + 1)

    def get_endless_current_wave(self) -> int:
        """Strict Endless frontier wave: cannot skip ahead AND cannot go back to Wave 1 once completed!"""
        return max(1, int(self.endless_best_wave) + 1)

    def get_max_unlocked_boss_raid_stage(self) -> int:
        """Highest Boss Raid stage unlocked (must defeat Boss N to unlock Boss N+1!)."""
        return max(1, int(self.boss_raid_best_stage) + 1)

    def open_boss_raid_selector(self, for_next: bool = False) -> None:
        """Open the Escalating-Points Squad Selector for Endless 100-Boss Raid (locked to unlocked stages!)."""
        self.slingshot.cancel_drag()
        self.panning_sky = False
        self.selector_mode = "boss_raid"
        self.boss_raid_select_for_next = for_next
        self.endless_select_for_next_wave = False
        self.state_before_selector = self.state if self.state in ("title", "victory", "paused") else "title"
        max_unl = self.get_max_unlocked_boss_raid_stage()
        self.boss_raid_stage = max(1, min(int(self.boss_raid_stage), max_unl))
        target_s = min(max_unl, self.boss_raid_stage + 1) if for_next else self.boss_raid_stage
        avail = self._get_available_birds()
        max_pts = get_boss_raid_point_budget(target_s, available_birds=avail)
        self.boss_raid_selected_squad = sanitize_squad_for_budget(self.boss_raid_selected_squad, max_pts, avail)
        if not self.boss_raid_selected_squad:
            self.boss_raid_selected_squad = build_random_squad_for_budget(max_pts, avail)
        self.endless_select_page = 0
        self.selector_category = "all"
        self.selector_flash_msg = ""
        self.state = "endless_select"

    def start_boss_raid_run(self, custom_birds: list[str] | None = None) -> None:
        """Launch Boss Raid Stage (strictly clamped to unlocked Boss Raid stages!)."""
        self.mode = "boss_raid"
        max_unl = self.get_max_unlocked_boss_raid_stage()
        self.boss_raid_stage = max(1, min(int(self.boss_raid_stage), max_unl))
        avail = self._get_available_birds()
        max_pts = get_boss_raid_point_budget(self.boss_raid_stage, available_birds=avail)
        squad = sanitize_squad_for_budget(custom_birds or self.boss_raid_selected_squad, max_pts, avail)
        if not squad:
            squad = build_random_squad_for_budget(max_pts, avail)
        self.boss_raid_selected_squad = list(squad)
        lvl = generate_boss_raid_level(self.boss_raid_stage, custom_birds=squad)
        self._setup_level_instance(lvl, start_playing=True, custom_birds=squad)

    def _load_next_boss_raid_stage(self) -> None:
        """Advance to the next Boss Raid level ONLY if the current Boss has been defeated!"""
        max_unl = self.get_max_unlocked_boss_raid_stage()
        if self.boss_raid_stage >= max_unl:
            self.particles.spawn_text(self.cam_x + SCREEN_WIDTH * 0.5, 290.0, f"DEFEAT BOSS LV.{self.boss_raid_stage} FIRST!", (255, 132, 132), size=24, duration=1.4)
            return
        self.boss_raid_stage = min(max_unl, self.boss_raid_stage + 1)
        avail = self._get_available_birds()
        max_pts = get_boss_raid_point_budget(self.boss_raid_stage, available_birds=avail)
        self.boss_raid_selected_squad = sanitize_squad_for_budget(self.boss_raid_selected_squad, max_pts, avail)
        self.open_boss_raid_selector(for_next=False)

    def _set_selector_flash(self, msg: str, dur: float = 2.4) -> None:
        self.selector_flash_msg = msg
        self.selector_flash_timer = dur

    def _load_level(self, level_idx: int, start_playing: bool = True, custom_birds: list[str] | None = None) -> None:
        self.mode = "campaign"
        self.current_level_idx = level_idx % len(self.levels)
        self._active_campaign_custom_squad = list(custom_birds) if custom_birds else None
        self._setup_level_instance(self.levels[self.current_level_idx], start_playing=start_playing, custom_birds=custom_birds)

    def open_campaign_selector(self, level_idx: int) -> None:
        """Open the unified Point-Budget No-Duplicate Bird Selector for an UNLOCKED Campaign Level!"""
        max_unl = self.get_max_unlocked_campaign_level()
        target_idx = level_idx % len(self.levels)
        if (target_idx + 1) > max_unl:
            self.sounds.play("ui_click", volume=0.50, cooldown=0.05)
            return
        self.slingshot.cancel_drag()
        self.panning_sky = False
        self.selector_mode = "campaign"
        self.campaign_select_level_idx = target_idx
        self.state_before_selector = self.state if self.state in ("campaign", "victory", "paused") else "campaign"
        self.endless_select_for_next_wave = False
        avail = self._get_available_birds()
        lvl = self.levels[self.campaign_select_level_idx]
        max_pts = get_squad_point_budget(
            lvl.number,
            is_boss=bool(lvl.is_boss_level),
            is_miniboss=bool(lvl.is_miniboss_level),
            available_birds=avail,
        )
        self.campaign_selected_squad = sanitize_squad_for_budget(self.campaign_selected_squad, max_pts, avail)
        self.selector_flash_msg = ""
        self.selector_flash_timer = 0.0
        self.state = "endless_select"
        self._sync_lobby_music()

    def open_endless_selector(self, for_next_wave: bool = False) -> None:
        """Open the Endless Squad Selector strictly locked to your current frontier wave (no skipping, no going back to Lv.1!)."""
        self.slingshot.cancel_drag()
        self.panning_sky = False
        self.selector_mode = "endless"
        self.state_before_selector = self.state
        self.endless_select_for_next_wave = for_next_wave
        frontier = self.get_endless_current_wave()
        if not for_next_wave:
            self.endless_wave = frontier
            self.endless_total_score = 0
            self.endless_bonus_birds = 0
        avail = self._get_available_birds()
        target_wave = frontier
        is_boss = (target_wave % 10 == 0)
        is_mb = (target_wave % 5 == 0) and not is_boss
        max_pts = get_squad_point_budget(
            target_wave,
            is_boss=is_boss,
            is_miniboss=is_mb,
            bonus_points=self.endless_bonus_birds * 2,
            available_birds=avail,
        )
        self.endless_selected_squad = sanitize_squad_for_budget(self.endless_selected_squad, max_pts, avail)
        self.selector_flash_msg = ""
        self.selector_flash_timer = 0.0
        self.state = "endless_select"
        self._sync_lobby_music()

    def start_endless_run(self, custom_birds: list[str] | None = None, seed: int | None = None, start_wave: int | None = None) -> None:
        self.mode = "endless"
        # Strict Endless lock: cannot go back to Wave 1 if already done, and cannot skip ahead!
        self.endless_wave = self.get_endless_current_wave()
        self.endless_total_score = 0
        self.endless_bonus_birds = 0
        avail = self._get_available_birds()
        is_boss = (self.endless_wave % 10 == 0)
        is_mb = (self.endless_wave % 5 == 0) and not is_boss
        max_pts = get_squad_point_budget(self.endless_wave, is_boss=is_boss, is_miniboss=is_mb, available_birds=avail)
        raw_sq = custom_birds if custom_birds is not None else self.endless_selected_squad
        squad = sanitize_squad_for_budget(raw_sq, max_pts, avail) if raw_sq else build_random_squad_for_budget(max_pts, avail)
        lvl = generate_endless_level(self.endless_wave, custom_birds=squad or None, bonus_birds=0, seed=seed)
        self._setup_level_instance(lvl, start_playing=True)

    def _load_next_endless_wave(self, seed: int | None = None) -> None:
        self.mode = "endless"
        frontier = self.get_endless_current_wave()
        if self.endless_wave >= frontier:
            self.particles.spawn_text(self.cam_x + SCREEN_WIDTH * 0.5, 290.0, f"CLEAR WAVE {self.endless_wave} FIRST!", (255, 132, 132), size=24, duration=1.4)
            return
        self.endless_wave = frontier
        avail = self._get_available_birds()
        is_boss = (self.endless_wave % 10 == 0)
        is_mb = (self.endless_wave % 5 == 0) and not is_boss
        max_pts = get_squad_point_budget(
            self.endless_wave,
            is_boss=is_boss,
            is_miniboss=is_mb,
            bonus_points=self.endless_bonus_birds * 2,
            available_birds=avail,
        )
        squad = sanitize_squad_for_budget(self.endless_selected_squad, max_pts, avail)
        if not squad:
            squad = build_random_squad_for_budget(max_pts, avail)
        self.endless_selected_squad = list(squad)
        lvl = generate_endless_level(self.endless_wave, custom_birds=squad, bonus_birds=self.endless_bonus_birds, seed=seed)
        self._setup_level_instance(lvl, start_playing=True)

    # ------------------------------------------------------------------
    # Physics Collisions, Damage, Special Projectiles & Explosions
    # ------------------------------------------------------------------

    def _on_pre_solve(self, arbiter: pymunk.Arbiter, space: pymunk.Space, data: dict) -> bool:
        if self.settle_grace_timer > 0.0:
            return True
        shape_a, shape_b = arbiter.shapes
        va = shape_a.body.velocity
        vb = shape_b.body.velocity
        dvx = va.x - vb.x
        dvy = va.y - vb.y
        sq = dvx * dvx + dvy * dvy
        if sq >= 3600.0:
            self._pre_impact_speed[(id(shape_a), id(shape_b))] = math.sqrt(sq)
        return True

    def _on_post_solve(self, arbiter: pymunk.Arbiter, space: pymunk.Space, data: dict) -> None:
        if self.settle_grace_timer > 0.0:
            return
        shape_a, shape_b = arbiter.shapes
        rel_speed = self._pre_impact_speed.pop((id(shape_a), id(shape_b)), 0.0)

        ent_a = getattr(shape_a, "entity", None)
        ent_b = getattr(shape_b, "entity", None)
        impulse = float(arbiter.total_impulse.length)

        if isinstance(ent_a, EggBomb) and ent_a.alive and not ent_a.detonated:
            self._pending_egg_detonations.append(ent_a)
            return
        if isinstance(ent_b, EggBomb) and ent_b.alive and not ent_b.detonated:
            self._pending_egg_detonations.append(ent_b)
            return

        if isinstance(ent_a, SpecialProjectile) and ent_a.alive and not ent_a.detonated:
            self._pending_proj_impacts.append(ent_a)
            return
        if isinstance(ent_b, SpecialProjectile) and ent_b.alive and not ent_b.detonated:
            self._pending_proj_impacts.append(ent_b)
            return

        if isinstance(ent_a, Bird) and ent_a.alive:
            self._pending_bird_impacts.append((ent_a, ent_b, impulse))
        if isinstance(ent_b, Bird) and ent_b.alive:
            self._pending_bird_impacts.append((ent_b, ent_a, impulse))

        # Ignore static resting weight between motionless heavy Iron/Reinforced blocks!
        if rel_speed < 62.0 or impulse < MIN_COLLISION_IMPULSE:
            return

        base_dmg = (impulse - MIN_COLLISION_IMPULSE) * 0.115
        fury_mult = 1.65 if "fury_elixir" in self.active_potions else 1.0
        chal_bird_mult = float(getattr(self, "_challenge_bird_dmg_mult", 1.0))

        for target, hitter in ((ent_a, ent_b), (ent_b, ent_a)):
            if isinstance(target, Block) and target.alive:
                if isinstance(hitter, Bird):
                    t_dmg = hitter.get_tier_damage_mult()
                    mult = hitter.get_material_multiplier(target.material) * t_dmg * fury_mult * chal_bird_mult
                    dmg = base_dmg * mult
                    # Guarantee a fast direct bird strike ALWAYS visibly dents/damages even high-tier walls!
                    if rel_speed >= 220.0 and target.material != "tnt":
                        spd_fac = min(1.6, rel_speed / 520.0)
                        eff_scale = max(0.25, target.cfg["damage_scale"] * target.level_damage_boost)
                        min_wall_raw = (target.max_hp / eff_scale) * min(0.68, 0.14 * mult * spd_fac)
                        dmg = max(dmg, min_wall_raw)
                    self._pending_damage.append((target, dmg))
                else:
                    self._pending_damage.append((target, base_dmg * (1.25 if "fury_elixir" in self.active_potions else 1.0)))
            elif isinstance(target, Pig) and target.alive:
                # High-altitude fall slam from Noelle's Undine Water Bubbles deals lethal crash + aqua splash shockwave!
                if getattr(target, "water_bubble_drop_armed", False) and rel_speed >= 140.0:
                    target.water_bubble_drop_armed = False
                    drop_dmg = max(base_dmg * 2.8, target.max_hp * 1.15, 190.0)
                    self._pending_damage.append((target, drop_dmg))
                    self._pending_bubble_crashes.append((float(target.body.position.x), float(target.body.position.y)))
                    continue
                # Pigs safely inside intact castle walls cannot be harmed by wall shocks or phasing!
                if self.is_pig_inside_wall(target):
                    continue
                # Vanish-Immune Bosses & Mini-Bosses resist vacuumed debris flung by Yami's Black Moon vortex!
                if (target.is_boss or target.is_miniboss) and not isinstance(hitter, Bird):
                    if any(d.alive and d.skill_key == "black_moon" for d in self.yami_dark_magics):
                        continue
                if isinstance(hitter, Bird) and (target.is_boss or target.is_miniboss):
                    self.level_direct_boss_hits += 1
                pig_mult = (1.65 * hitter.get_tier_damage_mult() * fury_mult * chal_bird_mult) if isinstance(hitter, Bird) else 1.35
                self._pending_damage.append((target, base_dmg * pig_mult))

    def is_pig_inside_wall(self, pig: Pig) -> bool:
        """Return True if a pig is enclosed inside intact structural castle walls (left + right + roof)."""
        if not pig.alive:
            return False
        px, py = float(pig.body.position.x), float(pig.body.position.y)
        r = pig.radius
        has_left = False
        has_right = False
        has_roof = False

        for blk in self.blocks:
            if not blk.alive or blk.material == "tnt":
                continue
            # Collapsed / heavily tilted blocks no longer form a protective chamber
            ang = ((float(blk.body.angle) + math.pi) % math.tau) - math.pi
            if abs(ang) > 0.58:
                continue
            bx, by = float(blk.body.position.x), float(blk.body.position.y)
            hw = blk.width * 0.5
            hh = blk.height * 0.5

            # Side wall check: block vertically covers pig torso and stands within bay width
            if (by + hh) >= (py - 22.0) and (by - hh) <= (py + 22.0):
                if (bx + hw) <= (px - r * 0.25) and (px - (bx + hw)) <= 195.0:
                    has_left = True
                elif (bx - hw) >= (px + r * 0.25) and ((bx - hw) - px) <= 195.0:
                    has_right = True

            # Roof check: block rests above pig and spans horizontally over pig center
            if (by + hh) <= (py + 6.0) and (py - (by + hh)) <= 135.0:
                if (bx - hw) <= (px + 18.0) and (bx + hw) >= (px - 18.0):
                    has_roof = True

            if has_left and has_right and has_roof:
                return True
        return False

    def is_wall_between(self, origin: tuple[float, float], pig: Pig) -> bool:
        """Return True if any intact non-TNT wall block lies along the line from origin to pig."""
        if not pig.alive:
            return False
        px, py = float(pig.body.position.x), float(pig.body.position.y)
        ox, oy = float(origin[0]), float(origin[1])
        if math.hypot(px - ox, py - oy) <= pig.radius + 6.0:
            return False
        hits = self.space.segment_query((ox, oy), (px, py), 2.0, pymunk.ShapeFilter())
        for hit in hits:
            ent = getattr(hit.shape, "entity", None)
            if isinstance(ent, Block) and ent.alive and ent.material != "tnt":
                if 0.01 < hit.alpha < 0.99:
                    return True
        return False

    def can_affect_pig(self, pig: Pig, origin: tuple[float, float] | None = None, show_shield: bool = False) -> bool:
        """Return True only if pig is NOT sheltered inside an intact wall chamber or behind a solid wall."""
        if not pig.alive:
            return False
        shielded = self.is_pig_inside_wall(pig)
        if not shielded and origin is not None:
            shielded = self.is_wall_between(origin, pig)
        if shielded:
            if show_shield and self.anim_time - getattr(pig, "_last_shield_fx", -9.0) >= 0.28:
                pig._last_shield_fx = self.anim_time  # type: ignore[attr-defined]
                self.particles.spawn_ring(
                    float(pig.body.position.x),
                    float(pig.body.position.y),
                    pig.radius * 1.5,
                    (148, 224, 255),
                    duration=0.22,
                    width=3,
                    fill_alpha=36,
                )
            return False
        return True

    def get_affectable_pigs(self, origin: tuple[float, float] | None = None) -> set[int]:
        """Snapshot IDs of pigs vulnerable to an attack BEFORE the attack removes protective wall blocks."""
        return {id(p) for p in self.pigs if p.alive and self.can_affect_pig(p, origin, show_shield=False)}

    def _process_pending_physics_events(self) -> None:
        if self._pending_bird_impacts:
            impacts = self._pending_bird_impacts[:]
            self._pending_bird_impacts.clear()
            for bird, other, imp in impacts:
                if bird.alive:
                    bird.on_collision(self, other, imp)

        if self._pending_bubble_crashes:
            crashes = self._pending_bubble_crashes[:]
            self._pending_bubble_crashes.clear()
            for cx_b, cy_b in crashes:
                self.particles.spawn_noelle_water_burst(cx_b, cy_b, radius=38.0, mode="undine")
                self.particles.spawn_ring(cx_b, cy_b, 132.0, (78, 252, 246), duration=0.34, width=6, fill_alpha=62)
                self.particles.add_shake(7.5)
                for blk in list(self.blocks):
                    if not blk.alive:
                        continue
                    bx, by = float(blk.body.position.x), float(blk.body.position.y)
                    if math.hypot(bx - cx_b, by - cy_b) <= 124.0:
                        eff_m = max(0.25, blk.cfg["damage_scale"] * blk.level_damage_boost)
                        if blk.take_damage(max(130.0, (blk.max_hp * 0.65) / eff_m)):
                            self._destroy_block(blk)
                        else:
                            blk.body.activate()
                            blk.body.velocity = (random.uniform(-220.0, 220.0), random.uniform(-240.0, -90.0))

        if self._pending_egg_detonations:
            eggs = self._pending_egg_detonations[:]
            self._pending_egg_detonations.clear()
            for egg in eggs:
                if egg.alive and not egg.detonated:
                    egg.detonated = True
                    px, py = float(egg.body.position.x), float(egg.body.position.y)
                    egg.remove_from_space()
                    self.trigger_explosion(px, py, radius=egg.explosion_radius, force=egg.explosion_force, damage=egg.explosion_damage, shake=16.0, label="AEGIS BLAST!")

        if self._pending_proj_impacts:
            projs = self._pending_proj_impacts[:]
            self._pending_proj_impacts.clear()
            for proj in projs:
                if not proj.alive or proj.detonated:
                    continue
                px, py = float(proj.body.position.x), float(proj.body.position.y)
                k = proj.kind
                if k == "cluster" and proj.bounces < 1:
                    proj.bounces += 1
                    continue
                proj.detonated = True
                proj.remove_from_space()
                if k == "acid":
                    self._acid_splash(px, py)
                elif k in ("meteor", "napalm"):
                    self.trigger_explosion(px, py, radius=138.0, force=1250.0, damage=165.0, shake=11.0, label="")
                elif k in ("cluster", "mortar"):
                    self.trigger_explosion(px, py, radius=155.0, force=1450.0, damage=185.0, shake=13.0, label="")
                elif k == "anchor":
                    self.sounds.play("hit_metal", volume=0.95)
                    self.apply_radial_impulse(px, py, radius=165.0, force=1850.0, damage=250.0, chain_tnt=True)
                    self.particles.spawn_ring(px, py, 165.0, (192, 208, 226), duration=0.35, width=9, fill_alpha=75)
                    self.particles.add_shake(16.0)
                elif k == "cannon":
                    self.sounds.play("explosion", volume=0.82)
                    self.apply_radial_impulse(px, py, radius=145.0, force=1750.0, damage=235.0, chain_tnt=True)
                    self.particles.spawn_explosion(px, py, radius=125.0, shake=13.0)
                elif k == "plasma":
                    self.trigger_explosion(px, py, radius=185.0, force=1650.0, damage=215.0, shake=15.0, label="PLASMA!")
                elif k == "solar_meteor":
                    self.trigger_explosion(px, py, radius=240.0, force=2350.0, damage=295.0, shake=18.0, label="SOLAR IMPACT!")
                    self.particles.spawn_ring(px, py, 250.0, GOLD, duration=0.38, width=10, fill_alpha=85)
                elif k == "big_solar_meteor":
                    self.trigger_explosion(px, py, radius=255.0, force=2450.0, damage=320.0, shake=20.0, label="SOLAR METEOR!")
                    self.particles.spawn_ring(px, py, 270.0, GOLD, duration=0.40, width=10, fill_alpha=88)
                    self.particles.spawn_ring(px, py, 195.0, (255, 128, 32), duration=0.32, width=8, fill_alpha=75)
                elif k == "massive_solar_meteor":
                    self.trigger_explosion(px, py, radius=390.0, force=3350.0, damage=485.0, shake=28.0, label="MASSIVE SUN METEOR!")
                    self.particles.spawn_ring(px, py, 410.0, (255, 255, 255), duration=0.48, width=14, fill_alpha=105)
                    self.particles.spawn_ring(px, py, 330.0, GOLD, duration=0.42, width=12, fill_alpha=95)
                    self.particles.spawn_ring(px, py, 240.0, (255, 118, 24), duration=0.36, width=9, fill_alpha=85)
                    for deg in range(0, 360, 30):
                        ang = math.radians(deg)
                        self.particles.spawn_beam((px, py), (px + math.cos(ang) * 370.0, py + math.sin(ang) * 370.0), color=GOLD, width=11, duration=0.40)
                elif k == "aegis_spear":
                    self.trigger_explosion(px, py, radius=145.0, force=1550.0, damage=225.0, shake=11.0, label="")
                    self.particles.spawn_ring(px, py, 140.0, (255, 234, 128), duration=0.26, width=7, fill_alpha=70)
                elif k == "soul_orb":
                    self.trigger_explosion(px, py, radius=220.0, force=2200.0, damage=275.0, shake=16.0, label="SOUL BLAST!")
                    self.particles.spawn_ring(px, py, 225.0, (76, 218, 255), duration=0.36, width=9, fill_alpha=80)
                elif k in ("shuriken", "ruby", "hail"):
                    self.sounds.play("hit_glass" if k == "hail" else "hit_metal", volume=0.65, cooldown=0.05)
                    col = (255, 86, 128) if k == "ruby" else ((156, 234, 255) if k == "hail" else (218, 228, 242))
                    self.apply_radial_impulse(px, py, radius=88.0, force=720.0, damage=135.0, chain_tnt=True)
                    self.particles.spawn_ring(px, py, 75.0, col, duration=0.22, width=5, fill_alpha=60)

        if self._pending_damage:
            damages = self._pending_damage[:]
            self._pending_damage.clear()
            for entity, dmg in damages:
                if not entity.alive:
                    continue
                if isinstance(entity, Block):
                    destroyed = entity.take_damage(dmg)
                    if destroyed:
                        self._destroy_block(entity)
                    elif dmg > 24.0:
                        self.sounds.play_material_hit(entity.material, min(1.0, dmg / 90.0))
                        if dmg > 38.0:
                            px, py = float(entity.body.position.x), float(entity.body.position.y)
                            self.particles.spawn_impact_dust(px, py, intensity=min(2.0, dmg / 65.0))
                elif isinstance(entity, Pig):
                    destroyed = entity.take_damage(dmg)
                    if destroyed:
                        self._destroy_pig(entity)
                    elif dmg > 14.0:
                        self.sounds.play("pig_hurt", volume=0.75, cooldown=0.14)

    def _acid_splash(self, cx: float, cy: float) -> None:
        radius = 112.0
        r_sq = radius * radius
        affectable_pigs = self.get_affectable_pigs((cx, cy))
        self.particles.spawn_ring(cx, cy, radius, (148, 252, 52), duration=0.30, width=7, fill_alpha=70)
        self.particles.spawn_feathers(cx, cy, (142, 242, 48), count=8)
        for block in list(self.blocks):
            if not block.alive:
                continue
            dx = float(block.body.position.x) - cx
            dy = float(block.body.position.y) - cy
            if dx * dx + dy * dy <= r_sq:
                block.apply_acid(2.6)
                if block.take_damage(86.0):
                    self._destroy_block(block)
        for pig in list(self.pigs):
            if not pig.alive:
                continue
            dx = float(pig.body.position.x) - cx
            dy = float(pig.body.position.y) - cy
            if dx * dx + dy * dy <= r_sq:
                if id(pig) not in affectable_pigs:
                    self.can_affect_pig(pig, (cx, cy), show_shield=True)
                    continue
                pig.apply_acid(2.4)
                if pig.take_damage(82.0):
                    self._destroy_pig(pig)

    def _register_combo_hit(self, px: float, py: float, is_pig: bool = False) -> float:
        """Advance live destruction combo streak, awarding escalating score multiplier & bonus Gold coins!"""
        self.combo_count += (2 if is_pig else 1)
        self.level_max_combo = max(self.level_max_combo, self.combo_count)
        self.combo_timer = 2.45
        c = self.combo_count
        if c >= 18:
            mult, tag, bonus_g = 2.00, "5x COSMIC GOD!", 45
        elif c >= 12:
            mult, tag, bonus_g = 1.65, "4x CATACLYSM!", 25
        elif c >= 7:
            mult, tag, bonus_g = 1.40, "3x RAMPAGE!", 12
        elif c >= 3:
            mult, tag, bonus_g = 1.20, "2x COMBO!", 5
        else:
            mult, tag, bonus_g = 1.0, "", 0
        prev_mult = self.combo_mult
        self.combo_mult = mult
        if mult > prev_mult and tag:
            if not self.is_stage_reward_claimed():
                gold_mult = float(getattr(self, "_challenge_combo_gold_mult", 1.0))
                award_g = max(1, int(round(bonus_g * gold_mult)))
                self.gold += award_g
                self.level_gold_earned += award_g
                self.particles.spawn_ring(px, py, 95.0, GOLD, duration=0.30, width=5, fill_alpha=60)
                self.particles.spawn_text(px, py - 42, f"{tag} +{award_g}G", GOLD, size=24, duration=1.25)
            else:
                self.particles.spawn_ring(px, py, 95.0, GOLD, duration=0.30, width=5, fill_alpha=60)
                self.particles.spawn_text(px, py - 42, tag, GOLD, size=24, duration=1.25)
        return mult

    def _destroy_block(self, block: Block) -> None:
        if not block.alive:
            return
        px, py = float(block.body.position.x), float(block.body.position.y)
        vx, vy = float(block.body.velocity.x), float(block.body.velocity.y)
        ang = float(block.body.angle)
        bw, bh = block.width, block.height
        mat = block.material
        was_pylon = bool(getattr(block, "is_shield_pylon", False))
        self.level_blocks_destroyed += 1
        mult = self._register_combo_hit(px, py, is_pig=False)
        bounty = float(getattr(self, "_challenge_score_mult", 1.0))
        score_val = int(round(block.score_value * mult * bounty))
        block.remove_from_space()

        self.score += score_val
        self.sounds.play_material_break(mat)
        self.particles.spawn_block_destroy(px, py, bw, bh, ang, mat, vx=vx, vy=vy)
        self.particles.spawn_text(px, py - 12, f"+{score_val:,}", (255, 240, 178), size=18, duration=0.85)

        if was_pylon:
            self.level_pylons_broken += 1
            rem_pylons = sum(1 for b in self.blocks if b.alive and getattr(b, "is_shield_pylon", False))
            self.score += 5000
            if not self.is_stage_reward_claimed():
                self.gold += 35
                self.level_gold_earned += 35
            self.particles.spawn_ring(px, py, 240.0, (108, 248, 242), duration=0.42, width=9, fill_alpha=78)
            self.particles.add_shake(14.0)
            if rem_pylons == 0:
                for p in self.pigs:
                    p.shielded_by_pylon = False
                self.particles.spawn_screen_flash((108, 248, 242), alpha=72, duration=0.22)
                self.particles.spawn_text(px, py - 40, "SHIELDS SHATTERED! +5,000", (132, 255, 248), size=26, duration=1.55)
            else:
                self.particles.spawn_text(px, py - 38, f"PYLON BROKEN! ({rem_pylons} LEFT)", (132, 255, 248), size=22, duration=1.25)

        if mat == "tnt" and not block.detonated:
            block.detonated = True
            self.level_tnt_detonated += 1
            cfg = MATERIALS["tnt"]
            tnt_m = float(getattr(self, "_challenge_tnt_mult", 1.0))
            self.trigger_explosion(
                px,
                py,
                radius=float(cfg["explosion_radius"]) * tnt_m,
                force=float(cfg["explosion_force"]) * (1.0 + (tnt_m - 1.0) * 0.65),
                damage=float(cfg["explosion_damage"]) * tnt_m,
                shake=23.0 if tnt_m > 1.05 else 20.0,
                label="VOLATILE BOOM!" if tnt_m > 1.05 else "TNT BOOM!",
                tier_mult=1.0,
            )

    def _destroy_pig(self, pig: Pig) -> None:
        if not pig.alive:
            return
        px, py = float(pig.body.position.x), float(pig.body.position.y)
        vx, vy = float(pig.body.velocity.x), float(pig.body.velocity.y)
        ang = float(pig.body.angle)
        self.level_shot_kills += 1
        self.level_max_shot_kills = max(self.level_max_shot_kills, self.level_shot_kills)
        mult = self._register_combo_hit(px, py, is_pig=True)
        bounty = float(getattr(self, "_challenge_score_mult", 1.0))
        gold_m = float(getattr(self, "_challenge_combo_gold_mult", 1.0))
        score_val = int(round(pig.score_value * mult * bounty))
        rad = pig.radius
        tier = pig.tier
        b_did = getattr(pig, "boss_design_id", 0)
        is_boss = getattr(pig, "is_boss", False)
        is_miniboss = getattr(pig, "is_miniboss", False)
        was_enraged = bool(getattr(pig, "enraged", False))
        b_name = getattr(pig, "display_name", "")
        pig.remove_from_space()

        self.score += score_val
        if gold_m > 1.05 and not self.is_stage_reward_claimed():
            g_kill = int(round(14 * gold_m))
            self.gold += g_kill
            self.level_gold_earned += g_kill
        if was_enraged and (is_boss or is_miniboss):
            self.level_enraged_boss_slain = True
        self.sounds.play("pig_hurt", volume=0.95 if (is_boss or is_miniboss) else 0.72, cooldown=0.06)
        self.dying_pigs.append(DyingPigEffect(px, py, rad, tier, score_val, angle=ang, vx=vx, vy=vy, boss_design_id=b_did))
        if is_boss:
            self.hitstop_timer = 0.045
            self.sounds.play("explosion", volume=0.98, cooldown=0.0)
            self.particles.add_shake(28.0)
            self.particles.spawn_screen_flash(GOLD, alpha=95, duration=0.28)
            self.particles.spawn_ring(px, py, 340.0, GOLD, duration=0.58, width=12, fill_alpha=95)
            self.particles.spawn_ring(px, py, 220.0, (78, 255, 164), duration=0.45, width=9, fill_alpha=96)
            lv_num = self.current_level.number if self.active_level is not None else 10
            boss_claimed = self.is_boss_reward_claimed()
            self.particles.spawn_text(px, py - rad - 34, f"BOSS DEFEATED! {b_name.upper()}", GOLD, size=31, duration=1.85)
            if not boss_claimed:
                if self.mode == "boss_raid":
                    kill_g = int(round(BOSS_RAID_GOLD_REWARD * 0.40))    # 2,000 G (+ 3,000 G chest = 5,000 G)
                    kill_e = int(round(BOSS_RAID_EMERALD_REWARD * 0.40)) # 40 E (+ 60 E chest = 100 E)
                else:
                    kill_g, kill_e = compute_boss_kill_rewards(lv_num, is_colossal_boss=True, is_endless=(self.mode == "endless"))
                self.gold += kill_g
                self.emeralds += kill_e
                self.level_gold_earned += kill_g
                self.level_emeralds_earned += kill_e
                self._unlock_boss_chests(colossal_only=True)
                if self.mode == "boss_raid":
                    self.boss_raid_claimed_stages.add(lv_num)
                elif self.mode == "endless":
                    self.endless_claimed_bosses.add(lv_num)
                else:
                    self.campaign_claimed_bosses.add(lv_num)
                self._save_records()
                self.particles.spawn_text(px, py - rad - 70, f"+{kill_g:,} GOLD  •  +{kill_e} EMERALDS!", (92, 255, 174), size=25, duration=1.95)
            else:
                self._unlock_boss_chests(colossal_only=True, no_reward=True)
                self.particles.spawn_text(px, py - rad - 70, "REPLAY — REWARDS ALREADY CLAIMED!", (186, 198, 224), size=21, duration=1.65)
        elif is_miniboss:
            self.hitstop_timer = 0.032
            self.particles.add_shake(16.0)
            self.particles.spawn_ring(px, py, 195.0, (255, 168, 52), duration=0.44, width=8, fill_alpha=85)
            self.particles.spawn_ring(px, py, 145.0, (78, 255, 164), duration=0.38, width=6, fill_alpha=80)
            lv_num = self.current_level.number if self.active_level is not None else 5
            boss_claimed = self.is_boss_reward_claimed()
            self.particles.spawn_text(px, py - rad - 26, "MINI-BOSS DEFEATED!", (255, 214, 88), size=26, duration=1.65)
            if not boss_claimed:
                kill_g, kill_e = compute_boss_kill_rewards(lv_num, is_colossal_boss=False, is_endless=(self.mode == "endless"))
                self.gold += kill_g
                self.emeralds += kill_e
                self.level_gold_earned += kill_g
                self.level_emeralds_earned += kill_e
                self._unlock_boss_chests(colossal_only=False)
                if self.mode == "endless":
                    self.endless_claimed_bosses.add(lv_num)
                else:
                    self.campaign_claimed_bosses.add(lv_num)
                self._save_records()
                self.particles.spawn_text(px, py - rad - 58, f"+{kill_g:,} GOLD  •  +{kill_e} EMERALDS!", (92, 255, 174), size=22, duration=1.85)
            else:
                self._unlock_boss_chests(colossal_only=False, no_reward=True)
                self.particles.spawn_text(px, py - rad - 58, "REPLAY — REWARDS ALREADY CLAIMED!", (186, 198, 224), size=19, duration=1.55)

    def _unlock_boss_chests(self, colossal_only: bool | None = None, *, no_reward: bool = False) -> tuple[int, int]:
        """Unlock & burst open guarded Boss Treasure Chests, crediting Gold & Emeralds ONCE per stage!"""
        if no_reward or self.is_boss_reward_claimed():
            for ch in self.chests:
                if ch.opened:
                    continue
                if colossal_only is True and not ch.is_colossal:
                    continue
                if colossal_only is False and ch.is_colossal:
                    continue
                ch.opened = True
                ch.claimed = True
                ch.open_timer = 0.0
            return (0, 0)
        tot_g, tot_e = 0, 0
        for ch in self.chests:
            if ch.opened:
                continue
            if colossal_only is True and not ch.is_colossal:
                continue
            if colossal_only is False and ch.is_colossal:
                continue
            g, e = ch.unlock_and_open(self)
            tot_g += g
            tot_e += e
        if tot_g > 0 or tot_e > 0:
            self.gold += tot_g
            self.emeralds += tot_e
            self.level_gold_earned += tot_g
            self.level_emeralds_earned += tot_e
            self.level_chest_opened = True
            self._save_records()
        return (tot_g, tot_e)

    def apply_radial_impulse(
        self,
        cx: float,
        cy: float,
        radius: float,
        force: float,
        damage: float,
        chain_tnt: bool = False,
        tier_mult: float | None = None,
    ) -> None:
        t_m = float(tier_mult) if tier_mult is not None else float(getattr(self, "_active_ability_tier_mult", 1.0))
        if t_m != 1.0:
            damage = damage * t_m
        if "fury_elixir" in self.active_potions:
            damage = damage * 1.65
            force = force * 1.25
        if "skill_overdrive" in self.active_potions and t_m != 1.0:
            damage = damage * 1.75
        if "crit_surge" in self.active_potions:
            damage = damage * 1.50
        if "colossus_brew" in self.active_potions:
            damage = damage * 1.40
            force = force * 1.45
        if "shield_breaker" in self.active_potions:
            damage = damage * 1.35
        if "combo_frenzy" in self.active_potions:
            radius = radius * 1.35
            damage = damage * 1.25
        # Aggregate stat buffs from any of the 100 Buff / 100 Debuff Potions!
        pb = getattr(self, "potion_buffs", None)
        if pb:
            damage = damage * float(pb.get("bird_dmg", 1.0))
            if t_m != 1.0:
                damage = damage * float(pb.get("skill_dmg", 1.0))
            force = force * float(pb.get("force_mult", 1.0))
            radius = radius * float(pb.get("blast_radius", 1.0))
        r_sq = radius * radius
        # Snapshot shielded pigs BEFORE walls are broken so intact walls absorb this blast!
        affectable_pigs = self.get_affectable_pigs((cx, cy))
        for block in list(self.blocks):
            if not block.alive:
                continue
            dx = float(block.body.position.x) - cx
            dy = float(block.body.position.y) - cy
            d_sq = dx * dx + dy * dy
            if d_sq > r_sq:
                continue
            dist = max(12.0, math.sqrt(d_sq))
            factor = max(0.18, 1.0 - dist / radius)
            nx, ny = dx / dist, dy / dist
            block.body.apply_impulse_at_world_point((nx * force * factor, (ny - 0.30) * force * factor), block.body.position)

            if chain_tnt and block.material == "tnt" and not block.detonated:
                if not any(b is block for _, b in self._delayed_tnt):
                    self._delayed_tnt.append((0.08, block))
            else:
                if block.take_damage(damage * factor):
                    self._destroy_block(block)

        for pig in list(self.pigs):
            if not pig.alive:
                continue
            dx = float(pig.body.position.x) - cx
            dy = float(pig.body.position.y) - cy
            d_sq = dx * dx + dy * dy
            if d_sq > r_sq:
                continue
            if id(pig) not in affectable_pigs:
                # Wall absorbed this blast — trigger subtle wall-shield shimmer on the pig
                if self.anim_time - getattr(pig, "_last_shield_fx", -9.0) >= 0.28:
                    pig._last_shield_fx = self.anim_time  # type: ignore[attr-defined]
                    self.particles.spawn_ring(
                        float(pig.body.position.x),
                        float(pig.body.position.y),
                        pig.radius * 1.5,
                        (148, 224, 255),
                        duration=0.22,
                        width=3,
                        fill_alpha=36,
                    )
                continue
            dist = max(10.0, math.sqrt(d_sq))
            factor = max(0.22, 1.0 - dist / radius)
            nx, ny = dx / dist, dy / dist
            pig.body.apply_impulse_at_world_point((nx * force * 0.72 * factor, (ny - 0.35) * force * 0.72 * factor), pig.body.position)
            pig_dmg = damage * 1.15 * factor
            if "boss_slayer" in self.active_potions and (getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False)):
                pig_dmg *= 1.60
            pb_boss = float(getattr(self, "potion_buffs", {}).get("boss_dmg", 1.0))
            if pb_boss > 1.0 and (getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False)):
                pig_dmg *= pb_boss
            if pig.take_damage(pig_dmg):
                self._destroy_pig(pig)

    def trigger_explosion(
        self,
        cx: float,
        cy: float,
        radius: float = 200.0,
        force: float = 1850.0,
        damage: float = 240.0,
        shake: float = 18.0,
        label: str = "BOOM!",
        tier_mult: float | None = None,
    ) -> None:
        self.sounds.play("explosion", volume=0.95, cooldown=0.06)
        self.particles.spawn_explosion(cx, cy, radius=radius, shake=shake)
        if label:
            self.particles.spawn_text(cx, cy - 36, label, (255, 198, 62), size=28, duration=1.0)
        self.apply_radial_impulse(cx, cy, radius=radius, force=force, damage=damage, chain_tnt=True, tier_mult=tier_mult)

    # ------------------------------------------------------------------
    # Shop Economy, Buff/Debuff Potions & 0.5% Emerald Spin The Wheel
    # ------------------------------------------------------------------

    def _set_shop_flash(self, msg: str, dur: float = 2.6) -> None:
        self.shop_flash_msg = msg
        self.shop_flash_timer = dur

    def open_shop(self, tab: str = "slingshots") -> None:
        self.slingshot.cancel_drag()
        self.panning_sky = False
        if self.state != "shop":
            self.state_before_shop = self.state
        self.shop_tab = tab
        self.shop_selected_skin = self.equipped_slingshot
        self.state = "shop"
        self._sync_lobby_music()

    def buy_slingshot_skin(self, skin_key: str) -> bool:
        sk = SLINGSHOT_SKIN_BY_KEY.get(skin_key)
        if sk is None:
            return False
        if skin_key in self.owned_slingshots:
            self.equipped_slingshot = skin_key
            self.slingshot.set_skin(skin_key)
            self._save_records()
            self._set_shop_flash(f"Equipped Slingshot: {sk['name']}!")
            return True
        price = int(sk["price"])
        if self.gold < price:
            self._set_shop_flash(f"Need {price - self.gold:,} more Gold for {sk['name']}!")
            return False
        self.gold -= price
        self.owned_slingshots.append(skin_key)
        self.equipped_slingshot = skin_key
        self.slingshot.set_skin(skin_key)
        self.sounds.play("shop_buy", volume=0.92, cooldown=0.0)
        self._save_records()
        self._set_shop_flash(f"Purchased & Equipped: {sk['name']}! (-{price:,} Gold)")
        return True

    def buy_potion(self, potion_key: str, qty: int = 1) -> bool:
        pot = POTION_BY_KEY.get(potion_key)
        if pot is None:
            return False
        q = max(1, int(qty))
        cost = int(pot["price"] * q * (0.90 if q >= 5 else 1.0))
        if self.gold < cost:
            self._set_shop_flash(f"Need {cost - self.gold:,} more Gold for {pot['name']} x{q}!")
            return False
        self.gold -= cost
        self.potions[potion_key] = self.potions.get(potion_key, 0) + q
        self.sounds.play("shop_buy", volume=0.90, cooldown=0.0)
        self._save_records()
        self._set_shop_flash(f"Bought {pot['name']} x{q}! (Now own {self.potions[potion_key]})")
        return True

    def consume_union_elixir(self, label: str = "SPIRIT DIVE / DEVIL UNION") -> bool:
        """Consume 1 Spirit-Devil Elixir to unlock Spirit Dive or Devil Union! Blocks transform if owned == 0."""
        if self.potions.get("union_elixir", 0) <= 0:
            sx, sy = float(self.slingshot.anchor[0]), float(self.slingshot.anchor[1])
            self.sounds.play("ui_back", volume=0.90, cooldown=0.05)
            self.particles.spawn_ring(sx, sy - 20.0, 120.0, (255, 72, 86), duration=0.35, width=5, fill_alpha=44)
            self.particles.spawn_text(
                sx + 160.0,
                sy - 88.0,
                f"NEED SPIRIT-DEVIL ELIXIR TO {label}! BUY IN SHOP (450G)",
                (255, 112, 118),
                size=21,
                duration=1.85,
            )
            return False
        self.potions["union_elixir"] -= 1
        self._save_records()
        sx, sy = float(self.slingshot.anchor[0]), float(self.slingshot.anchor[1])
        self.particles.spawn_ring(sx, sy - 16.0, 165.0, (78, 252, 168), duration=0.38, width=6, fill_alpha=68)
        self.particles.spawn_ring(sx, sy - 16.0, 125.0, (238, 42, 74), duration=0.32, width=5, fill_alpha=62)
        return True

    def use_potion(self, potion_key: str) -> bool:
        """Activate a Buff or Enemy Debuff Potion live in battle!"""
        if self.state != "playing":
            return False
        pot = POTION_BY_KEY.get(potion_key)
        if pot is None:
            return False
        # Spirit-Devil Elixir activates Spirit Dive / Devil Union on the currently loaded Black Clover bird!
        if potion_key == "union_elixir":
            if self.potions.get("union_elixir", 0) <= 0:
                self.sounds.play("ui_back", volume=0.88, cooldown=0.05)
                self.particles.spawn_text(
                    self.cam_x + SCREEN_WIDTH * 0.5,
                    290.0,
                    "NO SPIRIT-DEVIL ELIXIR! BUY IN SHOP WITH GOLD (450G)!",
                    (255, 124, 132),
                    size=22,
                    duration=1.5,
                )
                return False
            loaded = self.slingshot.loaded_bird if self.turn_phase == "aiming" else None
            if loaded is not None and hasattr(loaded, "activate_spirit_dive") and not getattr(loaded, "spirit_dive", False):
                return bool(loaded.activate_spirit_dive(self))
            if loaded is not None and hasattr(loaded, "activate_devil_union") and not getattr(loaded, "devil_union", False):
                return bool(loaded.activate_devil_union(self))
            if loaded is not None and loaded.bird_key == "noelle":
                self._trigger_ui_action("noelle_open_picker")
                return True
            self.particles.spawn_text(
                self.cam_x + SCREEN_WIDTH * 0.5,
                290.0,
                "LOAD YUNO, ASTA, YAMI, OR NOELLE ON SLINGSHOT FOR SPIRIT DIVE / DEVIL UNION!",
                (176, 242, 255),
                size=19,
                duration=1.5,
            )
            return False
        if self.potions.get(potion_key, 0) <= 0:
            self.particles.spawn_text(self.cam_x + SCREEN_WIDTH * 0.5, 290.0, f"NO {pot['name'].upper()}! BUY IN SHOP!", (255, 134, 134), size=22, duration=1.1)
            return False
        # Prevent double-wasting already-active level buffs
        _one_shot_buffs = (
            "fury_elixir", "titan_tonic", "skill_overdrive", "boss_slayer",
            "crit_surge", "colossus_brew", "feather_tonic", "shield_breaker", "combo_frenzy",
        )
        if potion_key in _one_shot_buffs and potion_key in self.active_potions:
            self.particles.spawn_text(self.cam_x + SCREEN_WIDTH * 0.5, 290.0, f"{pot['name'].upper()} ALREADY ACTIVE!", GOLD, size=22, duration=1.0)
            return False

        self.potions[potion_key] -= 1
        self.active_potions.add(potion_key)
        self.level_potions_used += 1
        self._save_records()

        sx, sy = float(self.slingshot.anchor[0]), float(self.slingshot.anchor[1])
        live_pigs = [p for p in self.pigs if p.alive]
        live_blocks = [b for b in self.blocks if b.alive]
        xs = [float(p.body.position.x) for p in live_pigs] + [float(b.body.position.x) for b in live_blocks]
        castle_cx = (min(xs) + max(xs)) * 0.5 if xs else 1560.0

        if potion_key == "fury_elixir":
            self.sounds.play("potion_buff", volume=0.96, cooldown=0.0)
            self.particles.spawn_ring(sx, sy, 185.0, (255, 92, 52), duration=0.45, width=8, fill_alpha=80)
            self.particles.spawn_text(sx + 60.0, sy - 64.0, "FURY ELIXIR! +65% BIRD DAMAGE!", (255, 206, 72), size=26, duration=1.5)
        elif potion_key == "titan_tonic":
            self.slingshot.launch_power_mult = 1.32 * float(getattr(self, "_challenge_launch_mult", 1.0))
            self.sounds.play("potion_buff", volume=0.96, cooldown=0.0)
            self.particles.spawn_ring(sx, sy, 195.0, GOLD, duration=0.45, width=8, fill_alpha=82)
            self.particles.spawn_text(sx + 60.0, sy - 64.0, "TITAN TONIC! +32% SLING POWER!", GOLD, size=26, duration=1.5)
        elif potion_key == "squad_draught":
            self.sounds.play("potion_buff", volume=0.96, cooldown=0.0)
            avail_set = set(self._get_available_birds())
            bonus_pool = [k for k in ("solaris", "zeus", "hades", "athena", "seraph", "chronos", "obsidian", "aether") if k in avail_set]
            chosen = random.sample(bonus_pool, k=min(2, len(bonus_pool)))
            self.slingshot.add_bonus_birds(chosen)
            self.sounds.preload_birds(chosen)
            self.particles.spawn_ring(sx - 40.0, float(GROUND_Y) - 36.0, 170.0, (82, 224, 255), duration=0.44, width=7, fill_alpha=75)
            self.particles.spawn_text(sx + 40.0, sy - 64.0, "REINFORCE ELIXIR! +2 EXTRA BIRDS!", (118, 242, 255), size=26, duration=1.5)
        elif potion_key == "skill_overdrive":
            self.sounds.play("potion_buff", volume=0.96, cooldown=0.0)
            self.particles.spawn_ring(sx, sy, 210.0, (176, 86, 255), duration=0.48, width=9, fill_alpha=84)
            self.particles.spawn_text(sx + 60.0, sy - 64.0, "SKILL OVERDRIVE! +75% ABILITY DMG!", (232, 174, 255), size=26, duration=1.5)
        elif potion_key == "boss_slayer":
            self.sounds.play("potion_buff", volume=0.98, cooldown=0.0)
            self.particles.add_shake(10.0)
            self.particles.spawn_ring(sx, sy, 220.0, (255, 48, 88), duration=0.48, width=9, fill_alpha=86)
            self.particles.spawn_text(sx + 60.0, sy - 64.0, "BOSS SLAYER ELIXIR! +60% BOSS DMG!", (255, 132, 148), size=26, duration=1.55)
        elif potion_key == "crit_surge":
            self.sounds.play("potion_buff", volume=0.96, cooldown=0.0)
            self.particles.spawn_ring(sx, sy, 200.0, (255, 232, 64), duration=0.46, width=8, fill_alpha=82)
            self.particles.spawn_text(sx + 60.0, sy - 64.0, "CRIT SURGE! +50% CRITICAL IMPACT!", (255, 246, 148), size=26, duration=1.5)
        elif potion_key == "colossus_brew":
            self.sounds.play("potion_buff", volume=0.98, cooldown=0.0)
            self.particles.add_shake(11.0)
            self.particles.spawn_ring(sx, sy, 215.0, (255, 128, 42), duration=0.48, width=9, fill_alpha=84)
            self.particles.spawn_text(sx + 60.0, sy - 64.0, "COLOSSUS BREW! +45% FORCE & MASS!", (255, 206, 112), size=26, duration=1.5)
        elif potion_key == "feather_tonic":
            self.sounds.play("potion_buff", volume=0.95, cooldown=0.0)
            chal_g = float(getattr(self.current_level, "gravity_mult", 1.0)) if self.active_level else 1.0
            self.space.gravity = (0.0, GRAVITY * chal_g * 0.74)
            self.particles.spawn_ring(sx, sy, 195.0, (118, 248, 214), duration=0.46, width=8, fill_alpha=78)
            self.particles.spawn_text(sx + 60.0, sy - 64.0, "CELESTIAL FEATHER! LOW-G FLIGHT!", (168, 255, 232), size=26, duration=1.5)
        elif potion_key == "shield_breaker":
            self.sounds.play("potion_buff", volume=0.98, cooldown=0.0)
            self.particles.add_shake(12.0)
            self.particles.spawn_ring(castle_cx, float(GROUND_Y) - 180.0, 380.0, (72, 196, 255), duration=0.50, width=9, fill_alpha=74)
            self.particles.spawn_text(castle_cx, 255.0, "SHIELD BREAKER! ARMOR PIERCED!", (148, 234, 255), size=27, duration=1.6)
            for pig in list(self.pigs):
                if pig.alive:
                    pig.shielded_by_pylon = False
                    if getattr(pig, "raid_armor_mult", 1.0) < 1.0:
                        pig.raid_armor_mult = min(1.0, float(pig.raid_armor_mult) + 0.22)
        elif potion_key == "combo_frenzy":
            self.sounds.play("potion_buff", volume=0.96, cooldown=0.0)
            self.particles.spawn_ring(sx, sy, 215.0, GOLD, duration=0.48, width=9, fill_alpha=86)
            self.particles.spawn_text(sx + 60.0, sy - 64.0, "GOLDEN FRENZY! 2X COMBO & +35% BLAST!", GOLD, size=26, duration=1.55)
        elif potion_key == "armor_shatter":
            self.sounds.play("potion_debuff", volume=0.98, cooldown=0.0)
            self.particles.add_shake(14.0)
            self.particles.spawn_ring(castle_cx, float(GROUND_Y) - 180.0, 420.0, (255, 134, 38), duration=0.52, width=10, fill_alpha=68)
            self.particles.spawn_text(castle_cx, 255.0, "ARMOR SHATTER BREW! -40% WALL ARMOR!", (255, 168, 56), size=28, duration=1.6)
            for blk in list(self.blocks):
                if blk.alive and blk.material != "tnt":
                    blk.armor_shattered = True
                    blk.hp = max(1.0, blk.hp - blk.max_hp * 0.40)
                    blk.hit_flash = 0.25
        elif potion_key == "venom_curse":
            self.sounds.play("potion_debuff", volume=0.98, cooldown=0.0)
            self.particles.add_shake(14.0)
            self.particles.spawn_ring(castle_cx, float(GROUND_Y) - 170.0, 420.0, (148, 252, 56), duration=0.52, width=10, fill_alpha=70)
            self.particles.spawn_text(castle_cx, 255.0, "VENOM CURSE! ENEMIES TAKE +45% DMG!", (158, 255, 86), size=28, duration=1.6)
            for pig in list(self.pigs):
                if not pig.alive:
                    continue
                pig.venom_cursed = True
                pig.apply_acid(2.2)
                frac = 0.12 if (pig.is_boss or pig.is_miniboss) else 0.25
                if pig.take_damage(pig.max_hp * frac, raw_percent=True):
                    self._destroy_pig(pig)
        elif potion_key == "cryo_hex":
            self.sounds.play("potion_debuff", volume=0.98, cooldown=0.0)
            self.particles.add_shake(12.0)
            self.particles.spawn_ring(castle_cx, float(GROUND_Y) - 170.0, 420.0, (96, 236, 255), duration=0.52, width=10, fill_alpha=72)
            self.particles.spawn_text(castle_cx, 255.0, "CRYO-FRAGILE HEX! FROZEN & BRITTLE!", (138, 246, 255), size=28, duration=1.6)
            for blk in list(self.blocks):
                if blk.alive and blk.material != "tnt":
                    blk.cryo_brittle = True
                    blk.hit_flash = 0.22
            for pig in list(self.pigs):
                if pig.alive:
                    pig.apply_frost(4.5)
        else:
            # Data-driven handler for ALL 100 Buff & 100 Debuff Potions!
            eff = pot.get("effect") or {}
            is_buff = (pot.get("kind") == "BUFF")
            self.sounds.play("potion_buff" if is_buff else "potion_debuff", volume=0.95, cooldown=0.0)
            pcol = tuple(pot.get("color", GOLD))
            tx_fx, ty_fx = (sx, sy) if is_buff else (castle_cx, float(GROUND_Y) - 170.0)
            self.particles.spawn_ring(tx_fx, ty_fx, 210.0 if is_buff else 380.0, pcol, duration=0.46, width=8, fill_alpha=74)
            self.particles.spawn_text(tx_fx, ty_fx - 64.0, f"{pot['name'].upper()}! {pot['short'].upper()}", pot.get("glow", GOLD), size=24, duration=1.5)
            for stat_k in ("bird_dmg", "skill_dmg", "boss_dmg", "force_mult", "blast_radius", "combo_mult"):
                if stat_k in eff:
                    self.potion_buffs[stat_k] = max(self.potion_buffs.get(stat_k, 1.0), float(eff[stat_k]))
            if "sling_power" in eff:
                self.slingshot.launch_power_mult = max(self.slingshot.launch_power_mult, float(eff["sling_power"]) * float(getattr(self, "_challenge_launch_mult", 1.0)))
            if "gravity_mult" in eff:
                chal_g = float(getattr(self.current_level, "gravity_mult", 1.0)) if self.active_level else 1.0
                self.space.gravity = (0.0, GRAVITY * chal_g * float(eff["gravity_mult"]))
            if "extra_birds" in eff:
                avail_set = set(self._get_available_birds())
                bpool = [k for k in ("solaris", "zeus", "hades", "athena", "seraph", "chronos", "obsidian", "aether") if k in avail_set]
                eb = max(1, min(int(eff["extra_birds"]), len(bpool)))
                chosen = random.sample(bpool, k=eb)
                self.slingshot.add_bonus_birds(chosen)
                self.sounds.preload_birds(chosen)
            if eff.get("shield_break") or "armor_pierce" in eff:
                ap = float(eff.get("armor_pierce", 0.0))
                for pig in list(self.pigs):
                    if pig.alive:
                        if eff.get("shield_break"):
                            pig.shielded_by_pylon = False
                        if ap > 0.0 and getattr(pig, "raid_armor_mult", 1.0) < 1.0:
                            pig.raid_armor_mult = min(1.0, float(pig.raid_armor_mult) + ap)
            if "wall_hp_cut" in eff:
                wc = float(eff["wall_hp_cut"])
                for blk in list(self.blocks):
                    if blk.alive and blk.material != "tnt":
                        blk.armor_shattered = True
                        blk.hp = max(1.0, blk.hp - blk.max_hp * wc)
                        blk.hit_flash = 0.24
            if eff.get("brittle_walls"):
                for blk in list(self.blocks):
                    if blk.alive and blk.material != "tnt":
                        blk.cryo_brittle = True
                        blk.hit_flash = 0.20
            if "pig_hp_cut" in eff or "boss_hp_cut" in eff or eff.get("enemy_vuln") or "frost_sec" in eff or "acid_sec" in eff:
                self.particles.add_shake(12.0)
                for pig in list(self.pigs):
                    if not pig.alive:
                        continue
                    if eff.get("enemy_vuln"):
                        pig.venom_cursed = True
                    if "frost_sec" in eff:
                        pig.apply_frost(float(eff["frost_sec"]))
                    if "acid_sec" in eff:
                        pig.apply_acid(float(eff["acid_sec"]))
                    cut = float(eff.get("boss_hp_cut", 0.0)) if (pig.is_boss or pig.is_miniboss) else float(eff.get("pig_hp_cut", 0.0))
                    if cut > 0.0:
                        if pig.take_damage(pig.max_hp * cut, raw_percent=True):
                            self._destroy_pig(pig)
        return True

    def start_emerald_wheel_spin(self, count: int = 1, instant: bool = False) -> bool:
        """Spend Emeralds on Surprising Mystery Card Pulls (1x=5E, 10x=45E) with 250-Pull Pity Collab Selector!"""
        cost = WHEEL_SPIN10_COST_EMERALDS if count >= 10 else WHEEL_SPIN_COST_EMERALDS
        pulls = 10 if count >= 10 else 1
        if self.emeralds < cost:
            self._set_shop_flash(f"Need {cost - self.emeralds} more Emeralds! Raid Bosses (+100E each) to earn Emeralds!")
            return False

        self.emeralds -= cost
        self.wheel_spins += pulls
        new_cards: list[dict] = []
        tot_gold = 0
        tot_em = 0
        tot_pots = 0
        new_tickets = 0
        pity_hit = False

        for _ in range(pulls):
            self.pity_counter += 1
            hit_pity = self.pity_counter >= GACHA_PITY_MAX
            if hit_pity:
                self.pity_counter -= GACHA_PITY_MAX
                pity_hit = True
            card = roll_gacha_card_pull(guaranteed_collab=hit_pity)
            if instant:
                card["revealed"] = True
            new_cards.append(card)
            rt = card["reward_type"]
            if rt == "collab_selector":
                new_tickets += 1
            elif rt == "gold":
                tot_gold += int(card["amount"])
            elif rt == "emerald":
                tot_em += int(card["amount"])
            elif rt in ("buff_potion", "debuff_potion") and card.get("potion_key"):
                pk = str(card["potion_key"])
                self.potions[pk] = self.potions.get(pk, 0) + 1
                tot_pots += 1

        self.gold += tot_gold
        self.emeralds += tot_em
        self.collab_selector_tickets += new_tickets
        self.pull_cards = new_cards
        self.wheel_spinning = False
        self.wheel_last_jackpot = (new_tickets > 0)
        self._save_records()

        if new_tickets > 0:
            self.sounds.play("wheel_jackpot", volume=1.0, cooldown=0.0)
            src_s = "250-PULL PITY GUARANTEE!" if pity_hit else "0.5% MYTHIC COLLAB CARD!"
            self.wheel_last_msg = f"{src_s} +{new_tickets} Collab Selector Ticket! Pick ANY Collab Bird on the right!"
            self._set_shop_flash(self.wheel_last_msg, dur=5.0)
        else:
            self.sounds.play("wheel_win", volume=0.90, cooldown=0.0)
            parts: list[str] = []
            if tot_gold:
                parts.append(f"+{tot_gold:,} Gold")
            if tot_em:
                parts.append(f"+{tot_em} Emeralds")
            if tot_pots:
                parts.append(f"+{tot_pots} Potion" + ("s" if tot_pots > 1 else ""))
            self.wheel_last_msg = f"Pulled {pulls}x Mystery Cards: " + " • ".join(parts) + f"  (Pity {self.pity_counter}/{GACHA_PITY_MAX})"
        return True

    def flip_pull_card(self, idx: int) -> None:
        if 0 <= idx < len(self.pull_cards) and not self.pull_cards[idx].get("revealed", False):
            self.pull_cards[idx]["revealed"] = True
            if self.pull_cards[idx].get("reward_type") == "collab_selector":
                self.sounds.play("wheel_jackpot", volume=1.0, cooldown=0.0)
            else:
                self.sounds.play("star_ping", volume=0.78, cooldown=0.04)

    def flip_all_pull_cards(self) -> None:
        any_m = False
        for c in self.pull_cards:
            if not c.get("revealed", False):
                c["revealed"] = True
                if c.get("reward_type") == "collab_selector":
                    any_m = True
        self.sounds.play("wheel_jackpot" if any_m else "wheel_win", volume=0.95, cooldown=0.0)

    def claim_collab_choice(self, ckey: str) -> bool:
        """Spend 1 Collab Selector Ticket (from 250-Pull Pity or 0.5% Card) to UNLOCK the exact Collab Bird chosen!"""
        if self.collab_selector_tickets <= 0:
            return False
        if ckey not in LIMITED_CHARACTER_KEYS or ckey in self.unlocked_limited:
            return False
        self.collab_selector_tickets -= 1
        self.unlocked_limited.append(ckey)
        if self.campaign_champion is None:
            self.campaign_champion = ckey
        self._save_records()
        info_map = {d["key"]: d["name"] for d in LIMITED_CHARACTER_INFO}
        cname = info_map.get(ckey, ckey.title())
        self.sounds.play("wheel_jackpot", volume=1.0, cooldown=0.0)
        self.wheel_last_jackpot = True
        self.wheel_last_msg = f"UNLOCKED {cname.upper()} BY CHOICE! ({self.collab_selector_tickets} Tickets Left)"
        self._set_shop_flash(self.wheel_last_msg, dur=4.5)
        return True

    def _finalize_wheel_spin(self) -> None:
        self.wheel_spinning = False
        rolls = list(self.wheel_pending_rolls)
        self.wheel_pending_rolls.clear()
        if not rolls:
            return

        total_gold = 0
        total_emeralds = 0
        potions_won: list[str] = []
        limited_won: list[str] = []
        buff_keys = [k for k in POTION_ORDER if POTION_BY_KEY[k]["kind"] == "BUFF"]
        debuff_keys = [k for k in POTION_ORDER if POTION_BY_KEY[k]["kind"] == "DEBUFF"]

        for seg_idx in rolls:
            seg = WHEEL_SEGMENTS[seg_idx]
            rtype = seg["reward_type"]
            if rtype in ("collab_char", "limited_char"):
                locked = [k for k in LIMITED_CHARACTER_KEYS if k not in self.unlocked_limited]
                if locked:
                    win_k = random.choice(locked)
                    self.unlocked_limited.append(win_k)
                    if self.campaign_champion is None:
                        self.campaign_champion = win_k
                    limited_won.append(win_k)
                else:
                    # All 6 Collab Birds already owned -> Collab Duplicate Mega Jackpot!
                    dupe_k = random.choice(LIMITED_CHARACTER_KEYS)
                    total_gold += 15000
                    total_emeralds += 25
                    limited_won.append(f"DUPE:{dupe_k}")
            elif rtype == "gold":
                total_gold += int(seg["amount"])
            elif rtype == "emerald":
                total_emeralds += int(seg["amount"])
            elif rtype == "buff_potion":
                pk = random.choice(buff_keys)
                self.potions[pk] = self.potions.get(pk, 0) + 1
                potions_won.append(POTION_BY_KEY[pk]["name"])
            elif rtype == "debuff_potion":
                pk = random.choice(debuff_keys)
                self.potions[pk] = self.potions.get(pk, 0) + 1
                potions_won.append(POTION_BY_KEY[pk]["name"])

        self.gold += total_gold
        self.emeralds += total_emeralds
        self._save_records()

        if limited_won:
            self.wheel_last_jackpot = True
            self.sounds.play("wheel_jackpot", volume=1.0, cooldown=0.0)
            info_map = {d["key"]: d["name"] for d in LIMITED_CHARACTER_INFO}
            names: list[str] = []
            for k in limited_won:
                if k.startswith("DUPE:"):
                    cname = info_map.get(k.split(":", 1)[1], "Collab Legend")
                    names.append(f"{cname} Owned Bonus (+15,000 G & +25 Gems)")
                else:
                    names.append(f"UNLOCKED {info_map.get(k, k)}")
            self.wheel_last_msg = f"0.5% COLLAB JACKPOT! {', '.join(names)}!"
            self._set_shop_flash(self.wheel_last_msg, dur=4.5)
        else:
            self.wheel_last_jackpot = False
            self.sounds.play("wheel_win", volume=0.90, cooldown=0.0)
            parts: list[str] = []
            if total_gold:
                parts.append(f"+{total_gold:,} Gold")
            if total_emeralds:
                parts.append(f"+{total_emeralds} Emeralds")
            if potions_won:
                parts.append(f"+{len(potions_won)} Potion" + ("s" if len(potions_won) > 1 else f" ({potions_won[0]})"))
            prefix = f"{len(rolls)}x Spin Result: " if len(rolls) > 1 else "Won: "
            self.wheel_last_msg = prefix + " • ".join(parts)

    # ------------------------------------------------------------------
    # Input & UI Actions
    # ------------------------------------------------------------------

    def _trigger_ui_action(self, action: str) -> None:
        if action == "toggle_mute":
            muted = self.sounds.toggle_mute()
            if not muted:
                self.sounds.play("ui_click", volume=0.80, cooldown=0.0)
            return
        if action == "toggle_fullscreen":
            self.toggle_fullscreen()
            self.sounds.play("ui_click", volume=0.80, cooldown=0.0)
            return
        if action == "reset_save":
            if self._reset_confirm_timer > 0.0:
                self.reset_local_save()
                self.sounds.play("ui_click", volume=0.90, cooldown=0.0)
                self._load_level(0, start_playing=False)
            else:
                self._reset_confirm_timer = 3.8
                self.sounds.play("ui_click", volume=0.80, cooldown=0.0)
            return
        if not action.startswith("sel_add:"):
            self.sounds.play("ui_click", volume=0.75, cooldown=0.04)
        if action == "campaign_map":
            self.slingshot.cancel_drag()
            self.panning_sky = False
            self.campaign_page = self.current_level_idx // 10
            self.state = "campaign"
        elif action == "camp_prev":
            total_cp = max(1, (len(self.levels) + 9) // 10)
            self.campaign_page = (self.campaign_page - 1) % total_cp
        elif action == "camp_next":
            total_cp = max(1, (len(self.levels) + 9) // 10)
            self.campaign_page = (self.campaign_page + 1) % total_cp
        elif action == "camp_m50":
            self.campaign_page = max(0, self.campaign_page - 5)
        elif action == "camp_p50":
            total_cp = max(1, (len(self.levels) + 9) // 10)
            self.campaign_page = min(total_cp - 1, self.campaign_page + 5)
        elif action.startswith("camp_page:"):
            total_cp = max(1, (len(self.levels) + 9) // 10)
            self.campaign_page = max(0, min(total_cp - 1, int(action.split(":", 1)[1])))
        elif action == "open_endless_select":
            self.open_endless_selector(for_next_wave=False)
        elif action == "open_boss_raid":
            self.open_boss_raid_selector(for_next=False)
        elif action == "edit_next_wave_squad":
            self.open_endless_selector(for_next_wave=True)
        elif action == "edit_campaign_squad":
            self.open_campaign_selector(self.current_level_idx)
        elif action == "pause_switch":
            if self.mode == "boss_raid":
                self.open_boss_raid_selector(for_next=False)
            elif self.mode == "endless":
                self.open_endless_selector(for_next_wave=False)
            else:
                self.open_campaign_selector(self.current_level_idx)
        elif action == "sel_back":
            if self.selector_mode == "boss_raid":
                self.state = self.state_before_selector if self.state_before_selector in ("title", "victory", "paused") else "title"
            elif self.selector_mode == "campaign":
                self.state = self.state_before_selector if self.state_before_selector in ("campaign", "victory", "paused") else "campaign"
            else:
                self.state = "victory" if self.endless_select_for_next_wave else "title"
        elif action == "sel_wave_prev":
            if self.selector_mode == "boss_raid":
                self.boss_raid_stage = max(1, self.boss_raid_stage - 1)
                _, _, _, _, max_pts, _ = self._get_selector_context()
                self.boss_raid_selected_squad = sanitize_squad_for_budget(self.boss_raid_selected_squad, max_pts, self._get_available_birds())
        elif action == "sel_wave_next":
            if self.selector_mode == "boss_raid":
                max_unl = self.get_max_unlocked_boss_raid_stage()
                if self.boss_raid_stage < max_unl:
                    self.boss_raid_stage = self.boss_raid_stage + 1
                    _, _, _, _, max_pts, _ = self._get_selector_context()
                    self.boss_raid_selected_squad = sanitize_squad_for_budget(self.boss_raid_selected_squad, max_pts, self._get_available_birds())
                else:
                    self._set_selector_flash(f"Defeat Boss Raid Lv.{max_unl} first to unlock Lv.{max_unl + 1}!", 2.2)
        elif action == "sel_wave_jump25":
            if self.selector_mode == "boss_raid":
                max_unl = self.get_max_unlocked_boss_raid_stage()
                if self.boss_raid_stage < max_unl:
                    self.boss_raid_stage = min(max_unl, self.boss_raid_stage + 10)
                    _, _, _, _, max_pts, _ = self._get_selector_context()
                    self.boss_raid_selected_squad = sanitize_squad_for_budget(self.boss_raid_selected_squad, max_pts, self._get_available_birds())
                else:
                    self._set_selector_flash(f"Defeat Boss Raid Lv.{max_unl} first to unlock Lv.{max_unl + 1}!", 2.2)
        elif action.startswith("sel_cat:"):
            cat = action.split(":", 1)[1]
            if cat in BIRD_TIER_CATEGORIES:
                self.selector_category = cat
                self.endless_select_page = 0
                self.selector_flash_msg = ""
        elif action == "sel_prev":
            filt = filter_birds_by_tier(BIRD_ORDER, self.selector_category)
            num_pages = max(1, (len(filt) + 9) // 10)
            self.endless_select_page = (self.endless_select_page - 1) % num_pages
        elif action == "sel_next":
            filt = filter_birds_by_tier(BIRD_ORDER, self.selector_category)
            num_pages = max(1, (len(filt) + 9) // 10)
            self.endless_select_page = (self.endless_select_page + 1) % num_pages
        elif action.startswith("sel_page:"):
            filt = filter_birds_by_tier(BIRD_ORDER, self.selector_category)
            num_pages = max(1, (len(filt) + 9) // 10)
            self.endless_select_page = int(action.split(":", 1)[1]) % num_pages
        elif action.startswith("sel_add:"):
            bkey = action.split(":", 1)[1]
            sel_mode, _, _, _, max_pts, squad_ref = self._get_selector_context()
            allowed = (bkey not in LIMITED_CHARACTER_KEYS) or (bkey in self.unlocked_limited)
            if not (allowed and bkey in BIRD_ORDER):
                self.sounds.play("ui_click", volume=0.55, cooldown=0.04)
            elif bkey in squad_ref:
                # NO DUPLICATES! Clicking an already-equipped bird cleanly removes (toggles) it!
                squad_ref.remove(bkey)
                self._set_selector_flash(f"Removed {bkey.title()} (No duplicate birds allowed — click again to re-equip!)", 1.6)
                self.sounds.play("ui_click", volume=0.62, cooldown=0.04)
                self._save_records()
            else:
                cost = get_bird_points(bkey)
                used_pts = get_squad_points(squad_ref)
                if len(squad_ref) >= 16:
                    self._set_selector_flash("Max 16 unique birds in launch queue!", 1.8)
                    self.sounds.play("ui_click", volume=0.50, cooldown=0.04)
                elif used_pts + cost <= max_pts:
                    squad_ref.append(bkey)
                    self.selector_flash_msg = ""
                    self.sounds.play_bird_voice(bkey, volume=0.78, cooldown=0.05)
                    self._save_records()
                else:
                    rem = max(0, max_pts - used_pts)
                    self._set_selector_flash(
                        f"NOT ENOUGH POINTS! {get_bird_tier(bkey)} costs {cost} pts (only {rem} pts left of {max_pts})!",
                        2.2,
                    )
                    self.sounds.play("ui_click", volume=0.50, cooldown=0.04)
        elif action.startswith("sel_remove:"):
            idx = int(action.split(":", 1)[1])
            _, _, _, _, _, squad_ref = self._get_selector_context()
            if 0 <= idx < len(squad_ref):
                squad_ref.pop(idx)
                self._save_records()
        elif action == "sel_clear":
            _, _, _, _, _, squad_ref = self._get_selector_context()
            squad_ref.clear()
            self._save_records()
        elif action == "sel_random":
            sel_mode, _, _, _, max_pts, squad_ref = self._get_selector_context()
            new_sq = build_random_squad_for_budget(max_pts, self._get_available_birds())
            squad_ref[:] = new_sq
            self.selector_flash_msg = ""
            self._save_records()
        elif action == "sel_launch":
            sel_mode, _, _, _, max_pts, squad_ref = self._get_selector_context()
            avail = self._get_available_birds()
            clean_sq = sanitize_squad_for_budget(squad_ref, max_pts, avail)
            if not clean_sq:
                clean_sq = build_random_squad_for_budget(max_pts, avail)
            squad_ref[:] = clean_sq
            self._save_records()
            if sel_mode == "boss_raid":
                if self.boss_raid_select_for_next:
                    self.boss_raid_select_for_next = False
                    self.boss_raid_stage += 1
                self.start_boss_raid_run(custom_birds=clean_sq)
            elif sel_mode == "campaign":
                self._load_level(self.campaign_select_level_idx, start_playing=True, custom_birds=clean_sq)
            else:
                if self.endless_select_for_next_wave:
                    self.endless_select_for_next_wave = False
                    self._load_next_endless_wave()
                else:
                    self.start_endless_run(custom_birds=clean_sq)
        elif action == "open_shop":
            self.open_shop("slingshots")
        elif action == "open_shop_wheel":
            self.open_shop("wheel")
        elif action == "shop_close":
            if self.wheel_spinning:
                self.wheel_angle = self.wheel_target_angle % math.tau
                self._finalize_wheel_spin()
            self.state = self.state_before_shop
        elif action.startswith("shop_tab:"):
            self.shop_tab = action.split(":", 1)[1]
        elif action == "shop_skin_prev":
            num_p = max(1, (len(SLINGSHOT_SKINS) + 9) // 10)
            self.shop_skin_page = (self.shop_skin_page - 1) % num_p
        elif action == "shop_skin_next":
            num_p = max(1, (len(SLINGSHOT_SKINS) + 9) // 10)
            self.shop_skin_page = (self.shop_skin_page + 1) % num_p
        elif action == "shop_potion_prev":
            num_bp = max(1, (len(BUFF_POTIONS) + 3) // 4)
            self.shop_potion_page = (self.shop_potion_page - 1) % num_bp
        elif action == "shop_potion_next":
            num_bp = max(1, (len(BUFF_POTIONS) + 3) // 4)
            self.shop_potion_page = (self.shop_potion_page + 1) % num_bp
        elif action == "shop_potion_prev5":
            num_bp = max(1, (len(BUFF_POTIONS) + 3) // 4)
            self.shop_potion_page = (self.shop_potion_page - 5) % num_bp
        elif action == "shop_potion_next5":
            num_bp = max(1, (len(BUFF_POTIONS) + 3) // 4)
            self.shop_potion_page = (self.shop_potion_page + 5) % num_bp
        elif action == "shop_debuff_prev":
            num_dp = max(1, (len(DEBUFF_POTIONS) + 3) // 4)
            self.shop_debuff_page = (self.shop_debuff_page - 1) % num_dp
        elif action == "shop_debuff_next":
            num_dp = max(1, (len(DEBUFF_POTIONS) + 3) // 4)
            self.shop_debuff_page = (self.shop_debuff_page + 1) % num_dp
        elif action == "shop_debuff_prev5":
            num_dp = max(1, (len(DEBUFF_POTIONS) + 3) // 4)
            self.shop_debuff_page = (self.shop_debuff_page - 5) % num_dp
        elif action == "shop_debuff_next5":
            num_dp = max(1, (len(DEBUFF_POTIONS) + 3) // 4)
            self.shop_debuff_page = (self.shop_debuff_page + 5) % num_dp
        elif action.startswith("shop_flip_card:"):
            self.flip_pull_card(int(action.split(":", 1)[1]))
        elif action == "shop_flip_all":
            self.flip_all_pull_cards()
        elif action.startswith("shop_claim_collab:"):
            self.claim_collab_choice(action.split(":", 1)[1])
        elif action == "toggle_potion_bag":
            self.potion_bag_open = not self.potion_bag_open
            if self.potion_bag_open:
                self.slingshot.cancel_drag()
                self.panning_sky = False
        elif action.startswith("bag_filter:"):
            self.bag_filter = action.split(":", 1)[1]
            self.bag_page = 0
        elif action == "bag_prev":
            self.bag_page = max(0, self.bag_page - 1)
        elif action == "bag_next":
            self.bag_page += 1
        elif action == "hud_potion_page_toggle":
            num_hp = max(1, (len(POTION_ORDER) + 6) // 7)
            self.hud_potion_page = (self.hud_potion_page + 1) % num_hp
        elif action.startswith("shop_skin_page:"):
            num_p = max(1, (len(SLINGSHOT_SKINS) + 9) // 10)
            self.shop_skin_page = int(action.split(":", 1)[1]) % num_p
        elif action.startswith("shop_select_skin:"):
            skey = action.split(":", 1)[1]
            self.shop_selected_skin = skey
            if skey in self.owned_slingshots:
                self.equipped_slingshot = skey
                self.slingshot.set_skin(skey)
                self._save_records()
        elif action.startswith("shop_equip_skin:"):
            skey = action.split(":", 1)[1]
            if skey in self.owned_slingshots:
                self.equipped_slingshot = skey
                self.slingshot.set_skin(skey)
                self._save_records()
                self._set_shop_flash(f"Equipped {SLINGSHOT_SKIN_BY_KEY[skey]['name']}!")
        elif action.startswith("shop_buy_skin:"):
            self.buy_slingshot_skin(action.split(":", 1)[1])
        elif action.startswith("shop_buy_potion:"):
            parts = action.split(":")
            if len(parts) == 3:
                self.buy_potion(parts[1], int(parts[2]))
        elif action == "shop_spin_1":
            self.start_emerald_wheel_spin(1)
        elif action == "shop_spin_10":
            self.start_emerald_wheel_spin(10)
        elif action.startswith("lobby_spotlight:"):
            ck = action.split(":", 1)[1]
            if ck in LIMITED_CHARACTER_KEYS:
                self.lobby_spotlight_key = ck
                self.sounds.play_bird_voice(ck, volume=0.85, cooldown=0.05)
        elif action.startswith("shop_toggle_champ:"):
            ck = action.split(":", 1)[1]
            if ck in self.unlocked_limited:
                self.campaign_champion = None if self.campaign_champion == ck else ck
                self._save_records()
                if self.campaign_champion:
                    self._set_shop_flash("Campaign Lead Equipped! Joins slot #1 in Campaign!")
                else:
                    self._set_shop_flash("Campaign Lead unequipped.")
        elif action.startswith("use_potion:"):
            self.use_potion(action.split(":", 1)[1])
        elif action == "shop_noop":
            pass
        elif action.startswith("level:"):
            idx = int(action.split(":", 1)[1])
            # Campaign uses the SAME Point-Budget No-Duplicate Bird Selection screen as Endless!
            self.open_campaign_selector(idx)
        elif action == "guide":
            if self.state != "guide":
                self.state_before_guide = self.state
                self.state = "guide"
        elif action == "guide_prev":
            num_pages = max(1, (len(BIRD_ORDER) + 9) // 10)
            self.guide_page = (self.guide_page - 1) % num_pages
        elif action == "guide_next":
            num_pages = max(1, (len(BIRD_ORDER) + 9) // 10)
            self.guide_page = (self.guide_page + 1) % num_pages
        elif action == "yuno_spirit_dive":
            if self.state == "playing" and self.turn_phase == "aiming":
                loaded = self.slingshot.loaded_bird
                if loaded is not None and hasattr(loaded, "activate_spirit_dive"):
                    loaded.activate_spirit_dive(self)
        elif action in ("asta_devil_union", "yami_devil_union"):
            if self.state == "playing" and self.turn_phase == "aiming":
                loaded = self.slingshot.loaded_bird
                if loaded is not None and hasattr(loaded, "activate_devil_union"):
                    loaded.activate_devil_union(self)
        elif action == "noelle_open_picker":
            if self.state == "playing" and self.turn_phase == "aiming":
                loaded = self.slingshot.loaded_bird
                if loaded is not None and loaded.bird_key == "noelle":
                    if (not getattr(loaded, "elixir_paid", False)) and self.potions.get("union_elixir", 0) <= 0:
                        self.consume_union_elixir("SPIRIT DIVE / VALKYRIE")
                    else:
                        self.slingshot.cancel_drag()
                        self.panning_sky = False
                        self.noelle_picker_open = True
                        self.sounds.play("noelle_picker_open", volume=0.92, cooldown=0.04)
        elif action == "noelle_picker_close":
            self.noelle_picker_open = False
        elif action.startswith("noelle_form:"):
            form_key = action.split(":", 1)[1]
            self.noelle_picker_open = False
            if self.state == "playing" and self.turn_phase == "aiming":
                loaded = self.slingshot.loaded_bird
                if loaded is not None and hasattr(loaded, "transform_form"):
                    loaded.transform_form(form_key, self)
        elif action.startswith("guide_page:"):
            num_pages = max(1, (len(BIRD_ORDER) + 9) // 10)
            self.guide_page = int(action.split(":", 1)[1]) % num_pages
        elif action == "close_guide":
            self.state = self.state_before_guide
        elif action == "pause":
            if self.state == "playing":
                self.slingshot.cancel_drag()
                self.panning_sky = False
                self.state = "paused"
        elif action == "resume":
            if self.state == "paused":
                self.state = "playing"
        elif action == "restart":
            if self.mode == "boss_raid":
                self.start_boss_raid_run(custom_birds=self.boss_raid_selected_squad)
            elif self.mode == "endless":
                self.start_endless_run(custom_birds=self.endless_selected_squad)
            else:
                self._load_level(self.current_level_idx, start_playing=True, custom_birds=self._active_campaign_custom_squad)
        elif action == "next":
            if self.mode == "boss_raid":
                self._load_next_boss_raid_stage()
            elif self.mode == "endless":
                self._load_next_endless_wave()
            else:
                next_idx = (self.current_level_idx + 1) % len(self.levels)
                if (next_idx + 1) <= self.get_max_unlocked_campaign_level():
                    self.open_campaign_selector(next_idx)
                else:
                    self.particles.spawn_text(self.cam_x + SCREEN_WIDTH * 0.5, 290.0, f"PASS LEVEL {self.current_level_idx + 1} FIRST!", (255, 132, 132), size=24, duration=1.4)
        elif action == "menu":
            self._load_level(self.current_level_idx, start_playing=False)
        elif action == "pan_left":
            self.cam_manual_override = True
            self.cam_target_x = 0.0
        elif action == "pan_right":
            self.cam_manual_override = True
            self.cam_target_x = CAMERA_MAX_X
        elif action == "cycle_graphics":
            self.cycle_graphics_quality()
        elif action.startswith("set_graphics:"):
            self.set_graphics_quality(action.split(":", 1)[1])
        self._sync_lobby_music()

    def _activate_flying_bird_ability(self) -> bool:
        for bird in list(self.active_birds):
            if bird.can_activate_ability():
                return bird.activate_ability(self)
        return False

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F11 or (event.key == pygame.K_RETURN and (event.mod & pygame.KMOD_ALT)):
                self._trigger_ui_action("toggle_fullscreen")
                return
            if event.key == pygame.K_m:
                self._trigger_ui_action("toggle_mute")
                return

            if event.key == pygame.K_ESCAPE:
                if self.state == "shop":
                    self._trigger_ui_action("shop_close")
                elif self.state == "playing" and self.potion_bag_open:
                    self.potion_bag_open = False
                elif self.state == "playing" and self.noelle_picker_open:
                    self.noelle_picker_open = False
                elif self.state == "guide":
                    self._trigger_ui_action("close_guide")
                elif self.state == "endless_select":
                    self._trigger_ui_action("sel_back")
                elif self.state == "campaign":
                    self._trigger_ui_action("menu")
                elif self.state == "playing":
                    self._trigger_ui_action("pause")
                elif self.state == "paused":
                    self._trigger_ui_action("resume")
                elif self.state in ("victory", "gameover"):
                    self._trigger_ui_action("menu")
                return

            if self.state == "playing" and not self.noelle_picker_open:
                if event.key == pygame.K_b:
                    self._trigger_ui_action("toggle_potion_bag")
                    return
                if self.potion_bag_open:
                    return

            if self.state == "playing" and self.noelle_picker_open:
                if event.key in (pygame.K_1, pygame.K_KP1):
                    self._trigger_ui_action("noelle_form:valkyrie")
                elif event.key in (pygame.K_2, pygame.K_KP2):
                    self._trigger_ui_action("noelle_form:undine")
                elif event.key in (pygame.K_3, pygame.K_KP3):
                    self._trigger_ui_action("noelle_form:leviathan")
                return

            if self.state == "campaign":
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    self._trigger_ui_action("camp_prev")
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self._trigger_ui_action("camp_next")
                return

            if self.state == "guide":
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    self._trigger_ui_action("guide_prev")
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self._trigger_ui_action("guide_next")
                return

            if self.state == "endless_select":
                cat_keys = {
                    pygame.K_1: "all", pygame.K_KP1: "all",
                    pygame.K_2: "Legendary", pygame.K_KP2: "Legendary",
                    pygame.K_3: "Exotic", pygame.K_KP3: "Exotic",
                    pygame.K_4: "Epic", pygame.K_KP4: "Epic",
                    pygame.K_5: "Rare", pygame.K_KP5: "Rare",
                    pygame.K_6: "Common", pygame.K_KP6: "Common",
                }
                if event.key in cat_keys:
                    self._trigger_ui_action(f"sel_cat:{cat_keys[event.key]}")
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    self._trigger_ui_action("sel_prev")
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self._trigger_ui_action("sel_next")
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._trigger_ui_action("sel_launch")
                return

            if event.key == pygame.K_r and self.state in ("playing", "paused", "victory", "gameover"):
                if self.mode == "endless" and self.state == "gameover":
                    self._trigger_ui_action("open_endless_select")
                else:
                    self._trigger_ui_action("restart")
                return

            if event.key == pygame.K_n and self.state in ("playing", "victory", "gameover"):
                self._trigger_ui_action("next")
                return

            if event.key == pygame.K_g and self.state in ("title", "campaign", "playing", "paused"):
                self._trigger_ui_action("guide")
                return

            if event.key == pygame.K_SPACE and self.state == "playing":
                if self.turn_phase == "flying":
                    self._activate_flying_bird_ability()
                elif self.turn_phase == "aiming":
                    loaded = self.slingshot.loaded_bird
                    if loaded is not None and hasattr(loaded, "activate_spirit_dive"):
                        loaded.activate_spirit_dive(self)
                    elif loaded is not None and hasattr(loaded, "activate_devil_union"):
                        loaded.activate_devil_union(self)
                    elif loaded is not None and loaded.bird_key == "noelle":
                        self._trigger_ui_action("noelle_open_picker")
                elif self.turn_phase == "settling" and self.settle_wait_timer > 0.35:
                    self.settle_wait_timer = 99.0
                return

            if event.key in (pygame.K_RETURN, pygame.K_SPACE) and self.state == "title":
                self._trigger_ui_action("campaign_map")
                return

        elif event.type == pygame.MOUSEWHEEL and self.state == "playing":
            self.cam_manual_override = True
            self.intro_pan_timer = 0.0
            self.cam_target_x = max(0.0, min(CAMERA_MAX_X, self.cam_target_x - event.y * 120.0))

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            for btn in self._active_ui_buttons:
                if btn.contains((mx, my)):
                    self._trigger_ui_action(btn.action)
                    return

            if self.state != "playing":
                return

            if self.potion_bag_open:
                return

            if self.noelle_picker_open:
                self.noelle_picker_open = False
                return

            self.intro_pan_timer = 0.0

            if self.turn_phase == "flying":
                if self._activate_flying_bird_ability():
                    return
                self.panning_sky = True
                self.pan_last_mouse_x = mx
                self.cam_manual_override = True
                return

            if self.turn_phase == "aiming":
                world_pos = (mx + self.cam_x, float(my))
                if self.slingshot.try_start_drag(world_pos):
                    self.sounds.play_slingshot_grab()
                    self.cam_manual_override = False
                    self.cam_target_x = 0.0
                    return

            self.panning_sky = True
            self.pan_last_mouse_x = mx
            self.cam_manual_override = True

        elif event.type == pygame.MOUSEMOTION:
            mx, my = event.pos
            if self.state == "playing":
                if self.slingshot.dragging:
                    if self.slingshot.update_drag((mx + self.cam_x, float(my))):
                        self.sounds.play_slingshot_stretch(self.slingshot.get_pull_ratio())
                elif self.panning_sky:
                    dx = mx - self.pan_last_mouse_x
                    self.pan_last_mouse_x = mx
                    self.cam_target_x = max(0.0, min(CAMERA_MAX_X, self.cam_target_x - dx * 1.15))
                    self.cam_x = self.cam_target_x

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.panning_sky = False
            if self.state == "playing" and self.slingshot.dragging:
                launched = self.slingshot.release_drag()
                if launched is not None:
                    bird, launch_pos, launch_vel = launched
                    for p_alive in self.pigs:
                        if p_alive.alive and hasattr(p_alive, "reset_turn_damage"):
                            p_alive.reset_turn_damage()
                    bird.launch(self.space, launch_pos, launch_vel)
                    self.active_birds = [bird]
                    self.level_launches += 1
                    self.level_shot_kills = 0
                    self.turn_phase = "flying"
                    self.cam_manual_override = False
                    self.settle_wait_timer = 0.0
                    self.sounds.play("launch", volume=0.92, cooldown=0.04)
                    self.sounds.play_bird_voice(bird.bird_key, volume=0.95, cooldown=0.05)
                    self.particles.spawn_feathers(launch_pos[0], launch_pos[1], bird.primary_color, count=5)
                elif self.slingshot.last_was_short_click:
                    loaded = self.slingshot.loaded_bird
                    if loaded is not None and hasattr(loaded, "activate_spirit_dive"):
                        loaded.activate_spirit_dive(self)
                    elif loaded is not None and hasattr(loaded, "activate_devil_union"):
                        loaded.activate_devil_union(self)
                    elif loaded is not None and loaded.bird_key == "noelle":
                        self._trigger_ui_action("noelle_open_picker")

    # ------------------------------------------------------------------
    # Simulation Step
    # ------------------------------------------------------------------

    def _is_world_calm(self) -> bool:
        if (
            self._delayed_tnt
            or self.dying_pigs
            or self.time_vanishes
            or self.void_vanishes
            or any(e.alive for e in self.eggs)
            or any(p.alive for p in self.projectiles)
            or any(s.alive for s in self.chrono_spheres)
            or any(a.alive for a in self.athena_arrows)
            or any(d.alive for d in self.gojo_domains)
            or any(d.alive for d in self.sukuna_domains)
            or any(d.alive for d in self.yami_dark_magics)
            or any(d.alive for d in self.yuno_wind_magics)
            or any(d.alive for d in self.asta_anti_magics)
            or any(d.alive for d in self.noelle_water_magics)
            or any(ts.alive for ts in self.tier_skills)
        ):
            return False
        for block in self.blocks:
            if block.alive and (block.bubble_timer > 0.0 or block.anti_grav_timer > 0.0 or block.body.velocity.length > 34.0):
                return False
        for pig in self.pigs:
            if pig.alive and (pig.bubble_timer > 0.0 or pig.anti_grav_timer > 0.0 or getattr(pig, "water_bubble_drop_armed", False) or pig.body.velocity.length > 26.0):
                return False
        return True

    def _get_current_hud_bird(self) -> tuple[Bird | None, bool]:
        if self.turn_phase == "flying":
            for b in self.active_birds:
                if b.alive and not b.is_clone:
                    return (b, True)
            for b in self.active_birds:
                if b.alive:
                    return (b, True)
        return (self.slingshot.get_active_preview_bird(), False)

    def update(self, dt: float) -> None:
        self.anim_time += dt
        self.background.update(dt)
        if self._reset_confirm_timer > 0.0:
            self._reset_confirm_timer = max(0.0, self._reset_confirm_timer - dt)
        if self.selector_flash_timer > 0.0:
            self.selector_flash_timer = max(0.0, self.selector_flash_timer - dt)
            if self.selector_flash_timer <= 0.0:
                self.selector_flash_msg = ""

        if self.state in ("title", "campaign", "endless_select"):
            self.cam_x = 340.0 + math.sin(self.anim_time * 0.25) * 240.0
            return

        if self.state == "shop":
            if self.shop_flash_timer > 0.0:
                self.shop_flash_timer = max(0.0, self.shop_flash_timer - dt)
                if self.shop_flash_timer <= 0.0:
                    self.shop_flash_msg = ""
            if self.wheel_spinning:
                self.wheel_spin_timer += dt
                u = min(1.0, self.wheel_spin_timer / max(0.01, self.wheel_spin_dur))
                eased = 1.0 - (1.0 - u) ** 3.4
                self.wheel_angle = self.wheel_start_angle + (self.wheel_target_angle - self.wheel_start_angle) * eased
                seg_half = math.tau / (len(WHEEL_SEGMENTS) * 2.0)
                peg_now = int(self.wheel_angle / seg_half)
                if peg_now != self._wheel_last_peg:
                    self._wheel_last_peg = peg_now
                    self.sounds.play("wheel_tick", volume=0.72, cooldown=0.025)
                if u >= 1.0:
                    self.wheel_angle = self.wheel_target_angle % math.tau
                    self._finalize_wheel_spin()
            return

        if self.state in ("paused", "guide"):
            return

        if self.state == "victory":
            self.victory_elapsed += dt
            for ch in self.chests:
                ch.update(dt)
            self.particles.update(dt)
            return

        if self.state == "gameover":
            self.particles.update(dt)
            return

        # --- PLAYING STATE ---
        if self.potion_bag_open:
            return
        # Crisp arcade micro hit-stop on massive boss/pylon/combo kills!
        if self.hitstop_timer > 0.0:
            self.hitstop_timer = max(0.0, self.hitstop_timer - dt)
            self.particles.update(dt * 0.35)
            return

        # Live Destruction Combo Streak decay
        if self.combo_timer > 0.0:
            self.combo_timer = max(0.0, self.combo_timer - dt)
            if self.combo_timer <= 0.0:
                self.combo_count = 0
                self.combo_mult = 1.0

        if self.settle_grace_timer > 0.0:
            self.settle_grace_timer = max(0.0, self.settle_grace_timer - dt)

        if not self.headless:
            keys = pygame.key.get_pressed()
            pan_dir = 0.0
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                pan_dir -= 1.0
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                pan_dir += 1.0
            if pan_dir != 0.0 and not self.slingshot.dragging:
                self.cam_manual_override = True
                self.intro_pan_timer = 0.0
                self.cam_target_x = max(0.0, min(CAMERA_MAX_X, self.cam_target_x + pan_dir * CAMERA_PAN_SPEED * dt))

        if self._delayed_tnt:
            still_waiting: list[tuple[float, Block]] = []
            for t_rem, tnt_blk in self._delayed_tnt:
                t_rem -= dt
                if t_rem <= 0.0:
                    if tnt_blk.alive:
                        self._destroy_block(tnt_blk)
                else:
                    still_waiting.append((t_rem, tnt_blk))
            self._delayed_tnt = still_waiting

        # Active level play clock (for Speed Clear Star Tasks — pauses during victory bonus & pause menu!)
        if self.turn_phase in ("aiming", "flying", "settling"):
            self.level_elapsed += dt

        mcfg = getattr(self, "_challenge_cfg", {}) or {}
        # Dynamic Gravity Pulse Waves (e.g. Gravity Pulse Waves / Chaos Rift Anomaly!)
        g_base = float(mcfg.get("gravity_mult", 1.0))
        g_amp = float(mcfg.get("gravity_pulse_amp", 0.0))
        if g_amp > 0.0:
            g_freq = float(mcfg.get("gravity_pulse_freq", 1.15))
            g_now = max(0.45, g_base + math.sin(self.anim_time * g_freq) * g_amp)
            self.space.gravity = (0.0, GRAVITY * g_now)

        # Periodic Battlefield Challenge Hazards (Meteors, Sky Lightning, Tectonic Quakes, Acid Rain!)
        if self.settle_grace_timer <= 0.0 and self.turn_phase in ("aiming", "flying", "settling") and self.pigs:
            self._step_challenge_hazards(dt, mcfg)

        wind_base = float(mcfg.get("wind_accel", 0.0))
        gust_amp = float(mcfg.get("wind_gust_amp", 0.0))
        gust_freq = float(mcfg.get("wind_gust_freq", 1.2))
        wind_accel = wind_base + (math.sin(self.anim_time * gust_freq) * gust_amp if gust_amp > 0.0 else 0.0)
        updraft_accel = float(mcfg.get("updraft_accel", 0.0))
        vortex_pull = float(mcfg.get("vortex_pull", 0.0))
        vortex_cx, vortex_cy = 1580.0, 290.0

        sub_dt = dt / PHYSICS_SUBSTEPS
        for _ in range(PHYSICS_SUBSTEPS):
            for bird in list(self.active_birds):
                if bird.alive and bird.launched and not bird.has_collided:
                    fx = wind_accel * bird.body.mass
                    fy = updraft_accel * bird.body.mass
                    if vortex_pull > 0.0:
                        dx_v = vortex_cx - float(bird.body.position.x)
                        dy_v = vortex_cy - float(bird.body.position.y)
                        dist_v = math.hypot(dx_v, dy_v)
                        if 45.0 < dist_v < 560.0:
                            pull_f = vortex_pull * (1.0 - dist_v / 560.0) * bird.body.mass
                            fx += (dx_v / dist_v) * pull_f
                            fy += (dy_v / dist_v) * pull_f
                    if fx != 0.0 or fy != 0.0:
                        bird.body.apply_force_at_world_point((fx, fy), bird.body.position)
                bird.update(sub_dt, self)
            for blk in list(self.blocks):
                if blk.alive and (blk.bubble_timer > 0.0 or blk.anti_grav_timer > 0.0 or blk.acid_timer > 0.0):
                    if blk.step_physics_effects(sub_dt):
                        self._destroy_block(blk)
            for pig in list(self.pigs):
                if pig.alive:
                    if pig.step_physics_effects(sub_dt):
                        self._destroy_pig(pig)
            # Plasma orb zaps nearby armor & exposed pigs while gliding!
            for proj in list(self.projectiles):
                if proj.alive and proj.kind == "plasma":
                    proj.body.apply_force_at_world_point((0.0, -GRAVITY * proj.body.mass * 0.88), proj.body.position)
                    px, py = float(proj.body.position.x), float(proj.body.position.y)
                    affectable = self.get_affectable_pigs((px, py))
                    for ent in list(self.blocks) + list(self.pigs):
                        if ent.alive and math.hypot(float(ent.body.position.x) - px, float(ent.body.position.y) - py) <= 105.0:
                            if hasattr(ent, "tier"):
                                if id(ent) not in affectable:
                                    continue
                                if ent.take_damage(195.0 * sub_dt):
                                    self._destroy_pig(ent)
                            else:
                                if ent.take_damage(240.0 * sub_dt):
                                    self._destroy_block(ent)
            self.space.step(sub_dt)
            self._process_pending_physics_events()

        for blk in self.blocks:
            if blk.alive:
                blk.update(dt)
                bpos = blk.body.position
                if bpos.x < -300 or bpos.x > WORLD_WIDTH + 300 or bpos.y > GROUND_Y + 250:
                    blk.remove_from_space()
        self.blocks = [b for b in self.blocks if b.alive]

        for flag in self.flags:
            if flag.alive:
                if flag.update(dt, float(GROUND_Y)):
                    self.particles.spawn_feathers(flag.x, flag.y - 8.0, flag.color, count=6)
                    self.particles.spawn_material_burst(flag.x, flag.y - 6.0, "wood", count=5)
        self.flags = [f for f in self.flags if f.alive]
        for ch in self.chests:
            ch.update(dt)

        threat_pos: tuple[float, float] | None = None
        for b in self.active_birds:
            if b.alive and b.launched:
                threat_pos = b.get_pos()
                break
        for pig in self.pigs:
            if pig.alive:
                pig.update(dt, threat_pos=threat_pos)
                # Boss / Mini-Boss Awakened Phase-2 Enrage Metamorphosis Shockwave (<50% or Blood Moon <75% HP)!
                if getattr(pig, "_just_enraged", False):
                    pig._just_enraged = False
                    epx, epy = float(pig.body.position.x), float(pig.body.position.y)
                    e_col = getattr(pig, "enrage_aura_color", (255, 36, 58))
                    e_core = getattr(pig, "enrage_core_color", (255, 206, 78))
                    e_form = getattr(pig, "enrage_form_name", "AWAKENED ENRAGE")
                    self.particles.spawn_ring(epx, epy, pig.radius * 4.4, e_col, duration=0.62, width=9, fill_alpha=64)
                    self.particles.spawn_ring(epx, epy, pig.radius * 2.8, e_core, duration=0.45, width=5, fill_alpha=0)
                    self.particles.spawn_ring(epx, epy, pig.radius * 1.9, (255, 255, 255), duration=0.28, width=3, fill_alpha=0)
                    self.particles.spawn_screen_flash(e_col, alpha=95, duration=0.28)
                    self.particles.spawn_text(epx, epy - pig.radius - 36, f"PHASE 2: {e_form}! (+ARMOR & SHIELD)", e_core, size=25, duration=1.95)
                    self.particles.add_shake(22.0)
                    self.hitstop_timer = max(self.hitstop_timer, 0.042)
                    self.sounds.play("explosion", volume=0.95, cooldown=0.05)
                    # Shockwave rattle on nearby debris blocks
                    for blk in self.blocks:
                        if blk.alive and blk.body.body_type == pymunk.Body.DYNAMIC:
                            dx = float(blk.body.position.x) - epx
                            dy = float(blk.body.position.y) - epy
                            dist = math.hypot(dx, dy)
                            if 1.0 < dist < 340.0:
                                fall = 1.0 - dist / 340.0
                                blk.body.apply_impulse_at_world_point(((dx / dist) * 240.0 * fall, (dy / dist - 0.35) * 240.0 * fall), blk.body.position)
                ppos = pig.body.position
                px, py = float(ppos.x), float(ppos.y)
                if getattr(pig, "is_boss", False):
                    if px < 1220 or px > WORLD_WIDTH - 120 or py > GROUND_Y - pig.radius + 10:
                        pig.body.position = (max(1240.0, min(WORLD_WIDTH - 140.0, px)), min(float(GROUND_Y) - pig.radius, py))
                        pig.body.velocity = (0.0, 0.0)
                elif px < -200 or px > WORLD_WIDTH + 200 or py > GROUND_Y + 120:
                    self._destroy_pig(pig)
        self.pigs = [p for p in self.pigs if p.alive]

        # Advance 2-stage cartoon pig death animations (swell X-eyes -> comic POP!)
        for dp in list(self.dying_pigs):
            if dp.update(dt):
                self.sounds.play("pig_pop", volume=0.95, cooldown=0.04)
                self.particles.spawn_pig_pop(dp.x, dp.y, radius=dp.radius, tier=dp.tier)
                self.particles.spawn_text(dp.x, dp.y - 24, f"+{dp.score_value:,}", GOLD, size=26, duration=1.25)
        self.dying_pigs = [dp for dp in self.dying_pigs if dp.alive]

        # Advance Chronos ethereal Time-Disappear animations (spiral & dissolve into golden hourglass dust!)
        for tv in list(self.time_vanishes):
            if tv.update(dt):
                self.particles.spawn_time_disappear(tv.x, tv.y, radius=tv.radius, is_chronos=(tv.kind == "chronos"))
                if tv.kind == "pig" and tv.score_value > 0:
                    self.particles.spawn_text(tv.x, tv.y - 22, f"+{tv.score_value:,}", (158, 255, 250), size=25, duration=1.2)
        self.time_vanishes = [tv for tv in self.time_vanishes if tv.alive]

        # Advance Gojo Limitless Void / Hollow Purple pig-erasure animations!
        for vv in list(self.void_vanishes):
            if vv.update(dt):
                self.particles.spawn_void_vanish(vv.x, vv.y, radius=vv.radius, purple=vv.purple)
                if vv.score_value > 0:
                    sc_col = (232, 134, 255) if vv.purple else (138, 242, 255)
                    self.particles.spawn_text(vv.x, vv.y - 24, f"+{vv.score_value:,}", sc_col, size=25, duration=1.2)
        self.void_vanishes = [vv for vv in self.void_vanishes if vv.alive]

        for egg in self.eggs:
            if egg.alive and egg.body.position.y > GROUND_Y + 80:
                egg.remove_from_space()
        self.eggs = [e for e in self.eggs if e.alive]

        for proj in self.projectiles:
            if proj.alive:
                proj.life += dt
                if proj.kind in ("big_solar_meteor", "massive_solar_meteor") and random.random() < (0.85 if proj.kind == "massive_solar_meteor" else 0.55):
                    ppx, ppy = float(proj.body.position.x), float(proj.body.position.y)
                    self.particles.spawn_feathers(ppx, ppy - proj.radius * 0.6, random.choice([GOLD, (255, 118, 28), (255, 236, 128)]), count=2 if proj.kind == "massive_solar_meteor" else 1)
                if proj.life > 4.2 or proj.body.position.y > GROUND_Y + 80 or proj.body.position.x > WORLD_WIDTH + 300 or proj.body.position.x < -300:
                    proj.remove_from_space()
        self.projectiles = [p for p in self.projectiles if p.alive]

        for sph in list(self.chrono_spheres):
            if sph.alive:
                sph.update(dt, self, float(GROUND_Y), float(WORLD_WIDTH))
        self.chrono_spheres = [s for s in self.chrono_spheres if s.alive]

        for arr in list(self.athena_arrows):
            if arr.alive:
                arr.update(dt, self, float(GROUND_Y), float(WORLD_WIDTH))
        self.athena_arrows = [a for a in self.athena_arrows if a.alive]

        for dom in list(self.gojo_domains):
            if dom.alive:
                dom.update(dt, self)
        self.gojo_domains = [d for d in self.gojo_domains if d.alive]

        for sdom in list(self.sukuna_domains):
            if sdom.alive:
                sdom.update(dt, self)
        self.sukuna_domains = [d for d in self.sukuna_domains if d.alive]

        for ydm in list(self.yami_dark_magics):
            if ydm.alive:
                ydm.update(dt, self)
        self.yami_dark_magics = [d for d in self.yami_dark_magics if d.alive]

        for ywm in list(self.yuno_wind_magics):
            if ywm.alive:
                ywm.update(dt, self)
        self.yuno_wind_magics = [d for d in self.yuno_wind_magics if d.alive]

        for aam in list(self.asta_anti_magics):
            if aam.alive:
                aam.update(dt, self)
        self.asta_anti_magics = [d for d in self.asta_anti_magics if d.alive]

        for nwm in list(self.noelle_water_magics):
            if nwm.alive:
                nwm.update(dt, self)
        self.noelle_water_magics = [d for d in self.noelle_water_magics if d.alive]

        for ts in list(self.tier_skills):
            if ts.alive:
                ts.update(dt, self)
        self.tier_skills = [ts for ts in self.tier_skills if ts.alive]

        self.slingshot.update(dt)
        self.particles.update(dt)

        # Ambient sparks/embers/frost motes on elemental birds waiting in slingshot!
        loaded = self.slingshot.loaded_bird
        if loaded is not None:
            self._ambient_spark_timer += dt
            if self._ambient_spark_timer >= 0.20:
                self._ambient_spark_timer = 0.0
                spark_colors = {
                    "gojo": (118, 232, 255),
                    "sukuna": (248, 52, 72),
                    "yami": (176, 78, 255),
                    "yuno": (88, 252, 168),
                    "asta": (252, 34, 58),
                    "noelle": (78, 224, 255),
                    "solaris": (255, 222, 72),
                    "seraph": (168, 236, 255),
                    "zeus": (255, 242, 98),
                    "hades": (82, 224, 255),
                    "athena": (255, 236, 152),
                    "chronos": (98, 246, 232),
                    "obsidian": (255, 118, 28),
                    "scarlet": (255, 134, 42),
                    "magma": (255, 96, 24),
                    "charcoal": (255, 142, 46),
                    "cyan": (176, 244, 255),
                    "sapphire": (132, 224, 255),
                    "frost": (212, 248, 255),
                    "teal": (118, 248, 255),
                    "topaz": (255, 244, 96),
                    "neon": (96, 255, 224),
                    "mint": (162, 255, 212),
                    "aether": (255, 232, 118),
                    "gold": (255, 218, 68),
                    "violet": (224, 132, 255),
                    "plum": (196, 98, 255),
                    "lavender": (218, 172, 255),
                    "shadow": (212, 58, 92),
                    "lime": (168, 255, 68),
                }
                scol = spark_colors.get(loaded.bird_key)
                if scol is not None:
                    ox = random.uniform(-loaded.radius * 0.7, loaded.radius * 0.7)
                    oy = -loaded.radius - random.uniform(2.0, 10.0)
                    self.particles.spawn_feathers(loaded.x + ox, loaded.y + oy, scol, count=1)

        if self.turn_phase == "flying":
            if self.gojo_domains:
                # Smoothly frame Gojo's active Domain Expansion cinematically!
                focus_x = self.gojo_domains[0].camera_focus_x()
                self.cam_target_x = max(0.0, min(CAMERA_MAX_X, focus_x - SCREEN_WIDTH * 0.50))
            elif self.sukuna_domains:
                # Smoothly frame Cursed Sukuna's active Domain Expansion cinematically!
                focus_x = self.sukuna_domains[0].camera_focus_x()
                self.cam_target_x = max(0.0, min(CAMERA_MAX_X, focus_x - SCREEN_WIDTH * 0.50))
            elif self.yami_dark_magics:
                # Smoothly frame Yami Sukihero's active Dark Magic cinematically!
                focus_x = self.yami_dark_magics[0].camera_focus_x()
                self.cam_target_x = max(0.0, min(CAMERA_MAX_X, focus_x - SCREEN_WIDTH * 0.50))
            elif self.yuno_wind_magics:
                # Smoothly frame Yuno Grinberryall's active Wind Magic / Spirit Dive cinematically!
                focus_x = self.yuno_wind_magics[0].camera_focus_x()
                self.cam_target_x = max(0.0, min(CAMERA_MAX_X, focus_x - SCREEN_WIDTH * 0.50))
            elif self.asta_anti_magics:
                # Smoothly frame Asta's active Anti-Magic / Devil Union cinematically!
                focus_x = self.asta_anti_magics[0].camera_focus_x()
                self.cam_target_x = max(0.0, min(CAMERA_MAX_X, focus_x - SCREEN_WIDTH * 0.50))
            elif self.noelle_water_magics:
                # Smoothly frame Noelle Silva's active Water Magic / Spirit Dive cinematically!
                focus_x = self.noelle_water_magics[0].camera_focus_x()
                self.cam_target_x = max(0.0, min(CAMERA_MAX_X, focus_x - SCREEN_WIDTH * 0.50))
            elif self.tier_skills:
                # Smoothly frame the Cosmic Bird's active Tier Skill spectacle!
                focus_x = self.tier_skills[0].focus_x
                self.cam_target_x = max(0.0, min(CAMERA_MAX_X, focus_x - SCREEN_WIDTH * 0.50))
            elif not self.cam_manual_override:
                focus_xs = [b.get_pos()[0] for b in self.active_birds if b.alive]
                focus_xs.extend(float(e.body.position.x) for e in self.eggs if e.alive)
                focus_xs.extend(float(p.body.position.x) for p in self.projectiles if p.alive)
                focus_xs.extend(s.x for s in self.chrono_spheres if s.alive)
                focus_xs.extend(a.x for a in self.athena_arrows if a.alive)
                if focus_xs:
                    avg_x = sum(focus_xs) / len(focus_xs)
                    self.cam_target_x = max(0.0, min(CAMERA_MAX_X, avg_x - SCREEN_WIDTH * 0.42))

            all_birds_settled = all(b.is_settled() for b in self.active_birds)
            if (
                all_birds_settled
                and len(self.eggs) == 0
                and len(self.projectiles) == 0
                and len(self.chrono_spheres) == 0
                and len(self.athena_arrows) == 0
                and len(self.gojo_domains) == 0
                and len(self.sukuna_domains) == 0
                and len(self.yami_dark_magics) == 0
                and len(self.yuno_wind_magics) == 0
                and len(self.asta_anti_magics) == 0
                and len(self.noelle_water_magics) == 0
                and len(self.tier_skills) == 0
            ):
                for b in self.active_birds:
                    if not b.is_clone and b.trail_points:
                        self.slingshot.last_trail = list(b.trail_points)
                        break
                self.turn_phase = "settling"
                self.settle_wait_timer = 0.0

        elif self.turn_phase == "settling":
            self.settle_wait_timer += dt
            calm = self._is_world_calm()
            ready_to_poof = (calm and self.settle_wait_timer >= 0.45) or self.settle_wait_timer >= 3.0
            if ready_to_poof:
                # Start comical swell -> harmless explosion poof animation on all remaining active birds!
                for b in self.active_birds:
                    if b.alive and not b.dying:
                        b.begin_death_poof()

                # Wait for birds, dying pigs, time-vanishes, and void-vanishes to finish cleanly!
                if not any(b.alive for b in self.active_birds) and not self.dying_pigs and not self.time_vanishes and not self.void_vanishes:
                    self.active_birds.clear()
                    if len(self.pigs) == 0:
                        self._begin_victory_bonus()
                    elif self.slingshot.load_next_bird():
                        self.sounds.play("hop", volume=0.68, cooldown=0.05)
                        if self.slingshot.loading_bird is not None:
                            self.sounds.play_bird_voice(self.slingshot.loading_bird.bird_key, volume=0.45, cooldown=0.05)
                        self.turn_phase = "aiming"
                        self.cam_manual_override = False
                        self.cam_target_x = 0.0
                    else:
                        self._finish_gameover()

        elif self.turn_phase == "aiming":
            if len(self.pigs) == 0 and len(self.dying_pigs) == 0 and len(self.time_vanishes) == 0 and len(self.void_vanishes) == 0 and self.settle_grace_timer <= 0.0:
                self._begin_victory_bonus()
            elif self.intro_pan_timer > 0.0:
                self.intro_pan_timer -= dt
                if self.intro_pan_timer <= 0.0 and not self.cam_manual_override:
                    self.cam_target_x = 0.0

        elif self.turn_phase == "victory_bonus":
            self.cam_target_x = 0.0
            self.bonus_timer -= dt
            if self.bonus_timer <= 0.0:
                bonus_bird: Bird | None = None
                if self.slingshot.loaded_bird is not None:
                    bonus_bird = self.slingshot.loaded_bird
                    self.slingshot.loaded_bird = None
                elif self.slingshot.loading_bird is not None:
                    bonus_bird = self.slingshot.loading_bird
                    self.slingshot.loading_bird = None
                elif self.slingshot.queue:
                    bonus_bird = self.slingshot.queue.pop(0)

                if bonus_bird is not None:
                    self.unused_birds_awarded += 1
                    self.bonus_score += UNUSED_BIRD_BONUS
                    self.score += UNUSED_BIRD_BONUS
                    self.sounds.play("star_ping", volume=0.82, cooldown=0.06)
                    self.particles.spawn_feathers(bonus_bird.x, bonus_bird.y, bonus_bird.primary_color, count=12)
                    self.particles.spawn_text(bonus_bird.x, bonus_bird.y - 26, f"+{UNUSED_BIRD_BONUS:,}!", GOLD, size=26, duration=1.2)
                    self.bonus_timer = 0.28
                else:
                    self._finish_victory()

        smooth = min(1.0, dt * CAMERA_FOLLOW_SMOOTH)
        self.cam_x += (self.cam_target_x - self.cam_x) * smooth
        self.cam_x = max(0.0, min(CAMERA_MAX_X, self.cam_x))

    def _begin_victory_bonus(self) -> None:
        self.slingshot.cancel_drag()
        self._unlock_boss_chests(colossal_only=None)
        self._final_unused_birds = int(self.slingshot.remaining_count)
        self.destruction_score = self.score
        self.bonus_score = 0
        self.unused_birds_awarded = 0
        self.turn_phase = "victory_bonus"
        self.cam_manual_override = False
        self.bonus_timer = 0.30

    def _finish_victory(self) -> None:
        lvl = self.current_level
        already_claimed = self.is_stage_reward_claimed()
        self._victory_already_claimed = already_claimed
        # Guarantee any unopened Mini-Boss / Colossal Boss chests are unlocked ONCE on first clear only!
        self._unlock_boss_chests(colossal_only=None, no_reward=already_claimed)
        self._victory_task_results = self.get_live_star_task_results(victory=True)
        stars = compute_stars_from_tasks(self._victory_task_results, victory=True)
        self._victory_stars = stars
        if not already_claimed:
            if self.mode == "boss_raid":
                # Boss Raid pays EXACT 100 Emeralds + 5,000 Gold per boss (already paid via kill + chest!)
                self.boss_raid_claimed_stages.add(lvl.number)
            else:
                clr_gold, clr_em = compute_level_clear_rewards(
                    lvl.number,
                    stars,
                    is_endless=(self.mode == "endless"),
                    is_boss=bool(lvl.is_boss_level),
                    is_miniboss=bool(lvl.is_miniboss_level),
                )
                self.gold += clr_gold
                self.emeralds += clr_em
                self.level_gold_earned += clr_gold
                self.level_emeralds_earned += clr_em
                if self.mode == "endless":
                    self.endless_claimed_waves.add(lvl.number)
                    self.endless_claimed_bosses.add(lvl.number)
                else:
                    self.campaign_claimed_levels.add(lvl.number)
                    self.campaign_claimed_bosses.add(lvl.number)
        if self.mode == "boss_raid":
            self.boss_raid_best_stage = max(self.boss_raid_best_stage, self.boss_raid_stage)
        elif self.mode == "endless":
            self.endless_total_score += self.score
            self.endless_bonus_birds = 1 if self.unused_birds_awarded >= 2 else 0
            self.endless_best_wave = max(self.endless_best_wave, self.endless_wave)
            self.endless_best_score = max(self.endless_best_score, self.endless_total_score)
        else:
            self.best_stars[lvl.number] = max(self.best_stars.get(lvl.number, 0), stars)
            self.best_scores[lvl.number] = max(self.best_scores.get(lvl.number, 0), self.score)
        self._save_records()
        self.sounds.play("victory", volume=0.92, cooldown=0.0)
        self.victory_elapsed = 0.0
        self.state = "victory"

    def _finish_gameover(self) -> None:
        if self.mode == "endless":
            final_tot = self.endless_total_score + self.score
            self.endless_best_wave = max(self.endless_best_wave, max(0, self.endless_wave - 1))
            self.endless_best_score = max(self.endless_best_score, final_tot)
            self._save_records()
        self.sounds.play("gameover", volume=0.92, cooldown=0.0)
        self.state = "gameover"

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def _step_challenge_hazards(self, dt: float, mcfg: dict) -> None:
        """Run periodic enemy-buffing battlefield hazards (Overcharge Lightning, Enemy Regen, Seismic Tremor).
        Strictly buffs enemies or challenges the player — NEVER damages enemies or walls!"""
        charge_iv = float(mcfg.get("lightning_charge_interval", 0.0))
        quake_iv = float(mcfg.get("quake_interval", 0.0))
        iv = charge_iv or quake_iv
        if iv > 0.0:
            self._challenge_hazard_timer -= dt
            if self._challenge_hazard_timer <= 0.0:
                self._challenge_hazard_timer = iv
                live_p = [p for p in self.pigs if p.alive]
                if charge_iv > 0.0 and live_p:
                    tgt = random.choice(live_p)
                    tx, ty = float(tgt.body.position.x), float(tgt.body.position.y)
                    # Exact 2-tuple signature: spawn_lightning((x1, y1), (x2, y2), color=..., duration=...)
                    self.particles.spawn_lightning(
                        (tx + random.uniform(-45.0, 45.0), 0.0),
                        (tx, ty),
                        color=(255, 246, 118),
                        duration=0.34,
                    )
                    self.particles.spawn_ring(tx, ty, 68.0, (255, 244, 118), duration=0.30, width=4, fill_alpha=54)
                    self.particles.spawn_feathers(tx, ty, (255, 238, 96), count=4)
                    self.particles.add_shake(5.5)
                    self.sounds.play("lightning", volume=0.52, cooldown=0.18)
                    # Overcharge heals & fortifies the enemy (strictly an enemy buff!)
                    heal_ratio = 0.03 if (getattr(tgt, "is_boss", False) or getattr(tgt, "is_miniboss", False)) else 0.06
                    heal_amt = max(12.0, float(tgt.max_hp) * heal_ratio)
                    tgt.hp = min(float(tgt.max_hp) * 1.15, float(tgt.hp) + heal_amt)
                    self.particles.spawn_text(tx, ty - tgt.radius - 16.0, "OVERCHARGED!", (255, 246, 118), size=18)
                if quake_iv > 0.0:
                    # Seismic tremor shakes camera & kicks up ground dust (challenges player aim, never breaks walls!)
                    self.particles.add_shake(9.5)
                    self.sounds.play("rock_impact", volume=0.55, cooldown=0.22)
                    for qk in range(3):
                        qx = max(240.0, min(float(WORLD_WIDTH) - 180.0, self.cam_x + 220.0 + qk * 360.0 + random.uniform(-90.0, 90.0)))
                        self.particles.spawn_impact_dust(qx, GROUND_Y - 6.0, intensity=1.35)

        regen_iv = float(mcfg.get("enemy_regen_interval", 0.0))
        if regen_iv > 0.0 and self.pigs:
            self._challenge_regen_timer -= dt
            if self._challenge_regen_timer <= 0.0:
                self._challenge_regen_timer = regen_iv
                damaged = [p for p in self.pigs if p.alive and float(p.hp) < float(p.max_hp)]
                targets = damaged[:3] if damaged else [p for p in self.pigs if p.alive][:1]
                r_col = mcfg.get("color", (128, 255, 168))
                for pig in targets:
                    px, py = float(pig.body.position.x), float(pig.body.position.y)
                    ratio = 0.025 if (getattr(pig, "is_boss", False) or getattr(pig, "is_miniboss", False)) else 0.055
                    heal = max(10.0, float(pig.max_hp) * ratio)
                    pig.hp = min(float(pig.max_hp), float(pig.hp) + heal)
                    self.particles.spawn_ring(px, py, float(pig.radius) * 1.9, r_col, duration=0.34, width=3, fill_alpha=44)
                    self.particles.spawn_feathers(px, py - pig.radius * 0.5, r_col, count=3)
                    self.particles.spawn_text(px, py - pig.radius - 14.0, f"+{int(round(heal))} HP", r_col, size=16)

    def _draw_challenge_ambient_vfx(self, canvas: pygame.Surface) -> None:
        """60-FPS-safe ambient visual indicator for all 50 Battlefield Challenges, scaled by Graphics Quality!"""
        mcfg = getattr(self, "_challenge_cfg", {}) or {}
        style = str(mcfg.get("vfx_style", "none"))
        if style == "none":
            return
        gcfg = get_graphics_cfg(self.graphics_quality)
        density = float(gcfg.get("ambient_density", 1.0))
        if density <= 0.01:
            return
        ultra_bloom = bool(gcfg.get("bloom", False))
        t = self.anim_time
        w_base = float(mcfg.get("wind_accel", 0.0))
        g_amp = float(mcfg.get("wind_gust_amp", 0.0))
        w_eff = w_base + (math.sin(t * float(mcfg.get("wind_gust_freq", 1.2))) * g_amp if g_amp > 0.0 else 0.0)

        if style == "wind" or abs(w_eff) > 25.0:
            w_dir = 1.0 if w_eff >= 0.0 else -1.0
            w_col = (146, 232, 255) if w_dir > 0 else (188, 162, 255)
            w_spd = (360.0 + min(240.0, abs(w_eff))) * w_dir
            cnt = max(4, int(round(11 * density)))
            for wi in range(cnt):
                wx = int((wi * 147.0 + t * w_spd + wi * 31.0) % (SCREEN_WIDTH + 220)) - 110
                wy = 128 + (wi * 47) % (GROUND_Y - 170)
                wlen = 60 + (wi % 3) * 28
                pygame.draw.line(canvas, w_col, (wx, wy), (wx + int(wlen * w_dir), wy - 2), 2)
                pygame.draw.line(canvas, (232, 248, 255), (wx + int(14 * w_dir), wy), (wx + int((wlen - 12) * w_dir), wy - 1), 1)
                if ultra_bloom:
                    pygame.draw.circle(canvas, (236, 250, 255), (wx + int(wlen * w_dir), wy - 2), 2)
        elif style == "gravity_down":
            col = mcfg.get("color", (255, 96, 118))
            cnt = max(5, int(round(12 * density)))
            for gi in range(cnt):
                gx = 90 + (gi * 109) % (SCREEN_WIDTH - 140)
                gy = int((t * 280.0 + gi * 73.0) % (GROUND_Y - 120)) + 90
                pygame.draw.line(canvas, col, (gx, gy), (gx, gy + 28), 2)
                pygame.draw.polygon(canvas, col, [(gx, gy + 32), (gx - 4, gy + 24), (gx + 4, gy + 24)])
                if ultra_bloom:
                    pygame.draw.line(canvas, (255, 224, 232), (gx, gy + 4), (gx, gy + 24), 1)
        elif style == "gravity_up":
            col = mcfg.get("color", (198, 138, 255))
            cnt = max(6, int(round(14 * density)))
            for ui in range(cnt):
                ux = 80 + (ui * 97) % (SCREEN_WIDTH - 120)
                uy = GROUND_Y - 30 - int((t * 145.0 + ui * 58.0) % (GROUND_Y - 130))
                ox = ux + int(math.sin(t * 3.0 + ui) * 8)
                pygame.draw.circle(canvas, col, (ox, uy), 3 + (ui % 2))
                pygame.draw.line(canvas, (242, 232, 255), (ox, uy + 4), (ox, uy + 18), 1)
        elif style == "embers":
            cnt = max(6, int(round(14 * density)))
            for ei in range(cnt):
                ex = int((ei * 103.0 - t * 90.0) % SCREEN_WIDTH)
                ey = int((t * 135.0 + ei * 61.0) % (GROUND_Y - 40)) + 20
                ec = (255, 198, 68) if ei % 2 == 0 else (255, 96, 38)
                pygame.draw.circle(canvas, ec, (ex, ey), 3)
                if ultra_bloom:
                    pygame.draw.circle(canvas, (255, 242, 186), (ex, ey), 1)
        elif style == "snow":
            cnt = max(7, int(round(16 * density)))
            for si in range(cnt):
                sx = int((si * 89.0 + math.sin(t * 2.2 + si) * 28.0 - t * 48.0) % SCREEN_WIDTH)
                sy = int((t * 88.0 + si * 49.0) % (GROUND_Y - 30)) + 15
                pygame.draw.circle(canvas, (226, 248, 255), (sx, sy), 2 + (si % 2))
        elif style == "regen":
            col = mcfg.get("color", (128, 255, 168))
            cnt = max(6, int(round(14 * density)))
            for ri in range(cnt):
                rx = 80 + (ri * 93) % (SCREEN_WIDTH - 120)
                ry = GROUND_Y - 24 - int((t * 92.0 + ri * 57.0) % (GROUND_Y - 150))
                pygame.draw.line(canvas, col, (rx - 4, ry), (rx + 4, ry), 2)
                pygame.draw.line(canvas, col, (rx, ry - 4), (rx, ry + 4), 2)
                if ultra_bloom:
                    pygame.draw.circle(canvas, (228, 255, 236), (rx, ry), 6, 1)
        elif style == "void":
            vx = int(1580.0 - self.cam_x)
            vy = 290
            if -240 < vx < SCREEN_WIDTH + 240:
                pr = 74 + int(math.sin(t * 3.5) * 14)
                pygame.draw.circle(canvas, (192, 82, 255), (vx, vy), pr, 2)
                pygame.draw.circle(canvas, (124, 48, 212), (vx, vy), int(pr * 0.65), 1)
                orb_n = 8 if ultra_bloom else 6
                for vk in range(orb_n):
                    va = t * 2.2 + vk * (math.tau / float(orb_n))
                    pygame.draw.circle(canvas, (232, 168, 255), (vx + int(math.cos(va) * pr), vy + int(math.sin(va) * pr)), 3)
        elif style == "blood_moon":
            mx, my = SCREEN_WIDTH - 165, 168
            pygame.draw.circle(canvas, (148, 18, 36), (mx, my), 42)
            pygame.draw.circle(canvas, (255, 58, 76), (mx, my), 34, 3)
            cnt = max(5, int(round(10 * density)))
            for bi in range(cnt):
                bx = (bi * 137) % SCREEN_WIDTH
                by = GROUND_Y - 12 - int((t * 72.0 + bi * 53.0) % 240)
                pygame.draw.circle(canvas, (255, 62, 82), (bx, by), 2)
        elif style == "lightning":
            col = mcfg.get("color", (255, 246, 118))
            cnt = max(5, int(round(12 * density)))
            for li in range(cnt):
                lx = (li * 119 + int(math.sin(t * 3.1 + li) * 20)) % SCREEN_WIDTH
                ly = 110 + int((li * 63 + t * 52.0) % (GROUND_Y - 170))
                pygame.draw.line(canvas, col, (lx - 4, ly - 6), (lx + 2, ly), 2)
                pygame.draw.line(canvas, (255, 255, 232), (lx + 2, ly), (lx - 2, ly + 7), 2)
        elif style in ("gold", "prism", "shield", "quake"):
            col = mcfg.get("color", GOLD)
            cnt = max(5, int(round(12 * density)))
            for di in range(cnt):
                dx = (di * 113 + int(math.sin(t * 1.8 + di) * 24)) % SCREEN_WIDTH
                dy = 120 + int((di * 59 + t * 36.0) % (GROUND_Y - 180))
                pygame.draw.polygon(canvas, col, [(dx, dy - 4), (dx + 4, dy), (dx, dy + 4), (dx - 4, dy)])
                if ultra_bloom:
                    pygame.draw.circle(canvas, (255, 255, 255), (dx, dy), 1)

    def _draw_banners(self, surface: pygame.Surface, cam_x: float) -> None:
        """Render physics-anchored fluttering castle flags (tilting & falling with their roofs)."""
        for flag in self.flags:
            flag.draw(surface, cam_x, self.anim_time)

    def _render_menu_cached(self, mouse_pos: tuple[int, int]) -> None:
        """Render full-screen menus into a display-format cached canvas for silky 60 FPS on mobile!
        Rebuilds instantly on ANY tap/click/hover/state change/wheel spin, and smoothly ticks ambient sparkles."""
        st = self.state
        hov_sig = tuple(i for i, b in enumerate(self._menu_cached_btns) if b.rect.collidepoint(mouse_pos))
        gcfg = get_graphics_cfg(self.graphics_quality)
        anim_hz = float(gcfg.get("menu_hz", 8.0 if IS_ANDROID else 14.0))
        t_tick = int(self.anim_time * anim_hz)

        if st == "title":
            state_sig = (
                self.gold,
                self.emeralds,
                sum(self.best_stars.values()),
                self.endless_best_wave,
                self.endless_best_score,
                self.boss_raid_best_stage,
                self.equipped_slingshot,
                tuple(self.unlocked_limited),
                self.lobby_spotlight_key,
                self.sounds.muted,
                self.is_fullscreen,
                self._reset_confirm_timer > 0.0,
                self.graphics_quality,
                int(round(self.live_fps)),
            )
        elif st == "shop":
            state_sig = (
                self.shop_tab,
                self.shop_skin_page,
                self.shop_potion_page,
                self.shop_debuff_page,
                self.pity_counter,
                self.collab_selector_tickets,
                tuple((c.get("reward_type"), bool(c.get("revealed"))) for c in self.pull_cards),
                self.shop_selected_skin,
                tuple(self.owned_slingshots),
                self.equipped_slingshot,
                tuple(sorted(self.potions.items())),
                tuple(self.unlocked_limited),
                self.campaign_champion,
                self.gold,
                self.emeralds,
                round(self.wheel_angle, 3) if self.wheel_spinning else round(self.wheel_angle, 1),
                self.wheel_spinning,
                self.wheel_last_msg,
                self.wheel_last_jackpot,
                self.wheel_spins,
                self.shop_flash_msg,
            )
        elif st == "campaign":
            state_sig = (
                self.campaign_page,
                len(self.best_stars),
                sum(self.best_stars.values()),
                sum(self.best_scores.values()),
                self.get_max_unlocked_campaign_level(),
            )
        elif st == "endless_select":
            state_sig = (
                self.selector_mode,
                self.campaign_select_level_idx,
                self.endless_wave,
                self.boss_raid_stage,
                self.endless_select_for_next_wave,
                self.boss_raid_select_for_next,
                self.endless_select_page,
                self.selector_category,
                tuple(self.campaign_selected_squad),
                tuple(self.endless_selected_squad),
                tuple(self.boss_raid_selected_squad),
                self.selector_flash_msg,
                tuple(self.unlocked_limited),
            )
        else:  # guide
            state_sig = (self.guide_page,)

        mkey = (st, state_sig, hov_sig, t_tick)
        if self._menu_cache_surf is None:
            self._menu_cache_surf = fast_convert(pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)))

        if self._menu_cache_key != mkey:
            self._menu_cache_key = mkey
            buf = self._menu_cache_surf
            self.background.draw(buf, self.cam_x, dark_moon_env=0.0, anim_time=self.anim_time)
            if st == "title":
                # Draw subtle scenic castle silhouette behind the lobby veil
                self.slingshot.draw_back(buf, self.cam_x)
                for block in self.blocks:
                    block.draw(buf, self.cam_x)
                self._draw_banners(buf, self.cam_x)
                for pig in self.pigs:
                    pig.draw(buf, self.cam_x)
                self.slingshot.draw_loaded_bird(buf, self.cam_x)
                self.slingshot.draw_front(buf, self.cam_x)
                self._menu_cached_btns = self.ui.draw_title_screen(
                    buf,
                    self.levels,
                    self.best_stars,
                    self.endless_best_wave,
                    self.endless_best_score,
                    self.anim_time,
                    mouse_pos,
                    sfx_muted=self.sounds.muted,
                    gold=self.gold,
                    emeralds=self.emeralds,
                    equipped_slingshot=self.equipped_slingshot,
                    unlocked_collabs=self.unlocked_limited,
                    spotlight_key=self.lobby_spotlight_key,
                    is_fullscreen=self.is_fullscreen,
                    reset_confirm=(self._reset_confirm_timer > 0.0),
                    fps=self.live_fps,
                    frame_ms=self.live_frame_ms,
                    graphics_quality=self.graphics_quality,
                    boss_raid_best_stage=self.boss_raid_best_stage,
                )
            elif st == "shop":
                self._menu_cached_btns = draw_shop_screen(
                    buf,
                    active_tab=self.shop_tab,
                    skin_page=self.shop_skin_page,
                    selected_skin_key=self.shop_selected_skin,
                    owned_slingshots=self.owned_slingshots,
                    equipped_slingshot=self.equipped_slingshot,
                    potions=self.potions,
                    unlocked_limited=self.unlocked_limited,
                    campaign_champion=self.campaign_champion,
                    gold=self.gold,
                    emeralds=self.emeralds,
                    wheel_angle=self.wheel_angle,
                    wheel_spinning=self.wheel_spinning,
                    wheel_last_msg=self.wheel_last_msg,
                    wheel_last_jackpot=self.wheel_last_jackpot,
                    wheel_spins=self.wheel_spins,
                    shop_flash_msg=self.shop_flash_msg,
                    anim_time=self.anim_time,
                    mouse_pos=mouse_pos,
                    potion_page=self.shop_potion_page,
                    debuff_page=self.shop_debuff_page,
                    pity_counter=self.pity_counter,
                    collab_selector_tickets=self.collab_selector_tickets,
                    pull_cards=self.pull_cards,
                )
            elif st == "campaign":
                self._menu_cached_btns = self.ui.draw_campaign_map(
                    buf,
                    self.levels,
                    self.best_stars,
                    self.best_scores,
                    mouse_pos,
                    page=self.campaign_page,
                    anim_time=self.anim_time,
                    max_unlocked_level=self.get_max_unlocked_campaign_level(),
                )
            elif st == "endless_select":
                sel_mode, target_num, _, _, max_pts, squad_ref = self._get_selector_context()
                camp_lvl = self.levels[self.campaign_select_level_idx % len(self.levels)] if sel_mode == "campaign" else None
                self._menu_cached_btns = self.ui.draw_endless_selector(
                    buf,
                    target_num,
                    max_pts,
                    squad_ref,
                    self.endless_select_page,
                    self.endless_best_wave,
                    self.endless_best_score,
                    allow_wave_pick=(sel_mode == "boss_raid" and not self.boss_raid_select_for_next and self.boss_raid_best_stage > 0),
                    mouse_pos=mouse_pos,
                    anim_time=self.anim_time,
                    unlocked_limited=self.unlocked_limited,
                    selector_mode=sel_mode,
                    campaign_level=camp_lvl,
                    flash_msg=self.selector_flash_msg,
                    selected_category=self.selector_category,
                )
            else:  # guide
                self._menu_cached_btns = self.ui.draw_bird_guide(buf, self.guide_page, mouse_pos, anim_time=self.anim_time)

        self.screen.blit(self._menu_cache_surf, (0, 0))
        self._active_ui_buttons = self._menu_cached_btns

    def render(self) -> None:
        mouse_pos = pygame.mouse.get_pos() if not self.headless else (0, 0)
        if self.state in ("title", "shop", "campaign", "endless_select", "guide"):
            self._render_menu_cached(mouse_pos)
            if not self.headless:
                pygame.display.flip()
            return

        sx, sy = self.particles.shake_offset
        use_shake_buf = (sx != 0 or sy != 0)
        canvas = self.world_surface if use_shake_buf else self.screen

        dark_moon_env = max((d.black_moon_theme_strength() for d in self.yami_dark_magics if d.alive), default=0.0)
        self.background.draw(canvas, self.cam_x, dark_moon_env=dark_moon_env, anim_time=self.anim_time)
        # Live lightweight ambient visual cues for all 50 Battlefield Challenges!
        self._draw_challenge_ambient_vfx(canvas)
        for dom in self.gojo_domains:
            dom.draw_backdrop(canvas, self.cam_x, self.anim_time)
        for sdom in self.sukuna_domains:
            sdom.draw_backdrop(canvas, self.cam_x, self.anim_time)
        for ydm in self.yami_dark_magics:
            ydm.draw_backdrop(canvas, self.cam_x, self.anim_time)
        for ywm in self.yuno_wind_magics:
            ywm.draw_backdrop(canvas, self.cam_x, self.anim_time)
        for aam in self.asta_anti_magics:
            aam.draw_backdrop(canvas, self.cam_x, self.anim_time)
        for nwm in self.noelle_water_magics:
            nwm.draw_backdrop(canvas, self.cam_x, self.anim_time)
        for ts in self.tier_skills:
            ts.draw_backdrop(canvas, self.cam_x, self.anim_time)
        # God-tier full-screen transformation backdrop when Yuno, Asta, or Noelle awakens on the slingshot!
        _lb_t = self.slingshot.loaded_bird
        _lb_transforming = _lb_t is not None and (
            getattr(_lb_t, "noelle_transform_timer", 0.0) > 0.0
            or getattr(_lb_t, "spirit_transform_timer", 0.0) > 0.0
            or getattr(_lb_t, "devil_transform_timer", 0.0) > 0.0
        )
        if _lb_transforming and hasattr(_lb_t, "draw_transform_backdrop"):
            _lb_t.draw_transform_backdrop(canvas, self.cam_x, self.anim_time)
        self.slingshot.draw_back(canvas, self.cam_x)

        for block in self.blocks:
            block.draw(canvas, self.cam_x)
        self._draw_banners(canvas, self.cam_x)
        for ch in self.chests:
            ch.draw(canvas, self.cam_x, self.anim_time)
        for pig in self.pigs:
            pig.draw(canvas, self.cam_x)
        for dp in self.dying_pigs:
            dp.draw(canvas, self.cam_x)
        for tv in self.time_vanishes:
            tv.draw(canvas, self.cam_x)
        for vv in self.void_vanishes:
            vv.draw(canvas, self.cam_x)

        self.slingshot.draw_loaded_bird(canvas, self.cam_x)
        for egg in self.eggs:
            egg.draw(canvas, self.cam_x)
        for proj in self.projectiles:
            proj.draw(canvas, self.cam_x)
        for sph in self.chrono_spheres:
            sph.draw(canvas, self.cam_x, self.anim_time)
        for arr in self.athena_arrows:
            arr.draw(canvas, self.cam_x)
        for bird in self.active_birds:
            bird.draw(canvas, self.cam_x)

        self.slingshot.draw_front(canvas, self.cam_x)
        for dom in self.gojo_domains:
            dom.draw_foreground(canvas, self.cam_x, self.anim_time)
        for sdom in self.sukuna_domains:
            sdom.draw_foreground(canvas, self.cam_x, self.anim_time)
        self.particles.draw(canvas, self.cam_x)
        for ydm in self.yami_dark_magics:
            ydm.draw_foreground(canvas, self.cam_x, self.anim_time)
        for ywm in self.yuno_wind_magics:
            ywm.draw_foreground(canvas, self.cam_x, self.anim_time)
        for aam in self.asta_anti_magics:
            aam.draw_foreground(canvas, self.cam_x, self.anim_time)
        for nwm in self.noelle_water_magics:
            nwm.draw_foreground(canvas, self.cam_x, self.anim_time)
        for ts in self.tier_skills:
            ts.draw_foreground(canvas, self.cam_x, self.anim_time)
        if _lb_transforming and hasattr(_lb_t, "draw_transform_foreground"):
            _lb_t.draw_transform_foreground(canvas, self.cam_x, self.anim_time)

        if use_shake_buf:
            self.screen.fill((20, 26, 38))
            self.screen.blit(canvas, (sx, sy))

        self._active_ui_buttons = []
        if True:
            active_bird, is_airborne = self._get_current_hud_bird()
            live_tasks = self.get_live_star_task_results(victory=(self.state == "victory"))
            hud_btns = self.ui.draw_hud(
                self.screen,
                self.current_level,
                self.mode,
                self.score,
                self.endless_total_score,
                self.endless_best_wave,
                len(self.pigs),
                self.slingshot.remaining_count,
                active_bird,
                is_airborne,
                self.cam_x,
                CAMERA_MAX_X,
                self.anim_time,
                mouse_pos,
                sfx_muted=self.sounds.muted,
                pigs=self.pigs,
                gold=self.gold,
                emeralds=self.emeralds,
                potions=self.potions,
                active_potions=self.active_potions,
                is_fullscreen=self.is_fullscreen,
                combo_count=self.combo_count,
                combo_mult=self.combo_mult,
                star_tasks=live_tasks,
                fps=self.live_fps,
                frame_ms=self.live_frame_ms,
                graphics_quality=self.graphics_quality,
                hud_potion_page=self.hud_potion_page,
            )
            if self.state == "playing":
                if self.potion_bag_open:
                    self._active_ui_buttons = self.ui.draw_potion_bag_overlay(
                        self.screen,
                        self.potions,
                        self.active_potions,
                        self.bag_filter,
                        self.bag_page,
                        self.anim_time,
                        mouse_pos,
                    )
                elif self.noelle_picker_open and self.turn_phase == "aiming" and self.slingshot.loaded_bird is not None and self.slingshot.loaded_bird.bird_key == "noelle":
                    cur_nf = getattr(self.slingshot.loaded_bird, "noelle_form", "normal")
                    self._active_ui_buttons = self.ui.draw_noelle_transform_picker(self.screen, cur_nf, self.anim_time, mouse_pos)
                else:
                    self.noelle_picker_open = False
                    self._active_ui_buttons = hud_btns
            elif self.state == "paused":
                self._active_ui_buttons = self.ui.draw_pause_screen(
                    self.screen,
                    self.current_level,
                    self.mode,
                    mouse_pos,
                    anim_time=self.anim_time,
                    is_fullscreen=self.is_fullscreen,
                    graphics_quality=self.graphics_quality,
                    fps=self.live_fps,
                    frame_ms=self.live_frame_ms,
                )
            elif self.state == "victory":
                stars = int(getattr(self, "_victory_stars", 1))
                is_last = self.mode == "campaign" and self.current_level_idx == len(self.levels) - 1
                self._active_ui_buttons = self.ui.draw_victory_screen(
                    self.screen,
                    self.current_level,
                    self.mode,
                    self.destruction_score,
                    self.bonus_score,
                    self.unused_birds_awarded,
                    stars,
                    self.endless_total_score,
                    self.endless_bonus_birds,
                    is_last,
                    self.victory_elapsed,
                    mouse_pos,
                    gold_earned=self.level_gold_earned,
                    emeralds_earned=self.level_emeralds_earned,
                    chest_opened=self.level_chest_opened,
                    star_tasks=self._victory_task_results or live_tasks,
                    already_claimed=bool(getattr(self, "_victory_already_claimed", False)),
                )
            elif self.state == "gameover":
                self._active_ui_buttons = self.ui.draw_gameover_screen(
                    self.screen,
                    self.current_level,
                    self.mode,
                    self.score,
                    self.endless_total_score,
                    self.endless_best_wave,
                    self.endless_best_score,
                    len(self.pigs),
                    self.anim_time,
                    mouse_pos,
                )

        if not self.headless:
            pygame.display.flip()

    def run(self) -> None:
        while self.running:
            raw_ms = float(self.clock.tick(FPS))
            dt = min(0.035, raw_ms / 1000.0)
            self._fps_accum_t += raw_ms / 1000.0
            self._fps_accum_frames += 1
            if self._fps_accum_t >= 0.25:
                inst_fps = self._fps_accum_frames / max(0.001, self._fps_accum_t)
                self.live_fps = self.live_fps * 0.35 + inst_fps * 0.65
                self.live_frame_ms = 1000.0 / max(1.0, self.live_fps)
                self._fps_accum_t = 0.0
                self._fps_accum_frames = 0
            for event in pygame.event.get():
                self.handle_event(event)
            self.update(dt)
            self.render()
        pygame.quit()
