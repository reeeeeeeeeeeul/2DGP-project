"""Conversion from world coordinates to canvas pixels."""

import math

from rect import Rect


class Camera:
    """Fits the view in the center of the canvas, keeping its aspect ratio.

    The scale is snapped so one art pixel always covers a whole number of
    screen pixels, which keeps the pixel art crisp.
    """

    def __init__(
        self,
        view_rect: Rect,
        canvas_width: int,
        canvas_height: int,
        art_pixel: float = 1,
    ) -> None:
        fit_scale = min(
            canvas_width / view_rect.width,
            canvas_height / view_rect.height,
        )
        pixels_per_art_pixel = max(1, math.floor(fit_scale * art_pixel))
        self.scale = pixels_per_art_pixel / art_pixel
        self.origin_x = round(
            (canvas_width - view_rect.width * self.scale) / 2
            - view_rect.left * self.scale
        )
        self.origin_y = round(
            (canvas_height - view_rect.height * self.scale) / 2
            - view_rect.bottom * self.scale
        )

    def tile_area(self, rect: Rect) -> tuple[int, int, int, int]:
        """Return (x, y, w, h) with edges rounded so neighbors leave no gaps."""
        left = round(rect.left * self.scale)
        bottom = round(rect.bottom * self.scale)
        right = round(rect.right * self.scale)
        top = round(rect.top * self.scale)
        return (
            self.origin_x + left,
            self.origin_y + bottom,
            right - left,
            top - bottom,
        )

    def sprite_area(self, rect: Rect) -> tuple[int, int, int, int]:
        """Return (x, y, w, h) whose size does not change as the sprite moves."""
        return (
            self.origin_x + round(rect.left * self.scale),
            self.origin_y + round(rect.bottom * self.scale),
            round(rect.width * self.scale),
            round(rect.height * self.scale),
        )
