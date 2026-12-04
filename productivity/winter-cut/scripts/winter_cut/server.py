"""Local web UI for marking one person's sections in a video and cutting them out.

Run:  python3 -m winter_cut [VIDEO] [--port 8765] [--no-browser]
Everything runs on 127.0.0.1; frames/audio are cached under ~/Library/Caches/winter-cut.
"""
import argparse, glob, hashlib, json, mimetypes, os, re, shutil, subprocess, sys, threading, time, traceback
import webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from . import engine

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "static")
CACHE_ROOT = os.path.expanduser(os.environ.get("WINTER_CUT_CACHE", "~/Library/Caches/winter-cut"))
FRAME_H = 720  # cached preview frame height
STREAM_THRESHOLD = int(os.environ.get("WINTER_CUT_STREAM_THRESHOLD", "900"))
CACHE_MAX_BYTES = int(os.environ.get("WINTER_CUT_CACHE_MAX_MB", "2048")) * 1024 * 1024
_DISPOSABLE_CACHE = ("frames", "ondemand", "frames.done", "audio.m4a", "rms.json", "index.json", "scenes.json")


def _entry_bytes(path):
    if os.path.isfile(path) or os.path.islink(path):
        try:
            return os.path.getsize(path)
        except OSError:
            return 0
    total = 0
    for root, _, files in os.walk(path):
        for fn in files:
            try:
                total += os.path.getsize(os.path.join(root, fn))
            except OSError:
                pass
    return total


def prune_cache(keep_key=None):
    """Evict disposable cache files (frames/audio/index) from oldest video dirs when over CACHE_MAX_BYTES.
    Never removes project.json so user marks and exported flags survive."""
    if CACHE_MAX_BYTES <= 0 or not os.path.isdir(CACHE_ROOT):
        return
    entries = []
    total = 0
    for name in os.listdir(CACHE_ROOT):
        d = os.path.join(CACHE_ROOT, name)
        if not os.path.isdir(d):
            continue
        sz = sum(_entry_bytes(os.path.join(d, item)) for item in _DISPOSABLE_CACHE if os.path.exists(os.path.join(d, item)))
        total += sz
        if sz > 0 and name != keep_key:
            try:
                mtime = os.path.getmtime(d)
            except OSError:
                mtime = 0
            entries.append((mtime, d, sz))
    if total <= CACHE_MAX_BYTES:
        return
    entries.sort()
    for _, d, sz in entries:
        if total <= CACHE_MAX_BYTES:
            break
        for item in _DISPOSABLE_CACHE:
            p = os.path.join(d, item)
            if os.path.isdir(p):
                shutil.rmtree(p, ignore_errors=True)
            elif os.path.exists(p):
                try:
                    os.unlink(p)
                except OSError:
                    pass
        total -= sz


