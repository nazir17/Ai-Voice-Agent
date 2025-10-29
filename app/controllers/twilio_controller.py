from fastapi import APIRouter, Form, Request, HTTPException, WebSocket
from fastapi.responses import Response
from app.services.twilio_service import initiate_call, twilio_voice_instructions
import base64
import json
import os
from app.helpers.voice_helper import synthesize_text_to_audio_bytes
from google.cloud import speech_v1p1beta1 as speech
import google.generativeai as genai

router = APIRouter(prefix="/twilio", tags=["Twilio"])

@router.post("/call")
async def call_number(to_phone: str = Form(...)):
    try:
        result = initiate_call(to_phone)
        return {"message": "Call initiated", **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/webhook")
async def twilio_webhook(request: Request):
    try:
        xml_response = twilio_voice_instructions()
        return Response(content=xml_response, media_type="application/xml")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.websocket("/stream")
async def twilio_stream(ws: WebSocket):
    await ws.accept()
    print("Twilio WebSocket connected")

    genai.configure(api_key = os.getenv("GOOGLE_API_KEY"))
    model = genai.GenerativeModel("gemini-2.0-flash")

    speech_client = speech.SpeechClient()
    config = speech.RecognitionConfig(
        encoding=speech.RecognitionConfig.AudioEncoding.MULAW,
        sample_rate_hertz=8000,
        language_code="en-US",
    )

    streaming_config = speech.StreamingRecognitionConfig(
        config=config,
        interim_results=True
    )

    requests = []
    buffer = b""
    conversation_context = ""

    try:
        while True:
            msg = await ws.receive_text()
            event = json.loads(msg)

            if event.get("event") == "media":
                chunk = event["media"]["payload"]
                audio_chunk = base64.b64decode(chunk)
                buffer += audio_chunk
                requests.append(speech.StreamingRecognizeRequest(audio_content=audio_chunk))

            elif event.get("event") == "stop":
                print("Stream stopped. Processing audio...")
                if not buffer:
                    print("No audio data received.")
                    continue

                responses = speech_client.streaming_recognize(streaming_config, iter(requests))
                user_text = ""
                for response in responses:
                    for result in response.results:
                        if result.is_final:
                            user_text += result.alternatives[0].transcript

                if user_text.strip():
                    print(f"User said: {user_text}")
                    conversation_context += f"User: {user_text}\nAssistant:"

                    ai_reply = model.generate_content(conversation_context).text
                    print(f"AI: {ai_reply}")

                    audio_bytes = await synthesize_text_to_audio_bytes(ai_reply)

                    await ws.send_text(json.dumps({
                        "event": "media",
                        "media": {
                            "track": "outbound",
                            "payload": base64.b64encode(audio_bytes).decode("utf-8")
                        }
                    }))

                    conversation_context += ai_reply + "\n"

                buffer = b""
                requests = []

            elif event.get("event") == "start":
                print("Twilio started streaming")

    except Exception as e:
        print(f"Stream error: {e}")
    finally:
        print("WebSocket closed")
        pass

