import unittest
from engine.spoken_tokens import spoken_tokens
from qa.hook_review_gate import phrase_end
from qa.review_asr import evaluate

class NumberOrthographyTest(unittest.TestCase):
    def test_exact_cardinal_equivalent(self):
        self.assertEqual(spoken_tokens('4 pages, 2 sheets.'),spoken_tokens('four pages, two sheets.'))
        self.assertNotEqual(spoken_tokens('4 pages, 2 sheets.'),spoken_tokens('five pages, two sheets.'))
        self.assertEqual(phrase_end([{'word':'four','end':.4},{'word':'pages','end':.8},{'word':'two','end':1.2},{'word':'sheets','end':1.4}],'4 pages 2 sheets'),1.4)
    def test_no_numeric_substitution_for_compound_numeric_formats(self):
        for s in ['4.2','4/2','4-2','4:2','42','4th']:
            self.assertNotIn('four',spoken_tokens(s))
        self.assertNotEqual(spoken_tokens('paper'),spoken_tokens('papers'))
    def test_review_exact_count_mismatch_fails(self):
        a=[{'word':'4','start':0,'end':.4}];b=[{'word':'four','start':0,'end':.4}]
        self.assertTrue(evaluate(b,a,'4')['pass'])
        self.assertFalse(evaluate([{'word':'five','start':0,'end':.4}],a,'4')['pass'])

    def test_non_equivalent_word_diagnostic(self):
        a=[{'word':'paper','start':0,'end':.4}]
        b=[{'word':'papers','start':0,'end':.4}]
        r=evaluate(b,a,'paper')
        self.assertFalse(r['pass'])
        self.assertEqual(r['word_differences'][0]['source'],['paper'])
        self.assertEqual(r['word_differences'][0]['decoded'],['papers'])
