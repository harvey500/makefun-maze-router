#!/usr/bin/env python3
"""Maze shortest-path solver for the make.fun Python 3.13 speed bounty.

Contract (from the kit RULES): one run reads /input/<id>.in (the only
file there; stdin is closed and stdout is ignored) and writes
/output/<id>.out.  The input file holds several mazes back to back,
exactly one empty line between two mazes and no count line.  A maze is
a rectangle of '#', '.', 'S' and 'E' with one S and one E; the answer
for each maze, one per line in file order, is the number of
4-directional moves on a shortest S-to-E path, or -1 if E is walled
off.  MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR override the two
directories (the kit's local grader hands them over that way); with no
input file at all the program falls back to stdin/stdout for manual
testing.

Method: every maze gets a one-cell wall border, so neighbour steps
never need bounds checks and can never wrap around an edge.  Two
breadth-first engines share that padded grid, picked per maze:

* Corridor mazes (perfect mazes, serpentines, dense walls -- half or
  more of the cells are walls, or the average open-cell degree is
  low): a level-by-level list BFS that marks visited cells by
  painting them '#', leaving one comparison per neighbour.
* Wide mazes (open grids, random walls, rooms, pillar lattices): a
  bit-parallel BFS whose frontier is a single Python int, one bit per
  cell, so a whole level is four shifts, three ORs and one AND, all
  in C.  If the frontier turns out to be a narrow snake after all,
  it hands over to the list BFS instead of shifting a huge int for
  thousands of nearly-empty levels.

A maze with no walls at all is answered directly with the Manhattan
distance between S and E.
"""
import os
import sys

# bytes.translate table mapping '#' to '0' and every other byte to
# '1', used to turn the padded grid into a binary string for int().
_BIT_OF = b"1" * 35 + b"0" + b"1" * 220


def _walk(grid, width, start, goal):
    """Level BFS over the padded bytearray; visited cells become '#'."""
    grid[start] = 35
    frontier = [start]
    distance = 0
    while frontier:
        distance += 1
        following = []
        append = following.append
        for cell in frontier:
            nxt = cell - 1
            if grid[nxt] != 35:
                if nxt == goal:
                    return distance
                grid[nxt] = 35
                append(nxt)
            nxt = cell + 1
            if grid[nxt] != 35:
                if nxt == goal:
                    return distance
                grid[nxt] = 35
                append(nxt)
            nxt = cell - width
            if grid[nxt] != 35:
                if nxt == goal:
                    return distance
                grid[nxt] = 35
                append(nxt)
            nxt = cell + width
            if grid[nxt] != 35:
                if nxt == goal:
                    return distance
                grid[nxt] = 35
                append(nxt)
        frontier = following
    return -1


def _answer(block):
    """Shortest S-to-E move count for one maze block (no trailing LF)."""
    rows = block.split(b"\n")
    height = len(rows)
    cols = len(rows[0])
    if b"#" not in block:
        # No walls: the shortest route is the Manhattan distance.
        s_at = block.find(b"S")
        e_at = block.find(b"E")
        s_row = block.count(b"\n", 0, s_at)
        e_row = block.count(b"\n", 0, e_at)
        s_col = s_at - block.rfind(b"\n", 0, s_at)
        e_col = e_at - block.rfind(b"\n", 0, e_at)
        return abs(s_row - e_row) + abs(s_col - e_col)
    width = cols + 2
    border = b"#" * width
    # '#' + row + '#' per row, with the shared '##' between two rows
    # coming from the join; a full wall row caps the top and bottom.
    grid = bytearray(border + b"#" + b"##".join(rows) + b"#" + border)
    start = grid.find(b"S")
    goal = grid.find(b"E")
    if block.count(b"#") * 2 >= height * cols:
        # At least half walls: corridors or dense rubble, where the
        # frontier stays narrow and the list BFS wins outright; this
        # also skips building the bit mask below.
        return _walk(grid, width, start, goal)
    # One bit per padded cell, bit i for cell i.  translate() gives a
    # '0'/'1' string most-significant first, so reverse it before the
    # C-level int(..., 2) parse.
    if len(grid) > 4300:
        sys.set_int_max_str_digits(len(grid) + 16)
    open_mask = int(grid.translate(_BIT_OF)[::-1], 2)
    open_cells = open_mask.bit_count()
    joined = (open_mask & (open_mask >> 1)).bit_count() \
        + (open_mask & (open_mask >> width)).bit_count()
    if 40 * joined < 49 * open_cells:
        # Average open-cell degree under 2.45: a corridor maze that
        # happens to have fewer walls than open cells (a two-wide
        # serpentine, say).  The list BFS is still the right engine.
        return _walk(grid, width, start, goal)
    goal_bit = 1 << goal
    frontier = 1 << start
    unvisited = open_mask ^ frontier
    distance = 0
    # After this many levels, judge whether the frontier is really as
    # wide as the degree suggested; a snaking corridor in an
    # open-looking grid is cheaper to walk cell by cell.
    verdict_at = max(48, (height + cols) // 3)
    while True:
        frontier = ((frontier << 1) | (frontier >> 1)
                    | (frontier << width) | (frontier >> width)) & unvisited
        if not frontier:
            return -1
        distance += 1
        if frontier & goal_bit:
            return distance
        unvisited ^= frontier
        if distance == 48 and len(grid) > 20000 \
                and frontier.bit_count() < 16:
            # A genuinely wide maze has a frontier dozens of cells
            # across by now, even starting from a corner; fewer than
            # 16 means a snake, and shifting a grid-sized int for
            # each of its thousands of levels is the slow path the
            # long-corridor test is built to punish.  Bail early
            # rather than at the verdict below.
            return _walk(grid, width, start, goal)
        if distance == verdict_at and open_cells - unvisited.bit_count() \
                < verdict_at * max(6, len(grid) * 11 // 20000):
            # The grid is still unpainted, so the walk can restart
            # on it directly; the levels spent so far are the price
            # of finding out the frontier was narrow.
            return _walk(grid, width, start, goal)


def solve():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    try:
        names = sorted(os.listdir(in_dir))
    except OSError:
        names = []
    names = [name for name in names if name.endswith(".in")] or names
    data = None
    stem = None
    for name in names:
        try:
            with open(os.path.join(in_dir, name), "rb") as handle:
                data = handle.read()
        except OSError:
            continue
        stem = os.path.splitext(name)[0]
        break
    if data is None:
        data = sys.stdin.buffer.read()
    if b"\r" in data:
        data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    blocks = [block for block in data.strip(b"\n").split(b"\n\n") if block]
    text = "".join("%d\n" % _answer(block) for block in blocks)
    if stem is None:
        sys.stdout.write(text)
        return
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, stem + ".out"), "w") as handle:
        handle.write(text)


if __name__ == "__main__":
    solve()
