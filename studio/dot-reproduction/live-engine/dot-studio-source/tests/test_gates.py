import json,unittest
from pathlib import Path
from studio import check_plan,release_blockers,ROOT
class Gates(unittest.TestCase):
 def test_empty_rejected(self):
  j=json.loads((ROOT/'templates/project.json').read_text());e=check_plan(j,False);self.assertGreaterEqual(len(e),5)
 def test_approved_hash_required(self):
  h='a'*64;j={'approvals':{k:{'status':'approved','sha256':h,'score':90} for k in ('owner','independent','rights','visual','audio','scientific')}}
  self.assertEqual(release_blockers(j,h),[]);self.assertGreater(len(release_blockers(j,'b'*64)),0)
 def test_independent_84_rejected(self):
  h='a'*64;j={'approvals':{'independent':{'status':'approved','score':84,'sha256':h}}};self.assertIn('independent score below 85 or unknown',release_blockers(j,h))
 def test_hook_and_seam_gates(self):
  j=json.loads((ROOT/'projects/cardboard/project.json').read_text())
  self.assertFalse(any('seam' in e or 'hooks' in e or 'payoff' in e for e in check_plan(j,False)))
  j['hooks'][2]=j['hooks'][0];j['seams'][0]['direction_in']='reverse'
  e=check_plan(j,False);self.assertIn('three distinct hooks <=9 words',e);self.assertIn('seam 1 unmotivated direction reversal',e)
  j['seams'].pop();self.assertIn('one seam record per adjacent shot required',check_plan(j,False))
 def test_negative_control(self):
  x=json.loads((ROOT/'results/REJECTED_CARDBOARD_V3_SCENE_PULSE.json').read_text());self.assertFalse(x['pass']);self.assertEqual(x['longest_gap_s'],19)
if __name__=='__main__':unittest.main()
