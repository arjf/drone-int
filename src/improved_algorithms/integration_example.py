"""
Enhanced environment integration with CT/DE-MAPPO and advanced behaviors.
This module provides the EnhancedPayloadDeliveryEnvironment that integrates
all the improved algorithms including hierarchical behaviors, RRT* planning,
and coordination messaging.
"""

import numpy as np
import logging
from typing import List, Dict, Tuple, Optional, Any

from ..environments.payload_delivery_env import PayloadDeliveryEnvironment
from ..core.drone import Drone
from ..core.payload import PayloadManager, PayloadStatus


class EnhancedPayloadDeliveryEnvironment(PayloadDeliveryEnvironment):
    """
    Enhanced version of PayloadDeliveryEnvironment using improved algorithms.
    Includes:
    - Enhanced drone behaviors with hierarchical decision making
    - RRT* path planning integration
    - Coordination messaging between drones
    - CT/DE-MAPPO compatibility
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
        enable_realtime_viz: bool = False,
        use_enhanced_behaviors: bool = True,
        coordination_enabled: bool = True,
        path_planner: str = "rrt-star",
        **kwargs,
    ):
        """
        Initialize enhanced environment with advanced capabilities.

        Args:
            enable_realtime_viz: Enable real-time visualization support
            use_enhanced_behaviors: Use hierarchical behavior system
            coordination_enabled: Enable drone coordination messaging
            path_planner: Path planning algorithm ("basic", "rrt-star", "ompl-rrt-star")
        """
        # Initialize parent environment
        super().__init__(
            num_drones=num_drones,
            env_bounds=env_bounds,
            max_steps=max_steps,
            num_payloads=num_payloads,
            payload_weight_range=payload_weight_range,
            max_payload_weight=max_payload_weight,
            altitude_constraint=altitude_constraint,
            altitude_weight=altitude_weight,
            pickup_radius=pickup_radius,
            drop_radius=drop_radius,
            pickup_threshold=pickup_threshold,
            drop_threshold=drop_threshold,
            auto_drop_prob=auto_drop_prob,
            force_scale=force_scale,
        )

        # Enhanced features
        self.enable_realtime_viz = enable_realtime_viz
        self.use_enhanced_behaviors = use_enhanced_behaviors
        self.coordination_enabled = coordination_enabled
        self.path_planner = path_planner

        # Coordination tracking
        self.coordination_requests = {}
        self.formation_groups = {}
        self.task_allocation = {}

        # Performance metrics
        self.coordination_events = 0
        self.planning_successes = 0
        self.planning_failures = 0
        self.behavior_switches = 0

        # Replace basic drones with enhanced drones if requested
        if self.use_enhanced_behaviors:
            self._upgrade_drones()

        logging.info(f"Enhanced environment initialized with {num_drones} drones")
        logging.info(f"Enhanced behaviors: {use_enhanced_behaviors}")
        logging.info(f"Coordination: {coordination_enabled}")
        logging.info(f"Path planner: {path_planner}")

    def _upgrade_drones(self):
        """Replace basic drones with enhanced behavior-enabled drones."""
        if not hasattr(self, "drones") or not self.drones:
            return

        enhanced_drones = []
        for i, old_drone in enumerate(self.drones):
            # Create enhanced drone with same properties
            enhanced_drone = Drone(
                position=old_drone.position.copy(),
                max_speed=old_drone.max_speed,
                max_acceleration=old_drone.max_acceleration,
                communication_range=old_drone.communication_range,
                max_payload_weight=getattr(old_drone, "max_payload_weight", 2.0),
            )

            # Copy existing state after creation
            enhanced_drone.velocity = old_drone.velocity.copy()
            enhanced_drone.id = (
                old_drone.id if hasattr(old_drone, "id") else f"drone_{i}"
            )

            # Enable enhanced features
            enhanced_drone.use_enhanced_behaviors = True
            enhanced_drone.use_rrt_planning = self.path_planner != "basic"
            enhanced_drone.coordination_enabled = self.coordination_enabled

            # Copy any existing state
            if hasattr(old_drone, "battery"):
                enhanced_drone.battery = old_drone.battery
            if hasattr(old_drone, "carrying_payload_ids"):
                enhanced_drone.carrying_payload_ids = (
                    old_drone.carrying_payload_ids.copy()
                )
            if hasattr(old_drone, "payload_attachment_positions"):
                enhanced_drone.payload_attachment_positions = (
                    old_drone.payload_attachment_positions.copy()
                )
            if hasattr(old_drone, "carrying_capacity_used"):
                enhanced_drone.carrying_capacity_used = old_drone.carrying_capacity_used

            enhanced_drones.append(enhanced_drone)

        self.drones = enhanced_drones
        logging.info(f"Upgraded {len(enhanced_drones)} drones with enhanced behaviors")

    def reset(self, seed: Optional[int] = None) -> np.ndarray:
        """Reset the environment with enhanced features."""
        obs = super().reset(seed=seed)

        # Reset enhanced tracking
        self.coordination_requests.clear()
        self.formation_groups.clear()
        self.task_allocation.clear()
        self.coordination_events = 0
        self.planning_successes = 0
        self.planning_failures = 0
        self.behavior_switches = 0

        # Upgrade drones if not done already
        if self.use_enhanced_behaviors:
            self._upgrade_drones()

        # Initialize drone behavior contexts
        self._initialize_behavior_contexts()

        return obs

    def _initialize_behavior_contexts(self):
        """Initialize behavior contexts for all enhanced drones."""
        for drone in self.drones:
            if hasattr(drone, "behavior_context"):
                drone.behavior_context.update(
                    {
                        "environment_bounds": self.env_bounds,
                        "max_steps": self.max_steps,
                        "coordination_enabled": self.coordination_enabled,
                        "path_planner": self.path_planner,
                    }
                )

    def step(self, actions: np.ndarray) -> Tuple[np.ndarray, float, bool, Dict]:
        """Enhanced step function with behavior management."""
        # Apply enhanced behaviors before standard step
        if self.use_enhanced_behaviors:
            self.apply_enhanced_swarm_behaviors()

        # Process coordination messages
        if self.coordination_enabled:
            self._process_coordination_messages()

        # Execute standard environment step
        obs, reward, done, info = super().step(actions)

        # Add enhanced metrics to info
        info.update(
            {
                "coordination_events": self.coordination_events,
                "planning_successes": self.planning_successes,
                "planning_failures": self.planning_failures,
                "behavior_switches": self.behavior_switches,
                "active_coordination_requests": len(self.coordination_requests),
                "formation_groups": len(self.formation_groups),
            }
        )

        return obs, reward, done, info

    def apply_enhanced_swarm_behaviors(self):
        """Apply enhanced swarm behaviors to all drones."""
        for drone in self.drones:
            if not drone.active or not hasattr(drone, "update_behavior"):
                continue

            # Create environment context for the drone
            environment_context = {
                "obstacles": self._get_obstacle_positions_for_drone(drone),
                "available_payloads": self._get_available_payloads(),
                "payloads": self.payload_manager.payloads,
                "other_drones": [d for d in self.drones if d.id != drone.id],
                "environment_bounds": self.env_bounds,
                "coordination_requests": self.coordination_requests,
                "formation_groups": self.formation_groups,
            }

            # Update drone's behavior context
            if hasattr(drone, "behavior_context"):
                drone.behavior_context.update(environment_context)

            # Update and execute behavior
            try:
                old_behavior = getattr(drone, "current_behavior", "unknown")
                drone.update_behavior(environment_context)
                new_behavior = getattr(drone, "current_behavior", "unknown")

                if old_behavior != new_behavior:
                    self.behavior_switches += 1

                # Execute the behavior
                if hasattr(drone, "execute_behavior"):
                    success = drone.execute_behavior()
                    if success and hasattr(drone, "rrt_planner"):
                        self.planning_successes += 1
                    elif not success:
                        self.planning_failures += 1

            except Exception as e:
                logging.warning(f"Behavior update failed for drone {drone.id}: {e}")

    def _process_coordination_messages(self):
        """Process coordination messages between drones."""
        # Collect all pending messages
        all_messages = []
        for drone in self.drones:
            if hasattr(drone, "pending_messages"):
                all_messages.extend(drone.pending_messages)
                drone.pending_messages.clear()

        # Process coordination requests
        for message in all_messages:
            if message.get("type") == "coordination_request":
                self._handle_coordination_request(message)
            elif message.get("type") == "formation_request":
                self._handle_formation_request(message)
            elif message.get("type") == "task_allocation":
                self._handle_task_allocation(message)

        self.coordination_events += len(all_messages)

    def _handle_coordination_request(self, message: Dict):
        """Handle coordination request between drones."""
        requester_id = message.get("sender_id")
        target_id = message.get("target_id")
        request_type = message.get("request_type", "assistance")

        if requester_id and target_id:
            self.coordination_requests[f"{requester_id}_{target_id}"] = {
                "type": request_type,
                "timestamp": self.current_step,
                "status": "pending",
                "details": message.get("details", {}),
            }

    def _handle_formation_request(self, message: Dict):
        """Handle formation request for group coordination."""
        group_id = message.get("group_id", f"group_{len(self.formation_groups)}")
        members = message.get("members", [])
        formation_type = message.get("formation_type", "line")

        if members:
            self.formation_groups[group_id] = {
                "members": members,
                "formation_type": formation_type,
                "leader": members[0] if members else None,
                "target": message.get("target"),
                "status": "active",
            }

    def _handle_task_allocation(self, message: Dict):
        """Handle task allocation messages."""
        task_id = message.get("task_id")
        assigned_drone = message.get("assigned_drone")
        task_type = message.get("task_type")

        if task_id and assigned_drone:
            self.task_allocation[task_id] = {
                "assigned_drone": assigned_drone,
                "task_type": task_type,
                "status": "assigned",
                "timestamp": self.current_step,
            }

    def _get_obstacle_positions_for_drone(self, drone) -> List[np.ndarray]:
        """Get obstacle positions visible to a specific drone."""
        obstacles = []

        # Add environment boundaries as obstacles
        bounds = self.env_bounds
        wall_thickness = 2.0

        # Check if drone is near boundaries and add relevant walls
        drone_pos = drone.position
        vision_range = getattr(drone, "vision_range", 15.0)

        # Left wall
        if drone_pos[0] < vision_range:
            obstacles.append(np.array([-wall_thickness, drone_pos[1], drone_pos[2]]))

        # Right wall
        if drone_pos[0] > bounds[0] - vision_range:
            obstacles.append(
                np.array([bounds[0] + wall_thickness, drone_pos[1], drone_pos[2]])
            )

        # Front wall
        if drone_pos[1] < vision_range:
            obstacles.append(np.array([drone_pos[0], -wall_thickness, drone_pos[2]]))

        # Back wall
        if drone_pos[1] > bounds[1] - vision_range:
            obstacles.append(
                np.array([drone_pos[0], bounds[1] + wall_thickness, drone_pos[2]])
            )

        # Ground
        if drone_pos[2] < vision_range:
            obstacles.append(np.array([drone_pos[0], drone_pos[1], -wall_thickness]))

        # Ceiling
        if drone_pos[2] > bounds[2] - vision_range:
            obstacles.append(
                np.array([drone_pos[0], drone_pos[1], bounds[2] + wall_thickness])
            )

        # Add other drones as dynamic obstacles
        for other_drone in self.drones:
            if other_drone.id != drone.id and other_drone.active:
                distance = np.linalg.norm(drone_pos - other_drone.position)
                if distance < vision_range:
                    obstacles.append(other_drone.position.copy())

        return obstacles

    def _get_available_payloads(self) -> List[Dict]:
        """Get list of available payloads for pickup."""
        available = []
        for payload in self.payload_manager.payloads:
            if payload.status == PayloadStatus.WAITING:
                available.append(
                    {
                        "id": payload.id,
                        "position": payload.pickup_position.copy(),
                        "weight": payload.weight,
                        "destination": payload.delivery_position.copy(),
                        "priority": getattr(payload, "priority", 1.0),
                    }
                )
        return available

    def _create_environment_info_for_drone(self, drone) -> Dict:
        """Create comprehensive environment information for a specific drone."""
        return {
            "all_drones": self.drones,
            "obstacles": self._get_obstacle_positions_for_drone(drone),
            "available_payloads": self._get_available_payloads(),
            "payloads": self.payload_manager.payloads,
            "environment_bounds": self.env_bounds,
            "current_step": self.current_step,
            "max_steps": self.max_steps,
            "coordination_requests": self.coordination_requests,
            "formation_groups": self.formation_groups,
            "task_allocation": self.task_allocation,
        }

    def get_coordination_metrics(self) -> Dict:
        """Get coordination performance metrics."""
        return {
            "total_coordination_events": self.coordination_events,
            "active_requests": len(self.coordination_requests),
            "formation_groups": len(self.formation_groups),
            "task_allocations": len(self.task_allocation),
            "planning_success_rate": (
                self.planning_successes
                / max(1, self.planning_successes + self.planning_failures)
            ),
            "behavior_switches": self.behavior_switches,
        }

    def get_enhanced_observation(self) -> np.ndarray:
        """Get enhanced observation including coordination state."""
        # Call parent method to get the standard numpy array observation
        return super().get_enhanced_observation()

    def reconfigure(self, stage_config: Dict):
        """Reconfigure enhanced environment for curriculum learning stage."""
        # Call parent reconfigure first
        super().reconfigure(stage_config)

        # Enhanced-specific reconfiguration
        if "coordination_complexity" in stage_config:
            complexity = stage_config["coordination_complexity"]
            if complexity == "low":
                self.coordination_enabled = True
                # Limit coordination range
                for drone in self.drones:
                    if hasattr(drone, "communication_range"):
                        drone.communication_range = min(drone.communication_range, 10.0)
            elif complexity == "medium":
                self.coordination_enabled = True
                # Normal coordination range
                for drone in self.drones:
                    if hasattr(drone, "communication_range"):
                        drone.communication_range = min(drone.communication_range, 15.0)
            elif complexity in ["high", "expert"]:
                self.coordination_enabled = True
                # Extended coordination range
                for drone in self.drones:
                    if hasattr(drone, "communication_range"):
                        drone.communication_range = min(drone.communication_range, 20.0)

        # Reset enhanced tracking for new stage
        self.coordination_requests.clear()
        self.formation_groups.clear()
        self.task_allocation.clear()
        self.coordination_events = 0
        self.planning_successes = 0
        self.planning_failures = 0
        self.behavior_switches = 0

        # Re-upgrade drones if needed
        if self.use_enhanced_behaviors:
            self._upgrade_drones()
            self._initialize_behavior_contexts()

        logging.info(
            f"Enhanced environment reconfigured for stage: {stage_config.get('name', 'unknown')}"
        )

    def render_enhanced_info(self) -> str:
        """Render enhanced environment information for debugging."""
        info = []
        info.append(f"=== Enhanced Environment Status ===")
        info.append(f"Step: {self.current_step}/{self.max_steps}")
        info.append(f"Active Drones: {sum(1 for d in self.drones if d.active)}")
        info.append(f"Available Payloads: {len(self._get_available_payloads())}")

        # Coordination info
        info.append(f"\n--- Coordination ---")
        info.append(f"Active Requests: {len(self.coordination_requests)}")
        info.append(f"Formation Groups: {len(self.formation_groups)}")
        info.append(f"Task Allocations: {len(self.task_allocation)}")

        # Performance metrics
        metrics = self.get_coordination_metrics()
        info.append(f"\n--- Performance ---")
        info.append(f"Coordination Events: {metrics['total_coordination_events']}")
        info.append(f"Planning Success Rate: {metrics['planning_success_rate']:.2%}")
        info.append(f"Behavior Switches: {metrics['behavior_switches']}")

        return "\n".join(info)


def create_enhanced_environment(**kwargs) -> EnhancedPayloadDeliveryEnvironment:
    """
    Factory function to create an enhanced payload delivery environment.

    Usage:
        env = create_enhanced_environment(
            num_drones=6,
            num_payloads=3,
            max_steps=2000,
            use_enhanced_behaviors=True,
            coordination_enabled=True,
            path_planner="rrt-star"
        )
    """
    return EnhancedPayloadDeliveryEnvironment(**kwargs)


# Example usage and testing
if __name__ == "__main__":
    # Basic enhanced environment test
    env = create_enhanced_environment(
        num_drones=4,
        num_payloads=2,
        max_steps=1000,
        use_enhanced_behaviors=True,
        coordination_enabled=True,
        path_planner="rrt-star",
    )

    print("Enhanced environment created successfully!")
    print(f"Environment type: {type(env).__name__}")

    # Test reset
    obs = env.reset()
    print(f"Initial observation shape: {obs.shape}")

    # Test a few steps
    for i in range(5):
        actions = np.random.randn(env.num_drones, 3) * 0.5
        obs, reward, done, info = env.step(actions)
        print(f"Step {i + 1}: Reward={reward:.3f}, Done={done}")
        print(f"  Enhanced metrics: {info.get('coordination_events', 0)} coord events")

        if done:
            break

    print("\nFinal enhanced info:")
    print(env.render_enhanced_info())
