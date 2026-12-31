import hashlib,json,os,tempfile,unittest
from pathlib import Path
from reel_cycle import atomic,lock,queue_preflight,read,sha,tick,validate_job,check_review

class CycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)
        self.reg={"assignments":[{"id":"C101","repo":"dot"},{"id":"C102","repo":"dot"},{"id":"C103","repo":"muse"}],"hold":[]}
    def tearDown(self):self.tmp.cleanup()
    def job(self,n,topic="C101"):
        q=self.p/n;q.mkdir()
        files={}
        for k in ("raw","voice","ass","word_times","script","hook_report","preview_report","source_report"):
            f=q/k
            if k=="source_report":atomic(f,{"verified":True,"sources":["example"],"rights_verified":True})
            elif k.endswith("report"):atomic(f,{"pass":True})
            else:f.write_text(k)
            files[k]={"path":k,"sha256":sha(f)}
        m={"job_id":n,"topic_id":topic,"frames":780,"inputs":files};atomic(q/"job.json",m)
        return q,m
    def test_busy_skips_new(self):
        self.job("newjob")
        with lock(self.p/".cycle.lock") as acquired:
            self.assertTrue(acquired)
            r=tick(self.p,None,None,self.reg,"dot",False)
            self.assertEqual(r["state"],"BUSY_CONTINUE_OLD")
            self.assertFalse((self.p/"newjob"/"state.json").exists())
    def test_existing_export_has_priority(self):
        prior,_=self.job("oldjob");new,_=self.job("newjob","C102")
        atomic(prior/"state.json",{"state":"EXPORTING"})
        os.utime(prior/"job.json",(100,100));os.utime(new/"job.json",(1,1))
        self.assertEqual(tick(self.p,None,None,self.reg,"dot")["job"],"oldjob")
    def test_bad_job_does_not_block_other(self):
        prior,m=self.job("oldjob");(prior/"raw").write_text("changed input")
        new,_=self.job("newjob","C102")
        os.utime(prior/"job.json",(1,1));os.utime(new/"job.json",(100,100))
        self.assertEqual(tick(self.p,None,None,self.reg,"dot")["job"],"newjob")
        self.assertEqual(read(prior/"state.json")["state"],"STALE_INPUTS")
    def test_wrong_owner_reject(self):
        q,_=self.job("other","C103");self.assertEqual(tick(self.p,None,None,self.reg,"dot")["state"],"NO_READY_JOB")
        self.assertEqual(read(q/"state.json")["state"],"REJECTED")
    def test_missing_runtime_no_start(self):
        self.job("waiting");r=tick(self.p,None,None,self.reg,"dot",True)
        self.assertEqual(r["state"],"WAITING_RUNTIME");self.assertEqual(r["started"],0)
    def test_no_path_escape(self):
        q,m=self.job("badpath");m["inputs"]["raw"]["path"]="../outside"
        with self.assertRaisesRegex(ValueError,"outside job"):validate_job(q,m)
    def test_false_qa_fails(self):
        q,m=self.job("badqa");atomic(q/"hook_report",{"pass":False});m["inputs"]["hook_report"]["sha256"]=sha(q/"hook_report")
        with self.assertRaisesRegex(ValueError,"QA not passed"):validate_job(q,m)
    def test_completed_exact_review_reuse(self):
        q,m=self.job("donejob");p=validate_job(q,m);o=q/"review";o.mkdir()
        for n in ("master","mobile"):(o/f"{n}.mp4").write_text(n)
        atomic(o/"final-review.json",{"pass":True,**{n:{"sha256":sha(o/f"{n}.mp4")} for n in ("master","mobile")}})
        for name,keys in (("mux",("raw","voice","ass")),("verify",("word_times","script"))):
            atomic(o/f"{name}.stage.json",{"pass":True,"input_sha256":{str(p[k].resolve()):sha(p[k]) for k in keys}})
        self.assertTrue(check_review(o,p));r=tick(self.p,None,None,self.reg,"dot",True)
        self.assertTrue(r["reused"]);self.assertEqual(r["started"],0)
        (q/"script").write_text("changed");self.assertFalse(check_review(o,p))
    def test_archived_or_missing_review_never_reexports(self):
        past,_=self.job("pastjob");new,_=self.job("newjob","C102")
        atomic(past/"state.json",{"state":"REVIEW_READY","manifest_sha256":sha(past/"job.json")})
        os.utime(past/"job.json",(1,1));os.utime(new/"job.json",(100,100))
        self.assertEqual(tick(self.p,None,None,self.reg,"dot")["job"],"newjob")
        self.assertEqual(read(past/"state.json")["state"],"REVIEW_FILES_MISSING")
        self.assertEqual(tick(self.p,None,None,self.reg,"dot")["job"],"newjob")
    def test_queue_integrity(self):
        s="example script";d=hashlib.sha256(s.encode()).hexdigest()
        reg={"assignments":[{"id":"C101","repo":"dot","script_sha256":d}],"hold":[]};q={"repository":"dot","scripts":[{"id":"C101","voice_script_en":s}]}
        self.assertEqual(queue_preflight(reg,q,"dot")["assigned"],1);q["scripts"][0]["voice_script_en"]="bad"
        with self.assertRaises(AssertionError):queue_preflight(reg,q,"dot")
if __name__=="__main__":unittest.main()
