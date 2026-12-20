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
scene=sys.argv[3]
profile=root/'profiles'/scene
(profile/'config').mkdir(parents=True,exist_ok=True);(profile/'config/option.cfg').write_text('OPENDEMO FALSE\nFONTHEIGHT 18\nLANGUAGE "FILE:ru.uitxt"\n')
x,y,tail={'Su27':(-1.263,-.191,9.182),'MiG29':(-.957,-.176,6.635),
          'Su30SM':(1.19,-.50,9.641),'Su34':(1.192,-.484,8.867),
          'Su47':(.796,-.377,10.064),'Su57':(-1.394,.120,8.666)}[model]
close=scene.endswith('Side')
aim=0
if close:y,tail=0,2
angle='0 -30 62' if close else '0 0 19'
zoom=19 if close else 22
speed=135
scenario=(rt/(model+'_Play.yfs')).read_text()
scenario=scenario.replace('ATTITUDE 40deg','ATTITUDE 0deg').replace('180m/s',f'{speed}m/s').replace('1000m','280m')
(rt/'Camera.yfs').write_text(scenario)
script='WAITFOR:GUI\nSLEEP:500\n'+'GUI:CLOSEMODAL\n'*4+'SLEEP:4100\nFILE:OPEN Camera.yfs\nGUI:CLICK mainDlg flyNow\nWAITFOR:FLYING\n'
script+=f'BTNFUNC:PAUSESIMULATION\nFLIGHTCMD:LABAIM {aim} {y} -{tail}\nFLIGHTCMD:LABVIEW {angle} 0\n'+('BTNFUNC:VIEWZOOM\n'*zoom)
script+='FLIGHTCMD:TESTADVANCE 0.45\nREM START_LIVE\n'
for i in range(120):
 if not close and i in (48,73):script+=f"FLIGHTCMD:LABVIEW {10 if i==48 else -15} 0 19 0\n"
 if i in (30,89):
  button='THROTTLEMAX' if i==30 else 'THROTTLEIDLE'
  script+=f'BTNFUNC:{button}\nBTNFUNC:PAUSESIMULATION\nBTNFUNC:PAUSESIMULATION\n'
 script+=f'FLIGHTCMD:TESTADVANCE 0.075\nFLIGHTCMD:MODELCHECK\nREM SNAP{i:03}\nSLEEP:100\n'
script+='SLEEP:60000\n';(profile/'run.script').write_text(script);log=profile/'game.log';h=log.open('w');game=subprocess.Popen([str(exe),'-userdir',str(profile),'-configdir',str(profile/'config'),'-script',str(profile/'run.script')],cwd=rt,stdout=h,stderr=h)
u=C.windll.user32;u.GetWindowThreadProcessId.argtypes=[W.HWND,C.POINTER(W.DWORD)];u.IsWindowVisible.argtypes=[W.HWND];u.SetWindowLongW.argtypes=[W.HWND,C.c_int,C.c_long];u.MoveWindow.argtypes=[W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.BOOL];u.SetForegroundWindow.argtypes=[W.HWND]
def wait(needle,timeout=100):
 until=time.monotonic()+timeout
 while time.monotonic()<until:
  s=log.read_text(errors='replace')
  if needle in s:return s
  if game.poll() is not None:raise RuntimeError('Game exit '+str(game.returncode))
  time.sleep(.1)
 raise RuntimeError('Timeout '+needle+'\n'+log.read_text(errors='replace')[-1800:])

try:
 wait('Script>>SLEEP:4100');wins=[]
 @C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
 def enum(hwnd,param):
  pid=W.DWORD();u.GetWindowThreadProcessId(hwnd,C.byref(pid))
  if pid.value==game.pid and u.IsWindowVisible(hwnd):wins.append(hwnd)
  return True
 u.EnumWindows(enum,0);assert wins;window=wins[-1];u.SetWindowLongW(window,-16,0x90000000);u.MoveWindow(window,0,0,1024,768,True);u.SetForegroundWindow(window)

 if scene=='Su27':
  time.sleep(1.7)
  ImageGrab.grab(bbox=(0,0,1024,768)).save('Menu17.png')
 wait('Script>>REM START_LIVE')
 time.sleep(.25)
 u.SetForegroundWindow(window)
 u.SetCursorPos(4,4)
 start=time.monotonic()
 for i in range(120):
  wait(f'Script>>REM SNAP{i:03}')
  frame=ImageGrab.grab(bbox=(0,0,1024,768))
  frame.save(out/f'{model}-{i:03}.jpg',quality=96)
 print(scene,'elapsed',time.monotonic()-start,flush=True)
 lines=log.read_text(errors='replace').splitlines()
 print('REHEAT',scene,sum(' ab=1 ' in l for l in lines if l.startswith('MODELCHECK')),flush=True)
 print([l[:350] for l in lines if l.startswith('MODELCHECK')][::10],flush=True)
finally:
 game.terminate()
 game.wait(timeout=20)
 h.close()
