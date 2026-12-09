"""Responsive, dependency-free phone control panel. Mutations use CSRF forms."""
import json,time
from html import escape as e
from urllib.parse import quote
from datetime import datetime
import pages,modules
from renderer import TZ

CSS='''
:root{color-scheme:light;--ink:#182521;--muted:#68756e;--green:#255b47;--line:#dce2d9;--paper:#f4f5ef}*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei","PingFang SC",sans-serif}main{max-width:860px;margin:auto;padding:24px 20px 108px}a{color:var(--green);text-underline-offset:3px}h1{font-size:30px;line-height:1.2;letter-spacing:-.8px;margin:0 0 10px}h2{font-size:20px;margin:0 0 12px}h3{font-size:17px;margin:0 0 8px}p{margin:8px 0}.muted,small{font-size:13px;color:var(--muted)}.eyebrow{font-size:11px;letter-spacing:2px;font-weight:700;color:var(--green);margin-bottom:10px}.masthead{display:flex;align-items:center;justify-content:space-between;margin-bottom:28px}.brand{font-size:15px;font-weight:800;text-decoration:none;letter-spacing:.5px}.badge{font-size:12px;padding:5px 9px;border-radius:20px;background:#e4ebdf}.intro{margin:0 0 24px}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.card{background:#fff;border:1px solid var(--line);border-radius:18px;padding:20px;margin:14px 0;word-wrap:break-word;overflow-wrap:anywhere}.grid>.card{margin:0}.metric{font-size:30px;line-height:1.2;font-weight:700}.preview{display:flex;gap:22px;align-items:center}.preview img{width:132px;max-width:42%;border:8px solid #26312d;border-radius:9px;box-shadow:0 7px 16px #18252120}.preview>div{min-width:0}.section{margin:26px 0 13px}.title{font-size:18px;font-weight:700}.notice{background:#e4edde;border:1px solid #c9d8c3;border-radius:12px;padding:13px 15px;margin:16px 0}.error{background:#fff0ed;border-color:#e7c7bd;color:#7b382c}.button,button{display:inline-flex;justify-content:center;align-items:center;gap:8px;min-height:46px;padding:11px 17px;margin:8px 6px 0 0;border:1px solid var(--green);border-radius:11px;background:var(--green);color:white;text-decoration:none;font-family:inherit;font-size:15px;font-weight:600;line-height:1.4;cursor:pointer}.secondary{background:white;color:var(--green);border-color:var(--line)}.danger{background:#fff;color:#9d4031;border-color:#dfc6bd}label{display:block;font-weight:600;font-size:14px;margin:16px 0 7px}input,select,textarea{display:block;width:100%;padding:12px;border:1px solid #cbd4c8;border-radius:10px;background:#fff;color:var(--ink);font-family:inherit;font-size:16px;line-height:1.45;min-width:0}textarea{min-height:90px;resize:vertical}input[type=radio]{display:inline-block;width:18px;height:18px;margin:0 10px 0 0;accent-color:var(--green)}input[type=hidden]{display:none}.choice{display:flex;gap:12px;align-items:flex-start;border:1px solid var(--line);border-radius:13px;background:#fff;padding:15px;margin:10px 0;cursor:pointer}.choice:has(input:checked){border-color:var(--green);background:#f0f5ec;box-shadow:0 0 0 1px var(--green)}.choice input{margin-top:4px;flex:none}.choice span{min-width:0}.choice strong{display:block;font-size:16px}.choice small{display:block;font-weight:400;margin-top:5px}.inline{display:inline}.split{display:inline-block;width:47%;margin-right:2%;vertical-align:top}.nav{position:fixed;bottom:0;left:0;right:0;z-index:10;display:flex;justify-content:center;gap:2px;background:#fffffff5;border-top:1px solid var(--line);padding:10px 10px calc(10px + env(safe-area-inset-bottom));backdrop-filter:blur(10px)}.nav a{display:flex;align-items:center;justify-content:center;flex-direction:column;gap:4px;width:86px;max-width:20%;font-size:11px;text-decoration:none;color:var(--muted);padding:6px 0;border-radius:10px}.nav a.active{color:var(--green);background:#edf3e9;font-weight:700}svg{width:21px;height:21px;vertical-align:middle;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}.photo{width:100%;height:150px;object-fit:contain;background:#fafafa;border-radius:10px}.photo-card .button,.photo-card button{width:100%;margin-right:0;padding:9px;font-size:13px}.progress{background:#e4e9df;height:9px;border-radius:8px;overflow:hidden;margin:8px 0 16px}.progress span{display:block;background:var(--green);height:100%}.code{overflow-wrap:anywhere;font:13px/1.5 monospace;background:#eef1e9;padding:10px;border-radius:8px}details summary{cursor:pointer;font-weight:600}details[open] summary{margin-bottom:12px}.row{display:flex;align-items:center;justify-content:space-between;gap:14px}.text-link{font-size:13px}.footer-note{margin-top:25px;font-size:12px;color:var(--muted)}@media(min-width:700px){main{padding:30px 28px 110px}.preview img{width:170px}.modules-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}.choice{margin:0}}@media(max-width:360px){main{padding:20px 14px 100px}.card{padding:16px}.preview{gap:14px}.grid{gap:10px}.button,button{padding:10px 12px}h1{font-size:27px}}
'''
ICONS={
 'home':'<path d="M3 10 12 3l9 7v10H3Z"/><path d="M9 20v-7h6v7"/>',
 'modules':'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
 'calendar':'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v5m10-5v5M3 11h18m-13 5h2m4 0h2"/>',
 'todo':'<path d="m4 6 2 2 3-4m3 3h8M4 13h4m4 0h8M4 19h4m4 0h8"/>',
 'settings':'<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="8" cy="6" r="2"/><circle cx="16" cy="12" r="2"/><circle cx="10" cy="18" r="2"/>',
}
def icon(name): return '<svg viewBox="0 0 24 24" aria-hidden="true">'+ICONS.get(name,ICONS['modules'])+'</svg>'
def nav(prefix,active):
    return '<nav class="nav" aria-label="Main navigation">'+''.join('<a '+('class="active" aria-current="page" ' if key==active else '')+'href="'+prefix+path+'">'+icon(key)+'<span>'+label+'</span></a>' for key,path,label in [('home','/manage','Dashboard'),('modules','/modules','Module'),('calendar','/','Schedule'),('todo','/todos','Task'),('settings','/settings','Settings')])+'</nav>'
