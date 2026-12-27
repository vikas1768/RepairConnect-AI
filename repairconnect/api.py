"""Optional local simulation API. Never connects to telephony or real bookings."""
import os
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from .workflow import run_case,run_batch
app=FastAPI(title="RepairConnect AI",description="Synthetic repair-visit simulator")
class SimulationRequest(BaseModel):
    case: int | None=Field(default=None,ge=1,le=8)
    persist: bool=False
@app.get("/health")
def health():
    return {"ok":True,"mode":"simulation"}
@app.post("/simulate")
def simulate(request:SimulationRequest):
    try:
        mode=os.getenv("LLM_MODE","rules")
        if request.case is None: results,schedule=run_batch(mode)
        else:
            r,_,schedule=run_case(request.case-1,mode); results=[r]
        published=None
        if request.persist:
            from .storage import save_run
            published=save_run(results,schedule)
        return {"run_id":results[0]["run_id"],"results":results,"schedule":schedule.snapshot(),"mongo_published":published}
    except Exception as e:
        raise HTTPException(status_code=503,detail=f"Simulation or storage unavailable: {type(e).__name__}") from e
