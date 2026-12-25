"""ChiakiForge Video v1. Windows x64, Python 3.9+, no pip dependencies."""
from pathlib import Path
import argparse, atexit, ctypes as ct, json, os, struct, sys, tempfile, time, zlib

ROOT = 'Local\\ChiakiForge.Video.1.'
HEADER = struct.Struct('<6IQ')
K = ct.WinDLL('kernel32', use_last_error=True)
P,D = ct.c_void_p, ct.c_uint32
def api(name, result, *types):
    fn = getattr(K, name)
    fn.restype, fn.argtypes = result, types
    return fn
open_map = api('OpenFileMappingW',P,D,ct.c_int,ct.c_wchar_p)
open_event = api('OpenEventW',P,D,ct.c_int,ct.c_wchar_p)
map_view = api('MapViewOfFile',P,P,D,D,D,ct.c_size_t)
unmap = api('UnmapViewOfFile',ct.c_int,P)
close = api('CloseHandle',ct.c_int,P)
signal = api('SetEvent',ct.c_int,P)
ticks = api('GetTickCount64',ct.c_uint64)
errors = {1:'No active UGREEN 95348 input in OBS',2:'Source size not ready or above 3840x2160',
          3:'OBS render failed',4:'GPU readback failed'}

_STATE = {'m': None, 'event': None, 'view': None}

def close_session():
    """Release cached shared-memory view and event handles."""
    if _STATE['view']: unmap(_STATE['view'])
    if _STATE['event']: close(_STATE['event'])
    if _STATE['m']: close(_STATE['m'])
    _STATE['m'] = _STATE['event'] = _STATE['view'] = None

atexit.register(close_session)

def _ensure_session():
    if _STATE['view'] and _STATE['event'] and _STATE['m']:
        return _STATE['view'], _STATE['event']
    close_session()
    m = open_map(4,0,ROOT+'Frame')
    if not m: raise RuntimeError('Video API offline. Start this bundle via start.py and wait for OBS.')
    event = open_event(2,0,ROOT+'Request')
    view = map_view(m,4,0,0,32+3840*2160*4)
    if not view or not event:
        if view: unmap(view)
        if event: close(event)
        close(m)
        raise ct.WinError(ct.get_last_error())
    _STATE['m'], _STATE['event'], _STATE['view'] = m, event, view
    return view, event

def capture_into(buf, timeout=3.0):
    """Zero-allocation capture into a caller-provided writable buffer (bytearray/numpy).

    Returns (metadata, nbytes). Falls back cleanly if buf is smaller than frame size.
    """
    if not 0 < timeout <= 60: raise ValueError('Timeout must be in (0,60]')
    view, event = _ensure_session()
    try:
        old = D.from_address(view).value
        if not signal(event): raise ct.WinError(ct.get_last_error())
        end = time.monotonic()+timeout
        while time.monotonic()<end:
            seq,status,w,h,pid,version,stamp = HEADER.unpack(ct.string_at(view,32))
            if seq==old or seq&1 or not seq or (old&1 and seq==((old+1)&0xffffffff)):
                time.sleep(.001)
                continue
            if status: raise RuntimeError(errors.get(status,'Unknown source failure'))
            if version!=1 or not (0<w<=3840 and 0<h<=2160): raise RuntimeError('Invalid frame header')
            nbytes = w*h*4
            if len(buf) < nbytes:
                raise ValueError(f'Buffer too small: {len(buf)} < {nbytes}')
            dst = (ct.c_ubyte * nbytes).from_buffer(buf)
            ct.memmove(dst, view+32, nbytes)
            if D.from_address(view).value != seq:
                continue
            return dict(ok=True,api=version,source='OBS DirectShow',obs_pid=pid,frame=seq//2,
                        width=w,height=h,age_ms=ticks()-stamp), nbytes
        raise TimeoutError('No fresh OBS render before timeout')
    except Exception:
        close_session()
        raise

