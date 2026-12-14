"""方案注册表：CLI 用 ``get_backend(name)`` 取适配器。"""

from __future__ import annotations

from .base import Backend, ExecResult, SandboxHandle
from .daytona import DaytonaBackend
from .e2b import E2BBackend
from .opensandbox import OSBBackend

BACKENDS: dict[str, type[Backend]] = {
    "e2b": E2BBackend,
    "daytona": DaytonaBackend,
    "opensandbox": OSBBackend,
}

ORDER = ("e2b", "daytona", "opensandbox")


def get_backend(name: str) -> Backend:
    if name not in BACKENDS:
        raise KeyError(f"未知方案 {name!r}，可选：{', '.join(BACKENDS)}")
    return BACKENDS[name]()


__all__ = ["BACKENDS", "ORDER", "Backend", "ExecResult", "SandboxHandle", "get_backend"]
