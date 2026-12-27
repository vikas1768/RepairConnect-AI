code docs/FLOW.md
# Agent flow
```mermaid
flowchart TD
 S[Start: mock visit and key] --> C[Calling agent: interpret key response]
 C --> D{Confirm/reschedule or supplied reply?}
 D -->|Yes| E[Detail agent: structured bilingual extraction and FAQ]
 D -->|No| F[Decision agent]
 E --> F
 F --> H{Human review required?}
 H -->|Yes| I[Human handoff]
 H -->|No| J[Preserve/confirm/cancel/reschedule]
 I --> K[Final schedule and decision logs]
 J --> K
 K -->|Persistence enabled| P[PostgreSQL transaction + outbox]
 P --> M[MongoDB audit log]
```
