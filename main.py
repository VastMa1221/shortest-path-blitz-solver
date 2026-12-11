#!/usr/bin/env python3
"""Exact shortest-path queries: grouped Dijkstra with early termination.

Reads one case file from /input/<id>.in and writes /output/<id>.out.
Falls back to stdin -> stdout when /input is missing or empty.
Python 3.13, standard library only.
"""
import os
import sys
from heapq import heappop, heappush

INPUT_DIR = "/input"
OUTPUT_DIR = "/output"
INF = 1 << 62
# Above this many (sources x nodes) cells, reuse stamp arrays for dist
# instead of allocating a fresh distance list per source.
STAMP_THRESHOLD = 3_000_000
# Dial's bucket Dijkstra is used only for very small integer weights,
# where its distance scan is provably short.
DIAL_MAX_WEIGHT = 4
DIAL_MIN_EDGES = 5000


def _dijkstra_heap(adj, src, is_target, remaining, dist):
    """Run Dijkstra from src until every marked target is settled.

    dist must be pre-filled with INF; settled targets keep their exact
    distance in dist, unreached nodes keep INF.
    """
    dist[src] = 0
    heap = [(0, src)]
    pop = heappop
    push = heappush
    while heap:
        d, u = pop(heap)
        if d != dist[u]:
            continue
        if is_target[u]:
            remaining -= 1
            if not remaining:
                return
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                push(heap, (nd, v))


def _dijkstra_dial(adj, src, is_target, remaining, dist, max_w):
    """Dial's algorithm (circular buckets) for small integer weights.

    Queued distances always lie within [cur, cur + max_w], so a bucket
    ring of size max_w + 1 never mixes two different distances.
    """
    mod = max_w + 1
    buckets = [[] for _ in range(mod)]
    dist[src] = 0
    buckets[0].append(src)
    queued = 1
    cur = 0
    while queued and remaining:
        bucket = buckets[cur % mod]
        while bucket:
            u = bucket.pop()
            queued -= 1
            if dist[u] != cur:
                continue
            if is_target[u]:
                remaining -= 1
                if not remaining:
                    return
            for v, w in adj[u]:
                nd = cur + w
                if nd < dist[v]:
                    dist[v] = nd
                    buckets[nd % mod].append(v)
                    queued += 1
        cur += 1


def _dijkstra_stamp(adj, src, is_target, remaining, dist, epoch, cur_epoch):
    """Heap Dijkstra reusing dist/epoch arrays across sources."""
    dist[src] = 0
    epoch[src] = cur_epoch
    heap = [(0, src)]
    pop = heappop
    push = heappush
    while heap:
        d, u = pop(heap)
        if d != dist[u]:
            continue
        if is_target[u]:
            remaining -= 1
            if not remaining:
                return
        for v, w in adj[u]:
            nd = d + w
            if epoch[v] != cur_epoch or nd < dist[v]:
                epoch[v] = cur_epoch
                dist[v] = nd
                push(heap, (nd, v))


def solve(data):
    """Solve one case given as bytes; return output as bytes."""
    if not data:
        return b""
    ints = list(map(int, data.split()))
    n, m, q = ints[0], ints[1], ints[2]
    edge_end = 3 + 3 * m
    us = ints[3:edge_end:3]
    vs = ints[4:edge_end:3]
    ws = ints[5:edge_end:3]
    qs = ints[edge_end:edge_end + 2 * q:2]
    qt = ints[edge_end + 1:edge_end + 2 * q:2]
    del ints

    # Dedupe queries by (s, t), encoded as one int key.
    uniq_index = {}
    uniq_s = []
    uniq_t = []
    qmap = [0] * q
    for i in range(q):
        s = qs[i]
        t = qt[i]
        key = s * n + t
        idx = uniq_index.get(key)
        if idx is None:
            idx = len(uniq_s)
            uniq_index[key] = idx
            uniq_s.append(s)
            uniq_t.append(t)
        qmap[i] = idx
    del qs, qt, uniq_index
    answers = [-1] * len(uniq_s)

    if m == 0:
        for i in range(len(uniq_s)):
            if uniq_s[i] == uniq_t[i]:
                answers[i] = 0
        return _format(answers, qmap)

    # Run Dijkstra from whichever side has fewer distinct endpoints:
    # from sources on the forward graph, or from targets on the
    # reversed graph.
    sources = set(uniq_s)
    targets = set(uniq_t)
    reverse = len(targets) < len(sources)

    adj = [[] for _ in range(n)]
    max_w = 0
    if reverse:
        for u, v, w in zip(us, vs, ws):
            if u != v:
                adj[v].append((u, w))
                if w > max_w:
                    max_w = w
    else:
        for u, v, w in zip(us, vs, ws):
            if u != v:
                adj[u].append((v, w))
                if w > max_w:
                    max_w = w
    del us, vs, ws

    # Group unique queries by their Dijkstra start node.
    groups = {}
    if reverse:
        for i in range(len(uniq_s)):
            start = uniq_t[i]
            groups.setdefault(start, []).append((uniq_s[i], i))
    else:
        for i in range(len(uniq_s)):
            start = uniq_s[i]
            groups.setdefault(start, []).append((uniq_t[i], i))
    del uniq_s, uniq_t

    use_stamp = len(groups) * n > STAMP_THRESHOLD
    use_dial = (not use_stamp and max_w <= DIAL_MAX_WEIGHT
                and m >= DIAL_MIN_EDGES)
    if use_stamp:
        dist = [0] * n
        epoch = [0] * n
        cur_epoch = 0
    for start, items in groups.items():
        is_target = bytearray(n)
        for node, _ in items:
            is_target[node] = 1
        remaining = sum(is_target) if len(items) > 64 else len(
            {node for node, _ in items})
        if use_stamp:
            cur_epoch += 1
            _dijkstra_stamp(adj, start, is_target, remaining,
                            dist, epoch, cur_epoch)
            for node, idx in items:
                if epoch[node] == cur_epoch and dist[node] < INF:
                    answers[idx] = dist[node]
        else:
            dist = [INF] * n
            if use_dial:
                _dijkstra_dial(adj, start, is_target, remaining, dist, max_w)
            else:
                _dijkstra_heap(adj, start, is_target, remaining, dist)
            for node, idx in items:
                d = dist[node]
                if d < INF:
                    answers[idx] = d
    return _format(answers, qmap)


def _format(answers, qmap):
    if not qmap:
        return b""
    return ("\n".join(str(answers[i]) for i in qmap) + "\n").encode()


def main():
    in_files = []
    if os.path.isdir(INPUT_DIR):
        for name in sorted(os.listdir(INPUT_DIR)):
            path = os.path.join(INPUT_DIR, name)
            if os.path.isfile(path):
                in_files.append(path)
    if not in_files:
        sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))
        return
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for in_path in in_files:
        with open(in_path, "rb") as fh:
            data = fh.read()
        out = solve(data)
        name = os.path.basename(in_path)
        stem = name.rsplit(".", 1)[0] if "." in name else name
        with open(os.path.join(OUTPUT_DIR, stem + ".out"), "wb") as fh:
            fh.write(out)


if __name__ == "__main__":
    main()
