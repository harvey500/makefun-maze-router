# Maze Router — design notes

## Bounty and verified contract

- Slug `u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447`,
  planned repo `harvey500/makefun-maze-router`.
- Prize $2.01 USDC over 3 places ($1.01 / $0.60 / $0.40); opened
  2026-12-17T16:53:39Z, deadline 2026-12-21T14:00:00Z
  (2026-12-21 22:00 CST). Free entry verified 2026-12-18 via
  `GET https://make.fun/api/competitions/<slug>`:
  `entryFeeUsd: null`, `entryFeesUsd: "0.00"`.
- Contract taken from the downloaded kit's RULES.txt /
  competition.yaml, not from the brief alone. The brief says "one
  grid maze", but the kit overrides the framing: each run reads
  `/input/<id>.in` (the only file there, stdin closed, stdout
  ignored) and writes `/output/<id>.out`; the file holds several
  mazes (the 64 hidden mazes come as 10 tests of roughly 3–15),
  exactly one empty line between two mazes, no count line, no header.
  An earlier draft that parsed the whole file as a single maze (with
  optional `R C` header) answered only the first maze and was
  rewritten against this contract.
- A maze is a rectangle of `#` / `.` / `S` / `E`, exactly one S and
  one E in different cells, R and C each at least 1, at least 2
  cells, at most 2,000 per side and 400,000 cells; a test holds
  about 320,000 cells in all. Moves are 4-directional, never onto
  `#`, never off the grid, never wrapping. The answer per maze is
  the fewest moves, or -1; one plain-decimal integer per line.
- `main.py` at the repo root, run as `python3 -P -s main.py` on
  Python 3.13, standard library only, no network. 1.9 s wall cap per
  test (interpreter start included), 1 CPU, 1024 MB. Repo at most
  1 MiB, OSI license, transcripts required, at most 5 entries per
  UTC day. Ranking: pass every hidden test, then least CPU time net
  of a do-nothing control; the 9 fastest on the qualifying trial run
  the timing heat. Reference timings from the kit: slower run
  0.18–0.26 s per hidden test on the graders; a pure bitset BFS
  timed out on the long-corridor test while beating the reference
  elsewhere — the hybrid below is built around exactly that split.
- Hidden families (kit summary): edge/wrap traps and a cup around S;
  long serpentine corridors; looped perfect mazes; rooms with doors
  and pillar lattices (many equal shortest paths); many small mazes
  plus ~37%-wall large ones; mixed; no-path (full wall line,
  diagonal wall line, dense walls) and near-miss variants; open
  grids (0% and 1–2% walls, pillars); perfect mazes up to >300,000
  cells; random walls at 12–35%. About a sixth have no path.

## Solution

Per maze, after splitting the file on blank lines:

1. No `#` at all → Manhattan distance between S and E, computed from
   byte offsets (newline counts give the rows).
2. Otherwise the rows are joined into a bytearray with a one-cell
   `#` border (`border + '#' + '##'.join(rows) + '#' + border`), so
   the four neighbours of any cell are `c-1`, `c+1`, `c-W`, `c+W`
   with no bounds checks and no edge wrap.
3. At least half the cells are walls → corridor/dense maze: level
   list BFS painting visited cells `#` (one comparison per
   neighbour). This also skips building the bit mask.
4. Otherwise a one-bit-per-cell open mask is built in C
   (`translate` to a '0'/'1' string, reverse, `int(..., 2)`), and
   the average open-cell degree comes from two `bit_count()`s on
   shifted masks. Degree under 2.45 (e.g. a two-wide serpentine with
   fewer walls than open cells) → list BFS.
5. Wide maze → bit-parallel BFS: the frontier is one Python int and
   a level is four shifts, three ORs and one AND against the
   unvisited mask. Two bail-outs hand over to the list BFS (the grid
   is still unpainted, so it restarts cleanly): at level 48 if the
   frontier is under 16 cells wide on a grid over 20,000 cells (a
   snake in open-looking clothing — measured ~36 ms of wasted
   grid-sized shifts on a 400×400 three-wide serpentine before this
   was added), and at a later verdict level if the average frontier
   stayed narrow relative to the grid size.

## Tests (2026-12-18, local Python 3.12.3; grader is 3.13)

- Kit public examples in file mode (`MAKEFUN_INPUT_DIR` /
  `MAKEFUN_OUTPUT_DIR`, stdin closed, `python3 -P -s main.py`):
  `ex1-brief` (2, -1, 6), `ex2-edges` (16 edge mazes incl. 1×2,
  2×1, wrap traps, 1×1900 and 1200×1 corridors) and `p1-practice`
  (-1, 37, -1, 5170, 521, 1341) all byte-match the kit reference
  outputs. Stdin fallback verified on ex1.
- Random cross-check against an independent naive deque BFS: 3,936
  mazes (1–80 per side incl. single row/column, wall density
  0–65%) — 0 mismatches. A mixed 5-maze batch through a subprocess
  also matches the naive answers.
- Synthetic hidden-family stand-ins, best of 3 in-process (shared
  1.5-CPU box, so treat as ±50%): perfect 565×565 (~319k cells,
  answer 34,892) ~40–74 ms; serpentine 1/2-wide 400×400 ~38 ms;
  open 565×565 0.5 ms (Manhattan); random 12% / 35% walls 565×565
  ~88 / ~63 ms; pillars 565×565 ~79 ms; diagonal wall line
  (unreachable) 565×565 ~25 ms; dense 60% and 37%-wall unreachable
  ~2 ms; 1×1900 and 1200×1 corridors <0.1 ms. Practice example
  end-to-end ~74 ms CPU per run including interpreter start. All
  far inside the 1.9 s per-test cap even if a whole test were one
  maximum-size maze.
- Engine-choice measurements behind the thresholds: bit-parallel
  BFS wins clearly up to ~300×300 on wide mazes and is comparable
  to the list BFS at 565×565, while on serpentines it is 10–70×
  slower than the list BFS (2.6 s vs 35 ms at 400×400 one-wide) —
  hence degree/density routing plus the narrow-frontier bail-outs.
  A* and bidirectional variants were not adopted: the kit's own
  measurements put A* well behind the reference overall, and
  bidirectional list BFS only slightly ahead, at much higher bug
  risk around meeting-point optimality.

## Submission state

Prepared locally only: no repo created, nothing pushed, nothing
submitted. Before signing, the parent still needs to create
`harvey500/makefun-maze-router` (public, after the 2026-12-17
opening), push `main.py` + `README.md` + `LICENSE` + `NOTES.md`,
set the repo About homepage to the bounty URL with a description
and topics including `makefun`, and submit with the transcripts
bundle, stopping at Harvey's wallet signature.
