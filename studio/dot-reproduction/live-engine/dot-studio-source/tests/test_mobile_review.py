import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from mobile_review import MAX_BYTES, video_kbps, build

class MobileReviewTest(unittest.TestCase):
    def test_budget(self):
        for seconds in (25, 28, 40):
            kb = video_kbps(seconds)
            self.assertLessEqual((kb+128)*1000*seconds/8, MAX_BYTES)
    def test_invalid_duration(self):
        with self.assertRaises(ValueError):
            video_kbps(0)
    def test_master_cannot_be_overwritten(self):
        with self.assertRaises(ValueError):
            build("master.mp4", "master.mp4")
