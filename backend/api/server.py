import asyncio
import os
import secrets
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, WebSocket
from watchdog.events import FileSystemEventHandler
from watchdog.observers.polling import PollingObserverVFS as Observer

from backend.services.index import excluded
from backend.services.library import Folder, Library, Request, config, root
from backend.services.safety import plain


def monitor(lib, stop):
    due = {}
    arrivals = {}
    observers = {}
    last = time.monotonic()

    class Events(FileSystemEventHandler):
        def __init__(self, fid, base):
            self.fid = fid
            self.base = base

        def on_any_event(self, event):
            if not event.is_directory and event.event_type in ("created", "moved"):
                path = Path(event.dest_path or event.src_path)
                arrivals.setdefault(self.fid, set()).add(
                    path.relative_to(self.base).as_posix()
                )
            if event.event_type in (
                "created",
                "moved",
                "modified",
                "deleted",
                "closed",
            ):
                due[self.fid] = time.monotonic() + 2

    try:
        while not stop.wait(0.7):
            with lib.db() as s:
                cfg = config(s)
                folders = {a.id: a for a in s.query(Folder).filter_by(enabled=1)}
            now = time.monotonic()
            watch = cfg.mode in ("Watch", "Automatic")
            for fid in list(observers):
                if fid not in folders or not watch:
                    observers.pop(fid).stop()
                    due.pop(fid, None)
            scheduled = cfg.mode == "Scheduled" and now - last >= 60 * cfg.minutes
            if scheduled:
                last = now
            for fid, f in folders.items():
                try:
                    if watch and fid not in observers:
                        base = root(f)

                        def entries(directory, base=base, folder=f):
                            if root(folder) != base or Path(
                                directory
                            ).resolve() != Path(directory):
                                return []
                            with os.scandir(directory) as it:
                                return [
                                    entry
                                    for entry in it
                                    if plain(Path(entry.path))
                                    and not excluded(
                                        Path(entry.path).relative_to(base), cfg
                                    )
                                ]

                        o = Observer(os.lstat, entries)
                        o.schedule(Events(fid, base), str(root(f)), recursive=True)
                        o.start()
                        observers[fid] = o
                    if scheduled or (watch and due.get(fid, float("inf")) <= now):
                        due.pop(fid, None)
                        lib.run(
                            Request(action="scan", folder=fid),
                            arrivals.pop(fid, set()) or {None},
                        )
                        lib.revision += 1
                except Exception:
                    lib.notice = "Monitoring failed. Check folder access."
    finally:
        for o in observers.values():
            o.stop()


def create(home, token):
    lib = Library(home)
    lib.revision = 0

    @asynccontextmanager
    async def lifespan(app):
        stop = threading.Event()
        threading.Thread(target=monitor, args=(lib, stop), daemon=True).start()
        yield
        stop.set()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    def auth(value):
        if not secrets.compare_digest(value, "Bearer " + token):
            raise HTTPException(401, "Unauthorized")

    @app.get("/health")
    def health(authorization: str = Header("")):
        auth(authorization)
        return {"ready": True}

    @app.post("/api")
    def api(r: Request, authorization: str = Header("")):
        auth(authorization)
        try:
            return lib.run(r)
        except ValueError as e:
            raise HTTPException(400, str(e)[:200])
        except OSError as e:
            raise HTTPException(409, e.strerror or "Filesystem error")
        except Exception:
            raise HTTPException(
                500,
                "Operation failed. Check available space, model settings and file access.",
            )

    @app.websocket("/progress")
    async def progress(ws: WebSocket):
        if not secrets.compare_digest(
            ws.headers.get("authorization", ""), "Bearer " + token
        ):
            return await ws.close()
        await ws.accept()
        try:
            while True:
                await ws.send_json([*lib.progress, lib.revision])
                await asyncio.sleep(0.25)
        except Exception:
            pass

    return app
