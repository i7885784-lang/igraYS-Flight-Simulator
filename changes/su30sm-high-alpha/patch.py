from pathlib import Path
import sys,hashlib
root=Path(sys.argv[1]);stage=Path(__file__).resolve().parent
def patch(rel,a,b):
 p=root/rel;s=p.read_text();assert s.count(a)==1,(rel,a[:80],s.count(a));s=s.replace(a,b);p.unlink();p.write_text(s)
def put(rel,s):
 p=root/rel
 if p.exists():p.unlink()
 p.write_text(s)
patch('YSFLIGHT/src/vehicle/fsairplaneproperty.h','#include "su30_nozzles.h"','#include "su30_nozzles.h"\n#include "su30_high_alpha.h"')
patch('YSFLIGHT/src/vehicle/fsairplaneproperty.h','double GetNozzleOpening() const { return staNozzleOpening; }','double GetNozzleOpening() const { return staNozzleOpening; }\n bool IsSu30HighAlphaMode() const { return su30HighAlphaMode; }\n void SetSu30HighAlphaMode(bool value) {su30HighAlphaMode=value;}')
patch('YSFLIGHT/src/vehicle/fsairplaneproperty.h','    Su30Nozzles::State su30Nozzles;','    bool su30HighAlphaMode=false, su30HaveAoaSample=false;\n    double su30PreviousAoa=0, su30AoaRate=0;\n    Su30Nozzles::State su30Nozzles;')
patch('YSFLIGHT/src/vehicle/fsairplaneproperty.cpp','su30Nozzles.reset();staNozzleOpening=','su30HighAlphaMode=false;su30HaveAoaSample=false;su30AoaRate=0;su30PreviousAoa=0;su30Nozzles.reset();staNozzleOpening=')
patch('YSFLIGHT/src/vehicle/fsairplaneproperty.cpp','\t\t\tstaDVPitch=(inputAOA-staAOA)*kPitch-staVPitch*bPitch;','''\t\t\tstaDVPitch=(inputAOA-staAOA)*kPitch-staVPitch*bPitch;
            if(su30HighAlphaMode && GameShowAngle()>0 && IsOnGround()!=YSTRUE &&
               ctlGControllerSwitch!=YSTRUE && ctlAOAControllerSwitch!=YSTRUE && ctlPitchControllerSwitch!=YSTRUE)
                staDVPitch=Su30HighAlpha::acceleration(staV,staAOA,staVPitch,YsBound(ctlElevator+ctlElvTrim,-1.0,1.0),staDVPitch,su30AoaRate,GameShowAngle()*YsPi/180);''')
patch('YSFLIGHT/src/vehicle/fsairplaneproperty.cpp',
      '                          YsBound(ctlElevator+ctlElvTrim,-1.0,1.0),ctlAileron,GetRudder(),staVPitch,staVRoll,staVYaw);',
      '                          (su30HighAlphaMode && IsOnGround()!=YSTRUE && ctlGControllerSwitch!=YSTRUE && ctlAOAControllerSwitch!=YSTRUE && ctlPitchControllerSwitch!=YSTRUE ? Su30HighAlpha::nozzlePitch(staV,staAOA,su30AoaRate,YsBound(ctlElevator+ctlElvTrim,-1.0,1.0),GameShowAngle()*YsPi/180) : YsBound(ctlElevator+ctlElvTrim,-1.0,1.0)),ctlAileron,GetRudder(),staVPitch,staVRoll,staVYaw);')
patch('YSFLIGHT/src/vehicle/fsairplaneproperty.cpp',
      '        su30Nozzles.update(dt,staThrottle,YSTRUE==ctlAb && staThrottle>.90,running,staV,staAOA,',
      '        su30AoaRate=su30HaveAoaSample?std::remainder(staAOA-su30PreviousAoa,2*YsPi)/dt:staVPitch;\n        su30PreviousAoa=staAOA;su30HaveAoaSample=true;\n        su30Nozzles.update(dt,staThrottle,YSTRUE==ctlAb && staThrottle>.90,running,staV,staAOA,')
