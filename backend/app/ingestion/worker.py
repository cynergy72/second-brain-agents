"""Background worker: consumes the ingestion queue and runs the pipeline.

Runs in a dedicated thread so blocking Teradata / Ollama / file IO never stalls
the FastAPI event loop. Handles two task kinds:
- "inbox":   topic auto-classification, original filed into the library.
- "project": certain project tagging, original left in place under projects/<name>/.
"""
from __future__ import annotations

import queue
import shutil
import threading
import time
from pathlib import Path

from app.config import get_settings
from app.ingestion import events, pipeline
from app.ingestion.hashing import calculate_file_hash
from app.ingestion.parsers import SUPPORTED
from app.repositories import document_repo, ingestion_repo, project_repo

_work_queue: "queue.Queue[dict]" = queue.Queue()
_stop = threading.Event()
_thread: threading.Thread | None = None


def enqueue(path: Path) -> None:
    _work_queue.put({"kind": "inbox", "path": path})


def enqueue_project(path: Path, project_id: int) -> None:
    _work_queue.put({"kind": "project", "path": path, "project_id": project_id})


def start() -> None:
    global _thread
    if _thread and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(target=_run, name="ingestion-worker", daemon=True)
    _thread.start()


def stop() -> None:
    _stop.set()


def scan_inbox() -> None:
    s = get_settings()
    for path in sorted(s.sb_inbox.iterdir()):
        if path.is_file() and not path.name.startswith("."):
            enqueue(path)


def scan_projects() -> None:
    """Pick up files already sitting in projects/<name>/ at startup."""
    s = get_settings()
    if not s.sb_projects.exists():
        return
    for folder in sorted(s.sb_projects.iterdir()):
        if not folder.is_dir():
            continue
        pid = project_repo.get_or_create_by_folder(folder.name)
        for path in sorted(folder.rglob("*")):
            if path.is_file() and not path.name.startswith("."):
                enqueue_project(path, pid)


def _run() -> None:
    while not _stop.is_set():
        try:
            task = _work_queue.get(timeout=1.0)
        except queue.Empty:
            continue
        try:
            if task["kind"] == "project":
                _handle_project(task["path"], task["project_id"])
            else:
                _handle_inbox(task["path"])
        except Exception as exc:  # never let the worker thread die
            print(f"[worker] unexpected error: {exc}")
        finally:
            _work_queue.task_done()


def _wait_until_stable(path: Path, *, tries: int = 10, interval: float = 0.5) -> bool:
    last = -1
    for _ in range(tries):
        if not path.exists():
            return False
        size = path.stat().st_size
        if size == last and size > 0:
            return True
        last = size
        time.sleep(interval)
    return path.exists()


def _handle_inbox(inbox_path: Path) -> None:
    s = get_settings()
    if not inbox_path.exists() or inbox_path.name.startswith("."):
        return
    if not _wait_until_stable(inbox_path):
        return

    ext = inbox_path.suffix.lower()
    processing_path = pipeline._unique(s.sb_processing / inbox_path.name)
    shutil.move(str(inbox_path), str(processing_path))

    file_id = ingestion_repo.create_file(
        original_name=inbox_path.name,
        file_path=str(processing_path),
        file_extension=ext,
        file_size=processing_path.stat().st_size,
        watch_dir=str(s.sb_inbox),
        status="DETECTED",
    )
    events.publish(
        {"type": "file", "file_id": file_id, "status": "DETECTED", "name": inbox_path.name}
    )

    if ext not in SUPPORTED:
        ingestion_repo.set_status(file_id, "SKIPPED", error=f"Unsupported extension {ext}")
        ingestion_repo.log_step(file_id, "detect", "SKIPPED", ext)
        events.publish({"type": "file", "file_id": file_id, "status": "SKIPPED"})
        pipeline.move_to_failed(processing_path)
        return

    try:
        pipeline.process_file(file_id, processing_path)
    except pipeline.DuplicateFile:
        pipeline.move_to_failed(processing_path)
    except Exception as exc:
        msg = f"{type(exc).__name__}: {exc}"
        ingestion_repo.set_status(file_id, "FAILED", error=msg, completed=True)
        ingestion_repo.log_step(file_id, "error", "FAILED", msg)
        events.publish({"type": "file", "file_id": file_id, "status": "FAILED", "message": msg})
        pipeline.move_to_failed(processing_path)


def _handle_project(project_path: Path, project_id: int) -> None:
    """Ingest a project file in place — certain project tagging, no library move."""
    s = get_settings()
    if not project_path.exists() or project_path.name.startswith("."):
        return
    if not _wait_until_stable(project_path):
        return

    # Project files stay in place (rescans + edits re-see them). Compare the file's
    # current hash to the version already indexed for this path:
    #  - same hash  → unchanged, skip
    #  - different  → content updated, supersede the old document then re-ingest
    try:
        current_hash = calculate_file_hash(project_path)
        stored_rel = str(project_path.relative_to(s.sb_projects))
    except (OSError, ValueError):
        return

    existing = document_repo.get_by_stored_path(stored_rel)
    if existing:
        old_hash = ingestion_repo.hash_for_file(existing["file_id"]) if existing["file_id"] else None
        if old_hash == current_hash:
            return  # unchanged
        document_repo.delete_document(existing["document_id"])  # supersede old version

    ext = project_path.suffix.lower()
    file_id = ingestion_repo.create_file(
        original_name=project_path.name,
        file_path=str(project_path),
        file_extension=ext,
        file_size=project_path.stat().st_size,
        watch_dir=str(project_path.parent),
        status="DETECTED",
    )
    events.publish(
        {"type": "file", "file_id": file_id, "status": "DETECTED", "name": project_path.name}
    )

    if ext not in SUPPORTED:
        ingestion_repo.set_status(file_id, "SKIPPED", error=f"Unsupported extension {ext}")
        ingestion_repo.log_step(file_id, "detect", "SKIPPED", ext)
        events.publish({"type": "file", "file_id": file_id, "status": "SKIPPED"})
        return  # leave the file in place

    try:
        pipeline.process_file(file_id, project_path, project_id=project_id, in_place=True)
        project_repo.touch(project_id)
    except pipeline.DuplicateFile:
        pass  # already ingested; leave in place
    except Exception as exc:
        msg = f"{type(exc).__name__}: {exc}"
        ingestion_repo.set_status(file_id, "FAILED", error=msg, completed=True)
        ingestion_repo.log_step(file_id, "error", "FAILED", msg)
        events.publish({"type": "file", "file_id": file_id, "status": "FAILED", "message": msg})
        # leave the file in place for the user to inspect


def retry(file_id: int) -> bool:
    rec = ingestion_repo.get_file(file_id)
    if not rec or not rec.original_file_name:
        return False
    s = get_settings()
    candidate = s.sb_failed / rec.original_file_name
    if not candidate.exists():
        return False
    dest = pipeline._unique(s.sb_inbox / rec.original_file_name)
    shutil.move(str(candidate), str(dest))
    enqueue(dest)
    return True
