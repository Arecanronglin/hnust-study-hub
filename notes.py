# -*- coding: utf-8 -*-
"""录播/录屏 → 语音转写 → AI 课程笔记 / Mermaid 思维导图 的后端模块。

设计目标
--------
* 只依赖项目已有的 ``httpx``；本地 ASR 是可选增强（``faster-whisper``）。
* 不依赖 FastAPI / server.py，可被 server.py 直接 ``import notes`` 使用：:

      import notes
      tr = await notes.transcribe(audio_path)              # {"text", "segments", ...}
      out = await notes.generate_notes(tr["text"], title="高等数学 · 函数的极限", course="高等数学")
      # out["markdown"], out["mindmap"]

  也提供同步包装 ``transcribe_sync`` / ``generate_notes_sync`` 与一步到位的
  ``notes_from_audio``（转写 + 生成笔记）。

* AI 配置：读取项目 ``data/ai_config.json``（与现有 /api/ai/chat 使用同一份配置），
  不写死任何 key；也可用 ``config={...}`` 或环境变量覆盖。
* ASR 配置：默认读环境变量 ``NOTES_ASR_*`` / 可选 ``data/asr_config.json`` /
  ``data/ai_config.json`` 里的 ``asr`` 字段，或调用时直接传 ``http_config``。
  本项目目前没有 ASR 配置，需要前端/主代理写入后 HTTP ASR 才会启用。
* 不在 stdout 打印密钥；错误信息也不包含密钥。

对外主要 API
------------
``transcribe(audio_path, *, backend="auto", ...) -> dict``
    auto：优先本地 faster-whisper，失败且配置了 HTTP ASR 时自动回退；
    local：只用 faster-whisper；http：只用 OpenAI 兼容 /audio/transcriptions。
    返回 ``{ok, text, segments, language, duration, backend, engine, model, elapsed_ms, warnings}``。

``generate_notes(transcript, title="", course="", *, ...) -> dict``
    返回 ``{ok, markdown, mindmap, title, summary, sections, mindmap_info, ...}``；
    网络/鉴权/解析彻底失败时抛 ``GenerationError``（消息可直接展示给用户）。

``notes_from_audio(audio_path, *, title="", course="", transcribe_options=None, generate_options=None)``
    转写 + 生成笔记一步到位，返回 generate_notes 的结果并附加 ``transcript`` 摘要。

长输入策略
----------
短转写（≤ max_chars，默认 12000 字）单次调用 LLM。
超过时按句子边界均匀切成最多 ``max_chunks``（默认 6）段：若单段仍超过 ``max_chars``，
保留该段前约 66% + 后约 34%，中间标注省略；逐段提炼要点（并发 3 路）后再合并成最终笔记。
因此默认最多完整覆盖约 72000 字的转写；更长的转写会被均匀抽样，``truncated=True`` 并给出 warning。
"""

from __future__ import annotations

import asyncio
import json
import math
import os
import re
import threading
import time
from pathlib import Path
from typing import Any

import httpx

__all__ = [
    "NotesError",
    "TranscriptionError",
    "GenerationError",
    "transcribe",
    "generate_notes",
    "notes_from_audio",
    "transcribe_sync",
    "generate_notes_sync",
    "load_ai_config",
    "load_asr_config",
    "asr_status",
    "chunk_transcript",
    "clean_transcript",
    "normalize_mindmap",
    "validate_mindmap",
    "build_mindmap_from_markdown",
    "build_initial_prompt",
    "DEFAULT_AI_CONFIG_PATH",
    "DEFAULT_ASR_CONFIG_PATH",
]

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DEFAULT_AI_CONFIG_PATH = DATA_DIR / "ai_config.json"
# 可选：前端/主代理可把 ASR 配置写到这里（本模块不会自动创建它）
DEFAULT_ASR_CONFIG_PATH = DATA_DIR / "asr_config.json"

DEFAULT_LOCAL_MODEL = "base"          # faster-whisper: tiny / base / small / medium / large-v3
DEFAULT_ASR_LANGUAGE = "zh"
DEFAULT_ZH_PROMPT = (
    "以下是普通话大学课程讲课录音，请使用简体中文和规范标点转写。"
    "常见术语：函数、极限、趋近、定理、定义、性质、例题、考点。"
)
DEFAULT_MAX_CHARS = 12000
DEFAULT_MAX_CHUNKS = 6
DEFAULT_MAX_TOKENS = 4096
DEFAULT_TIMEOUT = 180.0
DEFAULT_ASR_TIMEOUT = 300.0

_HTTP_ASR_ENV = {
    "baseUrl": "NOTES_ASR_BASE_URL",
    "apiKey": "NOTES_ASR_API_KEY",
    "model": "NOTES_ASR_MODEL",
    "language": "NOTES_ASR_LANGUAGE",
    "prompt": "NOTES_ASR_PROMPT",
    "response_format": "NOTES_ASR_RESPONSE_FORMAT",
    "timeout": "NOTES_ASR_TIMEOUT",
}
_AI_ENV = {
    "provider": "NOTES_AI_PROVIDER",
    "baseUrl": "NOTES_AI_BASE_URL",
    "apiKey": "NOTES_AI_API_KEY",
    "model": "NOTES_AI_MODEL",
}


# ---------------------------------------------------------------------------
# 异常
# ---------------------------------------------------------------------------

class NotesError(Exception):
    """notes 模块的统一异常基类；str(e) 可直接展示给用户。"""


class TranscriptionError(NotesError):
    """音频转写失败。"""


class GenerationError(NotesError):
    """AI 笔记 / 思维导图生成失败。"""


class _ApiError(Exception):
    """内部：一次模型 API 调用的失败信息。"""

    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        retryable: bool = False,
        context_too_long: bool = False,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.retryable = retryable
        self.context_too_long = context_too_long


# ---------------------------------------------------------------------------
# 配置读取（不打印、不记录密钥）
# ---------------------------------------------------------------------------

def _read_json_dict(path: str | Path) -> dict[str, Any]:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def load_ai_config(
    config: dict[str, Any] | None = None,
    config_path: str | Path | None = None,
) -> dict[str, Any]:
    """读取 AI 模型配置：data/ai_config.json → 环境变量补缺 → 显式 config 覆盖。

    兼容 snake_case（base_url / api_key / model_id）写法；不修改任何文件。
    """
    data: dict[str, Any] = {}
    data.update(_read_json_dict(config_path or DEFAULT_AI_CONFIG_PATH))
    for key, env in _AI_ENV.items():
        if not data.get(key) and os.environ.get(env):
            data[key] = os.environ[env]
    if isinstance(config, dict):
        for key, val in config.items():
            if val is not None:
                data[key] = val
    # snake_case 兼容
    if not data.get("baseUrl"):
        data["baseUrl"] = data.get("base_url") or data.get("baseURL") or ""
    if not data.get("apiKey"):
        data["apiKey"] = data.get("api_key") or data.get("key") or ""
    if not data.get("model"):
        data["model"] = data.get("model_id") or data.get("modelId") or ""
    return data


def _asr_defaults() -> dict[str, Any]:
    """ASR 默认配置（不含密钥输出）：可选 data/asr_config.json + env + ai_config.asr。"""
    data: dict[str, Any] = {}
    data.update(_read_json_dict(DEFAULT_ASR_CONFIG_PATH))
    ai_cfg = _read_json_dict(DEFAULT_AI_CONFIG_PATH)
    if isinstance(ai_cfg.get("asr"), dict):
        for key, val in ai_cfg["asr"].items():
            data.setdefault(key, val)
    for key, env in _HTTP_ASR_ENV.items():
        if not data.get(key) and os.environ.get(env):
            data[key] = os.environ[env]
    return data


def load_asr_config(http_config: dict[str, Any] | None = None) -> dict[str, Any]:
    """合并 ASR 配置：data/asr_config.json / ai_config.asr → 环境变量 → 显式 http_config。

    预期字段：baseUrl, apiKey, model, language, prompt, response_format, timeout。
    兼容 snake_case（base_url / api_key / responseFormat）。
    """
    data = _asr_defaults()
    if isinstance(http_config, dict):
        for key, val in http_config.items():
            if val is not None:
                data[key] = val
    if not data.get("baseUrl"):
        data["baseUrl"] = data.get("base_url") or ""
    if not data.get("apiKey"):
        data["apiKey"] = data.get("api_key") or data.get("key") or ""
    if not data.get("model"):
        data["model"] = data.get("model_id") or data.get("modelId") or ""
    if not data.get("response_format"):
        data["response_format"] = data.get("responseFormat") or "json"
    return data


def _http_asr_ready(cfg: dict[str, Any]) -> bool:
    return bool(str(cfg.get("baseUrl") or "").strip() and str(cfg.get("model") or "").strip())


def asr_status() -> dict[str, Any]:
    """给前端/主代理探活用：本地 faster-whisper 是否已安装、HTTP ASR 是否已配置。"""
    cfg = load_asr_config()
    return {
        "faster_whisper_installed": _faster_whisper_installed(),
        "local_model_default": DEFAULT_LOCAL_MODEL,
        "local_model_dir": str(_default_model_dir()),
        "http_asr_configured": _http_asr_ready(cfg),
        "http_asr_base_url": str(cfg.get("baseUrl") or ""),
        "http_asr_model": str(cfg.get("model") or ""),
        "http_asr_has_key": bool(str(cfg.get("apiKey") or "").strip()),
    }


# ---------------------------------------------------------------------------
# 通用小工具
# ---------------------------------------------------------------------------

_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


def _is_cjk(ch: str) -> bool:
    return bool(ch and _CJK_RE.match(ch))


def _smart_join(parts: list[str]) -> str:
    """拼接转写片段：中文之间不加空格，英文单词之间补空格。"""
    out = ""
    for part in parts:
        p = re.sub(r"\s+", " ", str(part or "")).strip()
        if not p:
            continue
        if not out:
            out = p
        elif _is_cjk(out[-1]) or _is_cjk(p[0]) or out[-1] in "，。！？；：、,.!?;:":
            out += p
        else:
            out += " " + p
    return out


