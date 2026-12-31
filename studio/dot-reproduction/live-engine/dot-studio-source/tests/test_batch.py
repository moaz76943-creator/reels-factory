from pathlib import Path
import copy,json,sys,tempfile,unittest,time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from batch import preflight,read,valid_slot,similar,sha
from evidence import release_errors,checked_tools
class MatrixTests(unittest.TestCase):
 def test_partial_failure_isolated(self):
  with tempfile.TemporaryDirectory(dir=ROOT) as t:
   base=Path(t);out=base/'out';plans=[]
   for i,topic in enumerate(['paper_flute','thermal_wood','soap_bubbles','vacuum_flask','glass_prism']):
    j=read(ROOT/'projects/cardboard/project.json')
    j.update(topic_id=topic,music=False,foley=[{'license':'CC0'}])
    j['voice'].update(engine='kokoro_am_michael',voice_id='am_michael',status='review-ready',license='Apache-2.0',word_times='fixture-only')
    for s in j['shots']:
     s['asset_ids']=['hero-stock'];s['visual']='parcel on tabletop';s['hero_action']='parcel moves'
    p=base/(topic+'.json');p.write_text(json.dumps(j))
    plans.append({'reel_id':f'TEST-{i}','topic_id':topic,'channel_id':f'TEST{i}','schedule_slot_amman':'2027-01-01T12:00:00+03:00','voice_engine':'kokoro_am_michael','hook_first_2s':{'spoken':'Why does this happen?','visual_action':'parcel moves'},'project':str(p.relative_to(ROOT))})
   plans[2]['hook_first_2s']={}
   b={'timezone':'Asia/Amman','reels':plans}
   r=preflight(b,channels={f'TEST{i}':'Test Fixture' for i in range(5)},registry=[],registry_verified=True,out=out,check_files=False)
   self.assertEqual([x['reel_id'] for x in r['reels']],['TEST-0','TEST-1','TEST-3','TEST-4'])
   self.assertEqual(len(r['rejected']),1)
   self.assertTrue((out/'rejected/TEST-2/report.json').exists())
   self.assertLess(r['elapsed_s'],1)
 def test_owner_kokoro_only(self):
  from batch import RULES
  self.assertEqual(RULES['voice_engines'],['kokoro_am_michael'])
  self.assertEqual(RULES['voice_id'],'am_michael')
  self.assertNotIn('pocket_tts',RULES['voice_engines'])
 def test_unverified_registry_fails_closed(self):
  b=read(ROOT/'batches/next.json');r=preflight(b,channels={},registry=[],registry_verified=False,check_files=False)
  self.assertEqual(len(r['reels']),0);self.assertEqual(len(r['rejected']),5)
 def test_slot(self):
  self.assertTrue(valid_slot('2026-12-31T20:00:00+03:00'))
  for s in ['2026-12-31T20:01:00+03:00','2026-12-31T20:00:00+00:00','2026-12-31T09:00:00+03:00','invalid']:
   self.assertFalse(valid_slot(s))
 def test_missing_real_vision_and_tools_block(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'fake.mp4';p.write_bytes(b'test fixture, not video')
   h=sha(p);e=release_errors(p,{'pass':True,'sha256':h,'sev0_defects':[]},{'provider':'Gemini Vision','score':99,'sha256':h,'sev0_defects':[]},{'video_sha256':h,'tools':[]},True,True)
   self.assertEqual(len(e),2)
 def test_license_and_measurement(self):
  row={'tool':'tested','license':'MIT','elapsed_s':.01,'exit_code':0,'executed':True,'stdout_sha256':'a'*64,'stderr_sha256':'b'*64}
  self.assertEqual(checked_tools({'tools':[row,row]}),{'tested'})
  row['license']='AGPL-3.0';self.assertEqual(checked_tools({'tools':[row]}),set())
if __name__=='__main__':unittest.main()
