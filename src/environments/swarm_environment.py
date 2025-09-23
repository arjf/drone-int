import numpy as np
import gym
from gym import spaces
from typing import List, Dict, Tuple, Optional, Any
from ..core.drone import Drone
from ..core.environment import Environment3D

class SwarmEnvironment(gym.Env):
    """
    A Gym-compatible environment for drone swarm simulation and RL training.
    """
    
    def __init__(self, num_drones: int = 5, env_bounds: Tuple[float, float, float] = (50.0, 50.0, 30.0),
                 max_steps: int = 1000, render_mode: Optional[str] = None):
        """
        Initialize the swarm environment.
        
        Args:
            num_drones: Number of drones in the swarm
            env_bounds: 3D environment boundaries (width, depth, height)
            max_steps: Maximum simulation steps per episode
            render_mode: Rendering mode ('human', 'rgb_array', or None)
        """
        super(SwarmEnvironment, self).__init__()
        
        self.num_drones = num_drones
        self.max_steps = max_steps
        self.render_mode = render_mode
        self.current_step = 0
        
        # Create environment and drones
        self.env_3d = Environment3D(bounds=env_bounds)
        self.drones = []
        self.initialize_drones()
        
        # RL configuration
        self.setup_action_observation_spaces()
        
        # Swarm objectives
        self.swarm_objectives = {
            'formation_keeping': True,
            'target_reaching': True,
            'collision_avoidance': True,
            'energy_efficiency': True
        }
        
        # Performance metrics
        self.metrics = {
            'collisions': 0,
            'targets_reached': 0,
            'total_energy_used': 0.0,
            'formation_coherence': 0.0,
            'average_distance_to_target': 0.0
        }
    
    def initialize_drones(self):
        """Initialize drones at random valid positions."""
        self.drones = []
        
        for i in range(self.num_drones):
            # Random starting position
            position = self.env_3d.sample_random_position(min_height=2.0)
            
            # Create drone with slightly randomized parameters
            drone = Drone(
                position=position,
                max_speed=np.random.uniform(4.0, 6.0),
                max_acceleration=np.random.uniform(1.5, 2.5),
                communication_range=np.random.uniform(8.0, 12.0)
            )
            
            self.drones.append(drone)
    
    def setup_action_observation_spaces(self):
        """Setup Gym action and observation spaces."""
        # Action space: 3D force vector for each drone
        # Each drone can apply force in x, y, z directions
        action_low = np.full((self.num_drones, 3), -10.0)
        action_high = np.full((self.num_drones, 3), 10.0)
        self.action_space = spaces.Box(low=action_low, high=action_high, dtype=np.float32)
        
        # Observation space: state of each drone
        # Each drone state: [pos(3), vel(3), battery(1), neighbors(1), neighbor_positions(15)]
        drone_state_size = 23  # As defined in drone.get_state()
        obs_low = np.full((self.num_drones, drone_state_size), -np.inf)
        obs_high = np.full((self.num_drones, drone_state_size), np.inf)
        
        # Set bounds for specific state components
        for i in range(self.num_drones):
            # Position bounds
            obs_low[i, 0:3] = 0.0
            obs_high[i, 0:3] = self.env_3d.bounds
            
            # Battery bounds
            obs_low[i, 7] = 0.0
            obs_high[i, 7] = 1.0
        
        self.observation_space = spaces.Box(low=obs_low, high=obs_high, dtype=np.float32)
    
    def reset(self, seed: Optional[int] = None) -> np.ndarray:
        """Reset the environment for a new episode."""
        super().reset(seed=seed)
        
        self.current_step = 0
        self.metrics = {
            'collisions': 0,
            'targets_reached': 0,
            'total_energy_used': 0.0,
            'formation_coherence': 0.0,
            'average_distance_to_target': 0.0
        }
        
        # Reset environment
        self.env_3d.reset_targets()
        
        # Add some random targets
        self.add_random_targets(num_targets=3)
        
        # Reset drones
        self.initialize_drones()
        self.update_drone_neighbors()
        
        return self.get_observation()
    
    def add_random_targets(self, num_targets: int = 3):
        """Add random targets to the environment."""
        self.env_3d.targets = []  # Clear existing targets
        
        for _ in range(num_targets):
            target_pos = self.env_3d.sample_random_position(min_height=5.0)
            self.env_3d.add_target(target_pos, radius=2.0)
    
    def update_drone_neighbors(self):
        """Update neighbor lists for all drones."""
        for drone in self.drones:
            drone.update_neighbors(self.drones)
    
    def apply_swarm_behaviors(self):
        """Apply basic swarm behaviors (flocking) to all drones."""
        for drone in self.drones:
            if not drone.active:
                continue
            
            # Calculate swarm forces
            separation_force = drone.get_separation_force() * 2.0
            cohesion_force = drone.get_cohesion_force() * 1.0
            alignment_force = drone.get_alignment_force() * 1.5
            
            # Target seeking force
            target_pos, target_distance = self.env_3d.get_nearest_target(drone.position)
            target_force = np.zeros(3)
            if target_distance > 0:
                direction = (target_pos - drone.position) / target_distance
                target_force = direction * min(target_distance / 10.0, 2.0)
            
            # Combine forces
            total_force = separation_force + cohesion_force + alignment_force + target_force
            
            # Apply force
            drone.apply_force(total_force)
    
    def step(self, actions: np.ndarray) -> Tuple[np.ndarray, float, bool, Dict]:
        """Execute one step in the environment."""
        self.current_step += 1
        
        # Apply actions (external forces) to drones
        for i, drone in enumerate(self.drones):
            if drone.active and i < len(actions):
                external_force = actions[i]
                drone.apply_force(external_force)
        
        # Apply automatic swarm behaviors
        self.apply_swarm_behaviors()
        
        # Update drone neighbors for communication
        self.update_drone_neighbors()
        
        # Update environment (physics, boundaries, etc.)
        self.env_3d.update_environment(self.drones)
        
        # Calculate reward
        reward = self.calculate_reward()
        
        # Check if episode is done
        done = self.is_episode_done()
        
        # Update metrics
        self.update_metrics()
        
        # Get new observation
        observation = self.get_observation()
        
        info = {
            'metrics': self.metrics.copy(),
            'active_drones': sum(1 for drone in self.drones if drone.active),
            'step': self.current_step
        }
        
        return observation, reward, done, info
    
    def get_observation(self) -> np.ndarray:
        """Get current observation state."""
        observations = []
        
        for drone in self.drones:
            obs = drone.get_state()
            observations.append(obs)
        
        return np.array(observations, dtype=np.float32)
    
    def calculate_reward(self) -> float:
        """Calculate reward for the current state."""
        reward = 0.0
        
        # Target reaching rewards
        for drone in self.drones:
            targets_reached = self.env_3d.check_target_reached(drone)
            reward += len(targets_reached) * 100.0
        
        # Formation keeping reward
        if len(self.drones) > 1:
            positions = np.array([drone.position for drone in self.drones if drone.active])
            if len(positions) > 1:
                center = np.mean(positions, axis=0)
                distances = np.linalg.norm(positions - center, axis=1)
                formation_coherence = 1.0 / (1.0 + np.std(distances))
                reward += formation_coherence * 10.0
        
        # Collision avoidance reward/penalty
        collision_penalty = 0.0
        for i, drone1 in enumerate(self.drones):
            for j, drone2 in enumerate(self.drones[i+1:], i+1):
                distance = drone1.get_distance_to(drone2)
                if distance < 1.0:  # Too close
                    collision_penalty += (1.0 - distance) * 50.0
        
        reward -= collision_penalty
        
        # Energy efficiency reward
        total_battery = sum(drone.battery for drone in self.drones)
        reward += (total_battery / (self.num_drones * 100.0)) * 5.0
        
        # Very small step penalty to encourage efficiency
        reward -= 0.02
        
        return reward
    
    def is_episode_done(self) -> bool:
        """Check if the episode should end."""
        # Episode ends if maximum steps reached
        if self.current_step >= self.max_steps:
            return True
        
        # Episode ends if all drones are inactive
        if not any(drone.active for drone in self.drones):
            return True
        
        # Episode ends if all targets are reached
        if self.env_3d.targets and all(target['reached'] for target in self.env_3d.targets):
            return True
        
        return False
    
    def update_metrics(self):
        """Update performance metrics."""
        # Count collisions
        collision_count = 0
        for i, drone1 in enumerate(self.drones):
            for drone2 in self.drones[i+1:]:
                if drone1.get_distance_to(drone2) < 1.0:
                    collision_count += 1
        
        self.metrics['collisions'] = collision_count
        
        # Count reached targets
        self.metrics['targets_reached'] = sum(1 for target in self.env_3d.targets if target['reached'])
        
        # Calculate average distance to nearest target
        if self.env_3d.targets:
            total_distance = 0.0
            active_drones = [drone for drone in self.drones if drone.active]
            
            for drone in active_drones:
                _, distance = self.env_3d.get_nearest_target(drone.position)
                total_distance += distance
            
            if active_drones:
                self.metrics['average_distance_to_target'] = total_distance / len(active_drones)
        
        # Calculate formation coherence
        active_positions = np.array([drone.position for drone in self.drones if drone.active])
        if len(active_positions) > 1:
            center = np.mean(active_positions, axis=0)
            distances = np.linalg.norm(active_positions - center, axis=1)
            self.metrics['formation_coherence'] = 1.0 / (1.0 + np.std(distances))
    
    def get_swarm_center(self) -> np.ndarray:
        """Get the center of mass of the active swarm."""
        active_drones = [drone for drone in self.drones if drone.active]
        if not active_drones:
            return np.zeros(3)
        
        total_position = np.sum([drone.position for drone in active_drones], axis=0)
        return total_position / len(active_drones)
    
    def get_swarm_spread(self) -> float:
        """Get the spread (standard deviation) of drone positions."""
        active_positions = np.array([drone.position for drone in self.drones if drone.active])
        if len(active_positions) < 2:
            return 0.0
        
        center = np.mean(active_positions, axis=0)
        distances = np.linalg.norm(active_positions - center, axis=1)
        return np.std(distances)
    
    def render(self, mode: str = 'human'):
        """Render the environment (basic implementation)."""
        if mode == 'human':
            print(f"Step: {self.current_step}")
            print(f"Active drones: {sum(1 for drone in self.drones if drone.active)}")
            print(f"Targets reached: {self.metrics['targets_reached']}/{len(self.env_3d.targets)}")
            print(f"Formation coherence: {self.metrics['formation_coherence']:.3f}")
            print(f"Average distance to target: {self.metrics['average_distance_to_target']:.3f}")
            print("-" * 50)
        
        elif mode == 'rgb_array':
            # This would return an RGB array for visualization
            # For now, return a placeholder
            return np.zeros((400, 400, 3), dtype=np.uint8)
    
    def close(self):
        """Clean up resources."""
        pass
    
    def __repr__(self):
        return f"SwarmEnvironment({self.num_drones} drones, step {self.current_step}/{self.max_steps})"
