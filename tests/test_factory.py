import json, pathlib, unittest
from factory.policy import check_spec

class T(unittest.TestCase):
    def test_example_fails_music_and_banned(self):
        s = {"hook": "x", "cta": "y", "music": True, "tools": ["Remotion"],
             "scenes": [{"seconds": 2}, {"seconds": 3}, {"seconds": 3}, {"seconds": 3}, {"seconds": 3}]}
        e = check_spec(s)
        self.assertTrue(any("music" in x for x in e))
        self.assertTrue(any("banned" in x for x in e))
    def test_good_spec(self):
        s = {"hook": "x", "cta": "y", "scenes": [{"seconds": 2}] + [{"seconds": 3}] * 4}
        self.assertEqual(check_spec(s), [])
    def test_auto_publish_blocked(self):
        s = {"hook": "x", "cta": "y", "publish": "auto", "scenes": [{"seconds": 2}] + [{"seconds": 3}] * 4}
        self.assertTrue(check_spec(s))

if __name__ == "__main__":
    unittest.main()
