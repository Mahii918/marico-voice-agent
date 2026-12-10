# Test report

## Offline verification on 10 Dec 2026
The project `.venv` compiled `src` and all six scripts exited with code 0. Four scripts that persist records switched to temporary directories. The tracker and analytics scripts used in-memory checks. No voice session or paid API was invoked.

| Suite | Script under src/ | Passed |
|---|---|---:|
| Cross-selling integration | test_cross_sell_tools.py | 15 |
| Analytics | test_analytics.py | 8 |
| Order safety | test_order_safety.py | 17 |
| Service safety | test_service_safety.py | 22 |
| Language tools | test_language_tools.py | 15 |
| Total | | 77 |

Additional checks passed in `test_cross_sell_tracker.py`. A direct offline tool invocation rejected the string `false` as an acceptance flag. Streamlit `AppTest` rendered all seven dashboard pages and verified callback timestamps on existing data. A second run with temporary records verified mixed timezone offsets, legacy callback and order timestamps, malformed and missing dates, retailer filtering, and the empty state. Streamlit reported existing `use_container_width` deprecation warnings.

## Coverage
- Orders: invalid SKU, nonpositive/fractional quantities, insufficient stock, duplicate add, update/remove, empty order, stale summary, explicit confirmation, post-confirmation mutation, duplicate persistence, DNC.
- Cross-selling: candidate retrieval, three distinct offers, duplicate prevention, acceptance only for recorded offers, removal/revocation, confirmed-order attribution.
- Services: future callback validation, invalid date/time, duplicates, DNC outbound guard, complaint categories/priorities/teams, independent complaint registration, incomplete/failed outcomes, idempotent call finalization.
- Language: ten configured languages, normalization, unsupported Assamese, duplicate switch, mocked TTS failure/retry, preserved order state.
- Analytics: legacy and new records, empty denominators, conversion, AOV, offer-level versus call-level acceptance, confirmed-order attribution.

## Offline reproduction
The offline scripts were archived outside the active checkout before submission. With the archive available, run from the project root using the project virtual environment and set PYTHONPATH to the project src directory. Inspect scripts first to confirm temporary-directory isolation and absence of paid API calls. Run `python -m compileall -q src` and `python src/analytics.py`. Do not launch agent.py during offline testing. Preserve existing outputs. Archive temporary test scripts outside the active project only after verification and user approval; keep reproducibility instructions.

## Historical simulation evidence
Last reported analytics snapshot: 5 calls, 1 retailer, 5 completed, 3 confirmed orders, INR 4568 confirmed value, INR 1522.67 AOV, 60% conversion, 106.76 s mean duration, 1 callback, 1 complaint, 2 recorded cross-sell offers, 0 accepted, 4 language switches. This is a small historical simulation, not current verified totals or commercial impact.

Live conversations previously exercised Hindi, English and Telugu, order changes, callbacks and complaints. Latest reported multi-offer call exposed acceptance attribution failure; subsequent offline integration tests passed after changes. Live retest is pending. Voice accent consistency and naturalness remain unresolved. Offline tests do not establish STT accuracy, LLM tool selection, TTS quality or actual telephony reliability.

## Remaining acceptance tests
P0: combined live order with language switch, stock rejection, ambiguous unit clarification, quantity change, cross-sell alternative acceptance, fresh summary and explicit confirmation. Check persisted JSON and dashboard. Separate short callback and complaint/refusal scenarios as budget permits. Verify DNC blocks before paid session creation. Check no false success claims or duplicate orders. Record actual outcomes, latency and remaining credits. Reserve demo credits; user must authorize paid testing.

## Localized opening and interruption regression

Compilation passed. Verified template coverage for all ten language codes, the identity rules in the generated prompt, and construction of the LiveKit session options without starting a session. A mocked closing verified that an interrupted farewell keeps the call open, a completed farewell finalizes once, and a repeated close does not finalize again. All 22 service safety checks passed. Real audio latency and the model's interpretation of wrong-contact and unavailable-contact replies remain live acceptance tests. Paid API calls: zero.


