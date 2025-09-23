"""
core simulation components
"""

from .drone import Drone
from .environment import Environment3D
from .payload import Payload, PayloadManager, PayloadStatus
from .visualization import SwarmVisualizer

try:
    from .panda3d_visualizer import Panda3DVisualizer, create_enhanced_visualization
    PANDA3D_AVAILABLE = True
except ImportError:
    PANDA3D_AVAILABLE = False

try:
    from .vtk_visualizer import VTKDroneVisualizer, create_vtk_visualization
    VTK_AVAILABLE = True
except ImportError:
    VTK_AVAILABLE = False

# build __all__ list dynamically based on available modules
__all__ = ['Drone', 'Environment3D', 'Payload', 'PayloadManager', 'PayloadStatus', 'SwarmVisualizer']

if PANDA3D_AVAILABLE:
    __all__.extend(['Panda3DVisualizer', 'create_enhanced_visualization'])

if VTK_AVAILABLE:
    __all__.extend(['VTKDroneVisualizer', 'create_vtk_visualization'])
