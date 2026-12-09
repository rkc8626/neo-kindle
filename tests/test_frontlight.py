import http.client,json,sys,tempfile,threading,unittest,urllib.parse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/'kindle-standalone'
sys.path.insert(0,str(ROOT))
import app,device_control,phone,renderer as ui
from store import atomic_json

class Lamp:
    def __init__(self): self.level=7; self.calls=[]; self.fail=False; self.unavailable=False; self.ignore=False
    def __call__(self,args,timeout):
        self.calls.append(args)
        if args[0]=='lipc-get-prop': return (1,'unsupported') if self.unavailable else (0,str(self.level))
        if self.fail: return 1,'failed'
        if not self.ignore: self.level=int(args[-1])
        return 0,''

class FrontlightTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name); self.lamp=Lamp()
        (self.root/'data').mkdir()
        atomic_json(self.root/'data/agenda.json',dict(token='frontlight-test-only',revision=0,events=[],todos=[]))
        self.a=app.Application(self.root)
        self.a.frontlight=device_control.KindleFrontlight(self.root/'data/frontlight.json',self.lamp)
    def tearDown(self): self.temp.cleanup()
    def test_system_level_off_restore_restart_and_bounds(self):
        light=self.a.frontlight
        self.assertFalse(self.lamp.calls)
        self.assertEqual(light.view()['level'],7)
        self.assertFalse(any(c[0]=='lipc-set-prop' for c in self.lamp.calls))
        light.change('set','13'); light.change('off'); self.assertEqual(self.lamp.level,0)
        restarted=device_control.KindleFrontlight(light.path,self.lamp)
        restarted.change('on'); self.assertEqual(self.lamp.level,13)
        self.lamp.level=19; restarted.change('off'); restarted.change('on'); self.assertEqual(self.lamp.level,19)
        for value in (-1,25,'2.5','4;reboot',True,None):
            with self.assertRaises(ValueError): light.change('set',value)
        self.assertEqual(self.lamp.level,19)
        light.change('set',24);light.change('more');self.assertEqual(self.lamp.level,24)
        light.change('off');light.change('less');self.assertEqual(self.lamp.level,0)
    def test_errors_do_not_report_success(self):
        for kind in ('fail','ignore','unavailable'):
            self.lamp.fail=self.lamp.ignore=self.lamp.unavailable=False
            setattr(self.lamp,kind,True)
            with self.assertRaises(device_control.DeviceControlError): self.a.change_light('set',12)
            self.assertEqual(self.lamp.level,7)
            self.assertEqual(self.a.frontlight.previous,8)
        self.assertFalse(self.a.light_view(refresh=True)['available'])
    def test_native_touch_and_preview(self):
        self.a.handle_action('settings');self.a.handle_action(self.a.tap_action(369,138))
        self.assertEqual(self.a.settings_page,'light')
        for x,level in [(48,0),(300,12),(551,24)]:
            self.a.handle_action(self.a.tap_action(x,380));self.assertEqual(self.lamp.level,level)
        self.a.handle_action(self.a.tap_action(300,475));self.assertEqual(self.lamp.level,0)
        self.a.handle_action(self.a.tap_action(300,475));self.assertEqual(self.lamp.level,24)
        self.assertEqual(self.a.frame().size,(600,800))
        self.lamp.unavailable=True;self.a.light_view(refresh=True)
        self.a.handle_action(self.a.tap_action(300,475));self.assertIn('unavailable',self.a.light_message)
        self.a.frontlight=None;self.a.light_message=''
        self.assertIn('require a Kindle',phone.settings_page(self.a,'/test').decode())
    def test_http_auth_validation_sleep_and_system_readback(self):
        server=app.ThreadingHTTPServer(('127.0.0.1',0),self.a.handler())
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def request(path,values=None,origin=None):
            conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
            headers={'Origin':origin} if origin else {}
            conn.request('POST' if values is not None else 'GET',path,urllib.parse.urlencode(values) if values is not None else None,headers)
            response=conn.getresponse();result=response.status,response.read();conn.close();return result
        prefix='/'+self.a.token
        try:
            self.assertEqual(request('/wrong/frontlight.json')[0],404)
            self.assertEqual(json.loads(request(prefix+'/frontlight.json')[1])['level'],7)
            values=dict(action='frontlight',operation='set',level=10)
            self.assertEqual(request(prefix+'/manage-action',values)[0],403)
            values['csrf']=self.a.csrf
            self.assertEqual(request(prefix+'/manage-action',values,'http://evil.invalid')[0],403)
            self.assertEqual(self.lamp.level,7)
            self.assertEqual(request(prefix+'/manage-action',values)[0],303);self.assertEqual(self.lamp.level,10)
            values['level']=99;self.assertEqual(request(prefix+'/manage-action',values)[0],400)
            self.a.standby.set();values['level']=5;self.assertEqual(request(prefix+'/manage-action',values)[0],400)
            self.assertEqual(self.lamp.level,10)
            self.a.standby.clear()
            html=request(prefix+'/settings')[1].decode();self.assertIn('type="range"',html);self.assertNotIn('oninput=',html)
        finally: server.shutdown();server.server_close();thread.join()
