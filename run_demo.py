#!/usr/bin/env python3
"""
launcher script for demos and examples

makes it easy to run demos from the reorganized project structure
"""

import sys
import os

# add project root to path so imports work
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

def main():
    """main launcher function"""
    if len(sys.argv) < 2:
        print("usage: python run_demo.py <demo_type> [args...]")
        print("\navailable demos:")
        print("  basic           - basic drone swarm demo")
        print("  payload         - payload delivery demo")
        print("  rewards         - reward system improvements demo")
        print("  gpu             - GPU acceleration demo")
        print("  rl              - reinforcement learning example")

        print("  web             - Three.js web-based visualization")
        print("  realtime        - real-time training with web visualization")
        return

    demo_type = sys.argv[1]
    demo_args = sys.argv[2:]

    try:
        if demo_type == "basic":
            from demos.demo import main as demo_main
            # pass remaining args to demo
            sys.argv = ["demo.py"] + demo_args
            demo_main()

        elif demo_type == "payload":
            from demos.demo_payload_delivery import main as payload_main
            sys.argv = ["demo_payload_delivery.py"] + demo_args
            payload_main()

        elif demo_type == "rewards":
            from demos.demo_reward_improvements import test_reward_improvements
            test_reward_improvements()

        elif demo_type == "gpu":
            from demos.gpu_demo import main as gpu_main
            gpu_main()

        elif demo_type == "rl":
            from demos.rl_example import main as rl_main
            rl_main()

        elif demo_type == "web":
            from src.web.threejs_server import create_threejs_server
            from src.environments.payload_delivery_env import PayloadDeliveryEnvironment

            # Create a demo environment
            env = PayloadDeliveryEnvironment(
                num_drones=4,
                env_bounds=(30, 30, 20),
                num_payloads=2,
                enable_realtime_viz=False
            )

            # Add some demo content
            env.env_3d.add_obstacle([15, 15, 10], radius=3.0)
            env.env_3d.add_target([10, 10, 15], radius=2.0)

            # Start the Three.js server
            server = create_threejs_server(env, port=5000)
            if server:
                print("Starting Three.js web visualization...")
                print("Open browser to: http://localhost:5000")
                server.run(debug=False)
            else:
                print("Failed to create Three.js server")

        elif demo_type == "realtime":
            from demos.demo_realtime_training import main as realtime_main
            sys.argv = ["demo_realtime_training.py"] + demo_args
            realtime_main()

        else:
            print(f"unknown demo type: {demo_type}")
            print("run 'python run_demo.py' for available options")

    except ImportError as e:
        print(f"failed to import demo: {e}")
        print("make sure all dependencies are installed")
    except Exception as e:
        print(f"demo failed: {e}")

if __name__ == "__main__":
    main()
