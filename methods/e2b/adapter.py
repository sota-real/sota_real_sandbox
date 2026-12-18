"""E2B 适配器（自建 embed 栈：api + envd proxy）。"""

from __future__ import annotations

import asyncio
import time

from sota_real_sandbox.config import E2B_API, E2B_IMAGE, E2B_KEY, E2B_PROXY, missing_settings
from sota_real_sandbox.methods_base import Backend, ExecResult, SandboxHandle


class E2BHandle(SandboxHandle):
    platform = "E2B"

    def __init__(self, sbx) -> None:
        self._sbx = sbx

    @property
    def id(self) -> str:
        return self._sbx.sandbox_id

    async def exec(self, cmd: str, timeout: int = 60) -> ExecResult:
        t0 = time.perf_counter()
        try:
            r = await asyncio.to_thread(self._sbx.commands.run, cmd, timeout=timeout)
        except TypeError:  # 兼容不带 timeout 的旧 SDK
            r = await asyncio.to_thread(self._sbx.commands.run, cmd)
        return ExecResult(r.stdout or "", r.exit_code, time.perf_counter() - t0)

    async def write_text(self, path: str, text: str) -> None:
        await asyncio.to_thread(self._sbx.files.write, path, text)

    async def read_text(self, path: str) -> str:
        return await asyncio.to_thread(self._sbx.files.read, path)

    async def close(self) -> None:
        await asyncio.to_thread(self._sbx.kill)


class E2BBackend(Backend):
    label = "E2B"
    image = E2B_IMAGE

    def __init__(self) -> None:
        missing = missing_settings("e2b")
        if missing:
            raise RuntimeError(f"缺少本地配置：{', '.join(missing)}（写入 config.local.env 或环境变量）")
        from e2b import E2B

        self._client = E2B(api_key=E2B_KEY, api_url=E2B_API, sandbox_url=E2B_PROXY)

    async def create(self) -> SandboxHandle:
        sbx = await asyncio.to_thread(lambda: self._client.Sandbox.create(self.image, timeout=600))
        return E2BHandle(sbx)


BACKEND = E2BBackend
