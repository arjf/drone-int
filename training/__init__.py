"""
training algorithms and scripts
"""

try:
    from .mappo import MAPPOAgent, MAPPOTrainer, GPUManager
    MAPPO_AVAILABLE = True
except ImportError:
    MAPPO_AVAILABLE = False

__all__ = []
if MAPPO_AVAILABLE:
    __all__.extend(['MAPPOAgent', 'MAPPOTrainer', 'GPUManager'])
