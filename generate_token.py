import os
from dotenv import load_dotenv
from livekit import api

load_dotenv()

api_key = os.getenv("LIVEKIT_API_KEY")
api_secret = os.getenv("LIVEKIT_API_SECRET")
identity = "ai-voice-agent"

grant = api.VideoGrants(
    room_join=True,
    room="default-room",
    can_publish=True,
    can_subscribe=True,
)

token = api.AccessToken(api_key, api_secret)
token.identity = identity
token.grants = grant

jwt = token.to_jwt()
print("Your AI_SERVER_TOKEN:\n")
print(jwt)
