# Production roadmap and jury preparation

This is a proposed architecture, not deployed infrastructure. Original PRD must be checked before treating these as exact submission requirements.

## Scale to 500,000 outlets/day
Illustrative assumption: one attempt per outlet, 10-hour calling window, 3-minute average occupied session including unsuccessful attempts. 500,000 / 36,000 = 13.89 attempts/sec; average concurrency = 13.89 × 180 = 2,500 sessions. At 2x peak, plan for 5,000 concurrent sessions before additional headroom. At 1.2 attempts/outlet, multiply by 1.2. Actual answered duration, ring time, retry rate, calling windows and provider limits must be measured. This is a capacity estimate, not a benchmark.

## Proposed architecture
Campaign scheduler → consent/DNC/time-window eligibility → durable job queue → rate-limited autoscaled LiveKit workers → SIP/telephony provider + STT/LLM/TTS → authenticated business APIs → transactional database/OMS/CRM → event stream and analytics. Partition by region/distributor; isolate session state; apply backpressure and provider quotas; use idempotency keys, bounded retries, dead-letter queue and reconciliation. Reserve inventory transactionally at confirmation, not from a static snapshot. Separate callback execution and human support queues. Monitor concurrency, latency, failures, cost, order accuracy and opt-outs. Validate carrier and AI-provider quotas with vendors before rollout.

## Commercial model
Daily cost = attempts × average billable minutes × combined per-minute telephony/voice cost + LLM usage + infrastructure + human review (avoid double counting bundled pricing). Cost per confirmed order = total cost / confirmed orders. Illustrative 500,000 attempts × 3 minutes = 1.5 million occupied minutes/day; billable minutes may differ. Obtain current contracted prices before quoting rupee estimates. Compare with fully loaded human telecaller cost per successful order. Incremental contribution = incremental fulfilled revenue × contribution margin − incremental operating cost. Confirmed orders are not necessarily fulfilled sales.

## Prototype decisions for the jury

- Calling eligibility uses the supplied retailer profile and DNC flag. The preferred window guides callback discussion. Production scheduling would enforce local calling windows across campaigns.
- Replenishment ranks overdue purchases by days since last order relative to normal frequency. Quantity is based on the last purchase and constrained by minimum order quantity and current distributor stock.
- Cross-selling suggests a different eligible SKU. The upsell prompt offers a higher quantity of the same SKU once when the retailer indicates additional demand, within available stock and subject to retailer consent.
- For complaints and unresolved queries, the prototype records a request for human review after retailer confirmation. An actual handoff requires CRM or agent routing.

## Pilot and measurement
Start with controlled synthetic tests, then consented pilot by region and language, then staged expansion. Randomize eligible retailers between human baseline and AI-assisted treatment where feasible; stratify by segment, region and purchase history. Measure retailer engagement through answer and conversation completion rates. Measure calling productivity as completed conversations per staffed hour, order conversion as confirmed orders per connected conversation, and assortment penetration as the share of ordering retailers adding a new SKU or category. Track fulfilled order value, AOV, cost per confirmed order, complaint rate, opt-outs, accuracy and latency. Monitor guardrails and stop on unsafe or incorrect ordering. Do not infer causal uplift from attributed cross-sell value.

## Integration and security
Production OMS: authenticated order API, idempotency, acknowledgement, reconciliation. Inventory: live stock and reservation, concurrent updates, stale-data handling. CRM: real ticket creation, routing and SLA tracking. Telephony: consent, DNC, calling windows, applicable Indian telecom/privacy requirements, opt-out, approved caller identity. Encrypt data, restrict access, redact logs, define retention and audit policies. Human review for ambiguous orders and serious complaints. Verify applicable legal obligations before deployment.

## Jury questions to prepare (P0)
- Why AI voice instead of human-only or IVR? What is the target user and business problem?
- Why LiveKit/Sarvam? Why deterministic tools instead of LLM-only? Why Excel/JSON for MVP and database for production?
- How does the recommendation score work? How are replenishment and cross-selling distinguished?
- How do we prevent hallucinated stock, prices, duplicates and unconfirmed orders?
- How do we scale to 500,000 outlets/day? Show concurrency math and bottlenecks.
- How much does each call/order cost? What assumptions and break-even metrics matter?
- How do OMS, distributor inventory, telephony and CRM integrate?
- How are languages, interruptions, refusals, callbacks and complaints handled?
- What happens on network/API failure? How do retries avoid duplicate orders?
- How do consent, privacy and human escalation work?
- What evidence supports the MVP, what remains untested, and how will a pilot prove incremental impact?

P1: benchmark latency, compare alternative providers, discuss vendor lock-in, competitive differentiation and monitoring. P2: polished UI and additional demos. P3: actual large-scale infrastructure, subject to PRD scope.
