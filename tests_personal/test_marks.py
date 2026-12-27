import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bin"))

import chess  # noqa: E402

from Code.Personal.explorer import marks  # noqa: E402


class MarksTest(unittest.TestCase):
    def test_stars_and_diamonds(self):
        moves = [{"san": "e4", "white": 50, "draws": 30, "black": 20}, {"san": "a3", "white": 1, "draws": 0, "black": 0}]
        rows = marks.rows(chess.STARTING_FEN, moves, moves)
        self.assertEqual([row["star"] for row in rows], [True, False])
        self.assertEqual(marks.engine_choices({"e2e4": 30, "d2d4": 20, "a2a3": -40}), {"e2e4", "d2d4"})


if __name__ == "__main__":
    unittest.main()
