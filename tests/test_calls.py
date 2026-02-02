"""
Integration and Stress tests for the Voice AI Microservice.
Covers ingestion, order validation, and race conditions.
"""
import os
import pytest
import asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.main import app
from app.database import Base, get_db
from app.models import CallStatus, Call

# Test Database setup - fallback to SQLite if Postgres is unavailable
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite+aiosqlite:///./test.db")
test_engine = create_async_engine(TEST_DATABASE_URL)
TestingSessionLocal = async_sessionmaker(test_engine, expire_on_commit=False, class_=AsyncSession)

@pytest.fixture(autouse=True, scope="session")
async def setup_test_db():
    """Session-wide setup to initialize and clear the test database."""
    if "postgresql" in TEST_DATABASE_URL:
        import asyncpg
        try:
            conn = await asyncpg.connect(user='postgres', password='postgres', host='localhost')
            await conn.execute('CREATE DATABASE voice_ai_test_db')
            await conn.close()
        except:
            pass

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.fixture
async def client():
    """Provides a test client with a dependency override for the test database."""
    async def override_get_db():
        async with TestingSessionLocal() as session:
            yield session
    
    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

@pytest.mark.asyncio
async def test_ingest_packet_success(client):
    """Verifies that a standard metadata packet is accepted correctly."""
    call_id = "call_123"
    response = await client.post(
        f"/v1/call/stream/{call_id}",
        json={"sequence": 0, "data": "Hello", "timestamp": 12345.67}
    )
    assert response.status_code == 202

@pytest.mark.asyncio
async def test_out_of_order_packet(client):
    """Verifies that the API remains non-blocking even when sequences are missing."""
    call_id = "call_out_of_order"
    await client.post(f"/v1/call/stream/{call_id}", json={"sequence": 0, "data": "A", "timestamp": 1.0})
    # Sequence 2 instead of 1
    response = await client.post(f"/v1/call/stream/{call_id}", json={"sequence": 2, "data": "C", "timestamp": 3.0})
    assert response.status_code == 202

@pytest.mark.asyncio
async def test_race_condition(client):
    """
    Simulates a race condition where multiple packets for the same call arrive at once.
    Tests the database locking and 'get-or-create' robustness.
    """
    call_id = "race_call"
    
    async def send_packet(seq):
        return await client.post(
            f"/v1/call/stream/{call_id}",
            json={"sequence": seq, "data": f"Data_{seq}", "timestamp": 1.0}
        )

    # Launch two concurrent requests for the same new call ID
    responses = await asyncio.gather(send_packet(0), send_packet(0))
    
    for r in responses:
        assert r.status_code == 202
