"""Core game engine, payoff matrix, and data models for DC-PLAY."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional, Sequence


class Move(str, Enum):
    """Valid moves in the D/C (Defect / Cooperate) game."""

    DEFECT = "D"      # قیچی (Defect)
    COOPERATE = "C"   # کاغذ (Cooperate)

    @classmethod
    def parse(cls, value: str) -> "Move":
        """Parse user input into a Move, raising ValueError if invalid."""
        normalized = value.strip().upper()
        if normalized in {"D", "DEFECT", "G", "SCISSORS"}:
            return cls.DEFECT
        if normalized in {"C", "COOPERATE", "K", "PAPER"}:
            return cls.COOPERATE
        raise ValueError(f"Invalid move: {value!r}. Expected 'D' or 'C'.")


class GameMode(str, Enum):
    """Supported match modes."""

    PVP = "1"
    PVAI = "2"
    AIVAI = "3"

    @property
    def label(self) -> str:
        labels = {
            GameMode.PVP: "Player vs Player (PvP)",
            GameMode.PVAI: "Player vs AI (PvAI)",
            GameMode.AIVAI: "AI vs AI (AIvAI)",
        }
        return labels[self]


@dataclass(frozen=True)
class GameConfig:
    """Configuration for a multi-game match."""

    games: int
    rounds_per_game: int
    mode: GameMode

    def __post_init__(self) -> None:
        if self.games < 1:
            raise ValueError("Number of games must be at least 1.")
        if self.rounds_per_game < 1:
            raise ValueError("Rounds per game must be at least 1.")


@dataclass(frozen=True)
class RoundResult:
    """Outcome of a single round."""

    game_number: int
    round_number: int
    player1_move: Move
    player2_move: Move
    player1_score: int
    player2_score: int
    winner: str


@dataclass
class ScoreSummary:
    """Cumulative match totals and round history."""

    player1_total: int = 0
    player2_total: int = 0
    player1_wins: int = 0
    player2_wins: int = 0
    draws: int = 0
    history: list[RoundResult] = field(default_factory=list)

    @property
    def overall_winner(self) -> str:
        if self.player1_total > self.player2_total:
            return "Player 1"
        if self.player2_total > self.player1_total:
            return "Player 2"
        return "Draw"


PAYOFF_MATRIX: dict[tuple[Move, Move], tuple[int, int]] = {
    (Move.DEFECT, Move.DEFECT): (1, 1),
    (Move.COOPERATE, Move.COOPERATE): (3, 3),
    (Move.COOPERATE, Move.DEFECT): (0, 5),
    (Move.DEFECT, Move.COOPERATE): (5, 0),
}


def evaluate_round(player1_move: Move, player2_move: Move) -> tuple[int, int]:
    """Return (player1_score, player2_score) based on the D/C payoff matrix."""
    return PAYOFF_MATRIX[(player1_move, player2_move)]


def determine_winner(player1_score: int, player2_score: int) -> str:
    """Determine the winner label for a round or match."""
    if player1_score > player2_score:
        return "Player 1"
    if player2_score > player1_score:
        return "Player 2"
    return "Draw"


StrategyFn = Callable[[Sequence[Move]], Move]


class GameEngine:
    """Stateful engine managing rounds, simultaneous move resolution, and scores."""

    def __init__(self, config: GameConfig) -> None:
        self.config = config
        self.summary = ScoreSummary()
        self._p1_history: list[Move] = []
        self._p2_history: list[Move] = []

    @property
    def player1_history(self) -> tuple[Move, ...]:
        """Read-only view of Player 1's past moves."""
        return tuple(self._p1_history)

    @property
    def player2_history(self) -> tuple[Move, ...]:
        """Read-only view of Player 2's past moves."""
        return tuple(self._p2_history)

    def reset_game_history(self) -> None:
        """Reset per-game opponent move history at the start of each new game."""
        self._p1_history.clear()
        self._p2_history.clear()

    def play_round(
        self,
        game_number: int,
        round_number: int,
        player1_move: Move,
        player2_move: Move,
    ) -> RoundResult:
        """Resolve a simultaneous round and update cumulative scores and histories."""
        p1_score, p2_score = evaluate_round(player1_move, player2_move)
        winner = determine_winner(p1_score, p2_score)

        # Record moves only AFTER both players have chosen (prevents AI peeking)
        self._p1_history.append(player1_move)
        self._p2_history.append(player2_move)

        result = RoundResult(
            game_number=game_number,
            round_number=round_number,
            player1_move=player1_move,
            player2_move=player2_move,
            player1_score=p1_score,
            player2_score=p2_score,
            winner=winner,
        )

        self.summary.history.append(result)
        self.summary.player1_total += p1_score
        self.summary.player2_total += p2_score
        if winner == "Player 1":
            self.summary.player1_wins += 1
        elif winner == "Player 2":
            self.summary.player2_wins += 1
        else:
            self.summary.draws += 1

        return result

    def choose_ai_move(
        self,
        strategy: StrategyFn,
        for_player: int,
    ) -> Move:
        """Ask an AI strategy for its next move using only PAST opponent moves."""
        opponent_history: Sequence[Move] = (
            self._p2_history if for_player == 1 else self._p1_history
        )
        return strategy(opponent_history)
