"""Run a sequential campaign against scripted synthetic retailers, without voice."""

import asyncio
import json
import logging
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Thread
from uuid import uuid4
from zoneinfo import ZoneInfo

from call_tools import build_call_tools
from callback import load_order_follow_up
from call_tracker import CallTracker
from catalog import check_stock, validate_order
from language_tools import LANGUAGE_CODES
from load_data import products, retailers
from recommendations import recommend_products
from retailer import get_retailer
from tools import build_tools

CAMPAIGN_FOLDER = Path("outputs/campaigns")
WORKBOOK = Path("data/Marico_Synthetic_Data.xlsx")

DROPPED = "Disconnect with a draft"
BUSY = "Busy / call waiting"
NO_ANSWER = "No answer"
NETWORK_ISSUE = "Network issue"
MAX_REACHABILITY_ATTEMPTS = 3
# Total attempts, retry scenario, intervening slots, and deferred follow-up reason.
RETRY_RULES = {
    "Line busy": (2, "Retry busy line", 1, "retailer_busy"),
    "Call dropped": (MAX_REACHABILITY_ATTEMPTS, "Resume interrupted order", 0, "network_issue"),
    NO_ANSWER: (MAX_REACHABILITY_ATTEMPTS, NO_ANSWER, 1, "no_answer"),
    NETWORK_ISSUE: (MAX_REACHABILITY_ATTEMPTS, NETWORK_ISSUE, 0, "network_issue"),
}
ORDER_PENDING = "Needs more time to decide"
SCENARIOS = (
    "Place an order",
    "Request a callback",
    "Decline an order",
    DROPPED,
    BUSY,
    "Request more than available stock",
    NO_ANSWER,
    ORDER_PENDING,
    NETWORK_ISSUE,
)
IST = ZoneInfo("Asia/Kolkata")
LOGGER = logging.getLogger(__name__)


def now():
    return datetime.now(IST)


def eligible_profiles(distributor_id=None):
    """Return the eligible synthetic retailers in stable queue order."""
    profiles = []
    for retailer_id in sorted(set(retailers["Retailer_ID"].dropna())):
        profile = get_retailer(retailer_id)
        if (
            profile
            and str(profile.get("Do_Not_Call_Flag")).strip().lower() == "no"
            and profile.get("Preferred_Language") in LANGUAGE_CODES
            and (distributor_id is None or profile.get("Distributor_ID") == distributor_id)
        ):
            profiles.append(profile)
    return profiles


def write_state(path, state):
    """Publish a complete queue snapshot so refreshes never read partial JSON."""
    with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(state, file, indent=2, ensure_ascii=False)
            file.close()
            for attempt in range(5):
                try:
                    temporary.replace(path)
                    break
                except PermissionError:
                    # A Windows reader may briefly hold the previous snapshot open.
                    if attempt == 4:
                        raise
                    time.sleep(0.03)
        finally:
            temporary.unlink(missing_ok=True)


def start_campaign(retailer_count=None, distributor_id=None):
    pool = eligible_profiles(distributor_id)
    if not pool:
        raise ValueError("No eligible retailers are available in this group.")
    if retailer_count is None:
        selected = pool
    elif type(retailer_count) is int and 1 <= retailer_count <= len(pool):
        selected = pool[:retailer_count]
    else:
        raise ValueError(f"Choose a whole number between 1 and {len(pool)} retailers.")

    campaign_id = uuid4().hex
    workspace = (CAMPAIGN_FOLDER / campaign_id).resolve()
    workspace.mkdir(parents=True)
    workbook = workspace / WORKBOOK
    workbook.parent.mkdir()
    shutil.copyfile(WORKBOOK, workbook)

    state = {
        "campaign_id": campaign_id,
        "mode": "Scripted simulation",
        "created_at": now().isoformat(),
        "status": "Queued",
        "distributor_id": distributor_id,
        "attempts": [
            {
                "position": index + 1,
                "attempt_number": 1,
                "retailer_id": profile["Retailer_ID"],
                "retailer_name": profile["Retailer_Name"],
                "distributor_id": profile["Distributor_ID"],
                "language": profile["Preferred_Language"],
                "scenario": SCENARIOS[index % len(SCENARIOS)],
                "status": "Queued",
            }
            for index, profile in enumerate(selected)
        ],
    }
    state_file = workspace / "campaign.json"
    write_state(state_file, state)
    # A separate working directory isolates the existing relative-path business writers.
    unused_settings = {
        "SARVAM_API_KEY", "LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET",
        "MARICO_CONFIG_PATH", "MARICO_DEMO_ACCESS_CODE",
    }
    environment = {
        key: value for key, value in os.environ.items() if key.upper() not in unused_settings
    }
    try:
        with (workspace / "worker.log").open("w", encoding="utf-8") as log:
            process = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "--work-campaign"],
                cwd=workspace,
                env={**environment, "PYTHONIOENCODING": "utf-8"},
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
    except OSError:
        LOGGER.exception("Could not start scripted campaign")
        state["status"] = "Failed"
        state["error"] = "The campaign runner could not start."
        write_state(state_file, state)
    else:
        Thread(target=watch_campaign, args=(process, state_file), daemon=True).start()
    return campaign_id


