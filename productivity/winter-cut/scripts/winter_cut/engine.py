#!/usr/bin/env python3
"""Frame-accurate "keep only these segments" cutter that re-encodes as little as possible.

Subcommands
  probe  IN WORKDIR [--every N]   frame/keyframe/scene index + labelled contact sheets
  frames IN WORKDIR RANGES        labelled tiles of specific frames, e.g. "240-252,960-972"
  cut    IN OUT SEGMENTS          keep SEGMENTS (inclusive frame ranges, e.g. "0-246,968-1052")
  audio  IN T0 T1                 loudness bars (dB per 20 ms) of the source audio between two times

Frame numbers are 0-based, in presentation order (same numbering as ffmpeg's select n).

How `cut` works: inside each kept segment, whole keyframe-to-keyframe groups are stream-copied
(bit-exact). Only the partial group at a segment's start (before its first keyframe) and end
(after its last keyframe) is re-encoded with x264 at near-lossless quality, using different
SPS/PPS ids so both parameter sets coexist in one stream. Audio is decoded, trimmed to the exact
same frame times and encoded once as AAC-LC, so sync stays exact across any number of joins.
Every copied piece is checked bit-exact against the source; any piece that fails is re-encoded.
The output is then checked: frame count, decode errors (software + VideoToolbox), per-frame SSIM
against the source frames, and A/V duration.
"""
import argparse, bisect, json, os, re, shutil, subprocess, sys, tempfile, threading

FF = ["ffmpeg", "-hide_banner", "-nostdin"]


class VcutError(Exception):
    pass


# lines ffmpeg writes for `-progress` (key=value), as opposed to its log messages
PROGRESS_LINE = re.compile(r"^(frame|fps|stream_\d+_\d+_q|bitrate|total_size|out_time(_us|_ms)?|dup_frames|drop_frames|"
                           r"speed|progress)=")


def run(cmd, check=True, on_frame=None, fps=None):
    """Run a command. With on_frame, an ffmpeg command reports its frame counter as it goes:
    on_frame(frames_done) is called about twice a second from a reader thread. ffmpeg only counts
    frames it encodes or decodes; for a stream copy pass fps and the output time is counted instead."""
    if on_frame is None:
        p = subprocess.run(cmd, capture_output=True, text=True)
    else:
        cmd = cmd[:1] + ["-progress", "pipe:2", "-nostats", "-stats_period", "0.5"] + cmd[1:]
        err = []
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as proc:
            def read_stderr():
                counted = False  # saw a frame= line: use those, not the output time
                for ln in proc.stderr:
                    if not PROGRESS_LINE.match(ln):
                        err.append(ln)
                    else:
                        try:
                            if ln.startswith("frame="):
                                counted = True
                                on_frame(int(ln[6:]))
                            elif fps and not counted and ln.startswith("out_time_us=") and ln[12:].strip().lstrip("-").isdigit():
                                on_frame(max(0, round(int(ln[12:]) / 1e6 * fps)))
                        except Exception:  # a broken progress callback must not stall the pipe
                            pass
            t = threading.Thread(target=read_stderr, daemon=True)
            t.start()
            out = proc.stdout.read()
            t.join()
        p = subprocess.CompletedProcess(cmd, proc.returncode, out, "".join(err))
    if check and p.returncode != 0:
        raise VcutError(f"command failed: {' '.join(cmd)}\n{p.stderr[-3000:]}")
    return p


def ffprobe_json(args):
    return json.loads(run(["ffprobe", "-v", "error", "-of", "json"] + args).stdout)


# ---------------------------------------------------------------- index
def build_index(src):
    info = ffprobe_json(["-show_entries",
                         "stream=index,codec_type,codec_name,width,height,r_frame_rate,time_base,"
                         "pix_fmt,color_range,color_space,color_transfer,color_primaries,"
                         "sample_rate,channels,bit_rate:format=duration", src])
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    pk = ffprobe_json(["-select_streams", "v:0", "-show_entries", "packet=pts_time,flags", src])["packets"]
    pk = [p for p in pk if p.get("pts_time") not in (None, "N/A")]
    order = sorted(range(len(pk)), key=lambda i: float(pk[i]["pts_time"]))
    frame_of = {pi: fi for fi, pi in enumerate(order)}  # packet (decode) index -> frame index
    pts = [float(pk[i]["pts_time"]) for i in order]
    keys = [fi for fi, pi in enumerate(order) if "K" in pk[pi].get("flags", "")]
    dec = [frame_of[pi] for pi in range(len(pk))]  # frame indices in decode order
    num, den = map(int, v["r_frame_rate"].split("/"))
    fps = num / den if den else 30.0
    return {"src": src, "video": v, "audio": a, "fps": fps, "pts": pts, "keys": keys, "dec": dec,
            "nframes": len(pts), "duration": float(info["format"]["duration"])}


