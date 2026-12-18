"""Core game engine, payoff matrix, noisy channels, and match telemetry for DC-PLAY."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol, Sequence


class Move(str, Enum):
    """Valid moves in the D/C (Defect / Cooperate) game."""

    DEFECT = "D"      # قیچی (Defect)
    COOPERATE = "C"   # کاغذ (Cooperate)

    def flipped(self) -> "Move":
        return Move.COOPERATE if self == Move.DEFECT else Move.DEFECT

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
    """Supported match and analysis modes."""

    PVP = "1"
    PVAI = "2"
    AIVAI = "3"
    TOURNAMENT = "4"
    EVOLVE = "5"

    @property
    def label(self) -> str:
        labels = {
            GameMode.PVP: "Player vs Player (PvP)",
            GameMode.PVAI: "Player vs AI (PvAI)",
            GameMode.AIVAI: "AI vs AI (AIvAI)",
            GameMode.TOURNAMENT: "Axelrod Round-Robin Tournament",
            GameMode.EVOLVE: "Evolutionary Replicator Dynamics",
        }
        return labels[self]


@dataclass(frozen=True)
class GameConfig:
    """Configuration for a multi-game match."""

    games: int
    rounds_per_game: int
    mode: GameMode
    noise: float = 0.0

    def __post_init__(self) -> None:
        if self.games < 1:
            raise ValueError("Number of games must be at least 1.")
        if self.rounds_per_game < 1:
            raise ValueError("Rounds per game must be at least 1.")
        if not (0.0 <= self.noise <= 0.5):
            raise ValueError("Noise probability must be between 0.0 and 0.5.")


@dataclass(frozen=True)
class RoundResult:
    """Outcome of a single round including intended vs executed (noisy) moves."""

    game_number: int
    round_number: int
    player1_move: Move
    player2_move: Move
    player1_score: int
    player2_score: int
    winner: str
    player1_intended: Move | None = None
    player2_intended: Move | None = None
    noise_triggered: bool = False


@dataclass
class ScoreSummary:
    """Cumulative match totals, cooperation telemetry, and round history."""

    player1_total: int = 0
    player2_total: int = 0
    player1_wins: int = 0
    player2_wins: int = 0
    draws: int = 0
    player1_cooperations: int = 0
    player2_cooperations: int = 0
    noise_events: int = 0
    history: list[RoundResult] = field(default_factory=list)

    @property
    def total_rounds(self) -> int:
        return len(self.history)

    @property
    def player1_coop_rate(self) -> float:
        return (self.player1_cooperations / self.total_rounds) if self.total_rounds else 0.0

    @property
    def player2_coop_rate(self) -> float:
        return (self.player2_cooperations / self.total_rounds) if self.total_rounds else 0.0

    @property
    def overall_winner(self) -> str:
        if self.player1_total > self.player2_total:
            return "Player 1"
        if self.player2_total > self.player1_total:
            return "Player 2"
        return "Draw"


PAYOFF_MATRIX: dict[tuple[Move, Move], tuple[int, int]] = {
    (Move.DEFECT, Move.DEFECT): (1, 1),       # Punishment (P)
    (Move.COOPERATE, Move.COOPERATE): (3, 3), # Reward (R)
    (Move.COOPERATE, Move.DEFECT): (0, 5),    # Sucker / Temptation (S, T)
    (Move.DEFECT, Move.COOPERATE): (5, 0),    # Temptation / Sucker (T, S)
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


class AgentProtocol(Protocol):
    """Stateful or stateless decision-making AI agent interface."""

    id: str
    name: str
    category: str
    description: str
    description_fa: str

    def reset(self) -> None: ...

    def select_move(
        self,
        own_history: Sequence[Move],
        opponent_history: Sequence[Move],
    ) -> Move: ...

    def observe(
        self,
        own_move: Move,
        opponent_move: Move,
        own_score: int,
        opponent_score: int,
    ) -> None: ...

    def inspect_state(self) -> dict[str, object]: ...


class GameEngine:
    """Stateful engine managing simultaneous rounds, optional channel noise, and telemetry."""

    def __init__(self, config: GameConfig, rng: random.Random | None = None) -> None:
        self.config = config
        self.rng = rng or random.Random()
        self.summary = ScoreSummary()
        self._p1_history: list[Move] = []
        self._p2_history: list[Move] = []

    @property
    def player1_history(self) -> tuple[Move, ...]:
        return tuple(self._p1_history)

    @property
    def player2_history(self) -> tuple[Move, ...]:
        return tuple(self._p2_history)

    def reset_game_history(self) -> None:
        """Reset per-game move history at the start of each new game."""
        self._p1_history.clear()
        self._p2_history.clear()

    def _apply_noise(self, move: Move) -> tuple[Move, bool]:
        if self.config.noise > 0.0 and self.rng.random() < self.config.noise:
            return move.flipped(), True
        return move, False

    def play_round(
        self,
        game_number: int,
        round_number: int,
        player1_move: Move,
        player2_move: Move,
        agent1: AgentProtocol | None = None,
        agent2: AgentProtocol | None = None,
    ) -> RoundResult:
        """Resolve a simultaneous round (with optional noise) and notify stateful agents."""
        p1_exec, flip1 = self._apply_noise(player1_move)
        p2_exec, flip2 = self._apply_noise(player2_move)
        noise_hit = flip1 or flip2

        p1_score, p2_score = evaluate_round(p1_exec, p2_exec)
        winner = determine_winner(p1_score, p2_score)

        # Record executed moves AFTER both players decided (prevents peeking)
        self._p1_history.append(p1_exec)
        self._p2_history.append(p2_exec)

        if agent1 is not None:
            agent1.observe(p1_exec, p2_exec, p1_score, p2_score)
        if agent2 is not None:
            agent2.observe(p2_exec, p1_exec, p2_score, p1_score)

        result = RoundResult(
            game_number=game_number,
            round_number=round_number,
            player1_move=p1_exec,
            player2_move=p2_exec,
            player1_score=p1_score,
            player2_score=p2_score,
            winner=winner,
            player1_intended=player1_move,
            player2_intended=player2_move,
            noise_triggered=noise_hit,
        )

        self.summary.history.append(result)
        self.summary.player1_total += p1_score
        self.summary.player2_total += p2_score
        if p1_exec == Move.COOPERATE:
            self.summary.player1_cooperations += 1
        if p2_exec == Move.COOPERATE:
            self.summary.player2_cooperations += 1
        if noise_hit:
            self.summary.noise_events += 1
        if winner == "Player 1":
            self.summary.player1_wins += 1
        elif winner == "Player 2":
            self.summary.player2_wins += 1
        else:
            self.summary.draws += 1

        return result

    def choose_ai_move(
        self,
        agent: AgentProtocol | object,
        for_player: int,
    ) -> Move:
        """Ask an AI agent (or legacy callable strategy) for its next move using only PAST moves."""
        own_history = self._p1_history if for_player == 1 else self._p2_history
        opp_history = self._p2_history if for_player == 1 else self._p1_history
        if hasattr(agent, "select_move"):
            return agent.select_move(own_history, opp_history)  # type: ignore[union-attr]
        if callable(agent):
            return agent(opp_history)
        raise TypeError(f"Unsupported AI strategy object: {type(agent)!r}")
