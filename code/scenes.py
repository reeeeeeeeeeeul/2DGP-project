"""Title screen, gameplay, pause menu, and settings menu."""


import pico2d

import debug_view
import sounds
from carried_items import Potion, bow_image
from decoration import RESOURCE_ROOT
from game_world import CUSTOMERS_PER_ROUND, INTERACT_KEYS, MAX_LIVES, GameWorld
from recipes import RIBBON_COLORS, RIBBON_NAMES, RIBBON_SHADES
from settings import VOLUME_STEPS, Settings
from ui import (
    CONFIRM_KEYS,
    DOWN_KEYS,
    LEFT_KEYS,
    RIGHT_KEYS,
    TEXT_DARK,
    TEXT_LIGHT,
    TEXT_MUTED,
    UP_KEYS,
    Box,
    Button,
    ButtonMenu,
    Slider,
    UiStyle,
    fill_rect,
    is_key,
    mouse_position,
)


GAME_TITLE = "마녀의 작은 공방"
TITLE_BACKGROUND_PATH = RESOURCE_ROOT / "alexas_fotos-background-image-809773.jpg"
# Horizontal center of the title and menu, as a share of the screen width.
# The paw prints on the background run through the left and bottom.
TITLE_COLUMN_X = 0.73
DIM_COLOR = (30, 18, 10)
OUTLINE_COLOR = (43, 30, 47)
# Hearts in the top-left corner: drawn at twice the UI scale.
HEART_SCALE = 2
HEART_MARGIN = 8  # UI pixels from the screen edges.
HEART_SPACING = 3
# A heart that was just lost blinks for this long.
HEART_BLINK_TIME = 1.0
HEART_BLINK_PERIOD = 0.15
FINAL_ROUND = 3
# Shortcut keys that jump straight to a round (number row and keypad).
ROUND_KEYS = {
    pico2d.SDLK_1: 1, pico2d.SDLK_KP_1: 1,
    pico2d.SDLK_2: 2, pico2d.SDLK_KP_2: 2,
    pico2d.SDLK_3: 3, pico2d.SDLK_KP_3: 3,
}
DEBUG_KEY = pico2d.SDLK_BACKSLASH
COUNTER_SPACING = 3  # UI pixels between the counters on the right.
# The round title shows for this many seconds, fading in and out.
ROUND_TITLE_TIME = 2.5
ROUND_TITLE_FADE = 0.4
TEXT_FADED = (196, 170, 140)  # The option that is not chosen.


class Scene:
    """One screen of the game. The framework keeps scenes in a stack."""

    # Whether the scene below should still be drawn (true for pop-up menus).
    is_overlay = False

    def __init__(self, app) -> None:
        self.app = app

    def handle_event(self, event: pico2d.Event) -> None:
        pass

    def update(self, delta_time: float) -> None:
        pass

    def draw(self) -> None:
        pass


