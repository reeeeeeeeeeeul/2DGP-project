"""Compose the game's two background music loops into WAV files here.

Run once (python make_music.py); the game only loads the WAV files.
Each track is written so its end runs straight back into its start: note
tails that pass the end wrap around to the beginning, so it loops cleanly.
"""

import math
import struct
import wave
from pathlib import Path


RATE = 22050  # Plenty for soft music, and half the file size.
OUT = Path(__file__).parent
MAJOR, MINOR = (0, 4, 7), (0, 3, 7)


def freq(midi: int) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


_cache = {}


def voice(kind: str, midi: int, length: float) -> list[float]:
    """Render one note of an instrument (cached, since notes repeat)."""
    key = (kind, midi, round(length, 4))
    if key in _cache:
        return _cache[key]
    f = freq(midi)
    if kind == "musicbox":  # Bright, bell-like, rings past the note.
        harmonics, attack, decay, ring = (1.0, 0.0, 0.25, 0.0, 0.08), 0.003, 0.35, 1.2
    elif kind == "pluck":  # Soft harp-like accompaniment.
        harmonics, attack, decay, ring = (1.0, 0.35, 0.12), 0.004, 0.18, 0.6
    elif kind == "bass":
        harmonics, attack, decay, ring = (1.0, 0.3), 0.01, 0.5, 0.4
    else:  # "pad": slow swell held for the note's length.
        harmonics, attack, decay, ring = (1.0, 0.15), 0.35, None, 0.4
    total = length + ring
    samples = []
    norm = sum(harmonics)
    for i in range(int(total * RATE)):
        t = i / RATE
        env = min(t / attack, 1.0)
        if decay is None:
            # Hold, then fade out over the ring time.
            env *= 1.0 if t < length else max(0.0, 1 - (t - length) / ring)
        else:
            env *= math.exp(-t / decay)
        env *= min((total - t) / 0.02, 1.0)
        value = 0.0
        for k, amp in enumerate(harmonics):
            if amp:
                value += amp * math.sin(2 * math.pi * f * (k + 1) * t)
        if kind == "pad":
            # A slightly detuned copy makes the pad shimmer.
            value += 0.6 * math.sin(2 * math.pi * f * 1.004 * t)
            norm_here = norm + 0.6
        else:
            norm_here = norm
        samples.append(env * value / norm_here)
    _cache[key] = samples
    return samples


