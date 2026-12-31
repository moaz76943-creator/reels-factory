import unittest
import numpy as np
from qa.overlay_contrast_advisory import evaluate
class ContrastTests(unittest.TestCase):
 def test_light_background_selects_dark(self):
    r=evaluate(np.full((20,20,3),240,dtype=np.uint8),(0,0,1,1))
    self.assertEqual(r['recommendation'],'black')
    self.assertGreater(r['options']['black']['p10'],15)
    self.assertEqual(r['options']['white']['fraction_at_threshold'],0)
 def test_dark_background_selects_light(self):
    r=evaluate(np.zeros((10,10,3),dtype=np.uint8),(0,0,1,1))
    self.assertEqual(r['recommendation'],'white')
    self.assertEqual(r['options']['white']['p10'],21)
 def test_mixed_background_needs_outline(self):
    a=np.zeros((20,20,3),dtype=np.uint8);a[:,10:]=255
    self.assertEqual(evaluate(a,(0,0,1,1))['recommendation'],'dual-outline-or-reposition')
 def test_invalid_rect(self):
    with self.assertRaises(ValueError):
        evaluate(np.zeros((10,10,3),dtype=np.uint8),(.5,0,.5,1))
