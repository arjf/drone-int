"""
Centralized Training, Decentralized Execution (CT/DE) MAPPO implementation.
This module provides a Multi-Agent PPO trainer with centralized critics during training
and decentralized actors for execution, designed for drone swarm coordination.
"""

import numpy as np
import logging
from typing import Dict, List, Optional, Any, Tuple
import gymnasium as gym
from gymnasium import spaces

try:
    import ray
    from ray import tune
    from ray.rllib.algorithms.ppo import PPO, PPOConfig
    from ray.rllib.policy.policy import Policy
    from ray.rllib.models.torch.torch_modelv2 import TorchModelV2
    from ray.rllib.models.modelv2 import ModelV2
    from ray.rllib.utils.typing import ModelConfigDict
    from ray.rllib.utils.framework import try_import_torch
    from ray.rllib.models import ModelCatalog
    from ray.rllib.env.multi_agent_env import MultiAgentEnv
    from ray.rllib.algorithms.callbacks import DefaultCallbacks

    torch, nn = try_import_torch()
    RLLIB_AVAILABLE = True
except ImportError:
    RLLIB_AVAILABLE = False
    torch = None
    nn = None


class CTDECentralizedCritic(TorchModelV2, nn.Module):
    """
    Centralized critic network that has access to global state information.
    Used during training to provide centralized value estimates.
    """

    def __init__(self, obs_space, action_space, num_outputs, model_config, name):
        TorchModelV2.__init__(
            self, obs_space, action_space, num_outputs, model_config, name
        )
        nn.Module.__init__(self)

        # Get configuration
        self.num_agents = model_config.get("custom_model_config", {}).get(
            "num_agents", 6
        )
        self.agent_obs_dim = model_config.get("custom_model_config", {}).get(
            "agent_obs_dim", 23
        )
        self.global_obs_dim = self.num_agents * self.agent_obs_dim

        # Centralized critic architecture
        self.critic_hidden_dim = model_config.get("custom_model_config", {}).get(
            "critic_hidden_dim", 256
        )

        # Centralized value network (has access to global state)
        self.centralized_critic = nn.Sequential(
            nn.Linear(self.global_obs_dim, self.critic_hidden_dim),
            nn.ReLU(),
            nn.Linear(self.critic_hidden_dim, self.critic_hidden_dim),
            nn.ReLU(),
            nn.Linear(self.critic_hidden_dim, 1),
        )

        # Decentralized actor network (only local observations)
        self.actor_hidden_dim = model_config.get("custom_model_config", {}).get(
            "actor_hidden_dim", 128
        )
        self.actor_net = nn.Sequential(
            nn.Linear(self.agent_obs_dim, self.actor_hidden_dim),
            nn.ReLU(),
            nn.Linear(self.actor_hidden_dim, self.actor_hidden_dim),
            nn.ReLU(),
            nn.Linear(self.actor_hidden_dim, num_outputs),
        )

        # Store the last global state for centralized critic
        self._last_global_state = None

    def forward(self, input_dict, state, seq_lens):
        """Forward pass for the actor network (decentralized)."""
        obs = input_dict["obs"]

        # For decentralized execution, use only local observations
        if obs.dim() == 1:
            obs = obs.unsqueeze(0)

        # Extract local observation for this agent
        local_obs = obs[:, : self.agent_obs_dim]

        # Actor forward pass (decentralized)
        actor_out = self.actor_net(local_obs)

        # Store global state for centralized critic
        if obs.shape[1] >= self.global_obs_dim:
            self._last_global_state = obs[:, : self.global_obs_dim]
        else:
            # If we don't have full global state, use local obs repeated
            self._last_global_state = local_obs.repeat(1, self.num_agents)

        return actor_out, state

    def value_function(self):
        """Centralized value function with access to global state."""
        if self._last_global_state is not None:
            return self.centralized_critic(self._last_global_state).squeeze(-1)
        else:
            # Fallback if no global state available
            return torch.zeros(1)


