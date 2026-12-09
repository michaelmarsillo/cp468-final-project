"""Testing and evaluation for the Connect 4 agents.

Runs the experiments the project asks for and saves the results:

  1. Search comparison (scalability)
     Minimax vs alpha-beta vs expectiminimax on several board sizes and
     search depths. For each one it records the time per move, the number of
     nodes visited, the branches alpha-beta skipped, and checks that minimax
     and alpha-beta pick the same move (they should: pruning never changes
     the answer, only the work).

  2. Match play (success rate)
     Each algorithm plays full games against an opponent (a random player by
     default, and the Gemini agent when --gemini-games is set). It records
     wins, losses and draws, and the average time and nodes per move.

Results are written to the results/ folder:
  search_results.csv, match_results.csv, and charts (PNG) if matplotlib is installed.

Examples:
  python benchmark.py                              # everything except Gemini
  python benchmark.py --quick                      # small fast run to check it works
  python benchmark.py --gemini-games 4             # also play 4 games per algorithm vs Gemini
  python benchmark.py --sizes 4x4 5x5 6x7 --depths 1 2 3 4 5 6
"""
import argparse
import csv
import random
import statistics
import time
from pathlib import Path

import expectiminimax
from chance import random_drop
from game import check_win, create_board, drop_piece, get_valid_moves, is_draw
from search import choose_move

SEARCH_AGENTS = ("minimax", "alpha-beta", "expectiminimax")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def parse_size(text):
    """Turn '5x5' into (5, 5). Connect 4 needs at least 4 rows and 4 columns."""
    try:
        rows, columns = (int(part) for part in text.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"board size must look like 6x7, not {text!r}")
    if rows < 4 or columns < 4:
        raise argparse.ArgumentTypeError(
            f"{text}: Connect 4 needs at least 4x4 (nobody can get four in a row on a smaller board)"
        )
    return rows, columns


def size_name(rows, columns):
    return f"{rows}x{columns}"


def player_to_move(board):
    """Player 1 moves when both players have the same number of discs."""
    ones = sum(row.count(1) for row in board)
    twos = sum(row.count(2) for row in board)
    return 1 if ones == twos else 2


def random_position(rows, columns, moves, rng):
    """Play `moves` random discs, starting again if someone wins on the way.

    These give the search benchmark realistic mid-game positions instead of
    only the empty board.
    """
    while True:
        board = create_board(rows, columns)
        player = 1
        for _ in range(moves):
            board = drop_piece(board, rng.choice(get_valid_moves(board)), player)
            if check_win(board, player):
                break
            player = 3 - player
        else:
            if get_valid_moves(board):
                return board


def run_search(agent, board, player, depth, slip):
    """Run one search and return (column, nodes, skipped_branches, milliseconds)."""
    started = time.perf_counter()
    if agent == "expectiminimax":
        result = expectiminimax.choose_move(board, player, depth, slip=slip)
        skipped = 0
    else:
        result = choose_move(board, player, depth, prune=agent == "alpha-beta")
        skipped = result.skipped_branches
    elapsed_ms = (time.perf_counter() - started) * 1000
    return result.column, result.nodes, skipped, elapsed_ms


def print_table(title, headers, rows):
    widths = [max(len(str(h)), *(len(str(r[i])) for r in rows)) for i, h in enumerate(headers)]
    print(f"\n{title}")
    print("  ".join(str(h).ljust(w) for h, w in zip(headers, widths)))
    print("  ".join("-" * w for w in widths))
    for row in rows:
        print("  ".join(str(v).ljust(w) for v, w in zip(row, widths)))


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {path}")


# ---------------------------------------------------------------------------
# Experiment 1: search comparison across board sizes and depths
# ---------------------------------------------------------------------------