def watch_campaign(process, state_file):
    if process.wait() == 0:
        return
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
        if state["status"] not in {"Queued", "Running"}:
            return
        state.update(status="Failed", error="The campaign runner stopped before finishing.",
                     ended_at=now().isoformat())
        for attempt in state["attempts"]:
            if attempt["status"] == "Running":
                attempt.update(status="Failed", detail="Workflow interrupted")
            elif attempt["status"] == "Queued":
                attempt.update(status="Skipped", detail="Campaign stopped before this attempt")
        write_state(state_file, state)
    except (OSError, ValueError):
        LOGGER.exception("Could not record campaign runner exit")


def list_campaigns():
    records = []
    for path in CAMPAIGN_FOLDER.glob("*/campaign.json"):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(record, dict) and record.get("campaign_id") == path.parent.name:
                records.append(record)
        except (OSError, ValueError):
            LOGGER.warning("Unreadable campaign snapshot: %s", path.parent.name)
    return sorted(records, key=lambda record: record.get("created_at", ""), reverse=True)


async def invoke(tools, tool_name, **kwargs):
    tool = next(tool for tool in tools if tool.info.name == tool_name)
    return json.loads(await tool(**kwargs))


def order_candidate(retailer_id):
    recommended = recommend_products(retailer_id, limit=1)
    if recommended:
        product = recommended[0]
        return product["sku_id"], product["suggested_quantity"]

    for sku, minimum in products[["SKU_ID", "MOQ_Units"]].itertuples(index=False, name=None):
        if validate_order(retailer_id, sku, int(minimum))["valid"]:
            return sku, int(minimum)
    return None


async def prepare_order(tools, retailer_id):
    selection = order_candidate(retailer_id)
    if selection:
        sku, quantity = selection
        line = await invoke(tools, "add_to_cart", sku_id=sku, quantity=quantity)
        if not line["valid"]:
            raise RuntimeError("Expected validated order line")
    return await invoke(tools, "get_order_summary")


async def scripted_call(attempt):
    retailer_id = attempt["retailer_id"]
    scenario = attempt["scenario"]
    tracker = CallTracker(retailer_id)
    tracker.record_event("CAMPAIGN_SIMULATION", {"scenario": scenario})
    draft_id = attempt.get("draft_follow_up_id")
    if draft_id:
        tracker.order_follow_up = load_order_follow_up(retailer_id, draft_id)

    reason = scenario
    termination = "COMPLETED"
    detail = scenario
    retry_reason = None
    outcome = None
    follow_up_reason = None
    try:
        if scenario == BUSY:
            termination = "INCOMPLETE"
            outcome = "BUSY"
            detail = "Line occupied before the conversation"
            retry_reason = "Line busy"
        elif scenario in {NO_ANSWER, NETWORK_ISSUE}:
            termination = "INCOMPLETE"
            outcome = scenario.upper().replace(" ", "_")
            detail = (
                "Retailer did not pick up" if scenario == NO_ANSWER
                else "Could not establish a stable connection"
            )
            retry_reason = scenario
        elif draft_id and tracker.order_follow_up is None:
            outcome = "DRAFT_UNAVAILABLE"
            detail = "The saved draft is no longer open"
        else:
            tools = build_tools(retailer_id, tracker)
            if scenario == "Request a callback":
                requested = now() + timedelta(minutes=30)
                callback = await invoke(
                    build_call_tools(retailer_id, None, tracker),
                    "schedule_callback",
                    callback_date=requested.strftime("%Y-%m-%d"),
                    callback_time=requested.strftime("%H:%M"),
                    reason="Synthetic retailer requested a later call",
                )
                if callback["status"] != "Scheduled":
                    raise RuntimeError("Callback rejected")
                detail = f"Callback agreed for {callback['callback_time']} IST (scripted)"
            elif scenario == "Decline an order":
                await invoke(tools, "confirm_order", confirmed=False)
                detail = "Retailer declined the offer"
            elif scenario == "Request more than available stock":
                sku, minimum = next(products[["SKU_ID", "MOQ_Units"]].itertuples(index=False, name=None))
                available = check_stock(retailer_id, sku)
                quantity = max(int(minimum), available + 1)
                result = await invoke(tools, "add_to_cart", sku_id=sku, quantity=quantity)
                if result["valid"] or result.get("reason") != "Insufficient stock":
                    raise RuntimeError("Expected the stock guard to reject the request")
                detail = f"{sku}: requested {quantity}, only {available} available"
                tracker.record_event("STOCK_REQUEST_REJECTED", {"sku": sku, "quantity": quantity})
                follow_up_reason = "stock_unavailable"
            else:
                summary = (
                    await invoke(tools, "get_order_summary") if draft_id
                    else await prepare_order(tools, retailer_id)
                )
                if summary["items"]:
                    detail = ", ".join(
                        f"{line['quantity']} × {line['product']} ({line['pack_size']})"
                        for line in summary["items"]
                    )
                else:
                    detail = "No stock-eligible product"
                if scenario == DROPPED:
                    termination = "INCOMPLETE"
                    reason = "Scripted disconnect before confirmation"
                    retry_reason = "Call dropped"
                elif scenario == ORDER_PENDING:
                    follow_up_reason = "needs_more_time"
                elif summary["items"]:
                    tracker.record_event("SCRIPTED_RETAILER_CONFIRMED")
                    order = await invoke(tools, "confirm_order", confirmed=True)
                    if order["status"] != "Confirmed":
                        raise RuntimeError("Order confirmation rejected")
                else:
                    follow_up_reason = "stock_unavailable"
    except Exception:
        LOGGER.exception("Campaign workflow failed for %s", retailer_id)
        termination, reason, detail = "FAILED", "Campaign workflow error", "Workflow error"
        retry_reason = None
        outcome = None
        follow_up_reason = None

    if retry_reason:
        limit, _, _, deferred_reason = RETRY_RULES[retry_reason]
        if attempt.get("attempt_number", 1) >= limit:
            follow_up_reason = deferred_reason
            retry_reason = None

    record = tracker.finish(
        reason=reason, termination_status=termination, follow_up_reason=follow_up_reason,
    )
    # A saved draft can support an immediate retry without exposing its provisional time.
    callback = next(iter(tracker.callbacks), {}) if retry_reason is None else {}
    return {
        "status": "Failed" if termination == "FAILED" else "Finished",
        "detail": detail,
        "call_id": record["call_id"],
        "outcome": outcome or record["outcome"],
        "order_value": record["order_value_inr"],
        "order_confirmed": record["order_confirmed"],
        "callback_count": record["callback_count"],
        "follow_up_reason": callback.get("reason"),
        "suggested_callback_at": callback.get("suggested_callback_at"),
        "agreed_callback_at": callback.get("callback_datetime"),
        "retry_trigger": retry_reason,
        "saved_follow_up_id": record["order_follow_up_id"],
    }


