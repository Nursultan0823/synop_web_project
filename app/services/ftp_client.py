from __future__ import annotations

from ftplib import FTP
from io import BytesIO


class FTPService:
    def __init__(
        self,
        host: str,
        username: str,
        password: str,
        remote_dir: str = "/",
        port: int = 21,
    ):
        self.host = host
        self.username = username
        self.password = password
        self.remote_dir = remote_dir
        self.port = port

    def _connect(self) -> FTP:
        ftp = FTP()
        ftp.connect(self.host, self.port, timeout=60)
        ftp.login(self.username, self.password)
        ftp.cwd(self.remote_dir)
        return ftp

    def list_files(self) -> list[str]:
        ftp = self._connect()
        try:
            files = ftp.nlst()
            files.sort()
            return files
        finally:
            ftp.quit()

    def read_file_text(self, filename: str, encoding: str = "utf-8") -> str:
        ftp = self._connect()
        try:
            buffer = BytesIO()
            ftp.retrbinary(f"RETR {filename}", buffer.write)
            return buffer.getvalue().decode(encoding, errors="ignore")
        finally:
            ftp.quit()