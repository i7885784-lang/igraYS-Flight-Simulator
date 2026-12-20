// Local DNM coordinates sampled on the upper skin. Cosmetic approximations.
struct CartridgeBank {const char *id;double x,y,z,dx,dz;};
const CartridgeBank *GameBank() const {
 static const CartridgeBank banks[]={
  {"SU-27_FLANKER",.115,.435,-6.70,-.47,-.035},
  {"SU-30SM_CUSTOM",.115,.251,-6.50,-.40,.085},
  {"SU-34_FULLBACK",.115,.483,-7,-.26,.01},
  {"SU-47_BERKUT",1.45,.315,-4,-.38,.06},
  {"SU-57_FELON",1.70,.599,-4.2,-.73,-.06},
  {"MIG-29_FULCRUM",2.45,.331,-1,-.07,-.04}
 };
 for(auto &b:banks)if(!strcmp(b.id,GetIdentifier()))return &b;
 return nullptr;
}
double bankFlash[2]={-100,-100};
int bankCell[2]={-1,-1};
