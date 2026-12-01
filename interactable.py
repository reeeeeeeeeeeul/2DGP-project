"""Objects the player can use with the E key."""

import ctypes
from pathlib import Path

import pico2d

from camera import Camera
from carried_items import EmptyBottle, Potion, draw_ingredient_square, INGREDIENT_SIZE
from decoration import ART_PIXEL, CUSTOM_ROOT, Decoration
from rect import Rect
from sprite_mask import AlphaMask


OUTLINE_COLOR = (255, 255, 255, 255)
# Each potion takes exactly this many ingredients.
CAULDRON_CAPACITY = 2
POTION_IMAGE_PATH = CUSTOM_ROOT / "potion_placeholder.png"


def load_outline_image(path: Path, frame_width: int) -> pico2d.Image:
    """Return an image of a one-pixel ring around the opaque pixels of path.

    Only the first frame_width columns (the first animation frame) are used.
    The ring image is one pixel larger than the frame on every side.
    """
    mask = AlphaMask(path)
    width, height = frame_width, mask.height

    def is_opaque(x: int, y: int) -> bool:
        return x < width and mask.is_opaque(x, y)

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
    pico2d.SDL_FreeSurface(ring)
    return pico2d.pico2d.Image(texture)


class Interactable:
    """A decoration the player can use; it shows a white outline in focus."""

    def __init__(self, decoration: Decoration) -> None:
        self.decoration = decoration
        self.outline_image = load_outline_image(
            decoration.path, decoration.frame_width
        )

    @property
    def rect(self) -> Rect:
        return self.decoration.rect

    def can_use(self, held: "Carried | None") -> bool:
        raise NotImplementedError

    def use(self, held: "Carried | None") -> "Carried | None":
        """Use the object and return what the player holds afterwards."""
        raise NotImplementedError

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


class IngredientSource(Interactable):
    """Gives one ingredient; the held ingredient can also be put back here.

    The color stands in for the ingredient until it has its own sprite.
    """

    def __init__(
        self,
        ingredient: str,
        decoration: Decoration,
        color: tuple[int, int, int],
    ) -> None:
        super().__init__(decoration)
        self.ingredient = ingredient
        self.color = color

    def can_use(self, held: "Carried | None") -> bool:
        return held is None or held is self

    def use(self, held: "Carried | None") -> "Carried | None":
        return self if held is None else None

    def draw_above(self, camera: Camera, centerx: float, bottom: float) -> None:
        """Draw the ingredient as carried above someone's head."""
        draw_ingredient_square(
            camera, centerx - INGREDIENT_SIZE / 2, bottom, self.color
        )


# Anything the player can hold.
Carried = IngredientSource | EmptyBottle | Potion


class IngredientInput(Interactable):
    """The cauldron: takes up to two ingredients, then fills a bottle."""

    def __init__(self, decoration: Decoration) -> None:
        super().__init__(decoration)
        self.contents: list[IngredientSource] = []
        self.potion_image = pico2d.load_image(str(POTION_IMAGE_PATH))

    @property
    def is_full(self) -> bool:
        return len(self.contents) >= CAULDRON_CAPACITY

    def can_use(self, held: Carried | None) -> bool:
        if isinstance(held, IngredientSource):
            return not self.is_full
        if isinstance(held, EmptyBottle):
            return self.is_full
        return False

    def use(self, held: Carried | None) -> Carried | None:
        if isinstance(held, EmptyBottle):
            potion = Potion(self.contents, self.potion_image)
            self.contents.clear()
            return potion
        self.contents.append(held)
        return None


class BottleSource(Interactable):
    """An empty bottle on the table; it can be taken once the cauldron is full."""

    def __init__(self, decoration: Decoration, cauldron: IngredientInput) -> None:
        super().__init__(decoration)
        self.cauldron = cauldron
        self.bottle = EmptyBottle(decoration.image)

    def can_use(self, held: Carried | None) -> bool:
        return held is None and self.cauldron.is_full

    def use(self, held: Carried | None) -> Carried | None:
        del held
        return self.bottle


class Disposal(Interactable):
    """Destroys whatever the player is holding."""

    def can_use(self, held: Carried | None) -> bool:
        return held is not None

    def use(self, held: Carried | None) -> Carried | None:
        del held
        return None
