"""Pico2D canvas setup and main loop."""

import ctypes

import pico2d

from game_world import GameWorld


class GameFramework:
    """Opens the Pico2D canvas and runs the game world."""

    def run(self) -> None:
        self._open_fullscreen_canvas()
        world = GameWorld(pico2d.get_canvas_width(), pico2d.get_canvas_height())
        running = True
        previous_time = pico2d.get_time()

        while running:
            current_time = pico2d.get_time()
            delta_time = current_time - previous_time
            previous_time = current_time

            for event in pico2d.get_events():
                if event.type == pico2d.SDL_QUIT or (
                    event.type == pico2d.SDL_KEYDOWN
                    and event.key == pico2d.SDLK_ESCAPE
                ):
                    running = False
                world.handle_event(event)

            world.update(delta_time)
            world.draw()
            pico2d.update_canvas()

        # Images must be released before their renderer is destroyed.
        del world
        pico2d.close_canvas()

    @staticmethod
    def _open_fullscreen_canvas() -> None:
        # Pico2D needs an explicit size, so ask SDL for the desktop resolution.
        pico2d.SDL_Init(pico2d.SDL_INIT_VIDEO)
        mode = pico2d.SDL_DisplayMode()
        pico2d.SDL_GetDesktopDisplayMode(0, ctypes.byref(mode))
        pico2d.open_canvas(mode.w, mode.h, sync=True)
        # Borderless fullscreen; open_canvas(full=True) would switch display mode.
        pico2d.SDL_SetWindowFullscreen(
            pico2d.pico2d.window,
            pico2d.SDL_WINDOW_FULLSCREEN_DESKTOP,
        )
        pico2d.hide_lattice()
