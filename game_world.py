"""Game state and rendering for the workshop scene."""

import pico2d

from camera import Camera
from character import Character
from customer import Customer
from decoration import ART_PIXEL
from map import WorkshopMap


BACKGROUND_COLOR = (27, 33, 30)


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

    def handle_event(self, event: pico2d.Event) -> None:
        self.character.handle_event(event)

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
        self.workshop_map.draw(self.camera)
        self.character.draw(self.camera)
        self.workshop_map.draw_foreground(self.camera)
        self.customer.draw(self.camera)
