from fastapi import APIRouter
from event_platform.schemas.event import EventCreate

router = APIRouter()


@router.post("/events")
async def create_event(event: EventCreate):
    return {
        "message": "Event received successfully",
        "event": event
    }