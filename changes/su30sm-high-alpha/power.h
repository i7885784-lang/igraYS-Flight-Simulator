#pragma once
#include "flight_effects.h"
namespace FlightPower {
// Estimated game fits for clean aircraft. Times in seconds, rate in deg/s.
struct Tune {const char *id; double spool,down,light,fade,roll,gust,highMach;};
static const Tune fits[]={
 {"SU-27_FLANKER",4.6,2.7,2.5,.9,180,1,.16},
 {"MIG-29_FULCRUM",4.2,2.3,2.3,.8,250,1.12,.17},
 {"SU-30SM_CUSTOM",4.6,2.7,2.5,.9,190,.92,.13},
 {"SU-34_FULLBACK",4.8,2.8,2.6,.95,128,.80,.20},
 {"SU-47_BERKUT",5.2,3,2.9,1,200,.98,.25},
 {"SU-57_FELON",3.6,2,2,.7,248,.86,.12}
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
 return p.roll/360.*(1-p.highMach*FlightEffects::smooth((mach-.82)/.62));
}
struct State {
 double burn=0;
 bool live=false;
 void step(const Tune &p,double dt,double dry,double demand,bool running){
    live=true;
    const double goal=demand*FlightEffects::smooth((dry-.89)/.09);
    burn=running?follow(burn,goal,dt,goal>burn?p.light:p.fade):0;
 }
};
}
