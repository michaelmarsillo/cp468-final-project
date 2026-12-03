# Code for Connect 4 Board
# Creates an empty Connect 4 board.
def create_board(rows=6, columns=7):
    return [[0 for c in range(columns)] for r in range(rows)]


# Returns columns that are not full.
def get_valid_moves(board):
    moves = []

    for column in range(len(board[0])):
        if board[0][column] == 0:
            moves.append(column)

    return moves


# Drops a piece into the lowest available space
def drop_piece(board, column, player):
    if column not in get_valid_moves(board):
        raise ValueError("Invalid move")

    new_board = [row.copy() for row in board]

    for row in range(len(new_board) - 1, -1, -1):
        if new_board[row][column] == 0:
            new_board[row][column] = player
            break

    return new_board


# Checks for four connected pieces
def check_win(board, player):
    rows = len(board)
    columns = len(board[0])

    directions = [(0, 1), (1, 0), (1, 1), (1, -1)]

    for row in range(rows):
        for column in range(columns):
            for dr, dc in directions:
                count = 0

                for i in range(4):
                    r = row + dr * i
                    c = column + dc * i

                    if 0 <= r < rows and 0 <= c < columns:
                        if board[r][c] == player:
                            count += 1
                        else:
                            break
                    else:
                        break

                if count == 4:
                    return True

    return False


# Checks if the game ended in a draw
def is_draw(board):
    return (
        len(get_valid_moves(board)) == 0
        and not check_win(board, 1)
        and not check_win(board, 2)
    )


# Displays the board in the terminal
def print_board(board):
    symbols = {0: ".", 1: "X", 2: "O"}

    print(" ".join(str(c) for c in range(len(board[0]))))

    for row in board:
        print(" ".join(symbols[cell] for cell in row))