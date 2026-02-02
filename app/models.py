"""
Database models for the Voice AI microservice.
Defines the structure for Calls and their associated audio metadata packets.
"""
import enum
from sqlalchemy import Column, Integer, String, Float, Enum, ForeignKey, BigInteger, DateTime, func
from sqlalchemy.orm import relationship
from .database import Base

class CallStatus(enum.Enum):
    """Enumeration of possible call lifecycle states."""
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    PROCESSING_AI = "PROCESSING_AI"
    FAILED = "FAILED"
    ARCHIVED = "ARCHIVED"

class Call(Base):
    """
    The main Call entity tracking the status and results of an AI interaction.
    """
    __tablename__ = "calls"

    id = Column(String, primary_key=True, index=True)
    status = Column(Enum(CallStatus), default=CallStatus.IN_PROGRESS)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Track the last sequence number received for ordering validation
    last_sequence = Column(Integer, default=-1)
    
    # AI Processing Results
    transcript = Column(String, nullable=True)
    sentiment = Column(String, nullable=True)

    packets = relationship("CallPacket", back_populates="call")

class CallPacket(Base):
    """
    Represents an individual chunk of audio metadata received from the PBX system.
    """
    __tablename__ = "call_packets"

    id = Column(Integer, primary_key=True, index=True)
    call_id = Column(String, ForeignKey("calls.id"))
    sequence = Column(Integer, nullable=False)
    data = Column(String, nullable=False)
    timestamp = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    call = relationship("Call", back_populates="packets")
