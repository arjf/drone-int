# Multi-Agent Optimization Backend

FastAPI-based backend for real-time drone task allocation and pathfinding optimization.

## Overview

This backend implements a three-stage optimization pipeline:

1. **Geospatial Transformation (pyproj)**: Converts lat/lon coordinates to metric x/y coordinates using UTM projection
2. **Task Allocation (PyGAD)**: Uses Genetic Algorithm to optimally assign tasks to agents, minimizing total travel distance
3. **Pathfinding (pyswarms)**: Uses Particle Swarm Optimization to find collision-free paths around obstacles

## Architecture

- **FastAPI WebSocket Endpoint**: Real-time bidirectional communication with frontend
- **Asyncio Thread Pool**: CPU-bound optimization runs in separate thread to prevent blocking event loop
- **Synchronous Optimization Pipeline**: PyGAD and pyswarms run synchronously in worker thread

## Installation

### Prerequisites

- Python 3.8 or higher
- pip

### Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Server

Start the FastAPI server:

```bash
python main.py
```

Or use uvicorn directly:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The server will start on `http://localhost:8000`

## API Endpoints

### HTTP Endpoints

- `GET /`: Health check endpoint
  - Returns server status and available endpoints

### WebSocket Endpoints

- `WS /ws/optimize`: Main optimization endpoint

#### Request Format

```json
{
  "agents": [
    {"lat": 40.7128, "lon": -74.0060}
  ],
  "tasks": [
    {"lat": 40.7589, "lon": -73.9851},
    {"lat": 40.7614, "lon": -73.9776}
  ],
  "obstacles": [
    {"lat": 40.7500, "lon": -73.9900, "radius": 50.0}
  ]
}
```

#### Response Format

Processing status:
```json
{
  "status": "processing"
}
```

Complete result:
```json
{
  "status": "complete",
  "data": {
    "paths": [
      {
        "agent_id": 0,
        "task_id": 0,
        "path": [
          [x1, y1, z1],
          [x2, y2, z2],
          ...
        ]
      }
    ]
  }
}
```

Error response:
```json
{
  "status": "error",
  "message": "Error description"
}
```

## Configuration

### Optimization Parameters

You can adjust optimization parameters in `optimization_pipeline.py`:

**PyGAD (Genetic Algorithm)**:
- `num_generations`: Number of GA generations (default: 50)
- `sol_per_pop`: Population size (default: 30)
- `num_parents_mating`: Parents for crossover (default: 10)

**pyswarms (Particle Swarm Optimization)**:
- `n_particles`: Number of particles (default: 30)
- `iters`: Number of iterations (default: 50)
- `n_waypoints`: Waypoints per path (default: 8)

**Performance vs. Quality Trade-off**:
- Lower values = faster computation, lower quality solutions
- Higher values = slower computation, better quality solutions

## Development

### Project Structure

```
backend/
├── main.py                      # FastAPI app and WebSocket endpoint
├── optimization_pipeline.py     # Three-stage optimization pipeline
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

### Logging

The application uses Python's built-in logging module. Logs are output to console with INFO level by default.

To change log level, modify the `logging.basicConfig(level=...)` in the respective files.

## Testing

You can test the WebSocket endpoint using various tools:

### Using Python

```python
import asyncio
import websockets
import json

async def test_optimization():
    uri = "ws://localhost:8000/ws/optimize"
    async with websockets.connect(uri) as websocket:
        payload = {
            "agents": [{"lat": 40.7128, "lon": -74.0060}],
            "tasks": [
                {"lat": 40.7589, "lon": -73.9851},
                {"lat": 40.7614, "lon": -73.9776}
            ],
            "obstacles": [
                {"lat": 40.7500, "lon": -73.9900, "radius": 50.0}
            ]
        }
        
        await websocket.send(json.dumps(payload))
        
        while True:
            response = await websocket.recv()
            data = json.loads(response)
            print(data)
            if data["status"] in ["complete", "error"]:
                break

asyncio.run(test_optimization())
```

### Using websocat

```bash
# Install websocat
# Then connect and send JSON
echo '{"agents":[{"lat":40.7128,"lon":-74.0060}],"tasks":[{"lat":40.7589,"lon":-73.9851}],"obstacles":[]}' | websocat ws://localhost:8000/ws/optimize
```

## Troubleshooting

### Common Issues

1. **Port already in use**: Change the port in `main.py` or kill the process using port 8000
   ```bash
   # Find process
   lsof -i :8000
   # Kill process
   kill -9 <PID>
   ```

2. **pyproj coordinate transformation errors**: Ensure lat/lon coordinates are valid and within reasonable ranges

3. **PSO/GA not converging**: Increase `num_generations` or `iters` for better results, or adjust the fitness/objective functions

4. **Memory issues with large problems**: Reduce population sizes or number of waypoints

## Performance Notes

- **Typical processing time**: 2-10 seconds depending on problem size and parameters
- **Scalability**: Current implementation handles 1-10 agents and 1-20 tasks efficiently
- **Concurrency**: Uses asyncio thread pool to handle multiple clients without blocking

## License

MIT License