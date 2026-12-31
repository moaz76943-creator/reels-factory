import tempfile,hashlib,unittest
from pathlib import Path
from bootstrap import safe,verified,download,packages,browser_receipt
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
 def test_metadata_scan_does_not_execute_dependency(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);p=root/"deps";p.mkdir();(p/"sitecustomize.py").write_text("raise RuntimeError('must not execute')")
   m=p/"numpy-2.6.0.dist-info";m.mkdir();(m/"METADATA").write_text("Name: numpy\nVersion: 2.6.0\n")
   row=next(x for x in packages(root) if x["name"]=="numpy")
   self.assertTrue(row["pass"])
 def test_duplicate_metadata_is_ambiguous(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);p=root/"deps";p.mkdir()
   for version in ("2.6.0","2.5.0"):
    m=p/("numpy-"+version+".dist-info");m.mkdir();(m/"METADATA").write_text("Name: numpy\nVersion: "+version+"\n")
   row=next(x for x in packages(root) if x["name"]=="numpy")
   self.assertFalse(row["pass"]);self.assertEqual(row["actual"],"AMBIGUOUS")
 def test_missing_cache_no_write(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)/"absent";self.assertFalse(root.exists());self.assertTrue(all(not x["pass"] for x in packages(root)));self.assertFalse(root.exists())
 def test_browser_needs_actual_executable_proof(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"chromium";p.write_bytes(b"test");lock={"chromium_executable":{"bytes":4,"sha256":hashlib.sha256(b"test").hexdigest()}}
   self.assertFalse(browser_receipt(None,lock)["pass"]);self.assertFalse(browser_receipt(p,lock)["pass"]);p.chmod(0o755);self.assertTrue(browser_receipt(p,lock)["pass"]);p.write_bytes(b"wrong");self.assertFalse(browser_receipt(p,lock)["pass"])
if __name__=="__main__":unittest.main()
