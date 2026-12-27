import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bin"))

from Code.Personal.explorer import marks  # noqa: E402


class CoverageTest(unittest.TestCase):
    LINES = ["aabbccdd", "aabbccee", "aaff"]

    def test_rival_move_needs_my_reply(self):
        self.assertEqual(marks.prepared_lines(self.LINES, "aaff", mine=False), 0)
        self.assertEqual(marks.prepared_lines(self.LINES, "aaff", mine=True), 1)
        self.assertEqual(marks.prepared_lines(self.LINES, "aabb", mine=False), 2)

    def test_danger(self):
        self.assertTrue(marks.is_danger(0, False, 0.2))
        self.assertFalse(marks.is_danger(0, True, 0.2))
        self.assertFalse(marks.is_danger(0, False, 0.02))
        self.assertFalse(marks.is_danger(1, False, 0.2))


if __name__ == "__main__":
    unittest.main()
