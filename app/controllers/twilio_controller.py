from fastapi import APIRouter, Form, Request, HTTPException, WebSocket
from fastapi.responses import Response
from app.services.twilio_service import initiate_call, twilio_voice_instructions
import base64
import json
from app.helpers.voice_helper import transcribe_audio_gcs, synthesize_text_to_audio_bytes
from app.services.ai_service import get_gemini_reply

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
    print("Twilio stream connected")

    pcm_buffer = bytearray()
    conversation_buffer = ""

    try:
        while True:
            msg = await ws.receive_text()
            data = json.loads(msg)

            event = data.get("event")

            if event == "media":
                payload = data["media"]["payload"]
                chunk = base64.b64decode(payload)
                pcm_buffer.extend(chunk)

            elif event == "stop":
                print("Stream stopped. Processing audio...")

                wav_path = "/tmp/twilio_chunk.wav"
                with open(wav_path, "wb") as f:
                    f.write(pcm_buffer)

                try:
                    transcription = await transcribe_audio_gcs(wav_path)
                    print(f"User said: {transcription}")
                except Exception as e:
                    print(f"[ERROR] Transcription failed: {e}")
                    transcription = ""

                if transcription:
                    ai_reply = await get_gemini_reply(transcription)
                    print(f"AI reply: {ai_reply}")

                    audio_bytes = await synthesize_text_to_audio_bytes(ai_reply)
                    audio_base64 = base64.b64encode(audio_bytes).decode("utf-8")

                    await ws.send_json({
                        "event": "media",
                        "streamSid": data.get("streamSid", "default"),
                        "media": {"payload": audio_base64}
                    })

                pcm_buffer.clear()

            elif event == "connected":
                print("Twilio connected")

            elif event == "start":
                print("Twilio started streaming")

    except Exception as e:
        print(f"Stream error: {e}")
    finally:
        pass


