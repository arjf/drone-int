"""
FastAPI main.py - WebSocket endpoint for multi-agent optimization
Handles real-time communication with frontend and orchestrates the optimization pipeline
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import logging

try:
    from .optimization_pipeline import run_blocking_optimization_pipeline
except ImportError:
    from optimization_pipeline import run_blocking_optimization_pipeline

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Multi-Agent Optimization API",
    description="Real-time drone task allocation and pathfinding optimization",
    version="1.0.0",
)

# Configure CORS to allow frontend connections
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "online",
        "message": "Multi-Agent Optimization API is running",
        "websocket_endpoint": "/ws/optimize",
    }


@app.websocket("/ws/optimize")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for optimization requests

    Expected message format:
    {
        "agents": [{"lat": float, "lon": float}, ...],
        "tasks": [{"lat": float, "lon": float}, ...],
        "obstacles": [{"lat": float, "lon": float, "radius": float}, ...]
    }

    Response format:
    {
        "status": "processing" | "complete" | "error",
        "data": {
            "paths": [
                {
                    "agent_id": int,
                    "task_id": int,
                    "path": [[x, y, z], ...]
                },
                ...
            ]
        },
        "message": str (optional, for errors)
    }
    """
    await websocket.accept()
    logger.info("WebSocket connection established")

    try:
        while True:
            # Receive JSON data from client
            data = await websocket.receive_json()
            logger.info(
                f"Received optimization request with {len(data.get('agents', []))} agents, "
                f"{len(data.get('tasks', []))} tasks, {len(data.get('obstacles', []))} obstacles"
            )

            # Validate input data
            if not data.get("agents") or not data.get("tasks"):
                await websocket.send_json(
                    {
                        "status": "error",
                        "message": "Invalid data: agents and tasks are required",
                    }
                )
                continue

            # Send processing status immediately
            await websocket.send_json({"status": "processing"})
            logger.info("Sent processing status, starting optimization pipeline...")

            try:
                # Run the CPU-bound optimization pipeline in a thread pool
                # This is CRITICAL to prevent blocking the asyncio event loop
                results = await asyncio.to_thread(
                    run_blocking_optimization_pipeline,
                    data.get("agents", []),
                    data.get("tasks", []),
                    data.get("obstacles", []),
                )

                logger.info(
                    f"Optimization complete, returning {len(results.get('paths', []))} paths"
                )

                # Send the complete results back to client
                await websocket.send_json({"status": "complete", "data": results})

            except Exception as e:
                logger.error(f"Error in optimization pipeline: {str(e)}", exc_info=True)
                await websocket.send_json(
                    {"status": "error", "message": f"Optimization failed: {str(e)}"}
                )

    except WebSocketDisconnect:
        logger.info("WebSocket connection closed by client")
    except Exception as e:
        logger.error(f"Unexpected error in WebSocket handler: {str(e)}", exc_info=True)
        try:
            await websocket.send_json(
                {"status": "error", "message": f"Server error: {str(e)}"}
            )
        except:
            pass
    finally:
        logger.info("WebSocket connection terminated")


if __name__ == "__main__":
    import uvicorn

    logger.info("Starting FastAPI server...")
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_excludes=["venv/*", "*.log", "__pycache__/*", "*.pyc"],
        log_level="info",
    )
