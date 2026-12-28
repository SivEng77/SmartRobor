"""Verify authorized UI decisions against a disposable directory copy."""

import os
import secrets
import shutil
import socket
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright

import src.directory as directory
from api.main import app

with tempfile.TemporaryDirectory(dir=directory.ROOT / ".workbook") as folder:
    token = secrets.token_hex(24)
    os.environ["SMARTROBOR_REVIEW_TOKEN"] = token
    os.environ.pop("SMARTROBOR_TOKEN", None)
    directory.DB = Path(shutil.copyfile(directory.DB, Path(folder) / "test.sqlite"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                time.sleep(0.05)
            with sync_playwright() as engine:
                browser = engine.chromium.launch(channel="chrome", headless=True)
                page = browser.new_page()
                page.set_default_timeout(8000)
                page.goto(
                    f"http://127.0.0.1:{port}/ui#matching", wait_until="networkidle"
                )
                page.fill("#directory input[type=password]", token)
                page.on("pageerror", lambda err: print(err))
                with page.expect_response("**/matches?page=1") as resp:
                    page.click("[data-act=load]")
                assert resp.value.status == 200
                for decision in ("VERIFIED_MATCH", "MANUAL_REVIEW", "REJECTED"):
                    with page.expect_response("**/matches/review") as response:
                        page.locator('[data-act^="' + decision + '|"]').first.click()
                    assert response.value.status == 200
                    page.locator(".output section > h3").first.get_by_text(
                        decision, exact=False
                    ).or_(
                        page.locator(".output section > h3").first.filter(
                            has_text=decision
                        )
                    ).first.wait_for()
                browser.close()
            with directory.connect() as c:
                assert c.execute("select count(*) from reviews").fetchone()[0] >= 3
            print("Isolated approval, uncertain and rejection UI passed")
        finally:
            server.should_exit = True
            thread.join(10)

