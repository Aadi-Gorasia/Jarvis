"""Speech dependencies may reside in a separate local Python environment."""
import sys,json,threading,signal
from voice import Voice
def main():
 voice=Voice();kind=sys.argv[1]
 if kind=="dictate":out=voice.listen()
 elif kind=="wake":out="wake" if voice.wait_wake(threading.Event()) else ""
 else:raise ValueError("Unknown voice operation")
 print(json.dumps({"result":out}),flush=True)
if __name__=="__main__":
 try:main()
 except Exception as exc:print(json.dumps({"error":str(exc)[:180]}),flush=True)
