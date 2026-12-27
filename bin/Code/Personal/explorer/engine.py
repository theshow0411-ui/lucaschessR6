"""Evaluación UCI local, independiente de los motores que usa la ventana."""
import os
import subprocess

import chess
import chess.engine


class Evaluator:
    def __init__(self, path_exe, i_am_white, seconds=0.3):
        options = {}
        if os.name == "nt":
            options["creationflags"] = subprocess.CREATE_NO_WINDOW
        self.engine = chess.engine.SimpleEngine.popen_uci(path_exe, cwd=os.path.dirname(path_exe), **options)
        self.color = chess.WHITE if i_am_white else chess.BLACK
        self.limit = chess.engine.Limit(time=seconds)
        self.cache = {}

    def __call__(self, board):
        key = board.epd()
        if key not in self.cache:
            info = self.engine.analyse(board, self.limit)
            self.cache[key] = info["score"].pov(self.color).score(mate_score=10000)
        return self.cache[key]

    def close(self):
        self.engine.quit()
