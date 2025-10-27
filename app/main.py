import uvicorn
from fastapi import FastAPI
from app.controllers.voice_controller import router as voice_router
from app.helpers.db_helper import init_models
from app.controllers.twilio_controller import router as twilio_router


app = FastAPI(title="AI Voice Agent")

app.include_router(voice_router)
app.include_router(twilio_router)


@app.on_event("startup")
async def startup_event():
    await init_models()

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)
