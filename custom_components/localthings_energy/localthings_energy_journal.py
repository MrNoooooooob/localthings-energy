"""Transactional per-entry journal. Only sample data and tariff snapshots persist."""

import csv
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from decimal import Decimal as D
from pathlib import Path
from zoneinfo import ZoneInfo

from .localthings_energy_stream import Sample

PERIODS = ("today", "yesterday", "week", "month", "year", "total", "active", "standby")


class Journal:
    def __init__(self, path, zone):
        self.path = Path(path)
        self.zone = zone
        self.cache = None

    def init(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.cache = None
        self.tz = ZoneInfo(self.zone)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS samples (
              t INTEGER PRIMARY KEY, receipt INTEGER NOT NULL, wh TEXT NOT NULL,
              rate TEXT, currency TEXT, mode TEXT, conflict INTEGER DEFAULT 0,
              verified INTEGER DEFAULT 0)""")
            db.execute(
                "CREATE TABLE IF NOT EXISTS tariffs (start INTEGER PRIMARY KEY,rate TEXT,currency TEXT)"
            )
            if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("journal integrity")
            return db.execute(
                "SELECT t,receipt,wh,conflict FROM samples ORDER BY t DESC LIMIT 10"
            ).fetchall()

    def tariff(self, now, rate, currency):
        with closing(sqlite3.connect(self.path)) as db, db:
            last = db.execute(
                "SELECT rate,currency FROM tariffs ORDER BY start DESC LIMIT 1"
            ).fetchone()
            pair = (str(rate) if rate is not None else None, currency)
            if last != pair:
                db.execute("INSERT OR REPLACE INTO tariffs VALUES(?,?,?)", (now, *pair))

    def commit(self, rows):
        with closing(sqlite3.connect(self.path)) as db, db:
            for sample, bad, mode, verified in rows:
                t = sample.measured
                if self.cache and t <= self.cache[2]:
                    self.cache = None
                price = db.execute(
                    "SELECT rate,currency FROM tariffs WHERE start<=? ORDER BY start DESC LIMIT 1",
                    (t,),
                ).fetchone()
                rate, currency = price or (None, None)
                prior = db.execute("SELECT wh FROM samples WHERE t=?", (t,)).fetchone()
                if prior:
                    if bad or D(prior[0]) != sample.wh:
                        db.execute(
                            "UPDATE samples SET conflict=1,verified=0 WHERE t=?", (t,)
                        )
                    continue
                db.execute(
                    "INSERT INTO samples VALUES(?,?,?,?,?,?,?,?)",
                    (
                        t,
                        sample.received,
                        str(sample.wh),
                        rate,
                        currency,
                        mode,
                        int(bad),
                        int(verified and not bad),
                    ),
                )

    def totals(self, now, currency):
        today = datetime.fromtimestamp(now, self.tz).date()
        start = today - timedelta(days=today.weekday())
        result = {key: [D(0), D(0), 0, 0] for key in PERIODS}
        verified = D(0)
        verified_count = 0
        last = 0
        if self.cache and self.cache[:2] == (today, currency) and now >= self.cache[2]:
            _, _, last, values, verified, verified_count = self.cache
            result = {k: v.copy() for k, v in values.items()}
        with closing(sqlite3.connect(self.path)) as db:
            for t, wh, rate, cur, mode, valid in db.execute(
                "SELECT t,wh,rate,currency,mode,verified FROM samples WHERE conflict=0 AND t>? AND t<=? ORDER BY t",
                (last, now),
            ):
                last = t
                day = datetime.fromtimestamp(t, self.tz).date()
                kwh = D(wh) / 1000
                if valid:
                    verified += kwh
                    verified_count += 1
                keys = ["total"]
                if day == today:
                    keys.append("today")
                if day == today - timedelta(days=1):
                    keys.append("yesterday")
                if day >= start:
                    keys.append("week")
                if day.year == today.year:
                    keys.append("year")
                    if day.month == today.month:
                        keys.append("month")
                if mode in ("active", "standby"):
                    keys.append(mode)
                for key in keys:
                    row = result[key]
                    row[0] += kwh
                    row[2] += 1
                    if cur == currency and rate is not None:
                        row[1] += kwh * D(rate)
                    else:
                        row[3] += 1
        self.cache = (today, currency, last, result, verified, verified_count)
        return {
            k: (v[0] if v[2] else None, v[1] if v[2] and not v[3] else None, v[2], v[3])
            for k, v in result.items()
        }, verified if verified_count else None

    def export(self):
        dest = self.path.with_suffix(".csv")
        temp = dest.with_suffix(".tmp")
        with (
            closing(sqlite3.connect(self.path)) as db,
            temp.open("w", encoding="utf-8", newline="") as f,
        ):
            writer = csv.writer(f)
            writer.writerow(
                (
                    "measured_epoch",
                    "received_epoch",
                    "Wh",
                    "rate_per_kWh",
                    "currency",
                    "mode",
                    "conflict",
                    "verified",
                )
            )
            writer.writerows(db.execute("SELECT * FROM samples ORDER BY t"))
        os.replace(temp, dest)

    @staticmethod
    def restore(stream, rows):
        for t, r, w, bad in reversed(rows):
            stream.previous = None if stream.conflict else stream.last
            stream.last = Sample(D(w), t, r)
            stream.conflict = bool(bad)
            if bad:
                stream.gaps.clear()
            elif stream.previous:
                stream.gaps.append(t - stream.previous.measured)
