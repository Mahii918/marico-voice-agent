import json

from livekit.agents import function_tool


LANGUAGE_CODES = {

    "Hindi": "hi-IN",
    "English": "en-IN",
    "Telugu": "te-IN",
    "Tamil": "ta-IN",
    "Kannada": "kn-IN",
    "Malayalam": "ml-IN",
    "Marathi": "mr-IN",
    "Gujarati": "gu-IN",
    "Bengali": "bn-IN",
    "Odia": "od-IN"

}


def build_language_tools(
    tts,
    initial_language,
    tracker=None
):

    current_language = initial_language

    @function_tool
    async def switch_language(language: str) -> str:
        """
        Change the agent's speaking language when
        the retailer explicitly requests another
        language or clearly switches conversation
        language.

        Do not switch merely because the retailer
        uses English product names or occasional
        English words.

        Args:
            language: Name of the requested language.
        """

        nonlocal current_language

        language = language.strip().title()

        print(
            "\n[TOOL CALLED] switch_language:",
            language
        )

        if language not in LANGUAGE_CODES:

            return json.dumps({

                "status": "Unsupported",

                "requested_language": language,

                "current_language": current_language,

                "supported_languages": list(
                    LANGUAGE_CODES.keys()
                )

            })

        if language == current_language:

            return json.dumps({

                "status": "Already active",

                "language": current_language

            })

        try:

            tts.update_options(

                target_language_code=LANGUAGE_CODES[
                    language
                ]

            )

        except Exception as error:

            print(
                "[LANGUAGE SWITCH FAILED]",
                error
            )

            return json.dumps({

                "status": "Failed",

                "current_language": current_language

            })

        previous_language = current_language

        current_language = language

        if tracker is not None:

            tracker.record_language_switch(
                current_language
            )

        print(

            "[LANGUAGE SWITCHED]",

            previous_language,

            "->",

            current_language

        )

        return json.dumps({

            "status": "success",

            "previous_language": previous_language,

            "current_language": current_language,

            "language_code": LANGUAGE_CODES[language]

        })


    return [switch_language]