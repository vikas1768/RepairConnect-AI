# One-page integration design (proposed, not implemented telephony)
```mermaid
flowchart LR
 B[Booking platform] -->|POST /confirmation-jobs| Q[Job queue]
 Q --> C[Telephony adapter / simulator]
 C -->|signed IVR webhook| G["LangGraph: calling, detail, decision"]
 G -->|FAQ retrieval| K[Versioned FAQ / price list]
 G -->|transaction| P[(PostgreSQL)]
 P -->|outbox retry| M[(MongoDB)]
 G -->|urgent / uncertain| H[Human review dashboard]
 P -->|signed schedule webhook| B
 G --> L[LangSmith traces]
```
**Proposed APIs**: POST /confirmation-jobs (booking IDs + service date + idempotency key); POST /telephony/events (provider call ID, key, transcript, timestamp); GET /schedule?date=…; POST /human-cases/{id}/resolve (authenticated supervisor); booking platform receives schedule.updated webhook with signed event ID. Do not send calls to opted-out customers. Verify webhook signature and deduplicate provider event IDs. These are design interfaces, not live endpoints.

**Storage:** PostgreSQL customers, visits, technicians, waiting_list, call_responses, final_schedule and audit_outbox. Unique active slot index protects each simulation run; in production scope uniqueness by tenant + actual service day + technician + slot across jobs. MongoDB call_logs holds transcript, extraction and decision JSON. Use tenant-scoped access, retention limits, redaction and encryption. Queue leases must expire; retries use stable event IDs and exponential backoff. Retain booking when no answer, ambiguity or model failure; avoid surprise cancellation. A DB outage fails closed; post-commit Mongo failure leaves an outbox row for replay. Alert human on safety and opt-out. Real telephony requires consent, authentication, webhook security and opt-out enforcement; only use mock data here.