def shell(title,body,prefix,active='home',message=''):
    head='<div class="masthead"><a class="brand" href="'+prefix+'/manage">Kindle Desk</a><span class="badge">Local manager</span></div>'
    if message: head+='<div class="notice" role="status">'+e(message)+'</div>'
    doc=pages.layout(title,head+body+nav(prefix,active),'<script src="'+prefix+'/manager.js" defer></script>')
    return doc.decode('utf-8').replace('</head>','<style>'+CSS+'</style></head>').encode('utf-8')
def wrap_legacy(payload,prefix,active):
    text=payload.decode('utf-8').replace('</head>','<style>'+CSS+'</style></head>')
    text=text.replace('<main>','<main><div class="masthead"><a class="brand" href="'+prefix+'/manage">Kindle Desk</a><span class="badge">Local manager</span></div>',1)
    return text.replace('</main>',nav(prefix,active)+'</main>').encode('utf-8')
def form(prefix,csrf,revision,action):
    return '<form method="post" action="'+prefix+'/manage-action">'+pages.hidden('csrf',csrf)+pages.hidden('revision',revision)+pages.hidden('action',action)
def field(name,label,value,kind='text',extra=''):
    return '<label for="'+name+'">'+label+'</label><input id="'+name+'" name="'+name+'" type="'+kind+'" value="'+e(str(value),quote=True)+'" '+extra+'>'
def select(name,label,value,options):
    return '<label for="'+name+'">'+label+'</label><select id="'+name+'" name="'+name+'">'+''.join('<option value="'+e(str(key),quote=True)+'"'+(' selected' if str(key)==str(value) else '')+'>'+e(title)+'</option>' for key,title in options)+'</select>'
