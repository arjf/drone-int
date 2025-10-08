"""
Compatibility fixes for different Python versions and dependencies

This module handles compatibility issues that arise with different Python versions
and dependency versions, ensuring the drone simulation works across environments.
"""

import sys
import warnings

def fix_collections_compatibility():
    """
    Fix collections.MutableMapping compatibility issue for Python 3.10+

    Some older dependencies (like certain versions of socketio libraries)
    still import from collections instead of collections.abc
    """
    try:
        # Python 3.10+ moved MutableMapping to collections.abc
        from collections.abc import MutableMapping
        import collections

        # If collections doesn't have MutableMapping, add it for compatibility
        if not hasattr(collections, 'MutableMapping'):
            collections.MutableMapping = MutableMapping

    except ImportError:
        # Python < 3.3, collections.MutableMapping should already exist
        pass

def fix_matplotlib_compatibility():
    """
    Fix matplotlib compatibility issues across versions
    """
    try:
        import matplotlib.pyplot as plt

        # Test if new colormaps API is available (matplotlib 3.5+)
        if not hasattr(plt, 'colormaps'):
            # Add compatibility layer for older matplotlib versions
            class ColormapsCompat:
                def __getitem__(self, name):
                    return plt.cm.get_cmap(name)

            plt.colormaps = ColormapsCompat()

    except ImportError:
        # matplotlib not available
        pass

def suppress_warnings():
    """
    Suppress common warnings that don't affect functionality
    """
    # Suppress gym Box precision warnings
    warnings.filterwarnings("ignore", message=".*Box bound precision lowered.*")

    # Suppress GTK warnings on headless systems
    warnings.filterwarnings("ignore", message=".*Failed to load shared library.*")

def apply_all_fixes():
    """
    Apply all compatibility fixes

    Call this before importing other modules to ensure compatibility
    """
    fix_collections_compatibility()
    fix_matplotlib_compatibility()
    suppress_warnings()

# Auto-apply fixes when module is imported
apply_all_fixes()
