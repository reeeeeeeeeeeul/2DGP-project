"""Animated cauldron furniture."""

from pathlib import Path

import pico2d

from camera import Camera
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


class Cauldron:
    """A centered, animated cauldron with a smaller collision area."""

    def __init__(self, map_rect: Rect, top: float) -> None:
        self.path = CAULDRON_PATH
        self.image = pico2d.load_image(str(CAULDRON_PATH))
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

    def update(self, delta_time: float) -> None:
        self.frame_timer += delta_time
        while self.frame_timer >= CAULDRON_FRAME_DURATION:
            self.frame_timer -= CAULDRON_FRAME_DURATION
            self.frame_index = (self.frame_index + 1) % CAULDRON_FRAME_COUNT

    def draw(self, camera: Camera) -> None:
        self.image.clip_draw_to_origin(
            self.frame_index * CAULDRON_FRAME_SIZE,
            0,
            CAULDRON_FRAME_SIZE,
            CAULDRON_FRAME_SIZE,
            *camera.sprite_area(self.rect),
        )
