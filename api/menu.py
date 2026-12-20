"""ChiakiForge local menu controller. No keyboard, mouse or screen access."""
from pathlib import Path
import re
import argparse
import sys

ENDPOINT=Path(__file__).resolve().parent/'Chiaki'/'chiaki-ng-Win'/'menu.endpoint'

def call(command, endpoint=ENDPOINT):
    name=endpoint.read_text(encoding='ascii')
    if not re.fullmatch(r'ChiakiForge\.Menu\.[0-9a-f]{32}',name):
        raise ValueError('Invalid endpoint')
    with open('//./pipe/'+name,'r+b',buffering=0) as stream:
        stream.write((command+'\n').encode('ascii'))
        return stream.read(64).decode('ascii').strip() or 'DISCONNECTED'

def press(button,ms=95,count=1):
    return call(f'press {button} {ms} {count}')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('button',choices='status stop up down left right cross circle triangle square l1 r1'.split(),nargs='?',default='status')
    parser.add_argument('--ms',type=int,default=95)
    parser.add_argument('--count',type=int,default=1)
    a=parser.parse_args()
    try:
        result=call(a.button) if a.button in ('status','stop') else press(a.button,a.ms,a.count)
    except (OSError,ValueError) as e:
        sys.exit(f'API unavailable: {e}')
    print(result)
    sys.exit(0 if result in ('READY','OK') else 1)
