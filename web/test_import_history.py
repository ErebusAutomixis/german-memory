"""Regression tests for the explicit historical SQLite import."""
import tempfile
import unittest
from pathlib import Path
from server import initialize, snapshot, connect
from import_history import import_history

class HistoryImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "german.sqlite3"
        initialize(self.db)

    def tearDown(self):
        self.temp.cleanup()

    def test_dry_run_does_not_change_database(self):
        before = snapshot(self.db)
        result = import_history(self.db)
        self.assertEqual(result["mode"], "DRY RUN")
        self.assertEqual(before, snapshot(self.db))

    def test_recovered_lessons_have_materials_and_correct_scores(self):
        result = import_history(self.db, apply=True)
        self.assertEqual(result["mode"], "APPLIED")
        self.assertTrue(Path(result["backup"]).exists())
        data = snapshot(self.db)
        self.assertEqual(data["a1"], {
            "reading":30, "comprehension":20, "pronunciation":10,
            "writing":40, "overall":25.0})
        self.assertEqual([x["day"] for x in data["sessions"]], [4,3,2,1])
        self.assertEqual({x["day"] for x in data["materials"]}, {1,2,3,4})
        self.assertTrue(any(x["category"]=="grammar" and x["day"]==3 for x in data["materials"]))
        self.assertTrue(any(x["category"]=="revision" and x["day"]==2 for x in data["materials"]))
        self.assertTrue(all(x["anki_status"]=="suggested" for x in data["vocabulary"]))
        self.assertFalse(any(x["skill"]=="reading" and x["checkpoint"]==4 for x in data["tests"]))
        self.assertTrue(any(x["day"]==4 and x["category"]=="listening" and x["status"]=="pending" for x in data["tasks"]))

    def test_repeated_import_does_not_duplicate_tests_or_discard_manual_task_status(self):
        import_history(self.db, apply=True)
        with connect(self.db) as c:
            c.execute("UPDATE lesson_tasks SET status='completed' WHERE day=4 AND title='Anki: review due cards'")
            c.commit()
            n=c.execute("SELECT COUNT(*) FROM checkpoint_tests").fetchone()[0]
            m=c.execute("SELECT COUNT(*) FROM lesson_materials").fetchone()[0]
        import_history(self.db, apply=True)
        with connect(self.db) as c:
            self.assertEqual(n,c.execute("SELECT COUNT(*) FROM checkpoint_tests").fetchone()[0])
            self.assertEqual(m,c.execute("SELECT COUNT(*) FROM lesson_materials").fetchone()[0])
            self.assertEqual("completed",c.execute("SELECT status FROM lesson_tasks WHERE day=4 AND title='Anki: review due cards'").fetchone()[0])
            self.assertEqual(1,c.execute("SELECT COUNT(*) FROM lesson_tasks WHERE day=4 AND title='Textbook: Unit 3 (grading pending; tun deferred)'").fetchone()[0])

    def test_preserves_existing_session_and_checkpoint_results(self):
        with connect(self.db) as c:
            c.execute("INSERT INTO sessions(day,session_date,topic,status,notes) VALUES(2,'2026-12-07','My edited course','in_progress','my custom note')")
            c.execute("INSERT INTO checkpoint_tests(skill,level,checkpoint,correct,total,has_audio,tested_on,note) VALUES('reading','A1',2,5,5,0,'2026-12-08','manual assessment')")
            c.commit()
        import_history(self.db,apply=True)
        with connect(self.db) as c:
            self.assertEqual("My edited course",c.execute("SELECT topic FROM sessions WHERE day=2").fetchone()[0])
            self.assertEqual(1,c.execute("SELECT COUNT(*) FROM checkpoint_tests WHERE skill='reading' AND checkpoint=2").fetchone()[0])

if __name__=="__main__":
    unittest.main()
