"""Check every stored sample against the optimized coordinates in the original files."""

import hashlib
import pickletools
import struct
import sys
from collections import defaultdict
from pathlib import Path

from motion import ROOT, read, write


# AIST++ v1.0: the downloaded file is normalized to stripped, nonempty lines
# with LF endings. Its original and normalized SHA-256 are documented in KAYNAKLAR.md.
IGNORE_LIST = ROOT / "data" / "aist_ignore_list.txt"
IGNORE_LIST_SHA256 = "3b12cc6245d7e23c852220e23d5c3fa941baf17824624afaf31f079b326eeb80"


def excluded_source_ids():
    lines = [line.strip() for line in IGNORE_LIST.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    normalized = "\n".join(lines) + "\n"
    if (len(lines) != 45 or len(set(lines)) != 45
            or hashlib.sha256(normalized.encode("utf-8")).hexdigest() != IGNORE_LIST_SHA256):
        raise ValueError("AIST++ v1.0 exclusion list is missing entries or has changed")
    return set(lines)


def validate_sources(names):
    excluded = {Path(name).stem for name in names} & excluded_source_ids()
    if excluded:
        raise ValueError("AIST++ excluded source(s): " + ", ".join(sorted(excluded)))


def verify(folder):
    frames = defaultdict(list)
    for x in read("frames"):
        frames[x["motion"]].extend(map(float, list(x.values())[2:]))
    results = []
    meta = read("motions")
    source_names = sorted({x["source_file"] for x in meta})
    validate_sources(source_names)
    for name in source_names:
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
                "not_excluded",
            )
        )
    write(
        "sources",
        "source_file sha256 frames field verification official_exclusion_check",
        results,
    )


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
