"""Procedural signature voices & skill SFX for all 50 Bird classes (100 unique audio recipes)."""

from __future__ import annotations

import math
import random

SAMPLE_RATE = 22050


# ---------------------------------------------------------------------------
# Fast Pure-Python Procedural DSP Primitives (22.05 kHz mono float [-1, 1])
# ---------------------------------------------------------------------------


def mix_tracks(*tracks: list[float], gain: float = 1.0) -> list[float]:
    """Overlay multiple sample lists with soft clipping protection."""
    n = max((len(t) for t in tracks), default=0)
    if n == 0:
        return []
    out = [0.0] * n
    for tr in tracks:
        for i, v in enumerate(tr):
            out[i] += v
    if gain != 1.0:
        for i in range(n):
            v = out[i] * gain
            out[i] = -0.96 if v < -0.96 else (0.96 if v > 0.96 else v)
    else:
        for i in range(n):
            v = out[i]
            if v > 0.96:
                out[i] = 0.96
            elif v < -0.96:
                out[i] = -0.96
    return out


def offset_track(samples: list[float], delay_sec: float) -> list[float]:
    """Shift a sample list forward by delay_sec seconds."""
    pad = max(0, int(SAMPLE_RATE * delay_sec))
    if pad == 0:
        return samples
    return [0.0] * pad + samples


def concat_tracks(tracks: list[list[float]], gap_sec: float = 0.015) -> list[float]:
    """Concatenate sequential sound segments with optional gap."""
    gap = [0.0] * max(0, int(SAMPLE_RATE * gap_sec))
    out: list[float] = []
    for idx, tr in enumerate(tracks):
        if idx > 0 and gap:
            out.extend(gap)
        out.extend(tr)
    return out


def env_tone(
    duration: float,
    f0: float,
    f1: float,
    vol: float = 0.42,
    wave: str = "sine",
    curve: float = 1.0,
    vib_hz: float = 0.0,
    vib_depth: float = 0.0,
    fm_hz: float = 0.0,
    fm_depth: float = 0.0,
    harm2: float = 0.0,
    harm3: float = 0.0,
    noise: float = 0.0,
    attack: float = 0.012,
    decay: float = 1.35,
    seed: int = 1,
) -> list[float]:
    """Expressive pitch-gliding tone with FM, vibrato, harmonics, and breath/grit noise."""
    n = max(1, int(SAMPLE_RATE * duration))
    inv_sr = 1.0 / SAMPLE_RATE
    inv_n = 1.0 / n
    tau = math.tau
    sin = math.sin
    att_n = max(1.0, SAMPLE_RATE * attack)
    phase = 0.0
    fm_phase = 0.0
    rng = random.Random(seed + int(f0 * 13 + f1 * 7)) if noise > 0.0 else None
    out = [0.0] * n

    for i in range(n):
        p = i * inv_n
        pc = p ** curve if curve != 1.0 else p
        freq = f0 + (f1 - f0) * pc
        if vib_hz > 0.0:
            freq += sin(tau * vib_hz * (i * inv_sr)) * vib_depth
        if fm_hz > 0.0:
            fm_phase += tau * fm_hz * inv_sr
            freq += sin(fm_phase) * fm_depth
        if freq < 25.0:
            freq = 25.0
        phase += tau * freq * inv_sr

        if wave == "sine":
            s = sin(phase)
        elif wave == "triangle":
            x = (phase / tau) % 1.0
            s = 4.0 * x - 1.0 if x < 0.5 else 3.0 - 4.0 * x
        elif wave == "square":
            s = 0.72 if sin(phase) >= 0.0 else -0.72
        else:  # saw
            s = 2.0 * ((phase / tau) % 1.0) - 1.0

        if harm2 != 0.0:
            s += sin(phase * 2.0) * harm2
        if harm3 != 0.0:
            s += sin(phase * 3.0) * harm3
        if rng is not None:
            s = s * (1.0 - noise) + rng.uniform(-1.0, 1.0) * noise

        env = (i / att_n if i < att_n else 1.0) * ((1.0 - p) ** decay)
        v = s * env * vol
        out[i] = -0.95 if v < -0.95 else (0.95 if v > 0.95 else v)
    return out


def bell_chirp(
    duration: float,
    f_start: float,
    f_peak: float,
    f_end: float,
    vol: float = 0.42,
    wave: str = "sine",
    vib_hz: float = 0.0,
    vib_depth: float = 0.0,
    fm_hz: float = 0.0,
    fm_depth: float = 0.0,
    harm2: float = 0.18,
    harm3: float = 0.0,
    noise: float = 0.0,
    seed: int = 1,
) -> list[float]:
    """Arch-shaped avian vocal glide (start -> peak -> end) for lifelike bird calls."""
    n = max(1, int(SAMPLE_RATE * duration))
    inv_sr = 1.0 / SAMPLE_RATE
    inv_n = 1.0 / n
    tau = math.tau
    sin = math.sin
    phase = 0.0
    fm_phase = 0.0
    rng = random.Random(seed) if noise > 0.0 else None
    out = [0.0] * n
    att_n = max(1.0, SAMPLE_RATE * 0.014)

    for i in range(n):
        p = i * inv_n
        if p < 0.42:
            q = p / 0.42
            freq = f_start + (f_peak - f_start) * (q * (2.0 - q))
        else:
            q = (p - 0.42) / 0.58
            freq = f_peak + (f_end - f_peak) * (q * q)
        if vib_hz > 0.0:
            freq += sin(tau * vib_hz * (i * inv_sr)) * vib_depth
        if fm_hz > 0.0:
            fm_phase += tau * fm_hz * inv_sr
            freq += sin(fm_phase) * fm_depth
        if freq < 30.0:
            freq = 30.0
        phase += tau * freq * inv_sr

        if wave == "sine":
            s = sin(phase)
        elif wave == "triangle":
            x = (phase / tau) % 1.0
            s = 4.0 * x - 1.0 if x < 0.5 else 3.0 - 4.0 * x
        elif wave == "square":
            s = 0.68 if sin(phase) >= 0.0 else -0.68
        else:
            s = 2.0 * ((phase / tau) % 1.0) - 1.0

        if harm2 != 0.0:
            s += sin(phase * 2.0) * harm2
        if harm3 != 0.0:
            s += sin(phase * 3.0) * harm3
        if rng is not None:
            s = s * (1.0 - noise) + rng.uniform(-1.0, 1.0) * noise

        env = (i / att_n if i < att_n else 1.0) * ((1.0 - p) ** 1.15)
        v = s * env * vol
        out[i] = -0.95 if v < -0.95 else (0.95 if v > 0.95 else v)
    return out


def filtered_noise(
    duration: float,
    vol: float = 0.45,
    lp0: float = 0.25,
    lp1: float = 0.12,
    decay: float = 1.5,
    attack: float = 0.008,
    tone_f0: float = 0.0,
    tone_f1: float = 0.0,
    tone_mix: float = 0.45,
    am_hz: float = 0.0,
    seed: int = 1,
) -> list[float]:
    """Sweeping low-pass noise with optional resonant sub-tone and amplitude modulation."""
    n = max(1, int(SAMPLE_RATE * duration))
    inv_sr = 1.0 / SAMPLE_RATE
    inv_n = 1.0 / n
    att_n = max(1.0, SAMPLE_RATE * attack)
    rng = random.Random(seed)
    lp = 0.0
    phase = 0.0
    tau = math.tau
    sin = math.sin
    out = [0.0] * n

    for i in range(n):
        p = i * inv_n
        alpha = lp0 + (lp1 - lp0) * p
        raw = rng.uniform(-1.0, 1.0)
        lp += alpha * (raw - lp)
        s = lp
        if tone_f0 > 0.0:
            freq = tone_f0 + (tone_f1 - tone_f0) * (p ** 0.75)
            phase += tau * max(22.0, freq) * inv_sr
            s = s * (1.0 - tone_mix) + sin(phase) * tone_mix
        if am_hz > 0.0:
            s *= 0.55 + 0.45 * sin(tau * am_hz * (i * inv_sr))
        env = (i / att_n if i < att_n else 1.0) * ((1.0 - p) ** decay)
        v = s * env * vol
        out[i] = -0.95 if v < -0.95 else (0.95 if v > 0.95 else v)
    return out


def arpeggio(
    freqs: list[float],
    note_dur: float = 0.065,
    step_sec: float = 0.055,
    vol: float = 0.34,
    wave: str = "triangle",
    slide: float = 1.03,
    harm2: float = 0.22,
) -> list[float]:
    """Layered musical arpeggio / shimmering burst."""
    layers: list[list[float]] = []
    for idx, f in enumerate(freqs):
        tr = env_tone(note_dur, f, f * slide, vol=vol, wave=wave, harm2=harm2, attack=0.006, decay=1.45, seed=idx + 3)
        layers.append(offset_track(tr, idx * step_sec))
    return mix_tracks(*layers)


