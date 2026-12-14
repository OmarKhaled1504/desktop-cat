"""Plays the cat's life at high speed and checks what a person watching the screen would see.

Run with: python -m unittest discover tests
"""
import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cat import HALF_WIDTH, Cat, Pose, Screen

TICK = 1 / 60
SCREEN = Screen(0, 0, 1920, 1040)
STILL = 1700, 100
FRAMES_PER_ROW = [6, 8, 8, 6, 6, 8, 8, 8]


def asleep(cat):
    return cat.pose == Pose.LIE and cat.frame >= 2


def run_until(cat, seconds, done, cursor=lambda t: STILL):
    for i in range(int(seconds / TICK)):
        cat.update(TICK, SCREEN, cursor(i * TICK))
        if done():
            return True
    return False


class CatTest(unittest.TestCase):
    def test_does_everything_stays_on_screen_and_never_teleports(self):
        for seed in range(10):
            cat = Cat(random.Random(seed))
            cat.update(TICK, SCREEN, STILL)
            before, seen = (cat.x, cat.y), set()

            def check():
                nonlocal before
                seen.add(cat.pose)
                self.assertLess(cat.frame, FRAMES_PER_ROW[cat.pose])
                self.assertTrue(HALF_WIDTH <= cat.x <= SCREEN.right - HALF_WIDTH, cat.x)
                self.assertTrue(0 <= cat.y <= SCREEN.bottom, cat.y)
                self.assertLess(math.dist(before, (cat.x, cat.y)), 25, f"seed {seed}")
                if asleep(cat):
                    self.assertEqual(cat.y, SCREEN.bottom)
                before = cat.x, cat.y

            run_until(cat, 30 * 60, check,
                      lambda t: (960 + 800 * math.sin(t / 7), 500 + 400 * math.cos(t / 5)))
            self.assertEqual(seen, set(Pose), f"seed {seed}")

    def test_starts_with_any_activity(self):
        for seed in range(200):
            Cat(random.Random(seed)).update(TICK, SCREEN, STILL)

    def test_chases_a_wiggling_cursor_and_stops_beside_it(self):
        for seed in range(10):
            cat = Cat(random.Random(seed))
            caught = run_until(
                cat, 20 * 60,
                lambda: cat.pose == Pose.PLAY and abs(cat.y - 335) < 5 and 80 < abs(cat.x - 400) < 110,
                lambda t: (400 + 5 * math.sin(t * 20), 300))
            self.assertTrue(caught, f"seed {seed}")

    def test_leaves_a_still_cursor_alone(self):
        cat = Cat(random.Random(1))
        self.assertFalse(run_until(
            cat, 60 * 60, lambda: cat.pose == Pose.PLAY and math.dist((cat.x, cat.y), STILL) < 120))

    def test_sleeps_when_told_until_clicked_then_stretches(self):
        cat = Cat(random.Random(2))
        run_until(cat, 5, lambda: False)
        cat.sleep()
        self.assertTrue(run_until(cat, 60, lambda: asleep(cat)))
        self.assertFalse(run_until(cat, 60 * 60, lambda: not asleep(cat)))
        cat.click()
        self.assertTrue(run_until(cat, 5, lambda: cat.pose == Pose.STRETCH))

    def test_reacts_to_a_click_at_once(self):
        for seed in range(20):
            cat = Cat(random.Random(seed))
            self.assertTrue(run_until(cat, 10 * 60, lambda: cat.pose == Pose.WALK))
            cat.click()
            cat.update(TICK, SCREEN, STILL)
            self.assertIn(cat.pose, (Pose.SIT, Pose.PLAY, Pose.JUMP))

    def test_rides_a_sliding_taskbar(self):
        cat = Cat(random.Random(3))
        cat.update(TICK, SCREEN, STILL)
        cat.sleep()
        run_until(cat, 60, lambda: asleep(cat))
        for floor in (1030, 1010, 992, 1010, 1040):
            cat.update(TICK, SCREEN._replace(bottom=floor), STILL)
            self.assertEqual(cat.y, floor)


if __name__ == "__main__":
    unittest.main()
