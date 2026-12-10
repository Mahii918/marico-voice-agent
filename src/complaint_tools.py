import json

from livekit.agents import function_tool

from complaints import create_complaint
from retailer import can_call


def build_complaint_tools(retailer_id, tracker=None):

    recorded_complaints = {}

    @function_tool
    async def register_complaint(
        category: str,
        description: str,
        product_details: str,
        order_reference: str
    ) -> str:
        """
        Register a retailer complaint for human review.

        Call only after collecting relevant details,
        summarizing the complaint and receiving
        retailer confirmation.

        Args:
            category: One of incorrect_order,
                missing_products, damaged_products,
                billing_issue, product_quality,
                delayed_delivery, other.

            description: Clear factual description
                of the retailer's complaint.

            product_details: Product name, pack size
                and relevant quantities.
                Use Not provided if unknown.

            order_reference: Previous order or
                invoice reference if available.
                Use Not provided otherwise.
        """

        print(
            "\n[TOOL CALLED] register_complaint:",
            category
        )

        # Block complaints through unauthorized
        # outbound call workflows.

        if not can_call(retailer_id):

            return json.dumps({

                "status": "Failed",

                "reason":
                    "Retailer is not eligible for outbound calls"

            }, ensure_ascii=False)

        complaint_key = (

            category.strip().lower(),

            description.strip().lower(),

            product_details.strip().lower(),

            order_reference.strip().lower()

        )

        if complaint_key in recorded_complaints:

            return json.dumps({

                "status": "Already recorded",

                "complaint":
                    recorded_complaints[complaint_key]

            }, ensure_ascii=False)

        result = create_complaint(

            retailer_id=retailer_id,

            category=category,

            description=description,

            product_details=product_details,

            order_reference=order_reference

        )

        if result.get("status") == "Open":

            recorded_complaints[complaint_key] = result

            if tracker is not None:

                tracker.record_complaint(result)

        return json.dumps(
            result,
            ensure_ascii=False
        )


    return [register_complaint]