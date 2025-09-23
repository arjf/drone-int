import numpy as np
from typing import List, Dict, Optional, Tuple
import uuid
from enum import Enum

class PayloadStatus(Enum):
    """Status of payload delivery."""
    WAITING = "waiting"
    BEING_CARRIED = "being_carried"
    DELIVERED = "delivered"
    DROPPED = "dropped"

class Payload:
    """
    A payload that can be carried by one or multiple drones.
    """
    
    def __init__(self, pickup_position: np.ndarray, delivery_position: np.ndarray,
                 weight: float, size: float = 1.0, fragile: bool = False,
                 max_carriers: int = 4, min_carriers: int = 1):
        """
        Initialize a payload.
        
        Args:
            pickup_position: 3D position where payload starts
            delivery_position: 3D position where payload should be delivered
            weight: Weight of the payload (affects drone movement)
            size: Size of the payload (affects how many drones can carry it)
            fragile: Whether payload breaks if dropped too hard
            max_carriers: Maximum number of drones that can carry this payload
            min_carriers: Minimum number of drones required to carry this payload
        """
        self.id = str(uuid.uuid4())[:8]
        self.pickup_position = np.array(pickup_position, dtype=float)
        self.delivery_position = np.array(delivery_position, dtype=float)
        self.current_position = self.pickup_position.copy()
        
        # Physical properties
        self.weight = weight
        self.size = size
        self.fragile = fragile
        self.max_carriers = max_carriers
        self.min_carriers = min_carriers
        
        # State
        self.status = PayloadStatus.WAITING
        self.carriers = []  # List of drone IDs carrying this payload
        self.pickup_time = None
        self.delivery_time = None
        self.last_drop_time = 0  # Track when last dropped to prevent immediate re-pickup
        self.drop_count = 0  # Number of times dropped
        self.is_broken = False
        
        # Delivery tracking
        self.delivery_history = []  # Track positions during delivery
        self.carrier_history = []   # Track which drones carried it when
        
        # Physics
        self.velocity = np.zeros(3)
        self.angular_velocity = 0.0  # For rotation if dropped
        
    def get_weight_per_carrier(self) -> float:
        """Get the weight each carrier drone must support."""
        if not self.carriers:
            return self.weight
        return self.weight / len(self.carriers)
    
    def can_be_picked_up_by(self, drone_ids: List[str], current_time: int = 0) -> bool:
        """Check if payload can be picked up by given drones."""
        if self.status != PayloadStatus.WAITING:
            return False
        
        # Prevent immediate re-pickup after drop (cooldown period)
        if current_time - self.last_drop_time < 10:  # 10 step cooldown
            return False
        
        num_drones = len(drone_ids)
        if num_drones < self.min_carriers or num_drones > self.max_carriers:
            return False
        
        return True
    
    def pickup(self, drone_ids: List[str], time_step: int):
        """Payload is picked up by drones."""
        if not self.can_be_picked_up_by(drone_ids, time_step):
            return False
        
        self.carriers = drone_ids.copy()
        self.status = PayloadStatus.BEING_CARRIED
        self.pickup_time = time_step
        
        # Record pickup event
        self.carrier_history.append({
            'time': time_step,
            'event': 'pickup',
            'carriers': drone_ids.copy(),
            'position': self.current_position.copy()
        })
        
        return True
    
    def drop(self, time_step: int, impact_velocity: float = 0.0):
        """Payload is dropped."""
        self.carriers = []
        self.drop_count += 1
        
        # Check if fragile payload breaks
        if self.fragile and impact_velocity > 2.0:
            self.is_broken = True
            self.status = PayloadStatus.DROPPED
        elif self.is_at_delivery_position():
            self.status = PayloadStatus.DELIVERED
            self.delivery_time = time_step
        else:
            self.status = PayloadStatus.WAITING  # Can be picked up again
            self.last_drop_time = time_step  # Record drop time for cooldown
        
        # Record drop event
        self.carrier_history.append({
            'time': time_step,
            'event': 'drop',
            'carriers': [],
            'position': self.current_position.copy(),
            'impact_velocity': impact_velocity,
            'broken': self.is_broken
        })
    
    def is_at_delivery_position(self, tolerance: float = 5.0) -> bool:
        """Check if payload is at delivery position."""
        distance = np.linalg.norm(self.current_position - self.delivery_position)
        return distance <= tolerance
    
    def is_at_pickup_position(self, tolerance: float = 2.0) -> bool:
        """Check if payload is at pickup position."""
        distance = np.linalg.norm(self.current_position - self.pickup_position)
        return distance <= tolerance
    
    def update_position(self, new_position: np.ndarray, time_step: int):
        """Update payload position (when being carried)."""
        if self.status == PayloadStatus.BEING_CARRIED:
            self.current_position = new_position.copy()
            
            # Record position in delivery history
            self.delivery_history.append({
                'time': time_step,
                'position': new_position.copy(),
                'carriers': self.carriers.copy()
            })
    
    def get_delivery_distance(self) -> float:
        """Get remaining distance to delivery position."""
        return np.linalg.norm(self.current_position - self.delivery_position)
    
    def get_pickup_distance(self) -> float:
        """Get distance from pickup position."""
        return np.linalg.norm(self.current_position - self.pickup_position)
    
    def get_delivery_progress(self) -> float:
        """Get delivery progress as a percentage (0-1)."""
        total_distance = np.linalg.norm(self.delivery_position - self.pickup_position)
        if total_distance == 0:
            return 1.0
        
        remaining_distance = self.get_delivery_distance()
        progress = 1.0 - (remaining_distance / total_distance)
        return max(0.0, min(1.0, progress))
    
    def get_reward_components(self) -> Dict[str, float]:
        """Get reward components for this payload."""
        rewards = {
            'delivery_progress': self.get_delivery_progress() * 5.0,  # Reduced from inflated 20.0
            'pickup_bonus': 25.0 if self.status != PayloadStatus.WAITING else 0.0,  # Reduced from 100.0
            'delivery_bonus': 200.0 if self.status == PayloadStatus.DELIVERED else 0.0,  # Back to reasonable 200.0
            'drop_penalty': -25.0 * self.drop_count,
            'fragile_penalty': -100.0 if self.is_broken else 0.0,
            'efficiency_bonus': 0.0  # Calculated based on time and carrier count
        }
        
        # Efficiency bonus for using optimal number of carriers
        if self.status == PayloadStatus.BEING_CARRIED:
            carrier_ratio = len(self.carriers) / self.min_carriers
            if carrier_ratio <= 2.0:  # Reward for not using too many drones
                rewards['efficiency_bonus'] = 5.0 / carrier_ratio
        
        return rewards
    
    def get_total_reward(self) -> float:
        """Get total reward for this payload."""
        return sum(self.get_reward_components().values())
    
    def get_state_vector(self) -> np.ndarray:
        """Get payload state as a vector for RL observations."""
        state = np.concatenate([
            self.current_position,
            self.pickup_position,
            self.delivery_position,
            [self.weight],
            [self.size],
            [float(self.fragile)],
            [float(self.status.value == 'waiting')],
            [float(self.status.value == 'being_carried')],
            [float(self.status.value == 'delivered')],
            [len(self.carriers)],
            [self.get_delivery_progress()],
            [self.drop_count],
            [float(self.is_broken)]
        ])
        return state
    
    def __repr__(self):
        return (f"Payload({self.id}, weight={self.weight:.1f}, "
                f"status={self.status.value}, progress={self.get_delivery_progress():.2f})")

