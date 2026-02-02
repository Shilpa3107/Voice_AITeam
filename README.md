# Voice & AI Microservice

This microservice handles high-concurrency ingestion of audio metadata packets, orchestrates AI processing (Transcription and Sentiment Analysis) using background tasks with retry logic, and provides a real-time supervisor dashboard interface.

## Methodology

The service is built using **FastAPI** for its high performance and native asyncio support. The approach focuses on minimizing latency for the ingestion endpoint while ensuring data integrity and eventual processing of AI results.

1.  **Ingestion**: Audio packets are received via a POST endpoint. Each packet's sequence is validated against the last recorded sequence for that call to detect gaps or out-of-order delivery.
2.  **State Management**: A PostgreSQL database tracks the lifecycle of each call (IN_PROGRESS -> PROCESSING_AI -> COMPLETED/FAILED).
3.  **Background Processing**: AI tasks are offloaded to FastAPI's `BackgroundTasks` to ensure the API responds within the < 50ms requirement.
4.  **Resilience**: A mock AI service simulates a flaky external API (25% failure, 1-3s latency). **Tenacity** is used to implement an exponential backoff retry strategy.

## Technical Details

-   **Database Locking**: Used `SELECT ... FOR UPDATE` in SQLAlchemy to handle race conditions when multiple packets for the same `call_id` arrive concurrently. This ensures that the `last_sequence` update and packet insertion are atomic.
-   **Concurrency**: Leveraged `asyncio` and `asyncpg` for non-blocking database operations.
-   **Retry Logic**: Implemented with `tenacity`, configuring it to retry up to 5 times with exponential growth in wait time (starting from 2s up to 10s) to handle intermittent 503 errors.
-   **WebSockets**: A WebSocket endpoint `/ws/dashboard` is provided for real-time updates to a supervisor dashboard.
-   **Validation**: Pydantic models ensure strict schema validation for incoming audio packets.

## Setup Instructions

### Prerequisites

-   Python 3.10+
-   PostgreSQL
-   (Optional) Docker

### Option 1: Using Docker (Recommended)

1.  **Clone the repository and run:**
    ```bash
    docker-compose up --build
    ```
    This will spin up both the FastAPI application and a PostgreSQL database pre-configured.

### Option 2: Local Installation

```bash
pip install -r requirements.txt
```

### 3. Environment Variables

Create a `.env` file (optional, defaults are provided in code):

```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost/voice_ai_db
```

### 4. Run the Application

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`. Documentation can be found at `http://localhost:8000/docs`.

### 5. Running Tests

```bash
pytest
```

## API Usage

### Ingest Packet

```bash
curl -X POST "http://localhost:8000/v1/call/stream/call_123" \
     -H "Content-Type: application/json" \
     -d '{"sequence": 0, "data": "base64_encoded_audio_chunk", "timestamp": 1625097600.0}'
```

To trigger AI processing, send a packet with data `"END"`:

```bash
curl -X POST "http://localhost:8000/v1/call/stream/call_123" \
     -H "Content-Type: application/json" \
     -d '{"sequence": 1, "data": "END", "timestamp": 1625097601.0}'
```
