"""Interactive CLI runner and terminal UI for DC-PLAY."""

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
    """Clear terminal screen only when running interactively and clearing is enabled."""
    if enabled and sys.stdout.isatty():
        os.system("clear" if os.name == "posix" else "cls")


def print_banner(color: Ansi) -> None:
    """Display game header and payoff rules."""
    border = "=" * 62
    print(color.wrap(border, Ansi.CYAN, Ansi.BOLD))
    print(color.wrap("          DC-PLAY — Iterated Prisoner's Dilemma (D/C)         ", Ansi.CYAN, Ansi.BOLD))
    print(color.wrap("                    Author: github.com/eh3anm                 ", Ansi.DIM))
    print(color.wrap(border, Ansi.CYAN, Ansi.BOLD))
    print()
    print(color.wrap("Payoff Rules:", Ansi.YELLOW, Ansi.BOLD))
    print("  • Both Defect    (D vs D / قیچی-قیچی)  →  +1 pt each")
    print("  • Both Cooperate (C vs C / کاغذ-کاغذ)  →  +3 pts each")
    print("  • Mixed          (D vs C / قیچی-کاغذ)  →  +5 pts to D, 0 to C")
    print()


def prompt_int(prompt: str, min_value: int = 1, max_value: int = 100) -> int:
    """Safely prompt for a bounded integer."""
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
    """Prompt for a yes/no response."""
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
    """Prompt the user to choose PvP, PvAI, or AIvAI mode."""
    print("Select Game Mode:")
    print("  1. Player vs Player (PvP)")
    print("  2. Player vs AI     (PvAI)")
    print("  3. AI vs AI         (AIvAI)")
    while True:
        choice = input("Enter mode (1/2/3): ").strip()
        if choice in {m.value for m in GameMode}:
            return GameMode(choice)
        print("Invalid selection. Please enter 1, 2, or 3.")


def prompt_move(player_label: str, hidden: bool = False) -> Move:
    """Prompt a human player for a valid move (D or C)."""
    prompt = f"{player_label} — Choose [D]efect (قیچی) or [C]ooperate (کاغذ): "
    while True:
        raw = getpass.getpass(prompt) if (hidden and sys.stdin.isatty()) else input(prompt)
        try:
            return Move.parse(raw)
        except ValueError:
            print("Invalid move. Please enter 'D' (Defect) or 'C' (Cooperate).")


def format_move(move: Move, color: Ansi) -> str:
    """Colorized short label for a move."""
    if move == Move.COOPERATE:
        return color.wrap("C (Cooperate)", Ansi.GREEN)
    return color.wrap("D (Defect)   ", Ansi.RED)


def render_scoreboard(summary: ScoreSummary, color: Ansi, show_all_rounds: bool = True) -> None:
    """Print formatted round history table and cumulative totals."""
    print()
    print(color.wrap("-" * 68, Ansi.CYAN))
    print(
        color.wrap(
            f"{'Game':<6} {'Round':<6} {'Player 1':<15} {'Player 2':<15} {'Pts':<7} {'Winner':<10}",
            Ansi.BOLD,
        )
    )
    print(color.wrap("-" * 68, Ansi.CYAN))

    rows = summary.history if show_all_rounds else summary.history[-10:]
    for r in rows:
        pts = f"{r.player1_score} - {r.player2_score}"
        winner_color = (
            Ansi.GREEN if r.winner == "Player 1"
            else Ansi.MAGENTA if r.winner == "Player 2"
            else Ansi.YELLOW
        )
        print(
            f"{r.game_number:<6} {r.round_number:<6} "
            f"{format_move(r.player1_move, color)}  {format_move(r.player2_move, color)}  "
            f"{pts:<7} {color.wrap(r.winner, winner_color)}"
        )

    print(color.wrap("-" * 68, Ansi.CYAN))
    print(
        f"Total Score  →  "
        f"{color.wrap(f'Player 1: {summary.player1_total}', Ansi.GREEN, Ansi.BOLD)}  |  "
        f"{color.wrap(f'Player 2: {summary.player2_total}', Ansi.MAGENTA, Ansi.BOLD)}  |  "
        f"Wins: {summary.player1_wins} / {summary.player2_wins} (Draws: {summary.draws})"
    )
    lead = (
        f"Overall Leader: {summary.overall_winner}"
        if summary.overall_winner != "Draw"
        else "Match Status: Tied!"
    )
    print(color.wrap(lead, Ansi.YELLOW, Ansi.BOLD))
    print(color.wrap("-" * 68, Ansi.CYAN))


