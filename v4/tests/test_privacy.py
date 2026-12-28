import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import httpx
from jarvis_v4.config import Config
from jarvis_v4.brain import Assistant,SelfHostedEngine,PuterEngine
from jarvis_v4.gateway import Gateway
from jarvis_v4.policy import remote_host
from jarvis_v4.storage import Store
class Spy:
 def __init__(self):self.messages=[];self.options=None
 def generate(self,messages,**kwargs):
  self.messages=messages;self.options=kwargs;return {"content":"public answer"}
 def close(self):pass
class PrivacyTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory()
  self.cfg=Config(state=Path(self.temp.name),cloud_enabled=True)
  self.store=Store(self.cfg.state)
 def tearDown(self):self.temp.cleanup()
 def test_cloud_no_private_context(self):
  spy=Spy();self.cfg.personality="PRIVATE PERSONALITY"
  self.store.remember("PRIVATE FACT");self.store.add("user","PRIVATE HISTORY","local")
  with patch.object(Config,"cloud_token",return_value="synthetic-test-secret"):
   a=Assistant(self.cfg,self.store,lambda _:(spy,"fake"))
   self.assertEqual(a.ask("Public arithmetic question","cloud"),"public answer")
  serialized=str(spy.messages);self.assertIn("Public arithmetic question",serialized)
  for secret in ("PRIVATE FACT","PRIVATE HISTORY","PRIVATE PERSONALITY"):self.assertNotIn(secret,serialized)
  self.assertNotIn("tools",spy.options)
 def test_tasks(self):
  a=Assistant(self.cfg,self.store)
  result=a.ask("add task test persistence");id=result.split()[2].strip(":")
  self.assertIn("test persistence",a.ask("show tasks"))
  self.assertIn("Completed",a.ask("complete task "+id))
  self.assertIn("Done",a.ask("show tasks"))
 def test_gateway_adapter_contract(self):
  gateway=Gateway("x"*32,"test",Path(self.temp.name)/"server",Spy)
  engine=SelfHostedEngine("https://example.invalid","x"*32,"test")
  import json
  def mock(req):
   self.assertEqual(req.url.path,"/v1/chat/completions")
   self.assertTrue(gateway.authorized(req.headers.get("Authorization")))
   status,body=gateway.chat(json.loads(req.content));return httpx.Response(status,json=body)
  engine._client.close()
  engine._client=httpx.Client(base_url="https://example.invalid",headers={"Authorization":"Bearer "+"x"*32},transport=httpx.MockTransport(mock))
  from openjarvis.core.types import Message,Role
  self.assertEqual(engine.generate([Message(Role.USER,"hello")],model="test")["content"],"public answer")
  engine.close()
 def test_symlink_private_source(self):
  from jarvis_v4.policy import source_path
  root=Path(self.temp.name)/"project";root.mkdir();private=root/"credentials";private.mkdir()
  (private/"sample.json").write_text("{}")
  (root/"alias.json").symlink_to(private/"sample.json")
  with self.assertRaises(ValueError):source_path(root,"alias.json")
 def test_url_validation(self):
  for invalid in ("http://example.invalid","https://user:secret@example.invalid","https://example.invalid?token=foo","https://example.invalid/path"):
   with self.assertRaises(ValueError):remote_host(invalid)
 def test_cloud_provider_fail_closed(self):
  self.cfg.cloud_provider="self_hosted";self.cfg.remote_origin="http://example.invalid"
  with patch.object(Config,"cloud_token",return_value="synthetic"):
   self.assertFalse(self.cfg.cloud_ready())
