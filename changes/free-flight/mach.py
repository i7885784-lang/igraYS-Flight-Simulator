from pathlib import Path
import sys,subprocess,re,time
m=sys.argv[1]
rt=Path('runtime').resolve()
profile=Path('check28').resolve()
profile.mkdir()
sc=(rt/(m+'_Play.yfs')).read_text()
sc=re.sub('AIRPCMND POSITION .*','AIRPCMND POSITION 0m 1450m 0m',sc).replace('180m/s','320m/s').replace('CTLTHROT 0.55','CTLTHROT 0.96')
(rt/'check.yfs').write_text(sc)
(rt/'humidity.txt').write_text('84')
cmd=(rt/('Start_'+m+'.script')).read_text().replace(m+'_Play.yfs','check.yfs')
cmd+='\nBTNFUNC:THROTTLEMAX\nFLIGHTCMD:LABVIEW 68 7 44 0\n'+('FLIGHTCMD:MODELCHECK\nFLIGHTCMD:REPORT\nSLEEP:100\n'*500)
f=profile/'flight.script';f.write_text(cmd)
log=profile/'game.log'
with log.open('wb') as h:
 game=subprocess.Popen([rt/'ysflight64_gl1.exe','-userdir',profile,'-configdir',rt/'config','-script',f],cwd=rt,stdout=h,stderr=h)
 try:
  for i in range(240):
   time.sleep(.5)
   s=log.read_text(errors='replace')
   rows=[dict(re.findall(r'(\w+)=(-?[0-9.]+)',l)) for l in s.splitlines() if l.startswith('MODELCHECK ')]
   if rows and (float(rows[-1]['speed'])>344 or float(rows[-1]['t'])-float(rows[0]['t'])>32):break
  cloud=[float(x) for x in re.findall(r'CLOUD10 time=[0-9.]+ mach=([0-9.]+)',s)]
  print('RUN28',m,'alt',re.findall(r'V8LEADER .*?y=([-0-9.]+)',s)[-1:],'start/end',rows[0]['speed'],rows[-1]['speed'],'times',rows[0]['t'],rows[-1]['t'],'cloud',len(cloud),min(cloud or [0]),max(cloud or [0]),flush=True)
  assert float(rows[-1]['speed'])>340.3
 finally:
  game.terminate();game.wait()
