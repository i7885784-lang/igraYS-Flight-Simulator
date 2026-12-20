if(!cabin && distance<85)if(auto b=p.GameBank()){
 glPushAttrib(GL_POLYGON_BIT|GL_ENABLE_BIT|GL_CURRENT_BIT|GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
 glDisable(GL_LIGHTING);glDisable(GL_TEXTURE_2D);glDisable(GL_CULL_FACE);
 glEnable(GL_BLEND);glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
 // At long camera distances millimetre layers quantize to the same depth.
 // Paint the insert in order, testing against the airframe, not earlier decals.
 if(b->count!=10){
  glEnable(GL_DEPTH_TEST);glDepthFunc(GL_LEQUAL);glDepthMask(GL_FALSE);
  glEnable(GL_POLYGON_OFFSET_FILL);glPolygonOffset(-.5f,-2.f);
 }
 glBegin(GL_QUADS);
 for(int side=0;side<2;side++){
  auto vertex=[&](double x,double z,double lift){
   V out;
   a.GetAttitude().Mul(out,b->point(side,x,z,lift));out+=pos;glVertex3dv(out);
  };
  auto rect=[&](double x,double z,double half,double depth,double lift){
   vertex(x-half,z-depth,lift);vertex(x+half,z-depth,lift);
   vertex(x+half,z+depth,lift);vertex(x-half,z+depth,lift);
  };
  // Four tapered walls between two rectangles. The skirt intersects the skin.
  auto bevel=[&](double x,double z,double w,double h,double y,double inset,double top){
   for(int sign=-1;sign<=1;sign+=2){
    vertex(x-w,z+sign*h,y);vertex(x+w,z+sign*h,y);
    vertex(x+w-inset,z+sign*(h-inset),top);vertex(x-w+inset,z+sign*(h-inset),top);
    vertex(x+sign*w,z-h,y);vertex(x+sign*w,z+h,y);
    vertex(x+sign*(w-inset),z+h-inset,top);vertex(x+sign*(w-inset),z-h+inset,top);
   }
  };
  if(b->count!=10){
   // Model approximations. Su-27 has 14 triples per side plus four
   // central triples. MiG-29 pairs two 30-round dorsal fairings.
   const bool mig=b->count==30;
   const double w=mig?.072:.111,h=mig?.215:.465;
   if(mig){
    glColor3ub(88,110,123);bevel(0,0,.103,.313,-.157,.025,-.009);
    // Sloping forward nose of the fin-root fairing.
    glColor3ub(119,139,147);
    for(int k=-1;k<=1;k+=2){
     vertex(k*.078,.288,-.009);vertex(k*.044,.78,-.127);
     vertex(k*.061,.78,-.166);vertex(k*.103,.288,-.16);
    }
    vertex(-.078,.288,-.009);vertex(.078,.288,-.009);
    vertex(.044,.78,-.127);vertex(-.044,.78,-.127);
    glColor3ub(129,146,153);bevel(0,0,.078,.288,-.009,.005,.003);
    rect(0,0,.073,.283,.003);
   }
   for(int group=0;group<(mig?1:2);group++){
    double cx=group?b->column(42):0,hw=group?.037:w,hh=group?.199:h;
    glColor3ub(42,52,61);bevel(cx,0,hw+.005,hh+.005,-.022,.005,.005);
    glColor3ub(142,154,158);rect(cx,0,hw,hh,.005);
    glColor3ub(77,90,98);rect(cx,0,hw-.005,hh-.006,.006);
    if(distance<18)for(int k=-1;k<=1;k+=2)for(int l=-1;l<=1;l+=2){
     glColor3ub(44,55,61);rect(cx+k*(hw-.007),l*(hh-.008),.003,.003,.008);
    }
   }
   const int used=p.spentCells(side);
   for(int j=0;j<b->count;j++){
    const double x=b->column(j),z=b->row(j),r=mig?.016:.027;
    const double age=now-p.bankFlash[side];
    const double heat=j==p.bankCell[side] && age>=0 && j<used?1-fade(age/.24):0;
    if(distance>32){
     if(j<used)glColor3ub(24,30,34);else glColor3ub(147,154,151);
     rect(x,z,r*.8,r*.8,.009);continue;
    }
    // Concentric lips, recessed empty tube and individual sealed faces.
    static const double c[]={1,.866,.5,0,-.5,-.866,-1,-.866,-.5,0,.5,.866,1,.866,.5,0};
    for(int i=0;i<12;i++){
     auto edge=[&](int k,double scale,double y){
      vertex(x+r*scale*c[k],z+r*scale*c[k+3],y);
     };
     if(i<6)glColor3ub(179,185,182);else glColor3ub(106,118,123);
     edge(i,1,.012);edge(i+1,1,.012);edge(i+1,.82,.012);edge(i,.82,.012);
     glColor3ub(43,49,53);
     edge(i,.82,.012);edge(i+1,.82,.012);edge(i+1,.72,.007);edge(i,.72,.007);
     if(j<used)glColor3d(.045+.95*heat,.061+.42*heat,.07+.08*heat);
     else glColor3ub(154,157,146);
     edge(i,.72,.007);edge(i+1,.72,.007);edge(i+1,0,.007);edge(i,0,.007);
    }
   }
   continue;
  }
  glColor3ub(51,58,66);bevel(0,0,.099,.242,-.053,.009,.010);
  glColor3ub(142,150,152);bevel(0,0,.090,.233,.010,.005,.015);
  glColor3ub(76,85,91);rect(0,0,.085,.228,.015);
  const int used=p.spentCells(side);
  for(int j=0;j<10;j++){
   const double x=b->column(j),z=b->row(j);
   const double age=now-p.bankFlash[side];
   const bool active=j==p.bankCell[side] && age>=0 && age<.35 && j<used;
   double hot=active ? 1-fade(age/.27):0;
   // Recessed rim and dark tube. Closed cells carry a split cover.
   glColor3d(.065+.9*hot,.076+.38*hot,.092);rect(x,z,.036,.038,.016);
   glColor3ub(115,124,128);bevel(x,z,.036,.038,.016,.005,.022);
   glColor3ub(42,48,55);bevel(x,z,.031,.033,.022,.005,.017);
   if(j>=used || active){
    double t=active?fade(age/.075):0;
    for(int dir=-1;dir<=1;dir+=2){
     double hinge=x+.03*dir,tip=hinge-dir*.0285*cos(t*1.52);
     double lift=.023+.0285*sin(t*1.52);
     if(dir>0)glColor3ub(156,161,158);else glColor3ub(129,137,139);
     vertex(hinge,z-.031,.023);vertex(hinge,z+.031,.023);
     vertex(tip,z+.031,lift);vertex(tip,z-.031,lift);
    }
    if(!active){glColor3ub(206,166,86);rect(x,z+.022,.024,.002,.024);}
   }
   if(active){
    glColor4d(1,.42,.08,hot*.55);rect(x,z,.055,.062,.025);
    glColor4d(1,.87,.49,hot);rect(x,z,.024,.025,.027);
   }
  }
 }
 glEnd();glPopAttrib();
}
