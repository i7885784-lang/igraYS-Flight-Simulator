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
                        double humidity,double loading){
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
 const double local=fade((mach-.84)/.15)*(1-fade((mach-1.01)/.055));
 const double cone=air.cloud(q*.21*local)*local;
 return {sat(flow*tip+attached*weak)*core,flow*turn*.86*air.cloud(.84*dp),
         flow*suction*air.cloud(1.08*dp),cone};
}
inline double approach(double previous,double goal,double dt,double rise,double fall){
 return mix(previous,goal,1-std::exp(-dt/(goal>previous?rise:fall)));
}
struct Flow {
 double travel=0,pass=1;
 bool armed=true;
 Levels level={};
 void step(double dt,double speed,double prev,double mach,Levels target,bool flying){
  if(dt<=0)return;
  // Integrated air distance: acceleration must not jump the flow phase.
  const double ds=speed*dt;
  travel+=ds;
  if(!flying){
   target={};pass=1;armed=false;
  }else{
   const bool crossed=(prev<1 && mach>=1)||(prev>1 && mach<=1);
   // In very humid air allow earlier local expansion before Mach 1.
   const bool early=prev<.925 && mach>=.925 && target.cone>.18;
   if(armed && (crossed || early)){
    // Short, game-tuned condensation transient, independent of sound.
    // Sample the crossing within the frame even at low frame rates.
    pass=.06+sat((mach-(early?.925:1.))/(mach-prev))*ds/132;
    if(pass>.32)pass=.32;
    armed=false;
   }else{
    pass=sat(pass+ds/132);
    if(pass>=1 && (mach<.89 || mach>1.045))armed=true;
   }
  }
  level.cone=target.cone*fade(pass/.2)*fade((1-pass)/.58);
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
