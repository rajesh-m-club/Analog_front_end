<Qucs Schematic 26.1.1>
<Properties>
  <View=-20,-20,2600,1540,0.48,0,0>
  <Grid=10,10,1>
  <DataSet=AFE_PRD_001_Rev1_Total.dat>
  <DataDisplay=AFE_PRD_001_Rev1_Total.dpl>
  <OpenDisplay=0>
  <Script=AFE_PRD_001_Rev1_Total.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=AFE_PRD_001_Rev1_Total>
  <FrameText1=AFE-PRD-001 Rev 1 Unified Hardware Architecture (Option B + Task 04 ECOs)>
  <FrameText2=Signal Flow: Differential Source (50 Ohm/pin) -> Protection/RFI -> Stage 1 Kelvin INA -> Stage 2 Switched Subtractor -> Stage 3 OPA828 Buffer -> Load>
  <FrameText3=Qucs-S 26.1.1 / ngspice-46>
</Properties>
<Symbol>
</Symbol>
<Components>
  <Vdc VIN_POS 1 110 190 16 -20 0 1 "17.5 V" 1>
  <GND * 1 110 230 0 0 0 0>
  <Vdc VIN_NEG 1 210 280 16 -20 0 1 "-17.5 V" 1>
  <GND * 1 210 320 0 0 0 0>
  <Vdc VIN_5V 1 110 350 16 -20 0 1 "7.5 V" 1>
  <GND * 1 110 390 0 0 0 0>
  <Sub X_PWR 1 460 260 -85 -105 0 0 "subsystems/AFE_Power_Management.sch" 0>
  <Vdc V_CTL_G10 1 900 220 14 -22 0 1 "5 V" 1>
  <GND * 1 900 260 0 0 0 0>
  <Vdc V_CTL_G100 1 1050 220 14 -22 0 1 "0 V" 1>
  <GND * 1 1050 260 0 0 0 0>
  <Vdc V_CTL_G1000 1 1210 220 14 -22 0 1 "0 V" 1>
  <GND * 1 1210 260 0 0 0 0>
  <Vdc V_CTL_ZERO 1 1390 220 14 -22 0 1 "0 V" 1>
  <GND * 1 1390 260 0 0 0 0>
  <Vdc V_DAC_CODE 1 1390 340 14 -22 0 1 "1.25 V" 1>
  <GND * 1 1390 380 0 0 0 0>
  <Sub X_CAL 1 1980 260 -85 -105 0 0 "subsystems/AFE_Offset_Calibration.sch" 0>
  <Vac Vdm 1 100 710 14 -24 0 1 "100 mV" 1 "10 kHz" 0 "0" 0 "0" 0 "0" 0 "0" 0>
  <GND * 1 100 760 0 0 0 0>
  <VCVS Ep 1 230 650 -24 36 0 0 "0.5" 1 "0" 1>
  <GND * 1 200 710 0 0 0 0>
  <GND * 1 260 710 0 0 0 0>
  <VCVS En 1 230 850 -24 36 0 0 "-0.5" 1 "0" 1>
  <GND * 1 200 910 0 0 0 0>
  <GND * 1 260 910 0 0 0 0>
  <R Rs_p 1 360 620 -24 -46 0 0 "50 Ohm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <R Rs_n 1 360 820 -24 16 0 0 "50 Ohm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <Sub X_INP 1 700 680 -85 -105 0 0 "subsystems/AFE_Input_Protection_RFI.sch" 0>
  <Sub X_STG1 1 1100 680 -95 -120 0 0 "subsystems/AFE_Stage1_Kelvin_INA.sch" 0>
  <Sub X_STG2 1 1490 680 -95 -120 0 0 "subsystems/AFE_Stage2_Switched_DiffAmp.sch" 0>
  <Sub X_STG3 1 1880 680 -85 -105 0 0 "subsystems/AFE_Stage3_OPA828_Buffer.sch" 0>
  <R Rload 1 2140 750 14 -20 0 1 "2 kOhm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <GND * 1 2140 810 0 0 0 0>
  <C Cload 1 2290 750 14 -20 0 1 "50 pF" 1 "" 0 "neutral" 0>
  <GND * 1 2290 810 0 0 0 0>
  <Sub X_GRD 1 320 1210 -85 -105 0 0 "subsystems/AFE_Active_Guard.sch" 0>
  <.DC DC1 1 650 1040 0 34 0 0 "26.85" 0 "0.001" 0 "1 pA" 0 "1 uV" 0 "no" 0 "150" 0 "no" 0 "none" 0 "CroutLU" 0>
  <.AC AC1 1 780 1040 0 34 0 0 "log" 1 "1 Hz" 1 "20 MHz" 1 "180" 1 "no" 0>
  <.NOISE NOISE1 1 920 1040 0 56 0 0 "log" 1 "10 Hz" 1 "1 MHz" 1 "80" 1 "v(VOUT)" 1 "Vdm" 1 "" 0>
  <.TR TR1 1 1070 1040 0 61 0 0 "lin" 1 "0" 1 "200 us" 1 "201" 0 "Trapezoidal" 0 "2" 0 "1 ns" 0 "1e-16" 0 "150" 0 "0.001" 0 "1 pA" 0 "1 uV" 0 "26.85" 0 "1e-3" 0 "1e-6" 0 "1" 0 "CroutLU" 0 "no" 0 "yes" 0 "0" 0>
  <Eqn Eqn1 1 670 1230 -31 17 0 0 "Gain_dB=dB(VOUT.v/DM_SRC.v)" 1 "Phase_deg=(cph(VOUT.v)-cph(DM_SRC.v))*180/pi" 1 "yes" 0>
  <SPICEINIT SPICEINIT1 1 670 1350 -32 18 0 0 "set ngbehavior=psa" 1>
