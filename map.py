"""Workshop map layout, rendering, and collision geometry."""

from pathlib import Path

import pico2d

from camera import Camera
from cauldron import Cauldron
from rect import Rect


MAP_WIDTH = 320
MAP_HEIGHT = 320
WALL_THICKNESS = 32
ASSET_SCALE = 2
MAP_TILE_SIZE = 16
FLOOR_COLOR = (186, 151, 110)
FLOOR_ALT_COLOR = (180, 143, 102)

ASSET_ROOT = Path(__file__).parent
WALL_ASSET_ROOT = (
    ASSET_ROOT
    / "CozyInteriors_v1.0"
    / "CozyInteriors"
    / "02_Walls_Doors"
    / "village_wood"
)
KITCHEN_ASSET_ROOT = (
    ASSET_ROOT
    / "CozyInteriors_v1.0"
    / "CozyInteriors"
    / "03_Furniture"
    / "Kitchen"
)
WALL_SIZE = (16 * ASSET_SCALE, 32 * ASSET_SCALE)
COUNTER_SIZE = (16 * ASSET_SCALE, 32 * ASSET_SCALE)
COUNTER_TOP_CROP = MAP_TILE_SIZE * 2
COUNTER_BOTTOM = MAP_TILE_SIZE
COUNTER_COLLISION_SIZE = (
    COUNTER_SIZE[0],
    COUNTER_SIZE[1] - COUNTER_TOP_CROP,
)
CAULDRON_TOP = MAP_HEIGHT - (WALL_THICKNESS - MAP_TILE_SIZE)


class WorkshopMap:
    """The workshop floor with a rear wall, a cauldron, and a counter."""

    def __init__(self) -> None:
        self.rect = Rect(0, 0, MAP_WIDTH, MAP_HEIGHT)
        self.cauldron = Cauldron(self.rect, CAULDRON_TOP)
        self.wall_image = pico2d.load_image(
            str(WALL_ASSET_ROOT / "village_wood_wall_face_mid.png")
        )
        self.counter_image = pico2d.load_image(
            str(KITCHEN_ASSET_ROOT / "counter_plain_mid.png")
        )
        self.collision_rects = [
            Rect(
                self.rect.left,
                self.rect.top - WALL_THICKNESS,
                self.rect.width,
                WALL_THICKNESS,
            )
        ]
        self.collision_rects.extend(
            Rect(x, COUNTER_BOTTOM, *COUNTER_COLLISION_SIZE)
            for x in range(0, MAP_WIDTH, COUNTER_SIZE[0])
        )
        self.collision_rects.append(self.cauldron.collision_rect)

    def update(self, delta_time: float) -> None:
        self.cauldron.update(delta_time)

    def draw(self, camera: Camera) -> None:
        self._draw_floor(camera)
        for x in range(0, MAP_WIDTH, WALL_SIZE[0]):
            wall_rect = Rect(x, MAP_HEIGHT - WALL_SIZE[1], *WALL_SIZE)
            self.wall_image.draw_to_origin(*camera.tile_area(wall_rect))
        self.cauldron.draw(camera)

    def draw_foreground(self, camera: Camera) -> None:
        for x in range(0, MAP_WIDTH, COUNTER_SIZE[0]):
            counter_rect = Rect(x, COUNTER_BOTTOM, *COUNTER_SIZE)
            self.counter_image.draw_to_origin(*camera.tile_area(counter_rect))

    @staticmethod
    def _draw_floor(camera: Camera) -> None:
        for row, top in enumerate(range(MAP_HEIGHT, 0, -MAP_TILE_SIZE)):
            for column, left in enumerate(range(0, MAP_WIDTH, MAP_TILE_SIZE)):
                color = FLOOR_ALT_COLOR if (row + column) % 2 else FLOOR_COLOR
                x, y, width, height = camera.tile_area(
                    Rect(left, top - MAP_TILE_SIZE, MAP_TILE_SIZE, MAP_TILE_SIZE)
                )
                pico2d.draw_rectangle(
                    x,
                    y,
                    x + width - 1,
                    y + height - 1,
                    *color,
                    filled=True,
                )
