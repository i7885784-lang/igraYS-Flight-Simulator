// Included inside Wake after Frame and noise. The texture describes a
// line-of-sight integral across one shock cell, repeated along the jet.
static GLuint cellMap(bool veil){
 static GLuint maps[2]={};
 GLuint &name=maps[veil];
 if(name && glIsTexture(name))return name;
 glGenTextures(1,&name);
 glBindTexture(GL_TEXTURE_2D,name);
 unsigned char pixels[128*128*4];
 for(int y=0;y<128;++y)for(int x=0;x<128;++x){
  double u=(x+.5)/128.,v=fabs((y+.5)/64.-1),phase=6.2831853*u;
  double core=.5-.5*cos(phase),edge=.59+.075*cos(phase);
  double sum=0,hot=0;
  for(int z=0;z<24;z++){
   double r=sqrt(v*v+(z+.5)*(z+.5)/576.);
   double d=(r-edge)*10;
   // Alternating expansion and compression with a luminous shear layer.
   sum+=.34*exp(-3*r*r)+.68*exp(-d*d);
   double ray=(r-.55*fabs(2*u-1))*8;
   hot+=core*(.65*exp(-ray*ray)+.76*exp(-12*r*r));
  }
  double a=sum/15,b=hot/14;
  auto dst=pixels+4*(y*128+x);
  if(veil){
   // Airglow attenuates background colour before the additive highlights.
   // Preserve the soft rim on both light sky and saturated terrain.
   dst[0]=255*sat(.89+.24*b);
   dst[1]=255*sat(.29+.29*b+.04*cos(phase));
   dst[2]=255*sat(.27+.6*v+.12*cos(phase));
   dst[3]=255*sat(1.48*a+.48*b)*fade((1-v)*5);
   continue;
  }
  dst[0]=255*sat(a+b);dst[1]=255*sat(.44*a+.84*b);
  dst[2]=255*sat(.59*a+.35*b);dst[3]=255*fade((1-v)*5);
 }
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT);
 glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,128,128,0,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
 return name;
}
// A seamless strip of stretched, irregular gas filaments shared by all
// engines. Vary the radial mixing along the plume in the strip geometry.
static GLuint filamentMap(){
 static GLuint name=0;
 if(name && glIsTexture(name))return name;
 glGenTextures(1,&name);glBindTexture(GL_TEXTURE_2D,name);
 unsigned char pixels[256*64];
 for(int y=0;y<64;y++)for(int x=0;x<256;x++){
  double u=x/256.,v=(y+.5)/64.;
  auto cyclic=[&](double f,double g){
   return mix(noise((1+u)*f,g*v),noise(u*f,g*v),fade(u));
  };
  double flow=.57*cyclic(14,7)+.30*cyclic(31,13)+.13*cyclic(52,21);
  pixels[256*y+x]=255*fade((flow-.32)*2.05)*fade(5*(1-fabs(2*v-1)));
 }
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT);
 glTexImage2D(GL_TEXTURE_2D,0,GL_ALPHA,256,64,0,GL_ALPHA,GL_UNSIGNED_BYTE,pixels);
 return name;
}
static void engines(const Frame &f,const FsAirplaneProperty &p,Track &s,const V &eye,
                    double distance,double now,double dt,bool reset,bool cabin){
 int n=jetIndex(p.GetIdentifier());if(n<0)return;
 const auto &j=jet(n);
 const double command=sat(p.GetThrottle()),open=sat(p.GetNozzleOpening());
 const double mach=p.GetMach(),rho=FsGetAirDensity(f.p.y());
 for(int i=0;i<2;i++){
  const double goal=p.JetRunning(i) && p.GetAfterBurner()==YSTRUE ? 1:0;
  double target=p.JetRunning(i)?command:0;
  s.hotGas[i]=reset?target:approach(s.hotGas[i],target,dt,.37,.31);
  const double gas=s.hotGas[i];
  s.jetTravel[i]=reset?i*.83:advanceJet(s.jetTravel[i],dt,j,gas,mach,i);
  s.ignition[i]=reset?goal:approach(s.ignition[i],goal,dt,.31,.27);
 }
 if(cabin || distance>1150)return;
 glPushAttrib(GL_TEXTURE_BIT|GL_ENABLE_BIT|GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT|GL_CURRENT_BIT|GL_LIGHTING_BIT);
 glDisable(GL_LIGHTING);glDisable(GL_CULL_FACE);glDisable(GL_ALPHA_TEST);
 glDisable(GL_FOG);glEnable(GL_DEPTH_TEST);glDepthMask(GL_FALSE);
 glEnable(GL_BLEND);glBlendFunc(GL_SRC_ALPHA,GL_ONE);glShadeModel(GL_SMOOTH);
 auto point=[](const V &v){glVertex3d(v.x(),v.y(),v.z());};
 for(int i=0;i<2;i++){
  const double gas=s.hotGas[i];
  if(!p.JetRunning(i) && gas<.01)continue;
  glBlendFunc(GL_SRC_ALPHA,GL_ONE);
  const auto lip=FsExhaustProfile::Get(n,i,open);
  const double radius=j.radius*(lip.sx+lip.sy)*.5;
  V axis=-f.z;
  if(n==5){
   auto v=Su30Nozzles::direction(i,p.GetSu30NozzleAngle(i));
   axis=-(f.x*v[0]+f.y*v[1]+f.z*v[2]);
  }else if(n==4){
   YsAtt3 att;att.Set(YsDegToRad(-6*p.JetRudder()),YsDegToRad(-10*p.JetElevator()+(i?3:-3)*p.JetAileron()),0);
   V v;att.Mul(v,V(0,0,-1));axis=f.x*v.x()+f.y*v.y()+f.z*v.z();
  }
  V base=f.at((i?j.x1:j.x0)+j.radius*lip.dx,j.y+j.radius*lip.dy,j.pivot)+axis*(j.pivot-j.z-j.radius*lip.dz);
  const V view=unit(eye-base),right=unit(f.y^axis),up=unit(axis^right);
  const double t=now*(i?1.07:1)+i*4.92;
  const Burn b=burn(j,gas,mach,rho,open,s.ignition[i]);
  const double flicker=.96+.025*sin(34*t)+.015*sin(51*t);
  const double brightness=b.power*flicker*(1-fade((distance-800)/350));
  const double facing=axis*view;
  // Recessed flameholder glow, radial bands and scalloping at the lip.
  glDisable(GL_TEXTURE_2D);
  if(facing>0 && distance<800){
   const double glow=(brightness+.085*gas*gas)*fade(facing*4);
   const int count=distance<100?48:16;
   for(int ring=0;ring<5;ring++){
    glBegin(GL_QUAD_STRIP);
    for(int k=0;k<=count;k++){
     double a=k*6.283185307/count;
     V spoke=right*cos(a)+up*sin(a);
     for(int q=ring;q<=ring+1;q++){
      const double radii[]={0,.33,.51,.73,.92,1.04},light[]={.23,.86,.46,1,.52,0};
      double pulse=light[q]*(.9+.10*cos((n==3?10:12)*a)+.045*sin(5*a+18*t));
      glColor4d(1,.31+.36*pulse,.08+b.cool*.35,glow*pulse);
      point(base+spoke*(radius*radii[q])-axis*(radius*(1-radii[q])*.43));
     }
    }
    glEnd();
   }
  }
  // Faint moving mixing layer on dry power, most visible in dense air.
  // Alpha noise approximates heat haze on GL1 without framebuffer reads.
  if(distance<280 && gas>.005){
   V normal=unit(axis^view);
   glEnable(GL_TEXTURE_2D);glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
   glBindTexture(GL_TEXTURE_2D,filamentMap());
   glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
   double haze=gas*(.11+.23*sat(rho/1.225))*(1-.78*s.ignition[i])*
               (1-fade((distance-110)/170))*(1-.48*fade(mach/1.4));
   glBegin(GL_QUAD_STRIP);
   for(int k=0;k<=24;k++){
    double u=k/24.,v=u-.76*s.jetTravel[i];
    double r=radius*(1+u*(.65+j.fan)+.10*sin(v*19));
    V center=base+axis*(u*j.length*(.23+.6*gas))+normal*(u*radius*.18*sin(v*16));
    glColor4d(.72,.68,.65,haze*fade(u*15)*(1-fade(u)));
    glTexCoord2d(v*.52,0);point(center-normal*r);
    glTexCoord2d(v*.52,1);point(center+normal*r);
   }
   glEnd();
  }
  if(brightness<.005)continue;
  const double side=sqrt(sat(1-facing*facing));
  V width=side<.001?right:unit(axis^view);
  const V cross=unit(width^axis);
  const double travel=s.jetTravel[i];
  const double len=b.length*(.46+.54*fade(s.ignition[i]*1.6));
  // Shock cells stay anchored. Independent axial flow crosses them, leaving
  // the nozzle as a narrow hot core and dispersing into a cooler shear layer.
  glEnable(GL_TEXTURE_2D);glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
  const int steps=distance<140?48:20;
  struct Slice { V center;double width,pulse; } strip[49];
  for(int k=0;k<=steps;k++){
   double u=double(k)/steps, adv=u-travel;
   double pulse=.57*sin(13*adv)+.30*sin(23*adv+1.4)+.13*sin(42*adv);
   double r=radius*(1+((j.fan-1)*1.6+b.spread)*fade(u*2)+.04*cos(6.2831853*len*u/b.spacing)+.115*u*pulse);
   strip[k]={base+axis*(len*u)+width*(radius*u*u*.19*sin(18*adv))+cross*(radius*u*u*.15*pulse),r,pulse};
  }
  for(int layer=-1;layer<(distance<260?4:2);layer++){
   bool jets=layer>=2;
   glBindTexture(GL_TEXTURE_2D,jets?filamentMap():cellMap(layer<0));
   glBlendFunc(GL_SRC_ALPHA,layer<0?GL_ONE_MINUS_SRC_ALPHA:GL_ONE);
   glBegin(GL_QUAD_STRIP);
   for(int k=0;k<=steps;k++){
    const auto &slice=strip[k];
    double u=double(k)/steps,phase=len*u/b.spacing;
    double r=slice.width*(layer==1?j.core:1.30);
    double alpha=brightness*j.contrast*(.28+.72*side)*(1-fade((u-.08)/.92));
    double tex=phase;
    if(jets){
     bool outer=layer==3;
     r=slice.width*(outer?1.09+.66*u:j.core);
     double drift=outer?.79:1.06;
     tex=(u-drift*travel)*.5+(outer?.37:0);
     alpha*=fade(u*15)*(.78+.36*slice.pulse);
     if(outer)glColor4d(.88,.37,.31+.57*b.cool,alpha*.50);
     else glColor4d(1,.73,.32+.33*b.cool,alpha*.87);
    }else{
     alpha*=.84+.32*slice.pulse;
     if(layer<0)glColor4d(1,.94,.55+.45*b.cool,alpha*.99);
     else if(layer==1)glColor4d(1,.93,.33+.38*b.cool,alpha*.47);
     else glColor4d(1-.48*b.cool,.72,.52+.48*b.cool,alpha*.35);
    }
    glTexCoord2d(tex,0);point(slice.center-width*r);
    glTexCoord2d(tex,1);point(slice.center+width*r);
   }
   glEnd();
  }
  // Fade the line-of-sight halo as the nozzle turns away.
  if(facing>0){
   glBindTexture(GL_TEXTURE_2D,mistTexture());
   V h=unit(view^width);
   glColor4d(1,.36,.25+b.cool*.64,brightness*.42*fade(facing*2));
   glBegin(GL_QUADS);
   for(int k=0;k<4;k++){
    int u=(k==1||k==2),v=k>=2;glTexCoord2d(u,v);
    point(base+axis*.12+(width*(2*u-1)+h*(2*v-1))*(2.45*radius));
   }
   glEnd();
  }
 }
 glPopAttrib();
}
