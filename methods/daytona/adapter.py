"""Daytona 适配器。

未使用 Dashboard API Key 时，走 Dex 授权码流换 JWT + 组织 ID（等价 SDK 的 jwt_token 认证）。
"""

from __future__ import annotations

import asyncio
import time
from urllib.parse import parse_qs, urljoin, urlparse, urlsplit, urlunsplit

import httpx

from sota_real_sandbox.config import (
    DAYTONA_API,
    DAYTONA_DEX,
    DAYTONA_IMAGE,
    DAYTONA_PASSWORD,
    DAYTONA_TOOLBOX_PROXY,
    DAYTONA_USER,
    missing_settings,
)
from sota_real_sandbox.methods_base import Backend, ExecResult, SandboxHandle

_jwt_cache: tuple[str, str] | None = None


def daytona_jwt() -> tuple[str, str]:
    """返回 (access_token, organization_id)，进程内缓存。"""
    global _jwt_cache
    if _jwt_cache:
        return _jwt_cache

    with httpx.Client(follow_redirects=False, timeout=15) as c:
        r = c.get(
            f"{DAYTONA_DEX}/dex/auth",
            params={
                "client_id": "daytona",
                "redirect_uri": DAYTONA_API.rsplit("/api", 1)[0],
                "response_type": "code",
                "scope": "openid email profile",
                "state": "bench",
                "nonce": "bench",
            },
        )
        login_page = urljoin(DAYTONA_DEX, r.headers["location"])
        r = c.get(login_page)
        login_url = urljoin(DAYTONA_DEX, r.headers["location"])
        c.get(login_url)
        r = c.post(login_url, data={"login": DAYTONA_USER, "password": DAYTONA_PASSWORD})
        approval_url = urljoin(DAYTONA_DEX, r.headers["location"])
        req = parse_qs(urlparse(approval_url).query)["req"][0]
        r = c.post(approval_url, data={"req": req, "approval": "approve"})
        code = parse_qs(urlparse(r.headers["location"]).query)["code"][0]

    tok = httpx.post(
        f"{DAYTONA_DEX}/dex/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": DAYTONA_API.rsplit("/api", 1)[0],
            "client_id": "daytona",
        },
        timeout=15,
    )
    tok.raise_for_status()
    access = tok.json()["access_token"]
    orgs = httpx.get(
        f"{DAYTONA_API}/organizations",
        headers={"Authorization": f"Bearer {access}"},
        timeout=15,
    )
    orgs.raise_for_status()
    _jwt_cache = (access, orgs.json()[0]["id"])
    return _jwt_cache


def _service_host() -> str:
    return urlparse(DAYTONA_API).hostname or ""


def rewrite_toolbox_proxy(url: str) -> str:
    """把服务端返回的本地代理地址改写成本机可达的服务端主机。"""
    if DAYTONA_TOOLBOX_PROXY:
        return DAYTONA_TOOLBOX_PROXY
    parts = urlsplit(url)
    if parts.hostname in {"proxy.localhost", "localhost", "127.0.0.1", "0.0.0.0"}:
        host = _service_host()
        if host:
            netloc = f"{host}:{parts.port}" if parts.port else host
            return urlunsplit((parts.scheme or "http", netloc, parts.path, parts.query, parts.fragment))
    return url


def fix_toolbox_proxy(sbx) -> None:
    """在远程客户端上修正 Daytona 的 toolbox 代理地址（proxy.localhost -> 服务端主机）。"""
    proxy = getattr(sbx, "_toolbox_api", None)
    base = (getattr(proxy, "_toolbox_base_url", None) or getattr(sbx, "toolbox_proxy_url", "") or "")
    target = rewrite_toolbox_proxy(base)
    if target and target != base:
        if proxy is not None:
            proxy._toolbox_base_url = target
        sbx.toolbox_proxy_url = target


class DaytonaHandle(SandboxHandle):
    platform = "Daytona"
    def __init__(self, client, sbx) -> None:
        self._client = client
        self._sbx = sbx

    @property
    def id(self) -> str:
        return self._sbx.id

    async def exec(self, cmd: str, timeout: int = 60) -> ExecResult:
        t0 = time.perf_counter()
        r = await asyncio.to_thread(self._sbx.process.exec, cmd)
        out = "\n".join(line for line in (r.result or "").splitlines() if "setlocale" not in line)
        return ExecResult(out, r.exit_code, time.perf_counter() - t0)

    async def write_text(self, path: str, text: str) -> None:
        await asyncio.to_thread(self._sbx.fs.upload_file, text.encode(), path)

    async def read_text(self, path: str) -> str:
        data = await asyncio.to_thread(self._sbx.fs.download_file, path)
        return data.decode() if isinstance(data, bytes) else data

    async def close(self) -> None:
        await asyncio.to_thread(self._client.delete, self._sbx)


class DaytonaBackend(Backend):
    label = "Daytona"
    image = DAYTONA_IMAGE

    def __init__(self) -> None:
        missing = missing_settings("daytona")
        if missing:
            raise RuntimeError(f"缺少本地配置：{', '.join(missing)}（写入 config.local.env 或环境变量）")
        from daytona_sdk import Daytona, DaytonaConfig

        token, org = daytona_jwt()
        self._client = Daytona(
            DaytonaConfig(api_url=DAYTONA_API, target="us", jwt_token=token, organization_id=org)
        )

    async def create(self) -> SandboxHandle:
        from daytona_sdk import CreateSandboxFromSnapshotParams

        sbx = await asyncio.to_thread(
            lambda: self._client.create(
                CreateSandboxFromSnapshotParams(language="python", auto_stop_interval=10),
                timeout=180,
            )
        )
        fix_toolbox_proxy(sbx)
        return DaytonaHandle(self._client, sbx)


BACKEND = DaytonaBackend
