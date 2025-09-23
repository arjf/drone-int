import numpy as np
from typing import List, Tuple, Optional, Dict
from .drone import Drone

class Environment3D:
    """
    A 3D environment for drone simulation with boundaries, obstacles, and targets.
    """
    
    def __init__(self, bounds: Tuple[float, float, float] = (50.0, 50.0, 30.0),
                 gravity: float = -9.81, wind: np.ndarray = None):
        """
        Initialize the 3D environment.
        
        Args:
            bounds: Environment bounds (width, depth, height)
            gravity: Gravity acceleration (negative for downward)
            wind: Wind vector [x, y, z] (None for no wind)
        """
        self.bounds = np.array(bounds)
        self.gravity = gravity
        self.wind = wind if wind is not None else np.zeros(3)
        
        # Environment features
        self.obstacles = []  # List of obstacles (spheres, boxes, etc.)
        self.targets = []    # List of target positions
        self.no_fly_zones = []  # List of restricted areas
        
        # Physics parameters
        self.air_density = 1.225  # kg/m³ at sea level
        self.dt = 0.1  # Time step
        
    def add_obstacle(self, position: np.ndarray, radius: float, obstacle_type: str = "sphere"):
        """Add an obstacle to the environment."""
        obstacle = {
            'position': np.array(position),
            'radius': radius,
            'type': obstacle_type
        }
        self.obstacles.append(obstacle)
    
    def add_target(self, position: np.ndarray, radius: float = 1.0):
        """Add a target position to the environment."""
        target = {
            'position': np.array(position),
            'radius': radius,
            'reached': False
        }
        self.targets.append(target)
    
    def add_no_fly_zone(self, center: np.ndarray, radius: float):
        """Add a no-fly zone to the environment."""
        zone = {
            'center': np.array(center),
            'radius': radius
        }
        self.no_fly_zones.append(zone)
    
    def is_position_valid(self, position: np.ndarray) -> bool:
        """Check if a position is within bounds and not in obstacles."""
        # Check bounds
        if np.any(position < 0) or np.any(position > self.bounds):
            return False
        
        # Check obstacles
        for obstacle in self.obstacles:
            distance = np.linalg.norm(position - obstacle['position'])
            if distance < obstacle['radius']:
                return False
        
        # Check no-fly zones
        for zone in self.no_fly_zones:
            distance = np.linalg.norm(position - zone['center'])
            if distance < zone['radius']:
                return False
        
        return True
    
    def get_boundary_force(self, drone: Drone) -> np.ndarray:
        """Calculate repulsive force from environment boundaries."""
        force = np.zeros(3)
        repulsion_strength = 10.0
        repulsion_distance = 5.0
        
        # Check each boundary
        for axis in range(3):
            # Lower boundary
            if drone.position[axis] < repulsion_distance:
                force[axis] += repulsion_strength * (repulsion_distance - drone.position[axis])
            
            # Upper boundary
            if drone.position[axis] > self.bounds[axis] - repulsion_distance:
                force[axis] -= repulsion_strength * (drone.position[axis] - (self.bounds[axis] - repulsion_distance))
        
        return force
    
    def get_obstacle_avoidance_force(self, drone: Drone) -> np.ndarray:
        """Calculate repulsive force from obstacles."""
        force = np.zeros(3)
        
        for obstacle in self.obstacles:
            distance_vector = drone.position - obstacle['position']
            distance = np.linalg.norm(distance_vector)
            
            avoidance_distance = obstacle['radius'] + 3.0  # Safety margin
            
            if distance < avoidance_distance and distance > 0:
                # Repulsive force inversely proportional to distance
                direction = distance_vector / distance
                force_magnitude = (avoidance_distance - distance) / avoidance_distance
                force += direction * force_magnitude * 15.0
        
        return force
    
    def get_environmental_forces(self, drone: Drone) -> np.ndarray:
        """Calculate all environmental forces acting on a drone."""
        forces = np.zeros(3)
        
        # Gravity (only affects z-axis)
        forces[2] += self.gravity * drone.mass
        
        # Wind force
        forces += self.wind * 0.5 * self.air_density * np.linalg.norm(drone.velocity)
        
        # Boundary repulsion
        forces += self.get_boundary_force(drone)
        
        # Obstacle avoidance
        forces += self.get_obstacle_avoidance_force(drone)
        
        return forces
    
    def check_target_reached(self, drone: Drone) -> List[int]:
        """Check which targets have been reached by the drone."""
        reached_targets = []
        
        for i, target in enumerate(self.targets):
            if not target['reached']:
                distance = np.linalg.norm(drone.position - target['position'])
                if distance <= target['radius']:
                    target['reached'] = True
                    reached_targets.append(i)
        
        return reached_targets
    
    def reset_targets(self):
        """Reset all targets to not reached."""
        for target in self.targets:
            target['reached'] = False
    
    def get_nearest_target(self, position: np.ndarray) -> Tuple[np.ndarray, float]:
        """Get the nearest unreached target and its distance."""
        if not self.targets:
            return position, 0.0
        
        nearest_target = None
        min_distance = float('inf')
        
        for target in self.targets:
            if not target['reached']:
                distance = np.linalg.norm(position - target['position'])
                if distance < min_distance:
                    min_distance = distance
                    nearest_target = target
        
        if nearest_target is not None:
            return nearest_target['position'], min_distance
        else:
            # All targets reached, return first target
            return self.targets[0]['position'], 0.0
    
    def enforce_boundaries(self, drone: Drone):
        """Enforce hard boundaries on drone position."""
        # Clamp position to bounds
        drone.position = np.clip(drone.position, 0, self.bounds)
        
        # Reverse velocity component if hitting boundary
        for axis in range(3):
            if drone.position[axis] <= 0 or drone.position[axis] >= self.bounds[axis]:
                drone.velocity[axis] *= -0.5  # Bounce with energy loss
    
    def update_environment(self, drones: List[Drone]):
        """Update environment state and apply forces to all drones."""
        for drone in drones:
            if drone.active:
                # Apply environmental forces
                env_forces = self.get_environmental_forces(drone)
                drone.apply_force(env_forces)
                
                # Update physics
                drone.update_physics(self.dt)
                
                # Enforce boundaries
                self.enforce_boundaries(drone)
                
                # Check target completion
                reached_targets = self.check_target_reached(drone)
                if reached_targets:
                    # Drone reached a target - could trigger rewards in RL
                    pass
    
    def get_environment_state(self) -> Dict:
        """Get current environment state for monitoring/visualization."""
        return {
            'bounds': self.bounds,
            'obstacles': self.obstacles,
            'targets': self.targets,
            'no_fly_zones': self.no_fly_zones,
            'wind': self.wind,
            'gravity': self.gravity
        }
    
    def sample_random_position(self, min_height: float = 1.0) -> np.ndarray:
        """Sample a random valid position in the environment."""
        max_attempts = 100
        
        for _ in range(max_attempts):
            position = np.array([
                np.random.uniform(0, self.bounds[0]),
                np.random.uniform(0, self.bounds[1]),
                np.random.uniform(min_height, self.bounds[2])
            ])
            
            if self.is_position_valid(position):
                return position
        
        # Fallback to center if no valid position found
        return self.bounds / 2
    
    def __repr__(self):
        return f"Environment3D(bounds={self.bounds}, obstacles={len(self.obstacles)}, targets={len(self.targets)})"
