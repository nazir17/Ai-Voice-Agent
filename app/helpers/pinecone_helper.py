import os
from pinecone import Pinecone, ServerlessSpec
from app.config import PINECONE_API_KEY, PINECONE_ENV

INDEX_NAME = "voice-agent-index"

# Initialize Pinecone client
pc = Pinecone(api_key=PINECONE_API_KEY)

def init_pinecone():
    # Create index if not exists
    existing_indexes = [i.name for i in pc.list_indexes()]
    if INDEX_NAME not in existing_indexes:
        pc.create_index(
            name=INDEX_NAME,
            dimension=768,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region=PINECONE_ENV or "us-east-1"),
        )

def upsert_vector(id: str, vector: list, metadata: dict):
    index = pc.Index(INDEX_NAME)
    index.upsert(vectors=[{"id": id, "values": vector, "metadata": metadata}])

def query_similar(vector: list, top_k: int = 5):
    index = pc.Index(INDEX_NAME)
    res = index.query(vector=vector, top_k=top_k, include_metadata=True)
    return res
