from typing import Optional
from google.cloud import speech_v1p1beta1 as speech
from google.cloud import texttospeech
import google.generativeai as genai
from app.configs.config import GOOGLE_GENAI_API_KEY


genai.configure(api_key=GOOGLE_GENAI_API_KEY)

async def transcribe_audio_gcs(gcs_uri: str) -> str:
    try:
        client = speech.SpeechClient()
        config = speech.RecognitionConfig(
            encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=16000,
            language_code="en-US",
        )
        audio = speech.RecognitionAudio(uri=gcs_uri)
        response = client.recognize(config=config, audio=audio)
        
        transcripts = [res.alternatives[0].transcript for res in response.results if res.alternatives]
        result = " ".join(transcripts)
        
        return result
    
    except Exception as e:
        print(f"[ERROR] Transcription failed: {str(e)}")
        raise

async def synthesize_text_to_audio_bytes(text: str) -> bytes:
    try:
        client = texttospeech.TextToSpeechClient()
        input_text = texttospeech.SynthesisInput(text=text)
        voice = texttospeech.VoiceSelectionParams(
            language_code="en-US",
            ssml_gender=texttospeech.SsmlVoiceGender.NEUTRAL
        )
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3
        )
        response = client.synthesize_speech(
            input=input_text,
            voice=voice,
            audio_config=audio_config
        )
        
        return response.audio_content
    
    except Exception as e:
        print(f"[ERROR] Speech synthesis failed: {str(e)}")
        raise

def embed_text(text: str) -> list:
    try:
        emb_resp = genai.embed_content(
            model="models/embedding-001",
            content=text
        )
        return emb_resp['embedding']
    
    except Exception as e:
        print(f"[ERROR] Text embedding failed: {str(e)}")
        raise

def build_prompt(user_text: str, retrieved_ctx: Optional[list]) -> str:
    system = "You are a helpful, concise conversational assistant. Speak like a friendly human."
    context_text = "\n".join([m['metadata'].get('text', '') for m in (retrieved_ctx or [])])
    prompt = f"{system}\n\nContext:\n{context_text}\n\nUser: {user_text}\nAssistant:"
    return prompt

def generate_reply(prompt: str) -> str:
    try:
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(prompt)
        return response.text
    
    except Exception as e:
        print(f"[ERROR] Reply generation failed: {str(e)}")
        raise