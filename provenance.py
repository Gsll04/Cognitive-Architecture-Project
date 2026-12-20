"""Check every stored sample against the optimized coordinates in the original files."""

import hashlib
import pickletools
import struct
import sys
from collections import defaultdict
from pathlib import Path

from motion import read, write


def verify(folder):
    frames = defaultdict(list)
    for x in read("frames"):
        frames[x["motion"]].extend(map(float, list(x.values())[2:]))
    results = []
    meta = read("motions")
    for name in sorted({x["source_file"] for x in meta}):
        b = (folder / name).read_bytes()
        ops = [v for op, v, pos in pickletools.genops(b)]
        assert "keypoints3d_optim" in ops and "f8" in ops and "<" in ops
        d = next(
            v
            for v in ops[ops.index("keypoints3d_optim") :]
            if isinstance(v, bytes) and len(v) > 100
        )
        values = struct.unpack("<36720d", d)
        for x in meta:
            if x["source_file"] == name:
                v = values[int(x["start_frame"]) * 51 : int(x["end_exclusive"]) * 51]
                assert [round(a, 6) for a in v] == frames[x["motion"]]
        results.append(
            (
                name,
                hashlib.sha256(b).hexdigest(),
                720,
                "keypoints3d_optim",
                "matched_6dp",
                "unverified",
            )
        )
    write(
        "sources",
        "source_file sha256 frames field verification official_exclusion_check",
        results,
    )


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
