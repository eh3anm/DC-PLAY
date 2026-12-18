"""Interactive CLI runner, Axelrod Tournament CLI, Evolutionary Simulator, and Web Lab launcher."""

from __future__ import annotations

import argparse
import getpass
import os
import random
import sys
from pathlib import Path
from typing import Sequence

from .engine import GameConfig, GameEngine, GameMode, Move, RoundResult, ScoreSummary
from .storage import MatchLogger
from .strategies import STRATEGIES, Strategy, pick_random_strategy
from .tournament import run_evolution, run_tournament
from .web import serve_web


class Ansi:
    """ANSI color helpers that automatically disable when stdout is not a TTY."""

    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    MAGENTA = "\033[95m"

    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def wrap(self, text: str, *codes: str) -> str:
        if not self.enabled or not codes:
            return text
        return f"{''.join(codes)}{text}{self.RESET}"


def clear_screen(enabled: bool) -> None:
    if enabled and sys.stdout.isatty():
        os.system("clear" if os.name == "posix" else "cls")


def print_banner(color: Ansi) -> None:
    border = "=" * 72
    print(color.wrap(border, Ansi.CYAN, Ansi.BOLD))
    print(color.wrap("       DC-PLAY v3.0 — Adaptive AI & Game Theory Lab (D/C Game)        ", Ansi.CYAN, Ansi.BOLD))
    print(color.wrap("                        Author: github.com/eh3anm                      ", Ansi.DIM))
    print(color.wrap(border, Ansi.CYAN, Ansi.BOLD))
    print()
    print(color.wrap("Payoff Rules:", Ansi.YELLOW, Ansi.BOLD))
    print("  • Mutual Cooperation (C vs C / کاغذ-کاغذ)  →  +3 pts each")
    print("  • Mutual Defection   (D vs D / قیچی-قیچی)  →  +1 pt each")
    print("  • Exploitation       (D vs C / قیچی-کاغذ)  →  +5 pts to D, 0 to C")
    print()


def prompt_int(prompt: str, min_value: int = 1, max_value: int = 200) -> int:
    while True:
        raw = input(prompt).strip()
        try:
            value = int(raw)
        except ValueError:
            print(f"Please enter a valid whole number between {min_value} and {max_value}.")
            continue
        if min_value <= value <= max_value:
            return value
        print(f"Value must be between {min_value} and {max_value}.")


def prompt_yes_no(prompt: str, default: bool = True) -> bool:
    while True:
        raw = input(prompt).strip().lower()
        if not raw:
            return default
        if raw in {"y", "yes"}:
            return True
        if raw in {"n", "no"}:
            return False
        print("Please answer with 'y' or 'n'.")


def prompt_mode() -> GameMode:
    print("Select Mode:")
    print("  1. Player vs Player           (PvP)")
    print("  2. Player vs AI               (PvAI — 10 adaptive & classical agents)")
    print("  3. AI vs AI                   (AIvAI)")
    print("  4. Axelrod Round-Robin        (10×10 AI Tournament)")
    print("  5. Evolutionary Simulation    (Replicator Dynamics)")
    while True:
        choice = input("Enter mode (1/2/3/4/5): ").strip()
        if choice in {m.value for m in GameMode}:
            return GameMode(choice)
        print("Invalid selection. Please enter 1, 2, 3, 4, or 5.")


def prompt_move(player_label: str, hidden: bool = False) -> Move:
    prompt = f"{player_label} — Choose [D]efect (قیچی) or [C]ooperate (کاغذ): "
    while True:
        raw = getpass.getpass(prompt) if (hidden and sys.stdin.isatty()) else input(prompt)
        try:
            return Move.parse(raw)
        except ValueError:
            print("Invalid move. Please enter 'D' (Defect) or 'C' (Cooperate).")


def format_move(move: Move, color: Ansi) -> str:
    if move == Move.COOPERATE:
        return color.wrap("C (Cooperate)", Ansi.GREEN)
    return color.wrap("D (Defect)   ", Ansi.RED)


