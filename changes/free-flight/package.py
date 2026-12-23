"""Repack the pinned Windows release. Keep complete source separately."""
from pathlib import Path
import hashlib, json, re, sys, zipfile
from clean_wings import clean

BASE={32:'8d0ca475cefdf07ac96500ba0685bafe7c6585c4d760bd885b3f61dc0cc20d0a',
      64:'dcf6aa2385e7b5d1bd132d562bd66422d7a3663f78597a4d513ef8098325dc07'}
TAG='free-flight-29'
URL='https://github.com/i7885784-lang/igraYS-Flight-Simulator/releases/download/'+TAG+'/'
# Game balance presets. Upper and lower lift shoulders and full-stick demand.
CURVES={'su27':(21,-15,24),'mig29':(19,-14,22),'su30sm':(22,-16,24),
        'su34':(18,-13,21),'su47':(23,-15,25),'su57':(24,-17,26)}
def sha(b):
    return hashlib.sha256(b).hexdigest()

# Game reference configuration, without external stores. kg, kg, m^2.
AIRFRAME={'su27':(16380,9400,62),'mig29':(10900,3500,38),'su30sm':(18800,9640,62),
          'su34':(22500,12100,62),'su47':(19500,12000,56),'su57':(18500,11100,82)}
# Combined ratings in tonnes-force, estimates for the selected engine variants.
# Retain dry settings where the supplied table only specified reheat.
RATINGS={'mig29':(10.08,16.6),'su27':(15.54,25),'su30sm':(15.54,25),
         'su34':(18,27),'su47':(18,31),'su57':(18,30)}
