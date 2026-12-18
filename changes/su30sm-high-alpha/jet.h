#pragma once
#include "wake.h"
namespace Wake {
// Model-space lip and pivot coordinates from the six DNM files, metres.
// Last seven parameters are visual fits, not engine performance data.
struct Jet {
 const char *id;
 double x0,x1,y,z,pivot,radius,length,spacing,blue,contrast,rate,fan,core;
};
inline const Jet &jet(int n){
 static const Jet j[]={
 {"SU-27_FLANKER",-1.2627,1.2627,-.1908,-9.1822,0,.4974,5.65,1.36,.84,.88,2.4,1.04,.79},
 {"MIG-29_FULCRUM",-.957,.957,-.176,-6.635,0,.3903,4.4,.94,.11,1.05,3.05,.86,.72},
 {"SU-34_FULLBACK",1.192,-1.1578,-.484,-8.8673,0,.3876,7.25,1.54,.71,1.03,2.12,1.46,1.04},
 {"SU-47_BERKUT",.7956,-.7956,-.377,-10.06385,0,.554,6.68,1.82,.36,.84,2.25,1.14,.91},
 {"SU-57_FELON",-1.39377,1.39377,.11967,-8.66576,-7.03526,.3994,5.72,1.10,.59,.94,2.88,.93,.69},
 {"SU-30SM_CUSTOM",1.1903,-1.1903,-.50023,-9.64111,-8.34445,.3203,5.25,1.31,.98,.97,2.58,1.18,.85}};
 return j[n];
}
inline int jetIndex(const char *id){
 for(int i=0;i<6;i++)if(!std::strcmp(id,jet(i).id))return i;
 return -1;
}
// Phase in visible plume lengths. Integrate changes of power instead of
// multiplying elapsed time by the latest rate. Scaled for visual motion.
inline double advanceJet(double phase,double dt,const Jet &j,double gas,double mach,int side){
 return phase+dt*j.rate*(.68+.32*sat(gas)+.12*sat(mach))*(side?1.031:1.);
}
struct Burn {
 double length,spacing,power,spread,cool;
};
inline Burn burn(const Jet &j,double throttle,double mach,double density,double opening,double reheat){
 // Game approximation: expansion in thin air, entrainment and reduced
 // apparent contrast at speed. No velocity threshold can ignite reheat.
 double air=sat(density/1.225),fast=fade(mach/1.65),hot=sat(reheat);
 double p=hot*fade(throttle)*(.18+.82*fade((throttle-.42)/.58));
 double expansion=(1-air)*.34+.17*fast;
 return {j.length*(.7+.3*opening)*(.42+.58*sqrt(p))*(1+expansion),
         j.spacing*(.68+.32*opening)*(1+expansion),
         p*(.55+.45*air)*(1-.54*fast),.14+expansion*.66,
         sat(j.blue*(.46+.54*fade(hot))+.09*fast+.075*(1-air))};
}
}

namespace Wake {
// Optical density of the mixing layer, not a physical mass-flow estimate.
inline double heatLevel(double gas,double reheat,double mach,double density){
 return (.19+.63*fade(gas)+.18*sat(reheat))*(.4+.6*sat(density/1.225))*
        (1-.68*fade(mach/1.28));
}
}
