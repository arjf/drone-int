#!/usr/bin/env python3
"""
simple training script for drone swarm payload delivery without GUI dependencies

provides a streamlined training experience that works reliably
in various environments without GUI or threading complications
"""

import numpy as np
import argparse
import os
import time
from datetime import datetime
import json

# Check for PyTorch availability
try:
    import torch
    from .mappo import MAPPOTrainer
    PYTORCH_AVAILABLE = True
except ImportError:
    print("PyTorch not found. Please install with: pip install torch torchvision")
    PYTORCH_AVAILABLE = False

from src.environments.payload_delivery_env import PayloadDeliveryEnvironment
from src.core.payload import PayloadStatus

# optional web visualization
try:
    from src.web.threejs_server import create_threejs_server
    import threading
    WEB_VIZ_AVAILABLE = True
except ImportError:
    WEB_VIZ_AVAILABLE = False

class SimpleTrainingTracker:
    """simple training progress tracker without GUI dependencies"""
    
    def __init__(self):
        self.episode_data = []
        self.best_delivery_rate = 0.0
        self.best_episode = 0
    
    def record_episode(self, episode: int, reward: float, length: int, 
                      env: PayloadDeliveryEnvironment):
        """Record episode data."""
        stats = env.payload_manager.get_delivery_statistics()
        
        episode_info = {
            'episode': episode,
            'reward': reward,
            'length': length,
            'delivery_rate': stats['delivery_rate'],
            'delivered': stats['delivered'],
            'total_payloads': stats['total_payloads'],
            'coordination_rate': env.successful_coordinations / max(1, env.coordination_attempts),
            'pickup_rate': env.successful_pickups / max(1, env.pickup_attempts)
        }
        
        self.episode_data.append(episode_info)
        
        # Track best performance
        if stats['delivery_rate'] > self.best_delivery_rate:
            self.best_delivery_rate = stats['delivery_rate']
            self.best_episode = episode
    
    def print_progress(self, episode: int, window: int = 10):
        """Print training progress."""
        if len(self.episode_data) < window:
            return
        
        recent_data = self.episode_data[-window:]
        avg_reward = np.mean([d['reward'] for d in recent_data])
        avg_delivery_rate = np.mean([d['delivery_rate'] for d in recent_data])
        avg_coord_rate = np.mean([d['coordination_rate'] for d in recent_data])
        
        print(f"Episode {episode:4d} | "
              f"Avg Reward: {avg_reward:8.2f} | "
              f"Delivery Rate: {avg_delivery_rate:.2f} | "
              f"Coord Rate: {avg_coord_rate:.2f} | "
              f"Best: {self.best_delivery_rate:.2f} (@{self.best_episode})")
    
    def save_results(self, filepath: str):
        """Save training results to file."""
        results = {
            'episode_data': self.episode_data,
            'best_delivery_rate': self.best_delivery_rate,
            'best_episode': self.best_episode,
            'total_episodes': len(self.episode_data)
        }
        
        with open(filepath, 'w') as f:
            json.dump(results, f, indent=2)

def simple_heuristic_training(env: PayloadDeliveryEnvironment, num_episodes: int = 100):
    """Simple heuristic-based training for baseline comparison."""
    print("Running heuristic baseline training...")
    tracker = SimpleTrainingTracker()
    
    for episode in range(num_episodes):
        obs = env.reset()
        total_reward = 0
        
        for step in range(env.max_steps):
            # Simple heuristic policy
            actions = np.zeros((env.num_drones, 5))
            
            for i, drone in enumerate(env.drones):
                if not drone.active:
                    continue
                
                if drone.is_carrying_payload():
                    # Move towards delivery
                    for payload in env.payload_manager.payloads:
                        if payload.id in drone.carrying_payload_ids:
                            direction = payload.delivery_position - drone.position
                            distance = np.linalg.norm(direction)
                            if distance > 0:
                                actions[i, :3] = (direction / distance) * 0.8
                            
                            # Drop if close to delivery
                            if distance < 3.0:
                                actions[i, 4] = 1.0
                            break
                else:
                    # Seek nearest payload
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
                            actions[i, :3] = (direction / distance) * 0.6
                        
                        # Try pickup if close
                        if distance < 3.0:
                            actions[i, 3] = 1.0
            
            obs, reward, done, info = env.step(actions)
            total_reward += reward
            
            if done:
                break
        
        # Record episode
        tracker.record_episode(episode, total_reward, step + 1, env)
        
        # Print progress
        if episode % 10 == 0:
            tracker.print_progress(episode)
    
    return tracker