patch('YSFLIGHT/src/core/fssimulation.cpp','                if(mainWindowViewmode==FSCOCKPITVIEW && rawKey==FSKEY_SPACE)continue;','''                if(rawKey==FSKEY_Y && FsGetKeyState(FSKEY_CTRL)!=YSTRUE && FsGetKeyState(FSKEY_SHIFT)!=YSTRUE && FsGetKeyState(FSKEY_ALT)!=YSTRUE && subMenu.GetSubMenu()==FSSUBMENU_NONE && GetPlayerAirplane() &&
                   GetPlayerAirplane()->Prop().GameShowAngle()>0)
                {
                    auto &p=GetPlayerAirplane()->Prop();
                    if(p.IsSu30HighAlphaMode() && fabs(p.GetAOA())>YsDegToRad(25.0))
                    {AddTimedMessage("Reduce AOA below 25 deg before re-engaging limiter");SetIgnoreThisKeyHolding(rawKey);continue;}
                    if(!p.IsSu30HighAlphaMode() && (p.IsOnGround()==YSTRUE || p.GetVelocity()>200.0))
                    {AddTimedMessage("Show mode: airborne below 720 km/h only");SetIgnoreThisKeyHolding(rawKey);continue;}
                    p.SetSu30HighAlphaMode(!p.IsSu30HighAlphaMode());
                    char modeText[128];
                    snprintf(modeText,sizeof(modeText),p.IsSu30HighAlphaMode()?"Y: Show mode | AOA %.0f deg":"Y: Normal mode | AOA %.0f deg",p.IsSu30HighAlphaMode()?p.GameShowAngle():p.GameNormalAngle());
                    AddTimedMessage(modeText);
                    printf("SU30_HIGH_ALPHA enabled=%d\\n",int(p.IsSu30HighAlphaMode()));fflush(stdout);
                    SetIgnoreThisKeyHolding(rawKey);continue;
                }
                if(mainWindowViewmode==FSCOCKPITVIEW && rawKey==FSKEY_SPACE)continue;''')
patch('YSFLIGHT/src/ui/fsrunloop.cpp','nozzle=%.6f tvLdeg=','aoaDeg=%.6f pitchRate=%.6f highAlpha=%d nozzle=%.6f tvLdeg=')
patch('YSFLIGHT/src/ui/fsrunloop.cpp','p.GetNozzleOpening(),p.GetSu30NozzleAngle(0)','p.GetAOA()*180.0/YsPi,([&](){YsAtt3 r;p.GetRotationSpeed(r);return r.p()*180.0/YsPi;})(),int(p.IsSu30HighAlphaMode()),p.GetNozzleOpening(),p.GetSu30NozzleAngle(0)')
put('YSFLIGHT/src/vehicle/su30_high_alpha.h',(stage/'su30_high_alpha.h').read_text())

patch('YSFLIGHT/src/vehicle/fsairplaneproperty.h',
 ' bool IsSu30HighAlphaMode() const { return su30HighAlphaMode; }',
 ' bool IsSu30HighAlphaMode() const { return su30HighAlphaMode; }\n bool IsSu30ManualAirborne() const {return manualGameInput && 0==strcmp(GetIdentifier(),"SU-30SM_CUSTOM") && IsOnGround()!=YSTRUE && ctlBankControllerSwitch!=YSTRUE && ctlPitchControllerSwitch!=YSTRUE && ctlGControllerSwitch!=YSTRUE && ctlAOAControllerSwitch!=YSTRUE;}')
