from __future__ import annotations

import asyncio

from app.database import SessionLocal
from app.models import ProcessedFTPFile
from app.services.ftp_ingest import FTPIngestService


class FTPWatcherService:
    def __init__(
        self,
        host: str,
        username: str,
        password: str,
        remote_dir: str = "/",
        port: int = 21,
        interval_seconds: int = 60,
    ):
        self.ftp_service = FTPIngestService(
            host=host,
            username=username,
            password=password,
            remote_dir=remote_dir,
            port=port,
        )
        self.interval_seconds = interval_seconds
        self._running = False

    def is_processed(self, filename: str) -> bool:
        db = SessionLocal()
        try:
            existing = db.query(ProcessedFTPFile).filter(
                ProcessedFTPFile.filename == filename
            ).first()
            return existing is not None
        finally:
            db.close()

    def mark_processed(self, filename: str) -> None:
        db = SessionLocal()
        try:
            row = ProcessedFTPFile(filename=filename)
            db.add(row)
            db.commit()
        finally:
            db.close()

    async def run_forever(self):
        self._running = True

        while self._running:
            try:
                files = self.ftp_service.ftp.list_files()
                txt_files = sorted([f for f in files if f.lower().endswith(".txt")])

                for filename in txt_files:
                    if self.is_processed(filename):
                        continue

                    print(f"[FTP WATCHER] new file detected: {filename}")

                    result = self.ftp_service.ingest_file(filename)
                    print(f"[FTP WATCHER] processed: {result}")

                    self.mark_processed(filename)

            except Exception as e:
                print(f"[FTP WATCHER][ERROR] {e}")

            await asyncio.sleep(self.interval_seconds)

    def stop(self):
        self._running = False