def frame_dur(idx, i):
    pts = idx["pts"]
    if i + 1 < len(pts):
        return pts[i + 1] - pts[i]
    return 1.0 / idx["fps"]


def t_start(idx, i):  # a time safely inside frame i's slot, used for trim start
    return idx["pts"][i] - 0.25 * frame_dur(idx, max(i - 1, 0))


def t_end(idx, i_excl):  # trim end: just before frame i_excl
    if i_excl >= idx["nframes"]:
        return idx["pts"][-1] + frame_dur(idx, idx["nframes"] - 1) * 0.75
    return idx["pts"][i_excl] - 0.25 * frame_dur(idx, i_excl - 1)


def nearest_frame(idx, t):
    pts = idx["pts"]
    j = bisect.bisect_left(pts, t)
    if j == 0:
        return 0
    if j >= len(pts):
        return len(pts) - 1
    return j if abs(pts[j] - t) < abs(pts[j - 1] - t) else j - 1


def scene_cuts(idx, thresh=0.25):
    p = run(FF + ["-i", idx["src"], "-an", "-vf", f"select='gt(scene,{thresh})',showinfo",
                  "-f", "null", "-"], check=False)
    ts = [float(m) for m in re.findall(r"pts_time:([0-9.]+)", p.stderr)]
    return sorted({nearest_frame(idx, t) for t in ts})


