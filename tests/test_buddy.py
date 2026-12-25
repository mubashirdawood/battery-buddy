import unittest

from battery_buddy import art
from battery_buddy.__main__ import reminder, walk


class BuddyTests(unittest.TestCase):
    def test_mood_edges(self):
        for percent, name in [(100, "joy"), (81, "joy"), (80, "happy"), (51, "happy"), (50, "calm"), (31, "calm"),
                              (30, "worried"), (16, "worried"), (15, "sleepy"), (0, "sleepy")]:
            self.assertEqual(art.mood_for(percent, False)[0], name, percent)
        self.assertEqual(art.mood_for(5, True)[0], "charging")

    def test_reminders(self):
        self.assertEqual(reminder(20, False), "Charge me!")
        self.assertEqual(reminder(21, False), "")
        self.assertEqual(reminder(80, True), "You can unplug me")
        self.assertEqual(reminder(None, False), "")

    def test_every_frame_draws_with_clear_corners(self):
        for percent in (None, 0, 8, 23, 42, 66, 92, 100):
            for frame in (0, 3, 44):
                for walking, facing in ((False, 1), (True, 1), (True, -1)):
                    picture = art.draw(percent, False, frame, 68, walking, facing)
                    self.assertEqual(picture.size, (68, 87))
                    self.assertEqual(picture.getpixel((0, 86))[3], 0)

    def test_walking_turns_round_at_the_edges(self):
        self.assertEqual(walk(50, 1, 5, 0, 100), (55, 1))
        self.assertEqual(walk(98, 1, 5, 0, 100), (100, -1))
        self.assertEqual(walk(2, -1, 5, 0, 100), (0, 1))


if __name__ == "__main__":
    unittest.main()
