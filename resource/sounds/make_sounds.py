"""Synthesize the game's sound effects into WAV files in this folder.

Run once (python make_sounds.py); the game only loads the WAV files.
Everything is made from sine waves and noise, so no outside assets are needed.
"""

import math
import random
import struct
import wave
from pathlib import Path


RATE = 44100
OUT = Path(__file__).parent
random.seed(7)


def tone(freq, length, volume=0.5, attack=0.005, decay=None, harmonics=(1.0,), slide=0.0,
         vibrato=0.0):
    """A plucked/bell-like tone: fast attack and exponential decay.

    slide moves the pitch by that many Hz over the tone's length.
    """
    decay = length / 4 if decay is None else decay
    samples = []
    phase = [0.0] * len(harmonics)
    for i in range(int(length * RATE)):
        t = i / RATE
        f = freq + slide * t / length
        if vibrato:
            f *= 1 + 0.01 * math.sin(2 * math.pi * vibrato * t)
        env = min(t / attack, 1.0) * math.exp(-t / decay)
        # Short fade at the end to avoid a click.
        env *= min((length - t) / 0.01, 1.0)
        value = 0.0
        for k, amp in enumerate(harmonics):
            phase[k] += 2 * math.pi * f * (k + 1) / RATE
            value += amp * math.sin(phase[k])
        samples.append(volume * env * value / sum(harmonics))
    return samples


def noise(length, volume=0.5, attack=0.005, decay=0.05, smooth=0.0):
    """Filtered white noise; smooth (0 to 1) makes it duller."""
    samples = []
    last = 0.0
    for i in range(int(length * RATE)):
        t = i / RATE
        last = last * smooth + random.uniform(-1, 1) * (1 - smooth)
        env = min(t / attack, 1.0) * math.exp(-t / decay) * min((length - t) / 0.01, 1.0)
        samples.append(volume * env * last)
    return samples


def mix(*parts):
    """Mix (start_seconds, samples) pairs into one track."""
    length = max(int(start * RATE) + len(samples) for start, samples in parts)
    out = [0.0] * length
    for start, samples in parts:
        offset = int(start * RATE)
        for i, value in enumerate(samples):
            out[offset + i] += value
    return out


def save(name, samples):
    with wave.open(str(OUT / f"{name}.wav"), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(b"".join(
            struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples
        ))


BELLISH = (1.0, 0.0, 0.35, 0.0, 0.15)
SOFT = (1.0, 0.25, 0.1)

# Picking something up: a short rising pop.
save("pickup", tone(520, 0.09, 0.45, decay=0.04, harmonics=SOFT, slide=380))
# Putting an ingredient back: the same pop, falling.
save("put_back", tone(700, 0.09, 0.4, decay=0.04, harmonics=SOFT, slide=-330))
# An ingredient dropping into the cauldron: a watery "bloop".
save("plop", mix(
    (0.0, tone(260, 0.16, 0.6, decay=0.06, slide=420)),
    (0.0, noise(0.06, 0.12, decay=0.02, smooth=0.7)),
))
# A potion comes out right: rising sparkle arpeggio.
save("brew_success", mix(*[
    (i * 0.07, tone(f, 0.45, 0.28, decay=0.15, harmonics=BELLISH))
    for i, f in enumerate((784, 988, 1175, 1568))
]))
# A potion goes wrong: a dull poof and a sinking groan.
save("brew_fail", mix(
    (0.0, noise(0.5, 0.45, attack=0.01, decay=0.15, smooth=0.92)),
    (0.0, tone(180, 0.5, 0.45, attack=0.01, decay=0.25, harmonics=(1.0, 0.6, 0.3), slide=-90)),
))
# Filling a bottle from the cauldron: a few quick rising glugs.
save("fill", mix(*[
    (i * 0.07, tone(330 + i * 90, 0.08, 0.4, decay=0.035, slide=220))
    for i in range(4)
]))
# The counter bell.
save("bell", tone(1320, 0.9, 0.4, attack=0.002, decay=0.25, harmonics=(1.0, 0.0, 0.0, 0.0, 0.0, 0.3)))
# Customer reactions.
save("happy", mix(
    (0.0, tone(1047, 0.35, 0.3, decay=0.12, harmonics=BELLISH)),
    (0.1, tone(1568, 0.5, 0.3, decay=0.18, harmonics=BELLISH)),
))
save("okay", tone(880, 0.35, 0.3, decay=0.12, harmonics=BELLISH))
save("angry", mix(
    (0.0, tone(220, 0.18, 0.35, decay=0.1, harmonics=(1.0, 0.8, 0.6, 0.4), slide=-20)),
    (0.16, tone(165, 0.3, 0.35, decay=0.15, harmonics=(1.0, 0.8, 0.6, 0.4), slide=-25)),
))
# A new customer reaches the counter.
save("arrive", mix(
    (0.0, tone(1175, 0.3, 0.18, decay=0.1, harmonics=BELLISH)),
    (0.09, tone(1480, 0.4, 0.18, decay=0.14, harmonics=BELLISH)),
))
# Throwing something away: a short whoosh.
save("trash", noise(0.22, 0.35, attack=0.03, decay=0.07, smooth=0.6))
# Ribbon mini-game: stopping the marker and tying the ribbon.
save("tick", tone(1400, 0.05, 0.3, attack=0.001, decay=0.015))
save("ribbon", mix(
    (0.0, noise(0.15, 0.18, attack=0.02, decay=0.05, smooth=0.3)),
    (0.08, tone(1319, 0.35, 0.25, decay=0.12, harmonics=BELLISH)),
    (0.14, tone(1760, 0.45, 0.25, decay=0.15, harmonics=BELLISH)),
))
# Menus.
save("ui_move", tone(880, 0.05, 0.2, attack=0.001, decay=0.02, harmonics=SOFT))
save("ui_confirm", mix(
    (0.0, tone(660, 0.08, 0.3, attack=0.001, decay=0.03, harmonics=SOFT)),
    (0.05, tone(990, 0.12, 0.3, attack=0.001, decay=0.05, harmonics=SOFT)),
))
# Rounds.
save("round_start", mix(*[
    (start, tone(f, 0.5, 0.25, decay=0.18, harmonics=BELLISH))
    for start, f in ((0.0, 523), (0.12, 659), (0.24, 784), (0.36, 1047))
]))
save("clear", mix(*[
    (start, tone(f, length, 0.25, decay=length / 2.5, harmonics=BELLISH))
    for start, f, length in (
        (0.0, 523, 0.3), (0.15, 659, 0.3), (0.3, 784, 0.3),
        (0.45, 1047, 0.9), (0.45, 784, 0.9), (0.45, 659, 0.9),
    )
]))
save("game_over", mix(*[
    (i * 0.22, tone(f, 0.5, 0.3, decay=0.2, harmonics=(1.0, 0.5, 0.25)))
    for i, f in enumerate((392, 370, 349, 262))
]))
