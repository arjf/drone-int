"""
sim-drone source package

core drone swarm simulation components
"""

# make core classes easily accessible
from .core.drone import Drone
from .core.environment import Environment3D
from .core.payload import Payload, PayloadManager, PayloadStatus
from .core.visualization import SwarmVisualizer

# make environments accessible
from .environments.swarm_environment import SwarmEnvironment
from .environments.payload_delivery_env import PayloadDeliveryEnvironment
from .environments.curriculum_environment import CurriculumPayloadEnvironment, CurriculumConfig

__all__ = [
    'Drone',
    'Environment3D', 
    'Payload',
    'PayloadManager',
    'PayloadStatus',
    'SwarmVisualizer',
    'SwarmEnvironment',
    'PayloadDeliveryEnvironment', 
    'CurriculumPayloadEnvironment',
    'CurriculumConfig'
]
