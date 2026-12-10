# System Architecture — Marico AI Voice Agent

## 1. Architecture Overview

The system uses a modular, hybrid AI architecture that separates conversational intelligence from deterministic business operations.

The language model handles natural-language understanding, conversational context and tool selection. Python business modules enforce commercial rules and validate transactions.

## 2. Architectural Layers

### Layer 1 — Voice Interaction

- LiveKit Agents: real-time voice session orchestration.
- Silero VAD: speech activity detection.
- Sarvam Saaras v3: speech-to-text conversion.
- Sarvam Bulbul v3: text-to-speech conversion.
- Dynamic language configuration.

### Layer 2 — Conversational Intelligence

- Sarvam 105B language model.
- Retailer-specific system instructions.
- Conversation context management.
- Business tool selection.
- Multilingual conversation handling.
- Order confirmation and conversation termination instructions.

### Layer 3 — Business Logic

- Retailer eligibility and personalization.
- Purchase history analysis.
- Replenishment recommendations.
- Cross-selling recommendation scoring.
- Product catalog retrieval.
- Distributor inventory validation.
- Order management.
- Callback scheduling.
- Complaint categorization.
- Language switching.
- Business event tracking.

### Layer 4 — Data and Persistence

- Synthetic Excel dataset.
- Pandas-based data processing.
- Local structured JSON records.
- Unique identifiers for orders, calls, complaints and callbacks.

### Layer 5 — Analytics and Visualization

- Business KPI calculation.
- Call outcome analysis.
- Cross-selling attribution.
- Preferred-language performance breakdown.
- Streamlit operations dashboard.

## 3. Module Responsibilities

| Module | Responsibility |
|---|---|
| agent.py | Voice session initialization and orchestration |
| load_data.py | Excel dataset loading |
| retailer.py | Retailer profiles and calling eligibility |
| catalog.py | Product retrieval, stock and quantity validation |
| recommendations.py | Replenishment recommendations |
| cross_sell.py | Cross-selling recommendation engine |
| cross_sell_prompt.py | Cross-selling conversation instructions |
| prompts.py | Personalized agent instructions |
| order.py | Order state, validation and persistence |
| tools.py | LLM-callable product and order tools |
| callback.py | Callback validation and persistence |
| call_tools.py | Callback recording and call termination tools |
| complaints.py | Complaint categorization and persistence |
| complaint_tools.py | LLM-callable complaint tools |
| language_tools.py | Dynamic language switching |
| language_check.py | Language configuration utility |
| call_tracker.py | Call events, outcomes and metrics |
| analytics.py | Business KPI aggregation |
| dashboard.py | Business operations visualization |

## 4. End-to-End Conversation Flow

1. Load the retailer profile.
2. Validate outbound calling eligibility.
3. Initialize the preferred language.
4. Build retailer-specific conversation instructions.
5. Start the simulated voice session.
6. Introduce the assistant and verify the retailer.
7. Check retailer availability.
8. Understand the retailer's requirements.
9. Retrieve product information and recommendations.
10. Validate product quantities and distributor inventory.
11. Add valid products to the order.
12. Offer relevant cross-selling recommendations when appropriate.
13. Apply requested order modifications.
14. Retrieve and communicate the complete order summary.
15. Obtain explicit retailer confirmation.
16. Persist the confirmed order.
17. Close the conversation.
18. Save the call record.
19. Aggregate business metrics.
20. Display results through the dashboard.

Callback and complaint workflows provide alternative conversation paths.

## 5. Recommendation Architecture

### Replenishment

Recommendations use historical purchase quantities, purchase frequency, days since the last order and available distributor stock.

Products that are not yet due for replenishment or lack sufficient stock are excluded.

### Cross-Selling

The recommendation engine considers:

- Recorded cross-selling opportunities.
- Preferred brands.
- Related product categories.
- Previous purchase history.
- Available distributor inventory.
- Products already included in the current order.

Candidates are ranked using deterministic scoring.

A maximum of three distinct cross-selling offers can be recorded per call. Products are never automatically added without retailer acceptance.

## 6. Transaction Safety

The language model does not independently determine inventory availability or final billing amounts.

Business tools enforce:

- Valid product identifiers.
- Positive integer quantities.
- Minimum order quantities.
- Distributor-specific stock availability.
- Duplicate product handling.
- Explicit order confirmation.
- Updated order summaries after modifications.
- Prevention of modifications after confirmation.

Final order confirmation includes inventory revalidation against the supplied dataset.