# ---------------------------------------------------------------- per-video state
class Session:
    def __init__(self, path):
        self.path = os.path.abspath(os.path.expanduser(path))
        if not os.path.isfile(self.path):
            raise engine.VcutError(f"no such file: {self.path}")
        key = cache_key(self.path)
        self.key = key
        self.cache = os.path.join(CACHE_ROOT, key)
        os.makedirs(os.path.join(self.cache, "frames"), exist_ok=True)
        try:
            os.utime(self.cache, None)
        except OSError:
            pass
        self.idx = self._load_or("index.json", lambda: engine.build_index(self.path))
        self.idx["src"] = self.path
        self.scene_cuts = self._load_or("scenes.json", lambda: engine.scene_cuts(self.idx))
        self._stop = threading.Event()
        self._proc = None
        self._proc_lock = threading.Lock()
        self._frame_locks = {}
        self._frame_locks_mu = threading.Lock()
        self.rms = None
        self._rms_ready = threading.Event()
        done_flag = os.path.join(self.cache, "frames.done")
        self.streaming = (self.idx["nframes"] > STREAM_THRESHOLD) and not os.path.exists(done_flag)
        self.frames_ready = self.idx["nframes"] if (self.streaming or os.path.exists(done_flag)) else 0
        self.audio_ready = False
        self.lock = threading.Lock()
        if not self.idx["audio"]:
            self._rms_ready.set()
        threading.Thread(target=self._extract_audio, daemon=True).start()
        threading.Thread(target=self._build_rms, daemon=True).start()
        threading.Thread(target=self._extract_frames, daemon=True).start()
        threading.Thread(target=prune_cache, kwargs={"keep_key": self.key}, daemon=True).start()

    def close(self):
        self._stop.set()
        with self._proc_lock:
            proc = self._proc
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()

    def _load_or(self, name, fn):
        p = os.path.join(self.cache, name)
        if os.path.exists(p):
            try:
                with open(p) as f:
                    return json.load(f)
            except (OSError, ValueError):
                pass
        v = fn()
        tmp = f"{p}.tmp.{threading.get_ident()}"
        with open(tmp, "w") as f:
            json.dump(v, f)
        os.replace(tmp, p)
        return v

    def _extract_audio(self):
        if not self.idx["audio"] or self._stop.is_set():
            return
        aud = os.path.join(self.cache, "audio.m4a")
        if not os.path.exists(aud):
            # re-encode to plain AAC-LC starting at t=0 so the browser's clock matches frame pts
            tmp = f"{aud}.tmp.{threading.get_ident()}.m4a"
            try:
                engine.run(engine.FF + ["-v", "error", "-y", "-i", self.path, "-map", "0:a:0", "-c:a", "aac",
                                        "-b:a", "160k", tmp])
                if self._stop.is_set():
                    return
                os.replace(tmp, aud)
            finally:
                if os.path.exists(tmp):
                    try:
                        os.unlink(tmp)
                    except OSError:
                        pass
        self.audio_ready = True

    def _build_rms(self):
        # its own single decode pass, so hold suggestions don't wait behind the m4a re-encode
        try:
            if self.idx["audio"] and not self._stop.is_set():
                self.rms = engine.RmsTrack(self._load_or("rms.json", lambda: engine.build_audio_rms(self.path)))
        finally:
            self._rms_ready.set()

    def _extract_frames(self):
        fdir = os.path.join(self.cache, "frames")
        done_flag = os.path.join(self.cache, "frames.done")
        n = self.idx["nframes"]
        if self.streaming or os.path.exists(done_flag):
            self.frames_ready = n
            return
        proc = subprocess.Popen(engine.FF + ["-v", "error", "-y", "-i", self.path, "-map", "0:v:0",
                                             "-vf", f"scale=-2:{FRAME_H}", "-q:v", "4",
                                             "-fps_mode", "passthrough", "-start_number", "0",
                                             os.path.join(fdir, "f%06d.jpg")])
        with self._proc_lock:
            self._proc = proc
        try:
            while proc.poll() is None:
                if self._stop.is_set():
                    proc.terminate()
                    try:
                        proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                    return
                self.frames_ready = len(os.listdir(fdir))
                time.sleep(0.2)
            if proc.returncode == 0 and not self._stop.is_set():
                open(done_flag, "w").close()
                self.frames_ready = n
        finally:
            with self._proc_lock:
                if self._proc is proc:
                    self._proc = None

    def _frame_lock(self, n):
        with self._frame_locks_mu:
            lk = self._frame_locks.get(n)
            if lk is None:
                lk = threading.Lock()
                self._frame_locks[n] = lk
            return lk

    def frame_path(self, n):
        p = os.path.join(self.cache, "frames", f"f{n:06d}.jpg")
        if os.path.exists(p) and (self.frames_ready >= self.idx["nframes"] or os.path.exists(
                os.path.join(self.cache, "frames", f"f{n + 1:06d}.jpg"))):
            return p
        # not cached yet: extract this one frame safely under a per-frame lock + atomic rename
        od = os.path.join(self.cache, "ondemand")
        os.makedirs(od, exist_ok=True)
        q = os.path.join(od, f"f{n:06d}.jpg")
        if os.path.exists(q):
            return q
        with self._frame_lock(n):
            if not os.path.exists(q):
                k = max((k for k in self.idx["keys"] if k <= n), default=0)
                seek = max(0.0, self.idx["pts"][k] - 0.5)
                tmp = os.path.join(od, f"f{n:06d}.tmp.{threading.get_ident()}.jpg")
                try:
                    engine.run(engine.FF + ["-v", "error", "-y", "-ss", f"{seek:.6f}", "-copyts", "-i", self.path,
                                            "-map", "0:v:0", "-vf",
                                            f"select='gte(t,{engine.t_start(self.idx, n):.6f})',scale=-2:{FRAME_H}",
                                            "-frames:v", "1", "-q:v", "4", tmp])
                    os.replace(tmp, q)
                finally:
                    if os.path.exists(tmp):
                        try:
                            os.unlink(tmp)
                        except OSError:
                            pass
        return q

    def meta(self):
        i = self.idx
        cuts = self.scene_cuts
        bounds = [0] + cuts + [i["nframes"]]
        shots = [[a, b - 1] for a, b in zip(bounds, bounds[1:]) if b > a]
        return {"path": self.path, "key": self.key, "name": os.path.basename(self.path), "fps": i["fps"],
                "nframes": i["nframes"], "duration": i["duration"], "pts": i["pts"], "keys": i["keys"],
                "dec": i["dec"], "min_copy": engine.MIN_COPY,
                "scene_cuts": cuts, "shots": shots, "audio": bool(i["audio"]),
                "codec": i["video"]["codec_name"],
                "size": [i["video"].get("width"), i["video"].get("height")],
                "streaming": self.streaming, "source_url": f"/source/{self.key}",
                "default_output": default_output(self.path)}

    # marks autosave
    def project_file(self):
        return os.path.join(self.cache, "project.json")

    def load_project(self):
        return read_project(self.cache)

    def save_project(self, data):
        cur = self.load_project()
        cur.update({k: v for k, v in data.items() if k in ("segments", "exported")})
        tmp = self.project_file() + ".tmp"
        with open(tmp, "w") as f:
            json.dump(cur, f)
        os.replace(tmp, self.project_file())


VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm")


def cache_key(path):
    st = os.stat(path)
    return hashlib.sha1(f"{os.path.abspath(path)}|{st.st_size}|{st.st_mtime}".encode()).hexdigest()[:16]


def read_project(cache_dir):
    p = os.path.join(cache_dir, "project.json")
    if os.path.exists(p):
        try:
            with open(p) as f:
                return json.load(f)
        except (OSError, ValueError):
            pass
    return {"segments": []}


def video_status(path):
    """none | marked | exported, from the cached project of that video."""
    try:
        pr = read_project(os.path.join(CACHE_ROOT, cache_key(path)))
    except OSError:
        return "none"
    if pr.get("exported") and os.path.exists(pr["exported"]):
        return "exported"
    return "marked" if pr.get("segments") else "none"


def folder_videos(folder):
    out = []
    for p in sorted(glob.glob(os.path.join(folder, "*"))):
        if p.lower().endswith(VIDEO_EXT) and "_winter_only" not in os.path.basename(p):
            out.append({"path": p, "name": os.path.basename(p), "status": video_status(p)})
    return out


def default_output(src):
    d, base = os.path.split(src)
    m = re.match(r"([A-Za-z]+)", base)
    prefix = m.group(1) if m else os.path.splitext(base)[0]
    cand = os.path.join(d, f"{prefix}_winter_only.mp4")
    k = 2
    while os.path.exists(cand):
        cand = os.path.join(d, f"{prefix}_winter_only_{k}.mp4")
        k += 1
    return cand


# ---------------------------------------------------------------- export job
class Export:
    def __init__(self):
        self.state = "idle"  # idle | running | done | failed
        self.log: list = []
        self.frac = 0.0
        self.report: dict | None = None
        self.error: str | None = None
        self.output: str | None = None
        self.status = ""  # what it's doing right now, e.g. "hashing source frames: frame 1,200 of 9,000"
        self.started = time.time()
        self.finished: float | None = None

    def snapshot(self):
        return {"state": self.state, "log": self.log[-200:], "frac": self.frac, "report": self.report,
                "error": self.error, "output": self.output, "status": self.status,
                "elapsed": round((self.finished or time.time()) - self.started, 1)}


STATE = {"session": None, "export": Export(), "lock": threading.Lock(), "export_lock": threading.Lock()}


def parse_export_segments(body):
    """The request's segments as engine tuples. Raises ValueError on anything malformed."""
    segs = []
    try:
        for g in body.get("segments", []):
            lead = g.get("lead"); tail = g.get("tail")
            segs.append((int(g["start"]), int(g["end"]),
                         None if lead in (None, "", "auto") else float(lead),
                         None if tail in (None, "", "auto") else float(tail)))
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        raise ValueError(f"bad segment: {e!r}") from None
    return segs


