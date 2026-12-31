import unittest
from qa.hook_review_gate import evaluate,CRITERIA
def sample():
    return {"actual_hook_sample_sha256":["a","b","c"],"selected_hook_sha256":"a",
            "decoded_words":[{"word":"less","end":.7},{"word":"water","end":1.24}],
            "benefit_phrase":"less water","observed":{"first_action_s":.1,"result_visible_s":.8,"motion_is_causal":True,"evidence":"Two matching cups receive different amounts."},
            "editorial":{k:{"score":4,"evidence":"observed local sample"} for k in CRITERIA}}
class TestHookReview(unittest.TestCase):
    def test_good(self):self.assertTrue(evaluate(sample())["pass"])
    def test_actual_ac_delayed_payoff(self):
        d=sample();d["decoded_words"]=[{"word":"cost","end":2.3},{"word":"more","end":2.66}];d["benefit_phrase"]="cost more"
        self.assertFalse(evaluate(d)["pass"])
    def test_slideshow_reject(self):
        d=sample();d["observed"]["motion_is_causal"]=False;self.assertFalse(evaluate(d)["pass"])
    def test_three_files_required(self):
        d=sample();d["actual_hook_sample_sha256"]=["a","a","b"];self.assertFalse(evaluate(d)["pass"])
    def test_weak_editorial(self):
        d=sample();d["editorial"]["unexpected_event"]["score"]=2;self.assertFalse(evaluate(d)["pass"])
