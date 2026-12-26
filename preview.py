"""Optional pelvis-relative reference for a viewer. Never use interpolated frames as measurements."""

import math
from collections import defaultdict

from motion import mean_dist, mid, read, sub, write


def load_clips():
    clips = defaultdict(list)
    scale = float(read("motion_qc")[0]["torso_scale"])
    for r in read("frames"):
        v = list(map(float, list(r.values())[2:]))
        p = [v[i : i + 3] for i in range(0, 51, 3)]
        root = mid(p[11], p[12])
        clips[r["motion"]].append([tuple(k / scale for k in sub(x, root)) for x in p])
    return clips


ACTIVE_HALF_FRAMES = 18  # 0.6 s total; preserve the source trajectories


def limited_tangent(velocity, duration, distance):
    """Bound tangent length to prevent excessive interpolation overshoot."""
    tangent = tuple(x * duration for x in velocity)
    length = math.hypot(*tangent)
    limit = 1.25 * distance
    if length > limit and length > 0:
        return tuple(x * limit / length for x in tangent)
    return tangent


def active_corrections(frames, boundary, half_frames, bones):
    """Preview motion-warp: keep the source frame clock and add a local correction.

    Incoming and outgoing poses meet at an intermediate pose instead of replacing
    their motion trajectories with a single pose-to-pose interpolation.
    """
    left, right = boundary - half_frames, boundary + half_frames
    a, b = frames[boundary - 1], frames[boundary]
    prev, nxt = frames[boundary - 4], frames[boundary + 3]
    corrections = []
    for j, k, p, q in zip(a, b, prev, nxt):
        va = tuple((x-y)/3 for x,y in zip(j,p))
        vb = tuple((x-y)/3 for x,y in zip(q,k))
        v = tuple((x+y)/2 for x,y in zip(va,vb))
        center = mid(j,k)
        ca = tuple(m - 0.5*w - x for m,w,x in zip(center,v,j))
        cb = tuple(m + 0.5*w - y for m,w,y in zip(center,v,k))
        ta = limited_tangent(sub(v,va), half_frames, math.hypot(*ca))
        tb = limited_tangent(sub(v,vb), half_frames, math.hypot(*cb))
        corrections.append((ca,cb,ta,tb))
    for t in range(left, right):
        raw = frames[t]
        if t < boundary:
            u = (t-left+1)/half_frames
            h01, h11 = -2*u**3+3*u*u, u**3-u*u
            shifted = [tuple(x + h01*d + h11*v for x,d,v in zip(j,ca,ta))
                       for j,(ca,cb,ta,tb) in zip(raw,corrections)]
        else:
            u = (t-boundary)/half_frames
            h00, h10 = 2*u**3-3*u*u+1, u**3-2*u*u+u
            shifted = [tuple(x + h00*d + h10*v for x,d,v in zip(j,cb,tb))
                       for j,(ca,cb,ta,tb) in zip(raw,corrections)]
        # Keep each limb at its original per-frame length while directing it
        # toward the corrected joint position.
        projected = list(shifted)
        for i,j in bones:
            direction = sub(shifted[j],shifted[i])
            norm = math.hypot(*direction)
            if norm > 1e-12:
                length = math.dist(raw[i],raw[j])
                projected[j] = tuple(x+length*y/norm for x,y in zip(projected[i],direction))
        yield t, projected


def make(report=False, *, variant="composed", smooth=True, clips=None, blend_frames=15, active=False):
    if variant not in ("composed", "reference", "random"):
        raise ValueError("Unknown choreography variant")
    if active:
        blend_frames = ACTIVE_HALF_FRAMES
    if not isinstance(blend_frames, int) or not 1 <= blend_frames < 90:
        raise ValueError("blend_frames must be an integer from 1 to 89")
    if report and (variant != "composed" or not smooth or blend_frames != 15 or active):
        raise ValueError("QC report is only for the smoothed composed sequence")
    suffix = "" if variant == "composed" else "_" + variant
    clips = load_clips() if clips is None else clips
    steps = read("choreography" + suffix)
    edges = read("transitions" + suffix)
    bones = [(5, 7), (7, 9), (6, 8), (8, 10), (11, 13), (13, 15), (12, 14), (14, 16)]
    rows = []
    for r in range(1, 5):
        seq = [x["motion"] for x in steps if int(x["round"]) == r]
        frames = [x for m in seq for x in clips[m]]
        for edge in edges if smooth else ():
            if int(edge["round"]) != r or int(edge["native"]):
                continue
            boundary = int(edge["from_step"]) * 180
            left, right = boundary - blend_frames, boundary + blend_frames - 1
            if active:
                # Materialize first: do not read a corrected frame as a source frame.
                changes = list(active_corrections(frames, boundary, blend_frames, bones))
                for t, p in changes:
                    frames[t] = p
                continue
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
                    if norm > 1e-12:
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
