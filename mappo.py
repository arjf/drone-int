import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
from torch.distributions import Normal
from typing import List, Dict, Tuple, Optional
import matplotlib.pyplot as plt
from collections import deque
import pickle

class Actor(nn.Module):
    """Actor network for MAPPO."""
    
    def __init__(self, state_dim: int, action_dim: int, hidden_dim: int = 256):
        super(Actor, self).__init__()
        
        self.net = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, action_dim)
        )
        
        # Log standard deviation for action distribution
        self.log_std = nn.Parameter(torch.zeros(action_dim))
        
    def forward(self, state):
        mean = self.net(state)
        std = torch.exp(self.log_std.clamp(-20, 2))  # Clamp for numerical stability
        return mean, std
    
    def act(self, state, deterministic=False):
        mean, std = self.forward(state)
        
        if deterministic:
            return mean
        else:
            dist = Normal(mean, std)
            action = dist.sample()
            log_prob = dist.log_prob(action).sum(-1)
            return action, log_prob
    
    def evaluate(self, state, action):
        mean, std = self.forward(state)
        dist = Normal(mean, std)
        log_prob = dist.log_prob(action).sum(-1)
        entropy = dist.entropy().sum(-1)
        return log_prob, entropy

class Critic(nn.Module):
    """Critic network for MAPPO."""
    
    def __init__(self, state_dim: int, hidden_dim: int = 256):
        super(Critic, self).__init__()
        
        self.net = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1)
        )
    
    def forward(self, state):
        return self.net(state)

class ReplayBuffer:
    """Replay buffer for storing experience."""
    
    def __init__(self, capacity: int = 10000):
        self.capacity = capacity
        self.buffer = deque(maxlen=capacity)
    
    def push(self, state, action, reward, next_state, done, log_prob, value):
        """Store experience tuple."""
        self.buffer.append((state, action, reward, next_state, done, log_prob, value))
    
    def sample(self, batch_size: int):
        """Sample batch of experiences."""
        indices = np.random.choice(len(self.buffer), batch_size, replace=False)
        batch = [self.buffer[i] for i in indices]
        
        states, actions, rewards, next_states, dones, log_probs, values = zip(*batch)
        
        return (
            torch.FloatTensor(states),
            torch.FloatTensor(actions),
            torch.FloatTensor(rewards),
            torch.FloatTensor(next_states),
            torch.BoolTensor(dones),
            torch.FloatTensor(log_probs),
            torch.FloatTensor(values)
        )
    
    def __len__(self):
        return len(self.buffer)

