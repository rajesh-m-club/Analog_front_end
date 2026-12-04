<Qucs Schematic 26.1.1>
<Properties>
  <View=0,0,500,400,1,0,0>
  <Grid=10,10,1>
</Properties>
<Symbol>
  <.PortSym -40 -20 1 0>
  <.PortSym -40 20 2 0>
  <.PortSym 0 -40 3 270>
  <.PortSym 0 40 4 90>
  <.PortSym 60 0 5 180>
  <Line -20 -40 0 80 #000080 2 1>
  <Line -20 -40 80 40 #000080 2 1>
  <Line -20 40 80 -40 #000080 2 1>
  <Line -40 -20 20 0 #000080 2 1>
  <Line -40 20 20 0 #000080 2 1>
  <Line 0 -40 0 -20 #000080 2 1>
  <Line 0 40 0 20 #000080 2 1>
  <Line -15 -20 10 0 #ff0000 1 1>
  <Line -10 -25 0 10 #ff0000 1 1>
  <Line -15 20 10 0 #000000 1 1>
  <Text 5 -5 8 #000080 0 "OPAx189">
  <.ID -15 -55 X>
</Symbol>
<Components>
  <Port INP 1 100 140 -46 -10 0 0 "1" 1 "analog" 0 "v" 0 "" 0>
  <Port INN 1 280 140 33 -10 1 2 "2" 1 "analog" 0 "v" 0 "" 0>
  <Port VCC 1 100 200 -46 -10 0 0 "3" 1 "analog" 0 "v" 0 "" 0>
  <Port VEE 1 280 200 33 -10 1 2 "4" 1 "analog" 0 "v" 0 "" 0>
  <Port OUT 1 100 260 -46 -10 0 0 "5" 1 "analog" 0 "v" 0 "" 0>
  <SpLib X1 1 190 200 -24 50 0 0 "../../../models/opamp_models/ngspice/OPAX189.LIB" 1 "OPAx189" 1 "auto" 0 "" 0>
</Components>
<Wires>
  <100 140 160 140 "" 0 0 0 "">
  <220 140 280 140 "" 0 0 0 "">
  <100 200 160 200 "" 0 0 0 "">
  <220 200 280 200 "" 0 0 0 "">
  <100 260 160 260 "" 0 0 0 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
</Paintings>
