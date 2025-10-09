import numpy as np
from typing import List, Dict, Tuple, Optional
import uuid


class Drone:
    """
    A simple drone class with 3D physics and communication capabilities.
    """

    def __init__(
        self,
        position: np.ndarray,
        max_speed: float = 5.0,
        max_acceleration: float = 2.0,
        communication_range: float = 10.0,
        max_payload_weight: float = 2.0,  # Add this
    ):
        self.id = str(uuid.uuid4())[:8]  # Unique identifier
        self.position = np.array(position, dtype=float)
        self.velocity = np.zeros(3, dtype=float)
        self.acceleration = np.zeros(3, dtype=float)

        # Physical constraints
        self.max_speed = max_speed
        self.max_acceleration = max_acceleration
        self.mass = 1.0  # kg

        # Communication
        self.communication_range = communication_range
        self.messages = []  # Received messages
        self.neighbors = []  # Nearby drones

        # State tracking
        self.active = True
        self.battery = 100.0  # Percentage
        self.battery_drain_rate = 0.1  # Per time step

        # Payload carrying capabilities
        self.max_payload_weight = max_payload_weight  # Maximum weight this drone can carry
        self.carrying_payload_ids = []  # List of payload IDs being carried
        self.payload_attachment_positions = {}  # Relative positions of payloads
        self.carrying_capacity_used = 0.0  # Current weight being carried
        self.accumulated_force = np.zeros(3, dtype=float)

    def apply_force(self, force: np.ndarray):
        """Accumulate force to be applied in the next physics update."""
        self.accumulated_force += force

    def update_physics(self, dt: float = 0.1):
        """Update drone position and velocity using simple Euler integration."""
        if not self.active:
            return

        # Add some air resistance to the accumulated forces
        air_resistance = -0.1 * self.velocity
        self.apply_force(air_resistance)

        # Calculate acceleration from accumulated forces
        self.acceleration = self.accumulated_force / self.mass
        self.accumulated_force = np.zeros(3, dtype=float)  # Reset for next step

        # Limit acceleration
        acc_magnitude = np.linalg.norm(self.acceleration)
        if acc_magnitude > self.max_acceleration:
            self.acceleration = (
                self.acceleration / acc_magnitude * self.max_acceleration
            )

        # Update velocity
        self.velocity += self.acceleration * dt

        # Adjust max speed based on payload weight
        effective_max_speed = self.max_speed * (
            1.0 - 0.3 * self.carrying_capacity_used / self.max_payload_weight
        )

        # Limit velocity
        velocity_magnitude = np.linalg.norm(self.velocity)
        if velocity_magnitude > effective_max_speed:
            self.velocity = self.velocity / velocity_magnitude * effective_max_speed

        # Update position
        self.position += self.velocity * dt

        # Update battery (carrying payload increases drain)
        payload_drain_factor = (
            1.0 + 0.5 * self.carrying_capacity_used / self.max_payload_weight
        )
        self.battery -= self.battery_drain_rate * payload_drain_factor * dt
        if self.battery <= 0:
            self.battery = 0
            self.active = False

        # Add some air resistance
        air_resistance = -0.1 * self.velocity
        self.apply_force(air_resistance)

    def get_distance_to(self, other_drone: "Drone") -> float:
        """Calculate distance to another drone."""
        return np.linalg.norm(self.position - other_drone.position)

    def can_communicate_with(self, other_drone: "Drone") -> bool:
        """Check if this drone can communicate with another drone."""
        return self.get_distance_to(other_drone) <= self.communication_range

    def send_message(self, target_drone: "Drone", message: Dict):
        """Send a message to another drone if in range."""
        if self.can_communicate_with(target_drone):
            message["sender_id"] = self.id
            message["sender_position"] = self.position.copy()
            target_drone.receive_message(message)
            return True
        return False

    def receive_message(self, message: Dict):
        """Receive a message from another drone."""
        self.messages.append(message)

    def broadcast_message(self, drones: List["Drone"], message: Dict):
        """Broadcast a message to all drones in communication range."""
        for drone in drones:
            if drone.id != self.id and self.can_communicate_with(drone):
                self.send_message(drone, message.copy())

    def update_neighbors(self, all_drones: List["Drone"]):
        """Update list of neighboring drones."""
        self.neighbors = []
        for drone in all_drones:
            if drone.id != self.id and self.can_communicate_with(drone):
                self.neighbors.append(drone)

    def get_local_swarm_center(self) -> np.ndarray:
        """Calculate the center of mass of nearby drones."""
        if not self.neighbors:
            return self.position

        total_position = self.position.copy()
        for neighbor in self.neighbors:
            total_position += neighbor.position

        return total_position / (len(self.neighbors) + 1)

    def get_separation_force(self, separation_distance: float = 2.0) -> np.ndarray:
        """Calculate separation force to avoid collisions with nearby drones."""
        separation_force = np.zeros(3)

        for neighbor in self.neighbors:
            distance = self.get_distance_to(neighbor)
            if distance < separation_distance and distance > 0:
                # Repulsive force inversely proportional to distance
                direction = (self.position - neighbor.position) / distance
                force_magnitude = (separation_distance - distance) / separation_distance
                separation_force += direction * force_magnitude

        return separation_force

    def get_cohesion_force(self) -> np.ndarray:
        """Calculate cohesion force to stay close to swarm center."""
        if not self.neighbors:
            return np.zeros(3)

        swarm_center = self.get_local_swarm_center()
        direction = swarm_center - self.position
        distance = np.linalg.norm(direction)

        if distance > 0:
            return direction / distance * min(distance / 10.0, 1.0)

        return np.zeros(3)

    def get_alignment_force(self) -> np.ndarray:
        """Calculate alignment force to match average velocity of neighbors."""
        if not self.neighbors:
            return np.zeros(3)

        average_velocity = np.zeros(3)
        for neighbor in self.neighbors:
            average_velocity += neighbor.velocity

        average_velocity /= len(self.neighbors)
        return (average_velocity - self.velocity) * 0.5

    def can_carry_payload(self, payload_weight: float) -> bool:
        """Check if drone can carry additional payload weight."""
        return (
            self.carrying_capacity_used + payload_weight
        ) <= self.max_payload_weight and self.active

    def attach_payload(self, payload_id: str, payload_weight: float) -> bool:
        """Attach a payload to this drone."""
        if not self.can_carry_payload(payload_weight):
            return False

        self.carrying_payload_ids.append(payload_id)
        self.carrying_capacity_used += payload_weight

        # Store relative attachment position
        self.payload_attachment_positions[payload_id] = np.array(
            [0, 0, -1.0]
        )  # Below drone

        return True

    def detach_payload(self, payload_id: str, payload_weight: float):
        """Detach a payload from this drone."""
        if payload_id in self.carrying_payload_ids:
            self.carrying_payload_ids.remove(payload_id)
            self.carrying_capacity_used = max(
                0.0, self.carrying_capacity_used - payload_weight
            )

            if payload_id in self.payload_attachment_positions:
                del self.payload_attachment_positions[payload_id]

    def get_payload_position(self, payload_id: str) -> Optional[np.ndarray]:
        """Get world position of attached payload."""
        if payload_id not in self.payload_attachment_positions:
            return None

        relative_pos = self.payload_attachment_positions[payload_id]
        return self.position + relative_pos

    def is_carrying_payload(self) -> bool:
        """Check if drone is currently carrying any payload."""
        return len(self.carrying_payload_ids) > 0

    def get_carrying_capacity_ratio(self) -> float:
        """Get ratio of current weight to max capacity."""
        return (
            self.carrying_capacity_used / self.max_payload_weight
            if self.max_payload_weight > 0
            else 0.0
        )

    def can_coordinate_with(self, other_drone: "Drone", payload_weight: float) -> bool:
        """Check if this drone can coordinate with another to carry a payload."""
        if not self.active or not other_drone.active:
            return False

        distance = self.get_distance_to(other_drone)
        coordination_range = 5.0  # Maximum distance for coordination

        return (
            distance <= coordination_range
            and self.can_carry_payload(payload_weight / 2)
            and other_drone.can_carry_payload(payload_weight / 2)
        )

    def get_state(self) -> np.ndarray:
        """Get current state as a numpy array for RL."""
        state = np.concatenate(
            [
                self.position,
                self.velocity,
                [self.battery / 100.0],  # Normalized battery level
                [len(self.neighbors)],  # Number of neighbors
                [self.carrying_capacity_used],  # Current payload weight
                [self.get_carrying_capacity_ratio()],  # Capacity ratio
                [float(self.is_carrying_payload())],  # Whether carrying payload
            ]
        )

        # Add relative positions of up to 5 nearest neighbors
        neighbor_positions = np.zeros(15)  # 5 neighbors * 3 coordinates
        for i, neighbor in enumerate(self.neighbors[:5]):
            relative_pos = neighbor.position - self.position
            neighbor_positions[i * 3 : (i + 1) * 3] = relative_pos

        return np.concatenate([state, neighbor_positions])
