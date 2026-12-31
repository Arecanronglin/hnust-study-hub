"""Inspect the shipped resource manifest against local files; never download."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import unquote


def resolve_resource(base: Path, relpath: str) -> Path | None:
    """Resolve a relative path inside the resource directory (including symlinks)."""
    try:
        base = base.resolve()
        path = (base / relpath).resolve()
        path.relative_to(base)
        return path if path.is_file() else None
    except (ValueError, OSError, RuntimeError):
        return None


def inspect_catalog(manifest: Path, base: Path) -> dict:
    source = manifest.read_text(encoding="utf-8")
    marker = "const PKU_GROUPS = "
    groups, _ = json.JSONDecoder().raw_decode(source.split(marker, 1)[1])
    files = {}
    total_bytes = 0
    for group in groups:
        for item in group.get("files", []):
            url = item["url"]
            if not url.startswith("/resources/pku/"):
                continue
            path = resolve_resource(base, unquote(url[len("/resources/"):]))
            expected = int(item.get("size") or 0)
            try:
                actual = path.stat().st_size if path else 0
                status = "missing" if path is None else (
                    "available" if actual > 0 and (not expected or actual == expected) else "size_mismatch"
                )
            except OSError:
                actual, status = 0, "missing"
            files[url] = status
            if status == "available":
                total_bytes += actual
    return {
        "ok": True,
        "files": files,
        "available": sum(v == "available" for v in files.values()),
        "missing": sum(v == "missing" for v in files.values()),
        "sizeMismatch": sum(v == "size_mismatch" for v in files.values()),
        "total": len(files),
        "availableBytes": total_bytes,
    }
