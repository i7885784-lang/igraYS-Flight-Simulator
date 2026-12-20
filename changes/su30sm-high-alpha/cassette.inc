// Display banks fitted to upper DNM skin. Local +Z points forward.
// One coordinate transform for the housing, cell caps and ejection point.
struct CartridgeBank {
 const char *id;double x,y,z,dx,dz;int count;
 bool center(int j) const {return count==48 && j>=42;}
 double pitch() const {return count==30?.039:.064;}
 double column(int j) const {
  if(count==10)return (j%2-.5)*.078;
  if(center(j))return .060-x;
  return (j%3-1)*pitch();
 }
 double row(int j) const {
  if(count==10)return (j/2-2)*.086;
  if(center(j))return (j-44.5)*.061;
  return (j/3-(count==30?4.5:6.5))*pitch();
 }
 YsVec3 point(int side,double u,double v,double lift) const {
  if(count==48 && x+u<.2)
   return YsVec3((side?1:-1)*(x+u),.452-.21*(x+u)+lift,z+v);
  return YsVec3((side?1:-1)*(x+u),y+dx*u+dz*v+lift,z+v);
 }
};
const CartridgeBank *GameBank() const {
 static const CartridgeBank banks[]={
  {"SU-27_FLANKER",.483,.262,-6.70,-.01,.056,48},
  {"SU-30SM_CUSTOM",.115,.237,-6.50,-.419,.078,10},
  {"SU-34_FULLBACK",.115,.482,-7,-.301,.008,10},
  {"SU-47_BERKUT",1.45,.303,-4,-.379,.057,10},
  {"SU-57_FELON",1.70,.597,-4.2,-.736,-.034,10},
  {"MIG-29_FULCRUM",1.80,.455,-1.92,0,.028,30}
 };
 for(auto &b:banks)if(!strcmp(b.id,GetIdentifier()))return &b;
 return nullptr;
}
// Show equipment can replenish in whole sets.
int spentCells(int side) const {
 const int n=GameBank()->count;
 const int remain=staFlare>0 ? (staFlare-1)%(2*n)+1:0;
 return n-(remain+side)/2;
}
double bankFlash[2]={-100,-100};
int bankCell[2]={-1,-1};
