"""Read the authorized Desk Buddy EventKit cache and mirror it to Kindle Desk."""
import argparse,collections,hashlib,ipaddress,json,re,sqlite3,subprocess,time
import urllib.request,urllib.error
from datetime import datetime,timedelta,timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parent
TZ=ZoneInfo('Asia/Shanghai')

def convert(events,today=None):
    today=today or datetime.now(TZ).date()
    lower=today-timedelta(days=40); upper=today+timedelta(days=100)
    result=[]; duplicates=collections.Counter()
    for event in sorted(events,key=lambda e:json.dumps(e,sort_keys=True,ensure_ascii=False)):
        start=datetime.fromtimestamp(float(event['start']),timezone.utc)
        end=datetime.fromtimestamp(float(event['end']),timezone.utc)
        if end<start: raise ValueError('Invalid source event interval')
        all_day=event.get('all_day',False)
        first=start.date() if all_day else start.astimezone(TZ).date()
        final=(end-timedelta(microseconds=1)).date() if all_day else max(start,end-timedelta(microseconds=1)).astimezone(TZ).date()
        final=max(first,final)
        signature=json.dumps([event.get('cal',''),event.get('title',''),event['start'],event['end'],bool(all_day)],ensure_ascii=False)
        ordinal=duplicates[signature]; duplicates[signature]+=1
        day=max(first,lower)
        while day<=min(final,upper):
            identity=hashlib.sha256((signature+'|'+str(ordinal)+'|'+day.isoformat()).encode()).hexdigest()[:32]
            clock='' if all_day else (start.astimezone(TZ).strftime('%H:%M') if day==first else '00:00')
            duration='All day' if all_day else start.astimezone(TZ).strftime('%m-%d %H:%M')+'–'+end.astimezone(TZ).strftime('%m-%d %H:%M')
            note=' · '.join(str(v) for v in ['Apple Calendar',event.get('cal',''),duration,event.get('location',''),'Edit in Apple Calendar'] if v)
            result.append(dict(id='apple-'+identity,date=day.isoformat(),time=clock,title=(str(event.get('title') or '(Untitled)').strip() or '(Untitled)')[:100],note=note[:200]))
            day+=timedelta(days=1)
    if len(result)>5000: raise ValueError('Too many calendar occurrences')
    return sorted(result,key=lambda e:(e['date'],e['time'],e['id']))

def snapshot(path):
    with sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,timeout=5) as db:
        row=db.execute('SELECT v FROM kv WHERE k=?',('cal_push_mac',)).fetchone()
    if not row: raise ValueError('Apple Calendar has not synced to Desk Buddy yet')
    data=json.loads(row[0])
    if not isinstance(data.get('events'),list) or not isinstance(data.get('at'),(int,float)):
        raise ValueError('Calendar source is incomplete')
    return data

def address_candidates(config):
    candidates=[config['address']]
    try:
        text=subprocess.check_output(['/usr/sbin/arp','-an'],text=True,timeout=5,stderr=subprocess.DEVNULL)
        normalize=lambda mac: ':'.join(p.zfill(2).lower() for p in mac.split(':'))
        for address,mac in re.findall(r'\((\d+\.\d+\.\d+\.\d+)\) at ([\da-f:]+)',text,re.I):
            if normalize(mac)==normalize(config['mac']) and address not in candidates: candidates.append(address)
    except (OSError,subprocess.SubprocessError): pass
    return [a for a in candidates if ipaddress.ip_address(a).is_private]

class Kindle:
    def __init__(self,address,token):
        self.base='http://'+address+':8766/'+token
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def request(self,path,data=None):
        body=json.dumps(data,ensure_ascii=False).encode() if data is not None else None
        req=urllib.request.Request(self.base+path,data=body,headers={'Content-Type':'application/json'})
        with self.opener.open(req,timeout=15) as response: return json.load(response)
    def sync(self,events,source_at,kind='calendar'):
        if kind not in ('calendar','reminders'): raise ValueError('Invalid sync kind')
        for attempt in range(3):
            credentials=self.request('/manager-state.json')
            state=self.request('/'+kind+'-sync.json')
            try:
                payload=dict(csrf=credentials['csrf'],revision=state['revision'],source_at=source_at,refresh_port=8767)
                payload['todos' if kind=='reminders' else 'events']=events
                return self.request('/'+kind+'-sync',payload)
            except urllib.error.HTTPError as error:
                if error.code not in (403,409) or attempt==2: raise
                time.sleep(.25)

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--config',type=Path,default=ROOT/'config.json'); args=parser.parse_args()
    config=json.loads(args.config.read_text())
    state_path=args.config.with_name('status.json')
    try:
        if config.get('start_calendar_bridge',False):
            running=subprocess.run(['/usr/bin/pgrep','-x','DeskBuddy'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            if running.returncode:
                subprocess.run(['/usr/bin/open','-g','-j','-a','/Applications/Desk Buddy.app'],check=True,timeout=15)
                time.sleep(5)
        source=snapshot(config['database']); events=convert(source['events'])
        error=None
        for address in address_candidates(config):
            try:
                result=Kindle(address,config['token']).sync(events,source['at']); break
            except (OSError,ValueError) as exc: error=exc
        else: raise error or ValueError('No Kindle address')
        status=dict(ok=True,checked_at=datetime.now(TZ).isoformat(),address=address,source_events=len(source['events']),imported_events=result['calendar_sync']['count'],revision=result['revision'])
        print('Calendar sync OK:',status['imported_events'],'occurrences, revision',status['revision'])
    except Exception as error:
        # Never log request URLs, tokens, or calendar content.
        status=dict(ok=False,checked_at=datetime.now(TZ).isoformat(),error=type(error).__name__,http_status=getattr(error,'code',None))
        print('Calendar sync waiting:',status['error'],status.get('http_status') or '')
    temporary=state_path.with_suffix('.tmp'); temporary.write_text(json.dumps(status,indent=2)); temporary.replace(state_path)
    return 0 if status['ok'] else 1

if __name__=='__main__': raise SystemExit(main())
