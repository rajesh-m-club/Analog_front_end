<Qucs Schematic 26.1.1>
<Properties>
  <View=0,0,500,400,1,0,0>
  <Grid=10,10,1>
</Properties>
<Symbol>
  <.PortSym -30 -30 1 0>
  <.PortSym 30 -30 2 180>
  <.PortSym -30 30 3 0>
  <.PortSym 30 30 4 180>
  <Line -20 -36 40 0 #0f766e 2 1>
  <Line -20 36 40 0 #0f766e 2 1>
  <Line -20 -36 0 72 #0f766e 2 1>
  <Line 20 -36 0 72 #0f766e 2 1>
  <Line -30 -30 10 0 #0f766e 1 1>
  <Line -30 30 10 0 #0f766e 1 1>
  <Line 20 -30 10 0 #0f766e 1 1>
  <Line 20 30 10 0 #0f766e 1 1>
  <Line -14 -12 10 0 #0f766e 1 1>
  <Line 4 -24 10 24 #0f766e 2 1>
  <Text -16 6 7 #0f766e 0 "TMUX6112">
  <.ID -24 -52 SW>
</Symbol>
<Components>
  <Port CTL_P 1 100 170 -46 -10 0 0 "1" 1 "analog" 0 "v" 0 "" 0>
  <Port CONT_A 1 280 170 33 -10 1 2 "2" 1 "analog" 0 "v" 0 "" 0>
  <Port CTL_N 1 100 230 -46 -10 0 0 "3" 1 "analog" 0 "v" 0 "" 0>
  <Port CONT_B 1 280 230 33 -10 1 2 "4" 1 "analog" 0 "v" 0 "" 0>
  <SpLib X1 1 190 200 -24 50 0 0 "../../component_models/AFE_SWITCHES.lib" 1 "TMUX6112_SW" 1 "auto" 0 "" 0>
</Components>
<Wires>
  <100 170 160 170 "" 0 0 0 "">
  <220 170 280 170 "" 0 0 0 "">
  <100 230 160 230 "" 0 0 0 "">
  <220 230 280 230 "" 0 0 0 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
</Paintings>
