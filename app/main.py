from __future__ import annotations

import asyncio
import os

from dotenv import load_dotenv
from fastapi import FastAPI

from app.routers import ingest, reports
from app.services.ftp_watcher import FTPWatcherService

load_dotenv()

app = FastAPI()

app.include_router(ingest.router)
app.include_router(reports.router)

ftp_task = None


@app.on_event("startup")
async def startup_event():
    global ftp_task

    host = os.getenv("FTP_HOST")
    username = os.getenv("FTP_USERNAME")
    password = os.getenv("FTP_PASSWORD")
    remote_dir = os.getenv("FTP_REMOTE_DIR", "/")
    port = int(os.getenv("FTP_PORT", "21"))
    interval_seconds = int(os.getenv("FTP_POLL_INTERVAL", "60"))

    if host and username and password:
        watcher = FTPWatcherService(
            host=host,
            username=username,
            password=password,
            remote_dir=remote_dir,
            port=port,
            interval_seconds=interval_seconds,
        )
        ftp_task = asyncio.create_task(watcher.run_forever())
        app.state.ftp_watcher = watcher
        print("[APP] FTP watcher started")
    else:
        print("[APP] FTP watcher not started: FTP settings are missing")


@app.on_event("shutdown")
async def shutdown_event():
    watcher = getattr(app.state, "ftp_watcher", None)
    if watcher:
        watcher.stop()