"""Workshop map layout, rendering, and collision geometry."""

import pico2d

from camera import Camera
from cauldron import CAULDRON_POT_CENTER, CAULDRON_SIZE, Cauldron
from character import PLAYER_SIZE
from decoration import ART_PIXEL, CUSTOM_ROOT, INTERIOR_ROOT, Decoration
from interactable import (
    BottleSource,
    DeliveryBell,
    Disposal,
    IngredientInput,
    IngredientSource,
    Interactable,
    RibbonStation,
)
from floor_clutter import FloorClutter
from long_table import LongTable
from recipes import (
    BLUE_FLOWER,
    GREEN_HERB,
    PINK_FLOWER,
    PURPLE_HERB,
    RED_BERRY,
    RIBBON_COLORS,
    WHITE_MUSHROOM,
)
from rect import Rect


TILE = 16  # Art pixels per tile.
# The first round in which potions must be tied with a ribbon.
RIBBON_ROUND = 3
MAP_TILES = 10
MAP_WIDTH = MAP_TILES * TILE * ART_PIXEL
MAP_HEIGHT = MAP_TILES * TILE * ART_PIXEL
TILE_SIZE = TILE * ART_PIXEL
# How far the rear wall's collision reaches down from the top of the map.
# It goes a little past the wall's top tile so the player stops in front of
# the wall instead of seeming to walk on it.
WALL_THICKNESS = TILE_SIZE + 8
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
# The bell sits off the tile grid so it is right beside the customer.
COUNTER_BELL_X = 88
COUNTER_TOP_Y = COUNTER_Y + TILE  # Where things on the counter stand.
COUNTER_COLLISION_HEIGHT = TILE_SIZE
# The cauldron stands in the middle of the room, in art pixels.
CAULDRON_BOTTOM = 62
CAULDRON_TOP = CAULDRON_BOTTOM * ART_PIXEL + CAULDRON_SIZE
# The rug is centered on the pot itself, not on the steam above it.
RUG_WIDTH, RUG_HEIGHT = 64, 48
RUG_X = MAP_TILES * TILE // 2 - RUG_WIDTH // 2
RUG_Y = CAULDRON_BOTTOM + CAULDRON_POT_CENTER - RUG_HEIGHT // 2
# Where the player starts: in front of the cauldron, in world units.
PLAYER_START = (MAP_WIDTH / 2 - PLAYER_SIZE / 2, 76)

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
    """A cozy log cabin workshop with a fireplace, a cauldron, and a counter."""

    def __init__(self, round_number: int = 1) -> None:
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
            Decoration("01_Interior_Tiles/Rugs/Fixed/rug_green_64x48.png", RUG_X, RUG_Y),
        ]
        # Ingredient sources: barrels along the left wall and the flower boxes
        # under the windows on either side of the fireplace.
        barrels = [
            Decoration("03_Furniture/Shops/barrel_flowers.png", 0, 94),
            Decoration("03_Furniture/Shops/barrel_apples.png", 0, 80),
            Decoration("03_Furniture/Shops/barrel_pears.png", 0, 66),
            Decoration("barrel_white.png", 0, 52, root=CUSTOM_ROOT),
        ]
        pink_flower_box = Decoration("flower_box_pink.png", 36, 131, root=CUSTOM_ROOT)
        blue_flower_box = Decoration("04_Lights_Decor/Wall_Decor/flower_box_blue.png", 108, 131)
        # The fireplace stands where the cauldron used to be.
        fireplace = Decoration(
            "fireplace_warm_48x48_anim_6f.png", 56, 112, 6, 0.12, root=CUSTOM_ROOT
        )
        self.interactables: list[Interactable] = [
            IngredientSource(PURPLE_HERB, barrels[0]),
            IngredientSource(RED_BERRY, barrels[1]),
            IngredientSource(GREEN_HERB, barrels[2]),
            IngredientSource(WHITE_MUSHROOM, barrels[3]),
            IngredientSource(PINK_FLOWER, pink_flower_box),
            IngredientSource(BLUE_FLOWER, blue_flower_box),
            Disposal(fireplace),
        ]
        self.cauldron_input = IngredientInput(self.cauldron)
        self.interactables.append(self.cauldron_input)

        self.wall_decor = [
            Decoration("02_Walls_Doors/Extras/window_curtains_green_night.png", 36, 140),
            Decoration("02_Walls_Doors/Extras/window_curtains_green_night.png", 108, 140),
            pink_flower_box,
            blue_flower_box,
        ]
        # Furniture against the walls; drawn behind characters.
        self.furniture = [
            Decoration("03_Furniture/Shops/goods_shelf_potions.png", 0, 120),
            fireplace,
            Decoration("03_Furniture/Workshops/alchemy_table_anim_4f.png", 128, 120, 4, 0.3),
            LongTable(136, 40, 24, 78),
            *barrels,
        ]
        # Empty bottles at the far end of the long table, ribbons at the near end.
        bottles = [
            Decoration("bottle_tall_empty.png", 136, 98, root=CUSTOM_ROOT),
            Decoration("bottle_round_empty.png", 145, 101, root=CUSTOM_ROOT),
            Decoration("bottle_round_empty.png", 140, 88, root=CUSTOM_ROOT),
        ]
        self.interactables.append(BottleSource(bottles, self.cauldron_input))
        ribbons = [
            Decoration(f"ribbon_{color}.png", 139, 67 - index * 3, root=CUSTOM_ROOT)
            for index, color in enumerate(RIBBON_COLORS)
        ]
        self.table_items = [*bottles, *ribbons]
        # From round 3, finished potions are tied with a ribbon at the table.
        self.ribbon_station = None
        if round_number >= RIBBON_ROUND:
            self.ribbon_station = RibbonStation(ribbons)
            self.interactables.append(self.ribbon_station)
        self.counter = [
            Decoration(f"{COUNTER_ROOT}{piece}.png", column * TILE, COUNTER_Y)
            for column, piece in enumerate(COUNTER_PIECES)
        ]
        # Ringing the bell hands a finished potion to the waiting customer.
        bell = Decoration("counter_bell.png", COUNTER_BELL_X, COUNTER_TOP_Y, root=CUSTOM_ROOT)
        self.bell = DeliveryBell(bell)
        self.interactables.append(self.bell)
        # Small things resting on the counter top.
        self.counter_decor = [
            bell,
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
        # From round 2, books and odds and ends lie about on the floor.
        self.clutter = _floor_clutter(round_number)
        # Floor clutter only blocks the player's feet.
        self.footprints = [pile.footprint for pile in self.clutter]

        self._animated = [
            self.cauldron,
            *self.wall_decor,
            *self.furniture,
            *self.counter_decor,
            *self.clutter,
        ]

    def update(self, delta_time: float) -> None:
        for item in self._animated:
            item.update(delta_time)

    @property
    def _wall_bottom(self) -> float:
        """The floor line where the two-tile-tall rear wall begins."""
        return self.rect.top - TILE_SIZE * 2

    def draw(
        self,
        camera: Camera,
        actors: list,
        focused: Interactable | None = None,
    ) -> None:
        """Draw the room and actors; the focused object gets a white outline.

        Furniture, the cauldron, and actors are depth-sorted together so the
        player can walk behind the cauldron in the middle of the room.
        """
        self._draw_floor(camera)
        for rug in self.rugs:
            rug.draw(camera)
        self._draw_wall(camera)
        for item in self.wall_decor:
            self._draw_item(camera, item, focused)
        # Higher items stand further back, so draw them first.
        for item in sorted(
            [*self.furniture, *self.clutter, self.cauldron, *actors],
            key=lambda item: -item.rect.bottom,
        ):
            self._draw_item(camera, item, focused)
        for item in self.table_items:
            self._draw_item(camera, item, focused)

    @staticmethod
    def _draw_item(camera: Camera, item, focused: Interactable | None) -> None:
        # The outline goes first so neighbors drawn later still overlap it.
        if focused is not None and item in focused.decorations:
            focused.draw_outline(camera, item)
        item.draw(camera)

    def draw_foreground(
        self,
        camera: Camera,
        focused: Interactable | None = None,
    ) -> None:
        """Draw the counter and what stands on it, in front of the room."""
        for piece in self.counter:
            piece.draw(camera)
        for item in self.counter_decor:
            self._draw_item(camera, item, focused)

    def draw_border(self, camera: Camera) -> None:
        """Draw the wall tops last; customers walk out behind them."""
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


# Floor clutter is drawn at three quarters of the room's pixel size.
CLUTTER_PIXEL = ART_PIXEL * 0.75


BOOK_PILE = "03_Furniture/Workshops/book_pile.png"
CRATE = "03_Furniture/Cellar_Storage/crate.png"
SUCCULENT = "03_Furniture/Living_Room/plant_succulent.png"
FERN = "03_Furniture/Living_Room/plant_fern.png"
STOOL = "03_Furniture/Living_Room/stool_walnut.png"
CHEST = "03_Furniture/Bedroom/chest_oak_closed.png"
OPEN_BOOK = "07_Items/books/book_open.png"
# Things left on the floor in each round, as (image, x, y) in art pixels.
CLUTTER_LAYOUTS = {
    2: [
        (BOOK_PILE, 30, 92),    # in front of the barrels
        (CRATE, 38, 60),
        (SUCCULENT, 50, 104),   # below the pink flowers
        (OPEN_BOOK, 120, 50),   # in front of the bottle table
        (STOOL, 44, 30),        # on the way to the bell
        (CHEST, 104, 32),
    ],
    3: [
        (BOOK_PILE, 28, 56),    # below the barrels, leaving room to walk past
        (CHEST, 52, 74),        # left of the cauldron
        (FERN, 36, 98),         # straight below the pink flowers
        (CRATE, 108, 64),       # right of the cauldron
        (STOOL, 122, 98),       # in front of the bottles
        (OPEN_BOOK, 38, 34),    # on the way to the bell
        (SUCCULENT, 102, 36),
    ],
}


def _floor_clutter(round_number: int) -> list[FloorClutter]:
    """Small things scattered over the floor, each one a little obstacle."""
    # The items shrink about their middle, so shift them by the width lost.
    keep = CLUTTER_PIXEL / ART_PIXEL
    piles = []
    for path, x, y in CLUTTER_LAYOUTS.get(round_number, []):
        item = Decoration(path, x, y, pixel=CLUTTER_PIXEL)
        item.rect.left += item.frame_width * ART_PIXEL * (1 - keep) / 2
        piles.append(FloorClutter([item]))
    return piles
