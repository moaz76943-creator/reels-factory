import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"qa"))
from relevance_hook_gate import check
def sample():
    return dict(category="money_energy", viewer_problem="Drafty window", viewer_action="Close curtains at night", benefit="Reduce heat loss", caveat="Effects vary",sources=[{"url":"https://example.test","supports":"Fixture claim only"}],editorial_relevance={k:{"score":4,"reason":"Fixture only"} for k in ("daily_relevance","actionability","benefit","evidence")},hooks=[dict(id=str(i),line=f"Keep the room warmer {i}",visual_event="curtain closes against heat loss",surprise="two rooms diverge",event_start_s=0,event_visible_s=1.5) for i in range(3)],selected_hook="0",hook_selection_reason="Fixture hypothesis",benefit_clear_by_s=2,english_script="Fixture",arabic_translation="هذه ترجمة اختبارية طويلة فقط للتحقق من أن الحقل موجود بشكل صحيح وليس اعتماداً.")
class TestRelevance(unittest.TestCase):
    def test_valid_structure(self): self.assertTrue(check(sample())["pass"])
    def test_trivia_fails(self):
        p=sample();p["category"]="trivia";p["viewer_action"]=""
        self.assertFalse(check(p)["pass"])
    def test_cultural_infrastructure_allowed(self):
        p=sample();p["category"]="culture_infrastructure";self.assertTrue(check(p)["pass"])
    def test_owner_rejected_language_and_door(self):
        for topic in ["english_how_long_does_it_take","english_borrow_vs_lend","measure_delivery_route_before_ordering_furniture"]:
            p=sample();p["topic_id"]=topic;self.assertFalse(check(p)["pass"])
    def test_late_hook_fails(self):
        p=sample();p["hooks"][0]["event_visible_s"]=2.5
        self.assertFalse(check(p)["pass"])
    def test_translation_required(self):
        p=sample();p["arabic_translation"]=""
        self.assertFalse(check(p)["pass"])
    def test_duplicate_hooks_fail(self):
        p=sample();p["hooks"][1]["line"]=p["hooks"][0]["line"]
        self.assertFalse(check(p)["pass"])
