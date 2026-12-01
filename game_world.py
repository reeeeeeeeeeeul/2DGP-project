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
HELD_ITEM_SIZE = 16
HELD_ITEM_GAP = 4
HELD_ITEM_BORDER = 2
HELD_ITEM_BORDER_COLOR = (43, 30, 47)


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
        self._draw_held_item()

    def _draw_held_item(self) -> None:
        """Show the held ingredient as a colored square above the player."""
        if self.held_item is None:
            return
        square = Rect(
            self.character.rect.centerx - HELD_ITEM_SIZE / 2,
            self.character.head_top + HELD_ITEM_GAP,
            HELD_ITEM_SIZE,
            HELD_ITEM_SIZE,
        )
        inner = Rect(
            square.left + HELD_ITEM_BORDER,
            square.bottom + HELD_ITEM_BORDER,
            square.width - HELD_ITEM_BORDER * 2,
            square.height - HELD_ITEM_BORDER * 2,
        )
        for rect, color in (
            (square, HELD_ITEM_BORDER_COLOR),
            (inner, self.held_item.color),
        ):
            x, y, width, height = self.camera.sprite_area(rect)
            pico2d.draw_rectangle(
                x, y, x + width - 1, y + height - 1, *color, filled=True
            )