patch('YSFLIGHT/src/vehicle/fsairplaneproperty.cpp',
 '\t\tstaDVRoll=(inputROLL-staVRoll)*kRoll;',
 """\t\tstaDVRoll=(inputROLL-staVRoll)*kRoll;
        if(manualGameInput && IsOnGround()!=YSTRUE)
        {
            // Neutral yaw input damps rotation without steering toward the velocity vector.
            staDVYaw=YsBound(chMaxInputSSA*GetRudderUserInput()*kYaw-staVYaw*chYawStabConst,-YsPi*2/3,YsPi*2/3);
        }
        """)
patch('YSFLIGHT/src/vehicle/fsairplaneproperty.cpp',
 ')),ctlAileron,GetRudder(),staVPitch,staVRoll,staVYaw);',
 ')),ctlAileron,(IsSu30ManualAirborne()?GetRudderUserInput():GetRudder()),staVPitch,staVRoll,staVYaw);')
patch('YSFLIGHT/src/ui/fsrunloop.cpp','pitchRate=%.6f highAlpha=%d','pitchRate=%.6f rollRate=%.6f yawRate=%.6f highAlpha=%d')
patch('YSFLIGHT/src/ui/fsrunloop.cpp', 'return r.p()*180.0/YsPi;})(),int(p.IsSu30HighAlphaMode())', 'return r.p()*180.0/YsPi;})(),([&](){YsAtt3 r;p.GetRotationSpeed(r);return r.b()*180.0/YsPi;})(),([&](){YsAtt3 r;p.GetRotationSpeed(r);return r.h()*180.0/YsPi;})(),int(p.IsSu30HighAlphaMode())')
print('Patched high-alpha manual control; no geometry/aircraft DAT changes')

vehicle='YSFLIGHT/src/vehicle/'
put(vehicle+'flight_effects.h',(stage/'flight_effects.h').read_text())
cpp=vehicle+'fsairplaneproperty.cpp'
put(cpp,'#include "flight_effects.h"\n'+(root/cpp).read_text())
anchor='drag=0.5*cd*staRho*vel*vel*chWingArea;'
patch(cpp,anchor,'''if(chIsJet==YSTRUE && chVMax>340.0)
    {
        const double sound=FsGetMachOne(staPosition.y()+staBaseElevation);
        if(sound>0.0)
        {
            cd+=chCdZero*FlightEffects::wave(vel/sound);
        }
    }
    '''+anchor)
anchor='YSBOOL FsAirplaneProperty::IsTrailingVapor(void) const\n{'
patch(cpp,anchor,anchor+'''
    if(chIsJet==YSTRUE && chClass==FSCL_AIRPLANE)
    {
        if(IsOnGround()==YSTRUE) return YSFALSE;
        const double sound=FsGetMachOne(staPosition.y()+staBaseElevation);
        return FlightEffects::trails(GetG(),0.5*staRho*staV*staV,
            sound>0 ? staV/sound : 0.0) ? YSTRUE : YSFALSE;
    }''')
patch('YSFLIGHT/src/core/fssimulation.cpp','DrawVapor(currentTime,0.5,4,','DrawVapor(currentTime,0.9,4,')
path='YSFLIGHT/src/core/fsexistence.cpp'
text=(root/path).read_text()
start=text.index('void FsAirplane::MakeVaporVertexArray')
end=text.index('drewPrevious=YSTRUE;',start)
block=text[start:end]
updated=block.replace('fakeRecord.smoke=1;', 'fakeRecord.vapor=1;')
updated=updated.replace('idx++; // Trick','if(t<=t0) return;\n        idx++;')
updated=updated.replace('alpha=(float)YsSqr((t-t0)/(t1-t0));',
    'alpha=(float)YsSqr(YsBound((tm0-t0)/(t1-t0),0.0,1.0));')
