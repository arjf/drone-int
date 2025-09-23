#!/usr/bin/env python3
"""
PyTorch installation helper for the drone swarm simulation.

This script helps install PyTorch for MAPPO training functionality.
"""

import subprocess
import sys
import platform

def install_pytorch():
    """Install PyTorch with CPU support."""
    print("🔧 Installing PyTorch for MAPPO training...")
    print("=" * 50)
    
    # Detect system
    system = platform.system().lower()
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
    
    print(f"Detected system: {system}")
    print(f"Python version: {python_version}")
    print()
    
    # PyTorch installation command
    if system == "linux" or system == "darwin":  # Linux or macOS
        install_cmd = [
            sys.executable, "-m", "pip", "install", 
            "torch", "torchvision", "torchaudio", "--index-url", 
            "https://download.pytorch.org/whl/cpu"
        ]
    else:  # Windows or other
        install_cmd = [
            sys.executable, "-m", "pip", "install", 
            "torch", "torchvision", "torchaudio"
        ]
    
    print("Installing PyTorch with CPU support...")
    print(f"Command: {' '.join(install_cmd)}")
    print()
    
    try:
        # Run installation
        result = subprocess.run(install_cmd, check=True, capture_output=True, text=True)
        print("✅ PyTorch installation successful!")
        print()
        
        # Test installation
        print("Testing PyTorch installation...")
        import torch
        print(f"PyTorch version: {torch.__version__}")
        print(f"CPU available: {torch.cuda.is_available() == False}")  # Should be True for CPU
        
        # Test basic functionality
        x = torch.randn(2, 3)
        print(f"Test tensor: {x.shape}")
        print("✅ PyTorch is working correctly!")
        
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Installation failed: {e}")
        print(f"Error output: {e.stderr}")
        return False
    except ImportError:
        print("❌ PyTorch installation completed but import failed")
        print("Please restart your Python environment and try again")
        return False

def check_pytorch():
    """Check if PyTorch is already installed."""
    try:
        import torch
        print(f"✅ PyTorch already installed: {torch.__version__}")
        return True
    except ImportError:
        print("❌ PyTorch not found")
        return False

def main():
    """Main function."""
    print("🚁 PyTorch Installation for Drone Swarm MAPPO Training 🚁")
    print("=" * 65)
    print()
    
    # Check current status
    if check_pytorch():
        print("\nPyTorch is already available. You can now run:")
        print("  python train_mappo_delivery.py --episodes 200")
        print("  python demo_payload_delivery.py mappo")
        return
    
    print("\nPyTorch is required for MAPPO training. Would you like to install it? (y/n): ", end="")
    
    try:
        response = input().lower().strip()
        if response in ['y', 'yes']:
            success = install_pytorch()
            
            if success:
                print("\n🎉 Installation complete! You can now run MAPPO training:")
                print("  python train_mappo_delivery.py --episodes 200")
                print("  python demo_payload_delivery.py mappo")
                print("  python train_simple.py --mode mappo --episodes 100")
            else:
                print("\n⚠️  Installation failed. You can try manual installation:")
                print("  pip install torch torchvision torchaudio")
                print("  Or visit: https://pytorch.org/get-started/locally/")
        else:
            print("\nSkipping PyTorch installation.")
            print("You can still use heuristic training:")
            print("  python train_simple.py --mode heuristic --episodes 100")
            print("  python demo_payload_delivery.py basic")
            
    except KeyboardInterrupt:
        print("\n\nInstallation cancelled.")
    except Exception as e:
        print(f"\nError: {e}")

if __name__ == "__main__":
    main()
