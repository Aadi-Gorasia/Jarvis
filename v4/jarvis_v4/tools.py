from __future__ import annotations
import ast, math, datetime, json, os, re, sqlite3, subprocess, operator, urllib.request, urllib.parse
from pathlib import Path
from .policy import source_path,redact,SOURCE_EXT,DENY,SENSITIVE
def run(args,timeout=10):
 p=subprocess.run(args,text=True,capture_output=True,timeout=timeout,check=False,env={**os.environ,"GIT_OPTIONAL_LOCKS":"0"})
 if p.returncode:raise RuntimeError("Operation failed: "+p.stderr.strip()[:180])
 return p.stdout.strip()
def calc(expression):
 if not isinstance(expression,str) or len(expression)>120:raise ValueError("Invalid expression")
 tree=ast.parse(expression,mode="eval");nodes=list(ast.walk(tree))
 if len(nodes)>45:raise ValueError("Expression too complex")
 ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Mod:operator.mod,ast.Pow:operator.pow}
 def visit(n):
  if isinstance(n,ast.Constant) and type(n.value) in (int,float) and abs(n.value)<1e12:return n.value
  if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):return visit(n.operand)*(1 if isinstance(n.op,ast.UAdd) else -1)
  if isinstance(n,ast.BinOp) and type(n.op) in ops:
   a,b=visit(n.left),visit(n.right)
   if isinstance(n.op,ast.Pow) and (abs(b)>12 or abs(a)>1e8):raise ValueError("Exponent too large")
   result=ops[type(n.op)](a,b)
   if not isinstance(result,(int,float)) or not math.isfinite(result) or abs(result)>1e100:raise ValueError("Result outside limit")
   return result
  raise ValueError("Only arithmetic is allowed")
 return str(visit(tree.body))
