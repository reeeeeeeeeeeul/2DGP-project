"""Screen-space UI widgets built from the Complete UI Essential Pack.

Everything here works in canvas pixels with the origin at the bottom-left,
like Pico2D. Pixel art is scaled by a whole number (UiStyle.scale) so it
stays crisp; text is rendered by SDL_ttf at the final size.
"""

import ctypes
import os
from pathlib import Path

import pico2d

import sounds
from decoration import CUSTOM_ROOT, RESOURCE_ROOT


UI_ROOT = RESOURCE_ROOT / "Complete_UI_Essential_Pack_Free" / "01_Flat_Theme" / "Sprites"
# Korean/English font that ships with Pico2D.
FONT_PATH = Path(os.environ["PICO2D_DATA_PATH"]) / "ConsolaMalgun.ttf"

TEXT_DARK = (64, 38, 24)
TEXT_LIGHT = (255, 253, 245)
TEXT_MUTED = (128, 92, 60)

# One art pixel of the UI is this many canvas pixels at a 1080-line screen.
REFERENCE_HEIGHT = 270


def ui_scale(canvas_height: int) -> int:
    return max(2, round(canvas_height / REFERENCE_HEIGHT))


def _load(name: str) -> pico2d.Image:
    return pico2d.load_image(str(UI_ROOT / f"UI_Flat_{name}.png"))


def mouse_position(event: pico2d.Event) -> tuple[int, int]:
    """Convert an SDL mouse position (top-left origin) to canvas coordinates."""
    return event.x, pico2d.get_canvas_height() - 1 - event.y


def is_key(event: pico2d.Event, *keys: int) -> bool:
    return event.type == pico2d.SDL_KEYDOWN and event.key in keys


CONFIRM_KEYS = (pico2d.SDLK_RETURN, pico2d.SDLK_SPACE, pico2d.SDLK_e, pico2d.SDLK_KP_ENTER)
UP_KEYS = (pico2d.SDLK_UP, pico2d.SDLK_w)
DOWN_KEYS = (pico2d.SDLK_DOWN, pico2d.SDLK_s)
LEFT_KEYS = (pico2d.SDLK_LEFT, pico2d.SDLK_a)
RIGHT_KEYS = (pico2d.SDLK_RIGHT, pico2d.SDLK_d)


class Box:
    """An axis-aligned rectangle in canvas pixels."""

    def __init__(self, x: float, y: float, w: float, h: float) -> None:
        self.x, self.y, self.w, self.h = x, y, w, h

    @property
    def centerx(self) -> float:
        return self.x + self.w / 2

    @property
    def centery(self) -> float:
        return self.y + self.h / 2

    def contains(self, px: float, py: float) -> bool:
        return self.x <= px < self.x + self.w and self.y <= py < self.y + self.h


class NineSlice:
    """An image whose corners keep their size while the rest stretches.

    Insets are in source pixels: left, right, bottom, top.
    """

    def __init__(self, image: pico2d.Image, left: int, right: int, bottom: int, top: int) -> None:
        self.image = image
        self.insets = (left, right, bottom, top)

    def draw(self, box: Box, scale: int) -> None:
        image = self.image
        left, right, bottom, top = self.insets
        source_x = (0, left, image.w - right, image.w)
        source_y = (0, bottom, image.h - top, image.h)
        dest_x = (box.x, box.x + left * scale, box.x + box.w - right * scale, box.x + box.w)
        dest_y = (box.y, box.y + bottom * scale, box.y + box.h - top * scale, box.y + box.h)
        for column in range(3):
            for row in range(3):
                sw = source_x[column + 1] - source_x[column]
                sh = source_y[row + 1] - source_y[row]
                dw = dest_x[column + 1] - dest_x[column]
                dh = dest_y[row + 1] - dest_y[row]
                if sw <= 0 or sh <= 0 or dw <= 0 or dh <= 0:
                    continue
                image.clip_draw_to_origin(
                    source_x[column], source_y[row], sw, sh,
                    round(dest_x[column]), round(dest_y[row]),
                    round(dest_x[column + 1]) - round(dest_x[column]),
                    round(dest_y[row + 1]) - round(dest_y[row]),
                )


