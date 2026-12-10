from load_data import purchase_history
from retailer import get_retailer
from catalog import get_product, check_stock


def recommend_products(retailer_id, limit=3):

    retailer = get_retailer(retailer_id)

    if retailer is None:
        return []

    frequency = int(retailer["Purchase_Frequency_Days"])

    history = purchase_history[
        purchase_history["Retailer_ID"] == retailer_id
    ]

    history = history.sort_values(
        "Order_Date", ascending=False
    )

    history = history.drop_duplicates(
        subset="SKU_ID", keep="first"
    )

    recommendations = []

    for _, row in history.iterrows():

        sku_id = row["SKU_ID"]

        product = get_product(sku_id)

        if product is None:
            continue

        available = check_stock(retailer_id, sku_id)

        moq = int(product["MOQ_Units"])

        if available < moq:
            continue

        days = int(row["Days_Since_Last_Order"])

        if days < frequency:
            continue

        suggested_quantity = min(
            available,
            max(moq, int(row["Last_Order_Quantity_Units"]))
        )

        recommendations.append({
            "sku_id": sku_id,
            "product": product["Product_Name"],
            "pack_size": product["Pack_Size"],
            "selling_unit": product["Selling_Unit"],
            "days_since_last_order": days,
            "available_stock": available,
            "suggested_quantity": suggested_quantity,
            "priority_score": days / max(frequency, 1)
        })

    recommendations.sort(
        key=lambda x: x["priority_score"],
        reverse=True
    )

    return recommendations[:limit]


if __name__ == "__main__":

    retailer_id = input("Enter Retailer ID: ").strip().upper()

    recommendations = recommend_products(retailer_id)

    print("\nRecommended Products:\n")

    for item in recommendations:
        for key, value in item.items():
            print(f"{key}: {value}")

        print("-" * 40)

    if not recommendations:
        print("No replenishment recommendations found.")