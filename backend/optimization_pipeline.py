"""
optimization_pipeline.py - Three-stage optimization pipeline
1. Geospatial Transformation (pyproj): Convert lat/lon to metric x/y coordinates
2. Task Allocation (PyGAD): Genetic Algorithm to assign tasks to agents
3. Pathfinding (pyswarms): Particle Swarm Optimization for collision-free paths
"""

import numpy as np
import logging
from typing import List, Dict, Tuple
from pyproj import Transformer
import pygad
import pyswarms as ps

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def run_blocking_optimization_pipeline(
    agent_pins: List[Dict], task_pins: List[Dict], obstacle_pins: List[Dict]
) -> Dict:
    """
    Main synchronous optimization pipeline - runs in thread pool

    Args:
        agent_pins: List of {"lat": float, "lon": float} for drone depot/agents
        task_pins: List of {"lat": float, "lon": float} for task locations
        obstacle_pins: List of {"lat": float, "lon": float, "radius": float} for obstacles

    Returns:
        Dict with format:
        {
            "paths": [
                {
                    "agent_id": int,
                    "task_id": int,
                    "path": [[x, y, z], ...]
                },
                ...
            ]
        }
    """
    logger.info("=== STAGE 1: GEOSPATIAL TRANSFORMATION ===")

    # Transform all coordinates from lat/lon to metric x/y
    agents_metric, tasks_metric, obstacles_metric = transform_coordinates(
        agent_pins, task_pins, obstacle_pins
    )

    logger.info(
        f"Transformed {len(agents_metric)} agents, {len(tasks_metric)} tasks, {len(obstacles_metric)} obstacles to metric coordinates"
    )

    logger.info("=== STAGE 2: TASK ALLOCATION (PyGAD) ===")

    # Use Genetic Algorithm to assign tasks to agents
    best_assignment = allocate_tasks_with_ga(agents_metric, tasks_metric)

    logger.info(f"GA completed. Best assignment: {best_assignment}")

    logger.info("=== STAGE 3: PATHFINDING (pyswarms) ===")

    # Use Particle Swarm Optimization to find paths for each agent-task pair
    # Enable round trip so drones return to depot after delivery
    final_paths = find_paths_with_pso(
        agents_metric, tasks_metric, obstacles_metric, best_assignment, round_trip=True
    )

    logger.info(f"PSO completed. Generated {len(final_paths)} paths")

    return {"paths": final_paths}


def transform_coordinates(
    agent_pins: List[Dict], task_pins: List[Dict], obstacle_pins: List[Dict]
) -> Tuple[List[Tuple], List[Tuple], List[Dict]]:
    """
    Stage 1: Transform lat/lon coordinates to metric x/y using pyproj

    Uses UTM projection for accurate distance calculations
    """
    # Calculate centroid to determine appropriate UTM zone
    all_lats = [p["lat"] for p in agent_pins + task_pins + obstacle_pins]
    all_lons = [p["lon"] for p in agent_pins + task_pins + obstacle_pins]

    center_lat = np.mean(all_lats)
    center_lon = np.mean(all_lons)

    # Calculate UTM zone
    utm_zone = int((center_lon + 180) / 6) + 1
    hemisphere = "north" if center_lat >= 0 else "south"

    # Create transformer from WGS84 (lat/lon) to UTM
    # EPSG:4326 is WGS84, UTM zones are 326XX (north) or 327XX (south)
    utm_epsg = f"326{utm_zone:02d}" if hemisphere == "north" else f"327{utm_zone:02d}"

    logger.info(f"Using UTM zone {utm_zone}{hemisphere[0].upper()} (EPSG:{utm_epsg})")

    transformer = Transformer.from_crs("EPSG:4326", f"EPSG:{utm_epsg}", always_xy=True)

    # Transform agents
    agents_metric = []
    for agent in agent_pins:
        x, y = transformer.transform(agent["lon"], agent["lat"])
        agents_metric.append((x, y))

    # Transform tasks
    tasks_metric = []
    for task in task_pins:
        x, y = transformer.transform(task["lon"], task["lat"])
        tasks_metric.append((x, y))

    # Transform obstacles
    obstacles_metric = []
    for obstacle in obstacle_pins:
        x, y = transformer.transform(obstacle["lon"], obstacle["lat"])
        obstacles_metric.append(
            {
                "x": x,
                "y": y,
                "radius": obstacle.get("radius", 50.0),  # Default 50m radius
            }
        )

    return agents_metric, tasks_metric, obstacles_metric


