"""Derive movement metadata and design sequences using only included CSV files."""

import csv
import itertools
import math
import random
import statistics as st
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name):
    with (ROOT / "data" / (name + ".csv")).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def write(name, cols, rows):
    with (ROOT / "data" / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols.split())
        for row in rows:
            assert len(row) == len(cols.split()), name
            w.writerow([round(v, 7) if isinstance(v, float) else v for v in row])


def mean_dist(a, b):
    return st.fmean(math.dist(x, y) for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def velocity(a, b):
    return [sub(x, y) for x, y in zip(a, b)]


def mid(a, b):
    return tuple((x + y) * 0.5 for x, y in zip(a, b))


def generate():
    meta = {r["motion"]: r for r in read("motions")}
    raw = defaultdict(list)
    for r in read("frames"):
        v = list(map(float, list(r.values())[2:]))
        assert (
            len(v) == 51
            and all(map(math.isfinite, v))
            and int(r["frame"]) == len(raw[r["motion"]])
        )
        raw[r["motion"]].append([v[j : j + 3] for j in range(0, 51, 3)])
    scale = st.median(
        math.dist(mid(p[5], p[6]), mid(p[11], p[12])) for a in raw.values() for p in a
    )
    poses = {}
    speeds = {}
    checks = []
    groups = defaultdict(list)
    for m, a in raw.items():
        assert len(a) == 180
        groups[meta[m]["source_file"]].append(m)
        poses[m] = [
            [tuple(u / scale for u in sub(q, mid(p[11], p[12]))) for q in p] for p in a
        ]
        speeds[m] = float(meta[m]["limb_speed"])
        changes = [mean_dist(x, y) for x, y in zip(poses[m], poses[m][1:])]
        checks.append((m, len(a), min(changes), max(changes), st.mean(changes), scale))
    write(
        "motion_qc", "motion frames min_delta max_delta mean_delta torso_scale", checks
    )

    def rank(d, m):
        return sorted(d, key=d.__getitem__).index(m) / (len(d) - 1)

    variability = {
        m: st.mean(mean_dist(a, b) for a, b in zip(v, v[15:])) for m, v in poses.items()
    }
    write(
        "movement_difficulty",
        "motion speed_torso_s displacement_250ms motor_index",
        [
            (
                m,
                speeds[m],
                variability[m],
                0.5 * (rank(speeds, m) + rank(variability, m)),
            )
            for m in meta
        ],
    )
    links = {}
    rows = []
    for a, x in poses.items():
        for b, y in poses.items():
            shape = st.fmean(mean_dist(x[t], y[t]) for t in range(0, 180, 6))
            gap = mean_dist(x[-1], y[0])
            dv = mean_dist(velocity(x[-1], x[-4]), velocity(y[3], y[0])) / 3
            same = int(
                meta[a]["source_file"] == meta[b]["source_file"]
                and meta[a]["end_exclusive"] == meta[b]["start_frame"]
            )
            links[a, b] = (gap, dv, same, gap + 3 * dv)
            rows.append((a, b, math.exp(-shape), gap, dv, same, gap + 3 * dv))
    write(
        "movement_similarity", "src dst similarity gap delta_velocity native cost", rows
    )
    # Keep each six-second half phrase intact. Build a nested library ordered by speed.
    halves = []
    for g in groups.values():
        g.sort(key=lambda m: int(meta[m]["start_frame"]))
        halves.extend([g[:2], g[2:]])
    halves.sort(key=lambda h: sum(speeds[m] for m in h))
    rnd = random.Random(404)
    previous = set()
    now = 0
    steps = []
    transitions = []
    rounds = []
    schedule = []
    transfer = []
    for r, (count, k, level) in enumerate(
        [(15, 3, "easy"), (20, 6, "medium"), (25, 10, "medium_hard"), (30, 15, "hard")],
        1,
    ):
        # Vary motifs while retaining familiar ones between adjacent rounds.
        ids = (
            [0, 1, 2]
            if r == 1
            else (
                [0, 1, 2, 3, 5, 7]
                if r == 2
                else (
                    [1, 2, 3, 5, 7, 8, 9, 10, 11, 12] if r == 3 else list(range(5, 20))
                )
            )
        )
        assert len(ids) == k

        def link(i, j):
            return links[halves[i][-1], halves[j][0]][3]

        costs = {(a, b): link(a, b) for a in ids for b in ids}

        def candidate(count=count, ids=ids, k=k, r=r):
            order = []
            while len(order) < count:
                block = rnd.sample(ids, k)
                if order and block[0] == order[-1]:
                    block[0], block[-1] = block[-1], block[0]
                order += block
                if r == 1:
                    return order * 5
            return order[:count]

        def objective(order, costs=costs):
            pairs = list(itertools.pairwise(order))
            c = [costs[p] for p in pairs]
            return max(c) + st.fmean(c) - 0.005 * len(set(pairs))

        order = min((candidate() for _ in range(3500)), key=objective)
        seq = [m for i in order for m in halves[i]]
        pairs = list(itertools.pairwise(seq))
        for a, b in sorted(set(pairs)):
            transfer.append(
                (
                    r,
                    a,
                    b,
                    pairs.count((a, b)),
                    int((a, b) in previous),
                    int(any(x == a and y != b for x, y in previous)),
                )
            )
        for i, m in enumerate(seq):
            steps.append((r, i + 1, 3 * i, 3 * i + 3, m, i // 2 + 1))
            if i:
                a = seq[i - 1]
                gap, dv, native, _cost = links[a, m]
                transitions.append(
                    (
                        r,
                        i,
                        i + 1,
                        a,
                        m,
                        gap,
                        dv,
                        native,
                        "continuous" if native else "review_cut",
                    )
                )
        rounds.append(
            [
                r,
                level,
                now,
                now + 172800,
                len(seq),
                3 * len(seq),
                len(set(seq)),
                len(set(pairs)),
                len(set(pairs) & previous),
                st.mean(speeds[m] for m in seq),
                sum(links[p][2] for p in pairs),
            ]
        )
        previous = set(pairs)
        for t in range(97):
            action = (
                "observe"
                if t < 2
                else "self_trial"
                if t < 4
                else "coached"
                if t < 8
                else "choice"
                if t < 96
                else "perform"
            )
            schedule.append(
                (r, t, now + t * 1800, 1800 if t < 96 else len(seq) * 3, action)
            )
        now += 172800 + len(seq) * 3
    write(
        "rounds",
        "round level start_s show_s steps duration_s unique_motions transitions shared_previous avg_speed native_edges",
        rounds,
    )
    write("schedule", "round slot global_start_s duration_s action", schedule)
    write("choreography", "round step start_s end_s motion phrase", steps)
    write(
        "transitions",
        "round from_step to_step src dst gap delta_velocity native status",
        transitions,
    )
    write("transfer_map", "round src dst occurrences familiar competing", transfer)


if __name__ == "__main__":
    generate()