def dated(value):
    value=modules.stamp(value)
    return datetime.fromtimestamp(value,TZ).strftime('%m-%d %H:%M') if value else 'Not synced yet'

def home(app,prefix,message=''):
    config=app.store.read(); panel=app.panel_view(config); battery=app.state.get('battery')
    wifi,_,_,_=app.wifi_view()
    body='<div class="intro"><div class="eyebrow">YOUR KINDLE, AT A GLANCE</div><h1>My dashboard</h1><p class="muted">Manage events, tasks and what your Kindle displays.</p></div>'
    body+='<section class="card preview"><img src="'+prefix+'/frame.png" alt="Current Kindle screen"><div><span class="badge">'+e('Sleeping' if app.standby.is_set() else 'Live')+'</span><h2 style="margin-top:15px">'+e(panel['title'])+'</h2><p class="muted">'+(str(battery)+'% Battery' if battery is not None else 'BatteryUnavailable')+'</p><a class="button" href="'+prefix+'/modules">Change module</a><a class="text-link" href="'+prefix+'/frame.png">Full-size preview</a></div></section>'
    pending=sum(not row.get('done') for row in config['todos'])
    body+='<div class="grid"><a class="card" href="'+prefix+'/" style="text-decoration:none"><div class="muted">Saved events</div><div class="metric">'+str(len(config['events']))+'</div></a><a class="card" href="'+prefix+'/todos" style="text-decoration:none"><div class="muted">Pending tasks</div><div class="metric">'+str(pending)+'</div></a></div>'
    body+='<section class="card"><div class="row"><div><h2>A photo for your desk</h2><p class="muted">Photos, artwork and information cards for e-ink.</p></div>'+icon('modules')+'</div><a class="button secondary" href="'+prefix+'/photos">Manage photos</a></section>'
    body+='<section class="card"><h2>Display & sleep</h2><p class="muted">Weather city, refresh rate, sleep and Wi-Fi.</p><a class="button secondary" href="'+prefix+'/settings">Open settings</a></section>'
    body+='<section class="card"><div class="row"><h2>Current Wi-Fi</h2><span class="badge">'+('Connected' if wifi.get('connected') else 'Disconnected' if wifi.get('enabled') else 'Off' if wifi.get('enabled') is False else 'Reading')+'</span></div><p class="metric network-name">'+e(wifi.get('ssid') or 'Network name unavailable')+'</p><p class="muted">Device address · '+e(app.address or wifi.get('address') or 'Unavailable')+'</p><a class="button secondary" href="'+prefix+'/settings#wifi">Configure Wi-Fi</a></section>'
    body+='<p class="footer-note">Changes are saved on Kindle. Use the same Wi-Fi; wake the device and disconnect USB to manage it.</p>'
    return shell('Kindle Desk · Dashboard',body,prefix,'home',message)

