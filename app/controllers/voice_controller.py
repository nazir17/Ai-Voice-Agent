from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import Response
import uuid
import os
import asyncio
from app.services.conversation_service import handle_voice_turn
from google.cloud import storage

router = APIRouter(prefix="/voice", tags=["voice"])

async def upload_to_gcs(file: UploadFile, bucket_name: str, dest_name: str) -> str:
    loop = asyncio.get_event_loop()
    tmp = await file.read()
    
    def _upload():
        client = storage.Client()
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(dest_name)
        blob.upload_from_string(tmp, content_type=file.content_type)
        return f"gs://{bucket_name}/{dest_name}"
    
    gcs_uri = await loop.run_in_executor(None, _upload)
    return gcs_uri

@router.post("/talk")
async def talk(session_id: str = Form(...), audio: UploadFile = File(...)):
    bucket = os.getenv("GCS_AUDIO_BUCKET")
    if not bucket:
        raise HTTPException(status_code=500, detail="GCS_AUDIO_BUCKET not set")
    
    file_ext = os.path.splitext(audio.filename)[1] if audio.filename else ".wav"
    file_id = f"{session_id}-{uuid.uuid4()}{file_ext}"
    gcs_uri = await upload_to_gcs(audio, bucket, file_id)

    audio_bytes = await handle_voice_turn(session_id, gcs_uri)

    return Response(
        content=audio_bytes,
        media_type="audio/mpeg",
        headers={
            "Content-Disposition": "attachment; filename=response.mp3",
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Content-Length": str(len(audio_bytes))
        }
    )