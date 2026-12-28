import tempfile, unittest
from pathlib import Path
from jarvis_v4.gateway import Gateway
class Fake:
 def generate(self,messages,**kwargs):return {"content":"verified response"}
 def close(self):pass
class GatewayTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory()
  self.g=Gateway("x"*32,"test",Path(self.temp.name),Fake,max_calls=1)
  self.payload={"model":"test","messages":[{"role":"user","content":"hello"}]}
 def tearDown(self):self.temp.cleanup()
 def test_auth(self):
  self.assertTrue(self.g.authorized("Bearer "+"x"*32));self.assertFalse(self.g.authorized("Bearer wrong"))
 def test_inference_and_limit(self):
  status,r=self.g.chat(self.payload)
  self.assertEqual(status,200);self.assertEqual(r["choices"][0]["message"]["content"],"verified response")
  self.assertEqual(self.g.chat(self.payload)[0],429)
 def test_no_tools_or_wrong_model(self):
  self.assertEqual(self.g.chat(dict(self.payload,tools=[]))[0],400)
  self.assertEqual(self.g.chat(dict(self.payload,model="wrong"))[0],400)
  self.assertEqual(self.g.chat(dict(self.payload,messages=[{"role":"tool","content":"private"}]))[0],400)
 def test_large_prompt(self):
  self.assertEqual(self.g.chat(dict(self.payload,messages=[{"role":"user","content":"x"*17000}]))[0],413)