</Components>
<Wires>
  <110 220 110 230 "" 0 0 0 "">
  <210 310 210 320 "" 0 0 0 "">
  <110 380 110 390 "" 0 0 0 "">
  <110 160 310 160 "" 0 0 0 "">
  <310 160 310 220 "" 0 0 0 "">
  <310 220 350 220 "" 0 0 0 "">
  <210 250 290 250 "" 0 0 0 "">
  <290 250 290 260 "" 0 0 0 "">
  <290 260 350 260 "" 0 0 0 "">
  <110 320 310 320 "" 0 0 0 "">
  <310 300 310 320 "" 0 0 0 "">
  <310 300 350 300 "" 0 0 0 "">
  <570 220 740 220 "VCC" 660 200 0 "">
  <570 260 740 260 "VEE" 660 240 0 "">
  <570 300 740 300 "V5P0" 660 280 0 "">
  <900 250 900 260 "" 0 0 0 "">
  <900 170 900 190 "CTL_G10" 870 152 0 "">
  <1050 250 1050 260 "" 0 0 0 "">
  <1050 170 1050 190 "CTL_G100" 1018 152 0 "">
  <1210 250 1210 260 "" 0 0 0 "">
  <1210 170 1210 190 "CTL_G1000" 1175 152 0 "">
  <1390 250 1390 260 "" 0 0 0 "">
  <1390 170 1390 190 "CTL_ZERO" 1358 152 0 "">
  <1390 370 1390 380 "" 0 0 0 "">
  <1390 290 1390 310 "DAC_IN" 1360 276 0 "">
  <1820 260 1860 260 "DAC_IN" 1765 242 0 "">
  <1940 150 1940 170 "VCC" 1920 136 0 "">
  <2020 150 2020 170 "V5P0" 2010 136 0 "">
  <1980 350 1980 370 "VEE" 1990 355 0 "">
  <2100 260 2240 260 "REF_BUF" 2135 240 0 "">
  <100 740 100 760 "" 0 0 0 "">
  <100 620 100 680 "DM_SRC" 56 640 0 "">
  <100 620 200 620 "" 0 0 0 "">
  <100 680 100 820 "" 0 0 0 "">
  <100 820 200 820 "" 0 0 0 "">
  <200 680 200 710 "" 0 0 0 "">
  <260 680 260 710 "" 0 0 0 "">
  <200 880 200 910 "" 0 0 0 "">
  <260 880 260 910 "" 0 0 0 "">
  <260 620 330 620 "" 0 0 0 "">
  <390 620 520 620 "INP" 445 600 0 "">
  <260 820 330 820 "" 0 0 0 "">
  <390 820 520 820 "INN" 445 800 0 "">
  <520 620 550 620 "" 0 0 0 "">
  <550 620 550 640 "" 0 0 0 "">
  <550 640 590 640 "" 0 0 0 "">
  <520 820 550 820 "" 0 0 0 "">
  <550 720 550 820 "" 0 0 0 "">
  <550 720 590 720 "" 0 0 0 "">
  <540 680 590 680 "CTL_ZERO" 525 666 0 "">
  <660 560 660 590 "VCC" 640 546 0 "">
  <740 560 740 590 "SHLD" 730 546 0 "">
  <700 770 700 800 "VEE" 708 782 0 "">
  <810 640 920 640 "INP_F" 845 620 0 "">
  <810 720 920 720 "INN_F" 845 700 0 "">
  <920 640 980 640 "" 0 0 0 "">
  <920 720 980 720 "" 0 0 0 "">
  <1100 550 1100 580 "VCC" 1108 555 0 "">
  <1040 780 1040 820 "VEE" 1018 825 0 "">
  <1080 780 1080 850 "CTL_G10" 1040 854 0 "">
  <1120 780 1120 890 "CTL_G100" 1090 894 0 "">
  <1160 780 1160 930 "CTL_G1000" 1140 934 0 "">
  <1220 640 1300 640 "VO1" 1255 620 0 "">
  <1220 720 1300 720 "VO2" 1255 700 0 "">
  <1300 640 1370 640 "" 0 0 0 "">
  <1320 680 1370 680 "REF_BUF" 1310 666 0 "">
  <1300 720 1370 720 "" 0 0 0 "">
  <1490 550 1490 580 "VCC" 1498 555 0 "">
  <1430 780 1430 820 "VEE" 1408 825 0 "">
  <1470 780 1470 850 "CTL_G10" 1430 854 0 "">
  <1510 780 1510 890 "CTL_G100" 1480 894 0 "">
  <1550 780 1550 930 "CTL_G1000" 1530 934 0 "">
  <1610 680 1700 680 "U3_OUT" 1630 660 0 "">
  <1700 680 1770 680 "" 0 0 0 "">
  <1880 550 1880 590 "VCC" 1888 560 0 "">
  <1880 770 1880 800 "VEE" 1888 782 0 "">
  <1990 660 2140 660 "VOUT" 2040 640 0 "">
  <2140 660 2290 660 "" 0 0 0 "">
  <1990 700 2050 700 "U4_OUT" 2005 708 0 "">
  <2140 660 2140 720 "" 0 0 0 "">
  <2140 780 2140 810 "" 0 0 0 "">
  <2290 660 2290 720 "" 0 0 0 "">
  <2290 780 2290 810 "" 0 0 0 "">
  <130 1180 210 1180 "VO1" 145 1160 0 "">
  <130 1240 210 1240 "VO2" 145 1220 0 "">
  <320 1080 320 1120 "VCC" 328 1090 0 "">
  <320 1300 320 1340 "VEE" 328 1310 0 "">
  <430 1210 540 1210 "SHLD" 465 1190 0 "">
