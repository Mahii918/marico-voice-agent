from load_data import products, purchase_history
from retailer import get_retailer
from catalog import get_product, check_stock


def recommend_cross_sell(
    retailer_id,
    current_skus=None,
    limit=3
):

    retailer = get_retailer(retailer_id)

    if retailer is None:
        return []

    current_skus = set(current_skus or [])

    preferred_brands = str(
        retailer["Preferred_Brands"]
    ).lower()

    opportunity = str(
        retailer["Cross_Sell_Opportunity"]
    ).lower()

    history = purchase_history[
        purchase_history["Retailer_ID"] == retailer_id
    ]

    purchased_skus = set(history["SKU_ID"])

    current_categories = set()
    current_products = set()

    for sku_id in current_skus:

        product = get_product(sku_id)

        if product is not None:

            current_categories.add(
                str(product["Category"]).lower()
            )

            current_products.add(
                str(product["Product_Name"]).lower()
            )

    recommendations = []

    for _, row in products.iterrows():

        sku_id = str(row["SKU_ID"])

        if sku_id in current_skus:
            continue

        product_name = str(row["Product_Name"])

        brand = str(row["Brand"])

        category = str(row["Category"]).lower()

        # Avoid recommending another pack size
        # of the same product as a cross-sell.

        if product_name.lower() in current_products:
            continue

        available = check_stock(
            retailer_id,
            sku_id
        )

        moq = int(row["MOQ_Units"])

        if available < moq:
            continue

        score = 0
        reasons = []

        relevant = False

        # Factor 1: Explicit cross-sell opportunity

        if product_name.lower() in opportunity:

            score += 5

            relevant = True

            reasons.append(
                "Matches recorded cross-sell opportunity"
            )

        # Factor 2: Preferred brand

        if brand.lower() in preferred_brands:

            score += 3

            relevant = True

            reasons.append(
                "Matches retailer's preferred brand"
            )

        # Factor 3: Related product category

        if category in current_categories:

            score += 3

            relevant = True

            reasons.append(
                "Related to current order category"
            )

        # Exclude products with no relevance signal.

        if not relevant:
            continue

        # Factor 4: New product opportunity

        if sku_id not in purchased_skus:

            score += 2

            reasons.append(
                "Not found in recorded purchase history"
            )

        # Factor 5: Previously purchased product

        else:

            score += 1

            reasons.append(
                "Previously purchased product"
            )

        # Conservative trial quantity.

        suggested_quantity = min(
            available,
            max(moq, 2)
        )

        unit_price = float(
            row["Distributor_Billing_Price_INR"]
        )

        recommendations.append({

            "sku_id": sku_id,

            "product": product_name,

            "brand": brand,

            "pack_size": str(row["Pack_Size"]),

            "selling_unit": str(row["Selling_Unit"]),

            "category": str(row["Category"]),

            "available_stock": available,

            "suggested_quantity": suggested_quantity,

            "unit_price_inr": unit_price,

            "potential_additional_value_inr": round(
                unit_price * suggested_quantity,
                2
            ),

            "score": score,

            "reasons": reasons

        })

    recommendations.sort(

        key=lambda item: (
            -item["score"],
            item["sku_id"]
        )

    )

    return recommendations[:limit]


if __name__ == "__main__":

    import json

    retailer_id = input(
        "Enter Retailer ID: "
    ).strip().upper()

    sku_input = input(
        "Enter current order SKU IDs (comma separated): "
    )

    current_skus = [

        sku.strip().upper()

        for sku in sku_input.split(",")

        if sku.strip()

    ]

    recommendations = recommend_cross_sell(

        retailer_id,

        current_skus

    )

    print("\nCROSS-SELL RECOMMENDATIONS:\n")

    print(

        json.dumps(

            recommendations,

            indent=4,

            ensure_ascii=False

        )

    ) 