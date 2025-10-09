"""
three.js web server for browser-based drone visualization

provides interactive web-based 3D visualization with:
- real-time updates via WebSocket
- interactive controls
- cross-platform compatibility
- no local graphics dependencies
"""

from .compatibility import apply_all_fixes

apply_all_fixes()

import os
import json
import time
from typing import Optional, Dict, Any
import logging

from flask import Flask, render_template, jsonify, send_from_directory
from flask_socketio import SocketIO, emit
import numpy as np

from ..environments.swarm_environment import SwarmEnvironment


def json_safe_convert(obj):
    """convert numpy arrays and other non-JSON types to JSON-safe equivalents"""
    if hasattr(obj, "tolist"):  # numpy arrays
        return obj.tolist()
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, (np.integer, np.floating)):
        return float(obj)
    elif isinstance(obj, (list, tuple)):
        return [json_safe_convert(item) for item in obj]
    elif isinstance(obj, dict):
        return {key: json_safe_convert(value) for key, value in obj.items()}
    else:
        return obj


class ThreeJSVisualizationServer:
    """web server for Three.js-based drone visualization"""

    def __init__(
        self,
        swarm_env: SwarmEnvironment,
        port: int = 5000,
        enable_path_tracing: bool = True,
        update_interval: float = 0.1,
    ):
        self.swarm_env = swarm_env
        self.port = port
        self.enable_path_tracing = enable_path_tracing
        self.update_interval = update_interval

        self.drone_paths = {}
        self.max_path_length = 200

        self.app = Flask(
            __name__,
            template_folder=self.get_template_dir(),
            static_folder=self.get_static_dir(),
        )
        self.app.config["SECRET_KEY"] = "drone_viz_secret_key"
        self.socketio = SocketIO(
            self.app,
            cors_allowed_origins="*",
            ping_timeout=120,
            ping_interval=25,
            async_mode="eventlet",
        )

        self.update_thread = None
        self.running = False
        self.scene_version = 0
        self.last_scene_data = {}
        self.curriculum_info = {}

        self.setup_routes()
        self.setup_socketio_events()

    def get_template_dir(self) -> str:
        """get template directory path"""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(current_dir, "templates")

    def get_static_dir(self) -> str:
        """get static files directory path"""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(current_dir, "static")

    def setup_routes(self):
        """setup flask routes"""

        @self.app.route("/")
        def index():
            return render_template("index.html")

        @self.app.route("/api/scene_data")
        def get_scene_data():
            return jsonify(self.get_current_scene_data())

    def setup_socketio_events(self):
        """setup WebSocket event handlers"""

        @self.socketio.on("connect")
        def handle_connect(auth):
            emit("scene_update", self.get_current_scene_data(force_full=True))

        @self.socketio.on("request_update")
        def handle_update_request():
            emit("scene_update", self.get_current_scene_data(force_full=True))

        @self.socketio.on("control_simulation")
        def handle_simulation_control(data):
            command = data.get("command")
            if command == "start":
                self.start_updates()
            elif command == "stop":
                self.stop_updates()
            elif command == "reset":
                self.reset_visualization()

    def get_current_scene_data(self, force_full: bool = False) -> Dict[str, Any]:
        """get current scene data for visualization"""
        drone_ids = [str(drone.id) for drone in self.swarm_env.drones if drone.active]
        drone_positions = [
            drone.position.tolist() for drone in self.swarm_env.drones if drone.active
        ]
        logging.info(f"Sending drone IDs: {drone_ids}")
        logging.info(f"Sending drone positions: {drone_positions}")

        if self.enable_path_tracing:
            self.update_drone_paths()

        scene_data = {
            "version": self.scene_version,
            "timestamp": time.time(),
            "drones": [
                {
                    "id": str(drone.id),
                    "position": json_safe_convert(drone.position),
                    "velocity": json_safe_convert(drone.velocity),
                    "battery": float(drone.battery),
                    "active": bool(drone.active),
                    "status": str(self.get_drone_status(drone)),
                }
                for drone in self.swarm_env.drones
                if drone.active
            ],
        }

        if force_full or self.scene_version == 0:
            scene_data["environment"] = self._get_environment_data()

        if hasattr(self.swarm_env, "payload_manager"):
            scene_data["payloads"] = [
                {
                    "id": str(payload.id),
                    "pickup_position": json_safe_convert(payload.pickup_position),
                    "delivery_position": json_safe_convert(payload.delivery_position),
                    "current_position": json_safe_convert(payload.current_position),
                    "weight": float(payload.weight),
                    "status": str(payload.status.value),
                }
                for payload in self.swarm_env.payload_manager.payloads
            ]

        if hasattr(self.swarm_env, "get_drone_statistics"):
            scene_data["drone_statistics"] = self.swarm_env.get_drone_statistics()

        if self.enable_path_tracing:
            scene_data["paths"] = {
                drone_id: [json_safe_convert(pos) for pos in path]
                for drone_id, path in self.drone_paths.items()
            }

        # Add curriculum information if available
        if self.curriculum_info:
            scene_data["curriculum"] = self.curriculum_info

        self.scene_version += 1
        self.last_scene_data = scene_data
        return json_safe_convert(scene_data)

    def _get_environment_data(self) -> Dict[str, Any]:
        """get static environment data"""
        return {
            "bounds": json_safe_convert(self.swarm_env.env_3d.bounds),
            "obstacles": [
                {
                    "position": json_safe_convert(obs["position"]),
                    "radius": float(obs["radius"]),
                }
                for obs in self.swarm_env.env_3d.obstacles
            ],
            "targets": [
                {
                    "position": json_safe_convert(target["position"]),
                    "radius": float(target.get("radius", 2.0)),
                    "reached": bool(target.get("reached", False)),
                }
                for target in self.swarm_env.env_3d.targets
            ],
        }

    def get_drone_status(self, drone) -> str:
        """get drone status string for visualization"""
        if drone.is_carrying_payload():
            return "carrying"
        elif drone.battery < 30:
            return "low_battery"
        else:
            return "normal"

    def update_drone_paths(self):
        """update drone path tracking"""
        for drone in self.swarm_env.drones:
            if drone.active:
                drone_id = drone.id
                if drone_id not in self.drone_paths:
                    self.drone_paths[drone_id] = []

                current_pos = drone.position.copy()
                path = self.drone_paths[drone_id]

                if not path or np.linalg.norm(current_pos - np.array(path[-1])) > 0.5:
                    path.append(current_pos.tolist())
                    if len(path) > self.max_path_length:
                        path.pop(0)

    def start_updates(self):
        """start real-time updates"""
        if not self.running:
            self.running = True
            self.update_thread = self.socketio.start_background_task(self.update_loop)

    def stop_updates(self):
        """stop real-time updates"""
        self.running = False

    def update_loop(self):
        """background update loop"""
        self.swarm_env.reset()
        logging.info("Initial reset of swarm environment.")
        while self.running:
            self.run_simulation_step()
            self.socketio.sleep(self.update_interval)

    def run_simulation_step(self):
        try:
            actions = self.swarm_env.action_space.sample()
            obs, reward, done, info = self.swarm_env.step(actions)
            logging.info(f"Step: {self.swarm_env.current_step}, Reward: {reward}")
            if hasattr(self.swarm_env, "get_drone_statistics"):
                logging.info(f"Drone Stats: {self.swarm_env.get_drone_statistics()}")

            # Always check for curriculum information every step
            self.update_curriculum_info(info)

            if done:
                logging.info("Episode finished. Resetting environment.")
                obs = self.swarm_env.reset()
                logging.info("Environment has been reset.")

            scene_data = self.get_current_scene_data()
            self.socketio.emit("scene_update", scene_data)
        except Exception as e:
            logging.error(f"update loop error: {e}")

    def update_curriculum_info(self, info):
        """Update curriculum information from environment"""
        curriculum_updated = False

        # Try to get curriculum info from the CurriculumWrapper property
        if hasattr(self.swarm_env, "curriculum_info"):
            try:
                curriculum_info = self.swarm_env.curriculum_info
                if curriculum_info:
                    self.curriculum_info = curriculum_info
                    curriculum_updated = True
                    logging.info(
                        f"Curriculum updated from wrapper property: {self.curriculum_info}"
                    )
            except Exception as e:
                logging.debug(f"Could not access curriculum_info property: {e}")

        # Fallback: check if curriculum info is in the episode completion info
        if not curriculum_updated and "curriculum" in info:
            curriculum_config = info["curriculum"]
            if hasattr(self.swarm_env, "curriculum"):
                curriculum = self.swarm_env.curriculum
                self.curriculum_info = {
                    "current_stage": curriculum_config.get("name", "Unknown"),
                    "stage_episodes": getattr(curriculum, "stage_episodes", 0),
                    "stage_successes": getattr(curriculum, "stage_successes", 0),
                    "success_rate": (
                        getattr(curriculum, "stage_successes", 0)
                        / max(getattr(curriculum, "stage_episodes", 1), 1)
                    )
                    * 100,
                    "episodes_required": curriculum_config.get("episodes_required", 0),
                    "success_threshold": curriculum_config.get("success_threshold", 0)
                    * 100,
                    "description": curriculum_config.get("description", ""),
                }
                curriculum_updated = True
                logging.info(
                    f"Curriculum updated from episode info: {self.curriculum_info}"
                )

        # Log if no curriculum found
        if not curriculum_updated and not self.curriculum_info:
            logging.debug("No curriculum information available")

    def reset_visualization(self):
        """reset visualization state"""
        self.drone_paths.clear()
        self.scene_version = 0
        self.curriculum_info = {}
        self.socketio.emit("reset_scene")

    def run(self, debug: bool = False, host: str = "0.0.0.0"):
        """start the web server"""
        os.makedirs(self.get_template_dir(), exist_ok=True)
        os.makedirs(self.get_static_dir(), exist_ok=True)

        self.start_updates()

        self.socketio.run(
            self.app,
            host=host,
            port=self.port,
            debug=debug,
            allow_unsafe_werkzeug=True,
        )


def create_threejs_server(
    swarm_env: SwarmEnvironment,
    port: int = 5000,
    enable_path_tracing: bool = True,
    update_interval: float = 0.1,
):
    """create Three.js visualization server"""
    try:
        return ThreeJSVisualizationServer(
            swarm_env, port, enable_path_tracing, update_interval
        )
    except Exception as e:
        print(f"failed to create Three.js server: {e}")
        return None
