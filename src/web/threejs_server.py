"""
three.js web server for browser-based drone visualization

provides interactive web-based 3D visualization with:
- real-time updates via WebSocket
- interactive controls
- cross-platform compatibility
- no local graphics dependencies
"""

import os
import json
import time
import threading
from typing import Optional, Dict, Any
from flask import Flask, render_template, jsonify, send_from_directory
from flask_socketio import SocketIO, emit
import numpy as np

from ..environments.swarm_environment import SwarmEnvironment

def json_safe_convert(obj):
    """convert numpy arrays and other non-JSON types to JSON-safe equivalents"""
    if hasattr(obj, 'tolist'):  # numpy arrays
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
    
    def __init__(self, swarm_env: SwarmEnvironment, port: int = 5000, 
                 enable_path_tracing: bool = True, update_interval: float = 0.1):
        """
        initialize Three.js visualization server
        
        Args:
            swarm_env: swarm environment to visualize
            port: web server port
            enable_path_tracing: whether to track drone paths
            update_interval: seconds between updates
        """
        self.swarm_env = swarm_env
        self.port = port
        self.enable_path_tracing = enable_path_tracing
        self.update_interval = update_interval
        
        # drone path tracking
        self.drone_paths = {}
        self.max_path_length = 200
        
        # flask app setup
        self.app = Flask(__name__, 
                        template_folder=self.get_template_dir(),
                        static_folder=self.get_static_dir())
        self.app.config['SECRET_KEY'] = 'drone_viz_secret_key'
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        
        # update thread control
        self.update_thread = None
        self.running = False
        
        self.setup_routes()
        self.setup_socketio_events()
    
    def get_template_dir(self) -> str:
        """get template directory path"""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(current_dir, 'templates')
    
    def get_static_dir(self) -> str:
        """get static files directory path"""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(current_dir, 'static')
    
    def setup_routes(self):
        """setup flask routes"""
        @self.app.route('/')
        def index():
            return render_template('index.html')
        
        @self.app.route('/api/scene_data')
        def get_scene_data():
            return jsonify(self.get_current_scene_data())
        
        @self.app.route('/api/environment')
        def get_environment():
            return jsonify(self.get_environment_data())
        
        @self.app.route('/static/models/<path:filename>')
        def serve_models(filename):
            models_dir = os.path.join(self.get_static_dir(), 'models')
            return send_from_directory(models_dir, filename)
    
    def setup_socketio_events(self):
        """setup WebSocket event handlers"""
        @self.socketio.on('connect')
        def handle_connect():
            print(f"client connected")
            # send initial scene data
            emit('scene_update', self.get_current_scene_data())
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            print(f"client disconnected")
        
        @self.socketio.on('request_update')
        def handle_update_request():
            emit('scene_update', self.get_current_scene_data())
        
        @self.socketio.on('control_simulation')
        def handle_simulation_control(data):
            command = data.get('command')
            if command == 'start':
                self.start_updates()
            elif command == 'stop':
                self.stop_updates()
            elif command == 'reset':
                self.reset_visualization()
    
    def get_environment_data(self) -> Dict[str, Any]:
        """get static environment data"""
        env_data = {
            "bounds": json_safe_convert(self.swarm_env.env_3d.bounds),
            "obstacles": [
                {
                    "position": json_safe_convert(obs["position"]),
                    "radius": float(obs["radius"])
                } for obs in self.swarm_env.env_3d.obstacles
            ],
            "targets": [
                {
                    "position": json_safe_convert(target["position"]),
                    "radius": float(target.get("radius", 2.0)),
                    "reached": bool(target.get("reached", False))
                } for target in self.swarm_env.env_3d.targets
            ]
        }
        return json_safe_convert(env_data)
    
    def get_current_scene_data(self) -> Dict[str, Any]:
        """get current scene data for visualization"""
        # update drone paths if enabled
        if self.enable_path_tracing:
            self.update_drone_paths()
        
        scene_data = {
            "timestamp": time.time(),
            "environment": self.get_environment_data(),
            "drones": [
                {
                    "id": str(drone.id),
                    "position": json_safe_convert(drone.position),
                    "velocity": json_safe_convert(drone.velocity),
                    "battery": float(drone.battery),
                    "active": bool(drone.active),
                    "carrying_payload": bool(drone.is_carrying_payload()),
                    "status": str(self.get_drone_status(drone))
                } for drone in self.swarm_env.drones if drone.active
            ],
            "paths": {
                drone_id: [json_safe_convert(pos) for pos in path]
                for drone_id, path in self.drone_paths.items()
            } if self.enable_path_tracing else {}
        }
        
        # add payload data if available
        if hasattr(self.swarm_env, 'payload_manager'):
            scene_data["payloads"] = [
                {
                    "id": str(payload.id),
                    "pickup_position": json_safe_convert(payload.pickup_position),
                    "delivery_position": json_safe_convert(payload.delivery_position),
                    "current_position": json_safe_convert(payload.current_position),
                    "weight": float(payload.weight),
                    "status": str(payload.status.value)
                } for payload in self.swarm_env.payload_manager.payloads
            ]
        
        # add drone statistics if available  
        if hasattr(self.swarm_env, 'get_drone_statistics'):
            stats = self.swarm_env.get_drone_statistics()
            
            # Map drone indices to actual drone IDs for consistency
            if scene_data["drones"]:
                drone_id_mapping = {i: drone["id"] for i, drone in enumerate(scene_data["drones"])}
                
                # Update per_drone stats with actual drone IDs
                mapped_per_drone = {}
                for idx, drone_stats in stats["per_drone"].items():
                    actual_id = drone_id_mapping.get(idx, str(idx))
                    mapped_per_drone[actual_id] = drone_stats
                
                stats["per_drone"] = mapped_per_drone
            
            scene_data["drone_statistics"] = stats
        
        # ensure entire scene data is JSON-safe
        return json_safe_convert(scene_data)
    
    def get_drone_status(self, drone) -> str:
        """get drone status string for visualization"""
        if drone.is_carrying_payload():
            return "carrying"
        elif drone.battery < 0.3:
            return "low_battery"
        else:
            return "normal"
    
    def update_drone_paths(self):
        """update drone path tracking"""
        for drone in self.swarm_env.drones:
            if drone.active:
                drone_id = drone.id
                
                # initialize path if needed
                if drone_id not in self.drone_paths:
                    self.drone_paths[drone_id] = []
                
                current_pos = drone.position.copy()
                path = self.drone_paths[drone_id]
                
                # add position if moved significantly
                if not path or np.linalg.norm(current_pos - np.array(path[-1])) > 0.5:
                    path.append(current_pos.tolist())
                    
                    # limit path length
                    if len(path) > self.max_path_length:
                        path.pop(0)
    
    def start_updates(self):
        """start real-time updates"""
        if not self.running:
            self.running = True
            self.update_thread = threading.Thread(target=self.update_loop)
            self.update_thread.daemon = True
            self.update_thread.start()
            print("started real-time updates")
    
    def stop_updates(self):
        """stop real-time updates"""
        self.running = False
        if self.update_thread:
            self.update_thread.join(timeout=1.0)
        print("stopped real-time updates")
    
    def update_loop(self):
        """background update loop"""
        while self.running:
            try:
                scene_data = self.get_current_scene_data()
                self.socketio.emit('scene_update', scene_data)
                time.sleep(self.update_interval)
            except Exception as e:
                print(f"update loop error: {e}")
                break
    
    def reset_visualization(self):
        """reset visualization state"""
        self.drone_paths.clear()
        self.socketio.emit('reset_scene')
        print("visualization reset")
    
    def run(self, debug: bool = False, host: str = '0.0.0.0'):
        """start the web server"""
        # ensure template and static directories exist
        os.makedirs(self.get_template_dir(), exist_ok=True)
        os.makedirs(self.get_static_dir(), exist_ok=True)
        
        print(f"starting Three.js visualization server...")
        print(f"open browser to: http://localhost:{self.port}")
        print("press Ctrl+C to stop")
        
        try:
            self.socketio.run(self.app, host=host, port=self.port, debug=debug, allow_unsafe_werkzeug=True)
        finally:
            self.stop_updates()

def create_threejs_server(swarm_env: SwarmEnvironment, port: int = 5000,
                         enable_path_tracing: bool = True, update_interval: float = 0.1):
    """create Three.js visualization server"""
    try:
        server = ThreeJSVisualizationServer(
            swarm_env, port, enable_path_tracing, update_interval
        )
        return server
    except Exception as e:
        print(f"failed to create Three.js server: {e}")
        return None

if __name__ == "__main__":
    # test server
    from ..environments.payload_delivery_env import PayloadDeliveryEnvironment
    
    env = PayloadDeliveryEnvironment(
        num_drones=4,
        env_bounds=(30, 30, 20),
        num_payloads=2,
        enable_realtime_viz=False
    )
    
    env.env_3d.add_obstacle([15, 15, 10], radius=3.0)
    env.env_3d.add_target([10, 10, 15], radius=2.0)
    
    server = create_threejs_server(env, port=5000)
    if server:
        server.run(debug=True)
    else:
        print("failed to create Three.js server")
