"""
Main entry point for the drone swarm simulation.
"""

import argparse
import logging
import os
import time
import numpy as np
from typing import Optional

from src.environments.payload_delivery_env import PayloadDeliveryEnvironment
from src.web.threejs_server import ThreeJSVisualizationServer
from src.environments.curriculum_environment import Curriculum, CurriculumWrapper

# Enhanced algorithm imports
try:
    from src.improved_algorithms.ctde_mappo import CTDEMAPPOTrainer
    from src.improved_algorithms.integration_example import (
        EnhancedPayloadDeliveryEnvironment,
    )

    ENHANCED_AVAILABLE = True
except ImportError as e:
    logging.warning(f"Enhanced algorithms not available: {e}")
    ENHANCED_AVAILABLE = False

try:
    import ray
    from ray import tune
    from ray.rllib.algorithms.ppo import PPOConfig

    RAY_AVAILABLE = True
except ImportError:
    RAY_AVAILABLE = False


def setup_logging(logs_dir: str = "logs", verbose: bool = False):
    """Setup logging to a log file, and optionally to STDOUT."""
    os.makedirs(logs_dir, exist_ok=True)
    log_filename = os.path.join(logs_dir, f"sim_drone_{int(time.time())}.log")

    handlers = [logging.FileHandler(log_filename)]
    if verbose:
        handlers.append(logging.StreamHandler())

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=handlers,
    )


def create_environment(args):
    """Create the appropriate environment based on algorithm selection."""

    if args.algo == "ctde-mappo" and ENHANCED_AVAILABLE:
        logging.info(
            "Creating Enhanced PayloadDeliveryEnvironment with CT/DE-MAPPO support"
        )
        try:
            env = EnhancedPayloadDeliveryEnvironment(
                num_drones=args.num_drones,
                env_bounds=(args.env_size, args.env_size, args.env_size * 0.6),
                max_steps=args.max_steps,
                num_payloads=args.num_payloads,
                payload_weight_range=(0.5, args.max_payload_weight),
                max_payload_weight=args.max_payload_weight,
                enable_realtime_viz=not args.no_viz,
                use_enhanced_behaviors=True,
                coordination_enabled=True,
                path_planner=args.path_planner,
            )
        except Exception as e:
            logging.error(f"Failed to create enhanced environment: {e}")
            logging.info("Falling back to standard environment")
            env = PayloadDeliveryEnvironment(
                num_drones=args.num_drones,
                env_bounds=(args.env_size, args.env_size, args.env_size * 0.6),
                num_payloads=args.num_payloads,
                max_steps=args.max_steps,
                max_payload_weight=args.max_payload_weight,
            )
    else:
        if args.algo == "ctde-mappo" and not ENHANCED_AVAILABLE:
            logging.warning(
                "Enhanced algorithms requested but not available, using standard environment"
            )
        logging.info("Creating standard PayloadDeliveryEnvironment")
        env = PayloadDeliveryEnvironment(
            num_drones=args.num_drones,
            env_bounds=(args.env_size, args.env_size, args.env_size * 0.6),
            num_payloads=args.num_payloads,
            max_steps=args.max_steps,
            max_payload_weight=args.max_payload_weight,
        )

    return env


def setup_curriculum(env, curriculum_type: str, args=None):
    """Setup curriculum learning based on type."""

    if curriculum_type == "basic":
        stages = {
            "stage_1": {
                "name": "basic_pickup",
                "env_bounds": (20, 20, 15),
                "max_steps": 500,
                "num_payloads": 1,
                "payload_weight_range": (0.5, 1.5),
                "success_threshold": 0.3,
                "episodes_required": 20,
            },
            "stage_2": {
                "name": "pickup_and_delivery",
                "env_bounds": (30, 30, 20),
                "max_steps": 800,
                "num_payloads": 2,
                "payload_weight_range": (0.5, 2.5),
                "success_threshold": 0.2,
                "episodes_required": 30,
            },
            "stage_3": {
                "name": "full_environment",
                "env_bounds": (60, 60, 40),
                "max_steps": 1500,
                "num_payloads": 3,
                "payload_weight_range": (0.5, 4.0),
                "success_threshold": 0.1,
                "episodes_required": 50,
            },
        }
    elif curriculum_type == "enhanced":
        stages = {
            "stage_1": {
                "name": "coordination_basics",
                "env_bounds": (25, 25, 18),
                "max_steps": 600,
                "num_payloads": 2,
                "payload_weight_range": (0.5, 2.0),
                "success_threshold": 0.4,
                "episodes_required": 25,
                "coordination_complexity": "low",
                "obstacle_density": 0.1,
            },
            "stage_2": {
                "name": "multi_payload_coordination",
                "env_bounds": (40, 40, 25),
                "max_steps": 1000,
                "num_payloads": 4,
                "payload_weight_range": (0.5, 3.5),
                "success_threshold": 0.3,
                "episodes_required": 40,
                "coordination_complexity": "medium",
                "obstacle_density": 0.15,
            },
            "stage_3": {
                "name": "complex_scenarios",
                "env_bounds": (60, 60, 40),
                "max_steps": 1500,
                "num_payloads": 6,
                "payload_weight_range": (0.5, 5.0),
                "success_threshold": 0.25,
                "episodes_required": 60,
                "coordination_complexity": "high",
                "obstacle_density": 0.2,
            },
            "stage_4": {
                "name": "dynamic_environment",
                "env_bounds": (80, 80, 50),
                "max_steps": 2000,
                "num_payloads": 8,
                "payload_weight_range": (0.5, 6.0),
                "success_threshold": 0.2,
                "episodes_required": 80,
                "coordination_complexity": "expert",
                "obstacle_density": 0.25,
                "dynamic_obstacles": True,
            },
        }
    else:
        raise ValueError(f"Unknown curriculum type: {curriculum_type}")

    curriculum = Curriculum(stages)

    # Apply command line overrides if provided
    if args is not None:
        curriculum = apply_curriculum_overrides(curriculum, args)

    return CurriculumWrapper(env, curriculum)