## Browser simulation checks

Offline checks passed for microphone-only token grants, retailer dispatch metadata, invalid access codes, DNC, atomic single-use admission under concurrent attempts, and Retailer Profiles button states. The tests used fictitious keys and temporary storage. Compile checks passed. Browser microphone, hosted room dispatch, and conversation quality still need live verification. Paid API calls: zero.



## Voice consistency and silence recovery

Compile and all six existing test scripts passed. Mocked tests with shortened timers verified ten-language prompt coverage, listening-state checks, retry reset on a final transcript, language-aware retries, cancellation on close, and a safe interrupted farewell. Continued silence produced one linked Follow-up Needed call and a Needs scheduling record with no callback timestamp in temporary storage. A Streamlit fixture verified that the record appears in the dashboard but is excluded from the Scheduled count. The Sarvam voice and real audio timing were not tested. Paid API calls: zero.


## Text-only conversation regression

The archived test_conversation.py suite runs from the project root using the project virtual environment with src on PYTHONPATH. All 20 tests passed on 10 Dec 2026. The suite checks all ten configured languages, unannounced English–Hindi and Hindi–English switches, matching final segments of longer turns, mixed product names, romanized Hindi, ambiguous and unsupported input, stale/interim detection, shared switch state, simulated TTS update failure, bilingual duplicate farewells, repeated close requests, and interrupted closings.

The text-driven order case calls the real cart tools against temporary storage. It changes quantity after a language switch, rejects stale confirmation, reads back a fresh summary, and verifies one confirmed JSON record after another switch. The existing six scripts also passed, including the 77 counted checks and tracker checks. The suite injects text transcripts and mocks speech playback. It does not call an LLM or verify actual STT or TTS. Paid API calls: zero.

## Browser audio incident

The first browser attempt reached LiveKit and opened Sarvam STT and TTS connections. The worker exited before greeting playback completed. The exact exit cause was not logged. The local preview now skips manual code entry, retains a one-call permit, distinguishes room connection from playback, and offers a no-Sarvam speaker check. A separate client subscribed to the free LiveKit diagnostic and verified nonzero decoded audio samples. Physical browser playback and the revised voice greeting still need user verification. No additional paid call was placed during diagnosis.

## Windows native resampler workaround

The browser user reported livekit_ffi.dll asserting LSX_FFT_BR == NULL at fft4g_cache.h:13, matching https://github.com/livekit/rust-sdks/issues/1614. The Windows entry point now warms the native resamplers serially before worker registration. Three fresh Windows processes each passed 48 concurrent synthetic resampling operations after warm-up. The restarted worker registered and a separate subscriber received nonzero PCM from its free LiveKit speaker-check room. Full Sarvam voice playback still awaits the user's call.

## Longer browser session and speaking status

Verified the 1,200-second cap in the token payload and worker timer, and the separate 20-second free speaker check. Mocked browser audio events verified transitions between quiet and Agent speaking, including that retailer-only microphone activity does not trigger the indicator. Compilation and the restarted worker health check passed. No paid call was started while applying these changes.


## Interrupted order confirmation

All eight offline scripts passed. The added workflow checked draft retention, 30-minute suggested time, attaching to a consented callback, browser dispatch metadata, a separate retry permit, stock revalidation, stale-summary protection, duplicate finalization, refusal, and repeat interruption with updated quantities. The dashboard fixture displayed the unconfirmed quantities, a suggested time distinct from an agreed callback, and an option to resume. Data was written only to temporary directories. Paid API calls: zero.


## Offline concurrent session isolation

Three trials passed with two overlapping synthetic sessions using the real cart, order and callback tools and mocked synthesis settings. A barrier ensured that both carts were open before either could confirm. R002 switched to English and confirmed two P008 packs for INR 312. R005 switched to Hindi and confirmed ten P001 pieces for INR 1,760. Each trial produced two distinct call, order and callback files in temporary storage. Duplicate confirmation and an above-stock quantity were rejected. LiveKit rooms, telephony, Sarvam, shared stock reservation and call throughput were outside this test. The local reproduction script is .demo/check_parallel_sessions.py.

