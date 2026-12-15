"""Automatic customer movement, animation, random look, and random order."""

import math
import random

import pico2d

import sounds
from camera import Camera
from character import PLAYER_SIZE
from customer_skins import SKIN_SPECS, CustomerSkin
from carried_items import ICON_PIXEL, Potion, draw_potion
from decoration import ART_PIXEL, CUSTOM_ROOT, INTERIOR_ROOT
from patience_bubble import bubble_frame
from recipes import POTION_FRAME_SIZE, POTION_SHEET_PATH, RECIPES, RIBBON_COLORS
from rect import Rect


CUSTOMER_SPEED = 80
UI_ROOT = INTERIOR_ROOT / "08_UI"
ORDER_BUBBLE_PATH = CUSTOM_ROOT / "order_bubble.png"
# Where the middle of the ordered potion goes, in bubble pixels from the
# bubble's bottom-left corner.
ORDER_POTION_CENTER = (10, 14)
HEART_PATH = UI_ROOT / "Emotes" / "emote_heart.png"
ANGRY_PATH = UI_ROOT / "Emotes" / "emote_angry.png"
# Shown instead of the heart when the right potion comes at the last moment.
SMILE_PATH = CUSTOM_ROOT / "emote_smile.png"
BUBBLE_GAP = 2
# How far left of the head each bubble's left edge is, so its tail points
# down at the head. The order bubble's tail is at its bottom-right (keeping
# the bubble clear of the counter bell); the emotes' tails are bottom-left.
ORDER_BUBBLE_OFFSET_X = 37
EMOTE_OFFSET_X = 6
# Seconds a customer waits at the counter before leaving angry (unless the
# round gives a different time).
PATIENCE = 20.0
# In the last seconds the bubble turns a stronger red and shakes.
URGENT_TIME = 5.0
SHAKE_PERIOD = 0.08
SHAKE_DISTANCE = ART_PIXEL


class Customer:
    """A customer who walks in from the right, orders, and leaves to the left.

    The order is one of the recipe potions, shown in a speech bubble. When
    served, the customer leaves with a heart if the potion is right and an
    angry face if not.

    Each customer looks like a randomly chosen cat. The rect is the spot the
    customer stands on; the sprite is drawn with its feet on the bottom edge,
    centered horizontally. Customers enter and exit through the side walls.
    """

    def __init__(
        self,
        map_rect: Rect,
        previous_order: int | None = None,
        patience: float = PATIENCE,
        wants_ribbon: bool = False,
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
        self.is_satisfied = False
        # Got the right potion with time to spare (and left with a heart).
        self.is_delighted = False
        self.is_leaving = False
        self.is_gone = False
        # A new customer never repeats the order of the one before.
        self.order = random.choice(
            [potion for potion in range(len(RECIPES)) if potion != previous_order]
        )
        self.patience = patience
        self.time_left = patience
        # In round 3 the potion must also come tied with this ribbon color.
        self.ribbon = random.choice(RIBBON_COLORS) if wants_ribbon else None
        self.potion_sheet = pico2d.load_image(str(POTION_SHEET_PATH))
        self.reaction_image = None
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
                sounds.play("arrive")
            self.is_arrived = True
            self.time_left = max(self.time_left - delta_time, 0.0)
            if self.time_left == 0:
                # Waited too long: storm out as if given the wrong potion.
                self.receive(None)

        self._animation.update(delta_time)

    @property
    def is_urgent(self) -> bool:
        return self.is_waiting and self.time_left <= URGENT_TIME

    @property
    def is_waiting(self) -> bool:
        """Whether the customer is at the counter waiting for the order."""
        return self.is_arrived and not self.is_leaving

    def receive(self, item) -> None:
        """Take a potion, react to it, and start walking out to the left."""
        self.received = item
        self.is_satisfied = (
            isinstance(item, Potion)
            and item.potion == self.order
            and (self.ribbon is None or item.ribbon == self.ribbon)
        )
        self.is_delighted = self.is_satisfied and self.time_left > URGENT_TIME
        if not self.is_satisfied:
            reaction, sound = ANGRY_PATH, "angry"
        elif self.time_left <= URGENT_TIME:
            # Right potion, but it was a close call.
            reaction, sound = SMILE_PATH, "okay"
        else:
            reaction, sound = HEART_PATH, "happy"  # Delighted.
        sounds.play(sound)
        self.reaction_image = pico2d.load_image(str(reaction))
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
            self._draw_order(camera)
        elif self.reaction_image is not None:
            self._draw_bubble(camera, self.reaction_image, EMOTE_OFFSET_X)

    def _draw_bubble(
        self,
        camera: Camera,
        image: pico2d.Image,
        offset_x: float,
        shake: float = 0.0,
    ) -> Rect:
        """Draw a speech bubble image above the head and return its area."""
        width, height = image.w * ART_PIXEL, image.h * ART_PIXEL
        area = Rect(
            self.rect.centerx - offset_x + shake,
            self.head_top + BUBBLE_GAP,
            width,
            height,
        )
        image.draw_to_origin(*camera.sprite_area(area))
        return area

    def _draw_order(self, camera: Camera) -> None:
        """Draw the bubble with the ordered potion inside it.

        The bubble fills with red clockwise as the waiting time is used up.
        """
        image = bubble_frame(
            ORDER_BUBBLE_PATH, 1.0 - self.time_left / self.patience, self.is_urgent
        )
        shake = 0.0
        if self.is_urgent:
            # Jump from side to side to look impatient.
            phase = int(self.time_left / SHAKE_PERIOD) % 2
            shake = SHAKE_DISTANCE if phase else -SHAKE_DISTANCE
        bubble = self._draw_bubble(camera, image, ORDER_BUBBLE_OFFSET_X, shake)
        size = POTION_FRAME_SIZE * ICON_PIXEL
        center_x, center_y = ORDER_POTION_CENTER
        draw_potion(
            camera,
            self.potion_sheet,
            self.order,
            self.ribbon,
            bubble.left + center_x * ART_PIXEL,
            bubble.bottom + center_y * ART_PIXEL - size / 2,
        )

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