# REFACRUS also sets zero-incidence lift. Reduce the uncommanded climb
# on airframes which exchange speed for altitude early in a straight run.
# REFTCRUS sets the drag intercept in YSFlight AutoCalculate. With
# 0.8 on all six, calculated transonic drag exceeded available thrust.
CRUISE={'su27':.71,'mig29':.74,'su30sm':.70,'su34':.54,'su47':.69,'su57':.55}
def fields(model):
    dry_thrust,reheat=RATINGS[model]
    dry,fuel,area=AIRFRAME[model]
    return {b'REFACRUS':b'20000ft' if model in ('su34','su57') else b'5500ft',b'REFTCRUS':str(CRUISE[model]).encode(),b'THRMILIT':f'{dry_thrust}t'.encode(),b'THRAFTBN':f'{reheat}t'.encode(),
            b'WEIGHCLN':f'{dry}kg'.encode(),b'WEIGFUEL':f'{fuel}kg'.encode(),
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

def pressure_sound(cabin):
    # Original short filtered pressure transient. No external sound assets.
    import io, wave, struct, random, math
    rng=random.Random(709)
    dst=io.BytesIO()
    rate=22050
    frames=bytearray()
    bass=air=0.
    for i in range(rate):
        t=i/rate
        air=.89*air+.11*rng.uniform(-1,1)
        bass=.978*bass+.022*rng.uniform(-1,1)
        if cabin:
            v=(.44*air+.67*bass)*math.sin(math.pi*t)**2
        else:
            v=0.
            for delay,gain in ((0,1),(.104,.68),(.183,.18)):
                u=t-delay
                if u>=0:
                    v+=gain*(.51*math.sin(380*u)*math.exp(-44*u)
                        +(.82*air+1.6*bass)*math.exp(-6*u))*min(1,u*950)
        frames.extend(struct.pack('<h',round(29000*math.tanh(v)*min(1,(1-t)*30))))
    with wave.open(dst,'wb') as sound:
        sound.setparams((1,2,rate,0,'NONE','not compressed'))
        sound.writeframes(frames)
    return dst.getvalue()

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
        # Only bundle geometry actually referenced by the six flight profiles.
        lists={}
        keep={'aircraft/su27_panel.isp','aircraft/su27cockpit.dnm'}
        for path in old.namelist():
            if path.startswith('runtime/aircraft/') and path.endswith('.lst'):
                rows=[]
                for line in old.read(path).decode('ascii').splitlines():
                    parts=line.split()
                    if not parts or Path(parts[0]).stem not in CURVES:continue
                    rows.append(line)
                    keep.update(duplicates.get(item,item) for item in parts)
                if rows:lists[path[8:]]=('\r\n'.join(rows)+'\r\n').encode()
        for path in old.namelist():
            if path.startswith('README_') and '/' not in path:continue
            assert path.startswith('runtime/') and '..' not in path
            name=path[8:]
            if not name or name.startswith(('rollback-','history/')):continue
            if '/' not in name and not (name.endswith(('_Play.yfs','.script','.bat')) or name in ('20181124','ys_timestamp.txt','ereadme.txt','jreadme.txt','readme.txt')):continue
            if name.startswith('mission/'):continue  # Legacy scenarios need removed aircraft.
            if name.startswith('aircraft/') and '-source/' not in name and name not in lists and name not in keep:continue
            if name.startswith('aircraft/') and '-source/' in name:
                if not Path(name).name.lower().startswith(('license','notice','copying','readme')):continue
            if name==f'Play_Su30SM_{bits}.bat':continue
            if name in duplicates:continue
            data=old.read(path)
            if name=='scenery/scenery.lst':
                data+=b'\r\nCEDAR_BAY scenery/cedar.fld scenery/cedar.stp\r\n'
            if name.startswith("aircraft/") and name.endswith(".dnm"):data=clean(Path(name).stem,data)
            if name in lists:data=lists[name]
            if name.endswith(('/flight.cfg','/network.cfg')):
                data=data.replace(b'"F-18E_SUPERHORNET"',b'"SU-27_FLANKER"').replace(b'"AOMORI"',b'"NORTH_KYUSYU"').replace(b'"MISAWA_RW10"',b'"NAGASAKI_RW32"')
            if name.endswith('/option.cfg'):
                data=data.replace(b'LANGUAGE AUTO',b'LANGUAGE "FILE:ru.uitxt"')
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
                data=re.sub(rb'(?m)^FIELDNAM \S+',b'FIELDNAM CEDAR_BAY',data)
                data=re.sub(rb'(?m)^AIRPCMND ATTITUDE [^\r\n]+',b'AIRPCMND ATTITUDE 0deg 0deg 0deg',data)
                data=re.sub(rb'(?m)^AIRPCMND POSITION [^\r\n]+',b'AIRPCMND POSITION 0m 185m -1400m',data)
                data=re.sub(rb'(?m)^AIRPCMND LOADWEPN [^\n]*\n',b'',data)
            new.writestr(path,data)
        from cedar import build,starts
        new.writestr('runtime/scenery/cedar.fld',build())
        new.writestr('runtime/scenery/cedar.stp',starts())
        new.writestr('START.bat',('@echo off\r\ncd /d "%~dp0runtime"\r\nif not exist user mkdir user\r\n'
            f'start "" {binary} -userdir "%~dp0runtime\\user" -configdir "%~dp0runtime\\config"\r\n').encode('ascii'))
        # Keep the optional low-end profile independent of the normal settings.
        for n in list(new.namelist()):
            if n.startswith('runtime/config/'):
                new.writestr(n.replace('/config/','/config-lite/'),new.read(n).replace(b'GDTEXTURE TRUE',b'GDTEXTURE FALSE'))
        new.writestr('START_LITE.bat',new.read('START.bat').replace(b'\\config"',b'\\config-lite"'))
        new.writestr('runtime/humidity.txt',b'78\r\n')
        new.writestr('runtime/sound/sonic.wav',pressure_sound(False))
        new.writestr('runtime/sound/transonic.wav',pressure_sound(True))
        new.writestr('runtime/'+binary,exe)
        new.writestr('runtime/SOURCE_DOWNLOADS.txt',URL+'FreeFlight_Sources.zip\r\n')
        new.writestr('runtime/START_RU.txt',('Распакуйте архив целиком и запустите START.bat. Для слабого ПК есть START_LITE.bat с отключённой текстурой земли и отдельными настройками. Выберите самолёт и карту, нажмите «Быстрый старт». На карте CEDAR_BAY в списке «В бухте» выберите Аэродром, Ущелье или Перевал. Заправка 20%, 50% или 100% меняет массу и инерцию. По умолчанию выбрана карта CEDAR_BAY (Кедровая бухта). В кабине активна реакция головы на разгон, торможение и перегрузки. Shift+F1 в кабине включает или выключает её, снаружи возвращает к виду пилота с включённым эффектом. Shift+F6 меняет дополнительный ветер по кругу — слабый, порывистый, выключен. В начале он выключен. Shift+F2 — плавное сопровождение вдоль траектории со стабильным горизонтом, Shift+F3 — пролёт, Shift+F4 — наблюдение с земли. Для новой точки нажмите комбинацию ещё раз. F2 возвращает обычную внешнюю камеру, F1 — вид из кабины. Для прямого запуска без меню используйте runtime/Play_ с названием самолёта.\r\n'
            'Q добавляет газ, A убавляет, Tab переключает форсаж. Тяга и расход зависят от высоты, скорости и угла атаки. Характер конденсации у каждой машины свой. Двигателям нужно время для выхода на режим. Самолёт уже в воздухе. Стрелки вверх и вниз управляют тангажом, влево и вправо — креном.\r\n'
            'В версии 29 стрелки быстрее отклоняют ручку по крену и тангажу. Темп крена зависит от скорости, плотности воздуха, перегрузки и срыва. При расходе топлива меняются центровка и инерция по трём осям. При переходе через скорость звука плавно меняется продольная устойчивость. Значения оценочные.\r\n'
            'Y (русская Н) без Ctrl переключает обычное управление и пилотаж с индивидуальным пределом угла атаки в воздухе. Backspace, затем 0 в верхнем ряду отключает автопилот. В ручном полёте автоподруливание отключено.\r\nВидимость конденсата зависит от влажности, скоростного напора и нагрузки на крыло. При резком манёвре пелена может появиться на короткое время. При плавном переходе через скорость звука облако может быть видно примерно 3–5 секунд в достаточно влажном воздухе. Это игровая настройка. Влажность для эффектов задаётся числом от 0 до 100 в humidity.txt до запуска игры. В кабине при переходе через Мах 1 слышен тихий шум. Звуковой удар слышен со стороны при прохождении волны через наблюдателя.\r\n').encode('utf-8-sig'))
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        assert len([n for n in z.namelist() if n.startswith('runtime/Play_') and n.endswith('.bat')])==6
        assert z.read('START.bat')
        assert {Path(n).stem for n in z.namelist() if n.startswith('runtime/aircraft/') and n.endswith('.dat')}==set(CURVES)
        assert sum(len(data.splitlines()) for data in lists.values())==6
        for name in keep:assert z.read('runtime/'+name)
        for n in z.namelist():
            if n.endswith('_Play.yfs'):assert b'FIELDNAM CEDAR_BAY ' in z.read(n)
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
