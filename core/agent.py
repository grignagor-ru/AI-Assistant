from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ai.reasoning import ReasoningEngine
from memory.memory_manager import MemoryManager


@dataclass
class AgentConfig:
    name: str = "android-termux-agent"
    max_steps: int = 5


class AndroidAIAgent:
    def __init__(
        self,
        config: AgentConfig,
        reasoning: ReasoningEngine,
        actions,
        memory: MemoryManager,
        logger,
    ):
        self.config = config
        self.reasoning = reasoning
        self.actions = actions
        self.memory = memory
        self.logger = logger

    def _observe(self) -> dict[str, Any]:
        device_state = self.actions.execute("device_context", {})
        screen = self.actions.execute("screen_state", {})
        memory_ctx = self.memory.recent_context()
        observation = {
            "device": device_state.get("context", {}),
            "screen": screen,
            "recent_memory": memory_ctx,
        }
        self.memory.add_event("observation", observation)
        return observation

    def run_goal(self, goal: str) -> dict[str, Any]:
        observation = self._observe()
        state = self.reasoning.observe_think_plan(goal, observation, self.actions.schema())

        for idx, step in enumerate(state.plan[: self.config.max_steps], start=1):
            self.logger.info("STEP %s/%s | reason=%s", idx, self.config.max_steps, step.get("reason", ""))
            result = self.actions.execute(step["action"], step.get("args", {}))
            step_result = {"step": idx, "action": step, "result": result}
            state.action_results.append(step_result)
            self.memory.add_event("action_result", step_result)

        reflection = self.reasoning.reflect(goal, state)
        state.reflection = reflection
        self.memory.add_event("reflection", {"goal": goal, "reflection": reflection})

        return {
            "goal": goal,
            "thought": state.thought,
            "plan": state.plan,
            "results": state.action_results,
            "reflection": state.reflection,
        }
