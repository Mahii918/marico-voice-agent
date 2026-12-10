import json
import uuid

from datetime import datetime, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile
from zoneinfo import ZoneInfo

from retailer import get_retailer, can_call


def save_callback(retailer_id, callback_date, callback_time, reason, *, follow_up=None):
    if not can_call(retailer_id):
        return {"status": "Failed", "reason": "Retailer not eligible for calling"}

    timezone = ZoneInfo("Asia/Kolkata")
    try:
        callback_datetime = datetime.strptime(
            f"{callback_date} {callback_time}", "%Y-%m-%d %H:%M"
        ).replace(tzinfo=timezone)
    except ValueError:
        return {"status": "Failed", "reason": "Invalid callback date or time"}

    now = datetime.now(timezone)
    if callback_datetime <= now:
        return {"status": "Failed", "reason": "Callback must be in the future"}

    return _write_callback(
        get_retailer(retailer_id), follow_up["callback_id"] if follow_up else str(uuid.uuid4()),
        now, reason, extra={k: v for k, v in (follow_up or {}).items() if k != "suggested_callback_at"},
        status="Scheduled", callback_datetime=callback_datetime,
    )


def save_no_response_follow_up(retailer_id, call_id):
    if not can_call(retailer_id):
        return {"status": "Failed", "reason": "Retailer not eligible for calling"}

    return _write_callback(
        get_retailer(retailer_id),
        call_id,
        datetime.now(ZoneInfo("Asia/Kolkata")),
        "No response during call",
        status="Needs scheduling",
    )


def _write_callback(retailer, callback_id, now, reason, *, status, callback_datetime=None, extra=None):
    callback = {
        **(extra or {}),
        "callback_id": callback_id,
        "retailer_id": retailer["Retailer_ID"],
        "retailer_name": retailer["Retailer_Name"],
        "distributor_id": retailer["Distributor_ID"],
        "preferred_language": retailer["Preferred_Language"],
        "preferred_calling_window": retailer["Preferred_Calling_Window"],
        "callback_date": callback_datetime.strftime("%Y-%m-%d") if callback_datetime else None,
        "callback_time": callback_datetime.strftime("%H:%M") if callback_datetime else None,
        "callback_datetime": callback_datetime.isoformat() if callback_datetime else None,
        "timezone": "Asia/Kolkata",
        "reason": reason,
        "status": status,
        "execution_status": "Pending" if callback_datetime else "Awaiting scheduling",
        "created_at": now.isoformat(),
    }

    return _save_record(callback)


def _save_record(callback):
    folder = Path("outputs/callbacks")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f'{callback["callback_id"]}.json'
    with NamedTemporaryFile(mode="w", dir=folder, encoding="utf-8", delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(callback, file, indent=4, ensure_ascii=False)
            file.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    return callback


def unresolved_order_follow_up(callback):
    draft = callback.get("draft_order") or {}
    order_id = draft.get("order_id")
    if not valid_id(order_id) or not draft.get("items"):
        return False
    return callback.get("execution_status") not in {"Declined", "Closed"} and not (
        Path("outputs/orders") / f"{order_id}.json"
    ).is_file()


def valid_id(value):
    try:
        return str(uuid.UUID(value)) == value
    except (ValueError, TypeError, AttributeError):
        return False


def load_order_follow_up(retailer_id, callback_id):
    if not valid_id(callback_id) or not can_call(retailer_id):
        return None
    try:
        with (Path("outputs/callbacks") / f"{callback_id}.json").open(encoding="utf-8") as file:
            callback = json.load(file)
    except (OSError, ValueError):
        return None
    if (isinstance(callback, dict) and callback.get("retailer_id") == retailer_id
        and callback.get("callback_id") == callback_id and unresolved_order_follow_up(callback)):
        return callback
    return None


def save_order_follow_up(retailer_id, call_id, draft, *, existing=None):
    if not can_call(retailer_id):
        return None
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    details = {
        "purpose": "Order confirmation",
        "source_call_id": (existing or {}).get("source_call_id", call_id),
        "draft_order": draft,
    }
    if existing and existing.get("status") == "Scheduled":
        return _save_record({**existing, **details})
    details["suggested_callback_at"] = (now + timedelta(minutes=30)).isoformat()
    return _write_callback(
        get_retailer(retailer_id), (existing or {}).get("callback_id", call_id),
        now, "Unconfirmed order", status="Needs confirmation", extra=details,
    )


def close_order_follow_up(follow_up, *, declined):
    return _save_record({
        **follow_up,
        "execution_status": "Declined" if declined else "Closed",
    })



if __name__ == "__main__":

    retailer_id = input(
        "Enter retailer ID: "
    ).strip().upper()

    callback_date = input(
        "Enter callback date (YYYY-MM-DD): "
    ).strip()

    callback_time = input(
        "Enter callback time (HH:MM): "
    ).strip()

    reason = input(
        "Enter callback reason: "
    ).strip()

    result = save_callback(
        retailer_id,
        callback_date,
        callback_time,
        reason
    )

    print(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        )
    )