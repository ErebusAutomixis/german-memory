"""Local-only German learning dashboard backed by existing SQLite."""
from __future__ import annotations
import argparse, json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from german_memory.store import connect, progress, seed_day_one, passes
from calendar_feature import CALENDAR_SCHEMA, calendar_tasks, backlog_tasks, apply_calendar_action
WEB=Path(__file__).resolve().parent
SCHEMA="""
CREATE TABLE IF NOT EXISTS lesson_tasks (
 id INTEGER PRIMARY KEY AUTOINCREMENT, day INTEGER NOT NULL,
 title TEXT NOT NULL, category TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','completed','deferred')),
 UNIQUE(day,title));
CREATE TABLE IF NOT EXISTS vocabulary_cards (
 id INTEGER PRIMARY KEY AUTOINCREMENT, lesson_day INTEGER NOT NULL, word TEXT NOT NULL,
 article TEXT NOT NULL DEFAULT '', plural TEXT NOT NULL DEFAULT '',
 meaning TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('noun','verb','expression','other')),
 anki_status TEXT NOT NULL DEFAULT 'suggested' CHECK(anki_status IN ('suggested','added','reviewed')),
 UNIQUE(lesson_day,word,kind));
"""
TASKS=[
(4,"Textbook: Unit 3 (grading pending; tun deferred)","textbook","pending"),
(4,"Anki: add five suggested nouns","anki","pending"),
(4,"Anki: review due cards","anki","pending"),
(4,"Listening V2: assessment","listening","pending"),
(4,"Speaking: weekend plans","speaking","completed"),
(4,"Reading checkpoint R4","reading","pending")]
WORDS=[(4,"Wunsch","der","Wünsche","wish","noun"),
(4,"Buch","das","Bücher","book","noun"),
(4,"Freundin","die","Freundinnen","female friend","noun"),
(4,"Kaffee","der","Kaffees","coffee","noun"),
(4,"Stadt","die","Städte","city / town","noun")]
def initialize(path):
 with connect(path) as c:
  seed_day_one(c)
  c.executescript(SCHEMA)
  c.executescript(CALENDAR_SCHEMA)
  c.executemany("INSERT OR IGNORE INTO lesson_tasks(day,title,category,status) VALUES(?,?,?,?)",TASKS)
  c.executemany("INSERT OR IGNORE INTO vocabulary_cards(lesson_day,word,article,plural,meaning,kind) VALUES(?,?,?,?,?,?)",WORDS)
  c.commit()
def resolve_current_day(sessions, tasks):
 # Follow the latest recorded learning day; unclosed earlier lessons do not
 # prevent progression after a later day has been explicitly completed.
 known=max([s["day"] for s in sessions]+[t["day"] for t in tasks],default=1)
 latest=next((s for s in sessions if s["day"]==known),None)
 return known+1 if latest and latest["status"]=="completed" else known

def snapshot(path):
 with connect(path) as c:
  sessions=[dict(x) for x in c.execute("SELECT * FROM sessions ORDER BY day DESC")]
  tests=[dict(x) for x in c.execute("SELECT * FROM checkpoint_tests ORDER BY id DESC")]
  for t in tests:t["passed"]=passes(t["skill"],t["checkpoint"],t["correct"],t["total"],bool(t["has_audio"]))
  tasks=[dict(x) for x in c.execute("SELECT * FROM lesson_tasks ORDER BY day DESC,id")]
  words=[dict(x) for x in c.execute("SELECT * FROM vocabulary_cards ORDER BY lesson_day DESC,id")]
  materials=[dict(x) for x in c.execute("SELECT * FROM lesson_materials ORDER BY day,id")] if c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='lesson_materials'").fetchone() else []
  scheduled=calendar_tasks(c)
  return {"materials":materials,"calendar":scheduled,"backlog":backlog_tasks(c),"a1":progress(c,"A1"),"a2":progress(c,"A2"),
          "sessions":sessions,"tests":tests,"tasks":tasks,"vocabulary":words,
          "current_day":resolve_current_day(sessions,tasks),
          "targets":{"A1":"2027-02-28","A2":"2027-05-23"},
          "notice":"Scores are calculated from local SQLite, not Markdown. Run python web/import_history.py --apply to import backed-up, verified Days 1-4."}
class Handler(BaseHTTPRequestHandler):
 db_path=None
 def send_json(self,code,body):
  raw=json.dumps(body,ensure_ascii=False).encode()
  self.send_response(code);self.send_header("Content-Type","application/json; charset=utf-8")
  self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(raw)))
  self.end_headers();self.wfile.write(raw)
 def do_GET(self):
  p=urlparse(self.path).path
  if p=="/api/dashboard":return self.send_json(200,snapshot(self.db_path))
  if p in ("/","/index.html"):
   raw=(WEB/"index.html").read_bytes()
   self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8")
   self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
  else:self.send_json(404,{"error":"Not found"})
 def do_POST(self):
  p=urlparse(self.path).path
  if p not in ("/api/tasks","/api/vocabulary","/api/calendar"):return self.send_json(404,{"error":"Not found"})
  try:
   length=int(self.headers.get("Content-Length","0"))
   if length<1 or length>4096:raise ValueError("Invalid request size")
   body=json.loads(self.rfile.read(length))
   if p=="/api/calendar":
    with connect(self.db_path) as c:
     result=apply_calendar_action(c,body)
     c.commit()
    return self.send_json(200,result)
   rid,stat=body.get("id"),body.get("status")
   if type(rid) is not int or rid<=0:raise ValueError("Invalid record ID")
   if p=="/api/tasks":
    if stat not in ("pending","completed","deferred"):raise ValueError("Invalid task status")
    table,col="lesson_tasks","status"
   else:
    if stat not in ("suggested","added","reviewed"):raise ValueError("Invalid vocabulary status")
    table,col="vocabulary_cards","anki_status"
   with connect(self.db_path) as c:
    n=c.execute(f"UPDATE {table} SET {col}=? WHERE id=?",(stat,rid)).rowcount;c.commit()
   if n!=1:return self.send_json(404,{"error":"Record not found"})
   self.send_json(200,{"ok":True})
  except (ValueError,TypeError) as e:self.send_json(400,{"error":str(e)})
  except LookupError as e:self.send_json(404,{"error":str(e)})
 def log_message(self,*args):pass
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--db",type=Path,default=ROOT/"data"/"german.sqlite3")
 p.add_argument("--port",type=int,default=8765)
 a=p.parse_args();db=a.db.expanduser().resolve();initialize(db);Handler.db_path=db
 server=ThreadingHTTPServer(("127.0.0.1",a.port),Handler)
 print(f"Open http://127.0.0.1:{a.port} (SQLite: {db})",flush=True)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:server.server_close()
if __name__=="__main__":main()
