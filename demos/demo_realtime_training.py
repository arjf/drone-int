#!/usr/bin/env python3
"""
real-time training visualization demo

demonstrates Three.js web visualization during actual training sessions
"""

import sys
import os
import time
import subprocess

# add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

def demo_realtime_training_visualization():
    """demonstrate real-time web visualization during training"""
    print("=== Real-time Training Visualization Demo ===")
    print()
    
    # check dependencies
    try:
        from src.web.threejs_server import create_threejs_server
        print("✅ Three.js web server dependencies available")
    except ImportError:
        print("❌ Three.js web server dependencies missing")
        print("Install with: pip install flask>=2.0.0 flask-socketio>=5.0.0")
        print("\nAlternatively, run the installer:")
        print("  python utils/install_visualization.py web")
        return
    
    print("🚀 Starting real-time training with web visualization...")
    print()
    
    # demo scenarios
    scenarios = [
        {
            "name": "Quick MAPPO Demo",
            "description": "Fast MAPPO training with 3 drones, 2 payloads",
            "command": [
                "python", "training/train_simple.py",
                "--mode", "mappo",
                "--episodes", "50",
                "--num_drones", "3", 
                "--num_payloads", "2",
                "--web_viz",
                "--web_port", "5000"
            ],
            "duration": "~2-3 minutes"
        },
        {
            "name": "Heuristic Baseline",
            "description": "Simple heuristic training with visualization",
            "command": [
                "python", "training/train_simple.py", 
                "--mode", "heuristic",
                "--episodes", "20",
                "--num_drones", "4",
                "--num_payloads", "3", 
                "--web_viz",
                "--web_port", "5000"
            ],
            "duration": "~1 minute"
        },
        {
            "name": "Extended MAPPO Training",
            "description": "Longer MAPPO training for performance analysis",
            "command": [
                "python", "training/train_simple.py",
                "--mode", "mappo", 
                "--episodes", "200",
                "--num_drones", "4",
                "--num_payloads", "4",
                "--web_viz",
                "--web_port", "5000"
            ],
            "duration": "~8-10 minutes"
        }
    ]
    
    print("Available training scenarios:")
    for i, scenario in enumerate(scenarios, 1):
        print(f"{i}. {scenario['name']}")
        print(f"   {scenario['description']}")
        print(f"   Duration: {scenario['duration']}")
        print()
    
    # get user choice
    while True:
        try:
            choice = input("Select scenario (1-3) or 'q' to quit: ").strip().lower()
            if choice == 'q':
                return
            
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(scenarios):
                break
            else:
                print("Invalid choice. Please select 1-3 or 'q'.")
        except ValueError:
            print("Invalid input. Please enter a number or 'q'.")
    
    selected_scenario = scenarios[choice_idx]
    
    print(f"\n🎯 Selected: {selected_scenario['name']}")
    print(f"📝 {selected_scenario['description']}")
    print(f"⏱️  Duration: {selected_scenario['duration']}")
    print()
    
    print("🌐 Web visualization will be available at: http://localhost:5000")
    print()
    print("Features you'll see:")
    print("✨ Real-time 3D drone visualization")
    print("🛤️  Flight path tracing") 
    print("📦 Payload pickup and delivery")
    print("📊 Live training statistics")
    print("🎮 Interactive camera controls")
    print("📈 Performance metrics")
    print()
    
    input("Press Enter to start training (open http://localhost:5000 in your browser)...")
    
    print("🚀 Starting training with real-time visualization...")
    print("💡 Tip: Open http://localhost:5000 in your browser now!")
    print()
    
    try:
        # run the training command
        process = subprocess.Popen(
            selected_scenario["command"],
            cwd=project_root,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            bufsize=1
        )
        
        # stream output in real-time
        while True:
            output = process.stdout.readline()
            if output == '' and process.poll() is not None:
                break
            if output:
                print(output.strip())
        
        # wait for completion
        return_code = process.poll()
        
        if return_code == 0:
            print("\n✅ Training completed successfully!")
            print("📊 Check the results directory for detailed analysis")
        else:
            print(f"\n❌ Training failed with return code: {return_code}")
            
    except KeyboardInterrupt:
        print("\n🛑 Training interrupted by user")
        if 'process' in locals():
            process.terminate()
    except Exception as e:
        print(f"\n❌ Error during training: {e}")

def demo_web_visualization_features():
    """demonstrate web visualization features"""
    print("\n=== Web Visualization Features ===")
    
    features = [
        {
            "feature": "Real-time 3D Rendering",
            "description": "60+ FPS 3D visualization of drone movements",
            "benefits": ["Smooth animation", "Professional graphics", "Real-time updates"]
        },
        {
            "feature": "Interactive Controls", 
            "description": "Mouse and touch controls for camera navigation",
            "benefits": ["Rotate view", "Zoom in/out", "Pan around scene"]
        },
        {
            "feature": "Flight Path Tracing",
            "description": "Visual trails showing drone movement history",
            "benefits": ["Pattern analysis", "Performance evaluation", "Beautiful visualization"]
        },
        {
            "feature": "Payload Visualization",
            "description": "Clear markers for pickup and delivery points",
            "benefits": ["Orange cubes: pickup points", "Cyan cubes: delivery points", "Golden spheres: payloads"]
        },
        {
            "feature": "Live Statistics",
            "description": "Real-time performance metrics and training progress",
            "benefits": ["Active drones count", "Delivery rates", "Update frequency"]
        },
        {
            "feature": "Training Integration",
            "description": "Seamless integration with all training methods", 
            "benefits": ["MAPPO training", "Heuristic baseline", "Custom algorithms"]
        }
    ]
    
    for feature in features:
        print(f"🎯 {feature['feature']}")
        print(f"   {feature['description']}")
        for benefit in feature['benefits']:
            print(f"   • {benefit}")
        print()

def main():
    """main demo function"""
    print("Real-time Training Visualization Demo")
    print("=" * 50)
    
    demo_type = sys.argv[1] if len(sys.argv) > 1 else 'training'
    
    if demo_type in ['training', 'all']:
        demo_realtime_training_visualization()
    
    if demo_type in ['features', 'all']:
        demo_web_visualization_features()
    
    print("\nTo run specific demos:")
    print("  python demo_realtime_training.py training  - Interactive training demo")
    print("  python demo_realtime_training.py features  - Feature overview")

if __name__ == "__main__":
    main()