The prototype does not implement transactional inventory reservation or live stock updates.

## 7. Multilingual Architecture

Speech recognition uses automatic language detection with code-mixed speech support.

The speech synthesis language can be dynamically updated through a language-switching tool.

The order state is independent of the selected conversation language. Consequently, changing languages does not reset the existing order.

Ten language configurations have passed offline verification. Live conversational accuracy and pronunciation require separate evaluation.

## 8. Exception Handling

| Scenario | System Behavior |
|---|---|
| Do Not Call retailer | Block outbound session |
| Invalid product | Reject product request |
| Invalid quantity | Reject order modification |
| Insufficient inventory | Reject requested quantity |
| Retailer unavailable | Record callback request |
| Invalid callback time | Request valid future time |
| Retailer complaint | Categorize and record for human review |
| Unsupported language | Return supported language alternatives |
| Language update failure | Preserve previous language in tested failure scenario |
| Duplicate confirmation | Prevent duplicate order persistence |
| Unexpected session termination | Attempt to record incomplete or failed outcome |

## 9. Data Persistence

Business records are stored in the following directories:

- outputs/orders/
- outputs/callbacks/
- outputs/complaints/
- outputs/calls/

Call records contain timestamps, retailer identifiers, termination status, order information, cross-selling activity, language transitions and event histories.

The dashboard reads these records without modifying them.

## 10. Security and Privacy

- API credentials are stored in a local environment file.
- Sensitive configuration is excluded from version control.
- Synthetic retailer data is used for demonstration.
- Do Not Call restrictions are enforced.
- Orders require explicit retailer confirmation.
- Business operations are validated through deterministic tools.

Production deployment would additionally require authentication, authorization, encryption, audit retention policies and consent management.

## 11. Architectural Trade-offs

| Decision | Benefit | Limitation |
|---|---|---|
| LiveKit Agents | Rapid real-time voice integration | External framework dependency |
| Sarvam AI | Indian-language voice capabilities | API cost and service dependency |
| Deterministic tools | Predictable business validation | Requires maintained business rules |
| Excel dataset | Rapid prototype development | No live inventory synchronization |
| JSON persistence | Simple and inspectable records | Limited concurrency and transactional guarantees |
| Streamlit | Rapid dashboard development | Not a complete enterprise operations platform |

## 12. Production Integration Boundaries

The production scale-out design uses a campaign queue and pools of parallel voice workers. Each call keeps its own retailer, cart and language state. The scheduler applies eligibility, consent, calling-window checks, provider limits and one active call per retailer. Shared business APIs reserve stock transactionally and deduplicate order writes. The prototype uses local JSON and workbook inventory. The [production roadmap](PRODUCTION_ROADMAP.md) gives capacity assumptions and rollout controls.

The prototype demonstrates structured interfaces that could be connected to:

- Telephony and SIP providers.
- Order Management Systems.
- Distributor inventory services.
- Customer Relationship Management systems.
- Human-agent support platforms.
- Distributed callback schedulers.

These production integrations are proposed extensions and are not currently connected.

## 13. Reliability Validation

The implementation has passed 77 counted automated offline tests covering order safety, cross-selling, analytics, callback management, complaint management and language switching.

Offline tests validate business logic independently of paid voice APIs.

Live speech recognition, language model behavior, pronunciation and end-to-end conversation reliability require separate testing.

## Sequential campaign simulation

The dashboard creates a queue for all eligible retailers or a custom number in the selected distributor group. The campaign runner rechecks Do Not Call and language eligibility before executing the queue, then runs one scripted interaction at a time through the existing retailer, catalogue, order, and callback tools. Each attempt publishes a durable status snapshot, and the dashboard refreshes the queue while the runner works. The worker runs from a separate campaign directory and keeps its synthetic order, callback and call records there. It has no voice pipeline or automatic redial.


The simulated campaign queue prioritizes retries. Busy lines get one retry. No-answer and network failures share a cap of three total attempts, including the first call. The final unsuccessful attempt records a deferred follow-up instead of extending the queue. A dropped call is retried next and can restore the saved draft with stock revalidation. A busy line is tried again after another attempt when the queue has one available. Explicit refusals and agreed future callbacks exit the immediate retry queue.


Missed calls, silence, stock constraints and pending decisions can produce a reason-coded follow-up. The call finalizer respects an agreed callback, otherwise it calculates a suggested time in IST based on the preferred calling window and attaches any unconfirmed cart to the same follow-up. The campaign view distinguishes agreed and suggested times.
