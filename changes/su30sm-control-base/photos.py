"""Actual Windows keyboard flight; no pose/position injection."""
from pathlib import Path
import sys,ctypes as C,ctypes.wintypes as W,subprocess,time,re,json,shutil
from PIL import ImageGrab,ImageStat
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'changes/su30sm-high-alpha'))
from build_candidate import ROOT,STAGE,MODEL,COCKPIT,baseline,pe,SHA
bits=64
rt=ROOT/'runtime'
out=ROOT/'shots'
out.mkdir()
import zipfile
archive=ROOT/'Su30SM_ControlBase_Windows_x64.zip'
assert SHA(archive.read_bytes())=='dcf6aa2385e7b5d1bd132d562bd66422d7a3663f78597a4d513ef8098325dc07'
with zipfile.ZipFile(archive) as z:z.extractall(ROOT)
exe=rt/'ysflight64_gl1.exe'
assert SHA((rt/'aircraft/su30sm.dnm').read_bytes())==MODEL and SHA((rt/'aircraft/su30smcockpit.dnm').read_bytes())==COCKPIT
profile=out/'profile';(profile/'config').mkdir(parents=True,exist_ok=True);(profile/'config/option.cfg').write_text('OPENDEMO FALSE\nFONTHEIGHT 18\nLANGUAGE "FILE:ru.uitxt"\n')
fixture='''YFSVERSI 20180930
FIELDNAM AOMORI 0 0 0 0 0 0 FALSE LOADAIR:FALSE
INITPLYR AIR 1
CANCONTI TRUE
ENVIRONM DAY
EXTENSIO AIRSHOW_V8 CONFIG 0 0 0 16 0.2 0.35
AIRPLANE SU-30SM_CUSTOM TRUE
IDENTIFY 0
IDANDTAG 1 "HIGH_ALPHA_CHECK"
AIRPCMND UNLOADWP
AIRPCMND INITFUEL 50%
AIRPCMND ATTITUDE 0deg 0deg 0deg
AIRPCMND POSITION 48641.81m 2500m -11082.90m
AIRPCMND INITSPED 166.666667m/s
AIRPCMND CTLLDGEA FALSE
AIRPCMND CTLTHROT 0.4
AIRPCMND CTLABRNR FALSE
'''
if bits==32:fixture=fixture.replace('FIELDNAM AOMORI','FIELDNAM STRAIGHT_TEST')
(out/'start.yfs').write_text(fixture)
script='WAITFOR:GUI\nSLEEP:500\n'+'GUI:CLOSEMODAL\n'*4+'SLEEP:8000\nFILE:OPEN '+str(out/'start.yfs').replace('\\','/')+'\nGUI:CLICK mainDlg flyNow\nWAITFOR:FLYING\n'

script+='FLIGHTCMD:TESTADVANCE .1\nBTNFUNC:PAUSESIMULATION\n'
views=[(135,-16,130),(40,-23,130),(115,6,115),(215,-9,105),(55,4,110),(145,14,100)]
for i,(a,b,d) in enumerate(views):
 script+=f'BTNFUNC:COCKPITVIEW\nFLIGHTCMD:LABAIM 0 0 0\nFLIGHTCMD:LABVIEW {a} {b} {d} 0\n'+'BTNFUNC:VIEWZOOM\n'*26+f'REM PHOTO_{i}\nSLEEP:2200\n'
script+='SLEEP:60000\n';(out/'run.script').write_text(script);log=out/'game.log';h=log.open('w');game=subprocess.Popen([str(exe),'-userdir',str(profile),'-configdir',str(profile/'config'),'-script',str(out/'run.script')],cwd=rt,stdout=h,stderr=h)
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
  ImageGrab.grab(bbox=(0,0,1024,768)).save(out/f'jet{i}.png')
finally:
 game.terminate()
 game.wait(timeout=20)
 h.close()
