"""
curriculum learning environment for progressive training difficulty

stages the training from simple to complex scenarios to help agents
learn more effectively by experiencing success early
"""

import numpy as np
from typing import Dict, Tuple, Optional
from .payload_delivery_env import PayloadDeliveryEnvironment

class CurriculumConfig:
    """configuration for curriculum learning stages"""
    
    def __init__(self):
        self.stages = {
            'stage_1': {
                'name': 'basic_pickup',
                'env_bounds': (20, 20, 15),
                'max_steps': 500,
                'num_payloads': 1,
                'payload_weight_range': (0.5, 1.5),
                'success_threshold': 0.3,  # 30% pickup rate to advance
                'episodes_required': 20
            },
            'stage_2': {
                'name': 'pickup_and_delivery',
                'env_bounds': (30, 30, 20),
                'max_steps': 800,
                'num_payloads': 2,
                'payload_weight_range': (0.5, 2.5),
                'success_threshold': 0.2,  # 20% delivery rate to advance
                'episodes_required': 30
            },
            'stage_3': {
                'name': 'full_environment',
                'env_bounds': (60, 60, 40),
                'max_steps': 1500,
                'num_payloads': 3,
                'payload_weight_range': (0.5, 4.0),
                'success_threshold': 0.1,  # 10% delivery rate (final stage)
                'episodes_required': 50
            }
        }
        
        self.current_stage = 'stage_1'
        self.stage_episodes = 0
        self.stage_successes = 0

class CurriculumPayloadEnvironment(PayloadDeliveryEnvironment):
    """payload delivery environment with curriculum learning"""
    
    def __init__(self, curriculum_config: CurriculumConfig = None, **kwargs):
        self.curriculum = curriculum_config or CurriculumConfig()
        
        # initialize with stage 1 parameters
        stage_config = self.curriculum.stages[self.curriculum.current_stage]
        
        # override kwargs with stage-specific parameters
        kwargs.update({
            'env_bounds': stage_config['env_bounds'],
            'max_steps': stage_config['max_steps'],
            'num_payloads': stage_config['num_payloads'],
            'payload_weight_range': stage_config['payload_weight_range']
        })
        
        super().__init__(**kwargs)
        
        # curriculum tracking
        self.stage_rewards = []
        self.stage_deliveries = []
        
    def reset(self, seed: Optional[int] = None) -> np.ndarray:
        """reset environment and track curriculum progress"""
        # check if we should advance to next stage
        if self.should_advance_stage():
            self.advance_stage()
        
        return super().reset(seed)
    
    def should_advance_stage(self) -> bool:
        """check if current stage requirements are met"""
        stage_config = self.curriculum.stages[self.curriculum.current_stage]
        
        # need minimum episodes and success rate
        if (self.curriculum.stage_episodes >= stage_config['episodes_required'] and
            len(self.stage_deliveries) > 0):
            
            if self.curriculum.current_stage == 'stage_1':
                # stage 1: focus on pickup success
                pickup_rate = self.curriculum.stage_successes / self.curriculum.stage_episodes
                return pickup_rate >= stage_config['success_threshold']
            else:
                # stage 2+: focus on delivery success
                delivery_rate = np.mean(self.stage_deliveries[-10:])  # last 10 episodes
                return delivery_rate >= stage_config['success_threshold']
        
        return False
    
    def advance_stage(self):
        """advance to next curriculum stage"""
        stages = list(self.curriculum.stages.keys())
        current_idx = stages.index(self.curriculum.current_stage)
        
        if current_idx < len(stages) - 1:
            next_stage = stages[current_idx + 1]
            print(f"advancing curriculum: {self.curriculum.current_stage} -> {next_stage}")
            
            # update curriculum state
            self.curriculum.current_stage = next_stage
            self.curriculum.stage_episodes = 0
            self.curriculum.stage_successes = 0
            self.stage_rewards = []
            self.stage_deliveries = []
            
            # reinitialize environment with new parameters
            stage_config = self.curriculum.stages[next_stage]
            self.env_3d.bounds = np.array(stage_config['env_bounds'])
            self.max_steps = stage_config['max_steps']
            self.num_payloads = stage_config['num_payloads'] 
            self.payload_weight_range = stage_config['payload_weight_range']
            
            print(f"new stage config: {stage_config}")
    
    def step(self, actions: np.ndarray):
        """step with curriculum tracking"""
        obs, reward, done, info = super().step(actions)
        
        if done:
            # track episode results for curriculum
            self.curriculum.stage_episodes += 1
            
            payload_stats = self.payload_manager.get_delivery_statistics()
            self.stage_rewards.append(reward)
            self.stage_deliveries.append(payload_stats['delivery_rate'])
            
            # track success based on current stage
            if self.curriculum.current_stage == 'stage_1':
                # stage 1: count pickups as success
                if self.successful_pickups > 0:
                    self.curriculum.stage_successes += 1
            else:
                # stage 2+: count deliveries as success
                if payload_stats['delivered'] > 0:
                    self.curriculum.stage_successes += 1
            
            # add curriculum info
            info['curriculum'] = {
                'stage': self.curriculum.current_stage,
                'stage_episodes': self.curriculum.stage_episodes,
                'stage_successes': self.curriculum.stage_successes,
                'stage_success_rate': self.curriculum.stage_successes / max(1, self.curriculum.stage_episodes)
            }
        
        return obs, reward, done, info
    
    def get_curriculum_status(self) -> Dict:
        """get current curriculum learning status"""
        stage_config = self.curriculum.stages[self.curriculum.current_stage]
        
        return {
            'current_stage': self.curriculum.current_stage,
            'stage_name': stage_config['name'],
            'episodes_completed': self.curriculum.stage_episodes,
            'episodes_required': stage_config['episodes_required'],
            'successes': self.curriculum.stage_successes,
            'success_rate': self.curriculum.stage_successes / max(1, self.curriculum.stage_episodes),
            'success_threshold': stage_config['success_threshold'],
            'ready_to_advance': self.should_advance_stage(),
            'environment_size': stage_config['env_bounds'],
            'max_steps': stage_config['max_steps']
        }
