import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from kokoro_native import verify
from batch import sha
class VoicePinTests(unittest.TestCase):
 def test_invalid_model_requires_stop(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);cfg={'runtime_executable':'tts','model':'model','projector':'voice','runtime_executable_sha256':'a'*64,'model_sha256':'b'*64,'projector_sha256':'c'*64}
   for x in ['tts','model','voice']:(p/x).write_bytes(b'fixture')
   self.assertRaises(ValueError,verify,p,cfg)
 def test_verified_exact_local_inputs(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);cfg={'runtime_executable':'tts','model':'model','projector':'voice'}
   for x in ['runtime_executable','model','projector']:
    (p/cfg[x]).write_text(x);cfg[x+'_sha256']=sha(p/cfg[x])
   self.assertEqual([q.name for q in verify(p,cfg)],['tts','model','voice'])
