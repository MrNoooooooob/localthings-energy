import importlib
import sqlite3
import tempfile
import time
import unittest
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from test_release import pkg

migrate=importlib.import_module("candidate.localthings_energy_migration").migrate
Journal=importlib.import_module("candidate.localthings_energy_journal").Journal

class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.journal=Journal(self.root/"journals"/"example.sqlite3","UTC")
        self.journal.init()
        self.source_id="synthetic-source"
        self.path=self.root/".storage"/"spidy_localthings_raw_energy"/(sha256(self.source_id.encode()).hexdigest()+".sqlite3")
        self.ts=int(time.time())-1800
    def source(self, rows):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("PRAGMA user_version=1")
            db.execute("CREATE TABLE raw_measurements(device TEXT, measured_ts INTEGER, received_ts INTEGER, wh TEXT, conflicted INTEGER)")
            db.executemany("INSERT INTO raw_measurements VALUES(?,?,?,?,?)",rows)
    def row(self, energy="25.0", conflict=0):
        return (self.source_id,self.ts,self.ts+900,energy,conflict)
    def test_missing_source(self):
        self.assertEqual(migrate(self.journal,self.source_id),{"result":"not_found"})
    def test_valid_import_unverified(self):
        self.source([self.row()])
        self.assertEqual(migrate(self.journal,self.source_id)["imported"],1)
        with closing(sqlite3.connect(self.journal.path)) as db:
            self.assertEqual(db.execute("SELECT wh,verified FROM samples").fetchone(),("25.0",0))
    def test_receipt_existing_source(self):
        self.source([self.row()])
        self.assertEqual(migrate(self.journal,self.source_id),migrate(self.journal,self.source_id))
    def test_receipt_missing_source(self):
        self.source([self.row()])
        migrate(self.journal,self.source_id)
        self.path.unlink()
        r=migrate(self.journal,self.source_id)
        self.assertEqual((r["result"],r["imported"],r["source_available"]),("complete",1,False))
    def test_readded_device_prior_import(self):
        self.source([self.row()])
        migrate(self.journal,self.source_id)
        self.path.unlink()
        r=migrate(self.journal,"new-synthetic-source")
        self.assertEqual((r["result"],r["imported"],r["prior_sources"]),("previous_import_complete",1,1))
    def test_reject_conflict_sentinel(self):
        self.source([self.row(conflict=1), self.row(energy="65278")])
        r=migrate(self.journal,self.source_id)
        self.assertEqual((r["imported"],r["skipped"]),(0,2))
