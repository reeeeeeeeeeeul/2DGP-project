"""Automatic customer movement, animation, random look, and random order."""

import ctypes
import math
import os
import random
from pathlib import Path

import pico2d

from camera import Camera
from character import PLAYER_SIZE
from customer_skins import SKIN_SPECS, CustomerSkin
from decoration import ART_PIXEL
from rect import Rect


CUSTOMER_SPEED = 80
ORDERS = ("a", "b", "c", "d", "e", "f")
SPEECH_FRAME_SIZE = 11
# Frames 0-6 open the bubble; frame 6 is empty and frame 7 (unused) has dots.
SPEECH_FRAME_COUNT = 7
SPEECH_FRAME_DURATION = 0.15
SPEECH_SCALE = 2
SPEECH_SIZE = SPEECH_FRAME_SIZE * SPEECH_SCALE
SPEECH_GAP = 2
# Vertical center of the order text, measured from the bubble's bottom.
SPEECH_TEXT_CENTER = 6 * SPEECH_SCALE
SPEECH_TEXT_SIZE = 12
SPEECH_TEXT_COLOR = (24, 20, 37)
# Korean/English font that ships with Pico2D.
FONT_PATH = Path(os.environ["PICO2D_DATA_PATH"]) / "ConsolaMalgun.ttf"
SPEECH_INDICATORS_PATH = (
    Path(__file__).parent
    / "tiny-speech-indicators"
    / "tiny-speech-indicators"
    / "speech_bubble_animation-11x11.png"
)


class Customer:
    """A customer who walks in from the right, orders, and leaves to the left.

    Each customer looks like a randomly chosen cat. The rect is the spot the
    customer stands on; the sprite is drawn with its feet on the bottom edge,
    centered horizontally. Customers enter and exit through the side walls.
    """

    def __init__(
        self,
        map_rect: Rect,
        display_scale: float,
        previous_order: str | None = None,
    ) -> None:
        self.skin = CustomerSkin(random.choice(SKIN_SPECS))
        self._animation = self.skin.walk_left
        self.rect = Rect(
            map_rect.right,
            map_rect.bottom,
            PLAYER_SIZE,
            PLAYER_SIZE,
        )
        self._path = [(map_rect.centerx - PLAYER_SIZE / 2, self.rect.bottom)]
        self._path_index = 0
        self._exit_x = map_rect.left - PLAYER_SIZE
        self.received = None
        self.is_leaving = False
        self.is_gone = False
        self.speech_image = pico2d.load_image(str(SPEECH_INDICATORS_PATH))
        self._speech_frame_index = 0
        self._speech_timer = 0.0
        # A new customer never repeats the order of the one before.
        self.order = random.choice(
            [order for order in ORDERS if order != previous_order]
        )
        self._font = pico2d.load_font(
            str(FONT_PATH),
            round(SPEECH_TEXT_SIZE * display_scale),
        )
        self.is_arrived = False

    def update(
        self,
        delta_time: float,
        map_rect: Rect,
        collision_rects: list[Rect],
    ) -> None:
        del map_rect, collision_rects
        if self._path_index < len(self._path):
            self._move_to_waypoint(delta_time)

        is_moving = self._path_index < len(self._path)
        if self.is_leaving:
            self.is_gone = not is_moving
        elif not is_moving:
            if not self.is_arrived:
                self._animation = self.skin.waiting
                self._animation.restart()
            self.is_arrived = True
            self._update_speech_indicator(delta_time)

        self._animation.update(delta_time)

    @property
    def is_waiting(self) -> bool:
        """Whether the customer is at the counter waiting for the order."""
        return self.is_arrived and not self.is_leaving

    def receive(self, item) -> None:
        """Take the finished order and start walking out to the left."""
        self.received = item
        self.is_leaving = True
        self._path = [(self._exit_x, self.rect.bottom)]
        self._path_index = 0
        self._animation = self.skin.walk_left
        self._animation.restart()

    @property
    def head_top(self) -> float:
        """The world y of the top of the head in the current animation."""
        return self.rect.bottom + self._animation.head_height * ART_PIXEL

    def draw(self, camera: Camera) -> None:
        self._animation.draw(camera, self.rect.centerx, self.rect.bottom)
        if self.is_waiting:
            self._draw_speech_indicator(camera)

    def _move_to_waypoint(self, delta_time: float) -> None:
        target_x, target_y = self._path[self._path_index]
        offset_x = target_x - self.rect.left
        offset_y = target_y - self.rect.bottom
        distance = math.hypot(offset_x, offset_y)
        step = CUSTOMER_SPEED * delta_time
        if step >= distance:
            self.rect.left, self.rect.bottom = target_x, target_y
            self._path_index += 1
        else:
            self.rect.left += offset_x / distance * step
            self.rect.bottom += offset_y / distance * step

    def _update_speech_indicator(self, delta_time: float) -> None:
        """Play the opening animation once and stay on the empty bubble."""
        if self._is_speech_open():
            return
        self._speech_timer += delta_time
        self._speech_frame_index = min(
            int(self._speech_timer / SPEECH_FRAME_DURATION),
            SPEECH_FRAME_COUNT - 1,
        )

    def _is_speech_open(self) -> bool:
        return self._speech_frame_index == SPEECH_FRAME_COUNT - 1

    def _draw_speech_indicator(self, camera: Camera) -> None:
        speech_rect = Rect(
            self.rect.centerx - SPEECH_SIZE / 2,
            self.head_top + SPEECH_GAP,
            SPEECH_SIZE,
            SPEECH_SIZE,
        )
        self.speech_image.clip_draw_to_origin(
            self._speech_frame_index * SPEECH_FRAME_SIZE,
            0,
            SPEECH_FRAME_SIZE,
            SPEECH_FRAME_SIZE,
            *camera.sprite_area(speech_rect),
        )
        if self._is_speech_open():
            self._draw_order(camera, speech_rect)

    def _draw_order(self, camera: Camera, speech_rect: Rect) -> None:
        x, y, width, _ = camera.sprite_area(speech_rect)
        text_width = ctypes.c_int()
        pico2d.TTF_SizeUTF8(
            self._font.font,
            self.order.encode("utf-8"),
            ctypes.byref(text_width),
            None,
        )
        # Font.draw takes the left edge and the vertical center of the text.
        self._font.draw(
            x + (width - text_width.value) / 2,
            y + SPEECH_TEXT_CENTER * camera.scale,
            self.order,
            SPEECH_TEXT_COLOR,
        )
