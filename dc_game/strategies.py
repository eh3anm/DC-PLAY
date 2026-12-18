"""Intelligent AI agents for DC-PLAY: Classical, Adaptive, Reinforcement Learning, and Bayesian."""

from __future__ import annotations

import math
import random
from collections import defaultdict
from dataclasses import dataclass
from typing import Callable, Sequence

from .engine import Move, evaluate_round


class BaseAgent:
    """Base class for all DC-PLAY agents with introspection hooks."""

    id: str = "base"
    name: str = "Base Agent"
    category: str = "Classical"
    description: str = ""
    description_fa: str = ""

    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng or random.Random()

    def reset(self) -> None:
        """Reset per-match internal memory."""

    def select_move(
        self,
        own_history: Sequence[Move],
        opponent_history: Sequence[Move],
    ) -> Move:
        raise NotImplementedError

    def observe(
        self,
        own_move: Move,
        opponent_move: Move,
        own_score: int,
        opponent_score: int,
    ) -> None:
        """Observe completed round outcome to update internal state."""

    def inspect_state(self) -> dict[str, object]:
        """Return lightweight diagnostic telemetry for CLI/Web UI."""
        return {"agent": self.id, "category": self.category}


# ---------------------------------------------------------------------------
# Preserved functional strategies (backward compatible)
# ---------------------------------------------------------------------------

def tit_for_tat(opponent_moves: Sequence[Move]) -> Move:
    """Starts with Cooperate (C) and mirrors the opponent's previous move."""
    if not opponent_moves:
        return Move.COOPERATE
    return opponent_moves[-1]


def defect_after_two_cooperates(opponent_moves: Sequence[Move]) -> Move:
    """Opens with Defect (D), then cooperates unless opponent cooperated twice consecutively."""
    if not opponent_moves:
        return Move.DEFECT
    if len(opponent_moves) == 1:
        return Move.COOPERATE
    if opponent_moves[-1] == Move.COOPERATE and opponent_moves[-2] == Move.COOPERATE:
        return Move.DEFECT
    return Move.COOPERATE


# ---------------------------------------------------------------------------
# 10 Game-Theoretic & Learning Agents
# ---------------------------------------------------------------------------

class TitForTatAgent(BaseAgent):
    id = "tit_for_tat"
    name = "Tit-for-Tat"
    category = "Classical"
    description = "Starts with Cooperate (C) and mirrors the opponent's last move."
    description_fa = "با همکاری (C) شروع می‌کند و سپس دقیقاً آخرین حرکت حریف را تکرار می‌کند."

    def select_move(self, own_history: Sequence[Move], opponent_history: Sequence[Move]) -> Move:
        return tit_for_tat(opponent_history)


class OpportunisticAgent(BaseAgent):
    id = "opportunistic"
    name = "Opportunistic"
    category = "Classical"
    description = "Opens with Defect (D), then cooperates unless opponent cooperates twice in a row."
    description_fa = "با خیانت (D) شروع می‌کند و در صورت دو همکاری پیاپی حریف، دوباره خیانت می‌کند."

    def select_move(self, own_history: Sequence[Move], opponent_history: Sequence[Move]) -> Move:
        return defect_after_two_cooperates(opponent_history)


class PavlovAgent(BaseAgent):
    id = "pavlov"
    name = "Pavlov (Win-Stay, Lose-Shift)"
    category = "Classical"
    description = "Repeats its previous move if it scored ≥3 (R or T); switches if it scored ≤1 (P or S)."
    description_fa = "اگر در راند قبل امتیاز ۳ یا ۵ گرفته باشد حرکتش را تکرار می‌کند؛ وگرنه استراتژی را تغییر می‌دهد."

    def select_move(self, own_history: Sequence[Move], opponent_history: Sequence[Move]) -> Move:
        if not own_history:
            return Move.COOPERATE
        last_score, _ = evaluate_round(own_history[-1], opponent_history[-1])
        return own_history[-1] if last_score >= 3 else own_history[-1].flipped()


