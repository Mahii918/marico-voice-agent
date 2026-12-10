import json

from livekit.agents import function_tool

from load_data import products
from catalog import get_product, check_stock
from order import Order
from cross_sell import recommend_cross_sell


def build_tools(retailer_id, tracker=None):

    order = Order(retailer_id)
    unavailable_draft_items = []
    if tracker is not None:
        tracker.draft_cart = order
        if tracker.order_follow_up:
            draft = tracker.order_follow_up["draft_order"]
            order.order_id = draft["order_id"]
            for item in draft["items"]:
                result = order.add_item(item["sku_id"], item["quantity"])
                if not result["valid"]:
                    unavailable_draft_items.append({
                        "product": item["product"], "quantity": item["quantity"],
                        "reason": result["reason"],
                    })

    summary_ready = False

    cross_sell_used = False
    cross_sell_candidates = []

    offered_skus = set()

    max_cross_sell_offers = 3


    def response(data):

        return json.dumps(
            data,
            ensure_ascii=False
        )


    @function_tool
    async def list_products() -> str:
        """Retrieve complete product catalog with SKU IDs,
        product names, pack sizes and selling units.
        """

        print("\n[TOOL CALLED] list_products")

        return products[
            [
                "SKU_ID",
                "Product_Name",
                "Pack_Size",
                "Selling_Unit"
            ]
        ].to_json(
            orient="records",
            force_ascii=False
        )


    @function_tool
    async def get_product_details(
        sku_id: str
    ) -> str:
        """Retrieve product details, billing price,
        minimum order quantity and distributor stock.

        Args:
            sku_id: Exact product SKU ID.
        """

        sku_id = sku_id.strip().upper()

        print(
            "\n[TOOL CALLED] get_product_details:",
            sku_id
        )

        product = get_product(sku_id)

        if product is None:

            return response({
                "status": "error",
                "reason": "Product not found"
            })

        return response({

            "status": "success",

            "sku_id": sku_id,

            "product": str(
                product["Product_Name"]
            ),

            "pack_size": str(
                product["Pack_Size"]
            ),

            "selling_unit": str(
                product["Selling_Unit"]
            ),

            "unit_price_inr": float(
                product["Distributor_Billing_Price_INR"]
            ),

            "minimum_order_quantity": int(
                product["MOQ_Units"]
            ),

            "distributor_available_stock": int(
                check_stock(retailer_id, sku_id)
            )
        })


    @function_tool
    async def add_to_cart(
        sku_id: str,
        quantity: int,
        accepted_cross_sell: bool = False
    ) -> str:
        """Add a product after the retailer clearly
        requests its product, pack size and selling unit.

        Args:
            sku_id: Exact product SKU ID.
            quantity: Number of selling units.
            accepted_cross_sell: True only when the
                retailer explicitly accepts a recorded
                cross-sell offer. Otherwise False.
        """

        nonlocal summary_ready

        sku_id = sku_id.strip().upper()

        print(
            "\n[TOOL CALLED] add_to_cart:",
            sku_id,
            quantity
        )

        if order.confirmed:

            return response({
                "valid": False,
                "reason": "Order already confirmed"
            })

        if sku_id in order.items:

            return response({
                "valid": False,
                "reason": "Product already in cart",
                "current_quantity":
                    order.items[sku_id]["quantity"],
                "instruction":
                    "Use update_quantity to change total quantity"
            })

        if type(accepted_cross_sell) is not bool:
            return response({
                "valid": False,
                "reason": "Cross-sell acceptance must be a boolean"
            })

        if accepted_cross_sell and sku_id not in offered_skus:

            return response({
                "valid": False,
                "reason": "Cross-sell offer was not recorded",
                "instruction":
                    "Record the eligible offer before attributing acceptance"
            })

        result = order.add_item(
            sku_id,
            quantity
        )

        if result["valid"]:

            summary_ready = False
            if tracker is not None:
                tracker.draft_declined = False
                tracker.draft_cart_edited = True

            if (
                tracker is not None
                and accepted_cross_sell
                and sku_id in offered_skus
            ):

                tracker.record_cross_sell_acceptance(
                    sku_id
                )

        print("[CART]", order.get_summary())

        return response(result)


    @function_tool
    async def update_quantity(
        sku_id: str,
        quantity: int
    ) -> str:
        """Change the total quantity of an existing product.

        Args:
            sku_id: Exact SKU ID already in the order.
            quantity: New total quantity.
        """

        nonlocal summary_ready

        sku_id = sku_id.strip().upper()

        print(
            "\n[TOOL CALLED] update_quantity:",
            sku_id,
            quantity
        )

        if order.confirmed:

            return response({
                "valid": False,
                "reason": "Order already confirmed"
            })

        if sku_id not in order.items:

            return response({
                "valid": False,
                "reason": "Product is not in the cart"
            })

        result = order.add_item(
            sku_id,
            quantity
        )

        if result["valid"]:

            summary_ready = False
            if tracker is not None:
                tracker.draft_declined = False
                tracker.draft_cart_edited = True

        print("[CART]", order.get_summary())

        return response(result)


    @function_tool
    async def remove_from_cart(
        sku_id: str
    ) -> str:
        """Remove a product when explicitly requested.

        Args:
            sku_id: Exact SKU ID to remove.
        """

        nonlocal summary_ready

        sku_id = sku_id.strip().upper()

        print(
            "\n[TOOL CALLED] remove_from_cart:",
            sku_id
        )

        if order.confirmed:

            return response({
                "removed": False,
                "reason": "Order already confirmed"
            })

        removed = order.remove_item(sku_id)

        if removed:

            summary_ready = False
            if tracker is not None:
                tracker.draft_declined = False
                tracker.draft_cart_edited = True

            if tracker is not None:

                tracker.revoke_cross_sell_acceptance(
                    sku_id
                )

        print("[CART]", order.get_summary())

        return response({
            "removed": removed,
            "cart": order.get_summary()
        })


    @function_tool
    async def get_cross_sell_recommendations() -> str:
        """Retrieve relevant additional products based on
        retailer preferences, purchase history, current
        order and distributor inventory.

        Use only after primary requirements are addressed.
        Retrieve once per call and reuse returned candidates
        when the retailer explicitly requests alternatives.

        Never add recommendations automatically.
        """

        nonlocal cross_sell_used
        nonlocal cross_sell_candidates

        print(
            "\n[TOOL CALLED] get_cross_sell_recommendations"
        )

        if order.confirmed:

            return response({
                "status": "Unavailable",
                "reason": "Order already confirmed"
            })

        if not order.items:

            return response({
                "status": "Unavailable",
                "reason": "No products in current order"
            })

        if summary_ready:

            return response({
                "status": "Unavailable",
                "reason": "Order awaiting confirmation"
            })

        if cross_sell_used:

            return response({
                "status": "Unavailable",
                "reason": "Recommendations already retrieved",
                "instruction":
                    "Reuse eligible previously returned candidates"
            })

        cross_sell_used = True

        if tracker is not None:

            tracker.record_cross_sell_attempt()

        cross_sell_candidates = recommend_cross_sell(
            retailer_id,
            current_skus=list(order.items.keys()),
            limit=3
        )

        print(
            "[CROSS-SELL RECOMMENDATIONS]",
            cross_sell_candidates
        )

        return response({
            "status": "success",
            "recommendations": cross_sell_candidates,
            "maximum_offers": max_cross_sell_offers
        })


    @function_tool
    async def record_cross_sell_offer(
        sku_id: str
    ) -> str:
        """Record an eligible recommendation immediately
        before presenting it to the retailer.

        Offer alternatives only when the retailer
        explicitly requests another recommendation.

        Args:
            sku_id: Exact SKU ID from the recommendations.
        """

        sku_id = sku_id.strip().upper()

        print(
            "\n[TOOL CALLED] record_cross_sell_offer:",
            sku_id
        )

        if order.confirmed or summary_ready:

            return response({
                "status": "Failed",
                "reason":
                    "Order confirmed or awaiting confirmation"
            })

        if not order.items:

            return response({
                "status": "Failed",
                "reason": "No primary order"
            })

        if not cross_sell_candidates:

            return response({
                "status": "Failed",
                "reason":
                    "Retrieve cross-sell recommendations first"
            })

        if sku_id in offered_skus:

            return response({
                "status": "Unavailable",
                "reason": "Product already offered"
            })

        if len(offered_skus) >= max_cross_sell_offers:

            return response({
                "status": "Unavailable",
                "reason": "Maximum cross-sell offers reached"
            })

        selected = next(

            (
                item
                for item in cross_sell_candidates
                if item["sku_id"] == sku_id
            ),

            None
        )

        if selected is None:

            return response({
                "status": "Failed",
                "reason":
                    "Product was not recommended by the engine"
            })

        if sku_id in order.items:

            return response({
                "status": "Failed",
                "reason": "Product already in order"
            })

        product = get_product(sku_id)

        if product is None:

            return response({
                "status": "Failed",
                "reason": "Product not found"
            })

        available_stock = int(
            check_stock(retailer_id, sku_id)
        )

        minimum_quantity = int(
            product["MOQ_Units"]
        )

        if available_stock < minimum_quantity:

            return response({
                "status": "Unavailable",
                "reason": "Insufficient distributor stock"
            })

        if tracker is not None:

            recorded = tracker.record_cross_sell_offer(
                sku_id,
                selected["product"]
            )

            if not recorded:

                return response({
                    "status": "Failed",
                    "reason": "Unable to record offer"
                })

        offered_skus.add(sku_id)

        return response({

            "status": "success",

            "sku_id": sku_id,

            "product": selected["product"],

            "offer_number": len(offered_skus),

            "remaining_offers":
                max_cross_sell_offers - len(offered_skus)
        })


    @function_tool
    async def get_order_summary() -> str:
        """Retrieve complete current order and total.
        Read the summary before requesting confirmation.
        """

        nonlocal summary_ready

        print("\n[TOOL CALLED] get_order_summary")

        summary = order.get_summary()

        summary_ready = bool(summary["items"])

        if unavailable_draft_items:
            summary["unavailable_draft_items"] = unavailable_draft_items
        print("[ORDER SUMMARY]", summary)

        return response(summary)


    @function_tool
    async def confirm_order(
        confirmed: bool
    ) -> str:
        """Save the simulated order only after explicit
        confirmation of the latest complete order summary.

        Args:
            confirmed: True only after explicit confirmation.
                False only when the retailer explicitly declines this order,
                including a resumed draft. A request for more time is not a refusal.
        """

        nonlocal summary_ready

        print(
            "\n[TOOL CALLED] confirm_order:",
            confirmed
        )

        if confirmed is not True:
            if tracker is not None and confirmed is False:
                tracker.draft_declined = True

            return response({
                "status": "Not confirmed"
            })

        if order.confirmed:

            return response({
                "status": "Already confirmed"
            })

        if not summary_ready:

            return response({
                "status": "Confirmation blocked",
                "reason":
                    "Retrieve and read latest order summary first"
            })

        result = order.confirm_order(confirmed)

        if result.get("status") == "Confirmed":

            summary_ready = False
            if tracker is not None:
                tracker.draft_declined = False
                tracker.draft_cart_edited = True

            if tracker is not None:

                tracker.record_order(result)

            print(
                "\n[ORDER SAVED]",
                result["order_id"]
            )

        return response(result)


    return [

        list_products,

        get_product_details,

        add_to_cart,

        update_quantity,

        remove_from_cart,

        get_cross_sell_recommendations,

        record_cross_sell_offer,

        get_order_summary,

        confirm_order
    ]