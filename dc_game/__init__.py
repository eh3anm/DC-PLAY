"""DC-PLAY v3.0: Adaptive AI & Iterated Prisoner's Dilemma Lab."""

from .engine import GameConfig, GameEngine, GameMode, Move, RoundResult, ScoreSummary
from .strategies import (
    STRATEGIES,
    BaseAgent,
    BayesianMetaAgent,
    GenerousTFTAgent,
    GradualAgent,
    GrimTriggerAgent,
    MarkovPredictorAgent,
    OpportunisticAgent,
    PavlovAgent,
    QLearningAgent,
    RandomAgent,
    Strategy,
    TitForTatAgent,
    defect_after_two_cooperates,
    tit_for_tat,
)
from .tournament import EvolutionResult, TournamentEntry, TournamentResult, run_evolution, run_tournament

__version__ = "3.0.0"

__all__ = [
    "BaseAgent",
    "BayesianMetaAgent",
    "EvolutionResult",
    "GameConfig",
    "GameEngine",
    "GameMode",
    "GenerousTFTAgent",
    "GradualAgent",
    "GrimTriggerAgent",
    "MarkovPredictorAgent",
    "Move",
    "OpportunisticAgent",
    "PavlovAgent",
    "QLearningAgent",
    "RandomAgent",
    "RoundResult",
    "STRATEGIES",
    "ScoreSummary",
    "Strategy",
    "TitForTatAgent",
    "TournamentEntry",
    "TournamentResult",
    "defect_after_two_cooperates",
    "run_evolution",
    "run_tournament",
    "tit_for_tat",
    "__version__",
]