def start_export(sess, body):
    """Start an export in the background. Returns False if one is already running.

    Everything that can reject the request runs before the job is published, so a bad request
    never leaves a job stuck in "running"; the check and the publish share a lock so two quick
    requests can't both start one."""
    segs = parse_export_segments(body)
    out = os.path.abspath(os.path.expanduser(body.get("output") or default_output(sess.path)))
    crf = int(body.get("crf", 12))
    ex = Export()
    ex.output = out
    with STATE["export_lock"]:
        if STATE["export"].state == "running":
            return False
        ex.state = "running"
        STATE["export"] = ex

    def progress(msg, frac, live=False):
        if not live:
            ex.log.append(msg)
        ex.status = msg
        if frac is not None:
            ex.frac = max(ex.frac, frac)  # never backwards (a copy that fails its check is re-encoded over the same span)

    def work():
        try:
            if sess.idx["audio"] and not sess._rms_ready.is_set():
                progress("waiting for the audio analysis", 0.0)
                sess._rms_ready.wait(timeout=5.0)
            ex.report = engine.cut(sess.path, out, segs, crf=crf,
                                   hold=bool(body.get("hold", True)), force=bool(body.get("overwrite")),
                                   progress=progress, idx=sess.idx, rms=sess.rms)
            final = "done" if ex.report.get("ok") else "failed"
            if ex.report.get("ok"):
                sess.save_project({"exported": out})
            else:
                ex.error = "verification failed - see report"
        except engine.VcutError as e:
            final, ex.error = "failed", str(e)
        except Exception as e:  # keep the server alive, surface the bug
            final, ex.error = "failed", f"{e}\n{traceback.format_exc()}"
        ex.finished = time.time()
        ex.log.append(f"export took {ex.finished - ex.started:.1f}s")
        ex.state = final  # last: the page stops polling once this changes
    threading.Thread(target=work, daemon=True).start()
    return True


