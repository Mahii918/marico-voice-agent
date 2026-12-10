import json
import uuid
import time

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from retailer import get_retailer
from callback import close_order_follow_up, save_deferred_follow_up, save_order_follow_up


class CallTracker:

    def __init__(self, retailer_id):

        retailer = get_retailer(retailer_id)

        if retailer is None:
            raise ValueError("Retailer not found")

        self.call_id = str(uuid.uuid4())
        self.retailer_id = retailer_id
        self.retailer_name = retailer["Retailer_Name"]
        self.distributor_id = retailer["Distributor_ID"]

        self.preferred_language = retailer["Preferred_Language"]
        self.current_language = self.preferred_language

        self.timezone = ZoneInfo("Asia/Kolkata")

        self.started_at = datetime.now(self.timezone)
        self.start_time = time.monotonic()

        self.events = []

        self.order = None
        self.draft_cart = None
        self.draft_declined = False
        self.draft_cart_edited = False
        self.order_follow_up = None
        self.callbacks = []
        self.complaints = []
        self.language_switches = []

        self.cross_sell_attempted = False

        self.cross_sell_offers = {}
        self.cross_sell_offered = None
        self.cross_sell_accepted = False
        self.cross_sell_revenue = 0.0

        self.max_cross_sell_offers = 3

        self.finished = False
        self.final_record = None

        self.record_event("CALL_STARTED")


    def record_event(self, event_type, details=None):

        if self.finished:
            return

        event = {
            "event_type": event_type,
            "timestamp": datetime.now(
                self.timezone
            ).isoformat(),
            "details": details or {}
        }

        self.events.append(event)

        print("[CALL EVENT]", event_type)


    def record_order(self, order):

        if self.finished:
            return

        if order.get("status") != "Confirmed":
            return

        if self.order is not None:
            return

        self.order = order

        self.record_event(
            "ORDER_CONFIRMED",
            {
                "order_id": order["order_id"],
                "order_value": order["total_amount"]
            }
        )


    def record_callback(self, callback):

        if self.finished:
            return

        status = callback.get("status")
        if status not in {"Scheduled", "Needs scheduling", "Needs confirmation"}:
            return

        callback_id = callback["callback_id"]

        if any(
            item["callback_id"] == callback_id
            for item in self.callbacks
        ):
            return

        self.callbacks.append(callback)

        self.record_event(
            "CALLBACK_SCHEDULED" if status == "Scheduled" else "CALLBACK_NEEDS_SCHEDULING",
            {
                "callback_id": callback_id,
                "callback_datetime":
                    callback["callback_datetime"]
            }
        )


    def record_complaint(self, complaint):

        if self.finished:
            return

        if complaint.get("status") != "Open":
            return

        complaint_id = complaint["complaint_id"]

        if any(
            item["complaint_id"] == complaint_id
            for item in self.complaints
        ):
            return

        self.complaints.append(complaint)

        self.record_event(
            "COMPLAINT_REGISTERED",
            {
                "complaint_id": complaint_id,
                "category": complaint["category"],
                "priority": complaint["priority"]
            }
        )


    def record_language_switch(self, new_language):

        if self.finished:
            return

        if new_language == self.current_language:
            return

        switch = {
            "from": self.current_language,
            "to": new_language,
            "timestamp": datetime.now(
                self.timezone
            ).isoformat()
        }

        self.language_switches.append(switch)

        self.current_language = new_language

        self.record_event(
            "LANGUAGE_SWITCHED",
            switch
        )


    def record_cross_sell_attempt(self):

        if self.finished:
            return

        if self.cross_sell_attempted:
            return

        self.cross_sell_attempted = True

        self.record_event("CROSS_SELL_ATTEMPTED")


    def record_cross_sell_offer(
        self,
        sku_id,
        product_name
    ):

        if self.finished:
            return False

        sku_id = sku_id.strip().upper()

        if sku_id in self.cross_sell_offers:
            return False

        if len(self.cross_sell_offers) >= self.max_cross_sell_offers:
            return False

        self.record_cross_sell_attempt()

        offer = {
            "sku_id": sku_id,
            "product": product_name,
            "offered_at": datetime.now(
                self.timezone
            ).isoformat(),
            "accepted": False,
            "accepted_at": None
        }

        self.cross_sell_offers[sku_id] = offer

        # Preserve compatibility with previous records

        self.cross_sell_offered = {
            "sku_id": sku_id,
            "product": product_name
        }

        self.record_event(
            "CROSS_SELL_OFFERED",
            {
                "sku_id": sku_id,
                "product": product_name,
                "offer_number": len(
                    self.cross_sell_offers
                )
            }
        )

        return True


    def record_cross_sell_acceptance(self, sku_id):

        if self.finished:
            return False

        sku_id = sku_id.strip().upper()

        if sku_id not in self.cross_sell_offers:
            return False

        offer = self.cross_sell_offers[sku_id]

        if offer["accepted"]:
            return False

        offer["accepted"] = True

        offer["accepted_at"] = datetime.now(
            self.timezone
        ).isoformat()

        self.cross_sell_accepted = True

        self.record_event(
            "CROSS_SELL_ACCEPTED",
            {
                "sku_id": sku_id,
                "product": offer["product"]
            }
        )

        return True


    def revoke_cross_sell_acceptance(self, sku_id):

        if self.finished:
            return

        sku_id = sku_id.strip().upper()

        offer = self.cross_sell_offers.get(sku_id)

        if offer is None:
            return

        if not offer["accepted"]:
            return

        offer["accepted"] = False
        offer["accepted_at"] = None

        self.cross_sell_accepted = any(
            item["accepted"]
            for item in self.cross_sell_offers.values()
        )

        self.record_event(
            "CROSS_SELL_ACCEPTANCE_REVOKED",
            {"sku_id": sku_id}
        )


    def calculate_cross_sell_revenue(self):

        if self.order is None:
            return 0.0

        accepted_skus = {
            sku_id
            for sku_id, offer
            in self.cross_sell_offers.items()
            if offer["accepted"]
        }

        revenue = sum(
            item["total_amount"]
            for item in self.order["items"]
            if item["sku_id"] in accepted_skus
        )

        return round(revenue, 2)


    def save_draft_follow_up(self, termination_status):
        if self.order is not None or self.draft_cart is None or self.draft_cart.confirmed:
            return
        try:
            if self.draft_declined or not self.draft_cart.items:
                if self.order_follow_up and (self.draft_declined or self.draft_cart_edited):
                    close_order_follow_up(
                        self.callbacks[0] if self.callbacks else self.order_follow_up,
                        declined=self.draft_declined,
                    )
                return
            if termination_status == "COMPLETED" and not self.callbacks:
                return
            previous = self.callbacks[0] if self.callbacks else self.order_follow_up
            summary = self.draft_cart.get_summary()
            draft = {**summary, "order_id": self.draft_cart.order_id, "status": "Unconfirmed"}
            follow_up = save_order_follow_up(
                self.retailer_id, self.call_id, draft, existing=previous,
            )
            if follow_up:
                if self.callbacks:
                    self.callbacks[0] = follow_up
                    self.record_event("ORDER_DRAFT_ATTACHED", {"callback_id": follow_up["callback_id"]})
                else:
                    self.record_callback(follow_up)
        except OSError:
            self.record_event("ORDER_DRAFT_FOLLOW_UP_FAILED")

    def get_outcome(self, termination_status):

        if self.order is not None:
            return "ORDER_CONFIRMED"

        active_callbacks = [
            callback for callback in self.callbacks
            if callback.get("execution_status") not in {"Closed", "Declined"}
        ]
        if active_callbacks:
            if any(callback["status"] == "Scheduled" for callback in active_callbacks):
                return "CALLBACK_SCHEDULED"
            return "FOLLOW_UP_NEEDED"

        if self.complaints:
            return "COMPLAINT_REGISTERED"

        if termination_status == "FAILED":
            return "FAILED"

        if termination_status == "INCOMPLETE":
            return "INCOMPLETE"

        return "NO_ORDER"


    def finish(
        self,
        reason="Call completed",
        termination_status="COMPLETED",
        follow_up_reason=None,
    ):

        if self.finished:
            return self.final_record

        ended_at = datetime.now(self.timezone)

        duration = round(
            time.monotonic() - self.start_time,
            2
        )

        self.cross_sell_revenue = (
            self.calculate_cross_sell_revenue()
        )

        order_value = (
            self.order["total_amount"]
            if self.order is not None
            else 0.0
        )

        if follow_up_reason == "no_follow_up":
            self.draft_declined = True
            for index, callback in enumerate(self.callbacks):
                try:
                    self.callbacks[index] = close_order_follow_up(callback, declined=True)
                    self.record_event("CALLBACK_DECLINED", {"callback_id": callback["callback_id"]})
                except OSError:
                    self.record_event("CALLBACK_CLOSE_FAILED")
        elif (
            follow_up_reason is None
            and termination_status == "COMPLETED"
            and self.draft_cart is not None
            and self.draft_cart.items
        ):
            follow_up_reason = "order_not_confirmed"

        if (
            follow_up_reason and not self.draft_declined and not self.callbacks
            and self.order is None
            and not (self.draft_cart and self.draft_cart.confirmed)
        ):
            try:
                follow_up = save_deferred_follow_up(
                    self.retailer_id, self.call_id, follow_up_reason,
                    existing=self.order_follow_up,
                )
                if follow_up:
                    self.record_callback(follow_up)
            except OSError:
                self.record_event("CALLBACK_RESCHEDULE_FAILED")

        self.save_draft_follow_up(termination_status)

        outcome = self.get_outcome(
            termination_status
        )

        offers = list(
            self.cross_sell_offers.values()
        )

        accepted_offers = [
            offer for offer in offers
            if offer["accepted"]
        ]

        self.record_event(
            "CALL_ENDED",
            {
                "reason": reason,
                "outcome": outcome,
                "termination_status":
                    termination_status
            }
        )

        record = {

            "call_id": self.call_id,

            "environment": "simulation",

            "retailer_id": self.retailer_id,

            "retailer_name": self.retailer_name,

            "distributor_id": self.distributor_id,

            "preferred_language":
                self.preferred_language,

            "final_language":
                self.current_language,

            "started_at":
                self.started_at.isoformat(),

            "ended_at":
                ended_at.isoformat(),

            "duration_seconds": duration,

            "outcome": outcome,

            "termination_status":
                termination_status,

            "termination_reason": reason,

            "order_confirmed":
                self.order is not None,

            "order_id": (
                self.order["order_id"]
                if self.order is not None
                else None
            ),

            "order_value_inr": order_value,

            "order_follow_up_id": next(
                (callback["callback_id"] for callback in self.callbacks if callback.get("draft_order")),
                None,
            ),
            "callback_count":
                len(self.callbacks),

            "complaint_count":
                len(self.complaints),

            "cross_sell_attempted":
                self.cross_sell_attempted,

            "cross_sell_offered":
                self.cross_sell_offered,

            "cross_sell_accepted":
                bool(accepted_offers),

            "cross_sell_offers":
                offers,

            "cross_sell_offer_count":
                len(offers),

            "cross_sell_accepted_count":
                len(accepted_offers),

            "cross_sell_accepted_skus": [
                offer["sku_id"]
                for offer in accepted_offers
            ],

            "cross_sell_revenue_inr":
                self.cross_sell_revenue,

            "language_switch_count":
                len(self.language_switches),

            "language_switches":
                self.language_switches,

            "events": self.events
        }

        folder = Path("outputs/calls")

        folder.mkdir(
            parents=True,
            exist_ok=True
        )

        file_path = folder / f"{self.call_id}.json"

        with open(
            file_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                record,
                file,
                indent=4,
                ensure_ascii=False
            )

        self.finished = True
        self.final_record = record

        print("\n[CALL RECORD SAVED]", self.call_id)

        print("[CALL OUTCOME]", outcome)

        print("[CALL DURATION]", duration, "seconds")

        print("[ORDER VALUE]", order_value)

        print("[CROSS-SELL OFFERS]", len(offers))

        print(
            "[CROSS-SELL ACCEPTANCES]",
            len(accepted_offers)
        )

        print(
            "[CROSS-SELL VALUE]",
            self.cross_sell_revenue
        )

        return record