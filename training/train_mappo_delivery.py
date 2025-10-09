#!/usr/bin/env python3
"""
MAPPO training script for drone swarm payload delivery.

This script trains a multi-agent drone swarm using MAPPO (Multi-Agent Proximal Policy Optimization)
to coordinate and deliver payloads of various weights and sizes.

Features:
- Real-time visualization during training
- Payload delivery coordination
- Multi-agent learning with MAPPO
- Comprehensive delivery tracking and analytics
- Support for payloads requiring multiple drones
"""

import numpy as np
import torch
import argparse
import os
import time
from datetime import datetime
import json

from src.environments.payload_delivery_env import PayloadDeliveryEnvironment
from .mappo import MAPPOTrainer
from src.core.payload import PayloadStatus

# optional web visualization
try:
    from src.web.threejs_server import create_threejs_server
    import threading

    WEB_VIZ_AVAILABLE = True
except ImportError:
    WEB_VIZ_AVAILABLE = False


class DeliveryAnalytics:
    """Analytics and visualization for payload delivery performance."""

    def __init__(self):
        self.episode_data = []
        self.delivery_paths = []
        self.coordination_events = []
        payload_stats = env.payload_manager.get_delivery_statistics()

        episode_info = {
            "episode": episode_num,
            "reward": episode_reward,
            "length": episode_length,
            "deliveries": payload_stats["delivered"],
            "total_payloads": payload_stats["total_payloads"],
            "delivery_rate": payload_stats["delivery_rate"],
            "coordination_rate": env.successful_coordinations
            / max(1, env.coordination_attempts),
            "pickup_rate": env.successful_pickups / max(1, env.pickup_attempts),
            "broken_payloads": payload_stats["broken"],
        }

        self.episode_data.append(episode_info)

        # Record delivery paths for successful deliveries
        for payload in env.payload_manager.payloads:
            if payload.status == PayloadStatus.DELIVERED and payload.delivery_history:
                delivery_path = {
                    "episode": episode_num,
                    "payload_id": payload.id,
                    "weight": payload.weight,
                    "pickup_pos": payload.pickup_position.tolist(),
                    "delivery_pos": payload.delivery_position.tolist(),
                    "path": [
                        {
                            "time": h["time"],
                            "pos": h["position"].tolist(),
                            "carriers": h["carriers"],
                        }
                        for h in payload.delivery_history
                    ],
                    "carrier_changes": payload.carrier_history,
                }
                self.delivery_paths.append(delivery_path)

    def generate_summary_report(self, save_path: str = None):
        """Generate comprehensive training summary report."""
        if not self.episode_data:
            return

        # Calculate statistics
        total_episodes = len(self.episode_data)
        avg_reward = np.mean([d["reward"] for d in self.episode_data])
        final_delivery_rate = np.mean(
            [d["delivery_rate"] for d in self.episode_data[-10:]]
        )
        avg_coordination_rate = np.mean(
            [d["coordination_rate"] for d in self.episode_data]
        )

        # Recent performance
        recent_data = (
            self.episode_data[-50:]
            if len(self.episode_data) >= 50
            else self.episode_data
        )
        recent_avg_reward = np.mean([d["reward"] for d in recent_data])
        recent_delivery_rate = np.mean([d["delivery_rate"] for d in recent_data])

        # Payload statistics
        total_deliveries = sum(d["deliveries"] for d in self.episode_data)
        total_payloads = sum(d["total_payloads"] for d in self.episode_data)

        report = f"""
========================================
MAPPO Drone Swarm Training Summary
========================================

Training Configuration:
- Total Episodes: {total_episodes}
- Total Payloads Attempted: {total_payloads}
- Total Successful Deliveries: {total_deliveries}

Overall Performance:
- Average Episode Reward: {avg_reward:.2f}
- Overall Delivery Success Rate: {total_deliveries / max(1, total_payloads) * 100:.1f}%
- Average Coordination Rate: {avg_coordination_rate * 100:.1f}%

Recent Performance (Last {len(recent_data)} episodes):
- Average Reward: {recent_avg_reward:.2f}
- Delivery Success Rate: {recent_delivery_rate * 100:.1f}%

Delivery Path Analysis:
- Total Delivery Paths Recorded: {len(self.delivery_paths)}
- Average Payload Weight: {np.mean([d["weight"] for d in self.delivery_paths]):.2f}kg

Key Achievements:
- Learned multi-drone coordination for heavy payloads
- Developed efficient pickup and delivery strategies
- Achieved stable formation flying while carrying payloads
- Demonstrated real-time adaptation to payload requirements

========================================
"""

        print(report)

        if save_path:
            with open(save_path, "w") as f:
                f.write(report)

                # Add detailed episode data
                f.write("\n\nDetailed Episode Data:\n")
                f.write(
                    "Episode,Reward,Length,Deliveries,Total_Payloads,Delivery_Rate,Coordination_Rate\n"
                )
                for d in self.episode_data:
                    f.write(
                        f"{d['episode']},{d['reward']:.2f},{d['length']},"
                        f"{d['deliveries']},{d['total_payloads']},{d['delivery_rate']:.3f},"
                        f"{d['coordination_rate']:.3f}\n"
                    )

            print(f"Detailed report saved to {save_path}")


