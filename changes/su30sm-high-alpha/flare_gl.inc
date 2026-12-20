// Fixed-function GL. Use the same trail samples for hot gas and cooling puffs.
if(type==FSWEAPON_FLARE)
{
    if(!(drawFlag&FSVISUAL_DRAWTRANSPARENT))return;
    GLdouble m[16];glGetDoublev(GL_MODELVIEW_MATRIX,m);
    const YsVec3 right(m[0],m[4],m[8]),up(m[1],m[5],m[9]);
    glPushAttrib(GL_ENABLE_BIT|GL_COLOR_BUFFER_BIT|GL_CURRENT_BIT|GL_DEPTH_BUFFER_BIT|GL_LIGHTING_BIT);
    glDisable(GL_LIGHTING);glDisable(GL_TEXTURE_2D);glDisable(GL_CULL_FACE);
    glDisable(GL_FOG);glEnable(GL_BLEND);glDepthMask(GL_FALSE);glShadeModel(GL_SMOOTH);
    auto puff=[&](const YsVec3 &p,double radius,double r,double g,double b,double a){
        glBegin(GL_TRIANGLE_FAN);
        glColor4d(r,g,b,a);glVertex3dv(p);
        glColor4d(r,g,b,0);
        for(int j=0;j<=12;j++){
            const double t=YsPi*j/6;
            const auto v=p+(right*cos(t)+up*sin(t))*radius;
            glVertex3dv(v);
        }
        glEnd();
    };
    // The smoke enum is null in particle mode. This dedicated GL1 pass owns
    // both layers, so use the recorded path even in that mode.
    glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
    const bool samples=trail && trail->trailUsed>0;
    const double origin=samples?trail->trailTime[trail->trailBegin]:cTime;
    const double elapsed=YsGreater(0.,cTime-origin);
    const double seed=origin*17.;
    const double burn=YsBound(lifeRemain/245.,0.,1.);
    const double ignite=.28+.72*YsBound(elapsed/.13,0.,1.);
    const double light=burn*burn*(3-2*burn)*ignite;
    if(trail && trail->trailUsed>0){
        YsVec3 last=pos;
        double age=0;

        auto drift=[&](YsVec3 v,double t){
            const double phase=(cTime-t)*7+seed;
            v.AddX(t*(1.13*sin(phase)+.39*sin(phase*2.7)));
            v.AddY(t*(.87+.61*cos(phase*.75)));
            return v;
        };
        for(int j=trail->trailUsed-1;j>=0;--j){
            int k=(trail->trailBegin+j)%FsWeaponSmokeTrail::MAXNUMTRAIL;
            const double end=YsGreater(0.0,cTime-trail->trailTime[k]);
            if(end>2.65)break;
            const auto v=drift(trail->trailPos[k],end);
            if(end>age && (lifeRemain>YsTolerance || j+1<trail->trailUsed)){
                const auto delta=v-last;
                const double x=delta*right,y=delta*up;
                const double span=sqrt(x*x+y*y);
                if(span>.001){
                    const auto normal=(up*x-right*y)/span;
                    // Soft continuous ribbon. Older segments expand, break up
                    // and drift, rather than forming a string of round sprites.
                    glBegin(GL_TRIANGLE_STRIP);
                    for(int l=0;l<=4;l++){
                        const double h=(l-2)*.5;
                        for(int e=0;e<2;e++){
                            const double t=e?end:age,phase=(cTime-t)*23+seed;
                            const double start=YsBound((elapsed-t)/.22,0.,1.);
                            const double radius=(.28+2.18*t)*(.94+.22*sin(phase))*(.36+.64*start);
                            const double heat=exp(-19*t)*light;
                            const double a=(1-fabs(h))*(1-fabs(h))*start*(.40+.16*cos(phase*.42))*exp(-1.14*t)*(1-t/2.65);
                            glColor4d(.88+.12*heat,.89-.24*heat,.93-.68*heat,a);
                            const auto vertex=(e?v:last)+normal*(h*radius);
                            glVertex3dv(vertex);
                        }
                    }
                    glEnd();
                }
                if(end>.10 && end<1.8){
                    const double opacity=.12*exp(-1.35*end)*YsBound((elapsed-end)/.25,0.,1.);
                    puff(v,2.1*end+.34,.88,.90,.94,opacity);
                }
            }
            age=end;last=v;
        }
    }
    if(lifeRemain>YsTolerance){
        const double flicker=.88+.09*sin(37*cTime+seed)+.05*cos(51*cTime-seed);
        const double scale=flicker*(.80+.42*exp(-elapsed*1.6))*(.94+.08*cos(seed));
        // A narrow tapered flame along the last part of the actual path.
        // Keep the first flash at the outlet, never draw backwards through the skin.
        const double span=YsSmaller(elapsed,.016);
        for(int j=10;j>=0;--j){
            double t=j*.095;
            auto p=pos-vec*(span*t);
            p.AddY(.085*t*sin(41*cTime+seed+8*t));
            p.AddX(.061*t*cos(36*cTime+seed+6*t));
            puff(p,(.44-.32*t)*scale,1,.95-.55*t,.72-.65*t,light*(1-t*t));
        }
        // Short-lived incandescent specks detach from the flame and cool.
        if(elapsed>.04){
            glBegin(GL_LINES);
            for(int j=0;j<9;++j){
                const double t=fmod(elapsed*(3.8+j*.07)+j*.618,1.);
                const double phi=seed+2.4*j;
                const auto spread=YsVec3(cos(phi),sin(phi),.15)*(.23+.04*j);
                const auto step=spread-vec*.014;
                auto p=pos+step*t;
                glColor4d(1,.86-.40*t,.25,light*(1-t)*.89);glVertex3dv(p);
                p+=step*(.12+.05*t);
                glColor4d(1,.33,.06,0);glVertex3dv(p);
            }
            glEnd();
        }
        puff(pos,.94*scale,1,.53,.14,.56*light);
        glBlendFunc(GL_SRC_ALPHA,GL_ONE);
        puff(pos,1.9*scale,1,.46,.12,.105*light);
        puff(pos,.47*scale,1,.79,.43,.84*light);
        puff(pos,.22*scale,1,1,.92,light);
    }
    glPopAttrib();
    return;
}
