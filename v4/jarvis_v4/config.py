from __future__ import annotations
import json, os
from pathlib import Path
from dataclasses import dataclass, field
HOME=Path.home()
STATE=Path(os.environ.get("JARVIS_V4_STATE",str(HOME/"Library/Application Support/Jarvis V4")))
DEFAULT_CONFIG=STATE/"config.json"
CLOUD_MODELS={"openai/gpt-oss-120b","openai/gpt-oss-20b"}
LOCAL_DEFAULT="qwen2.5:3b"
@dataclass
class Config:
    state:Path=STATE
    mode:str="local"
    local_model:str=LOCAL_DEFAULT
    cloud_model:str="openai/gpt-oss-120b"
    personality:str="Dry, composed, direct, constructive; a practical technical assistant. Challenge weak assumptions. Never pretend to have feelings, a body or abilities you lack."
    humor:int=25
    max_steps:int=5
    max_cloud_calls_daily:int=12
    cloud_enabled:bool=False
    projects:dict[str,str]=field(default_factory=dict)
    websites:dict[str,str]=field(default_factory=dict)
    study_db:str=""
    study_api:str=""
    voice_python:str=""
    @classmethod
    def load(cls,path=None):
        path=Path(path or os.environ.get("JARVIS_V4_CONFIG",DEFAULT_CONFIG))
        obj=cls()
        # Opt-in project roots may be overridden by the private config. Only known
        # conventional folders are discovered; never scan arbitrary home files.
        base=HOME/"Projects/Code"
        for alias,folder in {"sox":"SuperTicTacToeWebsite","portfolio":"Portfolio","jee":"JEEStudyHub"}.items():
            if (base/folder).is_dir():obj.projects[alias]=str(base/folder)
        candidate=HOME/"Study/JEE Prep/StudyHub/hub.sqlite3"
        if candidate.is_file():obj.study_db=str(candidate)
        if "jee" in obj.projects:obj.study_api="http://127.0.0.1:8765"
        voice=base/"jarvis/venv/bin/python"
        if voice.is_file():obj.voice_python=str(voice)
        if path.exists():
            data=json.loads(path.read_text())
            for k in ("mode","local_model","cloud_model","personality","humor","max_steps","max_cloud_calls_daily","cloud_enabled","projects","websites","study_db","study_api","voice_python"):
                if k in data:setattr(obj,k,data[k])
        obj.mode=obj.mode if obj.mode in {"local","cloud"} else "local"
        if obj.cloud_model not in CLOUD_MODELS:obj.cloud_model="openai/gpt-oss-120b"
        if not isinstance(obj.local_model,str) or ":cloud" in obj.local_model.lower():obj.local_model=LOCAL_DEFAULT
        obj.humor=max(0,min(100,int(obj.humor)))
        obj.max_steps=max(1,min(8,int(obj.max_steps)))
        obj.max_cloud_calls_daily=max(1,min(50,int(obj.max_cloud_calls_daily)))
        return obj
    def cloud_token(self):
        # Secret stays outside repository. Never expose it in diagnostics or log payloads.
        val=os.environ.get("JARVIS_CLOUD_TOKEN")
        path=self.state/"cloud-token"
        if val:return val.strip()
        if path.is_file() and not path.is_symlink() and path.stat().st_mode&0o077==0:return path.read_text().strip()
        return ""
    def cloud_ready(self):return bool(self.cloud_enabled and self.cloud_token())
