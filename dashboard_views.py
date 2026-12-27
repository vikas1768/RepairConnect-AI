"""Presentation helpers for RepairConnect simulation states."""
from base64 import b64encode
from collections import Counter
from datetime import date
from html import escape

import pandas as pd
import streamlit as st

from repairconnect.workflow import CASES

CYAN, TEAL, CORAL, GOLD, VIOLET, BLUE = (
    "#39d8f2", "#32dfb4", "#fc808e", "#ffb760", "#ab93ff", "#689eff"
)
COLORS = {"CONFIRMED": TEAL, "CANCELLED": CORAL, "HUMAN_HANDOFF": GOLD,
          "NO_ANSWER": VIOLET, "INVALID_KEY": BLUE, "RESCHEDULED": CYAN,
          "WAITLIST_ASSIGNED": VIOLET, "PENDING": BLUE, "HUMAN_REVIEW": GOLD,
          "BOOKED": CYAN}
PATHS = {
    "person": "M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0M4 21v-2q0-5 8-5t8 5v2",
    "book": "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
    "trace": "M4 4h5v5H4zM15 15h5v5h-5zM6.5 9v6q0 2.5 3 2.5H15M15 4h5v5h-5zM9 6.5h6",
    "wave": "M2 10v4m4-8v12m4-15v18m4-14v10m4-12v14m4-9v4",
    "phone": "M7 3H4a2 2 0 0 0-2 2c1 9 8 16 17 17a2 2 0 0 0 2-2v-4l-5-2-2 2a15 15 0 0 1-6-6l2-2z M14 3q6 1 7 7m-7-3q2 0 3 3",
    "check": "M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9M8 12l3 3 5-6",
    "cancel": "M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9M9 9l6 6m0-6-6 6",
    "headset": "M3 14v-3a9 9 0 0 1 18 0v7q0 3-4 3h-5M3 12h4v6H4q-1 0-1-2zM21 12h-4v6h4",
    "users": "M14 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M2 21v-2q0-4 8-4t8 4v2M20 6v6m-3-3h6",
    "file": "M5 3h10l4 4v14H5zM9 9h3m-3 4h6m-6 4h5",
    "branch": "M5 3v12q0 4 4 4h9m-3-3 3 3-3 3M5 15q0-8 8-8h5m-3-3 3 3-3 3",
    "calendar": "M4 5h16v16H4zM8 3v4m8-4v4M4 10h16",
    "activity": "M2 12h5l3-9 4 18 3-9h5",
    "db": "M4 6a8 3 0 1 0 16 0 8 3 0 1 0-16 0v12a8 3 0 0 0 16 0V6M4 12a8 3 0 0 0 16 0",
    "leaf": "M12 22V9m0 10C0 13 12 2 12 2s12 11 0 17",
}


def graphic(svg, css_class):
    encoded = b64encode(svg.encode()).decode("ascii")
    return f'<img class="{css_class}" alt="" src="data:image/svg+xml;base64,{encoded}">'


def icon(name, color="#9bafc9"):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
           f'fill="none" stroke="{color}" stroke-width="1.8" stroke-linejoin="round" '
           f'stroke-linecap="round"><path d="{PATHS[name]}"/></svg>')
    return graphic(svg, "glyph")


BRAND = f"""<div class="brand"><i>{icon('wave', '#07182a')}</i>RepairConnect<b>AI</b></div>
<div class="eyebrow menu">Workspace</div>"""


def heading(page, day, mode, scenario):
    title = "Operations overview" if page == "Overview" else page
    scope = CASES[scenario-1][0] if scenario else "All visits"
    st.html(f"""<div class="heading"><h1>{title}</h1><div>{icon('calendar')}
    {date.fromisoformat(day):%d %b %Y} <span>·</span> {scope} <span>·</span>
    {'Groq LLM' if mode == 'groq' else 'Rules mode'}</div></div>""")


