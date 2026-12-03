"""Chance rule for Connect 4: the "slippery drop".

With probability (1 - slip) the disc lands in the column the player chose.
With probability slip it slides into a neighbouring column (left or right),
split evenly between the neighbours that still have space. If neither
neighbour has space, the disc always lands where it was aimed.

slip = 0 gives normal Connect 4, so the rest of the group's code is unaffected.
"""
import random

from game import get_valid_moves


def drop_outcomes(board, column, slip):
    """List every (probability, landing column) for aiming at `column`.

    The probabilities always add up to 1. Expectiminimax uses this list
    for its chance nodes, and random_drop samples from it in the real game.
    """
    valid = get_valid_moves(board)
    if slip <= 0:
        return [(1.0, column)]

    neighbours = [c for c in (column - 1, column + 1) if c in valid]
    if not neighbours:
        return [(1.0, column)]

    share = slip / len(neighbours)
    return [(1.0 - slip, column)] + [(share, c) for c in neighbours]


def random_drop(board, column, slip, rng=random):
    """Pick where a disc aimed at `column` actually lands."""
    outcomes = drop_outcomes(board, column, slip)
    probabilities = [p for p, _ in outcomes]
    columns = [c for _, c in outcomes]
    return rng.choices(columns, weights=probabilities, k=1)[0]
