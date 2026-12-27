"""Datos de la pestaña Explorador: filas, estrella de maestros y rombo del motor."""
import chess

MASTER_SHARE = 0.15  # estrella: la juegan al menos el 15 % de los maestros
MASTER_MIN = 5
ENGINE_MARGIN = 25  # rombo: a 25 centipeones o menos de la mejor


def games(move):
    return move["white"] + move["draws"] + move["black"]


def rows(fen, moves, masters):
    board = chess.Board(fen)
    total = sum(games(m) for m in moves) or 1
    master_total = sum(games(m) for m in masters) or 1
    stars = set()
    for data in masters:
        if games(data) >= MASTER_MIN and games(data) >= MASTER_SHARE * master_total:
            stars.add(board.parse_san(data["san"]).uci())
    result = []
    for data in moves:
        count = games(data)
        if not count:
            continue
        uci = board.parse_san(data["san"]).uci()
        result.append(
            {
                "san": data["san"],
                "uci": uci,
                "games": count,
                "share": count / total,
                "white": data["white"] / count,
                "draws": data["draws"] / count,
                "black": data["black"] / count,
                "star": uci in stars,
            }
        )
    return result


def engine_choices(scores):
    """scores: {uci: centipeones para quien mueve}. Devuelve las jugadas con rombo."""
    if not scores:
        return set()
    best = max(scores.values())
    return {uci for uci, score in scores.items() if best - score <= ENGINE_MARGIN}


DANGER_SHARE = 0.10  # respuesta rival frecuente: desde el 10 % de las partidas


def prepared_lines(lines_xpv, move_xpv, mine):
    """Cuántas líneas tienes preparadas por una jugada.

    Si la jugada es tuya, basta con que esté. Si es del rival, la línea debe seguir
    con tu respuesta. lines_xpv y move_xpv usan el formato compacto de Lucas Chess.
    """
    return sum(1 for line in lines_xpv if line.startswith(move_xpv) and (mine or len(line) > len(move_xpv)))


def is_danger(count, mine, share):
    return not mine and count == 0 and share >= DANGER_SHARE
