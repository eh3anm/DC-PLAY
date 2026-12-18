"""Comprehensive test suite for DC-PLAY v3.0 AI agents, tournaments, evolution, and Web API."""

from __future__ import annotations

import json
import random
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from dc_game.cli import Ansi, run_match
from dc_game.engine import GameConfig, GameEngine, GameMode, Move, determine_winner, evaluate_round
from dc_game.storage import MatchLogger
from dc_game.strategies import (
    STRATEGIES,
    BayesianMetaAgent,
    MarkovPredictorAgent,
    QLearningAgent,
    defect_after_two_cooperates,
    tit_for_tat,
)
from dc_game.tournament import run_evolution, run_tournament
from dc_game.web import create_server


class TestPayoffMatrix(unittest.TestCase):
    def test_payoffs(self) -> None:
        self.assertEqual(evaluate_round(Move.COOPERATE, Move.COOPERATE), (3, 3))
        self.assertEqual(evaluate_round(Move.DEFECT, Move.DEFECT), (1, 1))
        self.assertEqual(evaluate_round(Move.DEFECT, Move.COOPERATE), (5, 0))
        self.assertEqual(evaluate_round(Move.COOPERATE, Move.DEFECT), (0, 5))
        self.assertEqual(determine_winner(5, 0), "Player 1")
        self.assertEqual(determine_winner(0, 5), "Player 2")
        self.assertEqual(determine_winner(3, 3), "Draw")

    def test_move_parsing(self) -> None:
        self.assertEqual(Move.parse("d"), Move.DEFECT)
        self.assertEqual(Move.parse(" C "), Move.COOPERATE)
        with self.assertRaises(ValueError):
            Move.parse("invalid")


class TestAdaptiveAgents(unittest.TestCase):
    def test_all_ten_strategies_registered(self) -> None:
        self.assertEqual(len(STRATEGIES), 10)
        for sid, strat in STRATEGIES.items():
            agent = strat.create(random.Random(1))
            move = agent.select_move([], [])
            self.assertIn(move, {Move.COOPERATE, Move.DEFECT}, f"Bad opening move for {sid}")

    def test_bayesian_identifies_always_defect(self) -> None:
        agent = BayesianMetaAgent(random.Random(42))
        cfg = GameConfig(games=1, rounds_per_game=8, mode=GameMode.PVAI)
        engine = GameEngine(cfg, rng=random.Random(42))
        for r in range(1, 9):
            ai_m = engine.choose_ai_move(agent, for_player=2)
            engine.play_round(1, r, Move.DEFECT, ai_m, agent2=agent)
        brain = agent.inspect_state()
        self.assertEqual(brain["top_hypothesis"], "always_defect")
        # After identifying relentless defector, Bayesian agent switches to Defect
        self.assertEqual(engine.choose_ai_move(agent, for_player=2), Move.DEFECT)

    def test_q_learning_updates_q_table_and_adapts(self) -> None:
        agent = QLearningAgent(random.Random(7), epsilon=0.05)
        cfg = GameConfig(games=1, rounds_per_game=20, mode=GameMode.PVAI)
        engine = GameEngine(cfg, rng=random.Random(7))
        for r in range(1, 21):
            ai_m = engine.choose_ai_move(agent, for_player=2)
            engine.play_round(1, r, Move.DEFECT, ai_m, agent2=agent)
        state = agent.inspect_state()
        self.assertEqual(state["episodes"], 20)
        self.assertGreater(len(state["q_table"]), 0)

    def test_markov_predictor_learns_transitions(self) -> None:
        agent = MarkovPredictorAgent(random.Random(3))
        cfg = GameConfig(games=1, rounds_per_game=10, mode=GameMode.PVAI)
        engine = GameEngine(cfg, rng=random.Random(3))
        for r in range(1, 11):
            ai_m = engine.choose_ai_move(agent, for_player=2)
            engine.play_round(1, r, Move.COOPERATE, ai_m, agent2=agent)
        state = agent.inspect_state()
        self.assertGreater(state["predicted_opponent_coop_prob"], 0.7)
        self.assertGreater(state["learned_states"], 0)

    def test_legacy_strategies_preserved(self) -> None:
        self.assertEqual(tit_for_tat([]), Move.COOPERATE)
        self.assertEqual(tit_for_tat([Move.DEFECT]), Move.DEFECT)
        self.assertEqual(defect_after_two_cooperates([]), Move.DEFECT)
        self.assertEqual(defect_after_two_cooperates([Move.COOPERATE, Move.COOPERATE]), Move.DEFECT)


class TestTournamentEvolutionAndNoise(unittest.TestCase):
    def test_noisy_channel_flips_moves(self) -> None:
        cfg = GameConfig(games=1, rounds_per_game=40, mode=GameMode.AIVAI, noise=0.35)
        engine = GameEngine(cfg, rng=random.Random(123))
        for r in range(1, 41):
            engine.play_round(1, r, Move.COOPERATE, Move.COOPERATE)
        self.assertGreater(engine.summary.noise_events, 0)

    def test_axelrod_tournament_and_matrix(self) -> None:
        res = run_tournament(rounds_per_match=15, noise=0.05, seed=42)
        self.assertEqual(len(res.entries), 10)
        self.assertEqual(res.entries[0].rank, 1)
        self.assertGreaterEqual(res.entries[0].total_score, res.entries[-1].total_score)

    def test_evolutionary_dynamics_conserves_population(self) -> None:
        evo = run_evolution(generations=15, rounds_per_match=15, noise=0.0, seed=42)
        self.assertEqual(len(evo.history), 16)
        final_sum = sum(evo.history[-1].values())
        self.assertAlmostEqual(final_sum, 100.0, delta=0.5)

    def test_match_logging(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            log_dir = Path(tmpdir)
            logger = MatchLogger(log_dir)
            cfg = GameConfig(games=1, rounds_per_game=5, mode=GameMode.AIVAI)
            summary = run_match(
                config=cfg,
                color=Ansi(enabled=False),
                logger=logger,
                strategy1_name="bayesian_meta",
                strategy2_name="q_learning",
                interactive_pause=False,
                clear_between_rounds=False,
                seed=42,
            )
            self.assertEqual(len(summary.history), 5)
            lines = (log_dir / "match_history.jsonl").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 1)


class TestWebApi(unittest.TestCase):
    def test_web_lab_endpoints(self) -> None:
        server = create_server(host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/strategies") as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(len(data["strategies"]), 10)

            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/session",
                data=json.dumps({"ai_id": "bayesian_meta", "noise": 0.0}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req) as resp:
                sess = json.loads(resp.read().decode("utf-8"))
            sid = sess["session_id"]

            play_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/play",
                data=json.dumps({"session_id": sid, "move": "C"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(play_req) as resp:
                step = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(step["round"]["round_number"], 1)
                self.assertIn("beliefs_pct", step["ai_brain"])
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
