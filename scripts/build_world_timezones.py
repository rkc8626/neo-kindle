"""Refresh the four bundled public-domain IANA TZif records from a local tzdb."""
import argparse,base64,re,zlib
from pathlib import Path
from zoneinfo import ZoneInfo
import io

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zoneinfo',type=Path,help='Directory containing compiled IANA TZif files')
    parser.add_argument('--version',required=True,help='IANA version, e.g. 2026f')
    args=parser.parse_args()
    if not re.fullmatch(r'[0-9]{4}[a-z]+',args.version):parser.error('Invalid IANA version')
    zones=('America/New_York','America/Los_Angeles','Asia/Shanghai','Europe/Paris')
    records={}
    for name in zones:
        data=(args.zoneinfo/name).read_bytes()
        ZoneInfo.from_file(io.BytesIO(data),key=name)
        records[name]=base64.b85encode(zlib.compress(data,9)).decode('ascii')
    target=Path(__file__).resolve().parents[1]/'kindle-standalone/renderer.py'
    text=target.read_text()
    text,count=re.subn(r'^WORLD_TZIF=.*$',lambda _: 'WORLD_TZIF='+repr(records),text,flags=re.M)
    if count!=1:raise ValueError('Expected one WORLD_TZIF record')
    text=re.sub(r'# IANA tzdata [0-9]{4}[a-z]+', '# IANA tzdata '+args.version,text)
    target.write_text(text)
    print('Updated four timezone records. Run the world-clock tests before deploying.')

if __name__=='__main__':main()
