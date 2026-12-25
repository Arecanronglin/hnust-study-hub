#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 libpku 精选的 133 个文件重新下载到 resources/pku/libpku/（北大资料在本机的一部分）。

背景：北大资料文件约 191 MB，且版权归原作者，不进 GitHub 仓库 / Release zip；
      这个脚本只重下 lib-pku/libpku 的 133 个文件（约 109 MB）；你给的 3 组本地资料
      （计算机组织与体系结构 / 周明辉开源讲解 / 北京大学信息科学技术学院资料）需自己带文件夹。

用法（在项目根目录）：
    .venv\\Scripts\\python.exe tools\\fetch_pku_libpku.py
    .venv\\Scripts\\python.exe tools\\fetch_pku_libpku.py --workers 8

数据来源：读取 static/pkudata.js 里的文件清单 → raw.githubusercontent.com/lib-pku/libpku/master/专业课/...
只依赖 Python 标准库；下载失败自动重试 3 次；已存在且大小一致的文件会跳过。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKUDATA = ROOT / "static" / "pkudata.js"
OUT = ROOT / "resources" / "pku" / "libpku"
RAW = "https://raw.githubusercontent.com/lib-pku/libpku/master/"


def load_groups() -> list[dict]:
    text = PKUDATA.read_text(encoding="utf-8")
    marker = "const PKU_GROUPS = "
    i = text.index(marker) + len(marker)
    groups, _ = json.JSONDecoder().raw_decode(text[i:])
    return groups


def fetch(url: str, dst: Path, size: int, tries: int = 4) -> None:
    last = ""
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "hnust-study-hub-pku-fetch"})
            with urllib.request.urlopen(req, timeout=120) as r, open(dst, "wb") as w:
                while True:
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    w.write(chunk)
            got = dst.stat().st_size
            if size and got != size:
                raise RuntimeError(f"size mismatch got {got} want {size}")
            return
        except Exception as exc:  # noqa: BLE001
            last = repr(exc)
            if dst.exists():
                try:
                    dst.unlink()
                except OSError:
                    pass
            time.sleep(2 + attempt * 2)
    raise RuntimeError(f"{dst.name}: {last}")


def main() -> int:
    ap = argparse.ArgumentParser(description="重下 libpku 精选 CS 资料（133 个文件）")
    ap.add_argument("--workers", type=int, default=6, help="并发数，默认 6")
    ap.add_argument("--dry-run", action="store_true", help="只统计，不下载")
    args = ap.parse_args()

    if not PKUDATA.exists():
        print("找不到 static/pkudata.js；请在项目根目录运行本脚本。")
        return 2
    groups = load_groups()
    jobs = []
    for g in groups:
        if g.get("source") != "libpku":
            continue
        for f in g.get("files", []):
            prefix = "/resources/pku/libpku/"
            if not f["url"].startswith(prefix):
                continue
            rel = urllib.parse.unquote(f["url"][len(prefix):])
            jobs.append((f["url"], rel, f["size"], g["title"]))

    local_groups = [g for g in groups if g.get("source") == "local"]
    need = []
    have = 0
    for _, rel, size, _ in jobs:
        dst = OUT / rel
        if dst.exists() and dst.stat().st_size == size:
            have += 1
        else:
            need.append((rel, size))
    total_mb = sum(size for _, rel, size, _ in jobs if not ((OUT / rel).exists() and (OUT / rel).stat().st_size == size)) / 1024 / 1024
    print(f"libpku 文件 {len(jobs)} 个：已有 {have}，待下 {len(need)}（约 {total_mb:.1f} MB）")
    print(f"本地 3 组（{sum(len(g.get('files', [])) for g in local_groups)} 个）不在 libpku：请自己保留文件夹：")
    for g in local_groups:
        folder = urllib.parse.unquote(g["files"][0]["url"].split("/resources/pku/", 1)[1].split("/")[0]) if g.get("files") else "?"
        print("  -", "resources/pku/" + folder, "←", g["title"])
    if args.dry_run or not need:
        print("无需下载。" if not need else "dry-run：不下载。")
        return 0

    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    ok = fail = 0
    fails = []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = {}
        for url, rel, size, title in jobs:
            dst = OUT / rel
            if dst.exists() and dst.stat().st_size == size:
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            futs[ex.submit(fetch, RAW + urllib.parse.quote("专业课/" + rel), dst, size)] = rel
        for i, fut in enumerate(as_completed(futs), 1):
            rel = futs[fut]
            try:
                fut.result()
                ok += 1
                if i % 10 == 0 or i == len(futs):
                    print(f"[{i}/{len(futs)}] ok={ok} fail={fail} elapsed={time.time() - t0:.0f}s", flush=True)
            except Exception as exc:  # noqa: BLE001
                fail += 1
                fails.append(str(exc))
                print("FAIL", exc, flush=True)
    print(f"DONE ok={ok} fail={fail} elapsed={time.time() - t0:.0f}s")
    if fails:
        print("失败列表：\n" + "\n".join(fails))
        return 1
    print("全部下载完成；刷新页面即可（pkudata.js 已带清单，不需要重建）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
