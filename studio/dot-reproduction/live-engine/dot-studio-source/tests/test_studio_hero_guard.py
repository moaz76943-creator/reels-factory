import sys,unittest,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'qa'))
from studio_hero_guard import measure,H,W
class TestStudioHero(unittest.TestCase):
    def test_small_object_rejected(self):
        f=np.full((H,W,3),50,dtype=np.uint8);f[76:110,40:68]=180
        self.assertFalse(measure(f)['pass'])
    def test_large_object_accepted(self):
        f=np.full((H,W,3),50,dtype=np.uint8);f[36:155,20:88]=180
        self.assertTrue(measure(f)['pass'])
    def test_busy_background_not_applicable(self):
        f=np.zeros((H,W,3),dtype=np.uint8);f[-8:]=255
        self.assertFalse(measure(f)['applicable'])
