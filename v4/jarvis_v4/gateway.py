"""Portable, stateless inference gateway for an independently authorized host.

Only text inference, no desktop capabilities, access to personal files, or shell.
Bind to loopback by default and put an authenticated TLS proxy in front if needed.
"""
from __future__ import annotations
import hmac, json, os, threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from openjarvis.core.types import Message, Role
from openjarvis.engine.ollama import OllamaEngine
from .policy import safe_model
from .storage import Store

MAX_BODY = 28_000
class Gateway:
    def __init__(self, token, model, state, engine=None, max_calls=30):
        if not isinstance(token,str) or len(token)<32:raise ValueError("Gateway requires a strong secret")
        self.token=token;self.model=safe_model(model);self.store=Store(state)
        self.engine=engine or (lambda: OllamaEngine(host="http://127.0.0.1:11434",timeout=100))
        self.max_calls=max(1,min(200,int(max_calls)));self.lock=threading.BoundedSemaphore(1)
    def authorized(self,header):
        return isinstance(header,str) and hmac.compare_digest(header.encode(),("Bearer "+self.token).encode())
    def chat(self,payload):
        if not isinstance(payload,dict):return 400,{"error":"Invalid request"}
        allowed={"messages","model","temperature","max_tokens","stream"}
        if set(payload)-allowed or payload.get("stream",False) is not False or payload.get("model")!=self.model:
            return 400,{"error":"Only non-streaming text on the configured model is supported"}
        messages=payload.get("messages")
        if not isinstance(messages,list) or not 1<=len(messages)<=16:return 400,{"error":"Invalid messages"}
        count=0;clean=[]
        for msg in messages:
            if not isinstance(msg,dict) or set(msg)!={"role","content"} or msg.get("role") not in {"system","user","assistant"} or not isinstance(msg.get("content"),str):
                return 400,{"error":"Only text messages are accepted"}
            count+=len(msg["content"])
            if count>16000:return 413,{"error":"Prompt limit exceeded"}
            clean.append(Message(Role(msg["role"]),msg["content"]))
        if clean[-1].role!=Role.USER:return 400,{"error":"Last message must be user"}
        if not self.lock.acquire(blocking=False):return 429,{"error":"Gateway busy"}
        engine=None
        try:
            if not self.store.consume_cloud(self.max_calls):return 429,{"error":"Daily limit reached"}
            engine=self.engine()
            response=engine.generate(clean,model=self.model,temperature=.35,max_tokens=1000)
            answer=response.get("content")
            if not isinstance(answer,str) or not answer.strip():return 502,{"error":"Model returned no text"}
            return 200,{"object":"chat.completion","model":self.model,"choices":[{"index":0,"message":{"role":"assistant","content":answer[:16000]},"finish_reason":"stop"}]}
        except Exception:return 503,{"error":"Model unavailable"}
        finally:
            if engine:
                try:engine.close()
                except Exception:pass
            self.lock.release()
def handler(gateway):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup();self.connection.settimeout(10)
        def log_message(self,*args):
            pass # Never log requests or authorization headers.
        def send_json(self,status,data):
            body=json.dumps(data,ensure_ascii=False).encode()
            self.send_response(status);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(body)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(body)
        def do_GET(self):
            if self.path=="/health":self.send_json(200,{"status":"running"})
            else:self.send_json(404,{"error":"Not found"})
        def do_POST(self):
            if self.path!="/v1/chat/completions":return self.send_json(404,{"error":"Not found"})
            if not gateway.authorized(self.headers.get("Authorization")):return self.send_json(401,{"error":"Unauthorized"})
            try:n=int(self.headers.get("Content-Length","-1"))
            except ValueError:n=-1
            if n<1 or n>MAX_BODY:return self.send_json(413,{"error":"Invalid request length"})
            if self.headers.get("Content-Type","").split(";")[0].strip().lower()!="application/json":return self.send_json(415,{"error":"JSON required"})
            try:payload=json.loads(self.rfile.read(n))
            except (ValueError,OSError):return self.send_json(400,{"error":"Malformed request"})
            status,data=gateway.chat(payload);self.send_json(status,data)
    return Handler
def main():
    secret=os.environ.get("JARVIS_GATEWAY_TOKEN","")
    if not secret:raise SystemExit("Gateway disabled: no authorized secret supplied")
    state=Path(os.environ.get("JARVIS_GATEWAY_STATE","./gateway-state"))
    gateway=Gateway(secret,os.environ.get("JARVIS_GATEWAY_MODEL","qwen2.5:3b"),state,max_calls=int(os.environ.get("JARVIS_GATEWAY_DAILY_LIMIT","30")))
    # No arbitrary public binding. External TLS proxy must enforce request limits.
    server=ThreadingHTTPServer(("127.0.0.1",int(os.environ.get("JARVIS_GATEWAY_PORT","8787"))),handler(gateway))
    print("Gateway listening on loopback; private inference only.",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
