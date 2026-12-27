from .agents import calling, detail
from .domain import State, Schedule, seed, SLOTS
from uuid import uuid4

def build_graph(schedule, mode="rules"):
    from langgraph.graph import StateGraph, START, END
    graph=StateGraph(State)
    graph.add_node("calling_agent",calling)
    graph.add_node("detail_agent",lambda s: detail(s,mode))
    graph.add_node("decision_agent",schedule.decide)
    graph.add_node("human_handoff",lambda s: {"messages":s["messages"]+["A human will review this case."]})
    graph.add_edge(START,"calling_agent")
    graph.add_conditional_edges("calling_agent",lambda s:"detail_agent" if s["action"] in ("CONFIRM","RESCHEDULE") or s.get("reply") else "decision_agent",{"detail_agent":"detail_agent","decision_agent":"decision_agent"})
    graph.add_edge("detail_agent","decision_agent")
    graph.add_conditional_edges("decision_agent",lambda s:"human_handoff" if s["outcome"]=="HUMAN_HANDOFF" else "end",{"human_handoff":"human_handoff","end":END})
    graph.add_edge("human_handoff",END)
    return graph.compile()

def run_reference(schedule,state,mode="rules"):
    """Dependency-free reference path for testing node logic; not a substitute for LangGraph."""
    state=dict(state)
    state.update(calling(state))
    if state["action"] in ("CONFIRM","RESCHEDULE") or state.get("reply"):
        state.update(detail(state,mode))
    state.update(schedule.decide(state))
    if state["outcome"]=="HUMAN_HANDOFF":
        state["messages"].append("A human will review this case.")
    return state

CASES=[
    ("Wrong key","7","","","INVALID_KEY"),
    ("No answer","","","","NO_ANSWER"),
    ("Changed mind","1","Actually, I will not be home","","CANCELLED"),
    ("Ambiguous slot","3","Problem: fridge warm; Landmark: school; Time: sometime after lunch, maybe","","HUMAN_HANDOFF"),
    ("Full slot","3","Problem: AC not cooling; landmark: school; slot: 09:00","","HUMAN_HANDOFF"),
    ("Urgent safety","1","There is a burning smell from the appliance","","HUMAN_HANDOFF"),
    ("Unknown cost","1","Problem: fridge warm; Landmark: school; slot: 11:00","How much will the repair cost?","HUMAN_HANDOFF"),
    ("Opt-out","1","Do not call me again","","HUMAN_HANDOFF"),
]

def _invoke(graph, state, on_step):
    """Optionally forward completed LangGraph nodes on the caller's thread."""
    if on_step is None:
        return graph.invoke(state)
    result = state
    for kind, event in graph.stream(state, stream_mode=["updates", "values"]):
        if kind == "values":
            result = event
        else:
            for node in event:
                on_step(state["visit_id"], node)
    return result


def run_case(index, mode="rules", engine="graph", *, on_step=None):
    """Replay each test independently. All customers and details are fictional."""
    label,key,reply,question,expected=CASES[index]
    schedule=Schedule()
    visit_id="V02" # 11:00; 09:00 is occupied by all three technicians.
    initial=dict(run_id=str(uuid4()),visit_id=visit_id,key=key,reply=reply,question=question)
    result=(_invoke(build_graph(schedule,mode),initial,on_step) if engine=="graph" else run_reference(schedule,initial,mode))
    return result,expected,schedule

def run_batch(mode="rules",engine="graph", *, on_step=None):
    schedule=Schedule()
    run_id=str(uuid4())
    graph=build_graph(schedule,mode) if engine=="graph" else None
    results=[]
    # Include all eight edge scenarios on distinct customers, plus two clean confirmations.
    for i,(label,key,reply,question,expected) in enumerate(CASES):
        visit_id=f"V{i+1:02}"
        if i==4: reply="Problem: AC not cooling; landmark: school; slot: 11:00"
        # Choose a full slot with a different start slot; first cancellation freed 14:00 only.
        if i==6: reply="Problem: fridge warm; Landmark: school; slot: 14:00"
        state=dict(run_id=run_id,visit_id=visit_id,key=key,reply=reply,question=question)
        results.append(_invoke(graph,state,on_step) if graph else run_reference(schedule,state,mode))
    for i in (9,10):
        v=schedule.visits[f"V{i:02}"]
        state=dict(run_id=run_id,visit_id=v.id,key="1",reply=f"Problem: fridge warm; landmark: mock school; slot: {v.slot}",question="")
        results.append(_invoke(graph,state,on_step) if graph else run_reference(schedule,state,mode))
    return results,schedule
