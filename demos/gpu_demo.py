#!/usr/bin/env python3
"""
GPU Training Demonstration for Drone Swarm MAPPO.

This script demonstrates the GPU training capabilities with 4GB VRAM optimization.
"""

import time
import torch
from training.mappo import GPUManager, MAPPOTrainer
from src.environments.payload_delivery_env import PayloadDeliveryEnvironment

def demo_gpu_detection():
    """Demonstrate GPU detection and memory optimization."""
    print("GPU Detection and Optimization Demo")
    print("=" * 50)
    
    # Test different device modes
    modes = ['auto', 'cuda', 'cpu']
    
    for mode in modes:
        print(f"\n--- Testing device mode: {mode} ---")
        try:
            gpu_manager = GPUManager(mode, max_memory_gb=3.0)
            memory_info = gpu_manager.get_memory_info()
            
            print(f"Selected device: {gpu_manager.device}")
            print(f"Memory efficient: {gpu_manager.memory_efficient}")
            
            if 'gpu_total' in memory_info:
                print(f"GPU Memory: {memory_info['gpu_allocated']:.2f}GB / {memory_info['gpu_total']:.2f}GB")
                print(f"GPU Free: {memory_info['gpu_free']:.2f}GB")
            
            print(f"System RAM: {memory_info['ram_used']:.1f}GB / {memory_info['ram_total']:.1f}GB")
            
            # Test batch size optimization
            optimal_batch = gpu_manager.optimize_for_training(64)
            print(f"Optimal batch size (from 64): {optimal_batch}")
            
        except Exception as e:
            print(f"Error with {mode}: {e}")

def demo_memory_efficient_training():
    """Demonstrate memory-efficient training with GPU monitoring."""
    print("\n🧠 Memory-Efficient Training Demo 🧠")
    print("=" * 50)
    
    # Create a small environment for testing
    env = PayloadDeliveryEnvironment(
        num_drones=4,
        env_bounds=(40, 40, 25),
        num_payloads=3,
        max_steps=500,
        enable_realtime_viz=False
    )
    
    # Test with different memory constraints
    memory_limits = [3.0, 2.5, 2.0]  # GB
    
    for memory_limit in memory_limits:
        print(f"\n--- Testing with {memory_limit}GB memory limit ---")
        
        # Create trainer with memory constraints
        trainer = MAPPOTrainer(
            env=env,
            state_dim=env.observation_space.shape[1],
            action_dim=env.action_space.shape[1],
            num_agents=env.num_drones,
            device='auto',
            max_memory_gb=memory_limit,
            hidden_dim=64  # Small model for testing
        )
        
        print(f"Trainer created successfully on: {trainer.device}")
        
        # Run a few training steps with memory monitoring
        start_time = time.time()
        
        try:
            # Short training run
            for episode in range(3):
                episode_rewards = trainer.collect_trajectories(1)
                
                if episode % 1 == 0:  # Update every episode for testing
                    # Get initial memory
                    memory_before = trainer.gpu_manager.get_memory_info()
                    
                    # Update agents
                    for agent in trainer.agents:
                        agent.update(batch_size=16, epochs=3)  # Small parameters
                    
                    # Get memory after update
                    memory_after = trainer.gpu_manager.get_memory_info()
                    
                    if 'gpu_allocated' in memory_before:
                        print(f"  Episode {episode}: GPU {memory_before['gpu_allocated']:.2f}GB -> {memory_after['gpu_allocated']:.2f}GB")
                    else:
                        print(f"  Episode {episode}: CPU training")
            
            training_time = time.time() - start_time
            print(f"  Training time: {training_time:.1f}s")
            
        except RuntimeError as e:
            if "out of memory" in str(e):
                print(f"  out of memory with {memory_limit}GB limit")
            else:
                print(f"  error: {e}")
        except Exception as e:
            print(f"  unexpected error: {e}")

