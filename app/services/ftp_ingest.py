from __future__ import annotations

from app.services.ftp_client import FTPService
from app.services.ingest import process_file_text


class FTPIngestService:
    def __init__(
        self,
        host: str,
        username: str,
        password: str,
        remote_dir: str = "/",
        port: int = 21,
    ):
        self.ftp = FTPService(
            host=host,
            username=username,
            password=password,
            remote_dir=remote_dir,
            port=port,
        )

    def ingest_file(self, filename: str) -> dict:
        text = self.ftp.read_file_text(filename)
        return process_file_text(text, filename)

    def ingest_files(self, filenames: list[str]) -> dict:
        results = []
        total_saved = 0
        total_errors = 0
        total_messages = 0

        for filename in filenames:
            result = self.ingest_file(filename)
            results.append(result)
            total_saved += result["saved_count"]
            total_errors += result["error_count"]
            total_messages += result["messages_found"]

        return {
            "processed_files": results,
            "total_files": len(filenames),
            "total_messages": total_messages,
            "total_saved": total_saved,
            "total_errors": total_errors,
        }

    def ingest_latest_two_txt_files(self) -> dict:
        files = self.ftp.list_files()
        txt_files = [f for f in files if f.lower().endswith(".txt")]

        if len(txt_files) < 2:
            raise ValueError("На FTP найдено меньше 2 txt-файлов")

        latest_two = txt_files[-2:]
        return self.ingest_files(latest_two)

    def ingest_pair_by_prefix(self, prefix: str) -> dict:
        files = self.ftp.list_files()
        pair = [f for f in files if f.startswith(f"{prefix}_") and f.lower().endswith(".txt")]
        pair.sort()

        if not pair:
            raise ValueError(f"Файлы с префиксом {prefix}_ не найдены")
        if len(pair) < 2:
            raise ValueError(f"Для префикса {prefix} найдено меньше 2 файлов")

        return self.ingest_files(pair[:2])