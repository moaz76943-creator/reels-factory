import unittest
from qa.overlay_geometry_gate import evaluate

def layer(y,h=100,visible=True):
    return {"visibility":"visible" if visible else "hidden","display":"block","rect":{"x":65,"y":y,"w":950,"h":h}}

def row(frame,tag_y=220,tag_visible=True):
    return {"frame":frame,"actual_dom_layers":{"title":layer(90),"tag":layer(tag_y,visible=tag_visible)}}

class GeometryTests(unittest.TestCase):
    def test_clear(self):self.assertTrue(evaluate([row(0),row(1)],2)["pass"])
    def test_real_overlap(self):self.assertEqual(evaluate([row(0,160)],1)["failures"][0]["reason"],"TITLE_TAG_OVERLAP")
    def test_caption_overlap(self):self.assertEqual(evaluate([row(0,1220)],1)["failures"][0]["reason"],"TAG_OUTSIDE_SAFE_AREA")
    def test_hidden_tag_not_evidence(self):self.assertFalse(evaluate([row(0,160,False)],1)["pass"])
    def test_missing_frame(self):self.assertFalse(evaluate([row(0)],2)["pass"])
    def test_non_finite(self):self.assertFalse(evaluate([row(0,float("nan"))],1)["pass"])

if __name__=="__main__":unittest.main()
