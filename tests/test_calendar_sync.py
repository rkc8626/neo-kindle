import http.client,json,sys,tempfile,threading,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/'kindle-standalone'
sys.path.insert(0,str(ROOT))
import app
from store import Store,Conflict,atomic_json

class CalendarSyncTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name)
        (self.root/'data').mkdir()
        self.path=self.root/'data/agenda.json'
        atomic_json(self.path,dict(token='d'*32,revision=0,events=[dict(id='local',title='Local',date='2026-12-09',time='',note='')],todos=[dict(id='task',title='Keep',done=False)],city='Sunnyvale'))
        self.store=Store(self.path)
        self.event=dict(id='apple-'+'a'*32,date='2026-12-09',time='13:00',title='Meeting',note='Apple Calendar')
    def tearDown(self): self.temp.cleanup()
    def test_replace_cancel_preserve_local_and_noop(self):
        value=self.store.sync_calendar(0,[self.event],100)
        self.assertEqual(len(value['events']),2)
        self.assertEqual(value['todos'][0]['id'],'task')
        self.assertEqual(self.store.sync_calendar(1,[self.event],100)['revision'],1)
        changed=dict(self.event,time='14:00')
        value=self.store.sync_calendar(1,[changed],101)
        self.assertEqual(value['events'][1]['time'],'14:00')
        value=self.store.sync_calendar(2,[],102)
        self.assertEqual([e['id'] for e in value['events']],['local'])
        self.assertEqual(value['city'],'Sunnyvale')
    def test_stale_conflicting_and_invalid_snapshots_are_atomic(self):
        self.store.sync_calendar(0,[self.event],100)
        saved=self.path.read_bytes()
        for revision,events,stamp,error in [(0,[],101,Conflict),(1,[],99,Conflict),(1,[self.event,self.event],101,ValueError),(1,[dict(self.event,date='bad')],101,ValueError)]:
            with self.assertRaises(error): self.store.sync_calendar(revision,events,stamp)
            self.assertEqual(self.path.read_bytes(),saved)
    def test_http_auth_origin_sync_and_conflict(self):
        application=app.Application(self.root)
        server=app.ThreadingHTTPServer(('127.0.0.1',0),application.handler())
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def request(path,data,headers=None):
            connection=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3)
            connection.request('POST',path,json.dumps(data),headers or {})
            response=connection.getresponse(); code=response.status; response.read();connection.close();return code
        path='/'+application.token+'/calendar-sync'
        data=dict(csrf=application.csrf,revision=0,source_at=100,events=[self.event])
        try:
            self.assertEqual(request('/wrong/calendar-sync',data),404)
            self.assertEqual(request(path,dict(data,csrf='bad')),403)
            self.assertEqual(request(path,data,{'Origin':'http://evil.invalid'}),403)
            self.assertEqual(request(path,data),200)
            self.assertEqual(request(path,data),409)
            self.assertEqual(len(self.store.read()['events']),2)
        finally: server.shutdown();server.server_close();thread.join()

if __name__=='__main__': unittest.main()
