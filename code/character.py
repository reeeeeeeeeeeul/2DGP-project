"""Player character sprite, keyboard input, and movement."""

import pico2d

from camera import Camera
from decoration import ART_PIXEL
from hero_sprites import CHARACTER_HEIGHT, AnchoredAnimation, HeroSprites
from rect import Rect


# The player's rect is the area used for movement and collisions. The witch
# sprite is taller than it and is drawn with her feet on its bottom edge.
PLAYER_SIZE = 32
PLAYER_SPEED = 120
SLEEP_DELAY = 5.0
# Height of the strip at the bottom of the player's box that footprints block.
FEET_HEIGHT = 4
IDLE_FRAME_DURATION = 0.2
WALK_FRAME_DURATION = 0.1
MOVEMENT_KEYS = {
    pico2d.SDLK_w: (0, 1),
    pico2d.SDLK_a: (-1, 0),
    pico2d.SDLK_s: (0, -1),
    pico2d.SDLK_d: (1, 0),
    pico2d.SDLK_UP: (0, 1),
    pico2d.SDLK_LEFT: (-1, 0),
    pico2d.SDLK_DOWN: (0, -1),
    pico2d.SDLK_RIGHT: (1, 0),
}


class Character:
    """A controllable witch who can face up, down, left, and right."""

    def __init__(self, map_rect: Rect) -> None:
        self.sprites = HeroSprites(IDLE_FRAME_DURATION, WALK_FRAME_DURATION)
        self._facing = "down"
        self._animation: AnchoredAnimation = self.sprites.idle[self._facing]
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
        """The world y of the top of the witch's hat."""
        return self.rect.bottom + CHARACTER_HEIGHT * ART_PIXEL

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
        footprints: list[Rect] = (),
    ) -> None:
        """Move with the keys held.

        collision_rects block the player's whole box; footprints (small
        things on the floor) only block the player's feet.
        """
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
                footprints,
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
        self._animation.draw(camera, self.rect.centerx, self.rect.bottom)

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
            animations = self.sprites.sleep
        elif is_moving:
            animations = self.sprites.walk
        else:
            animations = self.sprites.idle
        animation = animations[self._facing]
        if animation is not self._animation:
            self._animation = animation
            self._animation.restart()
        else:
            self._animation.update(delta_time)

    def _move(
        self,
        move_x: float,
        move_y: float,
        collision_rects: list[Rect],
        footprints: list[Rect] = (),
    ) -> None:
        self.rect.left += move_x
        for wall in collision_rects:
            if self.rect.collides(wall):
                if move_x > 0:
                    self.rect.right = wall.left
                elif move_x < 0:
                    self.rect.left = wall.right
        for footprint in footprints:
            if self._feet.collides(footprint):
                if move_x > 0:
                    self.rect.right = footprint.left
                elif move_x < 0:
                    self.rect.left = footprint.right

        self.rect.bottom += move_y
        for wall in collision_rects:
            if self.rect.collides(wall):
                if move_y > 0:
                    self.rect.top = wall.bottom
                elif move_y < 0:
                    self.rect.bottom = wall.top
        for footprint in footprints:
            if self._feet.collides(footprint):
                if move_y > 0:
                    self.rect.bottom = footprint.bottom - FEET_HEIGHT
                elif move_y < 0:
                    self.rect.bottom = footprint.top

    @property
    def _feet(self) -> Rect:
        """The strip at the bottom of the player's box where the feet are."""
        return Rect(self.rect.left, self.rect.bottom, self.rect.width, FEET_HEIGHT)
