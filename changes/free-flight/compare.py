"""Capture actual Windows release aircraft at comparable angles."""
import re, ctypes as C, ctypes.wintypes as W, subprocess, time, zipfile, sys
from pathlib import Path
from PIL import ImageGrab,ImageDraw,ImageFont
bits=64
model=sys.argv[1]
root=Path.cwd()
rt=root/'runtime'
exe=rt/'ysflight64_gl1.exe'
out=root/'screenshots'/sys.argv[2]
out.mkdir(parents=True,exist_ok=True)
scene=sys.argv[3]
wind=scene.startswith('wind-')
pilot=scene.startswith('pilot-')
cfg=rt/'config/flight.cfg'
cfg.write_bytes(cfg.read_bytes().replace(b'FRMPERSEC FALSE',b'FRMPERSEC TRUE'))
if scene=='lite':cfg.write_bytes(cfg.read_bytes().replace(b'GDTEXTURE TRUE',b'GDTEXTURE FALSE'))
profile=root/'profiles'/scene
(profile/'config').mkdir(parents=True,exist_ok=True);(profile/'config/option.cfg').write_text('OPENDEMO FALSE\nFONTHEIGHT 18\nLANGUAGE "FILE:ru.uitxt"\n')
# Camera framing only. The aircraft flies from the shipped air start.
x,y,z=0,0,0
old=scene=='before'
field='ATSUGI_AIRBASE' if old else 'CEDAR_BAY'
xyz='-408m 85m -2314m' if old else '0m 85m -2350m'
if pilot or scene=='canyon':xyz='0m 180m 5800m'
if scene=='ridge' or scene==model:xyz='-6500m 360m -3000m'
if scene=='valley':xyz='0m 115m 6500m'
if wind:xyz='0m 850m 4500m'
heading=-10 if old else 0
wave=scene.endswith('wave')
angle='68 7 44' if wave else '86 4 44'
xyz='0m 1250m 1400m' if wave else '0m 2850m 3000m'
(rt/'humidity.txt').write_text('84')
zoom=10
action='roll'
scenario=(rt/(model+'_Play.yfs')).read_text()
for key,value in [('FIELDNAM',field+' 0 0 0 0 0 0 FALSE LOADAIR:FALSE'),
                  ('AIRPCMND ATTITUDE',str(heading)+'deg 0deg 0deg'),
                  ('AIRPCMND POSITION',xyz),('AIRPCMND INITSPED','313m/s' if wave else '164m/s')]:
 scenario=re.sub('(?m)^'+key+r' .*$',key+' '+value,scenario)
(rt/'Camera.yfs').write_text(scenario)
script='WAITFOR:GUI\nSLEEP:500\n'+'GUI:CLOSEMODAL\n'*4+'SLEEP:4100\nFILE:OPEN Camera.yfs\nGUI:CLICK mainDlg flyNow\nWAITFOR:FLYING\n'
if pilot or scene=='cabin':script+='BTNFUNC:COCKPITVIEW\n'
else:script+=f'FLIGHTCMD:LABAIM {x} {y} {z}\nFLIGHTCMD:LABVIEW {angle} 0\n'+('BTNFUNC:VIEWZOOM\n'*zoom)
if wave:script+='BTNFUNC:THROTTLEMAX\n'

script+='REM START_LIVE\n'+('FLIGHTCMD:REPORT\nFLIGHTCMD:MODELCHECK\nSLEEP:55\n'*360)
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
 time.sleep(.3)

 if not wave:
  u.keybd_event(89,0,0,0)
  time.sleep(.65)
  u.keybd_event(89,0,2,0)
  wait('SU30_HIGH_ALPHA enabled=1',6)
 start=time.monotonic()
 for i in range(288 if wave else 360):
  time.sleep(max(0,start+i/24-time.monotonic()))
  if not wave:
   for n,key,up in ((20,40,0),(89,40,2),(92,9,0),(100,9,2),(103,81,0),(156,81,2)):
    if i==n:u.keybd_event(key,0,up,0)
  ImageGrab.grab(bbox=(0,0,1024,768)).save(out/f'{i:03}.jpg',quality=93)
 report=log.read_text(errors='replace')
 rows=[dict(re.findall(r'(\w+)=(-?[0-9.]+)',line)) for line in report.splitlines() if line.startswith('MODELCHECK ')]
 speeds=[float(r['speed']) for r in rows]
 angles=[float(r['aoaDeg']) for r in rows]
 cloud=[float(v) for v in re.findall(r'CLOUD10 time=([0-9.]+)',report)]
 print('TAKE',scene,'speed m/s start min end',speeds[0],min(speeds),speeds[-1],'aoa peak end',max(angles),angles[-1],'cloud',len(cloud),cloud[-1]-cloud[0] if cloud else 0,'elapsed',time.monotonic()-start,flush=True)
 assert all(r['active']=='1' for r in rows)
finally:
 for key in (9,40,81,89):u.keybd_event(key,0,2,0)
 game.terminate()
 game.wait(timeout=15)
 h.close()
