#!/usr/bin/env python3
"""
vtk and three.js visualization demo

demonstrates advanced 3D visualization with:
- VTK for scientific visualization
- Three.js web-based interactive visualization
- headless rendering capabilities
- export and analysis features
"""

import sys
import os
import time
import numpy as np
import threading

# add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.environments.payload_delivery_env import PayloadDeliveryEnvironment
from src.core.payload import PayloadStatus

# check available visualization backends
try:
    from src.core.vtk_visualizer import create_vtk_visualization, VTK_AVAILABLE
except ImportError:
    VTK_AVAILABLE = False

try:
    from src.web.threejs_server import create_threejs_server
    THREEJS_AVAILABLE = True
except ImportError:
    THREEJS_AVAILABLE = False

def demo_vtk_visualization():
    """demonstrate VTK-based scientific visualization"""
    print("=== VTK Scientific Visualization Demo ===")
    
    if not VTK_AVAILABLE:
        print("VTK not available. Install with: pip install vtk>=9.0.0")
        return
    
    print("creating environment for VTK visualization...")
    
    # create environment
    env = PayloadDeliveryEnvironment(
        num_drones=3,
        env_bounds=(40, 40, 25),
        num_payloads=2,
        max_steps=1000,
        enable_realtime_viz=False
    )
    
    # add interesting environment elements
    env.env_3d.add_obstacle([20, 20, 12], radius=5.0)
    env.env_3d.add_obstacle([10, 30, 8], radius=3.0)
    env.env_3d.add_target([35, 35, 20], radius=2.0)
    env.env_3d.add_target([5, 5, 15], radius=2.0)
    
    print("payloads configured:")
    for i, payload in enumerate(env.payload_manager.payloads):
        pickup_pos = payload.pickup_position
        delivery_pos = payload.delivery_position
        print(f"  payload {i+1}: {payload.weight:.1f}kg")
        print(f"    pickup: ({pickup_pos[0]:.1f}, {pickup_pos[1]:.1f}, {pickup_pos[2]:.1f})")
        print(f"    delivery: ({delivery_pos[0]:.1f}, {delivery_pos[1]:.1f}, {delivery_pos[2]:.1f})")
    
    print("\ncreating VTK visualization...")
    print("features:")
    print("- scientific-grade 3D rendering")
    print("- robust headless operation")
    print("- export capabilities (PNG, JSON)")
    print("- geometric drone models with physics")
    print("- payload delivery tracking")
    
    # create headless VTK visualization
    visualizer = create_vtk_visualization(
        env, 
        enable_path_tracing=True, 
        headless=True,
        export_dir="vtk_demo_exports"
    )
    
    if visualizer:
        print("\nVTK visualization created successfully!")
        print("running simulation with periodic exports...")
        
        env.reset()
        
        # run simulation with periodic screenshots
        for step in range(100):
            # simple movement pattern
            for i, drone in enumerate(env.drones):
                if drone.active:
                    # circular movement
                    t = step * 0.1 + i * 1.57
                    center_x, center_y = 20, 20
                    radius = 8 + i * 2
                    
                    target_x = center_x + radius * np.cos(t)
                    target_y = center_y + radius * np.sin(t)
                    target_z = 12 + 3 * np.sin(t * 2)
                    
                    # move toward target
                    direction = np.array([target_x, target_y, target_z]) - drone.position
                    distance = np.linalg.norm(direction)
                    
                    if distance > 0:
                        direction = direction / distance
                        force = direction * min(2.0, distance)
                        drone.apply_force(force)
                    
                    drone.update_physics(0.1)
            
            # update visualization
            visualizer.update_visualization()
            
            # save periodic screenshots
            if step % 20 == 0:
                filename = f"simulation_step_{step:03d}.png"
                visualizer.save_screenshot(filename)
                print(f"saved screenshot: {filename}")
        
        # export final scene data
        scene_file = visualizer.export_scene_data("final_scene.json")
        print(f"exported scene data: {scene_file}")
        
        visualizer.cleanup()
        print("VTK visualization demo completed!")
        
        print("\nvtk demo results:")
        print("- screenshots saved in vtk_demo_exports/")
        print("- scene data exported as JSON")
        print("- headless operation successful")
        
    else:
        print("failed to create VTK visualization")

