"""Open the small SQLite store and apply local migrations atomically."""
from collections import OrderedDict
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
import threading

from runtime.errors import BusinessError

BASE = Path(__file__).resolve().parents[1]
DOMAIN = BASE / "domain"


def location():
    return Path(os.environ.get("SERVICE_DATABASE", "./data/service.sqlite3"))


def statements(path):
    buffer = []
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        buffer.append(line)
        value = "".join(buffer)
        if sqlite3.complete_statement(value):
            yield value.strip()
            buffer.clear()
    if any(line.strip() and not line.lstrip().startswith("--") for line in buffer):
        raise RuntimeError(f"Incomplete SQL in {path.name}")


def initialize(conn):
    schema = DOMAIN / "schema.sql"
    migrations = sorted((DOMAIN / "migrations").glob("*.sql"))
    layers = [("schema:domain", schema), *((f"schema:{p.name}", p) for p in migrations)]
    known = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='service_metadata'"
    ).fetchone()
    # Every applied layer is recorded by name, so a store that already carries
    # them can skip the DDL pass on each connection.
    if known:
        applied = {row[0] for row in conn.execute("SELECT name FROM service_metadata LIMIT 1000")}
        if all(key in applied for key, _ in layers):
            return False
    conn.execute("BEGIN IMMEDIATE")
    try:
        for sql in statements(BASE / "runtime" / "schema.sql"):
            conn.execute(sql)
        for key, path in layers:
            if not path.is_file() or conn.execute(
                "SELECT 1 FROM service_metadata WHERE name=?", (key,),
            ).fetchone():
                continue
            for sql in statements(path):
                conn.execute(sql)
            conn.execute("INSERT INTO service_metadata VALUES (?, 'applied')", (key,))
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    return True


def initialize_settings(conn):
    """Keep WAL durability with normal synchronization instead of a full sync per commit."""
    if conn.execute("PRAGMA synchronous").fetchone()[0] != 1:
        conn.execute("PRAGMA synchronous=NORMAL")


def connect(path=None):
    path = Path(path) if path is not None else location()
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    # Pooled handles are leased to one caller at a time, so a handle can move
    # between request threads without concurrent use.
    conn = sqlite3.connect(path, timeout=8, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA busy_timeout=8000")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA journal_mode=WAL")
        initialize(conn)
        initialize_settings(conn)
    except BaseException:
        conn.close()
        raise
    return conn


@contextmanager
def transaction(path=None, *, write=True):
    """Run one command in a transaction on a reusable connection.

    Short-lived commands otherwise pay WAL recovery and schema checks on every
    connection; the pool keeps a per-database handle. A handle is checked out to
    one caller at a time, and a handle that fails is discarded.
    """
    target = str(Path(path) if path is not None else location())
    conn = _lease(target)
    reusable = False
    try:
        conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield conn
        conn.commit()
        reusable = True
    except sqlite3.IntegrityError as error:
        conn.rollback()
        raise BusinessError("This record conflicts with persistent constraints", code="constraint") from error
    except BaseException:
        conn.rollback()
        raise
    finally:
        _release(target, conn, reusable)


_POOL = OrderedDict()
_POOL_LOCK = threading.Lock()
_POOL_TARGETS = 32


def _lease(target):
    with _POOL_LOCK:
        idle = _POOL.get(target)
        if idle:
            _POOL.move_to_end(target)
            return idle.pop()
    return connect(target)


def _release(target, conn, reusable):
    if not reusable:
        conn.close()
        return
    with _POOL_LOCK:
        idle = _POOL.setdefault(target, [])
        idle.append(conn)
        _POOL.move_to_end(target)
        while len(_POOL) > _POOL_TARGETS:
            _, stale = _POOL.popitem(last=False)
            for handle in stale:
                handle.close()