def pulse_burst(
    count: int,
    interval: float,
    make_fn,
) -> list[float]:
    """Schedule a rapid sequence of count procedural sub-events."""
    layers = [offset_track(make_fn(i), i * interval) for i in range(count)]
    return mix_tracks(*layers)


# ---------------------------------------------------------------------------
# 50 UNIQUE SIGNATURE BIRD VOICES (voice_<bird_key>)
# ---------------------------------------------------------------------------


def synth_bird_voice(bird_key: str) -> list[float]:
    """Return a unique, unmistakable signature vocal call for each of the 50 bird classes."""
    k = bird_key

    # LIMITED COLLAB #1: Gojo Satoru — Crystalline Six Eyes resonant shimmer + cool spatial chime!
    if k == "gojo":
        return mix_tracks(
            arpeggio([659.25, 987.77, 1318.51, 1975.53], note_dur=0.18, step_sec=0.042, vol=0.30, wave="sine", slide=1.01, harm2=0.22),
            env_tone(0.38, 220.0, 146.83, vol=0.34, wave="triangle", vib_hz=9.0, vib_depth=14.0, harm2=0.20, attack=0.015, decay=1.25, seed=99001),
        )

    # LIMITED COLLAB #2: Cursed Sukuna — Deep sinister King of Curses baritone roar + cursed blade ring!
    if k == "sukuna":
        return mix_tracks(
            bell_chirp(0.38, 108.0, 162.0, 68.0, vol=0.56, wave="saw", fm_hz=34.0, fm_depth=54.0, harm2=0.32, noise=0.20, seed=99201),
            offset_track(env_tone(0.22, 1680.0, 620.0, vol=0.30, wave="triangle", fm_hz=120.0, fm_depth=85.0, attack=0.003, decay=1.8, seed=99202), 0.08),
        )

    # LIMITED COLLAB #3: Yami Sukihero (Black Clover) — Gruff Black Bulls Captain baritone + razor katana steel ring!
    if k == "yami":
        return mix_tracks(
            bell_chirp(0.36, 94.0, 138.0, 62.0, vol=0.54, wave="saw", fm_hz=26.0, fm_depth=42.0, harm2=0.28, noise=0.16, seed=99401),
            offset_track(env_tone(0.26, 2680.0, 1420.0, vol=0.32, wave="sine", fm_hz=240.0, fm_depth=95.0, harm2=0.24, attack=0.002, decay=1.7, seed=99402), 0.05),
            offset_track(arpeggio([293.66, 349.23, 415.30, 587.33], note_dur=0.12, step_sec=0.036, vol=0.20, wave="triangle", slide=0.99), 0.09),
        )

    # LIMITED COLLAB #4: Yuno Grinberryall (Black Clover) — Soaring Sylph wind-chime + swift royal gale whistle!
    if k == "yuno":
        return mix_tracks(
            arpeggio([587.33, 880.0, 1174.66, 1760.0], note_dur=0.16, step_sec=0.038, vol=0.30, wave="sine", slide=1.01, harm2=0.24),
            filtered_noise(0.32, vol=0.32, lp0=0.45, lp1=0.82, decay=1.45, tone_f0=520.0, tone_f1=1240.0, tone_mix=0.42, seed=99601),
            env_tone(0.30, 740.0, 1108.73, vol=0.22, wave="triangle", vib_hz=12.0, vib_depth=18.0, attack=0.015, decay=1.35, seed=99602),
        )

    # LIMITED COLLAB #5: Asta (Black Clover) — Fierce Anti-Magic shonen war-cry + heavy Demon-Slayer iron ring!
    if k == "asta":
        return mix_tracks(
            bell_chirp(0.36, 172.0, 420.0, 224.0, vol=0.52, wave="saw", fm_hz=44.0, fm_depth=68.0, harm2=0.34, noise=0.18, seed=99801),
            offset_track(env_tone(0.24, 1980.0, 740.0, vol=0.30, wave="triangle", fm_hz=165.0, fm_depth=120.0, attack=0.002, decay=1.65, seed=99802), 0.04),
            offset_track(filtered_noise(0.24, vol=0.32, lp0=0.68, lp1=0.12, decay=1.45, tone_f0=195.0, tone_f1=68.0, tone_mix=0.46, seed=99803), 0.06),
        )

    # LIMITED COLLAB #6: Noelle Silva (Black Clover) — Regal Silva water-harp arpeggio + sparkling aquatic shimmer!
    if k == "noelle":
        return mix_tracks(
            arpeggio([523.25, 659.25, 783.99, 1046.5, 1318.51, 1567.98], note_dur=0.16, step_sec=0.034, vol=0.30, wave="sine", slide=1.012, harm2=0.22),
            filtered_noise(0.36, vol=0.30, lp0=0.38, lp1=0.78, decay=1.35, tone_f0=420.0, tone_f1=1120.0, tone_mix=0.44, seed=99851),
            env_tone(0.34, 659.25, 987.77, vol=0.24, wave="triangle", vib_hz=11.0, vib_depth=20.0, harm2=0.18, attack=0.012, decay=1.30, seed=99852),
        )

    # 1. Solaris (Sun God) — Majestic radiant solar brass-chime fanfare call!
    if k == "solaris":
        return mix_tracks(
            arpeggio([523.25, 659.25, 783.99, 1046.5], note_dur=0.14, step_sec=0.045, vol=0.34, wave="triangle", slide=1.02, harm2=0.28),
            bell_chirp(0.32, 392.0, 784.0, 587.33, vol=0.38, wave="saw", vib_hz=14, vib_depth=24, harm2=0.30, seed=101),
        )

    # 2. Seraph (Seraphim) — Heavenly 3-note angelic seraph choir chime!
    if k == "seraph":
        return mix_tracks(
            arpeggio([880.0, 1108.73, 1318.51, 1760.0], note_dur=0.14, step_sec=0.052, vol=0.32, wave="sine", slide=1.01, harm2=0.22),
            bell_chirp(0.28, 1046.5, 1568.0, 1318.5, vol=0.28, wave="sine", vib_hz=12, vib_depth=22, harm2=0.18, seed=201),
        )

    # 3. Zeus (Thunder God) — Thundering Olympic sky-eagle cry & crackling lightning!
    if k == "zeus":
        return mix_tracks(
            bell_chirp(0.30, 540.0, 1420.0, 620.0, vol=0.44, wave="saw", vib_hz=24, vib_depth=48, harm2=0.26, noise=0.12, seed=301),
            filtered_noise(0.26, vol=0.32, lp0=0.42, lp1=0.12, tone_f0=165, tone_f1=58, tone_mix=0.45, seed=302),
        )

    # 4. Hades (Underworld) — Deep echoing underworld soulfire baritone resonance!
    if k == "hades":
        return mix_tracks(
            bell_chirp(0.36, 115.0, 185.0, 78.0, vol=0.52, wave="saw", fm_hz=28, fm_depth=42, harm2=0.32, noise=0.18, seed=401),
            env_tone(0.34, 420.0, 260.0, vol=0.22, wave="sine", vib_hz=11, vib_depth=35, seed=402),
        )

    # 5. Athena (Wisdom) — Noble crystalline divine owl-chime aria!
    if k == "athena":
        s1 = bell_chirp(0.14, 523.25, 659.25, 587.33, vol=0.38, wave="sine", vib_hz=14, vib_depth=20, harm2=0.24, seed=501)
        s2 = bell_chirp(0.18, 659.25, 1046.5, 880.0, vol=0.40, wave="triangle", vib_hz=16, vib_depth=28, harm2=0.22, seed=502)
        return concat_tracks([s1, s2], gap_sec=0.012)

    # 6. Chronos (Time God) — Mystical ticking celestial clockwork temporal chime!
    if k == "chronos":
        ticks = pulse_burst(3, 0.068, lambda i: env_tone(0.05, 1480.0 + (i % 2) * 320.0, 1120.0, vol=0.26, wave="triangle", attack=0.002, decay=2.4, seed=601 + i))
        chime = bell_chirp(0.28, 440.0, 660.0, 880.0, vol=0.36, wave="sine", fm_hz=48, fm_depth=35, harm2=0.24, seed=610)
        return mix_tracks(ticks, chime)

    # 7. Orange (Inflator) — Tiny high-energy squeaky squeal ("eeek-YEEP!")
    if k == "orange":
        s1 = env_tone(0.08, 920, 1520, vol=0.38, wave="sine", vib_hz=34, vib_depth=60, seed=701)
        s2 = bell_chirp(0.15, 1180, 1860, 960, vol=0.40, wave="triangle", vib_hz=24, vib_depth=75, seed=702)
        return concat_tracks([s1, s2], gap_sec=0.012)

    # 8. Silver (Slammer) — Sharp soaring falcon cry ("KREEE-YAAH!")
    if k == "silver":
        return mix_tracks(
            bell_chirp(0.30, 1480, 1740, 760, vol=0.42, wave="saw", vib_hz=30, vib_depth=45, harm2=0.25, noise=0.10, seed=801),
            env_tone(0.24, 980, 520, vol=0.24, wave="sine", decay=1.4, seed=802),
        )

    # 9. Pink (Bubbler) — Bubbly cheerful melodic giggle ("tee-hee-bloop!")
    if k == "pink":
        return concat_tracks([
            env_tone(0.075, 780, 1180, vol=0.36, wave="sine", harm2=0.18, seed=901),
            env_tone(0.075, 920, 1340, vol=0.36, wave="sine", harm2=0.18, seed=902),
            env_tone(0.11, 480, 1220, vol=0.40, wave="sine", curve=0.55, seed=903),
        ], gap_sec=0.012)

    # 10. Crimson (Titan) — Colossal booming monstrous bass roar ("BRRROOOAAAR!")
    if k == "crimson":
        return mix_tracks(
            bell_chirp(0.38, 105, 148, 66, vol=0.56, wave="saw", fm_hz=24, fm_depth=32, harm2=0.35, noise=0.22, seed=1001),
            env_tone(0.38, 64, 42, vol=0.38, wave="triangle", decay=1.0, seed=1002),
        )

    # 11. Cyan (Cryo) — Crystalline frosty chime-chirp
    if k == "cyan":
        return mix_tracks(
            bell_chirp(0.24, 1120, 1680, 1320, vol=0.36, wave="sine", harm2=0.35, harm3=0.22, seed=1101),
            arpeggio([1760, 2349, 2793], note_dur=0.08, step_sec=0.04, vol=0.22, wave="sine"),
        )

    # 12. Violet (Vortex) — Eerie cosmic reverse-glide alien warble
    if k == "violet":
        return mix_tracks(
            env_tone(0.30, 260, 920, vol=0.40, wave="sine", curve=2.1, fm_hz=44, fm_depth=110, harm2=0.25, seed=1201),
            env_tone(0.28, 720, 210, vol=0.24, wave="triangle", vib_hz=16, vib_depth=45, seed=1202),
        )

    # 13. Gold (Laser) — Sleek sci-fi cyber-avian synth trill
    if k == "gold":
        return mix_tracks(
            env_tone(0.22, 680, 1840, vol=0.38, wave="saw", curve=0.8, fm_hz=90, fm_depth=130, seed=1301),
            arpeggio([880, 1320, 1760], note_dur=0.06, step_sec=0.04, vol=0.24, wave="sine"),
        )

    # 14. Teal (Volt) — Crackling jittery high-voltage buzz-chirp
    if k == "teal":
        return mix_tracks(
            bell_chirp(0.24, 580, 1240, 760, vol=0.40, wave="square", fm_hz=115, fm_depth=220, noise=0.14, seed=1401),
            filtered_noise(0.18, vol=0.20, lp0=0.72, lp1=0.35, am_hz=62, seed=1402),
        )

    # 15. Brown (Driller) — Gruff hardhat miner grumble-bark
    if k == "brown":
        s1 = env_tone(0.11, 210, 290, vol=0.45, wave="saw", fm_hz=48, fm_depth=35, noise=0.18, seed=1501)
        s2 = env_tone(0.16, 260, 165, vol=0.46, wave="saw", fm_hz=36, fm_depth=32, noise=0.20, seed=1502)
        return concat_tracks([s1, s2], gap_sec=0.015)

    # 16. Magenta (Ricochet) — Zany bouncy arcade pinball boing-chirp
    if k == "magenta":
        return concat_tracks([
            env_tone(0.13, 290, 1080, vol=0.42, wave="sine", curve=0.55, vib_hz=36, vib_depth=95, seed=1601),
            env_tone(0.13, 460, 1460, vol=0.38, wave="triangle", curve=0.6, vib_hz=42, vib_depth=85, seed=1602),
        ], gap_sec=0.01)

    # 17. Lime (Acid) — Bubbling squelchy toxic hiss-cackle
    if k == "lime":
        return mix_tracks(
            bell_chirp(0.24, 340, 740, 280, vol=0.40, wave="saw", fm_hz=58, fm_depth=140, noise=0.16, seed=1701),
            filtered_noise(0.24, vol=0.24, lp0=0.65, lp1=0.42, am_hz=26, seed=1702),
        )

    # 18. Obsidian (Meteor) — Volcanic roaring fiery ember-screech
    if k == "obsidian":
        return mix_tracks(
            bell_chirp(0.32, 240, 420, 145, vol=0.48, wave="saw", fm_hz=42, fm_depth=68, noise=0.24, seed=1801),
            filtered_noise(0.30, vol=0.30, lp0=0.36, lp1=0.14, tone_f0=120, tone_f1=65, seed=1802),
        )

    # 19. Azure (Tsunami) — Splashy dolphin/seabird ocean trill
    if k == "azure":
        return mix_tracks(
            bell_chirp(0.26, 620, 1380, 720, vol=0.40, wave="sine", vib_hz=26, vib_depth=85, harm2=0.18, seed=1901),
            filtered_noise(0.24, vol=0.22, lp0=0.42, lp1=0.16, decay=1.4, seed=1902),
        )

    # 20. Amber (Cluster) — Mischievous raspy bomber snicker-chirp ("heh-heh-HA!")
    if k == "amber":
        return concat_tracks([
            env_tone(0.065, 380, 560, vol=0.38, wave="saw", noise=0.12, seed=2001),
            env_tone(0.065, 440, 650, vol=0.40, wave="saw", noise=0.12, seed=2002),
            bell_chirp(0.13, 520, 860, 420, vol=0.44, wave="saw", noise=0.14, seed=2003),
        ], gap_sec=0.015)

    # 21. Jade (Ninja) — Sharp disciplined martial-arts kiai chirp ("HYAH!")
    if k == "jade":
        return mix_tracks(
            env_tone(0.16, 480, 1140, vol=0.45, wave="triangle", curve=0.5, harm2=0.30, noise=0.16, attack=0.004, decay=1.9, seed=2101),
            filtered_noise(0.11, vol=0.24, lp0=0.68, lp1=0.25, decay=2.4, seed=2102),
        )

    # 22. Cobalt (Magnet) — Resonant metallic electromagnetic hum-chirp
    if k == "cobalt":
        return mix_tracks(
            env_tone(0.28, 220, 560, vol=0.42, wave="triangle", fm_hz=55, fm_depth=75, harm2=0.32, harm3=0.18, seed=2201),
            env_tone(0.26, 442, 885, vol=0.22, wave="sine", vib_hz=22, vib_depth=18, seed=2202),
        )

    # 23. Scarlet (Phoenix) — Majestic soaring flaming phoenix aria
    if k == "scarlet":
        return mix_tracks(
            bell_chirp(0.34, 660, 1420, 980, vol=0.44, wave="triangle", vib_hz=18, vib_depth=52, harm2=0.32, harm3=0.16, seed=2301),
            filtered_noise(0.28, vol=0.22, lp0=0.38, lp1=0.18, decay=1.5, seed=2302),
        )

    # 24. Ivory (Ghost) — Spooky floating spectral wail ("wooOOoo...")
    if k == "ivory":
        return mix_tracks(
            bell_chirp(0.36, 440, 740, 380, vol=0.40, wave="sine", vib_hz=11, vib_depth=55, harm2=0.12, seed=2401),
            env_tone(0.36, 880, 620, vol=0.16, wave="sine", vib_hz=9, vib_depth=35, seed=2402),
        )

    # 25. Indigo (Warp) — Glitchy dual-step sci-fi phase-chirp
    if k == "indigo":
        return concat_tracks([
            env_tone(0.08, 420, 1180, vol=0.38, wave="square", fm_hz=80, fm_depth=90, seed=2501),
            env_tone(0.14, 1380, 520, vol=0.40, wave="sine", fm_hz=64, fm_depth=120, seed=2502),
        ], gap_sec=0.018)

    # 26. Coral (Harpoon) — Boisterous pirate parrot squawk ("SQUAWK-arrr!")
    if k == "coral":
        s1 = bell_chirp(0.14, 520, 960, 440, vol=0.46, wave="saw", fm_hz=72, fm_depth=85, noise=0.18, seed=2601)
        s2 = env_tone(0.14, 310, 210, vol=0.40, wave="saw", fm_hz=38, fm_depth=42, noise=0.22, seed=2602)
        return concat_tracks([s1, s2], gap_sec=0.015)

    # 27. Olive (Mortar) — Crisp 2-note military bugle whistle chirp
    if k == "olive":
        return concat_tracks([
            env_tone(0.09, 523.25, 528.0, vol=0.40, wave="triangle", harm2=0.28, seed=2701),
            env_tone(0.16, 783.99, 792.0, vol=0.42, wave="triangle", vib_hz=12, vib_depth=14, harm2=0.28, seed=2702),
        ], gap_sec=0.018)

    # 28. Turquoise (Cyclone) — Breezy whistling wind-flute bird call
    if k == "turquoise":
        return mix_tracks(
            bell_chirp(0.30, 680, 1320, 840, vol=0.38, wave="sine", vib_hz=20, vib_depth=68, noise=0.16, seed=2801),
            filtered_noise(0.30, vol=0.26, lp0=0.22, lp1=0.52, am_hz=14, seed=2802),
        )

    # 29. Maroon (Ram) — Deep snorting war-bull horn-grunt
    if k == "maroon":
        return mix_tracks(
            env_tone(0.28, 155, 118, vol=0.50, wave="saw", fm_hz=28, fm_depth=35, harm2=0.34, noise=0.18, seed=2901),
            env_tone(0.24, 232, 178, vol=0.28, wave="triangle", decay=1.3, seed=2902),
        )

    # 30. Mint (Prism) — Sparkling 3-harmonic rainbow crystal chime-chirp
    if k == "mint":
        return arpeggio([784.0, 987.77, 1318.5, 1567.98], note_dur=0.10, step_sec=0.036, vol=0.32, wave="sine", harm2=0.25)

    # 31. Ochre (Quake) — Ancient mystical desert falcon horn-cry
    if k == "ochre":
        return concat_tracks([
            bell_chirp(0.14, 330, 495, 440, vol=0.42, wave="triangle", vib_hz=16, vib_depth=22, harm2=0.28, seed=3101),
            bell_chirp(0.18, 466, 392, 294, vol=0.44, wave="saw", vib_hz=12, vib_depth=18, noise=0.10, seed=3102),
        ], gap_sec=0.012)

    # 32. Plum (AntiGrav) — Dreamy floating upward space-sigh chirp
    if k == "plum":
        return mix_tracks(
            env_tone(0.32, 340, 1020, vol=0.38, wave="sine", curve=0.72, vib_hz=10, vib_depth=28, harm2=0.18, seed=3201),
            env_tone(0.32, 510, 1530, vol=0.18, wave="sine", curve=0.72, seed=3202),
        )

    # 33. Steel (Anvil) — Clanging heavy foundry iron bellow-chirp
    if k == "steel":
        return mix_tracks(
            env_tone(0.26, 210, 165, vol=0.48, wave="saw", fm_hz=145, fm_depth=95, harm2=0.35, seed=3301),
            env_tone(0.22, 690, 620, vol=0.26, wave="triangle", decay=2.0, seed=3302),
        )

    # 34. Ruby (Shatter) — Bright piercing diamond ping-screech
    if k == "ruby":
        return mix_tracks(
            bell_chirp(0.22, 1320, 2180, 1540, vol=0.36, wave="triangle", harm2=0.35, harm3=0.24, seed=3401),
            env_tone(0.18, 2640, 2480, vol=0.18, wave="sine", decay=2.1, seed=3402),
        )

    # 35. Sapphire (Frostbeam) — Sleek cryo-visor focused hawk call
    if k == "sapphire":
        return mix_tracks(
            env_tone(0.26, 1280, 640, vol=0.40, wave="saw", curve=1.2, fm_hz=85, fm_depth=65, harm2=0.22, seed=3501),
            env_tone(0.22, 1920, 1280, vol=0.20, wave="sine", seed=3502),
        )

    # 36. Emerald (Vine) — Vibrant jungle songbird exotic double-trill
    if k == "emerald":
        return concat_tracks([
            bell_chirp(0.11, 640, 1260, 820, vol=0.40, wave="sine", vib_hz=32, vib_depth=65, seed=3601),
            bell_chirp(0.15, 780, 1540, 960, vol=0.42, wave="triangle", vib_hz=28, vib_depth=55, seed=3602),
        ], gap_sec=0.015)

    # 37. Topaz (EMP) — Pulsing high-tech radar-chirp
    if k == "topaz":
        return pulse_burst(3, 0.068, lambda i: env_tone(0.065, 760 + i * 240, 1280 + i * 180, vol=0.38, wave="square", fm_hz=96, fm_depth=110, seed=3701 + i))

    # 38. Bronze (Cannon) — Booming gruff pirate captain bark ("BOOM-HA!")
    if k == "bronze":
        return concat_tracks([
            env_tone(0.11, 165, 110, vol=0.50, wave="saw", noise=0.22, seed=3801),
            bell_chirp(0.16, 260, 440, 210, vol=0.46, wave="saw", fm_hz=40, fm_depth=35, noise=0.16, seed=3802),
        ], gap_sec=0.015)

    # 39. Pearl (Swarm) — Shimmering twin harmonic chorus peeps
    if k == "pearl":
        return mix_tracks(
            bell_chirp(0.22, 980, 1560, 1240, vol=0.32, wave="sine", vib_hz=22, vib_depth=45, seed=3901),
            offset_track(bell_chirp(0.20, 1220, 1880, 1480, vol=0.28, wave="sine", vib_hz=26, vib_depth=45, seed=3902), 0.035),
        )

    # 40. Charcoal (Napalm) — Crackling smokey fire-bird cackle
    if k == "charcoal":
        return mix_tracks(
            bell_chirp(0.26, 280, 520, 210, vol=0.44, wave="saw", fm_hz=54, fm_depth=75, noise=0.26, seed=4001),
            filtered_noise(0.25, vol=0.26, lp0=0.48, lp1=0.20, am_hz=32, seed=4002),
        )

    # 41. Lavender (Psychic) — Hypnotic floating dual-theremin mind-chirp
    if k == "lavender":
        return mix_tracks(
            bell_chirp(0.32, 520, 880, 640, vol=0.34, wave="sine", vib_hz=13, vib_depth=42, seed=4101),
            bell_chirp(0.32, 526, 892, 648, vol=0.28, wave="sine", vib_hz=13, vib_depth=42, seed=4102),
        )

    # 42. Saffron (Sonic) — Bright piercing trumpet-songbird ring
    if k == "saffron":
        return mix_tracks(
            bell_chirp(0.26, 880, 1560, 1180, vol=0.42, wave="saw", vib_hz=24, vib_depth=36, harm2=0.30, seed=4201),
            env_tone(0.24, 1760, 1760, vol=0.18, wave="sine", decay=1.8, seed=4202),
        )

    # 43. Rose (Charm) — Sweet enchanting kiss-melody ("tweet-twee-loo!")
    if k == "rose":
        return arpeggio([880.0, 1108.73, 1318.51, 1760.0], note_dur=0.095, step_sec=0.05, vol=0.34, wave="sine", slide=1.06, harm2=0.15)

    # 44. Slate (Wrecking) — Heavy industrial iron chain-growl
    if k == "slate":
        return mix_tracks(
            env_tone(0.30, 145, 92, vol=0.52, wave="saw", fm_hz=38, fm_depth=48, noise=0.20, seed=4401),
            env_tone(0.18, 480, 390, vol=0.22, wave="triangle", fm_hz=120, fm_depth=80, decay=2.0, seed=4402),
        )

    # 45. Copper (Sawblade) — Revving mechanical cicada-whir chirp
    if k == "copper":
        return env_tone(0.28, 320, 980, vol=0.44, wave="saw", curve=0.75, fm_hz=74, fm_depth=125, noise=0.14, seed=4501)

    # 46. Neon (Plasma) — Cyberpunk futuristic FM neon chirp
    if k == "neon":
        return mix_tracks(
            env_tone(0.24, 480, 1620, vol=0.40, wave="saw", curve=0.65, fm_hz=128, fm_depth=190, seed=4601),
            env_tone(0.22, 240, 810, vol=0.24, wave="sine", curve=0.65, seed=4602),
        )

    # 47. Frost (Blizzard) — Crisp wintry arctic owl hoot-trill
    if k == "frost":
        s1 = bell_chirp(0.14, 580, 740, 520, vol=0.38, wave="sine", vib_hz=16, vib_depth=24, noise=0.12, seed=4701)
        s2 = bell_chirp(0.18, 660, 980, 620, vol=0.38, wave="sine", vib_hz=20, vib_depth=30, noise=0.14, seed=4702)
        return concat_tracks([s1, s2], gap_sec=0.015)

    # 48. Magma (Eruption) — Deep rumbling bubbling lava-monster roar
    if k == "magma":
        return mix_tracks(
            bell_chirp(0.34, 118, 195, 84, vol=0.54, wave="saw", fm_hz=26, fm_depth=44, noise=0.24, seed=4801),
            filtered_noise(0.32, vol=0.28, lp0=0.24, lp1=0.10, am_hz=18, seed=4802),
        )

    # 49. Shadow (Reaper) — Chilling dark metallic raven caw-whisper
    if k == "shadow":
        return mix_tracks(
            bell_chirp(0.30, 390, 540, 210, vol=0.46, wave="saw", fm_hz=68, fm_depth=95, noise=0.25, seed=4901),
            env_tone(0.28, 195, 110, vol=0.28, wave="triangle", decay=1.2, seed=4902),
        )

    # 50. Aether (Nova) — Ethereal majestic celestial choir-bird call
    if k == "aether":
        return mix_tracks(
            arpeggio([523.25, 659.25, 783.99, 1046.5, 1567.98], note_dur=0.16, step_sec=0.042, vol=0.30, wave="sine", slide=1.01, harm2=0.22),
            bell_chirp(0.34, 784, 1568, 1046.5, vol=0.32, wave="triangle", vib_hz=14, vib_depth=30, seed=5001),
        )

    # Fallback (should never be hit for the 50 known classes)
    return bell_chirp(0.24, 440, 860, 520, vol=0.40, wave="triangle", seed=999)


