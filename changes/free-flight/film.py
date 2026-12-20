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
profile=root/'profiles'/scene
(profile/'config').mkdir(parents=True,exist_ok=True);(profile/'config/option.cfg').write_text('OPENDEMO FALSE\nFONTHEIGHT 18\nLANGUAGE "FILE:ru.uitxt"\n')
# Camera framing only. The aircraft flies from the shipped air start.
x,y,z={'Su57':(1.7,.597,-4.2),'Su30SM':(0,.237,-6.5),
 'Su27':(0,.424,-6.7),'Su34':(0,.482,-7),
 'Su47':(1.45,.303,-4),'MiG29':(1.80,.455,-1.92)}[model]
speed,alt=182,650
if scene=='fast':
 angle,zoom,action='34 15 50',17,'fast'
 speed,alt=293,76
 x,y,z=0,0,-2
elif scene=='cabin':
 action='pull'
 speed,alt=185,460
elif scene=='bank':
 angle,zoom,action='10 70 21',29 if model=='MiG29' else 26,'flare'
elif scene=='trail':
 angle,zoom,action='12 13 61',13,'flare'
 x,y,z=0,3,-7
else:
 angle,zoom='9 7 47',15
 x,y,z=0,0,-2
 action='roll'
scenario=(rt/(model+'_Play.yfs')).read_text()
scenario=scenario.replace('ATTITUDE 40deg','ATTITUDE 0deg').replace('180m/s',f'{speed}m/s').replace('1000m',f'{alt}m')
(rt/'Camera.yfs').write_text(scenario)
script='WAITFOR:GUI\nSLEEP:500\n'+'GUI:CLOSEMODAL\n'*4+'SLEEP:4100\nFILE:OPEN Camera.yfs\nGUI:CLICK mainDlg flyNow\nWAITFOR:FLYING\n'
if scene=='cabin':script+='BTNFUNC:COCKPITVIEW\n'
else:script+=f'FLIGHTCMD:LABAIM {x} {y} {z}\nFLIGHTCMD:LABVIEW {angle} 0\n'+('BTNFUNC:VIEWZOOM\n'*zoom)
if action in ('fast','pull','roll'):script+='BTNFUNC:THROTTLEMAX\n'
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
 title={'Su57':'Су-57','Su27':'Су-27','Su30SM':'Су-30СМ','Su34':'Су-34','Su47':'Су-47','MiG29':'МиГ-29'}[model]
 font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',21)
 label={'fast':'Малая высота','bank':'Кассета','trail':'След ловушек','flight':'Крен','cabin':'Тангаж'}[scene]
 held=False
 start=time.monotonic()
 events={'flare':{9:(17,0),14:(70,0),24:(70,2),28:(17,2)},
         'roll':{16:(39,0),48:(39,2)},
         'fast':{},
         'pull':{19:(40,0),35:(40,2)}}[action]
 for i in range(100):
  time.sleep(max(0,start+i/20-time.monotonic()))
  if i in events:
   key,flags=events[i]
   u.keybd_event(key,0,flags,0)
   held=flags==0
  frame=ImageGrab.grab(bbox=(0,0,1024,768))
  lines=log.read_text(errors='replace').splitlines()
  recent=next((l for l in reversed(lines) if l.startswith('MODELCHECK ')),'')
  data=dict(re.findall(r'(\w+)=(-?[0-9.]+)',recent))
  if data:
   speedText=f"{float(data['speed'])*3.6:.0f} км/ч"
   if action in ('roll','pull'):
    value=float(data['rollRate' if action=='roll' else 'pitchRate'])
    note=('Клавиша нажата' if held else 'Отпущена' if i>20 else 'Нейтраль')+f'     {abs(value):.0f}°/с'
   elif action=='flare':
    flares=re.findall(r'V8SHOWUNIT slot=0 flare=(\d+)', '\n'.join(lines))
    note='Осталось   '+(flares[-1] if flares else '—')
   else:note='Форсаж' if data['ab']=='1' else 'Разгон'
   bar=ImageDraw.Draw(frame)
   bar.rectangle((0,698,1024,767),fill='#0a1727')
   bar.rectangle((0,698,int(1024*(i+1)/100),701),fill='#5ee2f2')
   for xval,txt,color in ((24,title,'#65e2ef'),(192,label,'white'),(464,note,'#ffc460' if held else '#e2eff7'),(850,speedText,'white')):
    bar.text((xval,719),txt,font=font,fill=color)
  frame.save(out/f'{model}-{i:03}.jpg',quality=94)
 counts=re.findall(r'V8SHOWUNIT slot=0 flare=(\d+)',log.read_text(errors='replace'))
 print('FLARES',counts)
 if action=='flare' and model in ('Su27','MiG29'):
  capacity=96 if model=='Su27' else 60
  assert counts and int(counts[0])==capacity and int(counts[-1])<capacity,counts
finally:
 for code in (70,17,37,39,40):u.keybd_event(code,0,2,0)
 game.terminate()
 game.wait(timeout=20)
 h.close()
