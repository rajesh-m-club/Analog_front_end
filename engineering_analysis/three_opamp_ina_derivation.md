# Mathematical Derivation — Conventional Three-Op-Amp Instrumentation Amplifier (Architecture A)

## 1. Topology & Node Equations

Architecture A comprises two non-inverting input buffer/gain op-amps ($U_1, U_2$) coupled by feedback resistors $R_{1a}, R_{1b}$ (nominal $R$) and a shared gain-setting resistor $R_G$, followed by a precision four-resistor difference amplifier ($U_3$) with input resistors $R_{IN1}, R_{IN2}$ (nominal $R_{IN}$) and feedback/reference resistors $R_{F1}, R_{F2}$ (nominal $R_F$).

Let the non-inverting inputs be $V_{in+}$ and $V_{in-}$, decomposed into differential and common-mode components:
$$V_{id} = V_{in+} - V_{in-}, \qquad V_{icm} = \frac{V_{in+} + V_{in-}}{2}$$
$$V_{in+} = V_{icm} + \frac{V_{id}}{2}, \qquad V_{in-} = V_{icm} - \frac{V_{id}}{2}$$

### Stage 1 (Input Gain Stage)
Assuming high open-loop gain $A_{OL}(s)$ so virtual short holds ($V_{inv+} \approx V_{in+}$, $V_{inv-} \approx V_{in-}$), the current flowing through $R_G$ from the inverting node of $U_1$ to $U_2$ is:
$$I_G = \frac{V_{in+} - V_{in-}}{R_G} = \frac{V_{id}}{R_G}$$

Because no current enters the inverting terminals of ideal $U_1, U_2$, the output voltages $V_{o1}, V_{o2}$ are:
$$V_{o1} = V_{in+} + I_G R_{1a} = V_{icm} + \frac{V_{id}}{2}\left(1 + \frac{2 R_{1a}}{R_G}\right)$$
$$V_{o2} = V_{in-} - I_G R_{1b} = V_{icm} - \frac{V_{id}}{2}\left(1 + \frac{2 R_{1b}}{R_G}\right)$$

For matched $R_{1a} = R_{1b} = R$:
$$V_{o1} - V_{o2} = V_{id}\left(1 + \frac{2R}{R_G}\right) = G_1 V_{id}, \qquad G_1 = 1 + \frac{2R}{R_G}$$
$$\frac{V_{o1} + V_{o2}}{2} = V_{icm} \quad (\text{unity common-mode gain in Stage 1})$$

**Critical ICMR & Swing Check:**
At Stage 1 outputs, each op-amp sees:
$$V_{o1,2} = V_{icm} \pm \frac{G_1 V_{id}}{2}$$
With $V_{icm} = \pm 0.5\text{ V}$ and nominal full-scale $G_1 V_{id} = \pm 100\text{ mV}$ (if $G_2=1$), $V_{o1,2}$ reaches $\pm 0.55\text{ V}$, well inside $\pm 5\text{ V}$ rails. Under overload (e.g., $\pm 10\text{ mV}$ applied while set to Mode 3 $G_1=200\dots1000$), Stage 1 saturates to $\pm 4.4\text{ V}$ (protecting downstream stages if clamped).

### Stage 2 (Difference Amplifier)
With $R_{IN1}$ from $V_{o2}$ to $U_3(-)$, $R_{F1}$ from $V_{out}$ to $U_3(-)$, $R_{IN2}$ from $V_{o1}$ to $U_3(+)$, and $R_{F2}$ from $U_3(+)$ to $V_{REF}$ ($0\text{ V}$):
$$V_{out} = V_{o1}\left(\frac{R_{F2}}{R_{IN2}+R_{F2}}\right)\left(1 + \frac{R_{F1}}{R_{IN1}}\right) - V_{o2}\left(\frac{R_{F1}}{R_{IN1}}\right)$$