def render(name: str, bpm: float, beats_per_bar: int, bars, style: str) -> None:
    """bars: (chord root midi, chord shape, melody) per bar, where melody is
    a list of (beat, midi, beats long)."""
    beat = 60.0 / bpm
    bar_time = beat * beats_per_bar
    length = int(len(bars) * bar_time * RATE)
    track = [0.0] * length

    def add(start: float, kind: str, midi: int, beats: float, volume: float) -> None:
        offset = int(start * RATE)
        for i, value in enumerate(voice(kind, midi, beats * beat)):
            track[(offset + i) % length] += volume * value  # Wrap for the loop.

    for index, (root, shape, melody) in enumerate(bars):
        start = index * bar_time
        chord = [root + 12 + step for step in shape]  # Chord tones an octave up.
        for midi in chord:
            add(start, "pad", midi, beats_per_bar, 0.05)
        if style == "waltz":
            # Oom-pah-pah: bass on one, a soft chord on two and three.
            add(start, "bass", root, 1, 0.32)
            for b in (1, 2):
                for midi in chord:
                    add(start + b * beat, "pluck", midi + 12, 1, 0.06)
        else:
            # Bass on one and three, a rolling eighth-note arpeggio.
            add(start, "bass", root, 2, 0.32)
            add(start + 2 * beat, "bass", root + 7, 2, 0.26)
            pattern = (0, 1, 2, 1, 3, 2, 1, 2)
            tones = chord + [chord[0] + 12]
            for step, which in enumerate(pattern):
                accent = 0.11 if step % 2 == 0 else 0.08
                add(start + step * beat / 2, "pluck", tones[which], 0.5, accent)
        for b, midi, beats in melody:
            add(start + b * beat, "musicbox", midi, beats, 0.3)

    peak = max(abs(s) for s in track)
    scale = 0.8 / peak
    with wave.open(str(OUT / f"{name}.wav"), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(b"".join(struct.pack("<h", int(s * scale * 32767)) for s in track))
    print(f"{name}.wav: {len(track) / RATE:.1f}s")


# Title: a slow music-box waltz in C major.
C, Am, F, G = (48, MAJOR), (45, MINOR), (41, MAJOR), (43, MAJOR)
render("title", 84, 3, [
    (*C, [(0, 76, 2), (2, 79, 1)]),
    (*Am, [(0, 81, 1.5), (1.5, 79, 0.5), (2, 76, 1)]),
    (*F, [(0, 77, 2), (2, 76, 1)]),
    (*G, [(0, 74, 3)]),
    (*C, [(0, 72, 1), (1, 76, 1), (2, 79, 1)]),
    (*Am, [(0, 84, 2), (2, 83, 1)]),
    (*F, [(0, 81, 1), (1, 79, 1), (2, 77, 1)]),
    (*G, [(0, 79, 3)]),
    (*C, [(0, 76, 2), (2, 79, 1)]),
    (*Am, [(0, 81, 1.5), (1.5, 83, 0.5), (2, 84, 1)]),
    (*F, [(0, 81, 2), (2, 77, 1)]),
    (*G, [(0, 79, 1), (1, 77, 1), (2, 74, 1)]),
    (*F, [(0, 77, 1), (1, 81, 1), (2, 84, 1)]),
    (*G, [(0, 83, 2), (2, 79, 1)]),
    (*C, [(0, 76, 1), (1, 74, 1), (2, 72, 1)]),
    (*G, [(0, 74, 2), (2, 71, 1)]),
], "waltz")

# Workshop: a bouncy, cozy tune in F major for playing.
F, Am, Bb, C, Dm = (41, MAJOR), (45, MINOR), (46, MAJOR), (48, MAJOR), (50, MINOR)
render("workshop", 96, 4, [
    (*F, [(0, 72, 1), (1, 69, 0.5), (1.5, 72, 0.5), (2, 77, 1.5), (3.5, 76, 0.5)]),
    (*Am, [(0, 74, 1), (1, 72, 1), (2, 69, 2)]),
    (*Bb, [(0, 70, 0.5), (0.5, 72, 0.5), (1, 74, 1), (2, 77, 1), (3, 74, 1)]),
    (*C, [(0, 72, 3)]),
    (*Dm, [(0, 69, 1), (1, 70, 0.5), (1.5, 72, 0.5), (2, 74, 1.5), (3.5, 72, 0.5)]),
    (*Am, [(0, 76, 1), (1, 74, 1), (2, 72, 2)]),
    (*Bb, [(0, 74, 0.5), (0.5, 72, 0.5), (1, 70, 1), (2, 67, 1), (3, 70, 1)]),
    (*C, [(0, 69, 1), (1, 67, 1), (2, 64, 2)]),
    (*F, [(0, 77, 1.5), (1.5, 76, 0.5), (2, 74, 1), (3, 72, 1)]),
    (*Am, [(0, 76, 1.5), (1.5, 74, 0.5), (2, 72, 1), (3, 69, 1)]),
    (*Bb, [(0, 74, 1), (1, 72, 0.5), (1.5, 70, 0.5), (2, 69, 1), (3, 70, 1)]),
    (*C, [(0, 72, 2), (2, 67, 1), (3, 72, 1)]),
    (*Dm, [(0, 74, 1), (1, 77, 1), (2, 81, 1.5), (3.5, 79, 0.5)]),
    (*Am, [(0, 77, 1), (1, 76, 1), (2, 72, 2)]),
    (*Bb, [(0, 74, 1), (1, 77, 1), (2, 76, 1), (3, 79, 1)]),
    (*C, [(0, 76, 1.5), (1.5, 74, 0.5), (2, 72, 2)]),
], "four")
