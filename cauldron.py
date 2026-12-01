"""Animated cauldron furniture."""

import ctypes
from pathlib import Path

import pico2d

from camera import Camera
from recipes import LIQUID_COLORS, liquid_shades
from rect import Rect


CAULDRON_FRAME_SIZE = 32
CAULDRON_FRAME_COUNT = 6
CAULDRON_SCALE = 2
CAULDRON_SIZE = CAULDRON_FRAME_SIZE * CAULDRON_SCALE
CAULDRON_FRAME_DURATION = 0.15
# Height of the middle of the pot above the bottom of the frame, in sprite
# pixels; the steam above the pot makes the frame taller than the pot.
CAULDRON_POT_CENTER = 11
CAULDRON_COLLISION_SIZE = CAULDRON_SIZE - 16
# The player's whole sprite collides, so the box starts above the cauldron's
# base (the player stops in front of the pot) and is short so the player can
# also walk up close behind it.
CAULDRON_COLLISION_BOTTOM = 24
CAULDRON_COLLISION_HEIGHT = 8
CAULDRON_PATH = (
    Path(__file__).parent
    / "CozyInteriors_v1.0"
    / "CozyInteriors"
    / "03_Furniture"
    / "Workshops"
    / "cauldron_purple_anim_6f.png"
)
# Height of the liquid's surface above the bottom of the frame, in sprite pixels.
CAULDRON_MOUTH_Y = 20
SHAKE_TIME = 0.45
SHAKE_PERIOD = 0.05
SHAKE_DISTANCE = 2
# Light, middle, and dark liquid colors in the cauldron sprite (the steam
# uses them too).
SPRITE_LIQUID_COLORS = ((232, 138, 194), (143, 79, 168), (90, 47, 110))


def _load_recolored(
    path: Path,
    replacements: dict[tuple[int, int, int], tuple[int, int, int]],
) -> pico2d.Image:
    """Load an image with some exact colors swapped for others."""
    loaded = pico2d.IMG_Load(str(path).encode("utf-8"))
    # ABGR8888 stores the bytes as R, G, B, A on little-endian machines.
    surface = pico2d.SDL_ConvertSurfaceFormat(loaded, pico2d.SDL_PIXELFORMAT_ABGR8888, 0)
    pico2d.SDL_FreeSurface(loaded)
    info = surface.contents
    pixels = ctypes.cast(info.pixels, ctypes.POINTER(ctypes.c_uint8))
    for y in range(info.h):
        for x in range(info.w):
            i = y * info.pitch + x * 4
            color = (pixels[i], pixels[i + 1], pixels[i + 2])
            if pixels[i + 3] and color in replacements:
                pixels[i], pixels[i + 1], pixels[i + 2] = replacements[color]
    texture = pico2d.SDL_CreateTextureFromSurface(pico2d.pico2d.renderer, surface)
    pico2d.SDL_FreeSurface(surface)
    return pico2d.pico2d.Image(texture)


class Cauldron:
    """A centered, animated cauldron with a smaller collision area.

    Once a potion is brewing, the liquid takes on that potion's colors.
    """

    def __init__(self, map_rect: Rect, top: float) -> None:
        self.path = CAULDRON_PATH
        self.image = pico2d.load_image(str(CAULDRON_PATH))
        self._potion_images = [
            _load_recolored(
                CAULDRON_PATH, dict(zip(SPRITE_LIQUID_COLORS, liquid_shades(potion)))
            )
            for potion in range(len(LIQUID_COLORS))
        ]
        # The potion brewing now, or None for the plain liquid.
        self.potion: int | None = None
        self._shake_timer = 0.0
        self.frame_width = CAULDRON_FRAME_SIZE
        self.frame_index = 0
        self.frame_timer = 0.0
        self.rect = Rect(
            map_rect.centerx - CAULDRON_SIZE / 2,
            top - CAULDRON_SIZE,
            CAULDRON_SIZE,
            CAULDRON_SIZE,
        )
        self.collision_rect = Rect(
            self.rect.centerx - CAULDRON_COLLISION_SIZE / 2,
            self.rect.bottom + CAULDRON_COLLISION_BOTTOM,
            CAULDRON_COLLISION_SIZE,
            CAULDRON_COLLISION_HEIGHT,
        )

    def shake(self) -> None:
        """Rattle the pot for a moment (when a potion goes wrong)."""
        self._shake_timer = SHAKE_TIME

    def update(self, delta_time: float) -> None:
        self._shake_timer = max(self._shake_timer - delta_time, 0.0)
        self.frame_timer += delta_time
        while self.frame_timer >= CAULDRON_FRAME_DURATION:
            self.frame_timer -= CAULDRON_FRAME_DURATION
            self.frame_index = (self.frame_index + 1) % CAULDRON_FRAME_COUNT

    def draw(self, camera: Camera) -> None:
        image = self.image if self.potion is None else self._potion_images[self.potion]
        area = self.rect
        if self._shake_timer > 0:
            # Jump between left and right, a whole art pixel at a time.
            side = 1 if int(self._shake_timer / SHAKE_PERIOD) % 2 else -1
            area = Rect(area.left + side * SHAKE_DISTANCE, area.bottom, area.width, area.height)
        image.clip_draw_to_origin(
            self.frame_index * CAULDRON_FRAME_SIZE,
            0,
            CAULDRON_FRAME_SIZE,
            CAULDRON_FRAME_SIZE,
            *camera.sprite_area(area),
        )

    @property
    def mouth(self) -> tuple[float, float]:
        """World position of the middle of the liquid's surface."""
        return self.rect.centerx, self.rect.bottom + CAULDRON_MOUTH_Y * CAULDRON_SCALE
