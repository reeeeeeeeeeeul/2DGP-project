"""Things other than raw ingredients that the player can carry."""

import pico2d

from camera import Camera
from decoration import ART_PIXEL
from rect import Rect
from recipes import POTION_FRAME_SIZE, bow_path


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


# Where a ribbon bow sits on a potion: its bottom-left corner in potion
# frame pixels from the frame's bottom-left (around the bottle's neck).
BOW_POSITION = (10, 17)
_bow_images: dict[str, pico2d.Image] = {}


def bow_image(color: str) -> pico2d.Image:
    if color not in _bow_images:
        _bow_images[color] = pico2d.load_image(str(bow_path(color)))
    return _bow_images[color]


def draw_potion(
    camera: Camera,
    sheet: pico2d.Image,
    potion: int,
    ribbon: str | None,
    centerx: float,
    bottom: float,
) -> None:
    """Draw a potion (and its ribbon bow, if tied) at world coordinates."""
    size = POTION_FRAME_SIZE * ICON_PIXEL
    left = centerx - size / 2
    sheet.clip_draw_to_origin(
        potion * POTION_FRAME_SIZE, 0, POTION_FRAME_SIZE, POTION_FRAME_SIZE,
        *camera.sprite_area(Rect(left, bottom, size, size)),
    )
    if ribbon is not None:
        bow = bow_image(ribbon)
        bow_x, bow_y = BOW_POSITION
        bow.draw_to_origin(*camera.sprite_area(Rect(
            left + bow_x * ICON_PIXEL,
            bottom + bow_y * ICON_PIXEL,
            bow.w * ICON_PIXEL,
            bow.h * ICON_PIXEL,
        )))


class Potion:
    """A bottle filled from the cauldron; remembers what went into it."""

    def __init__(self, ingredients: list, potion: int, sheet: pico2d.Image) -> None:
        self.ingredients = list(ingredients)
        # Index of the recipe (and of the frame in the potion sheet).
        self.potion = potion
        self.sheet = sheet
        # Color of the ribbon tied around the neck in round 3, if any.
        self.ribbon: str | None = None

    def draw_above(self, camera: Camera, centerx: float, bottom: float) -> None:
        draw_potion(camera, self.sheet, self.potion, self.ribbon, centerx, bottom)