def module_page(app,prefix,message=''):
    config=app.store.read(); settings=config['settings']; panel=app.panel_view(config)
    body='<div class="intro"><div class="eyebrow">MAKE IT YOURS</div><h1>Choose a module</h1><p class="muted">Choose content for the classic layout. Weather, tasks and events stay available.</p></div>'
    body+=form(prefix,app.csrf,config['revision'],'module')+'<div class="modules-grid">'
    for key,title,description,_ in modules.CATALOG:
        body+='<label class="choice"><input type="radio" name="panel_module" value="'+key+'"'+(' checked' if key==modules.selected(config) else '')+'><span><strong>'+e(title)+'</strong><small>'+e(description)+'</small></span></label>'
    body+='</div>'+select('module_interval','Online refresh interval',settings['module_interval'],[(15,'Every 15 min'),(30,'Every 30 min'),(60,'Hourly')])+'<p class="muted">Only the selected module updates. Finance refreshes hourly; Codex syncs from your computer; photos stay offline.</p><button type="submit">Save module</button></form>'
    body+='<section class="card"><div class="row"><h2>Current module</h2><span class="badge">'+e(panel['title'])+'</span></div><p class="muted">Data as of · '+dated(panel.get('checked_at'))+'</p>'
    if panel.get('error'): body+='<p class="notice error">'+e(panel['error'])+'</p>'
    if panel['kind']=='usage':
        for key,title in (('deepseek','DeepSeek'),('codex','Codex')):
            account=panel.get('accounts',{}).get(key,{})
            body+='<p class="muted">'+title+' · '+dated(account.get('checked_at'))+'</p>'
            if account.get('error'): body+='<p class="notice error">'+e(account['error'])+'</p>'
    if panel['kind']!='photo':
        body+=form(prefix,app.csrf,config['revision'],'refresh')+'<button class="secondary">'+('Refresh DeepSeek balance' if panel['kind']=='usage' else 'Update now')+'</button></form>'
    body+='</section><section class="card"><h2>Codex usage</h2><p class="muted">Your computer sends usage from the signed-in account. When offline, the last sync time is shown.</p>'
    for row in app.modules.cache.get('codex',{}).get('windows',[]):
        body+='<p>'+e(row['label']+' · '+row['period'])+'<br><strong>left '+str(row['remaining'])+'%</strong> · used '+str(row['used'])+'%</p><div class="progress"><span style="width:'+str(row['remaining'])+'%"></span></div>'
    body+='<p class="muted">Sync helper: codex_usage_sync.py. Sends usage only, never sign-in credentials.</p><details><summary>View connection address</summary><p class="muted">Use this browser address in the helper. Run once to sync, or leave the helper running for continuous updates.</p></details></section>'
    body+='<section class="card"><h2>DeepSeek API balance</h2><p class="muted">Shows available, bonus and top-up balances. This API does not report total tokens used.</p>'
    has_key=bool(app.modules.credentials().get('deepseek_key'))
    body+='<p><span class="badge">'+('Key configured' if has_key else 'Not configured')+'</span></p>'+form(prefix,app.csrf,config['revision'],'deepseek_key')
    body+=field('api_key','API key · stored only on Kindle', '', 'password','autocomplete="new-password" maxlength="256" required placeholder="'+('Enter a new key to replace it' if has_key else 'sk-…')+'"')+'<button>Save key</button></form>'
    if has_key: body+=form(prefix,app.csrf,config['revision'],'remove_deepseek_key')+'<button class="danger">Remove key</button></form>'
    body+='</section><a class="button secondary" href="'+prefix+'/photos">Manage module photos</a>'
    return shell('Choose module · Kindle Desk',body,prefix,'modules',message)