assert 'fakeRecord.vapor=1;' in updated and 'if(t<=t0)' in updated and 'YsBound((tm0' in updated
patch(path,block,updated)
anchor='staDVPitch=(inputAOA-staAOA)*kPitch-staVPitch*bPitch;'
patch(cpp,anchor,'''double demand=inputAOA;
            if(IsOnGround()!=YSTRUE && !su30HighAlphaMode)
            {
                if(const auto *feel=FlightEffects::profile(GetIdentifier()))
                {
                    const double scale=FlightEffects::envelope(*feel,staV/FsGetMachOne(staPosition.y()+staBaseElevation));
                    demand*=1+(scale-1)*FlightEffects::smooth(fabs(ctlElevator));
                    demand=YsBound(demand,chMinAOA,chMaxInputAOA*scale);
                }
            }
            staDVPitch=(demand-staAOA)*kPitch-staVPitch*bPitch;''')
anchor='\t}\n\telse if(staState==FSDEADSPIN)'
patch(cpp,anchor,'''        if(IsOnGround()!=YSTRUE)
        {
            if(const auto *feel=FlightEffects::profile(GetIdentifier()))
            {
                const double stall=YsGreater(staAOA-chMaxAOA,chMinAOA-staAOA);
                FlightEffects::response(*feel,chCleanWeight,chMaxFuelLoad,staFuelLoad,GetPayloadWeight(),
                    staV/FsGetMachOne(staPosition.y()+staBaseElevation),stall/(YsPi/12),
                    staAOA,kPitch,su30HighAlphaMode,staDVPitch,staDVRoll,staDVYaw);
            }
        }
'''+anchor)
# Apply the nozzle torque after the response scaling, exactly once.
text=(root/cpp).read_text()
start=text.index('        // Only the incremental nozzle moment;')
end=text.index('\n        }',start)+10
block=text[start:end]
patch(cpp,block,'')
anchor='\t}\n\telse if(staState==FSDEADSPIN)'
patch(cpp,anchor,block[:block.index('            const double mass=')]+'''            const auto &layout=FlightEffects::profile(GetIdentifier())->layout;
            const auto inertia=FlightEffects::balance(layout,chCleanWeight,chMaxFuelLoad,staFuelLoad,GetPayloadWeight());
            staDVPitch-=m[0]/inertia.pitch;
            staDVYaw-=m[1]/inertia.yaw;
            staDVRoll+=m[2]/inertia.roll;
        }
'''+anchor)

patch(vehicle+'fsairplaneproperty.h','bool IsSu30HighAlphaMode() const', '''private:
 bool manualGameInput=false;
 public:
 void SetManualGameInput(bool active)
 {
     manualGameInput=active && IsOnGround()!=YSTRUE && GameShowAngle()>0;
     if(manualGameInput) TurnOffSmartRudder();
 }
 bool HasManualGameInput() const { return manualGameInput; }
 double GameNormalAngle() const;
 double GameShowAngle() const;
 bool IsSu30HighAlphaMode() const''')
patch(cpp,'void FsAirplaneProperty::UpdateExternalMechanisms(double dt)', '''double FsAirplaneProperty::GameShowAngle() const
{
    const auto *p=FlightEffects::profile(GetIdentifier());
    return p ? p->showAngle : 0.0;
}
double FsAirplaneProperty::GameNormalAngle() const
{
    const auto *p=FlightEffects::profile(GetIdentifier());
    return p ? chMaxInputAOA*180/YsPi*FlightEffects::envelope(*p,staV/FsGetMachOne(staPosition.y()+staBaseElevation)) : 0.0;
}
void FsAirplaneProperty::UpdateExternalMechanisms(double dt)''')
sample='''        su30AoaRate=su30HaveAoaSample?std::remainder(staAOA-su30PreviousAoa,2*YsPi)/dt:staVPitch;
        su30PreviousAoa=staAOA;su30HaveAoaSample=true;'''
patch(cpp,sample,'')
patch(cpp,'    auto approach=[dt](double &value,double target,double rate)',sample+'''
    if(IsOnGround()==YSTRUE) su30HighAlphaMode=false;
    auto approach=[dt](double &value,double target,double rate)''')
