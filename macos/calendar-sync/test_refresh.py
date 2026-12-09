import http.client,json,sys,threading,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from refresh_server import make_handler,ThreadingHTTPServer
class RefreshTests(unittest.TestCase):
    def test_authentication_origin_and_trigger_result(self):
        calls=[]
        def trigger():calls.append(1);return dict(calendar=True,reminders=True)
        server=ThreadingHTTPServer(('127.0.0.1',0),make_handler('secret',trigger));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def req(token='',origin=None):
            c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3);headers={'X-Kindle-Token':token}
            if origin:headers['Origin']=origin
            c.request('POST','/refresh',body=b'',headers=headers);r=c.getresponse();result=(r.status,json.loads(r.read()));c.close();return result
        try:
            self.assertEqual(req()[0],403);self.assertEqual(req('secret','http://evil.invalid')[0],403);self.assertFalse(calls)
            code,result=req('secret');self.assertEqual(code,200);self.assertTrue(all(result.values()));self.assertEqual(len(calls),1)
        finally:server.shutdown();server.server_close();thread.join()
