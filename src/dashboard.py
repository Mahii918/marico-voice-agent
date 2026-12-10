import json

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from browser_demo import render_call_button
from callback import unresolved_order_follow_up
from campaign_dashboard import render_campaign_page

from analytics import (
    load_calls,
    calculate_metrics,
    language_breakdown,
    get_offer_count,
    get_acceptance_count
)

from load_data import (
    retailers,
    preferences,
    products,
    purchase_history,
    inventory
)


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Marico AI Sales Assistant",
    page_icon="📞",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# CUSTOM STYLING
# ==========================================

st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}

[data-testid="stMetric"] {
    border: 1px solid rgba(128,128,128,0.25);
    padding: 18px;
    border-radius: 12px;
}

[data-testid="stMetricValue"] {
    font-size: 28px;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def load_records(folder):

    records = []

    folder = Path(folder)

    if not folder.exists():
        return records

    for file in folder.glob("*.json"):

        try:

            with open(
                file,
                "r",
                encoding="utf-8"
            ) as f:

                record = json.load(f)

            if isinstance(record, dict):
                records.append(record)

        except (OSError, ValueError):

            continue

    return records


def currency(value):

    if value is None:
        return "N/A"

    return f"₹{value:,.2f}"


def percent(value):

    if value is None:
        return "N/A"

    return f"{value:.2f}%"


def duration(value):

    if value is None:
        return "N/A"

    return f"{value:.1f} sec"


def readable(value):

    return str(value).replace("_", " ").title()


IST = ZoneInfo("Asia/Kolkata")
DISPLAY_TIMESTAMPS = {"offered_at", "scheduled_callback", "latest_call_start", "suggested_callback_at"}


def parse_timestamp(value, *, assume_ist=False):
    if not isinstance(value, str):
        return None

    try:
        timestamp = datetime.fromisoformat(value)
        if timestamp.tzinfo is None:
            if not assume_ist:
                return None
            timestamp = timestamp.replace(tzinfo=IST)
        return timestamp.astimezone(IST)
    except (ValueError, OverflowError):
        return None


def format_timestamp(value, *, assume_ist=False):
    timestamp = parse_timestamp(value, assume_ist=assume_ist)
    if timestamp is None:
        return "Not recorded"
    return timestamp.strftime("%d %b %Y, %I:%M %p IST")


def format_order_timestamp(value):
    timestamp = parse_timestamp(value)
    if timestamp is None and parse_timestamp(value, assume_ist=True):
        return datetime.fromisoformat(value).strftime(
            "%d %b %Y, %I:%M %p (timezone unknown)"
        )
    return format_timestamp(value)


def show_table(records, columns):

    if not records:

        st.info("No records available.")

        return

    df = pd.DataFrame(records)

    available_columns = [

        column

        for column in columns

        if column in df.columns

    ]

    if not available_columns:

        st.info("No displayable fields available.")

        return

    df = df[available_columns].copy()
    for column in DISPLAY_TIMESTAMPS.intersection(available_columns):
        df[column] = df[column].map(format_timestamp)

    df.columns = [

        readable(column)

        for column in df.columns

    ]

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )


def show_metrics(items, columns=3):

    layout = st.columns(columns)

    for i, (label, value) in enumerate(items):

        layout[i % columns].metric(
            label,
            value
        )


def filter_records(records, retailer_id):

    if retailer_id == "All retailers":
        return records

    return [

        record

        for record in records

        if record.get("retailer_id") == retailer_id

    ]


# ==========================================
# LOAD SAVED RECORDS
# ==========================================

all_calls = load_calls()

all_orders = load_records("outputs/orders")

all_callbacks = load_records("outputs/callbacks")

all_complaints = load_records("outputs/complaints")


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("Marico")

st.sidebar.caption(
    "AI-Powered General Trade Telecalling"
)

st.sidebar.divider()

page = st.sidebar.radio(

    "Navigation",

    [

        "Overview",

        "Retailer Profiles",
        "Campaigns",

        "Orders",

        "Cross-Selling",

        "Callbacks",

        "Complaints",

        "Call History"

    ]

)

st.sidebar.divider()

retailer_options = [

    "All retailers"

] + sorted(

    retailers["Retailer_ID"].astype(str).tolist()

)

selected_retailer = st.sidebar.selectbox(

    "Filter by retailer",

    retailer_options

)

