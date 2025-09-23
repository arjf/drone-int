import numpy as np
import gym
from gym import spaces
from typing import List, Dict, Tuple, Optional, Any
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import threading
import time

from ..core.drone import Drone
from ..core.environment import Environment3D
from ..core.payload import Payload, PayloadManager, PayloadStatus
from .swarm_environment import SwarmEnvironment
from ..core.visualization import SwarmVisualizer

class PayloadDeliveryEnvironment(SwarmEnvironment):
    """
    Enhanced swarm environment with payload delivery capabilities.
    """
    
    def __init__(self, num_drones: int = 6, env_bounds: Tuple[float, float, float] = (60.0, 60.0, 40.0),
                 max_steps: int = 2000, num_payloads: int = 3, 
                 payload_weight_range: Tuple[float, float] = (0.5, 4.0),
                 render_mode: Optional[str] = None, enable_realtime_viz: bool = False,
                 altitude_constraint: bool = True, altitude_weight: float = 0.2):
        """
        Initialize the payload delivery environment.
        
        Args:
            num_drones: Number of drones in the swarm
            env_bounds: 3D environment boundaries
            max_steps: Maximum simulation steps per episode
            num_payloads: Number of payloads to deliver per episode
            payload_weight_range: Range of payload weights (min, max)
            render_mode: Rendering mode
            enable_realtime_viz: Enable real-time visualization during training
            altitude_constraint: Enable altitude constraint between delivery points
            altitude_weight: Weight factor for altitude constraint (0.0-1.0)
        """
        super().__init__(num_drones, env_bounds, max_steps, render_mode)
        
        # Payload system
        self.payload_manager = PayloadManager()
        self.num_payloads = num_payloads
        self.payload_weight_range = payload_weight_range
        
        # Altitude constraint system
        self.altitude_constraint = altitude_constraint
        self.altitude_weight = altitude_weight
        self.target_altitude = env_bounds[2] * 0.6  # Default to 60% of max height
        
        # Real-time visualization
        self.enable_realtime_viz = enable_realtime_viz
        self.visualizer = None
        self.viz_thread = None
        self.viz_running = False
        
        # Coordination tracking
        self.coordination_attempts = 0
        self.successful_coordinations = 0
        self.pickup_attempts = 0
        
        # Per-drone statistics tracking
        self.drone_stats = {
            i: {
                'deliveries': 0,
                'attempts': 0,
                'total_delivery_time': 0.0,
                'current_pickup_time': None,
                'success_rate': 0.0,
                'avg_delivery_time': 0.0
            } for i in range(num_drones)
        }
        self.successful_pickups = 0
        
        # Enhanced action space to include payload actions
        # Actions: [force_x, force_y, force_z, pickup_attempt, drop_attempt]
        action_low = np.full((self.num_drones, 5), -1.0)
        action_high = np.full((self.num_drones, 5), 1.0)
        action_low[:, :3] = -10.0  # Force limits
        action_high[:, :3] = 10.0
        self.action_space = spaces.Box(low=action_low, high=action_high, dtype=np.float32)
        
        # Enhanced observation space to include payload information
        # Each drone: [pos(3), vel(3), battery(1), neighbors(1), carrying_weight(1), carrying_ratio(1), is_carrying(1)]
        # + neighbor_positions(15) + nearest_payload_info(10)
        # Total: 7 + 15 + 10 = 32, but actual drone.get_state() returns 26 + payload_info(10) = 36
        drone_state_size = 36  # Extended state
        obs_low = np.full((self.num_drones, drone_state_size), -np.inf)
        obs_high = np.full((self.num_drones, drone_state_size), np.inf)
        
        # Set specific bounds
        for i in range(self.num_drones):
            # Position bounds
            obs_low[i, 0:3] = 0.0
            obs_high[i, 0:3] = self.env_3d.bounds
            
            # Battery bounds  
            obs_low[i, 7] = 0.0
            obs_high[i, 7] = 1.0
            
            # Carrying ratio bounds
            obs_low[i, 9] = 0.0
            obs_high[i, 9] = 1.0
            
            # Binary flags (is_carrying_payload)
            obs_low[i, 10] = 0.0
            obs_high[i, 10] = 1.0
        
        self.observation_space = spaces.Box(low=obs_low, high=obs_high, dtype=np.float32)
    
    def reset(self, seed: Optional[int] = None) -> np.ndarray:
        """Reset environment with new payloads."""
        # Reset base environment
        obs = super().reset(seed)
        
        # Reset payload system
        self.payload_manager.reset()
        
        # Generate random payloads
        for _ in range(self.num_payloads):
            payload = self.payload_manager.create_random_payload(
                self.env_3d.bounds, 
                self.payload_weight_range[0], 
                self.payload_weight_range[1]
            )
            self.payload_manager.add_payload(payload)
        
        # Reset coordination tracking
        self.coordination_attempts = 0
        self.successful_coordinations = 0
        self.pickup_attempts = 0
        self.successful_pickups = 0
        
        # Clear all drone payload attachments
        for drone in self.drones:
            drone.carrying_payload_ids = []
            drone.carrying_capacity_used = 0.0
            drone.payload_attachment_positions = {}
        
        # Initialize real-time visualization if enabled
        if self.enable_realtime_viz and self.visualizer is None:
            self.init_realtime_visualization()
        
        return self.get_enhanced_observation()
    
    def init_realtime_visualization(self):
        """Initialize real-time visualization for training."""
        try:
            # Use non-interactive backend for training
            import matplotlib
            matplotlib.use('Agg')  # Use non-GUI backend for training
            
            self.visualizer = PayloadDeliveryVisualizer(self)
            self.viz_running = True
            
            print("Real-time visualization initialized (non-GUI mode for training)")
        except Exception as e:
            print(f"Warning: Could not initialize real-time visualization: {e}")
            self.enable_realtime_viz = False
    
    def _run_visualization(self):
        """Run visualization updates (no longer needs separate thread)."""
        # This method is kept for compatibility but no longer creates threads
        pass
    
    def step(self, actions: np.ndarray) -> Tuple[np.ndarray, float, bool, Dict]:
        """Enhanced step function with payload handling."""
        self.current_step += 1
        
        # Process actions
        force_actions = actions[:, :3]  # First 3 dimensions are forces
        pickup_actions = actions[:, 3]  # 4th dimension is pickup attempt
        drop_actions = actions[:, 4]    # 5th dimension is drop attempt
        
        # Apply force actions to drones
        for i, drone in enumerate(self.drones):
            if drone.active and i < len(force_actions):
                external_force = force_actions[i] * 5.0  # Scale forces
                
                # Apply altitude constraint if enabled
                if self.altitude_constraint and drone.is_carrying_payload():
                    altitude_force = self.apply_altitude_constraint(drone)
                    external_force += altitude_force
                
                drone.apply_force(external_force)
        
        # Handle pickup attempts
        self.process_pickup_attempts(pickup_actions)
        
        # Handle drop attempts
        self.process_drop_attempts(drop_actions)
        
        # Auto-drop when very close to delivery points (help agents learn)
        self.process_auto_drops()
        
        # Apply automatic swarm behaviors
        self.apply_enhanced_swarm_behaviors()
        
        # Update drone neighbors
        self.update_drone_neighbors()
        
        # Update environment physics
        self.env_3d.update_environment(self.drones)
        
        # Update payload positions based on carrying drones
        carrier_positions = {drone.id: drone.position for drone in self.drones if drone.active}
        self.payload_manager.update_carried_payloads(carrier_positions, self.current_step)
        
        # Check for deliveries and update drone statistics
        delivered_payloads = self.payload_manager.check_deliveries(self.current_step)
        self.update_drone_statistics(delivered_payloads)
        
        # Add significant bonus for actual deliveries
        if delivered_payloads:
            self.successful_deliveries += len(delivered_payloads)
        
        # Calculate enhanced reward
        reward = self.calculate_enhanced_reward(delivered_payloads)
        
        # Check if episode is done
        done = self.is_episode_done()
        
        # Update metrics
        self.update_enhanced_metrics()
        
        # Get enhanced observation
        observation = self.get_enhanced_observation()
        
        # Update visualization if enabled (periodic updates during training)
        if self.enable_realtime_viz and self.visualizer and self.current_step % 50 == 0:
            self.visualizer.update_training_display()
        
        info = {
            'metrics': self.metrics.copy(),
            'payload_stats': self.payload_manager.get_delivery_statistics(),
            'coordination_rate': self.successful_coordinations / max(1, self.coordination_attempts),
            'pickup_rate': self.successful_pickups / max(1, self.pickup_attempts),
            'active_drones': sum(1 for drone in self.drones if drone.active),
            'step': self.current_step
        }
        
        return observation, reward, done, info
    
    def process_pickup_attempts(self, pickup_actions: np.ndarray):
        """Process drone pickup attempts."""
        pickup_threshold = 0.3  # Lowered from 0.5 for easier pickup attempts
        
        for i, drone in enumerate(self.drones):
            if (drone.active and pickup_actions[i] > pickup_threshold and 
                not drone.is_carrying_payload() and 
                len(drone.carrying_payload_ids) == 0):  # Ensure not already carrying anything
                
                # Find nearby payloads  
                nearby_payloads = self.payload_manager.get_payloads_near_position(
                    drone.position, radius=8.0  # increased from 5.0 for much better pickup success
                )
                
                for payload in nearby_payloads:
                    # Only try to pickup if payload is waiting and not already being carried
                    if payload.status != PayloadStatus.WAITING:
                        continue
                        
                    self.pickup_attempts += 1
                    
                    # Check if drone can carry this payload alone
                    if drone.can_carry_payload(payload.weight):
                        success = payload.pickup([drone.id], self.current_step)
                        if success:
                            drone.attach_payload(payload.id, payload.weight)
                            self.successful_pickups += 1
                            break
                    
                    # Try to coordinate with nearby drones for heavy payloads
                    elif payload.weight > drone.max_payload_weight:
                        potential_carriers = [drone]
                        
                        # Find nearby drones that can help
                        for other_drone in self.drones:
                            if (other_drone.id != drone.id and 
                                other_drone.active and
                                not other_drone.is_carrying_payload() and
                                drone.can_coordinate_with(other_drone, payload.weight)):
                                potential_carriers.append(other_drone)
                        
                        # Check if we have enough carriers
                        required_carriers = min(payload.max_carriers, 
                                              max(payload.min_carriers, 
                                                  int(np.ceil(payload.weight / drone.max_payload_weight))))
                        
                        if len(potential_carriers) >= required_carriers:
                            self.coordination_attempts += 1
                            carriers = potential_carriers[:required_carriers]
                            carrier_ids = [c.id for c in carriers]
                            
                            success = payload.pickup(carrier_ids, self.current_step)
                            if success:
                                # Attach payload to all carrying drones
                                weight_per_drone = payload.weight / len(carriers)
                                for carrier in carriers:
                                    carrier.attach_payload(payload.id, weight_per_drone)
                                
                                self.successful_coordinations += 1
                                self.successful_pickups += 1
                                break
    
    def process_drop_attempts(self, drop_actions: np.ndarray):
        """Process drone drop attempts."""
        drop_threshold = 0.3  # Lowered from 0.5 for easier drops
        
        for i, drone in enumerate(self.drones):
            if (drone.active and drop_actions[i] > drop_threshold and 
                drone.is_carrying_payload()):
                
                # Drop all payloads carried by this drone
                for payload_id in drone.carrying_payload_ids.copy():
                    # Find the payload object
                    payload = None
                    for p in self.payload_manager.payloads:
                        if p.id == payload_id:
                            payload = p
                            break
                    
                    if payload and payload.status == PayloadStatus.BEING_CARRIED:
                        # Check if other drones are also carrying this payload
                        other_carriers = [cid for cid in payload.carriers if cid != drone.id]
                        
                        if not other_carriers:
                            # Only this drone is carrying it, drop completely
                            impact_velocity = np.linalg.norm(drone.velocity)
                            payload.drop(self.current_step, impact_velocity)
                            drone.detach_payload(payload_id, payload.get_weight_per_carrier())
                        else:
                            # Other drones still carrying, just detach this drone
                            payload.carriers.remove(drone.id)
                            drone.detach_payload(payload_id, payload.get_weight_per_carrier())
    
    def process_auto_drops(self):
        """Auto-drop payloads when very close to delivery points to help agents learn."""
        for drone in self.drones:
            if not drone.active or not drone.is_carrying_payload():
                continue
                
            # Check if carrying any payloads near their delivery points
            for payload_id in drone.carrying_payload_ids:
                payload = None
                for p in self.payload_manager.payloads:
                    if p.id == payload_id:
                        payload = p
                        break
                
                if payload and payload.status == PayloadStatus.BEING_CARRIED:
                    # Check if very close to delivery point
                    distance_to_delivery = np.linalg.norm(drone.position - payload.delivery_position)
                    if distance_to_delivery < 8.0:  # Much larger delivery zone
                        # Auto-drop with higher probability to help learning
                        if np.random.random() < 0.8:  # 80% chance to auto-drop (much higher)
                            # Check if other drones are also carrying this payload
                            other_carriers = [cid for cid in payload.carriers if cid != drone.id]
                            
                            if not other_carriers:
                                # Only this drone is carrying it, drop completely
                                impact_velocity = np.linalg.norm(drone.velocity)
                                payload.drop(self.current_step, impact_velocity)
                                drone.detach_payload(payload_id, payload.get_weight_per_carrier())
                            else:
                                # Other drones still carrying, just detach this drone
                                payload.carriers.remove(drone.id)
                                drone.detach_payload(payload_id, payload.get_weight_per_carrier())
    
    def apply_enhanced_swarm_behaviors(self):
        """Enhanced swarm behaviors including payload coordination."""
        for drone in self.drones:
            if not drone.active:
                continue
            
            # Basic swarm forces
            separation_force = drone.get_separation_force() * 1.5
            cohesion_force = drone.get_cohesion_force() * 0.8
            alignment_force = drone.get_alignment_force() * 1.0
            
            # Payload-specific behaviors
            payload_force = self.get_payload_seeking_force(drone)
            coordination_force = self.get_coordination_force(drone)
            delivery_force = self.get_delivery_force(drone)
            
            # Combine all forces
            total_force = (separation_force + cohesion_force + alignment_force + 
                          payload_force + coordination_force + delivery_force)
            
            drone.apply_force(total_force)
    
    def get_payload_seeking_force(self, drone: Drone) -> np.ndarray:
        """Calculate force to seek nearest available payload."""
        if drone.is_carrying_payload():
            return np.zeros(3)
        
        nearest_payload = None
        min_distance = float('inf')
        
        for payload in self.payload_manager.payloads:
            if payload.status == PayloadStatus.WAITING:
                distance = np.linalg.norm(drone.position - payload.current_position)
                if distance < min_distance:
                    min_distance = distance
                    nearest_payload = payload
        
        if nearest_payload and min_distance > 0:
            direction = (nearest_payload.current_position - drone.position) / min_distance
            force_magnitude = min(2.0, 10.0 / min_distance)  # Stronger force when closer
            return direction * force_magnitude
        
        return np.zeros(3)
    
    def get_coordination_force(self, drone: Drone) -> np.ndarray:
        """Calculate force to coordinate with other drones for heavy payloads."""
        if drone.is_carrying_payload():
            return np.zeros(3)
        
        # Look for heavy payloads that need coordination
        for payload in self.payload_manager.payloads:
            if (payload.status == PayloadStatus.WAITING and 
                payload.weight > drone.max_payload_weight):
                
                # Find nearby drones also seeking this payload
                nearby_seekers = []
                for other_drone in self.drones:
                    if (other_drone.id != drone.id and 
                        other_drone.active and
                        not other_drone.is_carrying_payload()):
                        
                        distance_to_payload = np.linalg.norm(
                            other_drone.position - payload.current_position
                        )
                        if distance_to_payload < 15.0:  # Within seeking range
                            nearby_seekers.append(other_drone)
                
                # If enough drones nearby, coordinate towards payload
                required_drones = int(np.ceil(payload.weight / drone.max_payload_weight))
                if len(nearby_seekers) >= required_drones - 1:
                    distance = np.linalg.norm(drone.position - payload.current_position)
                    if distance > 0:
                        direction = (payload.current_position - drone.position) / distance
                        return direction * 1.5
        
        return np.zeros(3)
    
    def get_delivery_force(self, drone: Drone) -> np.ndarray:
        """Calculate force to deliver carried payloads."""
        if not drone.is_carrying_payload():
            return np.zeros(3)
        
        # Find the payload being carried
        payload = None
        for p in self.payload_manager.payloads:
            if p.id in drone.carrying_payload_ids:
                payload = p
                break
        
        if payload:
            distance = np.linalg.norm(drone.position - payload.delivery_position)
            if distance > 0:
                direction = (payload.delivery_position - drone.position) / distance
                force_magnitude = min(3.0, distance / 5.0)
                return direction * force_magnitude
        
        return np.zeros(3)
    
    def calculate_enhanced_reward(self, delivered_payloads=None) -> float:
        """Calculate enhanced reward with training-friendly structure."""
        reward = 0.0
        
        # Base swarm reward (reduced weight)
        base_reward = super().calculate_reward()
        reward += base_reward * 0.1  # Further reduced weight
        
        # Payload-specific rewards
        payload_reward = self.payload_manager.get_total_reward()
        reward += payload_reward
        
        # Major bonus for actual delivery completion (this is the key!)
        if delivered_payloads:
            delivery_bonus = len(delivered_payloads) * 1000.0  # Huge reward for actual deliveries
            reward += delivery_bonus
        
        # Progress-based shaping rewards
        progress_reward = self.calculate_progress_shaping_reward()
        reward += progress_reward
        
        # Coordination bonuses
        if self.coordination_attempts > 0:
            coordination_bonus = (self.successful_coordinations / self.coordination_attempts) * 20.0
            reward += coordination_bonus
        
        # Efficiency bonuses
        active_drones = sum(1 for drone in self.drones if drone.active)
        if active_drones > 0:
            # Bonus for having drones carrying payloads
            carrying_drones = sum(1 for drone in self.drones if drone.is_carrying_payload())
            utilization_bonus = (carrying_drones / active_drones) * 10.0
            reward += utilization_bonus
        
        # Adaptive step penalty (much smaller and context-aware)
        step_penalty = self.calculate_adaptive_step_penalty()
        reward += step_penalty
        
        return reward
    
    def calculate_progress_shaping_reward(self) -> float:
        """Calculate shaping rewards for progress toward objectives."""
        shaping_reward = 0.0
        
        # Reward drones for moving toward payloads
        for drone in self.drones:
            if not drone.active:
                continue
                
            if not drone.is_carrying_payload():
                # Find nearest waiting payload
                nearest_payload = None
                min_distance = float('inf')
                
                for payload in self.payload_manager.payloads:
                    if payload.status.value == 'waiting':
                        distance = np.linalg.norm(drone.position - payload.pickup_position)
                        if distance < min_distance:
                            min_distance = distance
                            nearest_payload = payload
                
                if nearest_payload:
                    # Moderate proximity reward to guide agents without inflation
                    max_distance = 50.0  # normalize based on environment size
                    proximity_reward = max(0, (max_distance - min_distance) / max_distance) * 2.0  # Reasonable guidance
                    shaping_reward += proximity_reward
                    
                    # Small bonus for being very close to payload
                    if min_distance < 8.0:
                        shaping_reward += 1.0  # Small bonus for being close
            
            else:
                # Drone is carrying payload - reward movement toward delivery
                for payload in self.payload_manager.payloads:
                    if payload.id in drone.carrying_payload_ids:
                        distance_to_delivery = np.linalg.norm(drone.position - payload.delivery_position)
                        max_distance = 50.0
                        delivery_progress_reward = max(0, (max_distance - distance_to_delivery) / max_distance) * 3.0  # Reasonable progress reward
                        shaping_reward += delivery_progress_reward
                        
                        # HUGE bonus for being very close to delivery point (encourage dropping!)
                        if distance_to_delivery < 8.0:
                            shaping_reward += 50.0  # Massive bonus for being close to delivery
                        if distance_to_delivery < 5.0:
                            shaping_reward += 100.0  # Even bigger bonus for being very close
        
        return shaping_reward
    
    def calculate_adaptive_step_penalty(self) -> float:
        """Calculate adaptive step penalty based on current progress."""
        base_penalty = -0.01  # Much smaller penalty to not overwhelm rewards
        
        # Reduce penalty if making progress
        progress_factor = 1.0
        
        # Less penalty if payloads are being carried
        carried_payloads = sum(1 for p in self.payload_manager.payloads if p.status.value == 'being_carried')
        if carried_payloads > 0:
            progress_factor = 0.3  # Much less penalty when carrying payloads
        
        # Less penalty if any payload has been picked up this episode
        if self.successful_pickups > 0:
            progress_factor *= 0.5
        
        # Much less penalty early in episode to allow exploration
        if self.current_step < 500:
            progress_factor *= 0.2
        
        return base_penalty * progress_factor
    
    def get_enhanced_observation(self) -> np.ndarray:
        """Get enhanced observation including payload information."""
        observations = []
        
        for drone in self.drones:
            # Base drone state
            base_obs = np.concatenate([
                drone.position,
                drone.velocity,
                [drone.battery / 100.0],
                [len(drone.neighbors)],
                [drone.carrying_capacity_used],
                [drone.get_carrying_capacity_ratio()],
                [float(drone.is_carrying_payload())],
            ])
            
            # Neighbor positions (same as before)
            neighbor_positions = np.zeros(15)
            for i, neighbor in enumerate(drone.neighbors[:5]):
                relative_pos = neighbor.position - drone.position
                neighbor_positions[i*3:(i+1)*3] = relative_pos
            
            # Nearest payload information
            payload_info = self.get_nearest_payload_info(drone)
            
            obs = np.concatenate([base_obs, neighbor_positions, payload_info])
            observations.append(obs)
        
        return np.array(observations, dtype=np.float32)
    
    def get_nearest_payload_info(self, drone: Drone) -> np.ndarray:
        """Get information about nearest payload for drone observation."""
        info = np.zeros(10)  # [pos_relative(3), delivery_pos_relative(3), weight, progress, status, is_fragile]
        
        # Find nearest payload
        nearest_payload = None
        min_distance = float('inf')
        
        for payload in self.payload_manager.payloads:
            if payload.status != PayloadStatus.DELIVERED:
                distance = np.linalg.norm(drone.position - payload.current_position)
                if distance < min_distance:
                    min_distance = distance
                    nearest_payload = payload
        
        if nearest_payload:
            # Relative position to payload
            rel_pos = nearest_payload.current_position - drone.position
            info[0:3] = rel_pos / 50.0  # Normalize by environment size
            
            # Relative position to delivery location
            rel_delivery = nearest_payload.delivery_position - drone.position
            info[3:6] = rel_delivery / 50.0
            
            # Payload properties
            info[6] = nearest_payload.weight / 5.0  # Normalize weight
            info[7] = nearest_payload.get_delivery_progress()
            
            # Status encoding
            if nearest_payload.status == PayloadStatus.WAITING:
                info[8] = 0.0
            elif nearest_payload.status == PayloadStatus.BEING_CARRIED:
                info[8] = 0.5
            else:
                info[8] = 1.0
            
            info[9] = float(nearest_payload.fragile)
        
        return info
    
    def update_enhanced_metrics(self):
        """Update enhanced metrics including payload statistics."""
        super().update_metrics()
        
        # Add payload-specific metrics
        payload_stats = self.payload_manager.get_delivery_statistics()
        self.metrics.update(payload_stats)
        
        # Add coordination metrics
        self.metrics['coordination_rate'] = (
            self.successful_coordinations / max(1, self.coordination_attempts)
        )
        self.metrics['pickup_rate'] = (
            self.successful_pickups / max(1, self.pickup_attempts)
        )
    
    def is_episode_done(self) -> bool:
        """Enhanced episode termination conditions."""
        # Base conditions
        if super().is_episode_done():
            return True
        
        # All payloads delivered
        if all(payload.status == PayloadStatus.DELIVERED 
               for payload in self.payload_manager.payloads):
            return True
        
        # No active drones left
        if not any(drone.active for drone in self.drones):
            return True
        
        return False
    
    def render(self, mode: str = 'human'):
        """Enhanced rendering with payload information."""
        if mode == 'human':
            super().render(mode)
            
            # Additional payload information
            payload_stats = self.payload_manager.get_delivery_statistics()
            print(f"Payloads - Delivered: {payload_stats['delivered']}, "
                  f"Being Carried: {payload_stats['being_carried']}, "
                  f"Waiting: {payload_stats['waiting']}")
            print(f"Coordination Rate: {self.successful_coordinations}/{self.coordination_attempts}")
            print(f"Pickup Rate: {self.successful_pickups}/{self.pickup_attempts}")
    
    def close(self):
        """Clean up resources including visualization."""
        super().close()
        
        if self.viz_running:
            self.viz_running = False
            if self.viz_thread:
                self.viz_thread.join(timeout=1.0)
    
    def apply_altitude_constraint(self, drone: Drone) -> np.ndarray:
        """Apply altitude constraint force to keep drones at target altitude when carrying payloads."""
        if not self.altitude_constraint or not drone.is_carrying_payload():
            return np.zeros(3)
        
        current_altitude = drone.position[2]
        altitude_diff = self.target_altitude - current_altitude
        
        # Apply proportional force in Z direction
        altitude_force = np.array([0.0, 0.0, altitude_diff * self.altitude_weight])
        
        return altitude_force
    
    def update_drone_statistics(self, delivered_payloads: List):
        """Update per-drone delivery statistics."""
        current_time = self.current_step
        
        # Track pickup attempts and times
        for i, drone in enumerate(self.drones):
            if not drone.active:
                continue
                
            stats = self.drone_stats[i]
            
            # Check if drone just picked up a payload
            if drone.is_carrying_payload() and stats['current_pickup_time'] is None:
                stats['current_pickup_time'] = current_time
                stats['attempts'] += 1
        
        # Track successful deliveries
        if delivered_payloads is not None:
            for payload in delivered_payloads:
                if hasattr(payload, 'carrier_id') and payload.carrier_id is not None:
                    drone_id = payload.carrier_id
                    if drone_id in self.drone_stats:
                        stats = self.drone_stats[drone_id]
                        
                        # Calculate delivery time
                        if stats['current_pickup_time'] is not None:
                            delivery_time = current_time - stats['current_pickup_time']
                            stats['total_delivery_time'] += delivery_time
                            stats['current_pickup_time'] = None
                            
                        stats['deliveries'] += 1
                        
                        # Update success rate and average delivery time
                        if stats['attempts'] > 0:
                            stats['success_rate'] = stats['deliveries'] / stats['attempts']
                        if stats['deliveries'] > 0:
                            stats['avg_delivery_time'] = stats['total_delivery_time'] / stats['deliveries']
    
    def get_drone_statistics(self) -> Dict:
        """Get formatted drone statistics for visualization."""
        # Ensure all active drones are in the statistics
        for i, drone in enumerate(self.drones):
            if i not in self.drone_stats:
                self.drone_stats[i] = {
                    'deliveries': 0,
                    'attempts': 0,
                    'total_delivery_time': 0.0,
                    'current_pickup_time': None,
                    'success_rate': 0.0,
                    'avg_delivery_time': 0.0
                }
        
        return {
            'per_drone': self.drone_stats,
            'total_deliveries': sum(stats['deliveries'] for stats in self.drone_stats.values()),
            'total_attempts': sum(stats['attempts'] for stats in self.drone_stats.values()),
            'overall_success_rate': (
                sum(stats['deliveries'] for stats in self.drone_stats.values()) / 
                max(1, sum(stats['attempts'] for stats in self.drone_stats.values()))
            )
        }