class GrimTriggerAgent(BaseAgent):
    id = "grim_trigger"
    name = "Grim Trigger"
    category = "Classical"
    description = "Cooperates peacefully until the opponent defects once, then retaliates forever."
    description_fa = "تا زمانی که حریف خیانت نکند همکاری می‌کند، اما پس از اولین خیانت تا پایان بازی خیانت می‌کند."

    def select_move(self, own_history: Sequence[Move], opponent_history: Sequence[Move]) -> Move:
        return Move.DEFECT if Move.DEFECT in opponent_history else Move.COOPERATE


class GenerousTFTAgent(BaseAgent):
    id = "generous_tft"
    name = "Generous Tit-for-Tat"
    category = "Noise-Resilient"
    description = "Mirrors cooperation and forgives opponent defections with 25% probability to break death spirals."
    description_fa = "همکاری را پاسخ می‌دهد و با احتمال ۲۵٪ خیانت حریف را می‌بخشد تا چرخه انتقام در محیط پرنویز بشکند."

    def select_move(self, own_history: Sequence[Move], opponent_history: Sequence[Move]) -> Move:
        if not opponent_history or opponent_history[-1] == Move.COOPERATE:
            return Move.COOPERATE
        return Move.COOPERATE if self.rng.random() < 0.25 else Move.DEFECT


class GradualAgent(BaseAgent):
    id = "gradual"
    name = "Gradual Escalator"
    category = "Noise-Resilient"
    description = "Punishes the N-th defection with N consecutive defections followed by 2 calming cooperations."
    description_fa = "به Nامین خیانت حریف با N خیانت پیاپی پاسخ می‌دهد و سپس ۲ بار برای بازگشت صلح همکاری می‌کند."

    def __init__(self, rng: random.Random | None = None) -> None:
        super().__init__(rng)
        self._punish_remaining = 0
        self._calm_remaining = 0
        self._opp_defections = 0

    def reset(self) -> None:
        self._punish_remaining = 0
        self._calm_remaining = 0
        self._opp_defections = 0

    def select_move(self, own_history: Sequence[Move], opponent_history: Sequence[Move]) -> Move:
        if self._punish_remaining > 0:
            self._punish_remaining -= 1
            return Move.DEFECT
        if self._calm_remaining > 0:
            self._calm_remaining -= 1
            return Move.COOPERATE
        if opponent_history and opponent_history[-1] == Move.DEFECT:
            self._opp_defections += 1
            self._punish_remaining = max(0, self._opp_defections - 1)
            self._calm_remaining = 2
            return Move.DEFECT
        return Move.COOPERATE

    def inspect_state(self) -> dict[str, object]:
        return {
            "agent": self.id,
            "opp_defections": self._opp_defections,
            "punish_remaining": self._punish_remaining,
            "calm_remaining": self._calm_remaining,
        }


