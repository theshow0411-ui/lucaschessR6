import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "bin"))

import chess  # noqa: E402

from Code.Personal.explorer import builder, client  # noqa: E402


def move(san, games):
    return {"san": san, "white": games, "draws": 0, "black": 0}


class FakeClient:
    def moves(self, fen):
        board = chess.Board(fen)
        legal = [board.san(m) for m in list(board.legal_moves)]
        return [move(legal[0], 800), move(legal[1], 150), move(legal[2], 50)]


class ExplorerTest(unittest.TestCase):
    def test_one_own_move_and_frequent_replies(self):
        lines = builder.build(FakeClient(), [], True, 2, 10, 50)
        self.assertEqual(len({line.split()[0] for line in lines}), 1)
        self.assertEqual(len({line.split()[1] for line in lines}), 2)
        for line in lines:
            self.assertEqual(len(line.split()) % 2, 1)

    def test_cache_and_rate_limit(self):
        calls = []

        def fake_fetch(url, token):
            calls.append(url)
            if len(calls) == 1:
                raise urllib.error.HTTPError(url, 429, "slow", {}, io.BytesIO())
            return json.dumps({"moves": [move("e4", 100)]})

        original = client.fetch, client.WAIT_429, client.PAUSE
        client.fetch, client.WAIT_429, client.PAUSE = fake_fetch, 0, 0
        try:
            with tempfile.TemporaryDirectory() as folder:
                lichess = client.Client(os.path.join(folder, "c.sqlite"), "t", "1600", "blitz")
                self.assertEqual(lichess.moves(chess.STARTING_FEN)[0]["san"], "e4")
                lichess.moves(chess.STARTING_FEN)
                lichess.close()
        finally:
            client.fetch, client.WAIT_429, client.PAUSE = original
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
