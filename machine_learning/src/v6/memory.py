"""Single-worker development store. Only an issued capability or signed gateway grants access."""

import asyncio
import contextlib
import copy
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import Protocol

from fastapi import HTTPException, Request, Response

from .engine import financial


class Repository(Protocol):
    def load(self, key: str) -> dict: ...
    def save(self, key: str, state: dict) -> None: ...


class SQLite:
    def __init__(self, path):
        self.path = path
        self._lock = threading.RLock()
        self._initialized_paths: set[str] = set()

    def db(self):
        p = Path(self.path)
        p.parent.mkdir(parents=True, exist_ok=True)
        resolved = str(p.resolve())
        c = sqlite3.connect(self.path, timeout=30.0)
        c.execute("pragma busy_timeout=30000")
        c.execute("pragma secure_delete=on")
        if resolved not in self._initialized_paths or not p.exists():
            c.execute("pragma journal_mode=WAL")
            c.execute(
                "create table if not exists memory(owner text primary key,payload text not null)"
            )
            c.commit()
            self._initialized_paths.add(resolved)
        return c

    def load(self, key):
        with self._lock:
            if not Path(self.path).exists():
                return {}
            with contextlib.closing(self.db()) as c:
                row = c.execute(
                    "select payload from memory where owner=?", (key,)
                ).fetchone()
                return json.loads(row[0]) if row else {}

    def save(self, key, state):
        with self._lock:
            if not state and not Path(self.path).exists():
                return
            with contextlib.closing(self.db()) as c:
                with c:
                    if state:
                        c.execute(
                            "insert into memory values (?,?) on conflict(owner) do update set payload=excluded.payload",
                            (key, json.dumps(state)),
                        )
                    else:
                        c.execute("delete from memory where owner=?", (key,))


store: Repository = SQLite(
    os.getenv("V6_DB", str(Path(".workbook") / "smartrobor-v6.sqlite"))
)
sessions = {}
_sessions_lock = threading.Lock()
locks = [threading.Lock() for _ in range(64)]


async def _acquire_lock(lock: threading.Lock) -> None:
    """Acquire a thread-safe bucket lock without blocking the event loop or binding to a loop."""
    if lock.acquire(blocking=False):
        return
    while True:
        fut = asyncio.ensure_future(asyncio.to_thread(lock.acquire, True, 0.05))
        try:
            if await asyncio.shield(fut):
                return
        except asyncio.CancelledError:
            def _release_if_acquired(done_fut):
                if not done_fut.cancelled() and not done_fut.exception() and done_fut.result():
                    lock.release()

            fut.add_done_callback(_release_if_acquired)
            raise


def attach_session_cookie(request: Request, response: Response) -> None:
    """Attach the sr6 session cookie once when the session dependency minted or loaded a token."""
    if hasattr(request.state, "v6_token") and not any(
        v.lstrip().startswith("sr6=") for v in response.headers.getlist("set-cookie")
    ):
        response.set_cookie(
            "sr6",
            request.state.v6_token,
            max_age=2592000 if getattr(request.state, "v6_persist", False) else None,
            httponly=True,
            samesite="strict",
            secure=request.url.scheme == "https",
            path="/api",
        )


async def session(request: Request, response: Response):
    gateway = request.headers.get("x-v6-identity")
    token = request.cookies.get("sr6")
    if gateway:
        secret = os.getenv("V6_GATEWAY_SECRET", "")
        subject, _, suffix = gateway.partition(".")
        expiry, _, sig = suffix.partition(".")
        expected = hmac.digest(
            secret.encode(), f"{subject}.{expiry}".encode(), "sha256"
        ).hex()
        if (
            len(secret) < 32
            or not subject
            or not expiry.isascii()
            or not expiry.isdigit()
            or len(expiry) > 12
            or not time.time() < int(expiry) <= time.time() + 300
            or not secrets.compare_digest(
                expected, sig.encode().hex() if not sig.isascii() else sig
            )
        ):
            raise HTTPException(401, "Invalid identity")
        token = "spring:" + subject
    elif token:
        if len(token) != 64 or any(c not in "0123456789abcdef" for c in token):
            raise HTTPException(401, "Invalid session")
    else:
        token = secrets.token_hex(32)
    key = hashlib.sha256(token.encode()).hexdigest()
    bucket_lock = locks[int(key[:2], 16) % len(locks)]
    await _acquire_lock(bucket_lock)
    try:
        now = time.time()
        with _sessions_lock:
            for k in list(sessions):
                if sessions[k][0] < now:
                    sessions.pop(k, None)
            cached = copy.deepcopy(sessions[key][1]) if key in sessions else None
        state = cached if cached is not None else store.load(key)
        yield state
        if not gateway:
            request.state.v6_persist = state.get("remember", False)
            request.state.v6_token = token
            response.set_cookie(
                "sr6",
                token,
                httponly=True,
                samesite="strict",
                secure=request.url.scheme == "https",
                path="/api",
                max_age=2592000 if state.get("remember") else None,
            )
        safe = {}
        if state.get("remember"):
            safe = (
                state
                if state.get("financial_consent")
                else dict(
                    remember=True,
                    profile={
                        k: v
                        for k, v in state.get("profile", {}).items()
                        if k not in financial + ["exchange_rate"]
                        and k
                        not in {
                            "goals",
                            "training",
                            "schedule",
                            "complexity",
                            "district",
                            "commune",
                            "latitude",
                            "longitude",
                        }
                    },
                    bookmarks=state.get("bookmarks", []),
                )
            )
        if safe and not state.get("financial_consent"):
            for name in (
                "skills",
                "interests",
                "equipment",
                "preferred_categories",
                "excluded_categories",
            ):
                if name in safe["profile"]:
                    safe["profile"][name] = [
                        v for v in safe["profile"][name] if v.replace("_", "").isalpha()
                    ]
        store.save(key, safe)
        with _sessions_lock:
            sessions[key] = (time.time() + 3600, state)
    finally:
        bucket_lock.release()
