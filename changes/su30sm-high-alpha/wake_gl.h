#pragma once
#include "jet.h"
#include "fsexhaustprofile.h"
#include "wake.h"
#ifdef _WIN32
#include <windows.h>
#endif
#include <GL/gl.h>
extern bool ffWakeSound;
namespace Wake {
static void sound(bool cabin){
#ifdef _WIN32
 if(!ffWakeSound)return;
 using Play=BOOL (WINAPI *)(LPCSTR,HMODULE,DWORD);
 static HMODULE lib=LoadLibraryA("winmm.dll");
 static Play play=lib?(Play)GetProcAddress(lib,"PlaySoundA"):nullptr;
 // SND_FILENAME | SND_ASYNC | SND_NODEFAULT | SND_NOSTOP
 if(play)play(cabin?"sound/transonic.wav":"sound/sonic.wav",nullptr,0x20013);
#endif
}
static double humidity(){
 double h=78;
 if(auto fp=fopen("humidity.txt","r")){
  if(fscanf(fp,"%lf",&h)!=1 || !std::isfinite(h))h=78;
  fclose(fp);
 }
 return sat(h*.01);
}
using V=YsVec3;
struct Sample {V tip[2];double time,strength;};
struct Track {
 const FsAirplane *owner=nullptr;
 double time=-1,previousMach=0,gap=0,lastSound=-10;
 bool outside=false,passed=false;
 V eye,pos;
 Flow flow;
 double hotGas[2]={},ignition[2]={},jetTravel[2]={};
 Sample trail[48];
 int head=0,count=0;
};
static Track &track(const FsAirplane *a){
 static Track slots[32];
 Track *old=slots;
 for(auto &s:slots){
  if(s.owner==a)return s;
  if(s.time<old->time)old=&s;
 }
 old->owner=a;old->time=-1;return *old;
}
static void vertex(const V &v,double a){
 glColor4d(.93,.975,1,sat(a));glVertex3d(v.x(),v.y(),v.z());
}
static V unit(V a){return a/(a.GetLength()+1e-10);}
struct Frame {
 V p,x,y,z;
 V at(double a,double b,double c)const{return p+x*a+y*b+z*c;}
};
// Fade across the width of a camera-facing filament, without texture assets.
static void band(const V &p,const V &n,double a){
 vertex(p-n,0);vertex(p,a);
}
static void ribbon(const V *p,const double *width,const double *alpha,int count,const V &eye){
 V n[50];
 for(int i=0;i<count;i++){
  const V d=p[i+1<count?i+1:i]-p[i?i-1:i];
  n[i]=unit(d^(eye-p[i]))*width[i];
  if(i && n[i]*n[i-1]<0)n[i]=-n[i];
 }
 for(int side:{-1,1}){
  glBegin(GL_TRIANGLE_STRIP);
  for(int i=0;i<count;i++)band(p[i],n[i]*side,alpha[i]);
  glEnd();
 }
}
static void surface(const Wing &w,const Frame &f,const Levels &l,double t,int side,double liftSide){
 // Two feathered layers follow front and rear sweep separately, including Su-47.
 if(l.sheet>.012)for(int layer=0;layer<2;layer++){
  auto point=[&](int i,int j){
   const double u=i/16.,v=j/12.;
   const double phase=8*u+side*1.7+layer*2.4;
   const double curl=sin(10*v-t*9+phase);
   const double depth=sin(3.141593*v);
   const double edge=fade(u*7)*fade((1-u)*7)*fade(v*5)*fade((1-v)*2.65);
   const double stream=sin(18*u+v*3+curl*.7-t*1.5);
   const double a=l.sheet*edge*(.18+.025*curl+.022*stream);
   const double x=mix(w.root,w.tip,u)+v*.16*(w.front>w.tipFront?1:-1);
   const double height=.12+depth*(.19+layer*.26+l.sheet*.29+.05*curl)+v*v*.68;
   const double y=mix(w.rootY,w.tipY,u)+liftSide*height;
   const double runoff=(1.1+1.65*l.sheet+.15*stream)*(.45+.55*sin(3.14159*u));
   const double z=mix(mix(w.front,w.tipFront,u),mix(w.back,w.tipBack,u)-runoff,v);
   vertex(f.at(side*x,y,z),a);
  };
  glBegin(GL_TRIANGLE_STRIP);
  for(int j=0;j<12;j++){
   if(j)point(0,j);
   for(int i=0;i<=16;i++){point(i,j);point(i,j+1);}
   if(j<11)point(16,j+1);
  }
  glEnd();
 }
}
static void rootVortex(const Wing &w,const Frame &f,double level,double t,int side,const V &eye,double liftSide){
 V p[30];double width[30],alpha[30];
 for(int strand=0;strand<2;strand++){
  for(int i=0;i<30;i++){
   double u=i/29.,phase=19*u-16*t+strand*3.14159;
   double r=(.04+.22*u)*level;
   p[i]=f.at(side*(w.lexX+u*1.75+r*cos(phase)),w.rootY+liftSide*(.29+u*1.42+r*sin(phase)),w.lexZ-u*13);
   width[i]=.105+.78*u;alpha[i]=level*fade(10*u)*fade((1-u)*1.45)*(strand?.31:.64);
  }
  ribbon(p,width,alpha,30,eye);
 }
}
// One shared 128x128 opacity texture. Generate once per GL context, with
// zero opacity on the border so overlapping puffs have no visible seams.
static double hash(unsigned n){
 n^=n>>16;n*=0x7feb352du;n^=n>>15;n*=0x846ca68bu;n^=n>>16;
 return (n&65535u)/65535.;
}
static double noise(double x,double y){
 const unsigned i=unsigned(x),j=unsigned(y),n=i+j*257;
 return mix(mix(hash(n),hash(n+1),fade(x-i)),
            mix(hash(n+257),hash(n+258),fade(x-i)),fade(y-j));
}
static GLuint mistTexture(){
 static GLuint tex=0;
 if(tex && glIsTexture(tex))return tex;
 glGenTextures(1,&tex);
 if(!tex)return 0;
 glBindTexture(GL_TEXTURE_2D,tex);
 unsigned char pixels[128*128];
 for(int y=0;y<128;y++)for(int x=0;x<128;x++){
  double u=(x+.5)/128.,v=(y+.5)/128.;
  double r=4*((u-.5)*(u-.5)+(v-.5)*(v-.5));
  double clouds=.46*noise(6*u,6*v)+.29*noise(15*u,15*v)+.17*noise(32*u,32*v)+.08*noise(64*u,64*v);
  pixels[y*128+x]=(unsigned char)(255*sat((.34+1.26*clouds)*fade(1-r)*exp(-1.65*r)));
 }
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
 glTexImage2D(GL_TEXTURE_2D,0,GL_ALPHA,128,128,0,GL_ALPHA,GL_UNSIGNED_BYTE,pixels);
 return tex;
}
struct Cloud {
 V right,up;
 void puff(const V &p,double w,double h,double phase,double opacity)const{
  if(opacity<.003)return;
  const double c=cos(phase),s=sin(phase);
  V x=(right*c+up*s)*w,y=(up*c-right*s)*h;
  glTexCoord2d(0,0);vertex(p-x-y,opacity);
  glTexCoord2d(1,0);vertex(p+x-y,opacity);
  glTexCoord2d(1,1);vertex(p+x+y,opacity);
  glTexCoord2d(0,1);vertex(p-x+y,opacity);
 }
};
static void mist(const Frame &f,const Wing &w,const Levels &l,const V &eye,
                 double distance,double liftSide,const Flow &flow,const V &aft){
 if(l.cone<.006 && l.sheet<.006 && l.lex<.006)return;
 const V view=unit(eye-f.p);
 const V right=unit((fabs(view*f.y)<.94?f.y:f.z)^view);
 const Cloud c={right,unit(view^right)};
 GLuint tex=mistTexture();if(!tex)return;
 glEnable(GL_TEXTURE_2D);glBindTexture(GL_TEXTURE_2D,tex);
 glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
 glBegin(GL_QUADS);
 if(l.cone>.006){
  // The condensation pattern stays near the local expansion while fresh
  // air streams through it. Align the waist and shoulder to each DNM wing.
  const double progress=flow.pass;
  const double grow=fade(progress/.39);
  const double shed=fade((progress-.58)/.42);
  const auto e=expansion(w);
  const double start=w.lexZ+e.origin;
  const double length=start-w.back+1.6;
  const double shift=length*(.035+.08*grow+.39*shed);
  const double span=w.tip-w.lexX;
  const int rings=distance<220?9:6;
  for(int j=0;j<rings;j++){
   // Advect material along the shell, without sliding the entire
   // expansion off the airframe. Stagger the wrap to avoid visible bands.
   const int count=distance<220?27:18;
   for(int i=0;i<count;i++){
    const int seed=71*j+i;
    const double phase=(j+hash(i+201))/rings+flow.travel*(.27+.055*hash(i+321))/length;
    const double u=phase-floor(phase);
    const double a=(i+j*.382+hash(seed)*.23)*6.2831853/count;
    const double lateral=cos(a),vertical=sin(a);
    // Two scales of travelling ripples break up the rim without rotating
    // the whole cloud. Distances are integrated, even if airspeed changes.
    const double ripple=.15*sin(4*a+11*u-flow.travel*.086)
                       +.09*sin(9*a+18*u-flow.travel*.163);
    const double radius=.68*w.lexX+u*span*(.61+.62*grow+.17*shed)
                        +.46*(hash(seed+70)-.5)+ripple*u;
    const double x=e.width*radius*lateral*(1+.18*(1-u));
    const double y=e.height*radius*vertical*(.51+.50*u);
    const double sweep=(w.front-w.tipFront)*lateral*lateral*u*e.sweep;
    const double z=start-length*u*.79-sweep+ripple+.72*(hash(seed+461)-.5);
    const double size=(.82+1.47*u)*(.9+.28*hash(seed+901))*(9./rings);
    const double density=l.cone*fade(u*6)*fade((1-u)*2.65)*(.21+.08*hash(seed+109));
    c.puff(f.at(x,y,z)+aft*shift,size,size*.89,a+u+flow.travel*.017,density);
   }
  }
  // Wisps peel off the compressed rear edge, distinct from the main shell.
  if(distance<220)for(int i=0;i<60;i++){
   const double phase=hash(i+377)+flow.travel*(.39+.22*hash(i+79))/length;
   const double v=phase-floor(phase),angle=i*2.399963;
   const double r=w.lexX+span*(.24+.38*hash(i+221))*(.6+.4*grow)+v*.42;
   const double strength=l.cone*fade(v*5)*fade((1-v)*1.6);
   const V pos=f.at(r*cos(angle),r*.84*sin(angle),start-.48*length)
                +aft*(shift+v*length);
   c.puff(pos,.78+v*.85,1.05+v,angle+v*2,.18*strength);
  }
 }
 if(distance<670 && l.sheet>.006){
  const int lanes=distance<180?19:10;
  for(int side:{-1,1})for(int i=0;i<lanes;i++){
   const double u=(i+.28+.43*hash(i+10))/lanes;
   const double phase=hash(i+85+side)*6.2831853;
   const double front=mix(w.front,w.tipFront,u),rear=mix(w.back,w.tipBack,u);
   const double span=fade(7*u)*fade((1-u)*6);
   // Advect along each local chord, then expand and dissolve behind the wing.
   for(int j=0;j<10;j++){
    const double chord=front-rear+2.15;
    const double clock=(j+hash(i+27))*.1+flow.travel*(.54+.25*hash(i+6))/chord;
    const double v=clock-floor(clock);
    const double eddy=sin(6*v+phase+flow.travel*.23);
    const double x=mix(w.root,w.tip,u)+v*(.14*eddy+(w.tipFront<w.front?.26:-.26));
    const double height=.12+.42*sin(v*3.14159)+v*v*(.75+.42*eddy);
    const double z=mix(front,rear,v);
    const double drift=fade((v-.52)/.48)*(.65+l.sheet*(1.9+.43*eddy));
    const double rad=(.47+.93*v)*(.81+.32*hash(17*i+j))*(lanes==10?1.32:1.);
    const double amount=l.sheet*span*fade(v*5.2)*fade((1-v)*2.18);
    c.puff(f.at(side*x,mix(w.rootY,w.tipY,u)+height*liftSide,z)+aft*drift,
           rad,rad*.81,phase+side*v*2.35,amount*(.22+.12*hash(i+43*j)));
   }
  }
 }
 glEnd();glDisable(GL_TEXTURE_2D);
}
#include "jet_gl.h"
static bool draw(const FsAirplane &a,double now,const V &eye,const V &wind,bool cabin,double fog){
 auto &p=a.Prop();const Wing *w=wing(p.GetIdentifier());
 if(!w)return false;
 const V pos=a.GetPosition(),rel=eye-pos;
 const double distance=rel.GetLength();
 if(distance>6000)return true;
 Track &s=track(&a);
 double dt=now-s.time;
 const double mach=p.GetMach(),speed=p.GetVelocity(),deg=p.GetAOA()*57.29578;
 const bool reset=s.time<0 || dt<0 || dt>1 || (pos-s.pos).GetLength()>speed*dt+55;
 if(reset){
  s.count=s.head=0;s.flow=Flow();s.outside=s.passed=false;
  s.previousMach=mach;s.lastSound=now-10;dt=0;
 }
 V vel;p.GetVelocity(vel);
 if(dt>0){
  if(cabin && mach>=1 && s.previousMach<1 && now-s.lastSound>4){
   sound(true);s.lastSound=now;
  }
  const bool external=!cabin && mach>1 && distance>15;
  if(external){
   const double behind=-(rel*unit(vel));
   const double radial=sqrt(fabs(distance*distance-behind*behind));
   const double gap=wave(mach,behind,radial);
   if(s.outside && s.gap<0 && gap>=0 && !s.passed && now-s.lastSound>4 &&
      (eye-s.eye).GetLength()<speed*dt*.85+2){
    sound(false);s.lastSound=now;s.passed=true;
   }
   if(gap<-100)s.passed=false;
   s.gap=gap;
  }else if(mach<.96)s.passed=false;
  s.outside=external;
 }
 s.time=now;s.pos=pos;s.eye=eye;
 static const double wet=humidity();
 // The engine adds wind drift separately to ground position. GetVelocity
 // already returns air-relative velocity. Only detached trails drift with wind.
 const double q=.5*FsGetAirDensity(pos.y())*speed*speed;
 Levels target=intensity(deg,p.GetG(),mach,q,pos.y(),sat(wet+.16*sat(fog)),9.80665*p.GetTotalWeight()/w->area,w);
 s.flow.step(dt,speed,s.previousMach,mach,target,p.IsOnGround()!=YSTRUE,w);
 s.previousMach=mach;
 auto &l=s.flow.level;
#ifdef V861_VALIDATION
 if(dt>0 && l.cone>.01){
  printf("CLOUD10 time=%.4f mach=%.5f phase=%.4f alpha=%.4f\n",now,mach,s.flow.pass,l.cone);
 }
#endif
 if(distance>1800){s.count=0;return true;}
 Frame f;f.p=pos;
 const auto &att=a.GetAttitude();
 att.Mul(f.x,V(1,0,0));att.Mul(f.y,V(0,1,0));att.Mul(f.z,V(0,0,1));
 engines(f,p,s,eye,distance,now,dt,reset,cabin);
 Sample current;current.time=now;current.strength=l.tip;
 for(int k=0;k<2;k++)current.tip[k]=f.at((2*k-1)*w->tip,w->tipY,w->tipBack);
 if(!s.count || now-s.trail[s.head].time>=.012){
  s.head=(s.head+1)%48;s.trail[s.head]=current;
  if(s.count<48)s.count++;
 }
 if(l.tip<.005 && l.sheet<.005 && l.lex<.005 && l.cone<.005){
  bool active=false;
  for(int j=0;j<s.count;j++)if(s.trail[(s.head+48-j)%48].strength>.005)active=true;
  if(!active)return true;
 }
 glPushAttrib(GL_TEXTURE_BIT|GL_ENABLE_BIT|GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT|GL_CURRENT_BIT|GL_LIGHTING_BIT);
 glDisable(GL_LIGHTING);glDisable(GL_TEXTURE_2D);glDisable(GL_CULL_FACE);glDisable(GL_ALPHA_TEST);
 glEnable(GL_BLEND);glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
 glEnable(GL_DEPTH_TEST);glDepthMask(GL_FALSE);glShadeModel(GL_SMOOTH);
 const double liftSide=2*fade((p.GetG()+.6)/1.2)-1;
 const V aft=-unit(vel);
 const double phase=s.flow.travel*.047;
 mist(f,*w,l,eye,distance,liftSide,s.flow,aft);
 for(int k=0;k<2;k++){
  const int side=k*2-1;
  if(distance<900){
   surface(*w,f,l,phase,side,liftSide);
   if(l.lex>.01)rootVortex(*w,f,l.lex,phase,side,eye,liftSide);
  }
  // Narrow plume over the outer chord connecting sheet and tip vortex.
  if(l.tip>.008 && distance<900){
   V lip[12];double widths[12],opacity[12];
   for(int i=0;i<12;i++){
    const double u=i/11.;
    lip[i]=f.at(side*(w->tip-(1-u)*.31),w->tipY+liftSide*.18*sin(u*3.14159),
                mix(w->tipFront,w->tipBack,u));
    widths[i]=.06+l.tip*(.17+.28*sin(3.14159*u));
    opacity[i]=l.tip*fade(u)*.86;
   }
   ribbon(lip,widths,opacity,12,eye);
  }
  const double life=trailLife(speed);
  V path[50];double width[50],alpha[50];int n=0;
  for(int j=-1;j<s.count;j++){
   const Sample &sample=j<0?current:s.trail[(s.head+48-j)%48];
   const double age=now-sample.time;
   if(age>life)break;
   if(j==0 && age<.0001)continue;
   path[n]=sample.tip[k]+wind*age+V(0,-age*.64,0);
   const double turn=sample.time*21+age*7;
   const double drift=side*age*(.13+.47*age);
   path[n]=path[n]+V(drift*cos(turn),age*.26*sin(turn*.76),drift*sin(turn));
   width[n]=(.055+.16*sample.strength+.88*age)*(1+.12*age*cos(turn));
   alpha[n]=sample.strength*.93*fade(1-age/life)/(1+1.9*age);
   n++;
  }
  if(n>=2){
   alpha[n-1]=0;
   ribbon(path,width,alpha,n,eye);
   // Broader translucent outer swirl around the dense vortex core.
   for(int j=0;j<n;j++){
    width[j]*=2.8;
    alpha[j]*=.29;
   }
   ribbon(path,width,alpha,n,eye);
  }
 }
 glPopAttrib();
 return true;
}
}
