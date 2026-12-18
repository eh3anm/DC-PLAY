"""Persistent match result logging for DC-PLAY."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .engine import GameConfig, RoundResult, ScoreSummary


class MatchLogger:
    """Writes structured match logs and legacy winner/score logs to a directory."""

    def __init__(self, log_dir: Path) -> None:
        self.log_dir = log_dir
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.winner_log_path = self.log_dir / "winner_log.txt"
        self.total_score_path = self.log_dir / "total_score.txt"
        self.history_jsonl_path = self.log_dir / "match_history.jsonl"

    def log_round_winner(self, result: RoundResult) -> None:
        """Append round winner code ('1', '2', or '0' for draw) to winner_log.txt."""
        code = "1" if result.winner == "Player 1" else "2" if result.winner == "Player 2" else "0"
        with self.winner_log_path.open("a", encoding="utf-8") as fh:
            fh.write(f"{code}\n")

    def log_match_summary(self, config: GameConfig, summary: ScoreSummary) -> None:
        """Append final match totals to total_score.txt and JSONL history."""
        timestamp = datetime.now(timezone.utc).isoformat()
        with self.total_score_path.open("a", encoding="utf-8") as fh:
            fh.write(
                f"[{timestamp}] mode={config.mode.name} "
                f"player1={summary.player1_total} player2={summary.player2_total} "
                f"winner={summary.overall_winner}\n"
            )

        record = {
            "timestamp": timestamp,
            "mode": config.mode.name,
            "games": config.games,
            "rounds_per_game": config.rounds_per_game,
            "player1_total": summary.player1_total,
            "player2_total": summary.player2_total,
            "player1_wins": summary.player1_wins,
            "player2_wins": summary.player2_wins,
            "draws": summary.draws,
            "overall_winner": summary.overall_winner,
        }
        with self.history_jsonl_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
