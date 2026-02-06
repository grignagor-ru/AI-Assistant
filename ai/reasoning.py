from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class ReasoningState:
    observation: dict[str, Any]
    thought: str
    plan: list[dict[str, Any]]
    action_results: list[dict[str, Any]]
    reflection: str


class ReasoningEngine:
    def __init__(self, llm, planner, logger):
        self.llm = llm
        self.planner = planner
        self.logger = logger

    def observe_think_plan(self, goal: str, observation: dict[str, Any], tools_schema: list[dict[str, Any]]) -> ReasoningState:
        thought_prompt = (
            "Ты системный Android-агент. Коротко объясни что происходит и что важно сделать. "
            "Формат: 2-3 предложения без эмоций.\n"
            f"Goal: {goal}\nObservation: {observation}"
        )
        thought = self.llm.complete(thought_prompt)["text"].strip()
        plan_steps = self.planner.create_plan(goal, observation, tools_schema)
        plan = [{"action": p.action, "args": p.args, "reason": p.reason} for p in plan_steps]
        self.logger.info("Thought: %s", thought)
        self.logger.info("Plan steps: %s", plan)
        return ReasoningState(observation=observation, thought=thought, plan=plan, action_results=[], reflection="")

    def reflect(self, goal: str, state: ReasoningState) -> str:
        reflect_prompt = (
            "Оцени выполнение задачи. Верни кратко: status=success|partial|fail; next_action=...\n"
            f"Goal: {goal}\nPlan: {state.plan}\nResults: {state.action_results}"
        )
        reflection = self.llm.complete(reflect_prompt)["text"].strip()
        self.logger.info("Reflection: %s", reflection)
        return reflection
