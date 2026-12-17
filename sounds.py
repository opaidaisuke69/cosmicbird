"""Procedural synthesized sound effects engine: 50 signature bird voices, 50 skill SFX & rubber-band stretching slingshot."""

from __future__ import annotations

import array
import math
import random
import time
from typing import Iterable

import pygame

from bird_sounds import (
    SAMPLE_RATE,
    arpeggio,
    env_tone,
    filtered_noise,
    mix_tracks,
    offset_track,
    pulse_burst,
    synth_bird_skill,
    synth_bird_voice,
)
from music import synth_lobby_theme


def _clamp16(val: float) -> int:
    v = int(val * 32767.0)
    return -32767 if v < -32767 else (32767 if v > 32767 else v)


def _make_sound(samples: list[float], target_rate: int = SAMPLE_RATE) -> pygame.mixer.Sound:
    """Convert normalized mono float samples [-1, 1] into a stereo 16-bit pygame Sound at target_rate."""
    buf = array.array("h")
    n = len(samples)
    if n == 0:
        return pygame.mixer.Sound(buffer=buf)
    if target_rate == SAMPLE_RATE:
        for s in samples:
            v = _clamp16(s)
            buf.append(v)
            buf.append(v)
    else:
        # Linear resample so pitch & duration stay 100% accurate on 44.1kHz / 48kHz hardware
        out_n = max(1, int(round(n * (target_rate / SAMPLE_RATE))))
        ratio = (n - 1) / max(1, out_n - 1)
        for i in range(out_n):
            pos = i * ratio
            idx = int(pos)
            frac = pos - idx
            s0 = samples[idx]
            s1 = samples[idx + 1] if idx + 1 < n else s0
            v = _clamp16(s0 + (s1 - s0) * frac)
            buf.append(v)
            buf.append(v)
    return pygame.mixer.Sound(buffer=buf)


def _synth_rubber_stretch(tension: float, seed: int = 1) -> list[float]:
    """Synthesize a realistic thick rubber-band & leather-pouch stretching creak.

    tension in [0.0, 1.0] controls pitch height, stick-slip creak density, and tautness.
    """
    dur = 0.145
    n = max(1, int(SAMPLE_RATE * dur))
    inv_sr = 1.0 / SAMPLE_RATE
    inv_n = 1.0 / n
    tau = math.tau
    sin = math.sin
    rng = random.Random(seed)

    # Elastic tension pitch climbs naturally as player pulls the slingshot farther back
    base_f = 108.0 + tension * 195.0
    end_f = base_f * (1.22 + tension * 0.10)
    # Stick-slip rubber friction creak rate (micro-creaks along leather & wood)
    slip_hz = 19.0 + tension * 22.0
    lp = 0.0
    phase = 0.0
    phase2 = 0.0
    out = [0.0] * n
    att_n = max(1.0, SAMPLE_RATE * 0.016)

    for i in range(n):
        t = i * inv_sr
        p = i * inv_n
        # Organic stick-slip creak modulation (pulsing friction + slight pitch bend)
        slip_wave = 0.55 + 0.45 * sin(tau * slip_hz * t + sin(tau * 6.5 * t) * 1.4)
        freq = base_f + (end_f - base_f) * (p ** 0.85) + (slip_wave - 0.5) * (28.0 + tension * 34.0)
        phase += tau * freq * inv_sr
        phase2 += tau * (freq * 1.98) * inv_sr

        # Rubbery woody-elastic body (soft triangle + hollow 2nd harmonic)
        x = (phase / tau) % 1.0
        tri = 4.0 * x - 1.0 if x < 0.5 else 3.0 - 4.0 * x
        rubber = tri * 0.62 + sin(phase2) * 0.24

        # Filtered leather/rubber rub friction texture
        raw = rng.uniform(-1.0, 1.0)
        lp += (0.20 + tension * 0.14) * (raw - lp)

        # Bell-shaped stretch envelope with tactile stick-slip creaks
        env = (i / att_n if i < att_n else 1.0) * math.sin(math.pi * (1.0 - p * 0.85))
        s = (rubber * (0.55 + 0.55 * slip_wave) + lp * 0.42 * slip_wave) * env * (0.34 + tension * 0.10)
        out[i] = -0.95 if s < -0.95 else (0.95 if s > 0.95 else s)
    return out


def _synth_slingshot_release() -> list[float]:
    """Authentic rubber-band recoil snap & elastic stretch-whip on launch."""
    # Fast elastic snap-back pitch whip + taut rubber thrum + brief air snap
    whip = env_tone(0.18, 125.0, 460.0, vol=0.44, wave="triangle", curve=0.45, vib_hz=34.0, vib_depth=26.0, harm2=0.22, attack=0.004, decay=1.7, seed=12)
    recoil = offset_track(
        env_tone(0.15, 290.0, 130.0, vol=0.34, wave="sine", vib_hz=26.0, vib_depth=22.0, attack=0.005, decay=1.9, seed=13),
        0.04,
    )
    snap = filtered_noise(0.11, vol=0.34, lp0=0.48, lp1=0.14, decay=2.1, seed=14)
    return mix_tracks(whip, recoil, snap)