</Wires>
<Diagrams>
  <Rect 1255 1400 320 310 3 #c0c0c0 1 10 1 1 1 2e+07 1 0.0 10.0 30.0 1 -180 45 180 315 0 225 1 0 0 "Frequency (Hz)" "Gain (dB)" "Phase (deg)">
	<"ngspice/ac1.ac.gain_db" #0000ff 0 3 0 0 0>
	<"ngspice/ac1.ac.phase_deg" #ff0000 0 3 0 0 1>
  </Rect>
  <Rect 1690 1400 300 310 3 #c0c0c0 1 00 1 0 0.0001 0.0002 1 -1.2 0.4 1.2 1 -1 1 1 315 0 225 1 0 0 "Time (s)" "VOUT (V)" "">
	<"ngspice/tr1.tran.v(vout)" #0000ff 0 3 0 0 0>
  </Rect>
  <Tab 2045 1400 330 310 3 #c0c0c0 1 00 1 0 1 1 1 0 1 1 1 0 1 10 315 0 225 1 0 0 "" "" "">
	<"ngspice/dc1.v(vout)" #0000ff 0 3 1 0 0>
	<"ngspice/dc1.v(vcc)" #0000ff 0 3 1 0 0>
	<"ngspice/dc1.v(vee)" #0000ff 0 3 1 0 0>
	<"ngspice/dc1.v(v5p0)" #0000ff 0 3 1 0 0>
	<"ngspice/dc1.v(ref_buf)" #0000ff 0 3 1 0 0>
	<"ngspice/noise1.inoise_total" #0000ff 0 3 1 0 0>
	<"ngspice/noise1.onoise_total" #0000ff 0 3 1 0 0>
  </Tab>
