import unittest
from engine.caption_regions import apply_regions

def line(start,end,body):
    return f"Dialogue: 0,0:00:{start},0:00:{end},Caption,,0,0,0,,{{\\an5\\pos(540,1450)}}{body}"

class RegionTests(unittest.TestCase):
    def test_changes_only_position(self):
        source=line("06.00","06.40",r"{\c&H00C8FF&}The{\c&HFFFFFF&} amount")+"\n"+line("06.40","07.00",r"The {\c&H00C8FF&}amount{\c&HFFFFFF&}")+"\n"
        r=[{"start_s":6,"end_s":7,"center_y":1530,"reason":"meter display overlap"}]
        out,report=apply_regions(source,r)
        self.assertEqual(out,source.replace("540,1450","540,1530"))
        self.assertEqual(report["events_per_region"],[2])

    def test_refuses_mid_phrase_motion(self):
        source=line("06.00","06.40",r"{\c&H00C8FF&}The{\c&HFFFFFF&} amount")+"\n"+line("06.40","07.00",r"The {\c&H00C8FF&}amount{\c&HFFFFFF&}")+"\n"
        with self.assertRaisesRegex(ValueError,"mid-line"):
            apply_regions(source,[{"start_s":6.4,"end_s":7,"center_y":1530,"reason":"test"}])

    def test_rejects_outside_safe_center(self):
        with self.assertRaises(ValueError):
            apply_regions(line("06.00","06.40","word"),[{"start_s":6,"end_s":7,"center_y":1610,"reason":"test"}])
