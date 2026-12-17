"""Repack the pinned Windows release. Keep complete source separately."""
from pathlib import Path
import hashlib, json, re, sys, zipfile

BASE={32:'8d0ca475cefdf07ac96500ba0685bafe7c6585c4d760bd885b3f61dc0cc20d0a',
      64:'dcf6aa2385e7b5d1bd132d562bd66422d7a3663f78597a4d513ef8098325dc07'}
TAG='free-flight-06'
URL='https://github.com/i7885784-lang/igraYS-Flight-Simulator/releases/download/'+TAG+'/'
# Game balance presets. Upper and lower lift shoulders and full-stick demand.
CURVES={'su27':(21,-15,24),'mig29':(19,-14,22),'su30sm':(22,-16,24),
        'su34':(18,-13,21),'su47':(23,-15,25),'su57':(24,-17,26)}
def sha(b):
    return hashlib.sha256(b).hexdigest()

# Game reference configuration, without external stores. kg, kg, m^2.
AIRFRAME={'su27':(16380,9400,62),'mig29':(10900,3500,38),'su30sm':(18800,9640,62),
          'su34':(22500,12100,62),'su47':(19500,12000,56),'su57':(18500,11100,82)}
def fields(model):
    dry,fuel,area=AIRFRAME[model]
    return {b'WEIGHCLN':f'{dry}kg'.encode(),b'WEIGFUEL':f'{fuel}kg'.encode(),
            b'WINGAREA':f'{area}m^2'.encode()}

def tune(data,model):
    angles=CURVES[model]
    for key,value in fields(model).items():
        data,count=re.subn(rb'(?m)^'+key+rb'[ \t]+\S+',key+b' '+value,data)
        assert count==1,(model,key)
    for key,value in zip(('CRITAOAP','CRITAOAM','MXIPTAOA'),angles):
        data,count=re.subn(b'(?m)^'+key.encode()+rb'[ \t]+[-.0-9]+deg',f'{key} {value}deg'.encode(),data)
        assert count==1,key
    return data

def package(base,bits,exe,out):
    assert sha(base.read_bytes())==BASE[bits]
    binary=f'ysflight{bits}_gl1.exe'
    with zipfile.ZipFile(base) as old,zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as new:
        duplicates={}
        for model in CURVES:
            low=f'aircraft/{model}_coarse.dnm'
            main=f'aircraft/{model}.dnm'
            if 'runtime/'+low in old.namelist() and old.read('runtime/'+low)==old.read('runtime/'+main):
                duplicates[low]=main
        print('Shared geometry',list(duplicates))
        for path in old.namelist():
            if path.startswith('README_') and '/' not in path:continue
            assert path.startswith('runtime/') and '..' not in path
            name=path[8:]
            if not name or name.startswith(('rollback-','history/')):continue
            if '/' not in name and not (name.endswith(('_Play.yfs','.script','.bat')) or name in ('20181124','ys_timestamp.txt','ereadme.txt','jreadme.txt','readme.txt')):continue
            if name.startswith('aircraft/') and '-source/' in name:
                if not Path(name).name.lower().startswith(('license','notice','copying','readme')):continue
            if name==f'Play_Su30SM_{bits}.bat':continue
            if name in duplicates:continue
            data=old.read(path)
            if name.endswith('.lst'):
                for low,main in duplicates.items():
                    data=data.replace(low.encode(),main.encode())
            if name=='config/option.cfg':
                data=data.replace(b'OPENDEMO TRUE',b'OPENDEMO FALSE')
            if name.startswith('Play_') and name!='Play_Su30SM.bat':
                data=data.replace(b'start "" ',b'if not exist "user" mkdir "user"\r\nstart "" ').replace(b' -script ',b' -userdir "%~dp0user" -configdir "%~dp0config" -script ')
            if name=='Play_Su30SM.bat':data=old.read(f'runtime/Play_Su30SM_{bits}.bat')
            if name.startswith('aircraft/') and name.endswith('.dat') and Path(name).stem in CURVES:
                data=tune(data,Path(name).stem)
            if name.endswith('_Play.yfs'):
                data=re.sub(rb'(?m)^AIRPCMND LOADWEPN [^\n]*\n',b'',data)
            new.writestr(path,data)
        new.writestr('runtime/'+binary,exe)
        new.writestr('runtime/SOURCE_DOWNLOADS.txt',URL+'FreeFlight_Sources.zip\r\n')
        new.writestr('runtime/START_RU.txt',('Распакуйте всю папку runtime. Запустите Play_ с названием самолёта, например Play_Su27.bat.\r\n'
            'Самолёт уже в воздухе. Стрелки вверх и вниз управляют тангажом, влево и вправо — креном.\r\n'
            'При расходе топлива меняются центровка и инерция по трём осям. При переходе через скорость звука плавно меняется продольная устойчивость. Значения оценочные.\r\n'
            'Y (русская Н) без Ctrl переключает обычное управление и пилотаж с индивидуальным пределом угла атаки в воздухе. Backspace, затем 0 в верхнем ряду отключает автопилот. В ручном полёте автоподруливание отключено.\r\nПри перегрузке могут появляться белые следы у законцовок крыла.\r\n').encode('utf-8-sig'))
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        assert len([n for n in z.namelist() if n.endswith('.bat')])==6
        assert len([n for n in z.namelist() if n.endswith('.exe')])==1
        for model in CURVES:
            assert z.read('runtime/aircraft/'+model+'.dnm')
            dat=z.read('runtime/aircraft/'+model+'.dat')
            for key,value in fields(model).items():
                assert re.findall(rb'(?m)^'+key+rb'[ \t]+(\S+)',dat)==[value]
        print(out,len(z.namelist()),out.stat().st_size,sum(i.file_size for i in z.infolist()))

if __name__=='__main__':
    bits=int(sys.argv[1])
    arch='x86' if bits==32 else 'x64'
    root=Path('built')
    exe=(root/f'ysflight{bits}_gl1.exe').read_bytes()
    info=json.loads((root/'build-info.json').read_text())
    assert info['bits']==bits and sha(exe)==info['exe_sha256']
    package(Path(f'Su30SM_ControlBase_Windows_{arch}.zip'),bits,exe,Path(f'FreeFlight_{arch}.zip'))
