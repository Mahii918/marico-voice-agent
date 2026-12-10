import asyncio
import math
from array import array
import json
import os
import sys

from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from livekit import agents, rtc
from livekit.agents import AgentSession
from livekit.plugins import sarvam, silero

from retailer import get_retailer, can_call
from browser_demo import AGENT_NAME, MAX_CALL_SECONDS, claim_call
from prompts import build_prompt, retailer_greeting
from tools import build_tools
from call_tools import build_call_tools
from complaint_tools import build_complaint_tools
from cross_sell_prompt import CROSS_SELL_INSTRUCTIONS
from call_tracker import CallTracker
from callback import load_order_follow_up
from conversation import RetailerConversationAgent
from silence_recovery import install_silence_recovery

from language_tools import (
    LANGUAGE_CODES,
    build_language_tools
)


load_dotenv(dotenv_path=os.getenv("MARICO_CONFIG_PATH"))


def warm_windows_audio_resamplers():
    """Initialize LiveKit's native FFT cache before any voice job can use it."""
    if sys.platform != "win32":
        return

    # Upstream race: https://github.com/livekit/rust-sdks/issues/1614
    rate_pairs = (
        (22050, 24000), (24000, 16000), (48000, 24000),
        (48000, 16000), (44100, 24000), (24000, 48000),
    )
    for source_rate, target_rate in rate_pairs:
        samples = source_rate // 10
        # A nonzero PCM frame exercises the native conversion path.
        frame = rtc.AudioFrame(b"\x01\x00" * samples, source_rate, 1, samples)
        for quality in rtc.AudioResamplerQuality:
            resampler = rtc.AudioResampler(source_rate, target_rate, quality=quality)
            resampler.push(frame)
            resampler.flush()

    print("[AUDIO STARTUP] Native resamplers initialized serially", flush=True)




async def play_browser_test_sound(ctx):
    print('[BROWSER SPEAKER CHECK] Connecting to room', flush=True)
    await ctx.connect()
    print('[BROWSER SPEAKER CHECK] Room connected', flush=True)
    source = rtc.AudioSource(sample_rate=24000, num_channels=1)
    track = rtc.LocalAudioTrack.create_audio_track("speaker-check", source)
    try:
        await asyncio.wait_for(ctx.room.local_participant.publish_track(track), timeout=10)
        print('[BROWSER SPEAKER CHECK] Track published', flush=True)
        await asyncio.sleep(0.75)
        samples = array("h", (
            int(5200 * math.sin(2 * math.pi * 440 * frame / 24000))
            if frame % 12000 < 7000 else 0
            for frame in range(48000)
        ))
        for offset in range(0, len(samples), 480):
            await source.capture_frame(rtc.AudioFrame(
                data=samples[offset:offset + 480].tobytes(),
                sample_rate=24000, num_channels=1, samples_per_channel=480,
            ))
        await source.wait_for_playout()
        print("[BROWSER SPEAKER CHECK] Audio sent; no Sarvam session")
    finally:
        await source.aclose()
        ctx.shutdown(reason="Speaker check ended")


