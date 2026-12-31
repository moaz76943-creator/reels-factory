import unittest
from qa.lesson_stage_ocr import ORDER,expected_samples,stage_crop,phrase_ok,clean
class LessonStageTests(unittest.TestCase):
 def test_order(self):
    p={'beats':[{'start_s':i,'end_s':i+1,'lesson_stage':s} for i,s in enumerate(ORDER)]}
    self.assertEqual([s for _,s in expected_samples(p)],ORDER)
 def test_reversion_rejected(self):
    p={'beats':[{'start_s':i,'end_s':i+1,'lesson_stage':s} for i,s in enumerate(ORDER[:2]+['LISTEN']+ORDER[2:])]}
    with self.assertRaises(ValueError):expected_samples(p)
 def test_duplicate_adjacent_allowed(self):
    p={'beats':[{'start_s':i,'end_s':i+1,'lesson_stage':s} for i,s in enumerate(['LISTEN']+ORDER)]}
    self.assertEqual(len(expected_samples(p)),7)
 def test_ocr_phrase_boundaries_and_crops(self):
    self.assertTrue(phrase_ok('SUBSCRIBE • FOLLOW','SUBSCRIBE FOLLOW'))
    self.assertFalse(phrase_ok('UNSUBSCRIBE FOLLOW','SUBSCRIBE FOLLOW'))
    self.assertEqual(clean('* LISTEN'),'LISTEN')
    self.assertGreater(stage_crop('USE ELSEWHERE')[0],stage_crop('SEE')[0])
