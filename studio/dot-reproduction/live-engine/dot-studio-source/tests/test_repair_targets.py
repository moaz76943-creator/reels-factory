import unittest
from engine.repair_targets import targets
class RepairTargets(unittest.TestCase):
    def setUp(self):
        self.parts=[{'a':0,'b':60},{'a':60,'b':120},{'a':120,'b':150}]
    def test_window_straddling_boundary(self):
        r=targets([{'quiet_start_s':1.85,'burst_s':2.08}],self.parts,30)
        self.assertEqual(r['candidate_part_indexes'],[0,1]);self.assertEqual(r['candidate_frames'],120)
    def test_empty_and_clipped_end(self):
        self.assertEqual(targets([],self.parts,30)['candidate_frames'],0)
        self.assertEqual(targets([{'quiet_start_s':4.95,'burst_s':4.99}],self.parts,30)['candidate_part_indexes'],[2])
    def test_bad_map_and_outside_time(self):
        with self.assertRaises(ValueError):targets([], [{'a':1,'b':60}],30)
        with self.assertRaises(ValueError):targets([{'quiet_start_s':1.0,'burst_s':5.0}],self.parts,30)
