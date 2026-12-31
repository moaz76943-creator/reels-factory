import shutil
import tempfile
import unittest
from pathlib import Path
from engine.stage_recipe import COMMON, RECIPES, ROOT, fingerprint

class TestRecipe(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name in set(COMMON).union(*(set(x[0]) for x in RECIPES.values())):
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        fonts = self.root / "assets/fonts"
        fonts.mkdir(parents=True)
        (fonts / "test.ttf").write_bytes(b"font")
        self.rt = lambda pkgs: {"packages": sorted(pkgs), "version": "v1"}

    def key(self, name, rt=None):
        return fingerprint(name, self.root, rt or self.rt)["sha256"]

    def test_changed_threshold_invalidates_only_raw(self):
        before = {s: self.key(s) for s in RECIPES}
        (self.root / "qa/scene_pulse.py").write_text("changed")
        after = {s: self.key(s) for s in RECIPES}
        self.assertEqual([s for s in before if before[s] != after[s]], ["raw"])

    def test_font_and_runtime_changes(self):
        before = self.key("mux")
        (self.root / "assets/fonts/test.ttf").write_bytes(b"new font")
        self.assertNotEqual(before, self.key("mux"))
        self.assertNotEqual(self.key("verify"), self.key("verify", lambda p: {"version":"v2"}))

    def test_missing_dep_fails(self):
        (self.root / "qa/preview_gate.py").unlink()
        with self.assertRaises(FileNotFoundError):
            self.key("raw")
