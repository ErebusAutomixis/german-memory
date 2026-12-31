import tempfile
import unittest
from pathlib import Path

from german_memory.store import connect, seed_day_one
from server import SCHEMA, initialize
from import_day6 import run

class ImportDay6Tests(unittest.TestCase):
    def test_dry_run_and_idempotent_import(self):
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/"test.sqlite3"
            initialize(db)
            with connect(db) as conn:
                conn.executescript("CREATE TABLE IF NOT EXISTS lesson_materials "
                    "(id INTEGER PRIMARY KEY,day INTEGER,category TEXT,title TEXT,"
                    "content TEXT,source TEXT);")
                conn.execute("INSERT INTO sessions(day,session_date,topic,status) "
                    "VALUES(5,'2026-12-28','der/die/das','completed')")
                conn.commit()
            self.assertEqual(run(db)["mode"],"DRY RUN")
            self.assertEqual(run(db,True)["a1"]["overall"],12.5)
            self.assertEqual(run(db,True)["a1"]["overall"],12.5)
            with connect(db) as conn:
                self.assertEqual(conn.execute(
                    "SELECT COUNT(*) FROM checkpoint_tests WHERE checkpoint=6").fetchone()[0],2)
                self.assertEqual(conn.execute(
                    "SELECT status FROM sessions WHERE day=6").fetchone()[0],"completed")
if __name__=="__main__":
    unittest.main()
