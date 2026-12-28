"""Phase 6: Async Background Plan Generation Jobs, Event-Driven Progress, Cancellation, Section Caching & Hardware Telemetry."""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any

import httpx
import psutil

from src.v6_6.llm import BASELINE_MODEL, HOST

PROGRESS_STAGES: tuple[str, ...] = (
    "Preparing business information",
    "Retrieving market evidence",
    "Calculating financial projections",
    "Generating business strategy",
    "Preparing Khmer or English content",
    "Validating financial consistency",
    "Finalizing business plan",
)

# Section-level cache (keyed by sha256 of section inputs + language + model + instruction)
_SECTION_CACHE: dict[str, dict[str, Any]] = {}
_CACHE_LOCK = threading.Lock()
_CACHE_STATS = {"hits": 0, "misses": 0}


def section_cache_key(
    *,
    section_key: str,
    language: str,
    model: str | None,
    context_facts: str,
    deterministic_draft: str,
    extra_instruction: str = "",
    owner_id: str = "anonymous",
    project_id: str = "",
    project_version: int = 0,
) -> str:
    """Tenant-, project-, and version-scoped SHA-256 cache key (prevents cross-user or stale reuse)."""
    payload = json.dumps(
        {
            "owner_id": owner_id,
            "project_id": project_id,
            "project_version": project_version,
            "section_key": section_key,
            "language": language,
            "model": model,
            "context_facts": context_facts,
            "deterministic_draft": deterministic_draft,
            "extra_instruction": extra_instruction,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def get_cached_section(key: str) -> dict[str, Any] | None:
    with _CACHE_LOCK:
        val = _SECTION_CACHE.get(key)
        if val is not None:
            _CACHE_STATS["hits"] += 1
            return dict(val)
        _CACHE_STATS["misses"] += 1
        return None


def put_cached_section(key: str, value: dict[str, Any]) -> None:
    with _CACHE_LOCK:
        if len(_SECTION_CACHE) > 256:
            # Evict oldest inserted key
            oldest = next(iter(_SECTION_CACHE))
            _SECTION_CACHE.pop(oldest, None)
        _SECTION_CACHE[key] = dict(value)


def clear_section_cache() -> None:
    with _CACHE_LOCK:
        _SECTION_CACHE.clear()
        _CACHE_STATS["hits"] = 0
        _CACHE_STATS["misses"] = 0


def cache_stats() -> dict[str, int]:
    with _CACHE_LOCK:
        return {"entries": len(_SECTION_CACHE), "hits": _CACHE_STATS["hits"], "misses": _CACHE_STATS["misses"]}


def collect_hardware_telemetry() -> dict[str, Any]:
    """Collect real CPU, RAM, GPU VRAM, and Ollama model residency telemetry."""
    vm = psutil.virtual_memory()
    cpu_pct = psutil.cpu_percent(interval=0.05)
    gpu_info: dict[str, Any] = {"available": False}
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            timeout=3,
        ).strip()
        if out:
            parts = [p.strip() for p in out.splitlines()[0].split(",")]
            if len(parts) >= 5:
                gpu_info = {
                    "available": True,
                    "name": parts[0],
                    "vram_total_mib": int(parts[1]),
                    "vram_used_mib": int(parts[2]),
                    "vram_free_mib": int(parts[3]),
                    "utilization_pct": int(parts[4]),
                }
    except Exception:
        pass

    ollama_ps: list[dict[str, Any]] = []
    ollama_reachable = False
    try:
        r = httpx.get(HOST + "ps", timeout=2.5, trust_env=False)
        if r.status_code == 200:
            ollama_reachable = True
            ollama_ps = r.json().get("models") or []
    except Exception:
        pass

    return {
        "cpu_model": platform.processor() or "Unknown",
        "cpu_cores_logical": psutil.cpu_count(logical=True),
        "cpu_utilization_pct": cpu_pct,
        "ram_total_gb": round(vm.total / (1024**3), 2),
        "ram_available_gb": round(vm.available / (1024**3), 2),
        "ram_used_pct": vm.percent,
        "gpu": gpu_info,
        "ollama_reachable": ollama_reachable,
        "ollama_resident_models": [
            {
                "name": m.get("name"),
                "size_vram_mb": round((m.get("size_vram") or 0) / (1024**2), 1),
                "expires_at": m.get("expires_at"),
            }
            for m in ollama_ps
        ],
        "cache": cache_stats(),
    }


class GenerationJobManager:
    """In-process background job orchestrator for business plan generation with real event-driven progress & cancellation."""

    def __init__(self, max_workers: int = 2) -> None:
        self._pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="sr71-gen")
        self._lock = threading.Lock()
        self._jobs: dict[str, dict[str, Any]] = {}
        self._cancel_events: dict[str, threading.Event] = {}

    def start_job(
        self,
        *,
        owner_id: str,
        project_id: str,
        language: str | None,
        use_llm: bool,
        preserve_manual_edits: bool,
        worker_fn,
    ) -> dict[str, Any]:
        job_id = "job_" + uuid.uuid4().hex[:12]
        cancel_ev = threading.Event()
        now = datetime.now(timezone.utc).isoformat()
        rec: dict[str, Any] = {
            "job_id": job_id,
            "owner_id": owner_id,
            "project_id": project_id,
            "status": "QUEUED",
            "progress_pct": 0,
            "current_stage": PROGRESS_STAGES[0],
            "completed_stages": [],
            "stage_timings_ms": {},
            "use_llm": use_llm,
            "language": language,
            "created_at": now,
            "updated_at": now,
            "started_at": None,
            "finished_at": None,
            "error": None,
            "result_summary": None,
        }
        with self._lock:
            self._jobs[job_id] = rec
            self._cancel_events[job_id] = cancel_ev

        def _on_stage(stage_name: str, pct: int, elapsed_ms: float | None = None):
            with self._lock:
                j = self._jobs[job_id]
                if j["status"] == "CANCELLED":
                    return
                j["status"] = "RUNNING"
                j["current_stage"] = stage_name
                j["progress_pct"] = pct
                if stage_name not in j["completed_stages"]:
                    j["completed_stages"].append(stage_name)
                if elapsed_ms is not None:
                    j["stage_timings_ms"][stage_name] = round(elapsed_ms, 1)
                j["updated_at"] = datetime.now(timezone.utc).isoformat()

        def _run():
            t0 = time.perf_counter()
            with self._lock:
                self._jobs[job_id]["started_at"] = datetime.now(timezone.utc).isoformat()
                if cancel_ev.is_set():
                    self._jobs[job_id]["status"] = "CANCELLED"
                    self._jobs[job_id]["finished_at"] = datetime.now(timezone.utc).isoformat()
                    return
                self._jobs[job_id]["status"] = "RUNNING"
            try:
                summary = worker_fn(on_stage=_on_stage, cancel_event=cancel_ev)
                with self._lock:
                    j = self._jobs[job_id]
                    if cancel_ev.is_set():
                        j["status"] = "CANCELLED"
                    else:
                        j["status"] = "COMPLETED"
                        j["progress_pct"] = 100
                        j["current_stage"] = PROGRESS_STAGES[-1]
                        j["result_summary"] = summary
                    j["total_duration_ms"] = round((time.perf_counter() - t0) * 1000, 1)
                    j["finished_at"] = datetime.now(timezone.utc).isoformat()
                    j["updated_at"] = j["finished_at"]
            except Exception as exc:
                with self._lock:
                    j = self._jobs[job_id]
                    j["status"] = "CANCELLED" if cancel_ev.is_set() else "FAILED"
                    j["error"] = str(exc)
                    j["total_duration_ms"] = round((time.perf_counter() - t0) * 1000, 1)
                    j["finished_at"] = datetime.now(timezone.utc).isoformat()
                    j["updated_at"] = j["finished_at"]

        self._pool.submit(_run)
        return self.get_job(owner_id, job_id)

    def get_job(self, owner_id: str, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            j = self._jobs.get(job_id)
            if not j or j["owner_id"] != owner_id:
                return None
            return {k: v for k, v in j.items() if k != "owner_id"}

    def list_jobs(self, owner_id: str, project_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            out = []
            for j in self._jobs.values():
                if j["owner_id"] != owner_id:
                    continue
                if project_id and j["project_id"] != project_id:
                    continue
                out.append({k: v for k, v in j.items() if k != "owner_id"})
            return sorted(out, key=lambda x: x["created_at"], reverse=True)

    def cancel_job(self, owner_id: str, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            j = self._jobs.get(job_id)
            if not j or j["owner_id"] != owner_id:
                return None
            ev = self._cancel_events.get(job_id)
            if ev is not None:
                ev.set()
            if j["status"] in ("QUEUED", "RUNNING"):
                j["status"] = "CANCELLED"
                j["updated_at"] = datetime.now(timezone.utc).isoformat()
            return {k: v for k, v in j.items() if k != "owner_id"}


job_manager = GenerationJobManager(max_workers=2)
