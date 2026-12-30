import tempfile,unittest
from pathlib import Path
from server import initialize,snapshot,resolve_current_day
from german_memory.store import connect,record_test

class DashboardTests(unittest.TestCase):
 def test_real_sqlite_and_idempotence(self):
  with tempfile.TemporaryDirectory() as td:
   db=Path(td)/"test.sqlite3"
   initialize(db);state=snapshot(db)
   self.assertEqual(state["a1"]["overall"],7.5)
   self.assertEqual(len(state["vocabulary"]),5)
   self.assertEqual(state["current_day"],4)
   self.assertTrue(all(w["anki_status"]=="suggested" for w in state["vocabulary"]))
   initialize(db)
   self.assertEqual(len(snapshot(db)["vocabulary"]),5)
   with connect(db) as c:record_test(c,"reading","A1",2,4,5,False,"integration")
   self.assertEqual(snapshot(db)["a1"]["reading"],20)
 def test_latest_completed_day_advances_without_fabricating_session(self):
  with tempfile.TemporaryDirectory() as td:
   db=Path(td)/"test.sqlite3"
   initialize(db)
   self.assertEqual(snapshot(db)["current_day"],4)
   with connect(db) as c:
    c.execute("INSERT INTO sessions(day,session_date,topic,status,notes) VALUES(4,'2026-12-20','möchten','in_progress','')")
    c.execute("INSERT INTO sessions(day,session_date,topic,status,notes) VALUES(5,'2026-12-28','der/die/das','completed','')")
    c.commit()
   state=snapshot(db)
   self.assertEqual(state["current_day"],6)
   self.assertFalse(any(s["day"]==6 for s in state["sessions"]))
   self.assertEqual(state["a1"]["overall"],7.5)
 def test_open_latest_session_stays_current(self):
  self.assertEqual(resolve_current_day([{"day":5,"status":"in_progress"}],
                                       [{"day":4}]),5)
  self.assertEqual(resolve_current_day([{"day":4,"status":"completed"}],
                                       [{"day":4}]),5)

if __name__=="__main__":unittest.main()
