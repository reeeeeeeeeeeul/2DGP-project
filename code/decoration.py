"""Static or animated interior decorations placed on the art pixel grid."""

import sys
from pathlib import Path

import pico2d

from camera import Camera
from rect import Rect


# One art pixel covers this many world units.
ART_PIXEL = 2
# The project folder, one level above this code folder. In the packaged
# game (made by build_exe.py) the resources are unpacked to sys._MEIPASS.
PROJECT_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).parent.parent))
# All images and other assets live in this folder.
RESOURCE_ROOT = PROJECT_ROOT / "resource"
INTERIOR_ROOT = RESOURCE_ROOT / "CozyInteriors_v1.0" / "CozyInteriors"
# Sprites drawn for this project in the same palette as the asset pack.
CUSTOM_ROOT = RESOURCE_ROOT / "custom_assets"


class Decoration:
    """A sprite (optionally a horizontal animation strip) at a fixed spot.

    Positions are given in art pixels from the map's bottom-left corner so a
    layout can be read directly against the 16x16 tile grid of the assets.
    """

    def __init__(
        self,
        relative_path: str,
        x: float,
        y: float,
        frame_count: int = 1,
        frame_duration: float = 0.15,
        start_frame: int = 0,
        root: Path = INTERIOR_ROOT,
        pixel: float = ART_PIXEL,
    ) -> None:
        """pixel is the world size of one image pixel; smaller shrinks it."""
        self.path = root / relative_path
        self.image = pico2d.load_image(str(self.path))
        self.frame_count = frame_count
        self.frame_duration = frame_duration
        self.frame_width = self.image.w // frame_count
        self.frame_index = start_frame % frame_count
        self.frame_timer = 0.0
        self.rect = Rect(
            x * ART_PIXEL,
            y * ART_PIXEL,
            self.frame_width * pixel,
            self.image.h * pixel,
        )

    def update(self, delta_time: float) -> None:
        if self.frame_count == 1:
            return
        self.frame_timer += delta_time
        while self.frame_timer >= self.frame_duration:
            self.frame_timer -= self.frame_duration
            self.frame_index = (self.frame_index + 1) % self.frame_count

    def draw(self, camera: Camera) -> None:
        self.image.clip_draw_to_origin(
            self.frame_index * self.frame_width,
            0,
            self.frame_width,
            self.image.h,
            *camera.tile_area(self.rect),
        )
