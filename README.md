# Shortest Path Blitz solver

[![make.fun](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/VastMa1221/shortest-path-blitz-solver/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/VastMa1221/shortest-path-blitz-solver/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Exact shortest-path query solver in Python 3 (standard library only).

## Approach

- Parse the whole input as integers in one pass (`map(int, data.split())`),
  then slice out edge and query columns.
- Dedupe queries by `(s, t)` pair, encoded as a single integer key, so
  repeated pairs are answered once.
- Group the remaining queries by source and run one Dijkstra per distinct
  source (binary heap), stopping as soon as every target of that source
  has been settled. If there are fewer distinct targets than sources, run
  from the targets on the reversed graph instead.
- Self-loop edges are dropped while building the adjacency lists.
- For very small integer edge weights (max weight <= 4) on large graphs,
  Dial's bucket Dijkstra with a circular bucket ring replaces the heap.
- When there are many sources on a large graph, distance arrays are reused
  across sources via an epoch/stamp array instead of fresh allocation.
- All arithmetic uses exact Python integers; unreachable pairs answer -1
  and `s == t` answers 0.

## I/O

File mode: reads the single case file in `/input/<id>.in` and writes
`/output/<id>.out`. If `/input` is missing or empty, reads stdin and
writes stdout (for local testing).
