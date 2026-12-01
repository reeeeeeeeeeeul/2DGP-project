"""Objects the player can use with the E key."""

import ctypes
from pathlib import Path

import pico2d

from camera import Camera
from carried_items import EmptyBottle, Potion, draw_icon
from decoration import ART_PIXEL, Decoration
from recipes import POTION_SHEET_PATH, brew, ingredient_icon_path
from rect import Rect
from sprite_mask import AlphaMask


OUTLINE_COLOR = (255, 255, 255, 255)
# Each potion takes exactly this many ingredients.
CAULDRON_CAPACITY = 2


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
    """Decorations the player uses as one object; all are outlined in focus.

    Most objects are a single decoration, but a group (such as the bottles on
    the table) can act as one object.
    """

    # Extra reach (world units) for objects that are hard to get close to.
    reach_bonus = 0

    def __init__(self, *decorations: Decoration) -> None:
        self.decorations = list(decorations)
        self._outline_images = {
            id(decoration): load_outline_image(
                decoration.path, decoration.frame_width
            )
            for decoration in self.decorations
        }
        left = min(decoration.rect.left for decoration in self.decorations)
        bottom = min(decoration.rect.bottom for decoration in self.decorations)
        right = max(decoration.rect.right for decoration in self.decorations)
        top = max(decoration.rect.top for decoration in self.decorations)
        # The area covering every decoration, used to measure reach.
        self.rect = Rect(left, bottom, right - left, top - bottom)

    def can_use(self, held: "Carried | None") -> bool:
        raise NotImplementedError

    def use(self, held: "Carried | None") -> "Carried | None":
        """Use the object and return what the player holds afterwards."""
        raise NotImplementedError

    def draw_outline(self, camera: Camera, decoration: Decoration) -> None:
        """Draw the white outline of one of this object's decorations."""
        rect = decoration.rect
        self._outline_images[id(decoration)].draw_to_origin(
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
    """Gives one ingredient; the held ingredient can also be put back here."""

    def __init__(self, ingredient: str, decoration: Decoration) -> None:
        super().__init__(decoration)
        self.ingredient = ingredient
        self.icon = pico2d.load_image(str(ingredient_icon_path(ingredient)))

    def can_use(self, held: "Carried | None") -> bool:
        return held is None or held is self

    def use(self, held: "Carried | None") -> "Carried | None":
        return self if held is None else None

    def draw_above(self, camera: Camera, centerx: float, bottom: float) -> None:
        """Draw the ingredient as carried above someone's head."""
        draw_icon(camera, self.icon, centerx, bottom)


# Anything the player can hold.
Carried = IngredientSource | EmptyBottle | Potion


class IngredientInput(Interactable):
    """The cauldron: takes up to two ingredients, then fills a bottle.

    When the second ingredient goes in, the potion they make is decided and
    the liquid changes to its color.
    """

    def __init__(self, cauldron) -> None:
        super().__init__(cauldron)
        self.cauldron = cauldron
        self.contents: list[IngredientSource] = []
        self.potion_sheet = pico2d.load_image(str(POTION_SHEET_PATH))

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
            potion = Potion(self.contents, self.cauldron.potion, self.potion_sheet)
            self.contents.clear()
            self.cauldron.potion = None
            return potion
        self.contents.append(held)
        if self.is_full:
            self.cauldron.potion = brew([item.ingredient for item in self.contents])
        return None


class BottleSource(Interactable):
    """Empty bottles on the table; one can be taken once the cauldron is full."""

    def __init__(self, bottles: list[Decoration], cauldron: IngredientInput) -> None:
        super().__init__(*bottles)
        self.cauldron = cauldron
        # The bottle carried looks like the first bottle of the group.
        self.bottle = EmptyBottle(bottles[0].image)

    def can_use(self, held: Carried | None) -> bool:
        return held is None and self.cauldron.is_full

    def use(self, held: Carried | None) -> Carried | None:
        del held
        return self.bottle


class RibbonStation(Interactable):
    """The ribbons on the table (round 3): tie one around a finished potion.

    Using it does not change what is held; the game opens a color picker and
    ties the chosen ribbon around the held potion.
    """

    # The ribbons are thin strips set back on the table; let them be used
    # from beside the table, not only from right below them.
    reach_bonus = 14

    def __init__(self, ribbons: list[Decoration]) -> None:
        super().__init__(*ribbons)

    def can_use(self, held: Carried | None) -> bool:
        return isinstance(held, Potion)

    def use(self, held: Carried | None) -> Carried | None:
        return held


class DeliveryBell(Interactable):
    """The counter bell: ringing it hands the held potion to the customer.

    The game world keeps customer pointed at whoever is in line.
    """

    def __init__(self, decoration: Decoration) -> None:
        super().__init__(decoration)
        self.customer = None

    def can_use(self, held: Carried | None) -> bool:
        return (
            isinstance(held, Potion)
            and self.customer is not None
            and self.customer.is_waiting
        )

    def use(self, held: Carried | None) -> Carried | None:
        self.customer.receive(held)
        return None


class Disposal(Interactable):
    """Destroys whatever the player is holding."""

    def can_use(self, held: Carried | None) -> bool:
        return held is not None

    def use(self, held: Carried | None) -> Carried | None:
        del held
        return None