def mappo_training(env: PayloadDeliveryEnvironment, num_episodes: int = 200, 
                  device: str = 'auto', max_memory_gb: float = 3.5):
    """MAPPO training with GPU optimization."""
    print("Starting GPU-optimized MAPPO training...")
    
    # Create trainer
    trainer = MAPPOTrainer(
        env=env,
        state_dim=env.observation_space.shape[1],
        action_dim=env.action_space.shape[1],
        num_agents=env.num_drones,
        lr=3e-4,
        device=device,
        max_memory_gb=max_memory_gb,
        hidden_dim=128  # Memory-efficient default
    )
    
    tracker = SimpleTrainingTracker()
    
    print("Episode | Reward  | Length | Deliveries | Del Rate | Coord Rate | Best")
    print("-" * 75)
    
    for episode in range(num_episodes):
        # Collect trajectory
        episode_rewards = trainer.collect_trajectories(1)
        episode_reward = episode_rewards[0]
        episode_length = trainer.episode_lengths[-1]
        
        # Record episode
        tracker.record_episode(episode, episode_reward, episode_length, env)
        
        # Update agents periodically
        if episode % 10 == 0 and episode > 0:
            for agent in trainer.agents:
                agent.update(batch_size=64, epochs=8)
        
        # Progress logging
        if episode % 5 == 0:
            data = tracker.episode_data[-1]
            print(f"{episode:7d} | {episode_reward:7.1f} | {episode_length:6d} | "
                  f"{data['delivered']:10d} | {data['delivery_rate']:8.2f} | "
                  f"{data['coordination_rate']:10.2f} | {tracker.best_delivery_rate:.2f}")
    
    return trainer, tracker

