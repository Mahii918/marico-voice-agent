"""Recover from a quiet or missed retailer turn using the active call voice."""

import asyncio
import logging

from callback import save_no_response_follow_up

SILENCE_SECONDS = 5

# Two checks and a closing line, in each configured speaking language.
SILENCE_LINES = {
    "English": ("Sorry, I missed that. Could you repeat it?", "Can you hear me?", "I'll end the call for now. Thank you."),
    "Hindi": ("माफ़ कीजिए, मैं सुन नहीं पाई। क्या आप फिर से कहेंगे?", "क्या मेरी आवाज़ आ रही है?", "मैं अभी कॉल समाप्त कर रही हूँ। धन्यवाद।"),
    "Telugu": ("క్షమించండి, నాకు వినిపించలేదు. మళ్లీ చెబుతారా?", "నా మాట వినిపిస్తోందా?", "ప్రస్తుతానికి కాల్ ముగిస్తున్నాను. ధన్యవాదాలు."),
    "Tamil": ("மன்னிக்கவும், கேட்கவில்லை. மீண்டும் சொல்வீர்களா?", "என் குரல் கேட்கிறதா?", "இப்போதைக்கு அழைப்பை முடிக்கிறேன். நன்றி."),
    "Kannada": ("ಕ್ಷಮಿಸಿ, ನನಗೆ ಕೇಳಿಸಲಿಲ್ಲ. ಮತ್ತೆ ಹೇಳುತ್ತೀರಾ?", "ನನ್ನ ಮಾತು ಕೇಳಿಸುತ್ತಿದೆಯೇ?", "ಸದ್ಯಕ್ಕೆ ಕರೆಯನ್ನು ಮುಗಿಸುತ್ತೇನೆ. ಧನ್ಯವಾದಗಳು."),
    "Malayalam": ("ക്ഷമിക്കണം, കേട്ടില്ല. വീണ്ടും പറയാമോ?", "എന്റെ ശബ്ദം കേൾക്കുന്നുണ്ടോ?", "ഇപ്പോൾ കോൾ അവസാനിപ്പിക്കുകയാണ്. നന്ദി."),
    "Marathi": ("क्षमस्व, मला ऐकू आलं नाही. पुन्हा सांगाल का?", "माझा आवाज ऐकू येतोय का?", "मी आत्ता कॉल संपवते. धन्यवाद."),
    "Gujarati": ("માફ કરશો, મને સાંભળાયું નહીં. ફરી કહેશો?", "મારો અવાજ સંભળાય છે?", "હમણાં કૉલ પૂરો કરું છું. આભાર."),
    "Bengali": ("দুঃখিত, শুনতে পাইনি। আবার বলবেন?", "আমার কথা শুনতে পাচ্ছেন?", "আপাতত কলটা শেষ করছি। ধন্যবাদ।"),
    "Odia": ("କ୍ଷମା କରିବେ, ମୁଁ ଶୁଣିପାରିଲି ନାହିଁ। ପୁଣି କହିବେ କି?", "ମୋ କଥା ଶୁଣିପାରୁଛନ୍ତି କି?", "ଏବେ କଲ୍ ଶେଷ କରୁଛି। ଧନ୍ୟବାଦ।"),
}


def install_silence_recovery(session, ctx, tracker, delay=SILENCE_SECONDS):
    loop = asyncio.get_running_loop()
    timer = None
    task = None
    armed = False
    retries = 0

    def cancel_timer():
        if timer is not None:
            timer.cancel()

    def update_timer():
        nonlocal timer
        cancel_timer()
        if (
            armed
            and not tracker.finished
            and task is None
            and session.agent_state == "listening"
            and session.user_state == "listening"
        ):
            timer = loop.call_later(delay, start_recovery)

    def start_recovery():
        nonlocal task
        task = loop.create_task(recover())

    async def recover():
        nonlocal task, retries, armed
        try:
            if tracker.finished or session.user_state != "listening" or session.agent_state != "listening":
                return
            lines = SILENCE_LINES[tracker.current_language]
            closing = retries >= len(lines) - 1
            speech = session.say(lines[min(retries, len(lines) - 1)], allow_interruptions=True)
            if not closing:
                retries += 1
                tracker.record_event("NO_RESPONSE_REPROMPT", {"attempt": retries})
            await speech.wait_for_playout()
            if (
                not closing
                or speech.interrupted
                or retries < len(lines) - 1
                or tracker.finished
                or session.user_state != "listening"
            ):
                return

            armed = False
            try:
                if (
                    not tracker.callbacks and tracker.order is None
                    and (tracker.draft_cart is None or not tracker.draft_cart.items)
                    and not tracker.order_follow_up
                ):
                    follow_up = save_no_response_follow_up(tracker.retailer_id, tracker.call_id)
                    if follow_up.get("status") == "Needs scheduling":
                        tracker.record_callback(follow_up)
            except OSError:
                logging.exception("Could not save the no-response follow-up")
                tracker.record_event("NO_RESPONSE_FOLLOW_UP_FAILED")
            try:
                tracker.finish(reason="No response during call", termination_status="INCOMPLETE")
            finally:
                ctx.shutdown(reason="No response during call")
        except Exception:
            armed = False
            logging.exception("Silence recovery failed")
        finally:
            task = None
            update_timer()

    @session.on("user_input_transcribed")
    def on_transcript(event):
        nonlocal retries
        if event.is_final and event.transcript.strip():
            retries = 0
            update_timer()

    @session.on("user_state_changed")
    @session.on("agent_state_changed")
    def on_state(_event):
        update_timer()

    @session.on("close")
    def on_close(_event):
        nonlocal armed
        armed = False
        cancel_timer()

    def arm():
        nonlocal armed
        armed = True
        update_timer()

    return arm

