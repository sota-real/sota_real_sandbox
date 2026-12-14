"""服务端地址、探针与凭据（**模板配置**）。

本文件只定义读取方式与模板默认值，**不包含任何真实 IP、端口或密钥**：

1. 本地配置：仓库根 ``config.local.env``（已 .gitignore），放真实地址 / 端口 / 凭据；
2. 环境变量：``SOTA_REAL_SANDBOX_*``，优先级最高；
3. 模板默认值：仅镜像名等与机器无关的项。

优先级：环境变量 > ``config.local.env`` > 本文件默认值。
变量名前缀：``SOTA_REAL_SANDBOX_``。
"""

from __future__ import annotations

import os
from pathlib import Path

from .paths import repo_root

ENV_PREFIX = "SOTA_REAL_SANDBOX"
LOCAL_CONFIG_NAME = "config.local.env"


def _load_local_config() -> None:
    """读取仓库根 ``config.local.env``（若存在），不覆盖已有环境变量。"""
    path = repo_root() / LOCAL_CONFIG_NAME
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_local_config()


def env(name: str, default: str = "") -> str:
    return os.environ.get(f"{ENV_PREFIX}_{name}", default)


# ---------------- E2B ----------------
# 地址与凭据必须由本地配置提供，模板不写死任何 IP / 端口。
E2B_API = env("E2B_API")
E2B_PROXY = env("E2B_PROXY")
E2B_KEY = env("E2B_KEY")
E2B_IMAGE = env("E2B_IMAGE", "base")

# ---------------- Daytona ----------------
DAYTONA_API = env("DAYTONA_API")
DAYTONA_DEX = env("DAYTONA_DEX")
DAYTONA_USER = env("DAYTONA_USER")
DAYTONA_PASSWORD = env("DAYTONA_PASSWORD")
DAYTONA_IMAGE = env("DAYTONA_IMAGE", "python")
# 远程访问时服务端返回的 toolbox 代理常是 proxy.localhost，需要显式改写；
# 留空则自动把 localhost 主机名替换成 DAYTONA_API 的主机名（保留端口）。
DAYTONA_TOOLBOX_PROXY = env("DAYTONA_TOOLBOX_PROXY")

# ---------------- OpenSandbox ----------------
OSB_DOMAIN = env("OSB_DOMAIN")
OSB_KEY = env("OSB_KEY")
OSB_IMAGE = env("OSB_IMAGE", "python:3.12-slim")

# ---------------- 隔离探针（本地环境相关）----------------
# 服务宿主机上一个必然存在的路径；留空则 host_file_hidden 记为未知（0 分）。
HOST_PROBE_FILE = env("HOST_PROBE_FILE")
# 服务宿主机内核版本；留空则 independent_kernel 记为未知（0 分）。
HOST_KERNEL = env("HOST_KERNEL")
# 沙箱访问宿主机 LAN 服务的探针；未显式配置时由 OSB_DOMAIN 推导。
LAN_PROBE_URL = env("LAN_PROBE_URL") or (f"http://{OSB_DOMAIN}/health" if OSB_DOMAIN else "")

SERVICE_ENDPOINTS = {
    "e2b": {"api": E2B_API, "proxy": E2B_PROXY, "image": E2B_IMAGE},
    "daytona": {"api": DAYTONA_API, "dex": DAYTONA_DEX, "image": DAYTONA_IMAGE},
    "opensandbox": {"domain": OSB_DOMAIN, "image": OSB_IMAGE},
}

REQUIRED_SETTINGS = {
    "e2b": ("E2B_API", "E2B_PROXY", "E2B_KEY"),
    "daytona": ("DAYTONA_API", "DAYTONA_DEX", "DAYTONA_USER", "DAYTONA_PASSWORD"),
    "opensandbox": ("OSB_DOMAIN", "OSB_KEY"),
}


def missing_settings(method: str) -> list[str]:
    """返回某方案缺失的本地配置项（用于 CLI 给出明确提示）。"""
    values = {
        "E2B_API": E2B_API,
        "E2B_PROXY": E2B_PROXY,
        "E2B_KEY": E2B_KEY,
        "DAYTONA_API": DAYTONA_API,
        "DAYTONA_DEX": DAYTONA_DEX,
        "DAYTONA_USER": DAYTONA_USER,
        "DAYTONA_PASSWORD": DAYTONA_PASSWORD,
        "OSB_DOMAIN": OSB_DOMAIN,
        "OSB_KEY": OSB_KEY,
    }
    return [f"{ENV_PREFIX}_{name}" for name in REQUIRED_SETTINGS.get(method, ()) if not values.get(name)]


def local_config_file() -> Path:
    return repo_root() / LOCAL_CONFIG_NAME
