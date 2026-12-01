"""The witch's animations, loaded from the frames in the character folder."""

import json
from pathlib import Path

import pico2d

from camera import Camera
from decoration import ART_PIXEL, RESOURCE_ROOT
from rect import Rect
from sprite_mask import AlphaMask


CHARACTER_ROOT = RESOURCE_ROOT / "character"
# Every animation is drawn so the witch is this many art pixels tall. The
# exported frames come in different sizes (32, 44, and 48 pixels) with the
# witch drawn at slightly different scales, so each animation is resized.
CHARACTER_HEIGHT = 26
# Facing names used by the game, and the matching names in metadata.json.
DIRECTIONS = {"down": "south", "up": "north", "left": "west", "right": "east"}


class AnchoredAnimation:
    """Frames drawn with the character's feet on a point, at a fixed height.

    The feet and height are measured over all frames together, so movement
    inside the animation (breathing, bobbing) is kept.
    """

    def __init__(self, paths: list[Path], frame_duration: float) -> None:
        self.frames = [pico2d.load_image(str(path)) for path in paths]
        self.frame_duration = frame_duration
        self.frame_index = 0
        self.timer = 0.0

        left, top, right, bottom = None, None, None, None
        for path in paths:
            mask = AlphaMask(path)
            rows = mask.opaque_rows(0, 0, mask.width, mask.height)
            columns = [
                x
                for x in range(mask.width)
                if any(mask.is_opaque(x, y) for y in rows)
            ]
            left = min(columns) if left is None else min(left, min(columns))
            right = max(columns) if right is None else max(right, max(columns))
            top = min(rows) if top is None else min(top, min(rows))
            bottom = max(rows) if bottom is None else max(bottom, max(rows))
        self.scale = CHARACTER_HEIGHT / (bottom - top + 1)
        # Feet position inside a frame, counted from the frame's bottom-left.
        self.feet_x = (left + right + 1) / 2
        self.feet_y = self.frames[0].h - 1 - bottom

    def restart(self) -> None:
        self.frame_index = 0
        self.timer = 0.0

    def update(self, delta_time: float) -> None:
        self.timer += delta_time
        while self.timer >= self.frame_duration:
            self.timer -= self.frame_duration
            self.frame_index = (self.frame_index + 1) % len(self.frames)

    def draw(self, camera: Camera, centerx: float, feet_y: float) -> None:
        image = self.frames[self.frame_index]
        pixel = ART_PIXEL * self.scale  # World units per frame pixel.
        area = Rect(
            centerx - self.feet_x * pixel,
            feet_y - self.feet_y * pixel,
            image.w * pixel,
            image.h * pixel,
        )
        image.draw_to_origin(*camera.sprite_area(area))


def _load_metadata() -> dict[str, dict]:
    with open(CHARACTER_ROOT / "metadata.json", encoding="utf-8") as file:
        metadata = json.load(file)
    return {state["folder"]: state["frames"] for state in metadata["states"]}


class HeroSprites:
    """Idle, walking, and sleeping animations for each facing direction."""

    def __init__(
        self,
        idle_frame_duration: float,
        walk_frame_duration: float,
    ) -> None:
        frames = _load_metadata()
        idle = frames["Idle"]["animations"]["Breathing_Idle"]
        walking = frames["walking"]["animations"]["Walking"]
        sleep = frames["sleep"]["rotations"]
        self.idle = {}
        self.walk = {}
        self.sleep = {}
        for facing, name in DIRECTIONS.items():
            self.idle[facing] = AnchoredAnimation(
                [CHARACTER_ROOT / path for path in idle[name]], idle_frame_duration
            )
            self.walk[facing] = AnchoredAnimation(
                [CHARACTER_ROOT / path for path in walking[name]], walk_frame_duration
            )
            # Sleeping is a single still frame per direction.
            self.sleep[facing] = AnchoredAnimation([CHARACTER_ROOT / sleep[name]], 1.0)
