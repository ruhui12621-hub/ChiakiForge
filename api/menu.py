"""ChiakiForge local menu controller. No keyboard, mouse or screen access."""
from pathlib import Path
import re
import argparse
import sys

ENDPOINT=Path(__file__).resolve().parent/'Chiaki'/'chiaki-ng-Win'/'menu.endpoint'

def _open(endpoint):
    name=endpoint.read_text(encoding='ascii')
    if not re.fullmatch(r'ChiakiForge\.Menu\.[0-9a-f]{32}',name):
        raise ValueError('Invalid endpoint')
    return open('//./pipe/'+name,'r+b',buffering=0)

def call(command, endpoint=ENDPOINT):
    with _open(endpoint) as stream:
        stream.write((command+'\n').encode('ascii'))
        return stream.read(64).decode('ascii').strip() or 'DISCONNECTED'

def press(button,ms=95,count=1):
    return call(f'press {button} {ms} {count}')

class Driver:
    """Synchronous drive stream. Refresh before expiry, or reconnect explicitly."""
    def __init__(self, endpoint=ENDPOINT):
        self.endpoint = endpoint
        self.stream = None

    def __enter__(self):
        if self.stream is not None:
            raise RuntimeError("Driver already open")
        self.stream = _open(self.endpoint)
        return self

    def close(self):
        if self.stream is not None:
            self.stream.close()
            self.stream = None

    def __exit__(self, *args):
        self.close()

    _DRIVE_BUTTONS = frozenset(("up", "down", "left", "right", "cross", "circle", "square", "triangle", "l1", "r1"))

    def update(self, steer=0, throttle=0, brake=0, lease_ms=200, button=None):
        if self.stream is None:
            raise RuntimeError("Use with Driver()")
        try:
            for name, value, low, high in (
                ("steer", steer, -32768, 32767), ("throttle", throttle, 0, 255),
                ("brake", brake, 0, 255), ("lease_ms", lease_ms, 50, 500)):
                if type(value) is not int or not low <= value <= high:
                    raise ValueError(f"{name} must be an integer in [{low}, {high}]")
            if button is not None:
                if button not in self._DRIVE_BUTTONS:
                    raise ValueError(f"invalid drive button: {button}")
                request = f"drive {steer} {throttle} {brake} {lease_ms} {button}\n".encode("ascii")
            else:
                request = f"drive {steer} {throttle} {brake} {lease_ms}\n".encode("ascii")
            if self.stream.write(request) != len(request):
                raise OSError("Incomplete drive request")
            reply = self.stream.read(64).strip()
            if reply != b"OK":
                raise OSError(reply.decode("ascii") or "DISCONNECTED")
        except Exception:
            self.close()
            raise

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('button',choices='status stop up down left right cross circle triangle square l1 r1 options'.split(),nargs='?',default='status')
    parser.add_argument('--ms',type=int,default=95)
    parser.add_argument('--count',type=int,default=1)
    a=parser.parse_args()
    try:
        result=call(a.button) if a.button in ('status','stop') else press(a.button,a.ms,a.count)
    except (OSError,ValueError) as e:
        sys.exit(f'API unavailable: {e}')
    print(result)
    sys.exit(0 if result in ('READY','OK') else 1)
