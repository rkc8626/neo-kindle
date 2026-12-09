import copy,re,sys,tempfile,unittest
from datetime import datetime,timezone,timedelta
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'kindle-standalone'))
import app,renderer as ui,phone,pages,native_input
from store import atomic_json,DEFAULT_SETTINGS

class EnglishWorldClockTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);(self.root/'data').mkdir()
        self.config=dict(token='x'*32,revision=0,city='Nanjing',settings=dict(DEFAULT_SETTINGS,dashboard_layout='today'),events=[],todos=[])
        atomic_json(self.root/'data/agenda.json',self.config)
        self.a=app.Application(self.root)
    def tearDown(self):self.temp.cleanup()
    def test_four_clocks_dates_and_summer_offsets(self):
        winter=ui.world_times(datetime(2026,12,9,4,20,tzinfo=timezone.utc))
        self.assertEqual([x.strftime('%m-%d %H:%M') for _,x in winter],['12-08 23:20','12-08 20:20','12-09 12:20','12-09 05:20'])
        summer=ui.world_times(datetime(2026,7,1,12,tzinfo=timezone.utc))
        self.assertEqual([x.utcoffset().total_seconds()/3600 for _,x in summer],[-4,-7,8,2])
    def test_us_and_europe_change_on_different_days(self):
        for zone,before,after in [('America/New_York','2026-03-08T06:59:00+00:00','2026-03-08T07:00:00+00:00'),('Europe/Paris','2026-03-29T00:59:00+00:00','2026-03-29T01:00:00+00:00')]:
            z=ui.world_zone(zone)
            self.assertEqual(datetime.fromisoformat(before).astimezone(z).strftime('%H:%M'),'01:59')
            self.assertEqual(datetime.fromisoformat(after).astimezone(z).strftime('%H:%M'),'03:00')
        between=ui.world_times(datetime(2026,3,15,12,tzinfo=timezone.utc))
        self.assertEqual([m.utcoffset().total_seconds()/3600 for _,m in between],[-4,-7,8,1])
    def test_navigation_countdown_units_and_minute_refresh(self):
        self.a.handle_action(self.a.tap_action(280,45));self.assertEqual(self.a.mode,'world_clock')
        now=datetime(2026,12,9,12,20,tzinfo=ui.TZ)
        self.assertNotEqual(self.a.display_stamp(now),self.a.display_stamp(now+timedelta(minutes=1)))
        self.a.handle_action(self.a.tap_action(100,750));self.assertEqual(self.a.mode,'dashboard')
        self.a.handle_action(self.a.tap_action(490,45));self.assertEqual(self.a.mode,'pomodoro')
        self.a.handle_action('pomodoro_toggle');self.assertEqual(self.a.pomodoro.state,'running')
        self.a.handle_action('pomodoro_toggle');self.a.handle_action('dashboard');self.a.handle_action('weather')
        self.a.handle_action(self.a.tap_action(490,750))
        self.assertEqual(self.a.preferences()['temperature_unit'],'F')
        self.assertEqual(app.Application(self.root).preferences()['temperature_unit'],'F')
    def test_temperature_conversion_is_complete_and_does_not_mutate_cache(self):
        raw=dict(weather=dict(current=dict(temperature_2m=0,apparent_temperature=-10),daily=dict(temperature_2m_min=[-40,0,None],temperature_2m_max=[10,20,30])))
        before=copy.deepcopy(raw);f=ui.weather_in_unit(raw,'F')
        self.assertEqual(f['weather']['current'],dict(temperature_2m=32,apparent_temperature=14))
        self.assertEqual(f['weather']['daily']['temperature_2m_min'],[-40,32,None])
        self.assertEqual(f['weather']['daily']['temperature_2m_max'],[50,68,86])
        self.assertEqual(raw,before);self.assertEqual(ui.weather_in_unit(f,'F'),f)
        self.assertEqual(ui.weather_in_unit(f,'C')['weather'],raw['weather'])
    def test_english_screens_and_phone_pages_preserve_user_content(self):
        texts=[];original=ui.ImageDraw.ImageDraw.text
        def record(draw,xy,text,*args,**kwargs):
            texts.append(str(text));return original(draw,xy,text,*args,**kwargs)
        with patch.object(ui.ImageDraw.ImageDraw,'text',record):
            for mode in ['dashboard','world_clock','pomodoro','weather','calendar','todos','agenda','settings','wifi','screensaver','module_picker']:
                self.a.mode=mode;self.a.frame(capture=True)
            for section in ui.SETTINGS_TABS:ui.render_settings(self.a.store.read(),{},page=section)
            for kind in ['event','todo','city','wifi']:
                form=native_input.NativeForm(kind,0);self.assertEqual(form.language,'en');native_input.render(form)
        self.assertFalse([t for t in texts if re.search('[\u4e00-\u9fff]',t)])
        for view in [phone.home,phone.settings_page,phone.module_page,phone.photos_page]:
            html=view(self.a,'/token').decode();self.assertNotRegex(html,'[\u4e00-\u9fff]');self.assertIn('lang="en"',html)
        for html in [pages.page(self.a.store.read(),'/token','csrf'),pages.todo_page(self.a.store.read(),'/token','csrf')]:
            self.assertNotRegex(html.decode(),'[\u4e00-\u9fff]')
        saved=self.a.store.change(0,'save',dict(title='客户会议',date='2026-12-09',time='10:00',note='原始备注'))
        self.assertEqual(saved['events'][0]['title'],'客户会议')
        self.assertIn('客户会议',pages.page(saved,'/token','csrf').decode())

if __name__=='__main__':unittest.main()