def render_scoreboard(summary: ScoreSummary, color: Ansi, show_all_rounds: bool = True) -> None:
    print()
    print(color.wrap("-" * 74, Ansi.CYAN))
    print(
        color.wrap(
            f"{'Game':<6} {'Round':<6} {'Player 1':<15} {'Player 2':<15} {'Pts':<7} {'Winner':<10} {'Note'}",
            Ansi.BOLD,
        )
    )
    print(color.wrap("-" * 74, Ansi.CYAN))

    rows = summary.history if show_all_rounds else summary.history[-12:]
    for r in rows:
        pts = f"{r.player1_score} - {r.player2_score}"
        winner_color = (
            Ansi.GREEN if r.winner == "Player 1"
            else Ansi.MAGENTA if r.winner == "Player 2"
            else Ansi.YELLOW
        )
        note = color.wrap("[NOISE]", Ansi.YELLOW) if r.noise_triggered else ""
        print(
            f"{r.game_number:<6} {r.round_number:<6} "
            f"{format_move(r.player1_move, color)}  {format_move(r.player2_move, color)}  "
            f"{pts:<7} {color.wrap(r.winner, winner_color):<10} {note}"
        )

    print(color.wrap("-" * 74, Ansi.CYAN))
    print(
        f"Total Score  →  "
        f"{color.wrap(f'Player 1: {summary.player1_total}', Ansi.GREEN, Ansi.BOLD)}  |  "
        f"{color.wrap(f'Player 2: {summary.player2_total}', Ansi.MAGENTA, Ansi.BOLD)}  |  "
        f"Coop: {summary.player1_coop_rate*100:.0f}% / {summary.player2_coop_rate*100:.0f}%"
    )
    lead = (
        f"Overall Leader: {summary.overall_winner}"
        if summary.overall_winner != "Draw"
        else "Match Status: Tied!"
    )
    print(color.wrap(lead, Ansi.YELLOW, Ansi.BOLD))
    print(color.wrap("-" * 74, Ansi.CYAN))


def render_tournament_cli(rounds: int, noise: float, seed: int, color: Ansi) -> None:
    res = run_tournament(rounds_per_match=rounds, noise=noise, seed=seed)
    print(color.wrap(f"Axelrod Round-Robin Tournament — {rounds} rounds/match | Noise: {noise*100:.0f}%", Ansi.BOLD))
    print(color.wrap("-" * 82, Ansi.CYAN))
    print(
        color.wrap(
            f"{'#':<4} {'Strategy':<28} {'Category':<22} {'Score':<8} {'Avg/R':<7} {'Coop%':<7} {'W/D/L'}",
            Ansi.BOLD,
        )
    )
    print(color.wrap("-" * 82, Ansi.CYAN))
    for e in res.entries:
        rank_col = Ansi.GREEN if e.rank <= 3 else Ansi.CYAN
        wdl = f"{e.wins}/{e.draws}/{e.losses}"
        print(
            f"{color.wrap(str(e.rank), rank_col, Ansi.BOLD):<4} "
            f"{e.name:<28} {e.category:<22} {e.total_score:<8} "
            f"{e.avg_per_round:<7.2f} {e.cooperation_rate:<6.1f}% {wdl}"
        )
    print(color.wrap("-" * 82, Ansi.CYAN))


def render_evolution_cli(generations: int, rounds: int, noise: float, seed: int, color: Ansi) -> None:
    res = run_evolution(generations=generations, rounds_per_match=rounds, noise=noise, seed=seed)
    print(color.wrap(f"Evolutionary Replicator Dynamics — {generations} generations | Noise: {noise*100:.0f}%", Ansi.BOLD))
    print(color.wrap("-" * 74, Ansi.CYAN))
    for sid, share in res.final_ranking:
        bar_len = int(share / 2.5)
        bar = color.wrap("█" * bar_len, Ansi.GREEN if share >= 15 else Ansi.CYAN)
        print(f"{res.strategy_names[sid]:<30} {share:>5.1f}%  {bar}")
    print(color.wrap("-" * 74, Ansi.CYAN))


