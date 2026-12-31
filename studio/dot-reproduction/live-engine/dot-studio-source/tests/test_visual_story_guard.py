import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"qa"))
from visual_story_guard import check
def sample():
    bounds=[0,2,5,8,11.5,15,18.5,22,25,28]
    return {"duration_s":28,"beats":[dict(start_s=a,end_s=b,composition_id=f"shot{i}",source_id="same_object",visual_state=f"state{i}",observable_event=f"event{i}",event_type="physical_change",evidence_probe=f"probe{i}") for i,(a,b) in enumerate(zip(bounds,bounds[1:]))]}
class TestVisualStoryGuard(unittest.TestCase):
    def test_new_states_allowed(self): self.assertTrue(check(sample())["pass"])
    def test_reused_photographic_state_rejected(self):
        q=sample();q["beats"][2]["visual_state"]=q["beats"][1]["visual_state"]
        self.assertFalse(check(q)["pass"])
    def test_camera_zoom_alone_rejected(self):
        q=sample();q["beats"][2]["event_type"]="camera_only"
        self.assertFalse(check(q)["pass"])
    def test_duplicate_event_rejected(self):
        q=sample();q["beats"][2]["observable_event"]=q["beats"][1]["observable_event"]
        self.assertFalse(check(q)["pass"])