def search_benchmark(sizes, depths, positions, slip, max_seconds, expecti_max_depth, rng):
    results = []

    for rows, columns in sizes:
        # The same test positions are used for every agent and depth, so the
        # numbers are a fair comparison. The first one is always the empty board.
        boards = [create_board(rows, columns)]
        boards += [random_position(rows, columns, rng.randint(2, 6), rng) for _ in range(positions - 1)]
        too_slow = set()

        for depth in depths:
            chosen = {}
            for agent in SEARCH_AGENTS:
                if agent in too_slow or (agent == "expectiminimax" and depth > expecti_max_depth):
                    continue

                nodes, skipped, times, columns_chosen = [], [], [], []
                for board in boards:
                    column, n, s, ms = run_search(agent, board, player_to_move(board), depth, slip)
                    columns_chosen.append(column)
                    nodes.append(n)
                    skipped.append(s)
                    times.append(ms)
                chosen[agent] = columns_chosen

                results.append({
                    "board": size_name(rows, columns),
                    "depth": depth,
                    "agent": agent,
                    "positions": len(boards),
                    "avg_nodes": round(statistics.mean(nodes), 1),
                    "max_nodes": max(nodes),
                    "avg_ms": round(statistics.mean(times), 2),
                    "max_ms": round(max(times), 2),
                    "avg_skipped_branches": round(statistics.mean(skipped), 1),
                    "slip": slip if agent == "expectiminimax" else 0,
                })

                # Skip deeper searches for this agent once a move takes too long.
                if statistics.mean(times) / 1000 > max_seconds:
                    too_slow.add(agent)
                    print(f"  {agent} on {size_name(rows, columns)} took over {max_seconds}s per move "
                          f"at depth {depth}; skipping deeper depths for it.")

            if "minimax" in chosen and "alpha-beta" in chosen:
                same = sum(a == b for a, b in zip(chosen["minimax"], chosen["alpha-beta"]))
                # The last batch of rows belongs to this board size and depth.
                for row in results[-len(chosen):]:
                    if row["agent"] in ("minimax", "alpha-beta"):
                        row["minimax_alpha_beta_same_move"] = f"{same}/{len(boards)}"
            print(f"  finished {size_name(rows, columns)} depth {depth}")

    for row in results:
        row.setdefault("minimax_alpha_beta_same_move", "")

    # Add how much work alpha-beta saved compared with plain minimax.
    lookup = {(r["board"], r["depth"], r["agent"]): r for r in results}
    for row in results:
        minimax = lookup.get((row["board"], row["depth"], "minimax"))
        if row["agent"] == "alpha-beta" and minimax:
            row["nodes_saved_vs_minimax_pct"] = round(100 * (1 - row["avg_nodes"] / minimax["avg_nodes"]), 1)
            row["speedup_vs_minimax"] = round(minimax["avg_ms"] / row["avg_ms"], 2) if row["avg_ms"] else ""
        else:
            row["nodes_saved_vs_minimax_pct"] = ""
            row["speedup_vs_minimax"] = ""
    return results


# ---------------------------------------------------------------------------
# Experiment 2: full games, win / loss / draw
# ---------------------------------------------------------------------------

def make_agent(name, depth, expecti_depth, slip, gemini, gemini_delay, rng):
    """Return a function (board, player) -> (column, nodes) for the named agent."""
    if name == "random":
        return lambda board, player: (rng.choice(get_valid_moves(board)), 0)
    if name == "gemini":
        def gemini_move(board, player):
            if gemini_delay:
                time.sleep(gemini_delay)     # stay under the free tier's requests-per-minute limit
            # Gemini doesn't visit any nodes in our local game tree.
            return gemini.choose_move(board, player, slip).column, 0
        return gemini_move
    if name == "expectiminimax":
        def expecti_move(board, player):
            result = expectiminimax.choose_move(board, player, expecti_depth, slip=slip)
            return result.column, result.nodes
        return expecti_move

    def minimax_move(board, player):
        result = choose_move(board, player, depth, prune=name == "alpha-beta")
        return result.column, result.nodes
    return minimax_move


