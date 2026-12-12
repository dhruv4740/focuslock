# FocusLock — improvement review

**Date:** 2026-12-11  
**Reviewer:** GPT‑6.2 Astra (high reasoning)  
**Scope:** Static source, tests, and docs. Suggested checks below were not run. File paths are relative to this project.

## What to keep

Keep the shared Android/Windows allowance and the tested local-day calculations (`windows-agent/src/logic.js:84–96`).

## What to improve

- **P1 — Make session recording survive a sync failure.** The Windows agent clears its current session, updates the day total, and writes the event separately. If a write fails, it logs the error but does not retry the cleared session (`windows-agent/src/agent.js:174–211`). Persist a pending session ID or small retry journal and make replay idempotent so time and event cannot diverge. With a mock backend, force a failure between steps, restart, and verify one event and one charge to the allowance.

- **P2 — Define the midnight rule.** The same path uses the date when the session closes (`windows-agent/src/agent.js:184`). Test a session spanning midnight and document the intended cutoff and make Android and Windows agree. Do not silently choose a new rule.