if st.sidebar.button(
    "Refresh dashboard",
    use_container_width=True
):

    st.rerun()


st.sidebar.divider()

st.sidebar.info(

    "Simulation environment\n\n"

    "Synthetic retailer data and locally "

    "recorded voice-agent outcomes."

)

st.sidebar.caption(
    "Read-only dashboard · No AI API calls"
)


# ==========================================
# APPLY FILTERS
# ==========================================

calls = filter_records(
    all_calls,
    selected_retailer
)

orders = filter_records(
    all_orders,
    selected_retailer
)

callbacks = filter_records(
    all_callbacks,
    selected_retailer
)

complaints = filter_records(
    all_complaints,
    selected_retailer
)

metrics = calculate_metrics(calls)


# ==========================================
# MAIN HEADER
# ==========================================

st.title("Marico AI Sales Assistant")

st.caption(
    "General Trade · Intelligent Telecalling "
    "and Business Operations"
)

st.divider()


# ==========================================
# OVERVIEW PAGE
# ==========================================

if page == "Overview":

    st.header("Business Overview")

    st.caption(
        "Metrics calculated from finalized "
        "simulated call records."
    )

    show_metrics([

        (
            "Total Calls",
            metrics["total_calls"]
        ),

        (
            "Confirmed Orders",
            metrics["confirmed_orders"]
        ),

        (
            "Total Order Value",
            currency(
                metrics["total_order_value_inr"]
            )
        )

    ])

    show_metrics([

        (
            "Order Conversion",
            percent(
                metrics["order_conversion_rate_percent"]
            )
        ),

        (
            "Average Order Value",
            currency(
                metrics["average_order_value_inr"]
            )
        ),

        (
            "Call Completion",
            percent(
                metrics["completion_rate_percent"]
            )
        )

    ])

    show_metrics([

        (
            "Unique Retailers",
            metrics["unique_retailers"]
        ),

        (
            "Average Call Duration",
            duration(
                metrics["average_call_duration_seconds"]
            )
        ),

        (
            "Language Switches",
            metrics["total_language_switches"]
        )

    ])

    st.divider()

    left, right = st.columns(2)

    with left:

        st.subheader("Call Outcomes")

        outcomes = metrics["outcome_distribution"]

        if outcomes:

            outcome_df = pd.DataFrame({

                "Outcome": [

                    readable(key)

                    for key in outcomes.keys()

                ],

                "Calls": list(outcomes.values())

            })

            st.bar_chart(
                outcome_df.set_index("Outcome")
            )

        else:

            st.info("No completed call records available.")

    with right:

        st.subheader("Call Termination")

        termination_df = pd.DataFrame({

            "Status": [

                "Completed",

                "Incomplete",

                "Failed"

            ],

            "Calls": [

                metrics["completed_calls"],

                metrics["incomplete_calls"],

                metrics["failed_calls"]

            ]

        })

        st.bar_chart(
            termination_df.set_index("Status")
        )

    st.divider()

    st.subheader("Cross-Selling Summary")

    show_metrics([

        (
            "Recorded Offers",
            metrics["total_cross_sell_offers"]
        ),

        (
            "Accepted Offers",
            metrics["total_cross_sell_acceptances"]
        ),

        (
            "Attributed Order Value",
            currency(
                metrics["cross_sell_attributed_value_inr"]
            )
        )

    ])

    st.divider()

    st.subheader("Service Operations")

    show_metrics([

        (
            "Callback Requests",
            metrics["total_callbacks"]
        ),

        (
            "Complaints Registered",
            metrics["total_complaints"]
        ),

        (
            "Calls With Language Switch",
            percent(
                metrics["language_switch_rate_percent"]
            )
        )

    ])

    st.divider()

    st.subheader("Performance by Preferred Language")

    show_table(

        language_breakdown(calls),

        [

            "language",

            "total_calls",

            "confirmed_orders",

            "conversion_rate_percent",

            "order_value_inr",

            "average_duration_seconds",

            "language_switches"

        ]

    )

    st.caption(
        "Simulation metrics are not evidence of "
        "actual commercial uplift or production performance."
    )


# ==========================================
# RETAILER PROFILES PAGE
# ==========================================

elif page == "Campaigns":
    render_campaign_page()


