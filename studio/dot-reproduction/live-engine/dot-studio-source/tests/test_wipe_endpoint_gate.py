import unittest
import numpy as np
from qa.wipe_endpoint_gate import evaluate
class Tests(unittest.TestCase):
 def setUp(self):
  self.target=np.full((24,24,3),20,np.uint8);self.other=np.full((24,24,3),70,np.uint8);self.roi=(2,2,20,20)
 def test_target_wins(self):self.assertTrue(evaluate(self.target,self.target,self.other,self.roi)['pass'])
 def test_wrong_layer(self):self.assertIn('DESTINATION_NOT_VISIBLE',evaluate(self.other,self.target,self.other,self.roi)['errors'])
 def test_ambiguous_refs(self):self.assertIn('REFERENCE_STATES_TOO_SIMILAR',evaluate(self.target,self.target,self.target,self.roi)['errors'])
 def test_blended_endpoint(self):self.assertFalse(evaluate(np.full((24,24,3),45,np.uint8),self.target,self.other,self.roi)['pass'])
 def test_bad_roi(self):
  with self.assertRaises(ValueError):evaluate(self.target,self.target,self.other,(20,20,20,20))
if __name__=='__main__':unittest.main()
