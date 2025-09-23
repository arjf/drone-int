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
        print("  enhanced3d      - enhanced 3D visualization with Panda3D")
        print("  vtk             - VTK scientific visualization")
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
            
        elif demo_type == "enhanced3d":
            from demos.demo_enhanced_3d import main as enhanced3d_main
            sys.argv = ["demo_enhanced_3d.py"] + demo_args
            enhanced3d_main()
            
        elif demo_type == "vtk":
            from demos.demo_vtk_threejs import demo_vtk_visualization
            demo_vtk_visualization()
            
        elif demo_type == "web":
            from demos.demo_vtk_threejs import demo_threejs_web_visualization
            demo_threejs_web_visualization()
            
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
