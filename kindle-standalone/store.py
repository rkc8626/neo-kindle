"""Shared, versioned agenda storage for Kindle, browsers and USB editing."""
import copy, json, os, secrets, threading
from datetime import datetime, timezone, timedelta
from pathlib import Path
from contextlib import contextmanager

@contextmanager
def disk_lock(path):
    with Path(path).open('a+b') as handle:
        if os.name=='nt':
            import msvcrt
            if handle.tell()==0: handle.write(b'0'); handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(),msvcrt.LK_LOCK,1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(),fcntl.LOCK_EX)
        try: yield
        finally:
            if os.name=='nt':
                handle.seek(0)
                msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
            else: fcntl.flock(handle.fileno(),fcntl.LOCK_UN)

DEFAULT_SETTINGS={
    'dashboard_layout':'classic',
    'temperature_unit':'C',
    'time_format':'24',
    'news_wallstreetcn':True,
    'news_eastmoney':True,
    'idle_minutes':15,
    'standby_wifi':True,
    'weather_interval':15,
    'full_refresh':10,
    'panel_module':'finance',
    'module_interval':30,
    'sleep_display':'calendar',
    'panel_photo':'',
    'standby_photo':'',
}
BOOLEAN_SETTINGS={'news_wallstreetcn','news_eastmoney','standby_wifi'}
CHOICE_SETTINGS={
    'dashboard_layout':('classic','today'),
    'temperature_unit':('C','F'),
    'time_format':('12','24'),
    'idle_minutes':(0,5,15,30,60),
    'weather_interval':(15,30,60),
    'full_refresh':(5,10,20,50),
    'panel_module':('finance','news','weibo','usage','photo'),
    'module_interval':(15,30,60),
    'sleep_display':('calendar','photo'),
}

def setting_value(key,value):
    if key=='panel_module' and value in ('codex','deepseek'): value='usage'
    if key in ('panel_photo','standby_photo'):
        import re
        if isinstance(value,str) and (not value or re.fullmatch(r'[a-f0-9]{24}',value)): return value
    elif key in BOOLEAN_SETTINGS:
        if value in (True,'1','true','on'): return True
        if value in (False,'0','false','off'): return False
    elif key in CHOICE_SETTINGS:
        choices=CHOICE_SETTINGS[key]
        for choice in choices:
            if value==choice or str(value)==str(choice): return choice
    else: raise ValueError('Unknown setting.')
    raise ValueError('Invalid setting value.')

class Conflict(ValueError):
    pass

def event_fields(data):
    date=datetime.strptime(str(data.get('date','')).strip(),'%Y-%m-%d').date().isoformat()
    clock=str(data.get('time','')).strip()
    if clock: clock=datetime.strptime(clock,'%H:%M').strftime('%H:%M')
    title=str(data.get('title','')).strip()
    note=str(data.get('note','')).strip()
    if not title: raise ValueError('Enter an event title.')
    if len(title)>100 or len(note)>200: raise ValueError('Title limit: 100 characters; note limit: 200.')
    return dict(date=date,time=clock,title=title,note=note)

def atomic_json(path, value):
    path=Path(path)
    temporary=path.with_suffix('.tmp')
    with temporary.open('w',encoding='utf-8',newline='\n') as output:
        json.dump(value,output,ensure_ascii=False,indent=2)
        output.flush()
        os.fsync(output.fileno())
    os.replace(str(temporary),str(path))

