#!/usr/bin/env python3
"""
visualization dependencies installer

installs the appropriate visualization packages based on user needs
"""

import subprocess
import sys
import os

def install_package(package):
    """install a package using pip"""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        return True
    except subprocess.CalledProcessError as e:
        print(f"failed to install {package}: {e}")
        return False

def check_import(module_name, package_name=None):
    """check if a module can be imported"""
    try:
        __import__(module_name)
        return True
    except ImportError:
        return False

def install_vtk():
    """install VTK for scientific visualization"""
    print("installing VTK for scientific visualization...")
    
    if check_import('vtk'):
        print("✅ VTK already installed")
        return True
    
    success = install_package("vtk>=9.0.0")
    if success:
        print("✅ VTK installed successfully")
        print("   - headless scientific visualization")
        print("   - robust rendering engine")
        print("   - export capabilities")
    return success

def install_threejs_web():
    """install Flask and SocketIO for Three.js web visualization"""
    print("installing Flask and SocketIO for Three.js web visualization...")
    
    flask_ok = check_import('flask')
    socketio_ok = check_import('flask_socketio')
    
    if flask_ok and socketio_ok:
        print("✅ Flask and SocketIO already installed")
        return True
    
    packages = []
    if not flask_ok:
        packages.append("flask>=2.0.0")
    if not socketio_ok:
        packages.append("flask-socketio>=5.0.0")
    
    success = True
    for package in packages:
        if not install_package(package):
            success = False
    
    if success:
        print("✅ Three.js web server dependencies installed")
        print("   - browser-based visualization")
        print("   - real-time WebSocket updates")
        print("   - cross-platform compatibility")
    
    return success

def install_panda3d():
    """install Panda3D for enhanced 3D visualization"""
    print("installing Panda3D for enhanced 3D visualization...")
    
    if check_import('direct.showbase.ShowBase'):
        print("✅ Panda3D already installed")
        return True
    
    success = install_package("panda3d>=1.10.13")
    if success:
        print("✅ Panda3D installed successfully")
        print("   - game-quality 3D graphics")
        print("   - realistic drone models")
        print("   - advanced lighting")
        print("   ⚠️  may have graphics driver dependencies")
    return success

def test_installations():
    """test all visualization installations"""
    print("\ntesting visualization installations...")
    
    # test basic matplotlib (should always work)
    try:
        import matplotlib.pyplot as plt
        print("✅ Matplotlib (basic): working")
    except ImportError:
        print("❌ Matplotlib (basic): not available")
    
    # test VTK
    try:
        import vtk
        print(f"✅ VTK: working (version {vtk.vtkVersion.GetVTKVersion()})")
    except ImportError:
        print("❌ VTK: not available")
    
    # test Flask and SocketIO
    try:
        import flask
        import flask_socketio
        print("✅ Three.js web server: working")
    except ImportError:
        print("❌ Three.js web server: missing dependencies")
    
    # test Panda3D
    try:
        from direct.showbase.ShowBase import ShowBase
        print("✅ Panda3D: working")
    except ImportError:
        print("❌ Panda3D: not available")

def main():
    """main installation function"""
    print("Drone Swarm Visualization Installer")
    print("=" * 50)
    
    if len(sys.argv) == 1:
        print("usage: python install_visualization.py [option]")
        print("\noptions:")
        print("  all        - install all visualization dependencies")
        print("  vtk        - install VTK for scientific visualization")
        print("  web        - install Flask + SocketIO for Three.js web")
        print("  panda3d    - install Panda3D for enhanced 3D")
        print("  test       - test current installations")
        print("\nrecommended for most users:")
        print("  python install_visualization.py vtk web")
        return
    
    option = sys.argv[1].lower()
    
    if option == "test":
        test_installations()
        return
    
    success_count = 0
    total_count = 0
    
    if option in ["all", "vtk"]:
        total_count += 1
        if install_vtk():
            success_count += 1
    
    if option in ["all", "web"]:
        total_count += 1
        if install_threejs_web():
            success_count += 1
    
    if option in ["all", "panda3d"]:
        total_count += 1
        if install_panda3d():
            success_count += 1
    
    if total_count == 0:
        print(f"unknown option: {option}")
        return
    
    print(f"\ninstallation completed: {success_count}/{total_count} successful")
    
    if success_count > 0:
        print("\nnext steps:")
        print("1. test installation: python install_visualization.py test")
        print("2. run demos:")
        if check_import('vtk'):
            print("   python run_demo.py vtk")
        if check_import('flask_socketio'):
            print("   python run_demo.py web")
        if check_import('direct.showbase.ShowBase'):
            print("   python run_demo.py enhanced3d")
    
    print("\nfor help and troubleshooting, see:")
    print("  docs/VISUALIZATION_GUIDE.md")

if __name__ == "__main__":
    main()
