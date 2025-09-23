import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from mpl_toolkits.mplot3d import Axes3D
from typing import List, Optional, TYPE_CHECKING
from .drone import Drone
from .environment import Environment3D

if TYPE_CHECKING:
    from ..environments.swarm_environment import SwarmEnvironment

class SwarmVisualizer:
    """
    3D visualization for drone swarm simulation using matplotlib.
    """
    
    def __init__(self, swarm_env: 'SwarmEnvironment', update_interval: int = 50):
        """
        Initialize the visualizer.
        
        Args:
            swarm_env: The swarm environment to visualize
            update_interval: Animation update interval in milliseconds
        """
        self.swarm_env = swarm_env
        self.update_interval = update_interval
        
        # Setup the 3D plot
        self.fig = plt.figure(figsize=(12, 9))
        self.ax = self.fig.add_subplot(111, projection='3d')
        
        # Plot elements
        self.drone_points = None
        self.drone_trails = []
        self.target_points = None
        self.obstacle_patches = []
        
        # Trail history
        self.trail_length = 50
        self.position_history = [[] for _ in range(swarm_env.num_drones)]
        
        # Animation
        self.animation = None
        self.is_running = False
        
        self.setup_plot()
    
    def setup_plot(self):
        """Setup the 3D plot with initial elements."""
        # Set plot bounds
        bounds = self.swarm_env.env_3d.bounds
        self.ax.set_xlim(0, bounds[0])
        self.ax.set_ylim(0, bounds[1])
        self.ax.set_zlim(0, bounds[2])
        
        # Labels and title
        self.ax.set_xlabel('X (m)')
        self.ax.set_ylabel('Y (m)')
        self.ax.set_zlabel('Z (m)')
        self.ax.set_title('Drone Swarm Simulation')
        
        # Initialize drone points
        positions = np.array([drone.position for drone in self.swarm_env.drones])
        self.drone_points = self.ax.scatter(
            positions[:, 0], positions[:, 1], positions[:, 2],
            c=['red' if drone.active else 'gray' for drone in self.swarm_env.drones],
            s=100, alpha=0.8, label='Drones'
        )
        
        # Initialize trails
        self.drone_trails = []
        colors = plt.cm.tab10(np.linspace(0, 1, self.swarm_env.num_drones))
        for i in range(self.swarm_env.num_drones):
            trail, = self.ax.plot([], [], [], '-', alpha=0.3, color=colors[i], linewidth=1)
            self.drone_trails.append(trail)
        
        # Draw environment boundaries
        self.draw_boundaries()
        
        # Draw obstacles
        self.draw_obstacles()
        
        # Draw targets
        self.draw_targets()
        
        # Add legend
        self.ax.legend()
        
        # Add text for metrics
        self.metrics_text = self.fig.text(0.02, 0.95, '', fontsize=10, verticalalignment='top')
    
    def draw_boundaries(self):
        """Draw environment boundaries as wireframe."""
        bounds = self.swarm_env.env_3d.bounds
        
        # Define the 8 corners of the bounding box
        corners = np.array([
            [0, 0, 0], [bounds[0], 0, 0], [bounds[0], bounds[1], 0], [0, bounds[1], 0],
            [0, 0, bounds[2]], [bounds[0], 0, bounds[2]], [bounds[0], bounds[1], bounds[2]], [0, bounds[1], bounds[2]]
        ])
        
        # Define the 12 edges of the bounding box
        edges = [
            [0, 1], [1, 2], [2, 3], [3, 0],  # Bottom face
            [4, 5], [5, 6], [6, 7], [7, 4],  # Top face
            [0, 4], [1, 5], [2, 6], [3, 7]   # Vertical edges
        ]
        
        # Draw edges
        for edge in edges:
            points = corners[edge]
            self.ax.plot3D(points[:, 0], points[:, 1], points[:, 2], 'k-', alpha=0.3, linewidth=0.5)
    
    def draw_obstacles(self):
        """Draw obstacles in the environment."""
        for obstacle in self.swarm_env.env_3d.obstacles:
            if obstacle['type'] == 'sphere':
                self.draw_sphere(obstacle['position'], obstacle['radius'], color='red', alpha=0.3)
    
    def draw_targets(self):
        """Draw targets in the environment."""
        targets = self.swarm_env.env_3d.targets
        if targets:
            target_positions = np.array([target['position'] for target in targets])
            colors = ['green' if not target['reached'] else 'blue' for target in targets]
            
            self.target_points = self.ax.scatter(
                target_positions[:, 0], target_positions[:, 1], target_positions[:, 2],
                c=colors, s=200, marker='*', alpha=0.8, label='Targets'
            )
    
    def draw_sphere(self, center: np.ndarray, radius: float, color: str = 'red', alpha: float = 0.3):
        """Draw a wireframe sphere."""
        u = np.linspace(0, 2 * np.pi, 20)
        v = np.linspace(0, np.pi, 20)
        
        x = center[0] + radius * np.outer(np.cos(u), np.sin(v))
        y = center[1] + radius * np.outer(np.sin(u), np.sin(v))
        z = center[2] + radius * np.outer(np.ones(np.size(u)), np.cos(v))
        
        self.ax.plot_wireframe(x, y, z, alpha=alpha, color=color, linewidth=0.5)
    
    def update_plot(self, frame):
        """Update the plot for animation."""
        if not self.is_running:
            return
        
        # Get current drone positions
        positions = np.array([drone.position for drone in self.swarm_env.drones])
        colors = ['red' if drone.active else 'gray' for drone in self.swarm_env.drones]
        
        # Update drone points
        self.drone_points._offsets3d = (positions[:, 0], positions[:, 1], positions[:, 2])
        self.drone_points.set_color(colors)
        
        # Update position history and trails
        for i, drone in enumerate(self.swarm_env.drones):
            # Add current position to history
            self.position_history[i].append(drone.position.copy())
            
            # Limit trail length
            if len(self.position_history[i]) > self.trail_length:
                self.position_history[i].pop(0)
            
            # Update trail
            if len(self.position_history[i]) > 1:
                trail_positions = np.array(self.position_history[i])
                self.drone_trails[i].set_data(trail_positions[:, 0], trail_positions[:, 1])
                self.drone_trails[i].set_3d_properties(trail_positions[:, 2])
        
        # Update targets
        if self.target_points is not None:
            targets = self.swarm_env.env_3d.targets
            if targets:
                colors = ['green' if not target['reached'] else 'blue' for target in targets]
                self.target_points.set_color(colors)
        
        # Update metrics text
        metrics = self.swarm_env.metrics
        active_drones = sum(1 for drone in self.swarm_env.drones if drone.active)
        
        metrics_str = f"""Step: {self.swarm_env.current_step}
Active Drones: {active_drones}/{self.swarm_env.num_drones}
Targets Reached: {metrics['targets_reached']}/{len(self.swarm_env.env_3d.targets)}
Collisions: {metrics['collisions']}
Formation Coherence: {metrics['formation_coherence']:.3f}
Avg Distance to Target: {metrics['average_distance_to_target']:.2f}m"""
        
        self.metrics_text.set_text(metrics_str)
    
    def start_animation(self):
        """Start the real-time animation."""
        self.is_running = True
        self.animation = FuncAnimation(
            self.fig, self.update_plot, interval=self.update_interval, blit=False
        )
        plt.show()
    
    def stop_animation(self):
        """Stop the animation."""
        self.is_running = False
        if self.animation:
            self.animation.event_source.stop()
    
    def save_animation(self, filename: str, duration: int = 10, fps: int = 20):
        """Save animation as video file."""
        # This would require additional setup for video writing
        # For now, just save the current frame
        self.fig.savefig(filename.replace('.mp4', '.png'), dpi=150, bbox_inches='tight')
    
    def take_snapshot(self, filename: str = 'swarm_snapshot.png'):
        """Save current visualization as image."""
        self.fig.savefig(filename, dpi=150, bbox_inches='tight')
        print(f"Snapshot saved as {filename}")

