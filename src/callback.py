import json
import uuid

from datetime import datetime, time, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile
from zoneinfo import ZoneInfo

from retailer import get_retailer, can_call


FOLLOW_UP_REASONS = {
    "no_answer": "No answer",
    "no_response": "No response during call",
    "network_issue": "Network issue prevented the call from completing",
    "order_not_confirmed": "Order awaiting retailer confirmation",
    "needs_more_time": "Retailer needs more time to decide",
    "stock_unavailable": "Requested stock or quantity unavailable",
    "retailer_busy": "Retailer was unavailable to discuss the order",
}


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


def suggest_callback_at(current_time, preferred_window):
    target = current_time + timedelta(minutes=30)
    try:
        start, end = (time.fromisoformat(part.strip()) for part in preferred_window.split("-"))
    except (AttributeError, ValueError):
        return target

    overnight = end <= start
    first_day = target.date() - timedelta(days=overnight)
    for offset in range(3):
        date = first_day + timedelta(days=offset)
        opening = datetime.combine(date, start, tzinfo=target.tzinfo)
        closing = datetime.combine(date + timedelta(days=overnight), end, tzinfo=target.tzinfo)
        if target < closing:
            return max(target, opening)
    return target


def save_deferred_follow_up(retailer_id, call_id, reason_code, *, existing=None):
    if not isinstance(reason_code, str) or reason_code not in FOLLOW_UP_REASONS:
        return None
    if not can_call(retailer_id):
        return None

    retailer = get_retailer(retailer_id)
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    extra = dict(existing or {})
    if extra.get("status") == "Scheduled":
        agreed_time = extra.get("callback_datetime")
        try:
            previous = datetime.fromisoformat(agreed_time)
        except (TypeError, ValueError):
            return existing
        if previous.tzinfo is None:
            previous = previous.replace(tzinfo=now.tzinfo)
        if previous > now:
            return existing
        extra["previous_agreed_callback_at"] = agreed_time

    extra.update(
        source_call_id=extra.get("source_call_id", call_id),
        follow_up_reason_code=reason_code,
        suggested_callback_at=suggest_callback_at(now, retailer.get("Preferred_Calling_Window")).isoformat(),
    )
    return _write_callback(
        retailer, extra.get("callback_id", call_id), now, FOLLOW_UP_REASONS[reason_code],
        status="Needs scheduling", extra=extra,
    )


def save_no_response_follow_up(retailer_id, call_id):
    return save_deferred_follow_up(retailer_id, call_id, "no_response") or {
        "status": "Failed", "reason": "Retailer not eligible for calling",
    }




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
    details["suggested_callback_at"] = (
        (existing or {}).get("suggested_callback_at") or (now + timedelta(minutes=30)).isoformat()
    )
    if existing and existing.get("follow_up_reason_code"):
        details["follow_up_reason_code"] = existing["follow_up_reason_code"]
        if existing.get("previous_agreed_callback_at"):
            details["previous_agreed_callback_at"] = existing["previous_agreed_callback_at"]
    return _write_callback(
        get_retailer(retailer_id), (existing or {}).get("callback_id", call_id),
        now, (existing or {}).get("reason", "Unconfirmed order"), status="Needs confirmation", extra=details,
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