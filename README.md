# line-motion-certificates

Pick one candidate position at each frame of a one-dimensional tracker.
Frames may have different, irregularly spaced positions. Pay the chosen
candidate's cost plus a per-step rate times the distance moved. The solver
returns both a cheapest track and a lower-bound certificate. A separate
verifier checks optimality without rerunning the solver.

Single-file Python 3.10+; standard library only. Copy
`line_motion_certificates.py` into your project.

## Example

Each frame lists pairs of (position, cost), sorted by increasing position.
Here the first move costs two per tick and the second costs one.

```pycon
>>> from line_motion_certificates import solve, verify
>>> frames = [[(0, 4), (5, 1)], [(2, 1), (8, 0)], [(1, 0), (7, 1)]]
>>> rates = [2, 1]
>>> choice = solve(frames, rates)
>>> choice.cost, choice.path
(9, (5, 2, 1))
>>> verify(frames, choice, rates)
True
>>> from dataclasses import replace
>>> verify(frames, replace(choice, cost=8), rates)
False

```

The selected candidates cost 1 + 1 + 0, and the moves cost 6 + 1.
Choosing the cheapest candidate separately in each frame would instead
follow 5, 8, 1 and cost 14.

## API

- `solve(frames, rate=1)` returns a frozen `Certificate(cost, path, profiles)`.
  Among equally good paths it chooses the lexicographically smallest
  **reversed** path: prefer the smaller final position first.
- `verify(frames, result, rate=1)` returns a Boolean. It accepts any
  optimal path with a valid certificate, not only the solver's tie choice.
- Use finite iterables of nonempty frames. Each frame must have strictly
  increasing positions. Positions and local costs may be negative; supply
  Python integers, not booleans or floats. The rate may be one nonnegative
  integer or an iterable with one such integer per move. There is no cost
  to enter the first or leave the last frame. Zero frames cost zero.
- Invalid instances raise `TypeError` or `ValueError`. One-shot iterators
  are consumed, so provide a fresh one if you call the verifier later.

## Why the certificate works

For each move, the certificate lists one value per point on the sorted
union of the two consecutive grids, with shared coordinates listed once.
Start with the local costs in the first frame as lower bounds. A valid
profile cannot exceed the current bounds at old positions. Between
consecutive union coordinates its absolute change is at most the move
rate times their gap. By adding these inequalities, its value at each
new position is no larger than the cost of getting there from **any**
old position. Add the new local costs and continue. The verifier checks
that the final minimum lower bound reaches the cost of the supplied path.

The solver builds the greatest such profile in two sweeps. A left-to-right
sweep carries the best cost from positions to the left, and a reverse sweep
does the same from the right. Source indices recover a minimizing path.
No matrix of all pairs is built.

With N total candidates the solver uses O(N) integer operations and O(N)
storage, including the certificate. The verifier uses a separate merge
and local inequalities, taking expected O(N) operations with Python
dictionaries. Large integers have their usual bit-operation costs.

## Tests

```sh
python3 -B -m unittest -v
python3 -B -m doctest README.md *.py
```

The suite compares 17,496 three-frame instances against exhaustive search
and 600 seeded instances against a quadratic reference. It also checks
ties, tampering, large numbers, long sequences and invalid inputs.

MIT license.