class SoundManager:
    """Procedural Pygame sound effects manager with 50 unique bird voices, 50 skill SFX & rubber stretching slingshot."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = False
        self.muted = False
        self.mixer_rate = SAMPLE_RATE
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self._last_played: dict[str, float] = {}
        self._music_channel: pygame.mixer.Channel | None = None
        self._lobby_theme: pygame.mixer.Sound | None = None
        self._lobby_wanted: bool = False
        self._lobby_volume: float = 0.58

        if not enabled:
            return
        try:
            cur = pygame.mixer.get_init()
            if cur is None or cur[0] != SAMPLE_RATE or cur[1] != -16 or cur[2] != 2:
                if cur is not None:
                    pygame.mixer.quit()
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2, buffer=512)
            actual = pygame.mixer.get_init()
            if actual is not None:
                self.mixer_rate = int(actual[0])
            pygame.mixer.set_num_channels(28)
            pygame.mixer.set_reserved(1)
            self._music_channel = pygame.mixer.Channel(0)
            self.enabled = True
            self._build_core_sound_bank()
        except Exception:
            self.enabled = False

    def _to_sound(self, samples: list[float]) -> pygame.mixer.Sound:
        return _make_sound(samples, target_rate=self.mixer_rate)

    def _build_core_sound_bank(self) -> None:
        # 1. Slingshot rubber-band stretching (grab + 5 tension-graded rubber creaks + elastic recoil release!)
        self.sounds["sling_grab"] = self._to_sound(_synth_rubber_stretch(0.08, seed=10))
        for tier in range(5):
            tension = tier / 4.0
            self.sounds[f"stretch_{tier}"] = self._to_sound(_synth_rubber_stretch(tension, seed=20 + tier))
        self.sounds["stretch"] = self.sounds["stretch_2"]
        self.sounds["launch"] = self._to_sound(_synth_slingshot_release())

        # 2. Bird hop into slingshot
        self.sounds["hop"] = self._to_sound(env_tone(0.13, 300.0, 610.0, vol=0.25, wave="sine", attack=0.006, decay=1.5, seed=30))

        # 3. Material impacts (glass, wood, stone, metal)
        self.sounds["hit_wood"] = self._to_sound(filtered_noise(0.095, vol=0.38, lp0=0.34, lp1=0.18, decay=2.4, tone_f0=210.0, tone_f1=118.0, tone_mix=0.48, seed=31))
        self.sounds["hit_glass"] = self._to_sound(env_tone(0.11, 2150.0, 1650.0, vol=0.28, wave="sine", noise=0.14, attack=0.003, decay=1.9, seed=32))
        self.sounds["hit_stone"] = self._to_sound(filtered_noise(0.13, vol=0.44, lp0=0.16, lp1=0.08, decay=2.1, tone_f0=115.0, tone_f1=56.0, tone_mix=0.52, seed=33))
        self.sounds["hit_metal"] = self._to_sound(env_tone(0.18, 920.0, 640.0, vol=0.36, wave="triangle", fm_hz=140.0, fm_depth=85.0, noise=0.14, attack=0.003, decay=1.8, seed=34))

        # 4. Material destruction breaks
        self.sounds["break_wood"] = self._to_sound(filtered_noise(0.18, vol=0.48, lp0=0.44, lp1=0.16, decay=1.8, tone_f0=260.0, tone_f1=92.0, tone_mix=0.45, seed=41))
        self.sounds["break_glass"] = self._to_sound(mix_tracks(
            filtered_noise(0.25, vol=0.34, lp0=0.80, lp1=0.32, decay=1.6, seed=42),
            arpeggio([2400.0, 3100.0, 2750.0, 3550.0], note_dur=0.055, step_sec=0.025, vol=0.22, wave="sine"),
        ))
        self.sounds["break_stone"] = self._to_sound(filtered_noise(0.28, vol=0.54, lp0=0.18, lp1=0.07, decay=1.5, tone_f0=120.0, tone_f1=44.0, tone_mix=0.52, seed=43))
        self.sounds["break_metal"] = self._to_sound(mix_tracks(
            filtered_noise(0.24, vol=0.46, lp0=0.48, lp1=0.16, decay=1.6, tone_f0=620.0, tone_f1=180.0, tone_mix=0.48, seed=44),
            env_tone(0.20, 1080.0, 440.0, vol=0.26, wave="triangle", fm_hz=175.0, fm_depth=110.0, decay=2.0, seed=45),
        ))

        # 5. Heavy explosion (Hades, TNT, Aegis Orb, Meteor, Plasma, Supernova)
        self.sounds["explosion"] = self._to_sound(filtered_noise(0.56, vol=0.72, lp0=0.15, lp1=0.06, decay=1.35, tone_f0=135.0, tone_f1=32.0, tone_mix=0.58, seed=55))

        # 6. Pig hurt squeak & iconic cartoon Pig POP!
        self.sounds["pig_hurt"] = self._to_sound(env_tone(0.14, 340.0, 520.0, vol=0.32, wave="saw", vib_hz=26.0, vib_depth=38.0, seed=60))
        self.sounds["pig_pop"] = self._to_sound(mix_tracks(
            env_tone(0.16, 260.0, 960.0, vol=0.48, wave="sine", attack=0.004, decay=1.5, seed=61),
            filtered_noise(0.14, vol=0.30, lp0=0.38, lp1=0.14, decay=2.0, seed=62),
        ))

        # 7. Harmless bird death cartoon POOF! (whistle-pop + soft smoke puff)
        self.sounds["bird_poof"] = self._to_sound(mix_tracks(
            env_tone(0.18, 480.0, 190.0, vol=0.34, wave="sine", attack=0.005, decay=1.5, seed=71),
            filtered_noise(0.22, vol=0.32, lp0=0.32, lp1=0.12, decay=1.8, seed=72),
        ))

        # 8. UI & Game State Fanfares
        self.sounds["ui_click"] = self._to_sound(env_tone(0.055, 580.0, 820.0, vol=0.22, wave="sine", attack=0.003, decay=1.8, seed=81))
        self.sounds["star_ping"] = self._to_sound(arpeggio([880.0, 1318.5], note_dur=0.11, step_sec=0.075, vol=0.34, wave="triangle"))
        self.sounds["victory"] = self._to_sound(arpeggio([523.25, 659.25, 783.99, 1046.5], note_dur=0.16, step_sec=0.105, vol=0.38, wave="triangle"))
        self.sounds["gameover"] = self._to_sound(arpeggio([392.0, 369.99, 349.23, 311.13], note_dur=0.20, step_sec=0.155, vol=0.36, wave="triangle"))

        # 9. Gojo Satoru Domain Expansion Special Technique SFX (God-Tier MAPPA Limitless Audio!)
        self.sounds["gojo_void"] = self._to_sound(mix_tracks(
            # Deep cosmic Event Horizon sub-bass gravity drop + crystalline Six Eyes information overload chimes!
            env_tone(0.88, 178.0, 28.0, vol=0.70, wave="sine", curve=0.38, harm2=0.22, attack=0.005, decay=0.95, seed=911),
            arpeggio([1046.5, 1318.5, 1567.98, 2093.0, 2637.0, 3135.96], note_dur=0.26, step_sec=0.036, vol=0.26, wave="sine", slide=0.99),
            offset_track(env_tone(0.62, 523.25, 261.63, vol=0.24, wave="triangle", fm_hz=64.0, fm_depth=48.0, decay=1.25, seed=9111), 0.08),
            offset_track(filtered_noise(0.48, vol=0.40, lp0=0.74, lp1=0.06, decay=1.35, tone_f0=320.0, tone_f1=52.0, tone_mix=0.42, seed=912), 0.06),
        ))
        self.sounds["gojo_barrier"] = self._to_sound(mix_tracks(
            # Geodesic crystal stasis lock chime + harmonic aquamarine spatial-sweep purge shimmer!
            arpeggio([587.33, 880.0, 1174.66, 1760.0, 2349.32, 2959.96], note_dur=0.18, step_sec=0.030, vol=0.30, wave="triangle", slide=1.025),
            env_tone(0.64, 680.0, 1640.0, vol=0.28, wave="sine", fm_hz=96.0, fm_depth=78.0, harm2=0.18, decay=1.18, seed=913),
            filtered_noise(0.56, vol=0.38, lp0=0.86, lp1=0.18, decay=1.25, tone_f0=920.0, tone_f1=360.0, tone_mix=0.36, seed=914),
        ))
        self.sounds["gojo_purple_charge"] = self._to_sound(mix_tracks(
            # Dual-voice Lapse Blue gravity hum + Reversal Red fiery sizzle spiraling upward into Hollow Purple!
            env_tone(0.92, 185.0, 960.0, vol=0.42, wave="saw", curve=0.58, fm_hz=48.0, fm_depth=118.0, harm2=0.28, attack=0.02, decay=0.48, seed=915),
            env_tone(0.92, 540.0, 1540.0, vol=0.32, wave="sine", curve=0.62, vib_hz=32.0, vib_depth=68.0, attack=0.02, decay=0.48, seed=916),
            offset_track(filtered_noise(0.55, vol=0.34, lp0=0.42, lp1=0.88, decay=0.65, seed=9161), 0.34),
        ))
        self.sounds["gojo_purple_beam"] = self._to_sound(mix_tracks(
            # Cataclysmic Imaginary-Mass detonation + sustained Hollow Purple reality-erasure laser roar!
            env_tone(1.18, 192.0, 36.0, vol=0.74, wave="saw", curve=0.42, fm_hz=72.0, fm_depth=148.0, harm2=0.38, harm3=0.22, attack=0.004, decay=0.72, seed=917),
            filtered_noise(1.15, vol=0.64, lp0=0.72, lp1=0.12, decay=0.76, tone_f0=240.0, tone_f1=52.0, tone_mix=0.58, seed=918),
            env_tone(0.94, 1340.0, 280.0, vol=0.32, wave="triangle", fm_hz=128.0, fm_depth=185.0, decay=0.95, seed=919),
            offset_track(env_tone(0.44, 118.0, 28.0, vol=0.52, wave="sine", curve=0.36, decay=1.05, seed=9191), 0.45),
        ))

        # 10. Cursed Sukuna Domain Expansion Special Technique SFX (10s Malevolent Shrine & Kamino Fuga Divine Flame!)
        self.sounds["sukuna_shrine"] = self._to_sound(mix_tracks(
            # Ominous Buddhist temple bronze bell toll + abyssal domain drop + cursed resonance!
            env_tone(1.10, 146.83, 142.0, vol=0.44, wave="sine", fm_hz=198.0, fm_depth=92.0, harm2=0.34, harm3=0.22, attack=0.004, decay=0.95, seed=932),
            env_tone(0.95, 118.0, 26.0, vol=0.72, wave="saw", curve=0.44, fm_hz=20.0, fm_depth=34.0, harm2=0.30, attack=0.01, decay=0.92, seed=931),
            filtered_noise(0.86, vol=0.52, lp0=0.32, lp1=0.06, decay=0.95, tone_f0=108.0, tone_f1=32.0, tone_mix=0.58, seed=933),
            offset_track(env_tone(0.45, 293.66, 286.0, vol=0.22, wave="triangle", fm_hz=240.0, fm_depth=84.0, attack=0.006, decay=1.4, seed=1141), 0.14),
        ))
        self.sounds["sukuna_slash"] = self._to_sound(mix_tracks(
            env_tone(0.14, 2850.0, 240.0, vol=0.44, wave="saw", curve=0.40, harm2=0.32, noise=0.26, attack=0.002, decay=1.9, seed=934),
            filtered_noise(0.13, vol=0.42, lp0=0.92, lp1=0.18, decay=2.1, seed=935),
            offset_track(env_tone(0.11, 2180.0, 310.0, vol=0.34, wave="saw", curve=0.44, noise=0.22, attack=0.002, decay=2.1, seed=936), 0.036),
        ))
        self.sounds["sukuna_cleave_heavy"] = self._to_sound(mix_tracks(
            # Heavy Spiderweb / Waffle Grid Cleave multi-blade spatial rend!
            pulse_burst(4, 0.032, lambda i: env_tone(0.12, 3250.0 - i * 320.0, 260.0, vol=0.38, wave="saw", curve=0.38, fm_hz=175.0, fm_depth=220.0, noise=0.24, seed=1142 + i)),
            env_tone(0.32, 165.0, 34.0, vol=0.58, wave="sine", curve=0.38, harm2=0.32, attack=0.003, decay=1.2, seed=1146),
            filtered_noise(0.28, vol=0.54, lp0=0.94, lp1=0.14, decay=1.45, tone_f0=220.0, tone_f1=48.0, tone_mix=0.48, seed=1147),
        ))
        self.sounds["sukuna_flame_draw"] = self._to_sound(mix_tracks(
            # "■ (OPEN)" ignition spark click -> roaring molten furnace bow draw!
            env_tone(0.16, 1760.0, 620.0, vol=0.36, wave="sine", fm_hz=260.0, fm_depth=140.0, attack=0.002, decay=1.9, seed=1148),
            offset_track(filtered_noise(0.92, vol=0.54, lp0=0.22, lp1=0.74, decay=0.58, tone_f0=132.0, tone_f1=480.0, tone_mix=0.48, seed=937), 0.12),
            offset_track(env_tone(0.86, 170.0, 680.0, vol=0.38, wave="triangle", curve=0.64, vib_hz=22.0, vib_depth=40.0, attack=0.03, decay=0.66, seed=938), 0.14),
        ))
        self.sounds["sukuna_flame_fire"] = self._to_sound(mix_tracks(
            env_tone(0.52, 980.0, 130.0, vol=0.58, wave="saw", curve=0.40, fm_hz=64.0, fm_depth=132.0, attack=0.003, decay=1.15, seed=939),
            filtered_noise(0.62, vol=0.68, lp0=0.84, lp1=0.14, decay=1.05, tone_f0=280.0, tone_f1=58.0, tone_mix=0.52, seed=940),
            offset_track(env_tone(0.42, 195.0, 32.0, vol=0.54, wave="sine", curve=0.38, harm2=0.30, attack=0.003, decay=1.1, seed=1149), 0.03),
        ))
        self.sounds["sukuna_flame_boom"] = self._to_sound(mix_tracks(
            # Cataclysmic Shibuya Thermobaric Pillar Detonation!
            filtered_noise(1.12, vol=0.82, lp0=0.42, lp1=0.05, decay=0.82, tone_f0=165.0, tone_f1=24.0, tone_mix=0.62, seed=941),
            env_tone(0.96, 210.0, 26.0, vol=0.76, wave="sine", curve=0.36, harm2=0.34, attack=0.004, decay=0.88, seed=942),
            offset_track(filtered_noise(0.68, vol=0.54, lp0=0.78, lp1=0.12, decay=1.25, tone_f0=320.0, tone_f1=64.0, tone_mix=0.44, seed=1150), 0.08),
        ))

        # 11. Yami Sukihero (Black Clover) Dark Magic + Supreme Devil Adramelech Devil Union Dark-Light SFX!
        self.sounds["yami_katana_draw"] = self._to_sound(mix_tracks(
            env_tone(0.56, 3360.0, 1720.0, vol=0.40, wave="sine", fm_hz=310.0, fm_depth=155.0, harm2=0.28, attack=0.002, decay=1.30, seed=951),
            filtered_noise(0.72, vol=0.48, lp0=0.20, lp1=0.78, decay=0.60, tone_f0=108.0, tone_f1=460.0, tone_mix=0.50, seed=952),
            env_tone(0.68, 92.0, 290.0, vol=0.40, wave="saw", curve=0.66, vib_hz=19.0, vib_depth=32.0, attack=0.03, decay=0.70, seed=953),
            offset_track(env_tone(0.24, 4186.0, 2637.02, vol=0.22, wave="sine", attack=0.002, decay=1.8, seed=1101), 0.34),
        ))
        self.sounds["yami_equinox_slash"] = self._to_sound(mix_tracks(
            env_tone(0.36, 3950.0, 185.0, vol=0.60, wave="saw", curve=0.33, fm_hz=215.0, fm_depth=295.0, harm2=0.36, noise=0.28, attack=0.002, decay=1.48, seed=954),
            filtered_noise(0.96, vol=0.78, lp0=0.94, lp1=0.07, decay=0.98, tone_f0=240.0, tone_f1=26.0, tone_mix=0.58, seed=955),
            offset_track(env_tone(0.84, 195.0, 24.0, vol=0.76, wave="sine", curve=0.36, harm2=0.34, attack=0.003, decay=0.88, seed=956), 0.035),
            offset_track(env_tone(0.52, 1680.0, 380.0, vol=0.34, wave="triangle", fm_hz=155.0, fm_depth=210.0, attack=0.003, decay=1.35, seed=957), 0.06),
            offset_track(pulse_burst(4, 0.052, lambda i: env_tone(0.11, 2480.0 - i * 310.0, 520.0, vol=0.26, wave="saw", fm_hz=180.0, fm_depth=240.0, noise=0.22, seed=1102 + i)), 0.08),
        ))
        self.sounds["yami_black_moon_open"] = self._to_sound(mix_tracks(
            env_tone(0.82, 311.13, 155.56, vol=0.42, wave="sine", fm_hz=118.0, fm_depth=64.0, harm2=0.26, harm3=0.18, attack=0.006, decay=1.15, seed=958),
            env_tone(0.76, 118.0, 32.0, vol=0.66, wave="saw", curve=0.45, fm_hz=19.0, fm_depth=32.0, attack=0.01, decay=1.05, seed=959),
            filtered_noise(0.68, vol=0.44, lp0=0.32, lp1=0.08, decay=1.1, tone_f0=98.0, tone_f1=34.0, tone_mix=0.52, seed=960),
        ))
        self.sounds["yami_black_hole_pull"] = self._to_sound(mix_tracks(
            env_tone(1.65, 42.0, 128.0, vol=0.56, wave="saw", curve=0.68, fm_hz=18.0, fm_depth=42.0, harm2=0.30, attack=0.08, decay=0.36, seed=961),
            filtered_noise(1.65, vol=0.52, lp0=0.14, lp1=0.46, decay=0.34, tone_f0=54.0, tone_f1=186.0, tone_mix=0.52, seed=962),
            env_tone(1.60, 290.0, 620.0, vol=0.22, wave="sine", vib_hz=8.5, vib_depth=36.0, attack=0.10, decay=0.45, seed=963),
            offset_track(env_tone(0.90, 96.0, 48.0, vol=0.38, wave="triangle", fm_hz=26.0, fm_depth=34.0, attack=0.05, decay=0.75, seed=967), 0.55),
        ))
        self.sounds["yami_black_hole_boom"] = self._to_sound(mix_tracks(
            env_tone(0.84, 220.0, 24.0, vol=0.76, wave="sine", curve=0.35, harm2=0.34, attack=0.003, decay=0.92, seed=964),
            filtered_noise(0.92, vol=0.74, lp0=0.54, lp1=0.05, decay=0.92, tone_f0=165.0, tone_f1=26.0, tone_mix=0.60, seed=965),
            env_tone(0.52, 1080.0, 180.0, vol=0.36, wave="triangle", fm_hz=92.0, fm_depth=135.0, decay=1.25, seed=966),
        ))
        # Supreme Devil Adramelech — God-Tier Devil Union Awakening SFX (Abyssal Qliphoth Sub-Bass + Celestial Light Choir + Eclipse Thunder!)
        self.sounds["yami_devil_union"] = self._to_sound(mix_tracks(
            env_tone(1.58, 108.0, 24.0, vol=0.78, wave="saw", curve=0.38, fm_hz=32.0, fm_depth=78.0, harm2=0.38, attack=0.005, decay=0.72, seed=1110),
            filtered_noise(1.52, vol=0.66, lp0=0.84, lp1=0.10, decay=0.76, tone_f0=220.0, tone_f1=30.0, tone_mix=0.56, seed=1111),
            offset_track(arpeggio([261.63, 329.63, 392.0, 523.25, 659.25, 783.99, 1046.5, 1567.98], note_dur=0.38, step_sec=0.048, vol=0.30, wave="sine", slide=1.01, harm2=0.30), 0.14),
            pulse_burst(8, 0.095, lambda i: env_tone(0.15, (2380.0 if i % 2 == 0 else 1680.0) - i * 95.0, 360.0 + i * 75.0, vol=0.32, wave="saw" if i % 2 == 0 else "triangle", fm_hz=175.0, fm_depth=250.0, noise=0.26, seed=1112 + i)),
            offset_track(env_tone(0.86, 188.0, 26.0, vol=0.74, wave="sine", curve=0.34, harm2=0.36, attack=0.003, decay=0.88, seed=1122), 0.42),
            offset_track(env_tone(0.72, 2093.0, 1567.98, vol=0.26, wave="sine", harm2=0.28, harm3=0.16, attack=0.006, decay=1.05, seed=1123), 0.46),
        ))
        # Dark-Light Magic: Dimension Slash Final Equinox — Slash 1 (Blinding Celestial Light Cleave) & Slash 2 (Abyssal Eclipse Final Equinox!)
        self.sounds["yami_final_equinox_1"] = self._to_sound(mix_tracks(
            env_tone(0.42, 4280.0, 480.0, vol=0.54, wave="sine", curve=0.34, fm_hz=260.0, fm_depth=240.0, harm2=0.32, harm3=0.22, attack=0.002, decay=1.42, seed=1124),
            arpeggio([1046.5, 1318.51, 1567.98, 2093.0, 2637.02], note_dur=0.20, step_sec=0.022, vol=0.28, wave="sine", harm2=0.24),
            filtered_noise(0.78, vol=0.70, lp0=0.95, lp1=0.14, decay=1.02, tone_f0=420.0, tone_f1=58.0, tone_mix=0.54, seed=1125),
            offset_track(env_tone(0.68, 240.0, 38.0, vol=0.68, wave="sine", curve=0.38, harm2=0.30, attack=0.003, decay=0.96, seed=1126), 0.03),
        ))
        self.sounds["yami_final_equinox_2"] = self._to_sound(mix_tracks(
            env_tone(0.48, 3860.0, 140.0, vol=0.64, wave="saw", curve=0.32, fm_hz=235.0, fm_depth=320.0, harm2=0.38, noise=0.30, attack=0.002, decay=1.36, seed=1127),
            filtered_noise(1.12, vol=0.82, lp0=0.96, lp1=0.06, decay=0.88, tone_f0=260.0, tone_f1=22.0, tone_mix=0.60, seed=1128),
            offset_track(env_tone(0.98, 210.0, 22.0, vol=0.80, wave="sine", curve=0.34, harm2=0.38, attack=0.003, decay=0.82, seed=1129), 0.035),
            offset_track(arpeggio([523.25, 783.99, 1046.5, 1567.98, 2093.0], note_dur=0.28, step_sec=0.026, vol=0.26, wave="triangle", harm2=0.28), 0.04),
            offset_track(pulse_burst(5, 0.048, lambda i: env_tone(0.12, 2650.0 - i * 290.0, 420.0, vol=0.30, wave="saw", fm_hz=195.0, fm_depth=260.0, noise=0.24, seed=1130 + i)), 0.07),
        ))
        # Dark-Light Magic: Death Thrust — Compression Charge + Double Blowout Cannons (#1 & Overdrive #2!)
        self.sounds["yami_death_thrust_charge"] = self._to_sound(mix_tracks(
            env_tone(0.66, 110.0, 920.0, vol=0.46, wave="saw", curve=0.72, vib_hz=22.0, vib_depth=46.0, attack=0.03, decay=0.44, seed=1136),
            filtered_noise(0.66, vol=0.48, lp0=0.16, lp1=0.88, decay=0.46, tone_f0=140.0, tone_f1=820.0, tone_mix=0.52, seed=1137),
            offset_track(arpeggio([523.25, 783.99, 1046.5, 1567.98], note_dur=0.16, step_sec=0.08, vol=0.24, wave="sine"), 0.06),
        ))
        self.sounds["yami_death_thrust_1"] = self._to_sound(mix_tracks(
            env_tone(0.76, 260.0, 28.0, vol=0.78, wave="sine", curve=0.32, harm2=0.36, attack=0.002, decay=0.88, seed=1138),
            filtered_noise(0.84, vol=0.76, lp0=0.94, lp1=0.08, decay=0.92, tone_f0=340.0, tone_f1=34.0, tone_mix=0.58, seed=1139),
            env_tone(0.46, 2850.0, 290.0, vol=0.50, wave="saw", curve=0.36, fm_hz=165.0, fm_depth=230.0, noise=0.22, attack=0.002, decay=1.35, seed=1140),
            offset_track(env_tone(0.38, 1760.0, 880.0, vol=0.28, wave="sine", harm2=0.24, attack=0.003, decay=1.4, seed=1141), 0.03),
        ))
        self.sounds["yami_death_thrust_2"] = self._to_sound(mix_tracks(
            env_tone(1.02, 290.0, 22.0, vol=0.84, wave="sine", curve=0.30, harm2=0.40, attack=0.002, decay=0.78, seed=1142),
            filtered_noise(1.12, vol=0.84, lp0=0.96, lp1=0.06, decay=0.84, tone_f0=380.0, tone_f1=24.0, tone_mix=0.62, seed=1143),
            env_tone(0.58, 3450.0, 220.0, vol=0.58, wave="saw", curve=0.34, fm_hz=210.0, fm_depth=290.0, noise=0.26, attack=0.002, decay=1.25, seed=1144),
            offset_track(arpeggio([880.0, 1318.51, 1760.0, 2637.02], note_dur=0.26, step_sec=0.025, vol=0.30, wave="sine", harm2=0.26), 0.03),
            offset_track(pulse_burst(5, 0.055, lambda i: env_tone(0.14, 2200.0 - i * 240.0, 280.0, vol=0.30, wave="saw", fm_hz=170.0, fm_depth=235.0, noise=0.24, seed=1145 + i)), 0.06),
        ))

        # 12. Boss Treasure Chest, Cosmic Shop, Potions & 0.5% Emerald Wheel SFX!
        self.sounds["chest_open"] = self._to_sound(mix_tracks(
            env_tone(0.12, 320.0, 140.0, vol=0.42, wave="square", decay=2.4, seed=1301),
            offset_track(arpeggio([523.25, 659.25, 783.99, 1046.5, 1318.51, 1567.98, 2093.0], note_dur=0.24, step_sec=0.045, vol=0.36, wave="triangle", harm2=0.26), 0.06),
            offset_track(env_tone(0.55, 2093.0, 2637.02, vol=0.22, wave="sine", vib_hz=12.0, vib_depth=24.0, decay=1.35, seed=1302), 0.34),
        ))
        self.sounds["shop_buy"] = self._to_sound(mix_tracks(
            arpeggio([987.77, 1318.51, 1975.53], note_dur=0.14, step_sec=0.045, vol=0.36, wave="triangle"),
            env_tone(0.08, 2400.0, 1800.0, vol=0.18, wave="sine", decay=2.2, seed=1303),
        ))
        self.sounds["potion_buff"] = self._to_sound(mix_tracks(
            arpeggio([440.0, 554.37, 659.25, 880.0, 1108.73], note_dur=0.16, step_sec=0.040, vol=0.34, wave="sine", harm2=0.22),
            env_tone(0.45, 520.0, 1420.0, vol=0.26, wave="triangle", curve=0.65, decay=1.2, seed=1304),
        ))
        self.sounds["potion_debuff"] = self._to_sound(mix_tracks(
            env_tone(0.52, 620.0, 145.0, vol=0.44, wave="saw", curve=0.42, fm_hz=44.0, fm_depth=96.0, decay=1.15, seed=1305),
            filtered_noise(0.44, vol=0.38, lp0=0.76, lp1=0.18, decay=1.3, tone_f0=380.0, tone_f1=92.0, tone_mix=0.45, seed=1306),
        ))
        self.sounds["wheel_tick"] = self._to_sound(env_tone(0.032, 1350.0, 680.0, vol=0.26, wave="triangle", attack=0.002, decay=2.8, seed=1307))
        self.sounds["wheel_win"] = self._to_sound(mix_tracks(
            arpeggio([587.33, 739.99, 880.0, 1174.66], note_dur=0.18, step_sec=0.06, vol=0.38, wave="triangle", harm2=0.22),
        ))
        self.sounds["wheel_jackpot"] = self._to_sound(mix_tracks(
            arpeggio([523.25, 659.25, 783.99, 1046.5, 1318.51, 1567.98, 2093.0, 2637.02], note_dur=0.34, step_sec=0.055, vol=0.42, wave="triangle", harm2=0.32),
            env_tone(0.95, 130.81, 261.63, vol=0.46, wave="sine", harm2=0.30, decay=0.85, seed=1308),
            offset_track(env_tone(0.75, 2093.0, 2637.02, vol=0.26, wave="sine", vib_hz=14.0, vib_depth=34.0, decay=0.95, seed=1309), 0.36),
        ))

        # 12. Yuno Grinberryall (Black Clover) God-Tier Spirit Dive + Wind Magic Special Technique SFX!
        self.sounds["yuno_spirit_dive"] = self._to_sound(mix_tracks(
            arpeggio([440.0, 554.37, 659.25, 880.0, 1108.73, 1318.51, 1760.0, 2217.46], note_dur=0.34, step_sec=0.044, vol=0.32, wave="sine", slide=1.01, harm2=0.28),
            filtered_noise(1.38, vol=0.56, lp0=0.24, lp1=0.92, decay=0.72, tone_f0=160.0, tone_f1=1040.0, tone_mix=0.52, seed=971),
            env_tone(1.24, 155.0, 880.0, vol=0.44, wave="triangle", curve=0.58, vib_hz=15.0, vib_depth=28.0, attack=0.02, decay=0.82, seed=972),
            offset_track(env_tone(0.68, 2093.0, 1760.0, vol=0.26, wave="sine", harm2=0.24, attack=0.008, decay=1.15, seed=973), 0.34),
            offset_track(pulse_burst(4, 0.08, lambda i: env_tone(0.14, 1046.5 + i * 240.0, 1760.0 + i * 260.0, vol=0.20, wave="sine", attack=0.004, decay=1.35, seed=968 + i)), 0.28),
        ))
        self.sounds["yuno_white_bow"] = self._to_sound(mix_tracks(
            filtered_noise(0.52, vol=0.50, lp0=0.36, lp1=0.86, decay=1.05, tone_f0=340.0, tone_f1=1180.0, tone_mix=0.46, seed=974),
            env_tone(0.38, 1320.0, 360.0, vol=0.44, wave="triangle", curve=0.46, harm2=0.28, attack=0.003, decay=1.35, seed=975),
            offset_track(env_tone(0.28, 1760.0, 880.0, vol=0.26, wave="sine", attack=0.004, decay=1.5, seed=976), 0.04),
        ))
        self.sounds["yuno_euros_shot"] = self._to_sound(mix_tracks(
            env_tone(0.42, 980.0, 165.0, vol=0.56, wave="saw", curve=0.40, fm_hz=64.0, fm_depth=125.0, attack=0.003, decay=1.25, seed=977),
            filtered_noise(0.48, vol=0.62, lp0=0.84, lp1=0.14, decay=1.10, tone_f0=310.0, tone_f1=72.0, tone_mix=0.52, seed=978),
            env_tone(0.34, 1568.0, 523.25, vol=0.30, wave="sine", attack=0.004, decay=1.4, seed=979),
        ))
        self.sounds["yuno_zypher_slash"] = self._to_sound(mix_tracks(
            env_tone(0.30, 3200.0, 340.0, vol=0.50, wave="saw", curve=0.38, fm_hz=175.0, fm_depth=220.0, harm2=0.30, noise=0.22, attack=0.002, decay=1.6, seed=980),
            filtered_noise(0.34, vol=0.54, lp0=0.92, lp1=0.18, decay=1.45, tone_f0=460.0, tone_f1=120.0, tone_mix=0.44, seed=981),
            env_tone(0.26, 1480.0, 660.0, vol=0.28, wave="sine", vib_hz=18.0, vib_depth=38.0, decay=1.5, seed=982),
        ))
        self.sounds["yuno_boreas_chop"] = self._to_sound(mix_tracks(
            env_tone(0.68, 210.0, 28.0, vol=0.72, wave="sine", curve=0.36, harm2=0.34, attack=0.003, decay=0.95, seed=983),
            filtered_noise(0.76, vol=0.72, lp0=0.76, lp1=0.06, decay=0.98, tone_f0=240.0, tone_f1=32.0, tone_mix=0.58, seed=984),
            env_tone(0.44, 1680.0, 220.0, vol=0.40, wave="saw", fm_hz=95.0, fm_depth=150.0, attack=0.002, decay=1.4, seed=985),
        ))
        self.sounds["yuno_storm_charge"] = self._to_sound(mix_tracks(
            env_tone(0.84, 130.0, 740.0, vol=0.44, wave="triangle", curve=0.68, vib_hz=20.0, vib_depth=42.0, attack=0.04, decay=0.52, seed=986),
            filtered_noise(0.84, vol=0.48, lp0=0.18, lp1=0.82, decay=0.50, tone_f0=160.0, tone_f1=680.0, tone_mix=0.50, seed=987),
            offset_track(arpeggio([587.33, 880.0, 1174.66, 1567.98, 2093.0], note_dur=0.20, step_sec=0.09, vol=0.22, wave="sine"), 0.08),
        ))
        self.sounds["yuno_storm_beam"] = self._to_sound(mix_tracks(
            env_tone(1.12, 185.0, 48.0, vol=0.68, wave="saw", curve=0.48, fm_hz=58.0, fm_depth=125.0, harm2=0.34, attack=0.005, decay=0.80, seed=988),
            filtered_noise(1.14, vol=0.68, lp0=0.82, lp1=0.20, decay=0.82, tone_f0=340.0, tone_f1=96.0, tone_mix=0.56, seed=989),
            env_tone(1.02, 1240.0, 520.0, vol=0.30, wave="triangle", vib_hz=22.0, vib_depth=64.0, decay=0.95, seed=990),
        ))

        # 13. Asta (Black Clover) God-Tier Devil Union + Anti-Magic Special Technique SFX!
        self.sounds["asta_devil_union"] = self._to_sound(mix_tracks(
            env_tone(1.42, 118.0, 28.0, vol=0.76, wave="saw", curve=0.36, fm_hz=38.0, fm_depth=84.0, harm2=0.38, attack=0.004, decay=0.76, seed=991),
            filtered_noise(1.38, vol=0.68, lp0=0.88, lp1=0.08, decay=0.80, tone_f0=235.0, tone_f1=32.0, tone_mix=0.56, seed=992),
            pulse_burst(9, 0.082, lambda i: env_tone(0.14, 2120.0 - i * 145.0, 340.0 + i * 70.0, vol=0.36, wave="saw", fm_hz=178.0, fm_depth=265.0, noise=0.30, seed=993 + i)),
            offset_track(arpeggio([220.0, 261.63, 311.13, 329.63, 440.0, 523.25], note_dur=0.32, step_sec=0.052, vol=0.26, wave="saw", slide=0.99, harm2=0.28), 0.16),
            offset_track(env_tone(0.76, 175.0, 26.0, vol=0.70, wave="sine", curve=0.34, harm2=0.34, attack=0.003, decay=0.92, seed=1000), 0.36),
        ))
        self.sounds["asta_demon_slayer_chop"] = self._to_sound(mix_tracks(
            env_tone(0.68, 195.0, 26.0, vol=0.76, wave="sine", curve=0.34, harm2=0.36, attack=0.003, decay=0.92, seed=1001),
            filtered_noise(0.76, vol=0.74, lp0=0.72, lp1=0.05, decay=0.95, tone_f0=210.0, tone_f1=28.0, tone_mix=0.60, seed=1002),
            env_tone(0.42, 1420.0, 180.0, vol=0.44, wave="saw", fm_hz=112.0, fm_depth=175.0, attack=0.002, decay=1.42, seed=1003),
            offset_track(env_tone(0.28, 2240.0, 880.0, vol=0.26, wave="triangle", attack=0.002, decay=1.6, seed=1004), 0.03),
        ))
        self.sounds["asta_equinox_slash"] = self._to_sound(mix_tracks(
            env_tone(0.46, 3650.0, 420.0, vol=0.56, wave="saw", curve=0.34, fm_hz=210.0, fm_depth=260.0, harm2=0.32, noise=0.24, attack=0.002, decay=1.50, seed=1005),
            offset_track(env_tone(0.84, 175.0, 24.0, vol=0.76, wave="sine", curve=0.36, harm2=0.34, attack=0.003, decay=0.90, seed=1006), 0.04),
            offset_track(filtered_noise(0.86, vol=0.74, lp0=0.94, lp1=0.07, decay=0.98, tone_f0=260.0, tone_f1=30.0, tone_mix=0.58, seed=1007), 0.03),
            offset_track(pulse_burst(4, 0.05, lambda i: env_tone(0.10, 2100.0 - i * 240.0, 460.0, vol=0.28, wave="saw", fm_hz=180.0, fm_depth=240.0, noise=0.26, seed=1008 + i)), 0.06),
        ))
        self.sounds["asta_black_meteor"] = self._to_sound(mix_tracks(
            env_tone(0.56, 120.0, 560.0, vol=0.48, wave="saw", curve=0.72, fm_hz=62.0, fm_depth=110.0, attack=0.02, decay=0.65, seed=1013),
            offset_track(filtered_noise(0.82, vol=0.74, lp0=0.88, lp1=0.14, decay=0.94, tone_f0=340.0, tone_f1=48.0, tone_mix=0.56, seed=1014), 0.14),
            offset_track(env_tone(0.68, 240.0, 30.0, vol=0.72, wave="sine", curve=0.38, harm2=0.34, attack=0.003, decay=0.95, seed=1015), 0.22),
            offset_track(pulse_burst(4, 0.055, lambda i: env_tone(0.11, 1680.0 - i * 190.0, 320.0, vol=0.30, wave="saw", fm_hz=140.0, fm_depth=200.0, noise=0.24, seed=1016 + i)), 0.18),
        ))
        self.sounds["asta_black_hurricane"] = self._to_sound(mix_tracks(
            filtered_noise(1.38, vol=0.74, lp0=0.42, lp1=0.88, decay=0.70, tone_f0=140.0, tone_f1=420.0, tone_mix=0.54, seed=1021),
            env_tone(1.32, 92.0, 165.0, vol=0.62, wave="saw", curve=0.62, fm_hz=32.0, fm_depth=84.0, harm2=0.34, attack=0.03, decay=0.72, seed=1022),
            pulse_burst(7, 0.14, lambda i: env_tone(0.14, 1860.0 - i * 120.0, 280.0 + i * 50.0, vol=0.32, wave="saw", fm_hz=160.0, fm_depth=240.0, noise=0.30, seed=1023 + i)),
        ))

        # 14. Noelle Silva (Black Clover) 3 Transformations + 6 Royal Water Magic Special Technique SFX!
        self.sounds["noelle_picker_open"] = self._to_sound(mix_tracks(
            arpeggio([587.33, 880.0, 1174.66, 1567.98], note_dur=0.14, step_sec=0.028, vol=0.28, wave="sine", slide=1.01, harm2=0.20),
            filtered_noise(0.26, vol=0.24, lp0=0.35, lp1=0.78, decay=1.45, tone_f0=540.0, tone_f1=1180.0, tone_mix=0.40, seed=1031),
        ))
        self.sounds["noelle_transform_valkyrie"] = self._to_sound(mix_tracks(
            arpeggio([440.0, 587.33, 739.99, 880.0, 1174.66, 1479.98, 1760.0], note_dur=0.24, step_sec=0.034, vol=0.32, wave="sine", slide=1.01, harm2=0.26),
            filtered_noise(0.84, vol=0.54, lp0=0.30, lp1=0.88, decay=0.92, tone_f0=210.0, tone_f1=960.0, tone_mix=0.50, seed=1032),
            env_tone(0.70, 220.0, 880.0, vol=0.40, wave="triangle", curve=0.52, vib_hz=14.0, vib_depth=24.0, attack=0.015, decay=1.0, seed=1033),
            offset_track(env_tone(0.36, 2349.32, 1760.0, vol=0.24, wave="sine", harm2=0.22, attack=0.004, decay=1.4, seed=1034), 0.14),
        ))
        self.sounds["noelle_transform_undine"] = self._to_sound(mix_tracks(
            arpeggio([523.25, 659.25, 783.99, 1046.5, 1318.51, 1567.98, 2093.0, 2637.02], note_dur=0.28, step_sec=0.036, vol=0.30, wave="sine", slide=1.008, harm2=0.28),
            filtered_noise(0.92, vol=0.48, lp0=0.26, lp1=0.84, decay=0.88, tone_f0=260.0, tone_f1=1140.0, tone_mix=0.52, seed=1035),
            pulse_burst(5, 0.068, lambda i: env_tone(0.12, 540.0 + i * 165.0, 1180.0 + i * 210.0, vol=0.24, wave="sine", curve=0.48, attack=0.004, decay=1.4, seed=1036 + i)),
        ))
        self.sounds["noelle_transform_leviathan"] = self._to_sound(mix_tracks(
            env_tone(0.94, 132.0, 34.0, vol=0.76, wave="saw", curve=0.38, fm_hz=38.0, fm_depth=76.0, harm2=0.36, attack=0.005, decay=0.88, seed=1042),
            filtered_noise(0.96, vol=0.68, lp0=0.82, lp1=0.12, decay=0.90, tone_f0=240.0, tone_f1=44.0, tone_mix=0.58, seed=1043),
            pulse_burst(5, 0.072, lambda i: env_tone(0.13, 1820.0 - i * 155.0, 420.0 + i * 95.0, vol=0.30, wave="saw", fm_hz=150.0, fm_depth=215.0, noise=0.22, seed=1044 + i)),
            offset_track(arpeggio([293.66, 349.23, 440.0, 587.33, 880.0, 1174.66], note_dur=0.26, step_sec=0.042, vol=0.28, wave="triangle", slide=1.01, harm2=0.26), 0.10),
        ))
        self.sounds["noelle_water_lancer"] = self._to_sound(mix_tracks(
            env_tone(0.48, 2850.0, 360.0, vol=0.52, wave="saw", curve=0.36, fm_hz=165.0, fm_depth=210.0, harm2=0.30, noise=0.18, attack=0.002, decay=1.35, seed=1051),
            filtered_noise(0.76, vol=0.68, lp0=0.90, lp1=0.16, decay=0.98, tone_f0=380.0, tone_f1=92.0, tone_mix=0.54, seed=1052),
            offset_track(env_tone(0.56, 220.0, 44.0, vol=0.66, wave="sine", curve=0.38, harm2=0.30, attack=0.003, decay=1.05, seed=1053), 0.04),
            offset_track(arpeggio([1046.5, 1318.51, 1760.0, 2093.0], note_dur=0.16, step_sec=0.024, vol=0.24, wave="sine"), 0.02),
        ))
        self.sounds["noelle_dragon_roar"] = self._to_sound(mix_tracks(
            env_tone(0.96, 260.0, 52.0, vol=0.72, wave="saw", curve=0.44, fm_hz=52.0, fm_depth=118.0, harm2=0.36, noise=0.18, attack=0.012, decay=0.82, seed=1055),
            filtered_noise(1.08, vol=0.72, lp0=0.74, lp1=0.14, decay=0.86, tone_f0=290.0, tone_f1=56.0, tone_mix=0.58, seed=1056),
            offset_track(env_tone(0.62, 680.0, 145.0, vol=0.42, wave="triangle", vib_hz=22.0, vib_depth=54.0, attack=0.01, decay=1.15, seed=1057), 0.08),
        ))
        self.sounds["noelle_tsunami"] = self._to_sound(mix_tracks(
            filtered_noise(1.56, vol=0.78, lp0=0.24, lp1=0.86, decay=0.64, tone_f0=110.0, tone_f1=360.0, tone_mix=0.56, seed=1061),
            env_tone(1.48, 138.0, 38.0, vol=0.68, wave="sine", curve=0.46, harm2=0.34, attack=0.04, decay=0.68, seed=1062),
            offset_track(filtered_noise(1.04, vol=0.62, lp0=0.84, lp1=0.18, decay=0.84, tone_f0=420.0, tone_f1=88.0, tone_mix=0.48, seed=1063), 0.24),
        ))
        self.sounds["noelle_bubble_cast"] = self._to_sound(mix_tracks(
            pulse_burst(7, 0.058, lambda i: env_tone(0.13, 360.0 + i * 115.0, 1080.0 + i * 165.0, vol=0.34, wave="sine", curve=0.44, attack=0.004, decay=1.45, seed=1065 + i)),
            filtered_noise(0.56, vol=0.30, lp0=0.38, lp1=0.82, decay=1.25, tone_f0=480.0, tone_f1=1220.0, tone_mix=0.42, seed=1073),
        ))
        self.sounds["noelle_bubble_pop"] = self._to_sound(mix_tracks(
            pulse_burst(6, 0.036, lambda i: env_tone(0.085, 620.0 + i * 135.0, 1980.0 + i * 180.0, vol=0.42, wave="sine", curve=0.34, attack=0.002, decay=2.0, seed=1075 + i)),
            offset_track(filtered_noise(0.32, vol=0.48, lp0=0.88, lp1=0.22, decay=1.55, tone_f0=780.0, tone_f1=180.0, tone_mix=0.44, seed=1082), 0.02),
            offset_track(arpeggio([1046.5, 1318.51, 1567.98, 2093.0], note_dur=0.14, step_sec=0.022, vol=0.24, wave="sine"), 0.04),
        ))
        self.sounds["noelle_dragon_dance"] = self._to_sound(mix_tracks(
            filtered_noise(1.24, vol=0.68, lp0=0.36, lp1=0.86, decay=0.72, tone_f0=180.0, tone_f1=460.0, tone_mix=0.54, seed=1085),
            env_tone(1.18, 175.0, 72.0, vol=0.60, wave="saw", curve=0.54, fm_hz=44.0, fm_depth=96.0, harm2=0.34, attack=0.02, decay=0.78, seed=1086),
            pulse_burst(5, 0.16, lambda i: env_tone(0.15, 520.0 + (i % 2) * 240.0, 128.0, vol=0.36, wave="triangle", fm_hz=68.0, fm_depth=110.0, seed=1087 + i)),
        ))
        self.sounds["noelle_shadow_strike"] = self._to_sound(mix_tracks(
            env_tone(0.22, 3450.0, 480.0, vol=0.48, wave="saw", curve=0.32, fm_hz=210.0, fm_depth=240.0, harm2=0.28, noise=0.18, attack=0.002, decay=1.85, seed=1093),
            filtered_noise(0.24, vol=0.46, lp0=0.92, lp1=0.20, decay=1.65, tone_f0=520.0, tone_f1=135.0, tone_mix=0.46, seed=1094),
            env_tone(0.18, 1480.0, 2637.02, vol=0.24, wave="sine", attack=0.002, decay=1.9, seed=1095),
        ))
        self.sounds["noelle_leviathan_finale"] = self._to_sound(mix_tracks(
            env_tone(0.92, 210.0, 26.0, vol=0.78, wave="sine", curve=0.34, harm2=0.36, attack=0.003, decay=0.86, seed=1096),
            filtered_noise(1.02, vol=0.76, lp0=0.88, lp1=0.08, decay=0.90, tone_f0=310.0, tone_f1=36.0, tone_mix=0.58, seed=1097),
            offset_track(arpeggio([587.33, 880.0, 1174.66, 1760.0, 2349.32], note_dur=0.24, step_sec=0.028, vol=0.28, wave="sine", harm2=0.24), 0.04),
        ))

    def _ensure_bird_voice(self, bird_key: str) -> str:
        name = f"voice_{bird_key}"
        if self.enabled and name not in self.sounds:
            self.sounds[name] = self._to_sound(synth_bird_voice(bird_key))
        return name

    def _ensure_bird_skill(self, bird_key: str) -> str:
        name = f"skill_{bird_key}"
        if self.enabled and name not in self.sounds:
            self.sounds[name] = self._to_sound(synth_bird_skill(bird_key))
        return name

    def preload_birds(self, bird_keys: Iterable[str]) -> None:
        """Warm the cache for a level's lineup so launching/abilities have 0ms latency."""
        if not self.enabled:
            return
        for key in set(bird_keys):
            self._ensure_bird_voice(key)
            self._ensure_bird_skill(key)

    def ensure_lobby_theme(self) -> pygame.mixer.Sound | None:
        if not self.enabled:
            return None
        if self._lobby_theme is None:
            self._lobby_theme = self._to_sound(synth_lobby_theme())
        return self._lobby_theme

    def start_lobby_music(self, volume: float = 0.58, fade_ms: int = 450) -> bool:
        """Start (or keep playing) the seamless looping lobby theme music."""
        self._lobby_wanted = True
        self._lobby_volume = max(0.0, min(1.0, volume))
        if not self.enabled or self.muted or self._music_channel is None:
            return False
        if self._music_channel.get_busy():
            return True
        theme = self.ensure_lobby_theme()
        if theme is None:
            return False
        try:
            self._music_channel.set_volume(self._lobby_volume)
            self._music_channel.play(theme, loops=-1, fade_ms=fade_ms)
            return True
        except Exception:
            return False

    def stop_lobby_music(self, fade_ms: int = 400) -> None:
        """Smoothly fade out lobby theme when entering active gameplay."""
        self._lobby_wanted = False
        if self._music_channel is not None and self._music_channel.get_busy():
            try:
                self._music_channel.fadeout(fade_ms)
            except Exception:
                pass

    @property
    def is_lobby_music_playing(self) -> bool:
        return bool(self._music_channel is not None and self._music_channel.get_busy())

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        if self._music_channel is not None:
            if self.muted:
                try:
                    self._music_channel.stop()
                except Exception:
                    pass
            elif self._lobby_wanted:
                self.start_lobby_music(volume=self._lobby_volume, fade_ms=300)
        return self.muted

    def play(self, name: str, volume: float = 1.0, cooldown: float = 0.045) -> bool:
        if not self.enabled or self.muted:
            return False
        snd = self.sounds.get(name)
        if snd is None:
            return False
        now = time.monotonic()
        if cooldown > 0.0 and (now - self._last_played.get(name, 0.0)) < cooldown:
            return False
        self._last_played[name] = now
        try:
            snd.set_volume(max(0.0, min(1.0, volume)))
            snd.play()
            return True
        except Exception:
            return False

    def play_slingshot_grab(self) -> bool:
        return self.play("sling_grab", volume=0.72, cooldown=0.10)

    def play_slingshot_stretch(self, pull_ratio: float) -> bool:
        """Play tension-graded rubber-band stretching creak based on slingshot pull_ratio [0, 1]."""
        r = max(0.0, min(1.0, pull_ratio))
        tier = min(4, int(r * 4.99))
        # Shared stretch channel cooldown prevents overlapping muddy creaks while dragging fast
        now = time.monotonic()
        if now - self._last_played.get("_stretch_any", 0.0) < 0.115:
            return False
        self._last_played["_stretch_any"] = now
        return self.play(f"stretch_{tier}", volume=0.68 + 0.24 * r, cooldown=0.0)

    def play_bird_voice(self, bird_key: str, volume: float = 0.92, cooldown: float = 0.08) -> bool:
        """Play this bird's unique signature vocal call."""
        name = self._ensure_bird_voice(bird_key)
        return self.play(name, volume=volume, cooldown=cooldown)

    def play_bird_chirp(self, mass: float) -> None:
        """Legacy fallback wrapper mapping mass to a representative voice."""
        if mass <= 2.3:
            self.play_bird_voice("seraph", volume=0.85)
        elif mass >= 4.5:
            self.play_bird_voice("crimson", volume=0.92)
        else:
            self.play_bird_voice("solaris", volume=0.90)

    def play_ability_for_bird(self, bird_key: str, volume: float = 0.95, cooldown: float = 0.05) -> bool:
        """Play this bird's unique signature skill sound effect."""
        name = self._ensure_bird_skill(bird_key)
        return self.play(name, volume=volume, cooldown=cooldown)

    def play_material_hit(self, material: str, intensity: float = 1.0) -> None:
        vol = max(0.2, min(0.95, intensity))
        if material == "glass":
            self.play("hit_glass", volume=vol, cooldown=0.06)
        elif material in ("wood", "tnt"):
            self.play("hit_wood", volume=vol, cooldown=0.06)
        elif material in ("iron", "titanium", "mythril"):
            self.play("hit_metal", volume=vol, cooldown=0.06)
        else:
            self.play("hit_stone", volume=vol, cooldown=0.06)

    def play_material_break(self, material: str) -> None:
        if material == "glass":
            self.play("break_glass", volume=0.85, cooldown=0.05)
        elif material in ("wood", "tnt"):
            self.play("break_wood", volume=0.88, cooldown=0.05)
        elif material in ("iron", "titanium", "mythril"):
            self.play("break_metal", volume=0.92, cooldown=0.05)
        else:
            self.play("break_stone", volume=0.92, cooldown=0.05)