class MAPPOAgent:
    """Multi-Agent Proximal Policy Optimization agent."""
    
    def __init__(self, state_dim: int, action_dim: int, lr: float = 3e-4,
                 gamma: float = 0.99, epsilon: float = 0.2, 
                 value_coef: float = 0.5, entropy_coef: float = 0.01,
                 hidden_dim: int = 256, device: str = 'cpu'):
        """
        Initialize MAPPO agent.
        
        Args:
            state_dim: Dimension of state space
            action_dim: Dimension of action space
            lr: Learning rate
            gamma: Discount factor
            epsilon: PPO clipping parameter
            value_coef: Value function loss coefficient
            entropy_coef: Entropy bonus coefficient
            hidden_dim: Hidden layer dimension
            device: Computing device ('cpu' or 'cuda')
        """
        self.device = device
        self.gamma = gamma
        self.epsilon = epsilon
        self.value_coef = value_coef
        self.entropy_coef = entropy_coef
        
        # Networks
        self.actor = Actor(state_dim, action_dim, hidden_dim).to(device)
        self.critic = Critic(state_dim, hidden_dim).to(device)
        
        # Optimizers
        self.actor_optimizer = optim.Adam(self.actor.parameters(), lr=lr)
        self.critic_optimizer = optim.Adam(self.critic.parameters(), lr=lr)
        
        # Experience buffer
        self.buffer = ReplayBuffer()
        
        # Training statistics
        self.actor_losses = []
        self.critic_losses = []
        self.rewards_history = []
        
    def act(self, state, deterministic=False):
        """Get action from current policy."""
        state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            if deterministic:
                action = self.actor.act(state_tensor, deterministic=True)
                return action.cpu().numpy().flatten()
            else:
                action, log_prob = self.actor.act(state_tensor)
                value = self.critic(state_tensor)
                
                return (action.cpu().numpy().flatten(), 
                       log_prob.cpu().numpy().item(),
                       value.cpu().numpy().item())
    
    def store_experience(self, state, action, reward, next_state, done, log_prob, value):
        """Store experience in buffer."""
        self.buffer.push(state, action, reward, next_state, done, log_prob, value)
    
    def compute_gae(self, rewards, values, next_values, dones, gae_lambda=0.95):
        """Compute Generalized Advantage Estimation."""
        advantages = []
        gae = 0
        
        for i in reversed(range(len(rewards))):
            if i == len(rewards) - 1:
                next_value = next_values[i] if not dones[i] else 0
            else:
                next_value = values[i + 1]
            
            delta = rewards[i] + self.gamma * next_value - values[i]
            gae = delta + self.gamma * gae_lambda * gae * (1 - dones[i])
            advantages.insert(0, gae)
        
        return torch.FloatTensor(advantages)
    
    def update(self, batch_size=64, epochs=10):
        """Update actor and critic networks."""
        if len(self.buffer) < batch_size:
            return
        
        # Sample from buffer
        states, actions, rewards, next_states, dones, old_log_probs, values = self.buffer.sample(batch_size)
        
        states = states.to(self.device)
        actions = actions.to(self.device)
        rewards = rewards.to(self.device)
        next_states = next_states.to(self.device)
        old_log_probs = old_log_probs.to(self.device)
        values = values.to(self.device)
        
        # Compute next values for GAE
        with torch.no_grad():
            next_values = self.critic(next_states).squeeze()
        
        # Compute advantages using GAE
        advantages = self.compute_gae(rewards.cpu().numpy(), 
                                    values.cpu().numpy(),
                                    next_values.cpu().numpy(), 
                                    dones.cpu().numpy())
        advantages = advantages.to(self.device)
        
        # Normalize advantages
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)
        
        # Compute returns
        returns = advantages + values
        
        # Multiple epochs of updates
        for _ in range(epochs):
            # Evaluate current policy
            new_log_probs, entropy = self.actor.evaluate(states, actions)
            new_values = self.critic(states).squeeze()
            
            # Compute ratio
            ratio = torch.exp(new_log_probs - old_log_probs)
            
            # Clipped objective
            surr1 = ratio * advantages
            surr2 = torch.clamp(ratio, 1 - self.epsilon, 1 + self.epsilon) * advantages
            actor_loss = -torch.min(surr1, surr2).mean()
            
            # Value loss
            value_loss = F.mse_loss(new_values, returns)
            
            # Entropy bonus
            entropy_loss = -entropy.mean()
            
            # Total losses
            total_actor_loss = actor_loss + self.entropy_coef * entropy_loss
            total_critic_loss = self.value_coef * value_loss
            
            # Update actor
            self.actor_optimizer.zero_grad()
            total_actor_loss.backward()
            torch.nn.utils.clip_grad_norm_(self.actor.parameters(), 0.5)
            self.actor_optimizer.step()
            
            # Update critic
            self.critic_optimizer.zero_grad()
            total_critic_loss.backward()
            torch.nn.utils.clip_grad_norm_(self.critic.parameters(), 0.5)
            self.critic_optimizer.step()
        
        # Store losses for monitoring
        self.actor_losses.append(actor_loss.item())
        self.critic_losses.append(value_loss.item())
    
    def save(self, filepath: str):
        """Save model parameters."""
        torch.save({
            'actor_state_dict': self.actor.state_dict(),
            'critic_state_dict': self.critic.state_dict(),
            'actor_optimizer_state_dict': self.actor_optimizer.state_dict(),
            'critic_optimizer_state_dict': self.critic_optimizer.state_dict(),
        }, filepath)
    
    def load(self, filepath: str):
        """Load model parameters."""
        checkpoint = torch.load(filepath, map_location=self.device)
        self.actor.load_state_dict(checkpoint['actor_state_dict'])
        self.critic.load_state_dict(checkpoint['critic_state_dict'])
        self.actor_optimizer.load_state_dict(checkpoint['actor_optimizer_state_dict'])
        self.critic_optimizer.load_state_dict(checkpoint['critic_optimizer_state_dict'])

