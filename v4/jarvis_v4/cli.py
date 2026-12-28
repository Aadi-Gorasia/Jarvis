from .brain import Assistant
from .config import Config
import argparse,json
def main():
 p=argparse.ArgumentParser();p.add_argument("--cloud",action="store_true");p.add_argument("--doctor",action="store_true");p.add_argument("question",nargs="*");args=p.parse_args()
 a=Assistant(Config.load())
 if args.doctor:print(json.dumps(a.status(),indent=2));return
 def ask(q):print(a.ask(q,"cloud" if args.cloud else "local",lambda activity:print("["+activity+"]")))
 if args.question:ask(" ".join(args.question))
 else:
  while True:
   try:q=input("You › ").strip()
   except (EOFError,KeyboardInterrupt):break
   if q in {"exit","quit"}:break
   if q:ask(q)
if __name__=="__main__":main()