def settings_page(app,prefix,message=''):
    config=app.store.read(); settings=config['settings']; wifi,networks,busy,wifi_message=app.wifi_view()
    body='<div class="intro"><div class="eyebrow">A QUIETER DESK</div><h1>Dashboard settings</h1><p class="muted">Changes apply immediately and persist after restart.</p></div>'+form(prefix,app.csrf,config['revision'],'settings')
    body+='<section class="card"><h2>Home layout</h2>'+select('dashboard_layout','Dashboard content',settings['dashboard_layout'],[('today','Today: meetings, weather and tasks'),('classic','Classic news dashboard')])+'</section>'
    body+='<section class="card"><h2>Weather & time</h2>'+field('city','Weather city · empty for IP location',config.get('city',''),extra='maxlength="80" placeholder="Auto location"')+select('temperature_unit','Temperature unit',settings['temperature_unit'],[('C','Celsius (°C)'),('F','Fahrenheit (°F)')])+select('time_format','Time format',settings['time_format'],[('24','24 hour'),('12','12 hour')])+select('weather_interval','Weather refresh',settings['weather_interval'],[(15,'Every 15 min'),(30,'Every 30 min'),(60,'Hourly')])+'</section>'
    body+='<section class="card"><h2>E-ink & sleep</h2>'+select('full_refresh','Full refresh to clear ghosting',settings['full_refresh'],[(5,'Every 5 changes'),(10,'Every 10 changes'),(20,'Every 20 changes'),(50,'Every 50 changes')])+select('idle_minutes','Sleep after inactivity',settings['idle_minutes'],[(0,'OffAuto sleep'),(5,'5 min'),(15,'15 min'),(30,'30 min'),(60,'60 min')])+select('standby_wifi','Wi-Fi during sleep',int(settings['standby_wifi']),[(1,'Disconnect; restore on wake'),(0,'Keep current setting')])+select('sleep_display','Sleep screen',settings['sleep_display'],[('calendar','Calendar & events'),('photo','Selected photo')])+'<p class="muted">Countdown stays awake. The screen stays still in deep sleep and updates after waking.</p><a href="'+prefix+'/photos">Choose sleep photo</a></section>'
    body+='<section class="card"><h2>News sources</h2>'+select('news_wallstreetcn','WallstreetCN',int(settings['news_wallstreetcn']),[(1,'On'),(0,'Off')])+select('news_eastmoney','Eastmoney',int(settings['news_eastmoney']),[(1,'On'),(0,'Off')])+'</section><button type="submit">Save settings</button></form>'
    light=app.light_view(refresh=True)
    body+='<section class="card" id="light"><h2>Frontlight</h2>'
    if light['available']:
        body+=form(prefix,app.csrf,config['revision'],'frontlight')+pages.hidden('operation','set')
        body+=field('level','Brightness · 0 (off) to 24',light['level'],'range','min="0" max="24" step="1"')
        body+='<p><output id="light-value">'+str(light['level'])+'</output> / 24</p><button>Apply brightness</button></form>'
        body+=form(prefix,app.csrf,config['revision'],'frontlight')+'<button class="secondary" name="operation" value="off">Turn off</button><button class="secondary" name="operation" value="on">Turn on</button></form><p class="muted">Turning on restores the last brightness. Changes apply on Kindle immediately.</p>'
    else: body+='<p class="muted">'+e(light['message'])+'</p>'
    body+='</section>'
    body+='<section class="card" id="wifi"><h2>Wi-Fi</h2><p>Current network · '+e(wifi.get('ssid') or 'Disconnected')+'</p><p class="muted">'+e(wifi_message or wifi.get('message') or '')+'</p>'
    if app.wifi:
        body+=form(prefix,app.csrf,config['revision'],'wifi_scan')+'<button class="secondary"'+(' disabled' if busy else '')+'>Scan networks</button><a class="button secondary" href="'+prefix+'/settings">Refresh status</a></form>'
        if networks: body+='<p class="muted">Nearby networks: '+e(' / '.join(row.get('ssid','') for row in networks[:8]))+'</p>'
        body+=form(prefix,app.csrf,config['revision'],'wifi_connect')+field('ssid','Network name (SSID)','',extra='required maxlength="32" autocomplete="off"')+field('password','Wi-Fi Password · empty for open networks','','password','autocomplete="new-password" maxlength="63"')+'<p class="muted">Switching networks disconnects this page. Connect your phone to the new network and scan again.</p><button'+(' disabled' if busy else '')+'>Connect</button></form>'
    else: body+='<p class="muted">Wi-Fi controls are unavailable in desktop preview.</p>'
    body+='</section><section class="card"><h2>Device status</h2><p class="muted">Power-key backend: '+e(app.power.diagnostics()['backend'] if app.power else 'Waiting for device')+'</p>'+form(prefix,app.csrf,config['revision'],'standby')+'<button class="secondary">Sleep now</button></form><p class="muted">Sleep may disconnect this page. Press the Kindle power button to wake.</p></section>'
    return shell('Settings · Kindle Desk',body,prefix,'settings',message)

