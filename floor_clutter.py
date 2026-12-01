"""Piles of books and odds and ends left on the floor to get in the way."""

from camera import Camera
from character import PLAYER_SIZE
from decoration import Decoration
from rect import Rect


# The player's whole sprite collides, so a pile blocks the feet from a little
# in front of its base up to this far behind the base (world units).
FEET_GAP_FRONT = 6
FEET_GAP_BACK = 4
# Narrower than the pile, as the player sprite is narrower than its box.
SIDE_INSET = 8
# Tall things (like a potted fern) only block where they stand on the floor,
# so the player can walk close behind them; this is that depth at most.
MAX_FLOOR_DEPTH = 20


class FloorClutter:
    """A few small decorations on the floor that block the way as one pile."""

    def __init__(self, items: list[Decoration]) -> None:
        self.items = items
        left = min(item.rect.left for item in items)
        bottom = min(item.rect.bottom for item in items)
        right = max(item.rect.right for item in items)
        top = max(item.rect.top for item in items)
        self.rect = Rect(left, bottom, right - left, top - bottom)
        # The player's feet stop just in front of the pile and can stand a
        # little way into its back, so they can pass close behind it. A box
        # blocks feet from (its bottom - PLAYER_SIZE) up to its top; low piles
        # get the smallest box, which blocks a bit more than their depth.
        feet_low = bottom - FEET_GAP_FRONT
        feet_high = min(top - FEET_GAP_BACK, bottom + MAX_FLOOR_DEPTH)
        self.collision_rect = Rect(
            left + SIDE_INSET,
            feet_low + PLAYER_SIZE,
            self.rect.width - SIDE_INSET * 2,
            max(feet_high - feet_low - PLAYER_SIZE, 1),
        )

    def update(self, delta_time: float) -> None:
        for item in self.items:
            item.update(delta_time)

    def draw(self, camera: Camera) -> None:
        # Items further back are drawn first.
        for item in sorted(self.items, key=lambda item: -item.rect.bottom):
            item.draw(camera)
