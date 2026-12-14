"""The cat's mind and body.

Call Cat.update() once per tick, then draw what pose, frame, x, y and facing_left say.
Nothing in here knows about windows or pixels, so tests can run hours of cat life in seconds.
"""
import math
import random
from enum import IntEnum
from typing import NamedTuple


class Pose(IntEnum):
    """Animations, in the order of the rows in assets/cat.png."""
    IDLE, WALK, RUN, SIT, LIE, JUMP, PLAY, STRETCH = range(8)


class Screen(NamedTuple):
    """Where the cat may be. The bottom is the top edge of the taskbar, and may move."""
    left: float
    top: float
    right: float
    bottom: float


# Room the cat needs around (x, y) to stay fully visible.
HALF_WIDTH, HEIGHT = 110, 124

WALK_SPEED, RUN_SPEED = 75, 340  # pixels per second
RUNS_ABOVE = 140
ACCELERATION = 420
LONGEST_LEAP = 380


class Cat:
    def __init__(self, rng=None):
        self.random = rng or random.Random()
        self.x, self.y = 0, math.inf  # the ground under the cat; pulled on screen by the first update
        self.facing_left = False
        self.pose, self.frame = Pose.WALK, 0

        self._script = iter(())  # the first update picks an activity, once it knows the screen
        self._posture = "standing"  # or "sitting" or "lying"
        self._airborne = False
        self._dt = 0
        self._screen = None
        self._cursor = None
        self._cursor_speed = 0
        self._since_cursor_moved = math.inf
        self._until_next_chase = 10

    def update(self, seconds, screen, cursor):
        """Live for a moment. cursor is the mouse position as (x, y)."""
        self._dt = seconds
        on_floor = self._screen is None or self.y >= self._screen.bottom - 1
        self._cursor_speed = math.dist(cursor, self._cursor or cursor) / seconds
        self._since_cursor_moved = 0 if self._cursor_speed else self._since_cursor_moved + seconds
        self._until_next_chase -= seconds
        self._screen, self._cursor = screen, cursor
        if not self._airborne:
            self.x, self.y = self._reachable(self.x, screen.bottom if on_floor else self.y)

        while next(self._script, "finished") == "finished":
            self._script = self._next_activity()

    def click(self):
        """The user clicked the cat."""
        if self._airborne:
            return
        if self._posture == "lying":
            self._script = self._wake_up()
        else:
            self._script = self.random.choice([self._enjoy_petting, self._swat, self._startle])()

    def sleep(self):
        """Go to the taskbar and sleep until clicked."""
        self._airborne = False
        self._script = self._nap(math.inf)

    # ---- Activities. Each is a generator that yields once per tick until it is over. ----

    def _next_activity(self):
        activity, = self.random.choices(
            [self._wander, self._sit_awhile, self._chase, self._swat, self._stretch, self._nap],
            [42, 24, 10, 8, 6, 10])
        if activity == self._chase and not self._wants_to_chase():
            activity = self._sit_awhile
        return activity()

    def _wants_to_chase(self):
        left, top, right, bottom = self._screen
        x, y = self._cursor
        return (self._until_next_chase <= 0 and self._since_cursor_moved < 3
                and left <= x < right and top <= y <= bottom)

    def _wander(self):
        left, top, right, bottom = self._screen
        goal = self._between(left, right), bottom if self.random.random() < 0.6 else self._between(top, bottom)
        yield from self._go_to(lambda: goal, RUN_SPEED if self.random.random() < 0.3 else WALK_SPEED)

    def _sit_awhile(self):
        yield from self._sit_down()
        remaining = self._between(5, 14)
        while remaining > 0:
            # Look around, then blink.
            for frame, seconds in [(0, self._between(0.8, 2)), (1, self._between(0.6, 1.5)),
                                   (2, 0.07), (3, 0.12), (2, 0.07), (5, 0.8), (4, 0.6)]:
                remaining -= seconds
                for _ in self._play(Pose.IDLE, seconds, frame):
                    # A cursor whizzing past is irresistible.
                    if (self._cursor_speed > 1500 and math.dist(self._cursor, (self.x, self.y)) < 450
                            and self._wants_to_chase()):
                        yield from self._chase()
                        return
                    yield

    def _chase(self):
        for _ in range(3):
            yield from self._go_to(self._beside_cursor, RUN_SPEED, close_enough=150, give_up_after=6)
            gap = self._distance_to(*self._beside_cursor())
            if gap > 200:
                break
            if gap > 40:
                yield from self._leap(*self._beside_cursor())
            self._face(self._cursor[0])
            yield from self._swat()
            if math.dist(self._cursor, (self.x, self.y)) < 220:
                break
        self._until_next_chase = 25
        yield from self._sit_awhile()

    def _beside_cursor(self):
        """Within paw's reach of the cursor, but not on top of it, where the cat would catch the user's clicks."""
        reach = 95
        x, y = self._cursor
        stay_left = self.x < x
        if x - reach < self._screen.left + HALF_WIDTH:
            stay_left = False
        if x + reach > self._screen.right - HALF_WIDTH:
            stay_left = True
        return x - reach if stay_left else x + reach, y + 35

    def _nap(self, seconds=None):
        remaining = seconds or self._between(40, 120)
        if self._posture != "lying":
            bed = self.x + self._between(-400, 400)
            yield from self._go_to(lambda: (bed, self._screen.bottom), WALK_SPEED)
            yield from self._sit_down()
            yield from self._play(Pose.LIE, 0.9, 0, 1)
            self._posture = "lying"
        while remaining > 0:
            yield from self._play(Pose.LIE, 0.7, 2, 3, 4, 5)
            remaining -= 4 * 0.7
        yield from self._wake_up()

    def _wake_up(self):
        yield from self._play(Pose.LIE, 0.5, 1, 0)
        self._posture = "sitting"
        yield from self._stretch()

    def _enjoy_petting(self):
        yield from self._sit_down()
        yield from self._play(Pose.SIT, 2, 5)
        yield from self._sit_awhile()

    def _startle(self):
        yield from self._stand_up()
        yield from self._leap(self.x + (70 if self.facing_left else -70), self.y, turn=False)
        yield from self._play(Pose.JUMP, 0.4, 7)
        if self.random.random() < 0.5:
            middle = (self._screen.left + self._screen.right) / 2
            refuge = self.x + (600 if self.x < middle else -600), self.y
            yield from self._go_to(lambda: refuge, RUN_SPEED)

    def _swat(self):
        yield from self._stand_up()
        yield from self._play(Pose.PLAY, 0.11, 0, 1, 2, 3, 4, 5, 2, 3, 4, 5, 6, 7)

    def _stretch(self):
        yield from self._stand_up()
        yield from self._play(Pose.STRETCH, 0.14, 0, 1, 2)
        yield from self._play(Pose.STRETCH, 0.55, 3, 4)
        yield from self._play(Pose.STRETCH, 0.14, 5, 6, 7)

    # ---- Movements the activities are made of. ----

    def _sit_down(self):
        if self._posture == "standing":
            yield from self._play(Pose.SIT, 0.11, 0, 1, 2, 3, 4)
        self._posture = "sitting"

    def _stand_up(self):
        if self._posture == "sitting":
            yield from self._play(Pose.SIT, 0.09, 4, 3, 2, 1, 0)
        self._posture = "standing"

    def _go_to(self, goal, top_speed, close_enough=0.5, give_up_after=math.inf):
        """Walk or run to goal(), which may move, and leap where the way is too steep."""
        yield from self._stand_up()
        speed = stride = elapsed = 0
        while elapsed < give_up_after:
            elapsed += self._dt
            x, y = self._reachable(*goal())
            dx, dy = x - self.x, y - self.y
            distance = math.hypot(dx, dy)
            if distance <= close_enough:
                return
            if abs(dy) > 60 and abs(dy) > abs(dx) * 0.6:
                part = min(1, LONGEST_LEAP / distance)
                yield from self._leap(self.x + dx * part, self.y + dy * part)
                speed = 0
                continue

            braking = 20 + math.sqrt(2 * ACCELERATION * distance)
            speed = min(top_speed, speed + ACCELERATION * self._dt, braking)
            step = min(speed * self._dt, distance)
            self._face(x)
            self.x += dx / distance * step
            self.y += dy / distance * step

            # The legs follow the distance covered, so the paws don't slide.
            running = speed > RUNS_ABOVE
            stride += step / (25 if running else 9)
            self.pose, self.frame = Pose.RUN if running else Pose.WALK, int(stride) % 8
            yield

    def _leap(self, to_x, to_y, turn=True):
        to_x, to_y = self._reachable(to_x, to_y)
        if turn:
            self._face(to_x)
        yield from self._play(Pose.JUMP, 0.07, 0, 1)

        from_x, from_y = self.x, self.y
        distance = self._distance_to(to_x, to_y)
        duration, lift = 0.35 + distance / 800, 35 + distance * 0.15
        self._airborne = True
        elapsed = 0
        while elapsed < duration:
            t = elapsed / duration
            self.x = from_x + (to_x - from_x) * t
            self.y = from_y + (to_y - from_y) * t - lift * 4 * t * (1 - t)
            self.pose, self.frame = Pose.JUMP, 2 if t < 0.25 else 3 if t < 0.6 else 4 if t < 0.85 else 5
            yield
            elapsed += self._dt
        self.x, self.y = to_x, to_y
        self._airborne = False
        yield from self._play(Pose.JUMP, 0.07, 6, 7)

    def _play(self, pose, seconds_per_frame, *frames):
        for frame in frames:
            self.pose, self.frame = pose, frame
            elapsed = 0
            while elapsed < seconds_per_frame:
                yield
                elapsed += self._dt

    def _face(self, x):
        # Ignore tiny differences, or the cat flickers when the goal is straight above it.
        if abs(x - self.x) > 3:
            self.facing_left = x < self.x

    def _reachable(self, x, y):
        left, top, right, bottom = self._screen
        return min(max(x, left + HALF_WIDTH), right - HALF_WIDTH), min(max(y, top + HEIGHT), bottom)

    def _distance_to(self, x, y):
        return math.dist(self._reachable(x, y), (self.x, self.y))

    def _between(self, low, high):
        return self.random.uniform(low, high)
