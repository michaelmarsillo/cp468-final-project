from dataclasses import dataclass
from math import inf

from game import check_win, drop_piece, get_valid_moves


WINDOW_SCORES = (0, 1, 6, 30)


@dataclass(frozen=True)
class PruningCutoff:
    path: tuple[int, ...]
    skipped_columns: tuple[int, ...]
    alpha: int
    beta: int


@dataclass(frozen=True)
class SearchResult:
    column: int | None
    score: int
    nodes: int
    skipped_branches: int
    cutoffs: tuple[PruningCutoff, ...] = ()


def _windows(rows, columns):
    """Find the four-cell segments that could become winning lines."""
    directions = ((0, 1), (1, 0), (1, 1), (1, -1))
    for row in range(rows):
        for column in range(columns):
            for dr, dc in directions:
                if 0 <= row + 3 * dr < rows and 0 <= column + 3 * dc < columns:
                    yield tuple((row + i * dr, column + i * dc) for i in range(4))


def _evaluate(board, windows, player, opponent):
    score = 0
    for window in windows:
        cells = [board[row][column] for row, column in window]
        if opponent not in cells:
            score += WINDOW_SCORES[cells.count(player)]
        elif player not in cells:
            score -= WINDOW_SCORES[cells.count(opponent)]
    return score


def choose_move(board, player, depth=4, *, prune=False, trace_limit=0):
    """Search up to depth disc drops, including the move returned to the caller."""
    if player not in (1, 2):
        raise ValueError("Invalid player")
    if depth < 1:
        raise ValueError("Search depth must be at least 1")

    opponent = 3 - player
    columns = len(board[0])
    # All positions in this search use the same four-cell coordinates.
    windows = tuple(_windows(len(board), columns))
    # Make any terminal win or loss outweigh every possible heuristic score.
    win_score = len(windows) * max(WINDOW_SCORES) + 1
    nodes = 0
    skipped_branches = 0
    cutoffs = []
    if not prune:
        trace_limit = 0

    def search(position, turn, remaining, alpha, beta, path=()):
        nonlocal nodes, skipped_branches
        nodes += 1

        # More drops left means an earlier win or loss.
        if check_win(position, player):
            return win_score + remaining, None
        if check_win(position, opponent):
            return -win_score - remaining, None

        moves = get_valid_moves(position)
        if not moves:
            return 0, None
        if remaining == 0:
            return _evaluate(position, windows, player, opponent), None

        # Use the same center-first order in both modes, including for ties.
        moves.sort(key=lambda column: abs(2 * column - (columns - 1)))
        maximizing = turn == player
        best_score = -inf if maximizing else inf
        best_column = None

        for index, column in enumerate(moves):
            child = drop_piece(position, column, turn)
            child_path = (*path, column) if len(cutoffs) < trace_limit else ()
            score, _ = search(child, 3 - turn, remaining - 1, alpha, beta, child_path)
            if (maximizing and score > best_score) or (not maximizing and score < best_score):
                best_score, best_column = score, column

            if prune:
                if maximizing:
                    alpha = max(alpha, best_score)
                else:
                    beta = min(beta, best_score)
                if alpha >= beta:
                    # Count the remaining sibling moves without building their boards.
                    skipped = len(moves) - index - 1
                    skipped_branches += skipped
                    if skipped and len(cutoffs) < trace_limit:
                        cutoffs.append(PruningCutoff(path, tuple(moves[index + 1:]), alpha, beta))
                    break

        return best_score, best_column

    score, column = search(board, player, depth, -inf, inf)
    return SearchResult(column, score, nodes, skipped_branches, tuple(cutoffs))
