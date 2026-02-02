import enum
from sqlalchemy import Column, Integer, String, Float, Enum, ForeignKey, BigInteger, DateTime, func
from sqlalchemy.orm import relationship
from .database import Base

class CallStatus(enum.Enum):
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    PROCESSING_AI = "PROCESSING_AI"
    FAILED = "FAILED"
    ARCHIVED = "ARCHIVED"

class Call(Base):
    __tablename__ = "calls"

    id = Column(String, primary_key=True, index=True)
    status = Column(Enum(CallStatus), default=CallStatus.IN_PROGRESS)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Track the last sequence number received for ordering validation
    last_sequence = Column(Integer, default=-1)
    
    # Store AI results
    transcript = Column(String, nullable=True)
    sentiment = Column(String, nullable=True)

    packets = relationship("CallPacket", back_populates="call")

class CallPacket(Base):
    __tablename__ = "call_packets"

    id = Column(Integer, primary_key=True, index=True)
    call_id = Column(String, ForeignKey("calls.id"))
    sequence = Column(Integer, nullable=False)
    data = Column(String, nullable=False)
    timestamp = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    call = relationship("Call", back_populates="packets")
