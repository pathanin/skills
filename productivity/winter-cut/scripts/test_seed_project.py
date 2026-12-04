"""seed_project.py against a real (tiny) video and a temp editor cache. Needs ffmpeg.
Run: python3 -m unittest productivity/winter-cut/scripts/test_seed_project.py"""
import json, os, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = os.path.join(HERE, "seed_project.py")
sys.path.insert(0, HERE)


@unittest.skipIf(not shutil.which("ffmpeg"), "needs ffmpeg")
class SeedProject(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="wc_seed_test_")
        self.src = os.path.join(self.tmp, "src.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=30:duration=2",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", self.src], check=True)
        self.env = {**os.environ, "WINTER_CUT_CACHE": os.path.join(self.tmp, "cache")}
        from winter_cut import server
        self.project = os.path.join(self.tmp, "cache", server.cache_key(self.src), "project.json")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def seed(self, *args):
        p = subprocess.run([sys.executable, "-I", SEED, self.src, *args], env=self.env, capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def write_project(self, segments, **extra):
        os.makedirs(os.path.dirname(self.project), exist_ok=True)
        with open(self.project, "w") as f:
            json.dump({"segments": segments, **extra}, f)

    def read_project(self):
        with open(self.project) as f:
            return json.load(f)

    def test_editor_auto_holds_count_as_the_same_marks(self):
        # what the editor saves: auto holds as the string "auto"
        self.write_project([{"start": 0, "end": 10, "lead": "auto", "tail": "auto"},
                            {"start": 30, "end": 40, "lead": 0, "tail": 0.3}])
        out = os.path.join(self.tmp, "out.mp4")
        shutil.copy(self.src, out)
        code, msg = self.seed("0-10,30-40@0/0.3", "--exported", out)
        self.assertEqual(code, 0, msg)
        self.assertEqual(self.read_project()["exported"], out)

    def test_different_marks_are_kept_without_force(self):
        self.write_project([{"start": 0, "end": 12, "lead": "auto", "tail": "auto"}])
        code, msg = self.seed("0-10")
        self.assertEqual(code, 1, msg)
        self.assertIn("different marks", msg)
        self.assertEqual(self.read_project()["segments"][0]["end"], 12)
        code, msg = self.seed("0-10", "--force")
        self.assertEqual(code, 0, msg)
        self.assertEqual(self.read_project()["segments"][0]["end"], 10)

    def test_segment_past_the_last_frame_is_refused(self):
        code, msg = self.seed("0-10,50-60")  # 2 s at 30 fps: frames 0-59
        self.assertNotEqual(code, 0)
        self.assertIn("50-60", msg)
        self.assertFalse(os.path.exists(self.project))
        code, msg = self.seed("0-10,50-59")
        self.assertEqual(code, 0, msg)


if __name__ == "__main__":
    unittest.main()
