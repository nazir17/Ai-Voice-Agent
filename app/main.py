import uvicorn
from fastapi import FastAPI
from app.controllers.voice_controller import router as voice_router
from app.helpers.db_helper import init_models
from app.controllers.twilio_controller import router as twilio_router
from app.controllers.livekit_controller import router as livekit_router
from app.services.voice_stream import AIVoiceAgent
import os


app = FastAPI(title="AI Voice Agent")

app.include_router(voice_router)
app.include_router(twilio_router)
app.include_router(livekit_router)


@app.on_event("startup")
async def startup_event():
    await init_models()

    
async def start_livekit_session():
    agent = AIVoiceAgent()
    livekit_url = os.getenv("LIVEKIT_URL")
    livekit_token = os.getenv("AI_SERVER_TOKEN")

    if not livekit_url or not livekit_token:
        print("LIVEKIT_URL or AI_SERVER_TOKEN not set in .env")
        return

    await agent.join_room(livekit_url, livekit_token)

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)

