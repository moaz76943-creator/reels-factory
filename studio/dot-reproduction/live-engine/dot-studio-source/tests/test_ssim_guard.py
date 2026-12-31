import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'qa'))
from ssim_guard import ssim
class SimilarityTest(unittest.TestCase):
    def test_identical(self):
        a=np.random.default_rng(3).integers(0,256,(48,64),dtype=np.uint8)
        self.assertAlmostEqual(ssim(a,a),1,places=5)
    def test_changed_subject(self):
        a=np.full((48,64),33,dtype=np.uint8);a[12:32,8:24]=220
        b=np.roll(a,18,axis=1)
        self.assertLess(ssim(a,b),.992)
