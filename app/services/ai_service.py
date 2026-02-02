"""
Simulation of an external Flaky AI Service.
This service mimics real-world API instability including random 503 failures
and variable processing latency, while ensuring resiliency through retries.
"""
import random
import asyncio
import logging
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

logger = logging.getLogger(__name__)

class AIServiceError(Exception):
    """Exception raised for simulating external AI service failures."""
    pass

class AIService:
    """
    Service responsible for processing call audio metadata via high-latency
    and potentially unstable AI APIs.
    """
    def __init__(self):
        self.failure_rate = 0.25
        self.min_latency = 1.0
        self.max_latency = 3.0

    async def _simulate_flaky_api(self):
        # Variable latency
        latency = random.uniform(self.min_latency, self.max_latency)
        await asyncio.sleep(latency)

        # 25% failure rate
        if random.random() < self.failure_rate:
            logger.warning("AI Service simulated failure: 503 Service Unavailable")
            raise AIServiceError("503 Service Unavailable")
        
        return {
            "transcript": "Simulated AI transcript of the call audio metadata.",
            "sentiment": random.choice(["POSITIVE", "NEUTRAL", "NEGATIVE"])
        }

    @retry(
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(AIServiceError),
        reraise=True
    )
    async def process_call_data(self, call_id: str, packets_data: str):
        """
        Process the collected audio data for a call.
        Retries with exponential backoff on failure.
        """
        logger.info(f"Processing AI for call {call_id}...")
        return await self._simulate_flaky_api()

ai_service = AIService()