## Concurrent LiveKit audio transport

Two separately dispatched speaker-check rooms were connected at the same time. Each client subscribed to its own room and received nonzero decoded audio from a synthetic test tone. Both rooms remained connected until both clients had received audio. The diagnostic used the free speaker-check path and did not start a Sarvam session or create order records. This verifies concurrent audio transport for two diagnostic rooms. Live speech recognition, reasoning and synthesis capacity remain unmeasured.


## Sequential campaign simulation

Compilation and the Campaigns smoke test passed. The test harness used the synthetic workbook from a temporary project directory. The 10-retailer fixture ran 10 stages, confirmed 2 orders for INR 408 and saved 4 follow-ups. The 20-retailer fixture ran 20 stages, confirmed 4 orders for INR 2,108 and saved 8 follow-ups. The configured scenarios include stock rejection and refusal. Every stage finished before the next started, and each retailer appeared once in the batch.

Streamlit AppTest launched another 10-retailer batch, displayed the queue and timestamps, and verified the existing Retailer Profiles voice control. An injected workflow failure proved later attempts could continue. Additional assertions covered Do Not Call, an undersized distributor group, protection against rerunning a completed campaign, and an early worker exit. Normal output directories were untouched in the temporary workspace. Run the local harness with the project virtual environment using `.demo/check_campaign.py`. No Sarvam, LiveKit voice or telephony requests were made.

### All eligible and custom counts

The final campaign controls support all eligible retailers or any whole-number count up to the size of the selected distributor group. The full-workbook dry run processed all 92 eligible retailers sequentially, confirming 19 synthetic orders and saving 37 follow-ups. Custom counts of 1 and 7 passed in the runner, and the dashboard launched a count of 3 for distributor D001. Invalid counts, empty groups, eligibility changes, failure handling and isolation from normal voice records were checked again. All runs used temporary data and zero paid calls.


## Campaign priority and callback ordering

Passed a full 92-retailer scripted campaign with 122 sequential attempts, 30 priority retries and 46 confirmed synthetic orders. Streamlit AppTest launched a six-retailer campaign that returned eight attempts, two priority retries and three confirmed synthetic orders. Assertions verified that every dropped call retried next, the saved draft was reused and repriced with current stock checks, busy lines waited for another attempt when available, duplicate retries were capped, refusals produced no immediate retry, and agreed callback times remained intact. The callback table ranked due appointments before open unscheduled drafts. The local regression harness is `.demo/check_priority_campaign.py`. Test outputs were isolated. Paid API calls: zero.


## Missed calls and unconfirmed-order rescheduling (before the three-attempt policy)

Passed temporary-data tests for same-day and next-day calling windows, overnight windows, and a missing-window fallback. The call-close regression verified a pending draft with its reason, a silence follow-up, no follow-up after a confirmed order or explicit refusal, preservation of agreed callbacks, and updating a previously attempted slot. Streamlit AppTest ran an eight-retailer campaign and displayed separate suggested and agreed times. No answer, unavailable stock and more time to decide each recorded a suggested follow-up without an immediate retry.

The priority regression also passed for 92 retailers and 115 scripted attempts, including 23 priority retries. Archived order follow-up, service safety and conversation suites passed. Local reproduction is available through `.demo/check_deferred_follow_up.py` and `.demo/check_priority_campaign.py`. Paid API calls: zero.

## Three-attempt reachability cap

The campaign harness verified that both no-answer and network scenarios received attempts 1, 2 and 3, with one deferred callback after the third failure and no fourth attempt. An alternating no-answer/network case shared the same cap. The nine-retailer dashboard fixture displayed the final suggested callback times. The full 92-retailer run recorded 152 sequential attempts, 60 priority retries and 31 confirmed synthetic orders. Busy-line, draft recovery, refusal and agreed-time controls also passed. The checks used temporary campaign data and no Sarvam credits or carrier calls.
