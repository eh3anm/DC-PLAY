"""Unit tests for the DC-PLAY engine, strategies, and match logging."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from dc_game.cli import Ansi, run_match
from dc_game.engine import (
    GameConfig,
    GameEngine,
    GameMode,
    Move,
    determine_winner,
    evaluate_round,
)
from dc_game.storage import MatchLogger
from dc_game.strategies import defect_after_two_cooperates, tit_for_tat


class TestPayoffMatrix(unittest.TestCase):
    def test_mutual_cooperation(self) -> None:
        self.assertEqual(evaluate_round(Move.COOPERATE, Move.COOPERATE), (3, 3))

    def test_mutual_defection(self) -> None:
        self.assertEqual(evaluate_round(Move.DEFECT, Move.DEFECT), (1, 1))

    def test_defect_beats_cooperate(self) -> None:
        self.assertEqual(evaluate_round(Move.DEFECT, Move.COOPERATE), (5, 0))
        self.assertEqual(evaluate_round(Move.COOPERATE, Move.DEFECT), (0, 5))

    def test_move_parsing(self) -> None:
        self.assertEqual(Move.parse("d"), Move.DEFECT)
        self.assertEqual(Move.parse(" C "), Move.COOPERATE)
        with self.assertRaises(ValueError):
            Move.parse("invalid")

    def test_determine_winner(self) -> None:
        self.assertEqual(determine_winner(5, 0), "Player 1")
        self.assertEqual(determine_winner(0, 5), "Player 2")
        self.assertEqual(determine_winner(3, 3), "Draw")


class TestStrategies(unittest.TestCase):
    def test_tit_for_tat(self) -> None:
        self.assertEqual(tit_for_tat([]), Move.COOPERATE)
        self.assertEqual(tit_for_tat([Move.DEFECT]), Move.DEFECT)
        self.assertEqual(tit_for_tat([Move.DEFECT, Move.COOPERATE]), Move.COOPERATE)

    def test_defect_after_two_cooperates(self) -> None:
        self.assertEqual(defect_after_two_cooperates([]), Move.DEFECT)
        self.assertEqual(defect_after_two_cooperates([Move.COOPERATE]), Move.COOPERATE)
        self.assertEqual(
            defect_after_two_cooperates([Move.COOPERATE, Move.COOPERATE]),
            Move.DEFECT,
        )
        self.assertEqual(
            defect_after_two_cooperates([Move.DEFECT, Move.COOPERATE]),
            Move.COOPERATE,
        )


class TestEngineAndSimulation(unittest.TestCase):
    def test_simultaneous_ai_move_does_not_peek(self) -> None:
        config = GameConfig(games=1, rounds_per_game=2, mode=GameMode.PVAI)
        engine = GameEngine(config)
        # On round 1, Tit-for-Tat must cooperate because history is empty
        ai_move = engine.choose_ai_move(tit_for_tat, for_player=2)
        self.assertEqual(ai_move, Move.COOPERATE)
        engine.play_round(1, 1, Move.DEFECT, ai_move)
        # On round 2, Tit-for-Tat mirrors Player 1's round-1 defection
        ai_move_round2 = engine.choose_ai_move(tit_for_tat, for_player=2)
        self.assertEqual(ai_move_round2, Move.DEFECT)

    def test_aivai_match_and_logging(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            log_dir = Path(tmpdir)
            logger = MatchLogger(log_dir)
            config = GameConfig(games=2, rounds_per_game=4, mode=GameMode.AIVAI)

            summary = run_match(
                config=config,
                color=Ansi(enabled=False),
                logger=logger,
                strategy1_name="tit_for_tat",
                strategy2_name="opportunistic",
                interactive_pause=False,
                clear_between_rounds=False,
                seed=42,
            )

            self.assertEqual(len(summary.history), 8)
            self.assertTrue((log_dir / "winner_log.txt").exists())
            self.assertTrue((log_dir / "total_score.txt").exists())
            lines = (log_dir / "match_history.jsonl").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 1)
            payload = json.loads(lines[0])
            self.assertEqual(payload["player1_total"], summary.player1_total)
            self.assertEqual(payload["player2_total"], summary.player2_total)


if __name__ == "__main__":
    unittest.main()