def demo_threejs_web_visualization():
    """demonstrate Three.js web-based visualization"""
    print("\n=== Three.js Web Visualization Demo ===")
    
    if not THREEJS_AVAILABLE:
        print("Flask/SocketIO not available. Install with: pip install flask flask-socketio")
        return
    
    print("creating environment for web visualization...")
    
    # create environment
    env = PayloadDeliveryEnvironment(
        num_drones=4,
        env_bounds=(50, 50, 30),
        num_payloads=3,
        max_steps=2000,
        enable_realtime_viz=False
    )
    
    # create interesting scenario
    env.env_3d.add_obstacle([25, 25, 15], radius=6.0)
    env.env_3d.add_obstacle([15, 35, 10], radius=4.0)
    env.env_3d.add_obstacle([35, 15, 12], radius=3.0)
    env.env_3d.add_target([10, 10, 20], radius=2.0)
    env.env_3d.add_target([40, 40, 25], radius=2.0)
    
    print("creating Three.js web server...")
    print("features:")
    print("- browser-based interactive 3D visualization")
    print("- real-time WebSocket updates")
    print("- cross-platform compatibility")
    print("- interactive camera controls")
    print("- no local graphics dependencies")
    
    # create web visualization server
    server = create_threejs_server(
        env,
        port=5000,
        enable_path_tracing=True,
        update_interval=0.1
    )
    
    if server:
        print("\nThree.js server created successfully!")
        print("simulation features:")
        print("- real-time drone movement")
        print("- payload delivery tracking")
        print("- flight path visualization")
        print("- interactive statistics")
        
        # setup a simulation thread
        def run_simulation():
            """run a simple simulation for demonstration"""
            env.reset()
            step = 0
            
            while True:
                try:
                    # simple AI demonstration
                    for i, drone in enumerate(env.drones):
                        if not drone.active:
                            continue
                        
                        # basic payload delivery behavior
                        if not drone.is_carrying_payload():
                            # find nearest payload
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
                                    force = direction * min(3.0, distance * 0.8)
                                    drone.apply_force(force)
                                
                                # attempt pickup if close
                                if distance < 4.0 and drone.can_carry_payload(nearest_payload.weight):
                                    success = nearest_payload.pickup([drone.id], step)
                                    if success:
                                        drone.attach_payload(nearest_payload.id, nearest_payload.weight)
                                        print(f"web demo: drone {i} picked up payload {nearest_payload.id[:8]}")
                        else:
                            # carrying payload - move to delivery
                            for payload in env.payload_manager.payloads:
                                if payload.id in drone.carrying_payload_ids:
                                    direction = payload.delivery_position - drone.position
                                    distance = np.linalg.norm(direction)
                                    
                                    if distance > 0:
                                        direction = direction / distance
                                        force = direction * min(3.0, distance * 0.8)
                                        drone.apply_force(force)
                                    
                                    # attempt delivery if close
                                    if distance < 3.0:
                                        payload.status = PayloadStatus.DELIVERED
                                        payload.delivery_time = step
                                        drone.detach_payload(payload.id, payload.weight)
                                        print(f"web demo: drone {i} delivered payload {payload.id[:8]}")
                        
                        # update physics
                        drone.update_physics(0.1)
                    
                    # update payload positions
                    carrier_positions = {drone.id: drone.position for drone in env.drones if drone.active}
                    env.payload_manager.update_carried_payloads(carrier_positions, step)
                    
                    step += 1
                    time.sleep(0.1)  # 10 Hz update rate
                    
                except KeyboardInterrupt:
                    break
                except Exception as e:
                    print(f"simulation error: {e}")
                    time.sleep(1)
        
        # start simulation in background
        sim_thread = threading.Thread(target=run_simulation)
        sim_thread.daemon = True
        sim_thread.start()
        
        print("\nstarting web server...")
        print("🌐 OPEN YOUR BROWSER TO: http://localhost:5000")
        print("\nweb interface features:")
        print("- real-time 3D drone visualization")
        print("- interactive camera controls (mouse)")
        print("- flight path tracing")
        print("- payload delivery markers")
        print("- live statistics panel")
        print("- simulation controls (start/stop/reset)")
        print("\npress Ctrl+C to stop the server")
        
        try:
            server.run(debug=False, host='0.0.0.0')
        except KeyboardInterrupt:
            print("\nweb server stopped")
        
    else:
        print("failed to create Three.js server")

def demo_comparison():
    """demonstrate comparison between visualization methods"""
    print("\n=== Visualization Methods Comparison ===")
    
    comparison_table = """
    Feature Comparison:
    
    | Feature                | VTK                | Three.js Web       | Panda3D           |
    |------------------------|--------------------|--------------------|-------------------|
    | Performance            | High (60+ FPS)     | High (60+ FPS)     | Very High (60+ FPS)|
    | Headless Operation     | ✅ Excellent       | ✅ Server-based    | ❌ Limited        |
    | Cross-platform        | ✅ Yes             | ✅ Browser-based   | ✅ Yes            |
    | Scientific Features    | ✅ Extensive       | ⚠️ Basic          | ⚠️ Basic          |
    | Interactive Controls   | ✅ Yes             | ✅ Web-based       | ✅ Desktop        |
    | Export Capabilities    | ✅ Multiple formats| ⚠️ Screenshots     | ⚠️ Screenshots    |
    | Setup Complexity       | ⭐ Medium         | ⭐⭐ Easy         | ⭐⭐⭐ Complex    |
    | Network Deployment     | ❌ Local only      | ✅ Web-deployable  | ❌ Local only     |
    | Real-time Collaboration| ❌ No             | ✅ Multi-user      | ❌ No             |
    
    Recommendations:
    - Use VTK for: Scientific analysis, headless servers, data export
    - Use Three.js for: Web deployment, collaboration, easy sharing
    - Use Panda3D for: Game-like visualization, complex 3D models
    """
    
    print(comparison_table)

def main():
    """main demo function"""
    print("Advanced 3D Visualization Demo")
    print("=" * 50)
    
    demo_type = sys.argv[1] if len(sys.argv) > 1 else 'all'
    
    if demo_type in ['vtk', 'all']:
        demo_vtk_visualization()
    
    if demo_type in ['web', 'threejs', 'all']:
        demo_threejs_web_visualization()
    
    if demo_type in ['compare', 'comparison', 'all']:
        demo_comparison()
    
    print("\nTo run individual demos:")
    print("  python demo_vtk_threejs.py vtk        - VTK scientific visualization")
    print("  python demo_vtk_threejs.py web        - Three.js web visualization")
    print("  python demo_vtk_threejs.py compare    - Comparison of methods")

if __name__ == "__main__":
    main()
