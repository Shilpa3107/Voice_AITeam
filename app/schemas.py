"""
Pydantic schemas for request validation and response serialization.
Ensures data integrity across the API boundary.
"""
from pydantic import BaseModel
from typing import Optional, List
from .models import CallStatus

class PacketIn(BaseModel):
    """Schema for incoming audio metadata packets."""
    sequence: int
    data: str
    timestamp: float

class CallPacketOut(BaseModel):
    """Schema for outgoing packet details."""
    id: int
    call_id: str
    sequence: int
    data: str
    timestamp: float

    class Config:
        from_attributes = True

class CallOut(BaseModel):
    """Schema for outgoing call status and results."""
    id: str
    status: CallStatus
    last_sequence: int
    transcript: Optional[str] = None
    sentiment: Optional[str] = None

    class Config:
        from_attributes = True
