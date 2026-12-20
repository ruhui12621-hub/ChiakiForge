import subprocess,time,pathlib
p=pathlib.Path("mock.endpoint")

import tempfile,os
temp=tempfile.TemporaryDirectory()
exe=pathlib.Path("mock.exe").resolve()
os.chdir(temp.name)
proc=subprocess.Popen([str(exe)],stdout=subprocess.PIPE)
def connect(cmd):
 f=open("//./pipe/" + p.read_text(),"r+b",buffering=0)
 f.write((cmd+"\n").encode())
 return f
def ask(cmd):
 with connect(cmd) as f:return f.read(100).strip()
try:
 for i in range(60):
  if p.exists(): break
  time.sleep(.05)
 assert p.exists(),proc.poll()
 import sys
 sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'api'))
 import menu
 assert menu.call('status',p)=='READY'
 assert menu.call('press left 95 1',p)=='OK'
 assert ask("press cross 100 3")==b"INVALID"
 assert ask("press right 80 3")==b"OK"
 a=connect("press up 1300 1")
 time.sleep(.12)
 assert ask("status")==b"BUSY"
 assert ask("press down 90 1")==b"BUSY"
 assert ask("stop")==b"OK"
 assert a.read(100).strip()==b"CANCELLED"
 b=connect("press right 1000 1")
 time.sleep(.1);b.close();time.sleep(.12)
 assert ask("status")==b"READY"
 assert ask("press options 95 1")==b"OK"
 for bad in ("32768 0 0 100", "0 -1 0 100", "0 0 256 100", "0 0 0 501", "x 0 0 100"):
  assert ask("drive "+bad)==b"INVALID"
 with menu.Driver(p) as d:
  d.update(-32768,255,0,500)
  assert ask("status")==b"BUSY"
  assert ask("drive 0 0 0 100")==b"BUSY"
  d.update(32767,0,255,500)
 time.sleep(.1)
 assert ask("status")==b"READY"
 with menu.Driver(p) as d:
  d.update(10,20,30,80)
  time.sleep(.2)
  assert ask("status")==b"READY"
 with menu.Driver(p) as d:
  d.update(11,22,33,500)
  assert ask("stop")==b"OK"
 with menu.Driver(p) as d:
  d.update(12,23,34,500)
  try: d.update(throttle=256)
  except ValueError: pass
  else: raise AssertionError("accepted bad throttle")
 time.sleep(.1)
 pathlib.Path("offline").touch()
 assert ask("drive 0 0 0 100")==b"OFFLINE"
 assert ask("press circle 100 1")==b"OFFLINE"
 print("passed")
finally:
 proc.terminate()
 events=list(map(int,proc.communicate()[0].split()))
 print(events)
 assert events==[16,0,32,0,32,0,32,0,64,0,32,0,4096,0,-32768,255,0,32767,0,255,0,10,20,30,0,11,22,33,0,12,23,34,0]
 os.chdir(exe.parent)
 temp.cleanup()