# ---------------------------------------------------------------------------
# 50 UNIQUE SIGNATURE SKILL SFX (skill_<bird_key>)
# ---------------------------------------------------------------------------


def synth_bird_skill(bird_key: str) -> list[float]:
    """Return a unique, unmistakable ability sound effect tailored to each bird's exact skill."""
    k = bird_key

    # LIMITED COLLAB #1: Gojo Satoru — DOMAIN EXPANSION deep reality-warp bass drop + Six Eyes chime!
    if k == "gojo":
        return mix_tracks(
            env_tone(0.68, 195.0, 36.0, vol=0.66, wave="sine", curve=0.38, harm2=0.24, attack=0.008, decay=1.05, seed=99101),
            env_tone(0.54, 1318.5, 659.25, vol=0.26, wave="sine", vib_hz=12.0, vib_depth=24.0, harm2=0.28, attack=0.02, decay=1.3, seed=99102),
            offset_track(arpeggio([783.99, 1174.66, 1567.98, 2349.32], note_dur=0.20, step_sec=0.032, vol=0.24, wave="sine", slide=1.005), 0.06),
            filtered_noise(0.55, vol=0.40, lp0=0.42, lp1=0.06, decay=1.2, tone_f0=140.0, tone_f1=38.0, tone_mix=0.48, seed=99103),
        )

    # LIMITED COLLAB #2: Cursed Sukuna — Ominous dark shrine bell toll + King of Curses bass tremor!
    if k == "sukuna":
        return mix_tracks(
            env_tone(0.76, 150.0, 34.0, vol=0.68, wave="saw", curve=0.42, fm_hz=28.0, fm_depth=46.0, harm2=0.30, attack=0.006, decay=1.05, seed=99301),
            env_tone(0.66, 293.66, 286.0, vol=0.36, wave="triangle", fm_hz=185.0, fm_depth=72.0, harm2=0.24, harm3=0.18, attack=0.004, decay=1.35, seed=99302),
            filtered_noise(0.58, vol=0.44, lp0=0.30, lp1=0.06, decay=1.15, tone_f0=115.0, tone_f1=34.0, tone_mix=0.52, seed=99303),
        )

    # LIMITED COLLAB #3: Yami Sukihero — DARK MAGIC Grimoire surge + obsidian katana steel unsheathe + void rumble!
    if k == "yami":
        return mix_tracks(
            env_tone(0.72, 142.0, 32.0, vol=0.66, wave="sine", curve=0.40, harm2=0.30, attack=0.006, decay=1.05, seed=99501),
            env_tone(0.46, 2860.0, 1340.0, vol=0.32, wave="triangle", fm_hz=210.0, fm_depth=110.0, harm2=0.24, attack=0.003, decay=1.45, seed=99502),
            offset_track(arpeggio([293.66, 349.23, 415.30, 587.33], note_dur=0.20, step_sec=0.038, vol=0.26, wave="saw", slide=0.995, harm2=0.20), 0.05),
            filtered_noise(0.56, vol=0.42, lp0=0.36, lp1=0.07, decay=1.15, tone_f0=130.0, tone_f1=36.0, tone_mix=0.50, seed=99503),
        )

    # LIMITED COLLAB #4: Yuno Grinberryall — Emerald Wind Magic Grimoire surge + rushing Sylph gale chord!
    if k == "yuno":
        return mix_tracks(
            arpeggio([440.0, 659.25, 880.0, 1108.73, 1318.51, 1760.0], note_dur=0.22, step_sec=0.030, vol=0.28, wave="sine", slide=1.01, harm2=0.24),
            filtered_noise(0.58, vol=0.48, lp0=0.32, lp1=0.84, decay=1.10, tone_f0=240.0, tone_f1=960.0, tone_mix=0.46, seed=99701),
            env_tone(0.54, 220.0, 440.0, vol=0.34, wave="triangle", curve=0.62, vib_hz=15.0, vib_depth=26.0, attack=0.02, decay=1.15, seed=99702),
        )

    # LIMITED COLLAB #5: Asta — Anti-Magic 5-Leaf Grimoire eruption + crackling black-crimson thunder surge!
    if k == "asta":
        return mix_tracks(
            env_tone(0.68, 165.0, 36.0, vol=0.68, wave="saw", curve=0.40, fm_hz=48.0, fm_depth=82.0, harm2=0.34, attack=0.004, decay=1.05, seed=99901),
            filtered_noise(0.62, vol=0.58, lp0=0.78, lp1=0.08, decay=1.15, tone_f0=210.0, tone_f1=42.0, tone_mix=0.52, seed=99902),
            pulse_burst(4, 0.055, lambda i: env_tone(0.11, 1740.0 - i * 190.0, 320.0 + i * 70.0, vol=0.34, wave="saw", fm_hz=145.0, fm_depth=220.0, noise=0.24, seed=99910 + i)),
        )

    # LIMITED COLLAB #6: Noelle Silva — Royal Water Grimoire tidal surge + shimmering crystalline water chord!
    if k == "noelle":
        return mix_tracks(
            filtered_noise(0.66, vol=0.54, lp0=0.28, lp1=0.86, decay=1.05, tone_f0=220.0, tone_f1=940.0, tone_mix=0.50, seed=99951),
            arpeggio([523.25, 659.25, 783.99, 1046.5, 1318.51, 1567.98, 2093.0], note_dur=0.22, step_sec=0.028, vol=0.28, wave="sine", slide=1.01, harm2=0.24),
            env_tone(0.58, 240.0, 740.0, vol=0.38, wave="triangle", curve=0.58, vib_hz=13.0, vib_depth=28.0, attack=0.015, decay=1.10, seed=99952),
        )

    # 1. Solaris — Solar Cataclysm (blazing golden sun-flare burst + roaring supernova + celestial brass!)
    if k == "solaris":
        return mix_tracks(
            env_tone(0.56, 320, 42, vol=0.64, wave="sine", curve=0.45, harm2=0.30, attack=0.004, decay=1.25, seed=6101),
            arpeggio([523.25, 659.25, 783.99, 1046.5, 1318.5, 1567.98], note_dur=0.22, step_sec=0.028, vol=0.32, wave="triangle"),
            filtered_noise(0.56, vol=0.54, lp0=0.46, lp1=0.07, decay=1.25, tone_f0=165, tone_f1=36, tone_mix=0.50, seed=6102),
        )

    # 2. Seraph — Heavenly Judgement (5-avatar angelic choir burst + 4 thunderous Sky Pillars of Light!)
    if k == "seraph":
        return mix_tracks(
            arpeggio([587.33, 880.0, 1174.66, 1479.98, 1760.0, 2349.32], note_dur=0.24, step_sec=0.03, vol=0.30, wave="sine", harm2=0.26),
            offset_track(filtered_noise(0.46, vol=0.48, lp0=0.52, lp1=0.12, decay=1.3, tone_f0=220, tone_f1=58, tone_mix=0.48, seed=6205), 0.06),
            pulse_burst(4, 0.055, lambda i: env_tone(0.14, 980 + i * 240, 1960 + i * 220, vol=0.26, wave="triangle", decay=1.5, seed=6210 + i)),
        )

    # 3. Zeus — Olympic Storm (deafening thunderclap + 10-arc cracking chain lightning + supersonic surge!)
    if k == "zeus":
        return mix_tracks(
            filtered_noise(0.62, vol=0.66, lp0=0.78, lp1=0.08, decay=1.15, tone_f0=175, tone_f1=32, tone_mix=0.55, seed=6302),
            pulse_burst(5, 0.048, lambda i: env_tone(0.11, 1860 - i * 210, 340 + i * 90, vol=0.38, wave="saw", fm_hz=155, fm_depth=260, noise=0.28, seed=6310 + i)),
            env_tone(0.42, 280, 1620, vol=0.36, wave="saw", curve=0.5, decay=1.3, seed=6301),
        )

    # 4. Hades — Stygian Abyss (haunting deep abyss implosion pull -> colossal underworld soulfire nova!)
    if k == "hades":
        return mix_tracks(
            env_tone(0.42, 95, 520, vol=0.46, wave="saw", curve=1.8, fm_hz=44, fm_depth=110, attack=0.02, decay=0.9, seed=6402),
            offset_track(filtered_noise(0.54, vol=0.66, lp0=0.26, lp1=0.06, decay=1.15, tone_f0=145, tone_f1=28, tone_mix=0.60, seed=6401), 0.20),
            env_tone(0.44, 680, 120, vol=0.32, wave="sine", vib_hz=18, vib_depth=55, seed=6403),
        )

    # 5. Athena — Aegis Strike (radiant Olympian trumpet chord + 6 whistling golden Aegis spears!)
    if k == "athena":
        return mix_tracks(
            arpeggio([523.25, 783.99, 1046.5, 1318.5, 1567.98], note_dur=0.22, step_sec=0.032, vol=0.32, wave="triangle", harm2=0.28),
            pulse_burst(6, 0.036, lambda i: env_tone(0.11, 1780 + i * 110, 620 + i * 70, vol=0.28, wave="saw", noise=0.16, attack=0.002, decay=1.9, seed=6510 + i)),
            offset_track(env_tone(0.32, 260, 1380, vol=0.36, wave="triangle", curve=0.55, seed=6502), 0.06),
        )

    # 6. Chronos — Chrono Collapse (colossal echoing celestial clock chimes + reverse-time gravitational boom!)
    if k == "chronos":
        return mix_tracks(
            filtered_noise(0.60, vol=0.52, lp0=0.14, lp1=0.56, decay=1.0, am_hz=15.0, tone_f0=190, tone_f1=540, tone_mix=0.46, seed=6601),
            arpeggio([1760.0, 1567.98, 1318.5, 1046.5, 880.0, 1318.5, 1760.0], note_dur=0.15, step_sec=0.048, vol=0.30, wave="triangle", slide=0.97),
            env_tone(0.46, 260, 48, vol=0.48, wave="sine", curve=0.5, attack=0.005, decay=1.35, seed=6602),
        )

    # 7. Orange — Mega Inflate (rapid balloon stretch-swell -> huge rubbery BWOMP!)
    if k == "orange":
        return mix_tracks(
            env_tone(0.32, 145, 760, vol=0.50, wave="sine", curve=0.72, noise=0.14, attack=0.01, decay=1.1, seed=6701),
            offset_track(env_tone(0.22, 160, 58, vol=0.54, wave="triangle", attack=0.004, decay=1.8, seed=6702), 0.14),
        )

    # 8. Silver — Loop & Slam (tight looping whip -> vertical whistling plummet!)
    if k == "silver":
        loop = env_tone(0.18, 420, 1180, vol=0.38, wave="triangle", vib_hz=26, vib_depth=90, seed=6801)
        dive = mix_tracks(
            env_tone(0.26, 1340, 220, vol=0.48, wave="saw", curve=0.75, noise=0.16, seed=6802),
            filtered_noise(0.24, vol=0.34, lp0=0.52, lp1=0.18, seed=6803),
        )
        return concat_tracks([loop, dive], gap_sec=0.0)

    # 9. Pink — Bubble Lift (magical cascading soapy bloop-bloop-bloop!)
    if k == "pink":
        return pulse_burst(5, 0.055, lambda i: env_tone(0.11, 340 + i * 110, 960 + i * 165, vol=0.36, wave="sine", curve=0.45, attack=0.004, decay=1.5, seed=6901 + i))

    # 10. Crimson — Seismic Quake (tectonic sub-bass earth-splitting rumble!)
    if k == "crimson":
        return mix_tracks(
            filtered_noise(0.56, vol=0.62, lp0=0.14, lp1=0.06, decay=1.1, tone_f0=96, tone_f1=30, tone_mix=0.58, am_hz=16, seed=7001),
            env_tone(0.42, 130, 38, vol=0.44, wave="saw", fm_hz=22, fm_depth=24, decay=1.3, seed=7002),
        )

    # 11. Cyan — Flash Freeze (icy wind sweep + crystalline glass-glaze crackle!)
    if k == "cyan":
        return mix_tracks(
            filtered_noise(0.36, vol=0.36, lp0=0.76, lp1=0.24, decay=1.5, seed=7101),
            arpeggio([1760, 2217, 2637, 3136, 3520], note_dur=0.10, step_sec=0.032, vol=0.26, wave="sine", slide=0.98),
        )

    # 12. Violet — Gravity Vortex (deep swirling black-hole implosion pull -> warp snap!)
    if k == "violet":
        return mix_tracks(
            env_tone(0.46, 110, 560, vol=0.44, wave="sine", curve=2.0, fm_hz=36, fm_depth=95, attack=0.04, decay=0.85, seed=7201),
            filtered_noise(0.44, vol=0.34, lp0=0.12, lp1=0.48, am_hz=15, seed=7202),
            offset_track(env_tone(0.16, 480, 72, vol=0.48, wave="triangle", attack=0.004, decay=1.8, seed=7203), 0.34),
        )

    # 13. Gold — Solar Beam (piercing high-energy harmonic laser discharge!)
    if k == "gold":
        return mix_tracks(
            env_tone(0.38, 1920, 420, vol=0.46, wave="saw", curve=0.5, fm_hz=110, fm_depth=160, harm2=0.32, seed=7301),
            env_tone(0.34, 960, 880, vol=0.30, wave="sine", vib_hz=48, vib_depth=35, decay=1.2, seed=7302),
        )

    # 14. Teal — Chain Lightning (cracking thunderbolt + 4 arcing high-voltage zaps!)
    if k == "teal":
        return mix_tracks(
            pulse_burst(4, 0.055, lambda i: env_tone(0.095, 1680 - i * 190, 320 + i * 80, vol=0.40, wave="saw", fm_hz=145, fm_depth=260, noise=0.28, seed=7401 + i)),
            filtered_noise(0.28, vol=0.34, lp0=0.82, lp1=0.18, decay=1.8, seed=7410),
        )

    # 15. Brown — Bore Drill (roaring rotary drill rev + rhythmic stone jackhammer!)
    if k == "brown":
        return mix_tracks(
            env_tone(0.48, 165, 340, vol=0.44, wave="saw", fm_hz=34, fm_depth=85, noise=0.28, decay=0.95, seed=7501),
            filtered_noise(0.48, vol=0.38, lp0=0.42, lp1=0.28, am_hz=28, seed=7502),
        )

    # 16. Magenta — Hyper Ricochet (neon pinball bumper boing-zing-ding cascade!)
    if k == "magenta":
        return pulse_burst(4, 0.062, lambda i: env_tone(0.11, 360 + i * 210, 1420 + i * 180, vol=0.38, wave="triangle", curve=0.45, vib_hz=45, vib_depth=90, seed=7601 + i))

    # 17. Lime — Acid Rain (5 wet corrosive gloop shots + sizzling acid hiss!)
    if k == "lime":
        return mix_tracks(
            pulse_burst(5, 0.042, lambda i: env_tone(0.09, 240 + i * 55, 680 - i * 40, vol=0.34, wave="sine", fm_hz=48, fm_depth=110, seed=7701 + i)),
            filtered_noise(0.38, vol=0.34, lp0=0.74, lp1=0.48, decay=1.4, seed=7710),
        )

    # 18. Obsidian — Meteor Strike (blazing atmospheric comet dive roar + lava crackle!)
    if k == "obsidian":
        return mix_tracks(
            filtered_noise(0.46, vol=0.54, lp0=0.56, lp1=0.14, tone_f0=540, tone_f1=95, tone_mix=0.48, seed=7801),
            env_tone(0.38, 720, 140, vol=0.42, wave="saw", noise=0.22, decay=1.3, seed=7802),
        )

    # 19. Azure — Tidal Surge (roaring crashing ocean surf wave sweep!)
    if k == "azure":
        return mix_tracks(
            filtered_noise(0.58, vol=0.56, lp0=0.14, lp1=0.58, attack=0.08, decay=1.15, tone_f0=130, tone_f1=240, tone_mix=0.22, seed=7901),
            offset_track(filtered_noise(0.34, vol=0.38, lp0=0.62, lp1=0.18, decay=1.6, seed=7902), 0.16),
        )

    # 20. Amber — Cluster Bomb (hatch pop + 6 scattering bouncing bomblet launches!)
    if k == "amber":
        return pulse_burst(6, 0.036, lambda i: env_tone(0.075, 420 + (i % 3) * 180, 180 + (i % 2) * 90, vol=0.36, wave="triangle", noise=0.22, attack=0.003, decay=2.0, seed=8001 + i))

    # 21. Jade — Shuriken Fan (5 razor-sharp steel blade shing-whiz throws!)
    if k == "jade":
        return pulse_burst(5, 0.038, lambda i: mix_tracks(
            env_tone(0.085, 1950 + i * 140, 820 + i * 90, vol=0.34, wave="triangle", harm2=0.35, attack=0.002, decay=2.2, seed=8101 + i),
            filtered_noise(0.075, vol=0.28, lp0=0.82, lp1=0.32, decay=2.3, seed=8110 + i),
        ))

    # 22. Cobalt — Iron Pull (rising magnetic coil hum + heavy metallic clank-yank!)
    if k == "cobalt":
        return mix_tracks(
            env_tone(0.42, 130, 480, vol=0.46, wave="triangle", curve=1.4, fm_hz=62, fm_depth=85, harm2=0.32, seed=8201),
            offset_track(env_tone(0.18, 860, 320, vol=0.42, wave="saw", fm_hz=155, fm_depth=110, decay=2.0, seed=8202), 0.18),
        )

    # 23. Scarlet — Rebirth Flame (roaring flame eruption + soaring phoenix fire chord!)
    if k == "scarlet":
        return mix_tracks(
            filtered_noise(0.42, vol=0.46, lp0=0.52, lp1=0.14, tone_f0=180, tone_f1=460, tone_mix=0.35, seed=8301),
            arpeggio([523.25, 659.25, 783.99, 1046.5, 1318.5], note_dur=0.14, step_sec=0.04, vol=0.30, wave="triangle"),
        )

    # 24. Ivory — Phase Shift (ethereal hollow ghostly shimmer + phase-through whoosh!)
    if k == "ivory":
        return mix_tracks(
            env_tone(0.42, 780, 320, vol=0.38, wave="sine", vib_hz=18, vib_depth=75, attack=0.03, decay=1.2, seed=8401),
            env_tone(0.42, 1170, 480, vol=0.22, wave="sine", vib_hz=14, vib_depth=55, attack=0.04, decay=1.3, seed=8402),
            filtered_noise(0.36, vol=0.24, lp0=0.34, lp1=0.12, seed=8403),
        )

    # 25. Indigo — Blink Strike (sci-fi warp vwoop-pop teleport + arrival blast!)
    if k == "indigo":
        vanish = env_tone(0.12, 1280, 220, vol=0.42, wave="sine", curve=0.55, fm_hz=90, fm_depth=140, seed=8501)
        appear = mix_tracks(
            env_tone(0.18, 220, 1480, vol=0.44, wave="triangle", curve=0.5, fm_hz=110, fm_depth=150, seed=8502),
            env_tone(0.16, 180, 58, vol=0.42, wave="sine", attack=0.004, decay=1.8, seed=8503),
        )
        return concat_tracks([vanish, appear], gap_sec=0.025)

    # 26. Coral — Anchor Drop (rattling iron chain clinks + massive heavy drop!)
    if k == "coral":
        chains = pulse_burst(4, 0.038, lambda i: env_tone(0.05, 1180 + (i % 2) * 320, 740, vol=0.32, wave="square", fm_hz=180, fm_depth=95, decay=2.4, seed=8601 + i))
        drop = env_tone(0.28, 620, 88, vol=0.50, wave="saw", curve=0.75, noise=0.16, seed=8610)
        return mix_tracks(chains, offset_track(drop, 0.06))

    # 27. Olive — Artillery Barrage (4 rhythmic deep mortar tube THUMPS!)
    if k == "olive":
        return pulse_burst(4, 0.078, lambda i: mix_tracks(
            env_tone(0.14, 165 - i * 8, 52, vol=0.52, wave="sine", curve=0.55, attack=0.003, decay=2.0, seed=8701 + i),
            filtered_noise(0.10, vol=0.34, lp0=0.28, lp1=0.08, decay=2.2, seed=8710 + i),
        ))

    # 28. Turquoise — Tornado Funnel (howling swirling cyclone gale vortex!)
    if k == "turquoise":
        return mix_tracks(
            filtered_noise(0.58, vol=0.50, lp0=0.22, lp1=0.60, attack=0.06, decay=1.05, am_hz=11, tone_f0=240, tone_f1=580, tone_mix=0.28, seed=8801),
            env_tone(0.54, 380, 760, vol=0.24, wave="sine", vib_hz=11, vib_depth=90, seed=8802),
        )

    # 29. Maroon — Siege Ram (heavy brass war-horn + armored freight-train charge!)
    if k == "maroon":
        return mix_tracks(
            env_tone(0.42, 138, 128, vol=0.50, wave="saw", harm2=0.38, harm3=0.22, attack=0.015, decay=1.1, seed=8901),
            env_tone(0.42, 207, 192, vol=0.32, wave="triangle", attack=0.02, decay=1.15, seed=8902),
            filtered_noise(0.32, vol=0.34, lp0=0.24, lp1=0.10, decay=1.5, seed=8903),
        )

    # 30. Mint — Prism Refract (3 diverging rainbow crystal laser beams!)
    if k == "mint":
        return mix_tracks(
            arpeggio([1046.5, 1318.5, 1567.98, 2093.0], note_dur=0.20, step_sec=0.025, vol=0.30, wave="sine", slide=0.92, harm2=0.28),
            env_tone(0.32, 1840, 680, vol=0.32, wave="triangle", fm_hz=120, fm_depth=110, seed=9001),
        )

    # 31. Ochre — Foundation Collapse (subterranean ground-cracking rumble!)
    if k == "ochre":
        return mix_tracks(
            filtered_noise(0.54, vol=0.58, lp0=0.18, lp1=0.06, decay=1.15, tone_f0=112, tone_f1=36, tone_mix=0.52, seed=9101),
            pulse_burst(3, 0.085, lambda i: filtered_noise(0.11, vol=0.38, lp0=0.45, lp1=0.14, decay=2.0, seed=9110 + i)),
        )

    # 32. Plum — Reverse Gravity (surreal rising anti-gravity field swell!)
    if k == "plum":
        return mix_tracks(
            env_tone(0.48, 180, 920, vol=0.44, wave="sine", curve=0.75, vib_hz=8, vib_depth=35, harm2=0.22, attack=0.04, decay=0.95, seed=9201),
            env_tone(0.48, 270, 1380, vol=0.24, wave="triangle", curve=0.75, attack=0.05, decay=1.0, seed=9202),
        )

    # 33. Steel — 20-Ton Anvil (massive ringing blacksmith anvil CLANG! + heavy drop!)
    if k == "steel":
        return mix_tracks(
            env_tone(0.42, 740, 725, vol=0.46, wave="triangle", fm_hz=212, fm_depth=135, harm2=0.35, attack=0.002, decay=1.6, seed=9301),
            env_tone(0.36, 1185, 1160, vol=0.30, wave="sine", attack=0.002, decay=2.0, seed=9302),
            offset_track(env_tone(0.24, 340, 72, vol=0.42, wave="saw", decay=1.5, seed=9303), 0.08),
        )

    # 34. Ruby — Crystal Nova (piercing crystal resonance -> 8-shard burst!)
    if k == "ruby":
        return mix_tracks(
            arpeggio([2093, 2637, 3136, 3520, 2793, 3951], note_dur=0.09, step_sec=0.022, vol=0.26, wave="sine", slide=0.96),
            filtered_noise(0.28, vol=0.38, lp0=0.86, lp1=0.32, decay=1.7, seed=9401),
        )

    # 35. Sapphire — Glacier Ray (sub-zero focused cryo laser + deep ice freeze!)
    if k == "sapphire":
        return mix_tracks(
            env_tone(0.42, 1620, 540, vol=0.42, wave="saw", fm_hz=92, fm_depth=120, harm2=0.24, seed=9501),
            filtered_noise(0.38, vol=0.36, lp0=0.80, lp1=0.24, decay=1.4, seed=9502),
            arpeggio([2349, 2793, 3520], note_dur=0.10, step_sec=0.04, vol=0.22, wave="sine"),
        )

    # 36. Emerald — Bramble Slam (snappy botanical vine whip-crack + downward thwack!)
    if k == "emerald":
        whip = mix_tracks(
            env_tone(0.13, 380, 1680, vol=0.44, wave="saw", curve=0.5, noise=0.22, attack=0.003, decay=2.1, seed=9601),
            filtered_noise(0.11, vol=0.42, lp0=0.82, lp1=0.28, decay=2.3, seed=9602),
        )
        slam = env_tone(0.20, 190, 56, vol=0.52, wave="triangle", attack=0.004, decay=1.8, seed=9603)
        return mix_tracks(whip, offset_track(slam, 0.085))

    # 37. Topaz — EMP Detonator (massive electromagnetic bass-drop BWOOOM + static zap!)
    if k == "topaz":
        return mix_tracks(
            env_tone(0.48, 680, 42, vol=0.56, wave="saw", curve=0.42, fm_hz=95, fm_depth=140, attack=0.004, decay=1.25, seed=9701),
            filtered_noise(0.40, vol=0.40, lp0=0.84, lp1=0.14, am_hz=48, decay=1.5, seed=9702),
        )

    # 38. Bronze — Broadside Salvo (3 thunderous naval iron cannon booms!)
    if k == "bronze":
        return pulse_burst(3, 0.095, lambda i: mix_tracks(
            filtered_noise(0.22, vol=0.52, lp0=0.22, lp1=0.07, decay=1.6, tone_f0=132 - i * 8, tone_f1=36, tone_mix=0.55, seed=9801 + i),
            env_tone(0.14, 155, 45, vol=0.42, wave="sine", attack=0.003, decay=1.9, seed=9810 + i),
        ))

    # 39. Pearl — Mirror Swarm (shimmering 5-way kaleidoscope crystal split!)
    if k == "pearl":
        return pulse_burst(5, 0.034, lambda i: env_tone(0.12, 740 + i * 195, 1480 + i * 210, vol=0.30, wave="sine", harm2=0.26, attack=0.004, decay=1.6, seed=9901 + i))

    # 40. Charcoal — Firestorm (swooping bomber roar + 5 rapid incendiary bomb pops!)
    if k == "charcoal":
        return mix_tracks(
            filtered_noise(0.44, vol=0.40, lp0=0.44, lp1=0.16, decay=1.3, seed=10001),
            pulse_burst(5, 0.068, lambda i: env_tone(0.09, 320 - i * 18, 120, vol=0.38, wave="saw", noise=0.28, attack=0.003, decay=2.0, seed=10010 + i)),
        )

    # 41. Lavender — Psychic Fling (resonant telekinetic mind-ring + forceful fling!)
    if k == "lavender":
        return mix_tracks(
            env_tone(0.36, 440, 880, vol=0.38, wave="sine", vib_hz=18, vib_depth=55, seed=10101),
            env_tone(0.36, 448, 896, vol=0.32, wave="triangle", vib_hz=18, vib_depth=55, seed=10102),
            offset_track(filtered_noise(0.22, vol=0.38, lp0=0.50, lp1=0.15, tone_f0=260, tone_f1=680, seed=10103), 0.09),
        )

    # 42. Saffron — Triple Sonic (3 razor-sharp concentric sonar glass-shattering rings!)
    if k == "saffron":
        return pulse_burst(3, 0.105, lambda i: mix_tracks(
            env_tone(0.16, 1320 + i * 180, 680 + i * 120, vol=0.40, wave="sine", harm2=0.30, attack=0.003, decay=1.6, seed=10201 + i),
            env_tone(0.14, 240, 78, vol=0.34, wave="triangle", attack=0.003, decay=1.8, seed=10210 + i),
        ))

    # 43. Rose — Pig Cluster (sparkling harp charm glissando + sweet heart-pop wave!)
    if k == "rose":
        return mix_tracks(
            arpeggio([587.33, 739.99, 880.0, 1174.66, 1479.98, 1760.0], note_dur=0.12, step_sec=0.036, vol=0.30, wave="sine", slide=1.02),
            offset_track(env_tone(0.18, 420, 960, vol=0.36, wave="sine", curve=0.5, seed=10301), 0.16),
        )

    # 44. Slate — Wrecking Swing (heavy steel chain pendulum whoosh + crushing momentum!)
    if k == "slate":
        return mix_tracks(
            filtered_noise(0.46, vol=0.48, lp0=0.20, lp1=0.52, decay=1.2, tone_f0=180, tone_f1=92, tone_mix=0.45, seed=10401),
            pulse_burst(3, 0.06, lambda i: env_tone(0.07, 980 - i * 140, 560, vol=0.28, wave="square", fm_hz=160, fm_depth=85, decay=2.2, seed=10410 + i)),
        )

    # 45. Copper — Buzzsaw Slice (screaming high-RPM circular buzzsaw rev & metallic whine!)
    if k == "copper":
        return mix_tracks(
            env_tone(0.52, 260, 1140, vol=0.46, wave="saw", curve=0.55, fm_hz=68, fm_depth=165, noise=0.18, decay=0.9, seed=10501),
            env_tone(0.48, 520, 2280, vol=0.22, wave="square", curve=0.55, decay=1.1, seed=10502),
        )

    # 46. Neon — Plasma Orb (throbbing sci-fi plasma discharge + crackling energy orb!)
    if k == "neon":
        return mix_tracks(
            env_tone(0.42, 820, 240, vol=0.44, wave="saw", fm_hz=52, fm_depth=145, harm2=0.28, decay=1.2, seed=10601),
            env_tone(0.40, 220, 440, vol=0.30, wave="sine", vib_hz=28, vib_depth=65, seed=10602),
        )

    # 47. Frost — Hailstorm (arctic blizzard gust + 7 whistling crystalline icicles!)
    if k == "frost":
        return mix_tracks(
            filtered_noise(0.44, vol=0.38, lp0=0.58, lp1=0.20, decay=1.35, seed=10701),
            pulse_burst(7, 0.042, lambda i: env_tone(0.085, 2200 + (i % 3) * 320, 980 + (i % 2) * 240, vol=0.24, wave="sine", attack=0.002, decay=2.0, seed=10710 + i)),
        )

    # 48. Magma — Volcano Erupt (3 subterranean volcanic geyser eruptions + roaring fire!)
    if k == "magma":
        return pulse_burst(3, 0.11, lambda i: mix_tracks(
            filtered_noise(0.28, vol=0.54, lp0=0.26, lp1=0.08, decay=1.4, tone_f0=140 - i * 12, tone_f1=36, tone_mix=0.55, seed=10801 + i),
            env_tone(0.20, 240 + i * 35, 64, vol=0.38, wave="saw", noise=0.22, decay=1.6, seed=10810 + i),
        ))

    # 49. Shadow — Shadow Cleave (chilling blink-whoosh + razor steel scythe slice!)
    if k == "shadow":
        blink = env_tone(0.13, 640, 140, vol=0.40, wave="sine", fm_hz=72, fm_depth=110, seed=10901)
        cleave = mix_tracks(
            env_tone(0.24, 1880, 220, vol=0.46, wave="saw", curve=0.55, harm2=0.30, noise=0.20, attack=0.003, decay=1.8, seed=10902),
            filtered_noise(0.22, vol=0.40, lp0=0.84, lp1=0.18, decay=1.9, seed=10903),
        )
        return concat_tracks([blink, cleave], gap_sec=0.02)

    # 50. Aether — Celestial Supernova (golden angelic swell -> cataclysmic cosmic shockwave!)
    if k == "aether":
        return mix_tracks(
            arpeggio([523.25, 659.25, 783.99, 1046.5, 1318.5, 1567.98, 2093.0], note_dur=0.22, step_sec=0.028, vol=0.28, wave="sine", slide=1.01, harm2=0.24),
            offset_track(filtered_noise(0.54, vol=0.58, lp0=0.34, lp1=0.07, decay=1.2, tone_f0=160, tone_f1=32, tone_mix=0.56, seed=11001), 0.08),
            offset_track(env_tone(0.42, 420, 54, vol=0.44, wave="triangle", curve=0.5, seed=11002), 0.08),
        )

    return filtered_noise(0.28, vol=0.42, lp0=0.32, lp1=0.12, tone_f0=260, tone_f1=780, seed=9999)
