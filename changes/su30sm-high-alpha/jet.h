#pragma once
#include "wake.h"
namespace Wake {
// Model-space lip and pivot coordinates from the six DNM files, metres.
// Last four parameters are visual fits, not engine performance data.
struct Jet {
 const char *id;
 double x0,x1,y,z,pivot,radius,length,spacing,blue,contrast;
};
inline const Jet &jet(int n){
 static const Jet j[]={
 {"SU-27_FLANKER",-1.2627,1.2627,-.1908,-9.1822,0,.4974,5.75,1.32,.27,.87},
 {"MIG-29_FULCRUM",-.957,.957,-.176,-6.635,0,.3903,4.62,1.08,.22,1.05},
 {"SU-34_FULLBACK",1.192,-1.1578,-.484,-8.8673,0,.3876,4.85,1.24,.39,.81},
 {"SU-47_BERKUT",.7956,-.7956,-.377,-10.06385,0,.554,6.45,1.54,.20,.74},
 {"SU-57_FELON",-1.39377,1.39377,.11967,-8.66576,-7.03526,.3994,5.16,1.21,.49,1.02},
 {"SU-30SM_CUSTOM",1.1903,-1.1903,-.50023,-9.64111,-8.34445,.3203,4.98,1.03,.44,.92}};
 return j[n];
}
inline int jetIndex(const char *id){
 for(int i=0;i<6;i++)if(!std::strcmp(id,jet(i).id))return i;
 return -1;
}
struct Burn {
 double length,spacing,power,spread,cool;
};
inline Burn burn(const Jet &j,double throttle,double mach,double density,double opening,double reheat){
 // Game approximation: expansion in thin air, entrainment and reduced
 // apparent contrast at speed. No velocity threshold can ignite reheat.
 double air=sat(density/1.225),fast=fade(mach/1.65),hot=sat(reheat);
 double p=hot*fade((throttle-.68)/.32);
 double expansion=(1-air)*.34+.17*fast;
 return {j.length*(.7+.3*opening)*(.42+.58*sqrt(p))*(1+expansion),
         j.spacing*(.68+.32*opening)*(1+expansion),
         p*(.55+.45*air)*(1-.54*fast),.14+expansion*.66,
         sat(j.blue+.26*fast+.17*(1-air))};
}
}