def photos_page(app,prefix,message=''):
    config=app.store.read(); photos=app.modules.photos(); settings=config['settings']
    body='<div class="intro"><div class="eyebrow">MEMORIES IN INK</div><h1>My photo library</h1><p class="muted">Up to 12 photos, converted to grayscale and resized for the screen.</p></div>'
    body+='<section class="card"><h2>Add photo</h2><form id="photo-upload" data-endpoint="'+prefix+'/photo-upload" data-csrf="'+app.csrf+'" data-return="'+prefix+'/photos"><label for="photo-file">Choose JPG, PNG or WebP</label><input id="photo-file" type="file" accept="image/jpeg,image/png,image/webp" required><p class="muted">Your phone resizes the upload. The original is unchanged.</p><button type="submit" disabled>Upload photo</button><p id="upload-status" role="status" class="muted"></p></form><noscript>Enable JavaScript to upload photos.</noscript></section>'
    body+='<div class="row section"><h2>My photos</h2><span class="muted">'+str(len(photos))+' / 12</span></div><div class="grid">'
    for item in photos:
        identity=item['id']; using=[]
        if settings['panel_photo']==identity: using.append('Dashboard photo')
        if settings['standby_photo']==identity: using.append('Sleep photo')
        body+='<section class="card photo-card"><img class="photo" src="'+prefix+'/photos/'+identity+'.png" alt="'+e(item['name'],quote=True)+'"><h3>'+e(item['name'])+'</h3><p class="muted">'+e(' · '.join(using) or 'Not in use')+'</p>'
        for target,label in [('panel','Use in classic dashboard'),('standby','Use for sleep screen')]:
            body+=form(prefix,app.csrf,config['revision'],'photo_select')+pages.hidden('id',identity)+pages.hidden('target',target)+'<button class="secondary">'+label+'</button></form>'
        if not using:
            body+='<details><summary class="muted">Delete photo</summary>'+form(prefix,app.csrf,config['revision'],'photo_delete')+pages.hidden('id',identity)+'<button class="danger">Confirm delete</button></form></details>'
        body+='</section>'
    body+='</div>'
    if not photos: body+='<p class="muted">No photos yet. Add one above.</p>'
    body+='<a class="button secondary" href="'+prefix+'/modules">Back to module settings</a>'
    return shell('Photo library · Kindle Desk',body,prefix,'modules',message)

SCRIPT=r'''"use strict";
const lightLevel=document.getElementById("level");
if(lightLevel) lightLevel.addEventListener("input",()=>{document.getElementById("light-value").textContent=lightLevel.value;});
const upload=document.getElementById('photo-upload');
if(upload) upload.addEventListener('submit',async event=>{
 event.preventDefault(); const button=upload.querySelector('button');const status=document.getElementById('upload-status');
 const file=document.getElementById('photo-file').files[0];if(!file)return;
 button.disabled=true;status.textContent='Processing photo…';let url;
 try{
  if(file.size>30*1024*1024)throw Error('Choose a photo smaller than 30 MB.');
  if(!['image/png','image/jpeg','image/webp'].includes(file.type))throw Error('Choose JPG, PNG or WebP.');
  url=URL.createObjectURL(file);const image=new Image();image.src=url;await image.decode();
  const ratio=Math.min(1,1200/image.width,1600/image.height);const canvas=document.createElement('canvas');
  canvas.width=Math.max(1,Math.round(image.width*ratio));canvas.height=Math.max(1,Math.round(image.height*ratio));
  const ctx=canvas.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(image,0,0,canvas.width,canvas.height);
  const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.9));if(!blob)throw Error('Could not process this photo.');
  status.textContent='Uploading to Kindle…';
  const response=await fetch(upload.dataset.endpoint,{method:'POST',headers:{'Content-Type':'application/octet-stream','X-CSRF-Token':upload.dataset.csrf,'X-Photo-Name':encodeURIComponent(file.name)},body:blob});
  const result=await response.json();if(!response.ok)throw Error(result.error||'Upload incomplete.');
  location.assign(upload.dataset.return+'?message='+encodeURIComponent('Photo saved. Choose where to display it.'));
 }catch(error){status.textContent=error.message||'Disconnected. Wake the Kindle and retry.';status.className='notice error';}
 finally{button.disabled=false;if(url)URL.revokeObjectURL(url);}
});
if(upload) upload.querySelector('button').disabled=false;
'''
