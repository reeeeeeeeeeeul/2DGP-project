"""A table stretched to any length by repeating the middle of a small one."""

import pico2d

from camera import Camera
from decoration import ART_PIXEL, INTERIOR_ROOT
from rect import Rect


TABLE_PATH = INTERIOR_ROOT / "03_Furniture" / "Living_Room" / "table_oak_32x32.png"
# Rows of the source image counted from its bottom, in art pixels.
LEGS_HEIGHT = 9  # Front edge of the top and the legs.
SURFACE_BOTTOM = LEGS_HEIGHT
SURFACE_HEIGHT = 13  # Repeating wood grain of the table top.
BACK_EDGE_BOTTOM = SURFACE_BOTTOM + SURFACE_HEIGHT
BACK_EDGE_HEIGHT = 3  # Far edge of the table top.


class LongTable:
    """An oak table of any size, built from slices of the 32x32 table."""

    def __init__(self, x: float, y: float, width: int, height: int) -> None:
        self.image = pico2d.load_image(str(TABLE_PATH))
        # Half of the table comes from each side of the source image.
        self.half_width = width // 2
        self.rect = Rect(
            x * ART_PIXEL,
            y * ART_PIXEL,
            self.half_width * 2 * ART_PIXEL,
            height * ART_PIXEL,
        )

    def update(self, delta_time: float) -> None:
        del delta_time

    def draw(self, camera: Camera) -> None:
        height = round(self.rect.height / ART_PIXEL)
        self._draw_slice(camera, 0, LEGS_HEIGHT, 0)

        surface_top = height - BACK_EDGE_HEIGHT
        offset = LEGS_HEIGHT
        while offset < surface_top:
            slice_height = min(SURFACE_HEIGHT, surface_top - offset)
            self._draw_slice(camera, SURFACE_BOTTOM, slice_height, offset)
            offset += slice_height

        self._draw_slice(camera, BACK_EDGE_BOTTOM, BACK_EDGE_HEIGHT, surface_top)

    def _draw_slice(
        self,
        camera: Camera,
        source_bottom: int,
        slice_height: int,
        offset: int,
    ) -> None:
        """Draw source rows [source_bottom, +slice_height) at offset art pixels.

        The left and right edges of the source are kept and its middle is cut
        out, so the table can be narrower than the original.
        """
        half = self.half_width
        for source_left, side in ((0, 0), (self.image.w - half, 1)):
            self.image.clip_draw_to_origin(
                source_left,
                source_bottom,
                half,
                slice_height,
                *camera.tile_area(
                    Rect(
                        self.rect.left + side * half * ART_PIXEL,
                        self.rect.bottom + offset * ART_PIXEL,
                        half * ART_PIXEL,
                        slice_height * ART_PIXEL,
                    )
                ),
            )
