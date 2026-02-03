import asyncio
from app.services.retry import retry_with_exponential_backoff
from app.services.ai_mock import mock_ai_service

async def run():
    result = await retry_with_exponential_backoff(
        lambda: mock_ai_service.process_audio("retry-test")
    )
    print("FINAL RESULT:", result)

asyncio.run(run())
