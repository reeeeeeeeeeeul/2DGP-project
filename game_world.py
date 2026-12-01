"""Game state and rendering for the workshop scene."""

import math

import pico2d

from camera import Camera
from character import Character
from customer import Customer
from decoration import ART_PIXEL
from interactable import Interactable
from map import WorkshopMap
from rect import Rect


BACKGROUND_COLOR = (27, 33, 30)
# Largest distance between the player's center and an object's center at
# which the object can be used.
INTERACTION_RANGE = 44
HELD_ITEM_SIZE = 16
HELD_ITEM_GAP = 4
HELD_ITEM_BORDER = 2
HELD_ITEM_BORDER_COLOR = (43, 30, 47)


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
        self.customer = Customer(self.workshop_map.rect, self.camera.scale)
        self.held_item: Interactable | None = None
        self.focused: Interactable | None = None

    def handle_event(self, event: pico2d.Event) -> None:
        self.character.handle_event(event)
        if event.type == pico2d.SDL_KEYDOWN and event.key == pico2d.SDLK_e:
            self._interact()

    def _interact(self) -> None:
        """Take an ingredient, or put the held one back where it came from."""
        if self.focused is None:
            return
        if self.held_item is None:
            self.held_item = self.focused
        elif self.held_item is self.focused:
            self.held_item = None

    def _find_focus(self) -> Interactable | None:
        """Return the closest usable object within reach, if any.

        While something is held, only its source can be used (to put it back).
        """
        player = self.character.rect
        nearest = None
        nearest_distance = INTERACTION_RANGE
        for item in self.workshop_map.interactables:
            distance = math.hypot(
                item.rect.centerx - player.centerx,
                item.rect.centery - player.centery,
            )
            if distance <= nearest_distance:
                nearest, nearest_distance = item, distance
        if self.held_item is not None and nearest is not self.held_item:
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
        self.workshop_map.draw(self.camera, self.focused)
        self.character.draw(self.camera)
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
