"""
web-based visualization components

provides browser-based 3D visualization using Three.js
"""

try:
    from .threejs_server import ThreeJSVisualizationServer, create_threejs_server
    THREEJS_AVAILABLE = True
    __all__ = ['ThreeJSVisualizationServer', 'create_threejs_server']
except ImportError:
    THREEJS_AVAILABLE = False
    __all__ = []
