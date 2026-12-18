"""图件生成 + 索引 + 链接自检。

1. 从 ``docs/metrics/raw/summary.json`` 生成对比图（纯 SVG，不依赖绘图库）；
2. 扫描 docs/figures 下的图片，按前缀分组写 docs/figures/INDEX.md；
3. 检查 README.md 与 docs/*.md 中的本地图片 / 文档链接是否存在。

用法：
    python scripts/make_figures.py
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
LINK_PATTERN = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")

ORDER = ["e2b", "daytona", "opensandbox"]
LABELS = {"e2b": "E2B", "daytona": "Daytona", "opensandbox": "OpenSandbox"}
COLORS = {"e2b": "#2563eb", "daytona": "#f59e0b", "opensandbox": "#10b981"}
FONT = "Noto Sans CJK SC, Source Han Sans SC, PingFang SC, sans-serif"


def _panel(x: int, y: int, w: int, h: int, title: str, values: dict[str, float], unit: str) -> list[str]:
    parts = [
        f'<g transform="translate({x},{y})">',
        f'<rect width="{w}" height="{h}" rx="10" fill="#f8fafc" stroke="#e2e8f0"/>',
        f'<text x="16" y="26" font-size="14" font-weight="600" fill="#0f172a">{escape(title)}</text>',
    ]
    present = {k: v for k, v in values.items() if isinstance(v, (int, float))}
    if not present:
        parts.append('<text x="16" y="60" font-size="12" fill="#94a3b8">（无数据）</text>')
        parts.append("</g>")
        return parts
    peak = max(present.values()) or 1
    bar_x, bar_w, top, row = 112, w - 200, 48, 30
    if len(present) == 1 and peak == 100:
        peak = 100
    for i, name in enumerate(ORDER):
        if name not in present:
            continue
        value = present[name]
        length = max(2.0, (value / peak) * bar_w)
        yy = top + i * row
        parts.append(
            f'<text x="16" y="{yy + 13}" font-size="12" fill="#334155">{escape(LABELS[name])}</text>'
        )
        parts.append(
            f'<rect x="{bar_x}" y="{yy}" width="{length:.1f}" height="18" rx="4" fill="{COLORS[name]}"/>'
        )
        parts.append(
            f'<text x="{bar_x + length + 8:.1f}" y="{yy + 13}" font-size="11" fill="#475569">'
            f"{value:.1f} {escape(unit)}</text>"
        )
    parts.append("</g>")
    return parts


def _svg(width: int, height: int, panels: list[list[str]], title: str, note: str) -> str:
    header = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{FONT}">',
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="24" y="30" font-size="18" font-weight="700" fill="#0f172a">{escape(title)}</text>',
        f'<text x="24" y="50" font-size="11" fill="#64748b">{escape(note)}</text>',
    ]
    body = [line for panel in panels for line in panel]
    return "\n".join(header + body + ["</svg>", ""])


def _latency_svg(metrics: dict[str, dict]) -> str:
    groups = [
        ("冷创建中位数", "cold_create_median_ms", "ms"),
        ("单次执行中位数", "exec_median_ms", "ms"),
        ("销毁中位数", "teardown_median_ms", "ms"),
        ("池内执行中位数", "pool_exec_median_ms", "ms"),
    ]
    panels = [
        _panel(24 + (i % 2) * 470, 70 + (i // 2) * 190, 440, 170, title,
               {name: metrics.get(name, {}).get(key) for name in ORDER}, unit)
        for i, (title, key, unit) in enumerate(groups)
    ]
    return _svg(960, 460, panels, "延迟对比（越低越好）",
                "端到端 SDK / 控制面往返；创建不含镜像拉取；取自 docs/metrics/raw/summary.json")


def _scale_svg(metrics: dict[str, dict]) -> str:
    groups = [
        ("并发创建 5 个（总耗时）", "concurrent_create_5_ms", "ms"),
        ("池预热 3 个（总耗时）", "pool_warm_3_ms", "ms"),
        ("写 1 MiB 中位数", "file_write_1mib_median_ms", "ms"),
        ("读 1 MiB 中位数", "file_read_1mib_median_ms", "ms"),
    ]
    panels = [
        _panel(24 + (i % 2) * 470, 70 + (i // 2) * 190, 440, 170, title,
               {name: metrics.get(name, {}).get(key) for name in ORDER}, unit)
        for i, (title, key, unit) in enumerate(groups)
    ]
    return _svg(960, 460, panels, "并发与文件 IO（越低越好）",
                "1 MiB 文本读写；每轮校验内容长度；取自 docs/metrics/raw/summary.json")


def _isolation_svg(metrics: dict[str, dict]) -> str:
    values = {name: metrics.get(name, {}).get("isolation_score") for name in ORDER}
    panel = _panel(24, 70, 912, 190, "隔离强度评分（0–100，越高越好）", values, "分")
    return _svg(960, 290, [panel], "隔离强度评分",
                "权重：跨沙箱文件/进程/网络 15+15+15，宿主机文件 20，LAN 不可达 15，非 root 10，只读根盘 5，独立内核 5")


def render_charts(summary_path: Path, fig_dir: Path) -> list[Path]:
    if not summary_path.is_file():
        return []
    payload = json.loads(summary_path.read_text(encoding="utf-8"))
    metrics = {name: item.get("metrics", {}) for name, item in payload.get("methods", {}).items()}
    if not any(metrics.values()):
        return []
    fig_dir.mkdir(parents=True, exist_ok=True)
    charts = {
        "compare_latency_ms.svg": _latency_svg(metrics),
        "compare_scale_ms.svg": _scale_svg(metrics),
        "compare_isolation_score.svg": _isolation_svg(metrics),
    }
    written = []
    for name, content in charts.items():
        target = fig_dir / name
        target.write_text(content, encoding="utf-8")
        written.append(target)
    return written


def figure_index(fig_dir: Path) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = defaultdict(list)
    if fig_dir.is_dir():
        for path in sorted(fig_dir.rglob("*")):
            if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES:
                prefix = path.name.split("_", 1)[0]
                groups[prefix].append(str(path.relative_to(fig_dir)))
    return dict(sorted(groups.items()))


def write_index(fig_dir: Path, groups: dict[str, list[str]]) -> Path:
    lines = ["# 图件索引", "", "由 `scripts/make_figures.py` 生成；命名约定见 [README.md](../figures/README.md)。", ""]
    for prefix, files in groups.items():
        lines.append(f"## {prefix}")
        lines.append("")
        lines.extend(f"- `{name}`" for name in files)
        lines.append("")
    target = fig_dir / "INDEX.md"
    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def check_links() -> list[tuple[str, str]]:
    files = [
        ROOT / "README.md",
        *sorted((ROOT / "docs").rglob("*.md")),
        *sorted((ROOT / "methods").rglob("*.md")),
    ]
    bad: list[tuple[str, str]] = []
    for path in files:
        if not path.is_file() or path.name == "INDEX.md" or "_template" in path.parts:
            continue
        for match in LINK_PATTERN.finditer(path.read_text(encoding="utf-8")):
            link = match.group(1).strip()
            if link.startswith(("http", "mailto:", "#")) or "<" in link:
                continue
            link = link.split("#", 1)[0]
            if not link:
                continue
            if not (path.parent / link).resolve().exists():
                bad.append((str(path.relative_to(ROOT)), link))
    return bad


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="图件生成、索引与链接自检")
    parser.add_argument("--figures", default=str(ROOT / "docs" / "figures"))
    parser.add_argument("--summary", default=str(ROOT / "docs" / "metrics" / "raw" / "summary.json"))
    args = parser.parse_args(argv)

    fig_dir = Path(args.figures)
    fig_dir.mkdir(parents=True, exist_ok=True)
    written = render_charts(Path(args.summary), fig_dir)
    print(f"charts: {len(written)}")
    groups = figure_index(fig_dir)
    target = write_index(fig_dir, groups)
    print(f"figures: {sum(len(v) for v in groups.values())} in {len(groups)} groups")
    print(f"wrote {target.relative_to(ROOT)}")

    bad = check_links()
    for path, link in bad:
        print(f"MISSING {path} -> {link}")
    print(f"broken local links: {len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
