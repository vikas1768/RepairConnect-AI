import argparse,json,os
from dotenv import load_dotenv
load_dotenv()
from .workflow import run_case,run_batch,CASES
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--case",type=int,choices=range(1,9))
    p.add_argument("--tests",action="store_true")
    p.add_argument("--reference",action="store_true",help="Run pure node logic, not LangGraph")
    p.add_argument("--replay-outbox",action="store_true")
    a=p.parse_args()
    if a.replay_outbox:
        from .storage import publish_pending
        print("Published:",publish_pending()); return
    mode=os.getenv("LLM_MODE","rules")
    engine="reference" if a.reference else "graph"
    if a.tests:
        for i,case in enumerate(CASES):
            r,e,s=run_case(i,mode,engine)
            print(f"{i+1}. {case[0]}: {r['outcome']} (expected {e})")
            assert r["outcome"]==e
        return
    if a.case:
        r,e,s=run_case(a.case-1,mode,engine); results=[r]
    else:
        results,s=run_batch(mode,engine)
    print(json.dumps({"run_id":results[0]["run_id"],"results":results,"schedule":s.snapshot()},ensure_ascii=False,indent=2))
    if os.getenv("STORAGE_MODE","memory")=="database":
        from .storage import save_run
        print("Mongo documents published:",save_run(results,s))
if __name__=="__main__":main()
