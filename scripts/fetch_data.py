"""按 data/raw/SOURCES.json 拉取公开数据并校验。

用法：
    python scripts/fetch_data.py --list
    python scripts/fetch_data.py --check
    python scripts/fetch_data.py --download

只允许公开可下载的数据；保密 / 内部数据不得写入 SOURCES.json。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_sources(path: Path) -> dict:
    if not path.is_file():
        raise SystemExit(f"找不到 {path}；请先按 data/raw/README.md 填写 SOURCES.json")
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def cmd_list(sources: dict) -> int:
    items = sources.get("items", [])
    if not items:
        print("SOURCES.json 里没有 items")
        return 0
    print(f"{'id':<24} {'bytes':>12}  license  url")
    for item in items:
        print(f"{item.get('id', '?'):<24} {item.get('bytes', 0):>12}  {item.get('license', '?'):<8} {item.get('url', '')}")
    return 0


def cmd_check(sources: dict) -> int:
    missing = 0
    for item in sources.get("items", []):
        rel = item.get("path")
        if not rel:
            continue
        path = ROOT / "data" / rel
        if not path.is_file():
            print(f"MISSING {rel}")
            missing += 1
            continue
        expected = item.get("sha256")
        actual = sha256_of(path)
        status = "OK" if not expected or expected == actual else "SHA256-MISMATCH"
        if status != "OK":
            missing += 1
        print(f"{status:<15} {rel}")
    return 1 if missing else 0


def cmd_download(sources: dict) -> int:
    for item in sources.get("items", []):
        rel = item.get("path")
        url = item.get("url")
        if not rel or not url:
            continue
        target = ROOT / "data" / rel
        if target.is_file() and (not item.get("sha256") or sha256_of(target) == item["sha256"]):
            print(f"SKIP    {rel}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        print(f"GET     {url} -> {rel}")
        urllib.request.urlretrieve(url, target)
        if item.get("sha256") and sha256_of(target) != item["sha256"]:
            print(f"SHA256-MISMATCH {rel}", file=sys.stderr)
            return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="拉取 / 校验公开数据")
    parser.add_argument("--sources", default=str(ROOT / "data" / "raw" / "SOURCES.json"))
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--list", action="store_true", help="列出数据条目")
    group.add_argument("--check", action="store_true", help="校验已下载文件的 sha256")
    group.add_argument("--download", action="store_true", help="下载缺失文件")
    args = parser.parse_args(argv)

    sources = load_sources(Path(args.sources))
    if args.check:
        return cmd_check(sources)
    if args.download:
        return cmd_download(sources)
    return cmd_list(sources)


if __name__ == "__main__":
    raise SystemExit(main())
