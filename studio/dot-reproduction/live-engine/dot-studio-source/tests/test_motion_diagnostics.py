import unittest
from qa.motion_guard import analyze
class MotionDiagnostics(unittest.TestCase):
 def test_exact_cycle_locations_and_unchanged_gate(self):
  d=[0.1,0.1,0.1,22.0,0.2,0.2,0.2,41.0]*2
  r=analyze([100.0]*(len(d)+1),d,fps=10)
  self.assertEqual(r['stutter_cycles'],4)
  self.assertFalse(r['pass'])
  self.assertEqual(r['stutter_windows'][0],{'quiet_start_s':0.0,'burst_s':0.3,'burst_diff':22.0})
  self.assertEqual(r['stutter_windows'][-1],{'quiet_start_s':1.2,'burst_s':1.5,'burst_diff':41.0})
 def test_below_threshold_pass(self):
  r=analyze([100.0]*5,[0.1,0.1,0.1,22.0],fps=10)
  self.assertTrue(r['pass']);self.assertEqual(len(r['stutter_windows']),1)
