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
patch('YSFLIGHT/src/vehicle/fsairplaneproperty.h','    Su30Nozzles::State su30Nozzles;','    double gameRollDamping=-1; bool su30HighAlphaMode=false, su30HaveAoaSample=false;\n    double su30PreviousAoa=0, su30AoaRate=0;\n    Su30Nozzles::State su30Nozzles;')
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
        double rollDecay=kRoll;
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
                const double rollGain=FlightEffects::response(*feel,chCleanWeight,chMaxFuelLoad,staFuelLoad,GetPayloadWeight(),
                    staV/FsGetMachOne(staPosition.y()+staBaseElevation),stall/(YsPi/12),
                    staAOA,kPitch,su30HighAlphaMode,staDVPitch,staDVRoll,staDVYaw,
                    0.5*staRho*staV*staV,GetG(),staVPitch,staVRoll,inputROLL);
                if(manualGameInput && ctlBankControllerSwitch!=YSTRUE)gameRollDamping=rollDecay*rollGain;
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
patch(gui+'.h','FsGuiDropList *languageChoice;', 'FsGuiDropList *languageChoice,*quickAir,*quickField,*quickFuel,*quickRoute;')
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
    quickField->SelectByString("CEDAR_BAY",YSTRUE);
    const wchar_t *fuels[]={L"20%",L"50%",L"100%"};
    quickFuel=AddDropList(MkId("quickFuel"),FSKEY_NULL,L"Топливо",3,fuels,3,6,6,YSTRUE);
    quickFuel->Select(1);
    const wchar_t *routes[]={L"Аэродром",L"Ущелье",L"Перевал"};
    quickRoute=AddDropList(MkId("quickRoute"),FSKEY_NULL,L"В бухте",3,routes,3,11,11,YSFALSE);
    quickRoute->Select(0);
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
        const int fuel=quickFuel->GetSelection();
        info.playerAirInfo.fuel=(fuel==0?20:fuel==2?100:50);
        for(auto &wing:info.wingman)wing=YSFALSE;
        info.addComputerAircraft=YSFALSE;
        info.groupAirStart=info.groupFormation=info.groupMission=YSFALSE;
        info.customStart=YSTRUE;
        info.customStartHeight=(0==strcmp(field.Txt(),"CEDAR_BAY")?185.0:1000.0);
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
        if(0==strcmp(field.Txt(),"CEDAR_BAY") && quickRoute->GetSelection()>0){
            const bool pass=(quickRoute->GetSelection()==2);
            info.customStartPosition.Set(pass?-6500.:0.,0.,pass?-3000.:5800.);
            info.customStartHeight=pass?360.:180.;
            info.customStartHeading=0.;
        }
        printf("QUICKFLIGHT %s %s\\n",types[id],field.Txt());
        info.flyImmediately=YSTRUE;
        canvas->Sim_CreateFlight_Create(info);
        return;
    }
