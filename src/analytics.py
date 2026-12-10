import json

from pathlib import Path
from collections import Counter


CALLS_FOLDER = Path("outputs/calls")


def load_calls():

    calls = []

    if not CALLS_FOLDER.exists():
        return calls

    for file in sorted(CALLS_FOLDER.glob("*.json")):

        try:

            with open(file, "r", encoding="utf-8") as f:

                call = json.load(f)

            if (
                isinstance(call, dict)
                and call.get("call_id")
                and call.get("environment") == "simulation"
            ):

                calls.append(call)

        except (OSError, ValueError) as error:

            print(f"[SKIPPED FILE] {file}: {error}")

    unique_calls = {
        call["call_id"]: call
        for call in calls
    }

    return list(unique_calls.values())


def percentage(numerator, denominator):

    if denominator == 0:
        return None

    return round(
        numerator * 100 / denominator,
        2
    )


def get_offer_count(call):

    # New multiple-offer records

    if "cross_sell_offer_count" in call:

        return call["cross_sell_offer_count"]

    # Backward compatibility with old records

    return int(
        bool(call.get("cross_sell_offered"))
    )


def get_acceptance_count(call):

    # New multiple-offer records

    if "cross_sell_accepted_count" in call:

        return call["cross_sell_accepted_count"]

    # Backward compatibility with old records

    return int(
        bool(call.get("cross_sell_offered"))
        and call.get("cross_sell_accepted") is True
    )