patch(cpp,'\tstaAttitude.NoseUp(staVPitch*dt);','''    if(su30HighAlphaMode && dt>YsTolerance && IsOnGround()!=YSTRUE &&
       ctlGControllerSwitch!=YSTRUE && ctlAOAControllerSwitch!=YSTRUE && ctlPitchControllerSwitch!=YSTRUE)
    {
        const double ceiling=GameShowAngle()*YsPi/180;
        if(ceiling>0 && staVPitch>0)
        {
            // Reserve a small margin for travel direction changes between physics ticks.
            const double advance=FlightEffects::pitchStep(staVPitch*dt,staAOA,ceiling-YsPi/180);
            staVPitch=advance/dt;
        }
    }
    staAttitude.NoseUp(staVPitch*dt);''')
sim='YSFLIGHT/src/core/fssimulation.cpp'
anchor='airplane->Prop().Move(dt,aircraftCarrierList,*weather);'
patch(sim,anchor,'''airplane->Prop().SetManualGameInput(airplane==GetPlayerAirplane() &&
                airplane->netType==FSNET_LOCAL && airplane->GetAutopilot()==nullptr);
            '''+anchor)
patch(sim,'if(cfgPtr->autoCoordination==YSTRUE &&','''if(!airplane->Prop().HasManualGameInput() && cfgPtr->autoCoordination==YSTRUE &&''')
# GL1 game vapour, rendered in world space before cockpit overlays.
for hdr in ['wake.h','wake_gl.h']:
 put('YSFLIGHT/src/core/'+hdr,(stage/hdr).read_text())
patch('YSFLIGHT/src/core/fsapplyoption.cpp','FsSoundSetMasterSwitch(opt.sound);',
      'extern bool ffWakeSound;ffWakeSound=(opt.sound==YSTRUE);FsSoundSetMasterSwitch(opt.sound);')
patch('YSFLIGHT/src/core/fssimulation.h','void SimDrawAirplaneVaporSmoke(void) const;',
      'void SimDrawAirplaneVaporSmoke(const ActualViewMode &view) const;')
patch(sim,'SimDrawAirplaneVaporSmoke();','SimDrawAirplaneVaporSmoke(actualViewMode);')
patch(sim,'void FsSimulation::SimDrawAirplaneVaporSmoke(void) const', '''bool ffWakeSound=true;
#if defined(_WIN32) || defined(FF_WAKE_TEST)
namespace Wake {static bool draw(const FsAirplane &,double,const YsVec3 &,const YsVec3 &,bool,double);}
#endif
void FsSimulation::SimDrawAirplaneVaporSmoke(const ActualViewMode &view) const''')
anchor='seeker->DrawVapor(currentTime,0.9,4,cfgPtr->drawTransparentVapor);'
patch(sim,anchor,'''
#if defined(_WIN32) || defined(FF_WAKE_TEST)
            if(!Wake::draw(*seeker,currentTime,view.viewPoint,weather->GetWind(),
                 view.actualViewMode==FSCOCKPITVIEW && seeker==GetPlayerAirplane(),
                 weather->GetFog()==YSTRUE ? 1-weather->GetFogVisibility()/30000.0 : 0))
#endif
                '''+anchor)
put(sim,(root/sim).read_text()+'''
#if defined(_WIN32) || defined(FF_WAKE_TEST)
#include "wake_gl.h"
#endif
''')
# Procedural GL1 exhaust replaces only the six custom aircraft's old meshes.
for hdr in ['jet.h','jet_gl.h']:
 put('YSFLIGHT/src/core/'+hdr,(stage/hdr).read_text())
