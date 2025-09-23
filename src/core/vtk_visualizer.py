"""
vtk-based enhanced 3D visualization for drone swarms

provides robust scientific visualization with:
- drone model rendering with path tracing
- payload pickup/delivery visualization
- works in headless environments
- export capabilities for analysis
"""

import numpy as np
from typing import List, Optional, Dict, Tuple, TYPE_CHECKING
import os
from collections import deque
import json
import time

try:
    import vtk
    VTK_AVAILABLE = True
except ImportError:
    VTK_AVAILABLE = False
    # create dummy vtk module to prevent import errors during development
    class DummyVTK:
        def __getattr__(self, name):
            def dummy_method(*args, **kwargs):
                raise ImportError("VTK is required. Install with: pip install vtk>=9.0.0")
            return dummy_method
    vtk = DummyVTK()

from .drone import Drone
from .environment import Environment3D
from ..environments.swarm_environment import SwarmEnvironment

if TYPE_CHECKING:
    from ..environments.payload_delivery_env import PayloadDeliveryEnvironment

class VTKDroneVisualizer:
    """robust 3D visualizer using VTK for scientific visualization"""
    
    def __init__(self, swarm_env: SwarmEnvironment, enable_path_tracing: bool = True, 
                 headless: bool = False, export_dir: str = "vtk_exports"):
        """
        initialize VTK visualizer
        
        Args:
            swarm_env: swarm environment to visualize
            enable_path_tracing: whether to show flight paths
            headless: run without display (for server environments)
            export_dir: directory for exported visualizations
        """
        if not VTK_AVAILABLE:
            raise ImportError("VTK is required for enhanced visualization. Install with: pip install vtk")
        
        self.swarm_env = swarm_env
        self.enable_path_tracing = enable_path_tracing
        self.headless = headless
        self.export_dir = export_dir
        
        # ensure export directory exists
        os.makedirs(export_dir, exist_ok=True)
        
        # VTK components
        self.renderer = vtk.vtkRenderer()
        self.render_window = vtk.vtkRenderWindow()
        self.render_window_interactor = None
        
        # visualization elements
        self.drone_actors = {}
        self.drone_paths = {}  # path history for each drone
        self.path_actors = {}  # visual path actors
        self.max_path_length = 200
        
        # payload visualization
        self.payload_actors = {}
        self.pickup_actors = {}
        self.delivery_actors = {}
        
        # environment elements
        self.ground_actor = None
        self.boundary_actor = None
        self.obstacle_actors = []
        self.target_actors = []
        
        # setup the visualization
        self.setup_renderer()
        self.setup_environment()
        self.setup_drones()
        
        if not headless:
            self.setup_interactive()
    
    def setup_renderer(self):
        """setup VTK renderer with lighting and camera"""
        # set background color (sky blue)
        self.renderer.SetBackground(0.5, 0.8, 1.0)
        
        # add lighting
        light = vtk.vtkLight()
        light.SetPosition(50, 50, 100)
        light.SetFocalPoint(25, 25, 15)
        light.SetColor(1.0, 1.0, 0.9)
        light.SetIntensity(0.8)
        self.renderer.AddLight(light)
        
        # add ambient light
        self.renderer.SetAmbient(0.3, 0.3, 0.3)
        
        # setup render window
        self.render_window.AddRenderer(self.renderer)
        self.render_window.SetSize(1024, 768)
        self.render_window.SetWindowName("Drone Swarm VTK Visualization")
        
        if self.headless:
            self.render_window.SetOffScreenRendering(1)
        
        # set camera position for good view
        bounds = self.swarm_env.env_3d.bounds
        camera = self.renderer.GetActiveCamera()
        camera_distance = max(bounds) * 1.2
        camera.SetPosition(camera_distance, -camera_distance, camera_distance * 0.8)
        camera.SetFocalPoint(bounds[0]/2, bounds[1]/2, bounds[2]/2)
        camera.SetViewUp(0, 0, 1)
    
    def setup_interactive(self):
        """setup interactive controls (only for non-headless mode)"""
        if not self.headless:
            self.render_window_interactor = vtk.vtkRenderWindowInteractor()
            self.render_window_interactor.SetRenderWindow(self.render_window)
            
            # add interactor style for better navigation
            style = vtk.vtkInteractorStyleTrackballCamera()
            self.render_window_interactor.SetInteractorStyle(style)
    
    def setup_environment(self):
        """create the 3D environment with ground, boundaries, obstacles"""
        self.create_ground_plane()
        self.create_boundaries()
        self.create_obstacles()
        self.create_targets()
    
    def create_ground_plane(self):
        """create a ground plane with grid texture"""
        bounds = self.swarm_env.env_3d.bounds
        
        # create plane
        plane = vtk.vtkPlaneSource()
        plane.SetOrigin(0, 0, 0)
        plane.SetPoint1(bounds[0], 0, 0)
        plane.SetPoint2(0, bounds[1], 0)
        plane.SetResolution(20, 20)  # for grid lines
        
        # create mapper and actor
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(plane.GetOutputPort())
        
        self.ground_actor = vtk.vtkActor()
        self.ground_actor.SetMapper(mapper)
        self.ground_actor.GetProperty().SetColor(0.2, 0.6, 0.2)  # green
        self.ground_actor.GetProperty().SetRepresentationToWireframe()  # grid effect
        
        self.renderer.AddActor(self.ground_actor)
    
    def create_boundaries(self):
        """create wireframe boundary box"""
        bounds = self.swarm_env.env_3d.bounds
        
        # create outline
        outline = vtk.vtkOutlineSource()
        outline.SetBounds(0, bounds[0], 0, bounds[1], 0, bounds[2])
        
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(outline.GetOutputPort())
        
        self.boundary_actor = vtk.vtkActor()
        self.boundary_actor.SetMapper(mapper)
        self.boundary_actor.GetProperty().SetColor(0.5, 0.5, 0.5)
        self.boundary_actor.GetProperty().SetOpacity(0.5)
        
        self.renderer.AddActor(self.boundary_actor)
    
    def create_obstacles(self):
        """create spherical obstacles"""
        for obstacle in self.swarm_env.env_3d.obstacles:
            sphere = vtk.vtkSphereSource()
            sphere.SetCenter(obstacle['position'])
            sphere.SetRadius(obstacle['radius'])
            sphere.SetPhiResolution(20)
            sphere.SetThetaResolution(20)
            
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(sphere.GetOutputPort())
            
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            actor.GetProperty().SetColor(0.8, 0.3, 0.3)  # red
            actor.GetProperty().SetOpacity(0.7)
            
            self.obstacle_actors.append(actor)
            self.renderer.AddActor(actor)
    
    def create_targets(self):
        """create target spheres"""
        for target in self.swarm_env.env_3d.targets:
            sphere = vtk.vtkSphereSource()
            sphere.SetCenter(target['position'])
            sphere.SetRadius(target.get('radius', 2.0) * 0.5)
            sphere.SetPhiResolution(15)
            sphere.SetThetaResolution(15)
            
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(sphere.GetOutputPort())
            
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            
            if target.get('reached', False):
                actor.GetProperty().SetColor(0.3, 0.8, 0.3)  # green if reached
            else:
                actor.GetProperty().SetColor(0.3, 0.3, 0.8)  # blue if not reached
            
            actor.GetProperty().SetOpacity(0.8)
            
            self.target_actors.append(actor)
            self.renderer.AddActor(actor)
    
    def setup_drones(self):
        """create drone visualizations"""
        for drone in self.swarm_env.drones:
            if drone.active:
                # create drone actor
                drone_actor = self.create_drone_actor(drone)
                self.drone_actors[drone.id] = drone_actor
                self.renderer.AddActor(drone_actor)
                
                # initialize path tracking
                if self.enable_path_tracing:
                    self.drone_paths[drone.id] = deque(maxlen=self.max_path_length)
                    self.path_actors[drone.id] = None
    
    def create_drone_actor(self, drone: Drone) -> vtk.vtkActor:
        """create a VTK actor for a drone"""
        # try to load 3D model first
        model_path = "scene-models/Simple-Quadcopter.glb"
        
        if os.path.exists(model_path):
            try:
                actor = self.load_3d_model(model_path)
                if actor:
                    return actor
            except Exception as e:
                print(f"failed to load drone model: {e}")
        
        # fallback: create geometric drone
        return self.create_geometric_drone()
    
    def load_3d_model(self, model_path: str) -> Optional[vtk.vtkActor]:
        """load 3D model (GLB/GLTF) using VTK"""
        try:
            # VTK has limited GLTF support, so we'll use a geometric fallback
            # in a production environment, you might use vtk.vtkGLTFReader() if available
            return self.create_geometric_drone()
        except:
            return None
    
    def create_geometric_drone(self) -> vtk.vtkActor:
        """create a geometric representation of a drone"""
        # create assembly for multi-part drone
        assembly = vtk.vtkAssembly()
        
        # main body (cylinder)
        body = vtk.vtkCylinderSource()
        body.SetHeight(0.2)
        body.SetRadius(0.3)
        body.SetResolution(12)
        
        body_mapper = vtk.vtkPolyDataMapper()
        body_mapper.SetInputConnection(body.GetOutputPort())
        
        body_actor = vtk.vtkActor()
        body_actor.SetMapper(body_mapper)
        body_actor.GetProperty().SetColor(0.2, 0.2, 0.2)  # dark gray
        
        assembly.AddPart(body_actor)
        
        # propellers
        propeller_positions = [(0.4, 0.4, 0.1), (-0.4, 0.4, 0.1), 
                              (0.4, -0.4, 0.1), (-0.4, -0.4, 0.1)]
        
        for pos in propeller_positions:
            prop = vtk.vtkCylinderSource()
            prop.SetHeight(0.05)
            prop.SetRadius(0.15)
            prop.SetResolution(8)
            
            prop_mapper = vtk.vtkPolyDataMapper()
            prop_mapper.SetInputConnection(prop.GetOutputPort())
            
            prop_actor = vtk.vtkActor()
            prop_actor.SetMapper(prop_mapper)
            prop_actor.SetPosition(pos)
            prop_actor.GetProperty().SetColor(0.8, 0.8, 0.8)  # light gray
            prop_actor.GetProperty().SetOpacity(0.8)
            
            assembly.AddPart(prop_actor)
        
        return assembly
    
    def setup_payload_visualization(self, payload_env: 'PayloadDeliveryEnvironment'):
        """setup payload delivery visualization"""
        from ..core.payload import PayloadStatus
        
        for payload in payload_env.payload_manager.payloads:
            # pickup marker (orange cube)
            pickup_actor = self.create_marker_actor(
                payload.pickup_position,
                color=(1, 0.8, 0),
                shape="cube",
                scale=0.5
            )
            self.pickup_actors[payload.id] = pickup_actor
            self.renderer.AddActor(pickup_actor)
            
            # delivery marker (cyan cube)
            delivery_actor = self.create_marker_actor(
                payload.delivery_position,
                color=(0, 0.8, 1),
                shape="cube",
                scale=0.5
            )
            self.delivery_actors[payload.id] = delivery_actor
            self.renderer.AddActor(delivery_actor)
            
            # payload sphere (golden)
            if payload.status != PayloadStatus.DELIVERED:
                payload_actor = self.create_marker_actor(
                    payload.current_position,
                    color=(0.8, 0.6, 0.2),
                    shape="sphere",
                    scale=0.3
                )
                self.payload_actors[payload.id] = payload_actor
                self.renderer.AddActor(payload_actor)
    
    def create_marker_actor(self, position: np.ndarray, color: Tuple[float, float, float],
                           shape: str = "sphere", scale: float = 1.0) -> vtk.vtkActor:
        """create a marker actor at specified position"""
        if shape == "sphere":
            source = vtk.vtkSphereSource()
            source.SetRadius(scale)
            source.SetPhiResolution(12)
            source.SetThetaResolution(12)
        else:  # cube
            source = vtk.vtkCubeSource()
            source.SetXLength(scale)
            source.SetYLength(scale)
            source.SetZLength(scale)
        
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(source.GetOutputPort())
        
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.SetPosition(position[0], position[1], position[2])
        actor.GetProperty().SetColor(*color)
        
        return actor
    
    def update_visualization(self):
        """update all visual elements"""
        self.update_drones()
        
        if self.enable_path_tracing:
            self.update_paths()
        
        if hasattr(self.swarm_env, 'payload_manager'):
            self.update_payloads()
        
        # render the scene
        self.render_window.Render()
    
    def update_drones(self):
        """update drone positions and colors"""
        for drone in self.swarm_env.drones:
            if drone.id in self.drone_actors and drone.active:
                actor = self.drone_actors[drone.id]
                
                # update position
                pos = drone.position
                actor.SetPosition(pos[0], pos[1], pos[2])
                
                # update orientation based on velocity
                vel = drone.velocity
                if np.linalg.norm(vel) > 0.1:
                    # calculate rotation angles
                    heading = np.degrees(np.arctan2(vel[1], vel[0]))
                    actor.SetOrientation(0, 0, heading)
                
                # update color based on status
                if hasattr(actor, 'GetProperty'):  # single actor
                    if drone.is_carrying_payload():
                        actor.GetProperty().SetColor(1, 0.5, 0)  # orange
                    elif drone.battery < 0.3:
                        actor.GetProperty().SetColor(1, 0, 0)  # red
                    else:
                        actor.GetProperty().SetColor(0, 0.8, 1)  # cyan
    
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
        """update visual representation of drone path"""
        if len(path) < 2:
            return
        
        # remove old path actor
        if self.path_actors[drone_id]:
            self.renderer.RemoveActor(self.path_actors[drone_id])
        
        # create new path
        points = vtk.vtkPoints()
        lines = vtk.vtkCellArray()
        
        path_list = list(path)
        for i, pos in enumerate(path_list):
            points.InsertNextPoint(pos[0], pos[1], pos[2])
        
        # create line segments
        for i in range(len(path_list) - 1):
            line = vtk.vtkLine()
            line.GetPointIds().SetId(0, i)
            line.GetPointIds().SetId(1, i + 1)
            lines.InsertNextCell(line)
        
        # create polydata
        path_polydata = vtk.vtkPolyData()
        path_polydata.SetPoints(points)
        path_polydata.SetLines(lines)
        
        # create mapper and actor
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(path_polydata)
        
        path_actor = vtk.vtkActor()
        path_actor.SetMapper(mapper)
        path_actor.GetProperty().SetColor(0, 0.8, 1)  # cyan
        path_actor.GetProperty().SetOpacity(0.6)
        path_actor.GetProperty().SetLineWidth(2)
        
        self.path_actors[drone_id] = path_actor
        self.renderer.AddActor(path_actor)
    
    def update_payloads(self):
        """update payload positions"""
        from ..core.payload import PayloadStatus
        
        if not hasattr(self.swarm_env, 'payload_manager'):
            return
        
        for payload in self.swarm_env.payload_manager.payloads:
            # update payload position if being carried
            if payload.status == PayloadStatus.BEING_CARRIED:
                if payload.id in self.payload_actors:
                    actor = self.payload_actors[payload.id]
                    pos = payload.current_position
                    actor.SetPosition(pos[0], pos[1], pos[2])
            
            # hide payload if delivered
            elif payload.status == PayloadStatus.DELIVERED:
                if payload.id in self.payload_actors:
                    actor = self.payload_actors[payload.id]
                    actor.SetVisibility(False)
    
    def save_screenshot(self, filename: str = None):
        """save current view as image"""
        if filename is None:
            timestamp = int(time.time())
            filename = f"{self.export_dir}/drone_viz_{timestamp}.png"
        
        # ensure full path
        if not os.path.isabs(filename):
            filename = os.path.join(self.export_dir, filename)
        
        # capture screenshot
        w2if = vtk.vtkWindowToImageFilter()
        w2if.SetInput(self.render_window)
        w2if.SetInputBufferTypeToRGB()
        w2if.ReadFrontBufferOff()
        w2if.Update()
        
        # write to file
        writer = vtk.vtkPNGWriter()
        writer.SetFileName(filename)
        writer.SetInputConnection(w2if.GetOutputPort())
        writer.Write()
        
        print(f"screenshot saved: {filename}")
        return filename
    
    def export_scene_data(self, filename: str = None):
        """export scene data for web visualization"""
        if filename is None:
            timestamp = int(time.time())
            filename = f"{self.export_dir}/scene_data_{timestamp}.json"
        
        scene_data = {
            "timestamp": time.time(),
            "environment": {
                "bounds": self.swarm_env.env_3d.bounds,
                "obstacles": [
                    {
                        "position": obs["position"].tolist(),
                        "radius": obs["radius"]
                    } for obs in self.swarm_env.env_3d.obstacles
                ],
                "targets": [
                    {
                        "position": target["position"].tolist(),
                        "radius": target.get("radius", 2.0),
                        "reached": target.get("reached", False)
                    } for target in self.swarm_env.env_3d.targets
                ]
            },
            "drones": [
                {
                    "id": drone.id,
                    "position": drone.position.tolist(),
                    "velocity": drone.velocity.tolist(),
                    "battery": drone.battery,
                    "active": drone.active,
                    "carrying_payload": drone.is_carrying_payload()
                } for drone in self.swarm_env.drones if drone.active
            ],
            "paths": {
                drone_id: [pos.tolist() for pos in path]
                for drone_id, path in self.drone_paths.items()
            }
        }
        
        # add payload data if available
        if hasattr(self.swarm_env, 'payload_manager'):
            scene_data["payloads"] = [
                {
                    "id": payload.id,
                    "pickup_position": payload.pickup_position.tolist(),
                    "delivery_position": payload.delivery_position.tolist(),
                    "current_position": payload.current_position.tolist(),
                    "weight": payload.weight,
                    "status": payload.status.value
                } for payload in self.swarm_env.payload_manager.payloads
            ]
        
        # ensure full path
        if not os.path.isabs(filename):
            filename = os.path.join(self.export_dir, filename)
        
        with open(filename, 'w') as f:
            json.dump(scene_data, f, indent=2)
        
        print(f"scene data exported: {filename}")
        return filename
    
    def run_interactive(self):
        """start interactive visualization (non-headless only)"""
        if self.headless:
            print("cannot run interactive mode in headless configuration")
            return
        
        if self.render_window_interactor:
            print("starting interactive VTK visualization...")
            print("controls:")
            print("- left mouse: rotate")
            print("- right mouse: zoom")
            print("- middle mouse: pan")
            print("- 'q' or close window: quit")
            
            self.render_window_interactor.Initialize()
            self.render_window_interactor.Start()
    
    def cleanup(self):
        """cleanup VTK resources"""
        # remove all actors
        for actor in self.drone_actors.values():
            if actor:
                self.renderer.RemoveActor(actor)
        
        for actor in self.path_actors.values():
            if actor:
                self.renderer.RemoveActor(actor)
        
        for actor in self.payload_actors.values():
            if actor:
                self.renderer.RemoveActor(actor)
        
        for actor in self.pickup_actors.values():
            if actor:
                self.renderer.RemoveActor(actor)
        
        for actor in self.delivery_actors.values():
            if actor:
                self.renderer.RemoveActor(actor)
        
        # cleanup VTK objects
        if self.render_window_interactor:
            self.render_window_interactor.Finalize()

