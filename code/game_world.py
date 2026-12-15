"""Game state and rendering for the workshop scene."""

import math

import pico2d

import debug_view
import sounds
from camera import Camera
from character import Character
from customer import PATIENCE, Customer
from decoration import ART_PIXEL
from effects import Effects
from carried_items import ICON_PIXEL, EmptyBottle, Potion, draw_icon
from interactable import (
    Carried,
    DeliveryBell,
    Disposal,
    IngredientInput,
    IngredientSource,
    Interactable,
)
from map import PLAYER_START, RIBBON_ROUND, WorkshopMap
from recipes import FAILED_POTION, liquid_shades
from rect import Rect


BACKGROUND_COLOR = (27, 33, 30)
# Largest distance from the player's center to the edge of an object at
# which the object can be used.
INTERACTION_REACH = 20
INGREDIENT_SPACING = 2
HELD_ITEM_GAP = 4
CAULDRON_CONTENTS_GAP = 2
MAX_LIVES = 3
# E, Enter, or the keypad Enter uses the object in focus.
INTERACT_KEYS = (pico2d.SDLK_e, pico2d.SDLK_RETURN, pico2d.SDLK_KP_ENTER)
CUSTOMERS_PER_ROUND = 10
# Seconds between losing the last life and the game over screen, so the
# player sees the last customer storm out.
GAME_OVER_DELAY = 1.5
# Seconds each customer waits, by round (rounds not listed use the default).
ROUND_PATIENCE = {3: 25.0}


def _distance_to_rect(x: float, y: float, rect: Rect) -> float:
    """Distance from a point to the nearest point of rect (0 if inside)."""
    dx = max(rect.left - x, 0, x - rect.right)
    dy = max(rect.bottom - y, 0, y - rect.top)
    return math.hypot(dx, dy)


