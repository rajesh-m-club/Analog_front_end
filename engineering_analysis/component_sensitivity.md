# Component Sensitivity & Gain-Switching Analysis — AFE-PRD-001

## 1. Gain Accuracy & Tolerance Sensitivity
For $G_{total} = \left(1 + \frac{2R}{R_G}\right)\left(\frac{R_F}{R_{IN}}\right)$:
$$\frac{\Delta G_{total}}{G_{total}} \approx \frac{2R}{R_G + 2R}\left(\frac{\Delta R}{R} - \frac{\Delta R_G}{R_G}\right) + \left(\frac{\Delta R_F}{R_F} - \frac{\Delta R_{IN}}{R_{IN}}\right)$$
- At high $G_1$ ($2R \gg R_G$), gain error depends directly on $\Delta R / R - \Delta R_G / R_G + \Delta G_2 / G_2$.
- **Un-calibrated gain error** with $0.1\%$ resistors can reach $\pm 0.4\%$ worst-case ($\pm 0.2\%$ RSS).
- **Post-calibration gain error** ($\le 0.1\%$ target) is limited by:
  1. **Temperature drift** over $0-50\text{ }^\circ\text{C}$ ($\Delta T = \pm 25\text{ }^\circ\text{C}$ from $25\text{ }^\circ\text{C}$):
     - With $\pm 25\text{ ppm/}^\circ\text{C}$ discrete resistors (worst-case opposite sign $= 50\text{ ppm/}^\circ\text{C}$): $50 \times 25 = 1250\text{ ppm} = \mathbf{0.125\%}$ -> EXCEEDS $0.1\%$!
     - With `Susumu RG` ($\pm 5\text{ ppm/}^\circ\text{C}$) + `LT5400` ($0.2\text{ ppm/}^\circ\text{C}$ tracking): $10 \times 25 = 250\text{ ppm} = \mathbf{0.025\%}$ -> EASILY PASSES $0.1\%$!
  2. **Switch On-Resistance ($R_{on}$) & $R_{on}(T)$ drift:**
     - If $R_G = 10\text{ }\Omega$ and switch `TMUX6112` ($R_{on} = 120\text{ }\Omega$) is placed in series with $R_G$, $R_{on}$ dominates $R_G$ and drifts $\sim +0.4\%/^\circ\text{C}$ ($\Delta R_{on} \approx 12\text{ }\Omega$ over $\Delta T = 25\text{ }^\circ\text{C}$ -> catastrophic gain error!).
     - Even with `ADG1412` ($R_{on} = 1.5\text{ }\Omega$): at $R_G = 10\text{ }\Omega$, $1.5\text{ }\Omega$ is $15\%$ of total $R_G$, and a $0.4\%/^\circ\text{C}$ drift on $1.5\text{ }\Omega$ causes $\Delta G/G \approx \frac{1.5 \times 0.1}{11.5} = 1.3\%$ over $25\text{ }^\circ\text{C}$!!
     - **Solution (Kelvin / 4-Terminal Gain Switching or High-Value $R$ + Reed Relay):**
       1. Use **Kelvin-connected mux / separate force-sense switching** (feedback tap after switch, OR switch the feedback tap using high-Z op-amp input/separate gain networks so $R_{on}$ carries zero current!) — wait: in a 3-op-amp INA, the current through $R_G$ IS the signal current, so switching $R_G$ directly puts $R_{on}$ in series unless you switch the **Stage-1 feedback tap** or use **separate Stage-1 resistor strings with low-Ron switches in high-Z nodes** OR **electromechanical reed relays** ($R_{on} \approx 0.05-0.1\text{ }\Omega$, drift $< 1\text{ m}\Omega$, $C \approx 1\text{ pF}$ — standard practice in HIOKI precision instruments!).
       2. Alternatively, keep $R_G \ge 100\text{ }\Omega$ by using $R = 5\text{ k}\Omega$? No, $R=5\text{ k}\Omega$ adds $e_n$ and $C_{inv}$ pole! Keeping $R = 500\text{ }\Omega$ with reed relays (or Kelvin-switched post-amplifier gain $G_2/G_3$ where $R_{in} \ge 1\text{ k}\Omega$ and switch sits at the op-amp virtual ground or non-inverting tap carrying zero current!) eliminates $R_{on}$ error completely!

## 2. Power Dissipation & Thermal EMF
- Dual `OPA211` ($3.6\text{ mA/ch} \times 2$ on $\pm 5\text{ V}$ = $72\text{ mW}$) + `OPA2210` ($1.7\text{ mA}$ = $17\text{ mW}$) or `OPA828` ($5.5\text{ mA}$ = $55\text{ mW}$) -> Total AFE quiescent power $\approx \mathbf{90-130\text{ mW}}$.
- Low self-heating ($\Delta T_J < 5\text{ }^\circ\text{C}$) minimizes thermoelectric Seebeck EMF at input solder joints ($\sim 1-3\text{ }\mu\text{V}/^\circ\text{C}$ copper-solder thermal gradient).

## 3. Source Impedance Sensitivity ($10\text{ }\Omega$ to $10\text{ k}\Omega$)
| $R_s$ (diff) | Thermal Noise ($\text{nV}/\sqrt{\text{Hz}}$) | `OPA211` $i_n \cdot R_{s,\text{leg}}$ ($\text{nV}/\sqrt{\text{Hz}}$) | `OPA211` $I_{os}\cdot R_{s,\text{leg}}$ Offset ($\mu\text{V}$) | `OPA2210` $I_{os}\cdot R_{s,\text{leg}}$ Offset ($\mu\text{V}$) | `OPA828` $I_{os}\cdot R_{s,\text{leg}}$ Offset ($\mu\text{V}$) |
|---:|---:|---:|---:|---:|---:|
| $10\text{ }\Omega$ | 0.41 | 0.012 | 0.18 | 0.0015 | <0.001 |
| $100\text{ }\Omega$ | 1.29 | 0.120 | 1.75 | 0.015 | <0.001 |
| $1\text{ k}\Omega$ | 4.07 | 1.202 | 17.5 | 0.15 | <0.001 |
| $10\text{ k}\Omega$ | 12.87 | 12.02 | 175.0 | 1.50 | <0.001 |

Look at that quantitative trade-off at $R_s = 10\text{ k}\Omega$:
- `OPA211` ($I_{os} \approx 35\text{ nA}$, $i_n = 1.7\text{ pA}/\sqrt{\text{Hz}}$) suffers $175\text{ }\mu\text{V}$ bias-induced offset and $12\text{ nV}/\sqrt{\text{Hz}}$ current noise at $R_s = 10\text{ k}\Omega$, whereas at nominal $R_s = 100\text{ }\Omega$ its bias offset is only $1.75\text{ }\mu\text{V}$ and current noise is $0.12\text{ nV}/\sqrt{\text{Hz}}$!
- `OPA2210` ($I_B = 0.3\text{ nA}$, $i_n = 1.5\text{ pA}/\sqrt{\text{Hz}}$) eliminates DC bias offset ($1.5\text{ }\mu\text{V}$ at $10\text{ k}\Omega$), and `OPA828` (JFET, $I_B = 1\text{ pA}$, $i_n = 1.2\text{ fA}/\sqrt{\text{Hz}}$) eliminates BOTH bias offset and current noise at $10\text{ k}\Omega$, at the penalty of $4.0\text{ nV}/\sqrt{\text{Hz}}$ voltage noise ($5.66\text{ nV}/\sqrt{\text{Hz}}$ pair).
