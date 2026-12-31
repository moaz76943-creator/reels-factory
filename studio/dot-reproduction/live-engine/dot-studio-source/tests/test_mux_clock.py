import unittest
from unittest.mock import patch
import os
import tempfile
import subprocess
from pathlib import Path
from engine.mux_clock import mux_clock
class TestMuxClock(unittest.TestCase):
    def test_one_frame_loss_prevented(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root);v=p/'v.mp4';a=p/'a.wav';o=p/'out.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=blue:s=64x96:r=30','-frames:v','60','-c:v','libx264','-pix_fmt','yuv420p',str(v)],check=True)
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','anullsrc=r=48000:cl=mono','-t','1.995',str(a)],check=True)
            r=mux_clock(v,a,o);self.assertEqual(r['output_frames'],60)

    def test_caption_cache_isolated_to_mux_process(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root); v=p/'v.mp4'; a=p/'a.wav'; o=p/'o.mp4'; ass=p/'c.ass'; fonts=p/'fonts'
            info={'r_frame_rate':'30/1'}; parent=os.environ.get('XDG_CACHE_HOME'); seen=[]
            def fake_run(args,check,env):
                cache=Path(env['XDG_CACHE_HOME']); self.assertTrue(cache.is_dir()); seen.append(cache)
                self.assertEqual(os.environ.get('XDG_CACHE_HOME'),parent)
                self.assertIn(f'ass={ass}:fontsdir={fonts}',args)
            with patch('engine.mux_clock.spec',side_effect=[(info,60),(info,60)]),patch('engine.mux_clock.subprocess.run',side_effect=fake_run):
                self.assertTrue(mux_clock(v,a,o,ass,fonts)['pass'])
            self.assertEqual(len(seen),1); self.assertFalse(seen[0].exists())
