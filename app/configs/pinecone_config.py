# app/config/pinecone_config.py
import os
from pinecone import Pinecone, ServerlessSpec
from dotenv import load_dotenv

load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "voice-agent-index")

# ✅ Initialize Pinecone client
pc = Pinecone(api_key=PINECONE_API_KEY)

# ✅ Correct configuration (match with your Pinecone console)
cloud = "aws"       # or "gcp" or "azure"
region = "us-east-1"  # check your console for this

# ✅ Create index if it doesn’t exist
if INDEX_NAME not in [idx.name for idx in pc.list_indexes()]:
    pc.create_index(
        name=INDEX_NAME,
        dimension=1536,
        metric="cosine",
        spec=ServerlessSpec(cloud=cloud, region=region)
    )

# ✅ Connect to the index
index = pc.Index(INDEX_NAME)
