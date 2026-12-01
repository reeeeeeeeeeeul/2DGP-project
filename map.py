"""Workshop map layout, rendering, and collision geometry."""

import pico2d

from camera import Camera
from cauldron import Cauldron
from character import PLAYER_SIZE
from decoration import ART_PIXEL, CUSTOM_ROOT, INTERIOR_ROOT, Decoration
from interactable import Interactable
from long_table import LongTable
from rect import Rect


TILE = 16  # Art pixels per tile.
MAP_TILES = 10
MAP_WIDTH = MAP_TILES * TILE * ART_PIXEL
MAP_HEIGHT = MAP_TILES * TILE * ART_PIXEL
TILE_SIZE = TILE * ART_PIXEL
WALL_THICKNESS = TILE_SIZE
# Wall tops frame the room on every side, outside the playable map.
BORDER_TILES = 1

FLOOR_TILES = (
    "01_Interior_Tiles/Floors/village_wood/floor_village_wood_planks_warm.png",
    "01_Interior_Tiles/Floors/village_wood/floor_village_wood_planks_warm_b.png",
    "01_Interior_Tiles/Floors/village_wood/floor_village_wood_planks_worn.png",
)
WALL_ROOT = "02_Walls_Doors/log_cabin/log_cabin_wall_"
COUNTER_ROOT = "03_Furniture/Shops/shop_counter_"
# Shop counter pieces from left to right along the bottom of the room.
COUNTER_PIECES = (
    "plain_left",
    "plain_mid",
    "potions",
    "plain_mid",
    "plain_mid",
    "plain_mid",
    "plain_mid",
    "plain_mid",
    "plain_mid",
    "plain_right",
)
COUNTER_Y = 8  # Art pixels; the counter is two tiles tall.
# The bell piece sits off the tile grid so it is right beside the customer.
COUNTER_BELL_X = 88
COUNTER_COLLISION_HEIGHT = TILE_SIZE
CAULDRON_TOP = MAP_HEIGHT - TILE_SIZE // 2

# The 47-blob wall top sheet lists its tiles in this neighbor-mask order.
BLOB_MASKS = (
    0, 1, 4, 5, 7, 16, 17, 20, 21, 23, 28, 29, 31, 64, 65, 68,
    69, 71, 80, 81, 84, 85, 87, 92, 93, 95, 112, 113, 116, 117, 119, 124,
    125, 127, 193, 197, 199, 209, 213, 215, 221, 223, 241, 245, 247, 253, 255,
)
BLOB_COLUMNS = 8

# How far in front of furniture the player's feet stop, in world units.
FURNITURE_FOOT_GAP = 6



def _floor_variant(column: int, row: int) -> int:
    """Pick a floor tile variant that looks random but never changes."""
    noise = (column * 73 + row * 151 + column * row * 37) % 17
    if noise == 0:
        return 2
    return 1 if noise % 3 == 0 else 0


