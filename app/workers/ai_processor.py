import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.models import Call, AIResult
from app.db.enums import CallState, AIStatus
from app.services.ai_mock import mock_ai_service
from app.services.retry import retry_with_exponential_backoff

logger = logging.getLogger(__name__)


async def process_call_ai(call_id: str, db: AsyncSession):
    """
    Background task to process AI transcription + sentiment.
    """

    # Lock the call row to prevent concurrent AI processing
    result = await db.execute(
        select(Call).where(Call.id == call_id).with_for_update()
    )
    call = result.scalar_one_or_none()

    if not call:
        logger.error(f"Call {call_id} not found for AI processing")
        return

    if call.state in {CallState.PROCESSING_AI, CallState.ARCHIVED}:
        logger.info(f"Call {call_id} already processed or in progress")
        return

    # Move call to PROCESSING_AI
    call.state = CallState.PROCESSING_AI

    ai_result = AIResult(call_id=call_id, status=AIStatus.PENDING)
    db.add(ai_result)

    await db.commit()

    try:
        # Run flaky AI service with retries
        result = await retry_with_exponential_backoff(
            lambda: mock_ai_service.process_audio(call_id)
        )

        # Update AI result
        ai_result.transcript = result["transcript"]
        ai_result.sentiment = result["sentiment"]
        ai_result.status = AIStatus.SUCCESS

        # Archive call
        call.state = CallState.ARCHIVED

        await db.commit()

        logger.info(f"AI processing successful for call {call_id}")

    except Exception as exc:
        await db.rollback()

        ai_result.status = AIStatus.FAILED
        call.state = CallState.FAILED

        await db.commit()

        logger.error(f"AI processing failed for call {call_id}: {exc}")
