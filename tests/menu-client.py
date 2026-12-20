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
 pathlib.Path("offline").touch()
 assert ask("press circle 100 1")==b"OFFLINE"
 print("passed")
finally:
 proc.terminate()
 events=list(map(int,proc.communicate()[0].split()))
 print(events)
 assert events==[16,0,32,0,32,0,32,0,64,0,32,0]
 os.chdir(exe.parent)
 temp.cleanup()
