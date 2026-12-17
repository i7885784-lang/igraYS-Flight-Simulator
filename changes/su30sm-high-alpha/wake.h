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
 double root,tip,rootY,tipY,front,back,tipFront,tipBack,lexX,lexZ;
};
inline const Wing *wing(const char *id){
 static const Wing jets[]={
  {"SU-27_FLANKER",2.05,7.31,.32,.28,.7,-4.8,-4.65,-6.84,1.42,2.1},
  {"MIG-29_FULCRUM",1.58,5.63,.24,.10,.9,-3.3,-3.16,-4.48,1.17,2.2},
  {"SU-30SM_CUSTOM",2.12,7.28,.19,.02,.4,-4.1,-3.84,-6.14,1.54,2.45},
  {"SU-34_FULLBACK",2.18,7.22,.04,-.09,.75,-4.32,-3.8,-6.14,1.68,2.4},
  {"SU-47_BERKUT",2.53,8.24,.06,-.07,-2.58,-6.65,-1.15,-3.04,1.58,1.53},
  {"SU-57_FELON",2.35,6.98,.17,.14,1.91,-4.66,-4.08,-5.80,1.88,3.04}
 };
 for(auto &j:jets)if(!std::strcmp(id,j.id))return &j;
 return nullptr;
}
struct Levels {double tip,sheet,lex,cone;};
inline Levels intensity(double deg,double g,double mach,double speed,double alt,double humidity){
 // Artistic visibility approximation. Low pressure favours condensation.
 const double moist=fade((humidity-.24)/.54)*(1-.88*fade((alt-2600)/8700));
 const double flow=fade((speed-35)/75)*moist;
 const double lift=fade((std::fabs(g)-1.2)/3.7);
 const double angle=fade((std::fabs(deg)-5)/17)*(1-fade((std::fabs(deg)-42)/45));
 const double cone=fade((mach-.89)/.095)*(1-fade((mach-1.012)/.072));
 return {flow*sat(lift+.75*angle+.19*cone),flow*sat(.79*angle+.64*lift+.23*cone),
         flow*sat(angle+.34*lift),flow*cone};
}
// Signed axial distance to the Mach cone of a straight supersonic pass.
inline double wave(double mach,double behind,double radial){
 return behind-radial*std::sqrt(mach*mach-1);
}
}