'''+menu[b:]
patch(gui+'.h','*missionsBtn;','*quickFlyBtn;')
put(gui+'.cpp',menu.replace('missionsBtn','quickFlyBtn'))

# Optional cameras. Keep flight controls, existing view cycle and sound independent.
patch('YSFLIGHT/src/core/fssimulation.h','FSVIEWMODE mainWindowViewmode;','''FSVIEWMODE mainWindowViewmode;
    int scenicView=0;
    YsVec3 scenicEye;
    double scenicLens=1.0;''')
patch(sim,'viewMagUser=1.0;', 'scenicView=0;viewMagUser=1.0;')
patch(sim,'if(rawKey==FSKEY_F9 && FsGetKeyState(FSKEY_CTRL)==YSTRUE',r'''if((rawKey==FSKEY_F2 || rawKey==FSKEY_F3 || rawKey==FSKEY_F4) &&
                   YSTRUE==FsGetKeyState(FSKEY_SHIFT) && YSTRUE!=FsGetKeyState(FSKEY_CTRL) &&
                   YSTRUE!=FsGetKeyState(FSKEY_ALT) && subMenu.GetSubMenu()==FSSUBMENU_NONE && GetPlayerAirplane())
                {
                    auto plane=GetPlayerAirplane();
                    YsVec3 v;
                    plane->Prop().GetVelocity(v);
                    YsVec3 f(v.x(),0,v.z());
                    if(f.GetSquareLength()<25.)f.Set(-sin(plane->GetAttitude().h()),0,cos(plane->GetAttitude().h()));
                    f.Normalize();
                    const YsVec3 right(f.z(),0,-f.x());
                    scenicView=rawKey==FSKEY_F2?1:(rawKey==FSKEY_F3?2:3);
                    mainWindowViewmode=FSOUTSIDEPLAYERPLANE;
                    // Re-pressing the key sets a fresh mark ahead of the aircraft.
                    scenicEye=plane->GetPosition()+v*3.0+right*62.0;
                    const double ground=GetFieldElevation(scenicEye.x(),scenicEye.z());
                    double h=YsGreater(0.,scenicEye.y()-ground);
                    scenicEye.SetY(ground+(scenicView==3?4.5:YsGreater(5.,h-14.)));
                    scenicLens=scenicView==3?YsBound(sqrt(h*h+3844.)*.063,4.,35.):4.;
                    printf("SCENIC_VIEW %d\n",scenicView);fflush(stdout);
                    SetIgnoreThisKeyHolding(rawKey);
                    continue;
                }
                if(rawKey==FSKEY_F9 && FsGetKeyState(FSKEY_CTRL)==YSTRUE''')
patch(sim,'case FSBTF_COCKPITVIEW:\n\t\t{\n\t\t\tconst auto previousViewMode=', '''case FSBTF_COCKPITVIEW:
        {
            scenicView=0;
            const auto previousViewMode=''')
patch(sim,'case FSBTF_OUTSIDEPLAYERVIEW:\n\t\tif(GetPlayerAirplane()!=NULL)', '''case FSBTF_OUTSIDEPLAYERVIEW:
        if(scenicView && mainWindowViewmode==FSOUTSIDEPLAYERPLANE){scenicView=0;break;}
        scenicView=0;
        if(GetPlayerAirplane()!=NULL)''')
patch(sim,'if(auto show=FsGetAirshow(this))if(show->orbit)', '''if(scenicView && mainWindowViewmode==mode && playerPlane==GetPlayerAirplane()){
                const YsVec3 target=playerPlane->GetPosition();
                YsVec3 eye=scenicEye;
                double lens=scenicLens;
                if(scenicView==1){
                    // Follow the velocity, keeping the horizon steady through a roll.
                    YsVec3 v;
                    playerPlane->Prop().GetVelocity(v);
                    if(v.GetSquareLength()<25.)v=playerPlane->GetAttitude().GetForwardVector();
                    v.Normalize();
                    YsVec3 right(v.z(),0,-v.x());
                    if(right.GetSquareLength()<1e-6)right.Set(1,0,0);
                    right.Normalize();
                    eye=target-v*33.0+right*8.0+YsVec3(0,5.2,0);
                    eye.SetY(YsGreater(eye.y(),GetFieldElevation(eye.x(),eye.z())+2.5));
                    lens=2.15;
                }
                const auto ray=target-eye;
                if(ray.GetSquareLength()>1.){
                    actualViewMode.viewPoint=eye;
                    actualViewMode.viewAttitude.SetForwardVector(ray);
                    actualViewMode.viewTargetDist=ray.GetLength();
                    actualViewMode.viewMagFix=lens/YsGreater(.01,viewMagUser);
                    break;
                }
            }
            if(auto show=FsGetAirshow(this))if(show->orbit)''')

patch(cpp,'void FsAirplaneProperty::CalculateRotationalAcceleration(void)\n{','void FsAirplaneProperty::CalculateRotationalAcceleration(void)\n{\n    gameRollDamping=-1;')
patch(cpp,'staDVRoll+=effectiveness*chRollManConst*','rollDecay+=effectiveness*chRollManConst;\n                staDVRoll+=effectiveness*chRollManConst*')
patch(cpp,'staVRoll=staVRoll+staDVRoll*dt;', '''double rollTravel;
    if(gameRollDamping>=0)
        rollTravel=FlightEffects::advanceRoll(staVRoll,staDVRoll,gameRollDamping,dt);
    else {
        staVRoll+=staDVRoll*dt;
        rollTravel=staVRoll*dt;
    }''')
patch(cpp,'staAttitude.SetB(staAttitude.b()+staVRoll*dt);','staAttitude.SetB(staAttitude.b()+rollTravel);')

# Pilot head is a camera-only effect. Integrate once per physics step and
# share the local offset with cockpit instruments, including at low FPS.
put('YSFLIGHT/src/core/pilot_view.h',(stage/'pilot_view.h').read_text())
patch('YSFLIGHT/src/core/fssimulation.h','#define FSSIMULATION_IS_INCLUDED','#define FSSIMULATION_IS_INCLUDED\n#include "pilot_view.h"')
patch('YSFLIGHT/src/core/fssimulation.h','int scenicView=0;', '''int scenicView=0;
    PilotView::Head pilotHead;
    bool pilotMotion=true;
    const FsAirplane *pilotOwner=nullptr;''')
patch(sim,'scenicView=0;viewMagUser=1.0;','scenicView=0;pilotHead=PilotView::Head();pilotOwner=nullptr;viewMagUser=1.0;')
patch(sim,'SimMove(dt);','''SimMove(dt);
            const auto pilot=GetPlayerAirplane();
            if(pilotOwner!=pilot){
                pilotOwner=pilot;
                pilotHead=PilotView::Head();
            }
            if(pilotMotion && pilot && mainWindowViewmode==FSCOCKPITVIEW && pilot->Prop().IsActive()==YSTRUE){
                const auto &p=pilot->Prop();
                YsVec3 a;
                p.GetAcceleration(a);
                a.SetY(a.y()+FsGravityConst);
                pilot->GetAttitude().MulInverse(a,a);
                YsAtt3 rates;
                p.GetRotationSpeed(rates);
                const bool ground=(p.IsOnGround()==YSTRUE);
                pilotHead.step(dt,a.x()/FsGravityConst,ground?1.:a.y()/FsGravityConst,a.z()/FsGravityConst,
                               ground?0.:rates.b(),ground?0.:rates.p());
            }else pilotHead=PilotView::Head();''')
patch(sim,'if((rawKey==FSKEY_F2 || rawKey==FSKEY_F3 || rawKey==FSKEY_F4) &&',r'''if(rawKey==FSKEY_F1 && YSTRUE==FsGetKeyState(FSKEY_SHIFT) &&
                   YSTRUE!=FsGetKeyState(FSKEY_CTRL) && YSTRUE!=FsGetKeyState(FSKEY_ALT) &&
                   subMenu.GetSubMenu()==FSSUBMENU_NONE && GetPlayerAirplane()){
                    if(mainWindowViewmode!=FSCOCKPITVIEW){
                        scenicView=0;
                        mainWindowViewmode=FSCOCKPITVIEW;
                        viewMagUser=GetPlayerAirplane()->Prop().GetDefaultZoom();
                        pilotMotion=true;
                    }else pilotMotion=!pilotMotion;
                    pilotHead=PilotView::Head();
                    AddTimedMessage(pilotMotion?"Pilot view ON":"Pilot view OFF");
                    printf("PILOT_MOTION %d\n",int(pilotMotion));fflush(stdout);
                    SetIgnoreThisKeyHolding(rawKey);
                    continue;
                }
                if((rawKey==FSKEY_F2 || rawKey==FSKEY_F3 || rawKey==FSKEY_F4) &&''')
patch(sim,'const YsAtt3 &neutAtt=playerPlane->Prop().GetNeutralHeadDirection();','''const YsAtt3 &neutAtt=playerPlane->Prop().GetNeutralHeadDirection();
            if(pilotMotion && playerPlane==pilotOwner){
                actualViewMode.viewPoint=mat*(cock+YsVec3(pilotHead.side.value,pilotHead.up.value,pilotHead.forward.value));
                actualViewMode.viewAttitude.NoseUp(pilotHead.pitch.value);
                actualViewMode.viewAttitude.SetB(actualViewMode.viewAttitude.b()+pilotHead.bank.value);
            }''')
patch(sim,'air->Prop().GetCockpitPosition(localViewPos);','''air->Prop().GetCockpitPosition(localViewPos);
        if(pilotMotion && air==pilotOwner)
            localViewPos+=YsVec3(pilotHead.side.value,pilotHead.up.value,pilotHead.forward.value);''')

# Air-relative velocity is integrated by YSFlight; subtract changes in
# gust velocity and add the same local wind exactly once to ground motion.
put(vehicle+'flow.h',(stage/'flow.h').read_text())
hdr=vehicle+'fsairplaneproperty.h'
patch(hdr,'#include "su30_high_alpha.h"','#include "su30_high_alpha.h"\n#include "flow.h"')
patch(hdr,'double gameRollDamping=-1;', '''Flow::Wings wingFlow;
    Flow::Gust localWind;
    int airSetting=0;
    double betaFlow=0;
    double gameRollDamping=-1;''')
patch(hdr,'bool JetRunning(int i) const {','''int CycleAir(){return airSetting=(airSetting+1)%3;}
 bool JetRunning(int i) const {''')
patch(cpp,'su30HighAlphaMode=false;su30HaveAoaSample=false;', 'wingFlow=Flow::Wings();localWind=Flow::Gust();airSetting=0;betaFlow=0;su30HighAlphaMode=false;su30HaveAoaSample=false;')
patch(cpp,'CalculateCurrentState();\n\tCalculateFuelConsumption(dt);','''const auto *flowJet=FlightEffects::profile(GetIdentifier());
    if(flowJet && (airSetting || localWind.strength>1e-6)){
        const YsVec3 previous(localWind.x,localWind.y,localWind.z);
        localWind.update(dt,airSetting,staPosition.x(),staPosition.z(),staPosition.y()-staGndElevation,
                         staGndNormal.x(),staGndNormal.z());
        if(IsOnGround()!=YSTRUE)staVelocity+=previous-YsVec3(localWind.x,localWind.y,localWind.z);
    }
    CalculateCurrentState();
    if(flowJet && IsOnGround()!=YSTRUE){
        YsVec3 v;
        staAttitude.MulInverse(v,staVelocity);
        betaFlow=std::atan2(v.x(),std::hypot(v.y(),v.z()));
        wingFlow.step(dt,Flow::polar(*flowJet),staV,staAOA,betaFlow,staVRoll,chMinAOA,chMaxAOA);
    }else {wingFlow=Flow::Wings();betaFlow=0;}
    CalculateFuelConsumption(dt);''')
patch(cpp,'driftVec=weather.GetWind();','driftVec=weather.GetWind()+YsVec3(localWind.x,localWind.y,localWind.z);')
patch(cpp,'if(chMinAOA<=aoa && aoa<=chMaxAOA)','''if(FlightEffects::profile(GetIdentifier()) && chMaxAOA>0 && chMinAOA<0){
            cl=Flow::lift(aoa,chMinAOA,chMaxAOA,chClZero,chClSlope,wingFlow.mean())*(1+chClFlap*staFlap);
        }
        else if(chMinAOA<=aoa && aoa<=chMaxAOA)''')
patch(cpp,'if(chHasSpoiler==YSTRUE)\n\t{\n\t\tcd=', '''if(const auto *fp=FlightEffects::profile(GetIdentifier())){
        const double base=cd-chCdConst*nomAOA*nomAOA;
        const double cl=Flow::lift(aoa,chMinAOA,chMaxAOA,chClZero,chClSlope,wingFlow.mean())*(1+chClFlap*staFlap);
        cd=Flow::drag(Flow::polar(*fp),chWingArea,aoa,betaFlow,cl,base,cd,wingFlow.mean());
    }
    if(chHasSpoiler==YSTRUE)
    {
        cd=''')
patch(cpp,'staTotalAerodynamicForce=vLift+vThrust;', '''if(const auto *fp=FlightEffects::profile(GetIdentifier())){
        // Two unit vectors orthogonal to the relative air velocity.
        const double ca=cos(staAOA),sa=sin(staAOA),cb=cos(betaFlow),sb=sin(betaFlow);
        const double side=-.5*staRho*staV*staV*chWingArea*.38*Flow::polar(*fp).fin*sb*cb;
        vLift=YsVec3(0,ca,sa)*(lift*cb*cb)+YsVec3(cb,sa*sb,-ca*sb)*side;
    }
    staTotalAerodynamicForce=vLift+vThrust;''')
patch(cpp,'if(manualGameInput && ctlBankControllerSwitch!=YSTRUE)gameRollDamping=rollDecay*rollGain;', '''if(manualGameInput && ctlBankControllerSwitch!=YSTRUE){
                    gameRollDamping=rollDecay*rollGain;
                    const double pressure=FlightEffects::smooth(staRho*staV*staV/18000.);
                    const double fin=Flow::polar(*feel).fin;
                    const double slip=sin(betaFlow)*cos(staAOA);
                    staDVYaw-=pressure*fin*1.35*slip*(1-.65*wingFlow.mean());
                    staDVRoll-=pressure*(1.45*Flow::limit(staAOA/.16,1.)*(wingFlow.left-wingFlow.right)+.27*slip);
                }''')
patch(sim,'if(rawKey==FSKEY_F1 && YSTRUE==FsGetKeyState(FSKEY_SHIFT)',r'''if(rawKey==FSKEY_F6 && YSTRUE==FsGetKeyState(FSKEY_SHIFT) &&
                   YSTRUE!=FsGetKeyState(FSKEY_CTRL) && YSTRUE!=FsGetKeyState(FSKEY_ALT) &&
                   subMenu.GetSubMenu()==FSSUBMENU_NONE && GetPlayerAirplane()){
                    int level=GetPlayerAirplane()->Prop().CycleAir();
                    AddTimedMessage(level==1?"Wind: light":level==2?"Wind: gusty":"Wind: calm");
                    printf("AIR_SETTING %d\n",level);fflush(stdout);
                    SetIgnoreThisKeyHolding(rawKey);
                    continue;
                }
                if(rawKey==FSKEY_F1 && YSTRUE==FsGetKeyState(FSKEY_SHIFT)''')

# Engine transient and manual roll calibration
put(vehicle+'power.h',(stage/'power.h').read_text())
patch(hdr,'#include "flow.h"','#include "flow.h"\n#include "power.h"')
patch(hdr,'Flow::Wings wingFlow;', 'FlightPower::State engineLag; Flow::Wings wingFlow;')
patch(hdr,'int CycleAir(){','double ReheatFraction() const {return engineLag.live ? engineLag.burn : (staAb==YSTRUE ? staThrottle:0.);} int CycleAir(){')
patch(cpp,'wingFlow=Flow::Wings();localWind=','engineLag=FlightPower::State();wingFlow=Flow::Wings();localWind=')
patch(cpp,'staThrottle=MoveDevice(ctlThrottle,staThrottle,1.0/0.5,dt);','''const auto *engineFit=FlightPower::find(GetIdentifier());
    if(engineFit){
        const double goal=(ctlAb==YSTRUE && chHasAb==YSTRUE)?1.:ctlThrottle;
        staThrottle=FlightPower::follow(staThrottle,goal,dt,goal>staThrottle?engineFit->spool:engineFit->down);
    }else staThrottle=MoveDevice(ctlThrottle,staThrottle,1.0/0.5,dt);''')
patch(cpp,'const auto *flowJet=FlightEffects::profile(GetIdentifier());','''if(engineFit){
        engineLag.step(*engineFit,dt,staThrottle,staAb==YSTRUE && chHasAb==YSTRUE?ctlThrottle:0.,
            GetFuelLeft()>0 && IsActive()==YSTRUE && staPowerLoss!=YSTRUE);
        staAb=engineLag.burn>.01?YSTRUE:YSFALSE;
    }
    const auto *flowJet=FlightEffects::profile(GetIdentifier());''')
patch(cpp,'localWind.update(dt,airSetting,','localWind.update(dt,airSetting*(engineFit?engineFit->gust:1.),')
patch(cpp,'else approach(staNozzleOpening,target,.45);','else approach(staNozzleOpening,engineLag.live?(1-engineLag.burn)*(1-.83*dry)+.84*engineLag.burn:target,.95);')
patch(cpp,'thrust=GetThrust(staThrottle,staPosition.y(),v,staAb);','''if(engineLag.live){
                thrust=GetThrust(staThrottle,staPosition.y(),v,YSFALSE)
                    +engineLag.burn*(GetThrust(1.,staPosition.y(),v,YSTRUE)-GetThrust(1.,staPosition.y(),v,YSFALSE));
            }else thrust=GetThrust(staThrottle,staPosition.y(),v,staAb);''')
patch(cpp,'double dFuel;\n\tif(chHasAb==YSTRUE && staAb==YSTRUE)','''double dFuel;
    if(engineLag.live)dFuel=chMilFuelConsume*staThrottle+(chAbFuelConsume-chMilFuelConsume)*engineLag.burn;
    else if(chHasAb==YSTRUE && staAb==YSTRUE)''')
patch(cpp,'inputROLL=GetInputROLL();','''inputROLL=GetInputROLL();
        if(manualGameInput && ctlBankControllerSwitch!=YSTRUE)
            if(const auto *fit=FlightPower::find(GetIdentifier()))
                inputROLL*=FlightPower::rollScale(*fit,staV/FsGetMachOne(staPosition.y()+staBaseElevation));''')
patch(cpp,'staThrottle=recvState.throttle;', 'engineLag=FlightPower::State();staThrottle=recvState.throttle;')
patch(cpp,'staAb=((rec.flags','engineLag=FlightPower::State();staAb=((rec.flags')

# Flight path, energy and views (27).
patch(cpp,'inputROLL*=FlightPower::rollScale(*fit,staV/FsGetMachOne(staPosition.y()+staBaseElevation));','''{
                    const auto *feel=FlightEffects::profile(GetIdentifier());
                    const double peak=staAOA<0?-chMinAOA:chMaxAOA;
                    inputROLL*=FlightPower::rollScale(*fit,staV/FsGetMachOne(staPosition.y()+staBaseElevation));
                    if(feel) inputROLL*=Flow::authority(*feel,staV,.5*staRho*staV*staV,staAOA,peak,wingFlow.mean(),GetG());
                }''')
patch(cpp,'drag=GetDrag(aoaCorrected,vCorrected);','''drag=GetDrag(aoaCorrected,vCorrected);
    if(IsOnGround()!=YSTRUE){
        if(const auto *fp=FlightEffects::profile(GetIdentifier()))
            drag+=.5*staRho*staV*staV*chWingArea*Flow::rollDrag(Flow::polar(*fp),chWingArea,staV,staVRoll,wingFlow.mean());
    }''')
# Strang split for simultaneous roll/pitch/yaw so the pitch axis rotates
# halfway through the step. Standalone pitch and pure roll stay identical.
patch(cpp,'staAttitude.NoseUp(staVPitch*dt);','''if(coupled){
        staAttitude.SetB(staAttitude.b()+.5*rollTravel);
        staAttitude.YawLeft(.5*yawTravel);
    }
    staAttitude.NoseUp(pitchTravel);''')
patch(cpp,'staAttitude.YawLeft(staVYaw*dt);\n\tstaAttitude.SetB(staAttitude.b()+rollTravel);','''staAttitude.YawLeft(yawTravel*(coupled?.5:1.));
    staAttitude.SetB(staAttitude.b()+rollTravel*(coupled?.5:1.));''')
patch('YSFLIGHT/src/core/fssimulation.h','PilotView::Head pilotHead;','PilotView::Head pilotHead; PilotView::Chase chase27;')
patch(sim,'pilotOwner=pilot;', 'pilotOwner=pilot;chase27=PilotView::Chase();')
patch(sim,'if(pilotMotion && pilot && mainWindowViewmode==FSCOCKPITVIEW','''if(pilot && mainWindowViewmode==FSOUTSIDEPLAYERPLANE && pilot->Prop().IsActive()==YSTRUE){
                YsVec3 v,a;
                pilot->Prop().GetVelocity(v);
                pilot->Prop().GetAcceleration(a);
                const double along=(a*v)/YsGreater(10.,v.GetLength());
                chase27.step(dt,v.x(),v.y(),v.z(),along,a.y());
            }else chase27=PilotView::Chase();
            if(pilotMotion && pilot && mainWindowViewmode==FSCOCKPITVIEW''')
patch(sim,'playerPlane->Prop().GetVelocity(v);\n                    if(v.GetSquareLength()<25.)','''playerPlane->Prop().GetVelocity(v);
                    if(chase27.ready)v.Set(100.*chase27.x.value,100.*chase27.y.value,100.*chase27.z.value);
                    if(v.GetSquareLength()<25.)''')
patch(sim,'eye=target-v*33.0+right*8.0+YsVec3(0,5.2,0);','''eye=target-v*(33.+chase27.distance.value)+right*8.0+YsVec3(0,5.2-chase27.heave.value,0);''')
patch(sim,'actualViewMode.viewPoint=cameraTarget+offset;', '''if(target==pilotOwner && chase27.ready){
                    offset*=1.+chase27.distance.value/YsGreater(32.,d);
                    offset.SetY(offset.y()-chase27.heave.value);
                }
                actualViewMode.viewPoint=cameraTarget+offset;''')
# Integrate the swept angle over the step. Apply the limiter to travel,
# and only trim final pitch rate when the travel was actually constrained.
patch(cpp,'staVPitch=staVPitch+staDVPitch*dt;\n\tstaVYaw=staVYaw+staDVYaw*dt;', '''const bool coupled=gameRollDamping>=0;
    double pitchTravel,yawTravel;
    if(coupled){
        // Freeze the other moments over this physics tick. Post-stall
        // acceleration is already bounded, so use a constant-acceleration step.
        pitchTravel=FlightEffects::advanceRoll(staVPitch,staDVPitch,su30HighAlphaMode?0.:chPitchStabConst,dt);
        yawTravel=FlightEffects::advanceRoll(staVYaw,staDVYaw,chYawStabConst,dt);
    }else{
        staVPitch+=staDVPitch*dt;
        staVYaw+=staDVYaw*dt;
        pitchTravel=staVPitch*dt;
        yawTravel=staVYaw*dt;
    }''')
patch(cpp,'if(ceiling>0 && staVPitch>0)','if(ceiling>0 && pitchTravel>0)')
patch(cpp,'FlightEffects::pitchStep(staVPitch*dt,staAOA,ceiling-YsPi/180);\n            staVPitch=advance/dt;', '''FlightEffects::pitchStep(pitchTravel,staAOA,ceiling-YsPi/180);
            if(advance<pitchTravel)staVPitch=YsSmaller(staVPitch,advance/dt);
            pitchTravel=advance;''')

# Free Flight 28, flight-only thrust schedule preserves DAT polar calibration.
patch(cpp,'if(engineLag.live)dFuel=chMilFuelConsume*staThrottle+(chAbFuelConsume-chMilFuelConsume)*engineLag.burn;', '''if(engineLag.live && FlightPower::find(GetIdentifier())){
        const auto &fit=*FlightPower::find(GetIdentifier());
        const double factor=FlightPower::available(fit,staPosition.y()+staBaseElevation,GetMach(),staAOA,engineLag.burn);
        dFuel=FlightPower::fuelFlow(fit,staThrottle,engineLag.burn,chMilFuelConsume,chAbFuelConsume,factor);
    }''')
patch(cpp,'''if(engineLag.live){
                thrust=GetThrust(staThrottle,staPosition.y(),v,YSFALSE)
                    +engineLag.burn*(GetThrust(1.,staPosition.y(),v,YSTRUE)-GetThrust(1.,staPosition.y(),v,YSFALSE));''','''const auto *fit=FlightPower::find(GetIdentifier());
            if(engineLag.live && fit){
                const double factor=FlightPower::available(*fit,staPosition.y()+staBaseElevation,GetMach(),staAOA,engineLag.burn);
                thrust=factor*(chThrMil*staThrottle+engineLag.burn*(chThrAb-chThrMil));''')
patch(cpp,'cd+=chCdZero*FlightEffects::wave(vel/sound);','''const auto *fit=FlightPower::find(GetIdentifier());
            cd+=chCdZero*FlightEffects::wave(vel/sound)*(fit?fit->waveScale:1.);''')
patch(cpp,'staDVPitch=(demand-staAOA)*kPitch-staVPitch*bPitch;', '''if(manualGameInput && !su30HighAlphaMode && IsOnGround()!=YSTRUE){
                const double normal=GetG();
                const double heavy=YsBound(staFuelLoad/YsGreater(1.,chMaxFuelLoad),0.,1.);
                const double limit=(0==strcmp(GetIdentifier(),"SU-34_FULLBACK")?7.5:9.)-1.6*heavy;
                const double unload=FlightEffects::smooth((fabs(normal)-(normal>0?limit-1.:2.))/1.3);
                if((demand-staAOA)*normal>0)demand+=(staAOA-demand)*unload;
            }
            staDVPitch=(demand-staAOA)*kPitch-staVPitch*bPitch;''')
patch(cpp,'const double fin=Flow::polar(*feel).fin;', '''const double fin=Flow::polar(*feel).fin;
                    // Coupled departure driven by two half-wing states. No
                    // scripted rotation or automatic levelling in a stall.
                    const double sep=wingFlow.mean();
                    const double rudder=GetRudderUserInput();
                    const double drive=pressure*wingFlow.spin*sep;
                    staDVRoll+=drive*2.15;
                    staDVYaw+=drive*.74;
                    staDVYaw-=pressure*sep*(.48*staVYaw+.32*rudder*kYaw*chMaxInputSSA);
                    // Thrust-dependent control on the second vectoring jet.
                    if(!strcmp(feel->name,"SU-57_FELON")){
                        const double vector=YsBound(staThrust/YsGreater(1.,chThrAb),0.,1.)
                            *(1.-FlightEffects::smooth((staV-45.)/110.));
                        const double stick=YsBound(ctlElevator+ctlElvTrim,-1.,1.);
                        const double gate=stick>0?1.-FlightEffects::smooth((staAOA-1.20)/.41):1.;
                        staDVPitch+=vector*(.72*stick*gate-.44*staVPitch);
                        staDVYaw+=vector*(.56*rudder-.42*staVYaw);
                        staDVRoll+=vector*(.69*ctlAileron-.36*staVRoll);
                        gameRollDamping+=.36*vector;
                    }''')
patch(cpp,'if(fabs(staVPitch)<chPostStallVPitch)','''if(FlightPower::find(GetIdentifier()))
                effectiveness*=YsBound(staThrust/YsGreater(1.,chThrMil),0.,1.);
            if(fabs(staVPitch)<chPostStallVPitch)''')

# Free Flight 29. Keep independent, frame-time based axes. Halve the time
# spent traversing neutral during a keyboard reversal.
control='YSFLIGHT/src/core/fscontrol.cpp'
patch(control,'dt,1.6,4.0);','dt,3.2,6.0);')
patch(control,'dt,2.0,4.5);','dt,4.0,7.0);')
