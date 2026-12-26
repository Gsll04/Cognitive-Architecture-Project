"""Composition constraints and deterministic multiset permutation search.

No movement frames are altered here. An energy value is a normalized limb-speed
proxy, not a measure of artistic quality.
"""

import itertools
import math
import random
import statistics as st
from collections import Counter

SECTIONS = ("intro", "development", "climax", "closing")
SECTION_SIZES = {1: (3, 5, 4, 3), 2: (4, 7, 5, 4),
                 3: (5, 9, 6, 5), 4: (6, 10, 8, 6)}
ENERGY_RANGES = ((0.20, 0.35), (0.35, 0.70), (0.75, 0.90), (0.65, 0.20))
# Stage form for the advanced rounds. A midpoint accent in the intro is
# a limb-speed target, not a measured measure of theatrical impact.
STAGE_PLANS = {
    3: (
        ("intro", (0.25, 0.58, 0.32)),
        ("prechorus_1", (0.25, 0.35, 0.48)),
        ("chorus_1", (0.65, 0.77, 0.70, 0.78)),
        ("reset", (0.32, 0.22)),
        ("prechorus_2", (0.25, 0.35, 0.48)),
        ("chorus_2", (0.65, 0.77, 0.70, 0.78)),
        ("dance_break", (0.85, 0.95, 1.0, 0.90)),
        ("closing", (0.55, 0.20)),
    ),
    4: (
        ("intro", (0.25, 0.58, 0.42, 0.30)),
        ("prechorus_1", (0.25, 0.35, 0.48)),
        ("chorus_1", (0.64, 0.77, 0.70, 0.79, 0.72)),
        ("reset", (0.32, 0.22)),
        ("prechorus_2", (0.25, 0.35, 0.48)),
        ("chorus_2", (0.64, 0.77, 0.70, 0.79, 0.72)),
        ("dance_break", (0.83, 0.93, 1.0, 0.95, 0.88)),
        ("closing", (0.60, 0.38, 0.20)),
    ),
}
METHODS = ("reference", "random", "composed")
RANDOM_SEEDS = tuple(range(1404, 1434))
OPTIMIZER_SEED = 2404
RESTARTS = 12
ITERATIONS = 2500


def plan(round_id):
    """Return (section, target intensity) for each six-second group position."""
    if round_id in STAGE_PLANS:
        return [(section, target) for section, targets in STAGE_PLANS[round_id] for target in targets]
    return [
        (section, low + (high - low) * i / (size - 1))
        for section, size, (low, high) in zip(
            SECTIONS, SECTION_SIZES[round_id], ENERGY_RANGES)
        for i in range(size)
    ]


def normalized_energy(order, speeds):
    lo, hi = min(speeds[g] for g in order), max(speeds[g] for g in order)
    return {g: (speeds[g] - lo) / (hi - lo) if hi > lo else 0.5 for g in order}


def sections(round_id):
    return [(name, len(targets)) for name, targets in STAGE_PLANS[round_id]] if round_id in STAGE_PLANS else list(zip(SECTIONS, SECTION_SIZES[round_id]))


def section_slices(round_id):
    offset = 0
    result = {}
    for name, size in sections(round_id):
        result[name] = slice(offset, offset + size)
        offset += size
    return result


def chorus_repeat(order, round_id):
    if round_id not in STAGE_PLANS:
        return 0
    blocks = section_slices(round_id)
    first, second = order[blocks["chorus_1"]], order[blocks["chorus_2"]]
    return int(first == second and len(set(first)) == len(first))


def profile_ok(order, round_id, energy):
    means = dict(zip(section_slices(round_id), section_energies(order, round_id, energy)))
    if round_id not in STAGE_PLANS:
        return int(means["intro"] <= means["development"] <= means["climax"] and means["closing"] < means["climax"])
    chorus = min(means["chorus_1"], means["chorus_2"])
    return int(all(means[name] <= chorus - 0.06 for name in ("intro", "prechorus_1", "reset", "prechorus_2", "closing"))
               and means["dance_break"] >= max(means["chorus_1"], means["chorus_2"]) + (0.06 if round_id == 3 else 0.13))


def motifs(order, round_id):
    """Only two-group motifs wholly within a section count."""
    chunks = []
    offset = 0
    for _, size in sections(round_id):
        chunks.append(set(itertools.pairwise(order[offset:offset + size])))
        offset += size
    cross = set().union(*(a & b for a, b in itertools.combinations(chunks, 2)))
    return len(chunks[0] & chunks[-1]), len(cross)


def section_energies(order, round_id, energy):
    means = []
    offset = 0
    for _, size in sections(round_id):
        means.append(st.fmean(energy[g] for g in order[offset:offset + size]))
        offset += size
    return means


