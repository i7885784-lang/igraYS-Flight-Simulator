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
    if(trail && smk!=FSSMKNULL){
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
        YsVec3 last=pos;
        double age=0;
        for(int j=trail->trailUsed-1;j>=0;--j){
            int k=(trail->trailBegin+j)%FsWeaponSmokeTrail::MAXNUMTRAIL;
            const double end=YsGreater(0.0,cTime-trail->trailTime[k]);
            if(end>3.1)break;
            const auto v=trail->trailPos[k];
            if(lifeRemain>YsTolerance || j+1<trail->trailUsed){
                int n=YsBound(1+int((v-last).GetLength()/(.55+age*2)),1,14);
                for(int l=1;l<=n;l++){
                    double f=double(l)/n,t=age+(end-age)*f;
                    auto p=last+(v-last)*f;
                    p.AddY(t*(.42+.16*sin(2.4*(cTime-t))));
                    double mix=YsSmaller(1.0,t*6);
                    puff(p,(.52+1.85*t)*(1+.12*sin(23*(cTime-t))),1-.19*mix,.65+.16*mix,.30+.50*mix,.42*exp(-1.35*t)*(1-t/3.1));
                }
            }
            age=end;last=v;
        }
    }
    if(lifeRemain>YsTolerance){
        glBlendFunc(GL_SRC_ALPHA,GL_ONE);
        double light=YsBound(lifeRemain/100.,0.,1.)*(.92+.08*sin(cTime*35+lifeRemain*.06));
        puff(pos,3.8,1,.28,.05,.22*light);
        puff(pos,1.42,1,.51,.09,.75*light);
        puff(pos,.62,1,.89,.54,light);
        puff(pos,.34,1,1,1,light);
        for(int j=1;j<=6;j++){
            auto p=pos-vec*(j*.004);
            puff(p,.42-.035*j,1,.58,.14,light*(7-j)*.12);
        }
    }
    glPopAttrib();
    return;
}
