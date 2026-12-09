CP468 Final Project - Connect Four
Group 14, Fall 2026

We built a terminal version of Connect Four with plain minimax, alpha-beta
pruning, expectiminimax, Gemini, and a random agent as a baseline.

Setup
-----
Use Python 3.10 or newer. Extract the submission ZIP or clone the repo, then
open a terminal in the folder containing main.py.

Install google-genai if you want to play against Gemini. Install matplotlib
if you want the benchmark to generate charts.

    python -m pip install google-genai matplotlib

For Gemini, copy gemini_config.example.json to gemini_config.json and put your
own API key in the copy. You can also set the GEMINI_API_KEY environment
variable, which takes priority over the key in the config file.

Compile and run
---------------
    python -m compileall -q .
    python main.py

Choose Human vs AI to play as X against an agent, or AI vs AI to pick an agent
for each side. Enter a column from 0 to 6 when prompted. If you pick alpha-beta,
you can turn on the pruning trace to see examples of branches it skips.
Expectiminimax turns on slippery drops by default. Use --slip 0 for regular play.

Benchmarks
----------
    python benchmark.py --quick --out results-quick

This runs a short set of tests and saves new CSVs and charts in results-quick.
The submitted results are in results/. Drop --quick for the full local run, or
add --gemini-games 4 to also test against Gemini after setting up an API key.

Group members
-------------
Michael Marsillo  https://github.com/michaelmarsillo
Jaspreet Baidh    https://github.com/JaspreetBaidh
Sunveer Sandhu    https://github.com/sunveer900
Anish Jeyakumar   https://github.com/Anish130
