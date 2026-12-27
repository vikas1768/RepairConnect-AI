# Verification evidence for 2026-12-27

## Environment and tests

The existing Windows myenv interpreter ran Python 3.14.6. All 12 requirements satisfied their version ranges, including the psycopg binary extra. pip check found no broken requirements. LangGraph 1.3.6 and langchain-groq 1.2.1 were installed.

- `python -m pytest -q` passed 9 tests and 8 subtests.
- `python -m unittest discover -s tests -v` passed the same 9 tests with no skips.
- `python -m repairconnect.cli --tests` passed all eight graph cases with LLM_MODE=rules.
- Calling run_case for indices 0 through 7 in Groq mode passed all eight without model errors. Wrong key and no answer bypass extraction. New test runs had tracing disabled.

| Isolated scenario | Rules | Groq mode | Observed behavior |
|---|---|---|---|
| Press 7 | INVALID_KEY | INVALID_KEY | Slot retained |
| No answer | NO_ANSWER | NO_ANSWER | Slot retained |
| Confirm then unavailable | CANCELLED | CANCELLED | FIFO test placed W01 at 11:00 |
| After lunch maybe | HUMAN_HANDOFF | HUMAN_HANDOFF | No reassignment |
| Requested slot full | HUMAN_HANDOFF | HUMAN_HANDOFF | Original reservation retained |
| Burning smell | HUMAN_HANDOFF | HUMAN_HANDOFF | Urgent review |
| Unknown repair cost | HUMAN_HANDOFF | HUMAN_HANDOFF | Unknown FAQ flagged |
| Do not call | HUMAN_HANDOFF | HUMAN_HANDOFF | Opt-out recorded in rules test |

All five handoffs in each mode included the human review message. A separate live Groq invocation confirmed V01, returned a strict Details object for fridge warm, school and 09:00, and generated an INR 250 inspection fee answer with the mock visit-fee source.

## Data checks

- PostgreSQL 16 and MongoDB 7 reported healthy. The [README queries](../README.md) ran in PowerShell. With the pager off, PostgreSQL returned 70 active rows for 2026-12-28 across seven simulation runs. MongoDB counted 17 handoffs and returned five sample documents.
- All 34 existing outbox payloads matched MongoDB documents by run and visit. All were marked published. This check used existing records and did not exercise a fresh persistent batch.
- No duplicate active slots were found. In a rolled-back transaction, no_double_booking rejected a PENDING visit overlapping a BOOKED visit for the same run, date, technician and slot. A CANCELLED row at that slot was accepted.
- All ten distinct UTF-8 JSONL records parsed with user then assistant roles, nonempty prompts and nested JSON matching all six Details fields with strict types. Slots were supported or null and safety, availability and opt-out flags matched the prompts.

## Findings and submission readiness

- The [linked runs](TRACE_LINKS.md) returned CONFIRMED and the deliberate invalid-visit error respectively. Both sharing checks returned false. Verify reviewer permissions before submission.
- With a simulated Groq exception, case 3 cancelled despite model_error, while case 5 handed off. Cancellation precedes the error check. Review this ordering if every provider failure must trigger human review.
- Rules mode stores ambiguous time text as a compact string instead of the null used in the training examples. The scheduler still handed off correctly.
- The [repository](https://github.com/vikas1768/RepairConnect-AI) contains the demo outline. A recorded demo URL is still pending.
