import json
import uuid

from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from zoneinfo import ZoneInfo

from catalog import validate_order
from retailer import get_retailer, can_call


class Order:

    def __init__(self, retailer_id):

        if not can_call(retailer_id):
            raise ValueError("Retailer not eligible for calling")

        self.retailer_id = retailer_id
        self.items = {}
        self.confirmed = False
        self.order_id = str(uuid.uuid4())


    def add_item(self, sku_id, quantity):

        if self.confirmed:
            return {"valid": False, "reason": "Order already confirmed"}

        result = validate_order(
            self.retailer_id, sku_id, quantity
        )

        if result["valid"]:
            self.items[sku_id] = result

        return result


    def remove_item(self, sku_id):

        if self.confirmed:
            return False

        if sku_id in self.items:
            del self.items[sku_id]
            return True

        return False


    def get_summary(self):

        total = sum(
            item["total_amount"]
            for item in self.items.values()
        )

        return {
            "retailer_id": self.retailer_id,
            "items": list(self.items.values()),
            "total_amount": round(total, 2)
        }


    def confirm_order(self, confirmed):

        if self.confirmed:
            return {"status": "Already confirmed"}

        if confirmed is not True:
            return {"status": "Not confirmed"}

        if not self.items:
            return {"status": "Empty order"}

        if not can_call(self.retailer_id):
            return {"status": "Retailer blocked"}

        for sku_id, item in self.items.items():

            result = validate_order(
                self.retailer_id,
                sku_id,
                item["quantity"]
            )

            if not result["valid"]:
                return {
                    "status": "Validation failed",
                    "details": result
                }

        retailer = get_retailer(self.retailer_id)

        order = {
            "order_id": self.order_id,
            "retailer_name": retailer["Retailer_Name"],
            "distributor_id": retailer["Distributor_ID"],
            "created_at": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(),
            "status": "Confirmed",
            **self.get_summary()
        }

        folder = Path("outputs/orders")

        folder.mkdir(parents=True, exist_ok=True)

        file_path = folder / f"{self.order_id}.json"

        with NamedTemporaryFile(mode="w", dir=folder, encoding="utf-8", delete=False) as file:
            temporary = Path(file.name)
            try:
                json.dump(order, file, indent=4, ensure_ascii=False)
                file.close()
                try:
                    file_path.hardlink_to(temporary)
                except FileExistsError:
                    self.confirmed = True
                    return {"status": "Already confirmed"}
            finally:
                temporary.unlink(missing_ok=True)

        self.confirmed = True

        return order

if __name__ == "__main__":

    order = Order("R002")

    print("\nAdding first product:")
    print(order.add_item("P001", 10))

    print("\nAdding second product:")
    print(order.add_item("P008", 2))

    print("\nChanging first product quantity:")
    print(order.add_item("P001", 15))

    print("\nOrder Summary:")
    print(order.get_summary())

    choice = input("\nConfirm order? (yes/no): ")

    print(order.confirm_order(
        choice.strip().lower() == "yes"
    ))