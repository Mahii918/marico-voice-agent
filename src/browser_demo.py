"""Issue short-lived room tokens for the gated browser simulation."""

import hashlib
import hmac
import json
import os
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from livekit import api

from callback import load_order_follow_up
from language_tools import LANGUAGE_CODES
from retailer import can_call, get_retailer

AGENT_NAME = "marico-browser-demo"
MAX_CALL_SECONDS = 20 * 60


def eligible(retailer_id):
    return can_call(retailer_id) and (
        get_retailer(retailer_id)["Preferred_Language"] in LANGUAGE_CODES
    )


def permit_path(access_code, follow_up_id=None):
    scope = f"{access_code}:{follow_up_id}" if follow_up_id else access_code
    digest = hashlib.sha256(scope.encode()).hexdigest()
    return Path(".demo") / digest


def claim_call(access_code, follow_up_id=None):
    if not access_code:
        return False
    permit = permit_path(access_code, follow_up_id)
    permit.parent.mkdir(exist_ok=True)
    try:
        permit.touch(exist_ok=False)
    except FileExistsError:
        return False
    return True


def create_room_token(retailer_id, entered_code, settings, *, audio_check=False, follow_up_id=None):
    access_code = settings.get("MARICO_DEMO_ACCESS_CODE") or ""
    if not access_code or not hmac.compare_digest(
        entered_code.encode(), access_code.encode()
    ):
        raise ValueError("Enter the demo access code.")
    if not eligible(retailer_id):
        raise ValueError("This retailer is unavailable for voice simulation.")
    if not audio_check and permit_path(access_code, follow_up_id).exists():
        raise ValueError("This demo already used its call for the selected purpose.")

    url = settings.get("LIVEKIT_URL") or ""
    key = settings.get("LIVEKIT_API_KEY")
    secret = settings.get("LIVEKIT_API_SECRET")
    if not url.startswith("wss://") or not key or not secret:
        raise ValueError("Browser calling is unavailable.")

    metadata = {"audio_check": True} if audio_check else {"retailer_id": retailer_id}
    if not audio_check and follow_up_id:
        if load_order_follow_up(retailer_id, follow_up_id) is None:
            raise ValueError("This order confirmation follow-up is no longer available.")
        metadata["follow_up_id"] = follow_up_id
    room = f"marico-demo-{uuid4().hex}"
    config = api.RoomConfiguration(
        max_participants=2,
        empty_timeout=15,
        departure_timeout=15,
        agents=[api.RoomAgentDispatch(
            agent_name=AGENT_NAME,
            metadata=json.dumps(metadata),
        )],
    )
    token = (
        api.AccessToken(key, secret)
        .with_identity("demo-retailer")
        .with_ttl(timedelta(minutes=2))
        .with_grants(api.VideoGrants(
            room_join=True, room=room,
            can_publish=not audio_check,
            can_publish_sources=[] if audio_check else ["microphone"],
            can_publish_data=False,
        ))
        .with_room_config(config)
        .to_jwt()
    )
    return {
        "url": url, "token": token,
        "duration": 20 if audio_check else MAX_CALL_SECONDS,
        "audio_check": audio_check,
    }


def render_call_button(retailer_id, callbacks=()):
    import streamlit as st
    import streamlit.components.v1 as components

    if not eligible(retailer_id):
        st.button("Start simulated call", disabled=True)
        st.caption("This retailer is ineligible or its language is unavailable.")
        return

    if not os.getenv("MARICO_DEMO_ACCESS_CODE"):
        st.button("Start simulated call", disabled=True)
        st.caption("Browser voice is available when the demo worker is enabled.")
        return

    local_test = os.getenv("MARICO_LOCAL_BROWSER_TEST") == "1"
    follow_ups = {
        record["callback_id"]: record for record in callbacks
        if record.get("retailer_id") == retailer_id
        and load_order_follow_up(retailer_id, record.get("callback_id"))
    }
    with st.form(f"simulated-call-{retailer_id}"):
        follow_up_id = None
        if follow_ups:
            follow_up_id = st.selectbox(
                "Call purpose",
                [None, *follow_ups],
                format_func=lambda value: (
                    f"Confirm draft order ({len(follow_ups[value]['draft_order']['items'])} items, "
                    f"{follow_ups[value]['created_at'][:16].replace('T', ' ')} IST)"
                    if value else "New order conversation"
                ),
            )
        entered_code = (
            os.environ["MARICO_DEMO_ACCESS_CODE"]
            if local_test else st.text_input("Demo access code", type="password")
        )
        audio_check = st.form_submit_button("Check speaker (no credits)")
        submitted = st.form_submit_button("Start simulated call")

    if submitted or audio_check:
        from dotenv import dotenv_values

        config_path = os.getenv("MARICO_CONFIG_PATH")
        settings = dotenv_values(config_path) if config_path else {}
        settings.update(os.environ)
        try:
            call = create_room_token(
                retailer_id, entered_code, settings, audio_check=audio_check, follow_up_id=follow_up_id
            )
        except ValueError as error:
            st.error(str(error))
            return
        template = Path(__file__).with_name("browser_call.html").read_text(encoding="utf-8")
        payload = json.dumps(call).replace("<", "\\u003c")
        components.html(template.replace("__CALL_CONFIG__", payload), height=145)