def calculate_metrics(calls):

    total_calls = len(calls)

    completed_calls = sum(
        call.get("termination_status") == "COMPLETED"
        for call in calls
    )

    incomplete_calls = sum(
        call.get("termination_status") == "INCOMPLETE"
        for call in calls
    )

    failed_calls = sum(
        call.get("termination_status") == "FAILED"
        for call in calls
    )

    confirmed_orders = [

        call for call in calls

        if call.get("order_confirmed") is True
    ]

    total_orders = len(confirmed_orders)

    total_order_value = sum(
        call.get("order_value_inr", 0)
        for call in confirmed_orders
    )

    total_duration = sum(
        call.get("duration_seconds", 0)
        for call in calls
    )

    callback_calls = sum(
        call.get("callback_count", 0) > 0
        for call in calls
    )

    complaint_calls = sum(
        call.get("complaint_count", 0) > 0
        for call in calls
    )

    total_callbacks = sum(
        call.get("callback_count", 0)
        for call in calls
    )

    total_complaints = sum(
        call.get("complaint_count", 0)
        for call in calls
    )


    # Cross-selling: call-level metrics

    cross_sell_attempts = sum(
        call.get("cross_sell_attempted") is True
        for call in calls
    )

    cross_sell_offer_calls = sum(
        get_offer_count(call) > 0
        for call in calls
    )

    cross_sell_accepted_calls = sum(
        get_acceptance_count(call) > 0
        for call in calls
    )


    # Cross-selling: offer-level metrics

    total_cross_sell_offers = sum(
        get_offer_count(call)
        for call in calls
    )

    total_cross_sell_acceptances = sum(
        get_acceptance_count(call)
        for call in calls
    )

    cross_sell_confirmed_orders = sum(
        call.get("cross_sell_revenue_inr", 0) > 0
        for call in confirmed_orders
    )

    cross_sell_value = sum(
        call.get("cross_sell_revenue_inr", 0)
        for call in confirmed_orders
    )

    primary_order_value = (
        total_order_value - cross_sell_value
    )


    # Language metrics

    language_switch_calls = sum(
        call.get("language_switch_count", 0) > 0
        for call in calls
    )

    total_language_switches = sum(
        call.get("language_switch_count", 0)
        for call in calls
    )

    unique_retailers = len({

        call["retailer_id"]

        for call in calls

        if call.get("retailer_id")
    })

    outcomes = Counter(
        call.get("outcome", "UNKNOWN")
        for call in calls
    )


    return {

        "environment": "simulation",

        "total_calls": total_calls,

        "unique_retailers": unique_retailers,

        "completed_calls": completed_calls,

        "incomplete_calls": incomplete_calls,

        "failed_calls": failed_calls,

        "completion_rate_percent":
            percentage(completed_calls, total_calls),

        "confirmed_orders": total_orders,

        "order_conversion_rate_percent":
            percentage(total_orders, total_calls),

        "total_order_value_inr":
            round(total_order_value, 2),

        "average_order_value_inr": (
            round(total_order_value / total_orders, 2)
            if total_orders else None
        ),

        "average_call_duration_seconds": (
            round(total_duration / total_calls, 2)
            if total_calls else None
        ),

        "callback_calls": callback_calls,

        "total_callbacks": total_callbacks,

        "callback_rate_percent":
            percentage(callback_calls, total_calls),

        "complaint_calls": complaint_calls,

        "total_complaints": total_complaints,

        "complaint_rate_percent":
            percentage(complaint_calls, total_calls),


        # Existing fields for compatibility

        "cross_sell_attempts": cross_sell_attempts,

        "cross_sell_offers": cross_sell_offer_calls,

        "cross_sell_acceptances":
            cross_sell_accepted_calls,

        "cross_sell_offer_rate_percent":
            percentage(
                cross_sell_offer_calls,
                total_calls
            ),

        "cross_sell_acceptance_rate_percent":
            percentage(
                cross_sell_accepted_calls,
                cross_sell_offer_calls
            ),


        # Explicit call-level metrics

        "cross_sell_offer_calls":
            cross_sell_offer_calls,

        "cross_sell_accepted_calls":
            cross_sell_accepted_calls,

        "cross_sell_call_acceptance_rate_percent":
            percentage(
                cross_sell_accepted_calls,
                cross_sell_offer_calls
            ),


        # New offer-level metrics

        "total_cross_sell_offers":
            total_cross_sell_offers,

        "total_cross_sell_acceptances":
            total_cross_sell_acceptances,

        "cross_sell_offer_acceptance_rate_percent":
            percentage(
                total_cross_sell_acceptances,
                total_cross_sell_offers
            ),

        "average_offers_per_cross_sell_call": (
            round(
                total_cross_sell_offers
                / cross_sell_offer_calls,
                2
            )
            if cross_sell_offer_calls else None
        ),


        # Commercial metrics

        "cross_sell_confirmed_orders":
            cross_sell_confirmed_orders,

        "cross_sell_attributed_value_inr":
            round(cross_sell_value, 2),

        "primary_order_value_inr":
            round(primary_order_value, 2),

        "cross_sell_order_value_share_percent":
            percentage(
                cross_sell_value,
                total_order_value
            ),

        "cross_sell_value_relative_to_primary_percent":
            percentage(
                cross_sell_value,
                primary_order_value
            ),


        # Language metrics

        "language_switch_calls":
            language_switch_calls,

        "total_language_switches":
            total_language_switches,

        "language_switch_rate_percent":
            percentage(
                language_switch_calls,
                total_calls
            ),

        "outcome_distribution":
            dict(outcomes)
    }


def language_breakdown(calls):

    languages = sorted({

        call.get("preferred_language", "Unknown")

        for call in calls
    })

    results = []

    for language in languages:

        language_calls = [

            call for call in calls

            if call.get(
                "preferred_language",
                "Unknown"
            ) == language
        ]

        metrics = calculate_metrics(language_calls)

        results.append({

            "language": language,

            "total_calls":
                metrics["total_calls"],

            "confirmed_orders":
                metrics["confirmed_orders"],

            "conversion_rate_percent":
                metrics["order_conversion_rate_percent"],

            "order_value_inr":
                metrics["total_order_value_inr"],

            "average_duration_seconds":
                metrics["average_call_duration_seconds"],

            "language_switches":
                metrics["total_language_switches"],

            "cross_sell_offers":
                metrics["total_cross_sell_offers"],

            "cross_sell_acceptances":
                metrics["total_cross_sell_acceptances"],

            "cross_sell_attributed_value_inr":
                metrics["cross_sell_attributed_value_inr"]
        })

    return results


def generate_report():

    calls = load_calls()

    return {

        "summary": calculate_metrics(calls),

        "language_breakdown":
            language_breakdown(calls)
    }


if __name__ == "__main__":

    print(

        json.dumps(
            generate_report(),
            indent=4,
            ensure_ascii=False
        )
    )