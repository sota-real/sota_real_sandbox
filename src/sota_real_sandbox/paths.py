"""统一路径约定（所有脚本、适配器、测试都从这里取路径）。

目录契约（详见 AGENTS.md §4）：
- 共享数据 ``data/``、共享文档 ``docs/``、公共代码 ``src/``；
- 每个方案一个自包含目录 ``methods/<name>/``（输出、权重、文档、代码都在里面）。

环境变量前缀 ``SOTA_REAL_SANDBOX``：
- ``SOTA_REAL_SANDBOX_OUTPUTS``   覆盖各方案运行产物根目录（默认 ``methods/<name>/outputs``）；
- ``SOTA_REAL_SANDBOX_WEIGHTS``   覆盖权重根目录（默认 ``methods/<name>/weights``；未设置时回退到共享 ``weights/``）。
"""

from __future__ import annotations

import os
from pathlib import Path

ENV_PREFIX = "SOTA_REAL_SANDBOX"
# 方案目录 / method.json.name 必须匹配的命名规范（snake_case，可作 Python 标识符）
METHOD_NAME_PATTERN = r"^[a-z][a-z0-9_]*$"


def repo_root() -> Path:
    """仓库根目录（src/<pkg>/paths.py 往上两级）。"""
    return Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    return repo_root() / "data"


def raw_dir() -> Path:
    return data_dir() / "raw"


def processed_dir() -> Path:
    return data_dir() / "processed"


def docs_dir() -> Path:
    return repo_root() / "docs"


def figures_dir() -> Path:
    return docs_dir() / "figures"


def metrics_dir() -> Path:
    return docs_dir() / "metrics" / "raw"


def methods_dir() -> Path:
    """所有方案目录的根：``methods/<name>/``（``_template`` 为模板，不算方案）。"""
    return repo_root() / "methods"


def method_dir(name: str) -> Path:
    return methods_dir() / name


def _root_override(name: str, default: Path) -> Path:
    value = os.environ.get(f"{ENV_PREFIX}_{name}")
    return Path(value).expanduser() if value else default


def method_outputs_dir(name: str) -> Path:
    """方案运行产物目录（默认 ``methods/<name>/outputs``，已 gitignore）。"""
    base = _root_override("OUTPUTS", methods_dir())
    return base / name / "outputs" if "OUTPUTS" in os.environ else method_dir(name) / "outputs"


def method_weights_dir(name: str) -> Path:
    """方案权重目录（默认 ``methods/<name>/weights``，已 gitignore）。"""
    override = os.environ.get(f"{ENV_PREFIX}_WEIGHTS")
    if override:
        return Path(override).expanduser() / name
    return method_dir(name) / "weights"


def method_results_dir(name: str) -> Path:
    """方案指标归档目录（默认 ``methods/<name>/results``，入库，report 的唯一输入）。"""
    return method_dir(name) / "results"


def shared_outputs_dir() -> Path:
    """跨方案共享缓存 / 中间产物目录（默认 ``<repo>/outputs``，已 gitignore）。

    仅用于跨方案共用的缓存；方案自己的产物必须写 ``method_outputs_dir(name)``。
    """
    return repo_root() / "outputs"


def weights_dir() -> Path:
    """共享权重根目录，可用环境变量覆盖（默认 ``<repo>/weights``）。

    本方向不涉及模型权重，保留仅为遵循 sota_real 系列的目录约定；方案专属权重
    应放 ``method_weights_dir(name)``。
    """
    override = os.environ.get(f"{ENV_PREFIX}_WEIGHTS")
    return Path(override).expanduser() if override else repo_root() / "weights"