def allocate_tasks_with_ga(
    agents_metric: List[Tuple], tasks_metric: List[Tuple]
) -> List[int]:
    """
    Stage 2: Use Genetic Algorithm to optimally assign tasks to agents

    Returns:
        List where index = task_id, value = agent_id
    """
    num_agents = len(agents_metric)
    num_tasks = len(tasks_metric)

    logger.info(f"Running GA with {num_agents} agents and {num_tasks} tasks")

    # Calculate distance matrix
    distance_matrix = np.zeros((num_agents, num_tasks))
    for i, agent in enumerate(agents_metric):
        for j, task in enumerate(tasks_metric):
            distance_matrix[i, j] = np.sqrt(
                (agent[0] - task[0]) ** 2 + (agent[1] - task[1]) ** 2
            )

    logger.info(f"Distance matrix shape: {distance_matrix.shape}")
    logger.info(
        f"Distance range: {distance_matrix.min():.2f}m to {distance_matrix.max():.2f}m"
    )

    # Define fitness function for PyGAD
    def fitness_func(ga_instance, solution, solution_idx):
        """
        Fitness function: minimize total travel distance
        solution[i] = agent_id for task i
        """
        total_distance = 0.0
        for task_id, agent_id in enumerate(solution):
            agent_id = int(agent_id)
            total_distance += distance_matrix[agent_id, task_id]

        # Fitness is inverse of distance (higher is better)
        fitness = 1.0 / (total_distance + 1e-6)
        return fitness

    # Configure PyGAD
    # gene_space: each task can be assigned to any agent
    gene_space = [list(range(num_agents)) for _ in range(num_tasks)]

    ga_instance = pygad.GA(
        num_generations=50,  # Reduced for demo speed
        num_parents_mating=10,
        fitness_func=fitness_func,
        sol_per_pop=30,  # Population size
        num_genes=num_tasks,
        gene_type=int,
        gene_space=gene_space,
        parent_selection_type="sss",  # Steady state selection
        keep_parents=5,
        crossover_type="single_point",
        mutation_type="random",
        mutation_percent_genes=10,
        suppress_warnings=True,
    )

    # Run the GA
    logger.info("Starting GA optimization...")
    ga_instance.run()

    # Get best solution
    solution, solution_fitness, _ = ga_instance.best_solution()
    best_assignment = [int(agent_id) for agent_id in solution]

    # Calculate total distance for logging
    total_distance = sum(
        distance_matrix[agent_id, task_id]
        for task_id, agent_id in enumerate(best_assignment)
    )

    logger.info(f"GA best fitness: {solution_fitness:.6f}")
    logger.info(f"Total assigned distance: {total_distance:.2f}m")

    return best_assignment