class TitleScene(Scene):
    def __init__(self, app) -> None:
        super().__init__(app)
        style = app.style
        # The photo is downscaled a lot, so smooth it instead of using the
        # crisp pixel-art filtering every other image uses.
        pico2d.SDL_SetHint(pico2d.SDL_HINT_RENDER_SCALE_QUALITY, b"1")
        self.background = pico2d.load_image(str(TITLE_BACKGROUND_PATH))
        pico2d.SDL_SetHint(pico2d.SDL_HINT_RENDER_SCALE_QUALITY, b"0")
        sounds.play_music("title")

        width, height = style.px(96), style.px(22)
        self.menu = ButtonMenu([
            Button("게임 시작", self._start, width, height),
            Button("설정", lambda: app.push(SettingsScene(app)), width, height),
            Button("게임 종료", app.quit, width, height),
        ])
        self.menu.layout(
            app.width * TITLE_COLUMN_X, app.height * 0.58, style.px(6)
        )

    def _start(self) -> None:
        self.app.change(GameScene(self.app))

    def handle_event(self, event: pico2d.Event) -> None:
        self.menu.handle_event(event)

    def update(self, delta_time: float) -> None:
        self.menu.update(delta_time)

    def draw(self) -> None:
        app, style = self.app, self.app.style
        draw_cover(self.background, app.width, app.height)

        centerx = app.width * TITLE_COLUMN_X
        title_size = style.px(16)
        title_width = style.text.width(GAME_TITLE, title_size) + style.px(48)
        face = style.draw_banner(centerx, app.height * 0.76, title_width, 2)
        style.text.draw(GAME_TITLE, centerx, face.centery, title_size, TEXT_DARK)
        style.text.draw(
            "~ 손님이 기다리는 물약 공방 ~",
            centerx,
            app.height * 0.76 - style.px(30),
            style.small_font_size,
            TEXT_LIGHT,
            outline=TEXT_DARK,
            outline_width=max(1, style.scale // 2),
        )

        self.menu.draw(style)
        style.text.draw(
            "W/S 선택   ·   E/Enter 확인",
            centerx,
            style.px(10),
            style.small_font_size,
            TEXT_LIGHT,
            outline=TEXT_DARK,
            outline_width=max(1, style.scale // 2),
        )


def draw_cover(image: pico2d.Image, width: int, height: int) -> None:
    """Draw image scaled to cover the whole canvas, cropping the overflow."""
    scale = max(width / image.w, height / image.h)
    draw_w, draw_h = image.w * scale, image.h * scale
    image.draw_to_origin(
        round((width - draw_w) / 2), round((height - draw_h) / 2), round(draw_w), round(draw_h)
    )


class GameScene(Scene):
    def __init__(self, app) -> None:
        super().__init__(app)
        # Delighted customers of each finished round, shown at the very end.
        self.round_results: list[int] = []
        sounds.play_music("workshop")
        self._start_round(1)

    def _start_round(self, round_number: int) -> None:
        """Begin a round with a fresh shop: full lives, no delighted customers."""
        previous = getattr(self, "world", None)
        self.round = round_number
        self.world = GameWorld(self.app.width, self.app.height, round_number)
        if previous is not None:
            # Keep walking if a direction key is still held down.
            self.world.character._pressed_keys = list(previous.character._pressed_keys)
        self._shown_lives = self.world.lives
        self._blink_timer = 0.0
        self._round_title_timer = ROUND_TITLE_TIME
        sounds.play("round_start")

    def handle_event(self, event: pico2d.Event) -> None:
        if is_key(event, pico2d.SDLK_ESCAPE):
            self.app.push(PauseScene(self.app))
            return
        if is_key(event, DEBUG_KEY):
            self.app.debug_mode = not self.app.debug_mode
            return
        if event.type == pico2d.SDL_KEYDOWN and event.key in ROUND_KEYS:
            self._jump_to_round(ROUND_KEYS[event.key])
            return
        self.world.handle_event(event)

    def _jump_to_round(self, round_number: int) -> None:
        """Restart at a round. Rounds skipped over count as 0 delighted."""
        kept = self.round_results[: round_number - 1]
        self.round_results = kept + [0] * (round_number - 1 - len(kept))
        self._start_round(round_number)

    def handle_background_event(self, event: pico2d.Event) -> None:
        # Keys released while a menu is open must still stop the walk.
        if event.type == pico2d.SDL_KEYUP:
            self.world.handle_event(event)

    def update(self, delta_time: float) -> None:
        self.world.update(delta_time)
        if self.world.lives < self._shown_lives:
            self._blink_timer = HEART_BLINK_TIME
        self._shown_lives = self.world.lives
        self._blink_timer = max(self._blink_timer - delta_time, 0.0)
        self._round_title_timer = max(self._round_title_timer - delta_time, 0.0)
        if self.world.wants_ribbon_picker:
            self.world.wants_ribbon_picker = False
            self.app.push(RibbonPickerScene(self.app, self))
        if self.world.is_game_over:
            # Stop the music so the jingle is heard; restarting brings it back.
            sounds.stop_music()
            sounds.play("game_over")
            self.app.push(ResultScene(self.app, "게임 오버", ["화난 손님이 너무 많았어요..."]))
        elif self.world.is_round_clear:
            self.round_results.append(self.world.delighted_count)
            if self.round < FINAL_ROUND:
                self._start_round(self.round + 1)
            else:
                sounds.stop_music()
                sounds.play("clear")
                self.app.push(ResultScene(self.app, "모든 라운드 클리어!", self._result_lines()))

    def _result_lines(self) -> list[str]:
        lines = [
            f"{number}라운드   대만족 {count} / {CUSTOMERS_PER_ROUND}명"
            for number, count in enumerate(self.round_results, start=1)
        ]
        total = sum(self.round_results)
        lines.append(f"합계   대만족 {total} / {CUSTOMERS_PER_ROUND * len(self.round_results)}명")
        return lines

    def draw(self) -> None:
        self.world.draw()
        if self.app.debug_mode:
            self.world.draw_debug()
        self._draw_lives()
        self._draw_counters()
        self._draw_round_title()
        if self.app.debug_mode:
            self._draw_debug_legend()

    def _draw_debug_legend(self) -> None:
        """List what each box color means, below the hearts."""
        style = self.app.style
        heart_height = style.heart_full.h * style.scale * HEART_SCALE
        top = self.app.height - style.px(HEART_MARGIN) - heart_height - style.px(10)
        debug_view.draw_legend(style, style.px(HEART_MARGIN), top)

    def _draw_counters(self) -> None:
        """Show customers still to come and delighted customers, top-right."""
        style = self.app.style
        # Same height and margin as the hearts on the left.
        height = style.heart_full.h * style.scale * HEART_SCALE
        width = style.px(72)
        top = self.app.height - style.px(HEART_MARGIN)
        rows = (
            ("남은 손님", self.world.customers_left),
            ("대만족 손님", self.world.delighted_count),
        )
        for label, value in rows:
            box = Box(self.app.width - style.px(HEART_MARGIN) - width, top - height, width, height)
            style.panel.draw(box, style.scale)
            # The panel's darker bottom edge takes a few rows, so center above it.
            centery = box.y + style.px(2) + (box.h - style.px(2)) / 2
            style.text.draw(label, box.x + style.px(7), centery, style.small_font_size,
                            TEXT_MUTED, align="left")
            style.text.draw(str(value), box.x + box.w - style.px(8), centery,
                            style.font_size, TEXT_DARK, align="right")
            top -= height + style.px(COUNTER_SPACING)

    def _draw_round_title(self) -> None:
        """Fade a "1라운드" banner in and out over the middle of the screen."""
        if self._round_title_timer <= 0:
            return
        elapsed = ROUND_TITLE_TIME - self._round_title_timer
        alpha = min(
            1.0,
            elapsed / ROUND_TITLE_FADE,
            self._round_title_timer / ROUND_TITLE_FADE,
        )
        style = self.app.style
        text = f"{self.round}라운드"
        size = style.px(16)
        centerx, centery = self.app.width / 2, self.app.height * 0.6
        banner = style.title_banner
        banner.opacify(alpha)
        face = style.draw_banner(centerx, centery, style.text.width(text, size) + style.px(48), 2)
        banner.opacify(1.0)
        style.text.draw(text, centerx, face.centery, size, TEXT_DARK, alpha=alpha)

    def _draw_lives(self) -> None:
        """Draw a full heart per life left and empty hearts for lost lives."""
        style = self.app.style
        s = style.scale * HEART_SCALE
        image = style.heart_full
        width, height = image.w * s, image.h * s
        x = style.px(HEART_MARGIN)
        y = self.app.height - style.px(HEART_MARGIN) - height
        lives = self.world.lives
        blinking = self._blink_timer > 0 and int(self._blink_timer / HEART_BLINK_PERIOD) % 2 == 0
        for index in range(MAX_LIVES):
            # The heart just lost flashes full before staying empty.
            full = index < lives or (index == lives and blinking)
            heart = style.heart_full if full else style.heart_empty
            heart.draw_to_origin(round(x), round(y), width, height)
            x += width + style.px(HEART_SPACING)


class MenuPanel:
    """A cream panel in the middle of the screen with a title on top."""

    def __init__(
        self,
        style: UiStyle,
        width: float,
        height: float,
        title: str,
        dim_alpha: int = 150,
    ) -> None:
        self.style = style
        self.title = title
        # How much the screen behind is darkened.
        self.dim_alpha = dim_alpha
        self.box = Box(
            (style.canvas_width - width) / 2,
            (style.canvas_height - height) / 2,
            width,
            height,
        )

    @property
    def title_y(self) -> float:
        return self.box.y + self.box.h

    def draw(self) -> None:
        style = self.style
        fill_rect(Box(0, 0, style.canvas_width, style.canvas_height), DIM_COLOR, self.dim_alpha)
        style.panel.draw(self.box, style.scale)
        title_size = style.px(11)
        width = style.text.width(self.title, title_size) + style.px(40)
        face = style.draw_banner(self.box.centerx, self.title_y, width, 1)
        style.text.draw(self.title, self.box.centerx, face.centery, title_size)


class PauseScene(Scene):
    is_overlay = True

    def __init__(self, app) -> None:
        super().__init__(app)
        style = app.style
        width, height = style.px(88), style.px(22)
        self.menu = ButtonMenu([
            Button("계속하기", app.pop, width, height),
            Button("설정", lambda: app.push(SettingsScene(app)), width, height),
            Button("타이틀로", lambda: app.change(TitleScene(app)), width, height),
            Button("게임 종료", app.quit, width, height),
        ])
        self.panel = MenuPanel(style, style.px(128), style.px(131), "일시정지")
        self.menu.layout(self.panel.box.centerx, self.panel.title_y - style.px(16), style.px(5))

    def handle_event(self, event: pico2d.Event) -> None:
        if is_key(event, pico2d.SDLK_ESCAPE):
            self.app.pop()
            return
        self.menu.handle_event(event)

    def update(self, delta_time: float) -> None:
        self.menu.update(delta_time)

    def draw(self) -> None:
        self.panel.draw()
        self.menu.draw(self.app.style)


class RibbonPickerScene(Scene):
    """A timing game for tying a ribbon on the held potion.

    A marker sweeps back and forth over a bar of the six ribbon colors.
    Space stops it on a color; the interact key (E/Enter) then ties that
    ribbon, or Space starts the marker again. The shop keeps running behind
    it, so the customer's clock keeps ticking while the player plays.
    """

    is_overlay = True
    BAR_WIDTH = 168  # UI pixels.
    BAR_HEIGHT = 12
    BORDER = 1
    # Seconds for the marker to cross the bar once.
    SWEEP_TIME = 1.1

    def __init__(self, app, game: "GameScene") -> None:
        super().__init__(app)
        self.game = game
        self.world = game.world
        # Stop walking; keys go to the mini-game while it is open.
        self.world.character._pressed_keys.clear()
        style = app.style
        self.panel = MenuPanel(
            style, style.px(self.BAR_WIDTH + 24), style.px(62), "리본 묶기", dim_alpha=60
        )
        # At the top of the screen, so the order bubble at the counter stays
        # in view below it.
        self.panel.box.y = app.height - self.panel.box.h - style.px(14)
        self.bar = Box(
            self.panel.box.centerx - style.px(self.BAR_WIDTH) / 2,
            self.panel.box.y + style.px(26),
            style.px(self.BAR_WIDTH),
            style.px(self.BAR_HEIGHT),
        )
        self.position = 0.0  # Marker position along the bar, 0 to 1.
        self.direction = 1
        # The color the marker was stopped on, waiting to be confirmed.
        self.chosen: str | None = None

    def _color_at_marker(self) -> str:
        index = min(int(self.position * len(RIBBON_COLORS)), len(RIBBON_COLORS) - 1)
        return RIBBON_COLORS[index]

    def handle_event(self, event: pico2d.Event) -> None:
        if is_key(event, pico2d.SDLK_ESCAPE):
            self.app.pop()
        elif is_key(event, pico2d.SDLK_SPACE):
            # Stop on a color, or start again after stopping.
            self.chosen = self._color_at_marker() if self.chosen is None else None
            sounds.play("tick")
        elif is_key(event, *INTERACT_KEYS) and self.chosen is not None:
            self.world.tie_ribbon(self.chosen)
            self.app.pop()

    def update(self, delta_time: float) -> None:
        if self.chosen is None:
            self.position += self.direction * delta_time / self.SWEEP_TIME
            if self.position >= 1.0:
                self.position, self.direction = 2.0 - self.position, -1
            elif self.position <= 0.0:
                self.position, self.direction = -self.position, 1
        self.game.update(delta_time)
        if self.app.scenes[-1] is not self:
            return
        # Close if the round changed or the potion is gone (e.g. game over).
        if self.game.world is not self.world or not isinstance(self.world.held_item, Potion):
            self.app.pop()

    def draw(self) -> None:
        style = self.app.style
        self.panel.draw()
        self._draw_bar(style)
        if self.chosen is None:
            hint = "스페이스로 멈추기   ·   ESC 취소"
            style.text.draw(hint, self.panel.box.centerx, self.panel.box.y + style.px(9),
                            style.small_font_size, TEXT_MUTED)
        else:
            self._draw_chosen(style)

    def _draw_bar(self, style: UiStyle) -> None:
        border = style.px(self.BORDER)
        bar = self.bar
        fill_rect(Box(bar.x - border, bar.y - border, bar.w + border * 2, bar.h + border * 2),
                  OUTLINE_COLOR, 255)
        segment = bar.w / len(RIBBON_COLORS)
        for index, color in enumerate(RIBBON_COLORS):
            light, main = RIBBON_SHADES[color]
            left = round(bar.x + index * segment)
            right = round(bar.x + (index + 1) * segment)
            fill_rect(Box(left, bar.y, right - left, bar.h), main, 255)
            # A lighter strip along the top makes it look like ribbon.
            fill_rect(Box(left, bar.y + bar.h - style.px(3), right - left, style.px(2)), light, 255)
            if index:
                fill_rect(Box(left, bar.y, border, bar.h), OUTLINE_COLOR, 255)
        # The marker: a white post with a dark outline, taller than the bar.
        marker_x = bar.x + bar.w * self.position
        width, height = style.px(3), bar.h + style.px(8)
        post = Box(marker_x - width / 2, bar.y - style.px(4), width, height)
        fill_rect(Box(post.x - border, post.y - border, post.w + border * 2, post.h + border * 2),
                  OUTLINE_COLOR, 255)
        fill_rect(post, (255, 255, 255), 255)

    def _draw_chosen(self, style: UiStyle) -> None:
        """Show the bow the marker stopped on and how to confirm it."""
        bow = bow_image(self.chosen)
        s = style.scale * 3 // 2
        y = self.panel.box.y + style.px(9)
        name = f"{RIBBON_NAMES[self.chosen]} 리본   E/Enter 확정 · 스페이스 다시"
        text_width = style.text.width(name, style.small_font_size)
        total = bow.w * s + style.px(4) + text_width
        left = self.panel.box.centerx - total / 2
        bow.draw_to_origin(round(left), round(y - bow.h * s / 2), bow.w * s, bow.h * s)
        style.text.draw(name, left + bow.w * s + style.px(4), y, style.small_font_size,
                        TEXT_DARK, align="left")


class ResultScene(Scene):
    """Shown when the round ends (cleared or lost); the game behind it freezes."""

    is_overlay = True

    def __init__(self, app, title: str, lines: list[str]) -> None:
        super().__init__(app)
        self.lines = lines
        style = app.style
        line_height = style.px(12) if len(lines) > 1 else style.px(10)
        width, height = style.px(88), style.px(22)
        self.menu = ButtonMenu([
            Button("다시 시작", lambda: app.change(GameScene(app)), width, height),
            Button("타이틀로", lambda: app.change(TitleScene(app)), width, height),
            Button("게임 종료", app.quit, width, height),
        ])
        # The panel grows with the number of lines above the buttons.
        extra = line_height * (len(lines) - 1)
        self.panel = MenuPanel(style, style.px(140), style.px(124) + extra, title)
        self.line_height = line_height
        self.message_y = self.panel.title_y - style.px(19)
        last_line_y = self.message_y - extra
        self.menu.layout(self.panel.box.centerx, last_line_y - style.px(9), style.px(5))

    def handle_event(self, event: pico2d.Event) -> None:
        self.menu.handle_event(event)

    def update(self, delta_time: float) -> None:
        self.menu.update(delta_time)

    def draw(self) -> None:
        style = self.app.style
        self.panel.draw()
        y = self.message_y
        for index, line in enumerate(self.lines):
            # With several lines (round results), the last one is the total.
            is_total = len(self.lines) > 1 and index == len(self.lines) - 1
            style.text.draw(
                line,
                self.panel.box.centerx,
                y,
                style.px(10) if is_total else style.font_size if len(self.lines) > 1
                else style.small_font_size,
                TEXT_DARK if len(self.lines) > 1 else TEXT_MUTED,
            )
            y -= self.line_height
        self.menu.draw(style)


class SettingsScene(Scene):
    """Volume sliders and a fullscreen switch."""

    is_overlay = True

    def __init__(self, app) -> None:
        super().__init__(app)
        style = app.style
        settings: Settings = app.settings
        self.panel = MenuPanel(style, style.px(168), style.px(132), "설정")
        box = self.panel.box

        self.label_x = box.x + style.px(16)
        control_x = box.x + style.px(66)
        control_width = style.px(70)
        self.value_x = box.x + box.w - style.px(12)

        self.music = Slider(settings.music_volume, VOLUME_STEPS, control_width, style)
        self.effects = Slider(settings.effect_volume, VOLUME_STEPS, control_width, style)
        # Row centers from the top of the panel, spread evenly between the
        # title and the back button.
        self.rows = ["music", "effects", "fullscreen", "back"]
        row_y = [box.y + box.h - style.px(offset) for offset in (28, 54, 80)]
        self.row_y = dict(zip(self.rows, row_y))
        for slider, name in ((self.music, "music"), (self.effects, "effects")):
            slider.box.x = control_x
            slider.box.y = self.row_y[name] - slider.box.h / 2
        # Fullscreen is chosen by clicking the words "켜기" or "끄기".
        option_y = self.row_y["fullscreen"] - style.px(8)
        self.fullscreen_options = {
            True: Box(control_x, option_y, style.px(28), style.px(16)),
            False: Box(control_x + style.px(36), option_y, style.px(28), style.px(16)),
        }
        self.back = Button("돌아가기", self._close, style.px(72), style.px(22))
        self.back.box.x = box.centerx - self.back.box.w / 2
        self.back.box.y = box.y + style.px(10)
        self.back_menu = ButtonMenu([self.back])
        self.selected = 0
        self._dragging: Slider | None = None

    def _close(self) -> None:
        self.app.settings.save()
        self.app.pop()

    def _sync(self) -> None:
        settings = self.app.settings
        settings.music_volume = self.music.value
        settings.effect_volume = self.effects.value
        settings.apply_volume()

    def _set_fullscreen(self, fullscreen: bool) -> None:
        settings = self.app.settings
        if settings.fullscreen != fullscreen:
            settings.fullscreen = fullscreen
            settings.apply_display()

    def _row_at(self, x: float, y: float) -> str | None:
        style = self.app.style
        box = self.panel.box
        if self.back.box.contains(x, y):
            return "back"
        for name in ("music", "effects", "fullscreen"):
            row = Box(box.x, self.row_y[name] - style.px(8), box.w, style.px(16))
            if row.contains(x, y):
                return name
        return None

    def handle_event(self, event: pico2d.Event) -> None:
        style = self.app.style
        current = self.rows[self.selected]
        if is_key(event, pico2d.SDLK_ESCAPE):
            self._close()
        elif is_key(event, *UP_KEYS):
            self.selected = (self.selected - 1) % len(self.rows)
            sounds.play("ui_move")
        elif is_key(event, *DOWN_KEYS):
            self.selected = (self.selected + 1) % len(self.rows)
            sounds.play("ui_move")
        elif is_key(event, *LEFT_KEYS, *RIGHT_KEYS):
            amount = -1 if event.key in LEFT_KEYS else 1
            if current in ("music", "effects"):
                getattr(self, current).step(amount)
                self._sync()
                # Also lets the player hear the new effect volume.
                sounds.play("ui_move")
            elif current == "fullscreen":
                # Left picks "켜기" and right picks "끄기", as they are laid out.
                self._set_fullscreen(event.key in LEFT_KEYS)
        elif is_key(event, *CONFIRM_KEYS):
            if current == "fullscreen":
                self._set_fullscreen(not self.app.settings.fullscreen)
            elif current == "back":
                self.back_menu.handle_event(event)
        elif event.type == pico2d.SDL_MOUSEMOTION:
            x, y = mouse_position(event)
            if self._dragging is not None:
                self._dragging.set_from_x(x, style)
                self._sync()
            row = self._row_at(x, y)
            if row is not None:
                self.selected = self.rows.index(row)
        elif event.type == pico2d.SDL_MOUSEBUTTONDOWN and event.button == pico2d.SDL_BUTTON_LEFT:
            x, y = mouse_position(event)
            row = self._row_at(x, y)
            if row in ("music", "effects"):
                self._dragging = getattr(self, row)
                self._dragging.set_from_x(x, style)
                self._sync()
                sounds.play("ui_move")
            elif row == "fullscreen":
                for value, option in self.fullscreen_options.items():
                    if option.contains(x, y):
                        self._set_fullscreen(value)
            elif row == "back":
                self.back_menu.handle_event(event)
        elif event.type == pico2d.SDL_MOUSEBUTTONUP and event.button == pico2d.SDL_BUTTON_LEFT:
            if self._dragging is not None:
                sounds.play("ui_move")
            self._dragging = None
            self.back_menu.handle_event(event)

    def update(self, delta_time: float) -> None:
        self.back_menu.update(delta_time)

    def draw(self) -> None:
        style = self.app.style
        self.panel.draw()
        current = self.rows[self.selected]
        labels = {"music": "배경음악", "effects": "효과음", "fullscreen": "전체 화면"}
        for name, label in labels.items():
            y = self.row_y[name]
            if name == current:
                marker = style.marker
                s = style.scale
                marker.draw_to_origin(
                    round(self.label_x - marker.w * s - style.px(3)), round(y - marker.h * s / 2),
                    marker.w * s, marker.h * s,
                )
            style.text.draw(label, self.label_x, y, style.font_size, align="left")
        for slider, name in ((self.music, "music"), (self.effects, "effects")):
            slider.draw(style)
            style.text.draw(
                str(slider.value), self.value_x, self.row_y[name], style.font_size, align="right"
            )

        y = self.row_y["fullscreen"]
        for value, label in ((True, "켜기"), (False, "끄기")):
            option = self.fullscreen_options[value]
            chosen = self.app.settings.fullscreen == value
            style.text.draw(
                label, option.centerx, y, style.font_size, TEXT_DARK if chosen else TEXT_FADED
            )
            if chosen:
                # An orange underline marks the current choice.
                width = style.text.width(label, style.font_size)
                style.underline.draw_to_origin(
                    round(option.centerx - width / 2), round(y - style.px(7)),
                    width, style.px(2),
                )

        self.back_menu.selected = 0 if current == "back" else -1
        self.back_menu.draw(style)
