"""Phase 2: Reliable Local LLM Health, Concurrency-Bounded Generation, Timeout, Retry & Attribution Service.

Optimized for NVIDIA GTX 1660 Ti (6 GB VRAM) + local Ollama qwen3:4b:
- Never reports LLM operational when only FastAPI is running.
- Never labels deterministic fallback output as LLM-generated.
- Enforces connection timeout, generation timeout, bounded retries, request cancellation,
  and serialized concurrency (max_concurrent_generations=1 for 6 GB VRAM stability).
- Tracks actual last successful inference timestamp, latency, and fallback reasons.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from datetime import datetime, timezone
from typing import Any

import httpx

from src.core.settings import get_settings
from src.directory import ROOT

logger = logging.getLogger(__name__)

CFG = json.loads((ROOT / "config/v73.json").read_bytes())["llm"]
HOST: str = get_settings().ollama_api_base
BASELINE_MODEL: str = get_settings().ollama_model


def _ollama_host() -> str:
    return get_settings().ollama_api_base

_GEN_SEMAPHORE = threading.Semaphore(int(CFG.get("max_concurrent_generations", 1)))
_STATE_LOCK = threading.Lock()
_TELEMETRY: dict[str, Any] = {
    "last_successful_inference_utc": None,
    "last_successful_model": None,
    "last_latency_ms": None,
    "last_fallback_reason": None,
    "total_llm_success": 0,
    "total_llm_fallbacks": 0,
    "total_retries": 0,
    "active_generations": 0,
}

_THINK_RE = re.compile(r"<think>.*?</think>", re.S | re.I)


def strip_think_tags(text: str) -> str:
    return _THINK_RE.sub("", text or "").strip()


def _record_success(model: str, latency_ms: float) -> None:
    with _STATE_LOCK:
        _TELEMETRY["last_successful_inference_utc"] = datetime.now(timezone.utc).isoformat()
        _TELEMETRY["last_successful_model"] = model
        _TELEMETRY["last_latency_ms"] = round(latency_ms, 2)
        _TELEMETRY["last_fallback_reason"] = None
        _TELEMETRY["total_llm_success"] += 1


def _record_fallback(reason: str) -> None:
    with _STATE_LOCK:
        _TELEMETRY["last_fallback_reason"] = reason
        _TELEMETRY["total_llm_fallbacks"] += 1


def get_llm_health(model: str = BASELINE_MODEL, connect_timeout: float | None = None) -> dict[str, Any]:
    """Return honest, real-time local LLM health (never conflating FastAPI status with Ollama status)."""
    ct = connect_timeout if connect_timeout is not None else float(CFG["connect_timeout_sec"])
    t0 = time.perf_counter()
    installed: list[str] = []
    running: list[dict[str, Any]] = []
    connection_status = "offline"
    fallback_reason: str | None = None
    model_available = False

    host = _ollama_host()
    try:
        resp = httpx.get(host + "tags", timeout=ct, trust_env=False)
        resp.raise_for_status()
        installed = [m["name"] for m in resp.json().get("models", [])]
        model_available = model in installed
        connection_status = "online"
        try:
            ps = httpx.get(host + "ps", timeout=ct, trust_env=False).json()
            running = [
                {
                    "name": m.get("name"),
                    "size_mb": round((m.get("size") or 0) / (1024 * 1024), 1),
                    "vram_mb": round((m.get("size_vram") or 0) / (1024 * 1024), 1),
                }
                for m in ps.get("models", [])
            ]
        except Exception as err:
            logger.debug("Ollama /api/ps probe unavailable: %s", err)
        if not model_available:
            fallback_reason = f"Model '{model}' not installed in local Ollama"
    except httpx.TimeoutException:
        connection_status = "timeout"
        fallback_reason = f"Ollama connection timeout after {ct:.1f}s"
    except httpx.HTTPError as err:
        connection_status = "offline"
        fallback_reason = f"Ollama unreachable on {host}: {type(err).__name__}"
    except Exception as err:
        connection_status = "error"
        fallback_reason = f"Ollama probe error: {type(err).__name__}"

    probe_ms = round((time.perf_counter() - t0) * 1000, 2)
    with _STATE_LOCK:
        snap = dict(_TELEMETRY)

    llm_operational = connection_status == "online" and model_available
    return {
        "provider": "ollama" if llm_operational else "deterministic",
        "configured_provider": "ollama",
        "model": model,
        "connection_status": connection_status,
        "status": "Operational" if llm_operational else "Unavailable",
        "model_available": model_available,
        "installed_models": installed,
        "running_models": running,
        "generation_mode": "llm" if llm_operational else "deterministic_fallback",
        "probe_latency_ms": probe_ms,
        "last_latency_ms": snap["last_latency_ms"],
        "last_successful_inference_utc": snap["last_successful_inference_utc"],
        "last_successful_model": snap["last_successful_model"],
        "fallback_reason": fallback_reason or snap["last_fallback_reason"],
        "telemetry": {
            "total_llm_success": snap["total_llm_success"],
            "total_llm_fallbacks": snap["total_llm_fallbacks"],
            "total_retries": snap["total_retries"],
            "active_generations": snap["active_generations"],
            "max_concurrent_generations": int(CFG["max_concurrent_generations"]),
            "gpu_profile": CFG["gpu_profile"],
        },
    }


def warmup_local_llm(model: str = BASELINE_MODEL, timeout: float = 35.0) -> dict[str, Any]:
    """Warm up installed local Ollama model without downloading anything."""
    health = get_llm_health(model=model)
    if not health["model_available"]:
        return {
            "warmed": False,
            "provider": "deterministic",
            "model": model,
            "fallback_reason": health["fallback_reason"],
        }
    t0 = time.perf_counter()
    try:
        res = generate_with_local_llm(
            prompt="Reply with the single word: READY",
            model=model,
            num_predict=8,
            timeout=timeout,
            max_retries=0,
        )
        return {
            "warmed": res["generation_mode"] == "llm",
            "provider": res["provider"],
            "model": res["model"],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
            "fallback_reason": res["fallback_reason"],
        }
    except Exception as err:
        return {
            "warmed": False,
            "provider": "deterministic",
            "model": model,
            "fallback_reason": f"Warmup failed: {type(err).__name__}",
        }


def generate_with_local_llm(
    *,
    prompt: str,
    model: str = BASELINE_MODEL,
    format_schema: dict | str | None = None,
    temperature: float | None = None,
    num_predict: int | None = None,
    timeout: float | None = None,
    max_retries: int | None = None,
    cancel_event: threading.Event | None = None,
    fallback_text: str = "",
) -> dict[str, Any]:
    """Execute bounded-concurrency, timeout-protected, retry-capped Ollama generation with honest fallback."""
    connect_t = float(CFG["connect_timeout_sec"])
    gen_t = float(timeout if timeout is not None else CFG["generation_timeout_sec"])
    retries = int(max_retries if max_retries is not None else CFG["max_retries"])
    temp = float(temperature if temperature is not None else CFG["temperature"])
    max_tok = int(num_predict if num_predict is not None else CFG["num_predict"])

    if cancel_event is not None and cancel_event.is_set():
        _record_fallback("request_cancelled_before_start")
        return {
            "text": fallback_text,
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "latency_ms": 0.0,
            "retries_used": 0,
            "fallback_reason": "request_cancelled_before_start",
        }

    # Acquire GPU generation slot with bounded wait so we never overload GTX 1660 Ti 6GB VRAM
    slot_acquired = _GEN_SEMAPHORE.acquire(timeout=min(gen_t, 15.0))
    if not slot_acquired:
        _record_fallback("concurrency_limit_timeout")
        return {
            "text": fallback_text,
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "latency_ms": 0.0,
            "retries_used": 0,
            "fallback_reason": "concurrency_limit_timeout",
        }

    with _STATE_LOCK:
        _TELEMETRY["active_generations"] += 1

    last_err = "unknown_error"
    retries_used = 0
    t_start = time.perf_counter()
    try:
        for attempt in range(retries + 1):
            if cancel_event is not None and cancel_event.is_set():
                last_err = "request_cancelled"
                break
            payload: dict[str, Any] = {
                "model": model,
                "prompt": prompt,
                "stream": False,
                "think": False,
                "keep_alive": CFG["keep_alive"],
                "options": {
                    "temperature": temp,
                    "num_ctx": int(CFG["num_ctx"]),
                    "num_predict": max_tok,
                },
            }
            if format_schema is not None:
                payload["format"] = format_schema
            try:
                t0 = time.perf_counter()
                resp = httpx.post(
                    _ollama_host() + "generate",
                    json=payload,
                    timeout=httpx.Timeout(gen_t, connect=connect_t),
                    trust_env=False,
                )
                resp.raise_for_status()
                raw = resp.json()
                text = strip_think_tags(raw.get("response", ""))
                if not text:
                    raise ValueError("Empty LLM response")
                dt_ms = (time.perf_counter() - t0) * 1000
                _record_success(model, dt_ms)
                return {
                    "text": text,
                    "provider": "ollama",
                    "model": model,
                    "generation_mode": "llm",
                    "latency_ms": round(dt_ms, 2),
                    "retries_used": retries_used,
                    "fallback_reason": None,
                    "eval_count": raw.get("eval_count"),
                    "prompt_eval_count": raw.get("prompt_eval_count"),
                }
            except httpx.ConnectError:
                last_err = "ollama_offline_connect_error"
                break  # No point retrying when socket is refused
            except httpx.TimeoutException:
                last_err = f"ollama_timeout_{gen_t:.0f}s"
            except Exception as err:
                last_err = f"ollama_error_{type(err).__name__}"

            if attempt < retries:
                retries_used += 1
                with _STATE_LOCK:
                    _TELEMETRY["total_retries"] += 1
                time.sleep(0.25)

        _record_fallback(last_err)
        return {
            "text": fallback_text,
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "latency_ms": round((time.perf_counter() - t_start) * 1000, 2),
            "retries_used": retries_used,
            "fallback_reason": last_err,
        }
    finally:
        with _STATE_LOCK:
            _TELEMETRY["active_generations"] = max(0, _TELEMETRY["active_generations"] - 1)
        _GEN_SEMAPHORE.release()


def generate_structured_answer(
    *,
    prompt: str,
    language: str = "en",
    model: str = BASELINE_MODEL,
    timeout: float | None = None,
    num_predict: int | None = None,
    max_retries: int | None = None,
    cancel_event: threading.Event | None = None,
    fallback_text: str = "",
) -> dict[str, Any]:
    """Use Ollama Structured JSON Schema to eliminate qwen3:4b English CoT leaks on Khmer/English answers."""
    schema = {
        "type": "object",
        "properties": {"answer": {"type": "string"}},
        "required": ["answer"],
    }
    lang_rule = (
        "Write the 'answer' value strictly in natural, concise Khmer (ភាសាខ្មែរ, 2-4 clear sentences). Do NOT include English reasoning or thoughts."
        if language == "km"
        else "Write the 'answer' value concisely in clear, professional English (2-4 sentences). Do NOT include internal reasoning."
    )
    eff_num_predict = num_predict if num_predict is not None else (520 if language == "km" else None)
    full_prompt = f"{prompt}\n\nReturn ONLY JSON matching {{\"answer\": \"...\"}}. {lang_rule}"
    res = generate_with_local_llm(
        prompt=full_prompt,
        model=model,
        format_schema=schema,
        num_predict=eff_num_predict,
        timeout=timeout,
        max_retries=max_retries,
        cancel_event=cancel_event,
        fallback_text=fallback_text,
    )
    if res["generation_mode"] == "llm":
        try:
            obj = json.loads(res["text"])
            ans = strip_think_tags(str(obj.get("answer", "")))
            if ans:
                res["text"] = ans
                return res
        except Exception as err:
            logger.debug("Structured LLM JSON decode failed: %s", err)
        _record_fallback("invalid_structured_json_output")
        return {
            "text": fallback_text,
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "latency_ms": res["latency_ms"],
            "retries_used": res["retries_used"],
            "fallback_reason": "invalid_structured_json_output",
        }
    return res
