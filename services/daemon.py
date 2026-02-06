from __future__ import annotations

import json
import os
import signal
import time
from pathlib import Path


class AgentDaemon:
    def __init__(self, agent, logger, pid_file: str = "run/agent.pid", heartbeat_file: str = "run/heartbeat.json"):
        self.agent = agent
        self.logger = logger
        self.running = True
        self.pid_file = Path(pid_file)
        self.heartbeat_file = Path(heartbeat_file)
        self.pid_file.parent.mkdir(parents=True, exist_ok=True)
        self.heartbeat_file.parent.mkdir(parents=True, exist_ok=True)

    def _write_pid(self) -> None:
        self.pid_file.write_text(str(os.getpid()), encoding="utf-8")

    def _write_heartbeat(self, status: str, extra: dict | None = None) -> None:
        payload = {"ts": time.time(), "status": status, "extra": extra or {}}
        self.heartbeat_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _signal_handler(self, signum, frame):
        self.logger.info("Received signal %s, stopping daemon", signum)
        self.running = False

    def run_forever(self, default_goal: str = "Проверить состояние устройства и сообщить сводку", interval_sec: int = 60):
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
        self._write_pid()
        self._write_heartbeat("started")

        while self.running:
            try:
                result = self.agent.run_goal(default_goal)
                self._write_heartbeat("ok", {"reflection": result.get("reflection", "")})
            except Exception as exc:
                self.logger.exception("Daemon loop error: %s", exc)
                self._write_heartbeat("error", {"error": str(exc)})
            time.sleep(interval_sec)

        self._write_heartbeat("stopped")
