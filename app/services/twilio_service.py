from twilio.twiml.voice_response import VoiceResponse, Connect
from app.configs.twilio_config import client, TWILIO_PHONE_NUMBER, TWILIO_WEBHOOK_URL
import os

def initiate_call(to_phone: str):
    call = client.calls.create(
        to=to_phone,
        from_=TWILIO_PHONE_NUMBER,
        url=TWILIO_WEBHOOK_URL,
    )
    return {"sid": call.sid, "status": call.status}


def twilio_voice_instructions():
    public_url = os.getenv("PUBLIC_BASE_URL")
    stream_url = f"{public_url}/twilio/stream"

    response = VoiceResponse()
    response.say("Hello! This is your AI Voice Agent. How can I help you today?", voice="Polly.Joanna")
    connect = Connect()
    connect.stream(url=stream_url)
    response.append(connect)

    return str(response)
