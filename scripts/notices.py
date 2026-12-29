"""Collect dependency notice files without bundling executable package contents."""

import json
from importlib.metadata import distributions
from pathlib import Path

root = Path("resources")
with (root / "THIRD_PARTY.txt").open("w", encoding="utf8") as out:

    def add(path):
        if path.is_file():
            out.write(path.read_text(errors="replace") + "\n")

    for d in sorted(distributions(), key=lambda d: d.name.lower()):
        out.write(f"\n\n=== {d.name} {d.version} ===\n")
        for f in d.files or []:
            if "licenses" in f.parts or f.name.lower().startswith(
                ("license", "notice", "copying")
            ) and f.suffix.lower() in ("", ".txt", ".md", ".rst"):
                add(Path(d.locate_file(f)))
    for name, p in json.loads(Path("package-lock.json").read_text())[
        "packages"
    ].items():
        if not name:
            continue
        out.write(f"\n\n=== {name} {p.get('version')} {p.get('license', '')} ===\n")
        for f in Path(name).glob("*"):
            if f.name.lower().startswith(("license", "notice", "copying")):
                add(f)
