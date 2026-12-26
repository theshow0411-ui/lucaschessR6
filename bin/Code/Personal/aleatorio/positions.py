"""Aleatorio para Posiciones de entrenamiento.

Junta posiciones que ya trae Lucas Chess en un archivo .fns y abre con él la ventana
normal del modo (tutor, ayudas, avance). No inventa posiciones.
"""
import os
import random

import chess

SIZE = 30
# Colecciones donde una línea puede terminar en un mate que la defensa podía evitar
CHECK_MATES = ("Tactics by UNED chess school", "Checkmates and Puzzles by Bill Harvey")


def _forced_mate(board, moves):
    for move in list(board.legal_moves):
        board.push(move)
        if board.is_checkmate():
            forced = True
        elif moves == 1 or board.is_stalemate():
            forced = False
        else:
            forced = True
            for reply in list(board.legal_moves):
                board.push(reply)
                forced = _forced_mate(board, moves - 1)
                board.pop()
                if not forced:
                    break
        board.pop()
        if forced:
            return True
    return False


def is_reliable(line):
    """False si la solución acaba en un mate que no está forzado (o no se puede comprobar)."""
    fen, _label, solution = line.split("|")[:3]
    if "#" not in solution:
        return True
    try:
        board = chess.Board(fen)
        moves = [token.split(".")[-1] for token in solution.split()]
        moves = [token.rstrip("!?") for token in moves if token and not token.isdigit()]
        own_moves = (len(moves) + 1) // 2
        return own_moves <= 2 and _forced_mate(board, own_moves)
    except ValueError:
        return False


def _files(folder):
    found = []
    for root, _dirs, names in os.walk(folder):
        found.extend(os.path.join(root, name) for name in names if name.lower().endswith(".fns"))
    return sorted(found)


def _solved_lines(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = [line.strip() for line in f]
    return [line for line in lines if line.count("|") >= 2 and line.split("|")[2].strip()]


def themes(folder):
    """Un grupo por subcarpeta (o por archivo suelto), para que ningún tema grande domine."""
    groups = []
    for entry in sorted(os.scandir(folder), key=lambda e: e.name):
        if entry.is_dir():
            groups.append(_files(entry.path))
        elif entry.name.lower().endswith(".fns"):
            groups.append([entry.path])
    return [group for group in groups if group]


def has_enough(folder, minimum=20):
    """Solo ofrece Aleatorio donde hay suficientes posiciones con solución."""
    found = 0
    for path in _files(folder):
        found += len(_solved_lines(path))
        if found >= minimum:
            return True
    return False


def build(folder, target, size=SIZE, rnd=random):
    """Escribe el archivo de la sesión. Devuelve cuántas posiciones tiene."""
    groups = themes(folder)
    cache = {}
    chosen = {}
    for _attempt in range(size * 20):
        if len(chosen) == size or not groups:
            break
        path = rnd.choice(rnd.choice(groups))
        if path not in cache:
            cache[path] = _solved_lines(path)
        if not cache[path]:
            continue
        line = rnd.choice(cache[path])
        if line in chosen:
            continue
        risky = any(name in path for name in CHECK_MATES)
        if risky and not is_reliable(line):
            continue
        parts = line.split("|")
        parts[1] = ""  # la etiqueta delata el tema
        chosen[line] = "|".join(parts)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        f.write("\n".join(chosen.values()))
    return len(chosen)