class Tools:
 def __init__(self,cfg,store):self.cfg=cfg;self.store=store
 def root(self,project):
  if project not in self.cfg.projects:raise ValueError("Unknown configured project")
  p=Path(self.cfg.projects[project]).expanduser().resolve()
  if not p.is_dir():raise ValueError("Project not available")
  return p
 def project_status(self,project):
  p=self.root(project)
  branch=run(["git","-C",str(p),"branch","--show-current"])
  revision=run(["git","-C",str(p),"log","-3","--format=%h %ad %s","--date=short"])
  status=run(["git","-C",str(p),"status","--short"])
  return f"{project} · {branch}\n{revision}\nWorking tree:\n{status[:2500] or 'Clean'}"
 def read_file(self,project,path):
  file=source_path(self.root(project),path)
  return redact(file.read_text(errors="replace")[:12000])
 def find_file(self,project,query):
  if not isinstance(query,str) or not 1<=len(query)<=100:raise ValueError("Invalid query")
  root=self.root(project);hits=[]
  for d,dirs,files in os.walk(root,followlinks=False):
   dirs[:]=[p for p in dirs if not p.startswith(".") and p.lower() not in DENY and not SENSITIVE.search(p)]
   for f in files:
    if query.lower() in f.lower() and not f.startswith(".") and not SENSITIVE.search(f):
     candidate=Path(d)/f
     if candidate.is_symlink() or candidate.suffix.lower() not in SOURCE_EXT:continue
     hits.append(str(candidate.relative_to(root)))
     if len(hits)>=30:return hits
  return hits
 def open_target(self,target):
  # Only user-authored exact command enters this path. Cloud tools never get this capability.
  key=target.lower().strip()
  apps={"finder":"Finder","safari":"Safari","calendar":"Calendar","notes":"Notes","calculator":"Calculator"}
  if key in self.cfg.websites:
   url=self.cfg.websites[key];p=urllib.parse.urlparse(url)
   if p.scheme not in {"http","https"}:raise ValueError("Invalid configured URL")
   run(["/usr/bin/open",url]);return "Opened "+key+"."
  if key in apps:run(["/usr/bin/open","-a",apps[key]]);return "Opened "+apps[key]+"."
  if key in self.cfg.projects:run(["/usr/bin/open",str(self.root(key))]);return "Opened project folder: "+key
  raise ValueError("Target not configured")
 def study_status(self):
  if self.cfg.study_api:
   p=urllib.parse.urlparse(self.cfg.study_api)
   if p.scheme=="http" and p.hostname in {"127.0.0.1","localhost"}:
    try:
     class NoRedirect(urllib.request.HTTPRedirectHandler):
      def redirect_request(self,*args,**kwargs):return None
     opener=urllib.request.build_opener(NoRedirect,urllib.request.ProxyHandler({}))
     with opener.open(self.cfg.study_api.rstrip("/")+"/api/status",timeout=4) as r:d=json.load(r)
     if not isinstance(d,dict) or not isinstance(d.get("tests"),list):raise ValueError("Unexpected study API response")
     return {"source":"live local study API","date":d.get("now"),"tests":d.get("tests",[])[:12],"backlog":d.get("backlog",[]),"packets":d.get("packets",[])[:7],"homework":d.get("homework_summary",d.get("homework",{})),"events":d.get("events",[])[:20]}
    except Exception:pass
  p=Path(self.cfg.study_db).expanduser()
  if not self.cfg.study_db or not p.is_file():raise ValueError("Study data source is not configured")
  p=p.resolve()
  import contextlib
  def query(db):
   from zoneinfo import ZoneInfo
   db.row_factory=sqlite3.Row;day=str(datetime.datetime.now(ZoneInfo("Asia/Kolkata")).date())
   tests=[dict(r) for r in db.execute("SELECT day,subject,topic FROM events WHERE kind='test' AND day>=? ORDER BY day LIMIT 12",(day,))]
   backlog=[r[0] for r in db.execute("SELECT p.day FROM packets p LEFT JOIN submissions s ON p.day=s.day WHERE p.day<? AND coalesce(s.state,'')!='done' ORDER BY p.day",(day,))]
   packets=[dict(r) for r in db.execute("SELECT p.day,coalesce(s.state,'not submitted') AS submission FROM packets p LEFT JOIN submissions s ON p.day=s.day ORDER BY p.day DESC LIMIT 7")]
   events=[dict(r) for r in db.execute("SELECT day,kind,subject,topic,start FROM events WHERE day>=? ORDER BY day,start LIMIT 20",(day,))]
   return {"source":"local study database","tests":tests,"backlog":backlog,"packets":packets,"events":events}
  try:
   with contextlib.closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True,timeout=3)) as db:return query(db)
  except sqlite3.Error as exc:
   # A live WAL must never be ignored. Only read a stable checkpointed file.
   wal=Path(str(p)+"-wal");before=p.stat()
   if wal.exists():raise RuntimeError("Study database active; use its local API for a consistent read") from exc
   with contextlib.closing(sqlite3.connect(p.as_uri()+"?mode=ro&immutable=1",uri=True,timeout=3)) as db:result=query(db)
   after=p.stat()
   if wal.exists() or (before.st_mtime_ns,before.st_size)!=(after.st_mtime_ns,after.st_size):raise RuntimeError("Study data changed; retry")
   result["source"]="checkpointed read-only study database";return result
 def machine_status(self):
  def safe(args):
   try:return run(args,4)
   except Exception:return "Unavailable"
  return {"battery":safe(["/usr/bin/pmset","-g","batt"]),"disk":safe(["/bin/df","-h",str(Path.home())])}
 def specs(self,cloud=False):
  data={"calculate":("Calculate a bounded arithmetic expression",{"expression":{"type":"string"}}),"current_time":("Read current date and time",{})}
  if not cloud:data.update({"todo_list":("Read local personal task list",{}),"project_list":("List configured project aliases",{}),"project_status":("Read project Git history and status",{"project":{"type":"string"}}),"read_project_file":("Read ordinary source text in project",{"project":{"type":"string"},"path":{"type":"string"}}),"find_project_file":("Find source filenames in project",{"project":{"type":"string"},"query":{"type":"string"}}),"study_status":("Read local study records",{}),"memory":("Read explicitly saved local facts",{})})
  return [{"type":"function","function":{"name":name,"description":desc,"parameters":{"type":"object","properties":props,"required":list(props),"additionalProperties":False}}} for name,(desc,props) in data.items()]
 def call(self,name,args,cloud=False):
  specs={s["function"]["name"]:s["function"]["parameters"]["required"] for s in self.specs(cloud)}
  if not isinstance(args,dict) or name not in specs or set(args)!=set(specs[name]):raise ValueError("Capability denied or invalid arguments")
  if name=="calculate":return calc(args["expression"])
  if name=="current_time":return datetime.datetime.now(datetime.timezone.utc).isoformat()
  if name=="todo_list":return self.store.list_todos()
  if name=="project_list":return list(self.cfg.projects)
  if name=="project_status":return self.project_status(args["project"])
  if name=="read_project_file":return self.read_file(args["project"],args["path"])
  if name=="find_project_file":return self.find_file(args["project"],args["query"])
  if name=="study_status":return self.study_status()
  if name=="memory":return self.store.facts()
  raise ValueError("Unknown capability")
