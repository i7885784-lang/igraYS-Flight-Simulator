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
    const double burn=YsBound(lifeRemain/210.,0.,1.);
    const double light=burn*burn*(3-2*burn);
    if(trail && trail->trailUsed>0){
        YsVec3 last=pos;
        double age=0;
        const double seed=trail->trailTime[trail->trailBegin]*17.;
        auto drift=[&](YsVec3 v,double t){
            const double phase=(cTime-t)*7+seed;
            v.AddX(t*(.67*sin(phase)+.29*sin(phase*2.7)));
            v.AddY(t*(.62+.54*cos(phase*.75)));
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
                            const double radius=(.22+1.55*t)*(.95+.16*sin(phase));
                            const double heat=exp(-19*t)*light;
                            const double a=(1-fabs(h))*(1-fabs(h))*(.46+.15*cos(phase*.42))*exp(-1.32*t)*(1-t/2.65);
                            glColor4d(.88+.12*heat,.89-.24*heat,.93-.68*heat,a);
                            const auto vertex=(e?v:last)+normal*(h*radius);
                            glVertex3dv(vertex);
                        }
                    }
                    glEnd();
                }
                if(end>.10 && end<1.8){
                    puff(v,1.9*end+.42,.88,.90,.94,.115*exp(-1.45*end));
                }
            }
            age=end;last=v;
        }
    }
    if(lifeRemain>YsTolerance){
        const double flicker=.94+.055*sin(48*cTime+lifeRemain*.12);
        // Alpha first so the sky cannot tint the hot core magenta.
        puff(pos,1.75*flicker,1,.43,.09,.38*light);
        puff(pos,.83*flicker,1,.56,.11,.95*light);
        for(int j=7;j>=1;--j){
            const double t=j/8.;
            auto p=pos-vec*(t*.019);
            p.AddY(.055*t*sin(55*cTime+j));
            puff(p,.35-.24*t,1,.86-.45*t,.36-.26*t,light*(1-t)*.92);
        }
        glBlendFunc(GL_SRC_ALPHA,GL_ONE);
        puff(pos,2.4*flicker,1,.39,.09,.12*light);
        puff(pos,.55,1,.69,.22,.85*light);
        puff(pos,.32,1,1,.84,light);
    }
    glPopAttrib();
    return;
}
