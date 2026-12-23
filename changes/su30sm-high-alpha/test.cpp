#include "power.h"
#include "flow.h"
#include "pilot_view.h"
#include "jet.h"
#include "wake.h"
#include "flight_effects.h"
#include "su30_high_alpha.h"
#include "../su30sm-nozzle-vector/su30_nozzles.h"
#include <cassert>
#include <iostream>
using namespace Su30HighAlpha;
double exercise(double speed,double dt,bool release,double flowRate=0,double limit=PositiveLimit,double fuel=7600){
 const auto &jet=*FlightEffects::profile("SU-30SM_CUSTOM");
 const auto inertia=FlightEffects::balance(jet.layout,18800,9640,fuel,0);
 Su30Nozzles::State nozzles;double alpha=0,rate=0,peak=0;
 for(int i=0;i<int(18/dt);++i){
  const double stick=release&&i*dt>10?0:1;
  nozzles.update(dt,.9,false,true,speed,alpha,nozzlePitch(speed,alpha,rate-flowRate,stick,limit),0,0,rate,0,0);
  const auto m=nozzles.moment(200000);
  double pitch=acceleration(speed,alpha,rate,stick,0,rate-flowRate,limit),roll=0,yaw=0;
  FlightEffects::response(jet,18800,9640,fuel,0,speed/340,(alpha-21*Pi/180)/(Pi/12),
                          alpha,8,true,pitch,roll,yaw);
  rate+=(pitch-m[0]/inertia.pitch)*dt;
  alpha+=(rate-flowRate)*dt;peak=std::max(peak,alpha);
 }
 assert(peak>limit-10*Pi/180 && peak<=limit+.5*Pi/180);
 if(release)assert(std::abs(alpha)<10*Pi/180);
 return peak*180/Pi;
}
int main(){
 for(const auto &fit:FlightPower::fits){
   const auto &p=*FlightEffects::profile(fit.id);
   auto shape=Flow::polar(p);
   Flow::Wings a,b,c;
   for(int i=0;i<180;i++){
     a.step(1./60,shape,135,.67,.23,0,-.25,.4);
     b.step(1./60,shape,135,.67,-.23,0,-.25,.4);
     c.step(1./60,shape,135,.67,0,0,-.25,.4);
   }
   assert(a.spin<-.2 && b.spin>.2 && fabs(a.spin+b.spin)<1e-8 && c.spin==0);
   const double onset=a.spin;
   for(int i=0;i<180;i++)a.step(1./60,shape,160,.04,0,0,-.25,.4);
   assert(a.mean()<.001 && fabs(a.spin)<.001);
   const double high=FlightPower::available(fit,11000,.9,0,1);
   assert(high>.3 && high<.55 && FlightPower::available(fit,0,0,0,0)==1);
   assert(FlightPower::available(fit,11000,.9,1,1)<high);
   assert(FlightPower::fuelFlow(fit,1,1,.45,6.5,high)>FlightPower::fuelFlow(fit,1,0,.45,6.5,high));
   auto w=Wake::wing(fit.id);
   for(double rh:{.18,.82}){
    Wake::Flow cloud;
    double visible=0,peak=0;
    for(int i=1;i<960;++i){
     double m=.86+.02*i/60.,v=335*m;
     auto l=Wake::intensity(2,1,m,.56*v*v,1000,rh,2900,w);
     cloud.step(1./60,v,m-.02/60,m,l,true,w);
     if(cloud.level.cone>.05)visible+=1./60;
     peak=std::fmax(peak,cloud.level.cone);
    }
    if(rh<.2)assert(peak==0);
    else{
      assert(peak>.8 && visible>2.8 && visible<5.7);
      std::cout<<fit.id<<" cloud "<<visible<<" thrust@11km "<<high<<" departure "<<onset<<"\n";
    }
   }
 }
 PilotView::Chase c; for(int i=0;i<120;i++)c.step(1./60,0,0,210,0,0);
 assert(c.ready && c.z.value==1 && c.distance.value==0);
 c.step(.04,30,30,210,7,30);assert(c.x.value>0 && c.x.value<.14 && c.distance.value>0);
 for(auto &t:FlightPower::fits){
  assert(FlightEffects::profile(t.id));
  for(double dt:{1./30,1./120}){
   FlightPower::State s;
   double dry=0,elapsed=0;
   while(dry<.95 && elapsed<10){
    dry=FlightPower::follow(dry,1,dt,t.spool);
    s.step(t,dt,dry,0,true);elapsed+=dt;
   }
   assert(std::fabs(elapsed-t.spool)<.15 && s.burn==0);
   elapsed=0;
   while(s.burn<.95 && elapsed<10){
    double prev=s.burn;
    s.step(t,dt,1,1,true);elapsed+=dt;
    assert(s.burn>prev && s.burn-prev<=dt/t.light+1e-8);
   }
   assert(std::fabs(elapsed-t.light)<.1);
   s.step(t,dt,1,0,true);assert(s.burn>.8);
   s.step(t,dt,1,1,false);assert(s.burn==0);
   assert(FlightPower::rollScale(t,.6)>FlightPower::rollScale(t,1.5));
  }
 }
 double angle=0;
 for(int fps:{5,15,30,60,120}){
   PilotView::Head h;
   for(int i=0;i<fps;++i)h.step(1./fps,0,1,0,0,0);
   assert(h.pitch.value==0 && h.up.value==0 && h.forward.value==0);
   for(int i=0;i<fps;++i)h.step(1./fps,.2,6,.45,2,.2);
   assert(h.side.value<0 && h.forward.value<0 && h.up.value<0 && h.bank.value<0);
   if(fps==5)angle=h.pitch.value;
   assert(fabs(h.pitch.value-angle)<1e-10);
   for(int i=0;i<2*fps;++i)h.step(1./fps,0,1,0,0,0);
   assert(fabs(h.forward.value)+fabs(h.pitch.value)+fabs(h.bank.value)<1e-7);
   for(int i=0;i<fps;++i)h.step(1./fps,0,-1,-.6,0,0);
   assert(h.forward.value>0 && h.up.value>0);
 }
 for(double k:{0.,.00001,3.,9.,15.}){
    for(int fps:{5,15,30,60,144}){
        double r=0,angle=0;
        for(int i=0;i<fps*2;++i){
            const double target=i<fps?3.:0.;
            angle+=FlightEffects::advanceRoll(r,k*(target-r),k,1./fps);
            assert(r>=0 && r<=3.000001);
        }
        const double expected=3*(1-exp(-k))*exp(-k);
        assert(fabs(r-expected)<1e-9);
        if(k>0)assert(fabs(angle-(3-expected/k))<1e-8);
    }
 }
 for(int i=1;i<=100;i++){double g=i*.01;assert(Wake::heatLevel(g,0,.2,1.22)>Wake::heatLevel(g-.01,0,.2,1.22));assert(Wake::heatLevel(g,1,.2,1.22)>Wake::heatLevel(g,0,.2,1.22));assert(Wake::heatLevel(g,0,.2,1.22)>Wake::heatLevel(g,0,1.3,1.22));}
 for(int i=0;i<6;i++){double gas=0,ab=0,last=0;for(int k=0;k<120;k++){double goal=k<60?1:0;gas=Wake::approach(gas,goal,.05,.37,.31);ab=Wake::approach(ab,goal,.05,.31,.27);double p=Wake::burn(Wake::jet(i),gas,.5,1.22,1,ab).power;assert(k<60?p>=last:p<=last);assert(fabs(p-last)<.3);last=p;}assert(last<.001);}
 for(int i=0;i<6;i++){const auto &j=Wake::jet(i);double x=0;for(int k=0;k<60;k++)x=Wake::advanceJet(x,1./60,j,1,.6,0);assert(x>2 && fabs(x-Wake::advanceJet(0,1,j,1,.6,0))<1e-10);assert(Wake::advanceJet(x,0,j,.9,.4,0)==x);}
 for(int i=0;i<6;i++){const auto &j=Wake::jet(i);assert(Wake::jetIndex(j.id)==i);auto dry=Wake::burn(j,1,1,1,1,0),low=Wake::burn(j,1,.2,1.225,1,1),high=Wake::burn(j,1,1.6,.35,1,1);assert(dry.power==0 && high.power<low.power && high.spacing>low.spacing && high.length>low.length && j.x0*j.x1<0);}
 assert(Wake::wing("OTHER")==nullptr);
 using Wake::intensity;
 assert(intensity(2,1,.6,16000,500,.8,3000).tip==0);
 assert(intensity(16,6,.7,18000,500,.8,3000).sheet>.8);
 assert(intensity(16,6,.7,18000,500,.1,3000).sheet==0);
 assert(intensity(22,1,.23,3100,500,.78,3000).sheet==0);
 assert(intensity(22,1,.23,3100,500,.78,3000).tip==0);
 assert(intensity(18,6,.2,2600,500,.78,3000).sheet==0);
 assert(intensity(13,1,.26,4300,500,.99,3000).tip>0);
 assert(intensity(4,6,.8,38000,500,.78,3000).sheet==0);
 assert(intensity(2,1,1,60000,500,.8,3000).cone>.95);
 assert(intensity(2,1,1.3,80000,500,.8,3000).cone==0);
 for(double dt:{.005,.016,.033,.066,.1,.16}){
  Wake::Flow f;
  for(double t=0;t<3;t+=dt){
   f.step(dt,335,.995,.995,{0,0,0,1},true);
   assert(f.level.cone==0);
  }
  for(int direction:{-1,1})for(double rate:{.005,.02,.035}){
   Wake::Flow run;
   double prev=1-direction*.12,visible=0,peak=0;
   int episodes=0;
   for(double t=dt;t<.24/rate;t+=dt){
    const double m=1+direction*(t*rate-.12),v=m*336.36;
    const double last=run.level.cone;
    run.step(dt,v,prev,m,intensity(2,1,m,.56*v*v,1000,.78,2877),true);
    if(run.level.cone>.05){
     visible+=dt;
     if(last<=.05)episodes++;
    }
    peak=std::max(peak,run.level.cone);
    prev=m;
   }
   assert(episodes==1 && peak>.9 && visible>=3 && visible<=5.2);
  }
  for(int i=0;i<1000;i++){
   f.step(dt,335,.999,1.001,{1,1,1,1},true);
  }
  assert(f.level.cone==0 && f.level.sheet>.99);
  for(double t=0;t<.3;t+=dt)f.step(dt,335,.999,1.001,{},true);
  assert(f.level.sheet<.012 && f.level.tip<.035);
  assert(intensity(1,1,1,60000,1000,.1,3000).cone==0);
 }
 assert(Wake::wave(2,165,100)<0 && Wake::wave(2,180,100)>0);
 for(double fuel:{0.,4820.,9640.})exercise(166.67,.02,true,0,PositiveLimit,fuel);
 assert(!FlightEffects::profile("OTHER"));
 const double masses[][2]={{16380,9400},{10900,3500},{18800,9640},{22500,12100},{19500,12000},{18500,11100}};
 int index=0;
 for(auto id:{"SU-27_FLANKER","MIG-29_FULCRUM","SU-30SM_CUSTOM","SU-34_FULLBACK","SU-47_BERKUT","SU-57_FELON"}){
  auto p=FlightEffects::profile(id);
  auto shape=Flow::polar(*p);
  const double rad=Flow::deg;
  for(int hz:{5,30,120}){
    Flow::Wings wing;
    double step=1./hz;
    for(int t=0;t<hz;++t)wing.step(step,shape,150,20*rad,.25,0,-15*rad,21*rad);
    assert(wing.left>wing.right);
    for(int t=0;t<hz;++t)wing.step(step,shape,150,45*rad,0,0,-15*rad,21*rad);
    assert(wing.mean()>.99);
    for(int t=0;t<2*hz;++t)wing.step(step,shape,150,4*rad,0,0,-15*rad,21*rad);
    assert(wing.mean()<.001);
    Flow::Gust air;
    for(int i=0;i<hz*10;++i)air.update(step,2,0,i*step*150,160,.4,.15);
    assert(air.x>0 && fabs(air.y)<5);
    for(int i=0;i<hz*20;++i)air.update(step,0,0,0,160,.4,.15);
    assert(fabs(air.x)+fabs(air.y)+fabs(air.z)<.00001);
  }
  auto cd=[&](double angle){
    double a=angle*rad;
    double cl=Flow::lift(a,-15*rad,21*rad,.08,4.,Flow::smooth((angle-19)/shape.delay));
    return Flow::drag(shape,62,a,0,cl,.02,.02+.45*std::pow(Flow::limit(a,.785),2),Flow::smooth((angle-19)/shape.delay));
  };
  assert(cd(90)>cd(60) && cd(60)>cd(45) && cd(45)>cd(20) && cd(20)>cd(5));
  for(int j=-1800;j<1800;++j)assert(cd(j*.1)>0 && fabs(cd(j*.1)-cd((j+1)*.1))<.015);
  std::cout<<id<<" drag sample 20/45/90 "<<cd(20)<<" "<<cd(45)<<" "<<cd(90)<<"\n";
  assert(Wake::wing(id) && Wake::wing(id)->tip>Wake::wing(id)->root);
  assert(p && p->showAngle>0);
  for(double dt:{.005,.016,.04,.08,.15,.25}){
   const double cap=p->showAngle*Pi/180;
   double current=0;
   for(int i=0;i<1000;++i){
    current+=FlightEffects::pitchStep(1.3*dt,current,cap);
    assert(current<=cap+1e-10);
   }
   assert(std::abs(current-cap)<1e-10);
   assert(FlightEffects::pitchStep(-dt,current,cap)==-dt);
  }
  exercise(166.67,.02,true,0,p->showAngle*Pi/180);
  assert(p && FlightEffects::envelope(*p,.5)>FlightEffects::envelope(*p,1.8));
  const double dry=masses[index][0],cap=masses[index++][1];
  auto pol=Flow::polar(*p);
  const double ref=Flow::authority(*p,210,27000,.04,.45,0,1);
  assert(fabs(ref-1)<1e-8);
  assert(Flow::authority(*p,95,5400,.04,.45,0,1)<.8);
  assert(Flow::authority(*p,210,27000,.48,.45,.5,6)<ref);
  assert(Flow::rollDrag(pol,62,210,0,0)==0);
  assert(Flow::rollDrag(pol,62,210,-2,0)==Flow::rollDrag(pol,62,210,2,0));
  for(double speed:{105.,210.,340.}){
    for(double fuel:{.2,1.}){
      double prior=0;
      for(double dt:{1./30,1./120}){
        double q=.6*speed*speed,rate=0,angle=0,t=0;
        double goal=2*Pi*FlightPower::rollScale(*FlightPower::find(id),speed/340.)
          *Flow::authority(*p,speed,q,.04,.45,0,1);
        while(angle<2*Pi && t<20){
          double pitch=0,yaw=0,roll=3*(goal-rate);
          const double k=3*FlightEffects::response(*p,dry,cap,cap*fuel,0,speed/340.,0,.04,8,false,
                              pitch,roll,yaw,q,1,0,rate,goal);
          angle+=FlightEffects::advanceRoll(rate,roll,k,dt);
          t+=dt;
        }
        assert(t<20 && (!prior || fabs(prior-t)<.04));
        if(speed==105. && fuel==1.)assert(t<5.0); // Full tanks, low speed, no TVC.
        if(prior)std::cout<<"ROLL360 "<<id<<" "<<speed<<" "<<fuel<<" "<<t<<"\n";
        prior=t;
      }
    }
  }
  // Same roll step and reversal, two modes and three tank states.
  for(bool show:{false,true}){
    double prior=999;
    for(double f:{.2,.5,1.}){
      double rate=0,angle=0;
      for(int tick=0;tick<300;++tick){
        const double target=tick<60?Pi:tick<120?-Pi:0;
        double pitch=0,yaw=0,roll=3*(target-rate);
        double damping=3*FlightEffects::response(*p,dry,cap,cap*f,0,.58,0,0,8,show,
                            pitch,roll,yaw,24000,1,0,rate,target);
        assert(pitch==0 && yaw==0);
        angle+=FlightEffects::advanceRoll(rate,roll,damping,.01);
        assert(fabs(rate)<=Pi);
        if(tick==59){
          assert(angle>0 && angle<prior);
          prior=angle;
          if(!show)std::cout<<id<<" fuel "<<f<<" bank@600ms "<<angle*180/Pi<<"\n";
        }
        if(tick==119)assert(rate<0);
      }
      assert(fabs(rate)<.15);
    }
    double x=1,y=1,z=1,a=1,b=1,c=1;
    FlightEffects::response(*p,dry,cap,cap*.5,0,.4,0,0,8,show,x,y,z,18000);
    FlightEffects::response(*p,dry,cap,cap*.5,0,.4,0,0,8,show,a,b,c,2200);
    assert(x>a && y>b && z>c);
  }
  const auto &g=p->layout;
  auto empty=FlightEffects::balance(g,dry,cap,0,0);
  auto full=FlightEffects::balance(g,dry,cap,cap,0);
  assert(full.cg<empty.cg);
  for(int j=0;j<=4;j++){
   auto b=FlightEffects::balance(g,dry,cap,j*.25*cap,0);
   assert(std::abs(b.cg-g.cg[j])<1e-10);
   assert(std::abs(FlightEffects::margin(g,b,.5)+b.cg-g.low)<1e-10);
   assert(std::abs(FlightEffects::margin(g,b,.95)+b.cg-g.trans)<1e-10);
   assert(std::abs(FlightEffects::margin(g,b,g.highMach)+b.cg-g.high)<1e-10);
   if(j==0 || j==4){
    auto m=j?g.full:g.empty;
    assert(b.pitch==m.pitch && b.roll==m.roll && b.yaw==m.yaw);
   }
  }
  std::cout<<id<<" CG %MAC "<<empty.cg*100<<" -> "<<full.cg*100<<"\n";
  auto prev=empty;
  for(int i=1;i<=100;i++){
   auto now=FlightEffects::balance(g,dry,cap,cap*i/100.,0);
   assert(now.cg<prev.cg && prev.cg-now.cg<.003);
   assert(now.pitch>prev.pitch && now.roll>prev.roll && now.yaw>prev.yaw);
   prev=now;
  }
  auto loaded=FlightEffects::balance(g,dry,cap,cap,1000);
  assert(loaded.roll>full.roll && loaded.pitch>full.pitch && loaded.yaw>full.yaw);
  for(bool show:{false,true}){
   double x=1,y=1,z=1,a=1,b=1,c=1;
   FlightEffects::response(*p,dry,cap,0,0,.4,0,0,8,show,x,y,z);
   FlightEffects::response(*p,dry,cap,cap,0,.4,0,0,8,show,a,b,c);
   assert(x>a && y>b && z>c);
   double prevPitch=1;
   for(int i=75;i<=135;i++){
    double pitch=0,roll=0,yaw=0;
    FlightEffects::response(*p,dry,cap,cap,0,i*.01,0,.1,8,show,pitch,roll,yaw);
    assert(pitch<=prevPitch+1e-9 && (i==75 || prevPitch-pitch<.01));
    assert(!roll && !yaw);
    prevPitch=pitch;
   }
   assert(prevPitch<0);
  }
  for(int m=0;m<=250;m++){
   double pitch=1,roll=1,yaw=1;
   FlightEffects::response(*p,dry,cap,.5*cap,0,m*.01,1,0,8,false,pitch,roll,yaw);
   assert(pitch>0 && roll>0 && yaw>0 && roll<p->roll);
  }
 }
 assert(!FlightEffects::trails(1,50000,1));
 assert(!FlightEffects::trails(6,500,.1));
 assert(FlightEffects::trails(3.5,20000,.7));
 assert(FlightEffects::trails(-2,20000,.7));
 assert(FlightEffects::trails(2,50000,1));
 assert(!FlightEffects::trails(2,50000,1.2));
 for(int i=0;i<=2500;++i){
  double m=i*.001,w=FlightEffects::wave(m);
  assert(w>=0 && w<=.18 && std::fabs(w-FlightEffects::wave(m+.001))<.0013);
  if(m<=.82 || m>=1.38) assert(w==0);
 }
 assert(FlightEffects::wave(1.04)>.179);
 for(double z:{-1e-8,0.,1e-8})assert(std::abs(sideslip(.001,-1,z))<.002);
 std::cout<<"PASS sideslip across vertical/backwards flow\n";
 double peak=0;
 for(double speed:{80.,166.67})for(double dt:{.005,.02,.04}){peak=std::max(peak,exercise(speed,dt,false));peak=std::max(peak,exercise(speed,dt,false,-3*Pi/180));}
 assert(nozzlePitch(166.67,112*Pi/180,.3,1)<0);
 std::cout<<"PASS 1: held full pitch including TVC; maximum "<<peak<<" deg\n";
 for(double dt:{.005,.02,.04})exercise(166.67,dt,true);
 assert(acceleration(250,0,0,1,.123,0)==.123);
 assert(acceleration(166.67,0,0,-1,0,0)<0);
 for(double limit:{30.,65.,110.})exercise(166.67,.02,true,0,limit*Pi/180);
 std::cout<<"PASS 2: recovery on release; negative command and normal overspeed path preserved\n";
}
