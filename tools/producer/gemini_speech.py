"""Shared Gemini 3.8 Flash TTS request format for two-speaker recordings."""

TTS_MODEL = "gemini-3.8-flash-tts"


def multispeaker_body(utterances, voices):
    return {
        "contents": [{"role": "user", "parts": [
            {"text": text, "speechMetadata": {"speaker": speaker, "style": style}}
            for speaker, text, style in utterances
        ]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": [
                {"speaker": speaker, "voiceConfig": {"voice": voice}}
                for speaker, voice in voices
            ]}},
        },
    }