class GameWorld:
    """Owns the map and characters and coordinates their updates."""

    def __init__(self, canvas_width: int, canvas_height: int, round_number: int = 1) -> None:
        self.canvas_width = canvas_width
        self.canvas_height = canvas_height
        self.workshop_map = WorkshopMap(round_number)
        self.patience = ROUND_PATIENCE.get(round_number, PATIENCE)
        self.wants_ribbon = round_number >= RIBBON_ROUND
        # Set when the player uses the ribbons; the scene opens the color
        # picker and clears it.
        self.wants_ribbon_picker = False
        self.camera = Camera(
            self.workshop_map.view_rect,
            canvas_width,
            canvas_height,
            ART_PIXEL,
        )
        self.character = Character(self.workshop_map.rect)
        self.character.rect.left, self.character.rect.bottom = PLAYER_START
        # The customer at the counter or walking to it; None once the round's
        # customers have all come.
        self.customer: Customer | None = self._new_customer()
        self.workshop_map.bell.customer = self.customer
        # Customers still to be served this round, counting the one in line.
        # Each one counts down when they leave, happy or not.
        self.customers_left = CUSTOMERS_PER_ROUND
        # Customers who left with a heart this round.
        self.delighted_count = 0
        # Customers who got their order and are walking out.
        self.leaving_customers: list[Customer] = []
        # A life is lost each time a customer leaves angry.
        self.lives = MAX_LIVES
        self._game_over_timer = GAME_OVER_DELAY
        self.held_item: Carried | None = None
        self.effects = Effects()
        self.focused: Interactable | None = None

    def handle_event(self, event: pico2d.Event) -> None:
        self.character.handle_event(event)
        if event.type == pico2d.SDL_KEYDOWN and event.key in INTERACT_KEYS:
            self._interact()

    def _interact(self) -> None:
        """Use the focused object, e.g. take, put back, or burn an ingredient."""
        if self.focused is None:
            return
        if self.focused is self.workshop_map.ribbon_station:
            self.wants_ribbon_picker = True
            return
        cauldron = self.workshop_map.cauldron
        brewing_before = cauldron.potion
        held_before = self.held_item
        self.held_item = self.focused.use(self.held_item)
        self._play_use_sound(self.focused, held_before)
        if brewing_before is None and cauldron.potion is not None:
            self._show_brew_effect(cauldron.potion)

    def _play_use_sound(self, used: Interactable, held_before: Carried | None) -> None:
        """Play the sound for using an object (brewing has its own sound)."""
        if isinstance(used, DeliveryBell):
            sounds.play("bell")  # The customer's reaction plays on top.
        elif isinstance(used, Disposal):
            sounds.play("trash")
        elif isinstance(used, IngredientInput):
            sounds.play("fill" if isinstance(held_before, EmptyBottle) else "plop")
        elif held_before is None:
            sounds.play("pickup")
        else:
            sounds.play("put_back")

    def _show_brew_effect(self, potion: int) -> None:
        """Sparkle when a potion comes out right; black smoke when it fails."""
        cauldron = self.workshop_map.cauldron
        x, y = cauldron.mouth
        if potion == FAILED_POTION:
            self.effects.brew_failure(x, y)
            cauldron.shake()
            sounds.play("brew_fail")
        else:
            self.effects.brew_success(x, y, liquid_shades(potion))
            sounds.play("brew_success")

    def tie_ribbon(self, color: str) -> None:
        """Tie a ribbon of the chosen color around the held potion."""
        if isinstance(self.held_item, Potion):
            self.held_item.ribbon = color
            sounds.play("ribbon")

    def _new_customer(self, previous_order: int | None = None) -> Customer:
        return Customer(
            self.workshop_map.rect,
            previous_order=previous_order,
            patience=self.patience,
            wants_ribbon=self.wants_ribbon,
        )

    def _find_focus(self) -> Interactable | None:
        """Return the object the player would use with E, if any.

        Of the objects within reach, only the one whose center is nearest is
        considered, so neighbors packed closely together never both light up.
        It is returned only if it can be used with what the player holds.
        """
        player = self.character.rect
        nearest = None
        nearest_distance = math.inf
        for item in self.workshop_map.interactables:
            if _distance_to_rect(player.centerx, player.centery, item.rect) > (
                INTERACTION_REACH + item.reach_bonus
            ):
                continue
            distance = math.hypot(
                item.rect.centerx - player.centerx,
                item.rect.centery - player.centery,
            )
            if distance < nearest_distance:
                nearest, nearest_distance = item, distance
        if nearest is None or not nearest.can_use(self.held_item):
            return None
        return nearest

    def update(self, delta_time: float) -> None:
        self.workshop_map.update(delta_time)
        self.effects.update(delta_time)
        self.character.update(
            delta_time,
            self.workshop_map.rect,
            self.workshop_map.collision_rects,
            self.workshop_map.footprints,
        )
        for customer in self._customers():
            customer.update(
                delta_time,
                self.workshop_map.rect,
                self.workshop_map.collision_rects,
            )
        if self.customer is not None and self.customer.is_leaving:
            self._next_customer()
        self.leaving_customers = [
            customer for customer in self.leaving_customers if not customer.is_gone
        ]
        self.focused = self._find_focus()
        if self.lives == 0:
            self._game_over_timer -= delta_time

    @property
    def is_game_over(self) -> bool:
        """Whether every life is lost and the last customer has stormed off."""
        return self.lives == 0 and self._game_over_timer <= 0

    @property
    def is_round_clear(self) -> bool:
        """Whether every customer of the round has come and left."""
        return (
            self.lives > 0
            and self.customers_left == 0
            and not self.leaving_customers
        )

    def _customers(self) -> list[Customer]:
        """Everyone in the shop: the one in line and those walking out."""
        line = [] if self.customer is None else [self.customer]
        return line + self.leaving_customers

    def _next_customer(self) -> None:
        """Send the served customer out and let a new one in from the right."""
        served = self.customer
        if not served.is_satisfied:
            self.lives = max(self.lives - 1, 0)
        if served.is_delighted:
            self.delighted_count += 1
        self.customers_left -= 1
        self.leaving_customers.append(served)
        self.customer = None
        if self.customers_left > 0:
            self.customer = self._new_customer(previous_order=served.order)
        self.workshop_map.bell.customer = self.customer

    def draw(self) -> None:
        pico2d.clear_canvas()
        pico2d.draw_rectangle(
            0,
            0,
            self.canvas_width - 1,
            self.canvas_height - 1,
            *BACKGROUND_COLOR,
            filled=True,
        )
        self.workshop_map.draw(self.camera, [self.character], self.focused)
        self.effects.draw(self.camera)
        self.workshop_map.draw_foreground(self.camera, self.focused)
        for customer in reversed(self._customers()):
            customer.draw(self.camera)
        self.workshop_map.draw_border(self.camera)
        self._draw_cauldron_contents()
        if self.held_item is not None:
            self.held_item.draw_above(
                self.camera,
                self.character.rect.centerx,
                self.character.head_top + HELD_ITEM_GAP,
            )

    def draw_debug(self) -> None:
        """Show every collision box and interaction area (debug mode)."""
        camera = self.camera
        workshop = self.workshop_map
        debug_view.draw_box(camera, workshop.rect, debug_view.BOUNDS[1], filled=False)
        for item in workshop.interactables:
            # The player can use the object while their center is within
            # this distance of its box.
            reach = INTERACTION_REACH + item.reach_bonus
            debug_view.draw_box(camera, debug_view.grow(item.rect, reach),
                                debug_view.REACH[1], filled=False, line_alpha=130)
            debug_view.draw_box(camera, item.rect, debug_view.INTERACT[1],
                                filled=item is self.focused)
        for wall in workshop.collision_rects:
            debug_view.draw_box(camera, wall, debug_view.WALL[1])
        for footprint in workshop.footprints:
            debug_view.draw_box(camera, footprint, debug_view.FOOTPRINT[1])
        for customer in self._customers():
            debug_view.draw_box(camera, customer.rect, debug_view.CUSTOMER[1])
        player = self.character
        debug_view.draw_box(camera, player.rect, debug_view.PLAYER[1])
        debug_view.draw_box(camera, player.feet, debug_view.FEET[1])
        # The player's center, from which reach is measured.
        center = Rect(player.rect.centerx - 1.5, player.rect.centery - 1.5, 3, 3)
        debug_view.draw_box(camera, center, debug_view.PLAYER[1])

    def _draw_cauldron_contents(self) -> None:
        """Show the icons of what has been put in the cauldron above it.

        Once both ingredients are in, the liquid's color shows the potion, so
        the icons are hidden.
        """
        if self.workshop_map.cauldron_input.is_full:
            return
        cauldron_rect = self.workshop_map.cauldron.rect
        self._draw_ingredient_row(
            self.workshop_map.cauldron_input.contents,
            cauldron_rect.centerx,
            cauldron_rect.top + CAULDRON_CONTENTS_GAP,
        )

    def _draw_ingredient_row(
        self,
        ingredients: list[IngredientSource],
        centerx: float,
        bottom: float,
    ) -> None:
        """Draw ingredient icons in a row centered on centerx."""
        widths = [ingredient.icon.w * ICON_PIXEL for ingredient in ingredients]
        row_width = sum(widths) + INGREDIENT_SPACING * (len(ingredients) - 1)
        left = centerx - row_width / 2
        for ingredient, width in zip(ingredients, widths):
            draw_icon(self.camera, ingredient.icon, left + width / 2, bottom)
            left += width + INGREDIENT_SPACING