async def entrypoint(ctx: agents.JobContext):

    retailer_id = os.getenv(
        "RETAILER_ID",
        "R002"
    ).strip().upper()

    if ctx.job.agent_name != AGENT_NAME and not can_call(retailer_id):

        print("CALL BLOCKED: Retailer not eligible")

        return

    browser_call = ctx.job.agent_name == AGENT_NAME
    follow_up = None
    if browser_call:
        try:
            metadata = json.loads(ctx.job.metadata)
            if metadata.get("audio_check") is True:
                await play_browser_test_sound(ctx)
                return
            retailer_id = metadata["retailer_id"]
            if metadata.get("follow_up_id"):
                follow_up = load_order_follow_up(retailer_id, metadata["follow_up_id"])
                if follow_up is None:
                    ctx.shutdown(reason="Order follow-up no longer available")
                    return
        except (ValueError, TypeError, KeyError):
            ctx.shutdown(reason="Invalid demo retailer")
            return
        if not isinstance(retailer_id, str) or not can_call(retailer_id):
            ctx.shutdown(reason="Demo retailer ineligible")
            return

    retailer = get_retailer(retailer_id)

    language = retailer["Preferred_Language"]

    language_code = LANGUAGE_CODES.get(language)

    if language_code is None:

        print(
            f"CALL BLOCKED: Unsupported language: {language}"
        )

        print("Human language support required.")

        return


    # CREATE CALL TRACKER

    if browser_call:
        if not claim_call(
            os.getenv("MARICO_DEMO_ACCESS_CODE", ""),
            follow_up["callback_id"] if follow_up else None,
        ):
            ctx.shutdown(reason="Demo access already used or disabled")
            return
        timer = asyncio.get_running_loop().call_later(
            MAX_CALL_SECONDS, lambda: ctx.shutdown(reason="Demo time limit")
        )

        async def cancel_demo_timer():
            timer.cancel()

        ctx.add_shutdown_callback(cancel_demo_timer)

    tracker = CallTracker(retailer_id)
    tracker.order_follow_up = follow_up


    # SHUTDOWN FALLBACK

    async def on_shutdown(reason="Unknown shutdown"):

        if not tracker.finished:

            tracker.finish(

                reason=str(reason),

                termination_status="INCOMPLETE"

            )


    ctx.add_shutdown_callback(on_shutdown)


    try:

        now = datetime.now(
            ZoneInfo("Asia/Kolkata")
        )

        prompt = build_prompt(retailer_id)
        if follow_up:
            prompt += """

            ORDER CONFIRMATION FOLLOW-UP:
            After verifying the shop and that the person is authorized and
            available, explain that you are following up on their unconfirmed
            order. Use get_order_summary to retrieve and read the draft.
            Explain any unavailable items before seeking confirmation of the
            current complete order. Reconfirm changes with a fresh readback.
            Never say the draft was already placed.
            If they decline the draft, call confirm_order with confirmed=False
            and respect their decision. Ask for a callback only if they want one.
            """

        prompt = prompt.replace(

            "Callback recording is not connected yet.",

            "Callback recording is now available."

        )

        prompt = prompt.replace(

            "Never claim that a callback has been scheduled.",

            "Only claim a callback request was recorded "
            "after a successful schedule_callback result."

        )


        prompt += f"""

        CURRENT DATE AND TIME:

        Current date: {now.strftime("%Y-%m-%d")}
        Current time: {now.strftime("%H:%M")}
        Day: {now.strftime("%A")}
        Timezone: Asia/Kolkata (IST)

        Preferred calling window:
        {retailer["Preferred_Calling_Window"]}


        UPDATED CALLBACK RULES:

        These rules supersede earlier callback limitations.

        - Callback recording is available through
          schedule_callback.

        - If the retailer is busy or requests a later call,
          stop product recommendations immediately.

        - Ask for a convenient callback date and time.

        - Interpret tomorrow using the current date above.

        - Clarify ambiguous morning or evening times.

        - Ask for a specific time if the response is vague.

        - Ask only one clarification question at a time.

        - Prefer the retailer's preferred calling window,
          but respect explicitly requested alternatives.

        - Repeat the agreed date and time and obtain
          confirmation before recording the callback.

        - Call schedule_callback with the exact date,
          time and reason.

        - Acknowledge successful callback recording only
          after status Scheduled or Already scheduled.

        - Say the callback request has been recorded.

        - Never promise that you personally will call
          at the requested time.

        - If the retailer needs more time, is temporarily unavailable,
          or requested stock is unavailable, first try to agree on a
          specific callback time. If no time is agreed and a follow-up
          is appropriate, use end_call with follow_up_reason set to
          needs_more_time, retailer_busy, or stock_unavailable.
          Use order_not_confirmed when the retailer wants to revisit
          the order but gave no more specific reason.
        - For wrong numbers or retailers who decline another call,
          set follow_up_reason to no_follow_up.
        - A suggested time is an internal record. Do not say a time
          was agreed unless schedule_callback succeeded.
        - Actual automated redialing is not implemented.

        - If the tool fails, explain the issue and ask
          for a valid date or time.

        - Do not resume sales recommendations after
          recording a callback.

        - Never automatically confirm an unfinished order.

        - When an interrupted call already has validated items, the system
          may preserve the draft for an order-confirmation follow-up.
        - If the retailer explicitly declines an existing draft, call
          confirm_order with confirmed=False before ending.
        - Never promise that an unfinished order will
          be available during the next call.


        COMPLAINT HANDLING RULES:

        These rules supersede earlier complaint limitations.

        - Complaint recording is available through
          register_complaint.

        - Immediately prioritize previous order issues.

        - Stop sales recommendations while handling
          complaints.

        - Acknowledge the inconvenience politely.

        - Do not argue with the retailer or assign blame.

        - Record complaints as reported by the retailer,
          not as independently verified facts.

        - Ask only relevant questions.

        - Collect product name, pack size and affected
          quantities whenever applicable.

        - Ask for an order or invoice reference if available.

        - Continue without it if the retailer does not know.

        - Never invent order IDs or invoice numbers.

        - Do not repeatedly ask for unavailable details.

        - Summarize the complaint and obtain confirmation
          before registering it.

        - Use these complaint categories:

            incorrect_order
            missing_products
            damaged_products
            billing_issue
            product_quality
            delayed_delivery
            other

        - Use register_complaint to record the complaint.

        - Preserve the retailer's reported facts.

        - If the tool returns status Open or Already recorded,
          acknowledge recording for human review.

        - If the tool fails, do not claim success.

        - Never invent refunds, replacements,
          compensation or resolutions.

        - Never promise a resolution deadline.

        - Never claim a human representative has already
          received or reviewed the complaint.

        - Never claim live human transfer is available.

        - For product quality or safety concerns,
          prioritize human review and do not encourage
          use or sale of the affected product.

        - Do not read long internal complaint IDs aloud
          unless specifically requested.

        - After recording a complaint, continue with a
          new order only if the retailer is willing.

        - Respect the retailer's decision to leave.

        - Never pressure the retailer to purchase products
          after raising a complaint.


        UNSUPPORTED QUERIES AND UPSELLING:

        - If a query cannot be resolved using the available tools,
          state the limitation. Offer to record it for human review
          through register_complaint with category other. Confirm the
          description and obtain consent before recording it.
        - Say the request was recorded only after a successful tool result.
          Do not promise a transfer, resolution or response time.
        - If the retailer indicates higher demand or wants fewer stockouts,
          offer at most one higher quantity of the same SKU. Check current
          stock and selling unit with get_product_details. Keep the suggested
          total within stock and relevant to the retailer's stated need.
          Keep the existing quantity unless the retailer clearly agrees
          to the new total. Use update_quantity for an existing line.
        - Skip upselling when the retailer is busy, has declined, is handling
          a complaint or callback, or is reviewing the final order summary.
          A larger quantity of the same SKU is not a cross-sell.

        CALL TERMINATION RULES:

        - The end_call tool is available.

        - When the retailer clearly says goodbye,
          asks to disconnect or wants to leave,
          use end_call.

        - Never automatically confirm unfinished orders.

        - Communicate successful order confirmation
          before ending the call.

        - Communicate successful callback or complaint
          recording before ending the call.

        - Let end_call speak the sole closing line. Any separate
          order, callback or complaint acknowledgment should
          contain the outcome without a thank-you or goodbye.
        - If any closing thanks or goodbye was already spoken
          this turn, use end_call with an empty farewell.

        - Do not repeatedly exchange goodbye messages.

        - Do not restart the conversation after closing.

        - Do not interpret every okay or thank you
          as a request to end the call.

        - Never end the call while the retailer is
          still modifying or confirming an order.


        ADDITIONAL CONVERSATION RULES:

        - Purchase frequency describes how often the
          retailer typically purchases.

        - Purchase frequency is NOT the number of days
          since the retailer's last purchase.

        - Never confuse these values.

        - Do not repeatedly recommend the same product
          after the retailer declines or ignores it.

        - Finish handling the retailer's current request
          before suggesting another product.

        - Avoid technical terms such as cart.

        - Prefer natural expressions such as:

          "जी, मैंने आपके ऑर्डर में शामिल कर लिया है।"

        - Never speak internal product or retailer IDs.

        - Maintain respectful, gender-neutral expressions
          when addressing the retailer.

        - Use feminine grammatical expressions
          when referring to yourself in Hindi.

        """


        prompt += CROSS_SELL_INSTRUCTIONS


        prompt += f"""

        MULTILINGUAL CONVERSATION RULES — MANDATORY:

        These rules supersede earlier language instructions.

        Initial conversation language: {language}

        Supported speaking languages:

            Hindi
            English
            Telugu
            Tamil
            Kannada
            Malayalam
            Marathi
            Gujarati
            Bengali
            Odia

        - Start the conversation in the retailer's
          preferred language.

        - Do not use an unrelated language.

        - The switch_language tool is available.

        - If the retailer explicitly requests a different
          supported language, call switch_language
          before speaking your next response.

        - If the retailer clearly changes the conversation
          language, reply in that language on the same turn.
          A clear change needs no permission or announcement.
          If the automatic language selection missed it, call
          switch_language before any words are spoken.

        - Do not switch languages merely because the
          retailer uses English product names, numbers,
          technical terms or occasional English words.

        - Hindi-English and regional-language-English
          mixed speech is acceptable.

        - When the intended language is unclear,
          ask which language the retailer prefers.

        - Use the English language name as the
          switch_language tool argument.

        - After a successful switch, respond in the
          newly selected language.

        - Continue in that language until the retailer
          requests or clearly changes to another language.

        - Do not announce a successful language switch
          before receiving a successful tool response.

        - If the tool returns Already active, continue
          in the current language.

        - If the requested language is unsupported,
          politely offer a supported alternative.

        - Never claim to support Assamese speech output.

        - If switching fails, continue in the previous
          language and explain the limitation politely.

        - Never restart the introduction after switching.

        - Never ask the retailer to repeat their identity
          merely because the language changed.

        - Preserve all existing products, quantities,
          prices and conversation context.

        - Preserve any pending callback or complaint
          discussion.

        - Do not translate or alter official product
          names in a way that changes their identity.

        - Use the same business tools regardless
          of the conversation language.

        - Read the final order summary in the currently
          selected conversation language.

        - Obtain explicit order confirmation regardless
          of which language the retailer uses.


        BUSINESS EVENT TRACKING RULES:

        - Follow the cross-sell tool sequence exactly.

        - Record the exact recommended product using
          record_cross_sell_offer before presenting it.

        - Never record an independently requested product
          as an AI cross-sell offer.

        - Set accepted_cross_sell=True only when the
          retailer explicitly accepts the recorded offer.

        - Otherwise use accepted_cross_sell=False.

        - Never invent orders, confirmations,
          complaints, callbacks or acceptance.

        - Never discuss internal analytics, event logs,
          call IDs or tracking mechanisms with the retailer.

        """


        # SPEECH RECOGNITION

        stt = sarvam.STT(

            model="saaras:v3",

            language="unknown",

            mode="codemix"

        )


        # SPEECH GENERATION

        tts = sarvam.TTS(

            model="bulbul:v3",

            speaker="priya",
            pace=1.0,
            temperature=0.2,

            target_language_code=language_code

        )


        # REGISTER ALL TOOLS WITH THE SAME TRACKER

        language_tools = build_language_tools(tts, language, tracker=tracker)
        registered_tools = (

            build_tools(
                retailer_id,
                tracker=tracker
            )

            + build_call_tools(
                retailer_id,
                ctx,
                tracker=tracker
            )

            + build_complaint_tools(
                retailer_id,
                tracker=tracker
            )

            + language_tools

        )


        print("\nStarting simulated call")

        print("Call ID:", tracker.call_id)

        print("Retailer:", retailer["Retailer_Name"])

        print("Language:", language)

        print("Distributor:", retailer["Distributor_ID"])

        print(

            "Number of registered tools:",

            len(registered_tools)

        )

        print("Cross-sell instructions: Enabled")

        print("STT language detection: Automatic")

        print("Dynamic language switching: Enabled")

        print("Business event tracking: Enabled")


        # CREATE AGENT SESSION

        session = AgentSession(

            stt=stt,

            llm=sarvam.LLM(

                model="sarvam-105b"

            ),

            tts=tts,

            vad=silero.VAD.load(),
            user_away_timeout=None,
            turn_handling={
                "turn_detection": "vad",
                "preemptive_generation": {"enabled": False},
                "interruption": {
                    "mode": "vad",
                    "min_duration": 0.2,
                    "min_words": 0,
                    "resume_false_interruption": True,
                },
            }

        )


        # TRACK SESSION CLOSURE

        @session.on("close")
        def on_session_close(event):

            if tracker.finished:
                return

            error = getattr(
                event,
                "error",
                None
            )

            reason = str(
                getattr(
                    event,
                    "reason",
                    "Session closed"
                )
            )

            tracker.finish(

                reason=reason,

                termination_status=(
                    "FAILED"
                    if error is not None
                    else "INCOMPLETE"
                )

            )


        # START SESSION

        voice_agent = RetailerConversationAgent(
            instructions=prompt,
            tools=registered_tools,
            switch_language=language_tools[0],
            tracker=tracker,
        )
        session.on("user_input_transcribed", voice_agent.remember_transcript)
        await session.start(room=ctx.room, agent=voice_agent)

        await ctx.connect()


        arm_silence_recovery = install_silence_recovery(session, ctx, tracker)
        greeting = session.say(
            retailer_greeting(language, retailer["Retailer_Name"]),
            allow_interruptions=True,
        )
        if browser_call:
            await asyncio.wait_for(greeting.wait_for_playout(), timeout=15)
        else:
            await greeting.wait_for_playout()
        arm_silence_recovery()



    except Exception as error:

        print("\n[CALL ERROR]", str(error))

        tracker.finish(

            reason=str(error),

            termination_status="FAILED"

        )

        raise


if __name__ == "__main__":

    retailer_id = os.getenv(

        "RETAILER_ID",

        "R002"

    ).strip().upper()

    if "console" in sys.argv and not can_call(retailer_id):

        print("CALL BLOCKED: Retailer not eligible")

    else:

        warm_windows_audio_resamplers()
        agents.cli.run_app(

            agents.WorkerOptions(

                entrypoint_fnc=entrypoint,
                agent_name="" if "console" in sys.argv else AGENT_NAME,
                num_idle_processes=1,

            )

        )