import json

from livekit.agents import function_tool, RunContext

from callback import save_callback
from conversation import normalized_words


_CLOSING_PHRASES = (
    "thank you", "thanks", "goodbye", "bye", "have a nice day",
    "धन्यवाद", "शुक्रिया", "अलविदा", "dhanyavaad", "dhanyavad", "shukriya",
    "ధన్యవాదాలు", "వీడ్కోలు",
    "நன்றி", "விடைபெறுகிறேன்", "ಧನ್ಯವಾದಗಳು", "ವಿದಾಯ",
    "നന്ദി", "വിട", "आभार", "આભાર", "ધન્યવાદ",
    "ধন্যবাদ", "বিদায়", "ଧନ୍ୟବାଦ", "ବିଦାୟ",
)
_NORMALIZED_CLOSINGS = tuple(" " + " ".join(normalized_words(phrase)) + " " for phrase in _CLOSING_PHRASES)


def already_spoke_farewell(session, farewell):
    """Look only at assistant speech after the latest retailer turn."""
    requested = normalized_words(farewell)
    for item in reversed(session.history.items):
        if getattr(item, "role", None) == "user":
            break
        if getattr(item, "role", None) != "assistant" or item.interrupted:
            continue
        spoken = normalized_words(item.text_content or "")
        if spoken and spoken == requested:
            return True
        if any(phrase in " " + " ".join(spoken) + " " for phrase in _NORMALIZED_CLOSINGS):
            return True
    return False


def build_call_tools(retailer_id, ctx, tracker=None):

    callback_record = None
    call_ended = False

    @function_tool
    async def schedule_callback(
        callback_date: str,
        callback_time: str,
        reason: str
    ) -> str:
        """
        Record a callback request after the retailer
        has agreed to a specific date and time.

        Args:
            callback_date: Date in YYYY-MM-DD format.
            callback_time: Time in 24-hour HH:MM format.
            reason: Reason for requesting the callback.
        """

        nonlocal callback_record

        print(
            "\n[TOOL CALLED] schedule_callback:",
            callback_date,
            callback_time
        )

        if call_ended:

            return json.dumps({
                "status": "Failed",
                "reason": "Call already ended"
            })

        if callback_record is not None:

            return json.dumps({
                "status": "Already scheduled",
                "callback": callback_record
            }, ensure_ascii=False)

        result = save_callback(
            retailer_id,
            callback_date,
            callback_time,
            reason,
            follow_up=tracker.order_follow_up if tracker is not None else None,
        )

        if result.get("status") == "Scheduled":

            callback_record = result

            if tracker is not None:

                tracker.record_callback(result)

        return json.dumps(
            result,
            ensure_ascii=False
        )


    @function_tool
    async def end_call(
        context: RunContext,
        reason: str,
        farewell: str,
        follow_up_reason: str = "",
    ) -> None:
        """
        Politely terminate the current call.

        Use when the retailer clearly wants to end
        or after completing the order, callback or
        complaint discussion.

        Never confirm unfinished orders automatically.

        Args:
            reason: Reason for ending the call.
            farewell: One short polite closing sentence
                in the current language. Empty if
                goodbye has already been spoken.
            follow_up_reason: Use needs_more_time, order_not_confirmed,
                stock_unavailable, or retailer_busy if another conversation
                is appropriate and no exact callback time was agreed. Use
                no_follow_up for a wrong contact, refusal of another call or
                opt-out. Otherwise leave empty.
        """

        nonlocal call_ended

        if call_ended:
            return

        call_ended = True

        print("\n[TOOL CALLED] end_call:", reason)

        try:
            await context.wait_for_playout()
            if context.speech_handle.interrupted:
                call_ended = False
                return

            if farewell.strip() and not already_spoke_farewell(context.session, farewell):
                speech = context.session.say(
                    farewell,
                    allow_interruptions=True,
                )
                await speech.wait_for_playout()
                if speech.interrupted or context.speech_handle.interrupted:
                    call_ended = False
                    return
        except BaseException:
            call_ended = False
            raise

        if tracker is not None:

            tracker.finish(
                reason=reason,
                termination_status="COMPLETED",
                follow_up_reason=follow_up_reason or None,
            )

        print("\n[CALL ENDED]", reason)

        ctx.shutdown(reason=reason)


    return [
        schedule_callback,
        end_call
    ]