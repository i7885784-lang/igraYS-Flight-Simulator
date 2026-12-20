from pathlib import Path
import sys,time,subprocess,re
m=sys.argv[1]
rt=Path('runtime').resolve()
p=Path('profile').resolve()
p.mkdir()
script=(rt/f'Start_{m}.script').read_text()+'\nBTNFUNC:PAUSESIMULATION\nBTNFUNC:THROTTLEMAX\nBTNFUNC:PAUSESIMULATION\nBTNFUNC:PAUSESIMULATION\n'
script+='FLIGHTCMD:REPORT\nFLIGHTCMD:MODELCHECK\nFLIGHTCMD:TESTADVANCE 4\n'*31+'REM END_SPEED\nSLEEP:60000\n'
(p/'speed.script').write_text(script)
log=p/'log.txt'
with log.open('w') as h:
 g=subprocess.Popen([str(rt/'ysflight64_gl1.exe'),'-userdir',str(p),'-configdir',str(rt/('config-su30' if m=='Su30SM' else 'config')),'-script',str(p/'speed.script')],cwd=rt,stdout=h,stderr=h)
 try:
  for _ in range(150):
   time.sleep(.25)
   t=log.read_text(errors='replace')
   if 'Script>>REM END_SPEED' in t or g.poll()!=None:break
 finally:g.terminate()
def rows(prefix):
 return [dict(re.findall(r'(\w+)=([-\d.]+)',l)) for l in t.splitlines() if l.startswith(prefix+' ')]
for a,b in zip(rows('V8LEADER'),rows('MODELCHECK')):
 print('SPEED17',m,b['t'],a['y'],a['speed'],a['p'],b['ab'],b['throttle'],b['active'],b['spoiler'],b['aoaDeg'])
if len(rows('V8LEADER'))<31:print(t[-800:]);sys.exit(1)
