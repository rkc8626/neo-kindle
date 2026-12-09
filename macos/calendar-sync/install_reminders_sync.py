"""Install the reminder sync login service after authorizing the EventKit helper."""
import os,plistlib,shutil,subprocess,sys
from pathlib import Path

def main():
    home=Path.home();source=Path(__file__).resolve().parent;folder=home/'Library/Application Support/KindleDeskSync'
    if not (folder/'config.json').is_file():raise SystemExit('Set up the calendar sync config first.')
    if not (home/'Applications/Kindle Reminders Bridge.app').is_dir():raise SystemExit('Build and authorize Kindle Reminders Bridge.app first.')
    for name in ('sync.py','reminders_sync.py'):
        if source/name!=folder/name:shutil.copy2(source/name,folder/name)
    label='local.kindle-desk.reminders-sync';agent=home/'Library/LaunchAgents'/f'{label}.plist';agent.parent.mkdir(parents=True,exist_ok=True)
    value=dict(Label=label,ProgramArguments=[sys.executable,str(folder/'reminders_sync.py')],RunAtLoad=True,StartInterval=900,ProcessType='Background',WorkingDirectory=str(folder),StandardOutPath=str(folder/'reminders-sync.log'),StandardErrorPath=str(folder/'reminders-error.log'))
    agent.write_bytes(plistlib.dumps(value))
    domain=f'gui/{os.getuid()}'
    subprocess.run(['launchctl','bootout',domain+'/'+label],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    subprocess.run(['launchctl','bootstrap',domain,str(agent)],check=True)
    print('Installed Apple Reminders sync; runs every 15 minutes while logged in.')

if __name__=='__main__':main()
