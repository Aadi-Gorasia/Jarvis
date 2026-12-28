"""Explicit push-to-talk. Local cached Whisper only; never transmits microphone audio."""
import threading, time
import subprocess
import re
from pathlib import Path
class Voice:
    def __init__(self):
        self.model=None;self.proc=None;self.lock=threading.Lock();self.stop_flag=threading.Event()
    def stop(self):
        self.stop_flag.set()
        with self.lock:
            if self.proc and self.proc.poll() is None:self.proc.terminate()
    def speak(self,text):
        clean=re.sub(r'[*#`_]+','',text)[:1600]
        self.stop_flag.clear()
        with self.lock:
            if self.proc and self.proc.poll() is None:self.proc.terminate()
            self.proc=subprocess.Popen(["/usr/bin/say","-v","Daniel (English (UK))","-r","181","-f","-"],stdin=subprocess.PIPE)
            proc=self.proc
        try:proc.communicate(clean.encode())
        except Exception:pass
    def listen(self,seconds=7):
        import sounddevice as sd
        import numpy as np
        from faster_whisper import WhisperModel
        self.stop();self.stop_flag.clear()
        # Model is cached from prior installation. No download or cloud fallback.
        if self.model is None:
            self.model=WhisperModel("tiny.en",device="cpu",compute_type="int8",local_files_only=True)
        chunks=[]
        with sd.InputStream(samplerate=16000,channels=1,dtype="float32",blocksize=1600) as stream:
            until=time.monotonic()+seconds
            while time.monotonic()<until and not self.stop_flag.is_set():
                data,_=stream.read(1600);chunks.append(data[:,0].copy())
        if self.stop_flag.is_set() or not chunks:return ""
        audio=np.concatenate(chunks)
        if np.max(np.abs(audio))<0.002:return ""
        segs,_=self.model.transcribe(audio,language="en",beam_size=1,vad_filter=True)
        return " ".join(s.text.strip() for s in segs).strip()

    def wait_wake(self,event):
        import sounddevice as sd
        import numpy as np
        from openwakeword.model import Model
        path=Path.home()/".jarvis/models/hey_jarvis_v0.1.onnx"
        if not path.is_file():raise RuntimeError("Cached local wake model missing")
        m=Model(wakeword_models=[str(path)],inference_framework="onnx")
        with sd.InputStream(samplerate=16000,channels=1,dtype="int16",blocksize=1280) as stream:
            while not event.is_set():
                frames,_=stream.read(1280)
                scores=m.predict(np.asarray(frames[:,0],dtype=np.int16))
                if scores and max(scores.values())>=0.65:return True
        return False
