"""Axelrod Round-Robin Tournament and Evolutionary Replicator Dynamics engine."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Sequence

from .engine import GameConfig, GameEngine, GameMode
from .strategies import STRATEGIES


@dataclass(frozen=True)
class TournamentEntry:
    """Ranked performance statistics for a strategy in a round-robin tournament."""

    rank: int
    strategy_id: str
    name: str
    category: str
    total_score: int
    avg_per_round: float
    cooperation_rate: float
    wins: int
    draws: int
    losses: int


@dataclass(frozen=True)
class TournamentResult:
    """Full tournament leaderboard and pairwise average-score matrix."""

    rounds_per_match: int
    noise: float
    entries: list[TournamentEntry]
    matrix: dict[str, dict[str, float]]


@dataclass(frozen=True)
class EvolutionResult:
    """Population share trajectories over generations under replicator dynamics."""

    generations: int
    rounds_per_match: int
    noise: float
    strategy_ids: list[str]
    strategy_names: dict[str, str]
    history: list[dict[str, float]]
    final_ranking: list[tuple[str, float]]


def run_tournament(
    strategy_ids: Sequence[str] | None = None,
    rounds_per_match: int = 30,
    noise: float = 0.0,
    seed: int = 42,
) -> TournamentResult:
    """Run an all-vs-all Axelrod round-robin tournament across selected strategies."""
    ids = list(strategy_ids) if strategy_ids else list(STRATEGIES.keys())
    rng = random.Random(seed)

    totals = {sid: 0 for sid in ids}
    coop_counts = {sid: 0 for sid in ids}
    round_counts = {sid: 0 for sid in ids}
    wins = {sid: 0 for sid in ids}
    draws = {sid: 0 for sid in ids}
    losses = {sid: 0 for sid in ids}
    matrix: dict[str, dict[str, float]] = {sid: {} for sid in ids}

    for i, s1_id in enumerate(ids):
        for j in range(i, len(ids)):
            s2_id = ids[j]
            match_rng = random.Random(rng.randint(0, 10**9))
            a1 = STRATEGIES[s1_id].create(random.Random(match_rng.randint(0, 10**9)))
            a2 = STRATEGIES[s2_id].create(random.Random(match_rng.randint(0, 10**9)))
            cfg = GameConfig(games=1, rounds_per_game=rounds_per_match, mode=GameMode.AIVAI, noise=noise)
            engine = GameEngine(cfg, rng=match_rng)

            for r in range(1, rounds_per_match + 1):
                m1 = engine.choose_ai_move(a1, for_player=1)
                m2 = engine.choose_ai_move(a2, for_player=2)
                engine.play_round(1, r, m1, m2, agent1=a1, agent2=a2)

            s = engine.summary
            avg1 = round(s.player1_total / rounds_per_match, 2)
            avg2 = round(s.player2_total / rounds_per_match, 2)
            matrix[s1_id][s2_id] = avg1
            matrix[s2_id][s1_id] = avg2

            totals[s1_id] += s.player1_total
            coop_counts[s1_id] += s.player1_cooperations
            round_counts[s1_id] += rounds_per_match

            if i != j:
                totals[s2_id] += s.player2_total
                coop_counts[s2_id] += s.player2_cooperations
                round_counts[s2_id] += rounds_per_match

                if s.player1_total > s.player2_total:
                    wins[s1_id] += 1
                    losses[s2_id] += 1
                elif s.player2_total > s.player1_total:
                    wins[s2_id] += 1
                    losses[s1_id] += 1
                else:
                    draws[s1_id] += 1
                    draws[s2_id] += 1
            else:
                draws[s1_id] += 1

    ordered = sorted(ids, key=lambda sid: totals[sid], reverse=True)
    entries = [
        TournamentEntry(
            rank=idx + 1,
            strategy_id=sid,
            name=STRATEGIES[sid].name,
            category=STRATEGIES[sid].category,
            total_score=totals[sid],
            avg_per_round=round(totals[sid] / max(1, round_counts[sid]), 3),
            cooperation_rate=round(100.0 * coop_counts[sid] / max(1, round_counts[sid]), 1),
            wins=wins[sid],
            draws=draws[sid],
            losses=losses[sid],
        )
        for idx, sid in enumerate(ordered)
    ]

    return TournamentResult(
        rounds_per_match=rounds_per_match,
        noise=noise,
        entries=entries,
        matrix=matrix,
    )


def run_evolution(
    strategy_ids: Sequence[str] | None = None,
    generations: int = 25,
    rounds_per_match: int = 25,
    noise: float = 0.0,
    seed: int = 42,
) -> EvolutionResult:
    """Simulate evolutionary replicator dynamics using tournament pairwise fitness."""
    ids = list(strategy_ids) if strategy_ids else list(STRATEGIES.keys())
    tournament = run_tournament(ids, rounds_per_match=rounds_per_match, noise=noise, seed=seed)
    matrix = tournament.matrix

    shares: dict[str, float] = {sid: 1.0 / len(ids) for sid in ids}
    history: list[dict[str, float]] = [{sid: round(shares[sid] * 100.0, 2) for sid in ids}]

    for _ in range(generations):
        fitness: dict[str, float] = {}
        for sid in ids:
            fitness[sid] = sum(matrix[sid][opp] * shares[opp] for opp in ids)
        avg_fitness = sum(shares[sid] * fitness[sid] for sid in ids) or 1.0
        new_shares = {sid: shares[sid] * (fitness[sid] / avg_fitness) for sid in ids}
        norm = sum(new_shares.values()) or 1.0
        shares = {sid: new_shares[sid] / norm for sid in ids}
        history.append({sid: round(shares[sid] * 100.0, 2) for sid in ids})

    final_ranking = sorted(
        [(sid, round(shares[sid] * 100.0, 2)) for sid in ids],
        key=lambda item: item[1],
        reverse=True,
    )

    return EvolutionResult(
        generations=generations,
        rounds_per_match=rounds_per_match,
        noise=noise,
        strategy_ids=ids,
        strategy_names={sid: STRATEGIES[sid].name for sid in ids},
        history=history,
        final_ranking=final_ranking,
    )
