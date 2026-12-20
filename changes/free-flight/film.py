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
# Choose six actual flight views and keyboard inputs for the trailer.
angle,zoom,speed,alt,action={
 'Su57':('16 27 57',15,181,410,'flare'),
 'Su27':('34 5 52',16,240,200,'pull'),
 'Su30SM':('5 4 54',15,183,1400,'roll'),
 'MiG29':('68 11 62',14,201,550,'flare'),
 'Su34':('0 5 48',16,213,110,'power'),
 'Su47':('0 16 80',11,190,640,'flare')
}[model]
scenario=(rt/(model+'_Play.yfs')).read_text()
scenario=scenario.replace('ATTITUDE 40deg','ATTITUDE 0deg').replace('180m/s',f'{speed}m/s').replace('1000m',f'{alt}m')
(rt/'Camera.yfs').write_text(scenario)
script='WAITFOR:GUI\nSLEEP:500\n'+'GUI:CLOSEMODAL\n'*4+'SLEEP:4100\nFILE:OPEN Camera.yfs\nGUI:CLICK mainDlg flyNow\nWAITFOR:FLYING\n'
script+=f'FLIGHTCMD:LABAIM 0 0 -4\nFLIGHTCMD:LABVIEW {angle} 0\n'+('BTNFUNC:VIEWZOOM\n'*zoom)
if action in ('power','pull','roll'):script+='BTNFUNC:THROTTLEMAX\n'
script+='REM START_LIVE\n'+('FLIGHTCMD:REPORT\nFLIGHTCMD:MODELCHECK\nSLEEP:100\n'*150)
script+='SLEEP:60000\n';(profile/'run.script').write_text(script);log=profile/'game.log';h=log.open('w');game=subprocess.Popen([str(exe),'-userdir',str(profile),'-configdir',str(rt/'config'),'-script',str(profile/'run.script')],cwd=rt,stdout=h,stderr=h)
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
 u.SetForegroundWindow(window)
 u.SetCursorPos(4,4)
 start=time.monotonic()
 events={'flare':{9:(17,0),14:(70,0),24:(70,2),28:(17,2)},
         'roll':{16:(39,0),45:(39,2)},
         'power':{55:(37,0),62:(37,2)},
         'pull':{21:(40,0),36:(40,2)}}[action]
 for i in range(120):
  time.sleep(max(0,start+i/20-time.monotonic()))
  if i in events:
   key,flags=events[i]
   u.keybd_event(key,0,flags,0)
  frame=ImageGrab.grab(bbox=(0,0,1024,768))
  frame.save(out/f'{model}-{i:03}.jpg',quality=94)
 counts=re.findall(r'V8SHOWUNIT slot=0 flare=(\d+)',log.read_text(errors='replace'))
 print('FLARES',counts)
finally:
 for code in (70,17,37,39,40):u.keybd_event(code,0,2,0)
 game.terminate()
 game.wait(timeout=20)
 h.close()
