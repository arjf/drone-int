#!/usr/bin/env python3
"""
Simple reinforcement learning example using the drone swarm environment.

This script demonstrates how to use the SwarmEnvironment for RL training
with a simple policy gradient approach.
"""

import numpy as np
import matplotlib.pyplot as plt
from typing import List, Tuple
import time

from src.environments.swarm_environment import SwarmEnvironment

class SimplePolicy:
    """
    A simple neural network policy for drone control.
    """
    
    def __init__(self, obs_dim: int, action_dim: int, hidden_dim: int = 64):
        """Initialize the policy network."""
        self.obs_dim = obs_dim
        self.action_dim = action_dim
        
        # Simple 2-layer network
        self.W1 = np.random.randn(obs_dim, hidden_dim) * 0.1
        self.b1 = np.zeros(hidden_dim)
        self.W2 = np.random.randn(hidden_dim, action_dim) * 0.1
        self.b2 = np.zeros(action_dim)
        
        # Learning rate
        self.lr = 0.01
    
    def forward(self, obs: np.ndarray) -> np.ndarray:
        """Forward pass through the network."""
        # Flatten observation if needed
        if obs.ndim > 1:
            obs = obs.flatten()
        
        # Hidden layer with ReLU
        h1 = np.maximum(0, np.dot(obs, self.W1) + self.b1)
        
        # Output layer with tanh (for bounded actions)
        output = np.tanh(np.dot(h1, self.W2) + self.b2)
        
        return output
    
    def get_action(self, obs: np.ndarray, add_noise: bool = True) -> np.ndarray:
        """Get action from policy with optional exploration noise."""
        action = self.forward(obs)
        
        if add_noise:
            # Add Gaussian noise for exploration
            noise = np.random.normal(0, 0.1, action.shape)
            action = action + noise
        
        # Clip actions to valid range
        action = np.clip(action, -10.0, 10.0)
        
        return action
    
    def update(self, obs_batch: List[np.ndarray], action_batch: List[np.ndarray], 
               reward_batch: List[float]):
        """Update policy using simple policy gradient."""
        # This is a very simplified policy gradient update
        # In practice, you'd want to use more sophisticated methods
        
        total_loss = 0
        
        for obs, action, reward in zip(obs_batch, action_batch, reward_batch):
            if obs.ndim > 1:
                obs = obs.flatten()
            
            # Forward pass
            predicted_action = self.forward(obs)
            
            # Simple loss: MSE between predicted and actual action, weighted by reward
            loss = np.mean((predicted_action - action) ** 2) * reward
            total_loss += loss
            
            # Backward pass (simplified)
            # This is not a proper gradient, just a simple update rule
            action_error = (predicted_action - action) * reward * 0.001
            
            # Update output layer
            h1 = np.maximum(0, np.dot(obs, self.W1) + self.b1)
            self.W2 -= self.lr * np.outer(h1, action_error)
            self.b2 -= self.lr * action_error
            
            # Update hidden layer (simplified)
            h1_error = np.dot(action_error, self.W2.T)
            h1_error[h1 <= 0] = 0  # ReLU derivative
            
            self.W1 -= self.lr * np.outer(obs, h1_error)
            self.b1 -= self.lr * h1_error
        
        return total_loss / len(obs_batch)

