#!/usr/bin/env python3
"""
launcher script for training scripts

makes it easy to run training from the reorganized project structure
"""

import sys
import os

# add project root to path so imports work
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

def main():
    """main launcher function"""
    if len(sys.argv) < 2:
        print("usage: python run_training.py <training_type> [args...]")
        print("\navailable training scripts:")
        print("  simple          - simple training (MAPPO or heuristic)")
        print("  mappo           - full MAPPO training with delivery")
        print("  curriculum      - curriculum learning training")
        print("\nexamples:")
        print("  python run_training.py simple --mode mappo --episodes 100")
        print("  python run_training.py curriculum --episodes 200 --device cuda")
        print("  python run_training.py mappo --episodes 500 --num_drones 4")
        return
    
    training_type = sys.argv[1]
    training_args = sys.argv[2:]
    
    try:
        if training_type == "simple":
            from training.train_simple import main as simple_main
            sys.argv = ["train_simple.py"] + training_args
            simple_main()
            
        elif training_type == "mappo":
            from training.train_mappo_delivery import main as mappo_main
            sys.argv = ["train_mappo_delivery.py"] + training_args
            mappo_main()
            
        elif training_type == "curriculum":
            from training.train_curriculum import main as curriculum_main
            sys.argv = ["train_curriculum.py"] + training_args
            curriculum_main()
            
        else:
            print(f"unknown training type: {training_type}")
            print("run 'python run_training.py' for available options")
            
    except ImportError as e:
        print(f"failed to import training script: {e}")
        print("make sure all dependencies are installed")
        if "torch" in str(e):
            print("for MAPPO training, install PyTorch with:")
            print("  python utils/install_pytorch.py")
    except Exception as e:
        print(f"training failed: {e}")

if __name__ == "__main__":
    main()
