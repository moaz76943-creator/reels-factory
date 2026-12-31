import unittest,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from caption_region_proposals import phrases,choices
class RegionProposals(unittest.TestCase):
 def test_join_highlighted_events_in_same_phrase(self):
  a=r"Dialogue: 0,0:00:00.00,0:00:00.30,Caption,,0,0,0,,{\an5\pos(540,1450)}{\c&H00C8FF&}A{\c&HFFFFFF&} test"
  b=r"Dialogue: 0,0:00:00.30,0:00:00.63,Caption,,0,0,0,,{\an5\pos(540,1450)}A {\c&H00C8FF&}test{\c&HFFFFFF&}"
  r=phrases(a+'\n'+b);self.assertEqual(len(r),1);self.assertEqual(r[0]['body'],'A test')
 def test_dark_clear_region_preferred_without_forcing(self):
  f=np.full((5,480,270),30,dtype=np.uint8);f[:,350:377,:]=220
  g={'start':0,'end':.9,'body':'wide phrase'}
  r=choices(f,g,lambda _:600);self.assertIn(r['proposed_center_y'],(1360,1530))
  blank=np.full_like(f,30);self.assertEqual(choices(blank,g,lambda _:600)['proposed_center_y'],1450)
