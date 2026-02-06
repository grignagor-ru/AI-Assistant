from __future__ import annotations

import json
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Generator



@dataclass
class LLMConfig:
    provider: str
    model: str
    temperature: float = 0.2
    max_tokens: int = 512
    api_key: str | None = None
    endpoint: str | None = None
    llama_cli_path: str = "llama-cli"


class LLMClient(ABC):
    @abstractmethod
    def complete(self, prompt: str, tools: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def stream(self, prompt: str, tools: list[dict[str, Any]] | None = None) -> Generator[str, None, None]:
        raise NotImplementedError


class HuggingFaceInferenceClient(LLMClient):
    def __init__(self, config: LLMConfig):
        self.config = config
        self.endpoint = config.endpoint or f"https://api-inference.huggingface.co/models/{config.model}"

    def complete(self, prompt: str, tools: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        payload = {
            "inputs": prompt,
            "parameters": {
                "temperature": self.config.temperature,
                "max_new_tokens": self.config.max_tokens,
                "return_full_text": False,
            },
            "options": {"wait_for_model": True},
        }
        headers = {"Authorization": f"Bearer {self.config.api_key}"} if self.config.api_key else {}
        import urllib.request
        req = urllib.request.Request(self.endpoint, data=json.dumps(payload).encode("utf-8"), headers={**headers, "Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        if isinstance(data, list) and data and "generated_text" in data[0]:
            text = data[0]["generated_text"]
        elif isinstance(data, dict) and "generated_text" in data:
            text = data["generated_text"]
        else:
            text = json.dumps(data, ensure_ascii=False)

        return {"text": text, "tool_calls": self._extract_tool_calls(text, tools)}

    def stream(self, prompt: str, tools: list[dict[str, Any]] | None = None) -> Generator[str, None, None]:
        result = self.complete(prompt, tools)
        for token in result["text"].split():
            yield token + " "

    @staticmethod
    def _extract_tool_calls(text: str, tools: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
        if not tools:
            return []
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return []
        if isinstance(parsed, dict) and "tool_calls" in parsed and isinstance(parsed["tool_calls"], list):
            return parsed["tool_calls"]
        return []


class LlamaCppClient(LLMClient):
    def __init__(self, config: LLMConfig):
        self.config = config

    def complete(self, prompt: str, tools: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        cmd = [
            self.config.llama_cli_path,
            "-m",
            self.config.model,
            "-p",
            prompt,
            "--temp",
            str(self.config.temperature),
            "-n",
            str(self.config.max_tokens),
            "--no-display-prompt",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
        text = proc.stdout.strip()
        return {"text": text, "tool_calls": HuggingFaceInferenceClient._extract_tool_calls(text, tools)}

    def stream(self, prompt: str, tools: list[dict[str, Any]] | None = None) -> Generator[str, None, None]:
        cmd = [
            self.config.llama_cli_path,
            "-m",
            self.config.model,
            "-p",
            prompt,
            "--temp",
            str(self.config.temperature),
            "-n",
            str(self.config.max_tokens),
            "--simple-io",
            "--no-display-prompt",
        ]
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as proc:
            assert proc.stdout is not None
            for line in proc.stdout:
                yield line


def build_llm_client(config: LLMConfig) -> LLMClient:
    provider = config.provider.lower()
    if provider == "hf":
        return HuggingFaceInferenceClient(config)
    if provider == "llama.cpp":
        return LlamaCppClient(config)
    raise ValueError(f"Unsupported LLM provider: {config.provider}")
