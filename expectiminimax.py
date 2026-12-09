"""Expectiminimax for Connect 4 with slippery drops.

The game tree has three kinds of nodes:
  MAX node    - our turn: choose the column with the highest expected value.
  MIN node    - opponent's turn: choose the column with the lowest expected value.
  CHANCE node - after a column is chosen, the disc may slip. The value is the
                probability-weighted average of every place it could land.

So one disc drop is: MAX/MIN picks a column -> CHANCE node -> next player.

It reuses the window heuristic from search.py so its scores can be compared
directly with the minimax and alpha-beta agents.
"""
from dataclasses import dataclass
from math import inf

from chance import drop_outcomes
from game import check_win, drop_piece, get_valid_moves
from search import WINDOW_SCORES, _evaluate, _windows


@dataclass(frozen=True)
class ExpectiResult:
    column: int | None
    score: float
    nodes: int          # every node visited (max, min, chance)
    chance_nodes: int   # how many of those were chance nodes


def choose_move(board, player, depth=4, *, slip=0.2):
    """Search up to `depth` disc drops and return the best column to aim at."""
    if player not in (1, 2):
        raise ValueError("Invalid player")
    if depth < 1:
        raise ValueError("Search depth must be at least 1")

    opponent = 3 - player
    columns = len(board[0])
    windows = tuple(_windows(len(board), columns))
    # A finished game must outweigh any heuristic score (same idea as search.py).
    win_score = len(windows) * max(WINDOW_SCORES) + 1
    nodes = 0
    chance_nodes = 0

    def decision_node(position, turn, remaining):
        """MAX node when turn == player, MIN node otherwise."""
        nonlocal nodes
        nodes += 1

        # Terminal states: the sooner a win (or the later a loss), the better.
        if check_win(position, player):
            return win_score + remaining, None
        if check_win(position, opponent):
            return -win_score - remaining, None

        moves = get_valid_moves(position)
        if not moves:
            return 0, None                     # draw
        if remaining == 0:
            return _evaluate(position, windows, player, opponent), None

        # Centre-first order, same as search.py, so ties break the same way.
        moves.sort(key=lambda column: abs(2 * column - (columns - 1)))
        maximizing = turn == player
        best_score = -inf if maximizing else inf
        best_column = None

        for column in moves:
            score = chance_node(position, column, turn, remaining)
            if (maximizing and score > best_score) or (not maximizing and score < best_score):
                best_score, best_column = score, column

        return best_score, best_column

    def chance_node(position, aimed_column, turn, remaining):
        """Expected value of aiming at a column, averaged over where it may land."""
        nonlocal nodes, chance_nodes
        nodes += 1
        chance_nodes += 1

        expected = 0.0
        for probability, landed_column in drop_outcomes(position, aimed_column, slip):
            child = drop_piece(position, landed_column, turn)
            # Count a ply after the disc lands and the turn passes.
            value, _ = decision_node(child, 3 - turn, remaining - 1)
            expected += probability * value
        return expected

    score, column = decision_node(board, player, depth)
    return ExpectiResult(column, score, nodes, chance_nodes)
