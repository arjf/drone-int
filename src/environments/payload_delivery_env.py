import numpy as np
import gymnasium as gym
from gymnasium import spaces
from typing import List, Dict, Tuple, Optional, Any

from ..core.drone import Drone
from ..core.environment import Environment3D
from ..core.payload import Payload, PayloadManager, PayloadStatus
from .swarm_environment import SwarmEnvironment


class PayloadDeliveryEnvironment(SwarmEnvironment):
    """
    Enhanced swarm environment with payload delivery capabilities.
    """

    def __init__(
        self,
        num_drones: int = 6,
        env_bounds: Tuple[float, float, float] = (60.0, 60.0, 40.0),
        max_steps: int = 2000,
        num_payloads: int = 3,
        payload_weight_range: Tuple[float, float] = (0.5, 4.0),
        max_payload_weight: float = 2.0,
        altitude_constraint: bool = True,
        altitude_weight: float = 0.2,
        pickup_radius: float = 8.0,
        drop_radius: float = 8.0,
        pickup_threshold: float = 0.3,
        drop_threshold: float = 0.3,
        auto_drop_prob: float = 0.8,
        force_scale: float = 5.0,
    ):
        """
        Initialize the payload delivery environment.
        """
        super().__init__(num_drones, env_bounds, max_steps)

        # Payload system
        self.payload_manager = PayloadManager()
        self.num_payloads = num_payloads
        self.payload_weight_range = payload_weight_range
        self.max_payload_weight = max_payload_weight

        # Altitude constraint system
        self.altitude_constraint = altitude_constraint
        self.altitude_weight = altitude_weight
        self.target_altitude = env_bounds[2] * 0.6

        # Coordination tracking
        self.coordination_attempts = 0
        self.successful_coordinations = 0
        self.pickup_attempts = 0
        self.successful_pickups = 0

        # Per-drone statistics tracking
        self.drone_stats = {}

        # Action and observation spaces
        self._setup_spaces()

        # Configuration parameters
        self.pickup_radius = pickup_radius
        self.drop_radius = drop_radius
        self.pickup_threshold = pickup_threshold
        self.drop_threshold = drop_threshold
        self.auto_drop_prob = auto_drop_prob
        self.force_scale = force_scale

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
                max_payload_weight=self.max_payload_weight,
            )
            drones.append(drone)
        return drones

    def _setup_spaces(self):
        """Setup action and observation spaces."""
        # Enhanced action space
        action_low = np.full((self.num_drones, 5), -1.0)
        action_high = np.full((self.num_drones, 5), 1.0)
        action_low[:, :3] = -10.0
        action_high[:, :3] = 10.0
        self.action_space = spaces.Box(
            low=action_low, high=action_high, dtype=np.float32
        )

        # Enhanced observation space
        drone_state_size = 36
        obs_low = np.full((self.num_drones, drone_state_size), -np.inf)
        obs_high = np.full((self.num_drones, drone_state_size), np.inf)
        self.observation_space = spaces.Box(
            low=obs_low, high=obs_high, dtype=np.float32
        )

    def reset(self, seed: Optional[int] = None) -> np.ndarray:
        """Reset environment with new payloads."""
        super().reset(seed)
        self.payload_manager.reset()

        for _ in range(self.num_payloads):
            payload = self.payload_manager.create_random_payload(
                self.env_3d.bounds,
                self.payload_weight_range[0],
                self.payload_weight_range[1],
            )
            self.payload_manager.add_payload(payload)

        self.coordination_attempts = 0
        self.successful_coordinations = 0
        self.pickup_attempts = 0
        self.successful_pickups = 0

        self.drone_stats = {
            drone.id: {
                "deliveries": 0,
                "attempts": 0,
                "total_delivery_time": 0.0,
                "current_pickup_time": None,
                "success_rate": 0.0,
                "avg_delivery_time": 0.0,
            }
            for drone in self.drones
        }

        for drone in self.drones:
            drone.carrying_payload_ids = []
            drone.carrying_capacity_used = 0.0
            drone.payload_attachment_positions = {}

        return self.get_enhanced_observation()

    def step(self, actions: np.ndarray) -> Tuple[np.ndarray, float, bool, Dict]:
        """Enhanced step function with payload handling."""
        self.current_step += 1

        self._process_actions(actions)
        self._update_environment()
        self._update_payloads()

        delivered_payloads = self.payload_manager.check_deliveries(self.current_step)
        self.update_drone_statistics(delivered_payloads)

        reward = self._calculate_reward(delivered_payloads)
        done = self._is_done()
        info = self._get_info()

        return self.get_enhanced_observation(), reward, done, info

    def _process_actions(self, actions: np.ndarray):
        """Process drone actions."""
        force_actions = actions[:, :3]
        pickup_actions = actions[:, 3]
        drop_actions = actions[:, 4]

        for i, drone in enumerate(self.drones):
            if drone.active and i < len(force_actions):
                external_force = force_actions[i] * self.force_scale
                if self.altitude_constraint and drone.is_carrying_payload():
                    external_force += self.apply_altitude_constraint(drone)
                drone.apply_force(external_force)

        self.process_pickup_attempts(pickup_actions)
        self.process_drop_attempts(drop_actions)
        self.process_auto_drops()

    def _update_environment(self):
        """Update environment physics and swarm behaviors."""
        self.apply_enhanced_swarm_behaviors()
        self.update_drone_neighbors()
        self.env_3d.update_environment(self.drones)

    def _update_payloads(self):
        """Update payload positions."""
        carrier_positions = {
            drone.id: drone.position for drone in self.drones if drone.active
        }
        self.payload_manager.update_carried_payloads(
            carrier_positions, self.current_step
        )

    def _calculate_reward(self, delivered_payloads: List) -> float:
        """Calculate the reward for the current step."""
        reward = super().calculate_reward() * 0.1
        reward += self.payload_manager.get_total_reward()
        reward += len(delivered_payloads) * 1000.0
        reward += self.calculate_progress_shaping_reward()
        reward += self._get_coordination_bonus()
        reward += self._get_utilization_bonus()
        reward += self.calculate_adaptive_step_penalty()
        return reward

    def _get_coordination_bonus(self) -> float:
        """Get coordination bonus."""
        if self.coordination_attempts > 0:
            return (self.successful_coordinations / self.coordination_attempts) * 20.0
        return 0.0

    def _get_utilization_bonus(self) -> float:
        """Get utilization bonus."""
        active_drones = sum(1 for drone in self.drones if drone.active)
        if active_drones > 0:
            carrying_drones = sum(
                1 for drone in self.drones if drone.is_carrying_payload()
            )
            return (carrying_drones / active_drones) * 10.0
        return 0.0

    def _is_done(self) -> bool:
        """Check if the episode is done."""
        return (
            super().is_episode_done()
            or all(
                p.status == PayloadStatus.DELIVERED
                for p in self.payload_manager.payloads
            )
            or not any(d.active for d in self.drones)
        )

    def _get_info(self) -> Dict:
        """Get episode information."""
        self.update_enhanced_metrics()
        return {
            "metrics": self.metrics.copy(),
            "payload_stats": self.payload_manager.get_delivery_statistics(),
            "coordination_rate": self.successful_coordinations
            / max(1, self.coordination_attempts),
            "pickup_rate": self.successful_pickups / max(1, self.pickup_attempts),
            "active_drones": sum(1 for drone in self.drones if drone.active),
            "step": self.current_step,
        }

    def process_pickup_attempts(self, pickup_actions: np.ndarray):
        """Process drone pickup attempts."""
        for i, drone in enumerate(self.drones):
            if (
                drone.active
                and pickup_actions[i] > self.pickup_threshold
                and not drone.is_carrying_payload()
            ):
                nearby_payloads = self.payload_manager.get_payloads_near_position(
                    drone.position, radius=self.pickup_radius
                )

                for payload in nearby_payloads:
                    if payload.status == PayloadStatus.WAITING:
                        self.pickup_attempts += 1
                        if self._try_pickup(drone, payload):
                            break

    def _try_pickup(self, drone: Drone, payload: Payload) -> bool:
        """Try to pick up a payload."""
        if drone.can_carry_payload(payload.weight):
            if payload.pickup([drone.id], self.current_step):
                drone.attach_payload(payload.id, payload.weight)
                self.successful_pickups += 1
                return True
        elif payload.weight > drone.max_payload_weight:
            return self._try_coordinate_pickup(drone, payload)
        return False

    def _try_coordinate_pickup(self, drone: Drone, payload: Payload) -> bool:
        """Try to coordinate a pickup with other drones."""
        potential_carriers = [drone]
        for other_drone in self.drones:
            if (
                other_drone.id != drone.id
                and other_drone.active
                and not other_drone.is_carrying_payload()
                and drone.can_coordinate_with(other_drone, payload.weight)
            ):
                potential_carriers.append(other_drone)

        required_carriers = min(
            payload.max_carriers,
            max(
                payload.min_carriers,
                int(np.ceil(payload.weight / drone.max_payload_weight)),
            ),
        )

        if len(potential_carriers) >= required_carriers:
            self.coordination_attempts += 1
            carriers = potential_carriers[:required_carriers]
            carrier_ids = [c.id for c in carriers]

            if payload.pickup(carrier_ids, self.current_step):
                weight_per_drone = payload.weight / len(carriers)
                for carrier in carriers:
                    carrier.attach_payload(payload.id, weight_per_drone)
                self.successful_coordinations += 1
                self.successful_pickups += 1
                return True
        return False

    def process_drop_attempts(self, drop_actions: np.ndarray):
        """Process drone drop attempts."""
        for i, drone in enumerate(self.drones):
            if (
                drone.active
                and drop_actions[i] > self.drop_threshold
                and drone.is_carrying_payload()
            ):
                for payload_id in drone.carrying_payload_ids.copy():
                    self._drop_payload(drone, payload_id)

    def _drop_payload(self, drone: Drone, payload_id: str):
        """Drop a payload from a drone."""
        payload = next(
            (p for p in self.payload_manager.payloads if p.id == payload_id), None
        )
        if (
            payload
            and payload.status == PayloadStatus.BEING_CARRIED
            and drone.id in payload.carriers
        ):
            # Calculate weight per carrier BEFORE removing drone from carriers list
            weight_per_carrier = payload.get_weight_per_carrier()
            other_carriers = [cid for cid in payload.carriers if cid != drone.id]
            if not other_carriers:
                impact_velocity = np.linalg.norm(drone.velocity)
                payload.drop(self.current_step, impact_velocity)
                drone.detach_payload(payload_id, weight_per_carrier)
            else:
                # Remove dropping drone from carriers list
                payload.carriers.remove(drone.id)
                # Detach payload from dropping drone
                drone.detach_payload(payload_id, weight_per_carrier)

                # Update remaining carriers' weight to reflect new distribution
                new_weight_per_carrier = payload.get_weight_per_carrier()
                weight_difference = new_weight_per_carrier - weight_per_carrier

                for carrier_id in payload.carriers:
                    carrier_drone = next(
                        (d for d in self.drones if d.id == carrier_id), None
                    )
                    if carrier_drone:
                        carrier_drone.carrying_capacity_used += weight_difference

    def process_auto_drops(self):
        """Auto-drop payloads when very close to delivery points."""
        for drone in self.drones:
            if not drone.active or not drone.is_carrying_payload():
                continue

            for payload_id in drone.carrying_payload_ids:
                payload = next(
                    (p for p in self.payload_manager.payloads if p.id == payload_id),
                    None,
                )
                if (
                    payload
                    and payload.status == PayloadStatus.BEING_CARRIED
                    and np.linalg.norm(drone.position - payload.delivery_position)
                    < self.drop_radius
                    and np.random.random() < self.auto_drop_prob
                ):
                    self._drop_payload(drone, payload_id)

    def apply_enhanced_swarm_behaviors(self):
        """Enhanced swarm behaviors using intelligent behavior system."""
        for drone in self.drones:
            if not drone.active:
                continue

            # Create environment context for behavior system
            environment_context = {
                "obstacles": self._get_obstacle_positions_for_drone(drone),
                "available_payloads": self._get_available_payloads(),
                "payloads": self.payload_manager.payloads,
                "other_drones": [d for d in self.drones if d.id != drone.id],
                "environment_bounds": self.env_bounds,
            }

            # Update behavior based on context
            drone.update_behavior(environment_context)

            # Execute current behavior
            drone.execute_behavior()

    def _get_obstacle_positions_for_drone(self, drone: Drone) -> List[np.ndarray]:
        """Get obstacle positions visible to a specific drone."""
        obstacles = []

        # Add environment boundaries as obstacles
        bounds = self.env_bounds
        wall_thickness = 2.0

        # Check if drone is near boundaries
        if drone.position[0] < 10:  # Near left wall
            obstacles.append(
                np.array([-wall_thickness, drone.position[1], drone.position[2]])
            )
        if drone.position[0] > bounds[0] - 10:  # Near right wall
            obstacles.append(
                np.array(
                    [bounds[0] + wall_thickness, drone.position[1], drone.position[2]]
                )
            )
        if drone.position[1] < 10:  # Near front wall
            obstacles.append(
                np.array([drone.position[0], -wall_thickness, drone.position[2]])
            )
        if drone.position[1] > bounds[1] - 10:  # Near back wall
            obstacles.append(
                np.array(
                    [drone.position[0], bounds[1] + wall_thickness, drone.position[2]]
                )
            )

        # Add other drones as dynamic obstacles
        for other_drone in self.drones:
            if other_drone.id != drone.id and other_drone.active:
                distance = np.linalg.norm(drone.position - other_drone.position)
                if distance < 15.0:  # Only consider nearby drones
                    obstacles.append(other_drone.position.copy())

        return obstacles

    def _get_available_payloads(self) -> List:
        """Get list of available payloads for pickup."""
        return [
            payload
            for payload in self.payload_manager.payloads
            if payload.status == PayloadStatus.WAITING
        ]

    def _get_nearest_payload(self, position: np.ndarray) -> Optional[Payload]:
        """Get the nearest waiting payload."""
        waiting_payloads = [
            p
            for p in self.payload_manager.payloads
            if p.status == PayloadStatus.WAITING
        ]
        if not waiting_payloads:
            return None

        return min(
            waiting_payloads,
            key=lambda p: np.linalg.norm(position - p.current_position),
        )

    def initiate_coordination_for_heavy_payload(self, payload, requesting_drone: Drone):
        """Initiate coordination for heavy payload pickup."""
        required_drones = max(
            1, int(np.ceil(payload.weight / requesting_drone.max_payload_weight))
        )

        if required_drones <= 1:
            return  # No coordination needed

        # Find nearby capable drones
        nearby_drones = []
        for drone in self.drones:
            if (
                drone.id != requesting_drone.id
                and drone.active
                and not drone.is_carrying_payload()
                and np.linalg.norm(drone.position - payload.pickup_position) < 20.0
            ):
                nearby_drones.append(drone)

        # Send coordination requests
        if len(nearby_drones) >= required_drones - 1:
            coordination_id = f"coord_{payload.id}_{int(time.time())}"

            for i, drone in enumerate(nearby_drones[: required_drones - 1]):
                # Calculate formation offset
                angle = (i + 1) * 2 * np.pi / required_drones
                offset = np.array([3.0 * np.cos(angle), 3.0 * np.sin(angle), 0])

                coord_request = {
                    "type": "coordination_request",
                    "coordination_id": coordination_id,
                    "payload_id": payload.id,
                    "target_position": (payload.pickup_position + offset).tolist(),
                    "leader_id": requesting_drone.id,
                    "required_drones": required_drones,
                    "timestamp": time.time(),
                }

                drone.receive_message(coord_request)

    def _get_nearby_seekers(self, drone: Drone, payload: Payload) -> List[Drone]:
        """Get nearby drones seeking the same payload."""
        seekers = []
        for other_drone in self.drones:
            if (
                other_drone.id != drone.id
                and other_drone.active
                and not other_drone.is_carrying_payload()
                and np.linalg.norm(other_drone.position - payload.current_position)
                < 15.0
            ):
                seekers.append(other_drone)
        return seekers

    def get_delivery_force(self, drone: Drone) -> np.ndarray:
        """Calculate force to deliver carried payloads."""
        if not drone.is_carrying_payload():
            return np.zeros(3)

        payload = next(
            (
                p
                for p in self.payload_manager.payloads
                if p.id in drone.carrying_payload_ids
            ),
            None,
        )
        if payload:
            distance = np.linalg.norm(drone.position - payload.delivery_position)
            if distance > 0:
                direction = (payload.delivery_position - drone.position) / distance
                force_magnitude = min(3.0, distance / 5.0)
                return direction * force_magnitude
        return np.zeros(3)

    def calculate_progress_shaping_reward(self) -> float:
        """Calculate shaping rewards for progress toward objectives."""
        shaping_reward = 0.0
        for drone in self.drones:
            if not drone.active:
                continue

            if not drone.is_carrying_payload():
                shaping_reward += self._get_seek_payload_reward(drone)
            else:
                shaping_reward += self._get_deliver_payload_reward(drone)
        return shaping_reward

    def _get_seek_payload_reward(self, drone: Drone) -> float:
        """Get reward for seeking a payload."""
        nearest_payload = self._get_nearest_payload(drone.position)
        if nearest_payload:
            distance = np.linalg.norm(drone.position - nearest_payload.pickup_position)
            max_dist = 50.0
            proximity_reward = max(0, (max_dist - distance) / max_dist) * 2.0
            if distance < self.pickup_radius:
                proximity_reward += 1.0
            return proximity_reward
        return 0.0

    def _get_deliver_payload_reward(self, drone: Drone) -> float:
        """Get reward for delivering a payload."""
        reward = 0.0
        for payload_id in drone.carrying_payload_ids:
            payload = next(
                (p for p in self.payload_manager.payloads if p.id == payload_id), None
            )
            if payload:
                distance = np.linalg.norm(drone.position - payload.delivery_position)
                max_dist = 50.0
                progress_reward = max(0, (max_dist - distance) / max_dist) * 3.0
                if distance < self.drop_radius:
                    progress_reward += 50.0
                if distance < self.drop_radius / 2:
                    progress_reward += 100.0
                reward += progress_reward
        return reward

    def calculate_adaptive_step_penalty(self) -> float:
        """Calculate adaptive step penalty based on current progress."""
        base_penalty = -0.01
        progress_factor = 1.0
        if any(
            p.status == PayloadStatus.BEING_CARRIED
            for p in self.payload_manager.payloads
        ):
            progress_factor = 0.3
        if self.successful_pickups > 0:
            progress_factor *= 0.5
        if self.current_step < 500:
            progress_factor *= 0.2
        return base_penalty * progress_factor

    def get_enhanced_observation(self) -> np.ndarray:
        """Get enhanced observation including payload information."""
        observations = []
        for drone in self.drones:
            base_obs = np.concatenate(
                [
                    drone.position,
                    drone.velocity,
                    [drone.battery / 100.0],
                    [len(drone.neighbors)],
                    [drone.carrying_capacity_used],
                    [drone.get_carrying_capacity_ratio()],
                    [float(drone.is_carrying_payload())],
                ]
            )
            neighbor_positions = np.zeros(15)
            for i, neighbor in enumerate(drone.neighbors[:5]):
                relative_pos = neighbor.position - drone.position
                neighbor_positions[i * 3 : (i + 1) * 3] = relative_pos

            payload_info = self.get_nearest_payload_info(drone)
            obs = np.concatenate([base_obs, neighbor_positions, payload_info])
            observations.append(obs)
        return np.array(observations, dtype=np.float32)

    def get_nearest_payload_info(self, drone: Drone) -> np.ndarray:
        """Get information about nearest payload for drone observation."""
        info = np.zeros(10)
        nearest_payload = self._get_nearest_payload(drone.position)
        if nearest_payload:
            rel_pos = (nearest_payload.current_position - drone.position) / 50.0
            rel_delivery = (nearest_payload.delivery_position - drone.position) / 50.0
            info[0:3] = rel_pos
            info[3:6] = rel_delivery
            info[6] = nearest_payload.weight / 5.0
            info[7] = nearest_payload.get_delivery_progress()
            info[8] = {
                PayloadStatus.WAITING: 0.0,
                PayloadStatus.BEING_CARRIED: 0.5,
                PayloadStatus.DELIVERED: 1.0,
                PayloadStatus.DROPPED: 1.0,
            }.get(nearest_payload.status, 1.0)
            info[9] = float(nearest_payload.fragile)
        return info

    def update_enhanced_metrics(self):
        """Update enhanced metrics including payload statistics."""
        super().update_metrics()
        self.metrics.update(self.payload_manager.get_delivery_statistics())
        self.metrics["coordination_rate"] = self._get_coordination_bonus()
        self.metrics["pickup_rate"] = self.successful_pickups / max(
            1, self.pickup_attempts
        )

    def update_drone_statistics(self, delivered_payloads: List):
        """Update per-drone delivery statistics."""
        current_time = self.current_step
        for drone in self.drones:
            if not drone.active:
                continue

            if drone.id not in self.drone_stats:
                continue

            stats = self.drone_stats[drone.id]
            if drone.is_carrying_payload() and stats["current_pickup_time"] is None:
                stats["current_pickup_time"] = current_time
                stats["attempts"] += 1

        if delivered_payloads:
            for payload in delivered_payloads:
                for carrier_id in payload.carriers:
                    if carrier_id in self.drone_stats:
                        stats = self.drone_stats[carrier_id]
                        if stats["current_pickup_time"] is not None:
                            delivery_time = current_time - stats["current_pickup_time"]
                            stats["total_delivery_time"] += delivery_time
                            stats["current_pickup_time"] = None
                        stats["deliveries"] += 1
                        if stats["attempts"] > 0:
                            stats["success_rate"] = (
                                stats["deliveries"] / stats["attempts"]
                            )
                        if stats["deliveries"] > 0:
                            stats["avg_delivery_time"] = (
                                stats["total_delivery_time"] / stats["deliveries"]
                            )

    def apply_altitude_constraint(self, drone: Drone) -> np.ndarray:
        """Apply altitude constraint force to keep drones at target altitude when carrying payloads."""
        if not self.altitude_constraint or not drone.is_carrying_payload():
            return np.zeros(3)

        current_altitude = drone.position[2]
        altitude_diff = self.target_altitude - current_altitude

        # Apply proportional force in Z direction
        altitude_force = np.array([0.0, 0.0, altitude_diff * self.altitude_weight])

        return altitude_force

    def get_drone_statistics(self) -> Dict:
        """Get formatted drone statistics for visualization."""
        return {
            "per_drone": self.drone_stats,
            "total_deliveries": sum(
                stats["deliveries"] for stats in self.drone_stats.values()
            ),
            "total_attempts": sum(
                stats["attempts"] for stats in self.drone_stats.values()
            ),
            "overall_success_rate": (
                sum(stats["deliveries"] for stats in self.drone_stats.values())
                / max(1, sum(stats["attempts"] for stats in self.drone_stats.values()))
            ),
        }

    def reconfigure(self, stage_config: Dict):
        """Reconfigure environment for curriculum learning stage."""
        # Update environment bounds if specified
        if "env_bounds" in stage_config:
            self.env_bounds = stage_config["env_bounds"]
            self.env_3d.bounds = self.env_bounds
            self.target_altitude = self.env_bounds[2] * 0.6

        # Update max steps
        if "max_steps" in stage_config:
            self.max_steps = stage_config["max_steps"]

        # Update payload configuration
        if "num_payloads" in stage_config:
            self.num_payloads = stage_config["num_payloads"]

        if "payload_weight_range" in stage_config:
            self.payload_weight_range = stage_config["payload_weight_range"]

        # Clear existing payloads and create new ones
        self.payload_manager.reset()
        for _ in range(self.num_payloads):
            payload = self.payload_manager.create_random_payload(
                env_bounds=np.array(self.env_bounds),
                min_weight=self.payload_weight_range[0],
                max_weight=self.payload_weight_range[1],
            )

        # Reset drone positions for new environment size
        for drone in self.drones:
            if hasattr(self.env_3d, "sample_random_position"):
                drone.position = self.env_3d.sample_random_position(min_height=2.0)
            else:
                # Fallback random positioning
                drone.position = np.array(
                    [
                        np.random.uniform(2, self.env_bounds[0] - 2),
                        np.random.uniform(2, self.env_bounds[1] - 2),
                        np.random.uniform(2, min(10, self.env_bounds[2] - 2)),
                    ]
                )
            drone.velocity = np.zeros(3)

        # Reset environment state
        self.current_step = 0
        self._reset_drone_stats()

    def _reset_drone_stats(self):
        """Reset drone statistics for new episode or stage."""
        self.drone_stats = {}
        for drone in self.drones:
            self.drone_stats[drone.id] = {
                "deliveries": 0,
                "attempts": 0,
                "success_rate": 0.0,
                "total_delivery_time": 0.0,
                "avg_delivery_time": 0.0,
                "current_pickup_time": None,
            }
