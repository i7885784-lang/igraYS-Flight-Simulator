"""Start every shipped scenario in Windows. Read actual game time after WAITFOR:FLYING."""
from pathlib import Path
import subprocess,sys,time,zipfile,re
bits=int(sys.argv[1])
root=Path('check').resolve()
with zipfile.ZipFile(next(Path.cwd().glob('FreeFlight_x*.zip'))) as z:z.extractall(root)
rt=root/'runtime'
exe=rt/f'ysflight{bits}_gl1.exe'
for bat in sorted(rt.glob('Play_*.bat')):
    model=bat.stem[5:]
    command=bat.read_text()
    script=rt/f'Start_{model}.script'
    assert exe.name in command and script.name in command
    original=script.read_text()
    assert f'FILE:OPEN {model}_Play.yfs' in original and 'WAITFOR:FLYING' in original
    test=root/(model+'.script')
    test.write_text(original+'\n'+('FLIGHTCMD:REPORT\nSLEEP:350\n'*16)+'SLEEP:30000\n')
    profile=root/model
    profile.mkdir()
    cfg=rt/('config-su30' if model=='Su30SM' else 'config')
    assert 'OPENDEMO FALSE' in (cfg/'option.cfg').read_text()
    assert '-configdir' in command and '-userdir' in command
    log=root/(model+'.log')
    with log.open('wb') as stream:
        game=subprocess.Popen([exe,'-userdir',profile,'-configdir',cfg,'-script',test],cwd=rt,stdout=stream,stderr=stream)
        try:
            until=time.monotonic()+80
            while time.monotonic()<until:
                data=log.read_text(errors='replace')
                times=[float(v) for v in re.findall(r'V7REPORT time=([0-9.]+)',data)]
                if times and times[-1]>times[0]+.25:
                    print('PASS',model,bits,times,flush=True)
                    break
                if game.poll()!=None:raise RuntimeError(data[-800:])
                time.sleep(.25)
            else:raise RuntimeError(model+' timeout '+data[-900:])
        finally:
            game.terminate()
            game.wait(timeout=15)
