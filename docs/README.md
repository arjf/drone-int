# Drone Swarm Simulation

A comprehensive Python implementation for drone swarm simulation with 3D environment, multi-agent coordination, payload delivery capabilities, and advanced reinforcement learning support using MAPPO.

## Features

### Core Simulation
- **3D Physics Simulation**: Realistic drone movement with physics-based controls
- **Swarm Coordination**: Built-in flocking behaviors (separation, cohesion, alignment)
- **Communication System**: Drone-to-drone communication with configurable range
- **3D Environment**: Boundaries, obstacles, targets, and no-fly zones
- **Modular Design**: Easy to extend and customize

### Payload Delivery System
- **Multi-Drone Coordination**: Automatic coordination for heavy payloads requiring multiple carriers
- **Payload Physics**: Weight affects drone movement, battery consumption, and coordination requirements
- **Fragile Handling**: Support for fragile payloads that break if handled roughly
- **Delivery Tracking**: Comprehensive tracking of pickup, transport, and delivery events
- **Smart Coordination**: Drones automatically form teams for payloads exceeding individual capacity

### Advanced Reinforcement Learning
- **MAPPO Integration**: Multi-Agent Proximal Policy Optimization for coordinated learning
- **GPU Support**: CUDA acceleration with 4GB VRAM optimization and automatic memory management
- **Real-time Training Visualization**: Live 3D visualization during RL training
- **Delivery Analytics**: Comprehensive tracking and visualization of delivery performance
- **Multi-objective Rewards**: Balanced rewards for delivery success, coordination, and efficiency

### Visualization & Analytics
- **Real-time 3D Visualization**: Interactive matplotlib-based 3D visualization
- **Enhanced 3D Visualization**: Professional Panda3D-based visualization with drone models and path tracing
- **Training Progress Plots**: Comprehensive learning curves and performance metrics
- **Delivery Path Visualization**: Track and visualize successful payload delivery routes
- **Performance Analytics**: Detailed statistics on coordination rates, delivery success, and efficiency

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd sim-drone
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. For enhanced 3D visualization (optional):
```bash
pip install panda3d>=1.10.13
```

## Quick Start

### Basic Demos
Run the original demo to see core features:
```bash
python demo.py
```

### Payload Delivery Demos
Experience the new payload delivery capabilities:
```bash
python demo_payload_delivery.py                    # All payload delivery demos
python demo_payload_delivery.py basic             # Basic payload delivery
python demo_payload_delivery.py coordination      # Multi-drone coordination
python demo_payload_delivery.py mappo             # MAPPO training demo
python demo_payload_delivery.py advanced          # Advanced scenarios
```

### Enhanced 3D Visualization
Experience professional 3D visualization with drone models and path tracing:
```bash
python run_demo.py enhanced3d                     # Enhanced 3D visualization demos
python run_demo.py enhanced3d basic               # Basic enhanced visualization
python run_demo.py enhanced3d payload             # Payload delivery with 3D models
```

### MAPPO Training
Train drones with reinforcement learning:

#### Option 1: Full MAPPO Training (Requires PyTorch)
```bash
# Install PyTorch if needed
python install_pytorch.py

# Basic training
python train_mappo_delivery.py --episodes 200

# Training with visualization (saves snapshots)
python train_mappo_delivery.py --episodes 500 --visualize

# Custom configuration
python train_mappo_delivery.py --num_drones 8 --num_payloads 5 --episodes 1000 --max_weight 6.0
```

#### Option 2: Simple Training (No GUI Dependencies)
```bash
# MAPPO training (if PyTorch available)
python train_simple.py --mode mappo --episodes 200

# GPU training with automatic optimization
python train_simple.py --mode mappo --device auto --episodes 200

# Conservative GPU training for 4GB VRAM
python train_simple.py --mode mappo --device cuda --max_memory 3.0 --episodes 200

# Heuristic baseline (no dependencies)
python train_simple.py --mode heuristic --episodes 100

# Custom simple training
python train_simple.py --mode mappo --num_drones 6 --num_payloads 4 --episodes 300
```

