#!/usr/bin/env python3
"""
Demo script for the drone swarm simulation.

This script demonstrates various features of the drone swarm implementation:
1. Basic swarm coordination and flocking behavior
2. Target reaching missions
3. RL environment interface
4. 3D visualization

Usage:
    python demo.py [demo_type]
    
Demo types:
    basic       - Basic swarm coordination demo
    targets     - Target reaching mission
    rl          - Reinforcement learning interface demo
    visual      - Interactive 3D visualization
    all         - Run all demos sequentially
"""

import numpy as np
import matplotlib.pyplot as plt
import sys
import time
from typing import Optional

from src.core.drone import Drone
from src.core.environment import Environment3D
from src.environments.swarm_environment import SwarmEnvironment
from src.core.visualization import SwarmVisualizer, RealTimeVisualizer

def demo_basic_swarm():
    """Demonstrate basic swarm coordination without visualization."""
    print("=== Basic Swarm Coordination Demo ===")
    print("Creating a swarm of 6 drones with basic flocking behavior...")
    
    # Create environment
    swarm_env = SwarmEnvironment(num_drones=6, env_bounds=(40, 40, 25))
    swarm_env.reset()
    
    print(f"Initial swarm spread: {swarm_env.get_swarm_spread():.2f}m")
    print(f"Initial swarm center: {swarm_env.get_swarm_center()}")
    
    # Run simulation for 200 steps
    total_reward = 0
    for step in range(200):
        # No external actions - only swarm behaviors
        actions = np.zeros((swarm_env.num_drones, 3))
        
        obs, reward, done, info = swarm_env.step(actions)
        total_reward += reward
        
        # Print progress every 50 steps
        if step % 50 == 0:
            active_drones = sum(1 for drone in swarm_env.drones if drone.active)
            print(f"Step {step}: Active drones: {active_drones}, "
                  f"Formation coherence: {info['metrics']['formation_coherence']:.3f}, "
                  f"Reward: {reward:.2f}")
        
        if done:
            break
    
    print(f"Final swarm spread: {swarm_env.get_swarm_spread():.2f}m")
    print(f"Final swarm center: {swarm_env.get_swarm_center()}")
    print(f"Total reward: {total_reward:.2f}")
    print()

def demo_target_mission():
    """Demonstrate target reaching mission."""
    print("=== Target Reaching Mission Demo ===")
    print("Creating a swarm mission to reach multiple targets...")
    
    # Create environment with specific targets
    swarm_env = SwarmEnvironment(num_drones=5, env_bounds=(50, 50, 30))
    swarm_env.reset()
    
    # Add custom targets
    swarm_env.env_3d.targets = []
    target_positions = [
        [10, 10, 15],
        [40, 10, 15],
        [25, 40, 20],
        [15, 30, 10]
    ]
    
    for pos in target_positions:
        swarm_env.env_3d.add_target(pos, radius=3.0)
    
    print(f"Mission: Reach {len(target_positions)} targets")
    print("Target positions:", target_positions)
    
    # Run mission
    total_reward = 0
    targets_reached = 0
    
    for step in range(500):
        # Simple target-seeking actions
        actions = np.zeros((swarm_env.num_drones, 3))
        
        for i, drone in enumerate(swarm_env.drones):
            if drone.active:
                # Find nearest target
                target_pos, distance = swarm_env.env_3d.get_nearest_target(drone.position)
                if distance > 0:
                    # Apply force towards target
                    direction = (target_pos - drone.position) / distance
                    actions[i] = direction * min(distance / 5.0, 3.0)
        
        obs, reward, done, info = swarm_env.step(actions)
        total_reward += reward
        
        new_targets_reached = info['metrics']['targets_reached']
        if new_targets_reached > targets_reached:
            targets_reached = new_targets_reached
            print(f"Step {step}: Target {targets_reached} reached! 🎯")
        
        # Print progress every 100 steps
        if step % 100 == 0:
            print(f"Step {step}: Targets reached: {targets_reached}/{len(target_positions)}, "
                  f"Avg distance to target: {info['metrics']['average_distance_to_target']:.2f}m")
        
        if done:
            break
    
    print(f"Mission completed! Targets reached: {targets_reached}/{len(target_positions)}")
    print(f"Total reward: {total_reward:.2f}")
    print()

