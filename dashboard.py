"""Streamlit entry point. All views share one simulation snapshot per session."""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from langsmith import tracing_context

from repairconnect.workflow import CASES, run_batch, run_case
import dashboard_views as ui

load_dotenv()
state = st.session_state
pages = {
    "Overview": ("grid_view", ui.overview),
    "AI Agent Simulator": ("smart_toy", ui.simulator),
    "Technician Schedule": ("calendar_month", ui.schedule),
    "Human Handoff": ("support_agent", ui.handoffs),
    "System Logs": ("terminal", ui.logs),
}


def probe(service):
    try:
        if service == "PostgreSQL":
            import psycopg
            with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=3) as conn:
                conn.execute("SELECT 1").fetchone()
        elif service == "MongoDB":
            from pymongo import MongoClient
            with MongoClient(os.environ["MONGODB_URL"], timeoutMS=3000,
                             serverSelectionTimeoutMS=3000) as client:
                client.admin.command("ping")
        else:
            from groq import Groq
            with Groq(api_key=os.environ["GROQ_API_KEY"], timeout=4, max_retries=0) as client:
                model_id = os.environ["GROQ_MODEL"]
                model = next((m for m in client.models.list().data if m.id == model_id), None)
                if model is None:
                    return "Model unavailable"
                if getattr(model, "active", True) is False:
                    return "Inactive"
        return "Connected"
    except KeyError:
        return "Not configured"
    except Exception:
        return "Check failed"


@st.cache_data(ttl=60, show_spinner=False)
def health():
    services = ["PostgreSQL", "MongoDB", "Groq LLM"]
    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(zip(services, pool.map(probe, services))), datetime.now().strftime("%H:%M:%S")


def select_page(name):
    state.page = name


@st.dialog("Run simulation", icon=":material/play_circle:")
def configure():
    options = ["All 10 visits"] + [f"{i}. {case[0]}" for i, case in enumerate(CASES, 1)]
    choice = st.selectbox("Scenario", options, index=state.scenario)
    mode = st.selectbox("Extraction", ["rules", "groq"], index=int(state.mode == "groq"),
                        format_func=lambda m: {"rules": "Rules", "groq": "Groq LLM"}[m])
    persist = st.checkbox("Save to PostgreSQL and MongoDB", value=state.persist)
    st.caption("Synthetic visits only. Groq sends the example text to the configured model.")
    if st.button("Start simulation", type="primary", width="stretch"):
        index = options.index(choice)
        progress = st.empty()
        completed = {}

        def show_progress(visit_id, node):
            steps = completed.setdefault(visit_id, [])
            steps.append(node.replace("_", " ").title())
            progress.caption(f"{visit_id} · Completed  " + " → ".join(steps))

        try:
            with st.spinner("Running the agent workflow…"):
                if index:
                    result, _, plan = run_case(index - 1, mode, on_step=show_progress)
                    results = [result]
                else:
                    results, plan = run_batch(mode, on_step=show_progress)
        except Exception as exc:
            st.error(f"Simulation failed ({type(exc).__name__}). Previous run retained.")
            return
        state.update(result=(results, plan), mode=mode, scenario=index, persist=persist,
                     trace_enabled=os.getenv("LANGSMITH_TRACING", "").lower() == "true",
                     published=None,
                     storage="In memory", save_error=False)
        if persist:
            try:
                from repairconnect.storage import save_run
                published = save_run(results, plan)
                state.published = published
                state.storage = f"PostgreSQL saved · {published} MongoDB logs published"
            except Exception as exc:
                state.save_error = True
                state.storage = (f"Save incomplete ({type(exc).__name__}). Check PostgreSQL "
                                 "and the audit outbox before retrying.")
        st.rerun()


st.set_page_config(page_title="RepairConnect AI · Service operations",
                   page_icon=":material/graphic_eq:", layout="wide")
st.html(Path(__file__).with_name("dashboard.css"))
state.setdefault("page", "Overview")
with st.sidebar:
    st.html(ui.BRAND)
    with st.container(key="navigation", gap="xxsmall"):
        for i, (name, (symbol, _)) in enumerate(pages.items()):
            st.button(name, key=f"nav{i}", icon=f":material/{symbol}:",
                      type="primary" if name == state.page else "tertiary",
                      width="stretch", on_click=select_page, args=(name,))
    status_area = st.container(key="systems")

if "result" not in state:
    # Keep the initial preview local, including when tracing is configured.
    with tracing_context(enabled=False):
        state.update(result=run_batch("rules"), scenario=0, mode="rules", trace_enabled=False,
                     published=None,
                     persist=os.getenv("STORAGE_MODE") == "database",
                     storage="In memory", save_error=False)

results, plan = state.result
with st.container(horizontal=True, vertical_alignment="center", key="top"):
    with st.container():
        ui.heading(state.page, plan.day, state.mode, state.scenario)
    if st.button("Run simulation", icon=":material/play_arrow:", type="primary", key="launch"):
        configure()

if state.save_error:
    st.error(state.storage)
elif state.storage != "In memory":
    st.success(state.storage)
if any(r.get("model_error") for r in results):
    st.warning("Groq reported an error. Check System Logs for affected visits and fallback decisions.")

pages[state.page][1](results, plan)
st.caption(f"Synthetic visits  ·  {state.storage}  ·  Run {results[0]['run_id']}")
with status_area:
    with st.container(horizontal=True, vertical_alignment="center"):
        st.html('<div class="eyebrow">Connections</div>')
        if st.button("", icon=":material/refresh:", type="tertiary", key="refresh",
                     help="Recheck databases and Groq model access"):
            health.clear()
    with st.spinner("Checking connections…"):
        statuses, checked = health()
    ui.connections(statuses, checked)