elif page == "Retailer Profiles":

    st.header("Retailer Intelligence")

    profile_options = sorted(

        retailers["Retailer_ID"].astype(str).tolist()

    )

    default_index = 0

    if selected_retailer in profile_options:

        default_index = profile_options.index(
            selected_retailer
        )

    elif "R002" in profile_options:

        default_index = profile_options.index("R002")

    retailer_id = st.selectbox(

        "Select retailer profile",

        profile_options,

        index=default_index

    )

    retailer = retailers[

        retailers["Retailer_ID"] == retailer_id

    ].iloc[0]

    preference_rows = preferences[

        preferences["Retailer_ID"] == retailer_id

    ]

    preference = (

        preference_rows.iloc[0]

        if not preference_rows.empty

        else {}

    )

    st.subheader(retailer["Retailer_Name"])

    st.caption(

        f"{retailer['City']}, "

        f"{retailer['State']}"

    )

    dnc = str(

        preference.get("Do_Not_Call_Flag", "")

    ).strip().lower()

    if dnc == "yes":

        st.error(
            "Do Not Call — outbound calls prohibited."
        )

    elif dnc == "no":

        st.success(
            "Eligible under the Do Not Call flag."
        )

    else:

        st.warning(
            "Calling eligibility could not be established."
        )

    show_metrics([

        (
            "Preferred Language",
            retailer["Preferred_Language"]
        ),

        (
            "Distributor",
            retailer["Distributor_ID"]
        ),

        (
            "Outlet Type",
            retailer["Outlet_Type"]
        )

    ])

    st.divider()

    render_call_button(retailer_id, load_records("outputs/callbacks"))

    st.subheader("Retailer Preferences")

    left, right = st.columns(2)

    with left:

        st.write(

            "**Preferred brands:**",

            preference.get(
                "Preferred_Brands",
                "Not available"
            )

        )

        st.write(

            "**Calling window:**",

            preference.get(
                "Preferred_Calling_Window",
                "Not available"
            )

        )

        st.write(

            "**Purchase frequency (days):**",

            preference.get(
                "Purchase_Frequency_Days",
                "Not available"
            )

        )

    with right:

        st.write(

            "**Retailer segment:**",

            retailer["Retailer_Segment"]

        )

        st.write(

            "**Typical order value:**",

            preference.get(
                "Typical_Order_Value_INR",
                "Not available"
            )

        )

        st.write(

            "**Cross-sell opportunity:**",

            preference.get(
                "Cross_Sell_Opportunity",
                "Not available"
            )

        )

    st.divider()

    st.subheader("Purchase History")

    history = purchase_history[

        purchase_history["Retailer_ID"] == retailer_id

    ].copy()

    history = history.merge(

        products[[

            "SKU_ID",

            "Product_Name",

            "Pack_Size"

        ]],

        on="SKU_ID",

        how="left"

    )

    if "Order_Date" in history.columns:

        history = history.sort_values(

            "Order_Date",

            ascending=False

        )

    show_table(

        history.to_dict("records"),

        [

            "Order_Date",

            "Product_Name",

            "Pack_Size",

            "Last_Order_Quantity_Units",

            "Average_Monthly_Quantity_Units",

            "Days_Since_Last_Order"

        ]

    )

    st.divider()

    st.subheader("Mapped Distributor Inventory")

    distributor_stock = inventory[

        inventory["Distributor_ID"] ==

        retailer["Distributor_ID"]

    ].copy()

    distributor_stock = distributor_stock.merge(

        products[[

            "SKU_ID",

            "Product_Name",

            "Pack_Size",

            "Selling_Unit",

            "Distributor_Billing_Price_INR"

        ]],

        on="SKU_ID",

        how="left"

    )

    show_table(

        distributor_stock.to_dict("records"),

        [

            "SKU_ID",

            "Product_Name",

            "Pack_Size",

            "Selling_Unit",

            "Available_Stock_Units",

            "Stock_Status",

            "Distributor_Billing_Price_INR"

        ]

    )

    st.caption(
        "Inventory is based on the supplied synthetic "
        "dataset, not a live distributor system."
    )


# ==========================================
# ORDERS PAGE
# ==========================================

