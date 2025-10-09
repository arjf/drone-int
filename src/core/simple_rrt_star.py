"""
Simple RRT* path planning implementation for drone navigation.

This module provides a basic but functional RRT* implementation that integrates
directly with the enhanced drone system without external dependencies.
"""

import numpy as np
import time
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass
import math
import random


@dataclass
class RRTNode:
    """Node in the RRT* tree."""

    position: np.ndarray
    parent: Optional["RRTNode"] = None
    cost: float = 0.0
    children: List["RRTNode"] = None

    def __post_init__(self):
        if self.children is None:
            self.children = []


@dataclass
class PlanningParams:
    """Parameters for RRT* planning."""

    max_iterations: int = 1000
    step_size: float = 5.0
    goal_bias: float = 0.1
    rewire_radius: float = 10.0
    goal_tolerance: float = 2.0
    max_planning_time: float = 2.0


class SimpleRRTStar:
    """Simple RRT* path planner for drone navigation."""

    def __init__(self, bounds: Tuple[np.ndarray, np.ndarray]):
        """
        Initialize RRT* planner.

        Args:
            bounds: (min_bounds, max_bounds) for the planning space
        """
        self.min_bounds = bounds[0]
        self.max_bounds = bounds[1]
        self.dimensions = len(self.min_bounds)

        # Planning statistics
        self.stats = {
            "plans_attempted": 0,
            "plans_successful": 0,
            "average_nodes": 0,
            "average_time": 0.0,
        }

    def plan_path(
        self,
        start: np.ndarray,
        goal: np.ndarray,
        obstacles: List[Any] = None,
        params: Optional[PlanningParams] = None,
    ) -> Tuple[bool, List[np.ndarray], float]:
        """
        Plan path from start to goal using RRT*.

        Args:
            start: Start position
            goal: Goal position
            obstacles: List of obstacles (optional)
            params: Planning parameters (optional)

        Returns:
            (success, path, cost) tuple
        """
        start_time = time.time()

        if params is None:
            params = PlanningParams()

        obstacles = obstacles or []

        # Initialize tree with start node
        start_node = RRTNode(position=start.copy())
        nodes = [start_node]

        # Track best solution
        best_goal_node = None
        best_cost = float("inf")

        self.stats["plans_attempted"] += 1

        for iteration in range(params.max_iterations):
            # Check time limit
            if time.time() - start_time > params.max_planning_time:
                break

            # Sample random point
            if random.random() < params.goal_bias:
                sample = goal.copy()
            else:
                sample = self._sample_random_point()

            # Find nearest node
            nearest_node = self._find_nearest_node(nodes, sample)

            # Extend towards sample
            new_position = self._extend_towards(
                nearest_node.position, sample, params.step_size
            )

            # Check if new position is valid
            if not self._is_position_valid(new_position, obstacles):
                continue

            # Find nearby nodes for rewiring
            nearby_nodes = self._find_nearby_nodes(
                nodes, new_position, params.rewire_radius
            )

            # Choose parent with minimum cost
            best_parent = nearest_node
            min_cost = nearest_node.cost + np.linalg.norm(
                new_position - nearest_node.position
            )

            for node in nearby_nodes:
                edge_cost = np.linalg.norm(new_position - node.position)
                potential_cost = node.cost + edge_cost

                if potential_cost < min_cost and self._is_path_clear(
                    node.position, new_position, obstacles
                ):
                    best_parent = node
                    min_cost = potential_cost

            # Create new node
            new_node = RRTNode(position=new_position, parent=best_parent, cost=min_cost)

            best_parent.children.append(new_node)
            nodes.append(new_node)

            # Rewire nearby nodes
            for node in nearby_nodes:
                if node == best_parent:
                    continue

                edge_cost = np.linalg.norm(node.position - new_position)
                new_cost = new_node.cost + edge_cost

                if new_cost < node.cost and self._is_path_clear(
                    new_position, node.position, obstacles
                ):
                    # Remove from old parent
                    if node.parent:
                        node.parent.children.remove(node)

                    # Set new parent
                    node.parent = new_node
                    node.cost = new_cost
                    new_node.children.append(node)

                    # Update costs of descendants
                    self._update_descendant_costs(node)

            # Check if goal is reached
            distance_to_goal = np.linalg.norm(new_position - goal)
            if distance_to_goal <= params.goal_tolerance:
                if self._is_path_clear(new_position, goal, obstacles):
                    # Create goal node
                    goal_node = RRTNode(
                        position=goal.copy(),
                        parent=new_node,
                        cost=new_node.cost + distance_to_goal,
                    )

                    if goal_node.cost < best_cost:
                        best_goal_node = goal_node
                        best_cost = goal_node.cost

        # Reconstruct path if solution found
        if best_goal_node:
            path = self._reconstruct_path(best_goal_node)
            path = self._smooth_path(path, obstacles)

            self.stats["plans_successful"] += 1
            planning_time = time.time() - start_time

            # Update statistics
            self._update_statistics(len(nodes), planning_time)

            return True, path, best_cost
        else:
            planning_time = time.time() - start_time
            self._update_statistics(len(nodes), planning_time)
            return False, [], float("inf")

    def _sample_random_point(self) -> np.ndarray:
        """Sample a random point in the configuration space."""
        return np.random.uniform(self.min_bounds, self.max_bounds)

    def _find_nearest_node(self, nodes: List[RRTNode], point: np.ndarray) -> RRTNode:
        """Find the nearest node to a given point."""
        min_distance = float("inf")
        nearest = nodes[0]

        for node in nodes:
            distance = np.linalg.norm(node.position - point)
            if distance < min_distance:
                min_distance = distance
                nearest = node

        return nearest

    def _extend_towards(
        self, from_pos: np.ndarray, to_pos: np.ndarray, step_size: float
    ) -> np.ndarray:
        """Extend from one position towards another with maximum step size."""
        direction = to_pos - from_pos
        distance = np.linalg.norm(direction)

        if distance <= step_size:
            return to_pos.copy()
        else:
            unit_direction = direction / distance
            return from_pos + unit_direction * step_size

    def _find_nearby_nodes(
        self, nodes: List[RRTNode], point: np.ndarray, radius: float
    ) -> List[RRTNode]:
        """Find all nodes within a given radius of a point."""
        nearby = []
        for node in nodes:
            if np.linalg.norm(node.position - point) <= radius:
                nearby.append(node)
        return nearby

    def _is_position_valid(self, position: np.ndarray, obstacles: List[Any]) -> bool:
        """Check if a position is valid (within bounds and obstacle-free)."""
        # Check bounds
        if not np.all(position >= self.min_bounds) or not np.all(
            position <= self.max_bounds
        ):
            return False

        # Check obstacles
        for obstacle in obstacles:
            if hasattr(obstacle, "center") and hasattr(obstacle, "radius"):
                distance = np.linalg.norm(position - obstacle.center)
                if distance <= obstacle.radius + 1.0:  # Safety margin
                    return False
            elif isinstance(obstacle, np.ndarray):
                distance = np.linalg.norm(position - obstacle)
                if distance <= 2.0:  # Safety margin for point obstacles
                    return False

        return True

    def _is_path_clear(
        self, start: np.ndarray, end: np.ndarray, obstacles: List[Any]
    ) -> bool:
        """Check if the straight line path between two points is obstacle-free."""
        direction = end - start
        distance = np.linalg.norm(direction)

        if distance == 0:
            return True

        # Sample points along the path
        num_samples = max(10, int(distance))
        for i in range(num_samples + 1):
            t = i / num_samples
            point = start + direction * t

            if not self._is_position_valid(point, obstacles):
                return False

        return True

    def _update_descendant_costs(self, node: RRTNode):
        """Update costs of all descendant nodes after rewiring."""
        for child in node.children:
            old_cost = child.cost
            new_cost = node.cost + np.linalg.norm(child.position - node.position)

            if new_cost < old_cost:
                child.cost = new_cost
                self._update_descendant_costs(child)

    def _reconstruct_path(self, goal_node: RRTNode) -> List[np.ndarray]:
        """Reconstruct path from goal node to start."""
        path = []
        current = goal_node

        while current is not None:
            path.append(current.position.copy())
            current = current.parent

        path.reverse()
        return path

    def _smooth_path(
        self, path: List[np.ndarray], obstacles: List[Any]
    ) -> List[np.ndarray]:
        """Smooth the path by removing unnecessary waypoints."""
        if len(path) <= 2:
            return path

        smoothed = [path[0]]
        i = 0

        while i < len(path) - 1:
            # Try to find the farthest point we can reach directly
            farthest = i + 1

            for j in range(i + 2, len(path)):
                if self._is_path_clear(path[i], path[j], obstacles):
                    farthest = j
                else:
                    break

            smoothed.append(path[farthest])
            i = farthest

        return smoothed

    def _update_statistics(self, num_nodes: int, planning_time: float):
        """Update planning statistics."""
        n = self.stats["plans_attempted"]

        # Update average nodes
        self.stats["average_nodes"] = (
            (self.stats["average_nodes"] * (n - 1)) + num_nodes
        ) / n

        # Update average time
        self.stats["average_time"] = (
            (self.stats["average_time"] * (n - 1)) + planning_time
        ) / n

    def get_statistics(self) -> Dict[str, Any]:
        """Get planning statistics."""
        success_rate = 0.0
        if self.stats["plans_attempted"] > 0:
            success_rate = (
                self.stats["plans_successful"] / self.stats["plans_attempted"]
            )

        return {**self.stats, "success_rate": success_rate}


