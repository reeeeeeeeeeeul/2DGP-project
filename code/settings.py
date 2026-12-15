"""Player settings, saved to settings.json next to the game."""

import ctypes
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import pico2d


if getattr(sys, "frozen", False):
    # The packaged game keeps its settings beside the .exe.
    SETTINGS_PATH = Path(sys.executable).parent / "settings.json"
else:
    SETTINGS_PATH = Path(__file__).parent.parent / "settings.json"
VOLUME_STEPS = 10
# Size of the window, relative to the screen, when not in fullscreen.
WINDOWED_RATIO = 0.75


@dataclass
class Settings:
    music_volume: int = 7  # 0 to VOLUME_STEPS
    effect_volume: int = 7
    fullscreen: bool = True

    @classmethod
    def load(cls) -> "Settings":
        try:
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        settings = cls()
        for key, value in data.items():
            if hasattr(settings, key):
                setattr(settings, key, value)
        return settings

    def save(self) -> None:
        try:
            SETTINGS_PATH.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        except OSError:
            pass  # E.g. the game is in a read-only folder; keep playing.

    def apply_volume(self) -> None:
        """Set the SDL_mixer volumes used by music and sound effects."""
        if not pico2d.pico2d.audio_on:
            return
        pico2d.Mix_VolumeMusic(round(128 * self.music_volume / VOLUME_STEPS))
        pico2d.Mix_Volume(-1, round(128 * self.effect_volume / VOLUME_STEPS))

    def apply_display(self) -> None:
        """Switch between borderless fullscreen and a centered window.

        The canvas keeps its size; SDL scales it to fit the window.
        """
        window = pico2d.pico2d.window
        renderer = pico2d.pico2d.renderer
        width, height = pico2d.get_canvas_width(), pico2d.get_canvas_height()
        pico2d.SDL_RenderSetLogicalSize(renderer, width, height)
        if self.fullscreen:
            pico2d.SDL_SetWindowFullscreen(window, pico2d.SDL_WINDOW_FULLSCREEN_DESKTOP)
        else:
            pico2d.SDL_SetWindowFullscreen(window, 0)
            pico2d.SDL_SetWindowBordered(window, pico2d.SDL_TRUE)
            pico2d.SDL_SetWindowSize(
                window, round(width * WINDOWED_RATIO), round(height * WINDOWED_RATIO)
            )
            centered = pico2d.SDL_WINDOWPOS_CENTERED
            pico2d.SDL_SetWindowPosition(window, centered, centered)


def desktop_size() -> tuple[int, int]:
    mode = pico2d.SDL_DisplayMode()
    pico2d.SDL_GetDesktopDisplayMode(0, ctypes.byref(mode))
    return mode.w, mode.h