elif page == "Orders":

    st.header("Confirmed Orders")

    confirmed = [

        order

        for order in orders

        if order.get("status") == "Confirmed"

    ]

    confirmed.sort(

        key=lambda order: order.get("created_at", ""),

        reverse=True

    )

    total_value = sum(

        order.get("total_amount", 0)

        for order in confirmed

    )

    show_metrics([

        (
            "Saved Orders",
            len(confirmed)
        ),

        (
            "Total Saved Order Value",
            currency(total_value)
        ),

        (
            "Average Saved Order Value",
            currency(

                total_value / len(confirmed)

                if confirmed else None

            )
        )

    ])

    st.caption(
        "Includes saved simulated orders, including "
        "orders created before call tracking was introduced."
    )

    st.divider()

    if not confirmed:

        st.info("No confirmed orders available.")

    for order in confirmed:

        label = (

            f"{order.get('retailer_name', 'Retailer')}"

            f" | {currency(order.get('total_amount', 0))}"

            f" | {format_order_timestamp(order.get('created_at'))}"

        )

        with st.expander(label):

            st.write(

                "**Order ID:**",

                order.get("order_id")

            )

            st.write(

                "**Distributor:**",

                order.get("distributor_id")

            )

            show_table(

                order.get("items", []),

                [

                    "product",

                    "pack_size",

                    "selling_unit",

                    "quantity",

                    "unit_price",

                    "total_amount"

                ]

            )

            st.metric(

                "Confirmed Order Value",

                currency(order.get("total_amount", 0))

            )

            st.success(
                "Order recorded in simulation."
            )

            st.download_button(

                "Download order JSON",

                data=json.dumps(
                    order,
                    indent=4,
                    ensure_ascii=False
                ),

                file_name=(
                    f"{order.get('order_id')}.json"
                ),

                mime="application/json",

                key=f"order_{order.get('order_id')}"

            )


# ==========================================
# CROSS-SELLING PAGE
# ==========================================

elif page == "Cross-Selling":

    st.header("Cross-Selling Intelligence")

    show_metrics([

        (
            "Recommendation Attempts",
            metrics["cross_sell_attempts"]
        ),

        (
            "Calls With Recorded Offers",
            metrics["cross_sell_offer_calls"]
        ),

        (
            "Calls With Accepted Offers",
            metrics["cross_sell_accepted_calls"]
        )

    ])

    show_metrics([

        (
            "Total Recorded Offers",
            metrics["total_cross_sell_offers"]
        ),

        (
            "Total Accepted Offers",
            metrics["total_cross_sell_acceptances"]
        ),

        (
            "Offer Acceptance Rate",
            percent(
                metrics[
                    "cross_sell_offer_acceptance_rate_percent"
                ]
            )
        )

    ])

    st.divider()

    st.subheader("Commercial Contribution")

    show_metrics([

        (
            "Primary Order Value",
            currency(
                metrics["primary_order_value_inr"]
            )
        ),

        (
            "Cross-Sell Attributed Value",
            currency(
                metrics["cross_sell_attributed_value_inr"]
            )
        ),

        (
            "Cross-Sell Share of Order Value",
            percent(
                metrics["cross_sell_order_value_share_percent"]
            )
        )

    ])

    value_df = pd.DataFrame({

        "Source": [

            "Primary Orders",

            "Cross-Sell Attributed"

        ],

        "Order Value (INR)": [

            metrics["primary_order_value_inr"],

            metrics["cross_sell_attributed_value_inr"]

        ]

    })

    st.bar_chart(
        value_df.set_index("Source")
    )

    st.caption(
        "Attributed value represents accepted recommended "
        "products retained in confirmed orders. It does not "
        "establish causal sales uplift."
    )

    st.divider()

    st.subheader("Cross-Sell Offer History")

    offer_records = []

    for call in calls:

        offers = call.get("cross_sell_offers")

        if offers is None:

            legacy_offer = call.get(
                "cross_sell_offered"
            )

            offers = []

            if isinstance(legacy_offer, dict):

                offers.append({

                    **legacy_offer,

                    "accepted": call.get(
                        "cross_sell_accepted",
                        False
                    )

                })

        for offer in offers:

            offer_records.append({

                "retailer": call.get("retailer_name"),

                "call_id": call.get("call_id"),

                "product": offer.get("product"),

                "sku_id": offer.get("sku_id"),

                "accepted": offer.get("accepted", False),

                "offered_at": offer.get("offered_at")

            })

    show_table(

        offer_records,

        [

            "retailer",

            "product",

            "sku_id",

            "accepted",

            "offered_at",

            "call_id"

        ]

    )

    st.caption(
        "Offers are recorded immediately before speech. "
        "An interrupted offer may not have been fully heard."
    )


