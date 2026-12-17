"""Procedural upbeat cartoon-adventure lobby theme music (zero external audio files required)."""

from __future__ import annotations

import math
import random

from bird_sounds import SAMPLE_RATE


def _midi_to_hz(midi: int) -> float:
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def _synth_lead_note(midi: int, dur_sec: float, vol: float = 0.24) -> list[float]:
    """Bright playful accordion/whistle lead with lively staccato bounce & subtle vibrato."""
    freq = _midi_to_hz(midi)
    n = max(1, int(SAMPLE_RATE * dur_sec))
    inv_sr = 1.0 / SAMPLE_RATE
    inv_n = 1.0 / n
    tau = math.tau
    sin = math.sin
    att_n = max(1.0, SAMPLE_RATE * 0.012)
    rel_start = int(n * 0.72)
    rel_span = max(1, n - rel_start)
    phase = 0.0
    out = [0.0] * n
    for i in range(n):
        t = i * inv_sr
        vib = sin(tau * 6.2 * t) * (freq * 0.009) if t > 0.06 else 0.0
        phase += tau * (freq + vib) * inv_sr
        # Warm bouncy reed timbre: fundamental + strong 2nd + crisp 3rd harmonic
        s = sin(phase) * 0.62 + sin(phase * 2.0) * 0.28 + sin(phase * 3.0) * 0.12
        # Tiny bright attack pluck
        if i < att_n:
            env = i / att_n
        elif i >= rel_start:
            env = (n - i) / rel_span
        else:
            env = 1.0 - (i * inv_n) * 0.18
        out[i] = s * env * vol
    return out


def _synth_marimba_chord(midis: tuple[int, ...], dur_sec: float, vol: float = 0.14) -> list[float]:
    """Crisp bouncy off-beat marimba/banjo chord pluck."""
    n = max(1, int(SAMPLE_RATE * dur_sec))
    inv_sr = 1.0 / SAMPLE_RATE
    inv_n = 1.0 / n
    tau = math.tau
    sin = math.sin
    freqs = [_midi_to_hz(m) for m in midis]
    phases = [0.0] * len(freqs)
    scale = vol / max(1, len(freqs))
    att_n = max(1.0, SAMPLE_RATE * 0.005)
    out = [0.0] * n
    for i in range(n):
        p = i * inv_n
        s = 0.0
        for idx, f in enumerate(freqs):
            phases[idx] += tau * f * inv_sr
            ph = phases[idx]
            s += sin(ph) * 0.78 + sin(ph * 4.0) * 0.14 * ((1.0 - p) ** 3.0)
        env = (i / att_n if i < att_n else 1.0) * ((1.0 - p) ** 2.3)
        out[i] = s * env * scale
    return out


def _synth_bass_note(midi: int, dur_sec: float, vol: float = 0.26) -> list[float]:
    """Warm playful oom-pah tuba / pizzicato upright bass note."""
    freq = _midi_to_hz(midi)
    n = max(1, int(SAMPLE_RATE * dur_sec))
    inv_sr = 1.0 / SAMPLE_RATE
    inv_n = 1.0 / n
    tau = math.tau
    sin = math.sin
    att_n = max(1.0, SAMPLE_RATE * 0.010)
    phase = 0.0
    out = [0.0] * n
    for i in range(n):
        p = i * inv_n
        phase += tau * freq * inv_sr
        s = sin(phase) * 0.78 + sin(phase * 2.0) * 0.22 * (1.0 - p * 0.5)
        env = (i / att_n if i < att_n else 1.0) * ((1.0 - p) ** 1.65)
        out[i] = s * env * vol
    return out


def _synth_kick(vol: float = 0.25) -> list[float]:
    dur = 0.11
    n = int(SAMPLE_RATE * dur)
    inv_sr = 1.0 / SAMPLE_RATE
    inv_n = 1.0 / n
    tau = math.tau
    sin = math.sin
    phase = 0.0
    out = [0.0] * n
    for i in range(n):
        p = i * inv_n
        freq = 128.0 * ((1.0 - p) ** 2.2) + 46.0
        phase += tau * freq * inv_sr
        env = (1.0 - p) ** 2.2
        out[i] = sin(phase) * env * vol
    return out


def _synth_snare(vol: float = 0.12) -> list[float]:
    dur = 0.085
    n = int(SAMPLE_RATE * dur)
    inv_n = 1.0 / n
    rng = random.Random(77)
    lp = 0.0
    out = [0.0] * n
    for i in range(n):
        p = i * inv_n
        raw = rng.uniform(-1.0, 1.0)
        lp += 0.52 * (raw - lp)
        out[i] = (raw - lp * 0.45) * ((1.0 - p) ** 2.8) * vol
    return out