class PayloadManager:
    """
    Manages multiple payloads in the environment.
    """
    
    def __init__(self):
        self.payloads = []
        self.completed_deliveries = []
        self.failed_deliveries = []
    
    def add_payload(self, payload: Payload):
        """Add a payload to the environment."""
        self.payloads.append(payload)
    
    def create_random_payload(self, env_bounds: np.ndarray, 
                            min_weight: float = 0.5, max_weight: float = 5.0) -> Payload:
        """Create a random payload within environment bounds."""
        # Random pickup and delivery positions
        pickup_pos = np.array([
            np.random.uniform(2, env_bounds[0] - 2),
            np.random.uniform(2, env_bounds[1] - 2),
            np.random.uniform(1, 3)  # Keep near ground
        ])
        
        delivery_pos = np.array([
            np.random.uniform(2, env_bounds[0] - 2),
            np.random.uniform(2, env_bounds[1] - 2),
            np.random.uniform(1, 3)
        ])
        
        # Ensure minimum distance between pickup and delivery
        while np.linalg.norm(delivery_pos - pickup_pos) < 10.0:
            delivery_pos = np.array([
                np.random.uniform(2, env_bounds[0] - 2),
                np.random.uniform(2, env_bounds[1] - 2),
                np.random.uniform(1, 3)
            ])
        
        # Random properties
        weight = np.random.uniform(min_weight, max_weight)
        size = np.random.uniform(0.5, 2.0)
        fragile = np.random.choice([True, False], p=[0.3, 0.7])
        
        # Determine carrier requirements based on weight
        if weight < 1.0:
            min_carriers, max_carriers = 1, 2
        elif weight < 3.0:
            min_carriers, max_carriers = 1, 3
        else:
            min_carriers, max_carriers = 2, 4
        
        payload = Payload(
            pickup_position=pickup_pos,
            delivery_position=delivery_pos,
            weight=weight,
            size=size,
            fragile=fragile,
            min_carriers=min_carriers,
            max_carriers=max_carriers
        )
        
        return payload
    
    def get_payloads_near_position(self, position: np.ndarray, 
                                  radius: float = 5.0) -> List[Payload]:
        """Get payloads near a given position."""
        nearby_payloads = []
        for payload in self.payloads:
            if payload.status == PayloadStatus.WAITING:
                distance = np.linalg.norm(payload.current_position - position)
                if distance <= radius:
                    nearby_payloads.append(payload)
        return nearby_payloads
    
    def update_carried_payloads(self, carrier_positions: Dict[str, np.ndarray], 
                               time_step: int):
        """Update positions of payloads being carried."""
        for payload in self.payloads:
            if payload.status == PayloadStatus.BEING_CARRIED and payload.carriers:
                # Calculate center of mass of carrying drones
                carrier_pos = np.zeros(3)
                valid_carriers = 0
                
                for drone_id in payload.carriers:
                    if drone_id in carrier_positions:
                        carrier_pos += carrier_positions[drone_id]
                        valid_carriers += 1
                
                if valid_carriers > 0:
                    carrier_pos /= valid_carriers
                    # Payload hangs slightly below drones
                    carrier_pos[2] -= 1.0
                    payload.update_position(carrier_pos, time_step)
                else:
                    # No valid carriers, drop the payload
                    payload.drop(time_step, impact_velocity=2.0)
    
    def check_deliveries(self, time_step: int):
        """Check for completed deliveries."""
        for payload in self.payloads:
            if (payload.status == PayloadStatus.BEING_CARRIED and 
                payload.is_at_delivery_position()):
                payload.status = PayloadStatus.DELIVERED
                payload.delivery_time = time_step
                self.completed_deliveries.append(payload)
                
                # Record successful delivery
                payload.carrier_history.append({
                    'time': time_step,
                    'event': 'delivered',
                    'carriers': payload.carriers.copy(),
                    'position': payload.current_position.copy()
                })
    
    def get_total_reward(self) -> float:
        """Get total reward from all payloads."""
        return sum(payload.get_total_reward() for payload in self.payloads)
    
    def get_delivery_statistics(self) -> Dict:
        """Get delivery statistics."""
        total_payloads = len(self.payloads)
        delivered = len([p for p in self.payloads if p.status == PayloadStatus.DELIVERED])
        being_carried = len([p for p in self.payloads if p.status == PayloadStatus.BEING_CARRIED])
        waiting = len([p for p in self.payloads if p.status == PayloadStatus.WAITING])
        broken = len([p for p in self.payloads if p.is_broken])
        
        avg_progress = np.mean([p.get_delivery_progress() for p in self.payloads]) if self.payloads else 0.0
        
        return {
            'total_payloads': total_payloads,
            'delivered': delivered,
            'being_carried': being_carried,
            'waiting': waiting,
            'broken': broken,
            'delivery_rate': delivered / total_payloads if total_payloads > 0 else 0.0,
            'average_progress': avg_progress
        }
    
    def reset(self):
        """Reset all payloads."""
        self.payloads = []
        self.completed_deliveries = []
        self.failed_deliveries = []
