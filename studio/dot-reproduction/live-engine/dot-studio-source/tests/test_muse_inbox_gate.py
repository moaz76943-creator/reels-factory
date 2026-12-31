import hashlib,tempfile,unittest
from pathlib import Path
from qa.muse_inbox_gate import verify
class MuseInbox(unittest.TestCase):
 def setUp(self):
  self.d=tempfile.TemporaryDirectory();self.root=Path(self.d.name);self.name='001-example.mp4'
  (self.root/self.name).write_bytes(b'fixture-not-media')
  self.sha=hashlib.sha256(b'fixture-not-media').hexdigest()
  self.item=dict(file=self.name,topic_key='example',master_sha256=self.sha,master_bytes=17,english_script='A sample',arabic_translation='هذه ترجمة تجريبية كاملة تحمل المعنى بشكل واضح ومفهوم تماماً',sources=[dict(url='https://example.com')],review_status='PENDING_MUSE_GATES')
 def tearDown(self):self.d.cleanup()
 def check(self,**kw):return verify({'items':[self.item]},self.root,**kw)
 def test_good(self):self.assertTrue(self.check(remote=[{'name':self.name,'bytes':17}])['pass'])
 def test_duplicate_handoff(self):self.assertFalse(self.check(prior_shas=[self.sha])['pass'])
 def test_rejected(self):self.assertFalse(self.check(rejected_shas=[self.sha])['pass'])
 def test_wrong_remote_size(self):self.assertFalse(self.check(remote=[{'name':self.name,'bytes':18}])['pass'])
 def test_missing_remote(self):self.assertFalse(self.check(remote=[])['pass'])
 def test_bad_text_or_file(self):
  self.item['arabic_translation']='';self.assertFalse(self.check()['pass'])
  self.item['file']='../bad.mp4';self.assertFalse(self.check()['pass'])
 def test_corruption(self):
  (self.root/self.name).write_bytes(b'X'*17);self.assertFalse(self.check()['pass'])
