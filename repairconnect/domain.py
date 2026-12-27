from dataclasses import dataclass, asdict
from datetime import date, timedelta
from typing import TypedDict
from uuid import uuid4

SLOTS = ("09:00", "11:00", "14:00", "16:00")
PROMPT = "Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule."

@dataclass
class Visit:
    id: str
    customer: str
    technician: str
    slot: str
    status: str = "BOOKED"
    dnc: bool = False

class State(TypedDict, total=False):
    run_id: str
    visit_id: str
    key: str
    reply: str
    question: str
    messages: list[str]
    action: str
    extracted: dict
    rag_answer: str
    outcome: str
    reason: str
    schedule: list[dict]
    model_error: str
    rag_unknown: bool

def seed():
    visits = [Visit(f"V{i+1:02}", f"Customer {i+1}", f"T{i//4+1}", SLOTS[i%4]) for i in range(10)]
    waiting = [f"W{i+1:02}" for i in range(4)]
    return visits, waiting

class Schedule:
    """Deterministic scheduler. Pending slots stay reserved; waiting list FIFO."""
    def __init__(self, visits=None, waiting=None):
        base, queue = seed()
        self.visits = {v.id: v for v in (base if visits is None else visits)}
        self.waiting = list(queue if waiting is None else waiting)
        self.day = str(date.today()+timedelta(days=1))

    def available(self, slot):
        occupied = {(v.technician,v.slot) for v in self.visits.values() if v.status != "CANCELLED"}
        return next((t for t in ("T1","T2","T3") if (t,slot) not in occupied), None)

    def cancel(self, v):
        v.status = "CANCELLED"
        if self.waiting:
            w = self.waiting.pop(0)
            self.visits[w] = Visit(w, f"Waitlist {w}", v.technician, v.slot, "WAITLIST_ASSIGNED")

    def decide(self, state):
        v = self.visits[state["visit_id"]]
        a = state["action"]
        x = state.get("extracted",{})
        def result(outcome,reason):
            return dict(outcome=outcome,reason=reason,schedule=self.snapshot())
        if v.status == "CANCELLED":
            return result("ALREADY_CANCELLED","Visit already cancelled; no second allocation.")
        if v.dnc:
            return result("HUMAN_HANDOFF","Customer opted out; do not contact again.")
        if x.get("do_not_call"):
            v.dnc=True
            v.status="HUMAN_REVIEW"
            return result("HUMAN_HANDOFF","Opt-out recorded; existing visit retained for human review.")
        if x.get("urgent"):
            v.status="HUMAN_REVIEW"
            return result("HUMAN_HANDOFF","Potential safety hazard; urgent human review. Stop using the appliance if safe; seek appropriate emergency help if immediate danger.")
        if a=="NO_ANSWER":
            v.status="PENDING"
            return result("NO_ANSWER","No answer; retain original slot pending follow-up.")
        if a=="INVALID":
            v.status="PENDING"
            return result("INVALID_KEY","Invalid response; retain slot and request valid choice.")
        if a=="CANCEL" or x.get("not_home"):
            self.cancel(v)
            return result("CANCELLED","Customer unavailable/cancelled; freed slot assigned FIFO when waiting list exists.")
        if state.get("rag_unknown") or state.get("model_error") or not x.get("problem") or not x.get("landmark") or not x.get("preferred_slot"):
            v.status="HUMAN_REVIEW"
            return result("HUMAN_HANDOFF","Missing or unclear information or unanswered FAQ; preserve reservation for review.")
        slot=x["preferred_slot"]
        if slot not in SLOTS:
            v.status="HUMAN_REVIEW"
            return result("HUMAN_HANDOFF","Requested time is ambiguous; a human must confirm.")
        if slot!=v.slot:
            tech=self.available(slot)
            if tech is None:
                v.status="HUMAN_REVIEW"
                return result("HUMAN_HANDOFF","Requested slot is full; original reservation retained.")
            oldtech,oldslot=v.technician,v.slot
            v.technician,v.slot,v.status=tech,slot,"RESCHEDULED"
            if self.waiting:
                w=self.waiting.pop(0)
                self.visits[w]=Visit(w,f"Waitlist {w}",oldtech,oldslot,"WAITLIST_ASSIGNED")
            return result("RESCHEDULED","Available requested slot booked; freed slot assigned FIFO.")
        v.status="CONFIRMED"
        return result("CONFIRMED","Details complete; original technician slot confirmed.")

    def snapshot(self):
        return [asdict(v) for v in sorted(self.visits.values(),key=lambda v:(v.technician,v.slot,v.id))]