def metrics(order, round_id, costs, energy):
    boundary = [costs[a, b] for a, b in itertools.pairwise(order)]
    targets = [target for _, target in plan(round_id)]
    closure, cross = motifs(order, round_id)
    stage = round_id in STAGE_PLANS
    slices = section_slices(round_id)
    dance = order[slices["dance_break"]] if stage else []
    intro_order = order[slices["intro"]]
    chorus_order = order[slices["chorus_1"]] if stage else []
    prep_order = [g for name in ("prechorus_1", "prechorus_2", "reset") for g in order[slices[name]]] if stage else []
    return {
        "boundary_mean_cost": st.fmean(boundary),
        "boundary_max_cost": max(boundary),
        "energy_mae": st.fmean(abs(energy[a] - t) for a, t in zip(order, targets)),
        "intro_closing_motifs": closure,
        "cross_section_motifs": cross,
        "adjacent_repeats": sum(a == b for a, b in itertools.pairwise(order)),
        "section_profile_ok": profile_ok(order, round_id, energy),
        "chorus_repeat_ok": chorus_repeat(order, round_id),
        "dance_break_distinct": int(stage and len(set(dance)) == len(dance)),
        "dance_break_peak_ok": int(stage and max(energy[g] for g in dance) == max(energy.values())),
        "dance_break_floor_ok": int(stage and min(energy[g] for g in dance) >= st.median(energy.values())),
        "chorus_floor_ok": int(stage and min(energy[g] for g in chorus_order) >= sorted(energy.values())[len(energy) // 4]),
        "prep_peak_ok": int(stage and max(energy[g] for g in prep_order) < max(energy.values())),
        "intro_accent_ok": int(stage and max(energy[g] for g in intro_order[1:-1])
                               > max(energy[intro_order[0]], energy[intro_order[-1]])),
    }


def random_order(reference, seed):
    result = list(reference)
    random.Random(seed).shuffle(result)
    return result



def legacy_order(ids, count, round_id, costs, rng):
    """Original transition-only candidate generator (seed 404, 3500 draws)."""
    def candidate():
        order = []
        while len(order) < count:
            block = rng.sample(ids, len(ids))
            if order and block[0] == order[-1]:
                block[0], block[-1] = block[-1], block[0]
            order += block
            if round_id == 1:
                return order * 5
        return order[:count]

    def objective(order):
        pairs = list(itertools.pairwise(order))
        c = [costs[p] for p in pairs]
        return max(c) + st.fmean(c) - 0.005 * len(set(pairs))

    return min((candidate() for _ in range(3500)), key=objective)


def source_metrics(order, sources):
    runs = [len(list(run)) for _, run in itertools.groupby(order, key=sources.__getitem__)]
    return {"same_source_edges": len(order) - len(runs), "max_source_run": max(runs)}


def optimize(reference, round_id, costs, energy, sources=None):
    if round_id in STAGE_PLANS:
        return _stage_search(reference, round_id, costs, energy, sources)
    original = _search(reference, round_id, costs, energy)
    # Leave acceptable original compositions intact. Refine long clusters of
    # the same source clip, without treating source identity as proof of pose similarity.
    if sources is not None and source_metrics(original, sources)["max_source_run"] > 2:
        return _search(reference, round_id, costs, energy, sources)
    return original


def _search(reference, round_id, costs, energy, sources=None):
    """Search swaps of an exact multiset; require a returning motif, no repeats and section energy progression.

    A feasible candidate is selected by a dimensionless weighted cost. Search
    is heuristic, so the result is not guaranteed to be a global optimum.
    """
    rng = random.Random(OPTIMIZER_SEED + round_id)
    scale = max(costs.values()) or 1.0
    best, best_score = None, math.inf

    def score(order):
        m = metrics(order, round_id, costs, energy)
        # Boundary cost, target shape, and recurring two-group motifs.
        soft = (
            0.45 * (m["boundary_mean_cost"] + m["boundary_max_cost"]) / (2 * scale)
            + 0.50 * m["energy_mae"]
            + 0.05 / (1 + m["cross_section_motifs"])
        )
        violations = m["adjacent_repeats"] + int(not m["intro_closing_motifs"]) + int(not m["section_profile_ok"])
        if sources is not None:
            source = source_metrics(order, sources)
            soft += 0.10 * source["same_source_edges"] / (len(order) - 1)
            violations += max(0, source["max_source_run"] - (3 if round_id == 1 else 2))
        return soft, violations

    restarts = RESTARTS if sources is None else 32
    iterations = ITERATIONS if sources is None else 4000
    for restart in range(restarts):
        order = list(reference)
        if restart:
            rng.shuffle(order)
        soft, violations = score(order)
        for iteration in range(iterations):
            if not violations and soft < best_score:
                best, best_score = tuple(order), soft
            i, j = rng.sample(range(len(order)), 2)
            if order[i] == order[j]:
                continue
            order[i], order[j] = order[j], order[i]
            new_soft, new_violations = score(order)
            delta = new_soft - soft + 1.5 * (new_violations - violations)
            temperature = 0.16 * (0.025 / 0.16) ** (iteration / (iterations - 1))
            if delta <= 0 or rng.random() < math.exp(-delta / temperature):
                soft, violations = new_soft, new_violations
            else:
                order[i], order[j] = order[j], order[i]
        if not violations and soft < best_score:
            best, best_score = tuple(order), soft
    if best is None:
        raise RuntimeError(f"No feasible composition found for round {round_id}")
    assert Counter(best) == Counter(reference)
    return list(best)


def _stage_search(reference, round_id, costs, energy, sources):
    """Anneal only permutations with two identical distinct-group choruses."""
    rng = random.Random(3404 + round_id)
    slices = section_slices(round_id)
    pairs = list(zip(range(slices["chorus_1"].start, slices["chorus_1"].stop),
                     range(slices["chorus_2"].start, slices["chorus_2"].stop)))
    locked = set(itertools.chain.from_iterable(pairs))
    free = [i for i in range(len(reference)) if i not in locked]
    counts = Counter(reference)
    eligible = sorted(g for g, n in counts.items() if n >= 2)
    if len(eligible) < len(pairs):
        raise ValueError("Not enough recurring groups for a repeated chorus")
    scale = max(costs.values()) or 1
    best, best_score = None, math.inf

    def score(order):
        m = metrics(order, round_id, costs, energy)
        soft = (0.45 * (m["boundary_mean_cost"] + m["boundary_max_cost"]) / (2 * scale)
                + 0.50 * m["energy_mae"]
                + 0.05 / (1 + m["cross_section_motifs"]))
        violations = (m["adjacent_repeats"] + int(not m["section_profile_ok"])
                      + int(not m["dance_break_distinct"]) + int(not m["dance_break_peak_ok"]) + int(not m["dance_break_floor_ok"]) + int(not m["chorus_floor_ok"]) + int(not m["prep_peak_ok"])
                      + int(not m["intro_accent_ok"]))
        if sources:
            source = source_metrics(order, sources)
            soft += 0.16 * source["same_source_edges"] / (len(order) - 1)
            violations += max(0, source["max_source_run"] - 2)
        return soft, violations

    def initial():
        chorus = rng.sample(eligible, len(pairs))
        remaining = counts.copy()
        order = [None] * len(reference)
        for (a, b), g in zip(pairs, chorus):
            order[a] = order[b] = g
            remaining[g] -= 2
        rest = list(remaining.elements())
        rng.shuffle(rest)
        for i, g in zip(free, rest):
            order[i] = g
        return order

    def neighbor(order):
        result = list(order)
        move = rng.randrange(3)
        if move == 0:
            a, b = rng.sample(free, 2)
            result[a], result[b] = result[b], result[a]
        elif move == 1:
            (a, b), (c, d) = rng.sample(pairs, 2)
            result[a], result[c] = result[c], result[a]
            result[b], result[d] = result[d], result[b]
        else:
            a, b = rng.choice(pairs)
            chorus = {order[i] for i, _ in pairs}
            potential = {}
            for i in free:
                if order[i] not in chorus:
                    potential.setdefault(order[i], []).append(i)
            options = [g for g, pos in potential.items() if len(pos) >= 2]
            if not options:
                return result
            g = rng.choice(options)
            i, j = rng.sample(potential[g], 2)
            result[a] = result[b] = g
            result[i] = result[j] = order[a]
        return result

    for _ in range(24):
        order = initial()
        soft, violations = score(order)
        for iteration in range(4000):
            if not violations and soft < best_score:
                best, best_score = tuple(order), soft
            proposal = neighbor(order)
            if proposal == order:
                continue
            new_soft, new_violations = score(proposal)
            delta = new_soft - soft + 1.5 * (new_violations - violations)
            temperature = 0.15 * (0.018 / 0.15) ** (iteration / 3999)
            if delta <= 0 or rng.random() < math.exp(-delta / temperature):
                order, soft, violations = proposal, new_soft, new_violations
        if not violations and soft < best_score:
            best, best_score = tuple(order), soft
    if best is None:
        raise RuntimeError(f"No feasible stage-form composition for round {round_id}")
    assert Counter(best) == counts and chorus_repeat(best, round_id)
    return list(best)
