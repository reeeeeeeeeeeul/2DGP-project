"""Piles of books and odds and ends left on the floor to get in the way."""

from camera import Camera
from character import FEET_HEIGHT
from decoration import Decoration
from rect import Rect


# A pile blocks the player's feet (not the whole sprite) from a little in
# front of its base to part of the way up its picture, as seen from above
# the floor is only the lower part of it (world units).
FEET_GAP_FRONT = 4
FLOOR_DEPTH_SHARE = 0.7
# Tall things (like a potted fern) only block where they stand on the floor.
MAX_FLOOR_DEPTH = 18
# Narrower than the pile, as the player sprite is narrower than its box.
SIDE_INSET = 10


class FloorClutter:
    """A few small decorations on the floor that block the way as one pile."""

    def __init__(self, items: list[Decoration]) -> None:
        self.items = items
        left = min(item.rect.left for item in items)
        bottom = min(item.rect.bottom for item in items)
        right = max(item.rect.right for item in items)
        top = max(item.rect.top for item in items)
        self.rect = Rect(left, bottom, right - left, top - bottom)
        # The floor area the pile stands on; it blocks only the player's feet.
        # Feet are blocked from (footprint bottom - FEET_HEIGHT) to its top.
        depth = min(self.rect.height * FLOOR_DEPTH_SHARE, MAX_FLOOR_DEPTH)
        footprint_bottom = bottom - FEET_GAP_FRONT + FEET_HEIGHT
        self.footprint = Rect(
            left + SIDE_INSET,
            footprint_bottom,
            self.rect.width - SIDE_INSET * 2,
            bottom + depth - footprint_bottom,
        )

    def update(self, delta_time: float) -> None:
        for item in self.items:
            item.update(delta_time)

    def draw(self, camera: Camera) -> None:
        # Items further back are drawn first.
        for item in sorted(self.items, key=lambda item: -item.rect.bottom):
            item.draw(camera)
