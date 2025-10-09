import numpy as np
from typing import List, Dict, Tuple, Optional, Any
import uuid
import time
from enum import Enum
from .simple_rrt_star import DroneRRTStarPlanner


class DroneState(Enum):
    """Possible behavioral states for a drone."""

    IDLE = "idle"
    SEEKING_PAYLOAD = "seeking_payload"
    COORDINATING_PICKUP = "coordinating_pickup"
    CARRYING_PAYLOAD = "carrying_payload"
    DELIVERING_PAYLOAD = "delivering_payload"
    AVOIDING_OBSTACLE = "avoiding_obstacle"
    EMERGENCY = "emergency"


class BehaviorPriority:
    """Priority levels for behavior selection."""

    EMERGENCY = 1000
    OBSTACLE_AVOIDANCE = 800
    COORDINATION_RESPONSE = 600
    PAYLOAD_DELIVERY = 500
    PAYLOAD_SEEKING = 300
    FORMATION_MAINTENANCE = 200
    IDLE_BEHAVIOR = 100


class Drone:
    """
    Enhanced drone class with intelligent behavior system and improved coordination.
    """

    def __init__(
        self,
        position: np.ndarray,
        max_speed: float = 5.0,
        max_acceleration: float = 2.0,
        communication_range: float = 10.0,
        max_payload_weight: float = 2.0,
    ):
        self.id = str(uuid.uuid4())[:8]  # Unique identifier
        self.position = np.array(position, dtype=float)
        self.velocity = np.zeros(3, dtype=float)
        self.acceleration = np.zeros(3, dtype=float)

        # Physical constraints
        self.max_speed = max_speed
        self.max_acceleration = max_acceleration
        self.mass = 1.0  # kg

        # Enhanced behavior system
        self.current_state = DroneState.IDLE
        self.behavior_context = {}
        self.last_behavior_switch = 0
        self.behavior_cooldown = 0.5  # seconds between behavior switches

        # Communication
        self.communication_range = communication_range
        self.messages = []  # Received messages
        self.outgoing_messages = []
        self.neighbors = []  # Nearby drones
        self.coordination_requests = []

        # State tracking
        self.active = True
        self.battery = 100.0  # Percentage
        self.battery_drain_rate = 0.1  # Per time step

        # Payload carrying capabilities
        self.max_payload_weight = max_payload_weight
        self.carrying_payload_ids = []
        self.payload_attachment_positions = {}
        self.carrying_capacity_used = 0.0
        self.accumulated_force = np.zeros(3, dtype=float)

        # Enhanced coordination
        self.task_assignments = []
        self.formation_id = None
        self.coordination_role = "follower"  # "leader" or "follower"

        # Path planning with RRT*
        self.current_path = []
        self.path_index = 0
        self.target_position = None
        self.rrt_planner = None  # Will be initialized when needed
        self.use_rrt_planning = True

        # Performance metrics
        self.performance_metrics = {
            "distance_traveled": 0.0,
            "energy_consumed": 0.0,
            "successful_coordinations": 0,
            "behavior_switches": 0,
        }

        self.last_position = self.position.copy()

    def update_behavior(self, environment_context: Dict):
        """
        Enhanced behavior selection based on current context and priorities.
        """
        current_time = time.time()

        # Check if enough time has passed for behavior switch
        if current_time - self.last_behavior_switch < self.behavior_cooldown:
            return

        # Store context for behavior decisions
        self.behavior_context = environment_context

        # Evaluate behavior priorities
        behavior_scores = self._evaluate_behavior_priorities()

        # Select highest priority behavior
        best_behavior = max(behavior_scores.items(), key=lambda x: x[1])
        new_state = best_behavior[0]

        # Switch behavior if different
        if new_state != self.current_state:
            self.current_state = new_state
            self.last_behavior_switch = current_time
            self.performance_metrics["behavior_switches"] += 1
            self._on_behavior_changed(new_state)

    def _evaluate_behavior_priorities(self) -> Dict[DroneState, float]:
        """Evaluate priority scores for each possible behavior."""
        scores = {}

        # Emergency behavior
        if self.battery < 10 or not self.active:
            scores[DroneState.EMERGENCY] = BehaviorPriority.EMERGENCY
        else:
            scores[DroneState.EMERGENCY] = 0

        # Obstacle avoidance
        obstacle_danger = self._assess_obstacle_danger()
        scores[DroneState.AVOIDING_OBSTACLE] = (
            BehaviorPriority.OBSTACLE_AVOIDANCE * obstacle_danger
        )

        # Coordination response
        coordination_urgency = len(self.coordination_requests) * 0.3
        scores[DroneState.COORDINATING_PICKUP] = (
            BehaviorPriority.COORDINATION_RESPONSE * coordination_urgency
        )

        # Payload delivery (if carrying)
        if self.is_carrying_payload():
            delivery_urgency = (
                1.0 + (100 - self.battery) / 100.0
            )  # More urgent with low battery
            scores[DroneState.DELIVERING_PAYLOAD] = (
                BehaviorPriority.PAYLOAD_DELIVERY * delivery_urgency
            )
        else:
            scores[DroneState.DELIVERING_PAYLOAD] = 0

        # Payload seeking (if not carrying)
        if not self.is_carrying_payload():
            available_payloads = self.behavior_context.get("available_payloads", [])
            seeking_value = min(len(available_payloads) * 0.5, 1.0)
            scores[DroneState.SEEKING_PAYLOAD] = (
                BehaviorPriority.PAYLOAD_SEEKING * seeking_value
            )
        else:
            scores[DroneState.SEEKING_PAYLOAD] = 0

        # Idle behavior (baseline)
        scores[DroneState.IDLE] = BehaviorPriority.IDLE_BEHAVIOR

        return scores

    def _assess_obstacle_danger(self) -> float:
        """Assess immediate obstacle danger level (0-1)."""
        obstacles = self.behavior_context.get("obstacles", [])
        if not obstacles:
            return 0.0

        min_distance = float("inf")
        for obstacle in obstacles:
            if hasattr(obstacle, "center"):
                distance = np.linalg.norm(self.position - obstacle.center)
                min_distance = min(min_distance, distance)
            elif isinstance(obstacle, np.ndarray):
                distance = np.linalg.norm(self.position - obstacle)
                min_distance = min(min_distance, distance)

        # Return danger level (1.0 = very dangerous, 0.0 = safe)
        danger_threshold = 5.0
        if min_distance < danger_threshold:
            return 1.0 - (min_distance / danger_threshold)
        return 0.0

    def _on_behavior_changed(self, new_state: DroneState):
        """Handle behavior state changes."""
        if new_state == DroneState.SEEKING_PAYLOAD:
            self._start_payload_seeking()
        elif new_state == DroneState.DELIVERING_PAYLOAD:
            self._start_payload_delivery()
        elif new_state == DroneState.COORDINATING_PICKUP:
            self._start_coordination()
        elif new_state == DroneState.AVOIDING_OBSTACLE:
            self._start_obstacle_avoidance()

    def _start_payload_seeking(self):
        """Initialize payload seeking behavior."""
        available_payloads = self.behavior_context.get("available_payloads", [])
        if available_payloads:
            # Select best payload based on distance and weight
            best_payload = self._select_best_payload(available_payloads)
            if best_payload:
                self.target_position = best_payload.pickup_position.copy()
                self._plan_path_to_target()

    def _start_payload_delivery(self):
        """Initialize payload delivery behavior."""
        payloads = self.behavior_context.get("payloads", [])
        for payload in payloads:
            if payload.id in self.carrying_payload_ids:
                self.target_position = payload.delivery_position.copy()
                self._plan_path_to_target()
                break

    def _start_coordination(self):
        """Initialize coordination behavior."""
        if self.coordination_requests:
            request = self.coordination_requests[0]
            if "target_position" in request:
                self.target_position = np.array(request["target_position"])
                self._plan_path_to_target()

    def _start_obstacle_avoidance(self):
        """Initialize obstacle avoidance behavior."""
        # Calculate avoidance direction
        avoidance_direction = self._calculate_avoidance_direction()
        if np.linalg.norm(avoidance_direction) > 0:
            # Set temporary target away from obstacles
            avoidance_distance = 10.0
            self.target_position = (
                self.position + avoidance_direction * avoidance_distance
            )

    def _select_best_payload(self, available_payloads) -> Optional[object]:
        """Select the best payload to pursue."""
        if not available_payloads:
            return None

        best_payload = None
        best_score = float("-inf")

        for payload in available_payloads:
            # Calculate score based on distance, weight, and competition
            distance = np.linalg.norm(self.position - payload.pickup_position)
            distance_score = max(0, 1.0 - distance / 50.0)  # Closer is better

            weight_score = 1.0 if payload.weight <= self.max_payload_weight else 0.0

            # Check competition from other drones
            competition = 0
            for neighbor in self.neighbors:
                if (
                    hasattr(neighbor, "target_position")
                    and neighbor.target_position is not None
                ):
                    if (
                        np.linalg.norm(
                            neighbor.target_position - payload.pickup_position
                        )
                        < 5.0
                    ):
                        competition += 1
            competition_score = 1.0 / (1.0 + competition)

            total_score = (
                distance_score * 0.5 + weight_score * 0.3 + competition_score * 0.2
            )

            if total_score > best_score:
                best_score = total_score
                best_payload = payload

        return best_payload

    def _plan_path_to_target(self):
        """Enhanced path planning to target position using RRT* when available."""
        if self.target_position is None:
            return

        obstacles = self.behavior_context.get("obstacles", [])
        other_drones = self.behavior_context.get("other_drones", [])

        if self.use_rrt_planning and self._init_rrt_planner():
            # Use RRT* for sophisticated path planning
            urgency = 2.0 if self.current_state == DroneState.EMERGENCY else 1.0

            success, rrt_path, cost = self.rrt_planner.plan_drone_path(
                start=self.position.copy(),
                goal=self.target_position.copy(),
                other_drones=other_drones,
                static_obstacles=obstacles,
                urgency=urgency,
            )

            if success and len(rrt_path) > 1:
                self.current_path = rrt_path
                self.path_index = 0
                return

        # Fallback to simple path planning
        self.current_path = [self.position.copy(), self.target_position.copy()]
        self.path_index = 0

        # Add intermediate waypoints to avoid obstacles
        if obstacles:
            self.current_path = self._adjust_path_for_obstacles(
                self.current_path, obstacles
            )

    def _adjust_path_for_obstacles(
        self, path: List[np.ndarray], obstacles
    ) -> List[np.ndarray]:
        """Adjust path to avoid obstacles."""
        if len(path) < 2:
            return path

        adjusted_path = [path[0]]

        for i in range(len(path) - 1):
            start = path[i]
            end = path[i + 1]

            # Check if direct path is clear
            if self._is_path_clear(start, end, obstacles):
                adjusted_path.append(end)
            else:
                # Add waypoint to avoid obstacles
                avoidance_point = self._find_avoidance_waypoint(start, end, obstacles)
                adjusted_path.append(avoidance_point)
                adjusted_path.append(end)

        return adjusted_path

    def _is_path_clear(self, start: np.ndarray, end: np.ndarray, obstacles) -> bool:
        """Check if path between two points is clear of obstacles."""
        direction = end - start
        distance = np.linalg.norm(direction)
        if distance == 0:
            return True

        direction = direction / distance

        # Sample points along the path
        num_samples = max(10, int(distance / 2.0))
        for i in range(num_samples):
            t = i / num_samples
            point = start + direction * distance * t

            # Check against obstacles
            for obstacle in obstacles:
                if hasattr(obstacle, "center") and hasattr(obstacle, "radius"):
                    if np.linalg.norm(point - obstacle.center) < obstacle.radius + 2.0:
                        return False
                elif isinstance(obstacle, np.ndarray):
                    if np.linalg.norm(point - obstacle) < 3.0:
                        return False

        return True

    def _find_avoidance_waypoint(
        self, start: np.ndarray, end: np.ndarray, obstacles
    ) -> np.ndarray:
        """Find a waypoint that avoids obstacles."""
        # Simple strategy: move perpendicular to the direct path
        direction = end - start
        if np.linalg.norm(direction) == 0:
            return start

        # Create perpendicular direction
        perp = np.array([-direction[1], direction[0], 0])
        if np.linalg.norm(perp) > 0:
            perp = perp / np.linalg.norm(perp)

        # Try both sides
        for sign in [1, -1]:
            waypoint = start + direction * 0.5 + perp * sign * 8.0
            if self._is_point_safe(waypoint, obstacles):
                return waypoint

        # Fallback: return midpoint
        return start + direction * 0.5

    def _is_point_safe(self, point: np.ndarray, obstacles) -> bool:
        """Check if a point is safe (away from obstacles)."""
        for obstacle in obstacles:
            if hasattr(obstacle, "center") and hasattr(obstacle, "radius"):
                if np.linalg.norm(point - obstacle.center) < obstacle.radius + 3.0:
                    return False
            elif isinstance(obstacle, np.ndarray):
                if np.linalg.norm(point - obstacle) < 4.0:
                    return False
        return True

    def _calculate_avoidance_direction(self) -> np.ndarray:
        """Calculate direction to avoid obstacles."""
        obstacles = self.behavior_context.get("obstacles", [])
        if not obstacles:
            return np.zeros(3)

        avoidance_force = np.zeros(3)

        for obstacle in obstacles:
            if hasattr(obstacle, "center"):
                direction = self.position - obstacle.center
                distance = np.linalg.norm(direction)
                if distance > 0 and distance < 10.0:
                    force_magnitude = (10.0 - distance) / 10.0
                    avoidance_force += (direction / distance) * force_magnitude
            elif isinstance(obstacle, np.ndarray):
                direction = self.position - obstacle
                distance = np.linalg.norm(direction)
                if distance > 0 and distance < 10.0:
                    force_magnitude = (10.0 - distance) / 10.0
                    avoidance_force += (direction / distance) * force_magnitude

        if np.linalg.norm(avoidance_force) > 0:
            return avoidance_force / np.linalg.norm(avoidance_force)
        return np.zeros(3)

    def execute_behavior(self):
        """Execute the current behavior."""
        if self.current_state == DroneState.EMERGENCY:
            self._execute_emergency_behavior()
        elif self.current_state == DroneState.AVOIDING_OBSTACLE:
            self._execute_obstacle_avoidance()
        elif self.current_state == DroneState.SEEKING_PAYLOAD:
            self._execute_payload_seeking()
        elif self.current_state == DroneState.DELIVERING_PAYLOAD:
            self._execute_payload_delivery()
        elif self.current_state == DroneState.COORDINATING_PICKUP:
            self._execute_coordination()
        else:  # IDLE
            self._execute_idle_behavior()

    def _execute_emergency_behavior(self):
        """Execute emergency behavior (land or return to base)."""
        # Simple emergency: reduce altitude
        target = self.position.copy()
        target[2] = max(0, target[2] - 1.0)
        self._move_towards_target(target, speed_modifier=0.5)

    def _execute_obstacle_avoidance(self):
        """Execute obstacle avoidance behavior."""
        avoidance_direction = self._calculate_avoidance_direction()
        if np.linalg.norm(avoidance_direction) > 0:
            target = self.position + avoidance_direction * 5.0
            self._move_towards_target(target, speed_modifier=1.2)

    def _execute_payload_seeking(self):
        """Execute payload seeking behavior."""
        if self.target_position is not None:
            self._follow_path()
        else:
            # Re-evaluate target
            self._start_payload_seeking()

    def _execute_payload_delivery(self):
        """Execute payload delivery behavior."""
        if self.target_position is not None:
            self._follow_path()
        else:
            # Re-evaluate target
            self._start_payload_delivery()

    def _execute_coordination(self):
        """Execute coordination behavior."""
        if self.coordination_requests:
            request = self.coordination_requests[0]
            if "target_position" in request:
                target = np.array(request["target_position"])
                self._move_towards_target(target)

                # Check if reached coordination point
                if np.linalg.norm(self.position - target) < 2.0:
                    self.coordination_requests.pop(0)
                    self.performance_metrics["successful_coordinations"] += 1

    def _execute_idle_behavior(self):
        """Execute idle behavior with basic swarm maintenance."""
        # Apply basic swarm forces
        separation_force = self.get_separation_force() * 0.5
        cohesion_force = self.get_cohesion_force() * 0.3
        alignment_force = self.get_alignment_force() * 0.2

        total_force = separation_force + cohesion_force + alignment_force
        self.apply_force(total_force)

    def _follow_path(self):
        """Follow the planned path."""
        if not self.current_path or self.path_index >= len(self.current_path):
            return

        target = self.current_path[self.path_index]
        distance_to_target = np.linalg.norm(self.position - target)

        if distance_to_target < 3.0:  # Reached waypoint
            self.path_index += 1
            if self.path_index < len(self.current_path):
                target = self.current_path[self.path_index]
            else:
                # Reached end of path
                self.target_position = None
                self.current_path = []
                self.path_index = 0
                return

        self._move_towards_target(target)

    def _move_towards_target(self, target: np.ndarray, speed_modifier: float = 1.0):
        """Move towards a target position."""
        direction = target - self.position
        distance = np.linalg.norm(direction)

        if distance > 0:
            desired_velocity = (direction / distance) * self.max_speed * speed_modifier
            velocity_error = desired_velocity - self.velocity
            control_force = velocity_error * 2.0  # Proportional control
            self.apply_force(control_force)

    def apply_force(self, force: np.ndarray):
        """Accumulate force to be applied in the next physics update."""
        self.accumulated_force += force

    def update_physics(self, dt: float = 0.1):
        """Update drone position and velocity using enhanced physics."""
        if not self.active:
            return

        # Add air resistance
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

        # Update battery
        payload_drain_factor = (
            1.0 + 0.5 * self.carrying_capacity_used / self.max_payload_weight
        )
        self.battery -= self.battery_drain_rate * payload_drain_factor * dt
        if self.battery <= 0:
            self.battery = 0
            self.active = False

        # Update performance metrics
        distance_traveled = np.linalg.norm(self.position - self.last_position)
        self.performance_metrics["distance_traveled"] += distance_traveled
        self.performance_metrics["energy_consumed"] += velocity_magnitude * dt
        self.last_position = self.position.copy()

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
            message["timestamp"] = time.time()
            target_drone.receive_message(message)
            return True
        return False

    def receive_message(self, message: Dict):
        """Receive a message from another drone."""
        self.messages.append(message)

        # Process coordination requests immediately
        if message.get("type") == "coordination_request":
            self.coordination_requests.append(message)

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
        self.payload_attachment_positions[payload_id] = np.array([0, 0, -1.0])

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
        coordination_range = 5.0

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
                [self.battery / 100.0],
                [len(self.neighbors)],
                [self.carrying_capacity_used],
                [self.get_carrying_capacity_ratio()],
                [float(self.is_carrying_payload())],
                [float(self.current_state.value == DroneState.SEEKING_PAYLOAD.value)],
                [
                    float(
                        self.current_state.value == DroneState.DELIVERING_PAYLOAD.value
                    )
                ],
                [
                    float(
                        self.current_state.value == DroneState.COORDINATING_PICKUP.value
                    )
                ],
            ]
        )

        # Add relative positions of up to 5 nearest neighbors
        neighbor_positions = np.zeros(15)
        for i, neighbor in enumerate(self.neighbors[:5]):
            relative_pos = neighbor.position - self.position
            neighbor_positions[i * 3 : (i + 1) * 3] = relative_pos

        return np.concatenate([state, neighbor_positions])

    def _init_rrt_planner(self) -> bool:
        """Initialize RRT* planner if not already done."""
        if self.rrt_planner is None:
            # Get environment bounds from context
            env_bounds = self.behavior_context.get("environment_bounds", (60, 60, 40))
            try:
                self.rrt_planner = DroneRRTStarPlanner(env_bounds)
                return True
            except Exception as e:
                print(f"Failed to initialize RRT* planner: {e}")
                self.use_rrt_planning = False
                return False
        return True

    def get_enhanced_status(self) -> Dict:
        """Get comprehensive status including behavior information."""
        return {
            "id": self.id,
            "position": self.position.tolist(),
            "velocity": self.velocity.tolist(),
            "battery": self.battery,
            "active": self.active,
            "current_state": self.current_state.value,
            "carrying_payloads": self.carrying_payload_ids,
            "target_position": self.target_position.tolist()
            if self.target_position is not None
            else None,
            "path_progress": f"{self.path_index}/{len(self.current_path)}"
            if self.current_path
            else "0/0",
            "neighbors_count": len(self.neighbors),
            "coordination_requests": len(self.coordination_requests),
            "performance_metrics": self.performance_metrics,
            "rrt_planner_stats": self.rrt_planner.get_statistics()
            if self.rrt_planner
            else {},
            "using_rrt_planning": self.use_rrt_planning,
        }
