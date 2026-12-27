"""Lichess Opening Explorer con caché SQLite. Sin ventanas."""
import json
import sqlite3
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

URL = "https://explorer.lichess.org/lichess"
URL_MASTERS = "https://explorer.lichess.org/masters"
MAX_AGE = 90 * 24 * 3600  # segundos que vale una respuesta guardada
PAUSE = 1.0  # entre peticiones reales
WAIT_429 = 60


class ExplorerError(Exception):
    pass


class Cancelled(Exception):
    pass


def fetch(url, token):
    """Una petición real. Conexión verificada: el programa original desactiva la verificación."""
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "User-Agent": "LucasChess-fork"})
    with urllib.request.urlopen(request, timeout=20, context=ssl.create_default_context()) as response:
        return response.read().decode("utf-8")


class Client:
    def __init__(self, cache_path, token, ratings, speeds, cancelled=lambda: False, notify=lambda text: None):
        self.token = token
        self.ratings = ratings
        self.speeds = speeds
        self.cancelled = cancelled
        self.notify = notify
        self.db = sqlite3.connect(cache_path)
        self.db.execute("CREATE TABLE IF NOT EXISTS explorer (key TEXT PRIMARY KEY, saved REAL, data TEXT)")
        self.last_request = 0.0
        self.requests = 0

    def close(self):
        self.db.close()

    def _sleep(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if self.cancelled():
                raise Cancelled
            time.sleep(0.2)

    def moves(self, fen, masters=False):
        """Lista de jugadas de Lichess para la posición: san, white, draws, black."""
        position = " ".join(fen.split()[:4])
        key = f"{position}|masters" if masters else f"{position}|{self.ratings}|{self.speeds}"
        row = self.db.execute("SELECT saved, data FROM explorer WHERE key=?", (key,)).fetchone()
        if row and time.time() - row[0] < MAX_AGE:
            return json.loads(row[1])
        params = {"fen": fen, "moves": 12, "topGames": 0}
        if not masters:
            params.update(ratings=self.ratings, speeds=self.speeds, recentGames=0)
        url = URL_MASTERS if masters else URL
        query = urllib.parse.urlencode(params)
        for _attempt in range(3):
            self._sleep(max(0.0, self.last_request + PAUSE - time.monotonic()))
            self.last_request = time.monotonic()
            try:
                moves = json.loads(fetch(f"{url}?{query}", self.token))["moves"]
            except urllib.error.HTTPError as error:
                if error.code == 429:
                    self.notify("Lichess pide esperar un minuto...")
                    self._sleep(WAIT_429)
                    continue
                if error.code in (401, 403):
                    raise ExplorerError("Lichess no aceptó el token. Crea otro y vuelve a escribirlo.") from error
                raise ExplorerError(f"Lichess respondió con el error {error.code}.") from error
            except (OSError, ValueError, KeyError) as error:
                raise ExplorerError(f"No se pudo conectar con Lichess: {error}") from error
            self.requests += 1
            self.db.execute("INSERT OR REPLACE INTO explorer VALUES (?,?,?)", (key, time.time(), json.dumps(moves)))
            self.db.commit()
            return moves
        raise ExplorerError("Lichess sigue limitando las peticiones. Prueba más tarde.")
