import unittest
from qa.preview_near_freeze_advisory import inspect
class NearFreezeTests(unittest.TestCase):
    def test_borderline(self):
        a=inspect([2.0,1.04,1.0,1.1,79.2,2])
        self.assertEqual(a['status'],'REVIEW_BOUNDARY_BEFORE_FULL')
        self.assertEqual(a['warnings'][0]['burst_s'],.4)
    def test_short_quiet(self):
        self.assertFalse(inspect([2,1.04,1.1,79.2])['warnings'])
    def test_gradual_transition(self):
        self.assertFalse(inspect([1.05,1.01,1.07,8,11,12,15,13,10,8,5])['warnings'])
    def test_no_burst(self):
        self.assertFalse(inspect([1.01,1.05,1.06,5,4])['warnings'])
    def test_invalid_motion(self):
        with self.assertRaises(ValueError):inspect([float('nan')])
    def test_no_unverified_params(self):
        with self.assertRaises(ValueError):inspect([1,1,1,20],quiet_threshold=1.5)