</Diagrams>
<Paintings>
  <Rectangle 20 20 2400 1450 #1e293b 2 1 #ffffff 0 0>
  <Line 20 96 2400 0 #1e293b 1 1>
  <Text 40 30 15 #0f172a 0 "AFE-PRD-001 Rev 1 Unified Hardware Architecture (Option B + Task 04 ECOs)">
  <Text 40 62 10 #475569 0 "Signal Flow: Differential Source (50 Ohm/pin) -> Protection/RFI -> Stage 1 Kelvin INA -> Stage 2 Switched Subtractor -> Stage 3 OPA828 Buffer -> Load">
  <Text 1760 36 10 #0f172a 0 "Active Config: G10 (Switch-Selectable) | +/-14.5V & +5.0V | Qucs-S 26.1.1">
  <Rectangle 40 115 760 310 #991b1b 1 2 #ffffff 1 0>
  <Text 52 125 10 #991b1b 0 "1. POWER MANAGEMENT SUBSYSTEM (LT3045/LT3094 +/-14.5V + +5.0V)">
  <Rectangle 830 115 760 310 #475569 1 2 #ffffff 1 0>
  <Text 842 125 10 #475569 0 "2. GAIN MODE & CALIBRATION CONTROL LOGIC (SET 5V ACTIVE / 0V OFF)">
  <Text 855 360 8 #334155 0 "Modes: G10=(5,0,0) | G100=(0,5,0) | G1000=(0,0,5) | DAC_IN=1.25V => 0mV Cal Offset">
  <Rectangle 1620 115 780 310 #0f766e 1 2 #ffffff 1 0>
  <Text 1632 125 10 #0f766e 0 "3. BIPOLAR OFFSET CALIBRATION & PRECISION REF (ADR4525B/AD5542A)">
  <Rectangle 40 450 460 520 #334155 1 2 #ffffff 1 0>
  <Text 52 460 10 #334155 0 "4. DIFFERENTIAL SOURCE (50 Ohm/pin)">
  <Rectangle 520 450 380 520 #0f766e 1 2 #ffffff 1 0>
  <Text 532 460 10 #0f766e 0 "5. INPUT PROTECTION & RFI">
  <Rectangle 920 450 360 520 #1d4ed8 1 2 #ffffff 1 0>
  <Text 932 460 10 #1d4ed8 0 "6. STAGE 1: KELVIN INA">
  <Rectangle 1300 450 380 520 #7c3aed 1 2 #ffffff 1 0>
  <Text 1312 460 10 #7c3aed 0 "7. STAGE 2: DIFF-TO-SE">
  <Rectangle 1700 450 700 520 #b45309 1 2 #ffffff 1 0>
  <Text 1712 460 10 #b45309 0 "8. STAGE 3: OPA828 OUTPUT BUFFER, ISOLATION & LOAD">
  <Text 1720 910 8 #475569 0 "Nominal Verification Load: 2 kOhm || 50 pF (Full Envelope Tested: 50 Ohm - 100 kOhm || 10 pF - 1 nF)">
  <Rectangle 40 990 560 450 #0369a1 1 2 #ffffff 1 0>
  <Text 52 1000 10 #0369a1 0 "9. ACTIVE TRIAXIAL GUARD DRIVER">
  <Rectangle 620 990 580 450 #1e293b 1 2 #ffffff 1 0>
  <Text 632 1000 10 #1e293b 0 "10. QUCS-S / NGSPICE SIMULATIONS (F2)">
  <Rectangle 1220 990 1180 450 #1e293b 1 2 #ffffff 1 0>
  <Text 1232 1000 10 #1e293b 0 "11. LIVE SIMULATION DIAGRAMS (POPULATE ON F2)">
  <Text 1255 1036 9 #1e3a8a 0 "AC Bode: Gain (dB) & Phase (deg)">
  <Text 1690 1036 9 #1e3a8a 0 "Transient VOUT @ 10 kHz">
  <Text 2045 1036 9 #1e3a8a 0 "Rails, Bias & Integrated Noise">
</Paintings>
