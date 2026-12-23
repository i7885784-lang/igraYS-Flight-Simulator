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
    Axis side,up,forward,pitch,bank;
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
        bank.follow(-.029*std::tanh(roll*.65)+.009*x,dt,14);
        pitch.follow(.014*z-.017*y-.012*std::tanh(nod*1.6),dt,12);
    }
};
}