def connections(statuses, checked):
    rows = ""
    for (name, value), symbol in zip(statuses.items(), ["db", "leaf", "wave"]):
        color = TEAL if value == "Connected" else GOLD
        rows += f'<div>{icon(symbol)}{name}<span style="color:{color}">● &nbsp;{value}</span></div>'
    st.html(f'<div class="services">{rows}<small>Checked {checked} · Groq model access</small></div>')


def label(value):
    return value.replace("_", " ").capitalize()


def badge(status):
    return f'<span class="tag" style="--tone:{COLORS.get(status, CYAN)}">{escape(label(status))}</span>'


def metrics(results):
    items = [("Calls processed", "phone", CYAN, None),
             ("Confirmed visits", "check", TEAL, "CONFIRMED"),
             ("Cancellations", "cancel", CORAL, "CANCELLED"),
             ("Human handoffs", "headset", GOLD, "HUMAN_HANDOFF"),
             ("Waitlist assigned", "users", VIOLET, "WAITLIST_ASSIGNED")]
    cards = ""
    for name, symbol, tone, key in items:
        # The small plots show cumulative counts after each actual graph decision.
        values = [0]
        for r in results:
            if key == "WAITLIST_ASSIGNED":
                values.append(sum(v["status"] == key for v in r["schedule"]))
            else:
                values.append(values[-1] + int(key is None or r["outcome"] == key))
        points = " ".join(f"{i*80/len(results):.1f},{26-23*v/max(1,max(values)):.1f}"
                          for i, v in enumerate(values))
        spark = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 30" aria-hidden="true">
        <polygon points="0,30 {points} 80,30" fill="{tone}" opacity=".09"/>
        <polyline points="{points}" stroke="{tone}" fill="none" stroke-width="2"
        stroke-linejoin="round"/></svg>"""
        cards += f"""<div class="kpi" style="--tone:{tone}">
        <div><i>{icon(symbol, tone)}</i>{name}</div><strong>{values[-1]}</strong>
        {graphic(spark, "spark")}</div>"""
    st.html(f'<div class="metrics" title="Cumulative counts by call">{cards}</div>')


def pipeline(results):
    steps = [("phone", "Calling Agent", CYAN, len(results), "calls processed"),
             ("file", "Detail Agent", VIOLET, sum("extracted" in r for r in results), "details extracted"),
             ("branch", "Decision Agent", TEAL, len(results), "decisions made")]
    nodes = [f'<div class="node" style="--tone:{color}"><i>{icon(symbol, color)}</i>'
             f'<div>{name}<small>{count} {description}</small></div></div>'
             for symbol, name, color, count, description in steps]
    st.html(f"""<section class="pipeline"><div class="sectiontitle">Agent execution pipeline
    <small>LangGraph</small></div><div class="flow">{'<div class="connector"></div>'.join(nodes)}</div></section>""")


def outcomes(results):
    counts = Counter(r["outcome"] for r in results)
    keys = sorted(counts, key=counts.get, reverse=True)
    data = pd.DataFrame({"Outcome": [label(k) for k in keys], "Calls": [counts[k] for k in keys]})
    with st.container(key="outcomes", border=True):
        st.html('<div class="sectiontitle">Call outcomes</div>')
        chart, legend = st.columns([1, 1.15], vertical_alignment="center", gap="small")
        with chart:
            st.echarts_chart({
                "dataset": {"source": data}, "color": [COLORS[k] for k in keys],
                "tooltip": {"trigger": "item", "formatter": "{b} · {d}%"},
                "title": {"text": str(len(results)), "subtext": "Total calls", "left": "center",
                          "top": "center", "itemGap": 4, "textStyle": {"color": "#f1f6ff", "fontSize": 27},
                          "subtextStyle": {"color": "#a4b5ce", "fontSize": 12}},
                "series": [{"type": "pie", "radius": ["68%", "91%"], "padAngle": 2,
                            "itemStyle": {"borderRadius": 4}, "label": {"show": False},
                            "encode": {"itemName": "Outcome", "value": "Calls"}}]
            }, theme=None, height=194, alt=", ".join(f"{counts[k]} {label(k)}" for k in keys))
        with legend:
            rows = "".join(f'<div><b style="background:{COLORS[k]}"></b>{label(k)}'
                           f'<strong>{counts[k]}</strong><span>{counts[k]/len(results):.0%}</span></div>'
                           for k in keys)
            st.html(f'<div class="legend">{rows}</div>')


def workload(snapshot):
    techs = sorted({v["technician"] for v in snapshot})
    counts = Counter(v["technician"] for v in snapshot if v["status"] != "CANCELLED")
    data = pd.DataFrame({"Technician": [f"Tech {t}" for t in techs], "Visits": [counts[t] for t in techs]})
    with st.container(key="workload", border=True):
        st.html('<div class="sectiontitle">Technician workload<small>Active slots</small></div>')
        st.echarts_chart({
            "dataset": {"source": data}, "tooltip": {"trigger": "axis"},
            "grid": {"left": 28, "right": 10, "top": 22, "bottom": 30},
            "xAxis": {"type": "category", "axisTick": {"show": False},
                      "axisLine": {"show": False}, "axisLabel": {"color": "#aebfd6", "margin": 12}},
            "yAxis": {"type": "value", "minInterval": 1, "axisLabel": {"color": "#9aacbf"},
                      "splitLine": {"lineStyle": {"type": "dashed", "color": "#28364d"}}},
            "series": [{"type": "bar", "barWidth": "44%", "barMaxWidth": 76,
                        "encode": {"x": "Technician", "y": "Visits"},
                        "label": {"show": True, "position": "top", "color": "#daeafa"},
                        "itemStyle": {"borderRadius": [6, 6, 0, 0], "color": {
                            "type": "linear", "x": 0, "x2": 0, "y": 0, "y2": 1,
                            "colorStops": [{"offset": 0, "color": CYAN}, {"offset": 1, "color": "#1279be"}]}}}]
        }, theme=None, height=194, alt=", ".join(f"{t} has {counts[t]} active slots" for t in techs))


def overview(results, plan):
    metrics(results)
    left, right = st.columns(2)
    with left:
        outcomes(results)
    with right:
        workload(plan.snapshot())
    pipeline(results)
    decisions(results, plan)


def rows(title, headers, records, kind=""):
    def row(values, extra=""):
        cells = "".join(f"<div>{cell}</div>" for cell in values)
        return f'<div class="entry {kind} {extra}">{cells}</div>'
    st.html(f'<div class="entries"><div class="sectiontitle">{title}</div>'
            + row(headers, "head") + "".join(row(cells) for cells in records) + "</div>")


def decisions(results, plan):
    records = []
    for r in results:
        visit = plan.visits[r["visit_id"]]
        records.append([f"<b>{visit.id}</b>", f"Tech {visit.technician}", visit.slot,
                        badge(r["outcome"]), escape(r["reason"])])
    rows("Call decisions", ["Visit", "Technician", "Slot", "Outcome", "Decision reason"], records)


def detail(r):
    if r.get("model_error"):
        st.warning(f"Model error ({r['model_error']}). Review the fallback result.")
    st.html(badge(r["outcome"]))
    st.text(r["reason"])
    with st.expander("Structured output", icon=":material/data_object:"):
        st.json({k: v for k, v in r.items() if k != "schedule"})
    with st.expander("Schedule after decision", icon=":material/calendar_month:"):
        st.json(r["schedule"], expanded=1)


def architecture(r, mode, trace_enabled, published, save_error):
    """Show the route recorded for one call, separate from service health."""
    extracted = "extracted" in r
    handoff = r["outcome"] == "HUMAN_HANDOFF"
    asked = bool(r.get("question") and extracted)
    groq = extracted and mode == "groq"
    failed = bool(r.get("model_error"))
    saved = published is not None
    lookup = ("No match" if r.get("rag_unknown") else "FAQ matched") if asked else "No query"
    model = ("Model error" if failed else "Used") if groq else "Not used"
    storage = "Unverified" if save_error else "In memory"
    source = f"Key {r['key']}" if r["key"] else "No answer"

    def agent(step, name, symbol, tone, role, ran=True):
        color = tone if ran else "#93a7c2"
        marker = icon("check", color) if ran else "–"
        return f"""<div class="agent {'ran' if ran else 'skipped'}" style="--accent:{color}">
          <div class="agent-top"><i>{icon(symbol, color)}</i><span>{step}</span></div>
          <b>{name}</b><div class="role">{role}</div>
          <div class="step-state">{marker} {'Completed' if ran else 'Skipped'}</div></div>"""

    def destination(name, symbol, tone, chosen):
        color = tone if chosen else "#92a5c0"
        return f"""<div class="destination {'chosen' if chosen else ''}" style="--accent:{color}">
          {icon(symbol, color)}<div>{name}<small>{'Selected' if chosen else 'Other route'}</small></div></div>"""

    def service(name, symbol, connection, caption, color):
        return f"""<div class="service {connection}" style="--accent:{color}">
          <div>{icon(symbol, color)}{name}</div><small>{caption}</small></div>"""

    return f"""<section class="architecture" aria-label="Agent architecture for {escape(r['visit_id'])}">
      <div class="arch-header"><strong>Agent Architecture</strong>
        <span>{icon("activity", CYAN)} LangGraph · {escape(r['visit_id'])}</span></div>
      <div class="diagram {'bypass' if not extracted else ''}">
        <div class="origin"><i>{icon('person', CYAN)}</i><b>Customer Input</b>
          <small>{escape(source)}{' + reply' if r.get('reply') else ''}</small></div>
        {agent("01", "Calling Agent", "phone", CYAN, "Reads the key and identifies intent.")}
        {agent("02", "Detail Agent", "file", VIOLET, "Extracts visit details and checks FAQs.", extracted)}
        {agent("03", "Decision Agent", "branch", TEAL, "Checks slots and routes the visit.")}
        <div class="fork {'review-route' if handoff else 'schedule-route'}">
          {destination("Final Schedule", "calendar", TEAL, not handoff)}
          {destination("Human Handoff", "headset", GOLD, handoff)}
        </div>
        {service("LangSmith", "trace", "tracing", "Tracing configured" if trace_enabled else "Tracing off", BLUE)}
        {service("Groq", "wave", "inference", model, CORAL if failed else VIOLET)}
        {service("RAG", "book", "retrieval", lookup, GOLD if r.get("rag_unknown") else VIOLET)}
        {service("PostgreSQL", "db", "postgres", "Schedule saved" if saved else storage, BLUE)}
        {service("MongoDB", "leaf", "mongo", f"{published} logs published" if saved else storage, TEAL)}
      </div>
      <div class="arch-footer"><span>Call outcome</span>{badge(r["outcome"])}
        <small>Dashed lines show integration paths</small></div>
    </section>"""


def simulator(results, plan):
    # Start with a question when available so the retrieval route is visible.
    focus = next((i for i, row in enumerate(results) if row.get("question")), 0)
    visit = st.selectbox("Inspect call", [r["visit_id"] for r in results], index=focus,
                         key=f"call_{results[0]['run_id']}",
                         format_func=lambda v: f"{v} · {plan.visits[v].customer}",
                         label_visibility="collapsed", icon=":material/phone_in_talk:")
    r = next(item for item in results if item["visit_id"] == visit)
    state = st.session_state
    st.html(architecture(r, state.mode, state.get("trace_enabled", False),
                         state.get("published"), state.save_error))
    left, right = st.columns([1.2, 1])
    with left, st.container(border=True):
        st.subheader("Conversation")
        with st.chat_message("assistant", avatar=":material/headset_mic:"):
            st.text(r["messages"][0])
        with st.chat_message("user"):
            st.text(f"Pressed {r['key']}" if r["key"] else "No answer")
        with st.chat_message("assistant", avatar=":material/headset_mic:"):
            st.text(r["messages"][1])
        for text in [r.get("reply"), r.get("question")]:
            if text:
                with st.chat_message("user"):
                    st.text(text)
        for text in [r.get("rag_answer"), *r["messages"][2:]]:
            if text:
                with st.chat_message("assistant", avatar=":material/headset_mic:"):
                    st.text(text)
    with right, st.container(border=True):
        st.subheader("Decision")
        detail(r)


def schedule(results, plan):
    snapshot = plan.snapshot()
    with st.container(horizontal=True):
        tech = st.selectbox("Technician", ["All", *sorted({v["technician"] for v in snapshot})],
                            key=f"tech_{results[0]['run_id']}")
        status = st.selectbox("Appointment status", ["All", *sorted({v["status"] for v in snapshot})],
                              key=f"status_{results[0]['run_id']}", format_func=label)
    visits = [v for v in snapshot if tech in ("All", v["technician"]) and status in ("All", v["status"])]
    if not visits:
        st.info("No appointments match these filters.")
        return
    records = [[f"<b>{v['slot']}</b>", f"Tech {v['technician']}", v["id"],
                escape(v["customer"]), badge(v["status"])] for v in visits]
    rows(f"Appointments · {len(records)}", ["Time", "Technician", "Visit", "Customer", "Status"],
         records, "schedule")
    st.caption(f"{len(plan.waiting)} customers remain on the waiting list.")
    with st.expander("Filtered schedule JSON"):
        st.json(visits, expanded=1)


def category(r):
    x = r.get("extracted", {})
    if x.get("do_not_call"):
        return "Opt-out"
    if x.get("urgent"):
        return "Urgent"
    if r.get("rag_unknown"):
        return "Unanswered FAQ"
    if "slot is full" in r["reason"]:
        return "Full slot"
    if r.get("model_error"):
        return "Model error"
    return "Ambiguous or incomplete"


def handoffs(results, plan):
    priority = {"Urgent": CORAL, "Opt-out": VIOLET, "Ambiguous or incomplete": GOLD,
                "Full slot": BLUE, "Unanswered FAQ": CYAN, "Model error": CORAL}
    queue = [r for r in results if r["outcome"] == "HUMAN_HANDOFF"]
    if not queue:
        st.info("No calls require human review in this run.")
        return
    groups = [k for k in priority if any(category(r) == k for r in queue)]
    group = st.selectbox("Review queue", ["All", *groups], key=f"queue_{results[0]['run_id']}")
    for r in sorted(queue, key=lambda r: groups.index(category(r))):
        kind = category(r)
        if group not in ("All", kind):
            continue
        v = plan.visits[r["visit_id"]]
        st.html(f"""<div class="review" style="--tone:{priority[kind]}">
        <span class="tag">{kind}</span><div><b>{v.id} · {escape(v.customer)} · {v.slot}</b>
        <small>{escape(r['reason'])}</small></div></div>""")
        with st.expander(f"Review {v.id}"):
            st.text(r.get("reply") or "No reply")
            if r.get("question"):
                st.text(r["question"])
                st.text(r["rag_answer"])
            detail(r)


def logs(results, plan):
    st.caption("Decision log for this simulation, in call order")
    selected = st.selectbox("Outcome", ["All", *sorted({r["outcome"] for r in results})],
                            key=f"outcome_{results[0]['run_id']}", format_func=label)
    for r in results:
        if selected in ("All", r["outcome"]):
            error = " · Model error" if r.get("model_error") else ""
            with st.expander(f"{r['visit_id']} · {label(r['action'])} → {label(r['outcome'])}{error}"):
                detail(r)
