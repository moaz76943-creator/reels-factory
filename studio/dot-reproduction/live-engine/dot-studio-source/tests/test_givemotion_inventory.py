import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import studio
class PackageInventoryTests(unittest.TestCase):
 def fixture(self,root):
  base=root/'tools/givemotion/package';(base/'src').mkdir(parents=True)
  rows=[]
  for n,b in [('package.json',b'{"name":"givemotion"}'),('src/cli.js',b'// test fixture only'),('src/args.js',b'// test dependency')]:
   p=base/n;p.write_bytes(b);rows.append({'path':n,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
  (root/'tools/givemotion-inventory.json').write_text(json.dumps({'schema':'dot.givemotion.inventory.v1','version':'0.1.9','expected_files':3,'files':rows}));return base
 def test_complete(self):
  with tempfile.TemporaryDirectory()as d:
   root=Path(d);self.fixture(root);r=studio.givemotion_inventory(root);self.assertTrue(r['pass']);self.assertEqual(r['verified_files'],3)
 def test_missing_cli_blocks_node(self):
  with tempfile.TemporaryDirectory()as d:
   root=Path(d);base=self.fixture(root);(base/'src/cli.js').unlink()
   with patch.object(studio,'ROOT',root),patch.object(studio,'run')as run:
    r=studio.gm('doctor');self.assertEqual(r.returncode,78);self.assertIn('src/cli.js',json.loads(r.stderr)['missing']);run.assert_not_called()
 def test_dependency_missing_blocks_node(self):
  with tempfile.TemporaryDirectory()as d:
   root=Path(d);base=self.fixture(root);(base/'src/args.js').unlink()
   r=studio.givemotion_inventory(root);self.assertFalse(r['pass']);self.assertEqual(r['missing'],['src/args.js'])
 def test_changed(self):
  with tempfile.TemporaryDirectory()as d:
   root=Path(d);base=self.fixture(root);(base/'src/cli.js').write_bytes(b'bad');self.assertIn('src/cli.js',studio.givemotion_inventory(root)['mismatched'])
 def test_unexpected(self):
  with tempfile.TemporaryDirectory()as d:
   root=Path(d);base=self.fixture(root);(base/'src/extra.js').write_bytes(b'');self.assertFalse(studio.givemotion_inventory(root)['pass'])
 def test_symlink(self):
  with tempfile.TemporaryDirectory()as d:
   root=Path(d);base=self.fixture(root);p=base/'src/cli.js';b=p.read_bytes();p.unlink();(root/'outside.js').write_bytes(b);p.symlink_to(root/'outside.js');self.assertIn('src/cli.js',studio.givemotion_inventory(root)['invalid_paths'])
 def test_missing_inventory(self):
  with tempfile.TemporaryDirectory()as d:self.assertEqual(studio.givemotion_inventory(Path(d))['code'],'INVENTORY_MISSING')
 def test_actual_bundle(self):
  q=studio.givemotion_inventory();self.assertTrue(q['pass']);self.assertEqual(q['verified_files'],136)
if __name__=='__main__':unittest.main()
