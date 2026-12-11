<Qucs Schematic 26.1.1>
<Properties>
  <View=0,0,1000,600,0.9,0,0>
  <Grid=10,10,1>
  <DataSet=AFE_Active_Guard.dat>
  <DataDisplay=AFE_Active_Guard.dpl>
  <OpenDisplay=0>
  <Script=AFE_Active_Guard.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=AFE_Active_Guard>
  <FrameText1=Subsystem 5: Active Triaxial Common-Mode Guard Driver (X_GUARD OPA211)>
  <FrameText2=>
  <FrameText3=Qucs-S 26.1.1 / ngspice-46>
</Properties>
<Symbol>
  <.PortSym -110 -30 1 0>
  <Line -110 -30 20 0 #0369a1 1 1>
  <Text -84 -36 7 #334155 0 "VO1">
  <.PortSym -110 30 2 0>
  <Line -110 30 20 0 #0369a1 1 1>
  <Text -84 24 7 #334155 0 "VO2">
  <.PortSym 0 -90 3 270>
  <Line 0 -90 0 20 #0369a1 1 1>
  <Text -9 -66 7 #334155 0 "VCC">
  <.PortSym 0 90 4 90>
  <Line 0 70 0 20 #0369a1 1 1>
  <Text -9 56 7 #334155 0 "VEE">
  <.PortSym 110 0 5 180>
  <Line 90 0 20 0 #0369a1 1 1>
  <Text 60 -6 7 #334155 0 "SHLD">
  <Line -90 -70 180 0 #0369a1 2 1>
  <Line -90 70 180 0 #0369a1 2 1>
  <Line -90 -70 0 140 #0369a1 2 1>
  <Line 90 -70 0 140 #0369a1 2 1>
  <Text -60 -8 9 #0369a1 0 "ACTIVE TRIAXIAL">
  <Text -68 7 9 #0369a1 0 "CM GUARD (OPA211)">
  <.ID -90 -90 GRD>
</Symbol>
<Components>
  <Port VO1 1 100 200 -46 -10 0 0 "1" 1 "analog" 0 "v" 0 "" 0>
  <Port VO2 1 100 300 -46 -10 0 0 "2" 1 "analog" 0 "v" 0 "" 0>
  <Port VCC 1 440 80 12 -16 0 3 "3" 1 "analog" 0 "v" 0 "" 0>
  <Port VEE 1 440 480 12 4 0 1 "4" 1 "analog" 0 "v" 0 "" 0>
  <Port SHLD 1 720 270 14 -10 1 2 "5" 1 "analog" 0 "v" 0 "" 0>
  <R R_sum1 1 180 200 -24 -44 0 0 "10 kOhm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <R R_sum2 1 180 300 -24 16 0 0 "10 kOhm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <C C_gbw 1 310 340 -62 -20 0 1 "470 pF" 1 "" 0 "neutral" 0>
  <GND * 1 310 390 0 0 0 0>
  <Sub X_GUARD 1 440 270 -64 -56 0 0 "../lib/OPAx211_wrap.sch" 0>
  <R R_gfb 1 440 400 -24 -38 0 0 "100 Ohm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <R R_giso 1 580 270 -24 -44 0 0 "47 Ohm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <C C_sh_gnd 1 670 340 14 -20 0 1 "100 pF" 1 "" 0 "neutral" 0>
  <GND * 1 670 390 0 0 0 0>
</Components>
<Wires>
  <100 200 150 200 "" 0 0 0 "">
  <100 300 150 300 "" 0 0 0 "">
  <210 200 260 200 "" 0 0 0 "">
  <210 300 260 300 "" 0 0 0 "">
  <260 200 260 250 "" 0 0 0 "">
  <260 250 260 300 "" 0 0 0 "">
  <260 250 400 250 "" 0 0 0 "">
  <310 250 310 310 "" 0 0 0 "">
  <310 370 310 390 "" 0 0 0 "">
  <440 230 440 210 "VCC" 446 208 0 "">
  <440 310 440 330 "VEE" 446 318 0 "">
  <440 80 440 210 "VCC" 448 130 0 "">
  <440 330 440 480 "VEE" 448 410 0 "">
  <370 290 400 290 "" 0 0 0 "">
  <370 290 370 400 "" 0 0 0 "">
  <370 400 410 400 "" 0 0 0 "">
  <470 400 520 400 "" 0 0 0 "">
  <520 270 520 400 "" 0 0 0 "">
  <500 270 520 270 "" 0 0 0 "">
  <520 270 550 270 "" 0 0 0 "">
  <610 270 720 270 "SHLD" 635 248 0 "">
  <670 270 670 310 "" 0 0 0 "">
  <670 370 670 390 "" 0 0 0 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
  <Rectangle 40 40 740 480 #0369a1 1 2 #ffffff 1 0>
  <Text 52 50 10 #0369a1 0 "ACTIVE TRIAXIAL GUARD DRIVER (VO1+VO2)/2 -> 47 OHM -> SHLD">
</Paintings>
