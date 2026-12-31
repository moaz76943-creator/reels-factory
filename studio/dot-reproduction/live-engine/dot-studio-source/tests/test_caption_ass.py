import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from caption_ass import build,measure_factory,word_rows
class CaptionTests(unittest.TestCase):
 def sample(self):
  words='Paper bends but this shape resists bending'.split()
  return [{'words':[{'word':w,'start':i*.3,'end':(i+1)*.3} for i,w in enumerate(words)]}]
 def test_measured_layout(self):
  ass,r=build(self.sample(),'Paper bends but this shape resists bending',measure_factory())
  self.assertEqual(r['words'],7);self.assertEqual(r['events'],7);self.assertLessEqual(r['max_width_px'],840)
  self.assertIn('Montserrat,94,',ass);self.assertIn('&HFF000000',ass);self.assertEqual(ass.count('Dialogue:'),7)
 def test_transcript_difference(self):
  with self.assertRaises(ValueError):build(self.sample(),'Different content',measure_factory())
 def test_bad_times(self):
  s=self.sample();s[0]['words'][2]['start']=0
  with self.assertRaises(ValueError):word_rows(s)
 def test_hook_stops_at_script_sentence_not_asr_punctuation(self):
  s="Cold wash. Less energy. Much of the energy."
  words="Cold wash, less energy. Much of the energy.".split()
  rows=[{'words':[{'word':w,'start':i*.27,'end':(i+1)*.27} for i,w in enumerate(words)]}]
  ass,r=build(rows,s,measure_factory());events=[x for x in ass.splitlines() if x.startswith('Dialogue:')]
  self.assertIn('wash.',events[0])
  self.assertNotIn('Less',events[0])
  self.assertNotIn('Much',events[2])
  self.assertEqual(len(events),len(words))
  self.assertIn('0:00:00.54',events[2])
 def test_hyphen_split_preserves_compound_and_clock(self):
  s="Poor Wi-Fi? Move it."
  w=["Poor","Wi","-Fi.","Move","it."]
  rows=[{"words":[{"word":x,"start":i*.3,"end":(i+1)*.3} for i,x in enumerate(w)]}]
  ass,r=build(rows,s,measure_factory())
  import re
  lines=[re.sub(r'\{[^}]*\}','',x.split(',,',1)[-1]) for x in ass.splitlines() if x.startswith('Dialogue:')]
  self.assertTrue(all("Wi-Fi?" in x and "Wi -Fi" not in x for x in lines[:3]))
  self.assertEqual(r['events'],5)

 def test_preflight_single_word_rejects_before_synthesis(self):
  from caption_ass import preflight_script_width
  self.assertEqual(preflight_script_width("Front and rear pressures may differ."),[])
  self.assertEqual(preflight_script_width("Front and rear recommendations may differ."),[{"token":"recommendations","width_px":907.1,"limit_px":840}])

 def test_compound_at_phrase_limit_moves_entire_unit(self):
  script='A new deck can have some four-page forms.'
  w=['A','new','deck','can','have','some','four','-page','forms.']
  rows=[{'words':[{'word':x,'start':i*.25,'end':(i+1)*.25} for i,x in enumerate(w)]}]
  import re
  ass,r=build(rows,script,measure_factory());events=[re.sub(r'\{[^}]*\}','',x) for x in ass.splitlines() if x.startswith('Dialogue:')]
  self.assertEqual(len(events),9);self.assertTrue(all('four-page' in x for x in events[6:8]));self.assertTrue(all('four-page' not in x for x in events[:6]))

 def test_decimal_split_stays_complete_in_every_visible_event(self):
  import re
  script='That is 12.5 megabytes.'
  spoken=['That','is','12.','5','megabytes.']
  rows=[{'words':[{'word':x,'start':i*.30,'end':(i+1)*.30}for i,x in enumerate(spoken)]}]
  ass,r=build(rows,script,measure_factory());events=[re.sub(r'\{[^}]*\}','',x)for x in ass.splitlines()if x.startswith('Dialogue:')]
  self.assertEqual(r['words'],5);self.assertEqual(r['events'],4);self.assertEqual(r['decimal_atoms_merged'][0]['literal'],'12.5')
  self.assertTrue(all('12.5' in x for x in events));self.assertFalse(any('12. 5' in x or '12.\\N5' in x for x in events))
  self.assertIn('0:00:00.60,0:00:01.20',ass)
 def test_decimal_point_is_not_invented(self):
  spoken=['12','5'];rows=[{'words':[{'word':x,'start':i*.3,'end':(i+1)*.3}for i,x in enumerate(spoken)]}]
  with self.assertRaisesRegex(ValueError,'decimal caption must match'):build(rows,'12.5',measure_factory())
 def test_decimal_three_pieces(self):
  w=['12','.','5.'];rows=[{'words':[{'word':x,'start':i*.2,'end':(i+1)*.2}for i,x in enumerate(w)]}]
  ass,r=build(rows,'12.5.',measure_factory());self.assertEqual(r['events'],1);self.assertIn('12.5.',ass)
 def test_asr_fake_hyphen_removed_when_script_has_space(self):
  w=['Heavy','-wet','towels.'];rows=[{'words':[{'word':x,'start':i*.3,'end':(i+1)*.3}for i,x in enumerate(w)]}]
  import re
  ass,r=build(rows,'Heavy wet towels.',measure_factory());visible=re.sub(r'\{[^}]*\}','',ass);self.assertIn('Heavy wet',visible);self.assertIn('towels.',visible);self.assertNotIn('Heavy-wet',visible)