class DroneRRTStarPlanner:
    """RRT* planner specifically designed for drone navigation."""

    def __init__(self, environment_bounds: Tuple[float, float, float]):
        """
        Initialize drone RRT* planner.

        Args:
            environment_bounds: (width, height, max_altitude) of environment
        """
        min_bounds = np.array([0, 0, 1])  # Minimum altitude of 1m
        max_bounds = np.array(
            [environment_bounds[0], environment_bounds[1], environment_bounds[2]]
        )

        self.planner = SimpleRRTStar((min_bounds, max_bounds))

        # Drone-specific parameters
        self.default_params = PlanningParams(
            max_iterations=500,
            step_size=8.0,
            goal_bias=0.15,
            rewire_radius=12.0,
            goal_tolerance=3.0,
            max_planning_time=1.5,
        )

    def plan_drone_path(
        self,
        start: np.ndarray,
        goal: np.ndarray,
        other_drones: List[Any] = None,
        static_obstacles: List[Any] = None,
        urgency: float = 1.0,
    ) -> Tuple[bool, List[np.ndarray], float]:
        """
        Plan path for drone with consideration for other drones and urgency.

        Args:
            start: Start position
            goal: Goal position
            other_drones: List of other drone positions
            static_obstacles: List of static obstacles
            urgency: Urgency factor (0.0 to 2.0, affects planning parameters)

        Returns:
            (success, path, cost) tuple
        """
        # Create combined obstacle list
        obstacles = []

        if static_obstacles:
            obstacles.extend(static_obstacles)

        # Add other drones as dynamic obstacles
        if other_drones:
            for drone in other_drones:
                if hasattr(drone, "position"):
                    # Create obstacle with drone position and safety radius
                    class DroneObstacle:
                        def __init__(self, pos):
                            self.center = pos.copy()
                            self.radius = 2.0  # Safety radius around drones

                    obstacles.append(DroneObstacle(drone.position))

        # Adjust parameters based on urgency
        params = PlanningParams(
            max_iterations=int(self.default_params.max_iterations * urgency),
            step_size=self.default_params.step_size * (0.5 + 0.5 * urgency),
            goal_bias=min(0.3, self.default_params.goal_bias * urgency),
            rewire_radius=self.default_params.rewire_radius,
            goal_tolerance=self.default_params.goal_tolerance,
            max_planning_time=self.default_params.max_planning_time / urgency,
        )

        return self.planner.plan_path(start, goal, obstacles, params)

    def get_quick_path(self, start: np.ndarray, goal: np.ndarray) -> List[np.ndarray]:
        """Get a quick path for immediate use (less optimal but faster)."""
        quick_params = PlanningParams(
            max_iterations=100,
            step_size=10.0,
            goal_bias=0.3,
            rewire_radius=8.0,
            goal_tolerance=5.0,
            max_planning_time=0.5,
        )

        success, path, _ = self.planner.plan_path(start, goal, [], quick_params)

        if success:
            return path
        else:
            # Fallback: direct path
            return [start.copy(), goal.copy()]

    def get_statistics(self) -> Dict[str, Any]:
        """Get planner statistics."""
        return self.planner.get_statistics()


# Example usage and testing
def test_rrt_star():
    """Test the RRT* planner with a simple scenario."""
    bounds = (50.0, 50.0, 20.0)
    planner = DroneRRTStarPlanner(bounds)

    start = np.array([5, 5, 5])
    goal = np.array([45, 45, 10])

    # Add some obstacles
    obstacles = [
        type("Obstacle", (), {"center": np.array([25, 25, 8]), "radius": 5.0})(),
        type("Obstacle", (), {"center": np.array([35, 15, 6]), "radius": 3.0})(),
    ]

    print("Testing RRT* path planner...")
    success, path, cost = planner.plan_drone_path(
        start, goal, static_obstacles=obstacles
    )

    if success:
        print(f"Path found with {len(path)} waypoints, cost: {cost:.2f}")
        print(f"Start: {start}")
        print(f"Goal: {goal}")
        print(f"Waypoints: {len(path)}")
    else:
        print("No path found")

    print(f"Statistics: {planner.get_statistics()}")


if __name__ == "__main__":
    test_rrt_star()
