"""Game state and rendering for the workshop scene."""

import math

import pico2d

from camera import Camera
from character import Character
from customer import Customer
from decoration import ART_PIXEL
from interactable import IngredientSource, Interactable
from map import PLAYER_START, WorkshopMap
from rect import Rect


BACKGROUND_COLOR = (27, 33, 30)
# Largest distance from the player's center to the edge of an object at
# which the object can be used.
INTERACTION_REACH = 20
# Ingredients are shown as colored squares until they have sprites.
INGREDIENT_SIZE = 16
INGREDIENT_BORDER = 2
INGREDIENT_BORDER_COLOR = (43, 30, 47)
INGREDIENT_SPACING = 2
HELD_ITEM_GAP = 4
CAULDRON_CONTENTS_GAP = 2


def _distance_to_rect(x: float, y: float, rect: Rect) -> float:
    """Distance from a point to the nearest point of rect (0 if inside)."""
    dx = max(rect.left - x, 0, x - rect.right)
    dy = max(rect.bottom - y, 0, y - rect.top)
    return math.hypot(dx, dy)


class GameWorld:
    """Owns the map and characters and coordinates their updates."""

    def __init__(self, canvas_width: int, canvas_height: int) -> None:
        self.canvas_width = canvas_width
        self.canvas_height = canvas_height
        self.workshop_map = WorkshopMap()
        self.camera = Camera(
            self.workshop_map.view_rect,
            canvas_width,
            canvas_height,
            ART_PIXEL,
        )
        self.character = Character(self.workshop_map.rect)
        self.character.rect.left, self.character.rect.bottom = PLAYER_START
        self.customer = Customer(self.workshop_map.rect, self.camera.scale)
        self.held_item: IngredientSource | None = None
        self.focused: Interactable | None = None

    def handle_event(self, event: pico2d.Event) -> None:
        self.character.handle_event(event)
        if event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_e:
            self._interact()

    def _interact(self) -> None:
        """Use the focused object, e.g. take, put back, or burn an ingredient."""
        if self.focused is not None:
            self.held_item = self.focused.use(self.held_item)

    def _find_focus(self) -> Interactable | None:
        """Return the object the player would use with E, if any.

        Of the objects within reach, only the one whose center is nearest is
        considered, so neighbors packed closely together never both light up.
        It is returned only if it can be used with what the player holds.
        """
        player = self.character.rect
        nearest = None
        nearest_distance = math.inf
        for item in self.workshop_map.interactables:
            if _distance_to_rect(player.centerx, player.centery, item.rect) > (
                INTERACTION_REACH
            ):
                continue
            distance = math.hypot(
                item.rect.centerx - player.centerx,
                item.rect.centery - player.centery,
            )
            if distance < nearest_distance:
                nearest, nearest_distance = item, distance
        if nearest is None or not nearest.can_use(self.held_item):
            return None
        return nearest

    def update(self, delta_time: float) -> None:
        self.workshop_map.update(delta_time)
        self.character.update(
            delta_time,
            self.workshop_map.rect,
            self.workshop_map.collision_rects,
        )
        self.customer.update(
            delta_time,
            self.workshop_map.rect,
            self.workshop_map.collision_rects,
        )
        self.focused = self._find_focus()

    def draw(self) -> None:
        pico2d.clear_canvas()
        pico2d.draw_rectangle(
            0,
            0,
            self.canvas_width - 1,
            self.canvas_height - 1,
            *BACKGROUND_COLOR,
            filled=True,
        )
        self.workshop_map.draw(self.camera, [self.character], self.focused)
        self.workshop_map.draw_foreground(self.camera)
        self.customer.draw(self.camera)
        self._draw_cauldron_contents()
        if self.held_item is not None:
            self._draw_ingredient_row(
                [self.held_item],
                self.character.rect.centerx,
                self.character.head_top + HELD_ITEM_GAP,
            )

    def _draw_cauldron_contents(self) -> None:
        """Show what has been put in the cauldron as squares above it."""
        cauldron_rect = self.workshop_map.cauldron.rect
        self._draw_ingredient_row(
            self.workshop_map.cauldron_input.contents,
            cauldron_rect.centerx,
            cauldron_rect.top + CAULDRON_CONTENTS_GAP,
        )

    def _draw_ingredient_row(
        self,
        ingredients: list[IngredientSource],
        centerx: float,
        bottom: float,
    ) -> None:
        """Draw ingredients as a row of colored squares centered on centerx."""
        row_width = (
            len(ingredients) * (INGREDIENT_SIZE + INGREDIENT_SPACING)
            - INGREDIENT_SPACING
        )
        left = centerx - row_width / 2
        for ingredient in ingredients:
            square = Rect(left, bottom, INGREDIENT_SIZE, INGREDIENT_SIZE)
            inner = Rect(
                square.left + INGREDIENT_BORDER,
                square.bottom + INGREDIENT_BORDER,
                square.width - INGREDIENT_BORDER * 2,
                square.height - INGREDIENT_BORDER * 2,
            )
            for rect, color in (
                (square, INGREDIENT_BORDER_COLOR),
                (inner, ingredient.color),
            ):
                x, y, width, height = self.camera.sprite_area(rect)
                pico2d.draw_rectangle(
                    x, y, x + width - 1, y + height - 1, *color, filled=True
                )
            left += INGREDIENT_SIZE + INGREDIENT_SPACING
