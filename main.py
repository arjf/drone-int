"""
Main entry point for the drone swarm simulation.
"""

import argparse
import logging
import os
import time

from src.environments.payload_delivery_env import PayloadDeliveryEnvironment
from src.web.threejs_server import ThreeJSVisualizationServer
from src.environments.curriculum_environment import Curriculum, CurriculumWrapper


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


def main():
    """Main function to run the simulation."""
    parser = argparse.ArgumentParser(description="Drone Swarm Simulation")
    parser.add_argument(
        "--env", type=str, default="payload_delivery", help="Environment to run"
    )
    parser.add_argument("--num_drones", type=int, default=6, help="Number of drones")
    parser.add_argument(
        "--num_payloads", type=int, default=3, help="Number of payloads"
    )
    parser.add_argument(
        "--max_payload_weight",
        type=float,
        default=2.0,
        help="Maximum payload weight a drone can carry",
    )
    parser.add_argument(
        "--max_steps", type=int, default=2000, help="Maximum steps per episode"
    )
    parser.add_argument(
        "--port", type=int, default=5000, help="Port for the web server"
    )
    parser.add_argument("--no_viz", action="store_true", help="Disable visualization")
    parser.add_argument(
        "--curriculum", action="store_true", help="Enable curriculum learning"
    )
    parser.add_argument(
        "--verbose", action="store_true", help="Enable verbose logging to stdout"
    )

    args = parser.parse_args()

    setup_logging(verbose=args.verbose)

    logging.info(f"Starting simulation with args: {args}")

    if args.env == "payload_delivery":
        env = PayloadDeliveryEnvironment(
            num_drones=args.num_drones,
            num_payloads=args.num_payloads,
            max_steps=args.max_steps,
            max_payload_weight=args.max_payload_weight,
        )
    else:
        raise ValueError(f"Unknown environment: {args.env}")

    if args.curriculum:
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
        curriculum = Curriculum(stages)
        env = CurriculumWrapper(env, curriculum)

    if not args.no_viz:
        server = ThreeJSVisualizationServer(env, port=args.port)
        server.run()
    else:
        # Run simulation without visualization
        obs = env.reset()
        for _ in range(args.max_steps):
            actions = env.action_space.sample()
            obs, reward, done, info = env.step(actions)
            if done:
                obs = env.reset()


if __name__ == "__main__":
    main()
