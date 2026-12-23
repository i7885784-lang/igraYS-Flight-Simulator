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
// Game estimates supplied for version 06, clean configuration.
// Stations measured aft from the nose, distances in m, inertias in kg m^2.
struct Moments {double pitch,roll,yaw;};
struct Layout {
    double chord,leadingEdge,cg[5]; // fraction MAC at 0/25/50/75/100% fuel
    double wingShare,wingStation,loadArm;
    Moments empty,full;
    double low,trans,high,highMach; // focus at M .5, .95, highMach
};
// Dimensionless game calibration. Low-q authority, pitch-rate damping,
// roll braking, loss in loaded turns. These are not aircraft manual data.
struct Handling {double slow,settle,brake,loaded;};
struct Feel { Layout layout; const char *name; double pitch,roll,yaw,range,fade,showAngle; Handling handling; };
inline const Feel *profile(const char *id)
{
    static const Feel presets[]={
        {{4.8,10.8,{.295,.288,.282,.277,.273},.28,12.4,4.2,{145000,38000,175000},{185000,62000,235000},.30,.33,.40,1.5},
         "SU-27_FLANKER", .93,1.00,.91,1.04,.26,64,{ .73,1.14,1.08,.14}},
        {{3.55,8.3,{.265,.262,.259,.257,.255},.25,9.6,3.1,{58000,15500,70000},{72000,22000,89000},.32,.35,.42,1.5},
         "MIG-29_FULCRUM",1.14,1.30,1.09,.98,.30,40,{ .69,1.04,1.06,.12}},
        {{4.8,10.8,{.286,.281,.277,.273,.270},.30,12.4,4.1,{168000,41000,198000},{210000,66000,260000},.29,.32,.40,1.5},
         "SU-30SM_CUSTOM",.98,.97,.94,1.10,.18,90,{ .84,1.12,1.12,.10}},
        {{4.85,11.4,{.268,.263,.259,.255,.251},.28,12.9,3.7,{225000,52000,265000},{295000,84000,360000},.31,.34,.41,1.5},
         "SU-34_FULLBACK",.74,.72,.76,.93,.32,27,{ .61,1.32,1.04,.20}},
        {{4.2,11.2,{.280,.276,.272,.268,.265},.35,13.0,4.5,{175000,56000,220000},{230000,92000,300000},.28,.31,.38,1.3},
         "SU-47_BERKUT",1.05,1.14,.90,1.13,.12,52,{ .81,1.10,1.09,.06}},
        {{5.4,9.2,{.298,.292,.287,.282,.278},.25,11.5,1.0,{138000,36000,165000},{182000,56000,225000},.30,.33,.41,1.6},
         "SU-57_FELON",1.16,1.19,1.17,1.16,.15,98,{ .88,1.17,1.24,.08}}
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
inline double square(double v){return v*v;}
inline double cgAt(const Layout &g,double f)
{
    if(f<=0)return g.cg[0];
    if(f>=1)return g.cg[4];
    const int i=int(f*4);
    return g.cg[i]+(f*4-i)*(g.cg[i+1]-g.cg[i]);
}
// Keep the wing station fixed. Solve the effective fuselage tank position
// from the specified CG curve, since the approximate tank locations conflict.
// Return the longitudinal parallel-axis contribution about the combined CG.
inline double tankShift(const Layout &g,double dry,double fuel,double cg,double fill=1.)
{
    if(fuel<=0)return 0;
    // Progressive transfer in the game. Keep both groups within capacity
    // and solve the fuselage arm from the requested longitudinal balance.
    const double wing=fuel*g.wingShare*(.65+.35*fill),body=fuel-wing;
    const double dryArm=(g.cg[0]-cg)*g.chord;
    const double wingArm=g.wingStation-g.leadingEdge-cg*g.chord;
    const double bodyArm=-(dry*dryArm+wing*wingArm)/body;
    return dry*square(dryArm)+wing*square(wingArm)+body*square(bodyArm);
}
inline Balance balance(const Layout &g,double dry,double capacity,double fuel,double load)
{
    const double f=capacity>0 ? (fuel>capacity ? 1 : fuel/capacity) : 0;
    const double cg=cgAt(g,f),mass=dry+fuel;
    // Calibrate the distribution within each mass group to both end points.
    // Avoid counting the longitudinal shift twice at full fuel.
    const double delta=tankShift(g,dry,fuel,cg,f)-f*tankShift(g,dry,capacity,g.cg[4]);
    const double loadOffset=g.cg[0]+.06-cg;
    const double dz=delta+mass*load/(mass+load)*square(loadOffset*g.chord);
    // Wing fuel contributes more to roll and yaw than the same mass
    // near the centreline. Subtract the linear contribution already
    // represented by the empty/full moments. Both end points are fixed.
    const double wingDeficit=.35*f*(1-f);
    const double lateral=wingDeficit*(g.full.roll-g.empty.roll)*.8;
    const double dx=load*square(g.loadArm)-lateral,dy=load*.81;
    return {cg+loadOffset*load/(mass+load),
        g.empty.pitch+f*(g.full.pitch-g.empty.pitch)+dy+dz,
        g.empty.roll+f*(g.full.roll-g.empty.roll)+dx+dy,
        g.empty.yaw+f*(g.full.yaw-g.empty.yaw)+dx+dz};
}
inline double margin(const Layout &g,const Balance &b,double mach)
{
    const double focus=g.low+(g.trans-g.low)*smooth((mach-.5)/.45)
        +(g.high-g.trans)*smooth((mach-.95)/(g.highMach-.95));
    return focus-b.cg;
}
inline double response(const Feel &p,double dry,double capacity,double fuel,double load,
                     double mach,double stall,double alpha,double stiffness,bool show,
                     double &pitch,double &roll,double &yaw,
                     double pressure=18000,double gLoad=1,double pitchRate=0,
                     double rollRate=0,double requestedRoll=0)
{
    if(dry<=0 || capacity<0 || fuel<0 || load<0)return 1;
    const Layout &g=p.layout;
    const Balance b=balance(g,dry,capacity,fuel,load);
    // DAT rates are calibrated at half fuel. Convert to equivalent torque
    // at this reference mass, then divide by the current moments.
    const Balance ref=balance(g,dry,capacity,.5*capacity,0);
    double rollGain=ref.roll/b.roll;
    const auto &h=p.handling;
    // Keep the baseline low-speed cut-off in the engine. Ease in the
    // aerodynamic authority between 1.5 and 14 kPa. TVC is applied later.
    const double q=h.slow+(1-h.slow)*smooth((pressure-1500)/12500);
    const double air=1-.12*smooth((mach-.8)/.65);
    const double loss=p.fade*smooth(stall);
    const double turn=smooth((std::fabs(gLoad-1)-1.5)/5.5);
    // More braking torque during a reversal or when the stick unwinds.
    // No brake below the commanded rate, no change to the steady rate.
    const double brake=smooth((std::fabs(rollRate)-std::copysign(1.,rollRate)*requestedRoll)/1.6)
                      *smooth(std::fabs(rollRate)/.8);
    // Aerodynamic damping torque falls with density and speed. Keep
    // finite control response in thin air without hiding tank inertia.
    const double damping=.94+.06*smooth(pressure/18000.);
    rollGain*=damping*p.roll*air*std::sqrt(q)*(1-loss)*(1-.4*h.loaded*turn)*(1+(h.brake-1)*brake);
    yaw*=p.yaw*air*q*(1-.5*loss)*(1-.35*h.loaded*turn);
    // Damp rate only. Do not command a bank, heading or pitch angle.
    // Leave the post-stall pitch controller's own rate damping alone.
    if(!show){
        pitch-=2*(h.settle-1)*pitchRate*(1-smooth(stall));
        pitch*=p.pitch*air*std::sqrt(q)*(1-.45*h.loaded*turn);
    }else{
        pitch*=(1+.55*(p.pitch-1))*std::sqrt(q);
    }
    // Incremental aerodynamic moment superimposed on the existing control
    // law. Fade beyond stall so it cannot force recovery during a display.
    pitch-=stiffness*alpha*margin(g,b,mach)*smooth(mach/.35)*(1-smooth(stall));
    pitch*=ref.pitch/b.pitch;
    roll*=rollGain;
    yaw*=ref.yaw/b.yaw;
    return rollGain;
}

// Integrate d(rate)/dt = torque/I - damping*rate with the current
// controls fixed for this step. The initial acceleration includes nozzle torque.
inline double advanceRoll(double &rate,double acceleration,double damping,double dt)
{
    const double x=dt*damping;
    const double a=x<1e-4 ? 1-x*(.5-x/6) : -std::expm1(-x)/x;
    const double b=x<1e-4 ? .5-x*(1./6-x/24) : (1-a)/x;
    const double angle=dt*(rate+acceleration*dt*b);
    rate+=acceleration*dt*a;
    return angle;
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
