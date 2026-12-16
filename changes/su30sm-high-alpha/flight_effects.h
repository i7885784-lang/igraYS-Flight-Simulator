#pragma once
#include <cmath>

namespace FlightEffects
{
inline double smooth(double x)
{
    if(x<=0) return 0;
    if(x>=1) return 1;
    return x*x*(3-2*x);
}

// Additional wave drag relative to clean drag. Preserve the DAT high-speed curve.
inline double wave(double mach)
{
    return 0.18*smooth((mach-0.82)/0.22)*smooth((1.38-mach)/0.34);
}

// Approximate condensation without a humidity model. q is in Pa.
inline bool trails(double g,double q,double mach)
{
    const double load=std::fabs(g-1.0);
    const double threshold=3.0-0.8*smooth((q-3000)/16000);
    return q>1500 && (load>threshold ||
        (load>0.6 && std::fabs(mach-1.0)<0.045));
}
}

#include <cstring>
namespace FlightEffects
{
// Fictional game tuning. Multipliers act on angular acceleration, not frame rate.
struct Feel { const char *name; double pitch,roll,yaw,range,fade,showAngle; };
inline const Feel *profile(const char *id)
{
    static const Feel presets[]={
        {"SU-27_FLANKER", .93,1.00,.91,1.04,.26,64},
        {"MIG-29_FULCRUM",1.14,1.30,1.09,.98,.30,40},
        {"SU-30SM_CUSTOM",.98,.97,.94,1.10,.18,90},
        {"SU-34_FULLBACK",.74,.72,.76,.93,.32,27},
        {"SU-47_BERKUT",1.05,1.14,.90,1.13,.12,52},
        {"SU-57_FELON",1.16,1.19,1.17,1.16,.15,98}
    };
    for(const auto &p:presets) if(!std::strcmp(id,p.name)) return &p;
    return nullptr;
}
inline double envelope(const Feel &p,double mach)
{
    return p.range*(1-.18*smooth((mach-.62)/.65)-.16*smooth((mach-1.27)/.85));
}
inline void response(const Feel &p,double fuel,double mach,double stall,
                     double &pitch,double &roll,double &yaw)
{
    const double weight=smooth(fuel)-.5;
    const double air=1-.12*smooth((mach-.8)/.65);
    const double loss=p.fade*smooth(stall);
    pitch*=p.pitch*air*(1-.16*weight);
    roll*=p.roll*air*(1-.22*weight)*(1-loss);
    yaw*=p.yaw*air*(1-.14*weight)*(1-.5*loss);
}
}

namespace FlightEffects
{
// Bound the game's pitch step before applying it, including on slow frames.
// Leave reverse input and externally induced motion alone.
inline double pitchStep(double request,double current,double ceiling)
{
    if(request<=0) return request;
    const double room=ceiling-current;
    return room<=0 ? 0 : (request>room ? room : request);
}
}
