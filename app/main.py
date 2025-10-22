import uvicorn
from fastapi import FastAPI
from app.controllers.voice_controller import router as voice_router
from app.helpers.db_helper import init_models
import asyncio

app = FastAPI(title="AI Voice Agent")

app.include_router(voice_router)

@app.on_event("startup")
async def startup_event():
    # initialize DB models
    await init_models()
    # init pinecone inside pinecone_helper import already done, but could call again
    # any other startup (langgraph client init, etc.)

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)
