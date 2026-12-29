import hashlib
import os
import re
import shutil
import time
from pathlib import Path

from backend.database.store import Folder, Operation, put


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def identity(p):
    st = p.stat()
    return f"{st.st_dev}:{st.st_ino}"


def plain(p):
    return not (p.is_symlink() or p.is_junction())


def authorize(path, home):
    p = Path(path)
    check(
        p.is_absolute() and p.is_dir() and plain(p) and p.parent != p,
        "Choose a real subfolder",
    )
    p = p.resolve(strict=True)
    check(
        not (home.is_relative_to(p) or p.is_relative_to(home)),
        "Choose a folder outside app data",
    )
    check(os.access(p, os.R_OK | os.X_OK), "Grant folder access in system settings")
    return p


def root(f):
    check(f and f.enabled, "Folder access revoked")
    p = Path(f.path)
    check(
        plain(p) and p.resolve(strict=True) == p and identity(p) == f.identity,
        "Folder changed. Reauthorize it.",
    )
    return p


def parts(name):
    check(isinstance(name, str) and 0 < len(name) < 900, "Invalid relative path")
    for v in name.split("/"):
        check(
            v
            and v == v.strip()
            and chr(92) not in v
            and not v.endswith(".")
            and not re.search(r'[\:*?"<>|\x00-\x1f]', v)
            and not re.fullmatch(
                r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]", v.split(".")[0], re.I
            ),
            "Unsafe path component",
        )
    return name.split("/")


def safe(f, name, create=False):
    p = base = root(f)
    bits = parts(name)
    for i, v in enumerate(bits):
        p = p / v
        check(
            plain(p) and p.resolve().is_relative_to(base), "Link or path escape blocked"
        )
        if create and i < len(bits) - 1:
            p.mkdir(exist_ok=True)
            check(plain(p) and p.resolve().is_relative_to(base), "Folder changed")
    return p


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def stamp(p):
    st = p.stat()
    return str(st.st_mtime_ns), st.st_size


def verify(f, name, sha, mtime=None):
    p = safe(f, name)
    check(
        p.is_file() and (not mtime or stamp(p)[0] == mtime) and digest(p) == sha,
        "File changed since preview. Rescan first.",
    )
    return p


def target(f, name):
    p = Path(name)
    for i in range(10000):
        candidate = (
            name if not i else (p.parent / f"{p.stem} ({i}){p.suffix}").as_posix()
        )
        if not safe(f, candidate).exists():
            return candidate
    raise ValueError("Too many name conflicts")


def perform(s, f, src, dst, sha, mtime, action, undo=None):
    p = verify(f, src, sha, mtime)
    check(os.access(p, os.W_OK) or action == "copy", "Read-only file")
    if dst:
        check(not safe(f, dst).exists(), "Destination occupied. Refresh plan.")
    op = put(
        s,
        Operation,
        action,
        folder=f.id,
        src=src,
        dst=dst,
        sha=sha,
        time=time.time(),
        status="pending",
        undo=undo,
    )
    s.commit()
    try:
        if action == "trash":
            from send2trash import send2trash

            send2trash(str(verify(f, src, sha, mtime)))
        else:
            q = safe(f, dst, True)
            if action == "copy":
                with p.open("rb") as source, q.open("xb") as out:
                    shutil.copyfileobj(source, out)
                shutil.copystat(p, q)
            else:
                os.link(p, q, follow_symlinks=False)
            verify(f, dst, sha)
            if action != "copy":
                check(p.samefile(q), "Source changed")
                verify(f, src, sha, mtime).unlink()
        op.data = {**op.data, "status": "done", "mtime": stamp(q)[0] if dst else None}
        if undo:
            old = s.get(Operation, undo)
            old.data = {**old.data, "status": "undone"}
        s.commit()
        return op.id
    except Exception:
        s.rollback()
        op.data = {**op.data, "status": "inspect"}
        s.commit()
        raise


def recover(s):
    for op in s.query(Operation):
        d = op.data
        if d["status"] != "pending":
            continue
        status = "inspect"
        try:
            f = s.get(Folder, d["folder"])
            if d["dst"] and not safe(f, d["src"]).exists():
                q = verify(f, d["dst"], d["sha"])
                status = "done"
                d = {**d, "mtime": stamp(q)[0]}
                if d.get("undo"):
                    old = s.get(Operation, d["undo"])
                    old.data = {**old.data, "status": "undone"}
        except (ValueError, OSError):
            pass
        op.data = {**d, "status": status}
