from __future__ import annotations

import asyncio

from fastapi import FastAPI

from app.config import WATCH_DIR, WATCH_EXTENSIONS, WATCH_INTERVAL, WATCH_MIN_FILE_AGE
from app.database import engine
from app.models import Base
from app.routers import ingest, reports
from app.services.folder_watcher import FolderWatcherService

app = FastAPI()

app.include_router(ingest.router)
app.include_router(reports.router)

watcher_task: asyncio.Task | None = None


@app.on_event("startup")
async def startup_event():
    global watcher_task

    # Создаём таблицы, если их ещё нет (например, в новой БД в Docker)
    Base.metadata.create_all(bind=engine)

    watcher = FolderWatcherService(
        watch_dir=WATCH_DIR,
        interval_seconds=WATCH_INTERVAL,
        min_file_age=WATCH_MIN_FILE_AGE,
        extensions=WATCH_EXTENSIONS,
    )
    app.state.folder_watcher = watcher
    watcher_task = asyncio.create_task(watcher.run_forever())
    print("[APP] folder watcher started")


@app.on_event("shutdown")
async def shutdown_event():
    watcher = getattr(app.state, "folder_watcher", None)
    if watcher:
        watcher.stop()
    if watcher_task:
        watcher_task.cancel()
