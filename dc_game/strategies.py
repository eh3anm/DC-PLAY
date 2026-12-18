"""Built-in AI agent strategies for DC-PLAY."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable, Sequence

from .engine import Move


@dataclass(frozen=True)
class Strategy:
    """Named AI strategy with human-readable description."""

    id: str
    name: str
    description: str
    choose: Callable[[Sequence[Move]], Move]


def tit_for_tat(opponent_moves: Sequence[Move]) -> Move:
    """
    Strategy 1 (Tit-for-Tat):
    Starts by cooperating (C / Paper) and then mirrors the opponent's previous move.
    """
    if not opponent_moves:
        return Move.COOPERATE
    return opponent_moves[-1]


def defect_after_two_cooperates(opponent_moves: Sequence[Move]) -> Move:
    """
    Strategy 2 (Opportunistic Exploit):
    Opens with Defect (D / Scissors), then cooperates (C / Paper) unless
    the opponent has cooperated twice in a row, in which case it exploits with Defect (D).
    """
    if not opponent_moves:
        return Move.DEFECT
    if len(opponent_moves) == 1:
        return Move.COOPERATE
    if opponent_moves[-1] == Move.COOPERATE and opponent_moves[-2] == Move.COOPERATE:
        return Move.DEFECT
    return Move.COOPERATE


STRATEGIES: dict[str, Strategy] = {
    "tit_for_tat": Strategy(
        id="tit_for_tat",
        name="Tit-for-Tat",
        description="Starts with Cooperate (C) and mirrors the opponent's last move.",
        choose=tit_for_tat,
    ),
    "opportunistic": Strategy(
        id="opportunistic",
        name="Opportunistic",
        description="Opens with Defect (D), then cooperates unless opponent cooperates twice in a row.",
        choose=defect_after_two_cooperates,
    ),
}


def pick_random_strategy(rng: random.Random | None = None) -> Strategy:
    """Pick one of the registered AI strategies uniformly at random."""
    generator = rng or random
    return generator.choice(list(STRATEGIES.values()))
