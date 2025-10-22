from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse
import uuid, tempfile, os, asyncio
from app.services.conversation_service import handle_voice_turn
from google.cloud import storage
import io

router = APIRouter(prefix="/voice", tags=["voice"])

# Helper to upload user audio to GCS (so SpeechClient can read by URI)
async def upload_to_gcs(file: UploadFile, bucket_name: str, dest_name: str) -> str:
    # using blocking google-cloud storage client in threadpool to avoid blocking event loop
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
    # 1) save/upload audio to GCS
    bucket = os.getenv("GCS_AUDIO_BUCKET")
    if not bucket:
        raise HTTPException(status_code=500, detail="GCS_AUDIO_BUCKET not set")
    file_id = f"{session_id}-{uuid.uuid4()}.wav"
    gcs_uri = await upload_to_gcs(audio, bucket, file_id)

    # 2) pass to service
    audio_bytes = await handle_voice_turn(session_id, gcs_uri)

    # 3) return as streaming response (audio/mpeg)
    return StreamingResponse(io.BytesIO(audio_bytes), media_type="audio/mpeg")
