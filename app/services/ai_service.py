import base64
import google.generativeai as genai
from pydub import AudioSegment
import io
import os
import json


genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

async def process_audio_event(event_data: str):
    try:
        event = json.loads(event_data)
        if event.get("event") != "media":
            return None

        payload = event["media"]["payload"]
        audio_bytes = base64.b64decode(payload)
        audio_segment = AudioSegment(
            audio_bytes,
            frame_rate=8000,
            sample_width=1,
            channels=1
        )
        wav_buffer = io.BytesIO()
        audio_segment.export(wav_buffer, format="wav")
        wav_buffer.seek(0)

        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(
            [("audio/wav", wav_buffer.read()), "Transcribe this audio."]
        )
        text = response.text.strip() if response.text else ""
        return text

    except Exception as e:
        print(f"[ERROR] Transcription failed: {e}")
        return None


async def get_gemini_reply(user_text: str):
    try:
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(user_text)
        return response.text.strip()
    except Exception as e:
        print(f"[ERROR] Gemini reply failed: {e}")
        return "Sorry, I had trouble understanding that."
