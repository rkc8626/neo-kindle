import unittest
from datetime import datetime,date,timezone
from sync import convert

def stamp(text): return datetime.fromisoformat(text).timestamp()

class ConversionTests(unittest.TestCase):
    def event(self,**values):
        base=dict(title='Meeting',start=stamp('2026-12-09T05:00:00+00:00'),end=stamp('2026-12-09T06:00:00+00:00'),all_day=False,cal='Work')
        base.update(values);return base
    def test_timezone_and_stable_ids_independent_of_order(self):
        a=self.event();b=self.event(title='Other')
        first=convert([a,b],date(2026,12,9))
        self.assertEqual(first,convert([b,a],date(2026,12,9)))
        self.assertEqual(first[0]['time'],'13:00')
        self.assertEqual(len({e['id'] for e in convert([a,a],date(2026,12,9))}),2)
    def test_all_day_end_exclusive_and_multiday(self):
        a=self.event(all_day=True,start=stamp('2026-12-09T00:00:00+00:00'),end=stamp('2026-12-11T00:00:00+00:00'))
        result=convert([a],date(2026,12,9))
        self.assertEqual([e['date'] for e in result],['2026-12-09','2026-12-10'])
        self.assertTrue(all(e['time']=='' for e in result))
    def test_timed_midnight_end_and_long_event_bounded(self):
        a=self.event(start=stamp('2026-12-09T15:00:00+00:00'),end=stamp('2026-12-09T16:00:00+00:00'))
        self.assertEqual(len(convert([a],date(2026,12,9))),1)
        a=self.event(all_day=True,start=stamp('2020-01-01T00:00:00+00:00'),end=stamp('2030-01-01T00:00:00+00:00'))
        self.assertEqual(len(convert([a],date(2026,12,9))),141)

if __name__=='__main__': unittest.main()
