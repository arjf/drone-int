#!/usr/bin/env python3
"""
Test client for the Multi-Agent Optimization WebSocket API

This script demonstrates how to connect to the backend and send optimization requests.
"""

import asyncio
import websockets
import json


async def test_optimization():
    """
    Test the optimization WebSocket endpoint with sample data
    """
    uri = "ws://localhost:8000/ws/optimize"

    # Sample mission data
    # Location: New York City area
    payload = {
        "agents": [
            {"lat": 40.7128, "lon": -74.0060}  # NYC - Starting depot
        ],
        "tasks": [
            {"lat": 40.7589, "lon": -73.9851},  # Times Square
            {"lat": 40.7614, "lon": -73.9776},  # Central Park South
            {"lat": 40.7489, "lon": -73.9680},  # UN Headquarters
            {"lat": 40.7061, "lon": -74.0087},  # World Trade Center
        ],
        "obstacles": [
            {"lat": 40.7580, "lon": -73.9855, "radius": 100.0},  # Times Square obstacle
            {"lat": 40.7489, "lon": -73.9680, "radius": 75.0},  # UN obstacle
        ],
    }

    print("=" * 60)
    print("Multi-Agent Optimization Test Client")
    print("=" * 60)
    print(f"\nConnecting to: {uri}")

    try:
        async with websockets.connect(uri) as websocket:
            print("✓ Connected successfully\n")

            # Send optimization request
            print("Sending optimization request...")
            print(f"  - Agents: {len(payload['agents'])}")
            print(f"  - Tasks: {len(payload['tasks'])}")
            print(f"  - Obstacles: {len(payload['obstacles'])}")
            print()

            await websocket.send(json.dumps(payload))
            print("✓ Request sent\n")

            # Receive responses
            print("Waiting for responses...\n")

            while True:
                try:
                    response = await websocket.recv()
                    data = json.loads(response)

                    status = data.get("status", "unknown")

                    if status == "processing":
                        print("⏳ Status: PROCESSING - Backend is optimizing...")
                        print("   This may take several seconds...")
                        print()

                    elif status == "complete":
                        print("✅ Status: COMPLETE - Optimization finished!")
                        print()

                        if "data" in data and "paths" in data["data"]:
                            paths = data["data"]["paths"]
                            print(f"📊 Results Summary:")
                            print(f"   - Total paths: {len(paths)}")
                            print()

                            for i, path_data in enumerate(paths):
                                agent_id = path_data.get("agent_id")
                                task_id = path_data.get("task_id")
                                path = path_data.get("path", [])

                                print(f"   Path {i + 1}:")
                                print(f"     - Agent ID: {agent_id}")
                                print(f"     - Task ID: {task_id}")
                                print(f"     - Waypoints: {len(path)}")

                                if len(path) > 0:
                                    start = path[0]
                                    end = path[-1]
                                    print(
                                        f"     - Start: ({start[0]:.2f}, {start[1]:.2f}, {start[2]:.2f})"
                                    )
                                    print(
                                        f"     - End: ({end[0]:.2f}, {end[1]:.2f}, {end[2]:.2f})"
                                    )
                                print()

                        # Break after receiving complete status
                        break

                    elif status == "error":
                        print("❌ Status: ERROR")
                        error_msg = data.get("message", "Unknown error")
                        print(f"   Message: {error_msg}")
                        print()
                        break

                    else:
                        print(f"⚠️  Unknown status: {status}")
                        print(f"   Data: {data}")
                        print()

                except websockets.exceptions.ConnectionClosed:
                    print("⚠️  Connection closed by server")
                    break
                except json.JSONDecodeError as e:
                    print(f"❌ Error parsing JSON: {e}")
                    break

            print("=" * 60)
            print("Test completed successfully!")
            print("=" * 60)

    except ConnectionRefusedError:
        print("❌ ERROR: Could not connect to backend")
        print("   Make sure the backend is running on http://localhost:8000")
        print("   Start it with: python main.py")
    except Exception as e:
        print(f"❌ ERROR: {type(e).__name__}: {e}")


async def test_multiple_missions():
    """
    Test multiple optimization requests in sequence
    """
    uri = "ws://localhost:8000/ws/optimize"

    missions = [
        {
            "name": "Simple 2-task mission",
            "data": {
                "agents": [{"lat": 40.7128, "lon": -74.0060}],
                "tasks": [
                    {"lat": 40.7589, "lon": -73.9851},
                    {"lat": 40.7614, "lon": -73.9776},
                ],
                "obstacles": [],
            },
        },
        {
            "name": "Complex mission with obstacles",
            "data": {
                "agents": [{"lat": 40.7128, "lon": -74.0060}],
                "tasks": [
                    {"lat": 40.7589, "lon": -73.9851},
                    {"lat": 40.7614, "lon": -73.9776},
                    {"lat": 40.7489, "lon": -73.9680},
                ],
                "obstacles": [
                    {"lat": 40.7580, "lon": -73.9855, "radius": 100.0},
                ],
            },
        },
    ]

    print("=" * 60)
    print("Multiple Mission Test")
    print("=" * 60)

    try:
        async with websockets.connect(uri) as websocket:
            print("✓ Connected\n")

            for i, mission in enumerate(missions, 1):
                print(f"\n--- Mission {i}: {mission['name']} ---")

                await websocket.send(json.dumps(mission["data"]))

                # Wait for completion
                while True:
                    response = await websocket.recv()
                    data = json.loads(response)

                    if data.get("status") == "complete":
                        paths = data.get("data", {}).get("paths", [])
                        print(f"✅ Complete - {len(paths)} paths generated")
                        break
                    elif data.get("status") == "error":
                        print(f"❌ Error - {data.get('message')}")
                        break

                await asyncio.sleep(0.5)  # Small delay between missions

            print("\n" + "=" * 60)
            print("All missions completed!")
            print("=" * 60)

    except Exception as e:
        print(f"❌ ERROR: {e}")


if __name__ == "__main__":
    print("\nTest Options:")
    print("1. Single mission test (default)")
    print("2. Multiple missions test")
    print()

    choice = input("Enter choice (1 or 2, default=1): ").strip()

    if choice == "2":
        asyncio.run(test_multiple_missions())
    else:
        asyncio.run(test_optimization())
