# Production roadmap and jury preparation

The Marico brief asks for a plan to scale to 5 lakh outlets per day. The prototype demonstrates the retailer workflow and a sequential campaign with either all eligible retailers or a custom count, using scripted interactions. This roadmap describes the production design and the evidence needed before expanding.

## Scale to 500,000 outlets/day
Illustrative assumption: one attempt per outlet, 10-hour calling window, 3-minute average occupied session including unsuccessful attempts. 500,000 / 36,000 = 13.89 attempts/sec; average concurrency = 13.89 × 180 = 2,500 sessions. At 2x peak, plan for 5,000 concurrent sessions before additional headroom. At 1.2 attempts per outlet, plan for 16.67 starts/sec, 3,000 average sessions and 6,000 at 2x peak before headroom. The 3 minutes is an assumed average occupied duration, including ring time, for capacity planning. Actual answered duration, ring time, retry rate, calling windows and provider limits must be measured. This is a capacity estimate, not a benchmark.

## Controlled parallel calling

Parallel voice workers increase throughput by serving independent retailer conversations at the same time. A shared scheduler controls which calls start and how quickly. Shorter calls, regional calling windows and smarter retry timing improve utilization alongside parallel workers.

| Trade-off | Production control |
|---|---|
| Provider quotas or poor response time at peak | Rate-limit call starts by carrier and AI provider. Track queue age, failures and speech latency by region and language. Scale worker pools only within those limits. |
| Concurrent calls competing for stock | Recheck and reserve available inventory in one transaction at order confirmation. Release reservations when an order is cancelled or expires. |
| Duplicate calls and orders after a retry | Lease one active call per retailer. Use an idempotency key per order, reconcile uncertain acknowledgements, and limit retries. |
| Costs and incidents multiply with volume | Cap attempt count and spending by campaign. Alert on cost per confirmed order, provider errors and quality regressions. Pause the affected cohort and route unresolved cases for review. |

## Proposed architecture
Campaign scheduler → consent/DNC/time-window eligibility → durable job queue → rate-limited autoscaled LiveKit workers → SIP/telephony provider + STT/LLM/TTS → authenticated business APIs → transactional database/OMS/CRM → event stream and analytics. Partition by region/distributor; isolate session state; apply backpressure and provider quotas; use idempotency keys, bounded retries, dead-letter queue and reconciliation. Reserve inventory transactionally at confirmation, not from a static snapshot. Separate callback execution and human support queues. Monitor concurrency, latency, failures, cost, order accuracy and opt-outs. Validate carrier and AI-provider quotas with vendors before rollout.

## Capacity validation

Three offline trials demonstrated two overlapping retailer workflows with separate carts, language state, orders and callbacks. Two simultaneous LiveKit rooms also received synthetic test-tone audio without invoking Sarvam. One live retailer conversation has been exercised. Maximum live voice concurrency remains unmeasured.

In an approved test environment, start with one synthetic live call and then run two and four in parallel. Increase in steps only if connection success, response latency, cost, language quality, order accuracy and stock integrity meet the thresholds set for the pilot. Measure the first limiting capacity across the worker, network, telecom providers and AI providers. Use the observed load curve and retry distribution to size the regional rollout. Benchmark peak conditions and test controlled recovery from failed or throttled providers.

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


For a live pilot, use separate eligible retry priorities for in-progress conversation drops and busy lines. Resume a saved draft as soon as the retailer is eligible again. Give busy lines a short provider-appropriate delay, and keep retailer-agreed times fixed. The worker should claim one active call per retailer. The simulated policy caps no-answer and network failures at three attempts per campaign before deferring. Configure carrier retry spacing and calling-window eligibility before activating live dialing. The current campaign demonstrates this ordering with scripted calls.
