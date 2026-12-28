"""NDJSON IPC; native desktop invokes one short-lived process per operation."""
import sys
sys.dont_write_bytecode=True
import json, os, subprocess
from pathlib import Path
from .config import Config
from .brain import Assistant
def emit(value):print(json.dumps(value,ensure_ascii=False),flush=True)
def main():
 req=json.loads(sys.stdin.readline())
 cfg=Config.load();a=Assistant(cfg)
 kind=req.get("kind")
 if kind=="status":emit(a.status())
 elif kind=="history":emit({"messages":a.store.history(30)})
 elif kind=="clear":a.store.clear();emit({"result":"Local conversation and explicit facts cleared."})
 elif kind=="ask":
  model=req.get("model",cfg.local_model)
  mode="cloud" if model.startswith("Cloud · ") else "local"
  if mode=="cloud":cfg.cloud_model=model.removeprefix("Cloud · ")
  else:cfg.local_model=model
  emit({"result":a.ask(req.get("question",""),mode,lambda s:emit({"activity":s}))})
 elif kind in ("dictate","wake"):
  python=cfg.voice_python or sys.executable
  command=[python,"-B",str(Path(__file__).with_name("voice_worker.py")),kind]
  child=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
  try:
   for line in child.stdout:print(line.strip(),flush=True)
   child.wait()
  finally:
   if child.poll() is None:child.terminate()
 else:emit({"error":"Unknown request"})
if __name__=="__main__":
 try:main()
 except Exception as e:emit({"error":"Runtime error: "+type(e).__name__})
