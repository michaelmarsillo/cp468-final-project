import random

from game import create_board, get_valid_moves, drop_piece
from game import check_win, is_draw, print_board

print("Connect 4")
print("1. Human vs AI")
print("2. AI vs AI")

mode = input("Choose a game mode: ")

while mode not in ["1", "2"]:
    print("Invalid mode")
    mode = input("Choose a game mode: ")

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
        column = random.choice(get_valid_moves(board))
        print("AI chose column:", column)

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