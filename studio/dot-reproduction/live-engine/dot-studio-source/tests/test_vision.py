import json,sys,unittest,os
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from vision_gate import evaluate,parse_response
class VisionTests(unittest.TestCase):
 def test_no_credentials_no_network(self):
  with patch.dict(os.environ,{},clear=True),patch('urllib.request.urlopen') as net:
   self.assertEqual(evaluate('not-present.mp4','no-output.json')['status'],'HOLD')
   net.assert_not_called()
 def test_rubric_parsing(self):
  response={'responseId':'TEST-RECEIPT','modelVersion':'FIXTURE','candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps({'parts':{'hook':25,'visual':25,'sound':20,'captions':15,'complete':15},'sev0_defects':[],'notes':['fixture']})}]}}]}
  self.assertEqual(parse_response(response,'a'*64,0.01)['score'],100)
  response['candidates'][0]['finishReason']='MAX_TOKENS'
  with self.assertRaises(ValueError):parse_response(response,'a'*64,0.01)
