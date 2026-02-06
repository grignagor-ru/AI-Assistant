from __future__ import annotations

import shlex
import subprocess
from dataclasses import dataclass
from typing import Sequence


@dataclass
class CommandResult:
    command: str
    returncode: int
    stdout: str
    stderr: str


class CommandRunner:
    def __init__(self, logger):
        self.logger = logger

    def run(self, command: str | Sequence[str], timeout: int = 30) -> CommandResult:
        cmd_str = command if isinstance(command, str) else " ".join(shlex.quote(c) for c in command)
        self.logger.info("CMD: %s", cmd_str)
        process = subprocess.run(
            command,
            shell=isinstance(command, str),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        result = CommandResult(
            command=cmd_str,
            returncode=process.returncode,
            stdout=process.stdout.strip(),
            stderr=process.stderr.strip(),
        )
        if result.returncode == 0:
            self.logger.info("CMD OK: %s", result.stdout[:500])
        else:
            self.logger.warning("CMD FAIL(%s): %s", result.returncode, result.stderr[:500])
        return result
