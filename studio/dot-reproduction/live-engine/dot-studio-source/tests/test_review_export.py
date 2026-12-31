import unittest,tempfile
from pathlib import Path
from engine.review_export import stage
class TestResume(unittest.TestCase):
    def test_idempotent_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);src=p/"src";out=p/"out";src.write_text("a");calls=[]
            def produce():calls.append(1);out.write_text("b");return {"pass":True}
            stage(p,"test",[src],[out],produce,recipe={"sha256":"test-v1"})
            self.assertTrue(stage(p,"test",[src],[out],produce,recipe={"sha256":"test-v1"})["reused"]);self.assertEqual(len(calls),1)
            src.write_text("changed")
            with self.assertRaises(ValueError):stage(p,"test",[src],[out],produce,recipe={"sha256":"test-v1"})
    def test_output_changed_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);src=p/"src";out=p/"out";src.write_text("a")
            def produce():out.write_text("b");return {"pass":True}
            stage(p,"test",[src],[out],produce,recipe={"sha256":"test-v1"});out.write_text("bad")
            with self.assertRaises(ValueError):stage(p,"test",[src],[out],produce,recipe={"sha256":"test-v1"})
    def test_recipe_changed_fails_without_replacing_media(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);src=p/"src";out=p/"out";src.write_text("a")
            def produce():out.write_text("b");return {"pass":True}
            stage(p,"test",[src],[out],produce,recipe={"sha256":"test-v1"})
            with self.assertRaises(ValueError):
                stage(p,"test",[src],[out],produce,recipe={"sha256":"test-v2"})
            self.assertEqual(out.read_text(),"b")