def _coerce_transcript(value: Any) -> str:
    """允许 str / {"text": ...} / [{"text": ...}] / ["..."] 几种形态。"""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        if isinstance(value.get("text"), str):
            return value["text"]
        segs = value.get("segments")
        if isinstance(segs, list):
            return _smart_join([str(x.get("text") or "") if isinstance(x, dict) else str(x) for x in segs])
        raise GenerationError("transcript 为 dict 时需包含 text 或 segments 字段")
    if isinstance(value, (list, tuple)):
        return _smart_join([str(x.get("text") or "") if isinstance(x, dict) else str(x) for x in value])
    raise GenerationError("transcript 需为字符串、带 text 的 dict 或转写片段列表")


def clean_transcript(transcript: Any) -> str:
    """规范化转写文本：统一换行、去掉控制字符、压缩空白，不改动内容。"""
    text = _coerce_transcript(transcript)
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u3000", " ")
    text = text.replace("\ufeff", "")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _wav_duration(path: str | Path) -> float:
    """无 ffmpeg 时用 stdlib 读 wav 时长；非 wav 或失败返回 0。"""
    try:
        import wave

        with wave.open(str(path), "rb") as wf:
            rate = wf.getframerate() or 0
            if rate > 0:
                return round(wf.getnframes() / float(rate), 2)
    except Exception:
        pass
    return 0.0


def _audio_mime(path: Path) -> str:
    return {
        ".wav": "audio/wav",
        ".mp3": "audio/mpeg",
        ".m4a": "audio/mp4",
        ".mp4": "audio/mp4",
        ".webm": "audio/webm",
        ".ogg": "audio/ogg",
        ".opus": "audio/ogg",
        ".flac": "audio/flac",
        ".aac": "audio/aac",
    }.get(path.suffix.lower(), "application/octet-stream")


# ---------------------------------------------------------------------------
# 转写 · 本地 faster-whisper
# ---------------------------------------------------------------------------

_WHISPER_CACHE: dict[tuple[str, str | None, str, str], Any] = {}
_WHISPER_LOAD_LOCK = threading.Lock()
_WHISPER_INFER_LOCK = threading.Lock()


def _faster_whisper_installed() -> bool:
    try:
        import importlib.util

        return importlib.util.find_spec("faster_whisper") is not None
    except Exception:
        return False


def _default_model_dir() -> Path:
    env = os.environ.get("NOTES_WHISPER_DIR")
    if env:
        return Path(env).expanduser()
    return Path.home() / ".cache" / "hnust-study-hub" / "whisper"


def _resolve_model_source(model_size: str, model_dir: str | Path | None) -> tuple[str, str | None]:
    """model_size 可以是 base/small 等别名，也可以是本地模型目录绝对路径。"""
    raw = str(model_size or DEFAULT_LOCAL_MODEL).strip() or DEFAULT_LOCAL_MODEL
    p = Path(raw).expanduser()
    if p.is_dir():
        return str(p), None
    root = Path(model_dir).expanduser() if model_dir else _default_model_dir()
    # 约定：<model_dir>/<别名>/ 下若已有模型文件，则直接离线加载（避免重复下载）
    candidate = root / raw
    if candidate.is_dir() and (candidate / "model.bin").is_file():
        return str(candidate), None
    return raw, str(root)


def build_initial_prompt(title: str = "", course: str = "") -> str:
    """根据课程名/标题生成 Whisper 提示词，给专有名词和术语一点上下文。"""
    base = DEFAULT_ZH_PROMPT
    hint = "；".join(x for x in (str(course or "").strip(), str(title or "").strip()) if x)
    if hint:
        base += f"课程主题：{hint}。"
    return base


def _simplify_result(res: dict[str, Any], simplify: bool) -> dict[str, Any]:
    """可选：用 zhconv 把 Whisper 偶尔输出的繁体转为简体（未安装则静默跳过）。"""
    if not simplify:
        return res
    try:
        from zhconv import convert  # type: ignore
    except Exception:
        return res
    try:
        text = str(res.get("text") or "")
        if text and _CJK_RE.search(text):
            res["text"] = convert(text, "zh-cn")
            for seg in res.get("segments") or []:
                st = str(seg.get("text") or "")
                if st:
                    seg["text"] = convert(st, "zh-cn")
    except Exception:
        pass
    return res


def _get_whisper_model(
    model_size: str,
    model_dir: str | Path | None,
    device: str,
    compute_type: str,
) -> Any:
    source, download_root = _resolve_model_source(model_size, model_dir)
    key = (source, download_root, device, compute_type)
    with _WHISPER_LOAD_LOCK:
        if key in _WHISPER_CACHE:
            return _WHISPER_CACHE[key]
        try:
            from faster_whisper import WhisperModel
        except Exception as exc:  # noqa: BLE001
            raise TranscriptionError(
                "本地 ASR 不可用：未安装 faster-whisper。请执行 "
                "`.venv\\Scripts\\python.exe -m pip install faster-whisper`，"
                "或配置 HTTP ASR（http_config / NOTES_ASR_*）。"
            ) from exc
        try:
            model = WhisperModel(
                source,
                device=device,
                compute_type=compute_type,
                download_root=download_root,
            )
        except Exception as exc:  # noqa: BLE001
            raise TranscriptionError(
                f"加载本地 Whisper 模型失败（{source}）：{type(exc).__name__}: {str(exc)[:260]}。"
                "可检查网络/磁盘，或改用 HTTP ASR；也可把模型目录直接作为 model_size 传入，"
                "或设置 NOTES_WHISPER_DIR 指向已下载的模型缓存。"
            ) from exc
        _WHISPER_CACHE[key] = model
        return model