def _synth_shaker(vol: float = 0.06) -> list[float]:
    dur = 0.042
    n = int(SAMPLE_RATE * dur)
    inv_n = 1.0 / n
    rng = random.Random(99)
    prev = 0.0
    out = [0.0] * n
    for i in range(n):
        p = i * inv_n
        raw = rng.uniform(-1.0, 1.0)
        hp = raw - prev * 0.78
        prev = raw
        out[i] = hp * ((1.0 - p) ** 3.2) * vol
    return out


def _stamp(buf: list[float], clip: list[float], start_idx: int, total_n: int) -> None:
    """Stamp clip into circular loop buffer (wrapping seamlessly around loop end!)."""
    for i, v in enumerate(clip):
        pos = (start_idx + i) % total_n
        buf[pos] += v


def synth_lobby_theme() -> list[float]:
    """Synthesize a seamless 16-bar upbeat cartoon-adventure lobby loop (~15.5s at 124 BPM).

    Key: G Major / playful mischievous bounce (inspired by classic slingshot arcade themes).
    Uses instrument note caching + circular tail wrap for fast synthesis & click-free looping.
    """
    bpm = 124.0
    beat_sec = 60.0 / bpm  # ~0.4839s per quarter note
    step_sec = beat_sec * 0.5  # 8th-note grid (~0.2419s)
    total_steps = 128  # 16 bars × 8 eighth-notes per bar (~30.97s? Wait: 16 bars × 4 beats = 64 beats = 30.97s; 8 bars = 15.48s!)
    # 8 bars (64 eighth-notes = 15.48s) gives a full A (4 bars) + B (4 bars) memorable loop with fast init!
    total_steps = 64
    total_n = int(round(total_steps * step_sec * SAMPLE_RATE))
    buf = [0.0] * total_n

    # Caches so every note/chord/drum synthesizes ONCE
    lead_cache: dict[tuple[int, int], list[float]] = {}
    chord_cache: dict[tuple[int, ...], list[float]] = {}
    bass_cache: dict[int, list[float]] = {}

    def get_lead(midi: int, steps_len: int) -> list[float]:
        key = (midi, steps_len)
        if key not in lead_cache:
            lead_cache[key] = _synth_lead_note(midi, steps_len * step_sec * 0.94, vol=0.22)
        return lead_cache[key]

    def get_chord(midis: tuple[int, ...]) -> list[float]:
        if midis not in chord_cache:
            chord_cache[midis] = _synth_marimba_chord(midis, step_sec * 0.88, vol=0.14)
        return chord_cache[midis]

    def get_bass(midi: int) -> list[float]:
        if midi not in bass_cache:
            bass_cache[midi] = _synth_bass_note(midi, beat_sec * 0.86, vol=0.25)
        return bass_cache[midi]

    kick = _synth_kick(vol=0.22)
    snare = _synth_snare(vol=0.11)
    shaker = _synth_shaker(vol=0.055)

    # Chord progression across 8 bars (G major playful folk bounce with cheeky turnaround!):
    # Bar 0: G      | Bar 1: D7    | Bar 2: Em     | Bar 3: C -> D
    # Bar 4: G      | Bar 5: C     | Bar 6: Am->D7 | Bar 7: G -> D7 (seamless turnaround!)
    bar_chords: list[tuple[tuple[int, int], tuple[int, ...], tuple[int, ...]]] = [
        # ( (bass_beat0, bass_beat2), chord_first_half, chord_second_half )
        ((43, 50), (59, 62, 67), (59, 62, 67)),  # Bar 0: G (G2-D3)
        ((50, 45), (60, 66, 69), (60, 66, 69)),  # Bar 1: D7 (D3-A2)
        ((40, 47), (59, 64, 67), (59, 64, 67)),  # Bar 2: Em (E2-B2)
        ((48, 50), (60, 64, 67), (62, 66, 69)),  # Bar 3: C -> D
        ((43, 50), (59, 62, 67), (59, 62, 67)),  # Bar 4: G
        ((48, 43), (60, 64, 67), (60, 64, 67)),  # Bar 5: C
        ((45, 50), (60, 64, 69), (60, 66, 69)),  # Bar 6: Am -> D7
        ((43, 50), (59, 62, 67), (60, 66, 69)),  # Bar 7: G -> D7 turnaround
    ]

    # 1. Stamp Bass, Off-beat Marimba Chords, and Light Percussion
    for bar_idx, ((b0, b2), ch1, ch2) in enumerate(bar_chords):
        base_step = bar_idx * 8
        # Oom-pah bass on beats 1 and 3 (steps 0 and 4)
        _stamp(buf, get_bass(b0), int(round((base_step + 0) * step_sec * SAMPLE_RATE)), total_n)
        _stamp(buf, get_bass(b2), int(round((base_step + 4) * step_sec * SAMPLE_RATE)), total_n)

        # Cheerful off-beat marimba chord chops on beats 2 and 4 (steps 2 and 6) + light pickup on step 5
        _stamp(buf, get_chord(ch1), int(round((base_step + 2) * step_sec * SAMPLE_RATE)), total_n)
        _stamp(buf, get_chord(ch2), int(round((base_step + 6) * step_sec * SAMPLE_RATE)), total_n)
        if bar_idx % 2 == 1:
            _stamp(buf, get_chord(ch2), int(round((base_step + 7) * step_sec * SAMPLE_RATE)), total_n)

        # Percussion groove
        _stamp(buf, kick, int(round((base_step + 0) * step_sec * SAMPLE_RATE)), total_n)
        _stamp(buf, snare, int(round((base_step + 2) * step_sec * SAMPLE_RATE)), total_n)
        _stamp(buf, kick, int(round((base_step + 4) * step_sec * SAMPLE_RATE)), total_n)
        _stamp(buf, snare, int(round((base_step + 6) * step_sec * SAMPLE_RATE)), total_n)
        for s_off in (1, 3, 5, 7):
            _stamp(buf, shaker, int(round((base_step + s_off) * step_sec * SAMPLE_RATE)), total_n)

    # 2. Catchy 8-Bar Playful Slingshot Lead Melody: list of (start_step, midi_note, len_steps)
    # Section A (Bars 0–3): Bouncy mischievous motif
    # Section B (Bars 4–7): Soaring joyful adventure hook + cheeky turnaround!
    melody: list[tuple[int, int, int]] = [
        # Bar 0 (G): G4 B4 D5 B4 | G5 - E5 D5
        (0, 67, 1), (1, 71, 1), (2, 74, 1), (3, 71, 1),
        (4, 79, 2), (6, 76, 1), (7, 74, 1),
        # Bar 1 (D7): F#5 - D5 A4 | C5 B4 A4 -
        (8, 78, 2), (10, 74, 1), (11, 69, 1),
        (12, 72, 1), (13, 71, 1), (14, 69, 2),
        # Bar 2 (Em): E4 G4 B4 E5 | G5 F#5 E5 D5
        (16, 64, 1), (17, 67, 1), (18, 71, 1), (19, 76, 1),
        (20, 79, 1), (21, 78, 1), (22, 76, 1), (23, 74, 1),
        # Bar 3 (C -> D): E5 - C5 G4 | A4 B4 C5 D5
        (24, 76, 2), (26, 72, 1), (27, 67, 1),
        (28, 69, 1), (29, 71, 1), (30, 72, 1), (31, 74, 1),

        # Bar 4 (G): B4 D5 G5 F#5 | G5 - D5 B4
        (32, 71, 1), (33, 74, 1), (34, 79, 1), (35, 78, 1),
        (36, 79, 2), (38, 74, 1), (39, 71, 1),
        # Bar 5 (C): C5 E5 G5 A5 | G5 - E5 C5
        (40, 72, 1), (41, 76, 1), (42, 79, 1), (43, 81, 1),
        (44, 79, 2), (46, 76, 1), (47, 72, 1),
        # Bar 6 (Am -> D7): A5 - G5 E5 | F#5 D5 A4 C5
        (48, 81, 2), (50, 79, 1), (51, 76, 1),
        (52, 78, 1), (53, 74, 1), (54, 69, 1), (55, 72, 1),
        # Bar 7 (G -> D7 turnaround): B4 G4 D5 B4 | G4 - D5 F#5 (leads right back to G4!)
        (56, 71, 1), (57, 67, 1), (58, 74, 1), (59, 71, 1),
        (60, 67, 2), (62, 74, 1), (63, 78, 1),
    ]

    for step, midi, dur_steps in melody:
        idx = int(round(step * step_sec * SAMPLE_RATE))
        _stamp(buf, get_lead(midi, dur_steps), idx, total_n)

    # Gentle soft-limit & balanced master level so lobby music sounds lively under UI clicks & bird previews
    for i in range(total_n):
        v = buf[i] * 1.18
        buf[i] = -0.92 if v < -0.92 else (0.92 if v > 0.92 else v)
    return buf
