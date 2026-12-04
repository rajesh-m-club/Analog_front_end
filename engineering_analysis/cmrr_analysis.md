# Common-Mode Rejection Ratio (CMRR) Analysis — AFE-PRD-001

## 1. Analytical CMRR Derivation for Architecture A (3-Op-Amp INA)

Total input-referred common-mode error arises from three distinct mechanisms:
$$\frac{1}{\text{CMRR}_{\text{total}}(s)} = \frac{1}{\text{CMRR}_{\text{in}}(s)} + \frac{1}{G_1(s)\,\text{CMRR}_{\text{diff}}(s)} + \frac{\Delta Z_{\text{in,source}}(s)}{Z_{in,cm}(s)}$$

### 1.1 Stage-1 Intrinsic CMRR ($\text{CMRR}_{\text{in}}$)
For two input amplifiers $U_1, U_2$:
$$V_{id,\text{cm,err}} = \frac{V_{icm}}{\text{CMRR}_1(s)} - \frac{V_{icm}}{\text{CMRR}_2(s)}$$
If $U_1$ and $U_2$ are dual-matched on the same die (e.g. `OPA2211` or `OPA1612`), $\text{CMRR}_1$ and $\text{CMRR}_2$ partially track at DC, though worst-case uncorrelated difference is bounded by $1/\text{CMRR}_{\text{spec}}(s)$. At $1\text{ MHz}$, op-amp intrinsic CMRR typically drops from $120\text{ dB}$ (DC) to $55-70\text{ dB}$, becoming a primary bottleneck for the $60\text{ dB}$ @ $1\text{ MHz}$ target.

### 1.2 Stage-2 Difference Amplifier Resistor-Ratio Mismatch ($\text{CMRR}_{\text{diff}}$)
Let the four resistors of Stage 2 have nominal ratio $G_2 = R_F / R_{IN}$, with fractional mismatches:
$$R_{IN1} = R_{IN}(1+\delta_1), \quad R_{F1} = R_F(1+\delta_2), \quad R_{IN2} = R_{IN}(1+\delta_3), \quad R_{F2} = R_F(1+\delta_4)$$
Applying $V_{o1} = V_{o2} = V_{cm}$ to Stage 2:
$$V_{out,cm} = V_{cm}\left[\frac{R_{F2}}{R_{IN2}+R_{F2}}\left(1+\frac{R_{F1}}{R_{IN1}}\right) - \frac{R_{F1}}{R_{IN1}}\right]$$
For small mismatches ($\delta_i \ll 1$), expanding to first order yields:
$$A_{c,\text{diff}} = \frac{V_{out,cm}}{V_{cm}} \approx \frac{G_2}{1 + G_2}\left(\delta_1 - \delta_2 - \delta_3 + \delta_4\right)$$
Dividing by differential gain $G_2$ gives the exact difference-stage CMRR due to resistor mismatch:
$$\text{CMRR}_{\text{diff,res}} = \frac{G_2}{|A_{c,\text{diff}}|} \approx \frac{1 + G_2}{|\delta_1 - \delta_2 - \delta_3 + \delta_4|}$$

**Worst-Case vs. Statistical (Monte Carlo) Bounds:**
- **Discrete $0.1\%$ resistors ($\epsilon = 10^{-3}$):** Worst-case $|\Sigma \delta| = 4\epsilon = 0.004 \implies \text{CMRR}_{\text{diff,wc}} = \frac{1+G_2}{0.004}$. At $G_2=1$, $\mathbf{54.0\text{ dB}}$! Even with $G_1 = 10$, total DC CMRR is only $\mathbf{74.0\text{ dB}}$ — **FAILS $\ge 100\text{ dB}$ by 26 dB!**
- **Discrete $0.01\%$ resistors ($\epsilon = 10^{-4}$):** Worst-case $|\Sigma \delta| = 4\times 10^{-4} \implies \text{CMRR}_{\text{diff,wc}} = 5000$ ($74.0\text{ dB}$) at $G_2=1$, or $\mathbf{94.0\text{ dB}}$ at $G_1=10$ (still short of 100 dB worst-case!).
- **Monolithic Matched Network (`LT5400` A-Grade, $0.01\%$ ratio matching guaranteed):**
  Datasheet guarantees $\text{CMRR}_{\text{diff}} \ge \mathbf{86\text{ dB}}$ (at $G_2=1$, equivalent to $|\Sigma \delta| \le 10^{-4}$ across the quad!). Combined with Stage 1 gain:
  - Mode 1 ($G_1=10$): $86 + 20 = \mathbf{106\text{ dB}}$ (clears 100 dB DC target!)
  - Mode 2 ($G_1=100$): $86 + 40 = \mathbf{126\text{ dB}}$ (limited by $U_1, U_2$ intrinsic CMRR ~120 dB)
  - Mode 3 ($G_1=200\dots1000$): $>132\text{ dB}$ (limited by $U_1, U_2$ intrinsic CMRR)

### 1.3 High-Frequency CMRR Degradation Mechanisms
1. **Stray Capacitance on Stage-2 Summing Nodes ($C_{p+}, C_{p-}$):**
   Even a $0.3\text{ pF}$ parasitic imbalance across $R_F = 1\text{ k}\Omega$ ($G_2=1$) produces $\Delta \beta / \beta \approx j\omega R_F \Delta C / 2$. At $1\text{ MHz}$:
   - With $R_F = 10\text{ k}\Omega$ (`LT5400-1`), $2\pi (10^6)(10\text{ k}\Omega)(0.3\text{ pF}) \approx 0.019 \implies \text{CMRR}_{\text{diff}} \approx \mathbf{34\text{ dB}}$! Even with $G_1=10$, $\mathbf{54\text{ dB} < 60\text{ dB}}$!
   - With $R_F = 1\text{ k}\Omega$ (`LT5400-4`), $2\pi (10^6)(1\text{ k}\Omega)(0.3\text{ pF}) \approx 0.0019 \implies \text{CMRR}_{\text{diff}} \approx \mathbf{54\text{ dB}}$, and with $G_1=10$, **$\mathbf{74\text{ dB} > 60\text{ dB}}$**!
   This proves why $1\text{ k}\Omega$ (`LT5400-4`) is vastly superior to $10\text{ k}\Omega$ (`LT5400-1`) for 1 MHz CMRR AND noise!
2. **Source Impedance + Input Capacitance Imbalance:**
   With $R_{s+} - R_{s-} = \Delta R_s$ or $C_{in+} - C_{in-} = \Delta C_{in}$:
   $$A_{c,\text{front}}(s) = s (R_{s+}\Delta C_{in} + \Delta R_s C_{in})$$
   At $R_s = 10\text{ k}\Omega$ ($5\text{ k}\Omega$/leg) and $\Delta C_{in} = 1\text{ pF}$, at $1\text{ MHz}$: $|A_c| = 2\pi(10^6)(5000)(10^{-12}) = 0.0314 \implies \mathbf{30.1\text{ dB}}$!
3. **Stage-1 $R_G$ Node Stray Capacitance ($C_{RG,gnd}$):**
   Because the $R_G$ node swings with $V_{icm}$, parasitic capacitance from $R_G$ (or switch $C_{off}$/$C_{on}$) to ground draws common-mode current $I_{cm} = j\omega C_{RG} V_{icm}$, which splits unevenly if $R_{1a} \ne R_{1b}$ or $C_{stray}$ is asymmetric.
