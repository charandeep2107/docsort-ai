import time

import pytest
from fastapi.testclient import TestClient

from backend.api.server import create
from backend.database.store import Operation
from backend.ml.drift import candidate
from backend.services.library import Library, Request
from backend.services.rules import parse
from backend.services.safety import parts


@pytest.fixture
def library(tmp_path):
    p = tmp_path / "source"
    p.mkdir()
    lib = Library(tmp_path / "db")

    def run(action, **kw):
        return lib.run(Request(action=action, folder=1, **kw))

    run("settings", settings=dict(model="Lightweight"))
    run("add", text=str(p))
    return p, run, lib


def test_scan_search_move_undo_restart(library):
    p, run, lib = library
    a = p / "one.txt"
    a.write_text("Java internship certificate of completion 2026")
    run("scan")
    assert run("search", text="java")["results"]
    row = run("preview", rename=True, sort="Year")["rows"][0]
    assert row["category"] == "Certificates" and "2026/" in row["dst"]
    assert not run("apply", items=[dict(token=row["token"])])["errors"]
    assert not a.exists() and (p / row["dst"]).exists()
    state = Library(lib.home).run(Request(action="state"))
    assert state["feedback"][0]["predicted"] == "Certificates"
    run("undo", id=state["history"][0]["id"])
    assert a.is_file() and not (p / row["dst"]).exists()
    assert len(run("state")["files"]) == 1


def test_collisions(library):
    p, run, _ = library
    for n in ("a", "b"):
        (p / (n + ".txt")).write_text("electricity bill amount due")
    run("scan")
    assert run("state")["groups"][0]["kind"] == "Exact"
    rows = run("preview", rename=True)["rows"]
    assert len({r["dst"] for r in rows}) == 2
    a = rows[0]
    q = p / a["dst"]
    q.parent.mkdir(parents=True)
    q.write_text("keep")
    assert run("apply", items=[dict(token=a["token"])])["errors"]
    assert q.read_text() == "keep"


def test_stale_and_links(library):
    p, run, _ = library
    a = p / "one.md"
    a.write_text("resume")
    (p / "link").symlink_to(p.parent, target_is_directory=True)
    run("scan")

    def token():
        return run("preview")["rows"][0]["token"]

    assert run("apply", items=[dict(token=token(), dst="link/out.md")])["errors"]
    t = token()
    a.write_text("changed")
    assert run("apply", items=[dict(token=t)])["errors"] and a.exists()


@pytest.mark.parametrize(
    "value",
    [
        "../out",
        "a\\..\\out",
        "/tmp/a",
        "x//a",
        "..",
        "C:/Users",
        "file:stream",
        "a/CON.txt",
    ],
)
def test_paths(value):
    with pytest.raises(ValueError):
        parts(value)


def test_preferences(library):
    p, run, _ = library
    for i in range(4):
        (p / f"{i}.txt").write_text("Internship certificate of completion " + str(i))
    run("scan")
    rows = run("preview")["rows"]
    run(
        "apply",
        items=[dict(token=a["token"], dst="Career/" + a["src"]) for a in rows[:3]],
    )
    state = run("state")
    assert state["drift"]
    run("drift", id=state["drift"][0]["id"], auto=True)
    assert run("preview")["rows"][0]["dst"].startswith("Career/")
    run("rule", text="Certificates", value="Explicit")
    assert run("preview")["rows"][0]["dst"].startswith("Explicit/")
    run("rule", text="Certificates", value="Other")
    assert run("preview")["rows"][0]["conflict"]


def test_drift():
    history = [dict(time=i, actual="A" if i < 10 else "B") for i in range(18)]
    assert not candidate(history[:11], "A")
    assert candidate(history, "A") == "B"
    assert not candidate(history, "A", 0)


def test_recovery(library):
    p, run, lib = library
    (p / "note.txt").write_text("study guide")
    run("scan")
    run("apply", items=[dict(token=run("preview")["rows"][0]["token"])])
    with lib.db.begin() as s:
        op = s.query(Operation).first()
        op.data = {**op.data, "status": "pending"}
    assert (
        Library(lib.home).run(Request(action="state"))["history"][0]["status"] == "done"
    )


def test_instruction():
    assert (
        parse(
            "Do not organize files modified during the last seven days.", "Category"
        ).days
        == 7
    )
    assert (
        parse(
            "Move internship documents into my Career folder.", "Category"
        ).destination
        == "Career"
    )
    assert parse("Find duplicate resumes", "Category").duplicates
    assert (
        parse("Organize college notes according to subject.", "Category").sort
        == "Subject"
    )


def test_api_monitor(tmp_path):
    p = tmp_path / "watch"
    p.mkdir()
    with TestClient(create(tmp_path / "db", "secret")) as client:
        assert client.get("/health").status_code == 401
        client.headers["Authorization"] = "Bearer secret"
        assert client.get("/health").status_code == 200

        def post(action, **kw):
            r = client.post("/api", json=dict(action=action, **kw))
            assert r.status_code == 200, r.text
            return r.json()

        assert client.post("/api", json={"action": "shell"}).status_code == 422
        post("settings", settings=dict(mode="Watch", model="Lightweight"))
        post("add", text=str(p))
        time.sleep(1.6)
        (p / "new.md").write_text("certificate")
        for _ in range(20):
            time.sleep(0.5)
            if post("state")["files"]:
                break
        assert len(post("state")["files"]) == 1
        post("revoke", folder=1)
        assert not post("state")["files"]


