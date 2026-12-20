"""Launch the bundled OBS with only this child's plugin path extended."""
import json, os, subprocess, sys, time
from pathlib import Path
from video import capture
root=Path(__file__).resolve().parent
def running():
    info=subprocess.check_output(['tasklist.exe','/FI','IMAGENAME eq obs64.exe','/NH','/FO','CSV'],
                                 creationflags=subprocess.CREATE_NO_WINDOW)
    return b'"obs64.exe"' in info.lower()
def status():
    try: return capture(1,pixels=False)[0]
    except (OSError,RuntimeError): return None
def main():
    live=status()
    if live: return live
    if running():
        raise RuntimeError('OBS already running. Check UGREEN source or restart through this launcher. No second instance started.')
    exe=root/'OBS'/'bin'/'64bit'/'obs64.exe'
    plugin=root/'video-plugins'/'forge-frame'/'forge-frame.dll'
    if not plugin.is_file(): raise FileNotFoundError(plugin)
    args=[str(exe)]
    if '--background' in sys.argv: args.append('--minimize-to-tray')
    # Resolve from exe.parent; avoid passing non-ASCII paths through narrow getenv.
    env=dict(os.environ,OBS_PLUGINS_PATH='../../../video-plugins')
    proc=subprocess.Popen(args,cwd=exe.parent,env=env,close_fds=True)
    for _ in range(60):
        time.sleep(.25)
        if proc.poll() is not None: raise RuntimeError('OBS exited during startup')
        live=status()
        if live:return live
    raise RuntimeError('OBS started but video is not ready. Check the active UGREEN source.')
if __name__=='__main__':
    try: print(json.dumps(main()))
    except Exception as exc:
        print(json.dumps({'ok':False,'error':str(exc)}),file=sys.stderr)
        sys.exit(1)
