# RepairConnect AI
Shramii AI/ML intern take-home: simulated appointment confirmation, multilingual detail extraction, grounded FAQ answers and technician scheduling.

## Status
Verified locally on 2026-12-27 with Python 3.14.6. All 9 automated tests passed. LangGraph matched all 8 scenarios in rules mode and all 8 with live Groq configured. A separate Groq confirmation returned structured details and a sourced mock inspection fee of INR 250. Both Docker databases were healthy, all 34 stored audit records matched, and PostgreSQL rejected a duplicate active booking. All 10 JSONL examples passed validation. See [test evidence and limitations](docs/TEST_RESULTS.md).

The simulator uses synthetic visits. Telephony and booking-platform integrations are design-only. No model training is required for the demo.

## Run locally in Windows VS Code (verified with Python 3.14.6)
Clone [RepairConnect-AI](https://github.com/vikas1768/RepairConnect-AI) or extract the ZIP. Open PowerShell in the project folder.
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
$previousMode = $env:LLM_MODE
$env:LLM_MODE = 'rules'
python -m unittest discover -s tests -v
python -m repairconnect.cli --tests
$env:LLM_MODE = $previousMode
python -m streamlit run dashboard.py --server.address 127.0.0.1
```
Rules mode runs the actual LangGraph with a deterministic extractor (supports explicit labels and some Hindi/English prose). Groq mode is intended for free-form multilingual extraction; configure GROQ_API_KEY, GROQ_MODEL (a currently available tool-capable model from your Groq dashboard), and LLM_MODE=groq. On provider failure, rules supply fallback details. The scheduler checks cancellation and unavailability before the model-error handoff, so a clear unavailability reply can still cancel a visit. No secrets in source. Set mode in .env or dashboard.

## Operations dashboard

Run `python -m streamlit run dashboard.py` from the project root with Streamlit 1.69 or later. A new session runs ten synthetic visits through LangGraph in rules mode, in memory with tracing disabled. Use **Run simulation** to choose a scenario, switch to Groq or save results. Explicit simulations use the configured tracing settings. The save checkbox initially follows STORAGE_MODE.

All five views share the current run. The small charts show cumulative counts by call. Workload includes every active slot on the service date, including reservations for uncalled customers in single-case runs. The schedule and review queue are read-only. System Logs shows the current run's decisions and JSON.

Connection checks use PostgreSQL SELECT 1, MongoDB ping and the authenticated Groq model list. Results are cached for up to 60 seconds between reruns. Use the refresh icon to recheck. Model availability does not guarantee a successful inference.

## Optional FastAPI demo

Run `python -m uvicorn repairconnect.api:app --host 127.0.0.1 --port 8001` and open http://127.0.0.1:8001/docs. POST /simulate with an empty JSON object runs all 10 mock visits; set case to 1–8 for an isolated test, persist to true to write both databases.

## Database demo (Docker Desktop)

For a new local database, set POSTGRES_PASSWORD in the ignored `.env` to a unique, randomly generated alphanumeric password before starting Compose. The example DATABASE_URL references this variable. If you already have a PostgreSQL volume, use its existing password and keep DATABASE_URL consistent. Keep the local services on loopback. MongoDB and the demo interfaces have no application authentication.

Keep API keys in `.env` only. Leave tracing off unless you intend to send the synthetic run to LangSmith. Only the blank template belongs in Git.

```powershell
docker compose up -d
docker compose ps
```
Edit .env: STORAGE_MODE=database (URLs in example use host ports 5433 and 27018 to avoid common collisions). Run:
```powershell
python -m repairconnect.cli
```
Copy the shown run UUID. PostgreSQL query from terminal:
```powershell
docker compose exec -T postgres psql -X -P pager=off -U repair -d repairconnect -c "SELECT run_id,technician_id,service_date,slot,visit_id,status FROM final_schedule WHERE status <> 'CANCELLED' AND service_date=CURRENT_DATE+1 ORDER BY run_id,technician_id,slot;"
docker compose exec -T postgres psql -X -P pager=off -U repair -d repairconnect -c "SELECT indexdef FROM pg_indexes WHERE indexname='no_double_booking';"
docker compose exec -T mongo mongosh repairconnect --quiet --eval "db.call_logs.find({outcome:'HUMAN_HANDOFF'}, {visit_id:1,extracted:1,reply:1,reason:1}).limit(5).toArray()"
```
For a single run insert `AND run_id = '<UUID>'` before `ORDER BY`, replacing the placeholder with the run UUID. If Mongo is down after PostgreSQL commit, restart it then run python -m repairconnect.cli --replay-outbox. The outbox makes retry safe. Database demo uses isolated local containers; no production connection.

### Why two databases?
Postgres models relationships, transactional schedule and a partial unique index against duplicated active slots in a run. MongoDB documents hold variable-length transcripts, extracted fields, model errors, RAG evidence and decision snapshots. A durable outbox bridges the systems, avoiding silent log loss from partial writes. Each simulation run has its own schedule; real shared bookings require the production uniqueness scope in docs/INTEGRATION.md.

## Choices and limitations
- Calls are represented as key plus text reply; no real phone calls or voice audio. Text simulation is expressly allowed.
- Three LangGraph nodes plus human handoff; scheduler is deterministic and cannot trust LLM output to choose technician IDs.
- Pending, urgent, or uncertain visits retain their slot, cancellation fills FIFO, rescheduling allocates first available technician and releases old slot; customer opt-out prevents subsequent contact in the simulated schedule.
- Mock FAQ retrieved lexically, with exact source appended to answer. Groq mode generates a grounded response from the passage; missing information routes to human. Lexical retrieval is deliberately narrow; a production retriever would evaluate semantic recall and price-document versions.
- No actual phone numbers, no real pricing, no external booking platform. Human queue is represented by flagged results, not a real ticket system.
- Local development credentials only, no production auth. A separate API/integration design is in docs/INTEGRATION.md.
- The dashboard and code simulate one day at a time; each invocation is isolated. No durable state between runs other than stored results.
- Run pytest/unittest to verify all eight cases; not all natural-language variations are covered. Rules mode may ask for manual review when uncertain.

## LangSmith and submission
[Both LangSmith traces](docs/TRACE_LINKS.md) were verified with project credentials. Neither was publicly shared at verification time. Before submission, review the synthetic inputs and outputs, arrange reviewer access, and add the recording link after following the [three-minute demo outline](docs/DEMO.md). To generate fresh traces, configure `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY` and `LANGSMITH_PROJECT` in the local .env and run `python -m scripts.traces`.

See the [workflow](docs/FLOW.md), [integration design](docs/INTEGRATION.md) and [training examples](data/training_examples.jsonl). ChatGPT generated the initial implementation and docs. The candidate should review and be ready to explain the code and results.
