# Project Structure

The sim-drone project has been reorganized into a logical folder structure for better maintainability and development workflow.

## Directory Layout

```
sim-drone/
├── src/                    # Core source code
│   ├── core/              # Basic classes and core functionality
│   │   ├── drone.py       # Drone class with physics and behavior
│   │   ├── environment.py # 3D environment with obstacles and targets
│   │   ├── payload.py     # Payload and payload management
│   │   └── visualization.py # 3D visualization and plotting
│   └── environments/      # Environment implementations
│       ├── swarm_environment.py      # Base swarm environment
│       ├── payload_delivery_env.py   # Payload delivery environment
│       └── curriculum_environment.py # Curriculum learning environment
├── training/              # Training algorithms and scripts
│   ├── mappo.py           # MAPPO algorithm with GPU optimization
│   ├── train_simple.py    # Simple training script
│   ├── train_mappo_delivery.py # Full MAPPO training pipeline
│   └── train_curriculum.py # Curriculum learning training
├── demos/                 # Demonstration scripts
│   ├── demo.py            # Basic swarm demonstrations
│   ├── demo_payload_delivery.py # Payload delivery demos
│   ├── demo_reward_improvements.py # Reward system comparison
│   ├── gpu_demo.py        # GPU acceleration demonstrations
│   └── rl_example.py      # Reinforcement learning example
├── docs/                  # Documentation
│   ├── README.md          # Main project documentation
│   ├── CHANGELOG.md       # Version history and changes
│   └── REWARD_SYSTEM_IMPROVEMENTS.md # Technical notes on improvements
├── utils/                 # Utility scripts
│   └── install_pytorch.py # PyTorch installation helper
├── results/               # Training results and outputs
│   ├── simple_results/    # Results from simple training
│   ├── curriculum_results/ # Results from curriculum training
│   └── mappo_results/     # Results from MAPPO training
├── run_demo.py           # Demo launcher script
├── run_training.py       # Training launcher script
└── requirements.txt      # Python dependencies
```

## Quick Start

### Running Demos

Use the demo launcher for easy access to demonstrations:

```bash
# Basic swarm coordination
python run_demo.py basic

# Payload delivery demonstrations
python run_demo.py payload

# Reward system improvements comparison
python run_demo.py rewards

# GPU acceleration demo
python run_demo.py gpu

# Reinforcement learning example
python run_demo.py rl
```

### Running Training

Use the training launcher for training scripts:

```bash
# Simple training with MAPPO
python run_training.py simple --mode mappo --episodes 100 --device cuda

# Full MAPPO training pipeline
python run_training.py mappo --episodes 500 --num_drones 4

# Curriculum learning training
python run_training.py curriculum --episodes 200 --device cuda
```

### Direct Access

You can also run scripts directly from their folders:

```bash
# Run training directly
cd training
python train_simple.py --mode mappo --episodes 50

# Run demos directly  
cd demos
python demo.py basic
```

## Import Structure

The reorganized code uses relative imports within packages:

```python
# Core functionality
from src.core.drone import Drone
from src.core.payload import Payload, PayloadManager
from src.environments.payload_delivery_env import PayloadDeliveryEnvironment

# Training
from training.mappo import MAPPOTrainer, GPUManager
```

## Development

### Adding New Components

- **Core classes**: Add to `src/core/`
- **Environment variants**: Add to `src/environments/`
- **Training algorithms**: Add to `training/`
- **Demonstrations**: Add to `demos/`
- **Documentation**: Add to `docs/`

### Package Structure

Each package has an `__init__.py` file that exports commonly used classes:

```python
# src/__init__.py exports all main classes
from src import Drone, PayloadDeliveryEnvironment, MAPPOTrainer

# Individual packages export their components
from src.core import Drone, Payload
from src.environments import SwarmEnvironment
```

## Benefits of New Structure

1. **Logical Organization**: Related files are grouped together
2. **Clear Dependencies**: Import structure shows component relationships
3. **Easy Navigation**: Find components quickly in organized folders
4. **Maintainable**: Changes to one component don't affect unrelated code
5. **Extensible**: Easy to add new environments, algorithms, or demos
6. **Professional**: Standard Python package structure

## Migration Notes

- All import paths have been updated to work with the new structure
- Launcher scripts provide backward compatibility for common use cases
- Results from previous training runs have been preserved in `results/`
- All functionality remains the same, only the organization has changed

For detailed documentation on specific components, see the individual files or the main README in `docs/README.md`.