class MarkovPredictorAgent(BaseAgent):
    """Online 2nd-order Markov Chain opponent predictor with expected-payoff optimization."""

    id = "markov_predictor"
    name = "Markov Chain Predictor"
    category = "Adaptive AI"
    description = "Learns opponent transition probabilities P(next | last 2 joint rounds) with Laplace smoothing and plays a reciprocal expected-utility response."
    description_fa = "احتمال حرکت بعدی حریف را با زنجیره مارکوف مرتبه ۲ یاد می‌گیرد و بهترین پاسخ با بیشترین امید ریاضی امتیاز را انتخاب می‌کند."

    def __init__(self, rng: random.Random | None = None) -> None:
        super().__init__(rng)
        self._transitions: dict[tuple[str, ...], dict[Move, float]] = defaultdict(
            lambda: {Move.COOPERATE: 1.0, Move.DEFECT: 1.0}
        )
        self._last_pred_coop = 0.5

    def reset(self) -> None:
        self._transitions.clear()
        self._last_pred_coop = 0.5

    @staticmethod
    def _context(own_history: Sequence[Move], opp_history: Sequence[Move]) -> tuple[str, ...]:
        depth = min(2, len(opp_history))
        return tuple(f"{own_history[-i].value}{opp_history[-i].value}" for i in range(depth, 0, -1))

    def observe(self, own_move: Move, opponent_move: Move, own_score: int, opponent_score: int) -> None:
        # Transition updates happen in select_move from full history for consistency
        pass

    def _fit_from_history(self, own_history: Sequence[Move], opponent_history: Sequence[Move]) -> None:
        self._transitions.clear()
        n = len(opponent_history)
        for idx in range(n):
            ctx_len = min(2, idx)
            ctx = tuple(
                f"{own_history[idx - k].value}{opponent_history[idx - k].value}"
                for k in range(ctx_len, 0, -1)
            )
            self._transitions[ctx][opponent_history[idx]] += 1.0

    def select_move(self, own_history: Sequence[Move], opponent_history: Sequence[Move]) -> Move:
        if not opponent_history:
            self._last_pred_coop = 0.65
            return Move.COOPERATE

        self._fit_from_history(own_history, opponent_history)
        ctx = self._context(own_history, opponent_history)
        counts = self._transitions[ctx]
        total = counts[Move.COOPERATE] + counts[Move.DEFECT]
        p_coop = counts[Move.COOPERATE] / total
        self._last_pred_coop = round(p_coop, 3)

        # Balance immediate utility with long-term cooperation value (shadow of the future)
        shadow_bonus = 2.15 if (len(opponent_history) >= 1 and opponent_history[-1] == Move.COOPERATE) else 0.0
        ev_c = p_coop * (3.0 + shadow_bonus) + (1.0 - p_coop) * 0.0
        ev_d = p_coop * 5.0 + (1.0 - p_coop) * 1.0
        return Move.COOPERATE if ev_c >= ev_d else Move.DEFECT

    def inspect_state(self) -> dict[str, object]:
        return {
            "agent": self.id,
            "predicted_opponent_coop_prob": self._last_pred_coop,
            "learned_states": len(self._transitions),
        }


class QLearningAgent(BaseAgent):
    """Tabular Reinforcement Learning agent using Q-learning with epsilon-greedy exploration."""

    id = "q_learning"
    name = "Q-Learning RL Agent"
    category = "Reinforcement Learning"
    description = "Learns optimal state-action Q-values online via Bellman updates over recent move pairs and opponent cooperation regime."
    description_fa = "عامل یادگیری تقویتی (Q-Learning) که جدول ارزش حالت-عمل را در طول بازی با معادله بلمن به‌روزرسانی و بهینه می‌کند."

    def __init__(
        self,
        rng: random.Random | None = None,
        alpha: float = 0.35,
        gamma: float = 0.85,
        epsilon: float = 0.12,
    ) -> None:
        super().__init__(rng)
        self.alpha = alpha
        self.gamma = gamma
        self.base_epsilon = epsilon
        self.epsilon = epsilon
        self.q_table: dict[str, dict[Move, float]] = {}
        self._last_state: str | None = None
        self._last_action: Move | None = None
        self._episodes = 0

    def reset(self) -> None:
        self.q_table.clear()
        self.epsilon = self.base_epsilon
        self._last_state = None
        self._last_action = None
        self._episodes = 0

    @staticmethod
    def _encode_state(own_history: Sequence[Move], opponent_history: Sequence[Move]) -> str:
        if not opponent_history:
            return "START"
        last_pair = f"{own_history[-1].value}{opponent_history[-1].value}"
        recent = opponent_history[-4:]
        coop_ratio = sum(1 for m in recent if m == Move.COOPERATE) / len(recent)
        regime = "HI" if coop_ratio >= 0.7 else "MD" if coop_ratio >= 0.35 else "LO"
        return f"{last_pair}:{regime}"

    def _ensure_state(self, state: str) -> dict[Move, float]:
        if state not in self.q_table:
            # Optimistic slight cooperative prior encourages discovering mutual cooperation
            self.q_table[state] = {Move.COOPERATE: 2.6, Move.DEFECT: 2.4}
        return self.q_table[state]

    def select_move(self, own_history: Sequence[Move], opponent_history: Sequence[Move]) -> Move:
        state = self._encode_state(own_history, opponent_history)
        q_vals = self._ensure_state(state)

        if self._episodes > 0 and self.rng.random() < self.epsilon:
            action = self.rng.choice([Move.COOPERATE, Move.DEFECT])
        else:
            action = Move.COOPERATE if q_vals[Move.COOPERATE] >= q_vals[Move.DEFECT] else Move.DEFECT

        self._last_state = state
        self._last_action = action
        return action

    def observe(self, own_move: Move, opponent_move: Move, own_score: int, opponent_score: int) -> None:
        if self._last_state is None or self._last_action is None:
            return
        self._episodes += 1
        next_state = f"{own_move.value}{opponent_move.value}:{'HI' if opponent_move == Move.COOPERATE else 'LO'}"
        next_q = self._ensure_state(next_state)
        best_next = max(next_q.values())

        cur_q = self._ensure_state(self._last_state)
        old_val = cur_q[self._last_action]
        cur_q[self._last_action] = old_val + self.alpha * (own_score + self.gamma * best_next - old_val)
        self.epsilon = max(0.03, self.epsilon * 0.96)

    def inspect_state(self) -> dict[str, object]:
        snapshot = {
            st: {"C": round(vals[Move.COOPERATE], 2), "D": round(vals[Move.DEFECT], 2)}
            for st, vals in list(self.q_table.items())[:6]
        }
        return {
            "agent": self.id,
            "epsilon": round(self.epsilon, 3),
            "episodes": self._episodes,
            "q_table": snapshot,
        }


