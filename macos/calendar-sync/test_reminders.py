import copy,json,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reminders_sync import convert_reminders,export_snapshot
class RemindersTests(unittest.TestCase):
    def test_stable_ids_edits_unicode_due_dates_and_limits(self):
        rows=[dict(id='apple-id',title='重要任务',note='x'*300,list='Work',priority=1,due_date='2026-12-09',due_time='09:30')]
        before=copy.deepcopy(rows);first=convert_reminders(rows)[0]
        rows[0]['title']='Updated'
        self.assertEqual(first['id'],convert_reminders(rows)[0]['id'])
        self.assertEqual(first['title'],'重要任务');self.assertEqual(len(first['note']),200)
        self.assertEqual(first['due_time'],'09:30');self.assertEqual(before[0]['note'],'x'*300)
    def test_invalid_snapshot_cannot_become_empty(self):
        for rows in [None,[dict(title='Missing ID')],[dict(id='a'),dict(id='a')],[dict(id='a',due_date='2026-02-30')],[dict(id='a',priority=99)]]:
            with self.assertRaises(ValueError):convert_reminders(rows)
        self.assertEqual(convert_reminders([]),[])
    def test_failed_or_old_export_is_not_uploaded(self):
        with tempfile.TemporaryDirectory() as tmp,patch('reminders_sync.subprocess.run'):
            folder=Path(tmp)
            for status in [dict(ok=False,checked_at=time.time()+5),dict(ok=True,checked_at=1)]:
                (folder/'reminders-export-status.json').write_text(json.dumps(status))
                with self.assertRaises(ValueError):export_snapshot(folder,'helper')
