import unittest
from qa.owner_clarity_gate import evaluate
class TestOwnerClarity(unittest.TestCase):
    def sample(self):
        return {'viewer_problem':'Printing consumes sheets','viewer_action':'Use both sides when appropriate','viewer_benefit':'Same four pages on two sheets','first_spoken_line':'Cut paper use in half.','arabic_opening':'وفر نص الورق بطباعة الوجهين','arabic_plain_summary':'إذا كان عندك أربع صفحات، اطبعهم على ورقتين بدل أربع','observed_before':'four separate paper sheets numbered 1–4','observed_after':'two sheets flip to show reverse pages 2 and 4','why_it_matters':'fewer physical sheets for the same contents','benefit_explicit_in_first_line':True,'plain_arabic_matches_action':True,'visual_demonstrates_same_concept':True,'no_claim_beyond_evidence':True,'translation_readable_to_nonspecialist':True,'evidence_sha256':'a'*64}
    def test_candidate(self):
        self.assertTrue(evaluate(self.sample())['pass'])
    def test_owner_reject_overrides_local(self):
        s=self.sample();s['owner_rejected_version']=True
        self.assertFalse(evaluate(s)['pass'])
    def test_numeric_hook_without_user_benefit_rejected(self):
        s=self.sample();s['first_spoken_line']='Four pages. Two sheets.';s['benefit_explicit_in_first_line']=False
        self.assertFalse(evaluate(s)['pass'])
