import datetime
import re
from pathlib import Path
from typing import Literal

from backend.models.request import Strict
from backend.services.safety import check, parts

routes = {
    "Academic notes": "Academics",
    "Certificates": "Career/Certifications",
    "Resumes": "Career/Resumes",
    "Research papers": "Research",
    "Bills and receipts": "Finance/Bills",
    "Financial documents": "Finance",
}


def subject(text, keywords):
    for name, pattern in [
        ("DBMS", "dbms|database"),
        ("Operating Systems", "operating systems"),
        ("Machine Learning", "machine learning"),
        ("AI", "artificial intelligence"),
        ("Java", "java"),
        ("Mathematics", "calculus|math"),
        ("Python", "python"),
        ("Networks", "networks"),
    ]:
        if re.search(pattern, text, re.I):
            return name
    return keywords[0].title() if keywords else "General"


class Intent(Strict):
    match: str = ""
    destination: str = ""
    sort: Literal["Category", "Subject", "Type", "Year", "Rename"] = "Category"
    days: int = 0
    find: str = ""
    duplicates: bool = False


def parse(text, sort, ollama=""):
    t = text.lower().strip().rstrip(".")
    intent = Intent(sort=sort)
    if not t:
        return intent
    if t.startswith(("find", "search", "show")):
        intent.duplicates = "duplicate" in t
        intent.find = re.sub(
            r"\b(find|search|show|all|duplicates?|related to|my|for)\b", " ", t
        ).strip()
        return intent
    if "modified" in t:
        days = re.search(r"(\d+|seven|one|two|three|fourteen|thirty) days?", t)
        check(days, "Specify how many days to exclude")
        n = days[1]
        intent.days = (
            int(n)
            if n.isdigit()
            else dict(seven=7, one=1, two=2, three=3, fourteen=14, thirty=30)[n]
        )
        check(intent.days > 0, "Enter a positive day count")
        t = t.split("do not")[0].strip(" ,.")
    if not t:
        return intent
    check(
        not re.search(
            r"\b(delete|remove|except|never|not|ignore|exclude|skip|without)\b", t
        ),
        "Use Settings for exclusions or simplify the instruction",
    )
    if ollama:
        import httpx

        response = httpx.post(
            "http://127.0.0.1:11434/api/generate",
            json={
                "model": ollama,
                "prompt": "Extract one folder organization rule. Destination must be relative. "
                + text,
                "format": Intent.model_json_schema(),
                "stream": False,
            },
            timeout=45,
            trust_env=False,
        )
        result = Intent.model_validate_json(
            response.raise_for_status().json()["response"]
        )
        if result.destination:
            parts(result.destination)
        result.days = max(intent.days, result.days)
        return result
    check(
        t.startswith(
            (
                "organize",
                "organise",
                "separate",
                "move",
                "keep",
                "sort",
                "rename",
                "group",
            )
        ),
        "Try “Move internship documents into Career”",
    )
    m = re.search(
        r"\b(?:into|to) (?:my )?(.+?)(?: folder)?$", text.strip().rstrip("."), re.I
    )
    if m and "according to" not in t and "separate folder" not in t:
        intent.destination = m[1]
        parts(m[1])
    for k, v in [
        ("year", "Year"),
        ("subject", "Subject"),
        ("type", "Type"),
        ("rename", "Rename"),
    ]:
        if k in t:
            intent.sort = v
    for k, v in [
        ("certificate", "Certificates"),
        ("resume", "Resumes"),
        ("notes", "Academic notes"),
        ("personal", "Personal documents"),
        ("research", "Research papers"),
        ("internship", "internship"),
        ("medical", "Medical documents"),
        ("bill", "Bills and receipts"),
        ("image", "Images"),
    ]:
        if k in t:
            intent.match = v
            break
    if not intent.match:
        head = re.split(r" into | according | by | to ", t)[0]
        intent.match = re.sub(
            r"\b(organize|organise|separate|move|keep|sort|rename|group|all|my|downloads|desktop|documents?|files?|folder|the|this|please)\b",
            " ",
            head,
        ).strip()
    return intent


def suggested(file, category, intent, base):
    p = Path(file.path)
    info = file.info
    year = (
        info["dates"][0][:4]
        if info["dates"]
        else str(datetime.datetime.fromtimestamp(int(file.mtime) / 1e9).year)
    )
    if intent.sort == "Year":
        base += "/" + year
    if intent.sort == "Subject":
        base += "/" + subject(info["text"], info["keywords"])
    if intent.sort == "Type":
        base = "Organized/" + (p.suffix[1:].upper() or "Other")
    if intent.sort == "Rename":
        base = "" if p.parent == Path(".") else p.parent.as_posix()
    return base


def title(file):
    data = file.info
    stem = re.sub(r"[^\w-]+", "_", data["title"]).strip("_")[:75]
    if not stem:
        return Path(file.path).name
    if data["dates"] and data["dates"][0][:4] not in stem:
        stem += "_" + data["dates"][0][:4]
    return stem + Path(file.path).suffix
