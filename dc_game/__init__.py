"""DC-PLAY: Iterated Prisoner's Dilemma (Defect/Cooperate) terminal game."""

from .engine import GameConfig, GameEngine, GameMode, Move, RoundResult, ScoreSummary
from .strategies import STRATEGIES, Strategy, defect_after_two_cooperates, tit_for_tat

__version__ = "2.0.0"

__all__ = [
    "GameConfig",
    "GameEngine",
    "GameMode",
    "Move",
    "RoundResult",
    "ScoreSummary",
    "STRATEGIES",
    "Strategy",
    "tit_for_tat",
    "defect_after_two_cooperates",
    "__version__",
]
