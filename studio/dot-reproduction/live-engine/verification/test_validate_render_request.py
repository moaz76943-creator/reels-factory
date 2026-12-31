import copy,unittest
from validate_render_request import check
def fixture():
    return {"schema_version":1,"status":"REQUEST_READY_NOT_RENDERED","request_id":"muse-01-123","repo":"yasmin-reel-agent-1","topic_id":"C001","english_script":"An useful hypothetical script with original educational narration.","arabic_translation":"هذا نص افتراضي طويل للاختبار وليس فيديو أو اعتماد حقيقي.","source_urls":["https://example.org/source"],"hook_options":[{"spoken":f"Distinct hook {i}","visual_event":"A different real visual event."} for i in range(3)],"assets":[{"path":"studio/dot-reproduction/muse-render-requests/assets/example.png","sha256":"a"*64,"provider":"OWN_ORIGINAL","provenance":"Original asset for test only"}],"voice":"kokoro_am_michael","music":False,"target_duration_sec":27,"output_claim":False},{"assignments":[{"repo":"yasmin-reel-agent-1","id":"C001"}]}
class RequestTests(unittest.TestCase):
    def test_valid(self):
        a,r=fixture();self.assertEqual(check(a,r),[])
    def test_wrong_topic(self):
        a,r=fixture();a["topic_id"]="C002";self.assertTrue(check(a,r))
    def test_arbitrary_code(self):
        a,r=fixture();a["command"]="run";self.assertTrue(check(a,r))
    def test_path_escape(self):
        a,r=fixture();a["assets"][0]["path"]="studio/dot-reproduction/muse-render-requests/assets/../../x.png";self.assertTrue(check(a,r))
    def test_false_output_claim(self):
        a,r=fixture();a["output_claim"]=True;self.assertTrue(check(a,r))
    def test_music(self):
        a,r=fixture();a["music"]=True;self.assertTrue(check(a,r))
    def test_missing_assets(self):
        a,r=fixture();a["assets"]=[];self.assertTrue(check(a,r))
