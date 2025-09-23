#!/usr/bin/env python3
"""
Demo script for drone swarm payload delivery with MAPPO training.

This script demonstrates the enhanced drone swarm capabilities including:
- Payload delivery coordination
- Multi-agent learning with MAPPO
- Real-time visualization during training
- Delivery tracking and analytics
- Support for payloads requiring multiple drones
"""

import numpy as np
import matplotlib.pyplot as plt
import time
import sys
from typing import Optional

from src.environments.payload_delivery_env import PayloadDeliveryEnvironment
from src.core.payload import PayloadStatus

# Optional imports for MAPPO (requires PyTorch)
try:
    from training.mappo import MAPPOTrainer
    from training.train_mappo_delivery import DeliveryAnalytics
    MAPPO_AVAILABLE = True
except ImportError:
    print("Warning: PyTorch not found. MAPPO training demo will be skipped.")
    print("Install with: pip install torch torchvision")
    MAPPO_AVAILABLE = False

def demo_basic_payload_delivery():
    """Demonstrate basic payload delivery without learning."""
    print("=== Basic Payload Delivery Demo ===")
    print("Demonstrating drone coordination for payload pickup and delivery...")
    
    # Create environment
    env = PayloadDeliveryEnvironment(
        num_drones=4,
        env_bounds=(40, 40, 25),
        num_payloads=2,
        payload_weight_range=(1.0, 3.0),
        max_steps=1000,
        enable_realtime_viz=False
    )
    
    obs = env.reset()
    print(f"Environment created with {env.num_drones} drones and {len(env.payload_manager.payloads)} payloads")
    
    # Show initial payload information
    for i, payload in enumerate(env.payload_manager.payloads):
        print(f"Payload {i+1}: {payload.weight:.2f}kg, "
              f"from {payload.pickup_position} to {payload.delivery_position}")
    
    # Run simulation with simple heuristic behavior
    total_reward = 0
    for step in range(500):
        # Simple heuristic actions
        actions = np.zeros((env.num_drones, 5))
        
        for i, drone in enumerate(env.drones):
            if not drone.active:
                continue
                
            if drone.is_carrying_payload():
                # If carrying payload, head to delivery
                for payload in env.payload_manager.payloads:
                    if payload.id in drone.carrying_payload_ids:
                        direction = payload.delivery_position - drone.position
                        distance = np.linalg.norm(direction)
                        if distance > 0:
                            direction = direction / distance
                            actions[i, :3] = direction * 0.8  # Force towards delivery
                        break
                
                # Try to drop if near delivery
                for payload in env.payload_manager.payloads:
                    if payload.id in drone.carrying_payload_ids:
                        if np.linalg.norm(drone.position - payload.delivery_position) < 3.0:
                            actions[i, 4] = 1.0  # Drop action
                        break
            else:
                # If not carrying, seek nearest payload
                nearest_payload = None
                min_distance = float('inf')
                
                for payload in env.payload_manager.payloads:
                    if payload.status == PayloadStatus.WAITING:
                        distance = np.linalg.norm(drone.position - payload.current_position)
                        if distance < min_distance:
                            min_distance = distance
                            nearest_payload = payload
                
                if nearest_payload:
                    direction = nearest_payload.current_position - drone.position
                    distance = np.linalg.norm(direction)
                    if distance > 0:
                        direction = direction / distance
                        actions[i, :3] = direction * 0.6  # Force towards payload
                    
                    # Try to pickup if close
                    if distance < 3.0:
                        actions[i, 3] = 1.0  # Pickup action
        
        obs, reward, done, info = env.step(actions)
        total_reward += reward
        
        # Print progress every 100 steps
        if step % 100 == 0:
            payload_stats = info['payload_stats']
            print(f"Step {step}: Delivered: {payload_stats['delivered']}/{payload_stats['total_payloads']}, "
                  f"Carrying: {payload_stats['being_carried']}, Reward: {reward:.2f}")
        
        if done:
            break
    
    # Final results
    final_stats = env.payload_manager.get_delivery_statistics()
    print(f"\nResults after {step} steps:")
    print(f"  Payloads delivered: {final_stats['delivered']}/{final_stats['total_payloads']}")
    print(f"  Delivery rate: {final_stats['delivery_rate']:.2f}")
    print(f"  Total reward: {total_reward:.2f}")
    print(f"  Coordination attempts: {env.coordination_attempts}")
    print(f"  Successful coordinations: {env.successful_coordinations}")
    print()