def find_paths_with_pso(
    agents_metric: List[Tuple],
    tasks_metric: List[Tuple],
    obstacles_metric: List[Dict],
    assignment: List[int],
    round_trip: bool = False,
) -> List[Dict]:
    """
    Stage 3: Use Particle Swarm Optimization to find collision-free paths

    For each agent-task pair, find optimal waypoints avoiding obstacles
    """
    final_paths = []

    # Number of waypoints per path (excluding start and goal)
    n_waypoints = 8

    for task_id, agent_id in enumerate(assignment):
        logger.info(f"Finding path for Agent {agent_id} -> Task {task_id}")

        start_point = agents_metric[agent_id]
        goal_point = tasks_metric[task_id]

        # Define PSO objective function
        def pso_objective_func(particles):
            """
            Objective: minimize path length + obstacle penalty
            particles shape: (n_particles, n_dimensions)
            n_dimensions = n_waypoints * 2 (x, y for each waypoint)
            """
            n_particles = particles.shape[0]
            costs = np.zeros(n_particles)

            for p_idx in range(n_particles):
                # Reshape particle into waypoints
                waypoints = particles[p_idx].reshape(n_waypoints, 2)

                # Full path: start -> waypoints -> goal
                full_path = np.vstack([start_point, waypoints, goal_point])

                # Calculate path length
                path_length = 0.0
                for i in range(len(full_path) - 1):
                    segment_length = np.sqrt(
                        (full_path[i + 1][0] - full_path[i][0]) ** 2
                        + (full_path[i + 1][1] - full_path[i][1]) ** 2
                    )
                    path_length += segment_length

                # Calculate obstacle penalty
                obstacle_penalty = 0.0
                for i in range(len(full_path) - 1):
                    p1 = full_path[i]
                    p2 = full_path[i + 1]

                    for obstacle in obstacles_metric:
                        obs_center = np.array([obstacle["x"], obstacle["y"]])
                        obs_radius = obstacle["radius"]

                        # Check if line segment intersects obstacle
                        if line_circle_intersection(p1, p2, obs_center, obs_radius):
                            obstacle_penalty += 10000.0  # Massive penalty

                costs[p_idx] = path_length + obstacle_penalty

            return costs

        # Initialize PSO bounds based on start and goal
        min_x = min(start_point[0], goal_point[0]) - 500
        max_x = max(start_point[0], goal_point[0]) + 500
        min_y = min(start_point[1], goal_point[1]) - 500
        max_y = max(start_point[1], goal_point[1]) + 500

        # Bounds for all waypoints
        bounds = (
            np.array([min_x, min_y] * n_waypoints),  # Lower bounds
            np.array([max_x, max_y] * n_waypoints),  # Upper bounds
        )

        # Configure PSO
        options = {"c1": 0.5, "c2": 0.3, "w": 0.9}  # Cognitive, social, inertia

        optimizer = ps.single.GlobalBestPSO(
            n_particles=30,  # Reduced for demo speed
            dimensions=n_waypoints * 2,
            options=options,
            bounds=bounds,
        )

        # Run PSO
        try:
            cost, best_pos = optimizer.optimize(pso_objective_func, iters=50)
            logger.info(f"  PSO cost: {cost:.2f}")

            # Reshape best position into waypoints
            waypoints = best_pos.reshape(n_waypoints, 2)

            # Build full path with altitude (z = 50m for visualization)
            path_3d = [[start_point[0], start_point[1], 0]]  # Start at ground

            # Waypoints at flight altitude
            for wp in waypoints:
                path_3d.append([wp[0], wp[1], 50])

            # Goal at ground level
            path_3d.append([goal_point[0], goal_point[1], 0])

            # If round trip, add return path to depot
            if round_trip:
                # Return waypoints (reverse order)
                for wp in reversed(waypoints):
                    path_3d.append([wp[0], wp[1], 50])
                # Return to start (depot) at ground level
                path_3d.append([start_point[0], start_point[1], 0])

            final_paths.append(
                {"agent_id": agent_id, "task_id": task_id, "path": path_3d}
            )

        except Exception as e:
            logger.error(
                f"  PSO failed for Agent {agent_id} -> Task {task_id}: {str(e)}"
            )
            # Fallback: direct path
            path_3d = [
                [start_point[0], start_point[1], 0],
                [goal_point[0], goal_point[1], 50],
                [goal_point[0], goal_point[1], 0],
            ]
            # If round trip, add return to depot
            if round_trip:
                path_3d.extend(
                    [
                        [goal_point[0], goal_point[1], 50],
                        [start_point[0], start_point[1], 0],
                    ]
                )
            final_paths.append(
                {"agent_id": agent_id, "task_id": task_id, "path": path_3d}
            )

    return final_paths


def line_circle_intersection(p1, p2, circle_center, circle_radius):
    """
    Check if line segment from p1 to p2 intersects with circle

    Args:
        p1, p2: Line segment endpoints as arrays [x, y]
        circle_center: Circle center as array [x, y]
        circle_radius: Circle radius

    Returns:
        True if intersection exists, False otherwise
    """
    # Convert to numpy arrays
    p1 = np.array(p1)
    p2 = np.array(p2)
    circle_center = np.array(circle_center)

    # Vector from p1 to p2
    d = p2 - p1
    # Vector from p1 to circle center
    f = p1 - circle_center

    # Quadratic equation coefficients for intersection
    a = np.dot(d, d)
    b = 2 * np.dot(f, d)
    c = np.dot(f, f) - circle_radius**2

    discriminant = b**2 - 4 * a * c

    # No intersection if discriminant is negative
    if discriminant < 0:
        return False

    # Calculate intersection parameters
    discriminant = np.sqrt(discriminant)
    t1 = (-b - discriminant) / (2 * a)
    t2 = (-b + discriminant) / (2 * a)

    # Check if intersection is within line segment (0 <= t <= 1)
    if (0 <= t1 <= 1) or (0 <= t2 <= 1):
        return True

    # Check if line segment is completely inside circle
    if t1 < 0 and t2 > 1:
        return True

    return False
