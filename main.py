import argparse
import random
from time import perf_counter

from game import create_board, get_valid_moves, drop_piece
from game import check_win, is_draw, print_board
from search import choose_move

AGENT_LABELS = {
    "minimax": "Plain minimax",
    "alpha-beta": "Minimax with alpha-beta pruning",
    "random": "Random",
}


def select_agent(prompt, default):
    choices = {str(number): agent for number, agent in enumerate(AGENT_LABELS, start=1)}
    print()
    for number, agent in choices.items():
        print(f"{number}. {AGENT_LABELS[agent]}")

    while True:
        choice = input(f"{prompt} [Enter for {AGENT_LABELS[default]}]: ").strip()
        if not choice:
            return default
        if choice in choices:
            return choices[choice]
        print("Choose one of the listed numbers.")


parser = argparse.ArgumentParser(description="Play Connect 4 in the terminal.")
parser.add_argument("--player-one", choices=AGENT_LABELS, help="Preselect the Player 1 agent in AI vs AI")
parser.add_argument("--player-two", choices=AGENT_LABELS, help="Preselect the Player 2 agent")
parser.add_argument("--depth", type=int, default=4, help="Search depth in disc drops (default: 4)")
parser.add_argument(
    "--show-pruning", action=argparse.BooleanOptionalAction,
    help="Preselect whether to show up to five cutoffs per alpha-beta move",
)
args = parser.parse_args()
if args.depth < 1:
    parser.error("--depth must be at least 1")

print("Connect 4")
print("1. Human vs AI")
print("2. AI vs AI")

mode = input("Choose a game mode: ")

while mode not in ["1", "2"]:
    print("Invalid mode")
    mode = input("Choose a game mode: ")

player_one_agent = None
if mode == "2":
    player_one_agent = args.player_one or select_agent("Choose an agent for Player 1", "minimax")

player_two_prompt = "Choose your AI opponent" if mode == "1" else "Choose an agent for Player 2"
player_two_agent = args.player_two or select_agent(player_two_prompt, "alpha-beta")

show_pruning = args.show_pruning
if "alpha-beta" in (player_one_agent, player_two_agent):
    while show_pruning is None:
        answer = input("Show pruned branches? [y/N]: ").strip().lower()
        if answer in ("y", "yes"):
            show_pruning = True
        elif answer in ("", "n", "no"):
            show_pruning = False
        else:
            print("Enter y or n.")

board = create_board()
player = 1

while True:
    print_board(board)
    print("Player", player)

    if mode == "1" and player == 1:
        try:
            column = int(input("Choose a column: "))
        except ValueError:
            print("Enter a number")
            continue

        if column not in get_valid_moves(board):
            print("Invalid move")
            continue
    else:
        agent = player_one_agent if player == 1 else player_two_agent
        label = AGENT_LABELS[agent]
        if agent == "random":
            column = random.choice(get_valid_moves(board))
            print(f"{label} chose column: {column}")
        else:
            started = perf_counter()
            result = choose_move(
                board, player, args.depth, prune=agent == "alpha-beta",
                trace_limit=5 if show_pruning else 0,
            )
            elapsed_ms = (perf_counter() - started) * 1000
            column = result.column
            print(f"{label} chose column: {column}")
            print(f"Nodes visited: {result.nodes} | Skipped branches: {result.skipped_branches} | {elapsed_ms:.1f} ms")
            for cutoff in result.cutoffs:
                path = " -> ".join(map(str, cutoff.path)) or "start"
                columns = ", ".join(map(str, cutoff.skipped_columns))
                print(f"  PRUNED after column path {path}: skipped {columns} (alpha={cutoff.alpha}, beta={cutoff.beta})")

    board = drop_piece(board, column, player)

    if check_win(board, player):
        print_board(board)
        print("Player", player, "wins!")
        break

    if is_draw(board):
        print_board(board)
        print("Draw!")
        break

    if player == 1:
        player = 2
    else:
        player = 1