def demo_heavy_payload_coordination():
    """Demonstrate multi-drone coordination for heavy payloads."""
    print("=== Heavy Payload Coordination Demo ===")
    print("Demonstrating multi-drone coordination for payloads requiring multiple carriers...")
    
    # Create environment with heavy payloads
    env = PayloadDeliveryEnvironment(
        num_drones=6,
        env_bounds=(50, 50, 30),
        num_payloads=2,
        payload_weight_range=(3.0, 6.0),  # Heavy payloads requiring coordination
        max_steps=1500,
        enable_realtime_viz=False
    )
    
    obs = env.reset()
    
    # Show payload requirements
    print("Heavy payload delivery mission:")
    for i, payload in enumerate(env.payload_manager.payloads):
        required_drones = max(payload.min_carriers, int(np.ceil(payload.weight / 2.0)))
        print(f"Payload {i+1}: {payload.weight:.2f}kg, requires {required_drones} drones")
        print(f"  From: {payload.pickup_position}")
        print(f"  To:   {payload.delivery_position}")
    
    coordination_events = []
    total_reward = 0
    
    for step in range(800):
        # Enhanced coordination behavior
        actions = np.zeros((env.num_drones, 5))
        
        # Group coordination logic
        for i, drone in enumerate(env.drones):
            if not drone.active:
                continue
            
            if drone.is_carrying_payload():
                # Coordinate movement with other carriers
                for payload in env.payload_manager.payloads:
                    if payload.id in drone.carrying_payload_ids and len(payload.carriers) > 1:
                        # Move in formation with other carriers
                        carrier_positions = []
                        for carrier_id in payload.carriers:
                            for other_drone in env.drones:
                                if other_drone.id == carrier_id:
                                    carrier_positions.append(other_drone.position)
                        
                        if len(carrier_positions) > 1:
                            # Calculate formation center
                            formation_center = np.mean(carrier_positions, axis=0)
                            
                            # Move towards delivery while maintaining formation
                            delivery_force = (payload.delivery_position - formation_center) / np.linalg.norm(payload.delivery_position - formation_center)
                            formation_force = (formation_center - drone.position) * 0.3
                            
                            actions[i, :3] = delivery_force * 0.7 + formation_force
                        
                        # Drop when near delivery
                        if np.linalg.norm(drone.position - payload.delivery_position) < 4.0:
                            actions[i, 4] = 1.0
                        break
            else:
                # Seek coordination opportunities for heavy payloads
                for payload in env.payload_manager.payloads:
                    if payload.status == PayloadStatus.WAITING and payload.weight > 2.0:
                        # Check how many drones are nearby this payload
                        nearby_drones = 0
                        for other_drone in env.drones:
                            if (other_drone.active and not other_drone.is_carrying_payload() and
                                np.linalg.norm(other_drone.position - payload.current_position) < 8.0):
                                nearby_drones += 1
                        
                        required_drones = max(payload.min_carriers, int(np.ceil(payload.weight / 2.0)))
                        
                        if nearby_drones >= required_drones:
                            # Move to payload for coordination
                            direction = payload.current_position - drone.position
                            distance = np.linalg.norm(direction)
                            if distance > 0:
                                actions[i, :3] = direction / distance * 0.8
                            
                            # Attempt pickup if close
                            if distance < 3.0:
                                actions[i, 3] = 1.0
                            break
        
        obs, reward, done, info = env.step(actions)
        total_reward += reward
        
        # Track coordination events
        if env.successful_coordinations > len(coordination_events):
            coordination_events.append({
                'step': step,
                'coordinations': env.successful_coordinations,
                'total_attempts': env.coordination_attempts
            })
            print(f"Step {step}: New coordination achieved! "
                  f"({env.successful_coordinations}/{env.coordination_attempts} total)")
        
        # Progress updates
        if step % 150 == 0:
            payload_stats = info['payload_stats']
            print(f"Step {step}: Progress - Delivered: {payload_stats['delivered']}, "
                  f"Being carried: {payload_stats['being_carried']}, "
                  f"Coordination rate: {info['coordination_rate']:.2f}")
        
        if done:
            break
    
    # Final coordination analysis
    final_stats = env.payload_manager.get_delivery_statistics()
    print(f"\nHeavy Payload Coordination Results:")
    print(f"  Payloads delivered: {final_stats['delivered']}/{final_stats['total_payloads']}")
    print(f"  Coordination success rate: {env.successful_coordinations}/{env.coordination_attempts}")
    print(f"  Total reward: {total_reward:.2f}")
    
    # Show coordination timeline
    if coordination_events:
        print("\nCoordination Timeline:")
        for event in coordination_events:
            print(f"  Step {event['step']}: Coordination {event['coordinations']}")
    
    print()