#### GPU Support & 4GB VRAM Optimization
```bash
# Test GPU capabilities
python gpu_demo.py

# GPU training with memory monitoring
python train_mappo_delivery.py --device cuda --max_memory 3.5 --episodes 500

# Automatic device selection and optimization
python train_mappo_delivery.py --device auto --episodes 300
```

## Basic Usage

### Creating a Simple Swarm

```python
from swarm_environment import SwarmEnvironment

# Create environment with 5 drones
env = SwarmEnvironment(num_drones=5, env_bounds=(50, 50, 30))

# Reset environment
obs = env.reset()

# Run simulation
for step in range(100):
    # Random actions (3D force vectors for each drone)
    actions = env.action_space.sample()
    
    obs, reward, done, info = env.step(actions)
    
    if done:
        break
```

### Payload Delivery System

```python
from payload_delivery_env import PayloadDeliveryEnvironment

# Create payload delivery environment
env = PayloadDeliveryEnvironment(
    num_drones=6,
    num_payloads=3,
    payload_weight_range=(0.5, 4.0),
    env_bounds=(60, 60, 40)
)

# Reset with random payloads
obs = env.reset()

# Actions now include: [force_x, force_y, force_z, pickup_attempt, drop_attempt]
for step in range(500):
    actions = np.random.uniform(-1, 1, (env.num_drones, 5))
    
    obs, reward, done, info = env.step(actions)
    
    # Check delivery progress
    payload_stats = info['payload_stats']
    print(f"Delivered: {payload_stats['delivered']}/{payload_stats['total_payloads']}")
    
    if done:
        break
```

### MAPPO Training

```python
from mappo import MAPPOTrainer
from payload_delivery_env import PayloadDeliveryEnvironment

# Create environment
env = PayloadDeliveryEnvironment(num_drones=4, num_payloads=2)

# Create MAPPO trainer
trainer = MAPPOTrainer(
    env=env,
    state_dim=env.observation_space.shape[1],
    action_dim=env.action_space.shape[1],
    num_agents=env.num_drones
)

# Train the agents
trainer.train(num_episodes=200)

# Evaluate performance
eval_rewards, delivery_rates = trainer.evaluate(num_episodes=10)
print(f"Average delivery rate: {np.mean(delivery_rates):.2f}")

# Plot training progress
trainer.plot_training_progress()
```

### GPU Training (4GB VRAM Optimized)

The implementation includes comprehensive GPU support with automatic optimization for limited VRAM:

```python
from mappo import GPUManager, MAPPOTrainer

# Automatic device selection with memory optimization
trainer = MAPPOTrainer(
    env=env,
    state_dim=env.observation_space.shape[1],
    action_dim=env.action_space.shape[1], 
    num_agents=env.num_drones,
    device='auto',  # Automatically selects best device
    max_memory_gb=3.5,  # Conservative for 4GB VRAM
    hidden_dim=128  # Memory-efficient model size
)

# Train with automatic batch size optimization
trainer.train(num_episodes=200)

# GPU memory is automatically monitored and optimized
```

#### GPU Features:
- **Automatic VRAM Detection**: Detects available GPU memory and enables optimizations
- **Memory Management**: Automatic cache clearing and memory monitoring
- **Batch Size Optimization**: Dynamic batch size adjustment for available memory
- **Fallback Support**: Automatic CPU fallback if GPU memory insufficient
- **4GB VRAM Optimization**: Specifically optimized for RTX 3050/3060 4GB cards

### Adding Obstacles and Targets

```python
# Add obstacles
env.env_3d.add_obstacle([25, 25, 15], radius=5.0)

# Add targets
env.env_3d.add_target([10, 10, 20], radius=2.0)
env.env_3d.add_target([40, 40, 10], radius=2.0)
```

### Visualization

```python
from visualization import RealTimeVisualizer

# Create visualizer
visualizer = RealTimeVisualizer(env)

# Run with visualization
visualizer.run_simulation(num_steps=500)
```

## Reinforcement Learning

The environment is fully compatible with OpenAI Gym and can be used with any RL framework:

### Action Space
- **Type**: `Box(num_drones, 3)`
- **Range**: `[-10.0, 10.0]` for each axis
- **Description**: 3D force vectors applied to each drone

