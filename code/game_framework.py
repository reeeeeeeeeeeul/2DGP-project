"""Pico2D canvas setup, the scene stack, and the main loop."""

import pico2d

import sounds
from settings import Settings, desktop_size
from ui import UiStyle


class GameFramework:
    """Opens the canvas and runs a stack of scenes.

    The top scene gets input and updates. Pop-up scenes (pause, settings)
    are drawn over the scenes below them.
    """

    def __init__(self) -> None:
        self.scenes = []
        self.running = False
        # Shows collision boxes over the game; toggled with the \ key.
        self.debug_mode = False

    def run(self) -> None:
        # Imported here so Pico2D is initialized before scenes load assets.
        from scenes import TitleScene

        self.settings = Settings.load()
        self._open_canvas()
        self.width, self.height = pico2d.get_canvas_width(), pico2d.get_canvas_height()
        self.style = UiStyle(self.width, self.height)
        self.scenes = [TitleScene(self)]
        self.running = True
        previous_time = pico2d.get_time()

        while self.running:
            current_time = pico2d.get_time()
            delta_time = current_time - previous_time
            previous_time = current_time

            for event in pico2d.get_events():
                if event.type == pico2d.SDL_QUIT:
                    self.quit()
                    break
                top = self.scenes[-1]
                for scene in self.scenes[:-1]:
                    if hasattr(scene, "handle_background_event"):
                        scene.handle_background_event(event)
                top.handle_event(event)

            if not self.running:
                break
            self.scenes[-1].update(delta_time)
            self._draw()

        # Images must be released before their renderer is destroyed.
        self.scenes.clear()
        sounds.release()
        del self.style
        pico2d.close_canvas()

    def _draw(self) -> None:
        pico2d.clear_canvas()
        first = len(self.scenes) - 1
        while first > 0 and self.scenes[first].is_overlay:
            first -= 1
        for scene in self.scenes[first:]:
            scene.draw()
        pico2d.update_canvas()

    def push(self, scene) -> None:
        self.scenes.append(scene)

    def pop(self) -> None:
        self.scenes.pop()

    def change(self, scene) -> None:
        """Replace every scene with a new one (e.g. title -> game)."""
        self.scenes.clear()
        self.scenes.append(scene)

    def quit(self) -> None:
        self.running = False

    def _open_canvas(self) -> None:
        # Pico2D needs an explicit size, so ask SDL for the desktop resolution.
        pico2d.SDL_Init(pico2d.SDL_INIT_VIDEO)
        width, height = desktop_size()
        pico2d.open_canvas(width, height, sync=True)
        pico2d.hide_lattice()
        self.settings.apply_display()
        sounds.open_channels()
        self.settings.apply_volume()