def demo_mappo_training():
    """Demonstrate MAPPO training with real-time analytics."""
    print("=== MAPPO Training Demo ===")
    
    if not MAPPO_AVAILABLE:
        print("MAPPO training requires PyTorch. Please install with:")
        print("  pip install torch torchvision")
        print("Skipping MAPPO demo.")
        return
    
    print("Demonstrating multi-agent reinforcement learning for payload delivery...")
    print("Training will run for 100 episodes with real-time progress tracking.")
    
    # Create training environment
    env = PayloadDeliveryEnvironment(
        num_drones=4,
        env_bounds=(45, 45, 25),
        num_payloads=3,
        payload_weight_range=(0.8, 4.0),
        max_steps=1200,
        enable_realtime_viz=False  # Disable for demo to avoid display issues
    )
    
    obs_shape = env.observation_space.shape
    action_shape = env.action_space.shape
    
    print(f"Training environment:")
    print(f"  {env.num_drones} drones, {env.num_payloads} payloads per episode")
    print(f"  Observation space: {obs_shape}")
    print(f"  Action space: {action_shape}")
    
    # Create MAPPO trainer
    trainer = MAPPOTrainer(
        env=env,
        state_dim=obs_shape[1],
        action_dim=action_shape[1],
        num_agents=env.num_drones,
        lr=5e-4,  # Slightly higher learning rate for demo
        device='cpu'
    )
    
    # Create analytics
    analytics = DeliveryAnalytics()
    
    print("\nStarting MAPPO training...")
    print("Episode | Reward  | Length | Deliveries | Rate | Coord Rate")
    print("-" * 60)
    
    # Training loop
    num_episodes = 100
    for episode in range(num_episodes):
        # Collect trajectory
        episode_rewards = trainer.collect_trajectories(1)
        episode_reward = episode_rewards[0]
        episode_length = trainer.episode_lengths[-1]
        
        # Record analytics
        analytics.record_episode(episode, env, episode_reward, episode_length)
        
        # Update agents every 10 episodes
        if episode % 10 == 0 and episode > 0:
            for agent in trainer.agents:
                agent.update(batch_size=32, epochs=5)
        
        # Progress logging
        if episode % 10 == 0 or episode == num_episodes - 1:
            payload_stats = env.payload_manager.get_delivery_statistics()
            coord_rate = env.successful_coordinations / max(1, env.coordination_attempts)
            
            print(f"{episode:7d} | {episode_reward:7.1f} | {episode_length:6d} | "
                  f"{payload_stats['delivered']:10d} | {payload_stats['delivery_rate']:4.2f} | {coord_rate:9.2f}")
    
    print("\nTraining completed!")
    
    # Show learning progress
    analytics.plot_training_progress()
    
    # Final evaluation
    print("\nRunning final evaluation...")
    eval_rewards, eval_delivery_rates = trainer.evaluate(num_episodes=5, render=False)
    
    print(f"Final Performance:")
    print(f"  Average reward: {np.mean(eval_rewards):.2f} ± {np.std(eval_rewards):.2f}")
    print(f"  Average delivery rate: {np.mean(eval_delivery_rates):.2f}")
    
    # Show delivery paths if any successful deliveries
    if analytics.delivery_paths:
        print(f"  Total successful delivery paths recorded: {len(analytics.delivery_paths)}")
        analytics.plot_delivery_paths(max_paths=8)
    
    print()

