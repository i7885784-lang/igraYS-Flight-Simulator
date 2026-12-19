// Included inside Wake after Frame and noise. The texture describes a
// line-of-sight integral across one shock cell, repeated along the jet.
static GLuint cellMap(bool veil){
 static GLuint maps[2]={};
 GLuint &name=maps[veil];
 if(name && glIsTexture(name))return name;
 glGenTextures(1,&name);
 glBindTexture(GL_TEXTURE_2D,name);
 unsigned char pixels[128*128*4];
 for(int y=0;y<128;++y)for(int x=0;x<128;++x){
  double u=(x+.5)/128.,v=fabs((y+.5)/64.-1),phase=6.2831853*u;
  double core=.5-.5*cos(phase),edge=.59+.075*cos(phase);
  double sum=0,hot=0;
  for(int z=0;z<24;z++){
   double r=sqrt(v*v+(z+.5)*(z+.5)/576.);
   double d=(r-edge)*10;
   // Alternating expansion and compression with a luminous shear layer.
   sum+=.34*exp(-3*r*r)+.68*exp(-d*d);
   double ray=(r-.55*fabs(2*u-1))*8;
   hot+=core*(.65*exp(-ray*ray)+.76*exp(-12*r*r));
  }
  double a=sum/15,b=hot/14;
  auto dst=pixels+4*(y*128+x);
  if(veil){
   // Airglow attenuates background colour before the additive highlights.
   // Preserve the soft rim on both light sky and saturated terrain.
   // Neutral intensity maps let each engine supply its own spectrum.
   dst[0]=dst[1]=dst[2]=255*sat(.89+.24*b);
   dst[3]=255*sat(1.48*a+.48*b)*fade((1-v)*5);
   continue;
  }
  dst[0]=dst[1]=dst[2]=255*sat(.72*a+.89*b);dst[3]=255*fade((1-v)*5);
 }
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT);
 glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,128,128,0,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
 return name;
}
// A seamless strip of stretched, irregular gas filaments shared by all
// engines. Vary the radial mixing along the plume in the strip geometry.
static GLuint filamentMap(){
 static GLuint name=0;
 if(name && glIsTexture(name))return name;
 glGenTextures(1,&name);glBindTexture(GL_TEXTURE_2D,name);
 unsigned char pixels[256*64];
 for(int y=0;y<64;y++)for(int x=0;x<256;x++){
  double u=x/256.,v=(y+.5)/64.;
  auto cyclic=[&](double f,double g){
   return mix(noise((1+u)*f,g*v),noise(u*f,g*v),fade(u));
  };
  double flow=.57*cyclic(14,7)+.30*cyclic(31,13)+.13*cyclic(52,21);
  pixels[256*y+x]=255*fade((flow-.32)*2.05)*fade(5*(1-fabs(2*v-1)));
 }
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT);
 glTexImage2D(GL_TEXTURE_2D,0,GL_ALPHA,256,64,0,GL_ALPHA,GL_UNSIGNED_BYTE,pixels);
 return name;
}
// Refract the rendered scene locally. A single reusable 512x512 copy texture
// serves both engines, with no CPU readback and no full-window render pass.
struct ExhaustView {
 GLdouble mv[16],pr[16];GLint vp[4];
 bool valid=false;
 bool project(const V &v,double &x,double &y,double &z,double &scale){
  if(!valid){
   glGetDoublev(GL_MODELVIEW_MATRIX,mv);glGetDoublev(GL_PROJECTION_MATRIX,pr);
   glGetIntegerv(GL_VIEWPORT,vp);valid=true;
  }
  double a[4],b[4];
  for(int k=0;k<4;k++)a[k]=mv[k]*v.x()+mv[4+k]*v.y()+mv[8+k]*v.z()+mv[12+k];
  for(int k=0;k<4;k++)b[k]=pr[k]*a[0]+pr[4+k]*a[1]+pr[8+k]*a[2]+pr[12+k]*a[3];
  if(b[3]<.1 || fabs(b[2])>b[3])return false;
  x=vp[0]+vp[2]*.5*(1+b[0]/b[3]);y=vp[1]+vp[3]*.5*(1+b[1]/b[3]);
  z=b[2]/b[3];scale=fabs(pr[5]/b[3])*vp[3]*.5;
  return true;
 }
 void distort(const V &base,const V &axis,double radius,double length,double heat,
              double facing,double time,double travel){
  double x,y,z,s,X,Y,Z,S;
  if(!project(base,x,y,z,s)||!project(base+axis*length,X,Y,Z,S))return;
  double r=radius*s,R=radius*S*(1.55+.68*heat);
  if(r<3 || heat<.01)return;
  double dx=X-x,dy=Y-y,ll=dx*dx+dy*dy;
  // Limit cost at extreme zoom. Keep the hottest section near the exit.
  double border=(std::min)(185.,R+6);
  int left=int((std::max)(double(vp[0]),(std::min)(x,X)-border));
  int bottom=int((std::max)(double(vp[1]),(std::min)(y,Y)-border));
  int w=int((std::min)(double(vp[0]+vp[2]),(std::max)(x,X)+border))-left;
  int h=int((std::min)(double(vp[1]+vp[3]),(std::max)(y,Y)+border))-bottom;
  if(w<10||h<10)return;
  if(w>512){left+=int(sat((x-left-256)/(w-512))*(w-512));w=512;}
  if(h>512){bottom+=int(sat((y-bottom-256)/(h-512))*(h-512));h=512;}
  static GLuint tex=0;
  glEnable(GL_TEXTURE_2D);
  if(!tex||!glIsTexture(tex)){
   glGenTextures(1,&tex);glBindTexture(GL_TEXTURE_2D,tex);
   glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
   glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
   glTexImage2D(GL_TEXTURE_2D,0,GL_RGB,512,512,0,GL_RGB,GL_UNSIGNED_BYTE,nullptr);
  }else glBindTexture(GL_TEXTURE_2D,tex);
  glCopyTexSubImage2D(GL_TEXTURE_2D,0,0,0,left,bottom,w,h);
  glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
  glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
  glMatrixMode(GL_PROJECTION);glPushMatrix();glLoadIdentity();
  glMatrixMode(GL_MODELVIEW);glPushMatrix();glLoadIdentity();
  const int nx=(std::min)(42,w/9+3),ny=(std::min)(36,h/9+3);
  double rear=fade((facing-.78)/.21),inv=1/sqrt(ll+1);
  double amp=(std::min)(5.,r*.068)*heat;
  struct Vertex {double u,v,x,y,z,alpha;};
  Vertex rows[2][43];
  for(int j=0;j<=ny;j++){
   for(int k=0;k<=nx;k++){
    double a=double(k)*w/nx,b=double(j)*h/ny;
    double px=left+a-x,py=bottom+b-y;
    double t=sat((px*dx+py*dy)/(ll+.001));
    double ex=px-dx*t,ey=py-dy*t;
    double width=mix(r,R,t);
    double edge=fade((std::min)((std::min)(a,w-a),(std::min)(b,h-b))/11.);
    double mask=edge*fade(1-(ex*ex+ey*ey)/(width*width));
    mask*=mix(fade(t*9)*(1-fade((t-.35)/.65)),.85,rear);
    double across=(py*dx-px*dy)*inv/(r+1);
    double along=(px*dx+py*dy)*inv/(r+1);
    double n=along*1.65-travel*4.2;
    double sx=sin(n+across*4.1)+.57*sin(2.4*n-across*6.3+time*3);
    double sy=cos(n*1.33+across*3.1)+.58*sin(n*2.85+across*4.7);
    // Head-on, avoid the singular projected centreline.
    double axial=fade(ll/64.);
    sx=mix(sin(py*.13+time*12)+.48*cos(px*.31+time*17),sx,axial);
    sy=mix(cos(px*.15-time*14)+.51*sin(py*.29+time*19),sy,axial);
    double strength=amp*mask;
    rows[j%2][k]={(a+sx*strength)/512,(b+sy*strength)/512,
      2*(left+a-vp[0])/vp[2]-1,2*(bottom+b-vp[1])/vp[3]-1,
      mix(z,Z,mix(t,.6,rear)),edge*fade(mask*3)*.89};
   }
   if(j){
    glBegin(GL_QUAD_STRIP);
    for(int k=0;k<=nx;k++)for(int l=j-1;l<=j;l++){
     const auto &v=rows[l%2][k];
     glColor4d(1,1,1,v.alpha);glTexCoord2d(v.u,v.v);glVertex3d(v.x,v.y,v.z);
    }
    glEnd();
   }
  }
  glPopMatrix();glMatrixMode(GL_PROJECTION);glPopMatrix();glMatrixMode(GL_MODELVIEW);
  glDisable(GL_TEXTURE_2D);glBlendFunc(GL_SRC_ALPHA,GL_ONE);
 }
};
// A continuous return behind the segmented liner. The two axes already
// include the current lip scales. Overlap the inside of the petals rather
// than joining two unrelated polygon tessellations edge to edge.
// Draw first, with depth testing against the airframe and depth writes off.
static void ductSeal(const V &base,const V &axis,const V &right,const V &up,
                     double radius,double opacity){
 glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
 glBegin(GL_TRIANGLE_FAN);
 glColor4d(.019,.020,.023,opacity);
 glVertex3d(base.x()-axis.x()*radius*.83,base.y()-axis.y()*radius*.83,base.z()-axis.z()*radius*.83);
 for(int k=0;k<=64;k++){
  const double a=(k%64)*(6.283185307179586/64);
  const V radial=right*cos(a)+up*sin(a);
  const V rim=base+(radial*1.105-axis*.082)*radius;
  double shade=.066+.014*sin(a);
  glColor4d(shade*.94,shade,shade*1.07,opacity);
  glVertex3d(rim.x(),rim.y(),rim.z());
 }
 glEnd();
 glBlendFunc(GL_SRC_ALPHA,GL_ONE);
}

