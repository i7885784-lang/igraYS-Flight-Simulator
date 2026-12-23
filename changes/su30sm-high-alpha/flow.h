#pragma once
#include "flight_effects.h"
namespace Flow {
using FlightEffects::smooth;
constexpr double deg=0.017453292519943295;
// Equivalent half-wing model, clean airframe. All coefficients are game fits.
struct Polar { double span,efficiency,broadside,delay,fin; };
inline Polar polar(const FlightEffects::Feel &p){
 const char *id=p.name;
 if(!std::strcmp(id,"MIG-29_FULCRUM"))return {11.36,.79,1.14,10,1.08};
 if(!std::strcmp(id,"SU-30SM_CUSTOM"))return {14.7,.80,1.18,14,.91};
 if(!std::strcmp(id,"SU-34_FULLBACK"))return {14.7,.75,1.23,9,1.12};
 if(!std::strcmp(id,"SU-47_BERKUT"))return {16.7,.81,1.10,17,.95};
 if(!std::strcmp(id,"SU-57_FELON"))return {14,.83,1.12,16,1.02};
 return {14.7,.80,1.16,13,1};
}
inline double limit(double x,double m){return x>m?m:x<-m?-m:x;}
struct Wings {
 double left=0,right=0,spin=0;
 // Autorotation is excited only by asymmetric separation or sideslip.
 // Symmetric stalls never pick a random direction.
 void departure(double dt,double beta,double rate,double alpha){
    const double active=mean()*smooth((std::fabs(alpha)-.27)/.33);
    const double drive=std::tanh(3.2*(right-left)-4.*beta+.54*rate+1.35*spin);
    spin+=(active*drive-spin)*(-std::expm1(-dt/(active>.42?.46:.26)));
 }
 double mean() const {return .5*(left+right);}
 void step(double dt,const Polar &p,double speed,double alpha,double beta,double rate,double lo,double hi){
    const double tip=limit(.23*p.span*rate/(speed+12),.11)+.13*limit(beta,.5);
    auto evolve=[&](double &v,double a){
      const double over=a>=0?a-hi:lo-a;
      const double target=smooth((over/deg+2+v*2.7)/(p.delay+2));
      v+=(target-v)*(-std::expm1(-dt/(target>v?.105:.23)));
    };
    evolve(left,alpha+tip);evolve(right,alpha-tip);
    departure(dt,beta,rate,alpha);
 }
};
// Round off the lift peak over the last four degrees, then blend to
// separated flat-plate lift. This also handles tail-first airflow.
inline double lift(double a,double lo,double hi,double zero,double slope,double separated){
 const double c=a<0?-lo:hi,r=std::fabs(a),w=.035;
 double angle=r;
 if(r>c-w){const double t=limit((r-c)/w,1);angle=c-.25*w*(1-t)*(1-t);}
 const double attached=zero+std::copysign(angle,a)*slope;
 const double mix=separated+(1-separated)*smooth((r-c)/.45);
 return attached*(1-mix)+.55*std::sin(2*a)*mix;
}
inline double drag(const Polar &p,double area,double a,double beta,double cl,double base,double original,double sep){
 const double s=std::sin(a),side=std::sin(beta);
 const double induced=area*cl*cl/(3.14159265*p.efficiency*p.span*p.span);
 const double attached=std::fmax(0.,original-base);
 // Blend against existing polar instead of charging induced drag twice.
 const double weight=smooth((std::fabs(a)-1.5*deg)/(9*deg));
 // Loading cost at low incidence, mild residual form drag during
 // recovery. Do not count the same lift-dependent drag twice.
 const double clean=std::fmax(attached,induced*.80);
 const double turn=clean+weight*(std::fmax(induced,.84*attached)-clean);
 const double mix=smooth((std::fabs(s)-.36)/.47);
 return std::fmax(.001,base)+(1-mix)*(turn+.155*sep)+mix*p.broadside*s*s+.32*side*side;
}
struct Gust {
 double t=0,strength=0,x=0,y=0,z=0;
 void update(double dt,double mode,double X,double Z,double agl,double nx,double nz){
   t+=dt;
   strength+=(mode-strength)*(-std::expm1(-dt*.75));
   const double ground=smooth(agl/40)*(1-.9*smooth(agl/1350));
   const double a=.006*X+.009*Z-.67*t,b=.017*X-.021*Z+.39*t;
   const double u=std::sin(a),v=std::sin(b);
   x=strength*smooth(agl/40)*(2.5+ground*(.72*u+.24*v));
   z=strength*ground*(.62*std::cos(a)+.21*std::sin(.037*Z+t));
   y=strength*ground*(.52*v+.32*std::sin(.056*X+.034*Z-t)
      -limit(2.4*nx+.35*nz,1.5));
 }
};
}

namespace Flow {
// Ratio of attainable steady roll rate to the clean reference. Away from
// actuator limits, roll damping is proportional to p*b/(2V). Blend into
// a pressure-limited region. These are game fits, not flight-test data.
inline double authority(const FlightEffects::Feel &p,double speed,double pressure,
                        double alpha,double peak,double separation,double load){
 const double v=std::fmax(0.,speed);
 const double reduced=v/210.;
 const double aero=reduced/std::sqrt(.17+.83*reduced*reduced);
 const double reserve=(p.handling.slow-.60)*.85;
 const double low=.63+reserve*.55+(.37-reserve*.55)*smooth(pressure/14500.);
 const double stress=smooth((pressure-36000.)/75000.);
 const double turn=smooth((std::fabs(load-1.)-1.2)/6.);
 const double edge=smooth((std::fabs(alpha)/std::fmax(.1,peak)-.55)/.65);
 return aero*low*(1-.18*stress)*(1-p.handling.loaded*turn)
        *(1-p.fade*(.52*edge+.78*separation));
}
// Extra profile and induced drag of rolling wings. The opposite local
// incidence increments cancel in lift but not in quadratic drag.
inline double rollDrag(const Polar &p,double area,double speed,double rate,double separation){
 const double tip=limit(.5*p.span*rate/std::fmax(30.,speed),.45);
 const double rms2=tip*tip*.25;
 return rms2*(.22+16.*area/(3.14159265*p.efficiency*p.span*p.span))*(1-.7*separation);
}
}
