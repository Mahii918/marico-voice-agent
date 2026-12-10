"""Apply the language of a clear, completed retailer turn before replying."""

import unicodedata
from collections import Counter

from livekit.agents import Agent

from language_tools import LANGUAGE_CODES

_LANGUAGE_BY_TAG = {code.split("-")[0]: name for name, code in LANGUAGE_CODES.items()}
_LANGUAGE_BY_TAG["or"] = "Odia"
_SCRIPTS = {
    "BENGALI": "Bengali",
    "GUJARATI": "Gujarati",
    "KANNADA": "Kannada",
    "MALAYALAM": "Malayalam",
    "ORIYA": "Odia",
    "TAMIL": "Tamil",
    "TELUGU": "Telugu",
}
_ENGLISH_CUES = {
    "am", "are", "can", "could", "do", "does", "have", "how", "is", "it",
    "me", "my", "need", "please", "the", "this", "want", "what", "when",
    "where", "which", "why", "will", "would", "you", "your",
}
_SHORT_ACKNOWLEDGMENTS = {
    "okay", "ok", "yes", "no", "thank you", "thanks", "haan", "ji", "nahi",
    "हाँ", "हां", "नहीं", "ठीक है", "धन्यवाद", "जी हाँ", "जी नहीं",
}


def normalized_words(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return "".join(
        char if unicodedata.category(char)[0] in "LMN" else " "
        for char in normalized
    ).split()


def infer_reply_language(text, detected_tag, current_language):
    words = normalized_words(text)
    if not words or " ".join(words) in _SHORT_ACKNOWLEDGMENTS:
        return None

    tag = str(detected_tag or "").lower().replace("_", "-").split("-")[0]
    detected = _LANGUAGE_BY_TAG.get(tag)
    if tag and tag not in {"unknown", "und", "mul"} and detected is None:
        return None

    scripts = [
        unicodedata.name(char, "").split(" ", 1)[0]
        for char in text if char.isalpha()
    ]
    if not scripts:
        return None
    word_scripts = Counter(
        unicodedata.name(char, "").split(" ", 1)[0]
        for word in words
        if (char := next((letter for letter in word if letter.isalpha()), None))
    )
    for script in set(scripts) - {"LATIN"}:
        count = scripts.count(script)
        has_word_majority = word_scripts[script] >= 3 and (
            word_scripts[script] * 2 > word_scripts.total()
        )
        if not has_word_majority and (count < 3 or count * 2 <= len(scripts)):
            continue
        if script == "DEVANAGARI":
            if detected in {"Hindi", "Marathi"}:
                return detected
            return current_language if current_language in {"Hindi", "Marathi"} else "Hindi"
        return _SCRIPTS.get(script)

    if len(words) < 3:
        return None
    if detected and detected != "English":
        return detected
    if set(scripts) == {"LATIN"} and set(words).intersection(_ENGLISH_CUES):
        return "English" if detected == "English" else None
    return None


class RetailerConversationAgent(Agent):
    def __init__(self, *, switch_language, tracker, **kwargs):
        super().__init__(**kwargs)
        self._switch_language = switch_language
        self._tracker = tracker
        self._final_transcript = None

    def remember_transcript(self, event):
        if event.is_final and event.transcript.strip():
            self._final_transcript = (normalized_words(event.transcript), event.language)

    async def on_user_turn_completed(self, turn_ctx, new_message):
        text = new_message.text_content or ""
        final, self._final_transcript = self._final_transcript, None
        words = normalized_words(text)
        tag = final[1] if final and final[0] and words[-len(final[0]):] == final[0] else None
        active = self._tracker.current_language
        detected = infer_reply_language(text, tag, active)
        if detected and detected != active:
            await self._switch_language(language=detected)
        turn_ctx.add_message(
            role="system",
            content=(
                f"Current speaking language: {self._tracker.current_language}. "
                "Answer in this language. If the retailer explicitly requests a different "
                "supported language, or clearly uses another language that the automatic "
                "selection missed, call switch_language before speaking. Do not ask for "
                "permission to follow a clear switch. Keep the existing order and context."
            ),
        )