def demo_advanced_scenarios():
    """Demonstrate advanced payload delivery scenarios."""
    print("=== Advanced Scenarios Demo ===")
    print("Testing complex delivery scenarios with mixed payload types...")
    
    # Create environment with diverse payloads
    env = PayloadDeliveryEnvironment(
        num_drones=8,
        env_bounds=(60, 60, 35),
        num_payloads=5,
        payload_weight_range=(0.5, 5.0),
        max_steps=2000
    )
    
    obs = env.reset()
    
    # Manually create diverse payloads for testing
    env.payload_manager.payloads = []
    
    # Light payload
    light_payload = env.payload_manager.create_random_payload(env.env_3d.bounds, 0.5, 1.0)
    light_payload.fragile = False
    env.payload_manager.add_payload(light_payload)
    
    # Medium payload  
    medium_payload = env.payload_manager.create_random_payload(env.env_3d.bounds, 2.0, 2.5)
    medium_payload.fragile = True  # Fragile payload
    env.payload_manager.add_payload(medium_payload)
    
    # Heavy payload requiring coordination
    heavy_payload = env.payload_manager.create_random_payload(env.env_3d.bounds, 4.0, 5.0)
    heavy_payload.min_carriers = 3
    heavy_payload.max_carriers = 4
    env.payload_manager.add_payload(heavy_payload)
    
    print("Advanced scenario payloads:")
    for i, payload in enumerate(env.payload_manager.payloads):
        print(f"  Payload {i+1}: {payload.weight:.2f}kg, "
              f"fragile: {payload.fragile}, "
              f"carriers: {payload.min_carriers}-{payload.max_carriers}")
    
    # Run advanced coordination simulation
    scenario_results = {
        'light_delivered': False,
        'medium_delivered': False,
        'heavy_delivered': False,
        'coordination_events': 0,
        'drops': 0
    }
    
    total_reward = 0
    for step in range(1000):
        # Intelligent multi-objective behavior
        actions = np.zeros((env.num_drones, 5))
        
        # Assign drones to different payload types based on availability and requirements
        available_drones = [i for i, drone in enumerate(env.drones) 
                           if drone.active and not drone.is_carrying_payload()]
        
        # Priority: Heavy payload (needs multiple drones) > Fragile > Light
        for payload in sorted(env.payload_manager.payloads, 
                             key=lambda p: (p.weight, int(p.fragile)), reverse=True):
            
            if payload.status != PayloadStatus.WAITING:
                continue
            
            required_drones = max(payload.min_carriers, 
                                int(np.ceil(payload.weight / 2.0)))
            
            if len(available_drones) >= required_drones:
                # Assign drones to this payload
                assigned_drones = available_drones[:required_drones]
                available_drones = available_drones[required_drones:]
                
                for drone_idx in assigned_drones:
                    drone = env.drones[drone_idx]
                    direction = payload.current_position - drone.position
                    distance = np.linalg.norm(direction)
                    
                    if distance > 0:
                        actions[drone_idx, :3] = direction / distance * 0.8
                    
                    if distance < 3.0:
                        actions[drone_idx, 3] = 1.0  # Pickup attempt
        
        # Handle carrying drones
        for i, drone in enumerate(env.drones):
            if drone.is_carrying_payload():
                for payload in env.payload_manager.payloads:
                    if payload.id in drone.carrying_payload_ids:
                        # Careful handling for fragile payloads
                        force_multiplier = 0.5 if payload.fragile else 0.8
                        
                        direction = payload.delivery_position - drone.position
                        distance = np.linalg.norm(direction)
                        
                        if distance > 0:
                            actions[i, :3] = direction / distance * force_multiplier
                        
                        # Drop when close to delivery
                        if distance < 3.0:
                            actions[i, 4] = 1.0
                        break
        
        obs, reward, done, info = env.step(actions)
        total_reward += reward
        
        # Track scenario progress
        payload_stats = info['payload_stats']
        
        if step % 200 == 0:
            print(f"Step {step}: Delivered {payload_stats['delivered']}/{payload_stats['total_payloads']}, "
                  f"Broken: {payload_stats['broken']}, "
                  f"Coordination rate: {info['coordination_rate']:.2f}")
        
        if done:
            break
    
    # Analyze results
    final_stats = env.payload_manager.get_delivery_statistics()
    print(f"\nAdvanced Scenario Results:")
    print(f"  Payloads delivered: {final_stats['delivered']}/{final_stats['total_payloads']}")
    print(f"  Payloads broken: {final_stats['broken']}")
    print(f"  Final delivery rate: {final_stats['delivery_rate']:.2f}")
    print(f"  Coordination success: {env.successful_coordinations}/{env.coordination_attempts}")
    print(f"  Total reward: {total_reward:.2f}")
    
    # Analyze individual payload outcomes
    print("\nIndividual Payload Analysis:")
    for i, payload in enumerate(env.payload_manager.payloads):
        status_str = payload.status.value
        outcome = "delivered" if payload.status == PayloadStatus.DELIVERED else "failed"
        print(f"  Payload {i+1} ({payload.weight:.2f}kg): {status_str} {outcome}")
        if payload.is_broken:
            print(f"    warning: broken due to rough handling")
        if payload.carrier_history:
            print(f"    Handled by {len(set(h['carriers'] for h in payload.carrier_history if h['carriers']))} different drone teams")
    
    print()

