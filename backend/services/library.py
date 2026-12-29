import os
import secrets
import threading
import time
from pathlib import Path

from backend.database.store import (
    Category,
    Drift,
    Duplicate,
    Experiment,
    Feedback,
    File,
    Folder,
    Model,
    Operation,
    Preference,
    Rule,
    Setting,
    connect,
    get,
    put,
    replace,
)
from backend.ml.corpus import labels
from backend.ml.drift import candidate
from backend.models.request import Decision, Request, Settings
from backend.services.extract import ocr_ready, thumbnail
from backend.services.index import (
    book,
    drop,
    duplicates,
    excluded,
    scan,
    search,
    sync_text,
    view,
)
from backend.services.rules import parse, routes, suggested, title
from backend.services.safety import (
    authorize,
    check,
    identity,
    parts,
    perform,
    recover,
    root,
    target,
    verify,
)


def records(s, cls, limit=None):
    return [
        dict(id=a.id, name=a.name, **a.data)
        for a in s.query(cls).order_by(cls.id.desc()).limit(limit)
    ]


def config(s):
    return Settings(**get(s, Setting, "config", {}))


def categories(s):
    return (
        labels
        + ["Uncategorized"]
        + [i.name for i in s.query(Category) if i.data.get("custom")]
    )


def key(fid, cat):
    return f"{fid}:{cat}"


