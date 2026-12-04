#!/usr/bin/env python3
"""Save marks into the editor's per-video project, so opening the video in the editor shows them.

seed_project.py VIDEO SEGMENTS [--exported OUT] [--force]
SEGMENTS uses the cut syntax ("0-246,968-1052@0/0.3"); a missing @lead/tail means auto.
Refuses to replace marks the video already has unless --force."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # works under python3 -I
import argparse, json

from winter_cut import engine, server


def hold(v):
    """The editor saves an auto hold as "auto" (or leaves it out); the cut syntax gives None. Same thing."""
    return None if v in (None, "", "auto") else float(v)


def marks(segments):
    return [(int(g["start"]), int(g["end"]), hold(g.get("lead")), hold(g.get("tail"))) for g in segments]


def nframes(video, cache):
    p = os.path.join(cache, "index.json")  # the editor's cached index, when it has opened this video
    try:
        with open(p) as f:
            return json.load(f)["nframes"]
    except (OSError, ValueError, KeyError):
        return engine.build_index(video)["nframes"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("segments")
    ap.add_argument("--exported", help="output file to record as this video's export")
    ap.add_argument("--force", action="store_true", help="replace marks the video already has")
    a = ap.parse_args()
    if a.exported and not os.path.exists(a.exported):
        sys.exit(f"{a.exported} doesn't exist")
    segs = [{"start": s, "end": e, "lead": lo, "tail": to} for s, e, lo, to in engine.parse_segments(a.segments)]
    cache = os.path.join(server.CACHE_ROOT, server.cache_key(a.video))
    n = nframes(a.video, cache)
    bad = [f"{g['start']}-{g['end']}" for g in segs if g["end"] >= n]
    if bad:
        sys.exit(f"segments past the last frame ({n - 1}): {', '.join(bad)}")
    cur = server.read_project(cache)
    old = cur.get("segments", [])
    try:
        same = marks(old) == marks(segs)
    except (KeyError, TypeError, ValueError):
        same = False
    if old and not same and not a.force:
        print(json.dumps({"ok": False, "reason": "video already has different marks", "existing": old}))
        sys.exit(1)
    cur["segments"] = segs
    if a.exported:
        cur["exported"] = os.path.abspath(a.exported)
    os.makedirs(cache, exist_ok=True)
    p = os.path.join(cache, "project.json")
    with open(p + ".tmp", "w") as f:
        json.dump(cur, f)
    os.replace(p + ".tmp", p)
    print(json.dumps({"ok": True, "project": p, "segments": len(segs)}))


main()