class TextRenderer:
    """Renders and caches text textures, optionally with an outline."""

    def __init__(self) -> None:
        self._fonts: dict[int, pico2d.Font] = {}
        self._images: dict[tuple, pico2d.Image] = {}
        self._ink_centers: dict[int, float] = {}

    def _font(self, size: int) -> pico2d.Font:
        if size not in self._fonts:
            self._fonts[size] = pico2d.load_font(str(FONT_PATH), size)
        return self._fonts[size]

    def image(self, text: str, size: int, color: tuple[int, int, int]) -> pico2d.Image:
        key = (text, size, color)
        if key not in self._images:
            surface = pico2d.TTF_RenderUTF8_Blended(
                self._font(size).font,
                text.encode("utf-8"),
                pico2d.SDL_Color(*color),
            )
            texture = pico2d.SDL_CreateTextureFromSurface(pico2d.pico2d.renderer, surface)
            pico2d.SDL_FreeSurface(surface)
            self._images[key] = pico2d.pico2d.Image(texture)
        return self._images[key]

    def _ink_center(self, size: int) -> float:
        """Height of the middle of the letters above the bottom of a text image.

        A text image includes room for descenders below the letters, so its
        middle sits above the letters' middle. This measures where Korean
        letters actually are, so text can be centered on them.
        """
        if size not in self._ink_centers:
            surface = pico2d.TTF_RenderUTF8_Blended(
                self._font(size).font, "가".encode("utf-8"), pico2d.SDL_Color(0, 0, 0)
            )
            info = surface.contents
            alpha_shift = info.format.contents.Ashift
            rows = [
                y
                for y in range(info.h)
                if any(
                    (ctypes.cast(info.pixels + y * info.pitch, ctypes.POINTER(ctypes.c_uint32))[x]
                     >> alpha_shift) & 0xFF > 128
                    for x in range(info.w)
                )
            ]
            # Rows count from the top of the image.
            self._ink_centers[size] = info.h - (rows[0] + rows[-1] + 1) / 2
            pico2d.SDL_FreeSurface(surface)
        return self._ink_centers[size]

    def width(self, text: str, size: int) -> int:
        width = ctypes.c_int()
        pico2d.TTF_SizeUTF8(self._font(size).font, text.encode("utf-8"), ctypes.byref(width), None)
        return width.value

    def draw(
        self,
        text: str,
        x: float,
        y: float,
        size: int,
        color: tuple[int, int, int] = TEXT_DARK,
        align: str = "center",
        outline: tuple[int, int, int] | None = None,
        outline_width: int = 0,
        alpha: float = 1.0,
    ) -> None:
        """Draw text with the middle of its letters at y; x is set by align."""
        image = self.image(text, size, color)
        if align == "center":
            left = x - image.w / 2
        elif align == "right":
            left = x - image.w
        else:
            left = x
        bottom = y - self._ink_center(size)
        if outline is not None and outline_width > 0:
            shadow = self.image(text, size, outline)
            shadow.opacify(alpha)
            step = outline_width
            for dx in (-step, 0, step):
                for dy in (-step, 0, step):
                    if dx or dy:
                        shadow.draw_to_origin(round(left + dx), round(bottom + dy))
        image.opacify(alpha)
        image.draw_to_origin(round(left), round(bottom))


def fill_rect(box: Box, color: tuple[int, int, int], alpha: int) -> None:
    """Fill a box with a translucent color (used to dim what is behind menus)."""
    renderer = pico2d.pico2d.renderer
    pico2d.SDL_SetRenderDrawBlendMode(renderer, pico2d.SDL_BLENDMODE_BLEND)
    pico2d.SDL_SetRenderDrawColor(renderer, *color, alpha)
    height = pico2d.get_canvas_height()
    rect = pico2d.SDL_Rect(
        round(box.x), round(height - box.y - box.h), round(box.w), round(box.h)
    )
    pico2d.SDL_RenderFillRect(renderer, rect)


