#!/usr/bin/env python3
"""
enhanced 3D visualization demo using Panda3D

demonstrates the improved visualization with:
- realistic drone models
- flight path tracing
- enhanced environment graphics
- payload start/end point visualization
"""

import sys
import os
import time
import numpy as np

# add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from panda3d.core import loadPrcFileData

# Configure for headless rendering - try multiple approaches
loadPrcFileData("", "window-type none")  # Force no window
loadPrcFileData("", "audio-library-name null")  # Disable audio
loadPrcFileData("", "show-frame-rate-meter 0")
loadPrcFileData("", "want-directtools #f")
loadPrcFileData("", "want-tk #f")
loadPrcFileData("", "want-pstats 0")
loadPrcFileData("", "default-directnotify-level warning")

# Try software rendering fallback
loadPrcFileData("", "framebuffer-software 1")
loadPrcFileData("", "framebuffer-hardware 0")
loadPrcFileData("", "require-window 0")

# Alternative: try tinydisplay for pure software
loadPrcFileData("", "load-display tinydisplay")

from src.environments.payload_delivery_env import PayloadDeliveryEnvironment
from src.core.payload import PayloadStatus

try:
    from src.core.panda3d_visualizer import create_enhanced_visualization, PANDA3D_AVAILABLE
except ImportError:
    PANDA3D_AVAILABLE = False

def demo_basic_enhanced_visualization():
    """demonstrate basic enhanced 3D visualization"""
    print("=== Enhanced 3D Visualization Demo ===")
    
    if not PANDA3D_AVAILABLE:
        print("Panda3D not available. Install with: pip install panda3d")
        return
    
    print("creating environment with drones and payloads...")
    
    # create environment with some drones and payloads
    env = PayloadDeliveryEnvironment(
        num_drones=4,
        env_bounds=(50, 50, 30),
        num_payloads=3,
        max_steps=2000,
        enable_realtime_viz=False
    )
    
    # add some obstacles for visual interest
    env.env_3d.add_obstacle([20, 20, 15], radius=5.0)
    env.env_3d.add_obstacle([35, 15, 10], radius=3.0)
    env.env_3d.add_obstacle([15, 35, 12], radius=4.0)
    
    # add some targets
    env.env_3d.add_target([10, 10, 20], radius=2.0)
    env.env_3d.add_target([40, 40, 15], radius=2.0)
    
    print("payloads in environment:")
    for i, payload in enumerate(env.payload_manager.payloads):
        pickup_pos = payload.pickup_position
        delivery_pos = payload.delivery_position
        print(f"  payload {i+1}: {payload.weight:.1f}kg")
        print(f"    pickup: ({pickup_pos[0]:.1f}, {pickup_pos[1]:.1f}, {pickup_pos[2]:.1f})")
        print(f"    delivery: ({delivery_pos[0]:.1f}, {delivery_pos[1]:.1f}, {delivery_pos[2]:.1f})")
    
    print("\ncreating enhanced 3D visualization...")
    print("features:")
    print("- realistic drone models (or geometric fallback)")
    print("- real-time flight path tracing")
    print("- payload pickup/delivery markers")
    print("- enhanced lighting and environment")
    print("- mouse controls for camera movement")
    
    # create the enhanced visualization
    visualizer = create_enhanced_visualization(env, enable_path_tracing=True)
    
    if visualizer:
        print("\nvisualization controls:")
        print("- mouse: rotate camera view")
        print("- scroll wheel: zoom in/out")
        print("- close window to exit")
        print("\nstarting enhanced visualization...")
        
        # setup a simple animation to show drone movement
        env.reset()
        
        # run a simple simulation to show movement
        def update_simulation(task):
            # simple movement pattern for demonstration
            for i, drone in enumerate(env.drones):
                if drone.active:
                    # circular movement pattern
                    t = task.time * 0.5 + i * 1.57  # phase offset for each drone
                    center_x, center_y = 25, 25
                    radius = 10 + i * 3
                    
                    target_x = center_x + radius * np.cos(t)
                    target_y = center_y + radius * np.sin(t)
                    target_z = 15 + 5 * np.sin(t * 2)
                    
                    # move drone toward target
                    direction = np.array([target_x, target_y, target_z]) - drone.position
                    distance = np.linalg.norm(direction)
                    
                    if distance > 0:
                        direction = direction / distance
                        force = direction * min(3.0, distance)
                        drone.apply_force(force)
                    
                    # update drone physics
                    drone.update_physics(0.1)
            
            # update payload positions based on carriers
            carrier_positions = {drone.id: drone.position for drone in env.drones if drone.active}
            env.payload_manager.update_carried_payloads(carrier_positions, int(task.time * 10))
            
            return task.cont
        
        # start the simulation update task
        visualizer.taskMgr.add(update_simulation, "demo_simulation")
        
        # run the visualization
        visualizer.run()
        
        print("enhanced visualization demo completed!")
    else:
        print("failed to create enhanced visualization")

