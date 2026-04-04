import asyncio
import edge_tts
from googletrans import Translator
import base64
import os

translator = Translator()

async def play_speech_directly(text, language="en"):
    error = None
    audio_data = None
    try:
        if language == "ur":
            translated = translator.translate(text, dest='ur')
            text_to_speak = translated.text
            voice = "ur-PK-AsadNeural"
        else:
            text_to_speak = text
            voice = "en-US-AriaNeural"

        communicate = edge_tts.Communicate(text_to_speak, voice)
        filename = "temp_output.mp3"
        await communicate.save(filename)

        with open(filename, "rb") as f:
            audio_data = base64.b64encode(f.read()).decode('utf-8')

        if os.path.exists(filename):
            os.remove(filename)

    except Exception as e:
        error = str(e)
        print("TTS Error:", error)

    return {"audio_data": audio_data, "error": error}
