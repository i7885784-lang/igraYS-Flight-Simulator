// Display banks fitted to upper DNM skin. Local +Z points forward.
// One coordinate transform for the housing, cell caps and ejection point.
struct CartridgeBank {
 const char *id;double x,y,z,dx,dz;
 YsVec3 point(int side,double u,double v,double lift) const {
  return YsVec3((side?1:-1)*(x+u),y+dx*u+dz*v+lift,z+v);
 }
 static double column(int j){return (j%2-.5)*.078;}
 static double row(int j){return (j/2-2)*.086;}
};
const CartridgeBank *GameBank() const {
 static const CartridgeBank banks[]={
  {"SU-27_FLANKER",.115,.424,-6.70,-.55,-.032},
  {"SU-30SM_CUSTOM",.115,.237,-6.50,-.419,.078},
  {"SU-34_FULLBACK",.115,.482,-7,-.301,.008},
  {"SU-47_BERKUT",1.45,.303,-4,-.379,.057},
  {"SU-57_FELON",1.70,.597,-4.2,-.736,-.034},
  {"MIG-29_FULCRUM",2.45,.327,-1,-.088,-.033}
 };
 for(auto &b:banks)if(!strcmp(b.id,GetIdentifier()))return &b;
 return nullptr;
}
// Show equipment can replenish in groups of twenty.
int spentCells(int side) const {
 const int remain=staFlare>0 ? (staFlare-1)%20+1:0;
 return 10-(remain+side)/2;
}
double bankFlash[2]={-100,-100};
int bankCell[2]={-1,-1};
