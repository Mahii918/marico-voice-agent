# Project status and prioritized backlog

Updated 10 Dec 2026 after inspecting the source and auditing it against the supplied Marico Candidate Challenge. The attached workbook and project copy have identical SHA-256 hashes. The brief permits synthetic outbound simulation and expects a structured OMS-ready order record.

## Implemented / reported evidence
| Capability | Modules | Status |
|---|---|---|
| Voice orchestration | agent.py, prompts.py | Live simulation exercised; final quality retest pending |
| Retailer profile and DNC | retailer.py, load_data.py | Implemented; backend tested |
| Catalog and stock | catalog.py | Offline tested |
| Replenishment | recommendations.py | Implemented |
| Order capture and safety | order.py, tools.py | 17 offline checks passed; prior live orders |
| Cross-selling | cross_sell.py, cross_sell_prompt.py, tools.py, call_tracker.py | 15 integration checks passed; final live acceptance retest pending |
| Callback | callback.py, call_tools.py | Offline tested; local requests only |
| Complaints | complaints.py, complaint_tools.py | Offline tested; local human-review records only |
| Language switching | language_tools.py | 15 offline checks passed; Hindi/English/Telugu previously exercised |
| Tracking and analytics | call_tracker.py, analytics.py | Implemented; analytics 8 checks passed |
| Dashboard | dashboard.py | All seven pages passed Streamlit smoke checks. Timestamp and callback history fixtures passed. |

## P0 — Must do next
- [x] Audit the supplied challenge brief against the implementation. The console session initiates the conversation with a synthetic retailer, and order JSON provides the structured OMS handoff.
- [x] Run the six isolated offline test scripts and compile checks. Verify strict boolean cross-sell acceptance, explicit confirmation, DNC, stale summary and error paths. See TEST_REPORT.md.
- [ ] Verify colloquial quantities, stock rejection, refusals, complaint and callback behavior; distinguish backend tests from live conversational tests.
- [ ] Prepare jury answers: architecture, scaling, economics, integration, privacy, pilot, impact and limitations. Use PRODUCTION_ROADMAP.md as starting point.
- [ ] Before paid tests, archive six temporary test scripts outside active project with user approval; verify clean project and preserve functional modules, output records and test evidence.
- [ ] Review voice prompts, language switching and TTS configuration offline; plan minimal combined live tests for accent, naturalness, cross-sell acceptance and order safety. User approval required before API calls. Reserve demo credits.
- [ ] Final demo rehearsal, submission deliverables and honest test report update.

## P1 — Should do
- [x] Format dashboard timestamps and store new order times with an explicit IST offset. Label legacy naive order timestamps as timezone unknown. Handle missing or malformed dates without rewriting records.
- [x] Show the separately scheduled callback time and the latest recorded finalized call start for that retailer. Include legacy call files and show Not recorded for missing times.
- [x] Verify the callback filter and empty state with temporary fixtures.
- [ ] Consider backup demo recording and latency evidence.

The agent prompt now offers a single stock-checked increase of the same SKU when the retailer indicates higher demand. Unsupported queries can be recorded locally for human review via the existing complaint tool with category `other` after retailer consent. These prompt paths still need conversational verification.

## P2 — Good to have
Additional languages tested live, UI polish, provider comparisons, richer analytics. Do not spend credits or time on these before P0.

## P3 — Proposed production work, subject to PRD verification
Real SIP outbound calling, automatic callback execution, actual OMS/CRM integration, live inventory reservation, distributed queues, transactional database, large-scale load testing. Current implementation is local simulation; do not present these as implemented.

## Known constraints
33 Sarvam credits confirmed by the user on 10 Dec 2026. Await the Telugu reference file for an offline voice configuration comparison. No paid API calls until user authorizes final testing. Existing output records must be preserved. Ten configured languages; Assamese unsupported. Calling-window awareness is not enforced scheduling. Local JSON is not concurrency-safe production storage. Cross-sell offers are recorded before speech, so interruption may inflate delivered-offer counts. Acceptance attribution is not causal uplift. Unexpected termination tracking is best effort. Actual voice quality remains unverified after latest changes.

## Localized opening and call handling

- The opening uses a fixed greeting in the retailer's preferred language for all ten configured languages. It verifies the shop before asking whether now is convenient.
- The prompt distinguishes a wrong contact from the right shop with an unavailable order contact. Close politely for a wrong contact. For the right shop, offer a callback only with consent and a specific agreed time. Keep order and purchase details private until the contact is verified and willing to continue.
- LiveKit uses VAD-based interruption with a 0.2-second minimum and no transcript word requirement. Greeting and farewell are interruptible. An interrupted farewell leaves the call open.
- Compilation, the 22 service checks and targeted offline checks passed. Real interruption latency and conversational handling need live testing. Assamese is still outside the configured language set.


## Browser simulation