### Observation Space
- **Type**: `Box(num_drones, 23)`
- **Components per drone**:
  - Position (3D): `[x, y, z]`
  - Velocity (3D): `[vx, vy, vz]`
  - Battery level (1D): `[0.0, 1.0]`
  - Number of neighbors (1D)
  - Relative positions of up to 5 nearest neighbors (15D)

### Reward Function
The reward function combines multiple objectives:
- **Target reaching**: +100 per target reached
- **Formation keeping**: +10 for cohesive swarm formation
- **Collision avoidance**: -50 per collision
- **Energy efficiency**: +5 for remaining battery
- **Step penalty**: -0.1 per step (encourages efficiency)

### Example RL Training

```python
import gym
from swarm_environment import SwarmEnvironment

# Create environment
env = SwarmEnvironment(num_drones=4)

# Example with stable-baselines3 (install separately)
# from stable_baselines3 import PPO
# model = PPO("MlpPolicy", env, verbose=1)
# model.learn(total_timesteps=10000)

# Manual training loop
obs = env.reset()
for episode in range(100):
    total_reward = 0
    obs = env.reset()
    
    for step in range(500):
        # Your RL algorithm here
        actions = env.action_space.sample()  # Random actions
        
        obs, reward, done, info = env.step(actions)
        total_reward += reward
        
        if done:
            break
    
    print(f"Episode {episode}: Reward = {total_reward:.2f}")
```

## Architecture

### Core Components

1. **Drone** (`drone.py`): Individual drone with physics, communication, sensors, and payload carrying
2. **Environment3D** (`environment.py`): 3D world with boundaries, obstacles, and physics
3. **SwarmEnvironment** (`swarm_environment.py`): Main RL environment managing multiple drones
4. **Visualization** (`visualization.py`): 3D plotting and animation

### Payload Delivery Components

5. **Payload** (`payload.py`): Payload objects with weight, fragile properties, and delivery tracking
6. **PayloadManager** (`payload.py`): Manages multiple payloads and delivery statistics
7. **PayloadDeliveryEnvironment** (`payload_delivery_env.py`): Enhanced environment with payload missions
8. **MAPPO** (`mappo.py`): Multi-Agent Proximal Policy Optimization implementation

### Training & Analytics

9. **MAPPOTrainer** (`mappo.py`): Multi-agent training with MAPPO algorithm
10. **DeliveryAnalytics** (`train_mappo_delivery.py`): Comprehensive delivery performance tracking

### Key Features

#### Swarm Behaviors
- **Separation**: Avoid collisions with nearby drones
- **Cohesion**: Stay close to swarm center
- **Alignment**: Match velocity with neighbors
- **Target Seeking**: Navigate toward objectives
- **Payload Coordination**: Multi-drone coordination for heavy payloads

#### Payload Delivery Features
- **Weight-based Physics**: Payload weight affects drone speed and battery consumption
- **Multi-drone Coordination**: Automatic team formation for heavy payloads
- **Fragile Handling**: Special care for fragile payloads to prevent damage
- **Delivery Tracking**: Complete history of pickup, transport, and delivery events
- **Smart Assignment**: Intelligent payload assignment based on drone capabilities

#### Communication
- Range-based communication between drones
- Message passing system
- Neighbor detection and tracking
- Coordination messages for payload handling

#### Advanced RL with MAPPO
- **Multi-Agent Learning**: Coordinated policy learning across all drones
- **Shared Experience**: Agents learn from collective swarm experience
- **Real-time Training**: Live visualization during training process
- **Performance Analytics**: Comprehensive tracking of learning progress

#### Physics
- 3D position and velocity dynamics
- Force-based control system
- Environmental forces (gravity, wind, boundaries)
- Battery simulation with energy consumption
- Payload physics affecting movement and coordination

## Customization

### Creating Custom Drone Behaviors

```python
class CustomDrone(Drone):
    def custom_behavior(self):
        # Add your custom behavior here
        force = self.calculate_custom_force()
        self.apply_force(force)
```

### Custom Reward Functions

```python
class CustomSwarmEnvironment(SwarmEnvironment):
    def calculate_reward(self):
        # Implement your custom reward logic
        reward = 0.0
        # ... your reward calculation
        return reward
```

### Environment Modifications

