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
    inspect=bits==64
    if bits==32:
        # Exercise the actual main dialog, including a non-default map.
        index=['Su27','MiG29','Su30SM','Su34','Su47','Su57'].index(model)
        field='CRESCENT_ISLAND' if model=='Su34' else 'CEDAR_BAY'
        select=f'GUI:SELECTN mainDlg quickAir {index}\n' if index else ''
        if model=='Su57':select+='GUI:SELECTN mainDlg quickRoute 1\nGUI:SELECTN mainDlg quickFuel 0\n'
        if model=='Su27':select+='GUI:SELECTN mainDlg quickRoute 2\nGUI:SELECTN mainDlg quickFuel 2\n'
        if model=='Su34':select+=f'GUI:SELECT mainDlg quickField {field}\n'
        original=original.split('FILE:OPEN')[0]+select+'GUI:CLICK mainDlg quickFly\nWAITFOR:FLYING\n'
        aircraft=(rt/f'{model}_Play.yfs').read_text().split('AIRPLANE ')[1].split()[0]
    if inspect:original+='\nFLIGHTCMD:REPORT\nSLEEP:400\nFLIGHTCMD:REPORT\n'+('FLIGHTCMD:MODELCHECK\nSLEEP:100\n'*240)
    test.write_text(original+'\n'+('FLIGHTCMD:REPORT\nSLEEP:350\n'*16)+'SLEEP:30000\n')
    profile=root/model
    profile.mkdir()
    cfg=rt/('config-su30' if model=='Su30SM' else 'config')
    if bits==32 and model=='Su57':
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
                    if bits==32:
                        assert f'QUICKFLIGHT {aircraft} {field}' in data, data[-1200:]
                        print('MENU',aircraft,field,flush=True)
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
                        tap(0x27,.95)  # Hold through multiple telemetry samples on slow runners.
                        time.sleep(2)
                        frames=samples()
                        assert frames and max(abs(float(f['aileron'])) for f in frames)>.01,frames[-1:]
                        rudder=max(abs(float(f['rudder'])) for f in frames)
                        print(model,'single key frames',len(frames),'max rudder',rudder,'end roll',frames[-1]['rollRate'],flush=True)
                        assert rudder<.001 and abs(float(frames[-1]['aileron']))<.01
                        if model=='Su57':
                            tap(8)
                            tap(0x31)
                            time.sleep(2)
                            ap=samples()[len(frames):]
                            assert ap and any(abs(float(f['aileron']))>.01 for f in ap),'No turn command from autopilot'
                            tap(8)
                            tap(0x30)
                            time.sleep(2)
                            manual=samples()[-3:]
                            print('Su57 after Backspace 0',[(f['aileron'],f['rudder']) for f in manual],flush=True)
                            assert manual and all(abs(float(f['rudder']))<.001 and abs(float(f['aileron']))<.01 for f in manual)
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
