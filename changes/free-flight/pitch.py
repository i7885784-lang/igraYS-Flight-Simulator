"""Start every shipped scenario in Windows. Read actual game time after WAITFOR:FLYING."""
from pathlib import Path
import subprocess,sys,time,zipfile,re
import ctypes as C, ctypes.wintypes as W
u=C.windll.user32;u.GetWindowThreadProcessId.argtypes=[W.HWND,C.POINTER(W.DWORD)];u.IsWindowVisible.argtypes=[W.HWND];u.SetWindowLongW.argtypes=[W.HWND,C.c_int,C.c_long];u.MoveWindow.argtypes=[W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.BOOL];u.SetForegroundWindow.argtypes=[W.HWND]
def key(k,down):u.keybd_event(k,0,0 if down else 2,0)
def toggle():
 u.SetForegroundWindow(window)
 time.sleep(.2)
 key(0x59,True)
 time.sleep(.7)
 key(0x59,False)
 time.sleep(.3)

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
    if model!=sys.argv[2]:continue
    launch=rt/f'{model}_Play.yfs'
    launch.write_text(re.sub(r'AIRPCMND POSITION .*','AIRPCMND POSITION 0m 5000m -1400m',launch.read_text()))
    inspect=True
    if model=='Su30SM':original+='\nBTNFUNC:COCKPITVIEW\nFLIGHTCMD:LABVIEW 90 5 125 0\n'+('BTNFUNC:VIEWZOOM\n'*26)
    if inspect:original+='\nFLIGHTCMD:REPORT\nSLEEP:400\nFLIGHTCMD:REPORT\n'+('FLIGHTCMD:MODELCHECK\nSLEEP:100\n'*240)
    test.write_text(original+'\n'+('FLIGHTCMD:REPORT\nSLEEP:350\n'*16)+'SLEEP:30000\n')
    profile=root/model
    profile.mkdir()
    cfg=rt/'config'
    if bits==32:
        cfg=rt/'config-lite'
        assert 'GDTEXTURE FALSE' in (cfg/'flight.cfg').read_text()
        assert 'config-lite' in (root/'START_LITE.bat').read_text()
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
                    if inspect:
                        u.SetForegroundWindow(window)
                        def tap(code,duration=.35):
                            key(code,True)
                            try:time.sleep(duration)
                            finally:key(code,False)
                            time.sleep(.35)
                        def samples():
                            text=log.read_text(errors='replace')
                            return [dict(re.findall(r'(\w+)=(-?[0-9.]+)',line)) for line in text.splitlines() if line.startswith('MODELCHECK ')]
                        time.sleep(.6)
                        toggle()
                        time.sleep(.7)
                        tap(40,3.5)
                        time.sleep(6)
                        frames=[r for r in samples() if r['highAlpha']=='1']
                        assert frames,log.read_text(errors='replace')[-1500:]
                        peak=max(float(r['aoaDeg']) for r in frames)
                        end=float(frames[-1]['aoaDeg'])
                        print('SPEED_MPS',model,frames[0]['speed'],min(float(r['speed']) for r in frames),frames[-1]['speed'],flush=True)
                        print('PITCH',model,bits,'samples',len(frames),'peak',peak,'end',end,flush=True)
                        assert peak>5 and all(r['active']=='1' for r in frames)
                    for mode in [0]:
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
