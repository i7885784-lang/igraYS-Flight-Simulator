"""Cedar Bay. Bake static native Pict2, terrain and collidable scenery into a field."""
from math import sin, cos, pi, hypot, exp
from random import Random
from collections import defaultdict

def build():
    rng=Random(882)
    pick=rng.choice
    uniform=rng.uniform
    packs=[]; items=[]
    def pack(kind,suffix,lines,x=0,z=0,lod=0):
        name=f'cb{len(packs):04d}.{suffix}'
        packs.extend([f'PCK "{name}" {len(lines)}',*lines])
        items.extend([kind,f'FIL "{name}"',f'POS {x} 0 {z} 0 0 0','ID 0'])
        if lod:items.append(f'LOD {lod}')
        items.append('END')
    # Batch coplanar quads by material within each painter's layer. Split
    # only short-range details into cells for native frustum and LOD culling.
    batches=defaultdict(list)
    layer=0
    def paint(c,points,limit=0):
        assert len(points)==4
        tile=tuple(int(u//1000) for u in points[0]) if limit else ()
        batches[layer,tile,limit,c].extend(points)
    def rect(c,x,z,w,d,limit=0):
        a,b=w/2,d/2
        paint(c,[(x-a,z-b),(x+a,z-b),(x+a,z+b),(x-a,z+b)],limit)
    def path(c,x,z,X,Z,width,limit=0):
        k=width*.5/hypot(X-x,Z-z)
        a,b=(Z-z)*k,(x-X)*k
        paint(c,[(x-a,z-b),(X-a,Z-b),(X+a,Z+b),(x+a,z+b)],limit)
    def shade(c,k):return tuple(min(255,round(v*k)) for v in c)
    # Group objects by district so the native frustum and range tests discard whole batches.
    tiles=defaultdict(list)
    def face(c,*p,far=5700):
        x,_,z=p[0]
        tiles[int(x//600),int(z//600),far].append((c,p))
    def box(x,z,w,d,h,c,roof,y=0):
        a,b=w/2,d/2
        lower=[(x-a,y,z-b),(x+a,y,z-b),(x+a,y,z+b),(x-a,y,z+b)]
        upper=[(i,h,j) for i,_,j in lower]
        for i,k in enumerate([.79,.92,1,.65]):
            face(shade(c,k),lower[i-1],upper[i-1],upper[i],lower[i])
        face(roof,*upper[::-1])
        if not y:
            paint((67,81,69),[(x-a,z-b),(x+a,z-b),(x+a+h*.72,z-b-h*.5),(x-a+h*.72,z-b-h*.5)])
            paint((67,81,69),[(x+a,z-b),(x+a,z+b),(x+a+h*.72,z+b-h*.5),(x+a+h*.72,z-b-h*.5)])
    def pine(x,z,h):
        c=pick([(47,82,65),(53,89,61),(68,97,69),(63,100,74)])
        r=h*.31
        path((59,80,54),x,z,x+h*.77,z-h*.54,r*1.6,3300)
        base=[(x+r*cos(i*pi/2),.2,z+r*sin(i*pi/2)) for i in range(4)]
        for i in range(4):face(shade(c,[.9,.75,1,1.12][i]),base[i-1],(x,h,z),base[i],far=3400)
    # Sheltered coast. Continuous strips mark shallow water and sand.
    shore=[]
    for z in range(-24000,24001,300):
        x=780+190*sin(z*.0016)+115*cos(z*.0028)+max(0,abs(z)-3200)*.32
        shore.append((round(x),z))
    for (x,z),(X,Z) in zip(shore,shore[1:]):
        # Leave a cutout for the runway corridor. Avoid filling a pixel
        # several times with textured grass underneath the asphalt.
        if -1500<=z<1500:
            rect((99,128,81),-12235,z+150,23530,300)
            paint((99,128,81),[(470,z),(x,z),(X,Z),(470,Z)])
        else:
            paint((99,128,81),[(-24000,z),(x,z),(X,Z),(-24000,Z)])
        for a,b,c in [(0,18,(202,191,148)),(18,30,(140,189,181)),(30,108,(62,146,153)),(108,340,(46,126,150))]:
            paint(c,[(x+a,z),(x+b,z),(X+b,Z),(X+a,Z)])
    layer=10
    # Patchwork farms, field tracks, irrigation ditches and windbreaks.
    for i in range(-11,2):
        for j in range(-14,14):
            x=i*246+123; z=j*302+151
            if i>=-2 and abs(z)<1650:continue
            base=pick([(130,151,87),(142,151,88),(104,137,80),(165,158,96),(91,124,80),(116,145,86)])
            layer=10
            if abs(x)>=1750 or abs(z)>=3500:rect(base,x,z,241,297)
            layer=11
            if abs(x)<1750 and abs(z)<3500:
              for k in range(3):
                rect(shade(base,pick([.88,1.08])),x+80*(k-1),z,77,294)
            if abs(x)<950 and abs(z)<3000:
                layer=12
                for k in range(-3,4,2):rect(shade(base,.90),x+k*20,z,2,286,1800)
            if -8<i<-2 and j%5==0:
                for k in range(3):pine(x+uniform(-100,100),z-130+uniform(-4,4),uniform(8,19))
    layer=20
    # Coastal route with paired carriageways, distance marks and feeder roads.
    for x in (-515,515):
        layer=20
        rect((158,150,119),x,0,23,10700)
        layer=21
        rect((80,87,86),x,0,17,10700)
        layer=22
        for k in (-7.6,7.6):rect((197,196,174),x+k,0,.4,10700)
        for z in range(-3300,3300,32):rect((223,217,180),x,z,.48,10,2500)
    layer=30
    for z in range(-4500,4900,900):
        rect((97,100,92),-1990,z,2960,11)
        if abs(z)>1700:rect((97,100,92),0,z,1030,11)
    for i in range(-2,3):
        for j in range(3):
            x=-755-j*244;z=i*900+325
            if rng.random()<.35:continue
            rect((145,143,125),x,z,168,285)
            rect((83,89,87),x,z,12,310)
            for k in range(2):
                for sign in (-1,1):
                    box(x+sign*uniform(24,56),z+k*79-80,uniform(18,38),uniform(15,35),uniform(6,23),
                        (202,196,176),pick([(107,118,124),(151,96,72),(96,110,113),(182,175,155)]))
    layer=40
    # Airfield. Keep approach and runway clear.
    grass=(119,145,90);asphalt=(69,75,78);white=(231,226,205);yellow=(239,184,57)

    layer=41
    for i in range(-25,25):
        color=grass if i%2 else (112,139,84)
        z=i*60+30
        rect(color,253,z,434,60)
        rect(color,-89,z,106,60)
        if abs(z)<870:
            rect(color,-439.75,z,60.5,60)
            rect(color,-132.25,z,32.5,60)
        else:
            rect(color,-293,z,354,60)
    for k in (-1,1):
        rect(grass,0,k*1490,72,20)
        rect((104,108,100),0,k*1470,72,20)
        rect((104,108,100),33*k,0,6,2920)
    layer=50
    rect((125,130,124),-279,0,261,1750)
    rect((97,103,103),-129,0,26,2830)
    layer=50.5
    rect(yellow,-129,0,.8,2820)
    layer=51
    for z in (-1400,-865,-390,0,390,865,1400):
        rect((96,102,103),-80,z,114,25)
        rect(yellow,-80,z,108,.8)
        rect(yellow,-55,z,1.6,22)
    layer=60

    layer=60.5
    rect(asphalt,0,0,60,2920)
    layer=61
    for k in (-1,1):
        rect(white,k*28,0,.9,2920)
        for z in range(-1420,1421,60):
            rect((205,208,186),k*34,z,1.6,3,2000)
        for a in range(8):rect(white,(a-3.5)*5.8,k*1410,2.8,45)
        for a in (750,900,1050,1200):
            for side in (-1,1):
                rect(white,side*16,k*a,7 if a==1050 else 3,35)
        for x in (-6,6):
            rect((56,62,64),x,k*1100,2.4,330)
        for a in range(5):
            for x in (-13,13):rect((239,208,117),x,k*(1490+30*a),3,3,2500)
    for z in range(-1320,1321,60):rect(white,0,z,1.15,31)
    # Distinct threshold numerals seen on both approaches (36 and 18).
    for sign,code in [(-1,"36"),(1,"18")]:
        for ox,digit in zip((-6,6),code):
            for seg,(dx,dz,bx,bz) in enumerate([(0,10,8,2),(4,5,2,10),(4,-5,2,10),
                        (0,-10,8,2),(-4,-5,2,10),(-4,5,2,10),(0,0,8,2)]):
                if str(seg) in {'3':'01236','6':'023456','1':'12','8':'0123456'}[digit]:
                    rect(white,-sign*(ox+dx),sign*(1353-dz),bx,bz)
    layer=70
    for z in range(-800,801,160):
        box(-357,z,86,109,20,(169,177,177),(196,206,202))
        for dz in (-24,0,24):box(-313,z+dz,2,21,15,(77,92,102),(115,129,129))
        for dx in (-20,0,20):box(-357+dx,z,5,96,20.8,(144,167,174),(148,171,178),20)
        rect(yellow,-231,z,135,1)
        for dz in (-40,40):
            rect(yellow,-251,z+dz,57,1)
            rect(yellow,-279,z+dz,1,28)
    box(-190,295,21,21,39,(197,193,166),(228,222,193))
    box(-190,295,35,34,42,(167,177,178),(203,200,193),39)
    box(-190,295,32,31,50,(36,69,87),(202,209,204),42)
    box(-190,295,35,34,52,(198,202,190),(226,219,196),50)
    box(-190,295,1,1,68,(218,112,68),white,52)
    for z in (-1050,1050):
        for i in range(6):
            box(-285+42*(i%3),z+42*(i//3),32,32,12,(203,197,173),(99,120,128))
    for sign in (-1,1):
        for j in range(12):
            z=-1540+j*278
            for k in range(7):pine(sign*uniform(420,455),z+k*11,uniform(10,22))
    layer=80
    # Broken rows beyond the thresholds continue the optic flow.
    for sign in (-1,1):
        for j in range(9):
            for k in range(4):
                pine(sign*uniform(160,226),1760+j*243+k*15,uniform(10,20))
    # Fishing harbour, piers, warehouses and a striped lighthouse.
    for z in (-695,-505,-340):
        rect((138,144,135),775,z,510,58)
        for x in (565,640,715):box(x,z,54,30,12,(169,171,157),(124,95,78))
        for x in range(780,990,24):box(x,z,17,9,7,pick([(168,77,59),(76,117,127),(196,166,99)]),(175,175,160))
    for j in range(6):box(1008,-340,11,11,(j+1)*6,white if j%2==0 else (196,65,41),white,j*6)
    box(1008,-340,15,15,40,(47,69,80),white,36)
    # A quiet first stretch gives time to line up before the first bend.
    def gorge(z):
        d=max(0,z-8500)
        return -435*(1-cos(d/1240))+98*sin(d/637)
    def passage(z):
        d=max(0,z-250)
        return -6500+740*sin(d/1840)-290*sin(d/720)
    for axis,start,stop in [(gorge,4600,20600),(passage,-15000,23000)]:
        def stream(z):return axis(z)+33*sin(z/277)+18*cos(z/161)
        for z in range(start,stop,200):
            x,X=stream(z),stream(z+200)
            for layer,w,c in [(90,82,(166,159,127)),(91,67,(61,136,146)),(92,43,(50,116,133))]:
                # Join consecutive strips without gaps.
                a=w*(1+.17*sin(z/371))*.5
                b=w*(1+.17*sin((z+200)/371))*.5
                paint(c,[(x-a,z),(x+a,z),(X+b,z+200),(X-b,z+200)])
            layer=93
            side=1 if (z//1600)%2 else -1
            if (z//200)%5 in (0,1):
                for k in range(3):
                    t=z+k*21
                    pine(stream(t)+side*uniform(68,96),t,uniform(12,24))
    # Small riverside refuge with a landing stage.
    for j in range(3):
        box(-127,7020+46*j,18,25,9,(204,185,158),(155,71,49))
    rect((143,129,111),-115,7000,125,7)
    groups=defaultdict(list)
    for (level,tile,limit,color),pts in batches.items():
        groups[level,tile,limit].append((color,pts))
    for (level,tile,limit) in sorted(groups):
        ink=['Pict2']
        for color,pts in groups[level,tile,limit]:
            ink+=['QDR','COL %d %d %d'%color]
            ink.extend('VER %.2f %.2f'%v for v in pts)
            ink.append('ENDO')
        pack('PC2','pc2',ink+['ENDPICT'],lod=limit)

    for (i,j,lod),faces in tiles.items():
        vertices={}; polys=[]
        for c,p in faces:
            ids=[vertices.setdefault(v,len(vertices)) for v in p]
            a,b,d=p[:3]
            u,v,w=[q-r for q,r in zip(b,a)]
            l,m,n=[q-r for q,r in zip(d,a)]
            normal=(v*n-w*m,w*l-u*n,u*m-v*l)
            length=sum(q*q for q in normal)**.5
            polys+=['F','V '+' '.join(map(str,ids)),'N 0 0 0 '+' '.join(f'{q/length:.5f}' for q in normal),'C %d %d %d 255'%c,'E']
        pack('SRF','srf',['Surf']+['V %.2f %.2f %.2f'%v for v in vertices]+polys+['E'],lod=lod)
    # Native height fields also drive the collision surface. Keep their edges
    # identical across tiles and leave flat valley cells to the ground drawing.
    def mountain(x0,z0,nx,nz,dx,dz,alt):
        heights={}
        for j in range(nz+1):
            for i in range(nx+1):
                y=round(alt(x0+i*dx,z0+j*dz)) if 0<i<nx and 0<j<nz else 0
                heights[i,j]=max(0,y)
        for J in range(0,nz,10):
            for I in range(0,nx,12):
                a,b=min(nx-I,12),min(nz-J,10)
                lines=['TerrMesh',f'NBL {a} {b}',f'TMS {dx} {dz}']
                for j in range(J,J+b+1):
                    for i in range(I,I+a+1):
                        y=heights[i,j]
                        line=f'BLO {y}'
                        if i<I+a and j<J+b:
                            r,t,u=heights[i+1,j],heights[i,j+1],heights[i+1,j+1]
                            h=(y+r+t+u)/4
                            slope=hypot((r+u-y-t)/(2*dx),(t+u-y-r)/(2*dz))
                            c=(67,101,72) if h<410 else (64,89,80)
                            if h>820 or slope>.94:c=(122,126,119)
                            if h>1180 and slope<1.35:c=(163,169,168)
                            if h>1390 and slope<1.12:c=(221,230,233)
                            s=1+.19*sin(i*.62+j*.44)+uniform(-.072,.072)
                            line+=pick([' R',' L'])
                            for k in range(2):line+=' %d %d %d %d'%(int(h>0),*shade(c,s*uniform(.955,1.04)))
                        lines.append(line)
                pack('TER','ter',lines+['END'],x0+I*dx,z0+J*dz)
    def wall(x,z,axis,width,scale):
        d=abs(x-axis)-width
        if d<=0:return 0
        shoulder=min(1,d/1210)
        folds=.78+.15*sin(z/540+x/735)+.09*cos(x/283-z/388)+.065*sin(x/175+z/201)
        return scale*folds*shoulder*uniform(.91,1.1)
    mountain(-3500,4600,20,40,250,400,lambda x,z:
        wall(x,z,gorge(z),290+47*sin(z/517),1630)*min(1,(z-4600)/1100,(20600-z)/1400))
    mountain(-12500,-15000,24,76,375,500,lambda x,z:
        wall(x,z,passage(z),500+123*cos(z/760),2080)*min(1,abs(z+9300)/1200,abs(z-10400)/1100))
    mountain(-3500,-15000,18,21,250,500,lambda x,z:
        wall(x,z,-750+650*sin(z/1760),420,1160))
    mountain(3800,-5000,10,21,500,500,lambda x,z:
        1080*sin(pi*(x-3800)/5000)*sin(pi*(z+5000)/10500)*uniform(.61,1.04))
    items+=['RGN','ARE -30 -1460 30 1460','POS 0 0 0 0 0 0','ID 1','TAG "RUNWAY"','END',
            'RGN','ARE -405 -875 -145 875','POS 0 0 0 0 0 0','ID 2','TAG "TAXIWAY"','END']
    return ('\n'.join(['FIELD','FLDNAME CEDAR_BAY','GND 38 102 137','SKY 95 161 204',
                         'DEFAREA LAND','BASEELV 0.00m','MAGVAR 0.00deg',*packs,*items])+'\n').encode()

def starts():
    return b'N RW36\nC POSITION 0m 1m -1400m\nC ATTITUDE 0deg 0deg 0deg\nC INITSPED 0m/s\nC CTLTHROT 0\nC CTLLDGEA TRUE\nN RW18\nC POSITION 0m 1m 1400m\nC ATTITUDE 180deg 0deg 0deg\nC INITSPED 0m/s\nC CTLTHROT 0\nC CTLLDGEA TRUE\n'
