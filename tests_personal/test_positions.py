import os
import random
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "bin"))

from Code.Personal.aleatorio import positions  # noqa: E402

TRAININGS = os.path.join(ROOT, "Resources", "Trainings")


class PositionsTest(unittest.TestCase):
    def test_builds_session_from_existing_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            target = os.path.join(folder, "Aleatorio.fns")
            self.assertEqual(positions.build(TRAININGS, target, rnd=random.Random(1)), positions.SIZE)
            with open(target, encoding="utf-8") as f:
                for line in f.read().split("\n"):
                    self.assertEqual(line.split("|")[1], "")

    def test_mate_check(self):
        self.assertTrue(positions.is_reliable("6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1||Ra8#"))
        self.assertFalse(positions.is_reliable("6k1/5pp1/8/8/8/8/8/R5K1 w - - 0 1||1. Ra2 h6 2. Ra8#"))


if __name__ == "__main__":
    unittest.main()
