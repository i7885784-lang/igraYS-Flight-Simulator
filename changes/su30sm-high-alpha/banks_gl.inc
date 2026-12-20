if(!cabin && distance<85)if(auto b=p.GameBank()){
 glPushAttrib(GL_ENABLE_BIT|GL_CURRENT_BIT|GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
 glDisable(GL_LIGHTING);glDisable(GL_TEXTURE_2D);glDisable(GL_CULL_FACE);
 glEnable(GL_BLEND);glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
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
