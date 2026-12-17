#pragma once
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
 Levels level={};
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
   const double stream=sin(40*u+v*3+curl*.7-t*1.5);
   const double a=l.sheet*edge*(.425+.055*curl+.08*stream);
   const double x=mix(w.root,w.tip,u)+v*.16*(w.front>w.tipFront?1:-1);
   const double height=.12+depth*(.19+layer*.26+l.sheet*.29+.05*curl)+v*v*.68;
   const double y=mix(w.rootY,w.tipY,u)+liftSide*height;
   const double runoff=(1.1+2.35*l.sheet+.38*stream)*(.45+.55*sin(3.14159*u));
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
   width[i]=.09+.68*u;alpha[i]=level*fade(10*u)*fade((1-u)*1.45)*(strand?.31:.64);
  }
  ribbon(p,width,alpha,30,eye);
 }
}
static void collar(const Frame &f,const Wing &w,double a,double t){
 // Soft-edged, hollow expanding condensation shell. Not the acoustic shock.
 for(int layer=-1;layer<=1;layer++)for(int i=0;i<10;i++){
  glBegin(GL_TRIANGLE_STRIP);
  for(int j=0;j<=36;j++){
   const double angle=j*6.283185307/36;
   const double c=cos(angle),s=sin(angle),pulse=sin(5*angle+4*t)*.042+sin(9*angle-3*t)*.016;
   for(int k=0;k<2;k++){
    const double u=(i+k)*.1,r=(1.03+u*w.tip*1.17)*(1+pulse)*(.72+.28*a);
    const double z=2.2-u*8.6+pulse*5+layer*(.65+u*1.4);
    vertex(f.at(r*c,r*s,z),a*fade(4*u)*fade((1-u)*3)*(layer==0?.17:.108)*(1+pulse));
   }
  }
  glEnd();
 }
}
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
  s.count=s.head=0;s.level={};s.outside=s.passed=false;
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
 s.time=now;s.pos=pos;s.eye=eye;s.previousMach=mach;
 static const double wet=humidity();
 Levels target=intensity(deg,p.GetG(),mach,speed,pos.y(),sat(wet+.16*fog));
 if(p.IsOnGround()==YSTRUE)target={};
 auto follow=[&](double &v,double goal){
  v=mix(v,goal,1-exp(-dt/(goal>v?.105:.29)));
 };
 auto &l=s.level;
 follow(l.sheet,target.sheet);follow(l.tip,target.tip);follow(l.lex,target.lex);follow(l.cone,target.cone);
 if(distance>1800){s.count=0;return true;}
 Frame f;f.p=pos;
 const auto &att=a.GetAttitude();
 att.Mul(f.x,V(1,0,0));att.Mul(f.y,V(0,1,0));att.Mul(f.z,V(0,0,1));
 Sample current;current.time=now;current.strength=l.tip;
 for(int k=0;k<2;k++)current.tip[k]=f.at((2*k-1)*w->tip,w->tipY,w->tipBack);
 if(!s.count || now-s.trail[s.head].time>=.025){
  s.head=(s.head+1)%48;s.trail[s.head]=current;
  if(s.count<48)s.count++;
 }
 if(l.tip<.005 && l.sheet<.005 && l.lex<.005 && l.cone<.005){
  bool active=false;
  for(int j=0;j<s.count;j++)if(s.trail[(s.head+48-j)%48].strength>.005)active=true;
  if(!active)return true;
 }
 glPushAttrib(GL_ENABLE_BIT|GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT|GL_CURRENT_BIT|GL_LIGHTING_BIT);
 glDisable(GL_LIGHTING);glDisable(GL_TEXTURE_2D);glDisable(GL_CULL_FACE);glDisable(GL_ALPHA_TEST);
 glEnable(GL_BLEND);glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
 glEnable(GL_DEPTH_TEST);glDepthMask(GL_FALSE);glShadeModel(GL_SMOOTH);
 const double liftSide=2*fade((deg+6)/10)-1;
 if(l.cone>.008)collar(f,*w,l.cone,now);
 for(int k=0;k<2;k++){
  const int side=k*2-1;
  if(distance<900){
   surface(*w,f,l,now,side,liftSide);
   if(l.lex>.01)rootVortex(*w,f,l.lex,now,side,eye,liftSide);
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
  V path[50];double width[50],alpha[50];int n=0;
  for(int j=-1;j<s.count;j++){
   const Sample &sample=j<0?current:s.trail[(s.head+48-j)%48];
   const double age=now-sample.time;
   if(age>1.12)break;
   if(j==0 && age<.0001)continue;
   path[n]=sample.tip[k]+wind*age+V(0,-age*.64,0);
   width[n]=.06+.18*sample.strength+.82*age;
   alpha[n]=sample.strength*.93*fade(1-age/1.12)/(1+1.9*age);
   n++;
  }
  if(n>=2){
   alpha[n-1]=0;
   ribbon(path,width,alpha,n,eye);
  }
 }
 glPopAttrib();
 return true;
}
}