class PayloadDeliveryVisualizer(SwarmVisualizer):
    """Enhanced visualizer for payload delivery missions."""
    
    def __init__(self, env: PayloadDeliveryEnvironment):
        self.env = env
        self.training_mode = True  # Flag for training-compatible visualization
        self.last_save_step = 0
        self.save_interval = 200  # Save visualization every N steps
        
        try:
            super().__init__(env, update_interval=100)
            self.payload_points = None
            self.delivery_lines = []
        except Exception as e:
            print(f"Visualization setup warning: {e}")
            self.training_mode = False
    
    def setup_plot(self):
        """Enhanced plot setup with payload visualization."""
        try:
            super().setup_plot()
            
            # Add payload visualization
            self.draw_payloads()
            
            # Update title
            self.ax.set_title('Drone Swarm Payload Delivery Training')
        except Exception as e:
            print(f"Plot setup warning: {e}")
            self.training_mode = False
    
    def draw_payloads(self):
        """Draw payloads and delivery locations."""
        try:
            payloads = self.env.payload_manager.payloads
            if not payloads:
                return
            
            # Draw pickup and delivery positions
            pickup_positions = []
            delivery_positions = []
            colors = []
            
            for payload in payloads:
                pickup_positions.append(payload.pickup_position)
                delivery_positions.append(payload.delivery_position)
                
                # Color based on status
                if payload.status == PayloadStatus.WAITING:
                    colors.append('orange')
                elif payload.status == PayloadStatus.BEING_CARRIED:
                    colors.append('yellow')
                elif payload.status == PayloadStatus.DELIVERED:
                    colors.append('green')
                else:
                    colors.append('red')
            
            pickup_positions = np.array(pickup_positions)
            delivery_positions = np.array(delivery_positions)
            
            # Draw pickup positions
            self.ax.scatter(pickup_positions[:, 0], pickup_positions[:, 1], pickup_positions[:, 2],
                           c=colors, s=150, marker='s', alpha=0.8, label='Pickup/Current')
            
            # Draw delivery positions  
            self.ax.scatter(delivery_positions[:, 0], delivery_positions[:, 1], delivery_positions[:, 2],
                           c='blue', s=150, marker='^', alpha=0.8, label='Delivery')
            
            # Draw delivery paths
            for i, payload in enumerate(payloads):
                if payload.status != PayloadStatus.DELIVERED:
                    self.ax.plot([pickup_positions[i, 0], delivery_positions[i, 0]],
                               [pickup_positions[i, 1], delivery_positions[i, 1]],
                               [pickup_positions[i, 2], delivery_positions[i, 2]], 
                               '--', alpha=0.3, color='gray')
        except Exception as e:
            print(f"Payload drawing warning: {e}")
    
    def update_training_display(self):
        """Training-friendly visualization update that saves snapshots."""
        if not self.training_mode:
            return
            
        try:
            current_step = self.env.current_step
            
            # Save visualization snapshots periodically
            if current_step - self.last_save_step >= self.save_interval:
                self.save_training_snapshot(current_step)
                self.last_save_step = current_step
                
                # Print training progress
                payload_stats = self.env.payload_manager.get_delivery_statistics()
                print(f"Step {current_step}: Delivered {payload_stats['delivered']}/{payload_stats['total_payloads']}, "
                      f"Rate: {payload_stats['delivery_rate']:.2f}, "
                      f"Coordination: {self.env.successful_coordinations}/{self.env.coordination_attempts}")
                
        except Exception as e:
            # Silently handle visualization errors during training
            pass
    
    def save_training_snapshot(self, step: int):
        """Save a snapshot of current training state."""
        try:
            if not hasattr(self, 'fig'):
                return
                
            # Update plot data
            self.update_plot(step)
            
            # Save to file
            filename = f"training_snapshot_step_{step}.png"
            self.fig.savefig(filename, dpi=100, bbox_inches='tight')
            
        except Exception as e:
            # Silently handle save errors
            pass
    
    def update_display(self):
        """Legacy update method for non-training visualization."""
        if not self.training_mode:
            return
            
        try:
            # Update drone positions
            self.update_plot(self.env.current_step)
            
            # Update payload positions
            self.update_payloads()
            
        except Exception as e:
            # Ignore visualization errors during training
            pass
    
    def update_payloads(self):
        """Update payload positions in real-time."""
        # Simplified for training compatibility
        pass