// Recessed duct. All distances in exit radii. Ring and strut counts
// are visual approximations, not measured drawings of the engines.
static void duct(int n,const V &base,const V &axis,const V &right,const V &up,
                 double radius,double phase,double power,double light,double opacity){
 // Stylised rear views in model order. The liner hides most of the turbine.
 struct Detail {int arms,panels; double hub,throat,depth,inner,outer,steel;};
 static const Detail profiles[]={
  {10,24,.175,.58,.68,.32,.49,.93}, // AL-31F
  {16,24,.115,.54,.58,0,.43,.78},   // RD-33
  {12,24,.19,.53,.74,0,.42,.90},    // Su-34
  { 3,28,.125,.51,.73,.26,.41,.81}, // D-30 family approximation
  { 8,32,.21,.65,.66,.37,0,1.10},   // AL-41F1
  {12,24,.155,.61,.65,.29,.51,1.02}};
 const Detail &h=profiles[n];
 const double tau=6.28318530718;
 const double z=h.depth,r=h.throat*1.065;
 auto vertex=[&](double rad,double a,double depth,double shade,double ember){
  double hot=ember*(.024*power*power+.43*light);
  glColor4d(.98*shade+hot,shade+.38*hot,h.steel*shade+.14*hot,opacity);
  // Meet the moving lip at its real X/Y radii. Enlarge only the
  // recessed assembly further, with a continuous join to the liner.
  double scale=rad>=r?1.0:1.0+.065*(1-fade((rad-h.throat*.87)/(.195*h.throat)));
  V v=base+((right*cos(a)+up*sin(a))*(rad*scale)-axis*depth)*radius;
  glVertex3d(v.x(),v.y(),v.z());
 };
 glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
 // Shadowed rotating highlights deep behind the stationary supports.
 glBegin(GL_QUAD_STRIP);
 for(int k=0;k<=64;k++){
  double a=tau*k/64;
  double s=.046+.014*sin(3*a-phase)+.012*cos(26*a-3*phase);
  vertex(h.hub,a,z,s,.45);
  vertex(r,a,z,s*.68,.66);
 }
 glEnd();
 auto band=[&](double a,double b,double c,double d,double shade,double e){
  glBegin(GL_QUAD_STRIP);
  for(int k=0;k<=48;k++){
   double t=tau*k/48;
   double v=shade*(.69+.27*sin(t)+.14*cos(3*t));
   vertex(a,t,b,v,e);vertex(c,t,d,v*.77,e);
  }
  glEnd();
 };
 band(0,z-.12,h.hub*.90,z-.08,n==1?.36:.105,.08);
 band(h.hub*.90,z-.08,h.hub,z,.21,.17);
 // Corrugated, overlapping heat shields taper down to the combustion duct.
 glBegin(GL_QUADS);
 for(int k=0;k<h.panels;k++){
  double a=tau*k/h.panels,b=tau*(k+1)/h.panels;
  double s=(.175+.06*sin(a)+.045*cos(3*a)+.019*sin(41*k+n))*(n==4?.78:1);
  for(int j=0;j<2;j++){
   double lo=j?a+.87*(b-a):a,hi=j?b:a+.87*(b-a);
   double v=s*(j?.35:1);
   vertex(r,lo,z,.034,.76);vertex(r,hi,z,.033,.69);
   vertex(1.024,hi,.012,v*.71,.035);vertex(1.024,lo,.012,v,.045);
  }
 }
 glEnd();
 band(r-.012,z-.02,r+.029,z-.055,.185,.64);
 // Cover the outer chord of every panel, including the 24-panel liners.
 band(.996,.036,1.036,.009,.112,.04);
 band(.91,.093,.929,.067,.08,.08);
 glBegin(GL_QUADS);
 for(int k=0;k<h.arms;k++){
  double a=tau*k/h.arms;
  double start=n==4?h.inner-.02:h.hub;
  if(n==2)start=h.outer-.05;
  for(int side=-1;side<=1;side+=2){
   double w=side*(n==1?.046:n==3?.069:.025);
   double s=(n==1?.35:n==3?.32:.18)*(.84+.16*sin(a));
   vertex(start,a,z-.09,s,.38);vertex(r,a,z-.08,s*.86,.52);
   vertex(r,a+w,z-.01,.048,.8);vertex(start,a+w*r/start,z-.02,.055,.69);
  }
 }
 glEnd();
 for(double rad:{h.inner,h.outer})if(rad>0){
  double w=n==3?.027:.016;
  band(rad-w,z-.04,rad,z-.12,.105,.85);
  band(rad,z-.12,rad+w,z-.11,n==3?.37:.25,.3);
  band(rad+w,z-.11,rad+w*1.6,z-.045,.126,.68);
 }
 glBlendFunc(GL_SRC_ALPHA,GL_ONE);
}

