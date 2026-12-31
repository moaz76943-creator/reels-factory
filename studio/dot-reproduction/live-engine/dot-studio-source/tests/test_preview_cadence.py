import json, unittest, sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'qa'))
from preview_gate import cadence_check
class PreviewCadenceTest(unittest.TestCase):
    @patch('preview_gate.subprocess.check_output')
    def test_native_required(self, run):
        for rate, expected in [('15/1',False),('30/1',True),('30000/1001',False)]:
            run.return_value=json.dumps({'streams':[{'r_frame_rate':rate,'avg_frame_rate':rate}]})
            self.assertEqual(cadence_check('sample.mp4',30)['pass'], expected)
    @patch('preview_gate.subprocess.check_output')
    def test_mismatched_average_not_pass(self,run):
        run.return_value=json.dumps({'streams':[{'r_frame_rate':'30/1','avg_frame_rate':'15/1'}]})
        self.assertFalse(cadence_check('sample.mp4',30)['pass'])
