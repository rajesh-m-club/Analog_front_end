<Qucs Schematic 26.1.1>
<Properties>
  <View=0,0,1000,600,0.9,0,0>
  <Grid=10,10,1>
  <DataSet=AFE_Stage3_OPA828_Buffer.dat>
  <DataDisplay=AFE_Stage3_OPA828_Buffer.dpl>
  <OpenDisplay=0>
  <Script=AFE_Stage3_OPA828_Buffer.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=AFE_Stage3_OPA828_Buffer>
  <FrameText1=Subsystem 4: Stage 3 Composite Output Buffer (U4 OPA828 Dual-Feedback + 15 Ohm R_out_iso)>
  <FrameText2=>
  <FrameText3=Qucs-S 26.1.1 / ngspice-46>
</Properties>
<Symbol>
  <.PortSym -110 0 1 0>
  <Line -110 0 20 0 #b45309 1 1>
  <Text -84 -6 7 #334155 0 "U3_OUT">
  <.PortSym 0 -90 2 270>
  <Line 0 -90 0 20 #b45309 1 1>
  <Text -9 -66 7 #334155 0 "VCC">
  <.PortSym 0 90 3 90>
  <Line 0 70 0 20 #b45309 1 1>
  <Text -9 56 7 #334155 0 "VEE">
  <.PortSym 110 -20 4 180>
  <Line 90 -20 20 0 #b45309 1 1>
  <Text 60 -26 7 #334155 0 "VOUT">
  <.PortSym 110 20 5 180>
  <Line 90 20 20 0 #b45309 1 1>
  <Text 48 14 7 #334155 0 "U4_OUT">
  <Line -90 -70 180 0 #b45309 2 1>
  <Line -90 70 180 0 #b45309 2 1>
  <Line -90 -70 0 140 #b45309 2 1>
  <Line 90 -70 0 140 #b45309 2 1>
  <Text -60 -8 9 #b45309 0 "STAGE 3: OPA828">
  <Text -52 7 9 #b45309 0 "OUTPUT BUFFER">
  <.ID -90 -90 STG3>
</Symbol>
<Components>
  <Port U3_OUT 1 100 240 -62 -10 0 0 "1" 1 "analog" 0 "v" 0 "" 0>
  <Port VCC 1 420 80 12 -16 0 3 "2" 1 "analog" 0 "v" 0 "" 0>
  <Port VEE 1 420 500 12 4 0 1 "3" 1 "analog" 0 "v" 0 "" 0>
  <Port VOUT 1 720 260 14 -10 1 2 "4" 1 "analog" 0 "v" 0 "" 0>
  <Port U4_OUT 1 720 320 14 -10 1 2 "5" 1 "analog" 0 "v" 0 "" 0>
  <R R_u4_pre 1 200 240 -28 -46 0 0 "1.5 kOhm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <C C_u4_pre 1 290 320 -58 -20 0 1 "22 pF" 1 "" 0 "neutral" 0>
  <GND * 1 290 370 0 0 0 0>
  <Sub U4 1 420 260 -52 -56 0 0 "../lib/OPAx828_wrap.sch" 0>
  <R R_out_iso 1 610 260 -24 -46 0 0 "15 Ohm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <C C_u4_fb 1 440 380 -24 -44 0 0 "22 pF" 1 "" 0 "neutral" 0>
  <R R_u4_fb 1 440 450 -26 -44 0 0 "1.5 kOhm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
</Components>
<Wires>
  <100 240 170 240 "" 0 0 0 "">
  <230 240 290 240 "U4_INP" 245 218 0 "">
  <290 240 380 240 "" 0 0 0 "">
  <290 240 290 290 "" 0 0 0 "">
  <290 350 290 370 "" 0 0 0 "">
  <420 220 420 200 "VCC" 426 198 0 "">
  <420 300 420 320 "VEE" 426 308 0 "">
  <420 80 420 200 "VCC" 428 120 0 "">
  <420 320 420 500 "VEE" 428 420 0 "">
  <480 260 540 260 "U4_OUT" 482 238 0 "">
  <540 260 540 320 "" 0 0 0 "">
  <540 320 720 320 "" 0 0 0 "">
  <540 260 580 260 "" 0 0 0 "">
  <640 260 680 260 "VOUT" 645 238 0 "">
  <680 260 720 260 "" 0 0 0 "">
  <360 280 380 280 "U4_INN" 340 294 0 "">
  <360 280 360 380 "" 0 0 0 "">
  <360 380 360 450 "" 0 0 0 "">
  <360 380 410 380 "" 0 0 0 "">
  <470 380 540 380 "" 0 0 0 "">
  <540 320 540 380 "" 0 0 0 "">
  <360 450 410 450 "" 0 0 0 "">
  <470 450 680 450 "" 0 0 0 "">
  <680 260 680 450 "" 0 0 0 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
  <Rectangle 40 40 760 500 #b45309 1 2 #ffffff 1 0>
  <Text 52 50 10 #b45309 0 "STAGE 3: OPA828 COMPOSITE BUFFER + 15 OHM ISOLATION">
</Paintings>
