import pytest
import asyncio
from httpx import AsyncClient
from httpx import ASGITransport
from sqlalchemy import select

from app.main import app
from app.db.session import AsyncSessionLocal
from app.db.models import AudioPacket


@pytest.mark.asyncio
async def test_concurrent_packet_ingestion_race_condition():
    """
    Simulates two packets arriving at the same time for the same call_id.
    Ensures no crash and safe DB behavior.
    """

    call_id = "race-test-call"

    payload = {
        "sequence": 1,
        "data": "audio-metadata",
        "timestamp": 123456.789,
    }

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:

        async def send_packet():
            return await client.post(
                f"/v1/call/stream/{call_id}",
                json=payload,
            )

        responses = await asyncio.gather(
            send_packet(),
            send_packet(),
        )

    # Both requests must succeed
    assert responses[0].status_code == 202
    assert responses[1].status_code == 202

    # Only ONE packet should exist due to unique constraint
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(AudioPacket).where(AudioPacket.call_id == call_id)
        )
        packets = result.scalars().all()

        assert len(packets) == 1
        assert packets[0].sequence == 1
