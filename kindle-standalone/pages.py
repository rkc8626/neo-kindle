"""Server-rendered forms work in the old Kindle browser without JavaScript."""
from datetime import datetime
from html import escape
from urllib.parse import quote
from renderer import now, fmt_news_full

CSS='''*{box-sizing:border-box}body{margin:0;background:#fff;color:#111;font:20px/1.55 sans-serif}main{max-width:650px;margin:auto;padding:20px}h1{font-size:28px;margin:0 0 6px}h2{font-size:23px;margin:24px 0 12px}p{margin:8px 0}.muted{font-size:16px;color:#555}a{color:#111}label{display:block;margin:12px 0 5px;font-weight:bold}input,textarea{width:100%;font:20px sans-serif;border:2px solid #777;background:white;color:black;padding:10px;border-radius:0}textarea{height:85px}button,.button{display:inline-block;min-height:44px;border:2px solid #111;padding:8px 17px;margin:6px 6px 6px 0;background:#111;color:#fff;text-decoration:none;font:20px sans-serif;border-radius:0;cursor:pointer}.secondary{background:#fff;color:#111}.card{border-top:2px solid #111;padding:16px 0;word-wrap:break-word}.title{font-size:22px;font-weight:bold}.inline{display:inline}.notice{border:2px solid #111;padding:12px;margin:15px 0}.split{display:inline-block;width:47%;vertical-align:top;margin-right:2%}small{font-size:16px}'''

def layout(title,body,head_extra=''):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            +head_extra+'<title>'+escape(title)+'</title><style>'+CSS+'</style></head><body><main>'+body+'</main></body></html>').encode('utf-8')

def hidden(name,value):
    return '<input type="hidden" name="'+escape(name,quote=True)+'" value="'+escape(str(value),quote=True)+'">'

def page(data,prefix,csrf,device=False,edit_id='',delete_id='',message='',new_date=''):
    suffix='?device=kindle' if device else ''
    def form(action):
        return '<form method="post" action="'+prefix+'/action">'+hidden('csrf',csrf)+hidden('revision',data['revision'])+hidden('action',action)+hidden('device','kindle' if device else '')
    body='<h1>My schedule</h1><p class="muted">Saved on Kindle and visible even when your computer is off.</p>'
    if data.get('reminders_sync'):
        body+='<p class="muted">Apple Reminders syncs from your Mac. Complete or edit imported tasks in Apple Reminders.</p>'
    if message: body+='<p class="notice">'+escape(message)+'</p>'
    body+=form('display')+'<button type="submit">Dashboard</button></form>'
    body+='<p><a class="button secondary" href="'+prefix+'/todos'+suffix+'">Tasks</a></p>'
    if not device:
        body+='<p class="muted">Connect your phone or computer to the same Wi-Fi to manage events.</p>'
    if delete_id:
        entry=next((e for e in data['events'] if e['id']==delete_id),None)
        if entry:
            body+='<h2>Delete this event?</h2><p>'+escape(entry['title'])+'</p>'+form('delete')+hidden('id',delete_id)+'<button type="submit">Confirm delete</button><a class="button secondary" href="'+prefix+'/'+suffix+'">Keep</a></form>'
            return layout('Delete event',body)
    entry=next((e for e in data['events'] if e['id']==edit_id),None)
    try: default_date=datetime.strptime(new_date,'%Y-%m-%d').date().isoformat()
    except (ValueError,TypeError): default_date=now().date().isoformat()
    entry=entry or dict(id='',date=default_date,time='',title='',note='')
    body+='<h2>'+('Edit event' if entry['id'] else 'Add event')+'</h2>'+form('save')+hidden('id',entry['id'])
    for name,label,kind in (('date','Date','date'),('time','Time · empty for all day','time')):
        body+='<div class="split"><label for="'+name+'">'+label+'</label><input id="'+name+'" name="'+name+'" type="'+kind+'" value="'+escape(entry[name],quote=True)+'" placeholder="'+('2026-10-22' if name=='date' else '09:00')+'"></div>'
    body+='<label for="title">Content</label><input id="title" name="title" maxlength="100" value="'+escape(entry['title'],quote=True)+'">'
    body+='<label for="note">Note · optional</label><textarea id="note" name="note" maxlength="200">'+escape(entry.get('note',''))+'</textarea><button type="submit">Save event</button>'
    if entry['id']: body+='<a class="button secondary" href="'+prefix+'/'+suffix+'">Cancel edit</a>'
    body+='</form><h2>Saved events</h2>'
    if not data['events']: body+='<p class="muted">No events yet.</p>'
    for e in sorted(data['events'],key=lambda v:(v['date'],v.get('time',''),v['id'])):
        args=('device=kindle&' if device else '')
        body+='<div class="card"><div class="muted">'+escape(e['date']+' · '+(e.get('time') or 'All day'))+'</div><div class="title">'+escape(e['title'])+'</div>'
        if e.get('note'): body+='<p>'+escape(e['note'])+'</p>'
        body+='<a class="button secondary" href="'+prefix+'/?'+args+'edit='+quote(e['id'])+'">Edit</a><a class="button secondary" href="'+prefix+'/?'+args+'delete='+quote(e['id'])+'">Delete</a></div>'
    body+='<h2>Weather city</h2>'+form('city')+'<label for="city">Leave empty for automatic location</label><input id="city" name="city" maxlength="80" value="'+escape(data.get('city',''),quote=True)+'"><button type="submit">Save city</button></form><p class="muted">IP location is approximate. Weather needs internet; saved events work offline.</p>'
    body+='<h2>AI & finance</h2><p class="muted">Updates hourly. Shows 6 headlines; keeps up to 300 for 48 hours.</p><p><a class="button secondary" href="'+prefix+'/news'+suffix+'">Open news list</a></p>'
    return layout('Kindle Schedule',body)