def play_game(agents, rows, columns, slip, rng):
    """Play one game. agents[1] moves first. Returns the winner (0 = draw) and per-agent stats."""
    board = create_board(rows, columns)
    player = 1
    stats = {1: {"moves": 0, "nodes": 0, "ms": 0.0}, 2: {"moves": 0, "nodes": 0, "ms": 0.0}}

    while True:
        started = time.perf_counter()
        column, nodes = agents[player](board, player)
        stats[player]["ms"] += (time.perf_counter() - started) * 1000
        stats[player]["nodes"] += nodes
        stats[player]["moves"] += 1

        if slip > 0:
            column = random_drop(board, column, slip, rng)
        board = drop_piece(board, column, player)

        if check_win(board, player):
            return player, stats
        if is_draw(board):
            return 0, stats
        player = 3 - player


def match_benchmark(matchups, games, rows, columns, depth, expecti_depth, gemini, gemini_delay, rng):
    results = []
    for agent_name, opponent_name, slip in matchups:
        # Both sides search the same number of moves ahead, so a search-vs-search
        # game compares the algorithms, not the depths.
        agent_depth = expecti_depth if agent_name == "expectiminimax" else depth
        agent = make_agent(agent_name, agent_depth, expecti_depth, slip, gemini, gemini_delay, rng)
        opponent = make_agent(opponent_name, agent_depth, expecti_depth, slip, gemini, gemini_delay, rng)
        wins = losses = draws = 0
        moves = nodes = 0
        ms = 0.0

        for game_number in range(games):
            # Take turns going first so neither side gets the first-move advantage every game.
            agent_side = 1 if game_number % 2 == 0 else 2
            agents = {agent_side: agent, 3 - agent_side: opponent}
            winner, stats = play_game(agents, rows, columns, slip, rng)
            if winner == agent_side:
                wins += 1
            elif winner == 0:
                draws += 1
            else:
                losses += 1
            moves += stats[agent_side]["moves"]
            nodes += stats[agent_side]["nodes"]
            ms += stats[agent_side]["ms"]

        results.append({
            "board": size_name(rows, columns),
            "agent": agent_name,
            "opponent": opponent_name,
            "games": games,
            "wins": wins,
            "losses": losses,
            "draws": draws,
            "win_rate_pct": round(100 * wins / games, 1),
            "agent_avg_ms_per_move": round(ms / moves, 2),
            "agent_avg_nodes_per_move": round(nodes / moves, 1),
            "depth": agent_depth,
            "slip": slip,
        })
        print(f"  {agent_name} vs {opponent_name}: {wins}W {losses}L {draws}D")
    return results


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------