class UiStyle:
    """Shared images, scale, and text renderer for every menu."""

    def __init__(self, canvas_width: int, canvas_height: int) -> None:
        self.canvas_width = canvas_width
        self.canvas_height = canvas_height
        self.scale = ui_scale(canvas_height)
        self.text = TextRenderer()
        # Cream button; the four images are pressed, idle, raised, highest.
        self.button_images = {
            "pressed": _load("Button02a_1"),
            "idle": _load("Button02a_2"),
            "hover": _load("Button02a_4"),
        }
        # Rows of transparency above the button and of shadow below its face.
        self.button_gaps = {"pressed": (4, 2), "idle": (3, 3), "hover": (0, 6)}
        self.panel = NineSlice(_load("InputField01a"), 3, 3, 4, 3)
        self.title_banner = _load("Banner01a")
        self.slider_track = NineSlice(_load("Bar05a"), 3, 3, 3, 3)
        self.slider_fill = _load("BarFill01e")
        self.slider_handle = _load("Handle03a")
        self.underline = _load("BarFill01e")
        self.marker = _load("IconPlay01b")

        self.heart_full = pico2d.load_image(str(CUSTOM_ROOT / "life_heart_full.png"))
        self.heart_empty = pico2d.load_image(str(CUSTOM_ROOT / "life_heart_empty.png"))

    def px(self, art_pixels: float) -> int:
        """Canvas pixels for a length given in UI art pixels."""
        return round(art_pixels * self.scale)

    @property
    def font_size(self) -> int:
        return self.px(8)

    @property
    def small_font_size(self) -> int:
        return self.px(6)

    def draw_banner(self, centerx: float, centery: float, width: float, height_scale: int) -> Box:
        """Draw the ribbon banner stretched to width; return its face box."""
        image = self.title_banner
        s = self.scale * height_scale
        end = 9  # Source columns of each folded ribbon end.
        height = image.h * s
        left = centerx - width / 2
        bottom = centery - height / 2
        middle = width - 2 * end * s
        image.clip_draw_to_origin(0, 0, end, image.h, round(left), round(bottom), end * s, height)
        image.clip_draw_to_origin(end, 0, image.w - 2 * end, image.h,
                                  round(left + end * s), round(bottom), round(middle), height)
        image.clip_draw_to_origin(image.w - end, 0, end, image.h,
                                  round(left + end * s + middle), round(bottom), end * s, height)
        # The front face spans rows 5-15 from the top of the 20-row image.
        return Box(left + 9 * s, bottom + 4 * s, width - 18 * s, 11 * s)


class Button:
    """A cream push button with a text label."""

    def __init__(self, label: str, action, width: float, height: float) -> None:
        self.label = label
        self.action = action
        self.box = Box(0, 0, width, height)

    def draw(self, style: UiStyle, selected: bool, pressed: bool) -> None:
        state = "pressed" if pressed else "hover" if selected else "idle"
        image = style.button_images[state]
        NineSlice(image, 8, 8, 8, 8).draw(self.box, style.scale)
        top_gap, shadow = style.button_gaps[state]
        s = style.scale
        face_bottom = self.box.y + (shadow + 1) * s
        face_top = self.box.y + self.box.h - (top_gap + 1) * s
        centery = (face_bottom + face_top) / 2
        if selected:
            marker = style.marker
            # The arrow points at the button from just outside its left edge.
            mx = self.box.x - marker.w * s - 3 * s
            marker.draw_to_origin(round(mx), round(centery - marker.h * s / 2), marker.w * s, marker.h * s)
        style.text.draw(self.label, self.box.centerx, centery, style.font_size)


