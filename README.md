# Marico AI-Powered General Trade Telecalling

## 1. Project Overview

An AI-powered multilingual voice assistant designed to support General Trade sales operations by automating retailer interactions, personalized product recommendations, order capture, cross-selling, callback scheduling and complaint registration.

The prototype combines conversational AI with deterministic business logic to ensure that commercial decisions are validated against structured retailer, product and distributor data.

## 2. Problem Statement

Traditional General Trade telecalling operations face several challenges:

- Limited retailer coverage per telecaller.
- Retailer unavailability during outbound calls.
- Language diversity across Indian markets.
- Repetitive and transactional sales conversations.
- Missed cross-selling opportunities.
- Inconsistent order capture and conversion.
- Manual complaint and callback management.

The proposed solution addresses these challenges through an intelligent voice assistant capable of conducting personalized and context-aware retailer conversations.

## 3. Key Features

### Retailer Personalization

- Retailer identification and verification.
- Preferred language and calling-window awareness.
- Purchase history and brand preference analysis.
- Do Not Call protection.

### Intelligent Product Recommendations

- Purchase-frequency-based replenishment recommendations.
- Personalized cross-selling recommendations.
- Distributor-specific inventory validation.
- Product, pack-size and selling-unit identification.

### Order Management

- Structured product and quantity capture.
- Minimum order quantity validation.
- Distributor stock validation.
- Order modification and removal.
- Billing amount calculation.
- Explicit final order confirmation.
- Structured JSON order persistence.

### Cross-Selling

- Rule-based recommendation scoring.
- Maximum of three distinct offers per call.
- Alternatives presented when requested.
- Explicit retailer acceptance tracking.
- Cross-sell attributed order value calculation.

### Multilingual Conversations

Configured languages:

- Hindi
- English
- Telugu
- Tamil
- Kannada
- Malayalam
- Marathi
- Gujarati
- Bengali
- Odia

The system supports dynamic language switching while preserving existing order state.

All ten language configurations have been verified through offline tests. Full live voice validation across all ten languages has not yet been completed.

### Callback Management

- Callback date and time capture.
- Future-time validation.
- Duplicate callback prevention.
- Structured callback records.

### Complaint Management

- Complaint categorization.
- Rule-based priority assignment.
- Relevant support-team identification.
- Duplicate complaint prevention.
- Human-review escalation records.

### Business Analytics

- Call completion rate.
- Order conversion rate.
- Average order value.
- Total confirmed order value.
- Cross-selling acceptance rate.
- Cross-sell attributed order value.
- Callback and complaint rates.
- Language-switching statistics.
- Call-level event audit trails.

## 4. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Voice orchestration | LiveKit Agents |
| Speech recognition | Sarvam Saaras v3 |
| Language model | Sarvam 105B |
| Speech synthesis | Sarvam Bulbul v3 |
| Voice activity detection | Silero VAD |
| Data processing | Pandas |
| Input data | Excel |
| Output persistence | JSON |
| Business dashboard | Streamlit |

## 5. System Architecture

The voice assistant follows a hybrid architecture that separates conversational intelligence from business-rule execution.

Retailer Speech → Voice Activity Detection → Speech Recognition → LLM → Business Tools → Response Generation → Speech Synthesis.

The LLM understands retailer requirements and selects appropriate tools.

Deterministic Python modules perform inventory validation, recommendation scoring, price calculations, order confirmation and service request management.

The generated business records are stored locally and visualized through a Streamlit dashboard.

## 6. Dataset

The prototype uses the supplied synthetic Marico dataset.

| Dataset | Records |
|---|---:|
| Retailer Master | 100 |
| Product Master | 20 |
| Purchase History | 1,000 |
| Distributor Inventory | 200 |
| Retailer Preferences | 100 |
| Call Scenarios | 19 |

The dataset is stored at:

`data/Marico_Synthetic_Data.xlsx`

No actual retailer contact information or production Marico systems are required for the prototype.

## 7. Project Structure

```text
marico-voice-agent/
├── data/
│   └── Marico_Synthetic_Data.xlsx
├── outputs/
│   ├── callbacks/
│   ├── calls/
│   ├── complaints/
│   └── orders/
├── src/
│   ├── agent.py
│   ├── analytics.py
│   ├── callback.py
│   ├── call_tools.py
│   ├── call_tracker.py
│   ├── catalog.py
│   ├── complaints.py
│   ├── complaint_tools.py
│   ├── cross_sell.py
│   ├── cross_sell_prompt.py
│   ├── dashboard.py
│   ├── language_check.py
│   ├── language_tools.py
│   ├── load_data.py
│   ├── order.py
│   ├── prompts.py
│   ├── recommendations.py
│   ├── retailer.py
│   └── tools.py
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

Temporary offline test scripts are excluded from the intended final demonstration structure.

## 8. Installation

Open PowerShell in the project directory.

Create a virtual environment if one does not already exist:

```powershell
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

## 9. Environment Configuration

Create a local `.env` file containing the required credentials and retailer configuration:

```env
LIVEKIT_URL=your_livekit_url
LIVEKIT_API_KEY=your_livekit_api_key
LIVEKIT_API_SECRET=your_livekit_api_secret
SARVAM_API_KEY=your_sarvam_api_key
RETAILER_ID=R002
```

Never commit actual API credentials to version control.

## 10. Running the Voice Assistant

From the project root:

```powershell
python src/agent.py console
```

The console mode allows simulated retailer conversations using the microphone and speakers.

Live voice execution requires valid service credentials and may consume Sarvam API credits.

