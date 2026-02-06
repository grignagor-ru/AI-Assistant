from __future__ import annotations

import json

from android.command_runner import CommandRunner


class VoiceIO:
    def __init__(self, runner: CommandRunner):
        self.runner = runner

    def stt_once(self) -> str:
        result = self.runner.run(["termux-speech-to-text"])
        if result.returncode != 0 or not result.stdout:
            return ""
        try:
            payload = json.loads(result.stdout)
            return payload.get("text", "")
        except json.JSONDecodeError:
            return result.stdout.strip()

    def tts(self, text: str, lang: str = "ru-RU") -> bool:
        result = self.runner.run(["termux-tts-speak", "-l", lang, text])
        return result.returncode == 0
