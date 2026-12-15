"""Debug overlay: draws every collision and interaction box over the game."""

import pico2d

from camera import Camera
from rect import Rect


# (label, color) for each kind of box; the legend lists them in this order.
WALL = ("벽·가구 (몸 전체 막음)", (255, 60, 60))
FOOTPRINT = ("바닥 장애물 (발만 막음)", (255, 160, 40))
PLAYER = ("플레이어", (80, 230, 90))
FEET = ("플레이어 발", (230, 240, 60))
CUSTOMER = ("손님", (80, 150, 255))
INTERACT = ("상호작용 물체", (60, 230, 230))
REACH = ("상호작용 범위 (플레이어 중심 기준)", (200, 130, 255))
BOUNDS = ("이동 가능 영역", (255, 255, 255))
LEGEND = (WALL, FOOTPRINT, PLAYER, FEET, CUSTOMER, INTERACT, REACH, BOUNDS)

FILL_ALPHA = 70
LINE_ALPHA = 230
LINE_WIDTH = 2  # Screen pixels.


def draw_box(
    camera: Camera,
    rect: Rect,
    color: tuple[int, int, int],
    filled: bool = True,
    line_alpha: int = LINE_ALPHA,
) -> None:
    """Draw a world rect as a translucent box with a solid outline."""
    x, y, w, h = camera.tile_area(rect)
    renderer = pico2d.pico2d.renderer
    # SDL counts y from the top of the canvas.
    top = pico2d.get_canvas_height() - y - h
    pico2d.SDL_SetRenderDrawBlendMode(renderer, pico2d.SDL_BLENDMODE_BLEND)
    if filled:
        pico2d.SDL_SetRenderDrawColor(renderer, *color, FILL_ALPHA)
        pico2d.SDL_RenderFillRect(renderer, pico2d.SDL_Rect(x, top, w, h))
    pico2d.SDL_SetRenderDrawColor(renderer, *color, line_alpha)
    for inset in range(LINE_WIDTH):
        if w - inset * 2 > 0 and h - inset * 2 > 0:
            pico2d.SDL_RenderDrawRect(
                renderer,
                pico2d.SDL_Rect(x + inset, top + inset, w - inset * 2, h - inset * 2),
            )


def grow(rect: Rect, amount: float) -> Rect:
    return Rect(
        rect.left - amount,
        rect.bottom - amount,
        rect.width + amount * 2,
        rect.height + amount * 2,
    )


def draw_legend(style, x: float, y: float) -> None:
    """List the box colors, from the top-left corner (x, y) downward."""
    size = style.small_font_size
    line = style.px(9)
    swatch = style.px(6)
    style.text.draw("디버그 모드  ( \\ 키로 끄기 )", x, y, size, (255, 255, 255),
                    align="left", outline=(0, 0, 0), outline_width=max(1, style.scale // 2))
    for label, color in LEGEND:
        y -= line
        _fill_screen(x, y - swatch / 2, swatch, swatch, color)
        style.text.draw(label, x + swatch + style.px(3), y, size, (255, 255, 255),
                        align="left", outline=(0, 0, 0), outline_width=max(1, style.scale // 2))


def _fill_screen(x: float, y: float, w: float, h: float, color: tuple[int, int, int]) -> None:
    renderer = pico2d.pico2d.renderer
    top = pico2d.get_canvas_height() - y - h
    pico2d.SDL_SetRenderDrawColor(renderer, *color, 255)
    pico2d.SDL_RenderFillRect(renderer, pico2d.SDL_Rect(round(x), round(top), round(w), round(h)))
