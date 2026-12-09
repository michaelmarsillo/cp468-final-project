# Connect 4 game functions

# Default board has 6 rows and 7 columns.
# 0 = empty, 1 = player one, 2 = player two.
def create_board(rows=6, columns=7):
    board = []

    for row in range(rows):
        board.append([0] * columns)

    return board


# A column is available if its top space is empty.
def get_valid_moves(board):
    moves = []

    for column in range(len(board[0])):
        if board[0][column] == 0:
            moves.append(column)

    return moves


def drop_piece(board, column, player):
    if player not in [1, 2]:
        raise ValueError("Invalid player")

    if column not in get_valid_moves(board):
        raise ValueError("Invalid column")

    # Copy the board so AI agents can simulate moves without changing the current game.
    new_board = [row.copy() for row in board]

    # Start from the bottom to simulate gravity.
    for row in range(len(new_board) - 1, -1, -1):
        if new_board[row][column] == 0:
            new_board[row][column] = player
            break

    return new_board


def check_win(board, player):
    rows = len(board)
    columns = len(board[0])

    # Check right, down and both downward diagonals. Starting at either end
    # of a line gives the same win, so we only need one direction per line.
    directions = [(0, 1), (1, 0), (1, 1), (1, -1)]

    for row in range(rows):
        for column in range(columns):
            if board[row][column] != player:
                continue

            for dr, dc in directions:
                count = 0

                for i in range(4):
                    r = row + dr * i
                    c = column + dc * i

                    # Stop if the position is outside the board.
                    if not (0 <= r < rows and 0 <= c < columns):
                        break

                    if board[r][c] != player:
                        break

                    count += 1

                if count == 4:
                    return True

    return False


# A draw occurs when the board is full and nobody has won.
def is_draw(board):
    if get_valid_moves(board):
        return False

    if check_win(board, 1) or check_win(board, 2):
        return False

    return True


# Display the board using X and O instead of numbers.
def print_board(board):
    symbols = {0: ".", 1: "X", 2: "O"}

    print(" ".join(str(c) for c in range(len(board[0]))))

    for row in board:
        print(" ".join(symbols[cell] for cell in row))
