import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from realign import realign
class ReAlignTests(unittest.TestCase):
 def test_map_exact_trim(self):
  old=[{'words':[{'word':'Paper','start':0,'end':.5},{'word':'bends','start':1.7,'end':2}]}]
  new=[{'words':[{'word':'Paper','start':0,'end':.5},{'word':'bends','start':.9,'end':1.2}]}]
  a,r=realign(old,new,[(.7,1.5)]);self.assertEqual(r['independent_fraction'],1);self.assertAlmostEqual(a[0]['words'][1]['start'],.9)
 def test_crossed_word(self):
  old=[{'words':[{'word':'Paper','start':0,'end':.5}]}]
  with self.assertRaises(ValueError):realign(old,old,[(.1,.6)])