def enqueue_priority_retry(attempts, index):
    attempt = attempts[index]
    trigger = attempt.get("retry_trigger")
    if trigger not in RETRY_RULES:
        return
    limit, scenario, spacing, _ = RETRY_RULES[trigger]
    attempt_number = attempt.get("attempt_number", 1)
    if attempt_number >= limit:
        return


    retry = {
        key: attempt[key]
        for key in ("retailer_id", "retailer_name", "distributor_id", "language")
    }
    retry.update(
        attempt_number=attempt_number + 1,
        scenario=scenario,
        priority="High",
        retry_reason=trigger,
        parent_call_id=attempt["call_id"],
        draft_follow_up_id=attempt.get("saved_follow_up_id") or attempt.get("draft_follow_up_id"),
        status="Queued",
    )
    position = min(index + 1 + spacing, len(attempts))
    attempts.insert(position, retry)
    for offset in range(position, len(attempts)):
        attempts[offset]["position"] = offset + 1




async def run_campaign(state_file):
    state = json.loads(state_file.read_text(encoding="utf-8"))
    if state.get("mode") != "Scripted simulation" or state["status"] != "Queued":
        raise ValueError("Expected a newly queued scripted campaign")
    with state_file.with_suffix(".lock").open("x"):
        pass
    state["status"] = "Running"
    state["started_at"] = now().isoformat()
    write_state(state_file, state)
    eligible = {profile["Retailer_ID"] for profile in eligible_profiles()}
    attempts = state["attempts"]
    for index, attempt in enumerate(attempts):
        if attempt["retailer_id"] not in eligible:
            attempt.update(status="Skipped", detail="Retailer no longer eligible")
            write_state(state_file, state)
            continue
        attempt.update(status="Running", started_at=now().isoformat())
        write_state(state_file, state)
        try:
            attempt.update(await scripted_call(attempt))
        except Exception:
            LOGGER.exception("Could not complete campaign attempt for %s", attempt["retailer_id"])
            attempt.update(status="Failed", detail="Could not complete workflow")
        attempt["ended_at"] = now().isoformat()
        enqueue_priority_retry(attempts, index)
        write_state(state_file, state)

    state["status"] = (
        "Completed with errors"
        if any(attempt["status"] == "Failed" for attempt in state["attempts"])
        else "Completed"
    )
    state["ended_at"] = now().isoformat()
    write_state(state_file, state)


if __name__ == "__main__":
    if sys.argv[1:] != ["--work-campaign"]:
        raise SystemExit("Start campaigns from the dashboard.")
    asyncio.run(run_campaign(Path("campaign.json")))