# ---------------------------------------------------------------- sheets
def tile_frames(src, frame_list, out_png, labels, cols=10, width=180):
    from PIL import Image, ImageDraw, ImageFont
    tmp = tempfile.mkdtemp(prefix="vcut_tiles_")
    try:
        # merge consecutive frames into between() runs; keep each select expression short
        # (ffmpeg's expression parser fails on long chains)
        terms, run_start, prev = [], None, None
        for n in sorted(set(frame_list)):
            if prev is not None and n == prev + 1:
                prev = n
                continue
            if run_start is not None:
                terms.append(f"between(n,{run_start},{prev})")
            run_start = prev = n
        if run_start is not None:
            terms.append(f"between(n,{run_start},{prev})")
        files = []
        for c in range(0, len(terms), 20):
            expr = "+".join(terms[c:c + 20])
            run(FF + ["-v", "error", "-i", src, "-an", "-vf", f"select='{expr}',scale={width}:-2",
                      "-fps_mode", "passthrough", os.path.join(tmp, f"c{c:05d}_%04d.png")])
            files += sorted(f for f in os.listdir(tmp) if f.startswith(f"c{c:05d}_"))
        imgs = [Image.open(os.path.join(tmp, f)).convert("RGB") for f in files]
        if not imgs:
            sys.exit("no frames extracted")
        w, h = imgs[0].size
        rows = (len(imgs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * w, rows * h), "black")
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 16)
        except Exception:
            font = ImageFont.load_default()
        d = ImageDraw.Draw(sheet)
        for i, im in enumerate(imgs):
            x, y = (i % cols) * w, (i // cols) * h
            sheet.paste(im, (x, y))
            lab = labels[i] if i < len(labels) else ""
            tw = d.textlength(lab, font=font)
            d.rectangle([x, y, x + tw + 6, y + 20], fill="black")
            d.text((x + 3, y + 1), lab, fill="yellow", font=font)
        sheet.save(out_png)
        return len(imgs)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def parse_ranges(s):
    out = []
    for part in s.replace(" ", "").split(","):
        if not part:
            continue
        a, b = part.split("-")
        a, b = int(a), int(b)
        if b < a:
            sys.exit(f"bad range {part}")
        out.append((a, b))
    return out


# ---------------------------------------------------------------- probe / frames
def cmd_probe(a):
    os.makedirs(a.workdir, exist_ok=True)
    idx = build_index(a.input)
    cuts = scene_cuts(idx)
    every = a.every or max(1, round(idx["fps"] / 2))  # default ~2 per second
    frames = list(range(0, idx["nframes"], every))
    per_sheet = 60
    sheets = []
    for k in range(0, len(frames), per_sheet):
        fl = frames[k:k + per_sheet]
        png = os.path.join(a.workdir, f"sheet_{k // per_sheet:02d}.png")
        tile_frames(a.input, fl, png, [f"f{n} {idx['pts'][n]:.2f}s" for n in fl])
        sheets.append(png)
    summary = {
        "input": a.input, "codec": idx["video"]["codec_name"],
        "size": f"{idx['video'].get('width')}x{idx['video'].get('height')}",
        "fps": round(idx["fps"], 3), "nframes": idx["nframes"], "duration": idx["duration"],
        "audio": bool(idx["audio"]),
        "keyframes": idx["keys"], "scene_cut_frames": cuts,
        # shots shorter than ~0.5 s can fall between contact-sheet samples: check them frame by frame
        "short_shots": [f"{a}-{b - 1}" for a, b in zip([0] + cuts, cuts + [idx["nframes"]])
                        if b - a < max(2, int(idx["fps"] / 2))],
        "note": "scene_cut_frames = first frame of each new shot; a segment usually ends at cut-1",
        "sheets": sheets, "sheet_step_frames": every,
    }
    with open(os.path.join(a.workdir, "probe.json"), "w") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


def cmd_frames(a):
    os.makedirs(a.workdir, exist_ok=True)
    idx = build_index(a.input)
    fl = []
    for s, e in parse_ranges(a.ranges):
        fl += [n for n in range(s, e + 1) if n < idx["nframes"]]
    png = os.path.join(a.workdir, a.name)
    tile_frames(a.input, fl, png, [f"f{n}" for n in fl], cols=a.cols, width=150)
    print(png)


# ---------------------------------------------------------------- cut
def pick_param_id(src):
    p = run(FF + ["-v", "debug", "-i", src, "-map", "0:v:0", "-c", "copy", "-bsf:v", "trace_headers",
                  "-frames:v", "1", "-f", "null", "-"], check=False)
    used = {int(m) for m in re.findall(r"(?:seq|pic)_parameter_set_id\s+\S+\s+=\s+(\d+)", p.stderr)}
    for i in range(1, 32):
        if i not in used:
            return i
    return 0


MIN_COPY = 6  # frames; shorter copy pieces are folded into the re-encoded neighbours


def copy_end(dec, k, limit):
    """Last frame E <= limit such that the packets from keyframe k onward, taken in decode
    order, decode exactly frames k..E: nothing earlier, nothing later, no gaps. Stream-copying
    those packets shows k..E bit-exact without any frame after the cut. With B-frames this
    lands on every anchor frame (every 2-4 frames), so at most a few frames past E still need
    re-encoding. Returns k - 1 if no such E exists (e.g. an open GOP)."""
    try:
        p = dec.index(k)
    except ValueError:
        return k - 1
    best, hi, count = k - 1, -1, 0
    for f in dec[p:]:
        if f < k:  # open GOP: a frame from before the keyframe decodes after it; don't copy into it
            return k - 1
        hi = max(hi, f)
        count += 1
        if hi > limit:
            break
        if hi == k + count - 1:
            best = hi
    return best


def plan_segment(keys, s, e, dec=None):
    """Split inclusive [s,e] into [(kind, a, b_excl)] with kind in {copy, enc}.

    Start: frames before the first keyframe in the segment depend on an earlier keyframe
    that is cut away, so they are re-encoded. From that keyframe on everything is
    stream-copied up to the last cleanly decodable frame <= e (copy_end), and only the
    remaining few frames are re-encoded. Without `dec` (decode order), the copy stops at the
    last keyframe instead (whole-GOP copying)."""
    b = e + 1
    k1 = next((k for k in keys if k >= s), None)
    if k1 is None or k1 > e:
        return [("enc", s, b)]
    kl = max(k for k in keys if k <= b)
    if dec is not None:
        kl = max(k for k in keys if k <= e)
        end = copy_end(dec, kl, e) + 1  # exclusive
        if end <= kl:  # can't stop cleanly inside this GOP: copy whole GOPs before it
            end = kl
    else:
        end = kl
    if end - k1 < MIN_COPY and (s < k1 or end < b):
        # a sliver of copy between re-encoded frames only adds joins: re-encode it all
        return [("enc", s, b)]
    out = []
    if s < k1:
        out.append(("enc", s, k1))
    out.append(("copy", k1, end))
    if end < b:
        out.append(("enc", end, b))
    return out


def encode_piece(idx, a_, b_, out_ts, param_id, crf, hold=0, on_frame=None):
    """Re-encode frames [a_, b_). With hold>0, encode frame a_ only, shown (1+hold) times (a still)."""
    v = idx["video"]
    keys = idx["keys"]
    kprev = max((k for k in keys if k <= a_), default=0)
    seek = max(0.0, idx["pts"][kprev] - 0.5)
    col = []
    for opt, key in (("-color_range", "color_range"), ("-colorspace", "color_space"),
                     ("-color_trc", "color_transfer"), ("-color_primaries", "color_primaries")):
        if v.get(key) and v[key] != "unknown":
            col += [opt, v[key]]
    xp = "repeat-headers=1:bframes=0" + (f":sps-id={param_id}" if param_id is not None else "")
    vf = f"trim=start={t_start(idx, a_):.6f}:end={t_end(idx, b_):.6f},setpts=PTS-STARTPTS"
    if hold:
        vf += f",fps={idx['fps']:.6f},tpad=stop_mode=clone:stop={hold}"
    run(FF + ["-v", "error", "-y", "-ss", f"{seek:.6f}", "-copyts", "-i", idx["src"], "-map", "0:v:0",
              "-vf", vf, "-fps_mode", "passthrough", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
              "-profile:v", "high", "-pix_fmt", "yuv420p", "-x264-params", xp] + col +
        ["-f", "mpegts", out_ts], on_frame=on_frame)


def copy_piece(idx, a_, b_, out_ts):
    run(FF + ["-v", "error", "-y", "-ss", f"{idx['pts'][a_]:.6f}", "-i", idx["src"], "-map", "0:v:0",
              "-c", "copy", "-frames:v", str(b_ - a_), "-bsf:v", "h264_mp4toannexb",
              "-f", "mpegts", out_ts])


def frame_hashes(path, on_frame=None):
    out = run(FF + ["-v", "error", "-i", path, "-map", "0:v:0", "-fps_mode", "passthrough",
                    "-f", "framemd5", "-"], on_frame=on_frame).stdout
    return [ln.split(",")[-1].strip() for ln in out.splitlines() if ln and not ln.startswith("#")]


def count_frames(path):
    o = ffprobe_json(["-select_streams", "v:0", "-count_frames", "-show_entries", "stream=nb_read_frames", path])
    return int(o["streams"][0]["nb_read_frames"])


# ---------------------------------------------------------------- speech at the cut
def _parse_rms_lines(text, offset=0.0):
    out, t = [], None
    for ln in text.splitlines():
        m = re.search(r"pts_time:(-?[0-9.]+)", ln)
        if m:
            t = float(m.group(1))
            continue
        m = re.search(r"RMS_level=(\S+)", ln)
        if m and t is not None:
            try:
                db = float(m.group(1))
            except ValueError:
                db = -120.0
            out.append([offset + t, max(db, -120.0)])
    return out


def audio_rms(src, t0, t1, win=0.02):
    """[(t, dB)] per `win`-second window of the source audio between t0 and t1."""
    t0 = max(0.0, t0)
    if t1 <= t0:
        return []
    p = run(FF + ["-v", "error", "-ss", f"{t0:.4f}", "-t", f"{t1 - t0:.4f}", "-i", src, "-vn", "-af",
                  f"aresample=48000,asetnsamples=n={int(48000 * win)},astats=metadata=1:reset=1,"
                  "ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-", "-f", "null", "-"], check=False)
    return [tuple(x) for x in _parse_rms_lines(p.stdout + p.stderr, offset=t0)]


class RmsTrack(list):
    """Precomputed [[t, dB], ...] (still a plain JSON-able list) with its timestamps kept for bisecting,
    so slicing per cut is O(log n) instead of rebuilding the timestamp list every call."""

    def __init__(self, rows=()):
        super().__init__(rows)
        self.ts = [x[0] for x in self]


def build_audio_rms(src, win=0.02):
    """Single-pass [[t, dB], ...] over the whole source audio so speech detection needs no extra ffmpeg calls."""
    p = run(FF + ["-v", "error", "-i", src, "-vn", "-af",
                  f"aresample=48000,asetnsamples=n={int(48000 * win)},astats=metadata=1:reset=1,"
                  "ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-", "-f", "null", "-"], check=False)
    return RmsTrack(_parse_rms_lines(p.stdout + p.stderr))


def slice_audio_rms(rms, t0, t1):
    """Slice precomputed [[t, dB], ...] to [(t, dB)] for max(0.0, t0) <= t < t1."""
    t0 = max(0.0, t0)
    if not rms or t1 <= t0:
        return []
    ts = rms.ts if isinstance(rms, RmsTrack) else [x[0] for x in rms]
    lo = bisect.bisect_left(ts, t0)
    hi = bisect.bisect_left(ts, t1)
    return [(rms[i][0], rms[i][1]) for i in range(lo, hi)]


def speech_overhang(idx, cut_t, direction, max_s=0.4, drop_db=8.0, pause_db=8.0, rms=None):
    """Seconds of speech that continues past a cut (direction=+1: after a segment end,
    -1: before a segment start). Holds only when, within max_s, the sound falls into a real
    pause: the quietest point is >= drop_db below the level right at the cut AND >= pause_db
    below the median level of the surrounding 3 s. Continuous music never qualifies."""
    if rms is not None and not isinstance(rms, RmsTrack):
        rms = RmsTrack(rms)
    get_rms = (lambda a, b: slice_audio_rms(rms, a, b)) if rms is not None else (lambda a, b: audio_rms(idx["src"], a, b))
    if direction > 0:
        w = get_rms(cut_t, min(cut_t + max_s, idx["duration"]))
        near = [db for t, db in w if t < cut_t + 0.06]
        ctx = get_rms(cut_t - 3.0, cut_t)
    else:
        w = get_rms(cut_t - max_s, cut_t)
        near = [db for t, db in w if t >= cut_t - 0.06]
        ctx = get_rms(cut_t, min(cut_t + 3.0, idx["duration"]))
    if len(w) < 4 or not near or len(ctx) < 10:
        return 0.0
    tq, dq = min(w, key=lambda x: x[1])
    median = sorted(db for _, db in ctx)[len(ctx) // 2]
    if max(near) - dq < drop_db or median - dq < pause_db:
        return 0.0
    return (tq - cut_t) if direction > 0 else (cut_t - (tq + 0.02))


# ---------------------------------------------------------------- cut
def parse_segments(s):
    """'0-246,968-1052@0.1/0.3' -> [(s, e, lead_s|None, tail_s|None)]; @lead/tail overrides auto-detect."""
    out = []
    for a, b, l, t in re.findall(r"(\d+)-(\d+)(?:@([0-9.]+)/([0-9.]+))?", s):
        a, b = int(a), int(b)
        if b < a:
            raise VcutError(f"bad range {a}-{b}")
        out.append((a, b, float(l) if l else None, float(t) if t else None))
    if not out:
        raise VcutError("no segments parsed")
    return out


def uniform_decode_delay(pieces, fps, work):
    """Give every piece the same decode delay (in frames) before joining.

    Stream-copied pieces with B-frames decode a few frames ahead of their first displayed
    frame (dts < pts); re-encoded pieces have no B-frames (dts == pts). Joined as-is, decode
    timestamps run backwards at every join into a copied piece, ffmpeg squashes them, and
    the video track ends up short, so Apple players can drop the last frames. Rewriting each
    piece's dts as first_pts + (i - D) / fps, with D the deepest reordering of any piece, keeps
    every dts <= its pts and makes decode time continuous across joins. Display times are
    untouched. Constant frame rate only; variable frame rate pieces are left alone."""
    fd = 1.0 / fps
    info = []
    for p in pieces:
        o = ffprobe_json(["-select_streams", "v:0", "-show_entries", "packet=pts_time", p])
        pts = [float(x["pts_time"]) for x in o.get("packets", []) if x.get("pts_time") not in (None, "N/A")]
        s = sorted(pts)
        if any(abs((b - a) - fd) > fd * 0.25 for a, b in zip(s, s[1:])):
            return pieces
        rank = {round(t, 6): r for r, t in enumerate(s)}
        info.append(max([0] + [i - rank[round(t, 6)] for i, t in enumerate(pts)]))
    depth = max(info) if info else 0
    if depth == 0:
        return pieces
    out = []
    for i, p in enumerate(pieces):
        q = os.path.join(work, f"u{i:03d}.ts")
        run(FF + ["-v", "error", "-y", "-i", p, "-map", "0:v:0", "-c", "copy", "-bsf:v",
                  f"setts=pts=PTS:dts=STARTPTS+round((N-{depth})/({fps!r}*TB))", "-f", "mpegts", q])
        out.append(q)
    return out


def cut(src, out, segments, crf=12, hold=True, force=False, progress=None, idx=None, rms=None):
    """Keep `segments` [(start, end_inclusive, lead_s|None, tail_s|None)] of `src`, write `out`.
    Returns the verification report (report["ok"] says whether every check passed).
    progress(message, fraction, live) is called as work proceeds: live=False for each step (a log
    line), live=True for the running count inside a long step (replaces the previous live line)."""
    def prog(msg, frac):
        if progress:
            progress(msg, frac, False)

    def ticker(msg, f0, f1, total):
        """on_frame callback for run(): '<msg>: frame n of total', moving the bar from f0 to f1"""
        total = max(1, total)

        def tick(n):
            if progress:
                n = min(n, total)
                progress(f"{msg}: frame {n:,} of {total:,}", f0 + (f1 - f0) * n / total, True)
        return tick
    if rms is not None and not isinstance(rms, RmsTrack):
        rms = RmsTrack(rms)  # once, not per segment
    if os.path.exists(out) and not force:
        raise VcutError(f"{out} exists")
    if os.path.abspath(out) == os.path.abspath(src):
        raise VcutError("output would overwrite the source")
    prog("indexing source", 0.0)
    idx = idx or build_index(src)
    fps = idx["fps"]
    raw = sorted((int(s), int(e), lo, to) for s, e, lo, to in segments)
    if not raw:
        raise VcutError("no segments")
    for s, e, _, _ in raw:
        if s < 0 or e < s or e >= idx["nframes"]:
            raise VcutError(f"segment {s}-{e} is outside frames 0-{idx['nframes'] - 1}")
    for x, y in zip(raw, raw[1:]):
        if y[0] <= x[1]:
            raise VcutError(f"segments {x[0]}-{x[1]} and {y[0]}-{y[1]} overlap")
    # touching segments play as one continuous run (holds at the join are 0 anyway), so plan them as
    # one: otherwise the second one's frames before its first keyframe would be re-encoded for nothing
    joined = [raw[0]]
    for s, e, lo, to in raw[1:]:
        if s == joined[-1][1] + 1:
            joined[-1] = (joined[-1][0], e, joined[-1][2], to)
        else:
            joined.append((s, e, lo, to))
    raw = joined
    prog("checking speech at cuts", 0.03)
    # decide held frames (lead/tail) so speech crossing a cut isn't chopped
    segs = []
    for i, (s, e, lo, to) in enumerate(raw):
        start_t, end_t = idx["pts"][s], idx["pts"][e] + frame_dur(idx, e)
        prev_end = idx["pts"][raw[i - 1][1]] + frame_dur(idx, raw[i - 1][1]) if i else 0.0
        next_start = idx["pts"][raw[i + 1][0]] if i + 1 < len(raw) else idx["duration"]
        if idx["audio"] and hold:
            lead = lo if lo is not None else speech_overhang(idx, start_t, -1, rms=rms)
            tail = to if to is not None else speech_overhang(idx, end_t, +1, rms=rms)
        else:
            lead, tail = lo or 0.0, to or 0.0
        lead_n = int(round(min(lead, start_t, max(0.0, start_t - prev_end) / 2 if i else start_t) * fps))
        tail_n = int(round(min(tail, max(0.0, next_start - end_t) / (2 if i + 1 < len(raw) else 1)) * fps))
        segs.append({"s": s, "e": e, "lead": lead_n, "tail": tail_n})
    is_h264 = idx["video"]["codec_name"] == "h264"
    param_id = pick_param_id(src) if is_h264 else None
    work = tempfile.mkdtemp(prefix="vcut_")
    report = {"pieces": [], "copied_frames": 0, "encoded_frames": 0, "held_frames": 0}
    try:
        if is_h264:
            prog("hashing source frames", 0.08)
        src_hash = frame_hashes(src, ticker("hashing source frames", 0.08, 0.30, idx["nframes"])) if is_h264 else []
        pieces = []
        total = sum(g["e"] - g["s"] + 1 for g in segs)
        done = [0]
        P0, P1 = 0.30, 0.65  # the pieces share this part of the bar, by frame count

        def add(kind, a_, b_, hold=0):
            ts = os.path.join(work, f"p{len(pieces):03d}.ts")
            f0 = P0 + (P1 - P0) * done[0] / total
            f1 = P0 + (P1 - P0) * (done[0] + b_ - a_) / total
            if kind == "copy":
                copy_piece(idx, a_, b_, ts)
                if frame_hashes(ts, ticker(f"checking copied frames {a_}-{b_ - 1}", f0, f1, b_ - a_)) != src_hash[a_:b_]:
                    prog(f"copy {a_}-{b_ - 1} not bit-exact, re-encoding it", None)
                    kind = "enc"
            if kind in ("enc", "hold"):
                want = hold + 1 if kind == "hold" else b_ - a_
                encode_piece(idx, a_, b_, ts, param_id, crf, hold=hold,
                             on_frame=ticker(f"re-encoding frames {a_}-{b_ - 1}", f0, f1, want))
                n = count_frames(ts)
                if n != want:
                    raise VcutError(f"{kind} piece {a_}-{b_ - 1}: got {n} frames, want {want}")
            done[0] += b_ - a_
            prog(f"{kind} frames {a_}-{b_ - 1}", f1)
            pieces.append(ts)
            if kind == "hold":
                report["held_frames"] += hold
                report["encoded_frames"] += 1
            else:
                report["copied_frames" if kind == "copy" else "encoded_frames"] += b_ - a_
            report["pieces"].append({"kind": kind, "frames": f"{a_}-{b_ - 1}" + (f" +{hold} held" if hold else ""),
                                     "src_time": f"{idx['pts'][a_]:.3f}-{idx['pts'][b_ - 1] + frame_dur(idx, b_ - 1):.3f}"})

        for g in segs:
            s, e, lead, tail = g["s"], g["e"], g["lead"], g["tail"]
            if s == e and (lead or tail):  # one-frame segment: a single still
                add("hold", s, s + 1, lead + tail)
                continue
            if lead:  # frame s shown lead+1 times
                add("hold", s, s + 1, lead)
            lo, hi = s + (1 if lead else 0), e - (1 if tail else 0)
            if lo <= hi:
                for k, a_, b_ in (plan_segment(idx["keys"], lo, hi, idx["dec"]) if is_h264 else [("enc", lo, hi + 1)]):
                    add(k, a_, b_)
            if tail:  # frame e shown tail+1 times
                add("hold", e, e + 1, tail)

        prog("joining pieces + audio", P1)
        out_frames = sum(g["e"] - g["s"] + 1 + g["lead"] + g["tail"] for g in segs)
        pieces = uniform_decode_delay(pieces, fps, work)
        lst = os.path.join(work, "list.txt")
        with open(lst, "w") as f:
            f.writelines(f"file '{p}'\n" for p in pieces)
        vid = os.path.join(work, "video.mp4")
        tb = idx["video"].get("time_base", "1/15360").split("/")[-1]
        run(FF + ["-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                  "-video_track_timescale", tb, vid])
        cmd = FF + ["-v", "error", "-y", "-i", vid]
        if idx["audio"]:
            # audio = real time span of the segment, extended by exactly the held frames' duration
            parts = []
            for i, g in enumerate(segs):
                a0 = idx["pts"][g["s"]] - g["lead"] / fps
                a1 = idx["pts"][g["e"]] + frame_dur(idx, g["e"]) + g["tail"] / fps
                parts.append(f"[1:a]atrim=start={a0:.6f}:end={a1:.6f},asetpts=PTS-STARTPTS[a{i}]")
            fc = ";".join(parts) + ";" + "".join(f"[a{i}]" for i in range(len(segs))) + \
                f"concat=n={len(segs)}:v=0:a=1[aout]"
            abr = max(192000, int(idx["audio"].get("bit_rate") or 0))
            cmd += ["-i", src, "-filter_complex", fc, "-map", "0:v", "-map", "[aout]",
                    "-c:a", "aac", "-b:a", str(min(abr, 320000))]
        else:
            cmd += ["-map", "0:v"]
        cmd += ["-c:v", "copy", "-video_track_timescale", tb, "-movflags", "+faststart", out]
        run(cmd, on_frame=ticker("writing the output file", 0.67, 0.72, out_frames), fps=fps)
        report["segments"] = [{"frames": f"{g['s']}-{g['e']}", "lead_hold_s": round(g["lead"] / fps, 3),
                               "tail_hold_s": round(g["tail"] / fps, 3)} for g in segs]
        report.update(verify(idx, segs, out, prog, ticker))
        report["output"] = out
        prog("done" if report["ok"] else "VERIFY FAILED", 1.0)
        return report
    finally:
        shutil.rmtree(work, ignore_errors=True)


def cli_progress(msg, frac, live):
    """steps on their own line; live counts overwrite one line (only on a terminal)"""
    pct = "" if frac is None else f"{frac:4.0%}"
    tty = sys.stderr.isatty()
    if not live:
        print(f"{chr(13) + chr(27) + '[K' if tty else ''}[{pct}] {msg}", file=sys.stderr)
    elif tty:
        print(f"\r\033[K[{pct}] {msg}", end="", file=sys.stderr, flush=True)


def cmd_cut(a):
    if os.path.exists(a.output) and not a.force:
        sys.exit(f"{a.output} exists (use --force to overwrite)")
    report = cut(a.input, a.output, parse_segments(a.segments), crf=a.crf, hold=not a.no_hold,
                 force=a.force, progress=cli_progress)
    print(json.dumps(report, indent=1))
    if not report["ok"]:
        sys.exit("VERIFY FAILED - see report above")


def verify(idx, segs, out, prog=None, ticker=None):
    """prog(msg, frac) logs each check; ticker(msg, f0, f1, total) makes an on_frame callback (see cut)."""
    prog = prog or (lambda m, f: None)
    ticker = ticker or (lambda *a: None)
    want = sum(g["e"] - g["s"] + 1 + g["lead"] + g["tail"] for g in segs)
    real = sum(g["e"] - g["s"] + 1 for g in segs)
    hw = sys.platform == "darwin"
    prog("verifying: counting output frames", 0.72)
    got = count_frames(out)
    f = 0.74
    span = 0.06 if hw else 0.09
    prog("verifying: decoding the output (software)", f)
    sw = run(FF + ["-v", "error", "-i", out, "-f", "null", "-"], check=False,
             on_frame=ticker("verifying: software decode", f, f + span, want)).stderr.strip()
    f += span
    vt = ""
    if hw:
        prog("verifying: decoding the output (VideoToolbox)", f)
        vt = run(FF + ["-v", "error", "-hwaccel", "videotoolbox", "-i", out, "-f", "null", "-"], check=False,
                 on_frame=ticker("verifying: VideoToolbox decode", f, f + span, want)).stderr.strip()
        f += span
    prog("verifying: comparing every frame with the source (SSIM)", f)
    # compare every non-held output frame with its source frame
    src_sel = "+".join(f"between(n,{g['s']},{g['e']})" for g in segs)
    out_ranges, pos, joins = [], 0, []
    for g in segs:
        out_ranges.append((pos + g["lead"], pos + g["lead"] + g["e"] - g["s"]))
        pos += g["lead"] + g["e"] - g["s"] + 1 + g["tail"]
        joins.append(pos)
    out_sel = "+".join(f"between(n,{a},{b})" for a, b in out_ranges)
    fd, statf = tempfile.mkstemp(suffix=".ssim")
    os.close(fd)
    run(FF + ["-v", "error", "-i", out, "-i", idx["src"], "-filter_complex",
              f"[1:v]select='{src_sel}',setpts=N/FRAME_RATE/TB[ref];"
              f"[0:v]select='{out_sel}',setpts=N/FRAME_RATE/TB[o];"
              f"[o][ref]ssim=stats_file={statf}", "-f", "null", "-"], check=False,
        on_frame=ticker("verifying: comparing frames with the source", f, 0.99, real))
    with open(statf) as fh:
        vals = [float(m) for m in re.findall(r"All:([0-9.]+)", fh.read())]
    os.remove(statf)
    d = ffprobe_json(["-show_entries", "stream=codec_type,duration", out])["streams"]
    durs = {s["codec_type"]: float(s.get("duration", 0)) for s in d}
    worst = min(vals) if vals else 0.0
    # the video track must be exactly as long as its frames (a short track = squashed decode
    # timestamps, and Apple players drop the frames past the end)
    vlen_ok = abs(durs.get("video", 0) - want / idx["fps"]) < 0.5 / idx["fps"]
    ok = (got == want and not sw and not vt and len(vals) == real and worst > 0.97 and vlen_ok and
          ("audio" not in durs or abs(durs["audio"] - durs["video"]) < 0.06))
    return {"ok": ok, "frames": got, "frames_expected": want, "sw_decode_errors": sw[:500],
            "videotoolbox_decode_errors": vt[:500], "ssim_min": round(worst, 4),
            "ssim_mean": round(sum(vals) / len(vals), 4) if vals else None, "durations": durs,
            "video_length_ok": vlen_ok,
            "join_frames_in_output": joins[:-1]}

def cmd_audio(a):
    for t, db in audio_rms(a.input, a.t0, a.t1, win=0.04):
        print(f"{t:8.2f} {db:6.1f} " + "#" * max(0, int((db + 60) / 1.5)))


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("probe"); p.add_argument("input"); p.add_argument("workdir")
    p.add_argument("--every", type=int, help="sheet step in frames (default ~0.5s)")
    p.set_defaults(fn=cmd_probe)
    p = sp.add_parser("frames"); p.add_argument("input"); p.add_argument("workdir"); p.add_argument("ranges")
    p.add_argument("--name", default="frames.png"); p.add_argument("--cols", type=int, default=10)
    p.set_defaults(fn=cmd_frames)
    p = sp.add_parser("cut"); p.add_argument("input"); p.add_argument("output"); p.add_argument("segments")
    p.add_argument("--crf", type=int, default=12); p.add_argument("--force", action="store_true")
    p.add_argument("--no-hold", action="store_true", help="never hold frames for speech crossing a cut")
    p.set_defaults(fn=cmd_cut)
    p = sp.add_parser("audio"); p.add_argument("input"); p.add_argument("t0", type=float)
    p.add_argument("t1", type=float); p.set_defaults(fn=cmd_audio)
    a = ap.parse_args()
    try:
        a.fn(a)
    except VcutError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