class MAPPOTrainer:
    """Multi-agent trainer using MAPPO."""
    
    def __init__(self, env, state_dim: int, action_dim: int, num_agents: int,
                 lr: float = 3e-4, device: str = 'cpu'):
        """
        Initialize MAPPO trainer.
        
        Args:
            env: Multi-agent environment
            state_dim: State dimension per agent
            action_dim: Action dimension per agent
            num_agents: Number of agents
            lr: Learning rate
            device: Computing device
        """
        self.env = env
        self.num_agents = num_agents
        self.device = device
        
        # Create agents
        self.agents = []
        for i in range(num_agents):
            agent = MAPPOAgent(state_dim, action_dim, lr=lr, device=device)
            self.agents.append(agent)
        
        # Training statistics
        self.episode_rewards = []
        self.episode_lengths = []
        self.delivery_rates = []
        self.training_metrics = {
            'actor_losses': [],
            'critic_losses': [],
            'payload_deliveries': [],
            'collision_rates': []
        }
    
    def collect_trajectories(self, num_episodes: int = 1):
        """Collect trajectories from environment."""
        total_rewards = []
        
        for episode in range(num_episodes):
            obs = self.env.reset()
            episode_reward = 0
            episode_length = 0
            
            while True:
                # Get actions from all agents
                actions = []
                log_probs = []
                values = []
                
                for i, agent in enumerate(self.agents):
                    if obs[i] is not None:  # Agent is active
                        action, log_prob, value = agent.act(obs[i])
                        actions.append(action)
                        log_probs.append(log_prob)
                        values.append(value)
                    else:
                        actions.append(np.zeros(5))  # Default action (force + pickup + drop)
                        log_probs.append(0.0)
                        values.append(0.0)
                
                # Take step in environment
                next_obs, rewards, done, info = self.env.step(np.array(actions))
                
                # Handle both single reward and per-agent rewards
                if np.isscalar(rewards):
                    # Single global reward - distribute to all agents
                    agent_rewards = [rewards] * len(self.agents)
                else:
                    # Individual agent rewards
                    agent_rewards = rewards
                
                # Store experiences
                for i, agent in enumerate(self.agents):
                    if obs[i] is not None:
                        agent.store_experience(
                            obs[i], actions[i], agent_rewards[i], 
                            next_obs[i] if next_obs[i] is not None else np.zeros_like(obs[i]),
                            done, log_probs[i], values[i]
                        )
                
                episode_reward += np.sum(rewards)
                episode_length += 1
                obs = next_obs
                
                if done:
                    break
            
            total_rewards.append(episode_reward)
            self.episode_rewards.append(episode_reward)
            self.episode_lengths.append(episode_length)
        
        return total_rewards
    
    def train(self, num_episodes: int, update_frequency: int = 10, 
              batch_size: int = 64, verbose: bool = True):
        """Train all agents using MAPPO."""
        print(f"Starting MAPPO training for {num_episodes} episodes...")
        
        for episode in range(num_episodes):
            # Collect trajectories
            episode_rewards = self.collect_trajectories(1)
            
            # Update agents periodically
            if episode % update_frequency == 0 and episode > 0:
                for agent in self.agents:
                    agent.update(batch_size=batch_size)
            
            # Logging
            if verbose and episode % 10 == 0:
                avg_reward = np.mean(self.episode_rewards[-10:])
                avg_length = np.mean(self.episode_lengths[-10:])
                
                # Get environment metrics
                env_stats = self.env.payload_manager.get_delivery_statistics()
                
                print(f"Episode {episode}:")
                print(f"  Avg Reward: {avg_reward:.2f}")
                print(f"  Avg Length: {avg_length:.1f}")
                print(f"  Delivery Rate: {env_stats['delivery_rate']:.2f}")
                print(f"  Payloads Delivered: {env_stats['delivered']}/{env_stats['total_payloads']}")
                
                # Store metrics
                self.delivery_rates.append(env_stats['delivery_rate'])
        
        print("MAPPO training completed!")
    
    def evaluate(self, num_episodes: int = 5, render: bool = False):
        """Evaluate trained agents."""
        eval_rewards = []
        delivery_rates = []
        
        for episode in range(num_episodes):
            obs = self.env.reset()
            total_reward = 0
            
            while True:
                actions = []
                for i, agent in enumerate(self.agents):
                    if obs[i] is not None:
                        action = agent.act(obs[i], deterministic=True)
                        actions.append(action)
                    else:
                        actions.append(np.zeros(3))
                
                obs, rewards, done, info = self.env.step(np.array(actions))
                total_reward += np.sum(rewards)
                
                if render:
                    self.env.render()
                
                if done:
                    break
            
            eval_rewards.append(total_reward)
            stats = self.env.payload_manager.get_delivery_statistics()
            delivery_rates.append(stats['delivery_rate'])
            
            print(f"Eval Episode {episode + 1}: "
                  f"Reward = {total_reward:.2f}, "
                  f"Delivery Rate = {stats['delivery_rate']:.2f}")
        
        avg_reward = np.mean(eval_rewards)
        avg_delivery_rate = np.mean(delivery_rates)
        
        print(f"Evaluation Results:")
        print(f"  Average Reward: {avg_reward:.2f} ± {np.std(eval_rewards):.2f}")
        print(f"  Average Delivery Rate: {avg_delivery_rate:.2f} ± {np.std(delivery_rates):.2f}")
        
        return eval_rewards, delivery_rates
    
    def plot_training_progress(self):
        """Plot training progress and metrics."""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        
        # Episode rewards
        axes[0, 0].plot(self.episode_rewards)
        axes[0, 0].set_title('Episode Rewards')
        axes[0, 0].set_xlabel('Episode')
        axes[0, 0].set_ylabel('Total Reward')
        axes[0, 0].grid(True)
        
        # Moving average of rewards
        if len(self.episode_rewards) >= 20:
            window = 20
            moving_avg = np.convolve(self.episode_rewards, np.ones(window)/window, mode='valid')
            axes[0, 0].plot(range(window-1, len(self.episode_rewards)), moving_avg, 'r-', 
                           label=f'Moving Average ({window})')
            axes[0, 0].legend()
        
        # Delivery rates
        if self.delivery_rates:
            axes[0, 1].plot(self.delivery_rates)
            axes[0, 1].set_title('Payload Delivery Rate')
            axes[0, 1].set_xlabel('Update Step')
            axes[0, 1].set_ylabel('Delivery Rate')
            axes[0, 1].grid(True)
        
        # Actor losses
        if self.agents[0].actor_losses:
            axes[1, 0].plot(self.agents[0].actor_losses)
            axes[1, 0].set_title('Actor Loss (Agent 0)')
            axes[1, 0].set_xlabel('Update Step')
            axes[1, 0].set_ylabel('Loss')
            axes[1, 0].grid(True)
        
        # Critic losses
        if self.agents[0].critic_losses:
            axes[1, 1].plot(self.agents[0].critic_losses)
            axes[1, 1].set_title('Critic Loss (Agent 0)')
            axes[1, 1].set_xlabel('Update Step')
            axes[1, 1].set_ylabel('Loss')
            axes[1, 1].grid(True)
        
        plt.tight_layout()
        plt.show()
    
    def save_agents(self, filepath_prefix: str):
        """Save all trained agents."""
        for i, agent in enumerate(self.agents):
            filepath = f"{filepath_prefix}_agent_{i}.pt"
            agent.save(filepath)
        print(f"Saved {len(self.agents)} agents with prefix: {filepath_prefix}")
    
    def load_agents(self, filepath_prefix: str):
        """Load all trained agents."""
        for i, agent in enumerate(self.agents):
            filepath = f"{filepath_prefix}_agent_{i}.pt"
            agent.load(filepath)
        print(f"Loaded {len(self.agents)} agents with prefix: {filepath_prefix}")
