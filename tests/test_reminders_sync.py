import copy,http.client,json,sys,tempfile,threading,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/'kindle-standalone';sys.path.insert(0,str(ROOT))
import app,pages,renderer
from store import Store,Conflict,atomic_json
class RemindersTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);(self.root/'data').mkdir();self.path=self.root/'data/agenda.json'
        atomic_json(self.path,dict(token='a'*32,revision=0,city='Nanjing',events=[dict(id='event',date='2026-12-09',title='Keep calendar')],todos=[dict(id='local',title='Keep local',done=False)]))
        self.store=Store(self.path);self.task=dict(id='reminder-'+'b'*32,title='Apple task',note='Original note',list='Work',priority=1,due_date='2026-12-10',due_time='10:00')
    def tearDown(self):self.tmp.cleanup()
    def test_snapshot_edits_completion_removal_and_local_preservation(self):
        value=self.store.sync_reminders(0,[self.task],100)
        self.assertEqual([t['id'] for t in value['todos']],[self.task['id'],'local']);self.assertEqual(value['events'][0]['id'],'event')
        self.assertEqual(self.store.sync_reminders(1,[self.task],100)['revision'],1)
        value=self.store.sync_reminders(1,[dict(self.task,title='Renamed')],101);self.assertEqual(value['todos'][0]['title'],'Renamed')
        value=self.store.sync_reminders(2,[],102);self.assertEqual([t['id'] for t in value['todos']],['local'])
    def test_validation_stale_snapshots_and_local_edits_are_atomic(self):
        self.store.sync_reminders(0,[self.task],100);saved=self.path.read_bytes()
        for revision,rows,stamp,error in [(0,[],101,Conflict),(1,[],99,Conflict),(1,[self.task,self.task],101,ValueError),(1,[dict(self.task,due_date='bad')],101,ValueError),(1,[],float('nan'),ValueError),(1,[dict(self.task,priority=True)],101,ValueError)]:
            with self.assertRaises(error):self.store.sync_reminders(revision,rows,stamp)
            self.assertEqual(self.path.read_bytes(),saved)
        for action in ('todo_state','todo_save','todo_delete'):
            with self.assertRaisesRegex(ValueError,'Apple Reminders'):self.store.change(1,action,dict(self.task,done='1'))
            self.assertEqual(self.path.read_bytes(),saved)
    def test_priority_then_due_order_and_readonly_ui(self):
        late=dict(self.task,id='reminder-'+'c'*32,priority=0,due_date='2026-12-09')
        value=self.store.sync_reminders(0,[late,self.task],100)
        self.assertEqual(renderer.todo_items(value,False)[0]['id'],self.task['id'])
        html=pages.todo_page(value,'/token','csrf').decode()
        self.assertIn('Edit or complete in Apple Reminders',html)
        self.assertNotIn('edit='+self.task['id'],html)
        self.assertIn('edit=local',html)
        a=app.Application(self.root);a.mode='todos';a.frame(capture=True)
        a.handle_action(('todo_edit',self.task['id']));self.assertEqual(a.mode,'todos');self.assertIn('Apple Reminders',a.todo_message)
        a.handle_action(('todo_state',self.task['id'],'1',1));self.assertFalse(self.store.read()['todos'][0]['done'])
    def test_http_auth_origin_size_and_concurrency(self):
        a=app.Application(self.root);server=app.ThreadingHTTPServer(('127.0.0.1',0),a.handler());thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def req(path,data,headers=None):
            c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3);c.request('POST',path,json.dumps(data),headers or {});r=c.getresponse();code=r.status;r.read();c.close();return code
        route='/'+a.token+'/reminders-sync';data=dict(csrf=a.csrf,revision=0,source_at=100,todos=[self.task])
        try:
            self.assertEqual(req('/wrong/reminders-sync',data),404)
            self.assertEqual(req(route,dict(data,csrf='bad')),403)
            self.assertEqual(req(route,data,{'Origin':'http://evil.invalid'}),403)
            self.assertEqual(req(route,data),200);self.assertEqual(req(route,data),409)
            self.assertEqual(req(route,dict(data,revision=1,todos=None)),400)
            self.assertEqual(len(self.store.read()['todos']),2)
        finally:server.shutdown();server.server_close();thread.join()
