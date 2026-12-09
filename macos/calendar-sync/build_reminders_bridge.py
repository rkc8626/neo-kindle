"""Build the read-only macOS EventKit helper (macOS 14+, Xcode tools required)."""
import argparse,plistlib,subprocess,platform
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output',type=Path);args=parser.parse_args()
    bundle=args.output.resolve();contents=bundle/'Contents';binary=contents/'MacOS'/'KindleRemindersBridge'
    binary.parent.mkdir(parents=True,exist_ok=True)
    info=dict(CFBundleIdentifier='local.neo-kindle.reminders',CFBundleName='Kindle Reminders Bridge',CFBundleDisplayName='Kindle Reminders Bridge',CFBundleExecutable=binary.name,CFBundlePackageType='APPL',CFBundleVersion='1',CFBundleShortVersionString='1.0',LSUIElement=True,LSMinimumSystemVersion='14.0',NSRemindersFullAccessUsageDescription='Show your Apple Reminders on your Kindle Priorities dashboard. This bridge only reads reminders.',NSRemindersUsageDescription='Read your reminders to display them on your Kindle.')
    (contents/'Info.plist').write_bytes(plistlib.dumps(info))
    subprocess.run(['xcrun','swiftc','-target',platform.machine()+'-apple-macos14.0','-O','-framework','AppKit','-framework','EventKit',str(Path(__file__).with_name('RemindersBridge.swift')),'-o',str(binary)],check=True)
    subprocess.run(['codesign','--force','--sign','-','--identifier',info['CFBundleIdentifier'],str(bundle)],check=True)
    print('Built:',bundle)

if __name__=='__main__':main()
