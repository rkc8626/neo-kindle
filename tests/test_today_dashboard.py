import copy,sys,tempfile,unittest
from datetime import datetime,timedelta
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'kindle-standalone'))
import app,renderer as ui
from store import atomic_json

class TodayDashboardTests(unittest.TestCase):
    def setUp(self):
        self.current=datetime(2026,12,9,11,0,tzinfo=ui.TZ)
        self.config=dict(token='d'*32,revision=0,settings={'dashboard_layout':'today'},city='',todos=[dict(id='t1',title='Review proposal',done=False)],events=[
            dict(id=str(i),date='2026-12-09',time=hour,title='Meeting '+hour,note='') for i,hour in enumerate(['08:00','09:00','10:00','11:00','14:00','16:00'])])
    def test_only_today_and_upcoming_window(self):
        self.config['events']+=[dict(id='future',date='2026-12-10',time='08:00',title='Tomorrow'),dict(id='all',date='2026-12-09',time='',title='Holiday')]
        items,total=ui.today_events(self.config,self.current)
        self.assertEqual(total,7)
        self.assertEqual([e['time'] for e in items],['10:00','11:00','14:00','16:00'])
        self.assertNotIn('future',[e['id'] for e in items])
        late=self.current.replace(hour=23)
        self.assertEqual([e['time'] for e in ui.today_events(self.config,late)[0]],['10:00','11:00','14:00','16:00'])
    def test_meetings_before_all_day_and_news_cannot_cover_layout(self):
        self.config['events']=self.config['events'][-2:]+[dict(id='all',date='2026-12-09',time='',title='Holiday')]
        self.assertEqual([e['id'] for e in ui.today_events(self.config,self.current)[0]],['4','5','all'])
        base=ui.render(self.config,{},self.current)
        with_news=ui.render(self.config,{'news':[{'name':'Hidden news'}],'panel':{'kind':'photo','path':'missing'}},self.current)
        self.assertEqual(base.tobytes(),with_news.tobytes())
    def test_taps_use_displayed_meetings_and_todos(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'data').mkdir();atomic_json(root/'data/agenda.json',self.config)
            a=app.Application(root)
            with patch.object(app,'now',return_value=self.current):
                a.frame(capture=True)
                self.assertEqual(a.tap_action(100,180),'weather')
                self.assertEqual(a.tap_action(100,215),('day','2026-12-09'))
                action=a.tap_action(200,265);self.assertEqual(action,('event',0))
                a.handle_action(action);self.assertEqual(a.event_item['time'],'10:00')
                a.mode='dashboard';a.frame(capture=True)
                a.handle_action(a.tap_action(45,568))
                self.assertTrue(a.store.read()['todos'][0]['done'])
                self.assertEqual(a.tap_action(350,735),'pair')
                self.assertEqual(a.tap_action(440,735),'settings')
                self.assertEqual(a.tap_action(530,735),'quit')
    def test_empty_today_does_not_fill_with_tomorrow(self):
        self.config['events']=[dict(id='future',date='2026-12-10',time='08:00',title='Tomorrow')]
        self.assertEqual(ui.today_events(self.config,self.current),([],0))
        self.assertEqual(ui.render(self.config,{},self.current).size,(600,800))

if __name__=='__main__':unittest.main()
