"""One-time opt-in R5.37 import. Read a known, device-specific journal only."""

import sqlite3
import time
from contextlib import closing
from hashlib import sha256

from .localthings_energy_power import MAX_ENERGY, SENTINEL, number, valid_timestamp


def _previous_import(journal, filename):
    """Report durable import receipts when the legacy source is absent."""
    if not journal.path.is_file():
        return {"result": "not_found"}
    if journal.path.is_symlink() or journal.path.parent.is_symlink():
        raise ValueError("unexpected journal link")
    with closing(sqlite3.connect(
        journal.path.resolve().as_uri() + "?mode=ro", uri=True, timeout=3
    )) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        table = db.execute(
            "SELECT type FROM sqlite_master WHERE name='import_log'"
        ).fetchone()
        if table is None:
            return {"result": "not_found"}
        if table != ("table",):
            raise ValueError("invalid import log")
        rows = db.execute(
            "SELECT source,imported,skipped,matched FROM import_log"
        ).fetchall()
    if not rows:
        return {"result": "not_found"}
    for source, imported, skipped, matched in rows:
        if (
            not isinstance(source, str)
            or len(source) != 72
            or not source.endswith(".sqlite3")
            or any(ch not in "0123456789abcdef" for ch in source[:64])
            or any(type(n) is not int or n < 0 for n in (imported, skipped, matched))
        ):
            raise ValueError("invalid import receipt")
    same = next((row for row in rows if row[0] == filename), None)
    if same is not None:
        return {
            "result": "complete",
            "imported": same[1],
            "skipped": same[2],
            "matched": same[3],
            "source_available": False,
        }
    return {
        "result": "previous_import_complete",
        "imported": sum(row[1] for row in rows),
        "skipped": sum(row[2] for row in rows),
        "matched": sum(row[3] for row in rows),
        "prior_sources": len(rows),
        "source_available": False,
    }


def migrate(journal, source_id):
    root = journal.path.parent.parent / ".storage" / "spidy_localthings_raw_energy"
    filename = sha256(source_id.encode()).hexdigest() + ".sqlite3"
    path = root / filename
    if root.is_symlink() or root.parent.is_symlink() or path.is_symlink():
        raise ValueError("unexpected link")
    if not path.is_file():
        return _previous_import(journal, filename)
    now = int(time.time())
    with closing(sqlite3.connect(journal.path)) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS import_log(source TEXT PRIMARY KEY, imported INTEGER, skipped INTEGER, matched INTEGER)"
        )
        done = db.execute(
            "SELECT imported,skipped,matched FROM import_log WHERE source=?",
            (filename,),
        ).fetchone()
        if done:
            return {
                "result": "complete",
                "imported": done[0],
                "skipped": done[1],
                "matched": done[2],
            }
        with closing(
            sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=3)
        ) as src:
            src.execute("PRAGMA query_only=ON")
            src.execute("PRAGMA trusted_schema=OFF")
            src.execute("BEGIN")
            if src.execute("PRAGMA quick_check").fetchall() != [("ok",)] or src.execute(
                "PRAGMA user_version"
            ).fetchone() != (1,):
                raise ValueError("source integrity or version")
            if src.execute(
                "SELECT type FROM sqlite_master WHERE name='raw_measurements'"
            ).fetchone() != ("table",):
                raise ValueError("missing source table")
            if src.execute(
                "SELECT 1 FROM raw_measurements WHERE device IS NOT ? LIMIT 1",
                (source_id,),
            ).fetchone():
                raise ValueError("different source")
            imported = matched = skipped = 0
            rows = src.execute(
                "SELECT measured_ts,received_ts,wh,conflicted FROM raw_measurements WHERE device=? ORDER BY measured_ts",
                (source_id,),
            )
            for t, r, raw, conflict in rows:
                wh = number(raw)
                if (
                    conflict != 0
                    or not valid_timestamp(t)
                    or not valid_timestamp(r)
                    or not t <= r <= now
                    or wh is None
                    or wh == SENTINEL
                    or wh > MAX_ENERGY
                ):
                    skipped += 1
                    continue
                prior = db.execute(
                    "SELECT wh,conflict FROM samples WHERE t=?", (t,)
                ).fetchone()
                if prior:
                    if number(prior[0]) != wh or prior[1]:
                        raise ValueError("target differs")
                    matched += 1
                    continue
                db.execute(
                    "INSERT INTO samples(t,receipt,wh,mode,verified) VALUES(?,?,?,'unclassified',0)",
                    (t, r, str(wh)),
                )
                imported += 1
        db.execute(
            "INSERT INTO import_log VALUES(?,?,?,?)",
            (filename, imported, skipped, matched),
        )
        db.commit()
        journal.cache = None
        return {
            "result": "complete",
            "imported": imported,
            "matched": matched,
            "skipped": skipped,
        }
