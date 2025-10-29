import asyncio
from livekit import rtc
from google.cloud import speech_v1p1beta1 as speech
from google.cloud import texttospeech

class AIVoiceAgent:
    def __init__(self):
        self.room: rtc.Room | None = None
        self.speech_client = speech.SpeechClient()
        self.tts_client = texttospeech.TextToSpeechClient()

    async def join_room(self, url: str, token: str):
        self.room = rtc.Room()

        @self.room.on("participant_joined")
        def on_participant_joined(participant: rtc.RemoteParticipant):
            print(f"{participant.identity} joined the room")

        @self.room.on("track_subscribed")
        async def on_track_subscribed(track: rtc.RemoteTrack, publication, participant):
            print(f"Subscribed to track from {participant.identity}")
            if isinstance(track, rtc.RemoteAudioTrack):
                await self.process_audio(track)

        await self.room.connect(url, token)
        print("AI Voice Agent connected to LiveKit room")
        await asyncio.sleep(2)
        await self.room.wait_for_disconnect()

    async def process_audio(self, track: rtc.RemoteAudioTrack):
        print("🎙 Listening for user audio...")

        async for frame in track:
            pass
