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
// Game estimates, not measured aircraft data. Stations in mean aerodynamic
// chords (MAC), increasing aft from the leading edge. Distances in metres.
// dryX/Y/Z are RMS distances from the dry centroid (lateral/up/aft).
struct Layout {
    double chord,dryCG,dryX,dryY,dryZ;
    double forward,aft,wingArm,loadArm,subFocus,supFocus;
};
struct Feel { Layout layout; const char *name; double pitch,roll,yaw,range,fade,showAngle; };
inline const Feel *profile(const char *id)
{
    static const Feel presets[]={
        {{5.0,.320,2.75,.71,5.25, .08,.61,3.8,4.2,.30,.445},"SU-27_FLANKER", .93,1.00,.91,1.04,.26,64},
        {{4.0,.285,2.00,.60,4.10, .03,.66,2.8,3.1,.35,.450},"MIG-29_FULCRUM",1.14,1.30,1.09,.98,.30,40},
        {{5.1,.310,2.83,.77,5.65, .04,.72,3.6,4.1,.29,.460},"SU-30SM_CUSTOM",.98,.97,.94,1.10,.18,90},
        {{5.3,.270,2.95,.86,6.20,-.06,.68,3.4,3.7,.34,.470},"SU-34_FULLBACK",.74,.72,.76,.93,.32,27},
        {{5.4,.345,3.12,.80,5.45, .12,.65,4.3,4.5,.29,.455},"SU-47_BERKUT",1.05,1.14,.90,1.13,.12,52},
        {{5.6,.325,2.45,.65,4.85, .09,.61,3.3,1.0,.30,.440},"SU-57_FELON",1.16,1.19,1.17,1.16,.15,98}
    };
    for(const auto &p:presets) if(!std::strcmp(id,p.name)) return &p;
    return nullptr;
}
inline double envelope(const Feel &p,double mach)
{
    return p.range*(1-.18*smooth((mach-.62)/.65)-.16*smooth((mach-1.27)/.85));
}
struct Balance {
    double cg,pitch,roll,yaw; // fraction MAC, kg m^2
};
inline Balance balance(const Layout &g,double dry,double capacity,double fuel,double load)
{
    // Effective mass groups, symmetric about the centreline. Wing tanks
    // drain first, then the two fuselage groups drain together.
    const double body=fuel<.7*capacity ? fuel : .7*capacity;
    const double wing=fuel-body;
    const double mid=.5*(g.forward+g.aft);
    const double loadCG=g.dryCG+.06;
    const double cg=(dry*g.dryCG+body*mid+wing*g.aft+load*loadCG)/(dry+fuel+load);
    // Parallel-axis theorem. Accumulate squared distances along each axis.
    const double x=dry*g.dryX*g.dryX+body*.36+wing*g.wingArm*g.wingArm+load*g.loadArm*g.loadArm;
    const double y=dry*g.dryY*g.dryY+body*.16+wing*.04+load*.81;
    const auto offset=[&](double station){double d=(station-cg)*g.chord;return d*d;};
    const double z=dry*(g.dryZ*g.dryZ+offset(g.dryCG))+
        .5*body*(offset(g.forward)+offset(g.aft))+wing*offset(g.aft)+load*offset(loadCG);
    return {cg,y+z,x+y,x+z};
}
inline double margin(const Layout &g,const Balance &b,double mach)
{
    return g.subFocus+(g.supFocus-g.subFocus)*smooth((mach-.82)/.43)-b.cg;
}
inline void response(const Feel &p,double dry,double capacity,double fuel,double load,
                     double mach,double stall,double alpha,double stiffness,bool show,
                     double &pitch,double &roll,double &yaw)
{
    if(dry<=0 || capacity<0 || fuel<0 || load<0)return;
    const Layout &g=p.layout;
    const Balance b=balance(g,dry,capacity,fuel,load);
    // DAT rates are calibrated at half fuel. Convert to equivalent torque
    // at this reference mass, then divide by the current moments.
    const Balance ref=balance(g,dry,capacity,.5*capacity,0);
    if(!show){
        const double air=1-.12*smooth((mach-.8)/.65);
        const double loss=p.fade*smooth(stall);
        pitch*=p.pitch*air;
        roll*=p.roll*air*(1-loss);
        yaw*=p.yaw*air*(1-.5*loss);
    }
    // Incremental aerodynamic moment superimposed on the existing control
    // law. Fade beyond stall so it cannot force recovery during a display.
    pitch-=stiffness*alpha*margin(g,b,mach)*smooth(mach/.35)*(1-smooth(stall));
    pitch*=ref.pitch/b.pitch;
    roll*=ref.roll/b.roll;
    yaw*=ref.yaw/b.yaw;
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
