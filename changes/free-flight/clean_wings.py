"""Remove only the mount meshes from the checksum-pinned base DNM assets."""
import json
from pathlib import Path

# Half-open face intervals of the isolated underwing mounts and wingtip
# launch rails. Su-34 also has a centreline rack. The caps use the original
# wing section's perimeter vertices where removing a rail opens the tip.
MESH=json.loads(Path(__file__).with_name('clean_wings.json').read_text())
NODES={'su57':b'ExternalPylons','su27':b'WingtipSideLaunchers','su34':b'OwnTipLaunchers'}

def clean(model,data):
    if model not in MESH and model not in NODES:return data
    node=NODES.get(model)
    if node:
        # Standalone roots, never delete a parent/child reference.
        start=data.index(b'SRF "'+node+b'"')
        end=data.index(b'END\n',start)+4
        assert b'NCH 0\n' in data[start:end]
        data=data[:start]+data[end:]
        start=data.index(b'PCK '+node+b'.srf ')
        end=data.index(b'\nE\nE\n',start)+5
        data=data[:start]+data[end:]
        assert node not in data
    if model not in MESH:return data
    spec=MESH[model]
    start=data.index(b'PCK '+spec['surface'].encode()+b' ')
    first=data.index(b'\n',start)+1
    end=data.index(b'\nE\nE\n',first)+5
    header=data[start:first].rsplit(b' ',1)
    body=data[first:end]
    assert body.count(b'\n')==int(header[1])
    vertices,*faces=body[:-2].split(b'\nF\n')
    assert len(faces)==spec['faces']
    skip={i for a,b in spec['remove'] for i in range(a,b)}
    faces=[face.rstrip(b'\n') for i,face in enumerate(faces) if i not in skip]
    for normal,cap in zip((-1,1),spec['caps']):
        for a,b in zip(cap[1:],cap[2:]):
            faces.append(f'C 105 130 146\nN {normal} 0 0\nV {cap[0]} {a} {b}\nE'.encode())
    body=b'\nF\n'.join([vertices,*faces])+b'\nE\n'
    print(model,'removed mount faces',len(skip),'tip closures',len(spec['caps']))
    return data[:start]+header[0]+b' '+str(body.count(b'\n')).encode()+b'\n'+body+data[end:]
