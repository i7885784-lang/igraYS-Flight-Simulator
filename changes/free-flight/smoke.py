"""Start every shipped scenario in Windows. Read actual game time after WAITFOR:FLYING."""
from pathlib import Path
import subprocess,sys,time,zipfile,re
import ctypes as C, ctypes.wintypes as W
u=C.windll.user32;u.GetWindowThreadProcessId.argtypes=[W.HWND,C.POINTER(W.DWORD)];u.IsWindowVisible.argtypes=[W.HWND];u.SetWindowLongW.argtypes=[W.HWND,C.c_int,C.c_long];u.MoveWindow.argtypes=[W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.BOOL];u.SetForegroundWindow.argtypes=[W.HWND]
def key(k,down):u.keybd_event(k,0,0 if down else 2,0)
def toggle():
 u.SetForegroundWindow(window);time.sleep(.2);key(0x11,True);time.sleep(1.2 if bits==32 else .4);key(0x4C,True);time.sleep(1.2 if bits==32 else .5);key(0x4C,False);time.sleep(.1);key(0x11,False);time.sleep(.2)

def focus(game):
    wins=[]
    @C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
    def enum(hwnd,param):
        pid=W.DWORD()
        u.GetWindowThreadProcessId(hwnd,C.byref(pid))
        if pid.value==game.pid and u.IsWindowVisible(hwnd):wins.append(hwnd)
        return True
    u.EnumWindows(enum,0)
    assert wins
    return wins[-1]
bits=int(sys.argv[1])
root=Path('check').resolve()
with zipfile.ZipFile(next(Path.cwd().glob('FreeFlight_x*.zip'))) as z:z.extractall(root)
rt=root/'runtime'
exe=rt/f'ysflight{bits}_gl1.exe'
for bat in sorted(rt.glob('Play_*.bat')):
    model=bat.stem[5:]
    command=bat.read_text()
    script=rt/f'Start_{model}.script'
    assert exe.name in command and script.name in command
    original=script.read_text()
    assert f'FILE:OPEN {model}_Play.yfs' in original and 'WAITFOR:FLYING' in original
    test=root/(model+'.script')
    test.write_text(original+'\n'+('FLIGHTCMD:REPORT\nSLEEP:350\n'*16)+'SLEEP:30000\n')
    profile=root/model
    profile.mkdir()
    cfg=rt/('config-su30' if model=='Su30SM' else 'config')
    assert 'OPENDEMO FALSE' in (cfg/'option.cfg').read_text()
    assert '-configdir' in command and '-userdir' in command
    log=root/(model+'.log')
    with log.open('wb') as stream:
        game=subprocess.Popen([exe,'-userdir',profile,'-configdir',cfg,'-script',test],cwd=rt,stdout=stream,stderr=stream)
        try:
            until=time.monotonic()+80
            while time.monotonic()<until:
                data=log.read_text(errors='replace')
                times=[float(v) for v in re.findall(r'V7REPORT time=([0-9.]+)',data)]
                if times and times[-1]>times[0]+.25:
                    window=focus(game)
                    for mode in [1,0]:
                        toggle()
                        until=time.monotonic()+10
                        while f'SU30_HIGH_ALPHA enabled={mode}' not in log.read_text(errors='replace'):
                            if time.monotonic()>until:raise RuntimeError(f'{model}: toggle {mode} failed')
                            time.sleep(.15)
                    print('PASS normal-show-normal',model,bits,times,flush=True)
                    break
                if game.poll()!=None:raise RuntimeError(data[-800:])
                time.sleep(.25)
            else:raise RuntimeError(model+' timeout '+data[-900:])
        finally:
            game.terminate()
            game.wait(timeout=15)
