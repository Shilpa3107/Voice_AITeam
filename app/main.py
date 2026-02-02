"""
Main entry point for the Voice AI Microservice.
This module initializes the FastAPI application, sets up routes, 
manages database table creation on startup, and provides WebSocket
functionality for the Supervisor Dashboard.
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from .api.call_routes import router as call_router
from .database import engine, Base
import asyncio
import logging

# Configure logging to provide insights into application flow
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Voice AI Microservice",
    description="Microservice for ingesting audio metadata and orchestrating AI processing.",
    version="1.0.0"
)

# Include the call stream ingestion routes
app.include_router(call_router)

@app.on_event("startup")
async def startup():
    """
    Initialize database tables on application startup.
    Ensures that the schema is ready before any requests arrive.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created/verified.")

@app.get("/")
async def root():
    """Health check and root info endpoint."""
    return {"message": "Voice AI Microservice is running"}

# WebSocket Connection Manager for real-time Supervisor Dashboard updates
class ConnectionManager:
    """Manages active WebSocket connections to broadcast updates to supervisors."""
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        """Accept a new WebSocket connection and track it."""
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        """Stop tracking a disconnected WebSocket."""
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        """Send a message to all connected dashboard clients."""
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

@app.websocket("/ws/dashboard")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for the real-time supervisor dashboard.
    Keeps the connection open to receive heartbeats and eventually
    broadcast call status changes.
    """
    await manager.connect(websocket)
    try:
        while True:
            # Receive and echoed messages from the client (useful for heartbeats)
            data = await websocket.receive_text()
            await websocket.send_text(f"Echo from Dashboard: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info("WebSocket client disconnected")
