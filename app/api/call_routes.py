"""
API endpoints for call stream ingestion and background orchestration.
This module handles high-concurrency audio metadata packets and 
triggers asynchronous AI processing.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from ..database import get_db
from ..models import Call, CallPacket, CallStatus
from ..schemas import PacketIn
from ..services.ai_service import ai_service

router = APIRouter()
logger = logging.getLogger(__name__)

async def process_ai_background(call_id: str, db_session_factory):
    """Background task to run AI processing after packets are ingested."""
    async with db_session_factory() as db:
        try:
            # Update status to PROCESSING_AI
            await db.execute(
                update(Call)
                .where(Call.id == call_id)
                .values(status=CallStatus.PROCESSING_AI)
            )
            await db.commit()

            # Retrieve all packets for context (simulated)
            result = await db.execute(
                select(CallPacket)
                .where(CallPacket.call_id == call_id)
                .order_by(CallPacket.sequence)
            )
            packets = result.scalars().all()
            # Simulation: just join data strings
            full_data = " ".join([p.data for p in packets])

            # Run flaky AI service
            ai_results = await ai_service.process_call_data(call_id, full_data)

            # Update call with results and set to COMPLETED
            await db.execute(
                update(Call)
                .where(Call.id == call_id)
                .values(
                    transcript=ai_results["transcript"],
                    sentiment=ai_results["sentiment"],
                    status=CallStatus.COMPLETED
                )
            )
            await db.commit()
            logger.info(f"AI processing completed for call {call_id}")

        except Exception as e:
            logger.error(f"AI processing failed for call {call_id}: {str(e)}")
            await db.execute(
                update(Call)
                .where(Call.id == call_id)
                .values(status=CallStatus.FAILED)
            )
            await db.commit()

@router.post("/v1/call/stream/{call_id}", status_code=status.HTTP_202_ACCEPTED)
async def ingest_packet(
    call_id: str, 
    packet: PacketIn, 
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    # Race-condition safe "Get or Create" for the Call object
    result = await db.execute(select(Call).where(Call.id == call_id).with_for_update())
    call = result.scalar_one_or_none()

    if not call:
        try:
            call = Call(id=call_id, last_sequence=-1, status=CallStatus.IN_PROGRESS)
            db.add(call)
            # We use a nested transaction (savepoint) or just try-except here
            # to handle the case where another thread inserted it between the select and add
            await db.flush()
        except IntegrityError:
            await db.rollback()
            # Re-fetch the call that was just created by another request
            result = await db.execute(select(Call).where(Call.id == call_id).with_for_update())
            call = result.scalar_one_or_none()

    # Requirement Check: Validate packets arrive in order
    expected_sequence = call.last_sequence + 1
    if packet.sequence != expected_sequence:
        logger.warning(
            f"OutOfOrderPacket: Call {call_id} expected {expected_sequence}, got {packet.sequence}"
        )
    
    # Update last_sequence if this packet is newer
    if packet.sequence > call.last_sequence:
        call.last_sequence = packet.sequence

    # Store the packet metadata
    db_packet = CallPacket(
        call_id=call_id,
        sequence=packet.sequence,
        data=packet.data,
        timestamp=packet.timestamp
    )
    db.add(db_packet)
    
    try:
        await db.commit()
    except Exception as e:
        # In case of duplicate sequence insertions during race conditions,
        # we log it but don't block the API response (202 Accepted).
        logger.error(f"Packet persisting error for {call_id}: {str(e)}")
        await db.rollback()

    # Trigger AI processing on "END" signal
    if packet.data == "END":
        from ..database import AsyncSessionLocal
        background_tasks.add_task(process_ai_background, call_id, AsyncSessionLocal)

    return Response(status_code=status.HTTP_202_ACCEPTED)
