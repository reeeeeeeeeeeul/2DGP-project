"""Things other than raw ingredients that the player can carry."""

import pico2d

from camera import Camera
from decoration import ART_PIXEL
from rect import Rect


# Ingredients are shown as colored squares until they have sprites.
INGREDIENT_SIZE = 16
INGREDIENT_BORDER = 2
INGREDIENT_BORDER_COLOR = (43, 30, 47)


def draw_ingredient_square(
    camera: Camera,
    left: float,
    bottom: float,
    color: tuple[int, int, int],
) -> None:
    """Draw a bordered colored square; left and bottom are world units."""
    square = Rect(left, bottom, INGREDIENT_SIZE, INGREDIENT_SIZE)
    inner = Rect(
        square.left + INGREDIENT_BORDER,
        square.bottom + INGREDIENT_BORDER,
        square.width - INGREDIENT_BORDER * 2,
        square.height - INGREDIENT_BORDER * 2,
    )
    for rect, rect_color in ((square, INGREDIENT_BORDER_COLOR), (inner, color)):
        x, y, width, height = camera.sprite_area(rect)
        pico2d.draw_rectangle(
            x, y, x + width - 1, y + height - 1, *rect_color, filled=True
        )


def _draw_image_above(
    camera: Camera,
    image: pico2d.Image,
    centerx: float,
    bottom: float,
) -> None:
    width = image.w * ART_PIXEL
    height = image.h * ART_PIXEL
    image.draw_to_origin(
        *camera.sprite_area(Rect(centerx - width / 2, bottom, width, height))
    )


class EmptyBottle:
    """An empty glass bottle taken from the table."""

    def __init__(self, image: pico2d.Image) -> None:
        self.image = image

    def draw_above(self, camera: Camera, centerx: float, bottom: float) -> None:
        _draw_image_above(camera, self.image, centerx, bottom)


class Potion:
    """A bottle filled from the cauldron; remembers what went into it.

    It is drawn as a triangle tinted with the average ingredient color until
    potions have their own sprites.
    """

    def __init__(self, ingredients: list, image: pico2d.Image) -> None:
        self.ingredients = list(ingredients)
        self.image = image
        self.color = tuple(
            sum(ingredient.color[channel] for ingredient in self.ingredients)
            // len(self.ingredients)
            for channel in range(3)
        )

    def draw_above(self, camera: Camera, centerx: float, bottom: float) -> None:
        # The image is shared by every potion, so tint it only while drawing.
        pico2d.SDL_SetTextureColorMod(self.image.texture, *self.color)
        _draw_image_above(camera, self.image, centerx, bottom)
        pico2d.SDL_SetTextureColorMod(self.image.texture, 255, 255, 255)