def todo_page(data,prefix,csrf,device=False,edit_id='',delete_id='',message=''):
    from renderer import todo_items
    suffix='?device=kindle' if device else ''
    args='device=kindle&' if device else ''
    def form(action):
        return '<form method="post" action="'+prefix+'/action">'+hidden('csrf',csrf)+hidden('revision',data['revision'])+hidden('action',action)+hidden('device','kindle' if device else '')
    body='<h1>Tasks</h1><p class="muted">Completed tasks stay in the full list; the next task moves onto the home screen.</p>'
    if data.get('reminders_sync'):
        body+='<p class="muted">Apple Reminders syncs from your Mac. Complete or edit imported tasks in Apple Reminders.</p>'
    if message: body+='<p class="notice">'+escape(message)+'</p>'
    body+=form('display')+'<button type="submit">Dashboard</button><a class="button secondary" href="'+prefix+'/'+suffix+'">Schedule</a></form>'
    if delete_id:
        entry=next((e for e in data.get('todos',[]) if e['id']==delete_id),None)
        if entry and entry.get('source')=='apple-reminders':
            return layout('Apple Reminders',body+'<p>Edit or complete this task in Apple Reminders.</p>')
        if entry:
            body+='<h2>Delete this task?</h2><p>'+escape(entry['title'])+'</p>'+form('todo_delete')+hidden('id',delete_id)+'<button type="submit">Confirm delete</button><a class="button secondary" href="'+prefix+'/todos'+suffix+'">Keep</a></form>'
            return layout('Delete task',body)
    entry=next((e for e in data.get('todos',[]) if e['id']==edit_id),None)
    if entry and entry.get('source')=='apple-reminders':
        return layout('Apple Reminders',body+'<p>Edit or complete this task in Apple Reminders.</p>')
    if edit_id and entry is None: body+='<p class="notice">This task was deleted. You can add a new one below.</p>'
    entry=entry or dict(id='',title='',note='')
    body+='<h2>'+('Edit task' if entry['id'] else 'Add task')+'</h2>'+form('todo_save')+hidden('id',entry['id'])
    body+='<label for="title">Content</label><input id="title" name="title" maxlength="100" value="'+escape(entry['title'],quote=True)+'">'
    body+='<label for="note">Note · optional</label><textarea id="note" name="note" maxlength="200">'+escape(entry.get('note',''))+'</textarea><button type="submit">Save task</button></form>'
    for done,label in ((False,'Pending'),(True,'Completed')):
        items=todo_items(data,done)
        body+='<h2>'+label+' · '+str(len(items))+'</h2>'
        if not items: body+='<p class="muted">None yet.</p>'
        for item in items:
            title=escape(item['title'])
            body+='<div class="card"><div class="title">'+('<del>'+title+'</del>' if done else title)+'</div>'
            if item.get('note'): body+='<p>'+escape(item['note'])+'</p>'
            if done and item.get('completed_at'):
                body+='<p class="muted">Completed '+escape(item['completed_at'][:16].replace('T',' '))+'</p>'
            if item.get('source')=='apple-reminders':
                from renderer import reminder_label
                body+='<p class="muted">'+escape(reminder_label(item))+'<br>Edit or complete in Apple Reminders.</p></div>'
                continue
            body+=form('todo_state')+hidden('id',item['id'])+hidden('done','0' if done else '1')+'<button type="submit">'+('Restore task' if done else '□ Complete')+'</button></form>'
            body+='<a class="button secondary" href="'+prefix+'/todos?'+args+'edit='+quote(item['id'])+'">Edit</a><a class="button secondary" href="'+prefix+'/todos?'+args+'delete='+quote(item['id'])+'">Delete</a></div>'
    return layout('Kindle Tasks',body)

def news_page(items,news_at,prefix,error='',csrf='',device=False):
    stamp='Not updated yet'
    if news_at:
        try: stamp=datetime.fromisoformat(news_at).strftime('%m-%d %H:%M')
        except ValueError: pass
    suffix='?device=kindle' if device else ''
    body='<h1>AI & finance</h1><p class="muted">Updated '+stamp+' · Past 48 hours · updates hourly · tap to read</p>'
    body+=('<form method="post" action="'+prefix+'/action">'+hidden('csrf',csrf)+hidden('action','refresh_news')
           +hidden('device','kindle' if device else '')+'<button type="submit">Refresh now</button>'
           '<a class="button secondary" href="'+prefix+'/'+suffix+'">Back to schedule</a></form>')
    if error: body+='<p class="notice">'+escape(error)+'; showing the last saved content.</p>'
    if not items: body+='<p class="muted">Connecting to news. Please check again shortly.</p>'
    for i,item in enumerate(items,1):
        when=fmt_news_full(item.get('time'))
        meta=str(i)+' · '+escape(item.get('source') or '')+((' · '+when) if when else '')
        body+='<div class="card"><div class="muted">'+meta+'</div><a class="title" href="'+escape(item.get('url') or '',quote=True)+'">'+escape(item.get('name') or '')+'</a></div>'
    body+='<p style="margin-top:20px"><a class="button secondary" href="'+prefix+'/'+suffix+'">Back to schedule</a></p>'
    return layout('AI & finance',body,'<meta http-equiv="refresh" content="300">')

def error_page(message,prefix):
    return layout('Check the details', '<h1>Not saved</h1><p class="notice">'+escape(message)+'</p><a class="button" href="'+prefix+'/">Reopen schedule</a>')
