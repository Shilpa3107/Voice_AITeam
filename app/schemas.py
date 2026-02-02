from pydantic import BaseModel
from typing import Optional, List
from .models import CallStatus

class PacketIn(BaseModel):
    sequence: int
    data: str
    timestamp: float

class CallPacketOut(BaseModel):
    id: int
    call_id: str
    sequence: int
    data: str
    timestamp: float

    class Config:
        from_attributes = True

class CallOut(BaseModel):
    id: str
    status: CallStatus
    last_sequence: int
    transcript: Optional[str] = None
    sentiment: Optional[str] = None

    class Config:
        from_attributes = True
