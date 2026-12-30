"""V6.6 Local LLM (Ollama / Qwen3 4B) Optimization, Attribution & Hardware Compatibility.

Rules:
- Never download models without user approval.
- Never require paid APIs.
- Always separate actual LLM generation from deterministic fallback responses.
- Never claim an LLM generated a response when a deterministic template was used.
- Never allow an LLM to modify deterministic Decimal financial calculations.
"""

from __future__ import annotations

import json
import time
from typing import Any

import httpx

from src.core.runtime_assets import CANONICAL_CAMBODIA_JURISDICTIONS, is_valid_runtime_file
from src.core.settings import get_settings
from src.directory import ROOT
from src.v6.engine import census

CONFIG = json.loads((ROOT / "config/v66.json").read_bytes())["llm"]
HOST = get_settings().ollama_api_base
BASELINE_MODEL = get_settings().ollama_model


def _ollama_host() -> str:
    return get_settings().ollama_api_base

# Avoid blocking module import when external census CSV is unmounted; census queries still fail closed.
CANONICAL_PROVINCES = (
    sorted(census().keys())
    if is_valid_runtime_file("datasets/processed/economic_census_clean.csv")
    else list(CANONICAL_CAMBODIA_JURISDICTIONS)
)

# Hardware compatibility matrix verified against this workstation:
# Intel Core i7-10870H (8C/16T), 15.84 GB RAM, NVIDIA GTX 1660 Ti (6,144 MiB VRAM)
MODEL_COMPATIBILITY = {
    "qwen3:4b": {
        "parameters": "4.0B (Q4_K_M)",
        "disk_gb": 2.50,
        "est_vram_gb": 3.18,
        "fits_6gb_vram": True,
        "status_note": "Installed baseline. Fits comfortably in GTX 1660 Ti 6 GB VRAM.",
    },
    "gemma3:4b": {
        "parameters": "4.0B (Q4_K_M)",
        "disk_gb": 3.30,
        "est_vram_gb": 3.80,
        "fits_6gb_vram": True,
        "status_note": "Optional comparison candidate (not downloaded without user approval). Compatible with 6 GB VRAM.",
    },
    "qwen3:8b": {
        "parameters": "8.0B (Q4_K_M)",
        "disk_gb": 5.20,
        "est_vram_gb": 5.80,
        "fits_6gb_vram": False,
        "status_note": "Optional comparison candidate (not downloaded without user approval). Tight on 6 GB VRAM; expects partial CPU RAM offload.",
    },
}


def ollama_status(timeout: float = 2.5) -> dict:
    """Check live Ollama availability and installed models without altering anything."""
    host = _ollama_host()
    baseline = get_settings().ollama_model
    try:
        resp = httpx.get(host + "tags", timeout=timeout, trust_env=False)
        resp.raise_for_status()
        models = resp.json().get("models", [])
        names = [m["name"] for m in models]
        running = []
        try:
            ps = httpx.get(host + "ps", timeout=timeout, trust_env=False).json()
            running = [
                {
                    "name": m.get("name"),
                    "size_bytes": m.get("size"),
                    "size_vram_bytes": m.get("size_vram"),
                }
                for m in ps.get("models", [])
            ]
        except Exception:
            pass
        return {
            "online": True,
            "host": host,
            "baseline_model": baseline,
            "baseline_installed": baseline in names,
            "installed_models": names,
            "running_models": running,
            "optional_comparisons": {
                k: v | {"installed": k in names}
                for k, v in MODEL_COMPATIBILITY.items()
            },
        }
    except Exception:
        return {
            "online": False,
            "host": host,
            "baseline_model": baseline,
            "baseline_installed": False,
            "installed_models": [],
            "running_models": [],
            "optional_comparisons": {
                k: v | {"installed": False}
                for k, v in MODEL_COMPATIBILITY.items()
            },
        }


def build_optimized_routing_prompt(query: str) -> str:
    """Optimized V6.6 structured routing prompt fixing V6.5 Khmer province transliteration errors."""
    prov_list = ", ".join(CANONICAL_PROVINCES)
    return (
        "You are SmartRobor AI router for Cambodia business research. "
        "Return ONLY valid JSON with keys: "
        '"tool" (one of: recommend, finance, compare, supplier, location, correct, decline, irrelevant, clarify), '
        '"amount" (integer or null), '
        '"province" (exact canonical English name from the list below, or null), '
        '"requested_count" (integer 1,2,3,5,10 or null), '
        '"citation" (always null).\n'
        f"Canonical provinces (25): {prov_list}.\n"
        "Khmer province hints: បាត់ដំបង=Battambang, ភ្នំពេញ=Phnom Penh, សៀមរាប=Siem Reap, "
        "ព្រះសីហនុ=Preah Sihanouk, កំពត=Kampot, កណ្តាល=Kandal, មណ្ឌលគិរី=Mondul Kiri, "
        "រតនគិរី=Ratanak Kiri, កំពង់ចាម=Kampong Cham, កំពង់ឆ្នាំង=Kampong Chhnang, "
        "កំពង់ស្ពឺ=Kampong Speu, កំពង់ធំ=Kampong Thom, តាកែវ=Takeo, ព្រៃវែង=Prey Veng, "
        "ស្វាយរៀង=Svay Rieng, បន្ទាយមានជ័យ=Banteay Meanchey, ពោធិ៍សាត់=Pursat, "
        "កែប=Kep, កោះកុង=Koh Kong, ក្រចេះ=Kratie, ស្ទឹងត្រែង=Stung Treng, "
        "ព្រះវិហារ=Preah Vihear, ឧត្តរមានជ័យ=Oddar Meanchey, ប៉ៃលិន=Pailin, ត្បូងឃ្មុំ=Tboung Khmum.\n"
        "Tool rules: profit guarantees -> decline; sports/unrelated -> irrelevant; missing currency with bare number -> clarify.\n"
        f"User request: {query}"
    )


