"""Optional pelvis-relative reference for a viewer. Never use interpolated frames as measurements."""

import math
from collections import defaultdict

from motion import mean_dist, mid, read, sub, write


def make(report=False):
    clips = defaultdict(list)
    scale = float(read("motion_qc")[0]["torso_scale"])
    for r in read("frames"):
        v = list(map(float, list(r.values())[2:]))
        p = [v[i : i + 3] for i in range(0, 51, 3)]
        root = mid(p[11], p[12])
        clips[r["motion"]].append([tuple(k / scale for k in sub(x, root)) for x in p])
    bones = [(5, 7), (7, 9), (6, 8), (8, 10), (11, 13), (13, 15), (12, 14), (14, 16)]
    rows = []
    for r in range(1, 5):
        seq = [x["motion"] for x in read("choreography") if int(x["round"]) == r]
        frames = [x for m in seq for x in clips[m]]
        for edge in read("transitions"):
            if int(edge["round"]) != r or int(edge["native"]):
                continue
            boundary = int(edge["from_step"]) * 180
            left, right = boundary - 15, boundary + 14
            a, b = frames[left - 1], frames[right + 1]
            for t in range(left, right + 1):
                u = (t - left + 1) / (right - left + 2)
                w = u * u * (3 - 2 * u)
                p = [
                    tuple((1 - w) * x + w * y for x, y in zip(j, k))
                    for j, k in zip(a, b)
                ]
                for i, j in bones:
                    length = (1 - w) * math.dist(a[i], a[j]) + w * math.dist(b[i], b[j])
                    direction = [
                        (1 - w) * x + w * y
                        for x, y in zip(sub(a[j], a[i]), sub(b[j], b[i]))
                    ]
                    norm = math.hypot(*direction)
                    p[j] = tuple(x + length * y / norm for x, y in zip(p[i], direction))
                frames[t] = p
            peak = max(
                mean_dist(frames[t - 1], frames[t]) for t in range(left, right + 2)
            )
            rows.append((r, boundary, left, right + 1, float(edge["gap"]), peak))
        # Report the visual cut treatment only, leaving all originals intact.
        yield r, frames
    if report:
        write(
            "preview_qc",
            "round boundary_frame start_frame end_exclusive raw_cut_delta blended_peak_delta",
            rows,
        )


if __name__ == "__main__":
    for r, frames in make(True):
        print(r, len(frames))
