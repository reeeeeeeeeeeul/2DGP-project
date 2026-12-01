"""Sprite sheets customers can look like, and how to animate each one."""

from dataclasses import dataclass
from pathlib import Path

import pico2d

from camera import Camera
from decoration import ART_PIXEL, RESOURCE_ROOT
from rect import Rect
from sprite_mask import AlphaMask


ROOT = RESOURCE_ROOT
CAT_ROOT = ROOT / "catcat" / "Free pack"


@dataclass(frozen=True)
class Strip:
    """One animation: a row of frames on a sprite sheet."""

    row: int  # Counted from the top of the sheet.
    frame_count: int
    frame_duration: float
    first_column: int = 0


@dataclass(frozen=True)
class SkinSpec:
    path: Path
    cell_size: int  # Every frame is a square cell of this many pixels.
    walk_left: Strip
    waiting: Strip  # Played while standing at the counter.


def _cat(name: str) -> SkinSpec:
    # Row 7 walks left; row 0, column 1 sits facing away (toward the counter).
    return SkinSpec(
        CAT_ROOT / f"{name}.png",
        32,
        walk_left=Strip(7, 8, 0.1),
        waiting=Strip(0, 1, 1.0, first_column=1),
    )


SKIN_SPECS = (
    _cat("cat 1"),
    _cat("cat 1.6"),
    _cat("cat 1.9"),
)


class StripAnimation:
    """Plays one strip and draws it with the feet on a given point."""

    def __init__(self, image: pico2d.Image, mask: AlphaMask, cell_size: int, strip: Strip):
        self.image = image
        self.cell_size = cell_size
        self.strip = strip
        self.frame_index = 0
        self.timer = 0.0
        # Measure the strip so the feet touch the ground and the head height
        # is known; frames have empty space around the character.
        rows = mask.opaque_rows(
            strip.first_column * cell_size,
            strip.row * cell_size,
            strip.frame_count * cell_size,
            cell_size,
        )
        cell_top = strip.row * cell_size
        self.feet_gap = cell_top + cell_size - 1 - max(rows)
        self.head_height = max(rows) - min(rows) + 1

    def restart(self) -> None:
        self.frame_index = 0
        self.timer = 0.0

    def update(self, delta_time: float) -> None:
        self.timer += delta_time
        while self.timer >= self.strip.frame_duration:
            self.timer -= self.strip.frame_duration
            self.frame_index = (self.frame_index + 1) % self.strip.frame_count

    def draw(self, camera: Camera, centerx: float, feet_y: float) -> None:
        size = self.cell_size * ART_PIXEL
        cell = Rect(
            centerx - size / 2,
            feet_y - self.feet_gap * ART_PIXEL,
            size,
            size,
        )
        x, y, width, height = camera.sprite_area(cell)
        column = self.strip.first_column + self.frame_index
        self.image.clip_draw_to_origin(
            column * self.cell_size,
            self.image.h - (self.strip.row + 1) * self.cell_size,
            self.cell_size,
            self.cell_size,
            x,
            y,
            width,
            height,
        )


class CustomerSkin:
    """The loaded sprite sheet and animations for one kind of customer."""

    def __init__(self, spec: SkinSpec) -> None:
        image = pico2d.load_image(str(spec.path))
        mask = AlphaMask(spec.path)
        self.walk_left = StripAnimation(image, mask, spec.cell_size, spec.walk_left)
        self.waiting = StripAnimation(image, mask, spec.cell_size, spec.waiting)