class WorkshopMap:
    """A cozy log cabin workshop with shelves, a cauldron, and a counter."""

    def __init__(self) -> None:
        self.rect = Rect(0, 0, MAP_WIDTH, MAP_HEIGHT)
        border = BORDER_TILES * TILE_SIZE
        self.view_rect = Rect(
            -border,
            -border,
            MAP_WIDTH + border * 2,
            MAP_HEIGHT + border * 2,
        )
        self.cauldron = Cauldron(self.rect, CAULDRON_TOP)

        self.floor_images = [
            pico2d.load_image(str(INTERIOR_ROOT / path)) for path in FLOOR_TILES
        ]
        self.wall_images = {
            part: pico2d.load_image(
                str(INTERIOR_ROOT / f"{WALL_ROOT}face_{part}.png")
            )
            for part in ("left", "mid", "right")
        }
        self.wall_top_image = pico2d.load_image(
            str(INTERIOR_ROOT / f"{WALL_ROOT}tops_47blob.png")
        )
        self.border_tiles = self._build_border_tiles()

        self.rugs = [
            Decoration("01_Interior_Tiles/Rugs/Fixed/rug_green_64x48.png", 48, 54),
            Decoration("01_Interior_Tiles/Door_Mats/door_mat_green.png", 72, 0),
        ]
        # Ingredient sources: barrels along the left wall and the flower boxes
        # on either side of the cauldron.
        barrels = [
            Decoration("03_Furniture/Shops/barrel_flowers.png", 0, 94),
            Decoration("03_Furniture/Shops/barrel_apples.png", 0, 80),
            Decoration("03_Furniture/Shops/barrel_pears.png", 0, 66),
            Decoration("03_Furniture/Shops/barrel_carrots.png", 0, 52),
        ]
        red_flower_box = Decoration("04_Lights_Decor/Wall_Decor/flower_box_red.png", 48, 131)
        blue_flower_box = Decoration("04_Lights_Decor/Wall_Decor/flower_box_blue.png", 96, 131)
        self.interactables = [
            Interactable("violet", barrels[0], (143, 79, 168)),
            Interactable("apple", barrels[1], (217, 74, 74)),
            Interactable("pear", barrels[2], (79, 163, 79)),
            Interactable("carrot", barrels[3], (232, 162, 58)),
            Interactable("red_flower", red_flower_box, (232, 138, 194)),
            Interactable("blue_flower", blue_flower_box, (47, 127, 196)),
        ]

        self.wall_decor = [
            Decoration("02_Walls_Doors/Extras/window_curtains_green_night.png", 48, 140),
            Decoration("02_Walls_Doors/Extras/window_curtains_green_night.png", 96, 140),
            red_flower_box,
            blue_flower_box,
            Decoration("03_Furniture/Workshops/herb_drying_rack.png", 64, 143),
            Decoration("04_Lights_Decor/Wall_Decor/herbs_bundle_green.png", 32, 148),
            Decoration("04_Lights_Decor/Wall_Decor/garlic_bundle.png", 112, 148),
        ]
        # Furniture against the walls; drawn behind characters.
        self.furniture = [
            Decoration("04_Lights_Decor/Lights/candelabra_gold_anim_6f.png", 0, 118, 6, 0.14),
            Decoration("03_Furniture/Shops/goods_shelf_potions.png", 16, 120),
            Decoration("03_Furniture/Workshops/alchemy_table_anim_4f.png", 112, 120, 4, 0.3),
            Decoration("03_Furniture/Witch_Hut/owl_perch_anim_4f.png", 144, 118, 4, 0.5),
            LongTable(136, 40, 24, 78),
            *barrels,
        ]
        # Empty bottles at the far end of the long table, ribbons at the near end.
        self.table_items = [
            Decoration("bottle_tall_empty.png", 136, 98, root=CUSTOM_ROOT),
            Decoration("bottle_round_empty.png", 145, 101, root=CUSTOM_ROOT),
            Decoration("bottle_round_empty.png", 140, 88, root=CUSTOM_ROOT),
        ]
        self.table_items.extend(
            Decoration(f"ribbon_{color}.png", 139, 67 - index * 3, root=CUSTOM_ROOT)
            for index, color in enumerate(
                ("red", "yellow", "green", "blue", "purple", "pink")
            )
        )
        self.counter = [
            Decoration(f"{COUNTER_ROOT}{piece}.png", column * TILE, COUNTER_Y)
            for column, piece in enumerate(COUNTER_PIECES)
        ]
        self.counter.append(
            Decoration(f"{COUNTER_ROOT}bell.png", COUNTER_BELL_X, COUNTER_Y)
        )
        # Small things resting on the counter top.
        self.counter_decor = [
            Decoration("04_Lights_Decor/Lights/candles_triple_anim_6f.png", 16, 26, 6, 0.16),
            Decoration("06_NPCs_Pets/Pets/cat_black_strips/cat_black_sleep_4f.png", 112, 26, 4, 0.6),
        ]

        self.collision_rects = [
            Rect(
                self.rect.left,
                self.rect.top - WALL_THICKNESS,
                self.rect.width,
                WALL_THICKNESS,
            ),
            Rect(
                self.rect.left,
                COUNTER_Y * ART_PIXEL,
                self.rect.width,
                COUNTER_COLLISION_HEIGHT,
            ),
            self.cauldron.collision_rect,
        ]
        self.collision_rects.extend(
            self._blocking_rect(item.rect) for item in self.furniture
        )

        self._animated = [
            self.cauldron,
            *self.wall_decor,
            *self.furniture,
            *self.counter_decor,
        ]

    def update(self, delta_time: float) -> None:
        for item in self._animated:
            item.update(delta_time)

    @property
    def _wall_bottom(self) -> float:
        """The floor line where the two-tile-tall rear wall begins."""
        return self.rect.top - TILE_SIZE * 2

    def draw(self, camera: Camera, focused: Interactable | None = None) -> None:
        """Draw the room; the focused object gets a white outline."""
        self._draw_floor(camera)
        for rug in self.rugs:
            rug.draw(camera)
        self._draw_wall(camera)
        for item in self.wall_decor:
            self._draw_item(camera, item, focused)
        # Higher items stand further back, so draw them first.
        for item in sorted(
            [*self.furniture, self.cauldron],
            key=lambda item: -item.rect.bottom,
        ):
            self._draw_item(camera, item, focused)
        for item in self.table_items:
            item.draw(camera)

    @staticmethod
    def _draw_item(camera: Camera, item, focused: Interactable | None) -> None:
        # The outline goes first so neighbors drawn later still overlap it.
        if focused is not None and item is focused.decoration:
            focused.draw_outline(camera)
        item.draw(camera)

    def draw_foreground(self, camera: Camera) -> None:
        for piece in self.counter:
            piece.draw(camera)
        for item in self.counter_decor:
            item.draw(camera)
        self._draw_border(camera)

    def _blocking_rect(self, rect: Rect) -> Rect:
        """Block furniture from just in front of its base up to the wall.

        The player's collision box is the whole sprite, so the box starts one
        player height above the point where the player's feet should stop.
        """
        bottom = rect.bottom + PLAYER_SIZE - FURNITURE_FOOT_GAP
        top = self.rect.top - WALL_THICKNESS
        return Rect(rect.left, bottom, rect.width, top - bottom)

    def _draw_floor(self, camera: Camera) -> None:
        for row in range(MAP_TILES):
            for column in range(MAP_TILES):
                image = self.floor_images[_floor_variant(column, row)]
                image.draw_to_origin(
                    *camera.tile_area(
                        Rect(
                            column * TILE_SIZE,
                            row * TILE_SIZE,
                            TILE_SIZE,
                            TILE_SIZE,
                        )
                    )
                )

    def _draw_wall(self, camera: Camera) -> None:
        wall_bottom = self._wall_bottom
        for column in range(MAP_TILES):
            if column == 0:
                part = "left"
            elif column == MAP_TILES - 1:
                part = "right"
            else:
                part = "mid"
            self.wall_images[part].draw_to_origin(
                *camera.tile_area(
                    Rect(column * TILE_SIZE, wall_bottom, TILE_SIZE, TILE_SIZE * 2)
                )
            )

    def _build_border_tiles(self) -> list[tuple[int, int, int]]:
        """Return (column, row, sheet index) for the wall tops around the room."""

        def is_wall(column: int, row: int) -> bool:
            return not (0 <= column < MAP_TILES and 0 <= row < MAP_TILES)

        tiles = []
        for row in range(-BORDER_TILES, MAP_TILES + BORDER_TILES):
            for column in range(-BORDER_TILES, MAP_TILES + BORDER_TILES):
                if not is_wall(column, row):
                    continue
                north = is_wall(column, row + 1)
                east = is_wall(column + 1, row)
                south = is_wall(column, row - 1)
                west = is_wall(column - 1, row)
                mask = (
                    north * 1
                    + east * 4
                    + south * 16
                    + west * 64
                    + (north and east and is_wall(column + 1, row + 1)) * 2
                    + (south and east and is_wall(column + 1, row - 1)) * 8
                    + (south and west and is_wall(column - 1, row - 1)) * 32
                    + (north and west and is_wall(column - 1, row + 1)) * 128
                )
                tiles.append((column, row, BLOB_MASKS.index(mask)))
        return tiles

    def _draw_border(self, camera: Camera) -> None:
        sheet_rows = self.wall_top_image.h // TILE
        for column, row, index in self.border_tiles:
            sheet_column = index % BLOB_COLUMNS
            sheet_row = index // BLOB_COLUMNS
            self.wall_top_image.clip_draw_to_origin(
                sheet_column * TILE,
                (sheet_rows - 1 - sheet_row) * TILE,
                TILE,
                TILE,
                *camera.tile_area(
                    Rect(
                        column * TILE_SIZE,
                        row * TILE_SIZE,
                        TILE_SIZE,
                        TILE_SIZE,
                    )
                ),
            )
