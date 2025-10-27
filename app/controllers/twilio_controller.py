from fastapi import APIRouter, Form, Request, HTTPException
from fastapi.responses import Response
from app.services.twilio_service import initiate_call, twilio_voice_instructions

router = APIRouter(prefix="/twilio", tags=["Twilio"])

@router.post("/call")
async def call_number(to_phone: str = Form(...)):
    try:
        result = initiate_call(to_phone)
        return {"message": "Call initiated", **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/webhook")
async def twilio_webhook(request: Request):
    try:
        xml_response = twilio_voice_instructions()
        return Response(content=xml_response, media_type="application/xml")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
