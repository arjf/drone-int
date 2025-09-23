"""
enhanced 3D visualization using Panda3D with drone models and path tracing

provides much better 3D rendering with:
- realistic drone models
- path tracing for flight trajectories
- enhanced environment visuals
- payload visualization with start/end points
"""

import numpy as np
from typing import List, Optional, Dict, Tuple, TYPE_CHECKING
import os
from collections import deque

try:
    from direct.showbase.ShowBase import ShowBase
    from direct.task import Task
    from panda3d.core import (
        DirectionalLight, AmbientLight, Vec3, Vec4, Point3,
        CardMaker, Texture, PNMImage, GeomNode, LineSegs,
        RenderState, ColorAttrib, TransparencyAttrib, AntialiasAttrib
    )
    from direct.actor.Actor import Actor
    PANDA3D_AVAILABLE = True
except ImportError:
    PANDA3D_AVAILABLE = False
    ShowBase = object

from .drone import Drone
from .environment import Environment3D
from ..environments.swarm_environment import SwarmEnvironment

if TYPE_CHECKING:
    from ..environments.payload_delivery_env import PayloadDeliveryEnvironment

class Panda3DVisualizer(ShowBase):
    """enhanced 3D visualizer using Panda3D for realistic drone simulation"""
    
    def __init__(self, swarm_env: SwarmEnvironment, enable_path_tracing: bool = True):
        """
        initialize the Panda3D visualizer
        
        Args:
            swarm_env: the swarm environment to visualize
            enable_path_tracing: whether to show drone flight paths
        """
        if not PANDA3D_AVAILABLE:
            raise ImportError("Panda3D is required for enhanced visualization. Install with: pip install panda3d")
        
        super().__init__()
        
        self.swarm_env = swarm_env
        self.enable_path_tracing = enable_path_tracing
        
        # drone models and path tracking
        self.drone_nodes = {}
        self.drone_paths = {}  # store path history for each drone
        self.path_lines = {}   # visual path lines
        self.max_path_length = 200  # maximum path points to keep
        
        # payload visualization
        self.payload_nodes = {}
        self.pickup_markers = {}
        self.delivery_markers = {}
        
        # environment elements
        self.ground_plane = None
        self.obstacles = []
        self.targets = []
        
        # setup the 3D scene
        self.setup_scene()
        self.setup_lighting()
        self.setup_camera()
        self.setup_environment()
        self.load_drone_models()
        
        # start the visualization task
        self.taskMgr.add(self.update_visualization, "update_viz")
    
    def setup_scene(self):
        """setup basic scene properties"""
        # set background color to sky blue
        self.setBackgroundColor(0.5, 0.8, 1.0)
        
        # enable antialiasing for smoother graphics
        render.setAntialias(AntialiasAttrib.MAuto)
        
        # set window title
        base.win.setWindowTitle("Drone Swarm 3D Visualization")
    
    def setup_lighting(self):
        """setup realistic lighting"""
        # ambient light for overall illumination
        ambient_light = AmbientLight("ambient_light")
        ambient_light.setColor(Vec4(0.3, 0.3, 0.3, 1))
        ambient_light_np = render.attachNewNode(ambient_light)
        render.setLight(ambient_light_np)
        
        # directional light for shadows and depth
        directional_light = DirectionalLight("directional_light")
        directional_light.setColor(Vec4(0.8, 0.8, 0.7, 1))
        directional_light.setDirection(Vec3(-1, -1, -1))
        directional_light_np = render.attachNewNode(directional_light)
        directional_light_np.setPos(50, 50, 100)
        render.setLight(directional_light_np)
    
    def setup_camera(self):
        """setup camera for good viewing angle"""
        # position camera for overview of the environment
        bounds = self.swarm_env.env_3d.bounds
        camera_distance = max(bounds) * 1.5
        
        self.camera.setPos(camera_distance, -camera_distance, camera_distance * 0.8)
        self.camera.lookAt(bounds[0]/2, bounds[1]/2, bounds[2]/2)
        
        # enable mouse camera control
        self.enableMouse()
    
    def setup_environment(self):
        """create the 3D environment with ground, obstacles, and targets"""
        self.create_ground_plane()
        self.create_boundaries()
        self.create_obstacles()
        self.create_targets()
    
    def create_ground_plane(self):
        """create a textured ground plane"""
        bounds = self.swarm_env.env_3d.bounds
        
        # create ground plane
        cm = CardMaker("ground")
        cm.setFrame(0, bounds[0], 0, bounds[1])
        self.ground_plane = render.attachNewNode(cm.generate())
        self.ground_plane.setP(-90)  # rotate to be horizontal
        self.ground_plane.setColor(0.2, 0.6, 0.2, 1)  # green ground
        
        # add grid pattern
        self.create_grid_texture()
    
    def create_grid_texture(self):
        """create a grid texture for the ground"""
        # create a simple grid pattern
        size = 64
        image = PNMImage(size, size)
        image.fill(0.2, 0.6, 0.2)  # green background
        
        # add grid lines
        for i in range(0, size, 8):
            for j in range(size):
                image.setXel(i, j, 0.1, 0.5, 0.1)  # darker green lines
                image.setXel(j, i, 0.1, 0.5, 0.1)
        
        tex = Texture()
        tex.load(image)
        tex.setWrapU(Texture.WMRepeat)
        tex.setWrapV(Texture.WMRepeat)
        
        if self.ground_plane:
            self.ground_plane.setTexture(tex)
            self.ground_plane.setTexScale(tex, 10, 10)
    
    def create_boundaries(self):
        """create visual boundaries for the environment"""
        bounds = self.swarm_env.env_3d.bounds
        
        # create wireframe box for boundaries
        lines = LineSegs()
        lines.setColor(0.5, 0.5, 0.5, 0.5)  # gray, semi-transparent
        
        # bottom rectangle
        lines.moveTo(0, 0, 0)
        lines.drawTo(bounds[0], 0, 0)
        lines.drawTo(bounds[0], bounds[1], 0)
        lines.drawTo(0, bounds[1], 0)
        lines.drawTo(0, 0, 0)
        
        # top rectangle
        lines.moveTo(0, 0, bounds[2])
        lines.drawTo(bounds[0], 0, bounds[2])
        lines.drawTo(bounds[0], bounds[1], bounds[2])
        lines.drawTo(0, bounds[1], bounds[2])
        lines.drawTo(0, 0, bounds[2])
        
        # vertical lines
        lines.moveTo(0, 0, 0)
        lines.drawTo(0, 0, bounds[2])
        lines.moveTo(bounds[0], 0, 0)
        lines.drawTo(bounds[0], 0, bounds[2])
        lines.moveTo(bounds[0], bounds[1], 0)
        lines.drawTo(bounds[0], bounds[1], bounds[2])
        lines.moveTo(0, bounds[1], 0)
        lines.drawTo(0, bounds[1], bounds[2])
        
        boundary_node = render.attachNewNode(lines.create())
        boundary_node.setTransparency(TransparencyAttrib.MAlpha)
    
    def create_obstacles(self):
        """create 3D obstacles in the environment"""
        for obstacle in self.swarm_env.env_3d.obstacles:
            # create sphere for obstacle
            obstacle_model = loader.loadModel("environment")
            if obstacle_model:
                sphere = obstacle_model.find("**/sphere")
                if sphere:
                    sphere_copy = sphere.copyTo(render)
                    pos = obstacle['position']
                    radius = obstacle['radius']
                    
                    sphere_copy.setPos(pos[0], pos[1], pos[2])
                    sphere_copy.setScale(radius)
                    sphere_copy.setColor(0.8, 0.3, 0.3, 0.7)  # red, semi-transparent
                    sphere_copy.setTransparency(TransparencyAttrib.MAlpha)
                    
                    self.obstacles.append(sphere_copy)
    
    def create_targets(self):
        """create visual targets in the environment"""
        for target in self.swarm_env.env_3d.targets:
            # create a glowing sphere for targets
            target_model = loader.loadModel("environment")
            if target_model:
                sphere = target_model.find("**/sphere")
                if sphere:
                    sphere_copy = sphere.copyTo(render)
                    pos = target['position']
                    radius = target.get('radius', 2.0)
                    
                    sphere_copy.setPos(pos[0], pos[1], pos[2])
                    sphere_copy.setScale(radius * 0.5)
                    
                    if target.get('reached', False):
                        sphere_copy.setColor(0.3, 0.8, 0.3, 0.8)  # green if reached
                    else:
                        sphere_copy.setColor(0.3, 0.3, 0.8, 0.8)  # blue if not reached
                    
                    sphere_copy.setTransparency(TransparencyAttrib.MAlpha)
                    self.targets.append(sphere_copy)
    
    def load_drone_models(self):
        """load 3D drone models"""
        # path to the drone model
        model_path = "scene-models/Simple-Quadcopter.glb"
        
        for drone in self.swarm_env.drones:
            if drone.active:
                # try to load the drone model
                drone_model = self.load_drone_model(model_path)
                
                if drone_model:
                    drone_model.reparentTo(render)
                    drone_model.setScale(0.5)  # scale down the model
                    self.drone_nodes[drone.id] = drone_model
                    
                    # initialize path tracking
                    if self.enable_path_tracing:
                        self.drone_paths[drone.id] = deque(maxlen=self.max_path_length)
                        self.path_lines[drone.id] = None
    
    def load_drone_model(self, model_path: str):
        """load a single drone model"""
        try:
            # try to load the GLTF model
            if os.path.exists(model_path):
                model = loader.loadModel(model_path)
                if model:
                    return model
            
            # fallback: create a simple geometric drone
            return self.create_simple_drone_model()
            
        except Exception as e:
            print(f"failed to load drone model: {e}")
            return self.create_simple_drone_model()
    
    def create_simple_drone_model(self):
        """create a simple geometric drone as fallback"""
        # create a simple drone from basic shapes
        drone_root = render.attachNewNode("simple_drone")
        
        # main body (cylinder)
        body = loader.loadModel("environment")
        if body:
            cylinder = body.find("**/cylinder")
            if cylinder:
                body_node = cylinder.copyTo(drone_root)
                body_node.setScale(0.3, 0.3, 0.1)
                body_node.setColor(0.2, 0.2, 0.2, 1)  # dark gray body
        
        # propellers (small cylinders)
        propeller_positions = [
            (0.4, 0.4, 0.05),
            (-0.4, 0.4, 0.05),
            (0.4, -0.4, 0.05),
            (-0.4, -0.4, 0.05)
        ]
        
        for pos in propeller_positions:
            prop = loader.loadModel("environment")
            if prop:
                cylinder = prop.find("**/cylinder")
                if cylinder:
                    prop_node = cylinder.copyTo(drone_root)
                    prop_node.setPos(*pos)
                    prop_node.setScale(0.15, 0.15, 0.02)
                    prop_node.setColor(0.8, 0.8, 0.8, 0.8)  # light gray propellers
                    prop_node.setTransparency(TransparencyAttrib.MAlpha)
        
        return drone_root
    
    def setup_payload_visualization(self, payload_env: 'PayloadDeliveryEnvironment'):
        """setup visualization for payload delivery environment"""
        from ..core.payload import PayloadStatus
        
        for payload in payload_env.payload_manager.payloads:
            # create pickup marker
            pickup_marker = self.create_marker(
                payload.pickup_position,
                color=(1, 0.8, 0, 0.8),  # orange
                scale=0.5,
                shape="cube"
            )
            self.pickup_markers[payload.id] = pickup_marker
            
            # create delivery marker
            delivery_marker = self.create_marker(
                payload.delivery_position,
                color=(0, 0.8, 1, 0.8),  # cyan
                scale=0.5,
                shape="cube"
            )
            self.delivery_markers[payload.id] = delivery_marker
            
            # create payload visualization
            if payload.status != PayloadStatus.DELIVERED:
                payload_node = self.create_marker(
                    payload.current_position,
                    color=(0.8, 0.6, 0.2, 1),  # golden
                    scale=0.3,
                    shape="sphere"
                )
                self.payload_nodes[payload.id] = payload_node
    
    def create_marker(self, position: np.ndarray, color: Tuple[float, float, float, float],
                     scale: float = 1.0, shape: str = "sphere"):
        """create a visual marker at the specified position"""
        model = loader.loadModel("environment")
        if model:
            if shape == "sphere":
                marker = model.find("**/sphere")
            else:  # cube
                marker = model.find("**/cube")
            
            if marker:
                marker_node = marker.copyTo(render)
                marker_node.setPos(position[0], position[1], position[2])
                marker_node.setScale(scale)
                marker_node.setColor(*color)
                
                if color[3] < 1.0:  # if transparent
                    marker_node.setTransparency(TransparencyAttrib.MAlpha)
                
                return marker_node
        
        return None
    
    def update_visualization(self, task):
        """update the visualization each frame"""
        try:
            # update drone positions and orientations
            self.update_drones()
            
            # update paths if enabled
            if self.enable_path_tracing:
                self.update_paths()
            
            # update payloads if available
            if hasattr(self.swarm_env, 'payload_manager'):
                self.update_payloads()
            
            return task.cont
            
        except Exception as e:
            print(f"visualization update error: {e}")
            return task.done
    
    def update_drones(self):
        """update drone positions and orientations"""
        for drone in self.swarm_env.drones:
            if drone.id in self.drone_nodes and drone.active:
                drone_node = self.drone_nodes[drone.id]
                
                # update position
                pos = drone.position
                drone_node.setPos(pos[0], pos[1], pos[2])
                
                # update orientation based on velocity
                vel = drone.velocity
                if np.linalg.norm(vel) > 0.1:
                    # calculate heading from velocity
                    heading = np.degrees(np.arctan2(vel[1], vel[0]))
                    drone_node.setH(heading)
                
                # update color based on status
                if drone.is_carrying_payload():
                    drone_node.setColor(1, 0.5, 0, 1)  # orange when carrying
                elif drone.battery < 0.3:
                    drone_node.setColor(1, 0, 0, 1)  # red when low battery
                else:
                    drone_node.setColor(0, 0.8, 1, 1)  # cyan normal
    
    def update_paths(self):
        """update drone flight paths"""
        for drone in self.swarm_env.drones:
            if drone.id in self.drone_paths and drone.active:
                # add current position to path
                current_pos = drone.position.copy()
                path = self.drone_paths[drone.id]
                
                # only add if moved significantly
                if not path or np.linalg.norm(current_pos - path[-1]) > 0.5:
                    path.append(current_pos)
                
                # update visual path
                self.update_path_visual(drone.id, path)
    
    def update_path_visual(self, drone_id: str, path: deque):
        """update the visual representation of a drone's path"""
        if len(path) < 2:
            return
        
        # remove old path line
        if self.path_lines[drone_id]:
            self.path_lines[drone_id].removeNode()
        
        # create new path line
        lines = LineSegs()
        lines.setThickness(2)
        
        # fade the path from recent (bright) to old (dim)
        path_list = list(path)
        for i in range(len(path_list) - 1):
            alpha = (i + 1) / len(path_list)  # fade from 0 to 1
            lines.setColor(0, 0.8, 1, alpha * 0.8)  # cyan path
            
            if i == 0:
                lines.moveTo(path_list[i][0], path_list[i][1], path_list[i][2])
            lines.drawTo(path_list[i+1][0], path_list[i+1][1], path_list[i+1][2])
        
        path_node = render.attachNewNode(lines.create())
        path_node.setTransparency(TransparencyAttrib.MAlpha)
        self.path_lines[drone_id] = path_node
    
    def update_payloads(self):
        """update payload visualizations"""
        from ..core.payload import PayloadStatus
        
        if not hasattr(self.swarm_env, 'payload_manager'):
            return
        
        for payload in self.swarm_env.payload_manager.payloads:
            # update payload position if being carried
            if payload.status == PayloadStatus.BEING_CARRIED:
                if payload.id in self.payload_nodes:
                    payload_node = self.payload_nodes[payload.id]
                    pos = payload.current_position
                    payload_node.setPos(pos[0], pos[1], pos[2])
            
            # hide payload if delivered
            elif payload.status == PayloadStatus.DELIVERED:
                if payload.id in self.payload_nodes:
                    self.payload_nodes[payload.id].hide()
    
    def cleanup(self):
        """cleanup resources"""
        # clean up all nodes
        for node in self.drone_nodes.values():
            if node:
                node.removeNode()
        
        for node in self.path_lines.values():
            if node:
                node.removeNode()
        
        for node in self.payload_nodes.values():
            if node:
                node.removeNode()
        
        for node in self.pickup_markers.values():
            if node:
                node.removeNode()
        
        for node in self.delivery_markers.values():
            if node:
                node.removeNode()

