"""Device-local personal plans; no platform writes or account credentials."""
from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import secrets
from typing import Any


class TaskError(ValueError):
    pass


def read_tasks(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, list) or any(not isinstance(item, dict) or not item.get("id") for item in value):
            raise ValueError("invalid data")
        return value
    except (OSError, ValueError, TypeError) as exc:
        # Never silently overwrite an unreadable task file.
        raise TaskError("本机待办文件无法读取，请备份后检查 data/personal_tasks.json") from exc


def save_tasks(path: Path, tasks: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)
    except OSError as exc:
        raise TaskError("保存本机待办失败，请检查磁盘空间和权限。") from exc


def create_task(path: Path, payload: Any) -> dict:
    if not isinstance(payload, dict):
        raise TaskError("请输入待办事项。")
    title = payload.get("title")
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 120:
        raise TaskError("标题须为 1–120 个字符。")
    due = payload.get("due") or ""
    if not isinstance(due, str):
        raise TaskError("截止时间格式无效。")
    if due:
        try:
            dt = datetime.fromisoformat(due)
            if dt.tzinfo is not None or "T" not in due or len(due) != 16:
                raise ValueError
            due = dt.isoformat(timespec="minutes")
        except ValueError as exc:
            raise TaskError("截止时间须为本机日期和时间。") from exc
    tasks = read_tasks(path)
    if len(tasks) >= 1000:
        raise TaskError("本机待办已达 1000 条，请先清理旧事项。")
    task = {"id": secrets.token_hex(12), "title": title.strip(), "due": due,
            "done": False, "createdAt": datetime.now().isoformat(timespec="seconds")}
    tasks.append(task)
    save_tasks(path, tasks)
    return task


def update_task(path: Path, task_id: str, done: Any) -> dict:
    if type(done) is not bool:
        raise TaskError("完成状态无效。")
    tasks = read_tasks(path)
    for task in tasks:
        if task["id"] == task_id:
            task["done"] = done
            save_tasks(path, tasks)
            return task
    raise TaskError("这条待办已不存在，请刷新。")


def delete_task(path: Path, task_id: str) -> None:
    tasks = read_tasks(path)
    remaining = [task for task in tasks if task["id"] != task_id]
    if len(remaining) == len(tasks):
        raise TaskError("这条待办已不存在，请刷新。")
    save_tasks(path, remaining)
