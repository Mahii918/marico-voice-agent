"""Streamlit view for a group of sequential, credit-free campaign attempts."""

from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from campaign import MAX_REACHABILITY_ATTEMPTS, eligible_profiles, list_campaigns, start_campaign

IST = ZoneInfo("Asia/Kolkata")


def attempt_time(value):
    if not value:
        return "—"
    timestamp = datetime.fromisoformat(value).astimezone(IST)
    return timestamp.strftime("%H:%M:%S.%f")[:-3]


def follow_up_time(attempt):
    agreed = attempt.get("agreed_callback_at")
    timestamp = agreed or attempt.get("suggested_callback_at")
    if not timestamp:
        return "—"
    local = datetime.fromisoformat(timestamp).astimezone(IST)
    label = "Agreed" if agreed else "Suggested"
    return f"{label}: {local:%d %b, %I:%M %p} IST"


def campaign_title(record):
    started = datetime.fromisoformat(record["created_at"]).astimezone(IST)
    distributor = record["distributor_id"] or "All distributors"
    retailers = len({row["retailer_id"] for row in record["attempts"]})
    return f"{started:%d %b, %I:%M:%S %p} · {distributor} · {retailers} retailers"


@st.fragment(run_every=2)
def render_campaign_runs():
    runs = list_campaigns()
    if not runs:
        st.info("Start a campaign to see the queue and its results.")
        return

    by_id = {run["campaign_id"]: run for run in runs}
    latest = st.session_state.get("latest_campaign")
    if latest in by_id:
        # Select the run created on this interaction, without overriding later choices.
        st.session_state["campaign_run"] = latest
        del st.session_state["latest_campaign"]
    selected = st.selectbox(
        "Campaign history", list(by_id), format_func=lambda key: campaign_title(by_id[key]),
        key="campaign_run",
    )
    run = by_id[selected]
    attempts = run["attempts"]
    finished = [row for row in attempts if row["status"] in {"Finished", "Failed", "Skipped"}]
    total = sum(row.get("order_value", 0) for row in attempts)
    count_labels = st.columns(4)
    count_labels[0].metric("Attempts processed", f"{len(finished)} / {len(attempts)}")
    count_labels[1].metric("Priority retries", sum(row.get("attempt_number", 1) > 1 for row in attempts))
    count_labels[2].metric("Confirmed orders", sum(row.get("order_confirmed", False) for row in attempts))
    count_labels[3].metric("Simulated order value", f"₹{total:,.2f}")
    st.progress(len(finished) / len(attempts), text=run["status"])
    if run.get("error"):
        st.error(run["error"])
    st.dataframe(
        [
            {
                "Queue": row["position"],
                "Attempt": row.get("attempt_number", 1),
                "Priority": row.get("priority", "Standard"),
                "Retry reason": row.get("retry_reason", "—"),
                "Retailer": f"{row['retailer_id']} · {row['retailer_name']}",
                "Language": row["language"],
                "Scenario": row["scenario"],
                "Start (IST)": attempt_time(row.get("started_at")),
                "End (IST)": attempt_time(row.get("ended_at")),
                "State": row["status"],
                "Outcome": row.get("outcome", "").replace("_", " ").title() or "—",
                "Details": row.get("detail", "—"),
                "Follow-up time": follow_up_time(row),
                "Follow-up reason": row.get("follow_up_reason") or "—",
            }
            for row in attempts
        ],
        width="stretch",
        hide_index=True,
    )


def render_campaign_page():
    st.header("Campaigns")
    st.caption(
        "Run scripted synthetic calls one at a time. Campaign records are stored separately "
        "from the voice call history. No microphone or Sarvam credits are used."
    )
    st.caption(
        f"No answer or a network issue gets up to {MAX_REACHABILITY_ATTEMPTS} total attempts. "
        "After the last unsuccessful attempt, the campaign suggests a later callback."
    )
    profiles = eligible_profiles()
    distributors = sorted({profile["Distributor_ID"] for profile in profiles})
    distributor = st.selectbox("Distributor group", [None, *distributors],
                               format_func=lambda value: value or "All distributors")
    size = st.radio(
        "Campaign size", ["All eligible retailers", "Custom count"], horizontal=True,
    )
    eligible_count = sum(
        distributor is None or profile["Distributor_ID"] == distributor for profile in profiles
    )
    st.caption(f"{eligible_count} eligible retailers. Do Not Call and unsupported languages are excluded.")
    retailer_count = None
    if size == "Custom count" and eligible_count:
        retailer_count = st.number_input(
            "Number of retailers", min_value=1, max_value=eligible_count, step=1, value=1,
            key=f"campaign_count_{distributor or 'all'}",
        )
    if not eligible_count:
        st.info("There are no eligible retailers in this group.")
    if st.button("Run simulated campaign", type="primary", disabled=eligible_count == 0):
        try:
            st.session_state["latest_campaign"] = start_campaign(retailer_count, distributor)
        except (OSError, ValueError) as error:
            st.error(f"Campaign could not start: {error}")

    render_campaign_runs()
