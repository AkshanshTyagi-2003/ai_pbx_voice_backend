import asyncio
import random
from fastapi import HTTPException, status


class MockAIService:
    """
    Simulates an unreliable external AI transcription + sentiment API.
    - 25 percent failure rate
    - 1 to 3 seconds latency
    """

    FAILURE_RATE = 0.25

    async def process_audio(self, call_id: str) -> dict:
        # Simulate network / processing latency
        await asyncio.sleep(random.uniform(1, 3))

        # Simulate flaky failure
        if random.random() < self.FAILURE_RATE:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="External AI service unavailable",
            )

        # Mock successful AI response
        return {
            "transcript": f"Mock transcript for call {call_id}",
            "sentiment": random.choice(["positive", "neutral", "negative"]),
        }


# Singleton-style instance
mock_ai_service = MockAIService()
