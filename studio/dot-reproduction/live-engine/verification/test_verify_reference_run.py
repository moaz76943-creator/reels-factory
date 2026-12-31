import io,json,unittest,zipfile
from verify_reference_run import REPO,WORKFLOW,verify_records,inspect_zip,digest

def fixture():
    sha="a"*40;video=b"fake unit-test bytes, not a real MP4";run={"id":123,"repository":{"full_name":REPO},"path":WORKFLOW,"head_sha":sha,"status":"completed","conclusion":"success","event":"workflow_dispatch","run_attempt":1}
    receipt={"schema_version":1,"scope":"canonical_github_reference_render_only","status":"PASS","repository":REPO,"source_commit":sha,"run_id":"123","run_attempt":"1","reference":"oven-034","publish":False,"muse_adoption_verified":False,"output":{"path":"oven-reference.mp4","sha256":digest(video),"bytes":len(video),"width":1080,"height":1920,"frame_count":60,"fps":"30/1"}}
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as z:z.writestr("receipt.json",json.dumps(receipt));z.writestr("oven-reference.mp4",video)
    b=out.getvalue();a={"id":456,"name":"dot-reference-oven-123-1","expired":False,"workflow_run":{"id":123},"size_in_bytes":len(b),"digest":"sha256:"+digest(b)}
    return sha,video,run,a,b

class VerifyTests(unittest.TestCase):
    def test_records_and_integrity(self):
        sha,vid,r,a,b=fixture();verify_records(r,a,sha,123);self.assertEqual(inspect_zip(b,r,a,sha)[1],vid)
    def test_wrong_repo(self):
        sha,vid,r,a,b=fixture();r["repository"]["full_name"]="untrusted/other"
        with self.assertRaises(ValueError):verify_records(r,a,sha,123)
    def test_wrong_workflow(self):
        sha,vid,r,a,b=fixture();r["path"]="fake.yml"
        with self.assertRaises(ValueError):verify_records(r,a,sha,123)
    def test_failed_run(self):
        sha,vid,r,a,b=fixture();r["conclusion"]="failure"
        with self.assertRaises(ValueError):verify_records(r,a,sha,123)
    def test_changed_source(self):
        sha,vid,r,a,b=fixture()
        with self.assertRaises(ValueError):verify_records(r,a,"b"*40,123)
    def test_wrong_artifact_run(self):
        sha,vid,r,a,b=fixture();a["workflow_run"]["id"]=567
        with self.assertRaises(ValueError):verify_records(r,a,sha,123)
    def test_tampered_archive(self):
        sha,vid,r,a,b=fixture()
        with self.assertRaises(ValueError):inspect_zip(b+b"tamper",r,a,sha)
    def test_missing_digest(self):
        sha,vid,r,a,b=fixture();a.pop("digest")
        with self.assertRaises(ValueError):verify_records(r,a,sha,123)
    def test_no_fake_success_without_media(self):
        sha,vid,r,a,b=fixture();out=io.BytesIO()
        with zipfile.ZipFile(out,"w") as z:z.writestr("receipt.json","{}")
        b=out.getvalue();a["digest"]="sha256:"+digest(b)
        with self.assertRaises(ValueError):inspect_zip(b,r,a,sha)

if __name__=="__main__":unittest.main()
