"""Typed capabilities; model text never becomes a shell command."""
from pathlib import Path
import re
from urllib.parse import urlsplit
SOURCE_EXT={".md",".txt",".py",".swift",".js",".jsx",".ts",".tsx",".css",".html",".json",".cpp",".h"}
DENY={"node_modules","venv","dist","build","private","secrets","credentials","state","data","__pycache__"}
SENSITIVE=re.compile(r"(?:secret|credential|password|token|keyfile|private|auth)",re.I)
SECRET_LINE=re.compile(r"(?im)^.*(?:api[_ -]?key|password|secret[_ -]?key|access[_ -]?token|private[_ -]?key)\s*[:=].*$")
def source_path(root,name):
 root=Path(root).expanduser().resolve()
 if not root.is_dir():raise ValueError("Project directory unavailable")
 if not isinstance(name,str) or not 1<=len(name)<=300:raise ValueError("Invalid path")
 relative=Path(name)
 if relative.is_absolute() or ".." in relative.parts:raise ValueError("Path escapes workspace")
 if any(p.startswith(".") or p.lower() in DENY or SENSITIVE.search(p) for p in relative.parts):raise ValueError("Private/generated path not allowed")
 candidate=root/relative
 if any(parent.is_symlink() for parent in [candidate,*candidate.parents] if parent.is_relative_to(root) and parent!=root):raise ValueError("Symlink paths are not allowed")
 path=candidate.resolve()
 if not path.is_relative_to(root) or not path.is_file() or path.suffix.lower() not in SOURCE_EXT or path.stat().st_size>400_000:raise ValueError("Not an allowed source file")
 return path
def redact(text):
 return SECRET_LINE.sub("[credential-like line omitted]",text)
def safe_model(model,cloud=False):
 if not isinstance(model,str) or len(model)>100:raise ValueError("Invalid model")
 if cloud:
  from .config import CLOUD_MODELS
  if model not in CLOUD_MODELS:raise ValueError("Cloud model is outside the configured allowlist")
 elif ":cloud" in model.lower() or model.lower().endswith("-cloud"):
  raise ValueError("Local engine cannot route to hosted models")
 return model

def remote_host(value):
    """Accept only an explicitly configured HTTPS origin, not arbitrary URLs."""
    if not isinstance(value,str) or len(value)>300:raise ValueError("Invalid remote host")
    p=urlsplit(value)
    if p.scheme!="https" or not p.hostname or p.username or p.password or p.query or p.fragment or p.path not in ("","/"):raise ValueError("Remote host must be an HTTPS origin")
    if any(c.isspace() for c in value) or p.hostname in {"localhost","127.0.0.1"}:raise ValueError("Invalid remote host")
    return value.rstrip("/")
