# Noise Analysis & Spectral Budget — AFE-PRD-001

## 1. Exact Noise Transfer Functions of the Three-Op-Amp INA

For Stage 1 ($U_1, U_2$ with feedback resistors $R_{1a}=R_{1b}=R$ and gain resistor $R_G$, $G_1 = 1 + 2R/R_G$), and Stage 2 ($U_3$ with $R_{IN}, R_F$, $G_2 = R_F/R_{IN}$):

### 1.1 Source Thermal Noise ($R_s = R_{s+} + R_{s-}$)
At $T = 300\text{ K}$ ($k_B = 1.380649\times 10^{-23}\text{ J/K}$, $4 k_B T = 1.65678\times 10^{-20}\text{ V}^2/\text{Hz}$):
- Nominal $R_s = 50\text{ }\Omega + 50\text{ }\Omega = 100\text{ }\Omega$:
  $$e_{n,R_s} = \sqrt{4 k_B T R_s} = \mathbf{1.287\text{ nV}/\sqrt{\text{Hz}}}$$
- Sensitivity sweep:
  - $10\text{ }\Omega$: $0.407\text{ nV}/\sqrt{\text{Hz}}$
  - $1\text{ k}\Omega$: $4.070\text{ nV}/\sqrt{\text{Hz}}$
  - $10\text{ k}\Omega$: $12.872\text{ nV}/\sqrt{\text{Hz}}$ (exceeds $5\text{ nV}/\sqrt{\text{Hz}}$ target due to source physics alone!)

### 1.2 Input Op-Amp Voltage Noise ($e_{n1}, e_{n2}$) including $1/f$ Corner
Each input op-amp's voltage noise appears directly at its non-inverting input, so their uncorrelated powers add RTI:
$$e_{n,\text{op12,RTI}}^2(f) = e_{n1}^2(f) + e_{n2}^2(f) = 2 e_{n,\text{flat}}^2 \left(1 + \frac{f_{ce}}{f}\right)$$

### 1.3 Input Op-Amp Current Noise ($i_{n1}, i_{n2}$)
Let $Z_{s+}$ and $Z_{s-}$ be the total impedances seen at the non-inverting pins ($R_{s\pm} + R_{\text{prot}}$) and note the inverting-node impedances also convert inverting-pin current noise $i_{n-}$ into output voltage:
- Non-inverting current noise RTI:
  $$e_{n,i+,\text{RTI}}^2(f) = i_{n1+}^2(f) R_{s+,eff}^2 + i_{n2+}^2(f) R_{s-,eff}^2$$
- Inverting current noise flows through $R \parallel (R_G/2)$? Let's be exact! A current $i_{n1-}$ injected at $U_1(-)$ flows entirely through $R_{1a}$ (since $V_{in+}, V_{in-}$ are fixed, $V_{inv1} = V_{in+}$ so $I_{RG}$ is fixed!), producing $V_{o1,\text{err}} = i_{n1-} R$! Divided by $G_1$:
  $$e_{n,i-,\text{RTI}}^2(f) = 2 \left(\frac{i_{n-}(f)\, R}{G_1}\right)^2$$
  Because $R \le 2.5\text{ k}\Omega$ and $G_1 \ge 10$, $R/G_1 \le 250\text{ }\Omega$, so $i_{n-} R / G_1$ is small ($\le 0.43\text{ nV}/\sqrt{\text{Hz}}$ for `OPA211`).

### 1.4 Gain-Setting Resistor ($R_G$) and Feedback Resistor ($R$) Noise — EXACT DERIVATION
- **Noise of $R_G$:** Place a voltage noise source $v_{n,RG} = \sqrt{4 k_B T R_G}$ in series with $R_G$. Current $v_{n,RG}/R_G$ flows through both $R_{1a}$ and $R_{1b}$, yielding $V_{o1} - V_{o2} = v_{n,RG} \frac{2R}{R_G} = (G_1 - 1) v_{n,RG}$. Referred to input (divided by $G_1$):
  $$e_{n,RG,\text{RTI}} = \frac{G_1 - 1}{G_1} \sqrt{4 k_B T R_G} \approx \sqrt{4 k_B T R_G}$$
- **Noise of $R_{1a}$ and $R_{1b}$:** Place $v_{n,R1a} = \sqrt{4 k_B T R}$ in series with $R_{1a}$ (between $U_1(-)$ and $U_1$ out). Because $V_{inv1}$ is held at $V_{in+}$, $v_{n,R1a}$ appears at $V_{o1}$ with **gain 1**! Referred to input (divided by $G_1$):
  $$e_{n,R1ab,\text{RTI}} = \frac{\sqrt{2 \cdot 4 k_B T R}}{G_1}$$
  Look at that crucial result: $R_{1a}, R_{1b}$ thermal noise is **divided by $G_1$**, whereas $R_G$ thermal noise is **NOT divided by $G_1$** (multiplied by $(G_1-1)/G_1$)!
  - Example ($R = 1.5\text{ k}\Omega$):
    - Mode 1 ($G_1=10 \implies R_G = 333.3\text{ }\Omega$): $e_{n,RG,\text{RTI}} = 0.9 \times 2.35 = 2.11\text{ nV}/\sqrt{\text{Hz}}$; $e_{n,R1ab,\text{RTI}} = \frac{7.05}{10} = 0.71\text{ nV}/\sqrt{\text{Hz}}$.
    - What if $R = 1.0\text{ k}\Omega$?
      Mode 1 ($G_1=10, R_G=222.2\text{ }\Omega$): $e_{n,RG} = 1.73\text{ nV}/\sqrt{\text{Hz}}$; $e_{n,R1ab} = 0.575\text{ nV}/\sqrt{\text{Hz}}$.
    - What if $R = 500\text{ }\Omega$ (or $499\text{ }\Omega$)?
      Mode 1 ($G_1=10, R_G=111.1\text{ }\Omega$): $e_{n,RG} = 1.22\text{ nV}/\sqrt{\text{Hz}}$; $e_{n,R1ab} = 0.41\text{ nV}/\sqrt{\text{Hz}}$!
      Mode 2 ($G_1=100, R_G=10.1\text{ }\Omega$): $e_{n,RG} = 0.40\text{ nV}/\sqrt{\text{Hz}}$!
      Mode 3 ($G_1=200, G_2=5 \implies R_G=5.025\text{ }\Omega$): $e_{n,RG} = 0.29\text{ nV}/\sqrt{\text{Hz}}$!