For matched $R_{F1}/R_{IN1} = R_{F2}/R_{IN2} = G_2 = R_F / R_{IN}$:
$$V_{out} = G_2 (V_{o1} - V_{o2}) = G_1 G_2 V_{id} = G_{total} V_{id}$$

## 2. Input Impedance ($Z_{in,dm}$ and $Z_{in,cm}$)
Each op-amp is configured as a non-inverting follower with closed-loop loop gain $T(s) = A_{OL}(s)\beta_1(s)$:
- **Common-mode input impedance per pin:**
  $$Z_{in,cm,\text{pin}}(s) = Z_{cm,op}(s) \parallel \left[Z_{dm,op}(s)\,(1 + T(s))\right] \approx R_{cm,op} \parallel \frac{1}{s C_{cm,op}}$$
  For `OPA211`/`OPA1612`, $R_{cm} \approx 10^9\text{ }\Omega$, $C_{cm} \approx 2\text{ pF}$. At DC: $1\text{ G}\Omega \gg 10\text{ M}\Omega$. At $1\text{ MHz}$: $|Z_{in,cm}| \approx \frac{1}{2\pi (10^6)(2\text{ pF})} = 79.6\text{ k}\Omega$ (capacitive!).
- **Differential-mode input impedance (between $V_{in+}$ and $V_{in-}$):**
  Because differential voltage across each op-amp's inputs is $V_{id}/T(s)$, the differential input impedance of the pair is bootstrapped by $1 + T(s)$:
  $$Z_{in,dm}(s) \approx 2 \cdot Z_{dm,op}(s)\,(1 + T(s)) \parallel \text{stray } C_{diff}$$
  For `OPA211`, $Z_{dm,op} = 20\text{ k}\Omega \parallel 8\text{ pF}$; at DC ($A_{OL} = 130\text{ dB}$, $G_1=10 \implies T = 3.16\times 10^5$), $Z_{in,dm} > 10\text{ G}\Omega$. Note that ESD/protection resistors ($R_{prot}$) and bias-return resistors (if needed for floating sources) appear directly in series/parallel with $Z_{in}$.

## 3. Offset Voltage Propagation & Output Swing
Let input op-amp offsets be $V_{os1}, V_{os2}$, bias currents $I_{b1}, I_{b2}$, source resistors $R_{s+}, R_{s-}$, and difference-stage offset $V_{os3}$ with bias $I_{b3+}, I_{b3-}$:
$$V_{out,err} = G_2\left[G_1 (V_{os1} - V_{os2}) + G_1 (I_{b1} R_{s+} - I_{b2} R_{s-})\right] + (1 + G_2) V_{os3} + \Delta V_{I_{b3}}$$
Referring to the input (RTI):
$$V_{os,\text{RTI}} = (V_{os1} - V_{os2}) + (I_{b1} R_{s+} - I_{b2} R_{s-}) + \frac{1 + G_2}{G_1 G_2} V_{os3} + \frac{R_{F1} I_{b3-} - (R_{IN2}\parallel R_{F2})(1+G_2) I_{b3+}}{G_1 G_2}$$
Note how Stage-1 gain $G_1$ attenuates Stage-2 offset by $G_1$ (specifically $(1+G_2)/(G_1 G_2)$), whereas Stage-1 offset $V_{os1} - V_{os2}$ is **not** attenuated and appears 1:1 RTI!

