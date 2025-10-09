"""
Curriculum learning for progressive training difficulty.
"""

import numpy as np
from typing import Dict, Any


class Curriculum:  # Corrected class name
    """Configuration for curriculum learning stages."""

    def __init__(self, stages: Dict[str, Any]):
        self.stages = stages
        self.current_stage = next(iter(self.stages))
        self.stage_episodes = 0
        self.stage_successes = 0

    def should_advance_stage(self) -> bool:
        """Check if current stage requirements are met."""
        stage_config = self.stages[self.current_stage]
        if self.stage_episodes >= stage_config["episodes_required"]:  # Corrected key
            success_rate = self.stage_successes / self.stage_episodes
            return success_rate >= stage_config["success_threshold"]  # Corrected key
        return False

    def advance_stage(self):
        """Advance to the next curriculum stage."""
        stages = list(self.stages.keys())
        current_idx = stages.index(self.current_stage)
        if current_idx < len(stages) - 1:
            self.current_stage = stages[current_idx + 1]
            self.stage_episodes = 0
            self.stage_successes = 0

    def get_current_stage_config(self) -> Dict[str, Any]:
        """Get the configuration for the current stage."""
        return self.stages[self.current_stage]

    def update_progress(self, reward: float, info: Dict[str, Any]):
        """Update curriculum progress after each episode."""
        self.stage_episodes += 1
        stage_config = self.get_current_stage_config()
        if stage_config["name"] == "basic_pickup":
            if info.get("successful_pickups", 0) > 0:
                self.stage_successes += 1
        else:
            if info.get("payload_stats", {}).get("delivered", 0) > 0:
                self.stage_successes += 1


class CurriculumWrapper:
    """A wrapper for the environment that handles curriculum learning."""

    def __init__(self, env, curriculum: Curriculum):  # Corrected class name
        self.env = env
        self.curriculum = curriculum

    @property
    def curriculum_info(self):
        """Get current curriculum information for external access."""
        if self.curriculum:
            stage_config = self.curriculum.get_current_stage_config()
            return {
                "current_stage": stage_config.get("name", "Unknown"),
                "stage_episodes": self.curriculum.stage_episodes,
                "stage_successes": self.curriculum.stage_successes,
                "success_rate": (
                    self.curriculum.stage_successes
                    / max(self.curriculum.stage_episodes, 1)
                )
                * 100
                if self.curriculum.stage_episodes > 0
                else 0,
                "episodes_required": stage_config.get("episodes_required", 0),
                "success_threshold": stage_config.get("success_threshold", 0) * 100,
                "description": stage_config.get("description", ""),
            }
        return None

    def reset(self, seed: int = None) -> np.ndarray:
        """Reset the environment and advance the curriculum if needed."""
        if self.curriculum.should_advance_stage():
            self.curriculum.advance_stage()

        stage_config = self.curriculum.get_current_stage_config()
        self.env.reconfigure(stage_config)
        return self.env.reset(seed)

    def step(self, actions: np.ndarray) -> tuple:
        """Step the environment and update the curriculum."""
        obs, reward, done, info = self.env.step(actions)
        if done:
            self.curriculum.update_progress(reward, info)
            info["curriculum"] = self.curriculum.get_current_stage_config()
        return obs, reward, done, info

    def __getattr__(self, name: str) -> Any:
        """Forward attribute access to the wrapped environment."""
        return getattr(self.env, name)
