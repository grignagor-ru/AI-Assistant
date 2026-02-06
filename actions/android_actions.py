from __future__ import annotations

import json
import shlex
from dataclasses import dataclass
from typing import Any, Callable

from android.command_runner import CommandRunner


@dataclass
class ActionSpec:
    name: str
    description: str
    schema: dict[str, Any]
    handler: Callable[..., dict[str, Any]]


class AndroidActions:
    def __init__(self, runner: CommandRunner, logger):
        self.runner = runner
        self.logger = logger
        self._actions = self._build_actions()

    def _build_actions(self) -> dict[str, ActionSpec]:
        return {
            "notify": ActionSpec("notify", "Показать Android notification", {"text": "string"}, self.notify),
            "toast": ActionSpec("toast", "Показать toast", {"text": "string"}, self.toast),
            "speak": ActionSpec("speak", "Озвучить текст", {"text": "string", "lang": "string"}, self.speak),
            "open_app": ActionSpec("open_app", "Открыть приложение по package", {"package": "string"}, self.open_app),
            "tap": ActionSpec("tap", "Нажать по координатам", {"x": "int", "y": "int"}, self.tap),
            "swipe": ActionSpec("swipe", "Свайп", {"x1": "int", "y1": "int", "x2": "int", "y2": "int", "ms": "int"}, self.swipe),
            "input_text": ActionSpec("input_text", "Ввести текст через input", {"text": "string"}, self.input_text),
            "screen_state": ActionSpec("screen_state", "Прочитать состояние экрана", {}, self.screen_state),
            "device_context": ActionSpec("device_context", "Контекст устройства: battery/network/time", {}, self.device_context),
        }

    def schema(self) -> list[dict[str, Any]]:
        return [
            {"name": spec.name, "description": spec.description, "parameters": spec.schema}
            for spec in self._actions.values()
        ]

    def execute(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name not in self._actions:
            return {"ok": False, "error": f"Unknown action: {name}"}
        spec = self._actions[name]
        self.logger.info("ACTION: %s args=%s", name, args)
        try:
            return spec.handler(**args)
        except TypeError as exc:
            return {"ok": False, "error": f"Invalid args: {exc}"}

    def notify(self, text: str) -> dict[str, Any]:
        r = self.runner.run(["termux-notification", "--title", "AI Agent", "--content", text])
        return {"ok": r.returncode == 0, "stdout": r.stdout, "stderr": r.stderr}

    def toast(self, text: str) -> dict[str, Any]:
        r = self.runner.run(["termux-toast", text])
        return {"ok": r.returncode == 0, "stdout": r.stdout, "stderr": r.stderr}

    def speak(self, text: str, lang: str = "ru-RU") -> dict[str, Any]:
        r = self.runner.run(["termux-tts-speak", "-l", lang, text])
        return {"ok": r.returncode == 0, "stdout": r.stdout, "stderr": r.stderr}

    def open_app(self, package: str) -> dict[str, Any]:
        cmd = f"monkey -p {shlex.quote(package)} -c android.intent.category.LAUNCHER 1"
        r = self.runner.run(["am", "start", "-n", f"{package}/.MainActivity"])
        if r.returncode != 0:
            r = self.runner.run(cmd)
        return {"ok": r.returncode == 0, "stdout": r.stdout, "stderr": r.stderr}

    def tap(self, x: int, y: int) -> dict[str, Any]:
        r = self.runner.run(["input", "tap", str(x), str(y)])
        return {"ok": r.returncode == 0, "stdout": r.stdout, "stderr": r.stderr}

    def swipe(self, x1: int, y1: int, x2: int, y2: int, ms: int = 200) -> dict[str, Any]:
        r = self.runner.run(["input", "swipe", str(x1), str(y1), str(x2), str(y2), str(ms)])
        return {"ok": r.returncode == 0, "stdout": r.stdout, "stderr": r.stderr}

    def input_text(self, text: str) -> dict[str, Any]:
        safe_text = text.replace(" ", "%s")
        r = self.runner.run(["input", "text", safe_text])
        return {"ok": r.returncode == 0, "stdout": r.stdout, "stderr": r.stderr}

    def screen_state(self) -> dict[str, Any]:
        window = self.runner.run(["dumpsys", "window"])
        focus = ""
        for line in window.stdout.splitlines():
            if "mCurrentFocus" in line or "mFocusedApp" in line:
                focus = line.strip()
                break
        return {"ok": window.returncode == 0, "focus": focus, "raw": window.stdout[:1200]}

    def device_context(self) -> dict[str, Any]:
        battery = self.runner.run(["termux-battery-status"])
        wifi = self.runner.run(["termux-wifi-connectioninfo"])
        ctx = {
            "time": self.runner.run("date +%F_%T").stdout,
            "battery": json.loads(battery.stdout) if battery.stdout else {},
            "wifi": json.loads(wifi.stdout) if wifi.stdout else {},
        }
        return {"ok": True, "context": ctx}
