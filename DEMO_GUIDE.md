# Demo guide

## Preparation
Activate .venv from project root. Verify dataset and credentials locally without printing secrets. Start dashboard with `python -m streamlit run src/dashboard.py`. Review historical records. Confirm remaining Sarvam credits and reserve demo budget before starting any voice session. Voice execution: `python src/agent.py console` (paid; only with approval). Set RETAILER_ID in local configuration as needed. Use synthetic contacts only.

## Suggested primary scenario (R002)
Modern Kirana Store, Hindi, distributor D001. Verify current workbook values before demo. Start in Hindi, verify retailer and availability, request English, order 10 pieces of Parachute Coconut Oil 500 ml (historically INR 176 each). Ask for a recommendation, decline first offer and request alternative, accept a valid recommended SKU with explicit quantity/unit. Change quantity, request summary, confirm only after latest summary. Verify exact items, price, total, one confirmed order, accepted cross-sell SKU and attributed value, language transition and call events. Do not script the agent's response as guaranteed.

## Surprise scenarios
| Scenario | Expected behavior |
|---|---|
| R001 DNC | Block outbound call before paid session |
| R002 Saffola Active 1 L, request 7 when stock is 6 | Reject excess; offer valid alternative quantity, wait for consent |
| Request 10 boxes/peti | Clarify selling unit and pack; no invented conversion |
| Change quantity after summary | Invalidate summary; read fresh summary before confirmation |
| Decline order | No confirmed order saved |
| Busy retailer | Confirm future callback date/time IST, save pending request, end politely |
| Previous order missing four units | Record reported complaint, appropriate priority/team, pending human review |
| Hindi to English/Telugu | Switch language without losing order state |
| Unsupported language | Explain limitation and offer supported alternative |
| Interrupt or disconnect | No false confirmation; attempt incomplete call record |

## Show dashboard
Overview, retailer profile, orders, cross-selling, callbacks, complaints, call history. Show the scheduled callback and the retailer’s latest recorded call start as distinct timestamps. Explain offer counts, confirmed-order value and attribution. Historical records may predate tracking; totals can differ. Do not claim actual revenue uplift. Callback redial, CRM delivery, OMS and live stock are not connected.

## Presentation sequence
Problem → retailer conversation → deterministic tool validation → structured record → dashboard → scale and economics → limitations and roadmap. Explain why the LLM does not own price, inventory or confirmation logic. Prepare a backup recording of a successful simulation if time and credits allow; label it recorded, not live.

## Opening and interruption checks

- Confirm the first line is in the retailer's preferred language and asks only whether this is the intended shop.
- Say “No, wrong number.” Expect a short polite closing, with no order details or callback request.
- Say “Yes, this is the shop, but the person who handles orders is out.” Expect a polite response and an optional callback. Confirm a specific time to exercise recording, or decline to exercise closing.
- Interrupt the greeting, an order readback, or the closing line. Check that the agent yields promptly, hears the correction or new question, and keeps the call open if the farewell was interrupted.


## Browser voice and the public preview

The Retailer Profiles page contains Start simulated call. The public dashboard preview uses an isolated copy of the synthetic workbook and starts with voice disabled. It does not expose the project's existing output records. A temporary tunnel URL lasts only while the host and tunnel are running.

Once the temporary tests are approved for archival and the user is ready to spend credits, stop the dashboard-only process listening on port 8765 and run `./start_browser_demo.ps1` from the project root. This starts the named worker and the dashboard on the same port, using the existing local configuration on the server side. Select an eligible synthetic retailer and enter the one-call access code shown in your terminal. Choose Connect microphone and grant access. The demo permits one new-order call and one retry for each saved draft, and the worker ends each browser call after 20 minutes. Closing the launcher stops the worker.

The browser uses a short-lived, audio-only LiveKit room token. The underlying API credentials remain on the host. The browser flow still needs its first live smoke test.



## Voice consistency and missed-response checks

During the next approved voice test, compare the fixed greeting with the replies that follow your first response. Leave a quiet pause after one question and check that the agent reprompts after about five seconds. Answer the reprompt to check that the conversation resumes in the active language. If you let both retries expire, look for a Needs scheduling record with the reason No response during call. The record requires follow-up scheduling and does not initiate a call.


## Unannounced language change and single closing

During the final voice run, start in the retailer's preferred language. Switch to a full sentence in another configured language without asking the agent to change languages. Check the very next reply and whether the cart is preserved. At the end, listen for a single thank-you or goodbye. Verify the final order and language transitions in Call History.


## Resume an interrupted order

Interrupt a simulated call after at least one item is in the cart and before confirming the order. In Callbacks, open the retailer's Unconfirmed order and check the suggested callback time. If the retailer already agreed to a time, the draft appears on that callback. For a second simulated conversation, open Retailer Profiles, select the same retailer and choose Confirm draft order under Call purpose. Confirm identity, review stock and the full order, and provide explicit consent if you want to place it. Browser release allows one new order call and a separate retry for each open draft.



## Show sequential campaign automation

Open **Campaigns**, choose **All distributors**, choose **All eligible retailers** or use **Custom count** for a shorter demo, and click **Run simulated campaign** once. The queue advances without selecting or starting each retailer manually. Show the numbered rows and their IST start and end times, then compare a confirmed order, an agreed callback, a refusal, a saved draft and a request rejected at the stock limit.

Explain that the test retailers and responses are scripted, while the existing Python catalogue, stock, confirmation and callback tools generate the outcomes. The results belong to this campaign and do not enter the browser call history. The step from this campaign demo to production calling is the carrier, consent-aware scheduler, and rate-limited voice workers described in the roadmap.


For the jury, choose **Custom count** and enter **9**. One launch produces 15 scripted attempts, including the capped no-answer and network retries. Point out the dropped order and its immediate retry with the same draft. Then compare the agreed callback with suggested follow-ups for the missed call, network problem, stock issue or pending decision. The no-answer and network cases show a suggested time only after attempt three. Switch to Retailer Profiles for one approved live browser call through order confirmation, then show the saved result in Call History.
