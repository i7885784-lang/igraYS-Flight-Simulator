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
angle=f'{15+heading} 9 44'
zoom=13
action='roll'
scenario=(rt/(model+'_Play.yfs')).read_text()
for key,value in [('FIELDNAM',field+' 0 0 0 0 0 0 FALSE LOADAIR:FALSE'),
                  ('AIRPCMND ATTITUDE',str(heading)+'deg 0deg 0deg'),
                  ('AIRPCMND POSITION',xyz),('AIRPCMND INITSPED','215m/s' if wind else '200m/s')]:
 scenario=re.sub('(?m)^'+key+r' .*$',key+' '+value,scenario)
(rt/'Camera.yfs').write_text(scenario)
script='WAITFOR:GUI\nSLEEP:500\n'+'GUI:CLOSEMODAL\n'*4+'SLEEP:4100\nFILE:OPEN Camera.yfs\nGUI:CLICK mainDlg flyNow\nWAITFOR:FLYING\n'
if pilot or scene=='cabin':script+='BTNFUNC:COCKPITVIEW\n'
else:script+=f'FLIGHTCMD:LABAIM {x} {y} {z}\nFLIGHTCMD:LABVIEW {angle} 0\n'+('BTNFUNC:VIEWZOOM\n'*zoom)
if wind:script+='BTNFUNC:THROTTLEMAX\n'
elif action in ('fast','pull','roll'):script+='BTNFUNC:THROTTLEMAX\n'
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
 time.sleep(.3)
 if pilot:
  def motion():
   u.keybd_event(16,0,0,0)
   time.sleep(.15)
   u.keybd_event(112,0,0,0)
   time.sleep(.35)
   u.keybd_event(112,0,2,0)
   u.keybd_event(16,0,2,0)
   time.sleep(.35)
  motion()
  wait('PILOT_MOTION 0',5)
  motion()
  wait('PILOT_MOTION 1',5)
 if wind:
  def gust(level):
   u.keybd_event(16,0,0,0)
   time.sleep(.16)
   u.keybd_event(117,0,0,0)
   time.sleep(.45)
   u.keybd_event(117,0,2,0)
   u.keybd_event(16,0,2,0)
   wait(f'AIR_SETTING {level}',5)
   time.sleep(.22)
  gust(1)
 mode=1 if wind else {model:1,'canyon':1,'ridge':1,'chase':1,'pass':2,'ground':3}.get(scene)
 if mode:
  u.keybd_event(16,0,0,0)
  time.sleep(.1)
  u.keybd_event(112+mode,0,0,0)
  time.sleep(.6)
  u.keybd_event(112+mode,0,2,0)
  u.keybd_event(16,0,2,0)
  wait(f'SCENIC_VIEW {mode}',4)
 if wind:
  startlog=len(log.read_text(errors='replace'))
 start=time.monotonic()
 for i in range(192):
  time.sleep(max(0,start+i/24-time.monotonic()))
  if pilot:
   for n,key,up in ((21,40,0),(38,40,2),(82,39,0),(94,39,2),(111,37,0),(123,37,2)):
    if i==n:u.keybd_event(key,0,up,0)
  if wind:
   for n,key,up in ((30,39,0),(122,39,2)):
    if i==n:u.keybd_event(key,0,up,0)
  if scene=='chase' and i in (38,70):u.keybd_event(39,0,0 if i==38 else 2,0)
  if scene==model:
   # One timed reversal, then neutral. Log actual aircraft response.
   for n,key,up in ((20,39,0),(39,39,2),(50,37,0),(69,37,2)):
    if i==n:u.keybd_event(key,0,up,0)
  frame=ImageGrab.grab(bbox=(0,0,1024,768))
  frame.save(out/f'{i:03}.jpg',quality=93)
 elapsed=time.monotonic()-start
 report=log.read_text(errors='replace')
 times=re.findall(r'V7REPORT time=([0-9.]+)',report)
 print('PASS TAKE',scene,elapsed,times[0],times[-1],len(times))
 assert float(times[-1])-float(times[0])>5
 if wind:
  gust(2)
  gust(0)
  rows=[dict(re.findall(r'(\w+)=(-?[0-9.]+)',line)) for line in report[startlog:].splitlines() if line.startswith('MODELCHECK ')]
  aoa=[float(r['aoaDeg']) for r in rows]
  speeds=[float(r['speed']) for r in rows]
  print('FLOW',model,'samples',len(rows),'speed start,min,end',speeds[0],min(speeds),speeds[-1],'aoa peak,end',max(aoa),aoa[-1],flush=True)
  rates=[float(r['rollRate']) for r in rows]
  print('POWER',model,'throttle',rows[0]['throttle'],rows[-1]['throttle'],'AB samples',sum(r['ab']=='1' for r in rows),'peak roll',max(map(abs,rates)),'end',rates[-1],flush=True)
  assert all(r['active']=='1' for r in rows) and min(speeds)>0
  # Integrate measured body-axis rate, not Euler bank (wraps at +/-180).
  ts=[float(r['t']) for r in rows]
  travel=sum((b-a)*(x+y)*.5 for a,b,x,y in zip(ts,ts[1:],rates,rates[1:]))
  print('TRAVEL',model,round(travel,1),'largest sample gap',max(b-a for a,b in zip(ts,ts[1:])),flush=True)
  assert max(map(abs,rates))>20 and any(r['ab']=='1' for r in rows)
 if scene==model or pilot:
  rows=[dict(re.findall(r'(\w+)=(-?[0-9.]+)',line)) for line in report.splitlines() if line.startswith('MODELCHECK ')]
  rates=[float(r['rollRate']) for r in rows]
  print('REVERSAL',model,len(rows),min(rates),max(rates),rates[-1],flush=True)
  if pilot:
   print('PILOT CAMERA',model,'pitch',max(abs(float(r['pitchRate'])) for r in rows))
   assert max(abs(float(r['pitchRate'])) for r in rows)>1
  else:assert min(rates)<-1 and max(rates)>1 and abs(rates[-1])<4
  assert max(abs(float(r['rudder'])) for r in rows)<.001
 if scene in ('before','after','lite','ridge','canyon'):
  time.sleep(2)
  strip=ImageGrab.grab(bbox=(0,0,1024,768))
  strip.save(scene+'.png')
  print('FPS sample after two seconds without capture')
finally:
 for code in (9,81,70,17,37,39,40):u.keybd_event(code,0,2,0)
 game.terminate()
 game.wait(timeout=20)
 h.close()
