import unittest,tempfile
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from engine.review_export import export,stage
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
    def test_missing_final_verifier_fails_before_output_or_audio_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);model=p/"model";model.mkdir();(model/"model.bin").write_bytes(b"mock")
            args=SimpleNamespace(model=model,out=p/"new-review")
            def recipe(name):
                if name=="verify":raise PackageNotFoundError("faster-whisper")
                return {"sha256":name}
            with patch("engine.review_export.fingerprint",side_effect=recipe) as fp, \
                 patch("engine.review_export.stage") as run_stage, \
                 patch("engine.review_export.audio_check") as audio:
                with self.assertRaises(PackageNotFoundError):export(args)
                self.assertEqual([x.args[0] for x in fp.call_args_list],["raw","mux","mobile","verify"])
                run_stage.assert_not_called();audio.assert_not_called()
                self.assertFalse(args.out.exists())
    def test_all_recipes_are_pinned_before_encoding_stages(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);model=p/"model";model.mkdir();(model/"model.bin").write_bytes(b"mock")
            a=SimpleNamespace(model=model,out=p/"new-review",raw=p/"r",voice=p/"v",ass=p/"a",word_times=p/"w",script=p/"s")
            events=[]
            def recipe(n):events.append("pre:"+n);return {"sha256":n}
            def fake_stage(*args,**kwargs):
                self.assertEqual(kwargs["recipe"]["sha256"],args[1]);events.append("stage:"+args[1]);return {"pass":True}
            with patch("engine.review_export.fingerprint",side_effect=recipe), \
                 patch("engine.review_export.stage",side_effect=fake_stage), \
                 patch("engine.review_export.audio_check",return_value={"pass":True}):
                export(a)
            self.assertEqual(events,["pre:raw","pre:mux","pre:mobile","pre:verify","stage:raw","stage:mux","stage:mobile","stage:verify"])
