import json
import uuid

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from retailer import get_retailer


COMPLAINT_RULES = {

    "incorrect_order": {
        "priority": "High",
        "assigned_team": "Distributor Operations"
    },

    "missing_products": {
        "priority": "High",
        "assigned_team": "Distributor Operations"
    },

    "damaged_products": {
        "priority": "High",
        "assigned_team": "Quality Support"
    },

    "billing_issue": {
        "priority": "High",
        "assigned_team": "Finance Support"
    },

    "product_quality": {
        "priority": "Urgent",
        "assigned_team": "Quality Support"
    },

    "delayed_delivery": {
        "priority": "Medium",
        "assigned_team": "Logistics Support"
    },

    "other": {
        "priority": "Medium",
        "assigned_team": "Customer Support"
    }
}


def create_complaint(
    retailer_id,
    category,
    description,
    product_details,
    order_reference
):

    retailer = get_retailer(retailer_id)

    if retailer is None:

        return {
            "status": "Failed",
            "reason": "Retailer not found"
        }

    category = category.strip().lower()

    if category not in COMPLAINT_RULES:

        return {
            "status": "Failed",
            "reason": "Invalid complaint category",
            "allowed_categories": list(
                COMPLAINT_RULES.keys()
            )
        }

    description = description.strip()

    if not description:

        return {
            "status": "Failed",
            "reason": "Complaint description required"
        }

    rules = COMPLAINT_RULES[category]

    complaint_id = str(uuid.uuid4())

    complaint = {

        "complaint_id": complaint_id,

        "retailer_id": retailer_id,

        "retailer_name": retailer["Retailer_Name"],

        "distributor_id": retailer["Distributor_ID"],

        "preferred_language":
            retailer["Preferred_Language"],

        "category": category,

        "description": description,

        "product_details": (
            product_details.strip() or "Not provided"
        ),

        "order_reference": (
            order_reference.strip() or "Not provided"
        ),

        "priority": rules["priority"],

        "assigned_team": rules["assigned_team"],

        "requires_human_review": True,

        "status": "Open",

        "escalation_status": "Pending",

        "created_at": datetime.now(
            ZoneInfo("Asia/Kolkata")
        ).isoformat()

    }

    folder = Path("outputs/complaints")

    folder.mkdir(
        parents=True,
        exist_ok=True
    )

    file_path = folder / f"{complaint_id}.json"

    with open(
        file_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            complaint,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n[COMPLAINT SAVED]", complaint_id)

    print("[PRIORITY]", complaint["priority"])

    print(
        "[ASSIGNED TEAM]",
        complaint["assigned_team"]
    )

    return complaint


if __name__ == "__main__":

    result = create_complaint(

        retailer_id="R002",

        category="missing_products",

        description=(
            "Retailer reports ordering 10 pieces "
            "but receiving only 6 pieces."
        ),

        product_details=(
            "Parachute Coconut Oil 500 ml"
        ),

        order_reference="Not provided"

    )

    print(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        )
    )