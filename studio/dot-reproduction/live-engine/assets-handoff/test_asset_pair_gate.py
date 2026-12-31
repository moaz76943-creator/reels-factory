import copy,tempfile,unittest
from pathlib import Path
from asset_pair_gate import compare,safe
class CompareTests(unittest.TestCase):
 def setUp(self):
  self.a={"provider":"META_IMAGINE","topic_id":"C012","script_sha256":"example","frames":758,"renderer_version":"locked","video_sha256":"a","asset_manifest_sha256":"a","hook_pass":True,"mechanical_pass":True,"visual_review":"PASS","score_100":87,"generation_seconds":20,"render_seconds":30}
  self.b=dict(self.a,provider="DOT_NATIVE",video_sha256="b",asset_manifest_sha256="b",score_100=91,generation_seconds=60)
 def test_quality_first(self):self.assertEqual(compare(self.a,self.b)["winner"],"DOT_NATIVE")
 def test_speed_when_comparable(self):
  self.b["score_100"]=88;self.assertEqual(compare(self.a,self.b)["winner"],"META_IMAGINE")
 def test_failing_candidate_not_winner(self):
  self.b["mechanical_pass"]=False;self.assertEqual(compare(self.a,self.b)["winner"],"META_IMAGINE")
 def test_no_fake_outputs(self):
  self.a["video_sha256"]=""
  with self.assertRaises(ValueError):compare(self.a,self.b)
 def test_same_topic_required(self):
  self.b["topic_id"]="C022"
  with self.assertRaises(ValueError):compare(self.a,self.b)
 def test_no_path_escape(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):safe(Path(d),"../outside")
if __name__=="__main__":unittest.main()