def recent_videos():
    out = []
    for d in ("~/Downloads", "~/Movies", "~/Desktop"):
        for p in glob.glob(os.path.join(os.path.expanduser(d), "*")):
            if p.lower().endswith(VIDEO_EXT) and "_winter_only" not in p:
                out.append((os.path.getmtime(p), p))
    out.sort(reverse=True)
    return [p for _, p in out[:40]]


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "winter-cut"

    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(b)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _err(self, msg, code=400):
        self._json({"error": msg}, code)

    def _file(self, path, ctype=None, cache=False, head_only=False):
        if not path or not os.path.isfile(path):
            return self._err("not found", 404)
        size = os.path.getsize(path)
        ctype = ctype or mimetypes.guess_type(path)[0] or "application/octet-stream"
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)", rng)
            if m:
                if m.group(1):
                    start = int(m.group(1))
                    if m.group(2):
                        end = min(int(m.group(2)), size - 1)
                elif m.group(2):
                    start = max(0, size - int(m.group(2)))
            if start >= size or end < start:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "max-age=86400" if cache else "no-store")
        self.end_headers()
        if head_only:
            return
        with open(path, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(1 << 16, left))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    return
                left -= len(chunk)

    def _allowed(self):
        """Only this page may talk to the server. The Host check stops DNS rebinding (a site whose name
        resolves to 127.0.0.1 reading our responses); the Origin check stops other sites from sending
        requests that act (export, load) even though they can't read the reply. Clients that send no
        Origin (curl, scripts) aren't browsers acting for a web page, so they're let through."""
        port = self.server.server_address[1]
        ok = {f"127.0.0.1:{port}", f"localhost:{port}", f"[::1]:{port}"}
        if (self.headers.get("Host") or "") not in ok:
            return False
        origin = self.headers.get("Origin")
        return origin is None or origin in {f"http://{h}" for h in ok}

    def _forbid(self):
        self.send_response(403)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def _serve_media(self, p, head_only=False):
        """Serve p if it is a media route. Returns True once a response was sent, False if p isn't one."""
        sess = STATE["session"]

        def err(msg, code=400):
            if head_only:
                self.send_response(code)
                self.end_headers()
            else:
                self._err(msg, code)
            return True

        def send(path, ctype=None, cache=False):
            if not path or not os.path.isfile(path):
                return err("not found", 404)
            self._file(path, ctype, cache=cache, head_only=head_only)
            return True

        m = re.match(r"^/source/([0-9a-f]+)$", p)
        if m and sess:
            if m.group(1) != sess.key:
                return err("source from another video", 404)
            return send(sess.path)
        m = re.match(r"^/frame/([0-9a-f]+)/(\d+)\.jpg$", p)
        if m and sess:
            if m.group(1) != sess.key:
                return err("frame from another video", 404)
            n = int(m.group(2))
            if n >= sess.idx["nframes"]:
                return err("frame out of range", 404)
            return send(sess.frame_path(n), "image/jpeg", cache=True)
        if p == "/audio" and sess and sess.audio_ready:
            return send(os.path.join(sess.cache, "audio.m4a"), "audio/mp4")
        if p == "/output":
            ex = STATE["export"]
            # only a file this export wrote: an export refused before writing (e.g. "exists") has no report
            return send(ex.output if ex.state in ("done", "failed") and ex.report else None, "video/mp4")
        return False

    def do_HEAD(self):
        if not self._allowed():
            return self._forbid()
        p = urlparse(self.path).path
        try:
            if self._serve_media(p, head_only=True):
                return
            self.send_response(404)
            self.end_headers()
        except engine.VcutError:
            self.send_response(500)
            self.end_headers()

    def do_GET(self):
        if not self._allowed():
            return self._forbid()
        u = urlparse(self.path)
        p, q = u.path, parse_qs(u.query)
        sess = STATE["session"]
        try:
            if p in ("/", "/index.html"):
                return self._file(os.path.join(STATIC, "index.html"), "text/html; charset=utf-8")
            if p.startswith("/static/"):
                return self._file(os.path.join(STATIC, os.path.basename(p)))
            if p == "/api/recent":
                return self._json({"videos": recent_videos()})
            if p == "/api/meta":
                return self._json(sess.meta() if sess else {"path": None})
            if p == "/api/status":
                if not sess:
                    return self._json({"loaded": False, "export": STATE["export"].snapshot()})
                return self._json({"loaded": True, "frames_ready": sess.frames_ready,
                                   "nframes": sess.idx["nframes"], "audio_ready": sess.audio_ready,
                                   "streaming": sess.streaming,
                                   "export": STATE["export"].snapshot()})
            if p == "/api/project":
                return self._json(sess.load_project() if sess else {"segments": []})
            if p == "/api/folder":
                return self._json({"videos": folder_videos(os.path.dirname(sess.path)) if sess else []})
            # frame URLs carry the video's key so the browser cache never mixes up videos
            if self._serve_media(p, head_only=False):
                return
            return self._err("not found", 404)
        except engine.VcutError as e:
            return self._err(str(e), 500)

    def do_POST(self):
        if not self._allowed():
            return self._forbid()
        p = urlparse(self.path).path
        try:
            body = self._body()
            if p == "/api/load":
                with STATE["lock"]:
                    old = STATE["session"]
                    STATE["session"] = Session(body["path"])
                if old:
                    old.close()
                return self._json(STATE["session"].meta())
            sess = STATE["session"]
            if not sess:
                return self._err("no video loaded")
            if p == "/api/project":
                # the key guards against a late autosave landing on a different video
                if body.get("key") != sess.key:
                    return self._err("project belongs to another video", 409)
                sess.save_project({"segments": body.get("segments", [])})
                return self._json({"ok": True})
            if p == "/api/export":
                if not start_export(sess, body):
                    return self._err("an export is already running")
                return self._json({"ok": True})
            if p == "/api/detect_speech":
                # suggested lead/tail holds (seconds) for each segment, same rule the export uses
                # precomputed RMS when ready; until then direct ffmpeg per cut, as before (no waiting)
                i = sess.idx
                res = []
                for g in body.get("segments", []):
                    s, e = int(g["start"]), int(g["end"])
                    st, en = i["pts"][s], i["pts"][e] + engine.frame_dur(i, e)
                    res.append({"lead": round(engine.speech_overhang(i, st, -1, rms=sess.rms), 3) if i["audio"] else 0,
                                "tail": round(engine.speech_overhang(i, en, +1, rms=sess.rms), 3) if i["audio"] else 0})
                return self._json({"holds": res})
            if p == "/api/reveal":
                ex = STATE["export"]
                if ex.output and os.path.exists(ex.output) and sys.platform == "darwin":
                    subprocess.Popen(["open", "-R", ex.output])
                return self._json({"ok": True})
            return self._err("not found", 404)
        except engine.VcutError as e:
            return self._err(str(e), 400)
        except (KeyError, TypeError, ValueError, AttributeError, json.JSONDecodeError) as e:
            return self._err(f"bad request: {e}", 400)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="winter-cut", description="Mark Winter's sections in a video and cut them out.")
    ap.add_argument("video", nargs="?", help="video to open, or a folder (opens its first unexported video)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args(argv)
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        sys.exit("ffmpeg/ffprobe not found on PATH")
    if a.video and os.path.isdir(a.video):
        vids = folder_videos(os.path.abspath(a.video))
        pick = next((v for v in vids if v["status"] != "exported"), vids[0] if vids else None)
        a.video = pick["path"] if pick else None
    if a.video:
        print("indexing", a.video, "...", flush=True)
        try:
            STATE["session"] = Session(a.video)
        except engine.VcutError as e:
            print(f"couldn't open {a.video}: {e} (pick a video in the page instead)", flush=True)
    srv = None
    for port in range(a.port, a.port + 20):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    if not srv:
        sys.exit("no free port")
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"winter-cut running at {url}  (Ctrl+C to quit)", flush=True)
    if not a.no_browser:
        threading.Timer(0.3, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
