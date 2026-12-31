import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"qa"))
from transition_probe import transitions
class TestTransitionProbe(unittest.TestCase):
    def test_four_frames_around_cut(self):
        r=transitions([{"start_s":0},{"start_s":2,"composition_id":"next"}],30,120)
        self.assertEqual(r[0]["indices"],[57,59,60,63])
    def test_invalid_cut_fails(self):
        with self.assertRaises(ValueError):transitions([{"start_s":0},{"start_s":5,"composition_id":"next"}],30,120)