class BayesianMetaAgent(BaseAgent):
    """Bayesian inference engine that identifies the opponent's archetype online and plays best response."""

    id = "bayesian_meta"
    name = "Bayesian Meta-Reasoner"
    category = "Bayesian AI"
    description = "Maintains posterior beliefs over 6 opponent archetypes via Bayes' rule and computes a horizon-aware best response."
    description_fa = "با استنتاج بیزی احتمال هر الگوی رفتاری حریف را در هر راند به‌روزرسانی کرده و بهترین واکنش راهبردی را محاسبه می‌کند."

    HYPOTHESES: tuple[str, ...] = (
        "always_cooperate",
        "always_defect",
        "tit_for_tat",
        "grim_trigger",
        "opportunistic",
        "pavlov",
    )

    def __init__(self, rng: random.Random | None = None) -> None:
        super().__init__(rng)
        self.beliefs: dict[str, float] = {}
        self.reset()

    def reset(self) -> None:
        uniform = 1.0 / len(self.HYPOTHESES)
        self.beliefs = {h: uniform for h in self.HYPOTHESES}

    @staticmethod
    def _predict_hypothesis(
        hypothesis: str,
        opp_own_history: Sequence[Move],
        our_history: Sequence[Move],
    ) -> Move:
        if hypothesis == "always_cooperate":
            return Move.COOPERATE
        if hypothesis == "always_defect":
            return Move.DEFECT
        if hypothesis == "tit_for_tat":
            return tit_for_tat(our_history)
        if hypothesis == "grim_trigger":
            return Move.DEFECT if Move.DEFECT in our_history else Move.COOPERATE
        if hypothesis == "opportunistic":
            return defect_after_two_cooperates(our_history)
        # pavlov
        if not opp_own_history:
            return Move.COOPERATE
        opp_score, _ = evaluate_round(opp_own_history[-1], our_history[-1])
        return opp_own_history[-1] if opp_score >= 3 else opp_own_history[-1].flipped()

    def _update_beliefs(self, own_history: Sequence[Move], opponent_history: Sequence[Move]) -> None:
        self.reset()
        likelihood_match = 0.88
        likelihood_miss = 0.12
        for idx in range(len(opponent_history)):
            actual = opponent_history[idx]
            opp_past = opponent_history[:idx]
            our_past = own_history[:idx]
            unnorm: dict[str, float] = {}
            for h in self.HYPOTHESES:
                pred = self._predict_hypothesis(h, opp_past, our_past)
                unnorm[h] = self.beliefs[h] * (likelihood_match if pred == actual else likelihood_miss)
            norm = sum(unnorm.values()) or 1.0
            self.beliefs = {h: v / norm for h, v in unnorm.items()}

    def select_move(self, own_history: Sequence[Move], opponent_history: Sequence[Move]) -> Move:
        if not opponent_history:
            return Move.COOPERATE

        self._update_beliefs(own_history, opponent_history)

        # Estimate 3-step discounted payoff for choosing C vs D under posterior belief distribution
        discount = 0.8
        score_c = 0.0
        score_d = 0.0

        for h, prob in self.beliefs.items():
            # Immediate opponent move under hypothesis h
            opp_next = self._predict_hypothesis(h, opponent_history, own_history)
            imm_c, _ = evaluate_round(Move.COOPERATE, opp_next)
            imm_d, _ = evaluate_round(Move.DEFECT, opp_next)

            # Future continuation value of cooperating vs defecting against archetype h
            if h in {"tit_for_tat", "grim_trigger", "pavlov"}:
                cont_c = 3.0 * (discount + discount**2)
                cont_d = 1.0 * (discount + discount**2)
            elif h == "always_cooperate":
                cont_c = 3.0 * (discount + discount**2)
                cont_d = 5.0 * (discount + discount**2)
            elif h == "always_defect":
                cont_c = 0.0
                cont_d = 1.0 * (discount + discount**2)
            else:  # opportunistic
                cont_c = 2.0 * (discount + discount**2)
                cont_d = 2.2 * (discount + discount**2)

            score_c += prob * (imm_c + cont_c)
            score_d += prob * (imm_d + cont_d)

        return Move.COOPERATE if score_c >= score_d else Move.DEFECT

    def inspect_state(self) -> dict[str, object]:
        sorted_beliefs = {
            k: round(v * 100, 1)
            for k, v in sorted(self.beliefs.items(), key=lambda kv: kv[1], reverse=True)
        }
        top_h = next(iter(sorted_beliefs))
        entropy = -sum(p * math.log2(p) for p in self.beliefs.values() if p > 0)
        return {
            "agent": self.id,
            "top_hypothesis": top_h,
            "entropy_bits": round(entropy, 2),
            "beliefs_pct": sorted_beliefs,
        }