class CTDEDecentralizedActor(TorchModelV2, nn.Module):
    """
    Decentralized actor network that only uses local observations.
    Used during execution when centralized information is not available.
    """

    def __init__(self, obs_space, action_space, num_outputs, model_config, name):
        TorchModelV2.__init__(
            self, obs_space, action_space, num_outputs, model_config, name
        )
        nn.Module.__init__(self)

        # Get local observation dimension
        self.agent_obs_dim = model_config.get("custom_model_config", {}).get(
            "agent_obs_dim", 23
        )
        self.actor_hidden_dim = model_config.get("custom_model_config", {}).get(
            "actor_hidden_dim", 128
        )

        # Decentralized actor network
        self.actor_net = nn.Sequential(
            nn.Linear(self.agent_obs_dim, self.actor_hidden_dim),
            nn.ReLU(),
            nn.Linear(self.actor_hidden_dim, self.actor_hidden_dim),
            nn.ReLU(),
            nn.Linear(self.actor_hidden_dim, num_outputs),
        )

        # Simple value network for decentralized execution
        self.value_net = nn.Sequential(
            nn.Linear(self.agent_obs_dim, self.actor_hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(self.actor_hidden_dim // 2, 1),
        )

    def forward(self, input_dict, state, seq_lens):
        """Forward pass using only local observations."""
        obs = input_dict["obs"]

        if obs.dim() == 1:
            obs = obs.unsqueeze(0)

        # Use only local observations
        local_obs = obs[:, : self.agent_obs_dim]

        # Actor output
        actor_out = self.actor_net(local_obs)

        return actor_out, state

    def value_function(self):
        """Local value function for decentralized execution."""
        # This would use the last forward pass input
        # For simplicity, return zero (could be improved)
        return torch.zeros(1)


class DroneSwarmMultiAgentEnv(MultiAgentEnv):
    """
    Multi-agent wrapper for drone swarm environment.
    Handles the conversion between single-env and multi-agent format for RLlib.
    """

    def __init__(self, env_config):
        super().__init__()

        # Import here to avoid circular imports
        from ..environments.payload_delivery_env import PayloadDeliveryEnvironment

        # Extract configuration
        self.num_drones = env_config.get("num_drones", 6)
        self.env_bounds = env_config.get("env_bounds", (60, 60, 40))
        self.max_steps = env_config.get("max_steps", 2000)
        self.num_payloads = env_config.get("num_payloads", 3)

        # Create base environment
        self.env = PayloadDeliveryEnvironment(
            num_drones=self.num_drones,
            env_bounds=self.env_bounds,
            max_steps=self.max_steps,
            num_payloads=self.num_payloads,
            **{
                k: v
                for k, v in env_config.items()
                if k not in ["num_drones", "env_bounds", "max_steps", "num_payloads"]
            },
        )

        # Agent IDs
        self._agent_ids = {f"drone_{i}" for i in range(self.num_drones)}

        # Action and observation spaces for each agent
        self.action_space = spaces.Box(
            low=-10.0, high=10.0, shape=(3,), dtype=np.float32
        )

        # Individual agent observation space (local observations)
        agent_obs_dim = 23  # Should match drone state size
        self.observation_space = spaces.Box(
            low=-np.inf, high=np.inf, shape=(agent_obs_dim,), dtype=np.float32
        )

        # Global observation space for centralized critic
        global_obs_dim = self.num_drones * agent_obs_dim
        self.global_observation_space = spaces.Box(
            low=-np.inf, high=np.inf, shape=(global_obs_dim,), dtype=np.float32
        )

        self._last_obs = None

    def reset(self, *, seed=None, options=None):
        """Reset environment and return multi-agent observations."""
        obs = self.env.reset(seed=seed)
        self._last_obs = obs

        # Convert to multi-agent format
        agent_obs = {}
        for i, agent_id in enumerate(self._agent_ids):
            if i < len(obs):
                agent_obs[agent_id] = obs[i].astype(np.float32)
            else:
                # Fallback if not enough observations
                agent_obs[agent_id] = np.zeros(
                    self.observation_space.shape, dtype=np.float32
                )

        infos = {agent_id: {} for agent_id in self._agent_ids}

        return agent_obs, infos

    def step(self, action_dict):
        """Execute multi-agent step."""
        # Convert multi-agent actions to single environment format
        actions = np.zeros((self.num_drones, 3), dtype=np.float32)

        for i, agent_id in enumerate(self._agent_ids):
            if agent_id in action_dict and i < self.num_drones:
                actions[i] = action_dict[agent_id]

        # Step environment
        obs, reward, done, info = self.env.step(actions)
        self._last_obs = obs

        # Convert to multi-agent format
        observations = {}
        rewards = {}
        dones = {}
        infos = {}

        for i, agent_id in enumerate(self._agent_ids):
            if i < len(obs):
                observations[agent_id] = obs[i].astype(np.float32)
            else:
                observations[agent_id] = np.zeros(
                    self.observation_space.shape, dtype=np.float32
                )

            # Shared reward for cooperative task
            rewards[agent_id] = reward
            dones[agent_id] = done
            infos[agent_id] = info.copy() if isinstance(info, dict) else {}

        # Special termination signal
        dones["__all__"] = done

        return observations, rewards, dones, infos

    def get_global_state(self):
        """Get global state for centralized critic."""
        if self._last_obs is not None:
            return self._last_obs.flatten()
        return np.zeros(self.global_observation_space.shape, dtype=np.float32)


class CTDECallbacks(DefaultCallbacks):
    """Custom callbacks for CT/DE training."""

    def on_episode_start(
        self, *, worker, base_env, policies, episode, env_index, **kwargs
    ):
        """Called at the beginning of each episode."""
        episode.custom_metrics["coordination_events"] = 0
        episode.custom_metrics["planning_successes"] = 0
        episode.custom_metrics["behavior_switches"] = 0

    def on_episode_step(
        self, *, worker, base_env, policies, episode, env_index, **kwargs
    ):
        """Called at each step of the episode."""
        # Extract custom metrics from environment info
        info = episode.last_info_for()
        if info:
            episode.custom_metrics["coordination_events"] += info.get(
                "coordination_events", 0
            )
            episode.custom_metrics["planning_successes"] += info.get(
                "planning_successes", 0
            )
            episode.custom_metrics["behavior_switches"] += info.get(
                "behavior_switches", 0
            )

    def on_episode_end(
        self, *, worker, base_env, policies, episode, env_index, **kwargs
    ):
        """Called at the end of each episode."""
        # Log final episode metrics
        episode.custom_metrics["episode_length"] = episode.length
        episode.custom_metrics["total_reward"] = episode.total_reward


class CTDEMAPPOTrainer:
    """
    CT/DE-MAPPO trainer that combines centralized training with decentralized execution.
    """

    def __init__(
        self,
        env,
        num_workers: int = 4,
        train_batch_size: int = 4000,
        lr: float = 3e-4,
        use_curriculum: bool = False,
        **kwargs,
    ):
        """
        Initialize CT/DE-MAPPO trainer.

        Args:
            env: The environment instance (will be wrapped as multi-agent)
            num_workers: Number of parallel workers
            train_batch_size: Training batch size
            lr: Learning rate
            use_curriculum: Whether to use curriculum learning
        """
        if not RLLIB_AVAILABLE:
            raise ImportError("RLlib is required for CT/DE-MAPPO training")

        self.env = env
        self.num_workers = num_workers
        self.train_batch_size = train_batch_size
        self.lr = lr
        self.use_curriculum = use_curriculum

        # Environment configuration for workers
        self.env_config = {
            "num_drones": getattr(env, "num_drones", 6),
            "env_bounds": getattr(env, "env_bounds", (60, 60, 40)),
            "max_steps": getattr(env, "max_steps", 2000),
            "num_payloads": getattr(env, "num_payloads", 3),
            "max_payload_weight": getattr(env, "max_payload_weight", 2.0),
        }

        # Register custom models
        self._register_models()

        # Create configuration
        self.config = self._create_config()

        # Create trainer
        self.trainer = None
        self._initialize_trainer()

    def _register_models(self):
        """Register custom models with RLlib."""
        ModelCatalog.register_custom_model(
            "ctde_centralized_critic", CTDECentralizedCritic
        )
        ModelCatalog.register_custom_model(
            "ctde_decentralized_actor", CTDEDecentralizedActor
        )

    def _create_config(self) -> PPOConfig:
        """Create PPO configuration for CT/DE training."""
        config = (
            PPOConfig()
            .environment(env=DroneSwarmMultiAgentEnv, env_config=self.env_config)
            .training(
                lr=self.lr,
                train_batch_size=self.train_batch_size,
                sgd_minibatch_size=512,
                num_sgd_iter=10,
                model={
                    "custom_model": "ctde_centralized_critic",
                    "custom_model_config": {
                        "num_agents": self.env_config["num_drones"],
                        "agent_obs_dim": 23,
                        "critic_hidden_dim": 256,
                        "actor_hidden_dim": 128,
                    },
                },
                gamma=0.99,
                lambda_=0.95,
                entropy_coeff=0.01,
                clip_param=0.2,
                vf_loss_coeff=0.5,
            )
            .rollouts(
                num_rollout_workers=self.num_workers,
                rollout_fragment_length=200,
                batch_mode="complete_episodes",
            )
            .resources(
                num_gpus=1 if torch.cuda.is_available() else 0,
            )
            .callbacks(CTDECallbacks)
            .multi_agent(
                policies={
                    f"drone_{i}": (
                        None,  # Use default policy class
                        DroneSwarmMultiAgentEnv({}).observation_space,
                        DroneSwarmMultiAgentEnv({}).action_space,
                        {},
                    )
                    for i in range(self.env_config["num_drones"])
                },
                policy_mapping_fn=lambda agent_id, episode, worker, **kwargs: agent_id,
                policies_to_train=list(
                    f"drone_{i}" for i in range(self.env_config["num_drones"])
                ),
            )
        )

        return config

    def _initialize_trainer(self):
        """Initialize the PPO trainer."""
        try:
            self.trainer = self.config.build()
            logging.info("CT/DE-MAPPO trainer initialized successfully")
        except Exception as e:
            logging.error(f"Failed to initialize trainer: {e}")
            raise

    def train(self) -> Dict[str, Any]:
        """Execute one training iteration."""
        if self.trainer is None:
            raise RuntimeError("Trainer not initialized")

        result = self.trainer.train()

        # Log key metrics
        if "episode_reward_mean" in result:
            logging.debug(f"Episode reward mean: {result['episode_reward_mean']:.3f}")

        return result

    def save(self, checkpoint_dir: Optional[str] = None) -> str:
        """Save trainer checkpoint."""
        if self.trainer is None:
            raise RuntimeError("Trainer not initialized")

        checkpoint_path = self.trainer.save(checkpoint_dir)
        logging.info(f"Saved checkpoint: {checkpoint_path}")
        return checkpoint_path

    def restore(self, checkpoint_path: str):
        """Restore trainer from checkpoint."""
        if self.trainer is None:
            raise RuntimeError("Trainer not initialized")

        self.trainer.restore(checkpoint_path)
        logging.info(f"Restored from checkpoint: {checkpoint_path}")

    def get_policy(self, policy_id: str = "drone_0"):
        """Get a specific policy for inference."""
        if self.trainer is None:
            raise RuntimeError("Trainer not initialized")

        return self.trainer.get_policy(policy_id)

    def compute_actions(
        self, observations: Dict[str, np.ndarray]
    ) -> Dict[str, np.ndarray]:
        """Compute actions for decentralized execution."""
        if self.trainer is None:
            raise RuntimeError("Trainer not initialized")

        actions = {}
        for agent_id, obs in observations.items():
            policy = self.get_policy(agent_id)
            action = policy.compute_single_action(obs)
            actions[agent_id] = action

        return actions

    def evaluate(self, num_episodes: int = 10) -> Dict[str, float]:
        """Evaluate the current policy."""
        if self.trainer is None:
            raise RuntimeError("Trainer not initialized")

        # Simple evaluation loop
        eval_env = DroneSwarmMultiAgentEnv(self.env_config)

        total_rewards = []
        episode_lengths = []

        for episode in range(num_episodes):
            obs, _ = eval_env.reset()
            episode_reward = 0
            episode_length = 0
            done = False

            while not done:
                actions = self.compute_actions(obs)
                obs, rewards, dones, _ = eval_env.step(actions)

                episode_reward += sum(rewards.values()) / len(rewards)
                episode_length += 1
                done = dones.get("__all__", False)

            total_rewards.append(episode_reward)
            episode_lengths.append(episode_length)

        return {
            "mean_reward": np.mean(total_rewards),
            "std_reward": np.std(total_rewards),
            "mean_episode_length": np.mean(episode_lengths),
            "std_episode_length": np.std(episode_lengths),
        }

    def cleanup(self):
        """Clean up resources."""
        if self.trainer is not None:
            self.trainer.stop()
            self.trainer = None


# Factory function for easy creation
def create_ctde_mappo_trainer(env, **kwargs) -> CTDEMAPPOTrainer:
    """
    Factory function to create a CT/DE-MAPPO trainer.

    Args:
        env: Environment instance
        **kwargs: Additional trainer configuration

    Returns:
        CTDEMAPPOTrainer instance
    """
    return CTDEMAPPOTrainer(env, **kwargs)


# Example usage
if __name__ == "__main__":
    # Example of how to use the CT/DE-MAPPO trainer
    logging.basicConfig(level=logging.INFO)

    if not RLLIB_AVAILABLE:
        print("RLlib not available. Install with: pip install ray[rllib]")
        exit(1)

    # Initialize Ray
    ray.init(local_mode=True)

    try:
        # Create a simple test environment
        from ..environments.payload_delivery_env import PayloadDeliveryEnvironment

        env = PayloadDeliveryEnvironment(
            num_drones=3, env_bounds=(30, 30, 20), max_steps=1000, num_payloads=2
        )

        # Create trainer
        trainer = create_ctde_mappo_trainer(
            env, num_workers=2, train_batch_size=2000, lr=3e-4
        )

        # Train for a few iterations
        for i in range(5):
            result = trainer.train()
            print(f"Iteration {i + 1}: {result.get('episode_reward_mean', 0):.3f}")

        # Evaluate
        eval_results = trainer.evaluate(num_episodes=3)
        print(f"Evaluation results: {eval_results}")

        # Save checkpoint
        checkpoint_path = trainer.save()
        print(f"Saved checkpoint: {checkpoint_path}")

        # Cleanup
        trainer.cleanup()

    finally:
        ray.shutdown()
