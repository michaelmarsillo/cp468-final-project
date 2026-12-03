"""Gemini agent for Connect 4.

Instead of searching a game tree, this agent describes the board to Google's
Gemini model and asks it for a column. The reply is checked, and if Gemini
gives an illegal or unreadable answer it is asked again; after the last retry
the agent falls back to a random legal column so the game never crashes.

Setup:
  1. pip install google-genai
  2. Get a free API key from Google AI Studio (https://aistudio.google.com/apikey)
  3. Either set the environment variable GEMINI_API_KEY, or copy
     gemini_config.example.json to gemini_config.json and paste the key there.
     (Never commit gemini_config.json with a real key to GitHub.)
"""
import json
import os
import random
import re
from dataclasses import dataclass
from pathlib import Path

from game import get_valid_moves

CONFIG_PATH = Path(__file__).with_name("gemini_config.json")

DEFAULT_CONFIG = {
    "api_key": "",
    "model": "gemini-flash-latest",
    # v1beta is the API version AI Studio's own examples use; it accepts the
    # "-latest" model names that the stricter v1 version rejects with a 404.
    "api_version": "v1beta",
    "temperature": 0.2,
    "max_retries": 2,
    "difficulty": "hard",
}

# Optional difficulty levels: the same model, told to play differently.
DIFFICULTY_STYLE = {
    "easy": "You are a beginner. Play casually and do not look far ahead.",
    "medium": "You are a decent club player. Look one or two moves ahead.",
    "hard": (
        "You are an expert. Win immediately if you can, block any immediate win "
        "by your opponent, and prefer central columns."
    ),
}


@dataclass(frozen=True)
class GeminiResult:
    column: int
    attempts: int       # how many API calls this move took
    fell_back: bool     # True if Gemini never gave a legal move and we picked randomly
    raw_reply: str      # Gemini's last reply, useful for the report


def load_config(path=CONFIG_PATH):
    config = dict(DEFAULT_CONFIG)
    if Path(path).exists():
        with open(path, encoding="utf-8") as f:
            config.update(json.load(f))
    # The environment variable wins, so the key never has to be in a file.
    config["api_key"] = os.environ.get("GEMINI_API_KEY") or config["api_key"]
    return config


def board_to_text(board):
    """Show the board the way a person would read it: column numbers on top, X and O."""
    symbols = {0: ".", 1: "X", 2: "O"}
    lines = [" ".join(str(c) for c in range(len(board[0])))]
    lines += [" ".join(symbols[cell] for cell in row) for row in board]
    return "\n".join(lines)


def build_prompt(board, player, difficulty, slip=0.0):
    me, them = ("X", "O") if player == 1 else ("O", "X")
    valid = get_valid_moves(board)
    rules = (
        "We are playing Connect 4 on a board with 6 rows and 7 columns. Discs drop to the "
        "lowest empty cell of a column. Four in a row horizontally, vertically or "
        "diagonally wins. The top row of the picture is the top of the board."
    )
    if slip > 0:
        rules += (
            f" Twist: each disc lands in the chosen column with probability {1 - slip:.0%}, "
            "otherwise it slips into a neighbouring column."
        )
    return (
        f"{rules}\n{DIFFICULTY_STYLE.get(difficulty, DIFFICULTY_STYLE['hard'])}\n\n"
        f"You play {me}. Your opponent plays {them}. '.' is empty.\n\n"
        f"{board_to_text(board)}\n\n"
        f"Legal columns: {valid}\n"
        "Reply with ONLY the number of the column you choose, nothing else."
    )


def parse_column(text, valid):
    """Take the first number in the reply; accept it only if it is a legal column."""
    match = re.search(r"\d+", text or "")
    if match and int(match.group()) in valid:
        return int(match.group())
    return None


class GeminiAgent:
    def __init__(self, config=None):
        self.config = config or load_config()
        if not self.config["api_key"]:
            raise RuntimeError(
                "No Gemini API key. Set GEMINI_API_KEY or put it in gemini_config.json."
            )
        # Imported here so the rest of the game still runs without the package installed.
        from google import genai
        from google.genai import types

        self._client = genai.Client(
            api_key=self.config["api_key"],
            http_options=types.HttpOptions(api_version=self.config["api_version"]),
        )
        self._generation = types.GenerateContentConfig(temperature=self.config["temperature"])

    def ask(self, prompt):
        response = self._client.models.generate_content(
            model=self.config["model"], contents=prompt, config=self._generation
        )
        return response.text or ""

    def choose_move(self, board, player, slip=0.0):
        valid = get_valid_moves(board)
        prompt = build_prompt(board, player, self.config["difficulty"], slip)
        reply = ""

        for attempt in range(1, self.config["max_retries"] + 2):
            try:
                reply = self.ask(prompt)
            except Exception as error:          # bad key, wrong model, rate limit, no internet...
                reply = f"<error: {error}>"
                # Show the real reason instead of silently falling back.
                print(f"  Gemini error (attempt {attempt}): {str(error)[:200]}")
                continue
            column = parse_column(reply, valid)
            if column is not None:
                return GeminiResult(column, attempt, False, reply.strip())
            prompt += f"\n\nYour answer '{reply.strip()}' was not one of {valid}. Reply with one number from that list."

        return GeminiResult(random.choice(valid), self.config["max_retries"] + 1, True, reply.strip())
