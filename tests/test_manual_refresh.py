import io,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]/'kindle-standalone';sys.path.insert(0,str(ROOT))
import app,renderer as ui
from store import atomic_json
class ManualRefreshTests(unittest.TestCase):
    def test_refresh_button_and_authenticated_callback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'data').mkdir();atomic_json(root/'data/agenda.json',dict(token='x'*32,revision=0,events=[],todos=[]))
            a=app.Application(root)
            for bounds,action in [(ui.MAIN_REFRESH,'refresh_all'),(ui.MAIN_PHONE,'pair'),(ui.MAIN_SETTINGS,'settings'),(ui.MAIN_EXIT,'quit')]:
                self.assertEqual(a.tap_action((bounds[0]+bounds[2])//2,735),action)
            a.remember_refresh_host('8.8.8.8',8767);self.assertFalse((root/'data/mac-refresh.json').exists())
            a.remember_refresh_host('192.168.1.2',8767)
            class Opener:
                def open(self,request,timeout):
                    self.request=request
                    return io.BytesIO(json.dumps(dict(calendar=True,reminders=True)).encode())
            opener=Opener()
            with patch.object(app.urllib.request,'build_opener',return_value=opener):
                a.handle_action('refresh_all');self.assertTrue(a.weather_wake.is_set())
                result=a.requests.get(timeout=3);a.handle_action(result)
            self.assertEqual(opener.request.get_header('X-kindle-token'),'x'*32)
            self.assertEqual(opener.request.full_url,'http://192.168.1.2:8767/refresh')
            self.assertEqual(a.state['refresh_message'],'Calendar & tasks updated');self.assertFalse(a.refresh_busy)
    def test_missing_mac_does_not_report_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'data').mkdir();atomic_json(root/'data/agenda.json',dict(token='x'*32,revision=0,events=[],todos=[]))
            a=app.Application(root);a.handle_action('refresh_all');a.handle_action(a.requests.get(timeout=3))
            self.assertIn('Mac unavailable',a.state['refresh_message']);self.assertTrue(a.weather_wake.is_set())
