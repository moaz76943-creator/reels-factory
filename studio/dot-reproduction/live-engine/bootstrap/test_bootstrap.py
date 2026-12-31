import tempfile,hashlib,unittest
from pathlib import Path
from bootstrap import safe,verified,download
class BootstrapTests(unittest.TestCase):
 def test_reuse_existing_pinned_file_without_network(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);p=root/"asset";p.write_bytes(b"abc")
   row={"path":"asset","bytes":3,"sha256":hashlib.sha256(b"abc").hexdigest(),"url":"https://unapproved.invalid/file"}
   self.assertTrue(verified(p,row));self.assertEqual(download(root,row),"VERIFIED_EXISTING")
 def test_changed_file_never_overwritten(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);p=root/"asset";p.write_bytes(b"bad")
   row={"path":"asset","bytes":3,"sha256":hashlib.sha256(b"abc").hexdigest(),"url":"https://unapproved.invalid/file"}
   with self.assertRaises(ValueError):download(root,row)
   self.assertEqual(p.read_bytes(),b"bad")
 def test_reject_escape(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):safe(Path(d),"../other")
 def test_reject_unknown_url(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):download(Path(d),{"path":"asset","bytes":3,"sha256":"00","url":"http://bad.invalid"})
if __name__=="__main__":unittest.main()
