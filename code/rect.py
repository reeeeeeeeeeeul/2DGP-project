"""Axis-aligned rectangle used for positions and collisions."""

from dataclasses import dataclass


@dataclass
class Rect:
    """A rectangle in world coordinates (origin at the bottom-left, y up)."""

    left: float
    bottom: float
    width: float
    height: float

    @property
    def right(self) -> float:
        return self.left + self.width

    @right.setter
    def right(self, value: float) -> None:
        self.left = value - self.width

    @property
    def top(self) -> float:
        return self.bottom + self.height

    @top.setter
    def top(self, value: float) -> None:
        self.bottom = value - self.height

    @property
    def centerx(self) -> float:
        return self.left + self.width / 2

    @property
    def centery(self) -> float:
        return self.bottom + self.height / 2

    def collides(self, other: "Rect") -> bool:
        return (
            self.left < other.right
            and other.left < self.right
            and self.bottom < other.top
            and other.bottom < self.top
        )

    def clamp_inside(self, bounds: "Rect") -> None:
        self.left = max(bounds.left, min(self.left, bounds.right - self.width))
        self.bottom = max(bounds.bottom, min(self.bottom, bounds.top - self.height))
