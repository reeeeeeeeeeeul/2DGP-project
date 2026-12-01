"""Particle effects: sparkles when a potion is brewed, black smoke when it fails."""

import math
import random

import pico2d

from camera import Camera
from decoration import CUSTOM_ROOT
from rect import Rect


SPARKLE_PATH = CUSTOM_ROOT / "fx_sparkle.png"
PUFF_PATH = CUSTOM_ROOT / "fx_puff.png"
WHITE = (255, 255, 255)
# Shades of the smoke from a failed potion.
SMOKE_COLORS = ((30, 26, 36), (52, 46, 58), (78, 70, 84))


class Particle:
    """One sparkle or puff moving in world units."""

    def __init__(
        self,
        image: pico2d.Image,
        x: float,
        y: float,
        velocity_x: float,
        velocity_y: float,
        size: float,
        end_size: float,
        life: float,
        color: tuple[int, int, int],
        gravity: float = 0.0,
        drag: float = 0.0,
        alpha: float = 1.0,
        fade_share: float = 0.5,
        twinkle: bool = False,
    ) -> None:
        self.image = image
        self.x, self.y = x, y
        self.velocity_x, self.velocity_y = velocity_x, velocity_y
        self.size, self.end_size = size, end_size
        self.life = life
        self.age = 0.0
        self.color = color
        self.gravity = gravity  # Added to the vertical speed each second.
        self.drag = drag  # Share of the speed lost per second.
        self.alpha = alpha
        self.fade_share = fade_share  # The last part of the life spent fading.
        self.twinkle = twinkle
        self._twinkle_phase = random.uniform(0, math.tau)

    @property
    def is_dead(self) -> bool:
        return self.age >= self.life

    def update(self, delta_time: float) -> None:
        self.age += delta_time
        slow = max(1.0 - self.drag * delta_time, 0.0)
        self.velocity_x *= slow
        self.velocity_y = self.velocity_y * slow + self.gravity * delta_time
        self.x += self.velocity_x * delta_time
        self.y += self.velocity_y * delta_time

    def draw(self, camera: Camera) -> None:
        progress = min(self.age / self.life, 1.0)
        size = self.size + (self.end_size - self.size) * progress
        if self.twinkle:
            size *= 0.75 + 0.25 * math.sin(self.age * 18 + self._twinkle_phase)
        fade_start = 1.0 - self.fade_share
        alpha = self.alpha
        if progress > fade_start:
            alpha *= 1.0 - (progress - fade_start) / self.fade_share
        texture = self.image.texture
        pico2d.SDL_SetTextureColorMod(texture, *self.color)
        self.image.opacify(max(alpha, 0.0))
        self.image.draw_to_origin(
            *camera.sprite_area(Rect(self.x - size / 2, self.y - size / 2, size, size))
        )
        pico2d.SDL_SetTextureColorMod(texture, 255, 255, 255)
        self.image.opacify(1.0)


class Effects:
    """All particles in the shop, drawn above the room and the characters."""

    def __init__(self) -> None:
        self.sparkle = pico2d.load_image(str(SPARKLE_PATH))
        self.puff = pico2d.load_image(str(PUFF_PATH))
        self.particles: list[Particle] = []

    def update(self, delta_time: float) -> None:
        for particle in self.particles:
            particle.update(delta_time)
        self.particles = [p for p in self.particles if not p.is_dead]

    def draw(self, camera: Camera) -> None:
        for particle in self.particles:
            particle.draw(camera)

    def brew_success(self, x: float, y: float, colors: tuple[tuple[int, int, int], ...]) -> None:
        """A flash, then sparkles in the potion's colors burst up and fall."""
        light, middle, _ = colors
        self.particles.append(Particle(
            self.puff, x, y, 0, 0, 16, 90, 0.35, WHITE, alpha=0.85, fade_share=1.0,
        ))
        self.particles.append(Particle(
            self.puff, x, y, 0, 0, 12, 64, 0.5, light, alpha=0.75, fade_share=1.0,
        ))
        for _ in range(30):
            angle = math.radians(random.uniform(20, 160))
            speed = random.uniform(90, 200)
            self.particles.append(Particle(
                self.sparkle, x, y,
                math.cos(angle) * speed, math.sin(angle) * speed,
                random.uniform(10, 16), 5, random.uniform(0.9, 1.4),
                random.choice((light, middle, WHITE)),
                gravity=-240, drag=1.2, fade_share=0.4, twinkle=True,
            ))
        for _ in range(7):
            self.particles.append(Particle(
                self.puff, x + random.uniform(-14, 14), y,
                random.uniform(-6, 6), random.uniform(25, 55),
                random.uniform(4, 7), random.uniform(7, 10), random.uniform(0.7, 1.2),
                light, alpha=0.85, fade_share=0.5,
            ))

    def brew_failure(self, x: float, y: float) -> None:
        """Black smoke bursts out of the cauldron and drifts up as it fades."""
        for index in range(18):
            angle = math.tau * index / 18 + random.uniform(-0.2, 0.2)
            speed = random.uniform(70, 150)
            self.particles.append(Particle(
                self.puff, x, y + random.uniform(-4, 6),
                math.cos(angle) * speed, math.sin(angle) * speed * 0.7 + 30,
                random.uniform(10, 16), random.uniform(26, 38), random.uniform(0.9, 1.5),
                random.choice(SMOKE_COLORS),
                gravity=30, drag=3.0, alpha=0.95, fade_share=0.55,
            ))
        # A thick column in the middle that rises after the burst.
        for _ in range(8):
            self.particles.append(Particle(
                self.puff, x + random.uniform(-10, 10), y + random.uniform(0, 10),
                random.uniform(-12, 12), random.uniform(30, 70),
                random.uniform(14, 20), random.uniform(30, 44), random.uniform(1.2, 1.8),
                random.choice(SMOKE_COLORS),
                gravity=10, drag=1.0, alpha=0.9, fade_share=0.6,
            ))
        # Sooty specks flung out and falling.
        for _ in range(10):
            angle = math.radians(random.uniform(10, 170))
            speed = random.uniform(90, 160)
            self.particles.append(Particle(
                self.sparkle, x, y,
                math.cos(angle) * speed, math.sin(angle) * speed,
                random.uniform(5, 8), 3, random.uniform(0.6, 1.0),
                SMOKE_COLORS[0], gravity=-260, drag=1.0, fade_share=0.4,
            ))