def apply_curriculum_overrides(curriculum, args):
    """Apply command line argument overrides to curriculum stages."""
    # Override settings in all stages with command line arguments
    for stage_name, stage_config in curriculum.stages.items():
        # Override with command line args if they were explicitly provided
        if hasattr(args, "num_drones") and args.num_drones != 6:  # 6 is default
            stage_config["num_drones"] = args.num_drones
        if hasattr(args, "num_payloads") and args.num_payloads != 3:  # 3 is default
            stage_config["num_payloads"] = args.num_payloads
        if (
            hasattr(args, "max_payload_weight") and args.max_payload_weight != 2.0
        ):  # 2.0 is default
            stage_config["max_payload_weight"] = args.max_payload_weight
        if hasattr(args, "env_size") and args.env_size != 60.0:  # 60.0 is default
            # Scale the environment bounds proportionally
            original_bounds = stage_config.get("env_bounds", (60, 60, 40))
            scale_factor = args.env_size / 60.0
            stage_config["env_bounds"] = (
                args.env_size,
                args.env_size,
                original_bounds[2] * scale_factor,
            )
        if hasattr(args, "max_steps") and args.max_steps != 2000:  # 2000 is default
            stage_config["max_steps"] = args.max_steps

        # Update payload weight range to use the max weight
        if "max_payload_weight" in stage_config:
            current_range = stage_config.get("payload_weight_range", (0.5, 4.0))
            stage_config["payload_weight_range"] = (
                current_range[0],
                stage_config["max_payload_weight"],
            )

    return curriculum


def run_enhanced_training(env, args):
    """Run enhanced training with CT/DE-MAPPO."""

    if not RAY_AVAILABLE:
        logging.error("Ray/RLlib not available. Cannot run enhanced training.")
        logging.info("Install Ray with: pip install ray[rllib]")
        return

    if not ENHANCED_AVAILABLE:
        logging.error(
            "Enhanced algorithms not available. Cannot run CT/DE-MAPPO training."
        )
        return

    logging.info("Initializing Ray for enhanced training...")
    try:
        if not ray.is_initialized():
            ray.init(local_mode=args.debug, ignore_reinit_error=True)

        # Create CT/DE-MAPPO trainer
        trainer = CTDEMAPPOTrainer(
            env=env,
            num_workers=args.num_workers,
            train_batch_size=args.train_batch_size,
            lr=args.learning_rate,
            use_curriculum=args.curriculum != "none",
        )

        logging.info(
            f"Starting enhanced training for {args.training_iterations} iterations..."
        )

        # Training loop
        for i in range(args.training_iterations):
            try:
                result = trainer.train()

                if i % args.eval_interval == 0:
                    reward_mean = result.get("episode_reward_mean", 0)
                    logging.info(f"Iteration {i}: reward_mean={reward_mean:.3f}")

                    # Save checkpoint
                    if i % args.checkpoint_interval == 0:
                        checkpoint_path = trainer.save()
                        logging.info(f"Checkpoint saved: {checkpoint_path}")

            except Exception as e:
                logging.error(f"Training iteration {i} failed: {e}")
                break

        # Final save
        try:
            final_checkpoint = trainer.save()
            logging.info(f"Training completed. Final checkpoint: {final_checkpoint}")
        except Exception as e:
            logging.error(f"Failed to save final checkpoint: {e}")

        # Cleanup trainer
        trainer.cleanup()

    except Exception as e:
        logging.error(f"Training setup failed: {e}")
        logging.info(
            "This might be due to missing dependencies or configuration issues"
        )
    finally:
        if ray.is_initialized():
            ray.shutdown()