class Library:
    def __init__(self, home):
        self.home = Path(home).resolve()
        self.db = connect(self.home)
        self.plans = {}
        self.lock = threading.RLock()
        self.progress = ("", 0)
        self.notice = ""
        with self.db.begin() as s:
            recover(s)

    def emit(self, text, n=0):
        self.progress = (text, n)

    def state(self, s):
        return dict(
            folders=[
                dict(id=f.id, path=f.path) for f in s.query(Folder).filter_by(enabled=1)
            ],
            files=[view(a) for a in book(s, 0)],
            categories=categories(s),
            rules=records(s, Rule),
            preferences=records(s, Preference),
            feedback=records(s, Feedback, 500),
            drift=records(s, Drift),
            history=records(s, Operation),
            groups=get(s, Duplicate, "current", {}).get("groups", []),
            settings=config(s).model_dump(),
            experiment=get(s, Experiment, "run"),
            notice=self.notice,
            ocr=ocr_ready(),
            semantic=(
                Path(os.getenv("DOCSORT_RESOURCES", "resources")) / "minilm"
            ).is_dir(),
        )

    def preview(self, s, f, r, cfg, only=None):
        root(f)
        intent = parse(r.text, r.sort, cfg.ollama)
        if intent.find or intent.duplicates:
            return dict(find=intent.find, duplicates=intent.duplicates)
        rows = []
        rules = records(s, Rule)
        cats = categories(s)
        pending = {d["name"] for d in records(s, Drift) if d["status"] == "pending"}
        preferences = {p["name"]: p for p in records(s, Preference)}
        reserved = set()
        done = {
            a["dst"]
            for a in records(s, Operation)
            if a["folder"] == f.id and a["status"] == "done" and not a.get("undo")
        }
        for a in book(s, f.id):
            if only is not None and a.id not in only:
                continue
            if (a.path in done or a.path.startswith("Organized/")) and not r.text:
                continue
            if int(a.mtime) / 1e9 > time.time() - intent.days * 86400 and intent.days:
                continue
            cat = a.category
            memo = key(f.id, cat)
            body = (a.path + " " + a.info["text"] + " " + cat).lower()
            if intent.match and (
                intent.match != cat
                if intent.match in cats
                else intent.match.lower() not in body
            ):
                continue
            matches = [
                rule
                for rule in rules
                if rule["folder"] == f.id
                and (
                    rule["name"] == cat
                    or (rule["name"] not in cats and rule["name"].lower() in body)
                )
            ]
            pref = preferences.get(memo, {})
            conflict = len({m["dst"] for m in matches}) > 1 and not intent.destination
            active = memo in pending
            base = intent.destination or (
                matches[0]["dst"]
                if matches
                else pref.get("dst", "Organized/" + routes.get(cat, cat))
            )
            folder = suggested(a, cat, intent, base)
            name = (
                title(a) if r.rename or intent.sort == "Rename" else Path(a.path).name
            )
            dest = "/".join(filter(None, [folder, name]))
            if dest == a.path:
                continue
            dst = target(f, dest)
            count = 1
            while dst.casefold() in reserved:
                count += 1
                p = Path(dest)
                dst = target(f, (p.parent / f"{p.stem} ({count}){p.suffix}").as_posix())
            reserved.add(dst.casefold())
            reason = (
                "Instruction"
                if intent.destination
                else "Saved rule"
                if matches
                else "Confirmed preference"
                if pref
                else a.info["model"]
            )
            if conflict:
                reason = "Conflicting rules • edit rules first"
            elif active:
                reason = "Preference change pending"
            elif a.info["issue"]:
                reason = a.info["issue"]
            elif dst != dest:
                reason += " • name conflict resolved"
            level = "Low" if active or conflict else a.info["level"]
            eligible = bool(
                matches
                and all(m["auto"] for m in matches)
                and level == "High"
                and not conflict
                and not active
                and not a.info["issue"]
                and not r.text
                and dst == dest
            )
            token = secrets.token_hex(18)
            row = dict(
                token=token,
                id=a.id,
                src=a.path,
                dst=dst,
                category=cat,
                reason=reason,
                level=level,
                score=a.info["score"],
                options=a.info["options"],
                eligible=eligible,
                conflict=conflict,
                action=r.operation,
            )
            self.plans[token] = dict(
                **row,
                folder=f.id,
                mtime=a.mtime,
                sha=a.sha,
                expires=time.time() + 1800,
                instruction=r.text,
                explicit=bool(matches or r.text or r.sort != "Category"),
            )
            rows.append(row)
        return dict(rows=rows, intent=intent.model_dump())

    def apply(self, s, f, item, cfg, automatic=False):
        plan = self.plans.pop(item.token, None)
        check(
            plan and plan["expires"] > time.time() and plan["folder"] == f.id,
            "Plan expired. Preview again.",
        )
        a = s.get(File, plan["id"])
        check(
            a
            and a.sha == plan["sha"]
            and a.path == plan["src"]
            and a.mtime == plan["mtime"],
            "Stale preview",
        )
        cat = item.category or a.category
        dst = item.dst or plan["dst"]
        check(cat in categories(s), "Select a category")
        if not item.reject:
            check(not plan["conflict"], "Resolve conflicting rules first")
            check(
                Path(dst).suffix == Path(a.path).suffix
                and not excluded(Path(dst), cfg),
                "Preserve the extension and use an included folder",
            )
            perform(s, f, a.path, dst, a.sha, a.mtime, plan["action"])
        if automatic:
            put(
                s,
                Feedback,
                key(f.id, cat),
                time=time.time(),
                src=a.path,
                predicted=a.info["predicted"],
                category=cat,
                proposed=plan["dst"],
                dst=dst,
                actual=Path(dst).parent.as_posix(),
                score=a.info["score"],
                keywords=a.info["keywords"],
                rejected=False,
                model=a.info["model"],
                instruction="Automatic · approved rule",
                explicit=True,
                automatic=True,
            )
            return
        current = key(f.id, cat)
        actual = Path(dst).parent.as_posix()
        put(
            s,
            Feedback,
            current,
            time=time.time(),
            src=a.path,
            predicted=a.info["predicted"],
            category=cat,
            proposed=plan["dst"],
            dst=dst,
            actual=actual,
            score=a.info["score"],
            keywords=a.info["keywords"],
            rejected=item.reject,
            model=a.info["model"],
            instruction=plan["instruction"],
            explicit=plan["explicit"],
        )
        if item.reject:
            return
        if cat != a.category:
            replace(s, Category, a.sha, label=cat)
            for duplicate in s.query(File).filter_by(sha=a.sha):
                duplicate.category = cat
                sync_text(s, duplicate)
        pref = get(s, Preference, current, {})
        expected = pref.get("dst", "Organized/" + routes.get(cat, cat))
        history = [
            h
            for h in records(s, Feedback, 500)
            if h["name"] == current
            and not h["rejected"]
            and not h["explicit"]
            and h["time"] > pref.get("since", 0)
            and h["actual"] != "."
        ]
        drifts = records(s, Drift)
        budget = cfg.budget - sum(d["time"] > time.time() - 86400 for d in drifts)
        proposal = candidate(history[::-1], expected, budget)
        if proposal and not any(
            d["name"] == current and d["status"] == "pending" for d in drifts
        ):
            put(
                s,
                Drift,
                current,
                time=time.time(),
                dst=proposal,
                previous=expected,
                status="pending",
            )

    def refresh(self, s, f, cfg, watch=False):
        known = {a.path for a in book(s, f.id)} if watch else set()
        changed, missed = scan(s, f, cfg, self.emit, bool(watch))
        if watch and cfg.mode == "Automatic" and changed:
            rows = self.preview(
                s, f, Request(action="preview", folder=f.id), cfg, set(changed)
            )["rows"]
            for row in rows:
                if (
                    row["eligible"]
                    and (watch is True or row["src"] in watch)
                    and row["src"] not in known
                    and not row["src"].startswith("Organized/")
                ):
                    self.apply(s, f, Decision(token=row["token"]), cfg, True)
            scan(s, f, cfg, self.emit)
        duplicates(s)
        self.notice = f"{len(changed)} indexed • {missed} skipped"

    def run(self, r, watch=False):
        with self.lock, self.db() as s:
            try:
                self.emit("Working")
                self.plans = {
                    k: v for k, v in self.plans.items() if v["expires"] > time.time()
                }
                result = self.dispatch(s, r, watch)
                s.commit()
                return result or {}
            finally:
                self.emit("")

    def dispatch(self, s, r, watch):
        act = r.action
        cfg = config(s)
        f = s.get(Folder, r.folder) if r.folder else None
        if act == "state":
            return self.state(s)
        if act in ("scan", "revoke", "preview", "apply", "rule"):
            check(f and f.enabled, "Select an authorized folder")
        if act == "add":
            p = authorize(r.text, self.home)
            for a in s.query(Folder).filter_by(enabled=1):
                check(
                    not (p.is_relative_to(a.path) or Path(a.path).is_relative_to(p)),
                    "This folder overlaps an authorized folder",
                )
            f = s.query(Folder).filter_by(path=str(p)).first() or Folder(
                path=str(p), profile=1
            )
            f.identity = identity(p)
            f.enabled = 1
            s.add(f)
            s.flush()
            self.refresh(s, f, cfg)
            return dict(folder=f.id)
        if act == "scan":
            self.refresh(s, f, cfg, watch)
        if act == "preview":
            return self.preview(s, f, r, cfg)
        if act == "apply":
            root(f)
            errors = []
            for i, item in enumerate(r.items):
                self.emit("Applying plan", int((i + 1) * 100 / len(r.items)))
                try:
                    self.apply(s, f, item, cfg)
                    s.commit()
                except (ValueError, OSError) as exc:
                    s.rollback()
                    errors.append(
                        str(exc) if isinstance(exc, ValueError) else exc.strerror
                    )
            self.refresh(s, f, cfg)
            return dict(errors=errors)
        if act == "undo":
            op = s.get(Operation, r.id)
            check(
                op
                and op.data["status"] == "done"
                and op.data["dst"]
                and not op.data.get("undo"),
                "Undo unavailable",
            )
            d = op.data
            f = s.get(Folder, d["folder"])
            copy = op.name == "copy"
            perform(
                s,
                f,
                d["dst"],
                None if copy else d["src"],
                d["sha"],
                d["mtime"],
                "trash" if copy else "move",
                op.id,
            )
            self.refresh(s, f, cfg)
        if act in ("open", "reveal", "inspect", "trash"):
            a = s.get(File, r.id)
            check(a, "Rescan this folder")
            f = s.get(Folder, a.folder)
            p = verify(f, a.path, a.sha, a.mtime)
            if act == "inspect":
                return dict(text=a.info["text"], sha=a.sha, thumbnail=thumbnail(p))
            if act == "trash":
                check(r.text == a.sha, "Confirm the current file")
                perform(s, f, a.path, None, a.sha, a.mtime, "trash")
                self.refresh(s, f, cfg)
            else:
                return dict(path=str(p))
        if act == "search":
            return dict(results=search(s, r.folder, r.text))
        if act in ("clearIndex", "revoke"):
            if act == "revoke":
                root_id = r.folder
                check(f, "Select folder")
                f.enabled = 0
                s.query(Rule).filter(
                    Rule.data["folder"].as_integer() == root_id
                ).delete(synchronize_session=False)
            for a in book(s, r.folder if act == "revoke" else 0):
                drop(s, a)
            s.flush()
            duplicates(s)
            self.plans.clear()
        if act == "clearFeedback":
            for cls in [Feedback, Drift, Preference]:
                s.query(cls).delete()
            for a in s.query(Category):
                if not a.data.get("custom"):
                    s.delete(a)
            for a in book(s, 0):
                a.category = a.info["predicted"]
                sync_text(s, a)
            self.plans.clear()
        if act == "settings":
            check(r.settings, "Missing settings")
            replace(s, Setting, "config", **r.settings.model_dump())
            self.plans.clear()
            for folder in s.query(Folder).filter_by(enabled=1):
                for file in book(s, folder.id):
                    if excluded(Path(file.path), r.settings):
                        drop(s, file)
            s.flush()
            duplicates(s)
        if act == "category":
            check(
                len(parts(r.text)) == 1 and r.text not in categories(s),
                "Use a new category name",
            )
            put(s, Category, r.text, custom=True)
        if act == "rule":
            root(f)
            parts(r.value)
            check(r.text.strip(), "Enter category or keyword")
            if r.id:
                old = s.get(Rule, r.id)
                check(old and old.data["folder"] == f.id, "Select original folder")
                s.delete(old)
            put(s, Rule, r.text.strip(), folder=f.id, dst=r.value, auto=r.auto)
            self.plans.clear()
        if act == "remove":
            rule = s.get(Rule, r.id)
            check(rule, "Unknown rule")
            s.delete(rule)
            self.plans.clear()
        if act == "drift":
            d = s.get(Drift, r.id)
            check(d and d.data["status"] == "pending", "Already resolved")
            d.data = {**d.data, "status": "Permanent" if r.auto else "Temporary"}
            replace(
                s,
                Preference,
                d.name,
                dst=d.data["dst" if r.auto else "previous"],
                since=time.time(),
            )
            self.plans.clear()
        if act == "research":
            from research.run import run

            self.emit("Evaluating models", 25)
            result = run(
                self.home / "results",
                r.seed,
                r.budget,
                r.auto,
                cfg.model != "Lightweight",
            )
            put(s, Experiment, "run", **result)
            for model in result["models"]:
                replace(s, Model, model["model"], **model)
        if act == "export":
            return dict(path=str(self.home / "results"))
