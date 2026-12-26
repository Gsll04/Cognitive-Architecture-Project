"""Derive movement metadata and design sequences using only included CSV files."""

import csv
import itertools
import math
import random
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

from composition import METHODS, RANDOM_SEEDS, legacy_order, metrics, normalized_energy, optimize, plan, random_order, source_metrics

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

    links = {}
    for a, x in poses.items():
        for b, y in poses.items():
            gap = mean_dist(x[-1], y[0])
            dv = mean_dist(velocity(x[-1], x[-4]), velocity(y[3], y[0])) / 3
            same = int(
                meta[a]["source_file"] == meta[b]["source_file"]
                and meta[a]["end_exclusive"] == meta[b]["start_frame"]
            )
            links[a, b] = (gap, dv, same, gap + 3 * dv)
    # Keep each six-second half phrase intact. The frozen reference is the
    # original transition-only output; all methods permute its exact multiset.
    halves = []
    for g in groups.values():
        g.sort(key=lambda m: int(meta[m]["start_frame"]))
        assert len(g) == 4
        halves.extend([tuple(g[:2]), tuple(g[2:])])
    halves.sort(key=lambda h: sum(speeds[m] for m in h))
    group_ids = {pair: f"G{i:02d}" for i, pair in enumerate(halves, 1)}
    by_id = {ident: pair for pair, ident in group_ids.items()}
    group_sources = {ident: meta[pair[0]]["source_file"] for ident, pair in by_id.items()}
    energies = {ident: st.fmean(speeds[m] for m in pair) for ident, pair in by_id.items()}
    write("composition_groups", "group motion_1 motion_2 mean_limb_speed",
          [(ident, *pair, energies[ident]) for ident, pair in by_id.items()])
    reference_rows = read("choreography_reference")
    legacy_rng = random.Random(404)
    now = 0
    steps = {method: [] for method in METHODS}
    transitions = {method: [] for method in METHODS}
    rounds, schedule, plans, comparison, random_trials = [], [], [], [], []

    for r, (count, k, level) in enumerate(
        [(15, 3, "easy"), (20, 6, "medium"), (25, 10, "medium_hard"), (30, 15, "hard")], 1
    ):
        raw_reference = [row["motion"] for row in reference_rows if int(row["round"]) == r]
        reference = [group_ids[tuple(raw_reference[i:i + 2])]
                     for i in range(0, len(raw_reference), 2)]
        assert len(reference) == count and len(set(reference)) == k
        ids = sorted(set(reference))
        costs = {(a, b): links[by_id[a][-1], by_id[b][0]][3] for a in ids for b in ids}
        # Verify the snapshot can still be reproduced by the unchanged legacy
        # candidate generator. Its sampling order is the speed-ordered library.
        legacy_indices = {
            1: [0, 1, 2], 2: [0, 1, 2, 3, 5, 7],
            3: [1, 2, 3, 5, 7, 8, 9, 10, 11, 12], 4: list(range(5, 20)),
        }[r]
        legacy_ids = [group_ids[halves[i]] for i in legacy_indices]
        assert set(legacy_ids) == set(ids)
        if legacy_order(legacy_ids, count, r, costs, legacy_rng) != reference:
            raise ValueError(f"Archived transition-only reference differs in round {r}")
        energy = normalized_energy(reference, energies)
        orders = {
            "reference": reference,
            "random": random_order(reference, RANDOM_SEEDS[0] + r),
            "composed": optimize(reference, r, costs, energy, group_sources),
        }

        def measure(order):
            seq = [m for g in order for m in by_id[g]]
            all_costs = [links[p][3] for p in itertools.pairwise(seq)]
            return (st.fmean(all_costs), max(all_costs),
                    *metrics(order, r, costs, energy).values(),
                    *source_metrics(order, group_sources).values(),
                    int(Counter(order) == Counter(reference)),
                    int(all(links[by_id[g]][2] for g in order)))

        for seed in RANDOM_SEEDS:
            random_trials.append((r, seed, *measure(random_order(reference, seed + r))))
        for method, order in orders.items():
            assert Counter(order) == Counter(reference)
            seq = [m for g in order for m in by_id[g]]
            pairs = list(itertools.pairwise(seq))
            for i, m in enumerate(seq):
                steps[method].append((r, i + 1, 3 * i, 3 * i + 3, m, i // 2 + 1))
                if i:
                    a = seq[i - 1]
                    gap, dv, native, _ = links[a, m]
                    transitions[method].append(
                        (r, i, i + 1, a, m, gap, dv, native,
                         "continuous" if native else "review_cut"))
            for i, (group, (section, target)) in enumerate(zip(order, plan(r)), 1):
                plans.append((r, method, i, section, group, target, energy[group]))
            comparison.append((r, method, *measure(order)))
            if method == "composed":
                rounds.append((r, level, now, now + 172800, len(seq), 3 * len(seq),
                               len(set(seq)), len(set(pairs)),
                               st.fmean(speeds[m] for m in seq), sum(links[p][2] for p in pairs)))
        for t in range(97):
            action = ("observe" if t < 2 else "self_trial" if t < 4 else
                      "coached" if t < 8 else "choice" if t < 96 else "perform")
            schedule.append((r, t, now + t * 1800, 1800 if t < 96 else 6 * count, action))
        now += 172800 + 6 * count

    write("rounds",
          "round level start_s show_s steps duration_s unique_motions transitions avg_speed native_edges",
          rounds)
    write("schedule", "round slot global_start_s duration_s action", schedule)
    for method in METHODS:
        suffix = "" if method == "composed" else "_" + method
        if method != "reference":  # never overwrite the archived source order
            write("choreography" + suffix, "round step start_s end_s motion phrase", steps[method])
        write("transitions" + suffix,
              "round from_step to_step src dst gap delta_velocity native status", transitions[method])
    write("composition_plan", "round method phrase section group target_energy normalized_energy", plans)
    fields = ("mean_cost max_cost boundary_mean_cost boundary_max_cost energy_mae "
              "intro_closing_motifs cross_section_motifs adjacent_repeats section_profile_ok chorus_repeat_ok dance_break_distinct dance_break_peak_ok dance_break_floor_ok chorus_floor_ok prep_peak_ok intro_accent_ok same_source_edges max_source_run multiset_preserved group_integrity")
    write("composition_comparison", "round method " + fields, comparison)
    write("composition_random_trials", "round seed " + fields, random_trials)


if __name__ == "__main__":
    generate()
