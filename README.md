# Drone Swarm Simulation Platform

A modern, web-based multi-agent drone simulation platform with Three.js visualization and reinforcement learning capabilities.

## ✨ Features

### 🌐 Web-Based 3D Visualization
- **Real-time Three.js rendering** - Professional 60+ FPS 3D visualization
- **Interactive controls** - Mouse/touch camera navigation with orbit, pan, zoom
- **Live WebSocket updates** - Real-time simulation data streaming
- **Cross-platform compatibility** - Works in any modern browser
- **No local dependencies** - Just open http://localhost:5000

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

## 🚀 Quick Start

### Installation
```bash
# Clone the repository
git clone <repository-url>
cd sim-drone

# Install dependencies
pip install -r requirements.txt

# Verify installation
python test_cleanup.py
```

### Run Web Visualization Demo
```bash
# Start the web server
python run_demo.py web

# Open your browser to http://localhost:5000
# You'll see real-time 3D drone simulation with interactive controls
```

### Run Basic Simulation
```bash
# Terminal-based simulation with various demos
python run_demo.py basic
```

## 📋 Available Demos

| Demo | Command | Description |
|------|---------|-------------|
| **Web Visualization** ⭐ | `python run_demo.py web` | Interactive 3D visualization in browser |
| **Basic Swarm** | `python run_demo.py basic` | Swarm coordination and flocking behaviors |
| **Payload Delivery** | `python run_demo.py payload` | Multi-drone delivery mission scenarios |
| **Real-time Training** | `python run_demo.py realtime` | Watch RL training with live visualization |
| **Reward System** | `python run_demo.py rewards` | Advanced reward function demonstrations |
| **RL Interface** | `python run_demo.py rl` | Reinforcement learning environment testing |
| **GPU Acceleration** | `python run_demo.py gpu` | GPU-accelerated training examples |

## 🏗️ Project Structure

```
sim-drone/
├── src/
│   ├── core/                    # Core simulation components
│   │   ├── drone.py            # Drone physics and behavior
│   │   ├── environment.py      # 3D environment management
│   │   ├── payload.py          # Payload delivery system
│   │   └── visualization.py    # Matplotlib plotting
│   ├── environments/           # Simulation environments
│   │   ├── swarm_environment.py        # Base multi-agent environment
│   │   ├── payload_delivery_env.py     # Delivery mission scenarios
│   │   └── curriculum_environment.py   # Progressive training
│   └── web/                    # Three.js Web Interface ⭐
│       ├── threejs_server.py   # Flask + SocketIO web server
│       ├── templates/index.html # Web interface
│       └── static/
│           ├── js/drone-visualizer.js  # Three.js 3D visualization
│           ├── css/style.css           # Professional UI styling
│           └── models/Simple-Quadcopter.glb # 3D drone model
├── demos/                      # Example scripts and demonstrations
├── training/                   # Machine learning training modules
│   ├── mappo.py               # Multi-Agent PPO implementation
│   └── train_simple.py        # Simple training workflows
├── run_demo.py                # Demo launcher script
└── requirements.txt           # Python dependencies
```

## 🎮 Web Interface Controls

### Camera Navigation
- **Left Mouse + Drag**: Rotate camera around scene
- **Right Mouse + Drag**: Pan camera view  
- **Mouse Wheel**: Zoom in/out
- **Camera Presets**: Overview, Follow, Side View buttons

### Simulation Controls
- **▶️ Start**: Begin real-time simulation updates
- **⏸️ Stop**: Pause simulation updates
- **🔄 Reset**: Reset simulation to initial state

### View Options
- **Flight Paths**: Toggle drone trajectory trails
- **Grid**: Show/hide 3D reference grid
- **Statistics**: Toggle live performance metrics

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
- **Heuristic baselines** for comparison
- **Custom reward functions** for different objectives

### Training with Visualization
```bash
# Start training with live web visualization
python run_demo.py realtime

# Choose from available scenarios:
# 1. Quick MAPPO Demo (2-3 minutes)
# 2. Heuristic Baseline (1 minute)  
# 3. Extended Training (8-10 minutes)

# Then open http://localhost:5000 to watch training progress
```

