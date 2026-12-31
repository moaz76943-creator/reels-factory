import unittest
from strict_motion_gate import check

class StrictMotionGateTests(unittest.TestCase):
    def test_zero_cycles(self):
        self.assertTrue(check({"pass":True,"metrics":{"motion":{"stutter_cycles":0,"stutter_windows":[]}}})["pass"])
    def test_permitted_by_base_but_rejected(self):
        self.assertFalse(check({"pass":True,"metrics":{"motion":{"stutter_cycles":1,"stutter_windows":[{"quiet_start_s":2.4,"burst_s":2.8}]}}})["pass"])
    def test_no_metrics_fails_closed(self):
        self.assertFalse(check({"pass":True})["pass"])
    def test_inconsistent_window_count(self):
        self.assertFalse(check({"pass":True,"metrics":{"motion":{"stutter_cycles":0,"stutter_windows":[{}]}}})["pass"])
    def test_failed_base(self):
        self.assertFalse(check({"pass":False,"metrics":{"motion":{"stutter_cycles":0,"stutter_windows":[]}}})["pass"])
if __name__=="__main__":unittest.main()
