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
