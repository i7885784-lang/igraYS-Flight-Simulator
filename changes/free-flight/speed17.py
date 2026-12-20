from pathlib import Path
import sys,time,subprocess,re
m=sys.argv[1]
rt=Path('runtime').resolve()
p=Path('profile').resolve()
p.mkdir()
script=(rt/f'Start_{m}.script').read_text()+'\nBTNFUNC:THROTTLEMAX\nSLEEP:200\n'
script+='FLIGHTCMD:REPORT\nSLEEP:1000\n'*46+'REM END_SPEED\nSLEEP:60000\n'
(p/'speed.script').write_text(script)
log=p/'log.txt'
with log.open('w') as h:
 g=subprocess.Popen([str(rt/'ysflight32_gl1.exe'),'-userdir',str(p),'-configdir',str(rt/('config-su30' if m=='Su30SM' else 'config')),'-script',str(p/'speed.script')],cwd=rt,stdout=h,stderr=h)
 try:
  for _ in range(300):
   time.sleep(.25)
   t=log.read_text(errors='replace')
   if 'Script>>REM END_SPEED' in t or g.poll()!=None:break
 finally:g.terminate()
def rows(prefix):
 return [dict(re.findall(r'(\w+)=([-\d.]+)',l)) for l in t.splitlines() if prefix+' ' in l]
for l in t.splitlines():
 if l.startswith(('V8LEADER ','V8SHOWUNIT ','V7REPORT ')):print(m,l)
