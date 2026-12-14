"""方案统一接口：任何沙盒后端都要包装成 ``Backend`` / ``SandboxHandle``。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ExecResult:
    stdout: str
    exit_code: int
    seconds: float


class SandboxHandle(ABC):
    platform: str

    @property
    @abstractmethod
    def id(self) -> str: ...

    @abstractmethod
    async def exec(self, cmd: str, timeout: int = 60) -> ExecResult: ...

    @abstractmethod
    async def write_text(self, path: str, text: str) -> None: ...

    @abstractmethod
    async def read_text(self, path: str) -> str: ...

    @abstractmethod
    async def close(self) -> None: ...


class Backend(ABC):
    label: str
    image: str

    @abstractmethod
    async def create(self) -> SandboxHandle: ...