def create_enhanced_visualization(swarm_env: SwarmEnvironment, enable_path_tracing: bool = True):
    """create an enhanced Panda3D visualization"""
    try:
        visualizer = Panda3DVisualizer(swarm_env, enable_path_tracing)
        
        # setup payload visualization if it's a payload delivery environment
        if hasattr(swarm_env, 'payload_manager'):
            visualizer.setup_payload_visualization(swarm_env)
        
        return visualizer
        
    except ImportError:
        print("Panda3D not available. Install with: pip install panda3d")
        return None
    except Exception as e:
        print(f"failed to create enhanced visualization: {e}")
        return None

if __name__ == "__main__":
    # test the enhanced visualization
    from ..environments.payload_delivery_env import PayloadDeliveryEnvironment
    
    env = PayloadDeliveryEnvironment(
        num_drones=4,
        env_bounds=(30, 30, 20),
        num_payloads=2,
        enable_realtime_viz=False
    )
    
    # add some obstacles and targets for visual interest
    env.env_3d.add_obstacle([15, 15, 10], radius=3.0)
    env.env_3d.add_target([10, 10, 15], radius=2.0)
    
    visualizer = create_enhanced_visualization(env)
    if visualizer:
        print("enhanced visualization created successfully!")
        print("close the window to exit")
        visualizer.run()
    else:
        print("failed to create enhanced visualization")
