# Drone Swarm Simulation

A simple Python implementation for drone swarm simulation with 3D environment, coordination capabilities, and reinforcement learning support.

## Features

- **3D Physics Simulation**: Realistic drone movement with physics-based controls
- **Swarm Coordination**: Built-in flocking behaviors (separation, cohesion, alignment)
- **Communication System**: Drone-to-drone communication with configurable range
- **3D Environment**: Boundaries, obstacles, targets, and no-fly zones
- **RL-Compatible**: OpenAI Gym-compatible environment for reinforcement learning
- **Visualization**: Real-time 3D visualization using matplotlib
- **Modular Design**: Easy to extend and customize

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

## Quick Start

Run the demo to see all features:
```bash
python demo.py
```

Or run specific demos:
```bash
python demo.py basic       # Basic swarm coordination
python demo.py targets     # Target reaching mission
python demo.py rl          # RL interface demo
python demo.py visual      # Interactive 3D visualization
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

1. **Drone** (`drone.py`): Individual drone with physics, communication, and sensors
2. **Environment3D** (`environment.py`): 3D world with boundaries, obstacles, and physics
3. **SwarmEnvironment** (`swarm_environment.py`): Main RL environment managing multiple drones
4. **Visualization** (`visualization.py`): 3D plotting and animation

### Key Features

#### Swarm Behaviors
- **Separation**: Avoid collisions with nearby drones
- **Cohesion**: Stay close to swarm center
- **Alignment**: Match velocity with neighbors
- **Target Seeking**: Navigate toward objectives

#### Communication
- Range-based communication between drones
- Message passing system
- Neighbor detection and tracking

#### Physics
- 3D position and velocity dynamics
- Force-based control system
- Environmental forces (gravity, wind, boundaries)
- Battery simulation with energy consumption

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

See `demo.py` for comprehensive examples of all features.

## Dependencies

- `numpy>=1.21.0`: Numerical computations
- `gym>=0.21.0`: RL environment interface
- `matplotlib>=3.5.0`: 3D visualization
- `scipy>=1.7.0`: Additional mathematical functions

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is open source. See LICENSE file for details.

## Future Enhancements

- [ ] Support for different drone types and capabilities
- [ ] Advanced communication protocols
- [ ] More sophisticated physics (aerodynamics, propeller dynamics)
- [ ] Integration with popular RL frameworks
- [ ] Multi-objective optimization support
- [ ] Real-time plotting improvements
- [ ] Collision detection optimization
- [ ] Formation flight patterns
- [ ] Mission planning algorithms
