"""watchdog observer that enqueues new inbox files."""
from __future__ import annotations

from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from app.config import get_settings
from app.ingestion import worker
from app.repositories import project_repo


class _InboxHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory:
            self._enqueue(event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self._enqueue(event.dest_path)

    @staticmethod
    def _enqueue(src_path: str) -> None:
        path = Path(src_path)
        if path.name.startswith("."):
            return
        worker.enqueue(path)


class _ProjectsHandler(FileSystemEventHandler):
    """Files dropped under projects/<folder>/ are tagged to that project."""

    def on_created(self, event):
        if not event.is_directory:
            self._enqueue(event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self._enqueue(event.dest_path)

    def on_modified(self, event):
        # content updates → re-ingest (supersede handled in the worker via hash compare)
        if not event.is_directory:
            self._enqueue(event.src_path)

    @staticmethod
    def _enqueue(src_path: str) -> None:
        path = Path(src_path)
        if path.name.startswith("."):
            return
        s = get_settings()
        try:
            rel = path.relative_to(s.sb_projects)
        except ValueError:
            return
        if len(rel.parts) < 2:  # must live inside a project folder, not the root
            return
        folder = rel.parts[0]
        pid = project_repo.get_or_create_by_folder(folder)
        worker.enqueue_project(path, pid)


class InboxWatcher:
    def __init__(self) -> None:
        self._observer = Observer()

    def start(self) -> None:
        s = get_settings()
        self._observer.schedule(_InboxHandler(), str(s.sb_inbox), recursive=False)
        self._observer.schedule(_ProjectsHandler(), str(s.sb_projects), recursive=True)
        self._observer.start()

    def stop(self) -> None:
        self._observer.stop()
        self._observer.join(timeout=5)
