from load_data import products, inventory
from retailer import get_retailer


def get_product(sku_id):

    product = products[
        products["SKU_ID"] == sku_id
    ]

    if product.empty:
        return None

    return product.iloc[0].to_dict()


def check_stock(retailer_id, sku_id):

    retailer = get_retailer(retailer_id)

    if retailer is None:
        return 0

    distributor_id = retailer["Distributor_ID"]

    stock = inventory[
        (inventory["Distributor_ID"] == distributor_id) &
        (inventory["SKU_ID"] == sku_id)
    ]

    if stock.empty:
        return 0

    return int(stock.iloc[0]["Available_Stock_Units"])


def validate_order(retailer_id, sku_id, quantity):

    if get_retailer(retailer_id) is None:
        return {"valid": False, "reason": "Retailer not found"}

    product = get_product(sku_id)

    if product is None:
        return {"valid": False, "reason": "Product not found"}

    if type(quantity) != int or quantity <= 0:
        return {"valid": False, "reason": "Invalid quantity"}

    moq = int(product["MOQ_Units"])

    if quantity < moq:
        return {
            "valid": False,
            "reason": f"Minimum order quantity is {moq}"
        }

    available = check_stock(retailer_id, sku_id)

    if quantity > available:
        return {
            "valid": False,
            "reason": "Insufficient stock",
            "available_stock": available
        }

    price = float(product["Distributor_Billing_Price_INR"])

    return {
        "valid": True,
        "sku_id": sku_id,
        "product": product["Product_Name"],
        "pack_size": product["Pack_Size"],
        "selling_unit": product["Selling_Unit"],
        "quantity": quantity,
        "unit_price": price,
        "total_amount": round(price * quantity, 2)
    }

if __name__ == "__main__":

    print("\nAvailable Products:\n")

    print(products[
        ["SKU_ID", "Product_Name", "Pack_Size",
        "Selling_Unit", "MOQ_Units"]
    ].to_string(index=False))

    retailer_id = input("\nEnter Retailer ID: ").strip().upper()

    sku_id = input("Enter SKU ID: ").strip().upper()

    quantity = int(input("Enter Quantity: "))

    print("\nProduct Details:")
    print(get_product(sku_id))

    print("\nAvailable Stock:")
    print(check_stock(retailer_id, sku_id))

    print("\nOrder Validation:")
    print(validate_order(retailer_id, sku_id, quantity))