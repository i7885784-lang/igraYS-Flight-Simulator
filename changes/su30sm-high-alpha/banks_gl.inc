if(!cabin && distance<85)if(auto b=p.GameBank()){
 glPushAttrib(GL_ENABLE_BIT|GL_CURRENT_BIT|GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
 glDisable(GL_LIGHTING);glDisable(GL_TEXTURE_2D);glDisable(GL_CULL_FACE);
 glEnable(GL_BLEND);glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
 glBegin(GL_QUADS);
 for(int side=0;side<2;side++){
  const int sign=side?1:-1;
  auto vertex=[&](double x,double z,double lift){
   V local(sign*(b->x+x),b->y+x*b->dx+z*b->dz+lift,b->z+z),out;
   a.GetAttitude().Mul(out,local);out+=pos;glVertex3dv(out);
  };
  auto rect=[&](double x,double z,double half,double depth,double lift){
   vertex(x-half,z-depth,lift);vertex(x+half,z-depth,lift);
   vertex(x+half,z+depth,lift);vertex(x-half,z+depth,lift);
  };
  glColor3ub(66,72,78);rect(0,0,.088,.251,0);
  for(int j=0;j<12;j++){
   const double x=(j%2-.5)*.078,z=(j/2-2.5)*.081;
   double age=now-p.bankFlash[side];
   double hot=j==p.bankCell[side] && age>=0 ? 1-fade(age/.26):0;
   glColor3d(.08+.92*hot,.09+.48*hot,.10);rect(x,z,.034,.035,.003);
   // Individual breakaway caps expose the spent cell.
   if(j>p.bankCell[side] || age<0){
    glColor3ub(127,136,141);rect(x,z,.029,.03,.005);
   }else if(hot>.01){
    const double gap=.029*fade(age/.055);
    glColor3ub(127,136,141);
    for(int dir:{-1,1})rect(x+dir*(.029+gap)*.5,z,(.029-gap)*.5,.03,.006);
    glColor4d(1,.62,.18,hot*.7);rect(x,z,.077,.081,.013);
   }
  }
 }
 glEnd();glPopAttrib();
}
