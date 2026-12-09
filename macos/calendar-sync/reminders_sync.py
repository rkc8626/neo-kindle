"""Mirror incomplete Apple Reminders to Kindle without modifying Apple data."""
import argparse,hashlib,json,math,subprocess,time
from datetime import datetime
from pathlib import Path
from sync import Kindle,address_candidates,TZ

ROOT=Path(__file__).resolve().parent

def convert_reminders(rows):
    if not isinstance(rows,list) or len(rows)>5000: raise ValueError('Invalid reminder count')
    result=[]; seen=set()
    for row in rows:
        if not isinstance(row,dict): raise ValueError('Invalid reminder')
        identity=row.get('id')
        if not isinstance(identity,str) or not identity or identity in seen: raise ValueError('Missing or duplicate reminder ID')
        seen.add(identity)
        title=row.get('title') or '(Untitled)'; note=row.get('note') or ''; name=row.get('list') or ''
        if not all(isinstance(x,str) for x in (title,note,name)): raise ValueError('Invalid reminder text')
        priority=row.get('priority',0)
        if type(priority)!=int or not 0<=priority<=9: raise ValueError('Invalid reminder priority')
        due=row.get('due_date',''); clock=row.get('due_time','')
        if not isinstance(due,str) or not isinstance(clock,str): raise ValueError('Invalid due date')
        if due: due=datetime.strptime(due,'%Y-%m-%d').date().isoformat()
        if clock:
            if not due: raise ValueError('Due time needs a date')
            clock=datetime.strptime(clock,'%H:%M').strftime('%H:%M')
        result.append(dict(id='reminder-'+hashlib.sha256(identity.encode()).hexdigest()[:32],title=(title.strip() or '(Untitled)')[:100],note=note[:200],list=name[:80],priority=priority,due_date=due,due_time=clock))
    return sorted(result,key=lambda r:r['id'])

def export_snapshot(folder,helper):
    started=time.time()
    subprocess.run(['/usr/bin/open','-g','-W',str(helper)],check=True,timeout=35,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    status=json.loads((folder/'reminders-export-status.json').read_text())
    if not status.get('ok') or status.get('checked_at',0)<started: raise ValueError('Reminders export unavailable; existing Kindle tasks preserved')
    source=json.loads((folder/'reminders-snapshot.json').read_text())
    if source.get('checked_at',0)<started or type(source.get('at')) not in (int,float) or not math.isfinite(source['at']) or source['at']<=0: raise ValueError('Invalid reminders snapshot')
    return source

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--config',type=Path,default=ROOT/'config.json');args=parser.parse_args()
    folder=args.config.parent
    try:
        config=json.loads(args.config.read_text())
        helper=Path.home()/'Applications/Kindle Reminders Bridge.app'
        source=export_snapshot(folder,helper); todos=convert_reminders(source['reminders'])
        error=None
        for address in address_candidates(config):
            try:
                result=Kindle(address,config['token']).sync(todos,source['at'],kind='reminders');break
            except (OSError,ValueError) as exc:error=exc
        else:raise error or ValueError('No Kindle address')
        status=dict(ok=True,checked_at=datetime.now(TZ).isoformat(),imported_tasks=result['reminders_sync']['count'],revision=result['revision'])
        print('Reminders sync OK:',status['imported_tasks'],'tasks, revision',status['revision'])
    except Exception as error:
        status=dict(ok=False,checked_at=datetime.now(TZ).isoformat(),error=type(error).__name__,http_status=getattr(error,'code',None))
        print('Reminders sync waiting:',status['error'],status.get('http_status') or '')
    path=folder/'reminders-status.json';temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(status,indent=2));temporary.replace(path)
    return 0 if status['ok'] else 1

if __name__=='__main__':raise SystemExit(main())
