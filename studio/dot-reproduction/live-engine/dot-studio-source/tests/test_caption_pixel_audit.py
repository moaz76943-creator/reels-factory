import unittest
import numpy as np
from qa.caption_pixel_audit import evaluate,bounds
class AuditTests(unittest.TestCase):
 def test_valid(self):self.assertTrue(evaluate([None,[275,806,1372,1531]],2,2)['pass'])
 def test_bad(self):self.assertFalse(evaluate([[79,806,1372,1531]],1,1)['pass'])
 def test_none(self):self.assertFalse(evaluate([None],1,1)['pass'])
 def test_missing_frames(self):self.assertFalse(evaluate([[275,806,1372,1531]],1,2)['pass'])
 def test_pixels(self):
  a=np.zeros((3,5),np.uint8);a[1,2]=19
  self.assertEqual(bounds(a),[2,2,1,1])
