"""Idle LAN listener for authenticated Kindle refresh requests; no polling while idle."""
import hmac,json,os,subprocess,threading,time
from datetime import datetime
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PORT=8767

def trigger_sync(folder=ROOT):
    jobs={'calendar':('local.kindle-desk.calendar-sync','status.json'),'reminders':('local.kindle-desk.reminders-sync','reminders-status.json')}
    started=time.time()
    for label,_ in jobs.values():
        subprocess.run(['launchctl','kickstart',f'gui/{os.getuid()}/'+label],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5)
    results={};deadline=time.monotonic()+85
    while time.monotonic()<deadline and len(results)<len(jobs):
        for kind,(_,name) in jobs.items():
            if kind in results:continue
            try:
                state=json.loads((folder/name).read_text())
                if datetime.fromisoformat(state['checked_at']).timestamp()>=started:results[kind]=state.get('ok') is True
            except (OSError,ValueError,KeyError,TypeError):pass
        if len(results)<len(jobs):time.sleep(.5)
    return {kind:results.get(kind,False) for kind in jobs}

def make_handler(token,trigger=trigger_sync):
    lock=threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def setup(self):super().setup();self.connection.settimeout(5)
        def log_message(self,*args):pass
        def reply(self,code,value):
            body=json.dumps(value).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.send_header('Connection','close');self.end_headers();self.wfile.write(body);self.close_connection=True
        def do_POST(self):
            if self.path!='/refresh':return self.reply(404,{'error':'Not found'})
            if self.headers.get('Origin') or not hmac.compare_digest(self.headers.get('X-Kindle-Token','').encode(),token.encode()):return self.reply(403,{'error':'Forbidden'})
            if self.headers.get('Transfer-Encoding') or self.headers.get('Content-Length','0')!='0':return self.reply(400,{'error':'Unexpected body'})
            if not lock.acquire(blocking=False):return self.reply(409,{'error':'Sync already running'})
            try:
                result=trigger();self.reply(200 if all(result.values()) else 502,result)
            except (OSError,subprocess.SubprocessError):self.reply(503,{'error':'Sync unavailable'})
            finally:lock.release()
    return Handler

def main():
    config=json.loads((ROOT/'config.json').read_text());server=ThreadingHTTPServer(('0.0.0.0',PORT),make_handler(config['token']));server.daemon_threads=True;server.serve_forever()

if __name__=='__main__':main()
