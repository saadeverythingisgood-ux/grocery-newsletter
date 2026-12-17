"""Loopback-only test server. Do not expose to the public internet."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import sqlite3, json, re, csv, sys
from datetime import datetime, timezone
BASE=Path(__file__).resolve().parent
DB=BASE/'test-subscribers.sqlite'

def connect():
    c=sqlite3.connect(DB)
    c.execute('CREATE TABLE IF NOT EXISTS subscribers (email TEXT PRIMARY KEY, consent_at TEXT NOT NULL)')
    return c
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):super().__init__(*a,directory=str(BASE/'public'),**kw)
    def reply(self,status,message):
        data=json.dumps({'message':message}).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_POST(self):
        if self.path not in ('/api/signup','/api/unsubscribe'):return self.reply(404,'Not found.')
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<4096:raise ValueError()
            body=json.loads(self.rfile.read(n)); email=body['email'].strip().lower()
            if not re.fullmatch(r'[a-z0-9][a-z0-9._+\-]{0,63}@example\.com',email):return self.reply(400,'Use a fictional example.com test address only.')
            with connect() as c:
                if self.path.endswith('signup'):
                    if body.get('consent')!='on':return self.reply(400,'Please confirm test consent.')
                    c.execute('INSERT OR IGNORE INTO subscribers VALUES (?,?)',(email,datetime.now(timezone.utc).isoformat()))
                    return self.reply(200,'Test signup saved locally. No email was sent.')
                c.execute('DELETE FROM subscribers WHERE email=?',(email,))
                return self.reply(200,'Test address removed if it was present.')
        except (ValueError,KeyError,TypeError,AttributeError):return self.reply(400,'Invalid request.')
if __name__=='__main__':
    if '--export' in sys.argv:
        with connect() as c, (BASE/'test-subscribers.csv').open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['email','consent_at']);w.writerows(c.execute('SELECT email,consent_at FROM subscribers ORDER BY consent_at'))
        print('Local test CSV created.')
    else:
        print('Local preview: http://127.0.0.1:8000',flush=True)
        ThreadingHTTPServer(('127.0.0.1',8000),Handler).serve_forever()