patch(vehicle+'fsairplaneproperty.h','double GetNozzleOpening() const', '''bool JetRunning(int i) const {
    return IsActive()==YSTRUE && staPowerLoss!=YSTRUE && GetFuelLeft()>0 &&
           (!su27Managed || (i==0?su27SpoolLeft:su27SpoolRight)>.08);
 }
 double JetElevator() const {return modelElevatorPose>=-1?modelElevatorPose:YsBound(ctlElevator+ctlElvTrim,-1.0,1.0);}
 double JetAileron() const {return modelAileronPose>=-1?modelAileronPose:ctlAileron;}
 double JetRudder() const {return modelRudderPose>=-1?modelRudderPose:GetRudder();}
 double GetNozzleOpening() const''')
anchor='  const double nozzleStep=YsBound(staNozzleOpening,0.0,1.0)*20.0;'
patch(cpp,anchor,'''#if defined(_WIN32) || defined(FF_WAKE_TEST)
  for(int id=110;id<=111;++id){vis.SetState(id,0);vis.SetShow(id,YSFALSE);}
#endif
'''+anchor)
anchor='   const bool dryExhaust=!plume'
patch(cpp,anchor,'''#if defined(_WIN32) || defined(FF_WAKE_TEST)
   for(int id=112;id<=113;++id){vis.SetState(id,0);vis.SetShow(id,YSFALSE);}
   const bool dryExhaust=false;
#else
'''+anchor)
anchor='   for(int c=114;c<=115;++c)'
patch(cpp,anchor,'#endif\n'+anchor)

# Main menu, shared by both Windows builds.
gui='YSFLIGHT/src/gui/fsmenu'
patch(gui+'.h','FsGuiDropList *languageChoice;', 'FsGuiDropList *languageChoice,*quickAir,*quickField;')
menu=(root/(gui+'.cpp')).read_text()
a=menu.index('missionsBtn=AddTextButton(MkId("straightTest")')
b=menu.index('controlsBtn=AddTextButton',a)
menu=menu[:a]+menu[b:]
a=menu.index('statusMsg=AddStaticText',menu.index('void FsGuiMainDialog::Make('))
menu=menu[:a]+'''const wchar_t *aircraft[]={L"Су-27",L"МиГ-29",L"Су-30СМ",L"Су-34",L"Су-47",L"Су-57"};
    quickAir=AddDropList(MkId("quickAir"),FSKEY_NULL,L"Самолёт",6,aircraft,6,11,11,YSTRUE);
    quickAir->Select(0);
    YsArray<const char *> maps;
    auto world=runLoop->GetWorld();
    for(int i=0; ; ++i){
        auto name=world->GetFieldTemplateName(i);
        if(!name)break;
        maps.Append(name);
    }
    AddStaticText(0,FSKEY_NULL,L"Карта",6,1,YSFALSE);
    quickField=AddDropList(MkId("quickField"),FSKEY_NULL,"",maps.GetN(),maps,8,21,24,YSFALSE);
    quickField->SelectByString("NORTH_KYUSYU",YSTRUE);
    missionsBtn=AddTextButton(MkId("quickFly"),FSKEY_NULL,FSGUI_PUSHBUTTON,L"Быстрый старт",YSTRUE);
    if(0==maps.GetN())missionsBtn->Disable();
    '''+menu[a:]
