import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).parents[1];sys.path.insert(0,str(ROOT))
from studio import validate
class RecipeTests(unittest.TestCase):
 def setUp(self):self.d=json.loads((ROOT/'recipes/oven-demo.json').read_text())
 def rejects(self,change):
  d=copy.deepcopy(self.d);change(d)
  with self.assertRaises(ValueError):validate(d)
 def test_valid(self):self.assertEqual(len(validate(self.d)['beats']),14)
 def test_overlong_hook(self):self.rejects(lambda d:d.update(hook='x '*13))
 def test_still_hook(self):self.rejects(lambda d:d['beats'][0].update(motion='macro'))
 def test_noncausal_pair(self):self.rejects(lambda d:d['beats'][0].update(motion='pair'))
 def test_unknown_motion(self):self.rejects(lambda d:d['beats'][3].update(motion='freeform'))
 def test_bad_hash(self):self.rejects(lambda d:d['assets']['closed'].update(sha256='f'*64))
 def test_bad_licence(self):self.rejects(lambda d:d['assets']['closed'].update(rights='unknown'))
 def test_path_escape(self):self.rejects(lambda d:d['assets']['closed'].update(path='../outside.png'))
 def test_region_outside(self):self.rejects(lambda d:d['beats'][0].update(rect=[100,900,877,681]))
 def test_duplicate_state(self):self.rejects(lambda d:d['beats'][0].update(b='closed'))
 def test_missing_source(self):self.rejects(lambda d:d.update(source='unknown'))
 def test_pacing(self):self.rejects(lambda d:d['beats'][1].update(end=4.9))
 def test_template_injection(self):self.rejects(lambda d:d['beats'][0].update(js='eval()'))
 def test_language_topic(self):
  # Topic semantics need editor, not a text blacklist that can silently lie.
  self.assertTrue(self.d['topic'].startswith('Illustrative'))
if __name__=='__main__':unittest.main()
