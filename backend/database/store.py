from pathlib import Path

from sqlalchemy import (
    JSON,
    UniqueConstraint,
    create_engine,
    event,
)
from sqlalchemy import Column as C
from sqlalchemy import ForeignKey as FK
from sqlalchemy import Integer as I
from sqlalchemy import String as S
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()


def key():
    return C(I, primary_key=True)


def ref(table):
    return C(I, FK(table + ".id"), index=True)


class Profile(Base):
    __tablename__ = "profiles"
    id = key()
    name = C(S, unique=True)


class Folder(Base):
    __tablename__ = "folders"
    id = key()
    profile = ref("profiles")
    path = C(S, unique=True)
    identity = C(S)
    enabled = C(I)


class File(Base):
    __tablename__ = "files"
    __table_args__ = (
        UniqueConstraint("folder", "path"),
        {"sqlite_autoincrement": True},
    )
    id = key()
    folder = ref("folders")
    path = C(S)
    size = C(I)
    mtime = C(S)
    sha = C(S, index=True)
    category = C(S, index=True)
    info = C(JSON)


class Record:
    id = key()
    profile = ref("profiles")
    name = C(S, index=True)
    data = C(JSON)


def record(name):
    return type(name, (Record, Base), {"__tablename__": name})


(
    Rule,
    Preference,
    Feedback,
    Drift,
    Operation,
    Setting,
    Model,
    Experiment,
    Category,
    Duplicate,
    Semantic,
    Classification,
    Metadata,
) = map(
    record,
    "rules preferences feedback drift operations settings model_versions experiments categories duplicate_groups semantic_index classifications document_metadata".split(),
)
for cls in (Metadata, Semantic, Classification):
    cls.file_id = C(I, FK("files.id", ondelete="CASCADE"))


def connect(home):
    home = Path(home)
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    engine = create_engine("sqlite:///" + str(home / "index.sqlite"))

    @event.listens_for(engine, "connect")
    def configure(db, _):
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=8000")

    Base.metadata.create_all(engine)
    with engine.begin() as c:
        if c.exec_driver_sql("pragma quick_check").scalar() != "ok":
            raise RuntimeError("Index damaged. Restore a backup.")
        from backend.database.migrations import upgrade

        upgrade(c)
    Sessions = sessionmaker(engine, expire_on_commit=False)
    with Sessions.begin() as s:
        if not s.get(Profile, 1):
            s.add(Profile(id=1, name=home.name))
    return Sessions


def put(s, cls, name, **data):
    row = cls(profile=1, name=str(name), data=data)
    if cls in (Metadata, Semantic, Classification):
        row.file_id = int(name)
    s.add(row)
    s.flush()
    return row


def get(s, cls, name, default=None):
    row = s.query(cls).filter_by(name=str(name)).order_by(cls.id.desc()).first()
    return row.data if row else default


def replace(s, cls, name, **data):
    s.query(cls).filter_by(name=str(name)).delete()
    return put(s, cls, name, **data)