def demo_batch_size_optimization():
    """Demonstrate automatic batch size optimization."""
    print("\nBatch Size Optimization Demo")
    print("=" * 50)
    
    gpu_manager = GPUManager('auto', max_memory_gb=3.5)
    
    test_batches = [128, 64, 32, 16, 8]
    
    print(f"Device: {gpu_manager.device}")
    print(f"Memory efficient mode: {gpu_manager.memory_efficient}")
    
    for batch_size in test_batches:
        optimal = gpu_manager.optimize_for_training(batch_size)
        memory_info = gpu_manager.get_memory_info()
        
        if 'gpu_free' in memory_info:
            print(f"Batch {batch_size:3d} -> {optimal:3d} (GPU free: {memory_info['gpu_free']:.2f}GB)")
        else:
            print(f"Batch {batch_size:3d} -> {optimal:3d} (CPU mode)")

def demo_performance_comparison():
    """Compare CPU vs GPU training performance."""
    print("\n⚡ Performance Comparison Demo ⚡")
    print("=" * 50)
    
    # Create small environment for quick testing
    env = PayloadDeliveryEnvironment(
        num_drones=3,
        env_bounds=(30, 30, 20),
        num_payloads=2,
        max_steps=200,
        enable_realtime_viz=False
    )
    
    devices = ['cpu', 'cuda'] if torch.cuda.is_available() else ['cpu']
    results = {}
    
    for device in devices:
        print(f"\n--- Testing {device.upper()} performance ---")
        
        try:
            start_time = time.time()
            
            # Create trainer
            trainer = MAPPOTrainer(
                env=env,
                state_dim=env.observation_space.shape[1],
                action_dim=env.action_space.shape[1],
                num_agents=env.num_drones,
                device=device,
                hidden_dim=64
            )
            
            setup_time = time.time() - start_time
            
            # Run training
            train_start = time.time()
            trainer.train(num_episodes=5, update_frequency=2, batch_size=16, verbose=False)
            train_time = time.time() - train_start
            
            results[device] = {
                'setup_time': setup_time,
                'train_time': train_time,
                'total_time': setup_time + train_time
            }
            
            print(f"  Setup time: {setup_time:.2f}s")
            print(f"  Training time: {train_time:.2f}s")
            print(f"  Total time: {setup_time + train_time:.2f}s")
            
        except Exception as e:
            print(f"  error with {device}: {e}")
    
    # Compare results
    if len(results) > 1:
        cpu_time = results.get('cpu', {}).get('total_time', 0)
        gpu_time = results.get('cuda', {}).get('total_time', 0)
        
        if cpu_time > 0 and gpu_time > 0:
            speedup = cpu_time / gpu_time
            print(f"\nGPU Speedup: {speedup:.2f}x faster than CPU")
        else:
            print("\nwarning: cannot compare - incomplete results")

def main():
    """Run all GPU demonstrations."""
    print("GPU-Enabled Drone Swarm Training Demonstration")
    print("=" * 70)
    
    # Check if CUDA is available
    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1e9
        print(f"GPU detected: {gpu_name}")
        print(f"GPU memory: {gpu_memory:.1f}GB")
        
        if gpu_memory <= 4.5:
            print("limited VRAM detected - memory optimizations will be enabled")
        
        print()
    else:
        print("warning: no CUDA GPU detected - CPU training only")
        print()
    
    try:
        # Run demonstrations
        demo_gpu_detection()
        demo_batch_size_optimization()
        demo_memory_efficient_training()
        demo_performance_comparison()
        
        print("\nAll GPU demonstrations completed successfully!")
        
        # Provide usage examples
        print("\nUsage Examples:")
        print("  # GPU training with automatic optimization")
        print("  python train_simple.py --mode mappo --device auto --episodes 100")
        print()
        print("  # Conservative GPU training for 4GB VRAM")
        print("  python train_simple.py --mode mappo --device cuda --max_memory 3.0 --episodes 200")
        print()
        print("  # Full GPU training pipeline")
        print("  python train_mappo_delivery.py --device cuda --max_memory 3.5 --episodes 300")
        
    except Exception as e:
        print(f"\ndemo failed: {e}")
        print("This might be due to missing dependencies or GPU issues.")

if __name__ == "__main__":
    main()
