"""Generate real traces with your own LangSmith project. No fabricated links."""
import os
from dotenv import load_dotenv
load_dotenv()
from langsmith import traceable
from repairconnect.workflow import run_case, build_graph
from repairconnect.domain import Schedule
if os.getenv("LANGSMITH_TRACING","").lower()!="true" or not os.getenv("LANGSMITH_API_KEY"):
    raise SystemExit("Configure LANGSMITH_API_KEY and LANGSMITH_TRACING=true in .env first")

@traceable(name="RepairConnect success",run_type="chain")
def success():
    s=Schedule()
    return build_graph(s,os.getenv("LLM_MODE","rules")).invoke({"run_id":"trace-demo-success","visit_id":"V01","key":"1","reply":"problem: fridge; landmark: school; slot: 09:00","question":"What is the inspection fee?"})

@traceable(name="RepairConnect deliberate invalid visit failure",run_type="chain")
def failed():
    s=Schedule()
    return build_graph(s).invoke({"run_id":"trace-demo-failure","visit_id":"DOES-NOT-EXIST","key":"2","reply":"","question":""})

print("Successful trace:",success()["outcome"])
try: failed()
except KeyError as exc: print("Expected failure:",exc)
print("Open LangSmith project; verify both traces and copy permitted share links into docs/TRACE_LINKS.md.")