def capture(timeout=3.0, pixels=True):
    """Request a new render using persistent shared-memory mapping. Return (metadata, raw RGBA bytes)."""
    if not 0 < timeout <= 60: raise ValueError('Timeout must be in (0,60]')
    view, event = _ensure_session()
    try:
        old = D.from_address(view).value
        if not signal(event): raise ct.WinError(ct.get_last_error())
        end = time.monotonic()+timeout
        while time.monotonic()<end:
            seq,status,w,h,pid,version,stamp = HEADER.unpack(ct.string_at(view,32))
            if seq==old or seq&1 or not seq or (old&1 and seq==((old+1)&0xffffffff)):
                time.sleep(.001)
                continue
            if status: raise RuntimeError(errors.get(status,'Unknown source failure'))
            if version!=1 or not (0<w<=3840 and 0<h<=2160): raise RuntimeError('Invalid frame header')
            data = ct.string_at(view+32,w*h*4) if pixels else b''
            if D.from_address(view).value != seq:
                continue
            return dict(ok=True,api=version,source='OBS DirectShow',obs_pid=pid,frame=seq//2,
                        width=w,height=h,age_ms=ticks()-stamp),data
        raise TimeoutError('No fresh OBS render before timeout')
    except Exception:
        close_session()
        raise

def png(meta,rgba,step=1,crop=None):
    """Crop in full-resolution coordinates before downsampling."""
    W,H = meta['width'],meta['height']
    x,y,w,h = crop or (0,0,W,H)
    if step not in (1,2,4) or min(x,y)<0 or min(w,h)<1 or x+w>W or y+h>H:
        raise ValueError('Invalid scale or crop outside source')
    width,height = (w+step-1)//step,(h+step-1)//step
    scan = bytearray((3*width+1)*height)
    for i,row in enumerate(range(y,y+h,step)):
        offset = (row*W+x)*4
        begin = i*(3*width+1)+1
        for c in range(3):
            scan[begin+c:begin+width*3:3] = rgba[offset+c:offset+w*4:4*step]
    def chunk(name,body):
        return struct.pack('>I',len(body))+name+body+struct.pack('>I',zlib.crc32(name+body))
    buf = b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))
    return buf+chunk(b'IDAT',zlib.compress(scan,1))+chunk(b'IEND',b''),width,height

def snapshot(path=None,step=2,crop=None,timeout=3.0):
    meta,data = capture(timeout)
    buf,w,h = png(meta,data,step,crop)
    meta.update(image_width=w,image_height=h)
    if path is None: return meta,buf
    target=Path(path).resolve()
    if target.suffix.lower()!='.png': raise ValueError('Output must end in .png')
    target.parent.mkdir(parents=True,exist_ok=True)
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as f:
            tmp=Path(f.name)
            f.write(buf)
        os.replace(tmp,target)
    finally:
        if tmp: tmp.unlink(missing_ok=True)
    meta['path']=str(target)
    return meta

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',nargs='?',choices=['snap','status'],default='snap')
    p.add_argument('-o','--out',default='frame.png',help='PNG path or - for binary stdout')
    p.add_argument('--step',type=int,choices=[1,2,4],default=2,help='1=full, 2=half, 4=quarter')
    p.add_argument('--crop',type=int,nargs=4,metavar=('X','Y','W','H'))
    p.add_argument('--timeout',type=float,default=3)
    a=p.parse_args()
    try:
        if a.command=='status': result=capture(a.timeout,False)[0]
        elif a.out=='-':
            _,buf=snapshot(None,a.step,a.crop,a.timeout)
            sys.stdout.buffer.write(buf)
            return 0
        else: result=snapshot(a.out,a.step,a.crop,a.timeout)
        print(json.dumps(result))
        return 0
    except Exception as exc:
        print(json.dumps(dict(ok=False,error=str(exc))),file=sys.stderr)
        return 1
if __name__=='__main__': sys.exit(main())
