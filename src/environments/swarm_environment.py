import numpy as np
import gymnasium as gym
from gymnasium import spaces
from typing import List, Dict, Tuple, Optional, Any
from ..core.drone import Drone
from ..core.environment import Environment3D


class SwarmEnvironment(gym.Env):
    """
    A Gym-compatible environment for drone swarm simulation and RL training.
    """

    def __init__(
        self,
        num_drones: int = 5,
        env_bounds: Tuple[float, float, float] = (50.0, 50.0, 30.0),
        max_steps: int = 1000,
        num_targets: int = 3,
    ):
        super(SwarmEnvironment, self).__init__()

        self.num_drones = num_drones
        self.max_steps = max_steps
        self.num_targets = num_targets
        self.current_step = 0
        self.env_bounds = env_bounds

        self.env_3d = Environment3D(bounds=env_bounds)
        self.drones = []

        self.setup_action_observation_spaces()

        self.metrics = {}

    def initialize_drones(self) -> List[Drone]:
        """Initialize drones at random valid positions."""
        drones = []
        for _ in range(self.num_drones):
            position = self.env_3d.sample_random_position(min_height=2.0)
            drone = Drone(
                position=position,
                max_speed=np.random.uniform(4.0, 6.0),
                max_acceleration=np.random.uniform(1.5, 2.5),
                communication_range=np.random.uniform(8.0, 12.0),
            )
            drones.append(drone)
        return drones

    def setup_action_observation_spaces(self):
        """Setup Gym action and observation spaces."""
        action_low = np.full((self.num_drones, 3), -10.0)
        action_high = np.full((self.num_drones, 3), 10.0)
        self.action_space = spaces.Box(
            low=action_low, high=action_high, dtype=np.float32
        )

        drone_state_size = 23
        obs_low = np.full((self.num_drones, drone_state_size), -np.inf)
        obs_high = np.full((self.num_drones, drone_state_size), np.inf)
        self.observation_space = spaces.Box(
            low=obs_low, high=obs_high, dtype=np.float32
        )

    def reset(self, seed: Optional[int] = None) -> np.ndarray:
        """Reset the environment for a new episode."""
        super().reset(seed=seed)
        self.current_step = 0
        self.metrics = {}

        self.env_3d.reset_targets()
        self.add_random_targets()

        self.drones = self.initialize_drones()
        self.update_drone_neighbors()

        return self.get_observation()

    def add_random_targets(self):
        """Add random targets to the environment."""
        for _ in range(self.num_targets):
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

            separation_force = drone.get_separation_force() * 2.0
            cohesion_force = drone.get_cohesion_force() * 1.0
            alignment_force = drone.get_alignment_force() * 1.5
            target_force = self._get_target_seeking_force(drone)

            total_force = (
                separation_force + cohesion_force + alignment_force + target_force
            )
            drone.apply_force(total_force)

    def _get_target_seeking_force(self, drone: Drone) -> np.ndarray:
        """Calculate the force to seek the nearest target."""
        target_pos, target_distance = self.env_3d.get_nearest_target(drone.position)
        if target_distance > 0:
            direction = (target_pos - drone.position) / target_distance
            return direction * min(target_distance / 10.0, 2.0)
        return np.zeros(3)

    def step(self, actions: np.ndarray) -> Tuple[np.ndarray, float, bool, Dict]:
        """Execute one step in the environment."""
        self.current_step += 1

        for i, drone in enumerate(self.drones):
            if drone.active and i < len(actions):
                drone.apply_force(actions[i])

        self.apply_swarm_behaviors()
        self.update_drone_neighbors()
        self.env_3d.update_environment(self.drones)

        reward = self.calculate_reward()
        done = self.is_episode_done()
        self.update_metrics()

        info = {
            "metrics": self.metrics.copy(),
            "active_drones": sum(1 for drone in self.drones if drone.active),
            "step": self.current_step,
        }

        return self.get_observation(), reward, done, info

    def get_observation(self) -> np.ndarray:
        """Get current observation state."""
        return np.array([drone.get_state() for drone in self.drones], dtype=np.float32)

    def calculate_reward(self) -> float:
        """Calculate reward for the current state."""
        reward = 0.0
        reward += self._get_target_reaching_reward()
        reward += self._get_formation_keeping_reward()
        reward -= self._get_collision_penalty()
        reward += self._get_energy_efficiency_reward()
        reward -= 0.02  # Step penalty
        return reward

    def _get_target_reaching_reward(self) -> float:
        """Get reward for reaching targets."""
        reward = 0.0
        for drone in self.drones:
            reward += len(self.env_3d.check_target_reached(drone)) * 100.0
        return reward

    def _get_formation_keeping_reward(self) -> float:
        """Get reward for maintaining formation."""
        if len(self.drones) > 1:
            positions = np.array(
                [drone.position for drone in self.drones if drone.active]
            )
            if len(positions) > 1:
                center = np.mean(positions, axis=0)
                distances = np.linalg.norm(positions - center, axis=1)
                return (1.0 / (1.0 + np.std(distances))) * 10.0
        return 0.0

    def _get_collision_penalty(self) -> float:
        """Get penalty for collisions."""
        penalty = 0.0
        for i, drone1 in enumerate(self.drones):
            for drone2 in self.drones[i + 1 :]:
                distance = drone1.get_distance_to(drone2)
                if distance < 1.0:
                    penalty += (1.0 - distance) * 50.0
        return penalty

    def _get_energy_efficiency_reward(self) -> float:
        """Get reward for energy efficiency."""
        total_battery = sum(drone.battery for drone in self.drones)
        return (total_battery / (self.num_drones * 100.0)) * 5.0

    def is_episode_done(self) -> bool:
        """Check if the episode should end."""
        return (
            self.current_step >= self.max_steps
            or not any(drone.active for drone in self.drones)
            or (self.env_3d.targets and all(t["reached"] for t in self.env_3d.targets))
        )

    def update_metrics(self):
        """Update performance metrics."""
        self.metrics["collisions"] = self._get_collision_penalty()
        self.metrics["targets_reached"] = sum(
            1 for t in self.env_3d.targets if t["reached"]
        )
        self.metrics["average_distance_to_target"] = self._get_avg_dist_to_target()
        self.metrics["formation_coherence"] = self._get_formation_keeping_reward()

    def _get_avg_dist_to_target(self) -> float:
        """Get average distance to the nearest target."""
        if not self.env_3d.targets:
            return 0.0

        active_drones = [drone for drone in self.drones if drone.active]
        if not active_drones:
            return 0.0

        total_distance = 0.0
        for drone in active_drones:
            _, distance = self.env_3d.get_nearest_target(drone.position)
            total_distance += distance
        return total_distance / len(active_drones)

    def close(self):
        """Clean up resources."""
        pass

    def __repr__(self):
        return f"SwarmEnvironment({self.num_drones} drones, step {self.current_step}/{self.max_steps})"
