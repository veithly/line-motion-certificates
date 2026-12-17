"""Exact minimum-cost motion on a line, with independently checked lower bounds.

>>> frames = [[(1, 1), (4, 0)], [(2, 0), (6, 4)], [(3, 2)]]
>>> answer = solve(frames, [2, 1])
>>> answer.cost, answer.path
(6, (1, 2, 3))
>>> verify(frames, answer, [2, 1])
True
"""

from __future__ import annotations

from dataclasses import dataclass
from heapq import merge
from itertools import groupby
from typing import Iterable


Frame = Iterable[tuple[int, int]]
Frames = Iterable[Frame]
Rate = int | Iterable[int]


@dataclass(frozen=True)
class Certificate:
    """One optimal path, its total cost, and one lower-bound profile per move."""

    cost: int
    path: tuple[int, ...]
    profiles: tuple[tuple[int, ...], ...]


def _parse(frames: Frames, rate: Rate):
    rows = []
    for frame in frames:
        row = []
        for x, c in frame:
            if type(x) is not int or type(c) is not int:
                raise TypeError("coordinates and costs must be Python integers")
            if row and x <= row[-1][0]:
                raise ValueError("coordinates must be strictly increasing in each frame")
            row.append((x, c))
        if not row:
            raise ValueError("each frame needs at least one position")
        rows.append(row)
    moves = max(0, len(rows)-1)
    if type(rate) is int:
        if rate < 0:
            raise ValueError("negative motion rate")
        rates = [rate] * moves
    else:
        rates = list(rate)
        if len(rates) != moves:
            raise ValueError("need one rate per move")
        for r in rates:
            if type(r) is not int:
                raise TypeError("motion rates must be Python integers")
            if r < 0:
                raise ValueError("negative motion rate")
    return rows, rates


def _step(previous, costs, current, rate):
    # Merge the old and new grids; preserve row indices, not just positions.
    xgrid, best, targets = [], [], []
    i = j = 0
    while i < len(previous) or j < len(current):
        if j == len(current) or (i < len(previous) and previous[i][0] <= current[j][0]):
            x = previous[i][0]
            best.append((costs[i], i))
            i += 1
        else:
            x = current[j][0]
            best.append(None)
        if j < len(current) and current[j][0] == x:
            targets.append(len(xgrid))
            j += 1
        xgrid.append(x)
    # A pair compares by cost and then source index for deterministic ties.
    for order, offset in ((range(1, len(xgrid)), -1),
                          (range(len(xgrid)-2, -1, -1), 1)):
        for t in order:
            u = t + offset
            if best[u] is not None:
                cost, source = best[u]
                option = cost + rate*abs(xgrid[t]-xgrid[u]), source
                if best[t] is None or option < best[t]:
                    best[t] = option
    next_costs = [best[t][0]+current[j][1] for j, t in enumerate(targets)]
    parents = [best[t][1] for t in targets]
    return next_costs, parents, tuple(entry[0] for entry in best)


def solve(frames: Frames, rate: Rate = 1) -> Certificate:
    """Choose one position per frame. Ties prefer the smallest reversed path."""
    rows, rates = _parse(frames, rate)
    if not rows:
        return Certificate(0, (), ())
    costs = [c for _, c in rows[0]]
    parents, profiles = [], []
    for i, r in enumerate(rates):
        costs, parent, profile = _step(rows[i], costs, rows[i+1], r)
        parents.append(parent)
        profiles.append(profile)
    j = min(range(len(costs)), key=costs.__getitem__)
    value = costs[j]
    path = [rows[-1][j][0]]
    for i in range(len(parents)-1, -1, -1):
        j = parents[i][j]
        path.append(rows[i][j][0])
    return Certificate(value, tuple(reversed(path)), tuple(profiles))


def verify(frames: Frames, result: Certificate, rate: Rate = 1) -> bool:
    """Check primal and dual bounds, without rerunning the optimizer.

    Invalid instances raise like solve. Invalid certificates for valid
    instances return False. Any optimal path may be certified.
    """
    rows, rates = _parse(frames, rate)
    if (type(result) is not Certificate or type(result.cost) is not int
            or type(result.path) is not tuple or len(result.path) != len(rows)
            or any(type(x) is not int for x in result.path)
            or type(result.profiles) is not tuple or len(result.profiles) != len(rates)):
        return False
    if not rows:
        return result.cost == 0
    locations = [dict(row) for row in rows]
    total = 0
    for i, x in enumerate(result.path):
        if x not in locations[i]:
            return False
        total += locations[i][x]
        if i:
            total += rates[i-1]*abs(x-result.path[i-1])
    if total != result.cost:
        return False
    lower = locations[0]
    for i, profile in enumerate(result.profiles):
        if type(profile) is not tuple or any(type(v) is not int for v in profile):
            return False
        # Sorted-unique merge, independent of the optimizer's indexed sweeps.
        grid = [x for x, _ in groupby(merge(locations[i], locations[i+1]))]
        if len(profile) != len(grid):
            return False
        values = dict(zip(grid, profile))
        if any(values[x] > v for x, v in lower.items()):
            return False
        for left, right in zip(grid, grid[1:]):
            if abs(values[right]-values[left]) > rates[i]*(right-left):
                return False
        lower = {x: c+values[x] for x, c in locations[i+1].items()}
    return min(lower.values()) >= total
