#pragma once
#include <cmath>

namespace PilotView {
// Critically damped seat and neck response, exact for a constant load per
// physics step. Never driven by render-frame count or keyboard events.
struct Axis {
    double value=0,velocity=0;
    void follow(double target,double dt,double w){
        const double e=std::exp(-w*dt), delta=value-target, b=velocity+w*delta;
        value=target+(delta+b*dt)*e;
        velocity=(velocity-w*b*dt)*e;
    }
};
struct Head {
    Axis side,up,forward,pitch,bank,onset;
    static double soft(double v,double band){
        const double a=std::fabs(v);
        return a>band ? std::copysign((a-band)*(a-band)/a,v) : 0.;
    }
    void step(double dt,double lateral,double vertical,double thrust,double roll,double nod){
        if(!(dt>0))return;
        // Specific forces in body axes, g. Resting in the seat is +1 vertical.
        const double x=std::tanh(soft(lateral,.035)*1.5);
        const double y=std::tanh(soft(vertical-1.,.12)*.32);
        const double z=std::tanh(soft(thrust,.035)*1.8);
        side.follow(-.039*x,dt,13);
        up.follow(-.052*y,dt,12);
        forward.follow(-.067*z,dt,10);
        // Brief opposition to onset, no automatic horizon levelling.
        const double lean=std::tanh(roll*.65);
        onset.follow(lean,dt,12);
        bank.follow(-.014*lean-.024*(lean-onset.value)+.009*x,dt,14);
        pitch.follow(.014*z-.017*y-.012*std::tanh(nod*1.6),dt,12);
    }
};
}
namespace PilotView {
// Track the flight path in world coordinates, independent of bank.
// No simulated camera vibration or changes to the pilot's controls.
struct Chase {
 Axis x,y,z,distance,heave;
 bool ready=false;
 void step(double dt,double vx,double vy,double vz,double along,double normal){
   const double speed=std::sqrt(vx*vx+vy*vy+vz*vz);
   if(speed<10)return;
   vx/=speed;vy/=speed;vz/=speed;
   if(!ready || x.value*vx+y.value*vy+z.value*vz<-.5){
     x.value=vx;y.value=vy;z.value=vz;
     x.velocity=y.velocity=z.velocity=0;ready=true;
   }
   x.follow(vx,dt,13);y.follow(vy,dt,13);z.follow(vz,dt,13);
   distance.follow(1.65*std::tanh(along/10.)+1.4*std::tanh((speed-210.)/145.),dt,7);
   heave.follow(.88*std::tanh(normal/36.),dt,9);
 }
};
}
