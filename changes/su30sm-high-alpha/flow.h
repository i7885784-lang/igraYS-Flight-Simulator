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
 double left=0,right=0;
 double mean() const {return .5*(left+right);}
 void step(double dt,const Polar &p,double speed,double alpha,double beta,double rate,double lo,double hi){
    const double tip=limit(.23*p.span*rate/(speed+12),.11)+.13*limit(beta,.5);
    auto evolve=[&](double &v,double a){
      const double over=a>=0?a-hi:lo-a;
      const double target=smooth((over/deg+2+v*1.6)/(p.delay+2));
      v+=(target-v)*(-std::expm1(-dt/(target>v?.105:.23)));
    };
    evolve(left,alpha+tip);evolve(right,alpha-tip);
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
 const double weight=smooth((std::fabs(a)-5*deg)/(13*deg));
 const double turn=attached+weight*(std::fmax(induced,.68*attached)-attached);
 const double mix=smooth((std::fabs(s)-.36)/.47);
 return std::fmax(.001,base)+(1-mix)*(turn+.13*sep)+mix*p.broadside*s*s+.32*side*side;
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
