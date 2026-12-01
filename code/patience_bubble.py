"""Order bubbles that fill with red clockwise as a customer's time runs out."""

import ctypes
import math
from pathlib import Path

import pico2d


# Number of fill steps between an empty and a completely red bubble.
FILL_STEPS = 60
# The bubble's own colors: the white inside and its pale blue shading.
BUBBLE_WHITE = (255, 255, 255)
BUBBLE_SHADE = (198, 214, 238)
# Red used for the part of the time already used up, normally and in the
# last seconds.
CALM_FILL = {BUBBLE_WHITE: (246, 176, 172), BUBBLE_SHADE: (220, 136, 140)}
URGENT_FILL = {BUBBLE_WHITE: (232, 84, 80), BUBBLE_SHADE: (178, 46, 56)}
# In the last seconds the part not yet used up turns pink too.
URGENT_REST = {BUBBLE_WHITE: (255, 224, 222), BUBBLE_SHADE: (232, 184, 190)}
# Rows at the bottom of the image holding the tail, outside the round body.
TAIL_ROWS = 4

_frames: dict[tuple[Path, bool], list[pico2d.Image]] = {}


def _fill_frames(path: Path, urgent: bool) -> list[pico2d.Image]:
    """Make the bubble image at every fill step from 0 to FILL_STEPS."""
    loaded = pico2d.IMG_Load(str(path).encode("utf-8"))
    # ABGR8888 stores the bytes as R, G, B, A on little-endian machines.
    surface = pico2d.SDL_ConvertSurfaceFormat(loaded, pico2d.SDL_PIXELFORMAT_ABGR8888, 0)
    pico2d.SDL_FreeSurface(loaded)
    info = surface.contents
    pixels = ctypes.cast(info.pixels, ctypes.POINTER(ctypes.c_uint8))
    original = bytes(pixels[: info.pitch * info.h])

    # The fill turns around the middle of the round body (not the tail).
    center_x = info.w / 2
    center_y = (info.h - TAIL_ROWS) / 2
    angles = {}
    for y in range(info.h):
        for x in range(info.w):
            i = y * info.pitch + x * 4
            if (original[i], original[i + 1], original[i + 2]) in CALM_FILL:
                dx = x + 0.5 - center_x
                dy = center_y - (y + 0.5)  # Up is positive.
                # Clockwise from twelve o'clock, as a share of a full turn.
                angles[i] = (math.atan2(dx, dy) / (2 * math.pi)) % 1.0

    fill = URGENT_FILL if urgent else CALM_FILL
    frames = []
    for step in range(FILL_STEPS + 1):
        used = step / FILL_STEPS
        for i, angle in angles.items():
            color = (original[i], original[i + 1], original[i + 2])
            if angle < used or used >= 1.0:
                new = fill[color]
            elif urgent:
                new = URGENT_REST[color]
            else:
                new = color
            pixels[i], pixels[i + 1], pixels[i + 2] = new
        texture = pico2d.SDL_CreateTextureFromSurface(pico2d.pico2d.renderer, surface)
        frames.append(pico2d.pico2d.Image(texture))
    pico2d.SDL_FreeSurface(surface)
    return frames


def bubble_frame(path: Path, used: float, urgent: bool) -> pico2d.Image:
    """The bubble with the share `used` (0 to 1) of it filled red."""
    key = (path, urgent)
    if key not in _frames:
        _frames[key] = _fill_frames(path, urgent)
    step = min(max(round(used * FILL_STEPS), 0), FILL_STEPS)
    return _frames[key][step]