a=menu.index(' if(btn->GetIdent()==FindIdent("su27Preview")')
b=menu.index('    else if(btn==controlsBtn)',a)
menu=menu[:a]+'''    if(btn==missionsBtn)
    {
        static const char *types[]={"SU-27_FLANKER","MIG-29_FULCRUM","SU-30SM_CUSTOM",
                                    "SU-34_FULLBACK","SU-47_BERKUT","SU-57_FELON"};
        const int id=quickAir->GetSelection();
        auto world=runLoop->GetWorld();
        YsString field;
        if(id<0 || id>=6 || YSOK!=quickField->GetSelectedString(field))return;
        if(!runLoop->SavePendingFlightHistory())return;
        FsFlightConfig cfg;
        cfg.Load(FsGetConfigFile());
        FsNewFlightDialogInfo info;
        info.SetFromConfig(world,cfg);
        info.fieldName=field;
        info.playerAirInfo.typeName=types[id];
        info.playerAirInfo.weaponConfig.CleanUp();
        info.playerAirInfo.fuel=50;
        for(auto &wing:info.wingman)wing=YSFALSE;
        info.addComputerAircraft=YSFALSE;
        info.groupAirStart=info.groupFormation=info.groupMission=YSFALSE;
        info.customStart=YSTRUE;
        info.customStartHeight=1000.0;
        info.customStartPosition=YsOrigin();
        info.customStartHeading=0.0;
        YsString start;
        FsStartPosInfo spawn;
        YsAtt3 att;
        if(YSOK==world->GetFieldStartPositionName(start,field,0) &&
           YSOK==world->GetStartPositionInfo(spawn,field,start) &&
           YSOK==spawn.InterpretPosition(info.customStartPosition,att)){
            info.playerAirInfo.startPos=start;
            info.customStartHeading=-YsRadToDeg(att.h());
        }
        printf("QUICKFLIGHT %s %s\\n",types[id],field.Txt());
        info.flyImmediately=YSTRUE;
        canvas->Sim_CreateFlight_Create(info);
        return;
    }
'''+menu[b:]
patch(gui+'.h','*missionsBtn;','*quickFlyBtn;')
put(gui+'.cpp',menu.replace('missionsBtn','quickFlyBtn'))

# Flight 19. Keep audio, flight commands and the native roll law unchanged.
core='YSFLIGHT/src/core/'
gl='YSFLIGHT/src/graphics/gl/'
def before(path,anchor,code):
 patch(path,anchor,code+'\n'+anchor)
before(vehicle+'fsairplaneproperty.h','bool IsSu30HighAlphaMode() const',(stage/'cassette.inc').read_text())
before(cpp,'su30HighAlphaMode=false;su30HaveAoaSample=false;', 'bankFlash[0]=bankFlash[1]=-100;bankCell[0]=bankCell[1]=-1;')
patch(cpp,'chIdName.Set(av[1]);', 'chIdName.Set(av[1]); if(auto bank=GameBank())staFlare=chMaxNumFlare=2*bank->count;')
before(cpp,'missilePos=staMatrix*missilePos;', '''if(wpnType==FSWEAPON_FLARE && slot<0 && staFlare>0)
    if(auto bank=GameBank()){
        const int side=staFlare%2,sign=side?1:-1;
        const int j=bankCell[side]=spentCells(side);
        bankFlash[side]=ctime;
        double x=bank->column(j),z=bank->row(j);
        missilePos=bank->point(side,x,z,bank->count==10?.038:.017);
        if(bank->count!=10)flareVel.Set(sign*(bank->count==30?11:7)+sign*(j%3-1),27,-8);
        else flareVel.Set(sign*(14+2*(j%3)),16+2*(j%2),-22);
    }''')
before(core+'wake_gl.h','if(distance>6000)return true;', (stage/'banks_gl.inc').read_text())
path=gl+'fsweapongl.cpp'
before(path,'if(lifeRemain>YsTolerance || timeRemain>YsTolerance)',(stage/'flare_gl.inc').read_text())
# GL1 owns flare smoke, so skip the generic cloud particles on this build.
patch(core+'fsweapon.cpp','trail->AddToParticleManagerAsFlare(partMan,pos,cTime,includeCurrentPos);','return; // drawn by fsweapongl')
# Filter only the pilot's pitch spring and damping, preserving trim and travel.
before(cpp,'staDVPitch=(demand-staAOA)*kPitch-staVPitch*bPitch;', '''if(manualGameInput && !su30HighAlphaMode && !ctlPitchControllerSwitch &&
               !ctlAOAControllerSwitch && !ctlGControllerSwitch && IsOnGround()!=YSTRUE){
                const double inertia=YsBound((GetTotalWeight()-12000.)/22500.,0.,1.);
                const double loaded=FlightEffects::smooth((fabs(GetG()-1)-1.5)/5.);
                kPitch*=1.-.12*inertia-.05*loaded;
                bPitch*=1.08+.13*inertia+.09*loaded;
            }
            ''')
