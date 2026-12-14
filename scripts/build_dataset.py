"""校验固定负载并生成 processed 清单。

1. 读取 ``data/raw/workloads.json``，补默认值并校验字段；
2. 写 ``data/processed/workloads.json``（评测实际读取）；
3. 写 ``data/processed/MANIFEST.json``（构建日期 / 原始文件 / 逐项负载 / 步骤）。

用法：
    python scripts/build_dataset.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sota_real_sandbox.workloads import load  # noqa: E402


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize(raw: Path, out: Path) -> list[dict]:
    """校验 workloads.json，写出标准化负载清单。"""
    spec_path = raw / "workloads.json"
    workloads = load(spec_path)
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "dataset": workloads.dataset,
        "items": [{"id": item.id, "kind": item.kind, **item.params} for item in workloads.items],
    }
    (out / "workloads.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
    return [
        {
            "step": "validate_workloads",
            "source": str(spec_path.relative_to(ROOT)),
            "dataset": workloads.dataset,
            "items": [item.id for item in workloads.items],
            "sha256": sha256_of(spec_path),
        }
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="构建固定评测负载清单")
    parser.add_argument("--raw", default=str(ROOT / "data" / "raw"))
    parser.add_argument("--out", default=str(ROOT / "data" / "processed"))
    args = parser.parse_args(argv)

    raw, out = Path(args.raw), Path(args.out)
    sources = raw / "SOURCES.json"
    source_ids: list = []
    if sources.is_file():
        source_ids = [item.get("id") for item in json.loads(sources.read_text(encoding="utf-8")).get("items", [])]

    files = sorted(p for p in raw.rglob("*") if p.is_file() and p.name not in {"SOURCES.json", "README.md"})
    steps = normalize(raw, out)
    workloads = load(out / "workloads.json")
    manifest = {
        "built": date.today().isoformat(),
        "dataset": workloads.dataset,
        "source_ids": source_ids,
        "raw_files": [{"path": str(p.relative_to(raw)), "bytes": p.stat().st_size} for p in files],
        "workloads": [
            {"id": item.id, "kind": item.kind, "params": item.params} for item in workloads.items
        ],
        "steps": steps,
    }
    out.mkdir(parents=True, exist_ok=True)
    target = out / "MANIFEST.json"
    target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"raw files: {len(files)}")
    print(f"workloads: {workloads.dataset} ({len(workloads.items)} 项)")
    print(f"wrote {target.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