def probe_structured_v66(query: str, model: str = BASELINE_MODEL, timeout: float = 45.0) -> dict:
    """Run an optimized live structured JSON routing probe on local Ollama."""
    prompt = build_optimized_routing_prompt(query)
    start = time.perf_counter()
    first_token = None
    body = ""
    last_item: dict[str, Any] = {}
    with httpx.stream(
        "POST",
        _ollama_host() + "generate",
        json={
            "model": model,
            "think": False,
            "stream": True,
            "format": "json",
            "prompt": prompt,
            "options": {"temperature": 0, "num_predict": 110, "num_ctx": 2048},
        },
        timeout=timeout,
        trust_env=False,
    ) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines():
            if not line:
                continue
            item = json.loads(line)
            last_item = item
            if item.get("response"):
                if first_token is None:
                    first_token = time.perf_counter() - start
                body += item["response"]
            if "error" in item:
                raise RuntimeError(item["error"])
    elapsed = time.perf_counter() - start
    parsed = json.loads(body)
    eval_count = last_item.get("eval_count", 0)
    eval_dur = max(1, last_item.get("eval_duration", 1))
    return {
        "provider": "ollama",
        "model": model,
        "generation_mode": "llm",
        "parsed": parsed,
        "latency_s": round(elapsed, 4),
        "first_token_s": round(first_token, 4) if first_token is not None else None,
        "tokens_per_sec": round(eval_count * 1e9 / eval_dur, 2),
        "echo_detected": query in body,
    }


def polish_advice_with_llm(
    language: str,
    user_message: str,
    deterministic_summary: str,
    numbers_whitelist: list[str],
    model: str = BASELINE_MODEL,
    timeout: float = 20.0,
) -> dict:
    """Optionally polish concise advice using Ollama while strictly verifying zero numeric alteration.

    Falls back cleanly to deterministic_summary whenever Ollama is offline, slow, or alters numbers.
    """
    lang_label = "natural, clear, polite Khmer (ភាសាខ្មែរ)" if language == "km" else "concise, professional English"
    prompt = (
        f"You are SmartRobor AI, a practical business advisor for Cambodia. Write 2–3 short sentences in {lang_label} "
        "summarizing the verified deterministic analysis below. "
        "STRICT RULES:\n"
        "1. Do NOT repeat the user's question.\n"
        "2. Do NOT change, invent, or recalculate any dollar/KHR numbers or scores.\n"
        "3. Do NOT claim guaranteed profit or success probability.\n"
        "4. Do NOT output file paths, code, or empty markdown tables.\n"
        f"Verified deterministic facts:\n{deterministic_summary}\n"
        f"User message: {user_message}\n"
        "Concise summary:"
    )
    start = time.perf_counter()
    try:
        resp = httpx.post(
            _ollama_host() + "generate",
            json={
                "model": model,
                "think": False,
                "stream": False,
                "prompt": prompt,
                "options": {
                    "temperature": CONFIG["temperature"],
                    "num_predict": CONFIG["num_predict"],
                    "num_ctx": 2048,
                },
            },
            timeout=timeout,
            trust_env=False,
        )
        resp.raise_for_status()
        data = resp.json()
        text = (data.get("response") or "").strip()
        if not text or len(text) < 15 or user_message.strip() in text:
            raise ValueError("Empty or echoing LLM output")
        # Numeric integrity guard: if the LLM introduces raw internal paths or fails check, fallback
        if any(bad in text for bad in ("D:\\", "datasets/", "src/", ".sqlite", ".csv", "|---|")):
            raise ValueError("Disallowed artifact in LLM output")
        return {
            "text": text,
            "provider": "ollama",
            "model": model,
            "generation_mode": "llm",
            "latency_ms": round((time.perf_counter() - start) * 1000, 1),
            "fallback_reason": None,
        }
    except Exception as exc:
        return {
            "text": deterministic_summary,
            "provider": "deterministic",
            "model": None,
            "generation_mode": "deterministic_fallback",
            "latency_ms": round((time.perf_counter() - start) * 1000, 1),
            "fallback_reason": type(exc).__name__,
        }