def demo_payload_delivery_visualization():
    """demonstrate payload delivery with enhanced visualization"""
    print("\n=== Payload Delivery Enhanced Visualization Demo ===")
    
    if not PANDA3D_AVAILABLE:
        print("Panda3D not available. Install with: pip install panda3d")
        return
    
    print("creating payload delivery scenario...")
    
    # create a focused payload delivery environment
    env = PayloadDeliveryEnvironment(
        num_drones=3,
        env_bounds=(40, 40, 25),
        num_payloads=2,
        max_steps=1500,
        payload_weight_range=(0.5, 2.0),
        enable_realtime_viz=False
    )
    
    # create an interesting environment
    env.env_3d.add_obstacle([20, 20, 12], radius=6.0)
    env.env_3d.add_obstacle([10, 30, 8], radius=3.0)
    env.env_3d.add_target([35, 35, 20], radius=2.0)
    
    print("creating enhanced visualization with payload focus...")
    visualizer = create_enhanced_visualization(env, enable_path_tracing=True)
    
    if visualizer:
        print("\nenhanced features for payload delivery:")
        print("- orange cubes: payload pickup points")
        print("- cyan cubes: payload delivery points")
        print("- golden spheres: payloads waiting for pickup")
        print("- drone color changes when carrying payloads")
        print("- real-time path tracing shows flight history")
        
        env.reset()
        
        def delivery_simulation(task):
            # simple AI to demonstrate payload delivery
            for i, drone in enumerate(env.drones):
                if not drone.active:
                    continue
                
                # basic payload delivery logic
                if not drone.is_carrying_payload():
                    # find nearest payload to pick up
                    nearest_payload = None
                    min_distance = float('inf')
                    
                    for payload in env.payload_manager.payloads:
                        if payload.status == PayloadStatus.WAITING:
                            distance = np.linalg.norm(drone.position - payload.pickup_position)
                            if distance < min_distance:
                                min_distance = distance
                                nearest_payload = payload
                    
                    if nearest_payload:
                        # move toward pickup
                        direction = nearest_payload.pickup_position - drone.position
                        distance = np.linalg.norm(direction)
                        
                        if distance > 0:
                            direction = direction / distance
                            force = direction * min(4.0, distance * 0.5)
                            drone.apply_force(force)
                        
                        # attempt pickup if close
                        if distance < 3.0 and drone.can_carry_payload(nearest_payload.weight):
                            success = nearest_payload.pickup([drone.id], int(task.time * 10))
                            if success:
                                drone.attach_payload(nearest_payload.id, nearest_payload.weight)
                                print(f"drone {i} picked up payload {nearest_payload.id[:8]}")
                else:
                    # carrying payload - move to delivery
                    for payload in env.payload_manager.payloads:
                        if payload.id in drone.carrying_payload_ids:
                            direction = payload.delivery_position - drone.position
                            distance = np.linalg.norm(direction)
                            
                            if distance > 0:
                                direction = direction / distance
                                force = direction * min(4.0, distance * 0.5)
                                drone.apply_force(force)
                            
                            # attempt delivery if close
                            if distance < 2.0:
                                payload.status = PayloadStatus.DELIVERED
                                payload.delivery_time = int(task.time * 10)
                                drone.detach_payload(payload.id)
                                print(f"drone {i} delivered payload {payload.id[:8]}")
                
                # update physics
                drone.update_physics(0.1)
            
            # update payload positions
            carrier_positions = {drone.id: drone.position for drone in env.drones if drone.active}
            env.payload_manager.update_carried_payloads(carrier_positions, int(task.time * 10))
            
            return task.cont
        
        visualizer.taskMgr.add(delivery_simulation, "delivery_demo")
        
        print("\nstarting payload delivery visualization...")
        print("watch the drones pick up and deliver payloads!")
        visualizer.run()
        
        print("payload delivery visualization demo completed!")
    else:
        print("failed to create payload delivery visualization")

def main():
    """main demo function"""
    print("Enhanced 3D Visualization Demo")
    print("=" * 50)
    
    demo_type = sys.argv[1] if len(sys.argv) > 1 else 'all'
    
    if demo_type in ['basic', 'all']:
        demo_basic_enhanced_visualization()
    
    if demo_type in ['payload', 'all']:
        demo_payload_delivery_visualization()
    
    print("\nTo run individual demos:")
    print("  python demo_enhanced_3d.py basic     - Basic enhanced visualization")
    print("  python demo_enhanced_3d.py payload   - Payload delivery visualization")

if __name__ == "__main__":
    main()