static void engines(const Frame &f,const FsAirplaneProperty &p,Track &s,const V &eye,
                    double distance,double now,double dt,bool reset,bool cabin){
 int n=jetIndex(p.GetIdentifier());if(n<0)return;
 const auto &j=jet(n);
 const double command=sat(p.GetThrottle()),open=sat(p.GetNozzleOpening());
 const double mach=p.GetMach(),rho=FsGetAirDensity(f.p.y());
 for(int i=0;i<2;i++){
  const double goal=p.JetRunning(i) && p.GetAfterBurner()==YSTRUE ? 1:0;
  double target=p.JetRunning(i)?command:0;
  s.hotGas[i]=reset?target:approach(s.hotGas[i],target,dt,.37,.31);
  const double gas=s.hotGas[i];
  if(reset || p.JetRunning(i) || gas>=.01)s.jetTravel[i]=reset?i*.83:advanceJet(s.jetTravel[i],dt,j,gas,mach,i);
  s.ignition[i]=reset?goal:approach(s.ignition[i],goal,dt,.31,.27);
 }
 if(cabin || distance>1150)return;
 ExhaustView screen;
 glPushAttrib(GL_TRANSFORM_BIT|GL_TEXTURE_BIT|GL_ENABLE_BIT|GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT|GL_CURRENT_BIT|GL_LIGHTING_BIT);
 glDisable(GL_LIGHTING);glDisable(GL_CULL_FACE);glDisable(GL_ALPHA_TEST);
 glDisable(GL_FOG);glEnable(GL_DEPTH_TEST);glDepthMask(GL_FALSE);
 glEnable(GL_BLEND);glBlendFunc(GL_SRC_ALPHA,GL_ONE);glShadeModel(GL_SMOOTH);
 auto point=[](const V &v){glVertex3d(v.x(),v.y(),v.z());};
 for(int i=0;i<2;i++){
  const double gas=s.hotGas[i];
  const bool stopped=!p.JetRunning(i) && gas<.01;
  glBlendFunc(GL_SRC_ALPHA,GL_ONE);
  const auto lip=FsExhaustProfile::Get(n,i,open);
  const double radius=j.radius*(lip.sx+lip.sy)*.5;
  V axis=-f.z;
  if(n==5){
   auto v=Su30Nozzles::direction(i,p.GetSu30NozzleAngle(i));
   axis=-(f.x*v[0]+f.y*v[1]+f.z*v[2]);
  }else if(n==4){
   YsAtt3 att;att.Set(YsDegToRad(-6*p.JetRudder()),YsDegToRad(-10*p.JetElevator()+(i?3:-3)*p.JetAileron()),0);
   V v;att.Mul(v,V(0,0,-1));axis=f.x*v.x()+f.y*v.y()+f.z*v.z();
  }
  V base=f.at((i?j.x1:j.x0)+j.radius*lip.dx,j.y+j.radius*lip.dy,j.pivot)+axis*(j.pivot-j.z-j.radius*lip.dz);
  const V view=unit(eye-base),right=unit(f.y^axis),up=unit(axis^right);
  const double t=now*(i?1.07:1)+i*4.92;
  const Burn b=burn(j,gas,mach,rho,open,s.ignition[i]);
  const double flicker=.96+.025*sin(34*t)+.015*sin(51*t);
  const double brightness=b.power*flicker*(1-fade((distance-800)/350));
  const double facing=axis*view;
  const double heat=heatLevel(gas,s.ignition[i],mach,rho)*(1-fade((distance-75)/95));
  if(distance<170 && p.JetRunning(i)){
   const double depth=j.length*(.34+.48*gas+.18*s.ignition[i]);
   screen.distort(base+axis*(.17*radius),axis,radius,depth,heat,facing,t,s.jetTravel[i]);
  }
  // Recessed flameholder glow, radial bands and scalloping at the lip.
  glDisable(GL_TEXTURE_2D);
  if(facing>.18 && distance<120){
   const V rx=right*(j.radius*lip.sx/radius),ry=up*(j.radius*lip.sy/radius);
   ductSeal(base,axis,rx,ry,radius,fade((facing-.18)/.27)*(1-fade((distance-80)/40)));
   if(facing>.32 && distance<65)
    duct(n,base,axis,rx,ry,radius,s.jetTravel[i]*2.7,gas,brightness,
         fade((facing-.32)/.43)*(1-fade((distance-40)/25)));
  }
  if(stopped)continue;
  if(facing>0 && distance<800){
   // Hot centre and cooler shear layer. Vary the boundary by azimuth,
   // so it does not trace a set of bright concentric mechanical rings.
   if(brightness>.002){
    const double c=b.cool;
    const double glow=brightness*fade(facing*2.7);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
    const int count=distance<100?40:16;
    for(int k=0;k<4;k++){
     glBegin(GL_QUAD_STRIP);
     for(int m=0;m<=count;m++){
      double a=6.283185307*m/count;
      V spoke=right*cos(a)+up*sin(a);
      double wave=.58*sin(5*a+11*t)+.42*cos(9*a-16*t);
      for(int q=k;q<=k+1;q++){
       const double rad[]={0,.29,.51,.78,.97},alpha[]={.86,.97,.94,.79,.06};
       double r=rad[q]*(1+.105*wave*(q==4?0:1));
       double cold=c*fade((r+.11*wave*fade(r*3)-.09)/.54);
       double l=.94+.06*wave*r;
       glColor4d(l*(1-.83*cold),l*(.41+.30*(1-r)-.19*cold),
                 l*(.12+.23*(1-r)+.84*cold),glow*alpha[q]);
       point(base+spoke*(radius*r)-axis*(radius*(.37-.32*r)));
      }
     }
     glEnd();
    }
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
   }
  }
  // A subtle colour shift accompanies refraction, including over flat terrain.
  if(distance<280 && (p.JetRunning(i)||gas>.005)){
   V normal=unit(axis^view);
   glEnable(GL_TEXTURE_2D);glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
   glBindTexture(GL_TEXTURE_2D,filamentMap());
   glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
   double haze=(1-fade((facing-.77)/.19))*(.15+.85*gas*gas)*(.085+.17*sat(rho/1.225))*(1-.78*s.ignition[i])*
               (1-fade((distance-110)/170))*(1-.48*fade(mach/1.4));
   glBegin(GL_QUAD_STRIP);
   for(int k=0;k<=24;k++){
    double u=k/24.,v=u-.76*s.jetTravel[i];
    double r=radius*(1+u*(.65+j.fan)+.10*sin(v*19));
    V center=base+axis*(u*j.length*(.23+.6*gas))+normal*(u*radius*.18*sin(v*16));
    glColor4d(.72,.68,.65,haze*fade(u*15)*(1-fade(u)));
    glTexCoord2d(v*.52,0);point(center-normal*r);
    glTexCoord2d(v*.52,1);point(center+normal*r);
   }
   glEnd();
  }
  if(brightness<.005)continue;
  const double side=sqrt(sat(1-facing*facing));
  V width=side<.001?right:unit(axis^view);
  const V cross=unit(width^axis);
  const double travel=s.jetTravel[i];
  const double len=b.length*(.46+.54*fade(s.ignition[i]*1.6));
  // Shock cells stay anchored. Independent axial flow crosses them, leaving
  // the nozzle as a narrow hot core and dispersing into a cooler shear layer.
  glEnable(GL_TEXTURE_2D);glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
  // Integrate emission across the jet in nozzle coordinates. Near the axis
  // a camera-facing longitudinal strip collapses to a rotating line.
  const double rear=fade((facing-.77)/.19);
  if(rear>0){
   glBlendFunc(GL_SRC_ALPHA,GL_ONE);
   glBindTexture(GL_TEXTURE_2D,mistTexture());
   const int count=distance<80?26:12;
   glBegin(GL_QUADS);
   for(int k=0;k<count;k++){
    const double u=(k+.5)/count;
    const double adv=u-travel;
    double cell=.5-.5*cos(6.283185307*len*u/b.spacing);
    double eddy=.55*sin(18*adv+i)+.45*sin(37*adv+3*u);
    double a=6.283185307*u+1.6*eddy;
    V center=base+axis*(len*u)+
        (right*sin(24*adv)+up*cos(17*adv))*(radius*(.036+.12*u));
    V x=right*cos(a)+up*sin(a),y=up*cos(a)-right*sin(a);
    const double cold=b.cool*(1-.5*fade(u));
    double weight=brightness*rear*j.contrast*(1-fade(u))*(1+.29*eddy)/count;
    for(int q=0;q<2;q++){
     // Wide, cooler mixing layer around a pulsing hot core.
     double r=radius*(q?j.core*(.69+.38*cell):1.57+.20*eddy+.19*u);
     if(q)glColor4d(1-.56*cold,.64,.30+.70*cold,weight*(.40+.72*cell));
     else glColor4d(1-.86*cold,.29+.16*cold,.14+.86*cold,weight*1.04);
     for(int v=0;v<4;v++){
      int l=(v==1||v==2),h=v>=2;
      glTexCoord2d(l,h);point(center+(x*(2*l-1)+y*(2*h-1))*r);
     }
    }
   }
   glEnd();
  }
  if(rear>=1)continue;
  const int steps=distance<140?48:20;
  struct Slice { V center;double width,pulse; } strip[49];
  for(int k=0;k<=steps;k++){
   double u=double(k)/steps, adv=u-travel;
   double pulse=.57*sin(13*adv)+.30*sin(23*adv+1.4)+.13*sin(42*adv);
   // Expansion near the exit, then a fading luminous core. The outer
   // mixing layer can spread without turning the flame into a trumpet.
   double expansion=.30*(j.fan-1)+.46*b.spread;
   double r=radius*(1+expansion*fade(u*3.4)+.048*cos(6.2831853*len*u/b.spacing)
                     +.052*u*pulse)*(1-.35*fade((u-.39)/.61));
   strip[k]={base+axis*(len*u)+width*(radius*u*u*.19*sin(18*adv))+cross*(radius*u*u*.15*pulse),r,pulse};
  }
  for(int layer=-1;layer<(distance<260?4:2);layer++){
   bool jets=layer>=2;
   glBindTexture(GL_TEXTURE_2D,jets?filamentMap():cellMap(layer<0));
   glBlendFunc(GL_SRC_ALPHA,layer<0?GL_ONE_MINUS_SRC_ALPHA:GL_ONE);
   glBegin(GL_QUAD_STRIP);
   for(int k=0;k<=steps;k++){
    const auto &slice=strip[k];
    double u=double(k)/steps,phase=len*u/b.spacing;
    double r=slice.width*(layer==1?j.core:1.30);
    double alpha=(1-rear)*brightness*j.contrast*(.28+.72*side)*(1-fade((u-.08)/.92));
    double tex=phase;
    double cool=b.cool*(1-.62*fade((u-.14)/.7));
    if(jets){
     bool outer=layer==3;
     r=slice.width*(outer?1.055+.16*u:j.core);
     double drift=outer?.79:1.06;
     tex=(u-drift*travel)*.5+(outer?.37:0);
     alpha*=fade(u*15)*(.78+.36*slice.pulse);
     if(outer)glColor4d(.81-.67*cool,.24+.17*cool,.14+.86*cool,alpha*.50);
     else glColor4d(1-.48*cool,.55,.21+.79*cool,alpha*.73);
    }else{
     alpha*=.84+.32*slice.pulse;
     if(layer<0)glColor4d(.96-.85*cool,.27+.12*cool,.12+.88*cool,alpha*.95);
     else if(layer==1)glColor4d(1-.31*cool,.61,.17+.75*cool,alpha*.52);
     else glColor4d(.93-.78*cool,.36+.14*cool,.16+.84*cool,alpha*.48);
    }
    glTexCoord2d(tex,0);point(slice.center-width*r);
    glTexCoord2d(tex,1);point(slice.center+width*r);
   }
   glEnd();
  }
  // Fade the line-of-sight halo as the nozzle turns away.
  if(facing>0){
   glBindTexture(GL_TEXTURE_2D,mistTexture());
   V h=unit(view^width);
   glColor4d(1-.75*b.cool,.29,.12+b.cool*.88,brightness*.34*fade(facing*2)*(1-rear));
   glBegin(GL_QUADS);
   for(int k=0;k<4;k++){
    int u=(k==1||k==2),v=k>=2;glTexCoord2d(u,v);
    point(base+axis*.12+(width*(2*u-1)+h*(2*v-1))*(2.45*radius));
   }
   glEnd();
  }
 }
 glPopAttrib();
}