class Store:
    def __init__(self,path):
        self.path=Path(path)
        self.lock=threading.RLock()

    def read(self):
        with self.lock:
            result=json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(result.get('events'),list): raise ValueError('Invalid event data.')
            result.setdefault('revision',0)
            result.setdefault('todos',[])
            if not isinstance(result['todos'],list): raise ValueError('Invalid task data.')
            settings=result.setdefault('settings',{})
            if not isinstance(settings,dict): raise ValueError('Invalid settings data.')
            for key,default in DEFAULT_SETTINGS.items():
                settings[key]=setting_value(key,settings.get(key,default))
            return result

    def sync_calendar(self,revision,events,source_at):
        """Atomically replace only the Apple Calendar snapshot; keep local data."""
        import math,re
        source='apple-mac'
        if not isinstance(events,list) or len(events)>5000:
            raise ValueError('Invalid calendar event count.')
        if not isinstance(source_at,(int,float)) or not math.isfinite(source_at) or source_at<=0:
            raise ValueError('Invalid calendar timestamp.')
        clean=[]; seen=set()
        for item in events:
            if not isinstance(item,dict): raise ValueError('Invalid calendar entry.')
            identity=item.get('id','')
            if not isinstance(identity,str) or not re.fullmatch(r'apple-[a-f0-9]{32}',identity) or identity in seen:
                raise ValueError('Invalid or duplicate calendar ID.')
            seen.add(identity)
            entry=event_fields(item); entry.update(id=identity,source=source)
            clean.append(entry)
        clean.sort(key=lambda e:(e['date'],e['time'],e['id']))
        with self.lock,disk_lock(self.path.with_suffix('.lock')):
            value=self.read()
            if int(revision)!=value['revision']: raise Conflict('Content changed. Retry sync.')
            previous=value.get('calendar_sync',{})
            if source_at<previous.get('source_at',0): raise Conflict('Ignoring an older calendar snapshot.')
            local=[e for e in value['events'] if e.get('source')!=source]
            before=sorted((e for e in value['events'] if e.get('source')==source),key=lambda e:(e['date'],e['time'],e['id']))
            if clean==before and source_at==previous.get('source_at'):
                return copy.deepcopy(value)
            value['events']=local+clean
            value['calendar_sync']=dict(source=source,source_at=source_at,count=len(clean),received_at=datetime.now(timezone.utc).isoformat())
            value['revision']+=1
            atomic_json(self.path.with_suffix('.backup.json'),self.read())
            atomic_json(self.path,value)
            return copy.deepcopy(value)

    def sync_reminders(self,revision,todos,source_at):
        """Replace the read-only Apple Reminders snapshot, preserving local tasks."""
        import math,re
        source='apple-reminders'
        if not isinstance(todos,list) or len(todos)>5000: raise ValueError('Invalid reminders count.')
        if type(source_at) not in (int,float) or not math.isfinite(source_at) or source_at<=0: raise ValueError('Invalid reminders timestamp.')
        clean=[]; seen=set()
        for item in todos:
            if not isinstance(item,dict): raise ValueError('Invalid reminder.')
            identity=item.get('id','')
            if not isinstance(identity,str) or not re.fullmatch(r'reminder-[a-f0-9]{32}',identity) or identity in seen: raise ValueError('Invalid or duplicate reminder ID.')
            seen.add(identity)
            title=item.get('title'); note=item.get('note',''); calendar=item.get('list','')
            if not isinstance(title,str) or not title.strip() or len(title)>100: raise ValueError('Invalid reminder title.')
            if not isinstance(note,str) or len(note)>200 or not isinstance(calendar,str) or len(calendar)>80: raise ValueError('Invalid reminder text.')
            priority=item.get('priority',0)
            if type(priority)!=int or not 0<=priority<=9: raise ValueError('Invalid reminder priority.')
            due=item.get('due_date',''); clock=item.get('due_time','')
            if not isinstance(due,str) or not isinstance(clock,str): raise ValueError('Invalid due date.')
            if due: due=datetime.strptime(due,'%Y-%m-%d').date().isoformat()
            if clock:
                if not due: raise ValueError('Time requires a due date.')
                clock=datetime.strptime(clock,'%H:%M').strftime('%H:%M')
            clean.append(dict(id=identity,source=source,title=title.strip(),note=note,list=calendar,priority=priority,due_date=due,due_time=clock,done=False,completed_at=''))
        clean.sort(key=lambda t:(t['priority'] or 10,t['due_date'] or '9999-12-31',t['due_time'] or '23:59',t['title'].casefold(),t['id']))
        with self.lock,disk_lock(self.path.with_suffix('.lock')):
            value=self.read()
            if int(revision)!=value['revision']: raise Conflict('Content changed. Retry sync.')
            previous=value.get('reminders_sync',{})
            if source_at<previous.get('source_at',0): raise Conflict('Ignoring an older reminders snapshot.')
            before=[t for t in value['todos'] if t.get('source')==source]
            if clean==before and source_at==previous.get('source_at'): return copy.deepcopy(value)
            local=[t for t in value['todos'] if t.get('source')!=source]
            if any(t.get('id') in seen for t in local): raise ValueError('Reminder ID conflicts with a local task.')
            value['todos']=clean+local
            value['reminders_sync']=dict(source=source,source_at=source_at,count=len(clean),received_at=datetime.now(timezone.utc).isoformat())
            value['revision']+=1
            atomic_json(self.path.with_suffix('.backup.json'),self.read())
            atomic_json(self.path,value)
            return copy.deepcopy(value)

    def change(self,revision,action,data):
        with self.lock, disk_lock(self.path.with_suffix('.lock')):
            value=self.read()
            if int(revision)!=value['revision']:
                raise Conflict('Content changed elsewhere. Reopen the page before editing.')
            if action in ('save','delete'):
                identity=str(data.get('id',''))
                old=next((e for e in value['events'] if e['id']==identity),None)
                if identity and old is None: raise Conflict('This event was deleted. Refresh the list.')
                if action=='delete':
                    if not identity: raise ValueError('No event selected.')
                    value['events']=[e for e in value['events'] if e['id']!=identity]
                else:
                    entry=event_fields(data)
                    entry['id']=identity or secrets.token_hex(6)
                    value['events']=[e for e in value['events'] if e['id']!=identity]+[entry]
            elif action in ('todo_save','todo_state','todo_delete'):
                identity=str(data.get('id',''))
                old=next((e for e in value['todos'] if e['id']==identity),None)
                if identity and old is None: raise Conflict('This task was deleted. Refresh the list.')
                if old and old.get('source')=='apple-reminders': raise ValueError('Edit or complete this task in Apple Reminders.')
                if action=='todo_save':
                    title=str(data.get('title','')).strip()
                    note=str(data.get('note','')).strip()
                    if not title or len(title)>100 or len(note)>200:
                        raise ValueError('Enter a task, up to 100 characters; notes up to 200.')
                    entry=dict(old) if old else dict(id=secrets.token_hex(6),done=False,completed_at='')
                    entry.update(title=title,note=note)
                    if old: value['todos']=[entry if e['id']==identity else e for e in value['todos']]
                    else: value['todos'].append(entry)
                elif not old: raise ValueError('No task selected.')
                elif action=='todo_delete': value['todos']=[e for e in value['todos'] if e['id']!=identity]
                else:
                    if str(data.get('done','')) not in ('0','1'): raise ValueError('Invalid task status.')
                    done=str(data['done'])=='1'
                    if old.get('done',False)==done: return copy.deepcopy(value)
                    old['done']=done
                    old['completed_at']=datetime.now(timezone(timedelta(hours=8))).isoformat() if done else ''
            elif action=='city':
                city=str(data.get('city','')).strip()
                if len(city)>80: raise ValueError('City name is too long.')
                value['city']=city
            elif action=='settings':
                updates=data.get('settings')
                if not isinstance(updates,dict) or not updates: raise ValueError('Select a setting to change.')
                for key,item in updates.items():
                    if key not in DEFAULT_SETTINGS: raise ValueError('Unknown setting.')
                    value['settings'][key]=setting_value(key,item)
                if 'city' in data:
                    city=str(data['city']).strip()
                    if len(city)>80: raise ValueError('City name is too long.')
                    value['city']=city
            elif action=='setting':
                key=str(data.get('key',''))
                if key not in DEFAULT_SETTINGS: raise ValueError('Unknown setting.')
                updated=setting_value(key,data.get('value'))
                if value['settings'][key]==updated: return copy.deepcopy(value)
                value['settings'][key]=updated
            else: raise ValueError('Unsupported action.')
            value['revision']+=1
            atomic_json(self.path.with_suffix('.backup.json'),self.read())
            atomic_json(self.path,value)
            return copy.deepcopy(value)


def initialize_data(path):
    """First boot only: each installation gets its own random pairing credential."""
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with disk_lock(path.with_suffix('.lock')):
        if path.exists():
            value=Store(path).read()
            if not isinstance(value.get('token'),str) or len(value['token'])<32:
                raise ValueError('Invalid saved credentials. Restore from backup; original data is unchanged.')
            return False
        atomic_json(path,dict(revision=0,token=secrets.token_hex(24),city='',events=[],todos=[]))
        return True
