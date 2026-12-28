"""NDJSON IPC; native desktop invokes one short-lived process per operation."""
import sys
sys.dont_write_bytecode=True
import json, os, subprocess, signal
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
 elif kind=="cancelled":a.store.cancel_running();emit({"result":"Cancelled."})
 elif kind=="ask":
  model=req.get("model",cfg.local_model)
  mode="cloud" if model.startswith("Cloud · ") else "local"
  if mode=="cloud":
   selection=model.removeprefix("Cloud · ")
   if selection not in cfg.cloud_choices():emit({"error":"Cloud choice not authorized"});return
   if cfg.cloud_provider=="puter":cfg.cloud_model=selection
  else:cfg.local_model=model
  emit({"result":a.ask(req.get("question",""),mode,lambda s:emit({"activity":s}))})
 elif kind=="preferences":emit({"humor":cfg.humor,"personality":cfg.personality})
 elif kind=="save_preferences":
  cfg.save_preferences(req.get("humor",25),req.get("personality",""));emit({"result":"Preferences saved locally."})
 elif kind in ("dictate","wake"):
  python=cfg.voice_python or sys.executable
  command=[python,"-B",str(Path(__file__).with_name("voice_worker.py")),kind]
  child=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
  def stop(signum,frame):
   if child.poll() is None:child.terminate()
   raise SystemExit(0)
  signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
  try:
   for line in child.stdout:print(line.strip(),flush=True)
   child.wait()
  finally:
   if child.poll() is None:child.terminate()
 else:emit({"error":"Unknown request"})
if __name__=="__main__":
 try:main()
 except Exception as e:emit({"error":"Runtime error: "+type(e).__name__})
