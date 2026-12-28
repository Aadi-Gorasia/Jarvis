import tempfile, unittest
from pathlib import Path
from jarvis_v4.config import Config
from jarvis_v4.storage import Store
from jarvis_v4.tools import Tools,calc
from jarvis_v4.policy import source_path,safe_model
from jarvis_v4.brain import Assistant
class Engine:
 def __init__(self): self.steps=0
 def generate(self,messages,**kwargs):
  self.steps+=1
  if self.steps==1:return {"tool_calls":[{"id":"1","name":"calculate","arguments":{"expression":"7*9"}}]}
  return {"content":"63"}
 def close(self):pass
class CoreTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory()
  self.state=Path(self.temp.name)/"state"
  self.cfg=Config(state=self.state)
  self.store=Store(self.state)
 def tearDown(self):self.temp.cleanup()
 def test_math(self):
  self.assertEqual(calc("7*9"),"63")
  with self.assertRaises(ValueError):calc("__import__('os')")
 def test_cloud_tools(self):
  with self.assertRaises(ValueError):Tools(self.cfg,self.store).call("memory",{},True)
 def test_quota(self):
  self.assertTrue(self.store.consume_cloud(1))
  self.assertFalse(self.store.consume_cloud(1))
 def test_cloud_disabled(self):
  a=Assistant(self.cfg,self.store)
  self.assertIn("No remote request",a.ask("What is 6*7?","cloud"))
 def test_local_multistep(self):
  a=Assistant(self.cfg,self.store,lambda _:(Engine(),"test"))
  self.assertEqual(a.ask("calculate seven times nine"),"63")
 def test_path(self):
  root=Path(self.temp.name);(root.resolve()/"ok.py").write_text("print(1)")
  self.assertEqual(source_path(root,"ok.py"),root.resolve()/"ok.py")
  for name in ("../bad.py",".env","private.py"):
   with self.assertRaises(ValueError):source_path(root,name)
 def test_cloud_model_in_local(self):
  with self.assertRaises(ValueError):safe_model("x:cloud")
if __name__=="__main__":unittest.main()
