import unittest
from qa.review_asr import evaluate
class ReviewASRTest(unittest.TestCase):
    def test_match(self):
        r=[{"word":"water","start":0.1},{"word":"flow","start":0.7}]
        self.assertTrue(evaluate(r,r,"Water flow.")["pass"])
    def test_mismatch(self):
        r=[{"word":"water","start":0.1}]
        self.assertFalse(evaluate(r,r,"air flow")["pass"])
    def test_timing(self):
        a=[{"word":"water","start":0.1}];b=[{"word":"water","start":0.4}]
        self.assertFalse(evaluate(b,a,"water")["pass"])
    def test_independent_window_recovers_only_measured_exact_words(self):
        from qa.review_asr import independent_timing_recheck
        src=[{"word":"Distance","start":1.67,"end":2.08},{"word":"and","start":2.12,"end":2.44}]
        raw=[{"word":"Distance","start":2.12,"end":2.12},{"word":"and","start":2.12,"end":2.44}]
        obs=[{"word":"Distance","start":1.56,"end":2.08},{"word":"and","start":2.08,"end":2.44}]
        segments=[{"words":src,"alignment_window":[1.56,2.6]}]
        fixed,proof=independent_timing_recheck(raw,segments,lambda a,b:obs)
        self.assertEqual(fixed[0],obs[0]);self.assertEqual(fixed[1],raw[1])
        self.assertEqual(raw[0]["start"],2.12)
        self.assertEqual(proof[0]["replaced_indices"],[0])
        self.assertTrue(evaluate(fixed,src,"Distance and")["pass"])
    def test_independent_wrong_transcript_is_not_repaired(self):
        from qa.review_asr import independent_timing_recheck
        src=[{"word":"Distance","start":1.67,"end":2.08}]
        raw=[{"word":"Distance","start":2.12,"end":2.12}]
        wrong=[{"word":"Other","start":1.67,"end":2.08}]
        fixed,e=independent_timing_recheck(raw,[{"words":src,"alignment_window":[1.56,2.6]}],lambda a,b:wrong)
        self.assertEqual(fixed,raw);self.assertFalse(e[0]["exact_segment"])
        self.assertFalse(evaluate(fixed,src,"Distance")["pass"])
