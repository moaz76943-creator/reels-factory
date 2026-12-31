import sys,unittest,tempfile,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from segment_repair import repair
class RepairTests(unittest.TestCase):
 def test_repair_only_middle_segment(self):
  with tempfile.TemporaryDirectory() as d:
   d=Path(d);parts=d/'parts';parts.mkdir()
   for p,c in [(parts/'part-00000.mp4','red'),(parts/'part-00001.mp4','green'),(parts/'part-00002.mp4','blue'),(d/'replacement.mp4','yellow')]:
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',f'color=c={c}:s=64x64:r=15:d=1','-c:v','libx264','-pix_fmt','yuv420p','-an',str(p)],check=True)
   q=repair(parts,{1:d/'replacement.mp4'},d/'out.mp4')
   self.assertTrue(q['pass']);self.assertEqual(q['unchanged_parts'],2);self.assertEqual(q['frame_count'],45)
   self.assertTrue(q['decoded_all_frames_match_selected_parts'])
   self.assertNotEqual(q['parts'][1]['old_sha'],q['parts'][1]['selected_sha'])
