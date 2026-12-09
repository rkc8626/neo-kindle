"""Set both sync jobs to 15 minutes and install the on-demand LAN refresh listener."""
import os,plistlib,shutil,subprocess,sys
from pathlib import Path

def main():
    home=Path.home();folder=home/'Library/Application Support/KindleDeskSync';agents=home/'Library/LaunchAgents';source=Path(__file__).resolve().parent
    labels=['local.kindle-desk.calendar-sync','local.kindle-desk.reminders-sync']
    if not (folder/'config.json').exists() or any(not (agents/(label+'.plist')).exists() for label in labels):raise SystemExit('Install calendar and reminders sync first.')
    for name in ('sync.py','reminders_sync.py','refresh_server.py'):shutil.copy2(source/name,folder/name)
    domain=f'gui/{os.getuid()}'
    for label in labels:
        path=agents/(label+'.plist');value=plistlib.loads(path.read_bytes());value['StartInterval']=900;path.write_bytes(plistlib.dumps(value))
        subprocess.run(['launchctl','bootout',domain+'/'+label],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        subprocess.run(['launchctl','bootstrap',domain,str(path)],check=True)
    label='local.kindle-desk.refresh';path=agents/(label+'.plist')
    value=dict(Label=label,ProgramArguments=[sys.executable,str(folder/'refresh_server.py')],RunAtLoad=True,KeepAlive=True,ProcessType='Background',WorkingDirectory=str(folder),StandardOutPath=str(folder/'refresh.log'),StandardErrorPath=str(folder/'refresh-error.log'))
    path.write_bytes(plistlib.dumps(value))
    subprocess.run(['launchctl','bootout',domain+'/'+label],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    subprocess.run(['launchctl','bootstrap',domain,str(path)],check=True)
    print('Calendar and reminders: every 15 minutes. Manual refresh listener installed.')

if __name__=='__main__':main()
