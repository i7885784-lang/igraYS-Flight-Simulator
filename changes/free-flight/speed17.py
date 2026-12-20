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
 time.sleep(.65 if bits==32 else .3)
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
mode=sys.argv[1]
bits=64
rt=Path('runtime').resolve()
p=Path('profile').resolve()
p.mkdir()
script=(rt/'Start_Su30SM.script').read_text()+'\n'+('FLIGHTCMD:REPORT\nFLIGHTCMD:MODELCHECK\n'*240)
(p/'speed.script').write_text(script)
log=p/'log.txt'
def samples():
 return [dict(re.findall(r'(\w+)=(-?[0-9.]+)',l)) for l in log.read_text(errors='replace').splitlines() if l.startswith('MODELCHECK ')]
with log.open('wb') as h:
 game=subprocess.Popen([rt/'ysflight64_gl1.exe','-userdir',p,'-configdir',rt/'config-su30','-script',p/'speed.script'],cwd=rt,stdout=h,stderr=h)
 try:
  for i in range(400):
   if samples():break
   time.sleep(.1)
  window=focus(game)
  u.SetForegroundWindow(window)
  if mode=='show':toggle()
  else:time.sleep(.8)
  time.sleep(.4)
  key(0x27,True)
  time.sleep(10.0)
  key(0x27,False)
  time.sleep(4)
  for l in log.read_text(errors="replace").splitlines():
   if l.startswith(("V8LEADER ","V7REPORT ")): print(mode,l)
  for a in samples():
   print('ROLL17',mode,*[a[k] for k in 't highAlpha speed aileron aoaDeg pitchRate rollRate yawRate tvLdeg'.split()])
 finally:game.terminate()