def _transcribe_local_sync(
    audio_path: Path,
    *,
    model_size: str,
    local_model_dir: str | Path | None,
    device: str,
    compute_type: str,
    language: str | None,
    initial_prompt: str | None,
    beam_size: int,
) -> dict[str, Any]:
    model = _get_whisper_model(model_size, local_model_dir, device, compute_type)
    lang = None if (not language or str(language).lower() in ("auto", "none")) else str(language)
    base_kwargs: dict[str, Any] = {
        "language": lang,
        "beam_size": max(1, int(beam_size)),
        "condition_on_previous_text": False,
    }
    warnings: list[str] = []
    seg_iter = info = None
    with _WHISPER_INFER_LOCK:
        attempts: list[dict[str, Any]] = []
        first: dict[str, Any] = dict(base_kwargs, vad_filter=True)
        if initial_prompt:
            first["initial_prompt"] = initial_prompt
        attempts.append(first)
        # VAD / initial_prompt 在个别环境可能不可用：去掉后重试一次
        second = dict(base_kwargs, vad_filter=False)
        attempts.append(second)
        last_exc: Exception | None = None
        for i, kwargs in enumerate(attempts):
            try:
                seg_iter, info = model.transcribe(str(audio_path), **kwargs)
                segments_raw = list(seg_iter)
                break
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                if i == 0:
                    warnings.append("Whisper VAD/提示词调用失败，已回退为普通解码。")
                    continue
                raise TranscriptionError(
                    f"本地 Whisper 转写失败：{type(exc).__name__}: {str(exc)[:260]}"
                ) from exc
        else:  # pragma: no cover
            raise TranscriptionError(f"本地 Whisper 转写失败：{last_exc}")

    segments: list[dict[str, Any]] = []
    for s in segments_raw:
        txt = str(getattr(s, "text", "") or "").strip()
        if not txt:
            continue
        segments.append(
            {
                "start": round(float(getattr(s, "start", 0.0) or 0.0), 2),
                "end": round(float(getattr(s, "end", 0.0) or 0.0), 2),
                "text": txt,
            }
        )
    text = _smart_join([s["text"] for s in segments])
    duration = round(float(getattr(info, "duration", 0.0) or 0.0), 2)
    if duration <= 0:
        duration = _wav_duration(audio_path)
    lang_out = str(getattr(info, "language", "") or lang or "")
    return {
        "text": text,
        "segments": segments,
        "language": lang_out,
        "language_probability": round(float(getattr(info, "language_probability", 0.0) or 0.0), 3),
        "duration": duration,
        "backend": "local",
        "engine": "faster-whisper",
        "model": str(model_size),
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# 转写 · OpenAI 兼容 /audio/transcriptions（硅基流动 SenseVoice / OpenAI whisper-1 等）
# ---------------------------------------------------------------------------

def _api_error_message(j: Any, text: str) -> str:
    if isinstance(j, dict):
        err = j.get("error")
        if isinstance(err, dict):
            return str(err.get("message") or err.get("code") or err.get("type") or "")
        if err:
            return str(err)
        for key in ("message", "msg", "detail", "error_msg", "error_description"):
            if j.get(key):
                return str(j[key])
    return (text or "").strip()[:300]


async def _transcribe_http(
    audio_path: Path,
    *,
    language: str | None,
    http_config: dict[str, Any] | None,
    timeout: float,
) -> dict[str, Any]:
    cfg = load_asr_config(http_config)
    base = str(cfg.get("baseUrl") or "").strip().rstrip("/")
    model = str(cfg.get("model") or "").strip()
    key = str(cfg.get("apiKey") or "").strip()
    if not base or not model:
        raise TranscriptionError(
            "HTTP ASR 未配置：需要 baseUrl + model（+ apiKey）。可传 http_config，"
            "或设置环境变量 NOTES_ASR_BASE_URL / NOTES_ASR_API_KEY / NOTES_ASR_MODEL，"
            "或写入 data/asr_config.json。示例（硅基流动）："
            '{"baseUrl":"https://api.siliconflow.cn/v1","apiKey":"sk-...","model":"FunAudioLLM/SenseVoiceSmall"}'
        )
    if not base.startswith(("http://", "https://")):
        raise TranscriptionError("HTTP ASR 的 baseUrl 需要以 http:// 或 https:// 开头")
    url = base if base.endswith("/audio/transcriptions") else base + "/audio/transcriptions"
    try:
        file_bytes = audio_path.read_bytes()
    except Exception as exc:  # noqa: BLE001
        raise TranscriptionError(f"读取音频失败：{type(exc).__name__}: {str(exc)[:160]}") from exc
    if not file_bytes:
        raise TranscriptionError("音频文件为空")

    lang = language if language is not None else cfg.get("language")
    if str(lang).strip().lower() in ("", "auto", "none"):
        lang = None
    prompt = str(cfg.get("prompt") or "").strip()
    response_format = str(cfg.get("response_format") or "json").strip() or "json"
    try:
        req_timeout = float(cfg.get("timeout") or timeout or DEFAULT_ASR_TIMEOUT)
    except (TypeError, ValueError):
        req_timeout = float(timeout or DEFAULT_ASR_TIMEOUT)
    req_timeout = max(10.0, req_timeout)

    headers = {"Accept": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key

    def build_data(minimal: bool = False) -> dict[str, Any]:
        d: dict[str, Any] = {"model": model}
        if minimal:
            return d
        if lang:
            d["language"] = str(lang)
        if prompt:
            d["prompt"] = prompt[:1000]
        if response_format:
            d["response_format"] = response_format
        return d

    def files() -> dict[str, tuple[str, bytes, str]]:
        return {"file": (audio_path.name, file_bytes, _audio_mime(audio_path))}

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(req_timeout, connect=15.0)) as cli:
            r = await cli.post(url, headers=headers, files=files(), data=build_data())
            # 一些兼容服务不接受 response_format/language/prompt：降级为最小表单再试一次
            if r.status_code in (400, 415, 422) and (lang or prompt or response_format != "json"):
                r = await cli.post(url, headers=headers, files=files(), data=build_data(minimal=True))
    except httpx.TimeoutException as exc:
        raise TranscriptionError(f"HTTP ASR 请求超时（{req_timeout:.0f}s）") from exc
    except httpx.HTTPError as exc:
        raise TranscriptionError(f"HTTP ASR 请求失败：{type(exc).__name__}: {str(exc)[:180]}") from exc

    raw_text = r.text or ""
    try:
        j: Any = r.json()
    except Exception:
        j = None
    if r.status_code >= 400:
        msg = _api_error_message(j, raw_text)
        hint = ""
        if r.status_code in (401, 403):
            hint = "（请检查 HTTP ASR 的 apiKey / baseUrl 是否匹配）"
        elif r.status_code == 404:
            hint = "（请检查 baseUrl 是否包含 /v1，以及服务是否支持 /audio/transcriptions）"
        raise TranscriptionError(f"HTTP ASR 返回 HTTP {r.status_code}：{(msg or raw_text[:220])[:240]}{hint}")

    text = ""
    segs_in: Any = None
    duration: Any = None
    lang_out: Any = None
    if isinstance(j, dict):
        text = j.get("text") or j.get("result") or j.get("transcript") or ""
        if not text and isinstance(j.get("data"), dict):
            text = j["data"].get("text") or j["data"].get("result") or ""
        segs_in = j.get("segments")
        if segs_in is None and isinstance(j.get("data"), dict):
            segs_in = j["data"].get("segments")
        duration = j.get("duration")
        lang_out = j.get("language")
    elif j is None:
        # 某些服务在 response_format=text 时直接返回纯文本
        if raw_text.strip() and "text/html" not in (r.headers.get("content-type") or "").lower():
            text = raw_text.strip()
    if not str(text or "").strip():
        raise TranscriptionError(f"HTTP ASR 返回中未找到 text 字段：{raw_text[:200]}")
    text = str(text).strip()

    segments: list[dict[str, Any]] = []
    if isinstance(segs_in, list):
        for s in segs_in:
            if not isinstance(s, dict):
                continue
            st = str(s.get("text") or "").strip()
            if not st:
                continue
            try:
                start = round(float(s.get("start", 0.0) or 0.0), 2)
                end = round(float(s.get("end", 0.0) or 0.0), 2)
            except (TypeError, ValueError):
                start, end = 0.0, 0.0
            segments.append({"start": start, "end": end, "text": st})

    try:
        dur = round(float(duration), 2) if duration is not None else 0.0
    except (TypeError, ValueError):
        dur = 0.0
    if dur <= 0:
        dur = _wav_duration(audio_path)
    return {
        "text": text,
        "segments": segments,
        "language": str(lang_out or lang or ""),
        "language_probability": None,
        "duration": dur,
        "backend": "http",
        "engine": "openai-compatible-audio-transcriptions",
        "model": model,
        "provider": str(cfg.get("provider") or ""),
        "warnings": [],
    }


# ---------------------------------------------------------------------------
# 转写 · 统一入口
# ---------------------------------------------------------------------------

async def transcribe(
    audio_path: str | Path,
    *,
    backend: str = "auto",
    model_size: str = DEFAULT_LOCAL_MODEL,
    local_model_dir: str | Path | None = None,
    device: str = "cpu",
    compute_type: str = "int8",
    language: str | None = DEFAULT_ASR_LANGUAGE,
    initial_prompt: str | None = DEFAULT_ZH_PROMPT,
    http_config: dict[str, Any] | None = None,
    timeout: float = DEFAULT_ASR_TIMEOUT,
    beam_size: int = 5,
    simplify: bool = True,
) -> dict[str, Any]:
    """把音频转成文字。

    参数
    ----
    audio_path : 音频文件路径（wav/mp3/m4a/webm/ogg/flac 等，faster-whisper 用 PyAV 解码，无需 ffmpeg）
    backend : "auto"（默认，本地优先，失败且有 HTTP 配置则回退）| "local" | "http"
    model_size : 本地 faster-whisper 模型（base/small/... 或本地模型目录路径），默认 "base"
    local_model_dir : 模型下载/缓存目录；默认 NOTES_WHISPER_DIR 或 ~/.cache/hnust-study-hub/whisper
    device / compute_type : 默认 cpu / int8（低内存环境稳妥）
    language : 默认 "zh"；传 None 或 "auto" 让模型自动检测
    initial_prompt : 本地 Whisper 的提示词（默认中文课程提示），传 "" 可关闭
    http_config : {baseUrl, apiKey, model, language?, prompt?, response_format?, timeout?}
    timeout : HTTP ASR 超时（本地模式不生效，本地加载/推理耗时由调用方自行控制）
    simplify : 默认 True；若装有 zhconv，则把结果中的繁体字转成简体（未安装则跳过）

    返回 dict：{ok, text, segments, language, duration, backend, engine, model, elapsed_ms, warnings, ...}
    """
    t0 = time.perf_counter()
    path = Path(audio_path).expanduser()
    if not path.is_file():
        raise TranscriptionError(f"找不到音频文件：{path}")
    try:
        if path.stat().st_size <= 0:
            raise TranscriptionError(f"音频文件为空：{path}")
    except OSError as exc:
        raise TranscriptionError(f"无法读取音频文件：{path}（{type(exc).__name__}）") from exc

    mode = str(backend or "auto").strip().lower()
    if mode not in ("auto", "local", "http"):
        raise TranscriptionError('backend 只能是 "auto" / "local" / "http"')
    warnings: list[str] = []
    hcfg = load_asr_config(http_config)

    async def run_local() -> dict[str, Any]:
        try:
            res = await asyncio.to_thread(
                _transcribe_local_sync,
                path,
                model_size=model_size,
                local_model_dir=local_model_dir,
                device=device,
                compute_type=compute_type,
                language=language,
                initial_prompt=initial_prompt or None,
                beam_size=beam_size,
            )
        except TranscriptionError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise TranscriptionError(
                f"本地 Whisper 转写失败：{type(exc).__name__}: {str(exc)[:260]}"
            ) from exc
        _simplify_result(res, simplify)
        res["elapsed_ms"] = int((time.perf_counter() - t0) * 1000)
        res["ok"] = True
        return res

    async def run_http() -> dict[str, Any]:
        res = await _transcribe_http(path, language=language, http_config=http_config, timeout=timeout)
        _simplify_result(res, simplify)
        res["elapsed_ms"] = int((time.perf_counter() - t0) * 1000)
        res["ok"] = True
        return res

    if mode == "local":
        res = await run_local()
        res["warnings"] = warnings + list(res.get("warnings") or [])
        return res

    if mode == "http":
        res = await run_http()
        res["warnings"] = warnings + list(res.get("warnings") or [])
        return res

    # auto：本地优先；失败且 HTTP 可用 → 回退
    if _faster_whisper_installed():
        try:
            res = await run_local()
            res["warnings"] = warnings + list(res.get("warnings") or [])
            return res
        except TranscriptionError as exc:
            if not _http_asr_ready(hcfg):
                raise
            warnings.append(f"本地 ASR 失败，已回退 HTTP ASR：{str(exc)[:180]}")
    elif not _http_asr_ready(hcfg):
        raise TranscriptionError(
            "没有可用的 ASR：本地 faster-whisper 未安装，且未配置 HTTP ASR。"
            "请任选其一：1) 在项目 venv 执行 `pip install faster-whisper`（可设 NOTES_WHISPER_DIR）；"
            "2) 传 http_config（baseUrl/apiKey/model）或配置 NOTES_ASR_BASE_URL/KEY/MODEL。"
        )
    res = await run_http()
    res["warnings"] = warnings + list(res.get("warnings") or [])
    return res


def transcribe_sync(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """同步环境调用 transcribe 的包装（不要在已运行的事件循环里调用）。"""
    return asyncio.run(transcribe(*args, **kwargs))


# ---------------------------------------------------------------------------
# 长文本策略
# ---------------------------------------------------------------------------

_SENT_ENDS = "。！？!?；;\n"
_MID_MARKER_RESERVE = 24


def _snap_back_end(text: str, pos: int, window: int = 260) -> int:
    """从 pos 往前找句末/换行，返回其后一个位置；找不到则原样返回。"""
    lo = max(1, pos - window)
    for j in range(pos - 1, lo - 1, -1):
        if text[j] in _SENT_ENDS:
            return j + 1
    return pos


def _snap_forward_start(text: str, pos: int, window: int = 260) -> int:
    """从 pos 往后找句末/换行，返回其后一个位置；找不到则原样返回 pos。"""
    hi = min(len(text) - 1, pos + window)
    for j in range(pos, hi + 1):
        if text[j] in _SENT_ENDS:
            return min(len(text), j + 1)
    return pos


def _trim_middle(text: str, limit: int) -> tuple[str, int]:
    """超长文本保留前约 66% + 后约 34%，中间用省略标记代替。返回 (文本, 省略字数)。"""
    if len(text) <= limit:
        return text, 0
    limit = max(200, int(limit))
    head = min(len(text), int(limit * 0.66))
    cut = _snap_back_end(text, head)
    if cut >= int(head * 0.55):
        head = cut
    tail_budget = max(0, limit - head - _MID_MARKER_RESERVE)
    tail_start = max(head, len(text) - tail_budget)
    snapped = _snap_forward_start(text, tail_start)
    if snapped < len(text) - max(20, tail_budget // 3):
        tail_start = snapped
    tail = text[tail_start:]
    if not tail:
        tail_start = len(text)
    omitted = max(0, tail_start - head)
    marker = f"\n……（中段约 {omitted} 字省略）……\n"
    out = text[:head].rstrip() + marker + tail.lstrip()
    if len(out) > limit:
        # 极端情况下截掉多余尾字（保证不超过预算）
        out = out[:limit]
    return out, omitted


def _sentence_spans(text: str, n: int) -> list[tuple[int, int]]:
    """按句子边界把 text 尽量均匀地分成 n 段。"""
    length = len(text)
    n = max(1, min(n, max(1, length)))
    cuts = [0]
    for k in range(1, n):
        target = int(round(k * length / n))
        low = max(cuts[-1] + 1, target - 300)
        high = min(length - 1, target + 300)
        pos: int | None = None
        for j in range(target, high + 1):
            if text[j] in _SENT_ENDS:
                pos = j + 1
                break
        if pos is None:
            for j in range(target, low - 1, -1):
                if text[j] in _SENT_ENDS:
                    pos = j + 1
                    break
        if pos is None or pos <= cuts[-1] or pos >= length:
            pos = max(cuts[-1] + 1, min(length - 1, target)) if length > 1 else 1
        cuts.append(pos)
    cuts.append(length)
    return [(cuts[i], cuts[i + 1]) for i in range(n) if cuts[i] < cuts[i + 1]]


def chunk_transcript(
    transcript: Any,
    *,
    max_chars: int = DEFAULT_MAX_CHARS,
    max_chunks: int = DEFAULT_MAX_CHUNKS,
) -> dict[str, Any]:
    """把转写切成长文本策略所需的若干块（确定性、按句子边界）。

    - 长度 ≤ max_chars：单块，mode="single"；
    - 超过：均匀切成至多 max_chunks 块（mode="map_reduce"）；单块仍超 max_chars 时，
      保留前约 66% + 后约 34%，中间标注省略；max_chunks=1 时整体做同样截取。
    返回 {mode, chunks:[{index,text,source_chars,trimmed}], source_chars, used_chars,
          truncated, max_chars, max_chunks}；used_chars 为实际送入 LLM 的字符数。
    """
    text = clean_transcript(transcript)
    max_chars = max(500, int(max_chars or DEFAULT_MAX_CHARS))
    max_chunks = max(1, int(max_chunks or DEFAULT_MAX_CHUNKS))
    length = len(text)
    meta = {
        "source_chars": length,
        "max_chars": max_chars,
        "max_chunks": max_chunks,
    }
    if length <= max_chars:
        chunks = [{"index": 1, "text": text, "source_chars": length, "trimmed": False}] if text else []
        return {
            **meta,
            "mode": "single",
            "chunks": chunks,
            "used_chars": length,
            "truncated": False,
        }

    if max_chunks == 1:
        part, omitted = _trim_middle(text, max_chars)
        return {
            **meta,
            "mode": "single",
            "chunks": [{"index": 1, "text": part, "source_chars": length, "trimmed": True}],
            "used_chars": len(part),
            "truncated": omitted > 0 or len(part) < length,
        }

    n = min(max_chunks, max(2, math.ceil(length / max_chars)))
    spans = _sentence_spans(text, n)
    chunks: list[dict[str, Any]] = []
    for idx, (a, b) in enumerate(spans, 1):
        part = text[a:b].strip()
        if not part:
            continue
        orig_len = len(part)
        trimmed = False
        if len(part) > max_chars:
            part, _ = _trim_middle(part, max_chars)
            trimmed = True
        chunks.append(
            {"index": len(chunks) + 1, "text": part, "source_chars": orig_len, "trimmed": trimmed}
        )
    used = sum(len(c["text"]) for c in chunks)
    trimmed_any = any(bool(c.get("trimmed")) for c in chunks)
    return {
        **meta,
        "mode": "map_reduce" if len(chunks) > 1 else "single",
        "chunks": chunks,
        "used_chars": used,
        # 块边界 strip 掉的少量空白不算截断；只有真正做过“前 66% + 后 34%”裁剪才算
        "truncated": trimmed_any,
    }


# ---------------------------------------------------------------------------
# 思维导图：清洗 / 校验 / Markdown 兜底重构
# ---------------------------------------------------------------------------

_MERMAID_TRANSLATE = str.maketrans(
    {
        "(": "（",
        ")": "）",
        "[": "【",
        "]": "】",
        "{": "｛",
        "}": "｝",
        '"': "",
        "'": "",
        "`": "",
        ":": "：",
        "#": "",
        ";": "；",
        "\\": "／",
        "<": "＜",
        ">": "＞",
        "|": "｜",
    }
)


def _plain_inline(text: str) -> str:
    """去掉常见 Markdown 行内标记，保留可读文字。"""
    s = str(text or "")
    s = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"__(.+?)__", r"\1", s)
    s = re.sub(r"`(.+?)`", r"\1", s)
    s = s.replace("**", "").replace("__", "").replace("`", "")
    return s.strip()


def _clean_root_label(text: Any) -> str:
    """根节点标签：去掉会破坏 Mermaid root((...)) 的 ASCII 结构字符。"""
    s = _plain_inline(str(text or ""))
    s = re.sub(r"\s+", " ", s).strip()
    s = s.translate(
        str.maketrans(
            {
                "(": "（",
                ")": "）",
                "[": "【",
                "]": "】",
                "{": "｛",
                "}": "｝",
                '"': "",
                "'": "",
                "`": "",
                ":": "：",
                "#": "",
                "\\": "／",
                "<": "＜",
                ">": "＞",
            }
        )
    )
    s = s.strip(" -_·—")
    if len(s) > 24:
        s = s[:24].rstrip()
    return s or "课程笔记"


def _clean_node_label(text: Any) -> str:
    """非根节点标签：纯文本、无 ASCII 结构字符，避免破坏 mindmap 语法。"""
    s = str(text or "").strip()
    s = re.sub(r"::icon\([^)]*\)", " ", s)
    s = re.sub(r"^[-*+]\s+", "", s)
    s = re.sub(r"^\d+[.)、]\s*", "", s)
    s = _plain_inline(s)
    s = s.strip().strip('"\'` ')
    # 仅对最安全的 id[文字] / id((文字)) / id{{文字}} 形式取内部文字
    m = re.match(r"^[A-Za-z0-9_\-]+\s*(?:\[\[(.+?)\]\]|\[(.+?)\]|\(\((.+?)\)\)|\{\{(.+?)\}\})\s*$", s)
    if m:
        s = next((g for g in m.groups() if g is not None), s)
    s = re.sub(r"^(?:root)\s*", "", s)
    s = s.translate(_MERMAID_TRANSLATE)
    s = re.sub(r"\s+", " ", s).strip()
    s = s.strip(" -_·—")
    if len(s) > 30:
        s = s[:30].rstrip()
    return s


def _is_root_line(content: str) -> bool:
    c = content.strip()
    return bool(
        re.match(r"^root\b", c)
        or re.match(r"^\(\(.+\)\)\s*$", c)
        or re.match(r"^\(.+\)\s*$", c)
        or re.match(r"^\{.+?\}\s*$", c)
    )


def normalize_mindmap(raw: Any, root_label: str = "课程笔记") -> str:
    """把 LLM 返回/手写的 mindmap 规范成 2 空格缩进、root((...)) 开头的合法形式。

    - 去掉 ```mermaid 围栏、::icon、Markdown 列表符号与 ASCII 结构字符；
    - 按缩进层级重排为 root→一级(4 空格)→二级(6 空格)→三级(8 空格)，更深层压到第三级；
    - 一级分支最多保留 10 个；无法识别出分支时返回 ""（调用方可用 Markdown 兜底重构）。
    """
    root = _clean_root_label(root_label)
    s = str(raw or "").strip()
    if not s:
        return ""
    fence = re.search(r"```(?:mermaid)?\s*\n(.*?)```", s, re.S | re.I)
    if fence:
        s = fence.group(1).strip()
    lines = s.splitlines()
    start = None
    for i, line in enumerate(lines):
        if re.match(r"^\s*mindmap\b", line, re.I):
            start = i + 1
            break
    if start is None:
        start = 0

    entries: list[tuple[int, str]] = []
    for raw_line in lines[start:]:
        if not raw_line.strip():
            continue
        line = raw_line.expandtabs(4).rstrip()
        st = line.strip()
        if st.startswith("```") or st.startswith("%%"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        content = st
        # 行内可能带有 ::icon(...)，先删除
        content = re.sub(r"\s*::icon\([^)]*\)\s*", " ", content).strip()
        if not content:
            continue
        entries.append((indent, content))

    if not entries:
        return ""

    first_indent, first_content = entries[0]
    if _is_root_line(first_content) or re.match(r"^mindmap\b", first_content, re.I):
        entries = entries[1:]
    elif len(entries) >= 2 and entries[0][0] < entries[1][0] and not _is_root_line(first_content):
        # 首行是没写 root((...)) 的根标签（缩进最小），跳过它，用调用方的 root_label
        entries = entries[1:]
    if not entries:
        return ""

    # 依据出现过的缩进值映射为相对层级（最小缩进 = 第 1 层）
    indents = sorted({ind for ind, _ in entries})
    level_map = {ind: idx + 1 for idx, ind in enumerate(indents)}
    tree: list[dict[str, Any]] = []
    branch: dict[str, Any] | None = None
    child: dict[str, Any] | None = None
    for ind, content in entries:
        label = _clean_node_label(content)
        if not label:
            continue
        lvl = min(level_map[ind], 3)  # 只保留 root + 3 层
        if lvl == 1:
            if len(tree) >= 10:
                continue
            branch = {"label": label, "children": []}
            tree.append(branch)
            child = None
        elif lvl == 2:
            if branch is None:
                branch = {"label": "要点", "children": []}
                tree.append(branch)
            if len(branch["children"]) >= 6:
                continue
            child = {"label": label, "leaves": []}
            branch["children"].append(child)
        else:
            if child is None:
                if branch is None:
                    branch = {"label": "要点", "children": []}
                    tree.append(branch)
                child = {"label": "要点", "leaves": []}
                branch["children"].append(child)
            if len(child["leaves"]) >= 4:
                continue
            child["leaves"].append(label)

    if not tree:
        return ""
    lines_out = ["mindmap", f"  root(({root}))"]
    for br in tree:
        lines_out.append(f"    {br['label']}")
        for ch in br["children"]:
            lines_out.append(f"      {ch['label']}")
            for leaf in ch["leaves"]:
                lines_out.append(f"        {leaf}")
    return "\n".join(lines_out)


def validate_mindmap(mindmap: str) -> dict[str, Any]:
    """对 normalise 后的 Mermaid mindmap 做结构校验（不依赖 mermaid-cli）。

    返回 {ok, spec_ok, branches, nodes, depth, root, errors}：
    ok = 结构可用（有 mindmap 头、root((...))、至少 1 个分支）；
    spec_ok = 同时满足 6-10 个一级分支、深度 2-3。
    """
    text = str(mindmap or "").strip()
    errors: list[str] = []
    lines = text.splitlines()
    if not lines or lines[0].strip().lower() != "mindmap":
        errors.append("首行必须为 mindmap")
    root = ""
    branches = nodes = depth = 0
    for i, line in enumerate(lines[1:], 2):
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        content = line.strip()
        if indent == 0:
            errors.append(f"第 {i} 行缩进为 0")
            continue
        if indent % 2 != 0:
            errors.append(f"第 {i} 行缩进不是 2 的倍数")
        if content.startswith("root"):
            m = re.match(r"^root\(\((.+)\)\)$", content)
            if not m or not m.group(1).strip():
                errors.append("根节点须为 root((名称))")
            else:
                root = m.group(1).strip()
                depth = 0
            continue
        if not indent >= 4:
            errors.append(f"第 {i} 行不是根节点却缩进不足 4")
            continue
        nodes += 1
        depth = max(depth, (indent - 2) // 2)
        if indent == 4:
            branches += 1
        if any(ch in content for ch in '()[]{}"`'):
            errors.append(f"第 {i} 行节点含 ASCII 结构字符：{content[:24]}")
        if not content:
            errors.append(f"第 {i} 行节点为空")
    if not root:
        errors.append("缺少 root((名称)) 根节点")
    if branches < 1:
        errors.append("没有一级分支")
    ok = not errors
    spec_ok = ok and 6 <= branches <= 10 and 2 <= depth <= 3
    return {
        "ok": ok,
        "spec_ok": spec_ok,
        "branches": branches,
        "nodes": nodes,
        "depth": depth,
        "root": root,
        "errors": errors,
    }


def _plain_heading(text: str) -> str:
    s = _plain_inline(text)
    s = re.sub(r"^\d+[.)、]\s*", "", s)
    s = re.sub(r"^[一二三四五六七八九十]+[、.)]\s*", "", s)
    return s.strip()


def _short_label(text: str, limit: int = 22) -> str:
    s = _plain_inline(text)
    s = re.sub(r"^[（(]?[一二三四五六七八九十\d]+[）)、.)]\s*", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"[：:]\s*", "：", s)
    if len(s) > limit:
        s = s[:limit].rstrip() + "…"
    return s


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[。！？!?；;])\s*|\n+", str(text or ""))
    return [p.strip() for p in parts if p and p.strip()]


def _extract_markdown_sections(markdown: str) -> list[dict[str, Any]]:
    """简易 Markdown 结构解析：H2→分支，H3/顶层列表→子节点，缩进列表/子列表→叶节点。"""
    sections: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    last_kind: str | None = None
    in_code = False
    for raw in str(markdown or "").splitlines():
        line = raw.rstrip()
        st = line.strip()
        if st.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not st:
            continue
        m2 = re.match(r"^##\s+(.+?)\s*$", st)
        if m2:
            cur = {"title": _plain_heading(m2.group(1)), "children": [], "paragraphs": []}
            sections.append(cur)
            last_kind = None
            continue
        if cur is None:
            continue
        if st.startswith("# "):
            continue
        m3 = re.match(r"^###\s+(.+?)\s*$", st)
        if m3:
            cur["children"].append({"text": _plain_heading(m3.group(1)), "leaves": []})
            last_kind = "h3"
            continue
        bm = re.match(r"^([ \t]*)(?:[-*+]|\d+[.)、])\s+(.*)$", line)
        if bm:
            indent = len(bm.group(1).expandtabs(4))
            txt = _short_label(bm.group(2))
            if not txt:
                continue
            if cur["children"] and (indent >= 2 or last_kind == "h3") and len(cur["children"][-1]["leaves"]) < 3:
                cur["children"][-1]["leaves"].append(txt)
            else:
                cur["children"].append({"text": txt, "leaves": []})
                last_kind = "bullet"
            continue
        # 表格行（如“关键概念”表）：用首列（+ 次列）生成子节点，跳过表头与分隔行
        if st.startswith("|") and st.endswith("|"):
            cells = [c.strip() for c in st.strip("|").split("|")]
            is_sep = bool(cells) and all(re.fullmatch(r":?-{2,}:?", c or "") for c in cells)
            is_header = bool(cells) and (
                cells[0] in ("概念", "名称", "知识点", "要点", "项目", "术语")
                or (len(cells) > 1 and any(k in cells[1] for k in ("解释", "说明", "含义", "定义")))
            )
            if not is_sep and not is_header and cells and cells[0]:
                txt = _short_label("：".join(x for x in cells[:2] if x), 24)
                if txt:
                    cur["children"].append({"text": txt, "leaves": []})
                    last_kind = "bullet"
            continue
        # 普通段落：课程概要等没有列表的分节，用句子做子节点
        if st and not st.startswith(">"):
            cur["paragraphs"].append(_plain_inline(st))
    return sections


def build_mindmap_from_markdown(markdown: str, root_label: str = "课程笔记") -> str:
    """当 LLM 的 mindmap 缺失/损坏时，从笔记 Markdown 的 H2/H3/列表确定性重构。"""
    root = _clean_root_label(root_label)
    sections = _extract_markdown_sections(markdown)
    branches: list[dict[str, Any]] = []
    used_branch_labels: set[str] = set()

    def add_branch(title: str, children: list[dict[str, Any]]) -> None:
        t = _short_label(title, 22)
        if not t or t in used_branch_labels:
            return
        used_branch_labels.add(t)
        branches.append({"title": t, "children": children[:5]})

    for sec in sections:
        children: list[dict[str, Any]] = []
        for ch in sec["children"][:5]:
            leaves = [_short_label(x, 20) for x in ch.get("leaves", []) if str(x).strip()][:2]
            children.append({"text": _short_label(ch["text"], 22), "leaves": leaves})
        if not children and sec.get("paragraphs"):
            for para in sec["paragraphs"]:
                for sent in _split_sentences(para):
                    lab = _short_label(sent, 24)
                    if lab:
                        children.append({"text": lab, "leaves": []})
                    if len(children) >= 3:
                        break
                if len(children) >= 3:
                    break
        if sec["title"]:
            add_branch(sec["title"], children)

    # H2 不足 6 个时，用其它分节里的 H3/要点补充分支
    if len(branches) < 6:
        for sec in sections:
            for ch in sec["children"]:
                if len(branches) >= 10:
                    break
                add_branch(ch["text"], [{"text": x, "leaves": []} for x in ch.get("leaves", [])[:3]])
            if len(branches) >= 10:
                break

    if not branches:
        for para in str(markdown or "").splitlines():
            lab = _short_label(para.strip("#-* >"), 22)
            if lab:
                add_branch(lab, [])
            if len(branches) >= 6:
                break

    if not branches:
        return ""
    lines_out = ["mindmap", f"  root(({root}))"]
    for br in branches[:10]:
        lines_out.append(f"    {_clean_node_label(br['title'])}")
        for ch in br["children"][:5]:
            ch_label = _clean_node_label(ch["text"])
            if not ch_label:
                continue
            lines_out.append(f"      {ch_label}")
            for leaf in ch.get("leaves", [])[:2]:
                leaf_label = _clean_node_label(leaf)
                if leaf_label:
                    lines_out.append(f"        {leaf_label}")
    return "\n".join(lines_out)


# ---------------------------------------------------------------------------
# AI 笔记：提示词
# ---------------------------------------------------------------------------

_NOTES_SYSTEM_PROMPT = """你是一位严谨的大学课程助教，擅长把课堂录音转写整理成便于复习的课程笔记和 Mermaid 思维导图。

【内容要求】
1. 只依据提供的转写内容整理，不编造未出现的事实、数据、人物或例子。转写可能有同音错别字、口语重复，请结合课程语境谨慎校正；无法确定处可写“（转写不清）”。
2. 必须只输出一个合法 json 对象，不要 Markdown 代码围栏，不要任何解释文字。结构：
   {"title":"课程标题","markdown":"完整笔记 Markdown","mindmap":"Mermaid mindmap 源码"}
   markdown 与 mindmap 都作为 JSON 字符串，内部换行写 \\n，引号要转义。

【markdown 要求】必须是完整、可直接阅读的课程笔记，按以下结构：
# 标题
## 课程概要
（3-5 句话概括本讲主题、核心结论与用途）
## 分节要点
### 1. 第一个知识点
- 定义 / 条件 / 推导 / 例子，分点写清楚，保留公式与数字
### 2. 第二个知识点
...
## 关键概念
（用表格或列表：概念 | 简明解释）
## 时间线 / 逻辑脉络
（按讲课先后或逻辑顺序梳理，例如“先…再…最后…”；有明确时间信息才写时间）
## 高频考点与易错点
- 老师强调的考点、常见错误、易混概念
## 复习题
1. 题目……
2. ……
### 参考答案
1. ……
（3-5 道题，答案简洁）
公式用纯文本 / Unicode 表示（如 lim(x→x₀) f(x) = A），不要依赖 LaTeX 渲染。

【mindmap 要求】必须是合法的 Mermaid mindmap 源码，字符串形如：
mindmap\\n  root((课程名))\\n    ...\\n
- 第一行必须是 mindmap；第二行必须是 root((课程名))，根名称不超过 16 字；
- 一级分支 6-10 个（缩进 4 个空格），每个一级分支 2-4 个二级子节点（缩进 6 个空格），可视需要加少量三级叶节点（缩进 8 个空格），总深度约 3 层；
- 除根节点 root((...)) 外，节点直接写纯文本，不要用 ASCII 括号 方括号 花括号 引号 冒号 反引号 #，不要写节点 id、不要 ::icon、不要 Markdown 列表符号；每个节点尽量不超过 18 字，不要换行；
- 输出前自检：一级分支必须为 6-10 个；内容较少只有 5 个时，请再增加一个概括性分支（如“复习与自测”），不得少于 6 个；
- 不能有空节点；不要用 ``` 围栏包裹；mindmap 字符串内部换行在 JSON 中写 \\n。"""


def _build_notes_messages(
    source_text: str,
    *,
    title: str,
    course: str,
    kind: str,
    chunk_count: int,
    source_chars: int,
    used_chars: int,
    root_label: str,
    truncated: bool = False,
) -> list[dict[str, str]]:
    course_label = (course or "").strip() or "未填写"
    title_label = (title or "").strip() or "未填写（请根据内容拟定一个准确标题）"
    if kind == "map_reduce":
        header = (
            f"以下是把一段较长的课堂录音转写（原始约 {source_chars} 字）按时间顺序分成 {chunk_count} 段后，"
            "逐段提炼的要点摘要。请把它们整合成一份完整笔记，不要重复，也不要补充摘要中没有的细节。"
        )
    elif truncated:
        header = (
            f"以下是课堂录音转写的节选（原始约 {source_chars} 字，受长度限制保留约 {used_chars} 字；"
            "中间省略部分未提供）。请只依据所给内容整理。"
        )
    else:
        header = f"以下是课堂录音转写全文（共 {used_chars} 字；转写可能含同音错别字与口语重复）。"
    user = (
        f"课程：{course_label}\n"
        f"标题：{title_label}\n"
        f"思维导图根节点名称（请用于 root）：{root_label}\n\n"
        f"{header}\n"
        "--- 转写内容开始 ---\n"
        f"{source_text}\n"
        "--- 转写内容结束 ---\n\n"
        "请严格只输出一个合法 json 对象，格式："
        '{"title":"...","markdown":"...","mindmap":"..."}。'
        "markdown 与 mindmap 内换行用 \\n 转义；不要输出 ``` 代码围栏，不要输出 json 以外的内容。"
    )
    return [
        {"role": "system", "content": _NOTES_SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


def _build_map_messages(
    text: str,
    index: int,
    total: int,
    *,
    title: str,
    course: str,
) -> list[dict[str, str]]:
    system = (
        "你是一位严谨的大学课程助教。下面是一堂课录音转写的第 {i}/{n} 段（为覆盖长录音而按时间顺序分段）。"
        "请只依据该段内容提炼供后续整合的“课堂要点笔记”：\n"
        "- 保留定义、公式、定理/性质、例题步骤、老师强调的考点与易错点、章节/时间顺序；\n"
        "- 术语与数字准确；转写中的同音错别字结合语境谨慎校正，不确定就保留原意；\n"
        "- 不要寒暄、不要编造；该段若只是闲聊或噪声，只输出“（本段无实质课程内容）”；\n"
        "- 输出简洁的 Markdown 要点列表（- 开头），不超过 700 字；不要输出 JSON，不要代码围栏。"
    ).format(i=index, n=total)
    user = (
        f"课程：{(course or '').strip() or '未填写'}；标题：{(title or '').strip() or '未填写'}\n"
        f"--- 第 {index}/{total} 段开始 ---\n{text}\n--- 第 {index}/{total} 段结束 ---"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


# ---------------------------------------------------------------------------
# AI 笔记：调用与解析
# ---------------------------------------------------------------------------

def _resolve_ai_cfg(config: dict[str, Any] | None, config_path: str | Path | None) -> dict[str, str]:
    c = load_ai_config(config=config, config_path=config_path)
    base = str(c.get("baseUrl") or "").strip().rstrip("/")
    model = str(c.get("model") or "").strip()
    key = str(c.get("apiKey") or "").strip()
    if not base or not model:
        raise GenerationError(
            "还没有配置模型 API：请先在站内设置 Base URL 与模型名（data/ai_config.json），"
            "或传 config={baseUrl, model, apiKey}。"
        )
    if not base.startswith(("http://", "https://")):
        raise GenerationError("模型 Base URL 需要以 http:// 或 https:// 开头")
    return {
        "provider": str(c.get("provider") or ""),
        "baseUrl": base,
        "model": model,
        "apiKey": key,
    }


def _is_json_mode_rejection(msg: str) -> bool:
    low = (msg or "").lower()
    return any(k in low for k in ("response_format", "json_object", "json mode", "json_mode", "json format"))


def _looks_context_too_long(msg: str) -> bool:
    low = (msg or "").lower()
    return any(
        k in low
        for k in (
            "context length",
            "context_length",
            "maximum context",
            "context window",
            "too many tokens",
            "token limit",
            "max_tokens",
            "too long",
            "超过最大",
            "上下文",
        )
    )


async def _post_chat(
    cfg: dict[str, str],
    messages: list[dict[str, str]],
    *,
    temperature: float,
    max_tokens: int,
    timeout: float,
    json_mode: bool,
) -> dict[str, Any]:
    """单次 /chat/completions 请求（json_mode 被拒时自动降级重试一次，不重试网络错误）。"""
    url = cfg["baseUrl"].rstrip("/") + "/chat/completions"
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if cfg.get("apiKey"):
        headers["Authorization"] = "Bearer " + cfg["apiKey"]
    payload: dict[str, Any] = {
        "model": cfg["model"],
        "messages": messages,
        "temperature": float(temperature),
        "max_tokens": int(max_tokens),
        "stream": False,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    timeout_obj = httpx.Timeout(float(timeout), connect=15.0)
    async with httpx.AsyncClient(timeout=timeout_obj) as cli:
        r: httpx.Response | None = None
        for attempt in range(2):
            try:
                r = await cli.post(url, headers=headers, json=payload)
            except httpx.TimeoutException as exc:
                raise _ApiError(f"请求模型 API 超时（{timeout:.0f}s）", retryable=True) from exc
            except httpx.HTTPError as exc:
                raise _ApiError(
                    f"请求模型 API 失败：{type(exc).__name__}: {str(exc)[:180]}", retryable=True
                ) from exc
            if attempt == 0 and json_mode and r.status_code in (400, 422):
                try:
                    j0 = r.json()
                except Exception:
                    j0 = None
                msg0 = _api_error_message(j0, r.text)
                if _is_json_mode_rejection(msg0):
                    payload.pop("response_format", None)
                    continue
            break
    assert r is not None
    text = r.text or ""
    try:
        j: Any = r.json()
    except Exception:
        j = None
    if r.status_code >= 400:
        msg = _api_error_message(j, text) or text[:280]
        low = msg.lower()
        raise _ApiError(
            f"模型 API 返回 HTTP {r.status_code}：{msg[:300]}",
            status=r.status_code,
            retryable=r.status_code in (408, 409, 425, 429, 500, 502, 503, 504) or "overload" in low,
            context_too_long=(r.status_code in (400, 413) and _looks_context_too_long(msg)),
        )
    if not isinstance(j, dict):
        raise _ApiError(f"模型 API 返回的不是 JSON：{text[:180]}", retryable=True)
    try:
        choice = j["choices"][0]
        message = choice.get("message") or {}
        content = message.get("content")
        if isinstance(content, list):
            content = "".join(str(x.get("text") or "") for x in content if isinstance(x, dict))
        content = str(content or "").strip()
        finish_reason = str(choice.get("finish_reason") or "")
        model_used = str(j.get("model") or cfg["model"])
    except Exception as exc:  # noqa: BLE001
        raise _ApiError(f"模型 API 返回格式不识别：{text[:200]}", retryable=True) from exc
    if not content:
        raise _ApiError("模型 API 返回了空内容（可能被内容审核拦截或达到 token 上限）", retryable=True)
    return {
        "content": content,
        "model": model_used,
        "usage": j.get("usage") if isinstance(j.get("usage"), dict) else {},
        "finish_reason": finish_reason,
    }


def _format_api_error(err: _ApiError) -> str:
    status = err.status
    if status in (401, 403):
        return f"模型 API 鉴权失败（HTTP {status}）：请检查 data/ai_config.json 中的 apiKey 与 baseUrl 是否匹配。"
    if status == 404:
        return (
            "模型 API 路径不存在（HTTP 404）：请检查 baseUrl 是否应包含 /v1（例如 https://api.deepseek.com/v1），"
            "以及模型名是否正确。"
        )
    if err.context_too_long:
        return (
            f"{err.message}。输入可能超过模型上下文：可减小 max_chars（如 6000）或调小 max_chunks 后重试。"
        )
    if status == 429:
        return f"模型 API 限流（HTTP 429）：请稍后重试。{err.message}"
    return err.message


async def _chat_with_retries(
    cfg: dict[str, str],
    messages: list[dict[str, str]],
    *,
    temperature: float,
    max_tokens: int,
    timeout: float,
    json_mode: bool,
    retries: int = 2,
) -> dict[str, Any]:
    last: _ApiError | None = None
    for attempt in range(1, max(0, int(retries)) + 2):
        try:
            return await _post_chat(
                cfg,
                messages,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout=timeout,
                json_mode=json_mode,
            )
        except _ApiError as exc:
            last = exc
            if not exc.retryable or attempt > retries:
                break
            await asyncio.sleep(min(1.5 * attempt, 6.0))
    raise GenerationError(_format_api_error(last or _ApiError("模型 API 调用失败")))


# ---------- 输出解析 ----------

def _strip_outer_fence(text: str) -> str:
    s = str(text or "").strip()
    # 只有整个回复被一个代码围栏包住时才剥壳；不要误删末尾 mermaid 围栏的收尾 ```
    m = re.match(r"^```[A-Za-z0-9_-]*\s*\n(.*?)\n```\s*$", s, re.S)
    if m:
        return m.group(1).strip()
    # 截断的围栏（开头有 ``` 但没有收尾）
    m = re.match(r"^```[A-Za-z0-9_-]*\s*\n(.*)$", s, re.S)
    if m:
        return m.group(1).strip()
    return s.strip()


def _remove_trailing_commas(text: str) -> str:
    return re.sub(r",\s*([}\]])", r"\1", text)


def _find_balanced_json(text: str) -> str | None:
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return text[start : i + 1]
    return None


def _extract_json_dict(text: str) -> dict[str, Any] | None:
    s = text.strip()
    candidates: list[str] = [s]
    first = s.find("{")
    if first > 0:
        candidates.append(s[first:])
    balanced = _find_balanced_json(s)
    if balanced:
        candidates.append(balanced)
    for cand in candidates:
        for attempt in (cand, _remove_trailing_commas(cand)):
            try:
                obj = json.loads(attempt)
                if isinstance(obj, dict):
                    return obj
            except Exception:
                continue
    return None


def _unescape_json_fragment(frag: str) -> str:
    """截断 JSON 字符串片段的手工反转义（比 json.loads 宽容）。"""
    if frag.endswith("\\") and not frag.endswith("\\\\"):
        frag = frag[:-1]
    out: list[str] = []
    i = 0
    mapping = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f"}
    while i < len(frag):
        ch = frag[i]
        if ch != "\\":
            out.append(ch)
            i += 1
            continue
        if i + 1 >= len(frag):
            break
        nxt = frag[i + 1]
        if nxt in mapping:
            out.append(mapping[nxt])
            i += 2
        elif nxt == "u" and i + 6 <= len(frag):
            try:
                out.append(chr(int(frag[i + 2 : i + 6], 16)))
                i += 6
            except ValueError:
                out.append(nxt)
                i += 2
        else:
            out.append(nxt)
            i += 2
    return "".join(out)


def _scan_json_string_field(raw: str, key: str) -> str | None:
    m = re.search(r'"%s"\s*:\s*"' % re.escape(key), raw)
    if not m:
        return None
    start = m.end() - 1  # opening quote
    try:
        val, _ = json.decoder.scanstring(raw, start + 1, strict=False)  # type: ignore[attr-defined]
        return str(val)
    except Exception:
        return _unescape_json_fragment(raw[start + 1 :])


_MERMAID_FENCE_RE = re.compile(r"```mermaid\s*\n(.*?)```", re.S | re.I)


def _parse_notes_output(content: str) -> dict[str, Any]:
    """把模型输出解析为 {markdown, mindmap, title, parse_mode, warnings, reason}。

    容错顺序：合法 JSON → 截断 JSON 逐字段抢救 → 纯 Markdown（可带 mermaid 围栏）兜底。
    """
    out: dict[str, Any] = {
        "markdown": "",
        "mindmap": "",
        "title": "",
        "parse_mode": "",
        "warnings": [],
        "reason": "",
    }
    raw = str(content or "").strip()
    if not raw:
        out["reason"] = "空响应"
        return out
    s = _strip_outer_fence(raw)
    obj = _extract_json_dict(s)
    if obj is not None:
        md = obj.get("markdown") or obj.get("notes") or obj.get("note") or obj.get("content") or ""
        mm = (
            obj.get("mindmap")
            or obj.get("mind_map")
            or obj.get("mindMap")
            or obj.get("mermaid")
            or ""
        )
        ttl = obj.get("title") or obj.get("course_title") or ""
        if not isinstance(md, str):
            md = ""
        if not isinstance(mm, str):
            mm = ""
        if not isinstance(ttl, str):
            ttl = ""
        out.update(markdown=md.strip(), mindmap=mm.strip(), title=ttl.strip(), parse_mode="json")
        if not out["markdown"]:
            out["reason"] = "JSON 中缺少 markdown 字段"
        return out

    # JSON 截断/局部损坏：逐字段抢救
    md = _scan_json_string_field(s, "markdown") or _scan_json_string_field(s, "notes") or ""
    mm = _scan_json_string_field(s, "mindmap") or _scan_json_string_field(s, "mind_map") or ""
    ttl = _scan_json_string_field(s, "title") or ""
    if md.strip():
        out.update(
            markdown=md.strip(),
            mindmap=mm.strip(),
            title=ttl.strip(),
            parse_mode="json_salvaged",
        )
        out["warnings"].append("模型输出 JSON 不完整，已尽量抢救 markdown / mindmap 字段。")
        return out

    # 纯 Markdown 兜底（可能夹带 mermaid 围栏）
    if re.search(r"(?m)^#{1,3}\s+\S", s):
        blocks = _MERMAID_FENCE_RE.findall(s)
        if blocks:
            mm = blocks[0].strip()
            s = _MERMAID_FENCE_RE.sub("", s).strip()
        out.update(markdown=s, mindmap=mm.strip(), parse_mode="text_fallback")
        out["warnings"].append("模型未按 JSON 返回，已按 Markdown 文本兜底解析。")
        return out

    out["reason"] = "既不是合法 JSON 也不是 Markdown 笔记"
    return out


# ---------- 笔记收尾 ----------

def _first_h1(markdown: str) -> str:
    m = re.search(r"(?m)^#\s+(.+?)\s*$", markdown)
    return _plain_inline(m.group(1)).strip() if m else ""


def _ensure_h1(markdown: str, explicit_title: str) -> tuple[str, str]:
    """确保有 H1；显式标题优先。返回 (markdown, 最终标题)。"""
    explicit = _plain_inline(str(explicit_title or "")).strip()
    md = markdown.strip()
    h1 = _first_h1(md)
    if explicit:
        if h1:
            md = re.sub(r"(?m)^#\s+.+?$", lambda _m: "# " + explicit, md, count=1)
        else:
            md = "# " + explicit + "\n\n" + md
        return md, explicit
    if h1:
        md = re.sub(r"(?m)^#\s+.+?$", lambda _m: "# " + h1, md, count=1)
        return md, h1
    return md, ""


def _extract_summary(markdown: str) -> str:
    m = re.search(
        r"(?m)^##\s+[^\n]*(?:概要|摘要|总结|概述)[^\n]*\n+(.*?)(?=^##\s|\Z)",
        markdown,
        re.S,
    )
    body = m.group(1) if m else ""
    if not body:
        m2 = re.search(r"(?ms)^#\s+[^\n]+\n+(.*?)(?=^##\s|\Z)", markdown)
        body = m2.group(1) if m2 else ""
    lines = []
    for line in body.splitlines():
        st = line.strip()
        if not st or st.startswith("|") or re.match(r"^[-*+]\s*$", st):
            continue
        st = re.sub(r"^[-*+]\s+", "", st)
        st = re.sub(r"^\d+[.)、]\s+", "", st)
        lines.append(_plain_inline(st))
        if len(lines) >= 4:
            break
    text = " ".join(x for x in lines if x).strip()
    text = re.sub(r"\s+", " ", text)
    return text[:420]


def _finalize_notes(
    parsed: dict[str, Any],
    *,
    title: str,
    course: str,
    warnings: list[str],
) -> tuple[str, str, str, dict[str, Any], str]:
    """整理 markdown / 标题 / mindmap，返回 (markdown, mindmap, title, mindmap_info, root_label)。"""
    md = str(parsed.get("markdown") or "").strip()
    md = _strip_outer_fence(md)
    mm_raw = str(parsed.get("mindmap") or "").strip()
    warns = list(warnings)

    # 若 markdown 里夹带 mermaid 围栏，挪到 mindmap 字段，避免笔记里重复渲染
    blocks = _MERMAID_FENCE_RE.findall(md)
    if blocks:
        if not mm_raw:
            mm_raw = blocks[0].strip()
        md = _MERMAID_FENCE_RE.sub("", md).strip()
        if not md:
            md = str(parsed.get("markdown") or "").strip()

    md, resolved_title = _ensure_h1(md, title)
    llm_title = _plain_inline(str(parsed.get("title") or "")).strip()
    if not resolved_title:
        resolved_title = llm_title
    if not resolved_title:
        resolved_title = f"{course.strip()} 课程笔记" if course.strip() else "课程笔记"
    if not _first_h1(md):
        md = "# " + resolved_title + "\n\n" + md

    # 根节点用课程名（没有就标题）
    root_label = _clean_root_label(course.strip() or resolved_title or "课程笔记")
    mm = normalize_mindmap(mm_raw, root_label)
    info = validate_mindmap(mm) if mm else {
        "ok": False,
        "spec_ok": False,
        "branches": 0,
        "nodes": 0,
        "depth": 0,
        "root": "",
        "errors": ["mindmap 为空或无法解析"],
    }
    if not info.get("ok"):
        rebuilt = build_mindmap_from_markdown(md, root_label)
        rebuilt_info = validate_mindmap(rebuilt) if rebuilt else info
        if rebuilt and rebuilt_info.get("ok"):
            warns.append("LLM 的 mindmap 缺失或格式不可用，已根据笔记 Markdown 结构自动重建。")
            mm, info = rebuilt, rebuilt_info
        else:
            warns.append("mindmap 结构校验未通过：" + "；".join(info.get("errors") or [])[:160])
    elif not info.get("spec_ok"):
        # 结构合法但不符合“6-10 个一级分支 / 约 3 层”的规格：用笔记章节确定性重构
        rebuilt = build_mindmap_from_markdown(md, root_label)
        rebuilt_info = validate_mindmap(rebuilt) if rebuilt else info
        if rebuilt and rebuilt_info.get("spec_ok"):
            warns.append(
                f"LLM 的 mindmap 一级分支 {info.get('branches')} 个 / 深度 {info.get('depth')}，"
                "未完全满足 6-10 分支、约 3 层的规格，已按笔记章节自动重构。"
            )
            mm, info = rebuilt, rebuilt_info
    if info.get("ok") and not (6 <= int(info.get("branches") or 0) <= 10):
        warns.append(f"思维导图一级分支数为 {info.get('branches')}（建议 6-10 个）。")
    parsed["warnings"] = list(parsed.get("warnings") or [])
    return md, mm, resolved_title, info, root_label


# ---------- 长转写分段提炼 ----------

async def _map_chunks(
    cfg: dict[str, str],
    chunks: list[dict[str, Any]],
    *,
    title: str,
    course: str,
    timeout: float,
    retries: int,
) -> tuple[list[str], list[str]]:
    sem = asyncio.Semaphore(3)
    total = len(chunks)
    warnings: list[str] = []

    async def one(i: int, text: str) -> tuple[str | None, str]:
        msgs = _build_map_messages(text, i + 1, total, title=title, course=course)
        async with sem:
            try:
                r = await _chat_with_retries(
                    cfg,
                    msgs,
                    temperature=0.2,
                    max_tokens=900,
                    timeout=timeout,
                    json_mode=False,
                    retries=retries,
                )
                s = str(r.get("content") or "").strip()
                s = _strip_outer_fence(s)
                if s:
                    return s[:1800], ""
                return None, "空响应"
            except Exception as exc:  # noqa: BLE001
                return None, str(exc)[:200]

    results = await asyncio.gather(*[one(i, c["text"]) for i, c in enumerate(chunks)])
    if all(r[0] is None for r in results):
        first_err = next((r[1] for r in results if r[1]), "未知错误")
        raise GenerationError(f"长转写分段提炼失败（{total} 段全部失败）：{first_err}")
    summaries: list[str] = []
    for i, (summary, err) in enumerate(results):
        if summary is None:
            excerpt = chunks[i]["text"][:1200]
            summaries.append(excerpt)
            warnings.append(f"第 {i + 1}/{total} 段提炼失败（{err}），已用该段节选代替。")
        else:
            summaries.append(summary)
    return summaries, warnings


# ---------------------------------------------------------------------------
# generate_notes 主入口
# ---------------------------------------------------------------------------

async def generate_notes(
    transcript: Any,
    title: str = "",
    course: str = "",
    *,
    config: dict[str, Any] | None = None,
    config_path: str | Path | None = None,
    max_chars: int = DEFAULT_MAX_CHARS,
    max_chunks: int = DEFAULT_MAX_CHUNKS,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    temperature: float = 0.3,
    timeout: float = DEFAULT_TIMEOUT,
    retries: int = 2,
    json_mode: bool = True,
) -> dict[str, Any]:
    """把课程转写生成结构化 Markdown 笔记 + 合法 Mermaid mindmap。

    参数
    ----
    transcript : str / {"text": ...} / 转写 segments 列表
    title, course : 可选的标题与课程名；title 为空时让模型拟定
    config : 可选的 AI 配置覆盖（baseUrl/model/apiKey/provider），默认读 data/ai_config.json
    max_chars : 单次送入 LLM 的最大字符数（默认 12000）
    max_chunks : 长转写最多分几段提炼（默认 6，单段过长时截取前 66% + 后 34%）
    max_tokens : 模型输出上限（默认 4096；笔记 + mindmap 建议不低于 3000）
    temperature, timeout, retries : 生成参数；retries 为最多额外重试次数
    json_mode : 默认 True，请求 response_format=json_object；若服务拒绝会自动降级

    返回 dict（成功）：
      {ok, markdown, mindmap, title, summary, sections, mindmap_info, model, provider,
       usage, finish_reason, parse_mode, source_chars, used_chars, truncated, long_mode,
       chunks, warnings, elapsed_ms, ...}
    失败抛 GenerationError（消息可直接给用户看，不含密钥）。
    """
    t0 = time.perf_counter()
    cleaned = clean_transcript(transcript)
    if not cleaned:
        raise GenerationError("转写内容为空，无法生成笔记。请先完成语音转写。")
    cfg = _resolve_ai_cfg(config, config_path)
    warnings: list[str] = []
    if len(cleaned) < 30:
        warnings.append("转写内容很短，生成的笔记可能不完整。")

    plan = chunk_transcript(cleaned, max_chars=max_chars, max_chunks=max_chunks)
    mode = plan["mode"]
    if mode == "map_reduce":
        summaries, map_warns = await _map_chunks(
            cfg,
            plan["chunks"],
            title=title,
            course=course,
            timeout=timeout,
            retries=retries,
        )
        warnings.extend(map_warns)
        source_text = "\n\n".join(
            f"【第 {i + 1}/{len(summaries)} 段要点】\n{s}" for i, s in enumerate(summaries)
        )
        if plan["truncated"]:
            warnings.append(
                f"转写共 {plan['source_chars']} 字，超过完整覆盖上限，已按段落均匀抽样（实际覆盖 {plan['used_chars']} 字）。"
            )
    else:
        source_text = plan["chunks"][0]["text"] if plan["chunks"] else cleaned
        if plan["truncated"]:
            warnings.append(
                f"转写共 {plan['source_chars']} 字，超过单次上限，已保留前约 66% + 后约 34%，中间部分未参与生成。"
            )

    root_hint = _clean_root_label(course.strip() or title.strip() or "课程笔记")
    base_messages = _build_notes_messages(
        source_text,
        title=title,
        course=course,
        kind=mode,
        chunk_count=len(plan["chunks"]),
        source_chars=plan["source_chars"],
        used_chars=plan["used_chars"],
        root_label=root_hint,
        truncated=bool(plan["truncated"]),
    )

    messages = base_messages
    last_err: _ApiError | None = None
    response: dict[str, Any] | None = None
    parsed: dict[str, Any] | None = None
    max_attempts = max(0, int(retries)) + 1
    for attempt in range(1, max_attempts + 1):
        try:
            response = await _post_chat(
                cfg,
                messages,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout=timeout,
                json_mode=json_mode,
            )
            last_err = None
        except _ApiError as exc:
            last_err = exc
            if not exc.retryable or attempt >= max_attempts:
                raise GenerationError(_format_api_error(exc)) from None
            await asyncio.sleep(min(1.5 * attempt, 6.0))
            continue

        parsed = _parse_notes_output(response["content"])
        warnings.extend(parsed.get("warnings") or [])
        if parsed.get("markdown") and len(parsed["markdown"].strip()) >= 30:
            break
        # 解析失败：带纠错提示重试
        last_err = _ApiError(
            f"模型返回无法解析为笔记（{parsed.get('reason') or '内容过短'}）：{str(response['content'])[:160]}",
            retryable=True,
        )
        parsed = None
        if attempt < max_attempts:
            messages = base_messages + [
                {"role": "assistant", "content": str(response["content"] or "")[:8000]},
                {
                    "role": "user",
                    "content": (
                        "上一次输出不是可解析的完整 json（或缺少 markdown / 内容过短）。"
                        "请重新严格只输出一个合法 json 对象，包含 markdown 与 mindmap 两个字符串字段；"
                        "不要代码围栏，不要额外说明。若输出过长，请适当精简但保持六个章节完整。"
                    ),
                },
            ]
            await asyncio.sleep(1.0)

    if parsed is None or not parsed.get("markdown"):
        raise GenerationError(
            f"模型输出解析失败（已尝试 {max_attempts} 次）：{_format_api_error(last_err or _ApiError('未知错误'))}"
        )
    assert response is not None

    # 解析后的 warnings 在前，随后是收尾阶段补充的 warnings
    final_warnings = list(dict.fromkeys(warnings))
    md, mm, resolved_title, mm_info, root_label = _finalize_notes(
        parsed,
        title=title,
        course=course,
        warnings=final_warnings,
    )

    sections = [
        _plain_inline(m.group(1)).strip()
        for m in re.finditer(r"(?m)^##\s+(.+?)\s*$", md)
    ]
    summary = _extract_summary(md)
    elapsed_ms = int((time.perf_counter() - t0) * 1000)

    return {
        "ok": True,
        "markdown": md,
        "mindmap": mm,
        "title": resolved_title,
        "course": (course or "").strip(),
        "summary": summary,
        "sections": sections,
        "mindmap_info": mm_info,
        "root_label": root_label,
        "model": response.get("model") or cfg["model"],
        "provider": cfg.get("provider") or "",
        "usage": response.get("usage") or {},
        "finish_reason": response.get("finish_reason") or "",
        "parse_mode": parsed.get("parse_mode") or "json",
        "source_chars": plan["source_chars"],
        "used_chars": plan["used_chars"],
        "truncated": bool(plan["truncated"]),
        "long_mode": mode,
        "chunks": len(plan["chunks"]),
        "warnings": list(dict.fromkeys(final_warnings + list(parsed.get("warnings") or []))),
        "elapsed_ms": elapsed_ms,
    }


def generate_notes_sync(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """同步环境调用 generate_notes 的包装（不要在已运行的事件循环里调用）。"""
    return asyncio.run(generate_notes(*args, **kwargs))


# ---------------------------------------------------------------------------
# 一步到位：转写 + 生成笔记
# ---------------------------------------------------------------------------

async def notes_from_audio(
    audio_path: str | Path,
    *,
    title: str = "",
    course: str = "",
    transcribe_options: dict[str, Any] | None = None,
    generate_options: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """转写音频并生成笔记；返回 generate_notes 的结果并附加 transcript 摘要。

    示例::

        out = await notes.notes_from_audio(
            "lecture.webm", title="函数的极限", course="高等数学",
            transcribe_options={"backend": "auto"},
            generate_options={"max_chars": 12000},
        )
        out["markdown"], out["mindmap"], out["transcript"]["text"]
    """
    t_all = time.perf_counter()
    tr = await transcribe(audio_path, **(transcribe_options or {}))
    out = await generate_notes(tr["text"], title=title, course=course, **(generate_options or {}))
    out["transcript"] = {
        "text": tr["text"],
        "segments": tr.get("segments") or [],
        "language": tr.get("language") or "",
        "duration": tr.get("duration") or 0,
        "backend": tr.get("backend") or "",
        "engine": tr.get("engine") or "",
        "model": tr.get("model") or "",
        "elapsed_ms": tr.get("elapsed_ms") or 0,
        "warnings": tr.get("warnings") or [],
    }
    out["pipeline_elapsed_ms"] = int((time.perf_counter() - t_all) * 1000)
    return out
