#include "flight_effects.h"
#include "su30_high_alpha.h"
#include "../su30sm-nozzle-vector/su30_nozzles.h"
#include <cassert>
#include <iostream>
using namespace Su30HighAlpha;
double exercise(double speed,double dt,bool release,double flowRate=0,double limit=PositiveLimit){
 Su30Nozzles::State nozzles;double alpha=0,rate=0,peak=0;
 for(int i=0;i<int(18/dt);++i){
  const double stick=release&&i*dt>10?0:1;
  nozzles.update(dt,.9,false,true,speed,alpha,nozzlePitch(speed,alpha,rate-flowRate,stick,limit),0,0,rate,0,0);
  const auto m=nozzles.moment(200000);
  const double torque=-m[0]/(26000*(.26*21.94)*(.26*21.94));
  rate+=(acceleration(speed,alpha,rate,stick,0,rate-flowRate,limit)+torque)*dt;
  alpha+=(rate-flowRate)*dt;peak=std::max(peak,alpha);
 }
 assert(peak>limit-10*Pi/180 && peak<=limit+.5*Pi/180);
 if(release)assert(std::abs(alpha)<10*Pi/180);
 return peak*180/Pi;
}
int main(){
 assert(!FlightEffects::profile("OTHER"));
 for(auto id:{"SU-27_FLANKER","MIG-29_FULCRUM","SU-30SM_CUSTOM","SU-34_FULLBACK","SU-47_BERKUT","SU-57_FELON"}){
  auto p=FlightEffects::profile(id);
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
  double x=1,y=1,z=1,a=1,b=1,c=1;
  FlightEffects::response(*p,0,.4,0,x,y,z);
  FlightEffects::response(*p,1,.4,0,a,b,c);
  assert(x>a && y>b && z>c);
  for(int m=0;m<=250;m++){
   double pitch=1,roll=1,yaw=1;
   FlightEffects::response(*p,.5,m*.01,1,pitch,roll,yaw);
   assert(pitch>0 && roll>0 && yaw>0 && roll<y);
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
 double rate=0,angle=0;const double dt=.01;
 for(int i=0;i<250;++i){double t=i*dt;double stick=t<.5?2*t:(t<.72?1-(t-.5)*4.5:0);rate+=rollAcceleration(stick,rate,1)*dt;angle+=rate*dt;}
 assert(std::abs(rate)<.001 && angle>10*Pi/180 && angle<45*Pi/180);
 for(double z:{-1e-8,0.,1e-8})assert(std::abs(sideslip(.001,-1,z))<.002);
 assert(rollAcceleration(0,.5,1)<0 && rollDemand(.2)<10*Pi/180);
 std::cout<<"PASS manual roll pulse/release and sideslip across vertical/backwards flow\n";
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