def run_simulation_mode(env, args):
    """Run basic simulation mode (visualization or headless)."""

    if not args.no_viz:
        logging.info(f"Starting visualization server on port {args.port}")
        server = ThreeJSVisualizationServer(env, port=args.port)
        server.run()
    else:
        logging.info("Running headless simulation...")
        obs = env.reset()
        episode_count = 0
        step_count = 0

        while episode_count < args.max_episodes:
            # Use random actions for basic simulation
            # In enhanced mode, the environment handles behavior internally
            # Enhanced environment manages its own behavior
            if args.algo == "ctde-mappo" and hasattr(env, "use_enhanced_behaviors"):
                # Enhanced environment manages its own behavior
                actions = np.zeros(
                    (args.num_drones, 3)
                )  # Let environment handle actions
            else:
                actions = env.action_space.sample()

            obs, reward, done, info = env.step(actions)
            step_count += 1

            if step_count % 100 == 0:
                logging.info(
                    f"Episode {episode_count}, Step {step_count}, Reward: {reward:.3f}"
                )

            if done:
                logging.info(f"Episode {episode_count} completed in {step_count} steps")
                obs = env.reset()
                episode_count += 1
                step_count = 0


def main():
    """Main function to run the simulation."""
    parser = argparse.ArgumentParser(description="Enhanced Drone Swarm Simulation")

    # Environment arguments
    parser.add_argument(
        "--env", type=str, default="payload_delivery", help="Environment to run"
    )
    parser.add_argument("--num_drones", type=int, default=6, help="Number of drones")
    parser.add_argument(
        "--num_payloads", type=int, default=3, help="Number of payloads"
    )
    parser.add_argument(
        "--max_payload_weight", type=float, default=2.0, help="Maximum payload weight"
    )
    parser.add_argument(
        "--max_steps", type=int, default=2000, help="Maximum steps per episode"
    )
    parser.add_argument(
        "--env_size", type=float, default=60.0, help="Environment size (cubic)"
    )

    # Algorithm selection
    parser.add_argument(
        "--algo",
        type=str,
        default="basic",
        choices=["basic", "ctde-mappo"],
        help="Algorithm to use",
    )
    parser.add_argument(
        "--path_planner",
        type=str,
        default="rrt-star",
        choices=["basic", "rrt-star", "ompl-rrt-star"],
        help="Path planning algorithm",
    )

    # Curriculum learning
    parser.add_argument(
        "--curriculum",
        type=str,
        default="none",
        choices=["none", "basic", "enhanced"],
        help="Curriculum learning type",
    )

    # Training arguments
    parser.add_argument(
        "--mode",
        type=str,
        default="simulation",
        choices=["simulation", "training"],
        help="Run mode: simulation (visualization) or training",
    )
    parser.add_argument(
        "--training_iterations",
        type=int,
        default=1000,
        help="Number of training iterations",
    )
    parser.add_argument(
        "--num_workers",
        type=int,
        default=4,
        help="Number of parallel workers for training",
    )
    parser.add_argument(
        "--train_batch_size", type=int, default=4000, help="Training batch size"
    )
    parser.add_argument(
        "--learning_rate", type=float, default=3e-4, help="Learning rate"
    )
    parser.add_argument(
        "--eval_interval",
        type=int,
        default=10,
        help="Evaluation interval during training",
    )
    parser.add_argument(
        "--checkpoint_interval",
        type=int,
        default=100,
        help="Checkpoint saving interval",
    )

    # Simulation arguments
    parser.add_argument(
        "--port", type=int, default=5000, help="Port for the web server"
    )
    parser.add_argument("--no_viz", action="store_true", help="Disable visualization")
    parser.add_argument(
        "--max_episodes",
        type=int,
        default=10,
        help="Maximum episodes for headless simulation",
    )

    # Debug and logging
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")

    args = parser.parse_args()

    # Setup logging
    setup_logging(verbose=args.verbose)
    logging.info(f"Starting simulation with args: {args}")

    # Validate algorithm and mode availability
    if args.algo == "ctde-mappo" and not ENHANCED_AVAILABLE:
        logging.error("Enhanced algorithms not available. Falling back to basic mode.")
        args.algo = "basic"

    if args.mode == "training":
        if not RAY_AVAILABLE:
            logging.error("Ray/RLlib not available. Cannot run training mode.")
            logging.info("Install Ray with: pip install ray[rllib]")
            return
        if args.algo == "ctde-mappo" and not ENHANCED_AVAILABLE:
            logging.error(
                "CT/DE-MAPPO training requested but enhanced algorithms not available."
            )
            return

    # Create environment
    try:
        env = create_environment(args)
        logging.info(f"Created environment: {type(env).__name__}")

        # Setup curriculum if requested
        if args.curriculum != "none":
            env = setup_curriculum(env, args.curriculum, args)
            logging.info(
                f"Applied {args.curriculum} curriculum with command line overrides"
            )

        # Run in appropriate mode
        if args.mode == "training":
            run_enhanced_training(env, args)
        else:
            run_simulation_mode(env, args)

    except Exception as e:
        logging.error(f"Simulation failed: {e}")
        raise


if __name__ == "__main__":
    main()
