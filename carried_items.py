"""Things other than raw ingredients that the player can carry."""

import pico2d

from camera import Camera
from decoration import ART_PIXEL
from rect import Rect
from recipes import POTION_FRAME_SIZE


# Ingredient icons and potions are finer than the room's pixel art: one
# image pixel is one world unit (half an art pixel).
ICON_PIXEL = 1


def _draw_image_above(
    camera: Camera,
    image: pico2d.Image,
    centerx: float,
    bottom: float,
    pixel: float = ART_PIXEL,
) -> None:
    width = image.w * pixel
    height = image.h * pixel
    image.draw_to_origin(
        *camera.sprite_area(Rect(centerx - width / 2, bottom, width, height))
    )


def draw_icon(camera: Camera, image: pico2d.Image, centerx: float, bottom: float) -> None:
    """Draw an ingredient icon; centerx and bottom are world units."""
    _draw_image_above(camera, image, centerx, bottom, ICON_PIXEL)


class EmptyBottle:
    """An empty glass bottle taken from the table."""

    def __init__(self, image: pico2d.Image) -> None:
        self.image = image

    def draw_above(self, camera: Camera, centerx: float, bottom: float) -> None:
        _draw_image_above(camera, self.image, centerx, bottom)


class Potion:
    """A bottle filled from the cauldron; remembers what went into it."""

    def __init__(self, ingredients: list, potion: int, sheet: pico2d.Image) -> None:
        self.ingredients = list(ingredients)
        # Index of the recipe (and of the frame in the potion sheet).
        self.potion = potion
        self.sheet = sheet

    def draw_above(self, camera: Camera, centerx: float, bottom: float) -> None:
        size = POTION_FRAME_SIZE * ICON_PIXEL
        self.sheet.clip_draw_to_origin(
            self.potion * POTION_FRAME_SIZE, 0, POTION_FRAME_SIZE, POTION_FRAME_SIZE,
            *camera.sprite_area(Rect(centerx - size / 2, bottom, size, size)),
        )
