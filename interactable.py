"""Objects the player can take an ingredient from with the E key."""

import ctypes
from pathlib import Path

import pico2d

from camera import Camera
from decoration import ART_PIXEL, Decoration
from rect import Rect


OUTLINE_COLOR = (255, 255, 255, 255)


def load_outline_image(path: Path) -> pico2d.Image:
    """Return an image of a one-pixel ring around the opaque pixels of path.

    The ring image is one pixel larger than the source on every side.
    """
    loaded = pico2d.IMG_Load(str(path).encode("utf-8"))
    if not loaded:
        raise IOError(f"cannot load {path}")
    # ABGR8888 stores the bytes as R, G, B, A on little-endian machines.
    source = pico2d.SDL_ConvertSurfaceFormat(
        loaded, pico2d.SDL_PIXELFORMAT_ABGR8888, 0
    )
    pico2d.SDL_FreeSurface(loaded)
    width, height = source.contents.w, source.contents.h
    source_pitch = source.contents.pitch
    source_pixels = ctypes.cast(
        source.contents.pixels, ctypes.POINTER(ctypes.c_uint8)
    )

    def is_opaque(x: int, y: int) -> bool:
        if not (0 <= x < width and 0 <= y < height):
            return False
        return source_pixels[y * source_pitch + x * 4 + 3] > 0

    # New surfaces start fully transparent.
    ring = pico2d.SDL_CreateRGBSurfaceWithFormat(
        0, width + 2, height + 2, 32, pico2d.SDL_PIXELFORMAT_ABGR8888
    )
    ring_pitch = ring.contents.pitch
    ring_pixels = ctypes.cast(ring.contents.pixels, ctypes.POINTER(ctypes.c_uint8))
    for y in range(height + 2):
        for x in range(width + 2):
            source_x, source_y = x - 1, y - 1
            if is_opaque(source_x, source_y):
                continue
            if (
                is_opaque(source_x - 1, source_y)
                or is_opaque(source_x + 1, source_y)
                or is_opaque(source_x, source_y - 1)
                or is_opaque(source_x, source_y + 1)
            ):
                offset = y * ring_pitch + x * 4
                for channel, value in enumerate(OUTLINE_COLOR):
                    ring_pixels[offset + channel] = value

    texture = pico2d.SDL_CreateTextureFromSurface(pico2d.pico2d.renderer, ring)
    pico2d.SDL_FreeSurface(source)
    pico2d.SDL_FreeSurface(ring)
    return pico2d.pico2d.Image(texture)


class Interactable:
    """A static decoration that gives the player an ingredient.

    The color stands in for the ingredient until it has its own sprite.
    """

    def __init__(
        self,
        ingredient: str,
        decoration: Decoration,
        color: tuple[int, int, int],
    ) -> None:
        self.ingredient = ingredient
        self.decoration = decoration
        self.color = color
        self.outline_image = load_outline_image(decoration.path)

    @property
    def rect(self) -> Rect:
        return self.decoration.rect

    def draw_outline(self, camera: Camera) -> None:
        rect = self.decoration.rect
        self.outline_image.draw_to_origin(
            *camera.tile_area(
                Rect(
                    rect.left - ART_PIXEL,
                    rect.bottom - ART_PIXEL,
                    rect.width + ART_PIXEL * 2,
                    rect.height + ART_PIXEL * 2,
                )
            )
        )
