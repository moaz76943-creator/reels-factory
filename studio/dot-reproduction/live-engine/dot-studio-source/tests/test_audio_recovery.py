import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from audio_builder import recover_loudness
class ResidualLoudness(unittest.TestCase):
    def test_safe_headroom_and_measured_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'audio.wav';p.write_bytes(b'original')
            def fake_run(args): Path(args[-1]).write_bytes(b'corrected')
            with patch('audio_builder.check',side_effect=[{'lufs':-16.1,'true_peak_dbtp':-3.6,'pass':False},{'lufs':-14,'true_peak_dbtp':-1.5,'pass':True}]),patch('audio_builder.run',side_effect=fake_run):
                actual=recover_loudness(p,d)
            self.assertEqual(p.read_bytes(),b'corrected');self.assertEqual(actual['residual_gain_db'],2.1)
    def test_unsafe_peak_refuses_gain(self):
        with patch('audio_builder.check',return_value={'lufs':-16.1,'true_peak_dbtp':-2.1,'pass':False}),patch('audio_builder.run') as run:
            self.assertFalse(recover_loudness('unused','.')['pass']);run.assert_not_called()
    def test_unverified_correction_does_not_replace(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'audio.wav';p.write_bytes(b'original')
            def fake_run(args):Path(args[-1]).write_bytes(b'failed')
            with patch('audio_builder.check',side_effect=[{'lufs':-16.1,'true_peak_dbtp':-3.6,'pass':False},{'lufs':-14,'true_peak_dbtp':-.8,'pass':False}]),patch('audio_builder.run',side_effect=fake_run):
                self.assertFalse(recover_loudness(p,d)['pass'])
            self.assertEqual(p.read_bytes(),b'original')
