from __future__ import annotations

import asyncio
import time
from datetime import datetime
from pathlib import Path

from sqlalchemy.exc import OperationalError

from app.services.ingest import process_file_text

# Файлы, которые FTP-клиенты и прочие программы используют, пока файл ещё пишется
TEMP_SUFFIXES = (".tmp", ".part", ".partial", ".filepart", ".crdownload")


class FolderWatcherService:
    """Постоянно опрашивает папку, обрабатывает каждый новый файл и удаляет его.

    - Файл берётся в работу, только если он не менялся `min_file_age` секунд
      (чтобы не прочитать файл, который ещё дописывается).
    - После успешной обработки файл удаляется.
    - Если БД недоступна, файл остаётся на месте и обрабатывается на следующем круге.
    - Если файл не удалось обработать по другой причине, он перемещается
      в подпапку `failed/`, чтобы не обрабатываться бесконечно.
    """

    def __init__(
        self,
        watch_dir: Path,
        interval_seconds: float = 10,
        min_file_age: float = 5,
        extensions: tuple[str, ...] = (".txt",),
    ):
        self.watch_dir = Path(watch_dir)
        self.failed_dir = self.watch_dir / "failed"
        self.interval_seconds = interval_seconds
        self.min_file_age = min_file_age
        self.extensions = tuple(ext.lower() for ext in extensions)
        self._running = False

    def _pending_files(self) -> list[Path]:
        now = time.time()
        pending: list[tuple[float, Path]] = []

        for path in self.watch_dir.iterdir():
            name = path.name.lower()
            if name.startswith(".") or name.endswith(TEMP_SUFFIXES):
                continue
            if self.extensions and not name.endswith(self.extensions):
                continue
            try:
                if not path.is_file():
                    continue
                mtime = path.stat().st_mtime
            except OSError:
                continue
            if now - mtime < self.min_file_age:
                continue  # файл, возможно, ещё дописывается
            pending.append((mtime, path))

        pending.sort(key=lambda item: (item[0], item[1].name))
        return [path for _, path in pending]

    def _move_to_failed(self, path: Path) -> None:
        self.failed_dir.mkdir(exist_ok=True)
        target = self.failed_dir / path.name
        if target.exists():
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            target = self.failed_dir / f"{path.stem}_{stamp}{path.suffix}"
        path.replace(target)

    def process_once(self) -> None:
        if not self.watch_dir.is_dir():
            print(f"[WATCHER][ERROR] папка не найдена: {self.watch_dir}")
            return

        for path in self._pending_files():
            try:
                raw = path.read_bytes()
            except OSError as e:
                # файл исчез или занят другим процессом — попробуем позже
                print(f"[WATCHER] не удалось прочитать {path.name}, повтор позже: {e}")
                continue

            text = raw.decode("utf-8", errors="ignore")

            try:
                result = process_file_text(text, path.name)
            except OperationalError as e:
                print(f"[WATCHER][ERROR] БД недоступна, файлы будут обработаны позже: {e}")
                return
            except Exception as e:
                print(f"[WATCHER][ERROR] {path.name} не обработан ({e}), перемещён в failed/")
                try:
                    self._move_to_failed(path)
                except OSError as move_error:
                    print(f"[WATCHER][ERROR] не удалось переместить {path.name}: {move_error}")
                continue

            try:
                path.unlink()
            except FileNotFoundError:
                pass
            except OSError as e:
                print(f"[WATCHER][ERROR] {path.name} обработан, но не удалён: {e}")
                continue

            print(f"[WATCHER] обработан и удалён {path.name}: {result}")

    async def run_forever(self) -> None:
        self._running = True
        self.watch_dir.mkdir(parents=True, exist_ok=True)
        print(
            f"[WATCHER] слежу за папкой {self.watch_dir} "
            f"(каждые {self.interval_seconds} с, расширения: {self.extensions or 'все'})"
        )

        while self._running:
            try:
                # обработка синхронная (файлы + БД), поэтому не блокируем event loop
                await asyncio.to_thread(self.process_once)
            except Exception as e:
                print(f"[WATCHER][ERROR] {e}")

            await asyncio.sleep(self.interval_seconds)

    def stop(self) -> None:
        self._running = False
