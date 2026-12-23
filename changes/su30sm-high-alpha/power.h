#pragma once
#include "flight_effects.h"
namespace FlightPower {
// Estimated game fits for clean aircraft. Times in seconds, rate in deg/s.
struct Tune {const char *id; double spool,down,light,fade,roll,gust,highMach,lapse,ram,loss,waveScale,reheatFlow;};
static const Tune fits[]={
 {"SU-27_FLANKER",4.6,2.7,2.5,.9,180,1,.16,1.00,.16,.17,1.,1.},
 {"MIG-29_FULCRUM",4.2,2.3,2.3,.8,250,1.12,.17,1.08,.14,.19,.90,.70},
 {"SU-30SM_CUSTOM",4.6,2.7,2.5,.9,190,.92,.13,1.01,.17,.16,.94,1.02},
 {"SU-34_FULLBACK",4.8,2.8,2.6,.95,128,.80,.20,.99,.13,.20,1.18,1.08},
 {"SU-47_BERKUT",5.2,3,2.9,1,200,.98,.25,.96,.20,.21,1.27,1.23},
 {"SU-57_FELON",3.6,2,2,.7,248,.86,.12,.92,.21,.13,.75,1.12}
};
inline const Tune *find(const char *id){
 for(auto &t:fits)if(!std::strcmp(t.id,id))return &t;
 return nullptr;
}
// Rate-limited large changes with an exponential tail for small corrections.
inline double follow(double x,double goal,double dt,double seconds){
 const double err=std::fabs(goal-x),t=dt/seconds;
 if(dt<=0 || err==0)return x;
 const double ramp=err>.12?err-.12:0;
 const double left=t<ramp?err-t:(err-ramp)*std::exp(-(t-ramp)/.12);
 return goal-std::copysign(left,goal-x);
}
inline double rollScale(const Tune &p,double mach){
 return p.roll*1.08/360.*(1-p.highMach*FlightEffects::smooth((mach-.82)/.62));
}
// Dimensionless net thrust for a pair of engines relative to static
// sea-level ratings. Keep the legacy polar calibration independent.
inline double available(const Tune &p,double altitude,double mach,double alpha,double burn){
 const double h=std::fmax(0.,altitude);
 const double density=std::exp(-p.lapse*(h/14500.+h*h/430000000.));
 const double inlet=1-p.loss*FlightEffects::smooth((std::fabs(alpha)-.28)/1.25);
 const double recovery=FlightEffects::smooth((mach-.36)/1.24);
 return density*inlet*(1-.055*FlightEffects::smooth(mach/.46)+p.ram*recovery*(.81+.19*burn))
        *(1-FlightEffects::smooth((h-18000.)/4500.));
}
inline double fuelFlow(const Tune &p,double dry,double burn,double milFlow,double abFlow,double factor){
 const double normal=milFlow*dry*(.64+.36*dry);
 return ((1-burn)*normal+burn*p.reheatFlow*abFlow)*(.23+.77*factor);
}
struct State {
 double burn=0;
 bool live=false;
 void step(const Tune &p,double dt,double dry,double demand,bool running){
    live=true;
    const double goal=demand*FlightEffects::smooth((dry-.89)/.09);
    const double ignition=1.+.22*(1.-FlightEffects::smooth(burn/.22));
    burn=running?follow(burn,goal,dt,goal>burn?p.light*ignition:p.fade):0;
 }
};
}
