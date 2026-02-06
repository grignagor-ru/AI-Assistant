from __future__ import annotations

import argparse
import json
from pathlib import Path

from actions.android_actions import AndroidActions
from ai.llm_client import LLMConfig, build_llm_client
from ai.planner import Planner
from ai.reasoning import ReasoningEngine
from android.command_runner import CommandRunner
from core.agent import AgentConfig, AndroidAIAgent
from memory.memory_manager import MemoryManager
from services.daemon import AgentDaemon
from utils.logger import setup_logger


def load_config(path: str) -> dict:
    content = Path(path).read_text(encoding="utf-8")
    return json.loads(content)


def build_agent(config: dict):
    logger = setup_logger(level=getattr(__import__("logging"), config.get("log_level", "INFO")))
    runner = CommandRunner(logger)
    actions = AndroidActions(runner, logger)

    llm_cfg = LLMConfig(
        provider=config["llm"]["provider"],
        model=config["llm"]["model"],
        temperature=float(config["llm"].get("temperature", 0.2)),
        max_tokens=int(config["llm"].get("max_tokens", 512)),
        api_key=config["llm"].get("api_key"),
        endpoint=config["llm"].get("endpoint"),
        llama_cli_path=config["llm"].get("llama_cli_path", "llama-cli"),
    )
    llm = build_llm_client(llm_cfg)

    planner = Planner(llm, logger)
    reasoning = ReasoningEngine(llm, planner, logger)
    memory = MemoryManager(
        db_path=config.get("memory", {}).get("db_path", "data/memory.sqlite3"),
        json_path=config.get("memory", {}).get("json_path", "data/memory.json"),
    )

    agent = AndroidAIAgent(
        config=AgentConfig(max_steps=int(config.get("agent", {}).get("max_steps", 5))),
        reasoning=reasoning,
        actions=actions,
        memory=memory,
        logger=logger,
    )
    return agent, logger


def main():
    parser = argparse.ArgumentParser(description="Android AI Agent for Termux")
    parser.add_argument("--config", default="config/agent.json", help="JSON config path")
    parser.add_argument("--goal", default="", help="Single-run goal")
    parser.add_argument("--daemon", action="store_true", help="Run in daemon mode")
    parser.add_argument("--interval", type=int, default=60, help="Daemon interval in seconds")
    args = parser.parse_args()

    cfg = load_config(args.config)
    agent, logger = build_agent(cfg)

    if args.daemon:
        daemon = AgentDaemon(agent, logger)
        daemon.run_forever(default_goal=args.goal or cfg.get("default_goal", "Проверить состояние устройства"), interval_sec=args.interval)
        return

    result = agent.run_goal(args.goal or cfg.get("default_goal", "Проверить состояние устройства"))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
