import sys,unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa"))
from preview_gate import combine
class PreviewGateTest(unittest.TestCase):
    def test_all_required(self):
        r = {k:{"pass":True} for k in ("pulse","motion","freeze","blank")}
        self.assertTrue(combine(r))
        for k in r:
            x = dict(r); x.pop(k)
            self.assertFalse(combine(x))
            x = dict(r); x[k] = {"pass":False}
            self.assertFalse(combine(x))