## 4. Initial Component Values (Baseline Architecture A)
To satisfy low noise, high speed, and low power dissipation on $\pm 5\text{ V}$:
- **Stage 1 Feedback Resistors:** Choose $R = R_{1a} = R_{1b} = \mathbf{450\text{ }\Omega}$ (or $499\text{ }\Omega$ standard E96, let's check both!):
  - With $R = 450\text{ }\Omega$ (two $900\text{ }\Omega$ total):
    - Mode 1 ($G_1 = 10$): $R_G = \frac{2R}{G_1 - 1} = \frac{900}{9} = \mathbf{100\text{ }\Omega}$
    - Mode 2 ($G_1 = 100$): $R_G = \frac{900}{99} = \mathbf{9.091\text{ }\Omega}$ (or with $R = 495\text{ }\Omega \implies R_G = 10\text{ }\Omega$, $G_1=100$; for $R=450\text{ }\Omega$, $R_G=9.09\text{ }\Omega$)
    - Mode 3 ($G_1 = 1000$): $R_G = \frac{900}{999} = \mathbf{0.9009\text{ }\Omega}$ (VERY LOW! At $0.9\text{ }\Omega$, even a $1.5\text{ }\Omega$ switch $R_{on}$ causes $>60\%$ gain error!! And driving $0.9\text{ }\Omega$ at $100\text{ mV}$ peak takes $111\text{ mA}$ — exceeding op-amp output current limit!).
  - **CRITICAL INSIGHT FROM MATH:** Choosing $R = 450\text{ }\Omega$ makes $G_1 = 1000$ require $R_G = 0.9\text{ }\Omega$, which is physically impractical (load current + switch $R_{on}$ error)!
  - Let's check $R = 2.0\text{ k}\Omega$ (E96 $2.00\text{ k}\Omega$):
    - $R_{th}$ of $2\text{ k}\Omega$: $5.75\text{ nV}/\sqrt{\text{Hz}}$? Wait: at $G_1 = 10$, $R \parallel (R_G/2) = 2\text{ k}\Omega \parallel 222.2\text{ }\Omega = 200\text{ }\Omega$ -> only $1.82\text{ nV}/\sqrt{\text{Hz}}$ per leg ($2.57\text{ nV}/\sqrt{\text{Hz}}$ pair? Wait: let's check exact $R_G$ and $R$ noise formula in `noise_analysis.md`!).
    - Even better: if we distribute gain in Mode 3 ($G_1 = 200, G_2 = 5$, or $R = 1.00\text{ k}\Omega$):
      With $R = 1.00\text{ k}\Omega$:
      - $G_1 = 10 \implies R_G = 222.22\text{ }\Omega$ ($I_{load} = 5\text{ mV}/111\text{ }\Omega = 45\text{ }\mu\text{A}$ at $100\text{ mV}$ out!)
      - $G_1 = 100 \implies R_G = 20.20\text{ }\Omega$ ($I_{load} = 50\text{ }\mu\text{A}$ at $100\text{ mV}$ out! Wait: $100\text{ mV} / 2020\text{ }\Omega = 49.5\text{ }\mu\text{A}$ — totally tiny!)
      - $G_1 = 200 \implies R_G = 10.05\text{ }\Omega$ (with $G_2 = 5$ for $G_{total}=1000$!)
      - Even for un-distributed $G_1 = 1000$ with $R = 1\text{ k}\Omega$: $R_G = 2.002\text{ }\Omega$ ($I_{out} = 100\text{ mV}/2002\text{ }\Omega = 50\text{ }\mu\text{A}$ linear, though $2\text{ }\Omega$ is still sensitive to switch $R_{on}$!).
    - Look at $R = 2.49\text{ k}\Omega$ (or $2.25\text{ k}\Omega$ / $2.5\text{ k}\Omega$):
      - $G_1 = 10 \implies R_G = 555.56\text{ }\Omega$
      - $G_1 = 100 \implies R_G = 50.51\text{ }\Omega$
      - $G_1 = 1000 \implies R_G = 5.005\text{ }\Omega$ (or with $G_1=200, G_2=5 \implies R_G = 25.13\text{ }\Omega$!).
      Wait: how much thermal noise does $R = 2.5\text{ k}\Omega$ add?
      At $G_1 = 10$: $Z_{\text{inv}} = R \parallel (R_G/2) = 2500 \parallel 277.8 = 250\text{ }\Omega$ per amp, wait — actually let's derive the exact noise transfer function of $R$ and $R_G$ in `theory/noise_analysis.md`! Because $R$ and $R_G$ see **different** noise gains!
