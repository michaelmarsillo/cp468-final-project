# Connect Four

**CP468 Artificial Intelligence, Group 14, Fall 2026**

We built a terminal version of Connect Four with minimax, alpha-beta pruning, expectiminimax, and Gemini. There’s also a random agent for comparison.

## Setup

Use **Python 3.10 or newer**. Clone the repo or extract the ZIP, then open a terminal in the folder containing `main.py`.

Install `google-genai` for the Gemini agent and `matplotlib` for benchmark charts.

```sh
python -m pip install google-genai matplotlib
```

To use Gemini, copy [`gemini_config.example.json`](../gemini_config.example.json) to `gemini_config.json` and add your API key. You can also set `GEMINI_API_KEY`, which takes priority over the key in the file.

## Compile and run

```sh
python -m compileall -q .
python main.py
```

- **Human vs. AI** lets you play as X against the agent you choose. Enter a column from `0` to `6`.
- **AI vs. AI** lets you pick an agent for each side and watch the game.
- **Alpha-beta** can show examples of the branches it skips. **Expectiminimax** enables slippery drops by default. Pass `--slip 0` for standard Connect Four.

## Benchmarks

```sh
python benchmark.py --quick --out results-quick
```

The quick run saves its CSVs and charts in `results-quick/`. The submitted benchmarks are in [`results/`](../results/). Drop `--quick` for the full local run or add `--gemini-games 4` to test against Gemini after setting up your key.

## Group members

- [Michael Marsillo](https://github.com/michaelmarsillo)
- [Jaspreet Baidh](https://github.com/JaspreetBaidh)
- [Sunveer Sandhu](https://github.com/sunveer900)
- [Anish Jeyakumar](https://github.com/Anish130)

[Plain-text README for the submission](../README.txt)