# ==========================================
# CALLBACKS PAGE
# ==========================================

elif page == "Callbacks":

    st.header("Callback Management")

    scheduled = sum(

        callback.get("status") == "Scheduled"
        and callback.get("execution_status") not in {"Closed", "Declined"}

        for callback in callbacks

    )

    pending = sum(

        callback.get("execution_status") == "Pending"

        for callback in callbacks

    )

    show_metrics([

        ("Total Requests", len(callbacks)),

        ("Scheduled", scheduled),

        ("Pending Execution", pending),
        ("Order Confirmations", sum(unresolved_order_follow_up(callback) for callback in callbacks)),
        ("Needs Scheduling", sum(
            callback.get("status") == "Needs scheduling" for callback in callbacks
        ))

    ])

    st.divider()

    latest_call_by_retailer = {}
    for call in load_records("outputs/calls"):
        retailer_id = call.get("retailer_id")
        started_at = parse_timestamp(call.get("started_at"))
        if not retailer_id or started_at is None:
            continue
        previous = latest_call_by_retailer.get(retailer_id)
        if previous is None or started_at > previous:
            latest_call_by_retailer[retailer_id] = started_at

    callback_rows = []
    queue_now = datetime.now(ZoneInfo("Asia/Kolkata"))
    for callback in callbacks:
        scheduled = callback.get("callback_datetime")
        if parse_timestamp(scheduled, assume_ist=True) is None:
            scheduled = f"{callback.get('callback_date', '')}T{callback.get('callback_time', '')}"
        scheduled = parse_timestamp(scheduled, assume_ist=True)
        latest = latest_call_by_retailer.get(callback.get("retailer_id"))
        draft_pending = unresolved_order_follow_up(callback)
        execution_status = callback.get("execution_status")
        if callback.get("draft_order") and not draft_pending and execution_status not in {"Declined", "Closed"}:
            execution_status = "Confirmed"
        queue_rank, priority = 2, "Standard"
        if scheduled and scheduled <= queue_now and execution_status == "Pending":
            queue_rank, priority = 0, "Due now"
        elif draft_pending and scheduled is None:
            queue_rank, priority = 1, "High"
        callback_rows.append({
            **callback,
            "execution_status": execution_status,
            "queue_rank": queue_rank,
            "priority": priority,
            "scheduled_callback": scheduled.isoformat() if scheduled else None,
            "latest_call_start": latest.isoformat() if latest else None,
        })

    callback_rows.sort(
        key=lambda row: (
            row["queue_rank"],
            row["scheduled_callback"] or str(row.get("suggested_callback_at") or "9999"),
        )
    )

    show_table(

        callback_rows,

        [

            "retailer_name",

            "preferred_language",

            "scheduled_callback",
            "priority",
            "suggested_callback_at",

            "latest_call_start",

            "reason",

            "status",

            "execution_status"

        ]

    )

    for callback in callbacks:
        if unresolved_order_follow_up(callback):
            draft = callback["draft_order"]
            with st.expander(f"{callback['retailer_name']} · Unconfirmed order"):
                show_table(draft["items"], [
                    "product", "pack_size", "quantity", "selling_unit", "total_amount",
                ])
                st.write("Draft total", currency(draft["total_amount"]))
                st.caption("To resume this draft, select it under Call purpose in Retailer Profiles.")



    st.info(
        "Callback requests are recorded locally. "
        "Automatic outbound redialing is not connected."
    )


# ==========================================
# COMPLAINTS PAGE
# ==========================================