Retailer Profiles includes a browser call action. The named LiveKit worker receives the selected synthetic retailer, checks DNC and language availability, and allows one call per access code with a 20-minute server limit. The regular console flow remains available. A voice-disabled preview uses a separate workbook copy and no existing output records. Browser audio and the worker dispatch await the approved single live test. The user reported seven Sarvam credits before this change. No paid calls were made.


Public preview attempt: the dashboard health endpoint returned OK locally. Cloudflare assigned a tunnel URL, but the public request returned error 1033. The tunnel diagnostics reported unreachable outbound UDP and TCP on port 7844. The failed tunnel was stopped. A working public URL is pending a reachable host or tunnel.


## Voice consistency and no-response recovery

The call uses one Priya TTS speaker with fixed pace and lower synthesis temperature. The voice language follows the active conversation language. At five seconds of silence while both sides are listening, the agent makes an interruptible check in the active language. After two unanswered checks, it ends the call and saves a Needs scheduling follow-up when there is no existing callback or confirmed order. No timestamp or agreement is inferred. Offline checks passed. Audio consistency and real timing still require the user's approved live test.


## Spontaneous language adaptation and single farewell

The completed-turn hook uses the final transcription language and script evidence to select a supported reply language before generation. Clear changes need no request to switch. Short acknowledgments, product-only phrases, and unsupported or ambiguous signals keep the established voice language when the text has insufficient evidence. Manual and automatic switching share the same tool and preserve the order. The closing tool checks speech already delivered after the latest retailer turn so it does not repeat a thank-you or goodbye.

All six existing offline scripts passed, plus 20 new text regression tests. Real transcription, naturalness, and live farewell timing still need the approved voice run.

The localhost browser flow has a credit-free speaker check and a playback recovery control. Diagnostic audio was verified with a separate LiveKit client. The user's speaker and revised live greeting still need verification.

The Windows browser crash matched the upstream LiveKit SOXR cache race. Serial warm-up is now applied before accepting jobs. Synthetic resampling and the free LiveKit audio transport check passed after the change.

The user completed a localhost browser voice call through the former three-minute cutoff and confirmed automatic language switching in conversation. The browser cap is now 20 minutes, the two silence checks remain active, and the call panel visibly distinguishes agent speech from quiet. The speech prompt now favors everyday, concise phrasing while retaining the AI introduction and same voice. The revised speech quality has not been checked live.


## Confirmation follow-up for unconfirmed orders

An interrupted call with a validated, unconfirmed cart now preserves the draft under Callbacks and suggests a new call in 30 minutes. An agreed callback retains its time and carries the same draft. Operators can start a separate browser confirmation call through Retailer Profiles. The call revalidates each line, reads back the current order, and waits for explicit confirmation. A refusal or completed order makes the draft unavailable for resumed calls. No automatic dial is connected. Offline workflow tests and the dashboard fixture passed; no paid call was started.


Two overlapping synthetic retailer workflows passed session isolation checks across three offline trials. Two simultaneous LiveKit rooms also delivered nonzero test-tone audio to their respective clients. No Sarvam session ran in the concurrent checks. The scale plan uses controlled parallel workers, rate limits, central stock reservation and duplicate call and order protection. Full live-voice concurrency and maximum throughput remain unmeasured.


## Campaign automation

The Campaigns page runs one sequential scripted batch for all eligible synthetic retailers or a custom count. It shows the queue, timestamps, outcomes, and synthetic confirmed order value. The campaign records are isolated from existing voice and business outputs. The real-agent browser flow remains a separate single-session demo.

Offline checks passed for 10 and 20 attempts, sequential timestamps, dashboard launch and display, a Do Not Call recheck, failure isolation, duplicate-launch protection, and early runner exit. A 20-attempt fixture produced four confirmed synthetic orders and eight follow-ups. No calls were placed and no credits were used.

The latest campaign tests passed for all 92 eligible workbook retailers and for custom counts of 1, 3 and 7. The custom input is capped by the selected distributor group's eligible count.


The scripted campaign now prioritizes dropped calls and busy lines. The Callbacks table shows due appointments first and then unscheduled drafts that need confirmation. The full offline run processed 92 retailers across 122 sequential attempts, including 30 priority retries. The six-retailer demo processed eight attempts, recovered two through priority retries, and produced three confirmed synthetic orders. Real outbound calling remains a production integration.


Missed and pending-order calls now get an internal follow-up with a specific reason and suggested time. Existing agreed times, draft details, and explicit opt-outs are preserved. The earlier eight-retailer campaign completed ten scripted attempts, including two immediate priority retries. The full 92-retailer regression completed 115 attempts, including 23 priority retries. Implementation and tests are offline; there is no carrier redial.

No-answer and network failures now stop after three total attempts in a scripted campaign. The third unsuccessful attempt records one suggested callback with the specific reason. The 92-retailer offline regression completed 152 attempts, including 60 priority retries. The nine-retailer dashboard fixture reproduced the cap for both failure types and used no paid APIs.
