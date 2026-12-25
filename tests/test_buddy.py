import unittest

from battery_buddy import art
from battery_buddy.__main__ import reminder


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
            for frame in (0, 3, 39):
                picture = art.draw(percent, False, frame, "Hi", 120)
                self.assertEqual(picture.size, (120, 167))
                self.assertEqual(picture.getpixel((0, 166))[3], 0)


if __name__ == "__main__":
    unittest.main()