```python
# Add complex obstacles
env.env_3d.add_obstacle([x, y, z], radius=r)

# Add no-fly zones
env.env_3d.add_no_fly_zone([x, y, z], radius=r)

# Modify physics parameters
env.env_3d.gravity = -5.0  # Reduced gravity
env.env_3d.wind = np.array([2.0, 0.0, 0.0])  # Wind in X direction
```

## Examples

- `demo.py`: Comprehensive examples of core drone swarm features
- `demo_payload_delivery.py`: Payload delivery demonstrations and coordination examples
- `train_mappo_delivery.py`: Full MAPPO training pipeline with analytics
- `train_simple.py`: Simple training without GUI dependencies
- `gpu_demo.py`: GPU capabilities demonstration and performance testing
- `rl_example.py`: Simple reinforcement learning example
- `install_pytorch.py`: PyTorch installation helper

## Troubleshooting

### Common Issues and Solutions

#### 1. "RuntimeError: main thread is not in main loop" (Visualization Error)
**Solution**: Use the simple training script instead:
```bash
python train_simple.py --mode mappo --episodes 200
```
This avoids GUI threading issues while still providing full functionality.

#### 2. "ModuleNotFoundError: No module named 'torch'" (MAPPO Training)
**Solution**: Install PyTorch:
```bash
python install_pytorch.py
# Or manually: pip install torch torchvision torchaudio
```
Alternatively, use heuristic training:
```bash
python train_simple.py --mode heuristic --episodes 100
```

#### 3. Poor Delivery Performance in Early Training
This is expected! The drones need time to learn coordination. Key tips:
- Run for at least 200+ episodes to see meaningful learning
- Heavy payloads (>3kg) require multiple drones and more training
- Check that payload weights are within reasonable bounds (0.5-6kg)

#### 4. "Box bound precision lowered" Warning
This is a harmless warning from OpenAI Gym. It doesn't affect functionality.

#### 5. Visualization Not Updating During Training
- For GUI-free training: Use `train_simple.py`
- For snapshot visualization: Use `--visualize` flag with `train_mappo_delivery.py`
- Training snapshots are saved as PNG files automatically

#### 6. Memory Issues During Long Training
- Reduce batch size: `--batch_size 32`
- Reduce number of drones: `--num_drones 4`
- Use CPU training: `--device cpu`

#### 7. GPU Out of Memory Errors
**Solution**: The system automatically handles this, but you can also:
```bash
# Use conservative memory settings
python train_simple.py --mode mappo --device cuda --max_memory 2.5

# Test GPU capabilities first
python gpu_demo.py

# Force CPU if needed
python train_simple.py --mode mappo --device cpu
```

#### 8. GPU Not Detected
Check CUDA installation:
```bash
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
```
If false, the system will automatically use CPU training.

## Dependencies

- `numpy>=1.21.0`: Numerical computations
- `gym>=0.21.0`: RL environment interface  
- `matplotlib>=3.5.0`: 3D visualization
- `scipy>=1.7.0`: Additional mathematical functions
- `torch>=1.12.0`: PyTorch for MAPPO implementation (optional)
- `torchvision>=0.13.0`: PyTorch vision utilities (optional)
- `psutil>=5.8.0`: System and GPU memory monitoring

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is open source. See LICENSE file for details.

## Future Enhancements

### Completed
- [x] Multi-Agent Reinforcement Learning (MAPPO)
- [x] Payload delivery system with multi-drone coordination
- [x] Real-time visualization during training
- [x] Comprehensive delivery tracking and analytics
- [x] Support for fragile and heavy payloads
- [x] Advanced coordination behaviors

### Planned 🚧
- [ ] Support for different drone types and capabilities
- [ ] Advanced communication protocols and mesh networking
- [ ] More sophisticated physics (aerodynamics, propeller dynamics)
- [ ] Integration with other RL frameworks (SAC, TD3, etc.)
- [ ] Dynamic obstacle avoidance during payload delivery
- [ ] Weather effects and environmental challenges
- [ ] Swarm formation patterns and flight modes
- [ ] Mission planning with temporal constraints
- [ ] Energy optimization and charging stations
- [ ] Multi-swarm coordination scenarios
