from fastapi import APIRouter, HTTPException, Query
from livekit import api
import os
from dotenv import load_dotenv

load_dotenv()

router = APIRouter(prefix="/livekit", tags=["LiveKit"])

@router.get("/token")
def get_livekit_token(identity: str = Query(..., description="User or AI identity")):
    try:
        token = api.AccessToken(
            api_key=os.getenv("LIVEKIT_API_KEY"),
            api_secret=os.getenv("LIVEKIT_API_SECRET"),
        )

        token.identity = identity

        grant = api.AccessToken.VideoGrants(
            room_join=True,
            room="ai-voice-room",
            can_publish=True,
            can_subscribe=True
        )

        token.grants = grant

        jwt_token = token.to_jwt()

        return {"identity": identity, "token": jwt_token}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
