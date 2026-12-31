import gzip
import json
from pathlib import Path
import tempfile
import unittest
from qa.motion_trace_check import diagnose, load_trace

def row(order,frame=0):
    return {'frame':frame,'time_s':round(frame/30,6),
            'actual_dom_layers':{k:{'computed':{'zIndex':v}} for k,v in [('a','2'),('b','auto')]},
            'layout_hit_stack':[{'x':540,'y':960,'ordered_ids':order}]}

class MotionTraceTests(unittest.TestCase):
    def test_bad_order(self):
        self.assertFalse(diagnose(row(['shade','b','a']),'a',{'a','b'})['layout_expected_on_top'])
    def test_fixed_order(self):
        d=diagnose(row(['shade','a','b']),'a',{'a','b'})
        self.assertTrue(d['layout_expected_on_top'])
        self.assertEqual(d['top_candidate'],'a')
    def test_missing_hit(self):
        self.assertFalse(diagnose(row(['shade']),'a',{'a','b'})['layout_expected_on_top'])
    def test_missing_layer(self):
        with self.assertRaises(ValueError):diagnose(row(['a']),'a',{'a','c'})
    def test_clock(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'trace.gz'
            with gzip.open(p,'wt') as stream:stream.write(json.dumps(row(['a'],1))+'\n')
            with self.assertRaises(ValueError):load_trace(p)
    def test_valid_trace(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'trace.gz'
            with gzip.open(p,'wt') as stream:
                for i in range(3):stream.write(json.dumps(row(['a'],i))+'\n')
            self.assertEqual(len(load_trace(p)),3)
