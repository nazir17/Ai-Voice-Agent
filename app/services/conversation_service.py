import asyncio
from typing import Optional
from app.helpers.voice_helper import transcribe_audio_gcs, synthesize_text_to_audio_bytes, embed_text, generate_reply, build_prompt
from app.helpers.pinecone_helper import upsert_vector, query_similar, init_pinecone
from app.helpers.db_helper import AsyncSessionLocal, SessionLocal
from app.models.user_conversation import ConversationTurn

init_pinecone()

async def handle_voice_turn(session_id: str, user_audio_gcs_uri: str) -> bytes:
    try:
        user_text = await transcribe_audio_gcs(user_audio_gcs_uri)
        
        if not user_text or user_text.strip() == "":
            raise ValueError("Failed to transcribe audio. The audio may be empty or inaudible.")

        user_emb = embed_text(user_text)
        retrieval = query_similar(user_emb, top_k=3)
        contexts = retrieval['matches'] if 'matches' in retrieval else []

        prompt = build_prompt(user_text, contexts)
        assistant_text = generate_reply(prompt)

        async with AsyncSessionLocal() as session:
            session.add(ConversationTurn(session_id=session_id, role="user", text=user_text))
            session.add(ConversationTurn(session_id=session_id, role="assistant", text=assistant_text))
            await session.commit()

        audio_bytes = await synthesize_text_to_audio_bytes(assistant_text)

        upsert_vector(
            f"{session_id}-user-{int(asyncio.get_event_loop().time())}", 
            user_emb, 
            {"text": user_text, "role": "user"}
        )
        
        return audio_bytes
    
    except Exception as e:
        print(f"[ERROR] Error in handle_voice_turn: {str(e)}")
        raise

def get_conversation_history(session_id: str) -> list:
    try:
        db = SessionLocal()
        turns = db.query(ConversationTurn).filter(
            ConversationTurn.session_id == session_id
        ).all()
        db.close()
        
        if not turns:
            raise ValueError(f"No conversation found for session: {session_id}")
        
        return [
            {
                "id": turn.id,
                "session_id": turn.session_id,
                "role": turn.role,
                "text": turn.text,
                "created_at": turn.created_at.isoformat() if turn.created_at else None
            }
            for turn in turns
        ]
    
    except Exception as e:
        print(f"[ERROR] Error fetching conversation history: {str(e)}")
        raise

def delete_conversation_history(session_id: str) -> dict:
    try:
        db = SessionLocal()
        deleted_count = db.query(ConversationTurn).filter(
            ConversationTurn.session_id == session_id
        ).delete()
        db.commit()
        db.close()
        
        if deleted_count == 0:
            raise ValueError(f"No conversation found to delete for session: {session_id}")
        
        return {
            "message": f"Deleted {deleted_count} conversation turns",
            "session_id": session_id,
            "count": deleted_count
        }
    
    except Exception as e:
        print(f"[ERROR] Error deleting conversation history: {str(e)}")
        raise