class RandomAgent(BaseAgent):
    id = "random"
    name = "Stochastic (50/50)"
    category = "Baseline"
    description = "Chooses Cooperate (C) or Defect (D) uniformly at random each round."
    description_fa = "در هر راند به‌صورت کاملاً تصادفی با احتمال مساوی همکاری یا خیانت را انتخاب می‌کند."

    def select_move(self, own_history: Sequence[Move], opponent_history: Sequence[Move]) -> Move:
        return self.rng.choice([Move.COOPERATE, Move.DEFECT])


@dataclass(frozen=True)
class Strategy:
    """Metadata and factory descriptor for an AI strategy."""

    id: str
    name: str
    category: str
    description: str
    description_fa: str
    factory: Callable[[random.Random | None], BaseAgent]

    def create(self, rng: random.Random | None = None) -> BaseAgent:
        return self.factory(rng)

    def choose(self, opponent_moves: Sequence[Move]) -> Move:
        """Backward-compatible single-call wrapper."""
        agent = self.factory(None)
        return agent.select_move([], opponent_moves)


_AGENT_CLASSES: tuple[type[BaseAgent], ...] = (
    BayesianMetaAgent,
    QLearningAgent,
    MarkovPredictorAgent,
    TitForTatAgent,
    GenerousTFTAgent,
    GradualAgent,
    PavlovAgent,
    GrimTriggerAgent,
    OpportunisticAgent,
    RandomAgent,
)

STRATEGIES: dict[str, Strategy] = {
    cls.id: Strategy(
        id=cls.id,
        name=cls.name,
        category=cls.category,
        description=cls.description,
        description_fa=cls.description_fa,
        factory=lambda rng=None, _cls=cls: _cls(rng=rng),
    )
    for cls in _AGENT_CLASSES
}


def pick_random_strategy(rng: random.Random | None = None) -> Strategy:
    """Pick one of the registered AI strategies uniformly at random."""
    generator = rng or random
    return generator.choice(list(STRATEGIES.values()))
