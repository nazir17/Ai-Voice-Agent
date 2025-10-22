from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, func

Base = declarative_base()

class ConversationTurn(Base):
    __tablename__ = "conversation_turns"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(128), index=True)      # user session
    role = Column(String(16))                         # "user" or "assistant"
    text = Column(Text)
    meta_data = Column(JSON, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
