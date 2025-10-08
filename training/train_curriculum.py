#!/usr/bin/env python3
"""
curriculum training script for progressive learning

uses staged training from simple to complex environments
to help agents learn more effectively
"""

import numpy as np
import argparse
import os
import time
from datetime import datetime
import json

# check for PyTorch availability
try:
    import torch
    from .mappo import MAPPOTrainer

    PYTORCH_AVAILABLE = True
except ImportError:
    print("PyTorch not found. Please install with: pip install torch torchvision")
    PYTORCH_AVAILABLE = False

from src.environments.curriculum_environment import (
    CurriculumPayloadEnvironment,
    CurriculumConfig,
)
from src.core.payload import PayloadStatus


def train_with_curriculum(args):
    """train using curriculum learning approach"""

    if not PYTORCH_AVAILABLE:
        print("curriculum training requires PyTorch")
        return

    # create curriculum environment
    env = CurriculumPayloadEnvironment(
        num_drones=args.num_drones,
        enable_realtime_viz=False,  # disable for faster training
    )

    # create MAPPO trainer
    trainer = MAPPOTrainer(
        env=env,
        state_dim=env.observation_space.shape[1],
        action_dim=env.action_space.shape[1],
        num_agents=env.num_drones,
        device=args.device,
        max_memory_gb=args.max_memory,
        hidden_dim=args.hidden_dim,
    )

    # training tracking
    all_rewards = []
    all_deliveries = []
    stage_history = []

    print("curriculum training started")
    print("=" * 50)

    for episode in range(args.episodes):
        # get curriculum status
        curriculum_status = env.get_curriculum_status()

        # track stage changes
        if (
            not stage_history
            or stage_history[-1]["stage"] != curriculum_status["current_stage"]
        ):
            stage_history.append(
                {
                    "episode": episode,
                    "stage": curriculum_status["current_stage"],
                    "stage_name": curriculum_status["stage_name"],
                }
            )
            print(
                f"\nstage change at episode {episode}: {curriculum_status['stage_name']}"
            )
            print(f"environment: {curriculum_status['environment_size']}")
            print(f"max steps: {curriculum_status['max_steps']}")

        # run episode using trainer's collect_trajectories method
        episode_rewards = trainer.collect_trajectories(num_episodes=1)
        episode_reward = episode_rewards[0] if episode_rewards else 0

        # update agents
        if episode % args.update_frequency == 0 and episode > 0:
            for agent in trainer.agents:
                agent.update(batch_size=32, epochs=8)

        # track progress
        all_rewards.append(episode_reward)
        payload_stats = env.payload_manager.get_delivery_statistics()
        all_deliveries.append(payload_stats["delivery_rate"])

        # log progress
        if episode % 10 == 0:
            recent_rewards = np.mean(all_rewards[-10:])
            recent_deliveries = np.mean(all_deliveries[-10:])

            print(
                f"episode {episode:4d} | "
                f"stage: {curriculum_status['current_stage']} | "
                f"reward: {recent_rewards:8.1f} | "
                f"delivery: {recent_deliveries:.2f} | "
                f"stage progress: {curriculum_status['episodes_completed']}/{curriculum_status['episodes_required']}"
            )

            # detailed curriculum status every 50 episodes
            if episode % 50 == 0:
                print(f"  curriculum details:")
                print(
                    f"    success rate: {curriculum_status['success_rate']:.2f} (need {curriculum_status['success_threshold']:.2f})"
                )
                print(f"    ready to advance: {curriculum_status['ready_to_advance']}")

    # save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_dir = args.save_dir
    os.makedirs(results_dir, exist_ok=True)

    # save training data
    results = {
        "curriculum_stages": stage_history,
        "final_curriculum_status": env.get_curriculum_status(),
        "rewards": all_rewards,
        "delivery_rates": all_deliveries,
        "training_config": vars(args),
    }

    with open(
        os.path.join(results_dir, f"curriculum_results_{timestamp}.json"), "w"
    ) as f:
        json.dump(results, f, indent=2)

    # save trained model
    model_file = os.path.join(results_dir, f"curriculum_model_{timestamp}")
    trainer.save_agents(model_file)

    print(f"\ncurriculum training completed!")
    print(f"final stage: {env.get_curriculum_status()['stage_name']}")
    print(f"results saved to {results_dir}")

    return trainer, results


def main():
    parser = argparse.ArgumentParser(description="curriculum training for drone swarm")
    parser.add_argument(
        "--episodes", type=int, default=200, help="total training episodes"
    )
    parser.add_argument("--num_drones", type=int, default=3, help="number of drones")
    parser.add_argument(
        "--device",
        type=str,
        default="auto",
        choices=["auto", "cuda", "cpu"],
        help="computing device",
    )
    parser.add_argument(
        "--max_memory", type=float, default=3.5, help="max GPU memory (GB)"
    )
    parser.add_argument(
        "--hidden_dim", type=int, default=128, help="neural network hidden dimension"
    )
    parser.add_argument(
        "--update_frequency", type=int, default=5, help="agent update frequency"
    )
    parser.add_argument(
        "--save_dir",
        type=str,
        default="./results/curriculum_results",
        help="directory to save results",
    )

    args = parser.parse_args()

    if not PYTORCH_AVAILABLE:
        print("curriculum training requires PyTorch")
        print("install with: pip install torch torchvision")
        return

    print("curriculum-based drone swarm training")
    print("=" * 50)
    print(f"episodes: {args.episodes}")
    print(f"drones: {args.num_drones}")
    print(f"device: {args.device}")
    print(f"save directory: {args.save_dir}")
    print()

    train_with_curriculum(args)


if __name__ == "__main__":
    main()
