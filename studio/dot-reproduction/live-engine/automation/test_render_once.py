import tempfile,unittest
from pathlib import Path
from reel_cycle import atomic,sha
from render_once import fingerprint,verify_cached

class RenderReceiptTests(unittest.TestCase):
    def test_cached_output_bound_to_input_and_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);h=p/"scene.html";h.write_text("scene");a=p/"texture.png";a.write_bytes(b"asset");m=p/"assets.json";atomic(m,[{"path":"texture.png","sha256":sha(a)}]);f=fingerprint(p,h,m,780)
            out=p/"preview.mp4";out.write_bytes(b"preview");r=p/"receipt.json";atomic(r,{"pass":True,"input":f,"output_sha256":sha(out)})
            self.assertTrue(verify_cached(r,out,f));h.write_text("new scene");self.assertFalse(verify_cached(r,out,fingerprint(p,h,m,780)))
            out.write_bytes(b"changed");self.assertFalse(verify_cached(r,out,f))
    def test_changed_asset_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);h=p/"scene.html";h.write_text("scene");a=p/"texture.png";a.write_bytes(b"asset");m=p/"assets.json";atomic(m,[{"path":"texture.png","sha256":sha(a)}]);a.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"changed asset"):fingerprint(p,h,m,780)
if __name__=="__main__":unittest.main()
