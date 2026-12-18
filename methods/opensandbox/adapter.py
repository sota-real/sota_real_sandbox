"""OpenSandbox 适配器（server + execd，默认容器级隔离）。"""

from __future__ import annotations

import time

from sota_real_sandbox.config import OSB_DOMAIN, OSB_IMAGE, OSB_KEY, missing_settings
from sota_real_sandbox.methods_base import Backend, ExecResult, SandboxHandle


class OSBHandle(SandboxHandle):
    platform = "OpenSandbox"

    def __init__(self, sbx) -> None:
        self._sbx = sbx

    @property
    def id(self) -> str:
        return self._sbx.id

    async def exec(self, cmd: str, timeout: int = 60) -> ExecResult:
        t0 = time.perf_counter()
        ex = await self._sbx.commands.run(cmd)
        out = "".join(m.text for m in ex.logs.stdout) if ex.logs else ""
        return ExecResult(out, ex.exit_code or 0, time.perf_counter() - t0)

    async def write_text(self, path: str, text: str) -> None:
        from opensandbox.models import WriteEntry

        await self._sbx.files.write_files([WriteEntry(path=path, data=text, mode=644)])

    async def read_text(self, path: str) -> str:
        return await self._sbx.files.read_file(path)

    async def close(self) -> None:
        await self._sbx.destroy()


class OSBBackend(Backend):
    label = "OpenSandbox"
    image = OSB_IMAGE

    def __init__(self) -> None:
        missing = missing_settings("opensandbox")
        if missing:
            raise RuntimeError(f"缺少本地配置：{', '.join(missing)}（写入 config.local.env 或环境变量）")
        from opensandbox.config import ConnectionConfig

        self._cfg = ConnectionConfig(domain=OSB_DOMAIN, api_key=OSB_KEY)

    async def create(self) -> SandboxHandle:
        from opensandbox import Sandbox

        sbx = await Sandbox.create(self.image, connection_config=self._cfg, timeout=None)
        return OSBHandle(sbx)


BACKEND = OSBBackend
