"""Conversion from world coordinates to canvas pixels."""

from rect import Rect


class Camera:
    """Fits the map in the center of the canvas, keeping its aspect ratio."""

    def __init__(
        self,
        map_rect: Rect,
        canvas_width: int,
        canvas_height: int,
    ) -> None:
        self.scale = min(
            canvas_width / map_rect.width,
            canvas_height / map_rect.height,
        )
        self.origin_x = round((canvas_width - map_rect.width * self.scale) / 2)
        self.origin_y = round((canvas_height - map_rect.height * self.scale) / 2)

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
