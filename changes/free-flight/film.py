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
heading,pitch,distance={
 'Su57':(110,6,36),'Su27':(127,19,38),'MiG29':(62,9,32),
 'Su30SM':(108,11,38),'Su34':(126,19,41),'Su47':(67,21,39)
}[model]
scenario=(rt/(model+'_Play.yfs')).read_text()
scenario=scenario.replace('180m/s','365m/s').replace('CTLTHROT 0.55','CTLTHROT 0.86')
(rt/'Camera.yfs').write_text(scenario)
script='WAITFOR:GUI\nSLEEP:500\n'+'GUI:CLOSEMODAL\n'*4+'SLEEP:4100\nFILE:OPEN Camera.yfs\nGUI:CLICK mainDlg flyNow\nWAITFOR:FLYING\n'
script+=f'BTNFUNC:PAUSESIMULATION\nFLIGHTCMD:LABVIEW {heading} {pitch} {distance} 0\n'+('BTNFUNC:VIEWZOOM\n'*6)+'BTNFUNC:PAUSESIMULATION\nREM START_LIVE\n'+('FLIGHTCMD:MODELCHECK\nSLEEP:100\n'*100)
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

 wait('Script>>REM START_LIVE')
 time.sleep(.25)
 u.SetForegroundWindow(window)
 u.SetCursorPos(4,4)
 start=time.monotonic()
 for i in range(144):
  time.sleep(max(0,start+i/12-time.monotonic()))
  frame=ImageGrab.grab(bbox=(0,0,1024,768))
  frame.save(out/f'{scene}-{i:03}.jpg',quality=91)
 print(scene,'elapsed',time.monotonic()-start,flush=True)
 lines=log.read_text(errors='replace').splitlines()
 visible=[float(l.split()[1].split('=')[1]) for l in lines if l.startswith('CLOUD10 ') and float(l.split('alpha=')[1])>.05]
 print('CONE',model,len(visible),visible[:1],visible[-1:],round(visible[-1]-visible[0],3) if visible else 0,flush=True)
 print([l[:350] for l in lines if l.startswith('MODELCHECK')][::10],flush=True)
finally:
 game.terminate()
 game.wait(timeout=20)
 h.close()
