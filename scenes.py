"""Title screen, gameplay, pause menu, and settings menu."""

from pathlib import Path

import pico2d

from game_world import CUSTOMERS_PER_ROUND, MAX_LIVES, GameWorld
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
TITLE_BACKGROUND_PATH = Path(__file__).parent / "alexas_fotos-background-image-809773.jpg"
# Horizontal center of the title and menu, as a share of the screen width.
# The paw prints on the background run through the left and bottom.
TITLE_COLUMN_X = 0.73
DIM_COLOR = (30, 18, 10)
# Hearts in the top-left corner: drawn at twice the UI scale.
HEART_SCALE = 2
HEART_MARGIN = 8  # UI pixels from the screen edges.
HEART_SPACING = 3
# A heart that was just lost blinks for this long.
HEART_BLINK_TIME = 1.0
HEART_BLINK_PERIOD = 0.15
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
        self.world = GameWorld(app.width, app.height)
        self._shown_lives = self.world.lives
        self._blink_timer = 0.0
        self.round = 1
        self._round_title_timer = ROUND_TITLE_TIME

    def handle_event(self, event: pico2d.Event) -> None:
        if is_key(event, pico2d.SDLK_ESCAPE):
            self.app.push(PauseScene(self.app))
            return
        self.world.handle_event(event)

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
        if self.world.is_game_over:
            self.app.push(ResultScene(self.app, "게임 오버", "화난 손님이 너무 많았어요..."))
        elif self.world.is_round_clear:
            self.app.push(ResultScene(
                self.app, "라운드 클리어!", f"손님 {CUSTOMERS_PER_ROUND}명을 모두 맞이했어요!"
            ))

    def draw(self) -> None:
        self.world.draw()
        self._draw_lives()
        self._draw_counters()
        self._draw_round_title()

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

    def __init__(self, style: UiStyle, width: float, height: float, title: str) -> None:
        self.style = style
        self.title = title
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
        fill_rect(Box(0, 0, style.canvas_width, style.canvas_height), DIM_COLOR, 150)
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


class ResultScene(Scene):
    """Shown when the round ends (cleared or lost); the game behind it freezes."""

    is_overlay = True

    def __init__(self, app, title: str, message: str) -> None:
        super().__init__(app)
        self.message = message
        style = app.style
        width, height = style.px(88), style.px(22)
        self.menu = ButtonMenu([
            Button("다시 시작", lambda: app.change(GameScene(app)), width, height),
            Button("타이틀로", lambda: app.change(TitleScene(app)), width, height),
            Button("게임 종료", app.quit, width, height),
        ])
        self.panel = MenuPanel(style, style.px(128), style.px(124), title)
        self.message_y = self.panel.title_y - style.px(19)
        self.menu.layout(self.panel.box.centerx, self.message_y - style.px(9), style.px(5))

    def handle_event(self, event: pico2d.Event) -> None:
        self.menu.handle_event(event)

    def update(self, delta_time: float) -> None:
        self.menu.update(delta_time)

    def draw(self) -> None:
        style = self.app.style
        self.panel.draw()
        style.text.draw(
            self.message,
            self.panel.box.centerx,
            self.message_y,
            style.small_font_size,
            TEXT_MUTED,
        )
        self.menu.draw(style)


class SettingsScene(Scene):
    """Volume sliders, a fullscreen switch, and the controls."""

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
        # Row centers from the top of the panel.
        self.rows = ["music", "effects", "fullscreen", "back"]
        row_y = [box.y + box.h - style.px(offset) for offset in (24, 42, 60)]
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
        elif is_key(event, *DOWN_KEYS):
            self.selected = (self.selected + 1) % len(self.rows)
        elif is_key(event, *LEFT_KEYS, *RIGHT_KEYS):
            amount = -1 if event.key in LEFT_KEYS else 1
            if current in ("music", "effects"):
                getattr(self, current).step(amount)
                self._sync()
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
            elif row == "fullscreen":
                for value, option in self.fullscreen_options.items():
                    if option.contains(x, y):
                        self._set_fullscreen(value)
            elif row == "back":
                self.back_menu.handle_event(event)
        elif event.type == pico2d.SDL_MOUSEBUTTONUP and event.button == pico2d.SDL_BUTTON_LEFT:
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

        style.text.draw(
            "이동 WASD   ·   상호작용 E   ·   일시정지 ESC",
            self.panel.box.centerx,
            self.back.box.y + self.back.box.h + style.px(9),
            style.small_font_size,
            TEXT_MUTED,
        )
        self.back_menu.selected = 0 if current == "back" else -1
        self.back_menu.draw(style)