class ButtonMenu:
    """A column of buttons driven by the keyboard (W/S, arrows) or the mouse."""

    PRESS_TIME = 0.12  # How long a button shows as pressed before acting.

    def __init__(self, buttons: list[Button]) -> None:
        self.buttons = buttons
        self.selected = 0
        self._pressed: Button | None = None
        self._press_timer = 0.0
        self._mouse_down_on: Button | None = None

    def layout(self, centerx: float, top: float, gap: float) -> None:
        y = top
        for button in self.buttons:
            y -= button.box.h
            button.box.x = centerx - button.box.w / 2
            button.box.y = y
            y -= gap

    def handle_event(self, event: pico2d.Event) -> None:
        if self._pressed is not None:
            return
        if is_key(event, *UP_KEYS):
            self._select((self.selected - 1) % len(self.buttons))
        elif is_key(event, *DOWN_KEYS):
            self._select((self.selected + 1) % len(self.buttons))
        elif is_key(event, *CONFIRM_KEYS):
            self._press(self.buttons[self.selected])
        elif event.type == pico2d.SDL_MOUSEMOTION:
            hit = self._hit(event)
            if hit is not None:
                self._select(self.buttons.index(hit))
        elif event.type == pico2d.SDL_MOUSEBUTTONDOWN and event.button == pico2d.SDL_BUTTON_LEFT:
            self._mouse_down_on = self._hit(event)
        elif event.type == pico2d.SDL_MOUSEBUTTONUP and event.button == pico2d.SDL_BUTTON_LEFT:
            hit = self._hit(event)
            if hit is not None and hit is self._mouse_down_on:
                self.selected = self.buttons.index(hit)
                self._press(hit)
            self._mouse_down_on = None

    def _hit(self, event: pico2d.Event) -> Button | None:
        x, y = mouse_position(event)
        for button in self.buttons:
            if button.box.contains(x, y):
                return button
        return None

    def _select(self, index: int) -> None:
        if index != self.selected and len(self.buttons) > 1:
            sounds.play("ui_move")
        self.selected = index

    def _press(self, button: Button) -> None:
        self._pressed = button
        self._press_timer = self.PRESS_TIME
        sounds.play("ui_confirm")

    def update(self, delta_time: float) -> None:
        if self._pressed is None:
            return
        self._press_timer -= delta_time
        if self._press_timer <= 0:
            button, self._pressed = self._pressed, None
            button.action()

    def draw(self, style: UiStyle) -> None:
        for index, button in enumerate(self.buttons):
            pressed = button is self._pressed or button is self._mouse_down_on
            button.draw(style, index == self.selected, pressed)


class Slider:
    """A horizontal bar for a whole-number value from 0 to maximum."""

    def __init__(self, value: int, maximum: int, width: float, style: UiStyle) -> None:
        self.value = value
        self.maximum = maximum
        self.box = Box(0, 0, width, style.px(10))
        self.dragging = False

    def _track_span(self, style: UiStyle) -> tuple[float, float]:
        inset = style.px(3)
        return self.box.x + inset, self.box.x + self.box.w - inset

    def set_from_x(self, x: float, style: UiStyle) -> None:
        start, end = self._track_span(style)
        ratio = min(max((x - start) / (end - start), 0.0), 1.0)
        self.value = round(ratio * self.maximum)

    def step(self, amount: int) -> None:
        self.value = min(max(self.value + amount, 0), self.maximum)

    def draw(self, style: UiStyle) -> None:
        s = style.scale
        style.slider_track.draw(self.box, s)
        start, end = self._track_span(style)
        fill_width = (end - start) * self.value / self.maximum
        if fill_width > 0:
            style.slider_fill.clip_draw_to_origin(
                0, 0, 1, style.slider_fill.h,
                # The track's hole is 3 rows tall, 4 rows above its bottom.
                round(start), round(self.box.y + 4 * s), round(fill_width), 3 * s,
            )
        handle = style.slider_handle
        hx = start + fill_width - handle.w * s / 2
        hy = self.box.centery - handle.h * s / 2
        handle.draw_to_origin(round(hx), round(hy), handle.w * s, handle.h * s)
