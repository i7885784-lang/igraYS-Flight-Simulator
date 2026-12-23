from package import *
old=Path('/tmp/flightbase/Su30SM_ControlBase_FullSources.zip')
assert sha(old.read_bytes())=='f3b2870c8dc4f1a72b10b1f7063063cf39c0a708cb60b92e600c91c9755f7f32'
with zipfile.ZipFile('/tmp/FreeFlight_Sources.zip','w',zipfile.ZIP_DEFLATED) as out:
    with zipfile.ZipFile(old) as z:
        for n in z.namelist():
            if n.startswith(('generated/','dist/')):out.writestr(n,z.read(n))
    with zipfile.ZipFile('/tmp/flightbase/Su30SM_ControlBase_Windows_x64.zip') as z:
        for n in z.namelist():
            if n.startswith('runtime/aircraft/') and '-source/' in n:out.writestr(n,z.read(n))
    for f in Path('/tmp/runjet/engine').rglob('*'):
        if f.is_file():out.write(f,f.relative_to('/tmp/runjet'))
    for folder in ('su30sm-nozzle-vector','su30sm-high-alpha','su30sm-control-base','free-flight'):
        for f in (Path('changes')/folder).rglob('*'):
            if f.is_file() and '__pycache__' not in f.parts:out.write(f)
    for n in ['flight-effects','free-flight-01','free-flight-source','free-flight-photos','free-flight-modes','free-flight-pitch','check-views']:out.write('.github/workflows/'+n+'.yml')
    out.writestr('BUILD.txt','From the archive root run python changes/su30sm-high-alpha/build_candidate.py 64 or 32 on Ubuntu. Dependencies and pinned runtime packaging are in .github/workflows/flight-effects.yml and free-flight-01.yml. The engine/ tree already includes patches.\n')
with zipfile.ZipFile('/tmp/FreeFlight_Sources.zip') as z:assert z.testzip() is None