class RealTimeVisualizer:
    """
    Real-time visualizer that runs alongside the simulation.
    """
    
    def __init__(self, swarm_env: 'SwarmEnvironment'):
        self.swarm_env = swarm_env
        self.visualizer = SwarmVisualizer(swarm_env)
        self.step_count = 0
    
    def run_simulation(self, num_steps: int = 1000, use_random_actions: bool = True):
        """Run simulation with real-time visualization."""
        self.swarm_env.reset()
        
        # Start visualization in a separate thread would be ideal,
        # but for simplicity, we'll update manually
        plt.ion()  # Interactive mode
        
        for step in range(num_steps):
            # Generate random actions if specified
            if use_random_actions:
                actions = np.random.uniform(-2.0, 2.0, (self.swarm_env.num_drones, 3))
            else:
                # Use zero actions (only swarm behaviors)
                actions = np.zeros((self.swarm_env.num_drones, 3))
            
            # Step the environment
            obs, reward, done, info = self.swarm_env.step(actions)
            
            # Update visualization every few steps
            if step % 5 == 0:
                self.visualizer.update_plot(step)
                plt.pause(0.01)  # Small pause to allow rendering
            
            if done:
                print(f"Episode finished at step {step}")
                break
        
        plt.ioff()  # Turn off interactive mode
        plt.show()

def create_demo_visualization():
    """Create a demo visualization with a simple swarm."""
    # import locally to avoid circular import
    from ..environments.swarm_environment import SwarmEnvironment
    
    # Create environment
    swarm_env = SwarmEnvironment(num_drones=8, env_bounds=(30, 30, 20))
    
    # Add some obstacles
    swarm_env.env_3d.add_obstacle([15, 15, 10], radius=3.0)
    swarm_env.env_3d.add_obstacle([10, 20, 8], radius=2.0)
    
    # Reset environment
    swarm_env.reset()
    
    # Create and start visualization
    visualizer = RealTimeVisualizer(swarm_env)
    visualizer.run_simulation(num_steps=500, use_random_actions=False)

if __name__ == "__main__":
    create_demo_visualization()
