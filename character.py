"""Player character sprite, keyboard input, and movement."""

from pathlib import Path

import pico2d

from camera import Camera
from rect import Rect


PLAYER_SIZE = 32
PLAYER_SPEED = 120
FRAME_SIZE = 16
FRAME_COUNT = 8
IDLE_FRAME_COUNT = 3
SLEEP_FRAME = 3
SLEEP_DELAY = 5.0
WALK_FRAME_START = 4
# How far the head drops in each animation frame, in sprite sheet pixels.
HEAD_DROPS = (0, 1, 0, 0, 1, 0, 1, 0)
ANIMATION_FRAME_DURATION = 0.1
CHARACTER_SHEET_PATH = Path(__file__).parent / "16x16-character-8D-template.png"
MOVEMENT_KEYS = {
    pico2d.SDLK_w: (0, 1),
    pico2d.SDLK_a: (-1, 0),
    pico2d.SDLK_s: (0, -1),
    pico2d.SDLK_d: (1, 0),
}
# Row numbers count from the top of the sprite sheet.
FACING_ROWS = {
    "down": 0,
    "down_left": 1,
    "left": 2,
    "up_left": 3,
    "up": 4,
    "up_right": 5,
    "right": 6,
    "down_right": 7,
}


class Character:
    """A controllable 16x16 character displayed at the game's pixel scale."""

    def __init__(self, map_rect: Rect) -> None:
        self.image = pico2d.load_image(str(CHARACTER_SHEET_PATH))
        self._facing = "down"
        self._animation_frame = 0
        self._animation_timer = 0.0
        self._is_moving = False
        self._inactive_time = 0.0
        self.rect = Rect(
            map_rect.centerx - PLAYER_SIZE / 2,
            map_rect.centery - PLAYER_SIZE / 2,
            PLAYER_SIZE,
            PLAYER_SIZE,
        )
        self._pressed_keys: list[int] = []

    @property
    def head_top(self) -> float:
        """The world y of the top of the head in the current frame."""
        drop = HEAD_DROPS[self._animation_frame] * PLAYER_SIZE / FRAME_SIZE
        return self.rect.top - drop

    def handle_event(self, event: pico2d.Event) -> None:
        if event.key not in MOVEMENT_KEYS:
            return
        if event.key in self._pressed_keys:
            self._pressed_keys.remove(event.key)
        if event.type == pico2d.SDL_KEYDOWN:
            self._pressed_keys.append(event.key)

    def update(
        self,
        delta_time: float,
        map_rect: Rect,
        collision_rects: list[Rect],
    ) -> None:
        direction_x, direction_y = self._get_direction()
        is_moving = direction_x != 0 or direction_y != 0
        if is_moving:
            self._inactive_time = 0.0
            self._update_facing(direction_x, direction_y)
            distance = PLAYER_SPEED * delta_time
            self._move(
                direction_x * distance,
                direction_y * distance,
                collision_rects,
            )
        else:
            self._inactive_time += delta_time

        self.rect.clamp_inside(map_rect)
        self._update_animation(
            delta_time,
            is_moving,
            self._inactive_time >= SLEEP_DELAY,
        )

    def draw(self, camera: Camera) -> None:
        # Pico2D clips from the bottom of the image.
        clip_bottom = self.image.h - (FACING_ROWS[self._facing] + 1) * FRAME_SIZE
        self.image.clip_draw_to_origin(
            self._animation_frame * FRAME_SIZE,
            clip_bottom,
            FRAME_SIZE,
            FRAME_SIZE,
            *camera.sprite_area(self.rect),
        )

    def _get_direction(self) -> tuple[int, int]:
        if not self._pressed_keys:
            return (0, 0)
        return MOVEMENT_KEYS[self._pressed_keys[-1]]

    def _update_facing(self, direction_x: float, direction_y: float) -> None:
        if direction_x < 0:
            self._facing = "left"
        elif direction_x > 0:
            self._facing = "right"
        elif direction_y > 0:
            self._facing = "up"
        else:
            self._facing = "down"

    def _update_animation(
        self,
        delta_time: float,
        is_moving: bool,
        is_sleeping: bool,
    ) -> None:
        if is_sleeping:
            self._animation_frame = SLEEP_FRAME
            self._animation_timer = 0.0
            return

        animation_start = WALK_FRAME_START if is_moving else 0
        animation_count = (
            FRAME_COUNT - WALK_FRAME_START if is_moving else IDLE_FRAME_COUNT
        )
        if is_moving != self._is_moving:
            self._animation_frame = animation_start
            self._animation_timer = 0.0
            self._is_moving = is_moving
        else:
            self._animation_timer += delta_time

        while self._animation_timer >= ANIMATION_FRAME_DURATION:
            self._animation_timer -= ANIMATION_FRAME_DURATION
            self._animation_frame = (
                animation_start
                + (self._animation_frame - animation_start + 1) % animation_count
            )

    def _move(
        self,
        move_x: float,
        move_y: float,
        collision_rects: list[Rect],
    ) -> None:
        self.rect.left += move_x
        for wall in collision_rects:
            if self.rect.collides(wall):
                if move_x > 0:
                    self.rect.right = wall.left
                elif move_x < 0:
                    self.rect.left = wall.right

        self.rect.bottom += move_y
        for wall in collision_rects:
            if self.rect.collides(wall):
                if move_y > 0:
                    self.rect.top = wall.bottom
                elif move_y < 0:
                    self.rect.bottom = wall.top