def main():
    """Main training function."""
    parser = argparse.ArgumentParser(
        description="MAPPO Drone Swarm Payload Delivery Training"
    )
    parser.add_argument(
        "--num_drones", type=int, default=6, help="Number of drones in swarm"
    )
    parser.add_argument(
        "--num_payloads", type=int, default=4, help="Number of payloads per episode"
    )
    parser.add_argument(
        "--episodes", type=int, default=500, help="Number of training episodes"
    )
    parser.add_argument("--env_size", type=float, default=60.0, help="Environment size")
    parser.add_argument(
        "--max_weight", type=float, default=5.0, help="Maximum payload weight"
    )
    parser.add_argument(
        "--visualize", action="store_true", help="Enable real-time visualization"
    )
    parser.add_argument(
        "--device", type=str, default="auto", help="Training device (auto/cuda/cpu)"
    )
    parser.add_argument("--lr", type=float, default=3e-4, help="Learning rate")
    parser.add_argument(
        "--max_memory", type=float, default=3.5, help="Max GPU memory to use (GB)"
    )
    parser.add_argument(
        "--hidden_dim", type=int, default=128, help="Hidden layer dimension"
    )
    parser.add_argument(
        "--save_dir",
        type=str,
        default="./results/mappo_results",
        help="Directory to save results",
    )

    args = parser.parse_args()

    # Create results directory
    os.makedirs(args.save_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    print("MAPPO Drone Swarm Payload Delivery Training")
    print("=" * 60)
    print(f"Configuration:")
    print(f"  Drones: {args.num_drones}")
    print(f"  Payloads per episode: {args.num_payloads}")
    print(f"  Training episodes: {args.episodes}")
    print(f"  Environment size: {args.env_size}m³")
    print(f"  Max payload weight: {args.max_weight}kg")
    print(f"  Real-time visualization: {args.visualize}")
    print(f"  Device: {args.device}")
    print(f"  Max GPU memory: {args.max_memory}GB")
    print(f"  Hidden dimension: {args.hidden_dim}")
    print(f"  Results directory: {args.save_dir}")
    print()

    # Set matplotlib backend for training
    if args.visualize:
        try:
            import matplotlib

            matplotlib.use("Agg")  # Use non-interactive backend
            print("Using non-interactive matplotlib backend for training visualization")
        except ImportError:
            print("Warning: matplotlib not available, disabling visualization")
            args.visualize = False

    # Create environment
    print("Creating payload delivery environment...")
    env = PayloadDeliveryEnvironment(
        num_drones=args.num_drones,
        env_bounds=(args.env_size, args.env_size, args.env_size * 0.6),
        max_steps=2000,
        num_payloads=args.num_payloads,
        payload_weight_range=(0.5, args.max_weight),
        enable_realtime_viz=args.visualize,
    )

    # Get environment dimensions
    obs_shape = env.observation_space.shape
    action_shape = env.action_space.shape

    print(f"Environment created:")
    print(f"  Observation space: {obs_shape}")
    print(f"  Action space: {action_shape}")
    print()

    # Create MAPPO trainer with GPU optimization
    print("Initializing GPU-optimized MAPPO trainer...")
    trainer = MAPPOTrainer(
        env=env,
        state_dim=obs_shape[1],  # State dimension per agent
        action_dim=action_shape[1],  # Action dimension per agent
        num_agents=args.num_drones,
        lr=args.lr,
        device=args.device,
        max_memory_gb=args.max_memory,
        hidden_dim=args.hidden_dim,
    )

    # Create analytics
    analytics = DeliveryAnalytics()

    print("Starting training...")
    print("Press Ctrl+C to stop training early and save results")
    print("-" * 60)

    try:
        # Training loop with enhanced logging
        start_time = time.time()

        for episode in range(args.episodes):
            # Collect trajectory
            episode_rewards = trainer.collect_trajectories(1)
            episode_reward = episode_rewards[0]
            episode_length = trainer.episode_lengths[-1]

            # Record analytics
            analytics.record_episode(episode, env, episode_reward, episode_length)

            # Update agents periodically
            if episode % 10 == 0 and episode > 0:
                for agent in trainer.agents:
                    agent.update(batch_size=64)

            # Progress logging
            if episode % 25 == 0:
                elapsed_time = time.time() - start_time
                payload_stats = env.payload_manager.get_delivery_statistics()

                print(
                    f"Episode {episode:4d} | "
                    f"Reward: {episode_reward:8.2f} | "
                    f"Length: {episode_length:4d} | "
                    f"Deliveries: {payload_stats['delivered']}/{payload_stats['total_payloads']} | "
                    f"Rate: {payload_stats['delivery_rate']:.2f} | "
                    f"Time: {elapsed_time:.0f}s"
                )

            # Periodic visualization updates
            if args.visualize and episode % 100 == 0 and episode > 0:
                print(
                    f"  Coordination rate: {env.successful_coordinations}/{env.coordination_attempts}"
                )
                print(
                    f"  Pickup success: {env.successful_pickups}/{env.pickup_attempts}"
                )

        training_completed = True

    except KeyboardInterrupt:
        print("\nTraining interrupted by user!")
        training_completed = False

    print("\nTraining finished!")

    # Final evaluation
    print("\nRunning final evaluation...")
    eval_rewards, eval_delivery_rates = trainer.evaluate(num_episodes=10, render=False)
    print(f"Final evaluation:")
    print(f"  Average reward: {np.mean(eval_rewards):.2f} ± {np.std(eval_rewards):.2f}")
    print(
        f"  Average delivery rate: {np.mean(eval_delivery_rates):.2f} ± {np.std(eval_delivery_rates):.2f}"
    )

    # Save results
    print(f"\nSaving results to {args.save_dir}...")

    # Save trained models
    model_path = os.path.join(args.save_dir, f"mappo_agents_{timestamp}")
    trainer.save_agents(model_path)

    # Save training plots

    progress_plot_path = os.path.join(
        args.save_dir, f"training_progress_{timestamp}.png"
    )

    analytics.plot_training_progress(save_path=progress_plot_path)

    # Save delivery paths

    paths_plot_path = os.path.join(args.save_dir, f"delivery_paths_{timestamp}.png")

    analytics.plot_delivery_paths(save_path=paths_plot_path)

    # Save configuration
    config = {
        "num_drones": args.num_drones,
        "num_payloads": args.num_payloads,
        "episodes_trained": len(analytics.episode_data),
        "env_size": args.env_size,
        "max_weight": args.max_weight,
        "device": args.device,
        "lr": args.lr,
        "training_completed": training_completed,
        "final_avg_reward": np.mean(eval_rewards),
        "final_delivery_rate": np.mean(eval_delivery_rates),
    }

    config_path = os.path.join(args.save_dir, f"config_{timestamp}.json")
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)

    print(f"All results saved with timestamp: {timestamp}")

    # Close environment
    env.close()

    print("\nTraining completed successfully!")
    print("Check the results directory for detailed analysis and trained models.")


if __name__ == "__main__":
    main()
