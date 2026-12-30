import tempfile
import unittest
from pathlib import Path
from server import initialize, snapshot
from calendar_feature import apply_calendar_action
from german_memory.store import connect

class CalendarFeatureTests(unittest.TestCase):
    def test_calendar_create_status_delete_and_persist(self):
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/"test.sqlite3"
            initialize(db)
            before=snapshot(db)["a1"]["overall"]
            with connect(db) as c:
                result=apply_calendar_action(c,{"action":"create","date":"2026-12-30",
                    "title":"Anki review","category":"anki","minutes":15})
                c.commit()
            task_id=result["id"]
            self.assertEqual(len(snapshot(db)["calendar"]),1)
            initialize(db)
            self.assertEqual(len(snapshot(db)["calendar"]),1)
            with connect(db) as c:
                apply_calendar_action(c,{"action":"status","id":task_id,"status":"completed"})
                c.commit()
            self.assertEqual(snapshot(db)["calendar"][0]["status"],"completed")
            self.assertEqual(snapshot(db)["a1"]["overall"],before)
            with connect(db) as c:
                apply_calendar_action(c,{"action":"delete","id":task_id})
                c.commit()
            self.assertEqual(snapshot(db)["calendar"],[])

    def test_rejects_bad_dates_durations_and_untrusted_status(self):
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/"test.sqlite3"
            initialize(db)
            for payload in [
                {"action":"create","date":"2026-02-31","title":"A","minutes":20},
                {"action":"create","date":"2026-12-30","title":"A","minutes":0},
                {"action":"create","date":"2026-12-30","title":"","minutes":10},
                {"action":"create","date":"2026-12-30","title":"A","minutes":10,"category":"fake"},
                {"action":"status","id":1,"status":"passed"},
            ]:
                with self.subTest(payload=payload):
                    with connect(db) as c:
                        with self.assertRaises(ValueError):
                            apply_calendar_action(c,payload)
            self.assertEqual(snapshot(db)["calendar"],[])

if __name__=="__main__":
    unittest.main()
