#pragma once
#include <cmath>
#include <cstring>
namespace Wake {
inline double sat(double x){return x<0?0:x>1?1:x;}
inline double fade(double x){x=sat(x);return x*x*(3-2*x);}
inline double mix(double a,double b,double t){return a+(b-a)*t;}
// Game geometry sampled from DNM shells. x outboard, y up, z forward (m).
struct Wing {
 const char *id;
 double root,tip,rootY,tipY,front,back,tipFront,tipBack,lexX,lexZ,area;
};
inline const Wing *wing(const char *id){
 static const Wing jets[]={
  {"SU-27_FLANKER",2.05,7.31,.32,.28,.7,-4.8,-4.65,-6.84,1.42,2.1,62},
  {"MIG-29_FULCRUM",1.58,5.63,.24,.10,.9,-3.3,-3.16,-4.48,1.17,2.2,38},
  {"SU-30SM_CUSTOM",2.12,7.28,.19,.02,.4,-4.1,-3.84,-6.14,1.54,2.45,62},
  {"SU-34_FULLBACK",2.18,7.22,.04,-.09,.75,-4.32,-3.8,-6.14,1.68,2.4,62},
  {"SU-47_BERKUT",2.53,8.24,.06,-.07,-2.58,-6.65,-1.15,-3.04,1.58,1.53,56},
  {"SU-57_FELON",2.35,6.98,.17,.14,1.91,-4.66,-4.08,-5.80,1.88,3.04,82}
 };
 for(auto &j:jets)if(!std::strcmp(id,j.id))return &j;
 return nullptr;
}
// Expansion geometry and timing tuned to the six game meshes. Relative
// width/height, axial origin, sweep, onset Mach, pressure, residence scale.
struct Expansion { double width,height,origin,sweep,onset,pressure,time; };
inline Expansion expansion(const Wing &w){
 if(!std::strcmp(w.id,"MIG-29_FULCRUM"))return {.94,.94,.46,.32,.916,.208,.89};
 if(!std::strcmp(w.id,"SU-30SM_CUSTOM"))return {1.03,.96,1.05,.37,.904,.219,1.03};
 if(!std::strcmp(w.id,"SU-34_FULLBACK"))return {1.10,1.04,1.26,.28,.893,.228,1.09};
 if(!std::strcmp(w.id,"SU-47_BERKUT"))return {1.02,.92,.35,.55,.909,.212,.97};
 if(!std::strcmp(w.id,"SU-57_FELON"))return {1.12,.78,.63,.40,.924,.198,.94};
 return {1,1,.75,.33,.911,.21,1};
}
struct Levels {double tip,sheet,lex,cone;};
// NASA SP-514, Patterns in the Sky, ch. 2 and 3 (NTRS 19950024579).
// Isentropic expansion and saturation are approximated locally. Pressure
// deficits and residence times below are artistic fits, not measured Cp.
struct Air {
 double t,p,rh,liquid;
 static double saturation(double c){return std::exp(17.625*c/(243.04+c));}
 Air(double h,double humidity){
  const double alt=h<0?0:(h>11000?11000:h);
  t=15.04-.00649*alt;
  p=101290*std::pow((t+273.1)/288.08,5.256);
  rh=sat(humidity);
  liquid=rh*(1-fade((alt-3000)/7800));
 }
 double cloud(double dp)const{
  if(liquid<.05 || dp<=0)return 0;
  const double ratio=1-.23*sat(dp/(.23*p));
  const double local=(t+273.15)*std::pow(ratio,2./7.)-273.15;
  const double localRH=rh*ratio*saturation(t)/saturation(local);
  return fade((localRH-1)/.32)*sat(liquid/.67);
 }
};
// q in Pa. Normal force per unit wing area estimates the pressure difference.
// The concentrated core can condense without a broad wing sheet.
inline Levels intensity(double deg,double g,double mach,double q,double alt,
                        double humidity,double loading,const Wing *wingShape=nullptr){
 const Air air(alt,humidity);
 const double load=std::fabs(g),alpha=std::fabs(deg);
 const double attached=1-fade((alpha-29)/26);
 const double flow=fade((q-2900)/7900)*attached;
 const double lift=fade((load-1.85)/2.65);
 const double turn=fade((load-2.2)/2.2)*fade((alpha-6)/9);
 const double suction=fade((alpha-10)/10)*fade((load-1.65)/1.85);
 const double tip=lift*(.38+.62*fade((alpha-2)/7));
 const double dp=load*loading;
 const double core=air.cloud(1.2*dp);
 const double weak=.14*fade((humidity-.91)/.08)*fade((alpha-6)/7)*fade((q-1700)/2500);
 // The region of expansion may straddle Mach 1. Its visibility still
 // requires saturation. These bounds are visual tuning, not measured limits.
 const Expansion e=wingShape?expansion(*wingShape):Expansion{1,1,.75,.33,.911,.21,1};
 const double start=e.onset-.032*fade(alpha/15.);
 const double local=fade((mach-start)/(.975-start))*(1-fade((mach-1.035)/.082));
 const double cone=air.cloud(q*e.pressure*local)*local*attached;
 return {sat(flow*tip+attached*weak)*core,flow*turn*.86*air.cloud(.84*dp),
         flow*suction*air.cloud(1.08*dp),cone};
}
inline double approach(double previous,double goal,double dt,double rise,double fall){
 return mix(previous,goal,1-std::exp(-dt/(goal>previous?rise:fall)));
}
struct Flow {
 double travel=0,pass=1,duration=4.5;
 bool armed=true;
 Levels level={};
 void step(double dt,double speed,double prev,double mach,Levels target,bool flying,const Wing *shape=nullptr){
  if(dt<=0)return;
  // Integrated air distance: acceleration must not jump the flow phase.
  const double ds=speed*dt;
  travel+=ds;
  if(!flying){
   target={};pass=1;armed=false;
  }else{
   // Bound the visible episode in simulation seconds, independently of
   // how quickly individual droplets are carried through the expansion.
   const double rate=(mach-prev)/dt;
   const double change=std::fabs(rate);
   const double remaining=std::fabs(mach-1);
   const bool crossed=(prev<1 && mach>=1)||(prev>1 && mach<=1);
   const bool approaching=(1-mach)*rate>0 && change>.0005 &&
                          remaining<.063 && remaining<=change*1.95;
   const bool localExpansion=shape && change>.001 && (1-mach)*rate>0 && target.cone>.25 && remaining<.037 && remaining<change*2.15;
   if(armed && (crossed || approaching || localExpansion) && target.cone>.025){
    duration=(5.1-1.34*fade((change-.006)/.032))*(shape?expansion(*shape).time:1.);
    if(shape && change>.0001)duration=std::fmin(duration, .80+(.075+remaining)/change);
    pass=sat(dt*.5/duration);
    armed=false;
   }else{
    pass=sat(pass+dt/duration);
    if(pass>=1 && remaining>.085)armed=true;
   }
  }
  const double envelope=fade(pass/.26)*fade((1-pass)/.36);
  level.cone=shape && flying?approach(level.cone,target.cone*envelope,dt,.068,.094):target.cone*envelope;
  level.sheet=approach(level.sheet,target.sheet,dt,.045,.065);
  level.lex=approach(level.lex,target.lex,dt,.048,.077);
  level.tip=approach(level.tip,target.tip,dt,.055,.086);
 }
};
inline double trailLife(double speed){return .49-.23*fade((speed-110)/240);}
// Signed axial distance to the Mach cone of a straight supersonic pass.
inline double wave(double mach,double behind,double radial){
 return behind-radial*std::sqrt(mach*mach-1);
}
}