def make_charts(search_results, match_results, out_dir):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed, so no charts were made (pip install matplotlib). "
              "The CSV files can be charted in Excel instead.")
        return

    boards = list(dict.fromkeys(r["board"] for r in search_results))
    for metric, label, filename in () if not boards else (
        ("avg_nodes", "Nodes visited per move (log scale)", "nodes_vs_depth.png"),
        ("avg_ms", "Time per move in ms (log scale)", "time_vs_depth.png"),
    ):
        fig, axes = plt.subplots(1, len(boards), figsize=(4.5 * len(boards), 4), squeeze=False)
        for ax, board in zip(axes[0], boards):
            for agent in SEARCH_AGENTS:
                points = [(r["depth"], r[metric]) for r in search_results
                          if r["board"] == board and r["agent"] == agent and r[metric] > 0]
                if points:
                    ax.plot(*zip(*points), marker="o", label=agent)
            ax.set_yscale("log")
            ax.set_title(f"{board} board")
            ax.set_xlabel("Search depth")
            ax.set_xticks(sorted({r["depth"] for r in search_results if r["board"] == board}))
            ax.grid(True, alpha=0.3)
        axes[0][0].set_ylabel(label)
        axes[0][0].legend()
        fig.tight_layout()
        fig.savefig(out_dir / filename, dpi=150)
        plt.close(fig)
        print(f"Saved {out_dir / filename}")

    # Nodes at the deepest depth both minimax and alpha-beta reached, by board size.
    bars = []
    for board in boards:
        rows = [r for r in search_results if r["board"] == board and r["agent"] in ("minimax", "alpha-beta")]
        common = {r["depth"] for r in rows if r["agent"] == "minimax"} & {r["depth"] for r in rows if r["agent"] == "alpha-beta"}
        if common:
            depth = max(common)
            values = {r["agent"]: r["avg_nodes"] for r in rows if r["depth"] == depth}
            bars.append((f"{board}\n(depth {depth})", values["minimax"], values["alpha-beta"]))
    if bars:
        fig, ax = plt.subplots(figsize=(1.8 * len(bars) + 3, 4))
        x = range(len(bars))
        ax.bar([i - 0.2 for i in x], [b[1] for b in bars], width=0.4, label="minimax")
        ax.bar([i + 0.2 for i in x], [b[2] for b in bars], width=0.4, label="alpha-beta")
        ax.set_xticks(list(x), [b[0] for b in bars])
        ax.set_ylabel("Nodes visited per move")
        ax.set_title("Minimax vs alpha-beta by board size")
        ax.legend()
        fig.tight_layout()
        fig.savefig(out_dir / "scalability_by_board.png", dpi=150)
        plt.close(fig)
        print(f"Saved {out_dir / 'scalability_by_board.png'}")

    if match_results:
        labels = [f"{r['agent']} vs {r['opponent']}" + (f" (slip {r['slip']})" if r["slip"] else "")
                  for r in match_results]
        wins = [100 * r["wins"] / r["games"] for r in match_results]
        draws = [100 * r["draws"] / r["games"] for r in match_results]
        losses = [100 * r["losses"] / r["games"] for r in match_results]
        fig, ax = plt.subplots(figsize=(8, 0.6 * len(labels) + 1.5))
        ax.barh(labels, wins, label="win", color="#2e7d32")
        ax.barh(labels, draws, left=wins, label="draw", color="#9e9e9e")
        ax.barh(labels, losses, left=[w + d for w, d in zip(wins, draws)], label="loss", color="#c62828")
        ax.set_xlabel("% of games")
        ax.set_xlim(0, 100)
        ax.set_title("Match results")
        ax.invert_yaxis()
        ax.legend(loc="lower right")
        fig.tight_layout()
        fig.savefig(out_dir / "win_rates.png", dpi=150)
        plt.close(fig)
        print(f"Saved {out_dir / 'win_rates.png'}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Benchmark the Connect 4 agents.")
    parser.add_argument("--sizes", nargs="+", type=parse_size, default=None,
                        help="Board sizes to test, e.g. 4x4 5x5 6x7 (default: 4x4 5x5 6x7)")
    parser.add_argument("--depths", nargs="+", type=int, default=None,
                        help="Search depths to test (default: 1 2 3 4 5)")
    parser.add_argument("--positions", type=int, default=10,
                        help="Test positions per board size: the empty board plus random openings (default: 10)")
    parser.add_argument("--max-seconds", type=float, default=5.0,
                        help="Stop going deeper for an agent once a move averages more than this (default: 5)")
    parser.add_argument("--expecti-max-depth", type=int, default=4,
                        help="Deepest depth to try for expectiminimax, which grows fastest (default: 4)")
    parser.add_argument("--games", type=int, default=20, help="Games per matchup against the random player (default: 20)")
    parser.add_argument("--match-board", type=parse_size, default=(6, 7), help="Board for match play (default: 6x7)")
    parser.add_argument("--match-depth", type=int, default=4, help="Minimax/alpha-beta depth in match play (default: 4)")
    parser.add_argument("--expecti-depth", type=int, default=3, help="Expectiminimax depth in match play (default: 3)")
    parser.add_argument("--slip", type=float, default=0.2,
                        help="Slip chance used for expectiminimax and the chance games (default: 0.2)")
    parser.add_argument("--gemini-games", type=int, default=0,
                        help="Games per algorithm against Gemini (default: 0 = skip; needs an API key)")
    parser.add_argument("--gemini-delay", type=float, default=4.0,
                        help="Seconds to wait before each Gemini call, for free-tier rate limits (default: 4)")
    parser.add_argument("--skip-search", action="store_true", help="Skip the search comparison")
    parser.add_argument("--skip-matches", action="store_true", help="Skip match play")
    parser.add_argument("--quick", action="store_true", help="Small, fast run to check everything works")
    parser.add_argument("--seed", type=int, default=468, help="Random seed so results can be reproduced (default: 468)")
    parser.add_argument("--out", default="results", help="Folder for the CSV files and charts (default: results)")
    args = parser.parse_args()

    if args.quick:
        args.sizes = args.sizes or [(4, 4), (5, 5), (6, 7)]
        args.depths = args.depths or [1, 2, 3]
        args.positions = min(args.positions, 3)
        args.games = min(args.games, 4)
        args.expecti_max_depth = min(args.expecti_max_depth, 2)
        args.expecti_depth = min(args.expecti_depth, 2)
        args.match_depth = min(args.match_depth, 3)
    sizes = args.sizes or [(4, 4), (5, 5), (6, 7)]
    depths = sorted(set(args.depths or [1, 2, 3, 4, 5]))
    if min(depths) < 1:
        parser.error("depths must be at least 1")
    if not 0 <= args.slip < 1:
        parser.error("--slip must be at least 0 and below 1")

    rng = random.Random(args.seed)
    out_dir = Path(args.out)
    out_dir.mkdir(exist_ok=True)
    search_results, match_results = [], []

    if not args.skip_search:
        print("Experiment 1: search comparison")
        search_results = search_benchmark(sizes, depths, args.positions, args.slip,
                                          args.max_seconds, args.expecti_max_depth, rng)
        write_csv(out_dir / "search_results.csv", search_results)
        print_table(
            "Search comparison (averages per move)",
            ["board", "depth", "agent", "avg_nodes", "avg_ms", "saved %", "same move"],
            [[r["board"], r["depth"], r["agent"], r["avg_nodes"], r["avg_ms"],
              r["nodes_saved_vs_minimax_pct"], r["minimax_alpha_beta_same_move"]] for r in search_results],
        )

    if not args.skip_matches:
        rows, columns = args.match_board
        print(f"\nExperiment 2: match play on {size_name(rows, columns)}")
        matchups = [
            ("minimax", "random", 0.0),
            ("alpha-beta", "random", 0.0),
            ("expectiminimax", "random", args.slip),
            # With slippery drops, does planning for chance beat ignoring it?
            ("expectiminimax", "alpha-beta", args.slip),
        ]
        match_results = match_benchmark(matchups, args.games, rows, columns, args.match_depth,
                                        args.expecti_depth, None, 0, rng)

        if args.gemini_games > 0:
            if (rows, columns) != (6, 7):
                print("Note: gemini_agent.py tells Gemini the board is 6x7, so Gemini games use 6x7.")
            from gemini_agent import GeminiAgent
            gemini = GeminiAgent()
            gemini_matchups = [
                ("minimax", "gemini", 0.0),
                ("alpha-beta", "gemini", 0.0),
                ("expectiminimax", "gemini", args.slip),
            ]
            print(f"Playing against Gemini ({args.gemini_games} games each, this can take a while)...")
            match_results += match_benchmark(gemini_matchups, args.gemini_games, 6, 7, args.match_depth,
                                             args.expecti_depth, gemini, args.gemini_delay, rng)

        write_csv(out_dir / "match_results.csv", match_results)
        print_table(
            "Match results",
            ["agent", "opponent", "slip", "W", "L", "D", "win %", "ms/move", "nodes/move"],
            [[r["agent"], r["opponent"], r["slip"], r["wins"], r["losses"], r["draws"],
              r["win_rate_pct"], r["agent_avg_ms_per_move"], r["agent_avg_nodes_per_move"]]
             for r in match_results],
        )

    if search_results or match_results:
        make_charts(search_results, match_results, out_dir)


if __name__ == "__main__":
    main()
