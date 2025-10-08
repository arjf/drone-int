# Drone Swarm Simulation Platform

A modern, web-based multi-agent drone simulation platform with Three.js visualization and reinforcement learning capabilities.

## ✨ Features

### 🌐 Web-Based 3D Visualization
- **Real-time Three.js rendering** - Professional 60+ FPS 3D visualization
- **Live WebSocket updates** - Real-time simulation data streaming
- **Cross-platform compatibility** - Works in any modern browser

### 🤖 Multi-Agent Reinforcement Learning
- **MAPPO** (Multi-Agent Proximal Policy Optimization) training
- **Payload delivery scenarios** with pickup and drop-off missions
- **Swarm coordination** behaviors and formation flying
- **Curriculum learning** for progressive difficulty training
- **Real-time training visualization** - Watch agents learn live

### 🚁 Advanced Drone Simulation
- **Physics-based dynamics** - Realistic drone movement and constraints
- **Battery management** - Energy consumption and charging strategies
- **Obstacle avoidance** - 3D spatial awareness and collision detection
- **Communication systems** - Drone-to-drone message passing
- **Scalable architecture** - Support for dozens of simultaneous drones

## Quick Start

### Installation
# Install dependencies
pip install -r requirements.txt


## 🧪 Web Visualization Features

### Real-time 3D Scene
- **Drone Models**: Detailed 3D quadcopter with realistic appearance
- **Flight Trails**: Beautiful colored paths showing movement history
- **Payload System**: Orange pickup points, cyan delivery points, golden payloads
- **Environment**: 3D obstacles, boundaries, and target zones
- **Professional Lighting**: Ambient, directional, and point lighting

### Live Statistics Dashboard
- **Active Drones**: Real-time count of operational drones
- **Delivery Metrics**: Success rates and completion statistics
- **Performance Data**: Individual drone success rates and metrics
- **Update Frequency**: FPS monitoring and connection status

### Interactive Features
- **Multi-client Support**: Multiple browsers can view simultaneously
- **Real-time Updates**: WebSocket streaming for live data
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Professional UI**: Modern dark theme with smooth animations

## 🔬 Reinforcement Learning

### Supported Algorithms
- **MAPPO** (Multi-Agent Proximal Policy Optimization)

## ⚙️ Requirements

### System Requirements
- **Python**: 3.8+
- **OS**: Linux, macOS, Windows
- **Browser**: Modern browser with WebGL support
- **RAM**: 4GB+ (8GB+ recommended for training)
- **GPU**: Optional but recommended for training

### Dependencies
- **Core**: numpy, torch, matplotlib, gym/gymnasium
- **Web**: flask, flask-socketio, eventlet
- **ML**: scipy, psutil for performance monitoring
