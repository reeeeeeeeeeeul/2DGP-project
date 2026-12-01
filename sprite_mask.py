"""Read which pixels of an image file are opaque."""

import ctypes
from pathlib import Path

import pico2d


class AlphaMask:
    """Opaque/transparent flags for every pixel of an image.

    Coordinates count from the top-left corner, like the image file.
    """

    def __init__(self, path: Path) -> None:
        loaded = pico2d.IMG_Load(str(path).encode("utf-8"))
        if not loaded:
            raise IOError(f"cannot load {path}")
        # ABGR8888 stores the bytes as R, G, B, A on little-endian machines.
        surface = pico2d.SDL_ConvertSurfaceFormat(
            loaded, pico2d.SDL_PIXELFORMAT_ABGR8888, 0
        )
        pico2d.SDL_FreeSurface(loaded)
        self.width = surface.contents.w
        self.height = surface.contents.h
        pitch = surface.contents.pitch
        pixels = ctypes.cast(surface.contents.pixels, ctypes.POINTER(ctypes.c_uint8))
        self._opaque = [
            [pixels[y * pitch + x * 4 + 3] > 0 for x in range(self.width)]
            for y in range(self.height)
        ]
        pico2d.SDL_FreeSurface(surface)

    def is_opaque(self, x: int, y: int) -> bool:
        if not (0 <= x < self.width and 0 <= y < self.height):
            return False
        return self._opaque[y][x]

    def opaque_rows(self, left: int, top: int, width: int, height: int) -> list[int]:
        """Return the rows (from the top) inside the area with an opaque pixel."""
        return [
            y
            for y in range(top, top + height)
            if any(self.is_opaque(x, y) for x in range(left, left + width))
        ]