def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Simple Drone Swarm Training')
    parser.add_argument('--mode', type=str, default='mappo', choices=['heuristic', 'mappo'],
                       help='Training mode')
    parser.add_argument('--episodes', type=int, default=200, help='Number of episodes')
    parser.add_argument('--num_drones', type=int, default=6, help='Number of drones')
    parser.add_argument('--num_payloads', type=int, default=4, help='Number of payloads')
    parser.add_argument('--max_weight', type=float, default=5.0, help='Max payload weight')
    parser.add_argument('--env_size', type=float, default=60.0, help='Environment size')
    parser.add_argument('--device', type=str, default='auto', help='Device for training (auto/cuda/cpu)')
    parser.add_argument('--max_memory', type=float, default=3.5, help='Max GPU memory to use (GB)')
    parser.add_argument('--save_dir', type=str, default='./simple_results', 
                       help='Directory to save results')
    parser.add_argument('--web_viz', action='store_true', 
                       help='Enable real-time web visualization during training')
    parser.add_argument('--web_port', type=int, default=5000,
                       help='Port for web visualization server')
    
    args = parser.parse_args()
    
    # Check MAPPO availability
    if args.mode == 'mappo' and not PYTORCH_AVAILABLE:
        print("MAPPO mode requires PyTorch. Switching to heuristic mode.")
        args.mode = 'heuristic'
    
    print("Simple Drone Swarm Training")
    print("=" * 50)
    print(f"Mode: {args.mode}")
    print(f"Episodes: {args.episodes}")
    print(f"Drones: {args.num_drones}")
    print(f"Payloads: {args.num_payloads}")
    print(f"Max weight: {args.max_weight}kg")
    print(f"Environment: {args.env_size}m³")
    print(f"Device: {args.device}")
    if args.mode == 'mappo':
        print(f"Max GPU memory: {args.max_memory}GB")
    print()
    
    # Create results directory
    os.makedirs(args.save_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Create environment (no real-time visualization)
    env = PayloadDeliveryEnvironment(
        num_drones=args.num_drones,
        env_bounds=(args.env_size, args.env_size, args.env_size * 0.6),
        max_steps=1500,
        num_payloads=args.num_payloads,
        payload_weight_range=(0.5, args.max_weight),
        enable_realtime_viz=False  # No GUI complications
    )
    
    print(f"Environment created:")
    print(f"  Observation space: {env.observation_space.shape}")
    print(f"  Action space: {env.action_space.shape}")
    
    # Setup web visualization if requested
    web_server = None
    web_thread = None
    if args.web_viz and WEB_VIZ_AVAILABLE:
        print(f"\nStarting web visualization server on port {args.web_port}...")
        web_server = create_threejs_server(env, port=args.web_port, enable_path_tracing=True, update_interval=0.2)
        if web_server:
            def run_web_server():
                web_server.run(debug=False, host='0.0.0.0')
            
            web_thread = threading.Thread(target=run_web_server, daemon=True)
            web_thread.start()
            web_server.start_updates()  # Start real-time updates
            
            print(f"🌐 Web visualization available at: http://localhost:{args.web_port}")
            print("   - Real-time 3D drone visualization")
            print("   - Interactive controls and statistics")
            print("   - Flight path tracing")
        else:
            print("Failed to create web visualization server")
    elif args.web_viz and not WEB_VIZ_AVAILABLE:
        print("Web visualization requested but dependencies not available.")
        print("Install with: pip install flask>=2.0.0 flask-socketio>=5.0.0")
    
    print()
    
    # Run training
    start_time = time.time()
    
    if args.mode == 'heuristic':
        tracker = simple_heuristic_training(env, args.episodes)
        trainer = None
    else:
        trainer, tracker = mappo_training(env, args.episodes, args.device, args.max_memory)
    
    training_time = time.time() - start_time
    
    print(f"\nTraining completed in {training_time:.1f} seconds!")
    
    # Final evaluation
    print("\nFinal evaluation...")
    obs = env.reset()
    eval_reward = 0
    
    for step in range(500):
        if args.mode == 'mappo' and trainer:
            # Use trained policy
            actions = []
            for i, agent in enumerate(trainer.agents):
                action = agent.act(obs[i], deterministic=True)
                actions.append(action)
            actions = np.array(actions)
        else:
            # Use heuristic
            actions = np.random.uniform(-1, 1, (env.num_drones, 5))
        
        obs, reward, done, info = env.step(actions)
        eval_reward += reward
        
        if done:
            break
    
    final_stats = env.payload_manager.get_delivery_statistics()
    
    print(f"Final Results:")
    print(f"  Best delivery rate: {tracker.best_delivery_rate:.2f} (episode {tracker.best_episode})")
    print(f"  Final evaluation delivery rate: {final_stats['delivery_rate']:.2f}")
    print(f"  Final evaluation reward: {eval_reward:.2f}")
    
    # Save results
    results_file = os.path.join(args.save_dir, f"results_{args.mode}_{timestamp}.json")
    tracker.save_results(results_file)
    
    if trainer:
        model_file = os.path.join(args.save_dir, f"models_{args.mode}_{timestamp}")
        trainer.save_agents(model_file)
    
    # Stop web visualization if running
    if web_server:
        print("\nStopping web visualization server...")
        web_server.stop_updates()
    
    print(f"\nResults saved to {args.save_dir}")
    print("Training completed successfully!")

if __name__ == "__main__":
    main()
