"""Zero-dependency local Web Arena & JSON REST API for DC-PLAY Game Theory Lab."""

from __future__ import annotations

import json
import random
import secrets
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .engine import GameConfig, GameEngine, GameMode, Move
from .strategies import STRATEGIES, BaseAgent
from .tournament import run_evolution, run_tournament

STATIC_DIR = Path(__file__).resolve().parent / "static"


class _MatchSession:
    """In-memory live PvAI session holding engine and stateful AI agent."""

    def __init__(self, ai_id: str, noise: float = 0.0, seed: int | None = None) -> None:
        self.id = secrets.token_hex(12)
        self.ai_id = ai_id if ai_id in STRATEGIES else "bayesian_meta"
        self.noise = max(0.0, min(0.5, noise))
        rng = random.Random(seed)
        self.agent: BaseAgent = STRATEGIES[self.ai_id].create(random.Random(rng.randint(0, 10**9)))
        self.engine = GameEngine(
            GameConfig(games=1, rounds_per_game=1000, mode=GameMode.PVAI, noise=self.noise),
            rng=rng,
        )
        self.round_counter = 0

    def step(self, player_move: Move) -> dict[str, Any]:
        self.round_counter += 1
        ai_move = self.engine.choose_ai_move(self.agent, for_player=2)
        res = self.engine.play_round(1, self.round_counter, player_move, ai_move, agent2=self.agent)
        s = self.engine.summary
        return {
            "session_id": self.id,
            "round": {
                "round_number": res.round_number,
                "player_move": res.player1_move.value,
                "ai_move": res.player2_move.value,
                "player_intended": res.player1_intended.value if res.player1_intended else res.player1_move.value,
                "ai_intended": res.player2_intended.value if res.player2_intended else res.player2_move.value,
                "noise_triggered": res.noise_triggered,
                "player_score": res.player1_score,
                "ai_score": res.player2_score,
                "winner": res.winner,
            },
            "totals": {
                "player_total": s.player1_total,
                "ai_total": s.player2_total,
                "player_wins": s.player1_wins,
                "ai_wins": s.player2_wins,
                "draws": s.draws,
                "player_coop_pct": round(s.player1_coop_rate * 100, 1),
                "ai_coop_pct": round(s.player2_coop_rate * 100, 1),
                "noise_events": s.noise_events,
            },
            "ai_brain": self.agent.inspect_state(),
        }


class ArenaState:
    """Thread-safe container for active interactive sessions."""

    def __init__(self) -> None:
        self.sessions: dict[str, _MatchSession] = {}

    def create_session(self, ai_id: str, noise: float = 0.0, seed: int | None = None) -> _MatchSession:
        # Keep memory bounded
        if len(self.sessions) > 64:
            oldest = next(iter(self.sessions))
            self.sessions.pop(oldest, None)
        sess = _MatchSession(ai_id=ai_id, noise=noise, seed=seed)
        self.sessions[sess.id] = sess
        return sess

    def get_session(self, session_id: str) -> _MatchSession | None:
        return self.sessions.get(session_id)


def create_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer serving the DC-PLAY Web Lab."""
    state = ArenaState()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0:
                return {}
            body = self.rfile.read(min(length, 1024 * 64))
            return json.loads(body.decode("utf-8"))

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path in {"/", "/index.html"}:
                html_path = STATIC_DIR / "index.html"
                raw = html_path.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return

            if path == "/api/strategies":
                payload = [
                    {
                        "id": s.id,
                        "name": s.name,
                        "category": s.category,
                        "description": s.description,
                        "description_fa": s.description_fa,
                    }
                    for s in STRATEGIES.values()
                ]
                self._send_json({"strategies": payload})
                return

            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            try:
                data = self._read_json()
            except (ValueError, UnicodeDecodeError):
                self._send_json({"error": "Invalid JSON body"}, status=HTTPStatus.BAD_REQUEST)
                return

            if path == "/api/session":
                ai_id = str(data.get("ai_id", "bayesian_meta"))
                noise = float(data.get("noise", 0.0))
                seed = data.get("seed")
                sess = state.create_session(ai_id=ai_id, noise=noise, seed=int(seed) if seed is not None else None)
                self._send_json(
                    {
                        "session_id": sess.id,
                        "ai_id": sess.ai_id,
                        "noise": sess.noise,
                        "ai_brain": sess.agent.inspect_state(),
                    }
                )
                return

            if path == "/api/play":
                sid = str(data.get("session_id", ""))
                sess = state.get_session(sid)
                if sess is None:
                    self._send_json({"error": "Unknown session"}, status=HTTPStatus.NOT_FOUND)
                    return
                try:
                    move = Move.parse(str(data.get("move", "")))
                except ValueError as err:
                    self._send_json({"error": str(err)}, status=HTTPStatus.BAD_REQUEST)
                    return
                self._send_json(sess.step(move))
                return

            if path == "/api/tournament":
                rounds = max(5, min(200, int(data.get("rounds", 30))))
                noise = max(0.0, min(0.5, float(data.get("noise", 0.0))))
                seed = int(data.get("seed", 42))
                res = run_tournament(rounds_per_match=rounds, noise=noise, seed=seed)
                self._send_json(
                    {
                        "rounds_per_match": res.rounds_per_match,
                        "noise": res.noise,
                        "entries": [
                            {
                                "rank": e.rank,
                                "id": e.strategy_id,
                                "name": e.name,
                                "category": e.category,
                                "total_score": e.total_score,
                                "avg_per_round": e.avg_per_round,
                                "cooperation_rate": e.cooperation_rate,
                                "wins": e.wins,
                                "draws": e.draws,
                                "losses": e.losses,
                            }
                            for e in res.entries
                        ],
                        "matrix": res.matrix,
                    }
                )
                return

            if path == "/api/evolve":
                generations = max(5, min(80, int(data.get("generations", 25))))
                rounds = max(10, min(100, int(data.get("rounds", 25))))
                noise = max(0.0, min(0.5, float(data.get("noise", 0.0))))
                seed = int(data.get("seed", 42))
                res = run_evolution(generations=generations, rounds_per_match=rounds, noise=noise, seed=seed)
                self._send_json(
                    {
                        "generations": res.generations,
                        "rounds_per_match": res.rounds_per_match,
                        "noise": res.noise,
                        "strategy_ids": res.strategy_ids,
                        "strategy_names": res.strategy_names,
                        "history": res.history,
                        "final_ranking": [{"id": sid, "share": sh} for sid, sh in res.final_ranking],
                    }
                )
                return

            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

    return ThreadingHTTPServer((host, port), Handler)


def serve_web(host: str = "127.0.0.1", port: int = 8765) -> None:
    """Start the interactive DC-PLAY Web Game Theory Lab server."""
    server = create_server(host=host, port=port)
    print(f"DC-PLAY Game Theory Lab running at http://{host}:{port}  (Press Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down DC-PLAY Web Lab.")
    finally:
        server.server_close()