def resolve_strategy(name: str | None, rng: random.Random) -> Strategy:
    if name and name in STRATEGIES:
        return STRATEGIES[name]
    return pick_random_strategy(rng)


def run_match(
    config: GameConfig,
    color: Ansi,
    logger: MatchLogger | None = None,
    strategy1_name: str | None = None,
    strategy2_name: str | None = None,
    interactive_pause: bool = True,
    clear_between_rounds: bool = False,
    seed: int | None = None,
) -> ScoreSummary:
    rng = random.Random(seed)
    engine = GameEngine(config, rng=rng)

    s1 = resolve_strategy(strategy1_name, rng)
    s2 = resolve_strategy(strategy2_name, rng)
    agent1 = s1.create(random.Random(rng.randint(0, 10**9)))
    agent2 = s2.create(random.Random(rng.randint(0, 10**9)))

    print(
        color.wrap(
            f"Mode: {config.mode.label} | Games: {config.games} | Rounds/Game: {config.rounds_per_game} | Noise: {config.noise*100:.0f}%",
            Ansi.BOLD,
        )
    )
    if config.mode == GameMode.PVAI:
        print(f"AI Opponent: {color.wrap(s2.name, Ansi.MAGENTA)} ({s2.category}) — {s2.description}")
    elif config.mode == GameMode.AIVAI:
        print(f"AI 1: {color.wrap(s1.name, Ansi.GREEN)} ({s1.category})")
        print(f"AI 2: {color.wrap(s2.name, Ansi.MAGENTA)} ({s2.category})")

    for game_num in range(1, config.games + 1):
        engine.reset_game_history()
        agent1.reset()
        agent2.reset()
        if config.mode != GameMode.AIVAI or interactive_pause:
            print(color.wrap(f"\n================ Game {game_num} of {config.games} ================", Ansi.CYAN, Ansi.BOLD))

        for round_num in range(1, config.rounds_per_game + 1):
            if config.mode == GameMode.PVP:
                p1_move = prompt_move("Player 1", hidden=True)
                p2_move = prompt_move("Player 2", hidden=True)
                result = engine.play_round(game_num, round_num, p1_move, p2_move)
            elif config.mode == GameMode.PVAI:
                p2_move = engine.choose_ai_move(agent2, for_player=2)
                p1_move = prompt_move("Player 1", hidden=False)
                print(f"AI played: {format_move(p2_move, color)}")
                result = engine.play_round(game_num, round_num, p1_move, p2_move, agent2=agent2)
            else:
                p1_move = engine.choose_ai_move(agent1, for_player=1)
                p2_move = engine.choose_ai_move(agent2, for_player=2)
                result = engine.play_round(game_num, round_num, p1_move, p2_move, agent1=agent1, agent2=agent2)

            if logger:
                logger.log_round_winner(result)

            if clear_between_rounds:
                clear_screen(True)
                print_banner(color)

            if config.mode != GameMode.AIVAI or interactive_pause:
                render_scoreboard(engine.summary, color, show_all_rounds=True)
                if interactive_pause and not (game_num == config.games and round_num == config.rounds_per_game):
                    input("Press Enter for next round...")

    if config.mode == GameMode.AIVAI and not interactive_pause:
        render_scoreboard(engine.summary, color, show_all_rounds=True)

    if config.mode in {GameMode.PVAI, GameMode.AIVAI}:
        print(color.wrap("AI Telemetry:", Ansi.DIM), agent2.inspect_state())

    if logger:
        logger.log_match_summary(config, engine.summary)

    return engine.summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dc-play",
        description="DC-PLAY v3.0: Adaptive AI & Iterated Prisoner's Dilemma Lab (CLI + Web Arena).",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Launch the interactive local Web Game Theory Lab UI.",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host for --web server (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=8765, help="Port for --web server (default: 8765).")
    parser.add_argument(
        "--mode",
        choices=["pvp", "pvai", "aivai", "tournament", "evolve"],
        help="Run a specific mode directly.",
    )
    parser.add_argument("--games", type=int, help="Number of games in a match.")
    parser.add_argument("--rounds", type=int, help="Number of rounds per game / tournament match.")
    parser.add_argument("--generations", type=int, default=30, help="Generations for evolutionary dynamics.")
    parser.add_argument("--noise", type=float, default=0.0, help="Move-flip noise probability (0.0 to 0.5).")
    parser.add_argument("--ai1", choices=list(STRATEGIES.keys()), help="Strategy ID for AI 1.")
    parser.add_argument("--ai2", choices=list(STRATEGIES.keys()), help="Strategy ID for AI 2.")
    parser.add_argument("--list-agents", action="store_true", help="List all 10 available AI agents and exit.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducible runs.")
    parser.add_argument("--no-pause", action="store_true", help="Skip pauses between rounds.")
    parser.add_argument("--no-clear", action="store_true", help="Do not clear terminal between rounds.")
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI color output.")
    parser.add_argument("--log-dir", type=Path, default=Path("logs"), help="Directory for match logs.")
    parser.add_argument("--no-log", action="store_true", help="Disable writing logs to disk.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.web:
        serve_web(host=args.host, port=args.port)
        return 0

    use_color = (not args.no_color) and (sys.stdout.isatty() or os.environ.get("FORCE_COLOR") == "1")
    color = Ansi(use_color)

    if args.list_agents:
        print_banner(color)
        for s in STRATEGIES.values():
            print(f"  • {color.wrap(s.id, Ansi.CYAN, Ansi.BOLD):<20} [{s.category}] — {s.description}")
        return 0

    logger = None if args.no_log else MatchLogger(args.log_dir)
    mode_map = {
        "pvp": GameMode.PVP,
        "pvai": GameMode.PVAI,
        "aivai": GameMode.AIVAI,
        "tournament": GameMode.TOURNAMENT,
        "evolve": GameMode.EVOLVE,
    }

    try:
        while True:
            print_banner(color)
            mode = mode_map[args.mode] if args.mode else prompt_mode()

            if mode == GameMode.TOURNAMENT:
                render_tournament_cli(rounds=args.rounds or 35, noise=args.noise, seed=args.seed, color=color)
            elif mode == GameMode.EVOLVE:
                render_evolution_cli(
                    generations=args.generations,
                    rounds=args.rounds or 25,
                    noise=args.noise,
                    seed=args.seed,
                    color=color,
                )
            else:
                if args.games is not None and args.rounds is not None:
                    games, rounds = args.games, args.rounds
                else:
                    default_games = random.randint(3, 6)
                    default_rounds = random.randint(3, 6)
                    use_default = prompt_yes_no(
                        f"Use random match settings ({default_games} games × {default_rounds} rounds)? [Y/n]: ",
                        default=True,
                    )
                    if use_default:
                        games, rounds = default_games, default_rounds
                    else:
                        games = prompt_int("Enter number of games (1-50): ", 1, 50)
                        rounds = prompt_int("Enter rounds per game (1-50): ", 1, 50)

                config = GameConfig(games=games, rounds_per_game=rounds, mode=mode, noise=args.noise)
                run_match(
                    config=config,
                    color=color,
                    logger=logger,
                    strategy1_name=args.ai1,
                    strategy2_name=args.ai2,
                    interactive_pause=not args.no_pause,
                    clear_between_rounds=not args.no_clear and not args.no_pause,
                    seed=args.seed,
                )

            print("\nThank you for using DC-PLAY Lab!")
            if args.mode is not None or not prompt_yes_no("Run another session? [y/N]: ", default=False):
                break
    except KeyboardInterrupt:
        print("\nInterrupted. Goodbye!")
        return 130
    except EOFError:
        return 0

    return 0
