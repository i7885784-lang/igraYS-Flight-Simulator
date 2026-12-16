"""Capture actual Windows release aircraft at comparable angles."""
import re, ctypes as C, ctypes.wintypes as W, subprocess, time, zipfile, sys
from pathlib import Path
from PIL import ImageGrab
bits=64
model=sys.argv[1]
root=Path.cwd()
rt=root/'runtime'
exe=rt/'ysflight64_gl1.exe'
out=root/'screenshots'/sys.argv[2]
out.mkdir(parents=True,exist_ok=True)
profile=root/'profiles'/model
(profile/'config').mkdir(parents=True,exist_ok=True);(profile/'config/option.cfg').write_text('OPENDEMO FALSE\nFONTHEIGHT 18\nLANGUAGE "FILE:ru.uitxt"\n')
script='WAITFOR:GUI\nSLEEP:500\n'+'GUI:CLOSEMODAL\n'*4+'SLEEP:8000\nFILE:OPEN '+model+'_Play.yfs\nGUI:CLICK mainDlg flyNow\nWAITFOR:FLYING\n'
script+='FLIGHTCMD:TESTADVANCE .1\nBTNFUNC:PAUSESIMULATION\n'
views=[(140,-8,120),(75,6,130)]
for i,(a,b,d) in enumerate(views):
 script+=f'BTNFUNC:COCKPITVIEW\nFLIGHTCMD:LABAIM 0 0 0\nFLIGHTCMD:LABVIEW {a} {b} {d} 0\n'+'BTNFUNC:VIEWZOOM\n'*26+f'REM PHOTO_{i}\nSLEEP:2200\n'
script+='BTNFUNC:PAUSESIMULATION\nREM START_LIVE\n'+('FLIGHTCMD:MODELCHECK\nSLEEP:125\n'*240)
script+='SLEEP:60000\n';(profile/'run.script').write_text(script);log=profile/'game.log';h=log.open('w');game=subprocess.Popen([str(exe),'-userdir',str(profile),'-configdir',str(profile/'config'),'-script',str(profile/'run.script')],cwd=rt,stdout=h,stderr=h)
u=C.windll.user32;u.GetWindowThreadProcessId.argtypes=[W.HWND,C.POINTER(W.DWORD)];u.IsWindowVisible.argtypes=[W.HWND];u.SetWindowLongW.argtypes=[W.HWND,C.c_int,C.c_long];u.MoveWindow.argtypes=[W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.BOOL];u.SetForegroundWindow.argtypes=[W.HWND]
def key(k,down):u.keybd_event(k,0,0 if down else 2,0)
def toggle():
 u.SetForegroundWindow(window);time.sleep(.2);key(0x11,True);time.sleep(1.2 if bits==32 else .4);key(0x4C,True);time.sleep(1.2 if bits==32 else .5);key(0x4C,False);time.sleep(.1);key(0x11,False);time.sleep(.2)

def wait(needle,timeout=100):
 until=time.monotonic()+timeout
 while time.monotonic()<until:
  s=log.read_text(errors='replace')
  if needle in s:return s
  if game.poll() is not None:raise RuntimeError('Game exit '+str(game.returncode))
  time.sleep(.1)
 raise RuntimeError('Timeout '+needle+'\n'+log.read_text(errors='replace')[-1800:])

try:
 wait('Script>>SLEEP:8000');wins=[]
 @C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
 def enum(hwnd,param):
  pid=W.DWORD();u.GetWindowThreadProcessId(hwnd,C.byref(pid))
  if pid.value==game.pid and u.IsWindowVisible(hwnd):wins.append(hwnd)
  return True
 u.EnumWindows(enum,0);assert wins;window=wins[-1];u.SetWindowLongW(window,-16,0x90000000);u.MoveWindow(window,0,0,1024,768,True);u.SetForegroundWindow(window)

 for i in range(len(views)):
  wait(f'Script>>REM PHOTO_{i}')
  time.sleep(.65)
  ImageGrab.grab(bbox=(0,0,1024,768)).save(out/f'{model}-{i}.png')
 wait('Script>>REM START_LIVE')
 toggle()
 wait('SU30_HIGH_ALPHA enabled=1',10)
 key(0x28,True)
 time.sleep(2.4)
 ImageGrab.grab(bbox=(0,0,1024,768)).save(out/f'{model}-turn.png')
 key(0x28,False)
 time.sleep(5)
 samples=[float(a) for a in re.findall(r'aoaDeg=([-0-9.]+).*?highAlpha=1',log.read_text(errors='replace'))]
 if samples:print(model,'game frames',len(samples),'peak',max(samples),'last',samples[-1],flush=True)
finally:
 key(0x28,False)
 game.terminate()
 game.wait(timeout=20)
 h.close()