def create_vtk_visualization(swarm_env: SwarmEnvironment, enable_path_tracing: bool = True,
                            headless: bool = False, export_dir: str = "vtk_exports"):
    """create VTK visualization"""
    try:
        visualizer = VTKDroneVisualizer(swarm_env, enable_path_tracing, headless, export_dir)
        
        # setup payload visualization if available
        if hasattr(swarm_env, 'payload_manager'):
            visualizer.setup_payload_visualization(swarm_env)
        
        return visualizer
        
    except ImportError:
        print("VTK not available. Install with: pip install vtk")
        return None
    except Exception as e:
        print(f"failed to create VTK visualization: {e}")
        return None

if __name__ == "__main__":
    # test VTK visualization
    from ..environments.payload_delivery_env import PayloadDeliveryEnvironment
    
    env = PayloadDeliveryEnvironment(
        num_drones=3,
        env_bounds=(30, 30, 20),
        num_payloads=2,
        enable_realtime_viz=False
    )
    
    # add environment elements
    env.env_3d.add_obstacle([15, 15, 10], radius=3.0)
    env.env_3d.add_target([10, 10, 15], radius=2.0)
    
    visualizer = create_vtk_visualization(env, enable_path_tracing=True, headless=True)
    if visualizer:
        print("VTK visualization created successfully!")
        
        # update a few times and save screenshots
        for i in range(5):
            visualizer.update_visualization()
            visualizer.save_screenshot(f"test_frame_{i:03d}.png")
        
        # export scene data
        visualizer.export_scene_data("test_scene.json")
        
        visualizer.cleanup()
        print("VTK visualization test completed!")
    else:
        print("failed to create VTK visualization")