## 11. Running the Dashboard

```powershell
python -m streamlit run src/dashboard.py
```

Open:

http://localhost:8501

The dashboard provides:

- Business overview.
- Retailer profiles.
- Confirmed orders.
- Cross-selling performance.
- Callback management.
- Complaint management.
- Call history and audit trails.

The dashboard operates independently of the voice assistant and does not require AI API calls.

## 12. Running Business Analytics

```powershell
python src/analytics.py
```

This generates a structured analytics report using finalized call records.

## 13. Testing and Reliability

The prototype has passed 77 counted automated offline tests across the following categories:

| Test Category | Passed |
|---|---:|
| Cross-selling integration | 15 |
| Business analytics | 8 |
| Inventory and order safety | 17 |
| Callback and complaint safety | 22 |
| Multilingual functionality | 15 |
| Total | 77 |

Additional cross-selling tracker checks were also performed.

Offline tests were executed without consuming Sarvam API credits or modifying production demonstration records.

These tests establish functional correctness for the tested scenarios but do not replace live conversational testing.

## 14. Business Safety

The system implements the following safeguards:

- Do Not Call enforcement.
- Distributor-specific stock validation.
- Invalid quantity rejection.
- Duplicate order confirmation prevention.
- Explicit order confirmation.
- Fresh order summary after modifications.
- Controlled cross-selling.
- Complaint prioritization.
- Callback date and time validation.
- Structured call event tracking.

## 15. Current Limitations

- Uses synthetic data and simulated conversations.
- Does not initiate real outbound telephone calls.
- Does not integrate with a production Order Management System.
- Does not reserve or decrement live distributor inventory.
- Callback requests are recorded but not automatically executed.
- Complaint escalation records are generated locally without actual CRM ticket delivery.
- Assamese is not currently configured.
- Live voice quality and conversation reliability require final validation.
- Local JSON persistence is intended for prototype demonstration, not production-scale concurrency.

## 16. Production Roadmap

Future development would include:

- SIP and telephony integration.
- Distributed outbound call scheduling.
- Consent and calling-policy enforcement.
- Live distributor inventory integration.
- OMS and CRM connectivity.
- Automatic callback execution.
- Human-agent escalation.
- Transactional database storage.
- Concurrent inventory reservation.
- Monitoring, retry mechanisms and failure recovery.
- Controlled commercial pilot and impact measurement.

## Submission presentations

- [Solution presentation (PDF)](submission/Marico-Solution-Presentation.pdf) · [PowerPoint](submission/Marico-Solution-Presentation.pptx)
- [Scalability approach (PDF)](submission/Marico-Scalability-Approach.pdf) · [PowerPoint](submission/Marico-Scalability-Approach.pptx)

The proposed scale-out approach queues eligible retailers and uses parallel voice workers with provider and spend limits. Two overlapping offline workflows kept separate cart and language state, and two concurrent LiveKit rooms carried test-tone audio. Live capacity remains to be measured. See the [production roadmap](PRODUCTION_ROADMAP.md) and [test report](TEST_REPORT.md).

## 17. Business Impact Measurement

The prototype tracks measurable operational and commercial indicators, including order conversion, average order value, cross-sell attributed value and call outcomes.

These simulation metrics demonstrate measurement capabilities. They do not establish actual sales uplift, cost savings or production-scale performance.

## 18. Project Status

Functional MVP with deterministic business tools, multilingual voice integration, local business record persistence, analytics and an operational dashboard.

Developed for the Marico AI-Powered General Trade Telecalling Build Challenge.
## Browser simulation for the jury

Use Windows PowerShell with Python 3.11 and the dependencies installed in .venv. Set local LiveKit and Sarvam credentials using the variables in .env.example. Keep that configuration in your local .env.

Run `./start_browser_demo.ps1`, then open http://localhost:8765. Under Retailer Profiles, select an eligible synthetic retailer and choose Start simulated call. Enter the one-call access code shown by the launcher, connect the microphone, and review the results in Call History. The speaker check plays a diagnostic tone without using Sarvam. Voice conversations use Sarvam credits.

Example: select R002, ask for two 1-litre packs of Saffola Active, change the quantity, and confirm only after hearing the updated readback. Use the Callbacks page to view a draft from an interrupted call.

The offline test scripts were archived before submission. TEST_REPORT.md preserves the test evidence and how to use the archive. The application runs independently of the archived scripts.


## Run a retailer campaign

On the Streamlit dashboard, open **Campaigns**, select a distributor group and choose **All eligible retailers** or enter a **Custom count**, and choose **Run simulated campaign**. The runner selects eligible retailers and processes a scripted interaction for each retailer before moving to the next. The queue shows start and end times, outcomes, and the simulated order value.

The starter scenarios use the existing order, stock, callback and draft-recovery tools. Campaigns are self-contained under `outputs/campaigns/<id>`. The browser audio demo remains available separately under Retailer Profiles. Campaign mode uses no phone calls, microphone, or Sarvam credits.


Dropped campaign calls go to the front of the retry queue. Busy lines wait for at least one other attempt when possible, then move ahead of untouched retailers. Busy lines get one retry. No-answer and network failures get at most three total attempts, including the first call. An agreed callback keeps its scheduled time.


After three unsuccessful no-answer or network attempts, the campaign records one follow-up with the reason and a suggested time. Pending order decisions can be deferred without exhausting the retry limit. Suggestions start at least 30 minutes later, within the retailer's preferred calling window where available. The dashboard shows agreed callbacks separately. Refusals and opt-outs do not start a retry.
