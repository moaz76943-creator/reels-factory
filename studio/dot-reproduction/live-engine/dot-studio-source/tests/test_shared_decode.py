import sys, tempfile, unittest, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"qa"))
from preview_gate import inspect
from shared_decode import decode

class SharedDecodeTest(unittest.TestCase):
    def test_exact_same_metrics_with_blank_negative(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"test.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i",
                "testsrc2=s=108x192:r=30:d=1","-f","lavfi","-i",
                "color=black:s=108x192:r=30:d=1","-filter_complex",
                "[0:v][1:v]concat=n=2:v=1:a=0","-c:v","libx264","-pix_fmt",
                "yuv420p",str(out)], check=True)
            serial=inspect(out,shared=False)
            shared=inspect(out,shared=True)
            self.assertEqual(serial["metrics"],shared["metrics"])
            self.assertEqual(shared["metrics"]["blank"]["frames"],60)
            self.assertEqual(len(shared["metrics"]["blank"]["blank_frames"]),30)
            self.assertFalse(shared["pass"])
    def test_missing_source_fails_closed(self):
        with self.assertRaises(RuntimeError):decode("/nonexistent/reel.mp4")
