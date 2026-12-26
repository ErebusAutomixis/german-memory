import tempfile,unittest
from pathlib import Path
from server import initialize,snapshot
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
if __name__=="__main__":unittest.main()
