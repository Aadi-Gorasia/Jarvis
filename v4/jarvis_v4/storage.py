import contextlib, datetime, json, os, sqlite3, uuid
from pathlib import Path
class Store:
 def __init__(self,root):
  self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True);self.root.chmod(0o700)
  self.path=self.root/"assistant.sqlite3"
  with self.db() as d:d.executescript("""
  CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,role TEXT NOT NULL,content TEXT NOT NULL,provider TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);
  CREATE TABLE IF NOT EXISTS facts(id INTEGER PRIMARY KEY,content TEXT UNIQUE NOT NULL);
  CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,title TEXT NOT NULL,state TEXT NOT NULL,result TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP,updated TEXT DEFAULT CURRENT_TIMESTAMP);
  CREATE TABLE IF NOT EXISTS todos(id TEXT PRIMARY KEY,title TEXT NOT NULL,done INTEGER NOT NULL DEFAULT 0,created TEXT DEFAULT CURRENT_TIMESTAMP);
  CREATE TABLE IF NOT EXISTS usage(day TEXT PRIMARY KEY,calls INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,kind TEXT NOT NULL,detail TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);
  """)
  self.path.chmod(0o600)
 @contextlib.contextmanager
 def db(self):
  d=sqlite3.connect(self.path,timeout=10)
  try:
   with d:yield d
  finally:d.close()
 def add(self,role,content,provider="local"):
  with self.db() as d:d.execute("INSERT INTO messages(role,content,provider)VALUES(?,?,?)",(role,content,provider))
 def history(self,n=24,provider=None):
  with self.db() as d:
   if provider:rows=d.execute("SELECT role,content FROM messages WHERE provider=? ORDER BY id DESC LIMIT ?",(provider,n)).fetchall()
   else:rows=d.execute("SELECT role,content FROM messages ORDER BY id DESC LIMIT ?",(n,)).fetchall()
  return [dict(role=r,content=c) for r,c in reversed(rows)]
 def remember(self,text):
  with self.db() as d:d.execute("INSERT OR IGNORE INTO facts(content)VALUES(?)",(text,))
 def facts(self):
  with self.db() as d:return [r[0] for r in d.execute("SELECT content FROM facts ORDER BY id DESC LIMIT 30")]
 def clear(self):
  with self.db() as d:
   for table in ("messages","facts","tasks","audit"):d.execute("DELETE FROM "+table)
 def add_todo(self,title):
  if not isinstance(title,str) or not title.strip() or len(title)>500:raise ValueError("Task needs a title up to 500 characters")
  id=uuid.uuid4().hex[:8]
  with self.db() as d:d.execute("INSERT INTO todos(id,title) VALUES (?,?)",(id,title.strip()))
  return id
 def list_todos(self):
  with self.db() as d:return [dict(id=i,title=t,done=bool(done)) for i,t,done in d.execute("SELECT id,title,done FROM todos ORDER BY done,created DESC LIMIT 40")]
 def complete_todo(self,id):
  with self.db() as d:return bool(d.execute("UPDATE todos SET done=1 WHERE id=?",(id,)).rowcount)
 def cancel_running(self):
  with self.db() as d:d.execute("UPDATE tasks SET state='cancelled',updated=CURRENT_TIMESTAMP WHERE state='running'")
 def audit(self,kind,detail):
  # No prompts, secrets or file contents in audit trail.
  with self.db() as d:d.execute("INSERT INTO audit(kind,detail)VALUES(?,?)",(kind,str(detail)[:280]))
 def create_task(self,title):
  id=uuid.uuid4().hex[:10]
  with self.db() as d:d.execute("INSERT INTO tasks(id,title,state)VALUES(?,?,?)",(id,title,"running"))
  return id
 def finish_task(self,id,result,state="done"):
  with self.db() as d:d.execute("UPDATE tasks SET state=?,result=?,updated=CURRENT_TIMESTAMP WHERE id=?",(state,result[:12000],id))
 def tasks(self):
  with self.db() as d:return [dict(zip(("id","title","state","created"),r)) for r in d.execute("SELECT id,title,state,created FROM tasks ORDER BY created DESC LIMIT 15")]
 def consume_cloud(self,limit):
  day=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
  with self.db() as d:
   d.execute("BEGIN IMMEDIATE")
   n=d.execute("SELECT calls FROM usage WHERE day=?",(day,)).fetchone()
   if n and n[0]>=limit:return False
   d.execute("INSERT INTO usage VALUES(?,1) ON CONFLICT(day) DO UPDATE SET calls=calls+1",(day,))
  return True
 def usage(self):
  day=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
  with self.db() as d:r=d.execute("SELECT calls FROM usage WHERE day=?",(day,)).fetchone()
  return r[0] if r else 0