def main():
    """Main demo function."""
    print("Enhanced Drone Swarm Payload Delivery Demo")
    print("=" * 70)
    print("This demo showcases the new payload delivery capabilities:")
    print("• Multi-drone coordination for heavy payloads")
    print("• MAPPO (Multi-Agent PPO) reinforcement learning")
    print("• Real-time training visualization")
    print("• Comprehensive delivery tracking and analytics")
    print("• Support for fragile and complex payload requirements")
    print()
    
    # Check command line arguments
    demo_type = sys.argv[1] if len(sys.argv) > 1 else 'all'
    
    if demo_type in ['basic', 'all']:
        demo_basic_payload_delivery()
    
    if demo_type in ['coordination', 'heavy', 'all']:
        demo_heavy_payload_coordination()
    
    if demo_type in ['mappo', 'training', 'ml', 'all']:
        demo_mappo_training()
    
    if demo_type in ['advanced', 'scenarios', 'all']:
        demo_advanced_scenarios()
    
    print("All payload delivery demos completed!")
    print("\nTo run individual demos:")
    print("  python demo_payload_delivery.py basic       - Basic payload delivery")
    print("  python demo_payload_delivery.py coordination - Heavy payload coordination")
    print("  python demo_payload_delivery.py mappo       - MAPPO training demo")
    print("  python demo_payload_delivery.py advanced    - Advanced scenarios")
    print("\nFor full MAPPO training, use:")
    print("  python train_mappo_delivery.py --episodes 500 --visualize")

if __name__ == "__main__":
    main()
