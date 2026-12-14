"""统一路径约定（所有脚本、适配器、测试都从这里取路径）。

复制模板后请把环境变量前缀 ``SOTA_REAL_SANDBOX`` 改为 ``SOTA_REAL_<DIRECTION>``。
"""

from __future__ import annotations

import os
from pathlib import Path

ENV_PREFIX = "SOTA_REAL_SANDBOX"


def repo_root() -> Path:
    """仓库根目录（src/<pkg>/paths.py 往上两级）。"""
    return Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    return repo_root() / "data"


def raw_dir() -> Path:
    return data_dir() / "raw"


def processed_dir() -> Path:
    return data_dir() / "processed"


def outputs_dir() -> Path:
    return repo_root() / "outputs"


def docs_dir() -> Path:
    return repo_root() / "docs"


def figures_dir() -> Path:
    return docs_dir() / "figures"


def metrics_dir() -> Path:
    return docs_dir() / "metrics" / "raw"


def weights_dir() -> Path:
    """权重目录，可用环境变量覆盖（默认 <repo>/weights）。"""
    override = os.environ.get(f"{ENV_PREFIX}_WEIGHTS")
    return Path(override).expanduser() if override else repo_root() / "weights"