def resolve_strategy(name: str | None, rng: random.Random) -> Strategy:
    """Resolve a strategy by ID or pick randomly."""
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
    """Execute a complete multi-game match and return the ScoreSummary."""
    rng = random.Random(seed)
    engine = GameEngine(config)

    s1 = resolve_strategy(strategy1_name, rng)
    s2 = resolve_strategy(strategy2_name, rng)

    print(color.wrap(f"Mode: {config.mode.label} | Games: {config.games} | Rounds/Game: {config.rounds_per_game}", Ansi.BOLD))
    if config.mode == GameMode.PVAI:
        print(f"AI Opponent Strategy: {color.wrap(s2.name, Ansi.MAGENTA)} — {s2.description}")
    elif config.mode == GameMode.AIVAI:
        print(f"AI 1 Strategy: {color.wrap(s1.name, Ansi.GREEN)} — {s1.description}")
        print(f"AI 2 Strategy: {color.wrap(s2.name, Ansi.MAGENTA)} — {s2.description}")

    for game_num in range(1, config.games + 1):
        engine.reset_game_history()
        if config.mode != GameMode.AIVAI or interactive_pause:
            print(color.wrap(f"\n================ Game {game_num} of {config.games} ================", Ansi.CYAN, Ansi.BOLD))

        for round_num in range(1, config.rounds_per_game + 1):
            if config.mode == GameMode.PVP:
                p1_move = prompt_move("Player 1", hidden=True)
                p2_move = prompt_move("Player 2", hidden=True)
            elif config.mode == GameMode.PVAI:
                # AI decides strictly from previous rounds before seeing Player 1's current move
                p2_move = engine.choose_ai_move(s2.choose, for_player=2)
                p1_move = prompt_move("Player 1", hidden=False)
                print(f"AI played: {format_move(p2_move, color)}")
            else:
                p1_move = engine.choose_ai_move(s1.choose, for_player=1)
                p2_move = engine.choose_ai_move(s2.choose, for_player=2)

            result: RoundResult = engine.play_round(game_num, round_num, p1_move, p2_move)
            if logger:
                logger.log_round_winner(result)

            if clear_between_rounds:
                clear_screen(True)
                print_banner(color)

            if config.mode != GameMode.AIVAI or interactive_pause:
                render_scoreboard(engine.summary, color, show_all_rounds=True)
                if interactive_pause and not (
                    game_num == config.games and round_num == config.rounds_per_game
                ):
                    input("Press Enter for next round...")

    if config.mode == GameMode.AIVAI and not interactive_pause:
        render_scoreboard(engine.summary, color, show_all_rounds=True)

    if logger:
        logger.log_match_summary(config, engine.summary)

    return engine.summary


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="dc-play",
        description="DC-PLAY: Iterated Prisoner's Dilemma (Defect / Cooperate) terminal game.",
    )
    parser.add_argument(
        "--mode",
        choices=["pvp", "pvai", "aivai"],
        help="Game mode to run non-interactively (pvp, pvai, aivai).",
    )
    parser.add_argument("--games", type=int, help="Number of games in the match.")
    parser.add_argument("--rounds", type=int, help="Number of rounds per game.")
    parser.add_argument(
        "--ai1",
        choices=list(STRATEGIES.keys()),
        help="Strategy for AI 1 (used in AIvAI mode).",
    )
    parser.add_argument(
        "--ai2",
        choices=list(STRATEGIES.keys()),
        help="Strategy for AI 2 (used in PvAI and AIvAI modes).",
    )
    parser.add_argument("--seed", type=int, help="Random seed for reproducible simulations.")
    parser.add_argument(
        "--no-pause",
        action="store_true",
        help="Skip 'Press Enter to continue' pauses between rounds.",
    )
    parser.add_argument(
        "--no-clear",
        action="store_true",
        help="Do not clear the terminal between rounds.",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI color output.",
    )
    parser.add_argument(
        "--log-dir",
        type=Path,
        default=Path("logs"),
        help="Directory where match logs are stored (default: ./logs).",
    )
    parser.add_argument(
        "--no-log",
        action="store_true",
        help="Disable writing match logs to disk.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    use_color = (not args.no_color) and (sys.stdout.isatty() or os.environ.get("FORCE_COLOR") == "1")
    color = Ansi(use_color)
    logger = None if args.no_log else MatchLogger(args.log_dir)

    mode_map = {"pvp": GameMode.PVP, "pvai": GameMode.PVAI, "aivai": GameMode.AIVAI}

    try:
        while True:
            print_banner(color)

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

            mode = mode_map[args.mode] if args.mode else prompt_mode()
            config = GameConfig(games=games, rounds_per_game=rounds, mode=mode)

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

            print("\nThank you for playing DC-PLAY!")
            if args.mode is not None or not prompt_yes_no("Play another match? [y/N]: ", default=False):
                break
    except KeyboardInterrupt:
        print("\nGame interrupted. Goodbye!")
        return 130
    except EOFError:
        print("\nInput stream closed. Exiting.")
        return 0

    return 0