# More peripheral terrain at speed, without changing the user zoom setting.
before(sim,'prj.prjPlnDist*=(actualViewMode.viewMagFix*viewMagUser/1.8);','''if(playerPlane && (actualViewMode.actualViewMode==FSOUTSIDEPLAYERPLANE ||
               actualViewMode.actualViewMode==FSCOCKPITVIEW)){
        const auto &p=playerPlane->Prop();
        const double v=YsBound((p.GetVelocity()-95.)/260.,0.,1.);
        const double low=YsBound(1.-p.GetAGL()/450.,0.,1.);
        const double widen=v*v*(3.-2.*v)*(.085+.085*low*low);
        prj.prjPlnDist/=1.+widen*(actualViewMode.actualViewMode==FSCOCKPITVIEW?.53:1.);
    }''')
# Airframe-only buffet; bounded analytical motion at simulation time.
path=core+'fsexistence.cpp'
txt=(root/path).read_text()
i=txt.index('if(levelOfDetail',txt.index('void FsAirplane::Draw('))
j=txt.index('void FsAirplane::DrawShadow',i)
put(path,txt[:i]+'''auto pose=GetAttitude();
    if(prop.IsOnGround()!=YSTRUE && prop.IsActive()==YSTRUE){
        double m=prop.GetMach();
        double trans=YsBound(1.-fabs(m-.995)/.078,0.,1.);
        double g=YsBound((fabs(prop.GetG()-1.)-2.5)/5.,0.,1.);
        double separation=YsBound((fabs(prop.GetAOA())-.29)/.25,0.,1.);
        double a=YsBound(.34*trans*trans+g*g+.74*separation*separation,0.,1.)*
                 YsBound(prop.GetVelocity()/125.,0.,1.);
        pose.SetB(pose.b()+a*(.0028*sin(41*ctime)+.0013*sin(63*ctime)));
        pose.SetP(pose.p()+a*(.00085*sin(37*ctime)+.00044*sin(57*ctime)));
    }
    '''+txt[i:j].replace('GetAttitude(),drawFlag','pose,drawFlag')+txt[j:])
# Peripheral vision starts to narrow before the original extreme-G overlay.
path=gl+'fsblackoutgl.cpp'
patch(path,'plusGLimit=9.0','plusGLimit=4.0')
patch(path,'minusGLimit=-5.0','minusGLimit=-1.8')
patch(path,'//glEnable(GL_BLEND);','glPushAttrib(GL_COLOR_BUFFER_BIT|GL_ENABLE_BIT|GL_LIGHTING_BIT);glShadeModel(GL_SMOOTH);glEnable(GL_BLEND);')
patch(path,'//glBlendFunc','glBlendFunc')
patch(path,'//glDisable(GL_BLEND);','glPopAttrib();')
i0='alpha[0]=blackness*YsSqr((double)(1+ i   /5.0));'
i1='alpha[1]=blackness*YsSqr((double)(1+(i+1)/5.0));'
patch(path,i0+'''\n\t\t\t'''+i1,'''for(int k=0;k<2;k++){
                double edge=YsBound((i+k)*.4,0.,1.);
                double extra=YsGreater(0.,blackness-(r>0?.533333:.833333));
                alpha[k]=.56*blackness*edge*edge+extra*(1.+edge);
            }''')
patch(path,'FsDrawString(wid/2-20,hei/2,str,YsRed());','if(playerPlane->Prop().GetG()>9 || playerPlane->Prop().GetG()<-5) FsDrawString(wid/2-20,hei/2,str,YsRed());')
