import tempfile
import unittest
from pathlib import Path
from german_memory.store import connect, seed_day_one, progress, record_test, record_exercise
from german_memory.cli import context

class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.sqlite3"
        self.conn = connect(self.db)
        seed_day_one(self.conn)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_seed_exact(self):
        self.assertEqual(progress(self.conn), dict(reading=10, comprehension=10, pronunciation=0, writing=10, overall=7.5))
        self.assertEqual(self.conn.execute("SELECT correct,total FROM exercises").fetchone()[:], (14, 15))

    def test_seed_idempotent(self):
        seed_day_one(self.conn)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM checkpoint_tests").fetchone()[0], 3)

    def test_pass_threshold_and_no_double_count(self):
        self.assertFalse(record_test(self.conn, "reading", "A1", 2, 3, 5, False, "fail"))
        self.assertEqual(progress(self.conn)["reading"], 10)
        self.assertTrue(record_test(self.conn, "reading", "A1", 2, 4, 5, False, "pass"))
        self.assertTrue(record_test(self.conn, "reading", "A1", 2, 5, 5, False, "retry"))
        self.assertEqual(progress(self.conn)["reading"], 20)

    def test_pronunciation_audio_gate(self):
        self.assertFalse(record_test(self.conn, "pronunciation", "A1", 7, 5, 5, False, "written only"))
        self.assertEqual(progress(self.conn)["pronunciation"], 0)
        self.assertTrue(record_test(self.conn, "pronunciation", "A1", 7, 4, 5, True, "audio assessed"))
        self.assertEqual(progress(self.conn)["pronunciation"], 10)

    def test_exercise_no_checkpoint_credit(self):
        before = progress(self.conn)
        record_exercise(self.conn, 1, "book", "verbs", 10, 10)
        self.assertEqual(progress(self.conn), before)

    def test_export_has_verified_context(self):
        txt = context(self.conn)
        self.assertIn("overall 7.5%", txt)
        self.assertIn("14/15", txt)
        self.assertIn("P1 remains open", txt)

if __name__ == "__main__":
    unittest.main()
