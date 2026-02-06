from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from ai.llm_client import LLMClient


@dataclass
class PlanStep:
    action: str
    args: dict[str, Any]
    reason: str


class Planner:
    def __init__(self, llm: LLMClient, logger):
        self.llm = llm
        self.logger = logger

    def create_plan(self, goal: str, observation: dict[str, Any], tools_schema: list[dict[str, Any]]) -> list[PlanStep]:
        prompt = (
            "Ты планировщик Android-агента. Верни JSON-массив шагов. "
            "Каждый элемент: {\"action\": str, \"args\": object, \"reason\": str}. "
            "Используй только доступные actions из схемы.\n"
            f"GOAL:\n{goal}\n\n"
            f"OBSERVATION:\n{json.dumps(observation, ensure_ascii=False)}\n\n"
            f"TOOLS:\n{json.dumps(tools_schema, ensure_ascii=False)}\n"
        )
        response = self.llm.complete(prompt, tools=tools_schema)
        raw = response["text"].strip()

        try:
            payload = json.loads(raw)
            if not isinstance(payload, list):
                raise ValueError("Planner response is not list")
            steps = [
                PlanStep(
                    action=str(step["action"]),
                    args=dict(step.get("args", {})),
                    reason=str(step.get("reason", "")),
                )
                for step in payload
            ]
            return steps
        except Exception as exc:
            self.logger.warning("Plan parse fail: %s | raw=%s", exc, raw)
            return [PlanStep(action="notify", args={"text": f"Не смог разобрать план: {goal}"}, reason="fallback")]
