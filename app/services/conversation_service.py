import os
import io
import asyncio
from typing import Optional
from google.cloud import speech_v1p1beta1 as speech
from google.cloud import texttospeech
import google.generativeai as genai
from app.helpers.pinecone_helper import upsert_vector, query_similar, init_pinecone
from app.helpers.db_helper import AsyncSessionLocal
from retrying import retry
import httpx
from app.config import GOOGLE_GENAI_API_KEY

# initialize genai
genai.configure(api_key=GOOGLE_GENAI_API_KEY)

# Initialize Pinecone at startup
init_pinecone()

# Speech-to-text (Google)
async def transcribe_audio_gcs(gcs_uri: str) -> str:
    client = speech.SpeechClient()
    config = speech.RecognitionConfig(
        encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
        sample_rate_hertz=16000,
        language_code="en-US",
    )
    audio = speech.RecognitionAudio(uri=gcs_uri)
    response = client.recognize(config=config, audio=audio)
    transcripts = [res.alternatives[0].transcript for res in response.results]
    return " ".join(transcripts)

# Text-to-speech
async def synthesize_text_to_audio_bytes(text: str) -> bytes:
    client = texttospeech.TextToSpeechClient()
    input_text = texttospeech.SynthesisInput(text=text)
    voice = texttospeech.VoiceSelectionParams(language_code="en-US", ssml_gender=texttospeech.SsmlVoiceGender.NEUTRAL)
    audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)
    response = client.synthesize_speech(input=input_text, voice=voice, audio_config=audio_config)
    return response.audio_content

# Embeddings via google generative ai (pseudocode wrapper — adjust per SDK)
def embed_text(text: str) -> list:
    # Depending on google.genai API (replace method per actual SDK)
    emb_resp = genai.embeddings.create(model="embed-text-1", input=text)
    return emb_resp.data[0].embedding

# Compose prompt using retrieved context
def build_prompt(user_text: str, retrieved_ctx: Optional[list]) -> str:
    system = "You are a helpful, concise conversational assistant. Speak like a friendly human."
    context_text = "\n".join([m['metadata'].get('text','') for m in (retrieved_ctx or [])])
    prompt = f"{system}\n\nContext:\n{context_text}\n\nUser: {user_text}\nAssistant:"
    return prompt

# Generate reply via google genai
def generate_reply(prompt: str) -> str:
    # simple synchronous call to genai models (adjust params to your available model)
    resp = genai.generate_text(model="chat-bison", prompt=prompt, max_output_tokens=400)
    return resp.text

# High level: handle user audio and return audio bytes reply
async def handle_voice_turn(session_id: str, user_audio_gcs_uri: str):
    # 1) STT
    user_text = await transcribe_audio_gcs(user_audio_gcs_uri)

    # 2) embeddings + retrieval
    user_emb = embed_text(user_text)
    retrieval = query_similar(user_emb, top_k=3)
    contexts = retrieval['matches'] if 'matches' in retrieval else []

    # 3) generate reply
    prompt = build_prompt(user_text, contexts)
    assistant_text = generate_reply(prompt)

    # 4) store in DB (async)
    async with AsyncSessionLocal() as session:
        from app.models.user_conversation import ConversationTurn
        session.add(ConversationTurn(session_id=session_id, role="user", text=user_text))
        session.add(ConversationTurn(session_id=session_id, role="assistant", text=assistant_text))
        await session.commit()

    # 5) TTS
    audio_bytes = await synthesize_text_to_audio_bytes(assistant_text)
    # 6) Optionally upsert user turn to pinecone
    upsert_vector(f"{session_id}-user-{int(asyncio.get_event_loop().time())}", user_emb, {"text": user_text, "role":"user"})
    return audio_bytes