class SimpleRLTrainer:
    """
    Simple RL trainer for the drone swarm environment.
    """
    
    def __init__(self, env: SwarmEnvironment):
        self.env = env
        
        # Get dimensions
        obs_space = env.observation_space
        action_space = env.action_space
        
        obs_dim = np.prod(obs_space.shape)
        action_dim = np.prod(action_space.shape)
        
        # Create policy
        self.policy = SimplePolicy(obs_dim, action_dim)
        
        # Training tracking
        self.episode_rewards = []
        self.episode_lengths = []
    
    def collect_episode(self, max_steps: int = 500) -> Tuple[List, List, List, float]:
        """Collect one episode of experience."""
        obs_batch = []
        action_batch = []
        reward_batch = []
        
        obs = self.env.reset()
        total_reward = 0
        
        for step in range(max_steps):
            # Get action from policy
            action = self.policy.get_action(obs)
            
            # Reshape action to match environment expectations
            action = action.reshape(self.env.num_drones, 3)
            
            # Store experience
            obs_batch.append(obs.copy())
            action_batch.append(action.copy())
            
            # Take step
            next_obs, reward, done, info = self.env.step(action)
            
            reward_batch.append(reward)
            total_reward += reward
            
            obs = next_obs
            
            if done:
                break
        
        return obs_batch, action_batch, reward_batch, total_reward
    
    def train(self, num_episodes: int = 100, verbose: bool = True):
        """Train the policy using simple policy gradient."""
        print(f"Starting training for {num_episodes} episodes...")
        
        for episode in range(num_episodes):
            # Collect episode
            obs_batch, action_batch, reward_batch, total_reward = self.collect_episode()
            
            # Compute discounted rewards (simple version)
            discounted_rewards = []
            running_reward = 0
            gamma = 0.99
            
            for reward in reversed(reward_batch):
                running_reward = reward + gamma * running_reward
                discounted_rewards.insert(0, running_reward)
            
            # Normalize rewards
            discounted_rewards = np.array(discounted_rewards)
            if len(discounted_rewards) > 1:
                discounted_rewards = (discounted_rewards - np.mean(discounted_rewards)) / (np.std(discounted_rewards) + 1e-8)
            
            # Update policy
            loss = self.policy.update(obs_batch, action_batch, discounted_rewards)
            
            # Track progress
            self.episode_rewards.append(total_reward)
            self.episode_lengths.append(len(reward_batch))
            
            if verbose and episode % 10 == 0:
                avg_reward = np.mean(self.episode_rewards[-10:])
                avg_length = np.mean(self.episode_lengths[-10:])
                print(f"Episode {episode}: Avg Reward = {avg_reward:.2f}, "
                      f"Avg Length = {avg_length:.1f}, Loss = {loss:.4f}")
        
        print("Training completed!")
    
    def evaluate(self, num_episodes: int = 5, render: bool = False):
        """Evaluate the trained policy."""
        eval_rewards = []
        
        for episode in range(num_episodes):
            obs = self.env.reset()
            total_reward = 0
            
            for step in range(500):
                # Get action without exploration noise
                action = self.policy.get_action(obs, add_noise=False)
                action = action.reshape(self.env.num_drones, 3)
                
                obs, reward, done, info = self.env.step(action)
                total_reward += reward
                
                if render:
                    self.env.render()
                    time.sleep(0.1)
                
                if done:
                    break
            
            eval_rewards.append(total_reward)
            print(f"Eval Episode {episode + 1}: Reward = {total_reward:.2f}")
        
        avg_reward = np.mean(eval_rewards)
        std_reward = np.std(eval_rewards)
        
        print(f"Evaluation Results: {avg_reward:.2f} ± {std_reward:.2f}")
        return eval_rewards
    
    def plot_training_progress(self):
        """Plot training progress."""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))
        
        # Plot episode rewards
        ax1.plot(self.episode_rewards)
        ax1.set_title('Episode Rewards')
        ax1.set_xlabel('Episode')
        ax1.set_ylabel('Total Reward')
        ax1.grid(True)
        
        # Plot moving average
        window = 10
        if len(self.episode_rewards) >= window:
            moving_avg = np.convolve(self.episode_rewards, np.ones(window)/window, mode='valid')
            ax1.plot(range(window-1, len(self.episode_rewards)), moving_avg, 'r-', label=f'Moving Average ({window})')
            ax1.legend()
        
        # Plot episode lengths
        ax2.plot(self.episode_lengths)
        ax2.set_title('Episode Lengths')
        ax2.set_xlabel('Episode')
        ax2.set_ylabel('Steps')
        ax2.grid(True)
        
        plt.tight_layout()
        plt.show()

def main():
    """Main function to run the RL example."""
    print("🤖 Simple RL Training Example for Drone Swarm 🤖")
    print("=" * 60)
    
    # Create environment
    print("Creating environment...")
    env = SwarmEnvironment(
        num_drones=4,
        env_bounds=(30, 30, 20),
        max_steps=300
    )
    
    # Add some targets for the mission
    env.env_3d.add_target([15, 15, 15], radius=3.0)
    env.env_3d.add_target([5, 25, 10], radius=3.0)
    
    print(f"Environment created with {env.num_drones} drones")
    print(f"Action space: {env.action_space.shape}")
    print(f"Observation space: {env.observation_space.shape}")
    
    # Create trainer
    trainer = SimpleRLTrainer(env)
    
    # Train the policy
    print("\n--- Training Phase ---")
    trainer.train(num_episodes=50, verbose=True)
    
    # Evaluate the policy
    print("\n--- Evaluation Phase ---")
    eval_rewards = trainer.evaluate(num_episodes=5, render=False)
    
    # Plot results
    print("\n--- Results ---")
    trainer.plot_training_progress()
    
    # Show some statistics
    print(f"Final average reward: {np.mean(trainer.episode_rewards[-10:]):.2f}")
    print(f"Best episode reward: {max(trainer.episode_rewards):.2f}")
    print(f"Evaluation reward: {np.mean(eval_rewards):.2f} ± {np.std(eval_rewards):.2f}")

if __name__ == "__main__":
    main()
