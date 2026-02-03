from fastapi import APIRouter, Depends, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel
import logging

from app.db.session import get_db
from app.db.models import Call, AudioPacket
from app.db.enums import CallState
from app.workers.ai_processor import process_call_ai

router = APIRouter()
logger = logging.getLogger(__name__)


class AudioPacketIn(BaseModel):
    sequence: int
    data: str
    timestamp: float


@router.post(
    "/call/stream/{call_id}",
    status_code=status.HTTP_202_ACCEPTED,
)
async def ingest_audio_packet(
    call_id: str,
    packet: AudioPacketIn,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Ingest audio metadata packets asynchronously.
    Validates ordering but never blocks response.
    Fully race-safe under concurrent ingestion.
    """

    # Fetch call with row-level lock
    result = await db.execute(
        select(Call).where(Call.id == call_id).with_for_update()
    )
    call = result.scalar_one_or_none()

    # Idempotent call creation (race-safe)
    if not call:
        call = Call(
            id=call_id,
            state=CallState.IN_PROGRESS,
            last_sequence=0,
        )
        db.add(call)
        try:
            await db.flush()
        except IntegrityError:
            # Another concurrent request created the call
            await db.rollback()
            result = await db.execute(
                select(Call).where(Call.id == call_id).with_for_update()
            )
            call = result.scalar_one()

    # End-of-stream marker
    if packet.sequence == -1:
        call.state = CallState.COMPLETED
        await db.commit()

        # Trigger background AI processing (non-blocking)
        background_tasks.add_task(process_call_ai, call_id)

        return {"status": "accepted", "message": "call completed"}

    # Detect missing packet (log only)
    expected_sequence = call.last_sequence + 1
    if packet.sequence != expected_sequence:
        logger.warning(
            f"Missing packet detected for call {call_id}. "
            f"Expected {expected_sequence}, got {packet.sequence}"
        )

    # Insert audio packet (protected by unique constraint)
    audio_packet = AudioPacket(
        call_id=call_id,
        sequence=packet.sequence,
        data=packet.data,
        timestamp=packet.timestamp,
    )
    db.add(audio_packet)

    # Update sequence safely
    call.last_sequence = max(call.last_sequence, packet.sequence)

    try:
        await db.commit()
    except IntegrityError:
        # Duplicate packet or concurrent insert
        await db.rollback()
        logger.warning(
            f"Duplicate or concurrent packet ignored for call {call_id}, "
            f"sequence {packet.sequence}"
        )
    except Exception:
        await db.rollback()
        logger.exception(
            f"Unexpected error during packet ingestion for call {call_id}"
        )

    return {"status": "accepted"}