elif page == "Complaints":

    st.header("Complaint Management")

    urgent = sum(

        complaint.get("priority") == "Urgent"

        for complaint in complaints

    )

    high = sum(

        complaint.get("priority") == "High"

        for complaint in complaints

    )

    pending = sum(

        complaint.get("escalation_status") == "Pending"

        for complaint in complaints

    )

    show_metrics([

        ("Total Complaints", len(complaints)),

        ("Urgent Priority", urgent),

        ("High Priority", high),

        ("Pending Escalation", pending)

    ], columns=4)

    st.divider()

    priority_order = {

        "Urgent": 0,

        "High": 1,

        "Medium": 2,

        "Low": 3

    }

    complaints.sort(

        key=lambda item: priority_order.get(

            item.get("priority"),

            4

        )

    )

    if not complaints:

        st.info("No complaints available.")

    for complaint in complaints:

        label = (

            f"{complaint.get('priority', 'Unknown')}"

            f" | {complaint.get('retailer_name', '')}"

            f" | {readable(complaint.get('category', ''))}"

        )

        with st.expander(label):

            if complaint.get("priority") == "Urgent":

                st.error("Urgent human review required.")

            elif complaint.get("priority") == "High":

                st.warning("High-priority complaint.")

            st.write(

                "**Complaint:**",

                complaint.get("description")

            )

            st.write(

                "**Product details:**",

                complaint.get("product_details")

            )

            st.write(

                "**Order reference:**",

                complaint.get("order_reference")

            )

            st.write(

                "**Assigned team:**",

                complaint.get("assigned_team")

            )

            st.write(

                "**Status:**",

                complaint.get("status")

            )

            st.write(

                "**Escalation status:**",

                complaint.get("escalation_status")

            )

            st.write(

                "**Created at:**",

                format_timestamp(complaint.get("created_at"))

            )

            st.caption(

                f"Complaint ID: "

                f"{complaint.get('complaint_id')}"

            )

    st.info(
        "Team assignment is generated by business rules. "
        "Actual ticket delivery and resolution require "
        "production CRM integration."
    )


# ==========================================
# CALL HISTORY PAGE
# ==========================================

elif page == "Call History":

    st.header("Call History and Audit Trail")

    calls.sort(

        key=lambda call: call.get("started_at", ""),

        reverse=True

    )

    show_metrics([

        ("Total Calls", len(calls)),

        (
            "Completed",
            metrics["completed_calls"]
        ),

        (
            "Average Duration",
            duration(
                metrics["average_call_duration_seconds"]
            )
        )

    ])

    st.divider()

    outcome_options = ["All outcomes"] + sorted({

        call.get("outcome", "UNKNOWN")

        for call in calls

    })

    selected_outcome = st.selectbox(

        "Filter by call outcome",

        outcome_options

    )

    visible_calls = [

        call

        for call in calls

        if selected_outcome == "All outcomes"

        or call.get("outcome") == selected_outcome

    ]

    if not visible_calls:

        st.info("No matching call records.")

    for call in visible_calls:

        label = (

            f"{call.get('retailer_name', 'Retailer')}"

            f" | {readable(call.get('outcome', 'Unknown'))}"

            f" | {format_timestamp(call.get('started_at'))}"

        )

        with st.expander(label):

            show_metrics([

                (
                    "Order Value",
                    currency(
                        call.get("order_value_inr", 0)
                    )
                ),

                (
                    "Call Duration",
                    duration(
                        call.get("duration_seconds")
                    )
                ),

                (
                    "Language Switches",
                    call.get("language_switch_count", 0)
                )

            ])

            st.write(

                "**Preferred language:**",

                call.get("preferred_language")

            )

            st.write(

                "**Final language:**",

                call.get("final_language")

            )

            st.write(

                "**Termination status:**",

                call.get("termination_status")

            )

            st.write(

                "**Termination reason:**",

                call.get("termination_reason")

            )

            st.write(

                "**Cross-sell offers:**",

                get_offer_count(call)

            )

            st.write(

                "**Cross-sell acceptances:**",

                get_acceptance_count(call)

            )

            st.write(

                "**Callback requests:**",

                call.get("callback_count", 0)

            )

            st.write(

                "**Complaints:**",

                call.get("complaint_count", 0)

            )

            st.divider()

            st.subheader("Language Transitions")

            show_table(

                call.get("language_switches", []),

                [

                    "from",

                    "to",

                    "timestamp"

                ]

            )

            st.subheader("Event Timeline")

            for event in call.get("events", []):

                st.write(

                    f"**{readable(event.get('event_type', ''))}**"

                    f" — {format_timestamp(event.get('timestamp'))}"

                )

                if event.get("details"):

                    st.json(event["details"])

            st.download_button(

                "Download call record",

                data=json.dumps(

                    call,

                    indent=4,

                    ensure_ascii=False

                ),

                file_name=f"{call['call_id']}.json",

                mime="application/json",

                key=f"call_{call['call_id']}"

            )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "Marico Build Challenge | AI-Powered General Trade "
    "Telecalling | Prototype Simulation"
)