# Coding agent instructions

## Mission
Finish the Marico General Trade telecalling MVP with minimum risk and time. Read README.md, ARCHITECTURE.md, PROJECT_STATUS.md, TEST_REPORT.md, DEMO_GUIDE.md and PRODUCTION_ROADMAP.md. Inspect actual files; documentation is historical and may be stale. Ask for original PRD if absent and audit against it before claiming completeness.

## Hard constraints
- Windows PowerShell, Python .venv, project root marico-voice-agent. Use existing stack; avoid unnecessary rewrites or new dependencies.
- Do not execute voice agent, Sarvam STT/TTS/LLM, or any paid API without explicit user approval. Last reported balance 33 credits. Offline first, batch live tests at end, reserve demo credits.
- Never print, read into model context unnecessarily, commit, or modify actual .env credentials. Use .env.example for configuration documentation.
- Preserve data/ and outputs/ records. No real retailer calls. No destructive commands or broad deletion. Do not fabricate metrics, records or test results.
- Keep changes narrowly scoped. Explain plan, affected files, trade-offs and actual test outcomes. Ask before risky changes. Do not mark unrun tests passed.
- Temporary tests: retain until offline verification finishes, then archive outside active project with user approval, before final paid tests. Preserve test report and reproducibility. Do not delete functional modules such as language_check.py merely because they look like utilities.

## First task
Inspect repository and original PRD if supplied. Produce prioritized requirement-to-evidence checklist, identify actual gaps, and propose smallest changes. Implement requested dashboard timestamp and callback-history improvements offline, if not already done. Do not launch voice agent. Use test scripts only after confirming isolation; run compile checks and dashboard smoke tests. Update PROJECT_STATUS.md with verified outcomes. Then work through P0 tasks with user approval for paid testing.

## Data contracts
Excel: data/Marico_Synthetic_Data.xlsx. Output directories: outputs/orders, callbacks, complaints, calls. Call records contain retailer_id, started_at, ended_at, order and event data. Orders have created_at, items and total_amount. Callback records have callback_datetime, timezone, status and execution_status. Preserve backward compatibility with legacy records. Confirm exact schemas in source.

## Completion reporting
For each task report files changed, tests executed, pass/fail evidence, limitations, remaining work and whether paid APIs were invoked. Separate implemented, offline-tested, live-tested and proposed capabilities. Do not claim PRD compliance until original source has been checked.