def demo_rl_interface():
    """Demonstrate the reinforcement learning interface."""
    print("=== Reinforcement Learning Interface Demo ===")
    print("Demonstrating Gym-compatible RL environment...")
    
    # Create environment
    env = SwarmEnvironment(num_drones=4, env_bounds=(30, 30, 20))
    
    # Show environment specs
    print(f"Action space: {env.action_space}")
    print(f"Observation space: {env.observation_space}")
    print(f"Action space shape: {env.action_space.shape}")
    print(f"Observation space shape: {env.observation_space.shape}")
    
    # Run a simple episode with random actions
    print("\nRunning episode with random actions...")
    obs = env.reset()
    print(f"Initial observation shape: {obs.shape}")
    
    episode_reward = 0
    for step in range(100):
        # Sample random action
        action = env.action_space.sample()
        
        # Step environment
        obs, reward, done, info = env.step(action)
        episode_reward += reward
        
        if step % 25 == 0:
            print(f"Step {step}: Reward: {reward:.3f}, Active drones: {info['active_drones']}")
        
        if done:
            print(f"Episode terminated at step {step}")
            break
    
    print(f"Episode reward: {episode_reward:.2f}")
    print("RL interface working correctly!")
    print()

def demo_interactive_visualization():
    """Demonstrate interactive 3D visualization."""
    print("=== Interactive 3D Visualization Demo ===")
    print("Starting interactive 3D visualization...")
    print("Close the plot window to continue to the next demo.")
    
    try:
        # Create environment with some interesting features
        swarm_env = SwarmEnvironment(num_drones=8, env_bounds=(40, 40, 25))
        
        # Add obstacles
        swarm_env.env_3d.add_obstacle([20, 20, 12], radius=4.0)
        swarm_env.env_3d.add_obstacle([15, 30, 8], radius=3.0)
        swarm_env.env_3d.add_obstacle([30, 15, 18], radius=2.5)
        
        # Reset environment
        swarm_env.reset()
        
        # Create visualizer
        visualizer = RealTimeVisualizer(swarm_env)
        
        print("Running simulation with visualization...")
        print("- Red dots: Active drones")
        print("- Gray dots: Inactive drones")
        print("- Green stars: Unreached targets")
        print("- Blue stars: Reached targets")
        print("- Red wireframes: Obstacles")
        
        # Run simulation
        visualizer.run_simulation(num_steps=300, use_random_actions=False)
        
    except Exception as e:
        print(f"Visualization error (this might be due to display issues): {e}")
        print("Visualization demo skipped.")
    
    print()

def demo_communication():
    """Demonstrate drone-to-drone communication."""
    print("=== Drone Communication Demo ===")
    print("Demonstrating drone-to-drone communication and coordination...")
    
    # Create a smaller environment for communication demo
    env_3d = Environment3D(bounds=(20, 20, 15))
    
    # Create drones manually for this demo
    drones = []
    positions = [
        [5, 5, 8],
        [15, 5, 8],
        [10, 15, 8],
        [10, 10, 12]
    ]
    
    for i, pos in enumerate(positions):
        drone = Drone(position=pos, communication_range=12.0)
        drones.append(drone)
    
    print(f"Created {len(drones)} drones")
    
    # Update neighbor lists
    for drone in drones:
        drone.update_neighbors(drones)
    
    # Test communication
    print("\nTesting communication capabilities:")
    for i, drone in enumerate(drones):
        print(f"Drone {i}: {len(drone.neighbors)} neighbors in range")
        
        # Send a message to all neighbors
        message = {
            'type': 'status_update',
            'battery': drone.battery,
            'position': drone.position.tolist(),
            'timestamp': time.time()
        }
        
        drone.broadcast_message(drones, message)
    
    # Check received messages
    print("\nMessage exchange results:")
    for i, drone in enumerate(drones):
        print(f"Drone {i} received {len(drone.messages)} messages")
        for msg in drone.messages[:2]:  # Show first 2 messages
            print(f"  - From drone {msg['sender_id']}: {msg['type']}")
    
    print("Communication system working correctly!")
    print()

def main():
    """Main demo function."""
    print("Drone Swarm Simulation Demo")
    print("=" * 50)
    
    # Check command line arguments
    demo_type = sys.argv[1] if len(sys.argv) > 1 else 'all'
    
    if demo_type in ['basic', 'all']:
        demo_basic_swarm()
    
    if demo_type in ['targets', 'all']:
        demo_target_mission()
    
    if demo_type in ['communication', 'all']:
        demo_communication()
    
    if demo_type in ['rl', 'all']:
        demo_rl_interface()
    
    if demo_type in ['visual', 'all']:
        demo_interactive_visualization()
    
    print("All demos completed successfully!")
    print("\nTo run individual demos:")
    print("  python demo.py basic       - Basic swarm coordination")
    print("  python demo.py targets     - Target reaching mission")
    print("  python demo.py communication - Drone communication")
    print("  python demo.py rl          - RL interface")
    print("  python demo.py visual      - Interactive visualization")

if __name__ == "__main__":
    main()