### 1.5 Difference Amplifier Stage ($U_3, R_{IN}, R_F$) Noise
For a 4-resistor difference amp ($G_2 = R_F / R_{IN}$):
- Noise gain of $U_3$ is $1 + G_2$: $v_{no,U3} = (1 + G_2) e_{n3}(f)$.
- Resistor noise at $U_3$ output (each pair $R_{IN1}, R_{F1}$ and $R_{IN2}, R_{F2}$):
  $$v_{no,\text{res2}}^2 = 2 \cdot 4 k_B T \left[ R_F + G_2^2 R_{IN} \right] = 2 \cdot 4 k_B T R_F (1 + G_2)$$
  (Wait: verify! For $R_{IN1}, R_{F1}$: $v_{no}^2 = 4kTR_F + G_2^2 (4kTR_{IN}) = 4kTR_F(1+G_2)$. And for the positive leg $R_{IN2}\parallel R_{F2}$ with gain $1+G_2$: $(1+G_2)^2 \cdot 4kT \frac{R_{IN} R_F}{R_{IN}+R_F} = (1+G_2)^2 \cdot 4kT \frac{R_F}{1+G_2} = 4kTR_F(1+G_2)$. Sum of both legs = $2 \cdot 4kT R_F (1 + G_2)$! Exact!)
- Referred to AFE input (divided by $G_{total} = G_1 G_2$):
  $$e_{n,\text{stage2,RTI}}^2(f) = \frac{(1+G_2)^2 e_{n3}^2(f) + 2 \cdot 4 k_B T R_F (1+G_2) + 2 (i_{n3} R_F)^2}{G_1^2 G_2^2}$$
  Look at `LT5400-4` ($R_{IN}=R_F=1\text{ k}\Omega, G_2=1$) vs `LT5400-1` ($10\text{ k}\Omega$):
  - With `LT5400-1` ($10\text{ k}\Omega$): $\sqrt{4\cdot 4kT\cdot 10\text{ k}\Omega} = 25.74\text{ nV}/\sqrt{\text{Hz}}$ at output -> $2.57\text{ nV}/\sqrt{\text{Hz}}$ RTI at $G_1=10$!
  - With `LT5400-4` ($1\text{ k}\Omega$): $\sqrt{4\cdot 4kT\cdot 1\text{ k}\Omega} = 8.14\text{ nV}/\sqrt{\text{Hz}}$ at output -> **$0.81\text{ nV}/\sqrt{\text{Hz}}$ RTI** at $G_1=10$!

### 1.6 Protection Network & Power-Supply Noise
- **Protection Network:** Any series protection resistors $R_{p+}, R_{p-}$ in front of $U_1, U_2$ add directly to source thermal noise ($4 k_B T (R_{p+} + R_{p-})$) AND increase current-noise drop! For example, $R_p = 100\text{ }\Omega$ per leg adds $200\text{ }\Omega \implies 1.82\text{ nV}/\sqrt{\text{Hz}}$! Thus precision measurement AFEs either omit series resistors in the low-noise path (or keep $R_p \le 10-22\text{ }\Omega$ with low-leakage shunt clamps).
- **Power-Supply Noise:** Rail noise $e_{n,VDD}(f)$ couples through finite PSRR: $e_{n,ps,\text{RTI}}(f) = e_{n,VDD}(f) / 10^{\text{PSRR}(f)/20}$. With local RC/LDO filtering ($\le 5\text{ nV}/\sqrt{\text{Hz}}$ at 1 kHz) and $\text{PSRR} \ge 80\text{ dB}$, supply noise contribution is $< 0.5\text{ pV}/\sqrt{\text{Hz}}$ at 1 kHz, though high-frequency PSRR roll-off ($\sim 40\text{ dB}$ at 1 MHz) requires $0.1\text{ }\mu\text{F} + 10\text{ }\mu\text{F}$ decoupling close to pins.

## 2. Noise Definitions (Strictly Distinguished)
- **Noise Spectral Density ($e_n(f)$):** Spot RMS noise per root-Hertz ($\text{nV}/\sqrt{\text{Hz}}$).
- **Integrated RMS Noise ($E_{n,\text{rms}}$):** $\sqrt{\int_{f_1}^{f_2} e_n^2(f)\,|H_{norm}(f)|^2\,df}$ ($\mu\text{V}_{\text{rms}}$), computed both over $[0.1\text{ Hz}, 1\text{ MHz}]$ and over the full passband $[0.1\text{ Hz}, 20\text{ MHz}]$.
- **Peak-to-Peak Noise ($E_{n,\text{pp}}$):** $6.6 \times E_{n,\text{rms}}$ (99.9% Gaussian crest factor, $\pm 3.3\sigma$).
- **Output-Referred Noise ($E_{no}$):** Noise measured at $V_{out}$, related to **Input-Referred Noise (RTI)** by $E_{ni}(f) = E_{no}(f) / |A_d(f)|$ (or $E_{no,\text{rms}}/G_{DC}$ when referenced to midband gain).
