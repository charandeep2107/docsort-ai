from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=1200)


class Settings(Strict):
    exclude: str = "node_modules, .git, .venv"
    extensions: str = "exe, app, dmg, zip, tmp, crdownload, part"
    ocr: bool = True
    mode: Literal["Manual", "Watch", "Scheduled", "Automatic"] = "Manual"
    minutes: int = Field(30, ge=1, le=1440)
    model: Literal[
        "Best validation",
        "Lightweight",
        "Logistic regression",
        "Naive Bayes",
        "Random forest",
        "XGBoost",
        "MiniLM",
    ] = "Best validation"
    ollama: str = Field("", pattern=r"^[\w.:/-]{0,70}$")
    budget: int = Field(5, ge=0, le=100)


class Decision(Strict):
    token: str
    dst: str = ""
    category: str = ""
    reject: bool = False


class Request(Strict):
    action: Literal[
        "state",
        "add",
        "scan",
        "revoke",
        "preview",
        "apply",
        "search",
        "settings",
        "rule",
        "remove",
        "drift",
        "undo",
        "trash",
        "open",
        "reveal",
        "research",
        "export",
        "clearIndex",
        "clearFeedback",
        "category",
        "inspect",
    ]
    folder: int = 0
    id: int = 0
    text: str = ""
    value: str = ""
    sort: Literal["Category", "Year", "Subject", "Type", "Rename"] = "Category"
    operation: Literal["move", "copy"] = "move"
    rename: bool = False
    auto: bool = False
    settings: Settings | None = None
    items: list[Decision] = Field(default_factory=list, max_length=10000)
    seed: int = Field(42, ge=0, le=999999)
    budget: int = Field(60, ge=1, le=119)
