import unittest
from unittest.mock import patch
from qa.frame_identity_gate import compare

class FrameIdentityTest(unittest.TestCase):
    @patch("qa.frame_identity_gate.digest",return_value="test")
    @patch("qa.frame_identity_gate.decoded_hashes",side_effect=[["a","b"],["a","b"]])
    @patch("qa.frame_identity_gate.spec",return_value=({"pix_fmt":"yuv420p"},2))
    def test_exact(self,*_):
        r=compare("a","b");self.assertTrue(r["pass"]);self.assertEqual(r["identical_frames"],2)
    @patch("qa.frame_identity_gate.digest",return_value="test")
    @patch("qa.frame_identity_gate.decoded_hashes",side_effect=[["a","b"],["a","c"]])
    @patch("qa.frame_identity_gate.spec",return_value=({"pix_fmt":"yuv420p"},2))
    def test_reject_changed(self,*_):
        self.assertEqual(compare("a","b")["mismatch_frames"],[1])
    @patch("qa.frame_identity_gate.spec",side_effect=[({"pix_fmt":"yuv420p"},2),({"pix_fmt":"yuv420p"},3)])
    def test_reject_count(self,*_):
        self.assertFalse(compare("a","b")["pass"])
