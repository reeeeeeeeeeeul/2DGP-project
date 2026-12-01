"""Which two ingredients make which potion, and how each potion looks."""

from pathlib import Path

from decoration import CUSTOM_ROOT, RESOURCE_ROOT


# Ingredient names, used by the ingredient sources and the recipes below.
PINK_FLOWER = "pink_flower"
BLUE_FLOWER = "blue_flower"
RED_BERRY = "red_berry"
PURPLE_HERB = "purple_herb"
GREEN_HERB = "green_herb"
WHITE_MUSHROOM = "white_mushroom"


def ingredient_icon_path(ingredient: str) -> Path:
    return CUSTOM_ROOT / f"ingredient_{ingredient}.png"


# Ribbon colors for wrapping potions (round 3), in the order they lie on
# the table, with the names shown to the player.
RIBBON_COLORS = ("red", "yellow", "green", "blue", "purple", "pink")
RIBBON_NAMES = {
    "red": "빨강", "yellow": "노랑", "green": "초록",
    "blue": "파랑", "purple": "보라", "pink": "분홍",
}


# Light and main shade of each ribbon (the same as the ribbon sprites).
RIBBON_SHADES = {
    "red": ((242, 138, 107), (217, 74, 74)),
    "yellow": ((247, 214, 90), (232, 162, 58)),
    "green": ((143, 209, 100), (79, 163, 79)),
    "blue": ((90, 184, 232), (47, 127, 196)),
    "purple": ((232, 138, 194), (143, 79, 168)),
    "pink": ((247, 198, 223), (232, 138, 194)),
}


def bow_path(color: str) -> Path:
    return CUSTOM_ROOT / f"bow_{color}.png"


# Potion sprites, one 32x32 frame per potion in recipe order.
POTION_SHEET_PATH = RESOURCE_ROOT / "potion.png"
POTION_FRAME_SIZE = 32

# Recipe i makes potion frame i; the order of the ingredients does not matter.
RECIPES = [
    {PINK_FLOWER, RED_BERRY},
    {BLUE_FLOWER, GREEN_HERB},
    {GREEN_HERB, WHITE_MUSHROOM},
    {PURPLE_HERB, BLUE_FLOWER},
    {BLUE_FLOWER, WHITE_MUSHROOM},
    {PINK_FLOWER, PURPLE_HERB},
    {PURPLE_HERB, WHITE_MUSHROOM},
    {PINK_FLOWER, BLUE_FLOWER},
]
# Every other pair (including the same ingredient twice) makes the last potion.
FAILED_POTION = len(RECIPES)

# Light, middle, and dark liquid colors of each potion, taken from its sprite.
# The dark shade is left out where the middle color darkened works well.
LIQUID_COLORS = [
    ((251, 131, 180), (244, 60, 112)),
    ((123, 194, 214), (63, 177, 174)),
    ((183, 240, 187), (116, 229, 130)),
    ((165, 147, 250), (95, 110, 250)),
    ((176, 206, 248), (103, 162, 252)),
    ((232, 139, 224), (210, 83, 216)),
    ((218, 184, 243), (186, 118, 242)),
    ((204, 154, 227), (180, 107, 214)),
    ((152, 151, 138), (96, 92, 58), (50, 48, 32)),
]
DARK_SHADE = 0.6


def liquid_shades(potion: int) -> tuple[tuple[int, int, int], ...]:
    """Return the light, middle, and dark liquid colors of a potion."""
    colors = LIQUID_COLORS[potion]
    if len(colors) == 3:
        return colors
    light, middle = colors
    dark = tuple(round(channel * DARK_SHADE) for channel in middle)
    return light, middle, dark


def brew(ingredients: list[str]) -> int:
    """Return the potion that the two ingredients make."""
    pair = set(ingredients)
    for potion, recipe in enumerate(RECIPES):
        if len(ingredients) == 2 and pair == recipe:
            return potion
    return FAILED_POTION