def test_manual_and_approved_auto(library):
    p, run, lib = library
    run("settings", settings=dict(model="Lightweight", mode="Automatic"))
    run("rule", text="Certificates", value="Career", auto=True)
    (p / "new.txt").write_text("internship certificate certificate awarded completion")
    lib.run(Request(action="scan", folder=1), True)
    assert (p / "Career/new.txt").exists()
    lib.run(Request(action="scan", folder=1), True)
    assert len(run("state")["history"]) == 1


def test_copy_and_exclude(library):
    p, run, _ = library
    (p / "keep.txt").write_text("lecture notes")
    (p / "skip.csv").write_text("bill")
    run("settings", settings=dict(model="Lightweight", extensions="csv"))
    run("scan")
    assert len(run("state")["files"]) == 1
    row = run("preview", operation="copy")["rows"][0]
    run("apply", items=[dict(token=row["token"])])
    assert (p / row["dst"]).read_bytes() == (p / "keep.txt").read_bytes()


def test_year_composes_with_explicit_rule(library):
    p, run, _ = library
    (p / "IMG_1234.txt").write_text("Java internship certificate of completion 2026")
    run("scan")
    run("rule", text="Certificates", value="Studies")
    plan = run("preview", text="Separate all certificates according to year.")
    assert plan["rows"][0]["dst"] == "Studies/2026/IMG_1234.txt"


def test_corrections_and_clear(library):
    p, run, _ = library
    (p / "candidate.txt").write_text("work experience resume")
    run("scan")
    run("category", text="Dossier")
    row = run("preview")["rows"][0]
    run(
        "apply",
        items=[dict(token=row["token"], category="Dossier", dst="Career/Person.txt")],
    )
    assert run("state")["files"][0]["category"] == "Dossier"
    assert run("search", text="Dossier")["results"]
    run("clearFeedback")
    assert run("state")["files"][0]["category"] != "Dossier"
    run("clearIndex")
    assert not run("state")["files"] and (p / "Career/Person.txt").is_file()


def test_manual_review_only_without_opt_in(library):
    p, run, lib = library
    run("settings", settings=dict(model="Lightweight", mode="Automatic"))
    run("rule", text="Certificates", value="Career")
    (p / "new.txt").write_text("internship certificate certificate awarded completion")
    lib.run(Request(action="scan", folder=1), {"new.txt"})
    assert (p / "new.txt").exists() and not run("state")["history"]


def test_scheduled_queue(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from backend.api import server
    import threading

    lib = Library(tmp_path / "db")
    lib.revision = 0
    p = tmp_path / "schedule"
    p.mkdir()
    lib.run(
        Request(
            action="settings",
            settings=dict(mode="Scheduled", minutes=1, model="Lightweight"),
        )
    )
    lib.run(Request(action="add", text=str(p)))
    (p / "new.md").write_text("project requirements")
    ticks = iter([0, 61, 62, 63, 64, 65, 66, 67, 68, 69])
    monkeypatch.setattr(server, "time", SimpleNamespace(monotonic=lambda: next(ticks)))
    stop = threading.Event()
    thread = threading.Thread(target=server.monitor, args=(lib, stop), daemon=True)
    thread.start()
    try:
        for _ in range(16):
            time.sleep(0.25)
            if lib.revision:
                break
        state = lib.run(Request(action="state"))
        assert state["files"][0]["path"] == "new.md" and not state["history"]
    finally:
        stop.set()
        thread.join(5)


def test_trash_verification_and_copy_undo(library, monkeypatch):
    import send2trash

    p, run, _ = library
    trash = p.parent / "isolated-test-trash"
    trash.mkdir()

    def recycle(path):
        from pathlib import Path

        source = Path(path)
        source.rename(trash / source.name)

    monkeypatch.setattr(send2trash, "send2trash", recycle)
    a = p / "bill.txt"
    a.write_text("electricity bill payment")
    run("scan")
    row = run("preview", operation="copy")["rows"][0]
    run("apply", items=[dict(token=row["token"])])
    run("undo", id=run("state")["history"][0]["id"])
    assert a.exists() and (trash / a.name).read_bytes() == a.read_bytes()
    with pytest.raises(ValueError):
        run("trash", id=run("state")["files"][0]["id"], text="stale")
    assert a.exists()


def test_websocket_progress(tmp_path):
    with TestClient(create(tmp_path / "db", "session")) as client:
        with client.websocket_connect(
            "/progress", headers={"authorization": "Bearer session"}
        ) as ws:
            assert ws.receive_json() == ["", 0, 0]


def test_version_and_image_groups(library):
    from PIL import Image

    p, run, _ = library
    (p / "draft.md").write_text("Project design requirements and progress version one")
    (p / "revision.md").write_text(
        "Project design requirements and progress version two"
    )
    Image.new("RGB", (96, 96), "blue").save(p / "blue.png")
    Image.new("RGB", (96, 96), "blue").save(p / "blue.jpg")
    run("settings", settings=dict(model="Lightweight", ocr=False))
    run("scan")
    groups = {d["kind"] for d in run("state")["groups"]}
    assert "Similar image" in groups and groups.intersection(
        {"Similar text", "Possible version"}
    )