### Environment Interface
```python
from src.environments.payload_delivery_env import PayloadDeliveryEnvironment

# Create environment
env = PayloadDeliveryEnvironment(
    num_drones=4,
    env_bounds=(30, 30, 20),
    num_payloads=3
)

# Standard Gym interface
obs = env.reset()
actions = policy.predict(obs)  # Your RL policy
obs, reward, done, info = env.step(actions)
```

## ⚙️ Requirements

### System Requirements
- **Python**: 3.8+ (tested on 3.8, 3.9, 3.10, 3.11)
- **OS**: Linux, macOS, Windows
- **Browser**: Modern browser with WebGL support
- **RAM**: 4GB+ (8GB+ recommended for training)
- **GPU**: Optional but recommended for training

### Dependencies
- **Core**: numpy, torch, matplotlib, gym/gymnasium
- **Web**: flask, flask-socketio, eventlet
- **ML**: scipy, psutil for performance monitoring

## 🔧 Development

### Adding New Environments
```python
# Create new environment in src/environments/
class MyEnvironment(SwarmEnvironment):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Your initialization
    
    def step(self, actions):
        # Your step logic
        return obs, reward, done, info
```

### Extending Web Visualization
```javascript
// Modify src/web/static/js/drone-visualizer.js
class DroneVisualizer {
    updateScene(sceneData) {
        // Add your custom visualization elements
    }
}
```

### Custom Training Algorithms
```python
# Add to training/ directory
class MyTrainer:
    def train(self, env):
        # Your training loop
        pass
```

## 🐛 Troubleshooting

### Web Visualization Not Loading
1. Check firewall settings for port 5000
2. Verify Flask-SocketIO installation: `pip install flask-socketio`
3. Try different port: Modify port in `run_demo.py`

### Training Issues
1. Ensure sufficient RAM (8GB+ for larger swarms)
2. Check GPU availability: `python -c "import torch; print(torch.cuda.is_available())"`
3. Reduce number of drones if experiencing performance issues

### Import Errors
1. Run verification: `python test_cleanup.py`
2. Reinstall dependencies: `pip install -r requirements.txt --force-reinstall`
3. Check Python version: `python --version` (need 3.8+)

## 📊 Performance Tips

### Optimization
- **Reduce drone count** for better FPS during development
- **Use headless mode** on servers: Set `enable_realtime_viz=False`
- **Limit trail length** in web interface for better performance
- **Close other browser tabs** when running intensive simulations

### Scaling
- **Distributed training**: Run training on server, visualization on local machine
- **Batch processing**: Use `train_simple.py` for headless batch training
- **GPU acceleration**: Enable CUDA for faster neural network training

## 🎯 Use Cases

### Research & Development
- **Multi-agent AI research** with visualization capabilities
- **Swarm robotics** algorithm development and testing
- **Reinforcement learning** in continuous 3D environments
- **Drone coordination** strategy development

### Education & Demonstration
- **Interactive learning** with real-time 3D visualization
- **Algorithm comparison** with side-by-side analysis
- **Public demonstrations** via web interface
- **Remote collaboration** through shared web access

### Commercial Applications
- **Delivery optimization** for drone logistics companies
- **Fleet management** strategy development
- **Safety testing** in simulated environments
- **Training data generation** for real-world deployment

## 📚 Documentation

- `CLEANUP_SUMMARY.md` - Detailed cleanup and refactoring notes
- `test_cleanup.py` - Automated verification of project functionality
- `install_dependencies.py` - Guided installation script
- Source code documentation - Comprehensive docstrings throughout

## 🤝 Contributing

We welcome contributions! The clean project structure makes it easy to:

1. **Add new environments** in `src/environments/`
2. **Extend web visualization** in `src/web/static/`
3. **Implement new training algorithms** in `training/`
4. **Create demos** in `demos/`

## 📄 License

[Your License Here]

## 🙏 Acknowledgments

This project demonstrates modern best practices in:
- Multi-agent reinforcement learning
- Real-time web visualization
- Scalable simulation architecture
- Cross-platform compatibility

---

**Ready to start? Run `python run_demo.py web` and open http://localhost:5000 to see your drone swarm in action!** 🚁✨