"""Construye un repertorio: una jugada propia y las respuestas frecuentes del rival."""
import heapq
import itertools

import chess

MIN_GAMES = 20
OWN_CANDIDATES = 3


def _games(move):
    return move["white"] + move["draws"] + move["black"]


def build(client, base_uci, i_am_white, max_move, min_percent, max_positions, evaluate=None, progress=lambda *a: None):
    """base_uci: jugadas ya puestas desde el inicio. evaluate(board) -> centipeones para mí.

    Devuelve las líneas (cadenas UCI), primero las más probables y peligrosas.
    """
    board = chess.Board()
    for uci in base_uci:
        board.push_uci(uci)
    order = itertools.count()
    queue = [(-1.0, next(order), 1.0, board)]
    leaves = []
    seen = set()
    positions = 0
    while queue:
        _priority, _n, probability, board = heapq.heappop(queue)
        key = board.epd()
        if board.fullmove_number > max_move or positions >= max_positions or board.is_game_over() or key in seen:
            leaves.append((probability, board))
            continue
        seen.add(key)
        positions += 1
        progress(positions, max_positions)
        moves = client.moves(board.fen())
        total = sum(_games(m) for m in moves)
        usable = [m for m in moves if _games(m) >= MIN_GAMES]
        if not usable:
            leaves.append((probability, board))
            continue
        mine = board.turn == (chess.WHITE if i_am_white else chess.BLACK)
        if mine:
            options = []
            for data in usable[:OWN_CANDIDATES]:
                child = board.copy()
                child.push(child.parse_san(data["san"]))
                options.append((evaluate(child) if evaluate else 0, _games(data), child))
            child = max(options, key=lambda option: option[:2])[2]
            heapq.heappush(queue, (-probability, next(order), probability, child))
            continue
        frequent = [m for m in usable if _games(m) * 100 >= total * min_percent]
        if not frequent:
            leaves.append((probability, board))
        for data in frequent:
            child = board.copy()
            child.push(child.parse_san(data["san"]))
            share = probability * _games(data) / total
            danger = max(0, -evaluate(child)) / 100 if evaluate else 0
            heapq.heappush(queue, (-share * (1 + danger), next(order), share, child))

    lines = []
    for _probability, board in leaves:  # ya salen en orden de prioridad
        stack = list(board.move_stack)
        ends_with_rival = stack and (len(stack) % 2 == 1) != i_am_white
        if ends_with_rival and len(stack) > len(base_uci):
            stack = stack[:-1]
        line = " ".join(move.uci() for move in stack)
        if len(stack) > len(base_uci) and line not in lines:
            lines.append(line)
    return lines
