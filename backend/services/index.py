import os
import re
import time
from difflib import SequenceMatcher
from pathlib import Path

from sqlalchemy import text

from backend.database.store import (
    Category,
    Classification,
    Duplicate,
    File,
    Metadata,
    Semantic,
    get,
    replace,
)
from backend.ml.classify import classify, encoder, np, similarities, vectors
from backend.services.extract import extract
from backend.services.safety import digest, plain, root, safe, stamp


def book(s, fid):
    q = s.query(File)
    return q.filter_by(folder=fid).all() if fid else q.all()


def view(file, full=False):
    info = file.info.copy()
    if not full:
        for k in ("text", "vector", "image"):
            info.pop(k, None)
    return dict(
        id=file.id,
        path=file.path,
        folder=file.folder,
        size=file.size,
        mtime=file.mtime,
        category=file.category,
        **info,
    )


def sync_text(s, file):
    s.execute(text("delete from search where rowid=:id"), {"id": file.id})
    s.execute(
        text("insert into search(rowid,body) values (:id,:body)"),
        dict(
            id=file.id, body=file.path + " " + file.info["text"] + " " + file.category
        ),
    )


def drop(s, file):
    s.execute(text("delete from search where rowid=:id"), {"id": file.id})
    for cls in (Metadata, Semantic, Classification):
        s.query(cls).filter_by(name=str(file.id)).delete()
    s.delete(file)


def excluded(rel, cfg):
    names = {n.strip().casefold() for n in cfg.exclude.split(",")}
    types = {
        n.strip().lstrip(".").lower() for n in cfg.extensions.split(",") if n.strip()
    }
    return (
        any(
            n.startswith(".") or n.casefold() in names or n.lower().endswith(".app")
            for n in rel.parts
        )
        or rel.as_posix().casefold() in names
        or rel.suffix[1:].lower() in types
    )


def scan(s, f, cfg, progress, stable=False):
    base = root(f)
    old = {a.path: a for a in book(s, f.id)}
    changed = []
    skips = 0
    files = []

    def error(e):
        raise e

    for folder, dirs, names in os.walk(base, onerror=error):

        def allowed(n):
            p = Path(folder) / n
            return plain(p) and not excluded(p.relative_to(base), cfg)

        dirs[:] = [n for n in dirs if allowed(n)]
        for n in names:
            if allowed(n):
                p = Path(folder) / n
                if p.is_file():
                    files.append((p.relative_to(base).as_posix(), stamp(p)))
    if stable:
        time.sleep(1)
    for i, (name, before) in enumerate(files):
        progress(
            f"Indexing {i + 1} of {len(files)}", int(100 * (i + 1) / max(1, len(files)))
        )
        file = old.pop(name, None)
        try:
            p = safe(f, name)
            if before != stamp(p):
                skips += 1
                continue
            mtime, size = before
            if (
                file
                and (file.mtime, file.size) == before
                and file.info["config"] == [cfg.model, cfg.ocr]
            ):
                continue
            sha = digest(p)
            info = extract(p, cfg.ocr)
            if stamp(p) != before:
                skips += 1
                continue
            result = classify(p, info, cfg.model)
            emb = (
                vectors([p.name + " " + info["text"][:2400]])
                if cfg.model != "Lightweight"
                else None
            )
            correction = get(s, Category, sha, {})
            if not file:
                file = File(path=name, folder=f.id)
                s.add(file)
            file.sha = sha
            file.size = size
            file.mtime = mtime
            file.category = correction.get("label", result["predicted"])
            file.info = {
                **info,
                **result,
                "vector": emb[0].tolist() if emb is not None else None,
                "config": [cfg.model, cfg.ocr],
            }
            s.flush()
            changed.append(file.id)
            replace(
                s,
                Metadata,
                file.id,
                title=info["title"],
                language=info["language"],
                dates=info["dates"],
            )
            replace(s, Classification, file.id, **result)
            replace(
                s,
                Semantic,
                file.id,
                model="MiniLM" if emb is not None else "TF-IDF",
                sha=sha,
            )
            sync_text(s, file)
        except (ValueError, OSError):
            skips += 1
    for a in old.values():
        drop(s, a)
    s.flush()
    return changed, skips


def duplicates(s):
    files = book(s, 0)
    groups = {}
    unique = []
    found = []
    for a in files:
        groups.setdefault(a.sha, []).append(a)

    def add(kind, group):
        found.append(
            dict(
                kind=kind,
                ids=[a.id for a in group],
                saving=sum(a.size for a in group[1:]) if kind == "Exact" else 0,
            )
        )

    for group in groups.values():
        unique.append(group[0])
        if len(group) > 1:
            add("Exact", group)
    # Convert each vector at most once. Avoid allocating a full pairwise matrix.
    embedded = any(a.info["vector"] for a in unique)
    matrix = (
        np.asarray([a.info["vector"] or [0.0] * 384 for a in unique], dtype="float32")
        if embedded
        else None
    )
    for i, a in enumerate(unique):
        similarity = matrix[:i] @ matrix[i] if embedded else None
        for j, b in enumerate(unique[:i]):
            x, y = a.info, b.info
            if (
                x["image"]
                and y["image"]
                and (int(x["image"], 16) ^ int(y["image"], 16)).bit_count() <= 5
            ):
                add("Similar image", [b, a])
                continue
            if not x["text"] or not y["text"]:
                continue
            if embedded and similarity[j] > 0.86:
                kind = "Semantic"
            elif (
                len(unique) < 500
                and SequenceMatcher(None, x["text"][:1500], y["text"][:1500]).ratio()
                > 0.78
            ):
                kind = "Similar text"
            else:
                continue
            if (
                a.mtime != b.mtime
                and SequenceMatcher(None, x["text"][:1000], y["text"][:1000]).ratio()
                > 0.68
            ):
                kind = "Possible version"
            add(kind, [b, a])
    replace(s, Duplicate, "current", groups=found)


def search(s, fid, q):
    files = book(s, fid)
    if not files or not q.strip():
        return []
    tokens = re.findall(r"\w+", q)[:15]
    match = " OR ".join('"' + k + '"*' for k in tokens)
    hits = (
        {
            r[0]
            for r in s.execute(
                text("select rowid from search where search match :q"), dict(q=match)
            )
        }
        if match
        else set()
    )
    emb = (
        np.array([a.info["vector"] for a in files], dtype="float32")
        if all(a.info["vector"] for a in files) and encoder() is not None
        else None
    )
    values = similarities(q, [a.path + " " + a.info["text"][:3500] for a in files], emb)
    out = []
    for file, v in zip(files, values):
        body = file.info["text"]
        i = min(
            [body.lower().find(t.lower()) for t in tokens if t.lower() in body.lower()]
            or [0]
        )
        hit = file.id in hits
        if hit or v > 0.17:
            out.append(
                dict(
                    id=file.id,
                    snippet=body[max(i - 60, 0) : i + 200],
                    reason=("Keyword + " if hit else "")
                    + ("MiniLM" if emb is not None else "TF-IDF"),
                    rank=float(v) + 0.3 * hit,
                )
            )
    return sorted(out, key=lambda a: -a["rank"])[:200]
