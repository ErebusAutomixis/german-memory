import tempfile
import unittest
from pathlib import Path
from server import initialize, snapshot
from calendar_feature import apply_calendar_action, backlog_tasks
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

class BacklogTests(unittest.TestCase):
    def test_schedule_move_and_unschedule(self):
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/"test.sqlite3"
            initialize(db)
            before=snapshot(db)["a1"]["overall"]
            with connect(db) as c:
                rid=apply_calendar_action(c,{"action":"backlog_create","title":"Hören",
                    "category":"listening","minutes":20})["id"]
                c.commit()
            self.assertEqual(len(snapshot(db)["backlog"]),1)
            with connect(db) as c:
                scheduled=apply_calendar_action(c,{"action":"schedule","id":rid,
                    "date":"2027-01-03"})["id"]
                c.commit()
            self.assertEqual(snapshot(db)["backlog"],[])
            with connect(db) as c:
                apply_calendar_action(c,{"action":"move","id":scheduled,
                    "date":"2027-01-04"})
                c.commit()
            self.assertEqual(snapshot(db)["calendar"][0]["planned_date"],"2027-01-04")
            with connect(db) as c:
                apply_calendar_action(c,{"action":"unschedule","id":scheduled})
                c.commit()
            self.assertEqual(snapshot(db)["calendar"],[])
            self.assertEqual(snapshot(db)["backlog"][0]["title"],"Hören")
            self.assertEqual(snapshot(db)["a1"]["overall"],before)

    def test_backlog_invalid_and_missing(self):
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/"test.sqlite3"
            initialize(db)
            with connect(db) as c:
                with self.assertRaises(ValueError):
                    apply_calendar_action(c,{"action":"backlog_create","title":"x",
                        "category":"fake","minutes":15})
                with self.assertRaises(LookupError):
                    apply_calendar_action(c,{"action":"schedule","id":123,"date":"2027-01-01"})
                self.assertEqual(backlog_tasks(c), [])
