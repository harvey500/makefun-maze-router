# Maze Router — Fastest Python 3.13 Maze Shortest-Path Solver

[![make.fun competition](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/harvey500/makefun-maze-router/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/harvey500/makefun-maze-router/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Entry for the make.fun bounty
[Fastest Python 3.13 Maze Shortest-Path Solver](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
($2.01, top 3, free entry, deadline 2026-12-21 14:00 UTC).

## What it does

`main.py` (Python 3.13, standard library only) reads a file holding
several grid mazes — one empty line between two mazes, no count line —
and writes, one per line in file order, the number of 4-directional
moves on a shortest path from `S` to `E` in each maze, or `-1` when
`E` cannot be reached. `#` is a wall; `.`, `S` and `E` are open.

## How to run

As the grader runs it: put the input at `/input/<id>.in` and run

```
python3 -P -s main.py
```

The answers land in `/output/<id>.out` (stdin is closed and stdout is
ignored in that mode). `MAKEFUN_INPUT_DIR` and `MAKEFUN_OUTPUT_DIR`
override the two directories, which is how the kit's local grader
hands them over. With no input file present, the program instead
reads stdin and writes stdout, for manual testing:

```
printf '#####\n#S.E#\n#####\n' | python3 main.py   # prints 2
```

## Approach in one paragraph

Each maze is wrapped in a one-cell wall border, so neighbour steps
need no bounds checks and never wrap around an edge. Corridor mazes
(perfect mazes, serpentines, dense walls) are walked with a
level-by-level list BFS that paints visited cells as walls; wide
mazes (open grids, random walls, rooms, pillar lattices) use a
bit-parallel BFS whose frontier is one Python int, a whole level per
handful of C-level shifts and ORs, with an early hand-over to the
list BFS if the frontier turns out to be a narrow snake. A wall-free
maze is answered with the Manhattan distance directly. See NOTES.md
for the contract details, measurements and test results.

## License

MIT — see LICENSE.
