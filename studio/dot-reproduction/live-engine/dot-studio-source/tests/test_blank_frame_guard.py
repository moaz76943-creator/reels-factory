import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'qa'))
from blank_frame_guard import uniform_frame
class BlankFrameGuard(unittest.TestCase):
 def test_solid_tan_frame(self):self.assertTrue(uniform_frame(np.full((192,108,3),(190,165,143),np.uint8))[0])
 def test_visible_subject(self):
  x=np.full((192,108,3),190,np.uint8);x[40:100,35:80]=35;self.assertFalse(uniform_frame(x)[0])
