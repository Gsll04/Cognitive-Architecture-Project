"""Verify composition primitives and the generated tables."""
import unittest
from collections import Counter

import check
from composition import metrics, motifs, normalized_energy, optimize, plan, random_order, source_metrics, chorus_repeat, section_slices
from preview import ACTIVE_HALF_FRAMES, load_clips, make
from motion import read


class CompositionTests(unittest.TestCase):
    def test_plan_sizes(self):
        for r, size in enumerate((15, 20, 25, 30), 1):
            p = plan(r)
            self.assertEqual(len(p), size)
            expected = ["intro", "development", "climax", "closing"] if r <= 2 else [
                "intro", "prechorus_1", "chorus_1", "reset", "prechorus_2", "chorus_2", "dance_break", "closing"]
            self.assertEqual(list(dict.fromkeys(section for section, _ in p)), expected)
            self.assertTrue(all(0 <= x <= 1 for _, x in p))

    def test_energy_normalization(self):
        self.assertEqual(normalized_energy(["a", "a"], {"a": 2}), {"a": 0.5})
        self.assertEqual(normalized_energy(["a", "b", "a"], {"a": 2, "b": 3}),
                         {"a": 0.0, "b": 1.0})

    def test_motifs_do_not_cross_section_boundary(self):
        order = list("ABC" "ABCDE" "ABCD" "EAB")
        closure, cross = motifs(order, 1)
        self.assertEqual(closure, 1)
        self.assertGreaterEqual(cross, 1)

    def test_optimizer_deterministic_and_feasible(self):
        reference = list("ABC") * 5
        costs = {(a, b): 0.1 if a != b else 0.9 for a in "ABC" for b in "ABC"}
        energy = {"A": 0.0, "B": 0.5, "C": 1.0}
        result = optimize(reference, 1, costs, energy)
        self.assertEqual(result, optimize(reference, 1, costs, energy))
        self.assertEqual(Counter(result), Counter(reference))
        values = metrics(result, 1, costs, energy)
        self.assertEqual(values["adjacent_repeats"], 0)
        self.assertEqual(values["section_profile_ok"], 1)
        self.assertGreaterEqual(values["intro_closing_motifs"], 1)
        self.assertEqual(Counter(random_order(reference, 1405)), Counter(reference))

    def test_source_clusters(self):
        self.assertEqual(source_metrics(["a", "b", "a", "c", "b"],
                                        {"a": "source1", "b": "source1", "c": "source2"}),
                         {"same_source_edges": 2, "max_source_run": 3})

    def test_chorus_repeat(self):
        for r in (3, 4):
            blocks = section_slices(r)
            order = list(range(len(plan(r))))
            order[blocks["chorus_2"]] = order[blocks["chorus_1"]]
            self.assertEqual(chorus_repeat(order, r), 1)
            order[blocks["chorus_2"].start] = -1
            self.assertEqual(chorus_repeat(order, r), 0)

    def test_generated_tables(self):
        check.inputs()

    def test_active_transition_preserves_timing(self):
        clips = load_clips()
        raw = dict(make(clips=clips, smooth=False))
        active = dict(make(clips=clips, active=True))
        self.assertEqual({r:len(frames) for r,frames in raw.items()},
                         {r:len(frames) for r,frames in active.items()})

    def test_preview_does_not_modify_raw_frames(self):
        clips = load_clips()
        for method in ("composed", "reference", "random"):
            raw = dict(make(variant=method, smooth=False, clips=clips))
            smooth = dict(make(variant=method, clips=clips))
            long = dict(make(variant=method, clips=clips, blend_frames=21))
            active = dict(make(variant=method, clips=clips, active=True))
            suffix = "" if method == "composed" else "_" + method
            edges = read("transitions" + suffix)
            for r, frames in raw.items():
                self.assertEqual(len(frames), (90 + 30 * (r - 1)) * 60)
                self.assertEqual(len(frames), len(smooth[r]))
                allowed_changes = {i for e in edges if int(e["round"]) == r and not int(e["native"])
                                   for i in range(int(e["from_step"]) * 180 - 15,
                                                  int(e["from_step"]) * 180 + 15)}
                changes = {i for i, (a, b) in enumerate(zip(frames, smooth[r])) if a != b}
                self.assertTrue(changes)
                self.assertLessEqual(changes, allowed_changes)
                allowed_long = {i for e in edges if int(e["round"]) == r and not int(e["native"])
                                for i in range(int(e["from_step"]) * 180 - 21,
                                               int(e["from_step"]) * 180 + 21)}
                self.assertLessEqual({i for i, (a, b) in enumerate(zip(frames, long[r])) if a != b},
                                     allowed_long)
                self.assertEqual(len(frames), len(long[r]))
                allowed_active = {i for e in edges if int(e["round"]) == r and not int(e["native"])
                                for i in range(int(e["from_step"]) * 180 - ACTIVE_HALF_FRAMES,
                                               int(e["from_step"]) * 180 + ACTIVE_HALF_FRAMES)}
                self.assertLessEqual({i for i, (a, b) in enumerate(zip(frames, active[r])) if a != b},
                                     allowed_active)
                self.assertEqual(len(frames), len(active[r]))
                self.assertEqual(raw[r], dict(make(variant=method, smooth=False, clips=clips))[r])


if __name__ == "__main__":
    unittest.main()
