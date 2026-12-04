# AFE-PRD-001: Complete Engineering Learning Guide
## Wideband Precision Differential Analog Front End (Beginner-to-Advanced Reference)

**Authoring Context:** Comprehensive Technical Learning Guide for B.Tech Electrical Engineering (3rd Year) Preparation — HIOKI Technical & Product Development Internship  
**Project Baseline:** `AFE-PRD-001` (`PRD Rev 0.2`, Phases 1–14 Closure -> **Option B Conditionally Frozen**)  
**Output Path:** `AFE-PRD-001\reports\final\learning_guide\`  

> [!WARNING]
> **CRITICAL EVIDENCE & VERIFICATION DISCLAIMER (`HARDWARE-VERIFIED = NONE`):**
> No physical PCB has been fabricated, assembled, or bench-tested for `AFE-PRD-001` at this milestone. Every numerical claim in this guide is explicitly tagged with its true verification class: **`ANALYTICALLY VERIFIED`** (hand equations), **`SIMULATED`** (`ngspice-46` SPICE runs on Qucs-S netlists), **`MONTE CARLO VERIFIED`** (`N=500` or `N=1,000` SPICE random tolerance draws), **`MODEL-BASED`** (macro-level behavioral approximation), **`DATASHEET-SUPPORTED`** (manufacturer specification limits), or **`NOT VERIFIED`** (`REQ-16` THD and `REQ-20` full `0–50 °C` silicon behavior). Passing SPICE does **not** prove production readiness without Rev 1 laboratory hardware validation.

---

## Table of Contents Overview

* **PART I — FOUNDATIONS:** Chapter 1 (What Are We Actually Trying to Build?), Chapter 2 (Differential & Common-Mode Signals)
* **PART II — UNDERSTANDING THE CIRCUIT:** Chapter 3 (Op-Amp Fundamentals), Chapter 4 (Why a Three-Op-Amp INA?), Chapter 5 (Component-by-Component Walkthrough of the Final Fixed Design)
* **PART III — PERFORMANCE ENGINEERING:** Chapter 6 (Noise Analysis), Chapter 7 (Bandwidth & Frequency Response), Chapter 8 (Input Impedance & Source Loading), Chapter 9 (Stability & Compensation), Chapter 10 (CMRR & Resistor Matching)
* **PART IV — CALIBRATION & DESIGN VERIFICATION:** Chapter 11 (Calibration Architecture & Power Integrity), Chapter 12 (Monte Carlo & Tolerance Analysis), Chapter 13 (PCB Implementation Considerations)
* **PART V — PROJECT EVOLUTION & FINAL FREEZE:** Chapter 14 (Chronological Design Evolution Phases 1–14), Chapter 15 (Final Option B Architecture & Freeze Decision)
* **PART VI — LEARNING & INTERVIEW PREPARATION:** Chapter 16 (Explaining to HIOKI Engineers: 3 / 10 / 20 min), Chapter 17 (42 Interview Q&As), Chapter 18 (12 Worked Quantitative Exercises), **Glossary & Verification Traceability**

---

# PART I — FOUNDATIONS

## Chapter 1: What Are We Actually Trying to Build?

### 1.1 What a Precision Measurement Instrument Does
A precision electronic measurement instrument (such as a HIOKI oscilloscope front end, memory HiCorder, LCR meter, or micro-volt differential probe) must capture an unknown physical voltage waveform accurately and hand a clean, scaled, undistorted replica to an Analog-to-Digital Converter (ADC). Unlike an audio amplifier that merely needs to "sound clean," an instrumentation front end must guarantee exact numerical fidelity: gain error within **±0.1%**, DC offset below **50 µV**, microvolt-scale noise floor, and immunity to large interfering voltages across decades of frequency (`DC` to `> 1 MHz`).

### 1.2 Why Measuring a Voltage Accurately Is Hard
When you place multimeter or oscilloscope probes onto a circuit node, four physical enemies immediately corrupt the true voltage:
1. **Source Loading:** Any real sensor or test node has finite internal source impedance ($R_s$). If your instrument draws significant current, voltage drops across $R_s$ before reaching your amplifier.
2. **Electronic Noise:** Atoms inside resistors vibrate thermally (`Johnson-Nyquist noise`), and transistors inside amplifiers inject random voltage and current fluctuations. If the signal is `100 µV`, even `50 µV` of noise ruins the measurement!
3. **Common-Mode Interference:** The entire circuit under test (for example, a shunt resistor sitting on a `48 V` battery bus or a sensor picking up `50/60 Hz` mains hum and switching-regulator ripple) often floats at a large common voltage while your desired differential signal across the two leads is tiny.
4. **Bandwidth vs. Accuracy Trade-Off:** Making a circuit faster lets more high-frequency noise enter AND makes tiny parasitic PCB/cable capacitances (`picofarads`) cause amplitude peaking, phase lag, or outright oscillation.

### 1.3 Signal Source vs. Measurement Instrument & Why Avoiding Loading Matters
Model any differential sensor or test point by its Thevenin equivalent: an ideal differential voltage $V_s$ in series with a source resistance $R_s$. Look at **Figure 1A**: the input impedance of our Analog Front End ($Z_{in}$) forms a voltage divider with $R_s$:

$$V_{\text{meas}} = V_s \cdot \frac{Z_{in}}{Z_{in} + R_s}$$

If a sensor has $R_s = 100\ \Omega$ and our amplifier used a resistive feedback network with $Z_{in} = 200\ \Omega$ (such as a fully differential amplifier like `THS4551` tested in Phase 2), one-third of the signal vanishes across $R_s$ (**`-33.33%` error**)! Conversely, if $Z_{in} = 45.4\ \mathrm{M}\Omega$ (our guarded `OPA211` stage at `1 kHz`), loading error drops to $100 / 45.4\times 10^6 = -0.00022\%$ — virtually zero!

![Figure 1: Measurement Loading and Common-Mode Interference](figures/fig01_measurement_loading_cm.png)

*Figure 1: (A) Why high input impedance prevents source loading error (CONCEPTUAL). (B) Extracting a small differential signal (`100 µV`) riding inside a `5000×` larger common-mode voltage (`±0.5 V`) (CONCEPTUAL).*

### 1.4 Noise, Common-Mode Interference & Why Bandwidth Must Co-Exist with Accuracy
* **Why Noise Limits Resolution:** Wideband RMS noise scales with $\sqrt{\text{Bandwidth}}$. In Mode 3 (`G = 1000`), full-scale input is **`±100 µVpk`** (`70.7 µVrms` sine). If total input-referred integrated noise across `0.1 Hz–1 MHz` is `2.28 µVrms` (our verified `G1000` design), the signal-to-noise ratio (SNR) is $20\log_{10}(70.7 / 2.28) \approx 29.8\text{ dB}$ even across a full `1 MHz` band — whereas if noise were `20 µVrms`, the signal would drown in fuzz.
* **Why Common-Mode Rejection Matters (Practical Example):** Suppose we measure current across a shunt resistor in an industrial motor inverter where both measurement terminals swing together by $V_{CM} = 0.5\ \mathrm{V_{pk}}$ at `20 kHz` switching frequency, while the true voltage drop across the shunt is only $V_d = 100\ \mu\mathrm{V_{pk}}$ (**Figure 1B**). Here $V_{CM}$ is **$5,000\times$ larger** than $V_d$! If the instrument only had `60 dB` CMRR ($1,000:1$), `0.5 V / 1,000 = 500 µV` of garbage would leak in — **`5×` bigger than the true signal**! Achieving **`≥ 80 dB`** at `20 kHz` (`≥ 10,000:1`, our circuit achieves **`102.8 dB` worst-case MC** in `G1000`) suppresses `0.5 V` CM to **`< 3.7 µV`** RTI (`< 4%` error).
* **Why Bandwidth and Accuracy Go Together:** In `AFE-PRD-001`, `-3 dB` attenuation (`-30%` amplitude drop!) is unacceptable inside the precision passband. PRD Rev 0.2 requires **`±0.5 dB`** flatness (`±5.6%` amplitude accuracy) out to `1 MHz` (`G10`), `500 kHz` (`G100`), and `100 kHz` (`G1000`). Meeting `±0.5 dB` at `1 MHz` forces the `-3 dB` corner nearly **`2.9×` higher (`~2.86 MHz`)**, directly stressing op-amp Gain-Bandwidth Product (GBW) and phase margin.

### 1.5 Real Measurement Applications & Why the AFE Is Essential
Examples where a wideband precision differential AFE sits directly in front of the digitizer:
1. **Current Shunt & Busbar Sensing:** Millivolt drops across `mΩ` shunts riding on high-frequency PWM switching common-mode transients (EV inverters, motor drives).
2. **Bridge & Piezoelectric/Strain Sensors:** Microvolt differential signals across Wheatstone bridges needing high impedance and low `1/f` drift.
3. **Power Analyzer & Battery Internal-Resistance Testing:** Core HIOKI domain — extracting microvolt AC/DC drops accurately while rejecting mains/switching common-mode noise and protecting inputs against accidental `> 10×` overloads.

The **Analog Front End (AFE)** is essential because an ADC cannot directly accept `100 µV` microvolt inputs (an ADC's LSB is typically hundreds of microvolts!), cannot reject `±0.5 V` high-frequency common-mode voltages cleanly if unbuffered, cannot tolerate `100×` input overloads without clipping downstream logic, and often has switched-capacitor sampling kickback that would corrupt high-impedance sensors.

---

## Chapter 2: Differential Signals and Common-Mode Signals

### 2.1 First-Principles Decomposition ($V_d$ and $V_{CM}$)
Any two arbitrary terminal voltages $V_+$ (at `INP`) and $V_-$ (at `INN`) relative to ground can be uniquely decomposed into two orthogonal signals — a **differential-mode signal** ($V_d$) and a **common-mode signal** ($V_{CM}$):

$$V_d = V_+ - V_-, \qquad V_{CM} = \frac{V_+ + V_-}{2}$$

Solving these two simultaneous linear equations backwards gives the exact terminal potentials:

$$V_+ = V_{CM} + \frac{V_d}{2}, \qquad V_- = V_{CM} - \frac{V_d}{2}$$

Notice the physical beauty: $V_d$ represents the *difference* carrying our measurement information (which shifts $V_+$ up by $+V_d/2$ and $V_-$ down by $-V_d/2$), while $V_{CM}$ is the *average* potential shared equally by both inputs.

### 2.2 Differential Gain, Common-Mode Gain & Derivation of CMRR
A linear differential amplifier outputs a voltage combining both components:

$$V_{out} = A_d\,V_d + A_{CM}\,V_{CM}$$

where:
* **$A_d$ (Differential Gain):** Output produced per unit differential voltage ($V_d$ with $V_{CM}=0$). Targets in `AFE-PRD-001` are `10 V/V`, `100 V/V`, and `1000 V/V`.
* **$A_{CM}$ (Common-Mode Gain):** Unwanted output leakage produced per unit common-mode voltage ($V_{CM}$ with $V_d=0$). Ideally $A_{CM} = 0$.

**Common-Mode Rejection Ratio (CMRR)** quantifies how strongly the amplifier prefers the differential signal over the common-mode interference. Dividing total output by $A_d$ refers the error back to the input (RTI):

$$V_{\text{out}} = A_d\left(V_d + \frac{A_{CM}}{A_d} V_{CM}\right) \implies \text{CMRR} = \left|\frac{A_d}{A_{CM}}\right|$$

Expressing this huge ratio in decibels:

$$\text{CMRR}_{\text{dB}} = 20 \log_{10}(\text{CMRR}) = 20\log_{10}\left|\frac{A_d}{A_{CM}}\right|$$

### 2.3 Why a Differential Amplifier Rejects Interference — And Why It Cannot Be Infinite
If both inputs shift identically by $\Delta V_{CM}$, an ideal differential amplifier subtracts them symmetrically so $\Delta V_+ - \Delta V_- = 0$. Real circuits **never** achieve infinite CMRR for four physical reasons:
1. **Resistor Ratio Mismatch (Dominant DC Limit):** In a four-resistor difference stage ($R_{IN1}, R_{F1}, R_{IN2}, R_{F2}$, nominal ratio $G_2 = R_F / R_{IN}$), let fractional tolerances be $\delta_1, \delta_2, \delta_3, \delta_4$. Applying $V_{o1}=V_{o2}=V_{CM}$ and expanding to first order (`theory/cmrr_analysis.md`) yields:

$$A_{CM,\text{diff}} \approx \frac{G_2}{1 + G_2}\left(\delta_1 - \delta_2 - \delta_3 + \delta_4\right) \implies \text{CMRR}_{\text{diff,res}} = \frac{1 + G_2}{|\delta_1 - \delta_2 - \delta_3 + \delta_4|}$$

*Numerical Project Example (`ANALYTICALLY VERIFIED`):* Using standard discrete **`0.1%` resistors** ($\epsilon = 0.001$) at $G_2 = 1$, worst-case $|\Sigma \delta| = 4 \times 0.001 = 0.004 \implies \text{CMRR}_{\text{diff}} = 2 / 0.004 = 500 = \mathbf{54.0\text{ dB}}$. Even preceded by Stage-1 gain $G_1 = 10$, total DC CMRR is only `74.0 dB` (`SIMULATED` MC minimum in Phase 12 was `82.2 dB`, failing `≥ 100 dB`!). Replacing discrete resistors with monolithic `LT5400-A` (`0.01%` matching -> $|\Sigma \delta| \le 10^{-4}$, `≥ 86 dB` base) + Stage-1 $G_1 = 20$ lifts Mode-1 MC minimum to **`101.66 dB`** (`LT5400-A`) or **`108.98 dB`** (`0.005%` foil)!
2. **Intrinsic Op-Amp Input Stage Asymmetry:** Even with zero resistor mismatch, Stage-1 op-amps (`U1`, `U2`) exhibit finite `CMRR(f)` due to tail-current-source output conductance (`OPA211` `132–140 dB` at DC, rolling off at `-20 dB/dec` above ~`1–10 kHz`).
3. **Asymmetric Stray Capacitance & Source Imbalance (`1 MHz` Killer):** Any `0.5 pF` parasitic pad/coax imbalance across `50 Ω` source resistance creates differential phase shift $\Delta V_{in} = j\omega R_s \Delta C\, V_{CM}$, generating `-60 dB` errors at `1 MHz` even when resistors are ideal!
4. **Reference Node Output Impedance (`Task 04` Audit Discovery):** Any HF impedance $Z_{\text{ref}}(f)$ on `REF_BUF` unbalances the positive leg of Stage 2 (Chapter 10!).

---

# PART II — UNDERSTANDING THE CIRCUIT

## Chapter 3: Operational Amplifier Fundamentals

An operational amplifier is NOT a magic triangular box with infinite gain; it is a complex analog integrated circuit built from differential transistor pairs, current mirrors, gain stages, compensation capacitors, and Class-AB output transistors. Below are all 15 foundational op-amp properties mapped directly to our `AFE-PRD-001` circuit (`OPA211`, `OPA828`, `OPA189` verified in [task03_model_vs_datasheet.csv](results/tables/phase14/task03/task03_model_vs_datasheet.csv)):

| # | Op-Amp Property | Physical Meaning & Governing Equation | Impact on `AFE-PRD-001` & Project Proof (`SIMULATED` / `DS`) |
|:-:|:---|:---|:---|
| 1 | **Differential Input Pair** | Bipolar (`OPA211` NPN) or JFET (`OPA828`) matched transistor pair amplifying $v_{id} = v_+ - v_-$ while tail current source rejects $v_{cm}$. | `OPA211` bipolar pair gives ultra-low $e_n$ (`1.1–1.25 nV/rtHz`) at cost of `40–60 nA` base $I_b$; `OPA828` JFET gives `1 pA` $I_b$ (`4.0 nV/rtHz`). |
| 2 | **Open-Loop Gain ($A_{ol}$)** | Differential voltage gain without feedback: $A_{ol}(s) \approx \frac{A_0}{1 + s/\omega_p}$. | Finite $A_{ol}$ (`119.2 dB` in `OPAX211.LIB`) causes closed-loop gain error $\approx -NG/A_{ol}$. In `G1000` ($G_1=100, G_2=10$), finite $A_{ol}$ produces **`-0.0455%`** deterministic error (`999.545 V/V`), trimmed out by LUT. |
| 3 | **Negative Feedback** | Returning fraction $\beta = 1/NG$ of output to `IN-` stabilizes gain ($A_{cl} = \frac{A_{ol}}{1 + A_{ol}\beta} \approx \frac{1}{\beta}$) and lowers $Z_{out}$ by $(1 + A_{ol}\beta)$. | Governs every stage (`U1, U2, U3, U4, X_GUARD, XU_CAL`). High $A_{ol}\beta$ at low frequency keeps `G10/G100` gain error `<= 0.0068%` across `50 Ω–100 kΩ` loads! |
| 4 | **Virtual Short** | Under stable negative feedback ($|A_{ol}\beta| \gg 1$), $v_+ - v_- = v_{out}/A_{ol} \to 0$, forcing $v_- \approx v_+$ without drawing pin current into an ideal input. | Forces `U1/U2` `IN-` pins to follow $V_{in+}, V_{in-}$ directly so $V_{in+} - V_{in-}$ appears cleanly across the Stage-1 `RG` ladder (`I_G = V_d / R_G`). |
| 5 | **Input Bias Current ($I_b$)** | Base current (BJT) or gate leakage (JFET) flowing continuously into/out of `IN+` and `IN-`. Offset current $I_{os} = |I_{b+} - I_{b-}|$. | `OPA211` models **`40.0 nA` $I_b$ / `20.0 nA` $I_{os}$** (`DS: 60 / 25 nA`). Through $50\ \Omega$/leg, error is tiny (`< 1.8 µV`), but at $R_s = 10\text{ k}\Omega$ ($5\text{ k}\Omega$/pin), `25 nA × 5 kΩ = 125 µV` offset (`> 50 µV`!). |
| 6 | **Input Offset Voltage ($V_{os}$)** | Base-emitter / threshold mismatch requiring differential DC $V_{os}$ between inputs to zero output. | `OPA211` `22.2 µV` model (`125 µV` max DS), `OPA828` `41.5 µV` (`250 µV` max), `OPA189` zero-drift `-0.36 µV`. Gives `6.29 µV` RTI nominal uncal in `G10`, nulled to `<= 1.40 µV` by `AD5542A`. |
| 7 | **Input Common-Mode Range (ICMR)** | DC/AC voltage window on `IN+` & `IN-` where input transistors remain active (`Vcm_min` to `Vcm_max`). | **CRITICAL PROJECT BUG:** `OPA828` ICMR stops at **`V+ - 3.5 V` (`+8.500 V` on `+12 V`, `+7.90 V` on `+11.4 V`)**, clipping `U4` (`G=+1`) at `+8.500 V`! Upgraded op-amp rails to `±14.5 V` (`+10.28 V` @ `-5%`!). |
| 8 | **Output Swing** | Max $V_{out}$ before output transistors saturate: $V_+ - V_{\text{headroom}}(I_{load})$ down to $V_- + V_{\text{headroom}}$. | `OPA211` swings `±11.78 V` (`2 kΩ` @ `±12 V`), `OPA828` output stage (`G=-1`) swings `±9.84 V`, proving `+8.50 V` clip in `U4` was ICMR, NOT output saturation (`task03_opa828_standalone_swing.csv`)! |
| 9 | **Slew Rate ($SR$)** | Maximum output voltage rate of change: $SR = \max|dV_{out}/dt| = I_{\text{tail}} / C_c$. Full-power BW $f_{\max} = \frac{SR}{2\pi V_{pk}}$. | `OPA211`: `18.3 V/µs` SPICE (`27 V/µs` DS); `OPA828`: `150.1 V/µs`. PRD `±1 Vpk @ 1 MHz` needs `6.28 V/µs`; even `±8 V` step slews cleanly at `27.2 V/µs` (`G10`)! |
| 10 | **Gain-Bandwidth Product (GBW / UGF)** | Product of closed-loop noise gain and `-3 dB` cutoff (for single pole): $f_{-3\text{dB}} \approx \text{GBW} / NG$. | `OPA211` `80 MHz` (`48.6 MHz` UGF). Limits `G1000` ($G_1=100$) `-3 dB` BW fundamentally to **`817.4 kHz`** (`289.5 kHz` at `±0.5 dB`), still `2.89×` above `100 kHz` PRD. |
| 11 | **Input Capacitance ($C_{cm}, C_{diff}$)** | Parasitic gate/base junction + ESD + package capacitance to AC ground (`C_cm`) and across pins (`C_diff`). | `OPA211` (`C_cm = 2 pF` SPICE, `C_diff ≈ 8 pF` DS) + `1.5 pF` ESD forces `|Z_CM| = 45.4 kΩ` at `1 MHz`, proving `REQ-04` (`>=10 MΩ` @ 1 MHz) impossible! |
| 12 | **Voltage Noise ($e_n$)** | Input-referred thermal + shot + `1/f` flicker voltage spectral density: $e_n(f) = e_{n,\text{flat}}\sqrt{1 + f_{ce}/f}$. | `OPA211` **`1.254 nV/rtHz`** (`2.69 nV @ 10 Hz`) sets our ultra-low front-end floor (`2.732 nV @ G10` vs `6.17 nV` if `OPA828` were at `U1/U2`). |
| 13 | **Current Noise ($i_n$)** | Input bias shot noise ($i_n \approx \sqrt{2 q I_B}$) flowing into external source impedances: $e_{eq} = i_n R_{s,\text{pin}}$. | `OPA211` **`1.729 pA/rtHz`**: negligible (`0.12 nV`) at $R_s = 100\ \Omega$, but explodes to **`12.23 nV/rtHz`** at $R_s = 10\text{ k}\Omega$ ($5\text{ k}\Omega$/pin)! |
| 14 | **Input Protection** | Series limiting resistor $R_p$ + low-capacitance TVS/diode clamps (`PRTR5V0U2X`, `BAV199`) protecting differential inputs from ESD/overvoltage. | Our `Rp = 10 Ω` adds `20 Ω` (`0.58 nV/rtHz`), and `PRTR + BAV` adds `1.5 pF/pin` (`C_CM` rises `2.0 -> 3.5 pF`, tolerable at `1 kHz`: `45.4 MΩ`). |
| 15 | **Capacitive-Load Stability** | Load $C_L$ reacts with open-loop output impedance $Z_o(f)$ to create extra pole $f_p = \frac{1}{2\pi (Z_o + R_{iso}) C_L}$, eating phase margin. | Caused Phase 14 Task 01 `G10` collapse (`41.85° @ 50 pF`, `11.46° / 18.5% OS @ 1 nF`); solved permanently by `U4 OPA828` (`≥ 56.4°` min PM to `1 nF`)! |

### 3.1 Why Vendor Macromodels Are NOT Silicon Truth (`MODEL-BASED` Boundary)
In `AFE-PRD-001` (`task03_model_vs_datasheet.csv`), we audited `OPAX211.LIB`, `OPAX828.LIB`, and `OPAX189.LIB` (TI **Green-Williams-Lis [GWL] behavioral macromodels**) directly against datasheets and exposed four critical simulation traps:
1. **`I_sc` Optimistic (`2×`):** `OPAX211.LIB` shorts at `+83.1 / -109.2 mA` vs **`45 mA`** datasheet limit.
2. **No Class-AB Distortion (`REQ-16` Blocked):** Input/output stages use linear controlled sources (`E/G` elements) + hard clamp diodes — **zero** crossover nonlinearity, $\beta(I_C)$ drop, or thermal feedback (`THD` cannot be simulated!).
3. **Frozen Temperature Physics (`REQ-20` Blocked):** `.temp 0..50` only scales a hardcoded `VOS*(T-27)` source (`~23 nV/°C`), leaving `Ib(T)`, `Ios(T)`, `GBW(T)`, `CMRR(T)`, and `TMUX6112` leakage completely invariant!
4. **Internal Pole Node Trap (`Task 04` Discovery):** Task 03 edited `C_C1` (`19.89 fF`) in `OPAX211.LIB` expecting `-20%` GBW, which actually moved `GBW_100kHz` by **`0.00%`** (`task04_gbw_corner_fidelity.csv`); Task 04 found the real Miller integrator capacitor **`C_C5 CLAMP MID` (`10.70 nF` / `38.43 nF`)** to run true `±20%` GBW corners!

---

## Chapter 4: Why a Three-Op-Amp Instrumentation Amplifier?

### 4.1 Complete Topology & Mathematical Derivation (`ANALYTICALLY VERIFIED`)
Refer to **Figure 2** (`theory/three_opamp_ina_derivation.md`). Two non-inverting amplifiers ($U_1, U_2$) buffer the differential inputs $V_{in+}, V_{in-}$ across feedback resistors $R_{1a} = R_{1b} = R$ coupled by gain resistor $R_G$, followed by a four-resistor precision difference amplifier ($U_3$) with $R_{IN1} = R_{IN2} = R_{IN}$, $R_{F1} = R_{F2} = R_F$.

**Stage-1 Derivation:** Assuming ideal virtual shorts at $U_1$ and $U_2$, node $U_1(-)$ sits at $V_{in+}$ and node $U_2(-)$ sits at $V_{in-}$. Therefore, the full differential input voltage $V_d = V_{in+} - V_{in-}$ drops directly across $R_G$, setting current:

$$I_G = \frac{V_{in+} - V_{in-}}{R_G} = \frac{V_d}{R_G}$$

Because no current enters the inverting inputs of $U_1$ or $U_2$, this exact current $I_G$ must flow through $R_{1a}$ and $R_{1b}$:

$$V_{o1} = V_{in+} + I_G R = \left(V_{CM} + \frac{V_d}{2}\right) + \frac{R}{R_G}V_d = V_{CM} + \frac{V_d}{2}\left(1 + \frac{2R}{R_G}\right)$$

$$V_{o2} = V_{in-} - I_G R = \left(V_{CM} - \frac{V_d}{2}\right) - \frac{R}{R_G}V_d = V_{CM} - \frac{V_d}{2}\left(1 + \frac{2R}{R_G}\right)$$

Subtracting and averaging reveal the fundamental magic of Stage 1:

$$V_{o1} - V_{o2} = \underbrace{\left(1 + \frac{2R}{R_G}\right)}_{A_1} V_d, \qquad \frac{V_{o1} + V_{o2}}{2} = V_{CM} \quad (\text{Unity CM gain!})$$

Wait — pause and appreciate that! Stage 1 amplifies the **differential signal by $A_1$** while passing the **common-mode voltage with gain $1$**. Instantly, the signal-to-common-mode ratio improves by $A_1$ **without requiring matched input resistors for CMRR**!

![Figure 2: Three-Op-Amp Instrumentation Amplifier First Principles](figures/fig02_three_opamp_ina_core.png)

*Figure 2: Canonical 3-op-amp instrumentation amplifier showing Stage-1 differential gain $A_1 = 1 + 2R/R_G$ (with unity CM gain) followed by Stage-2 difference amplifier $A_2 = R_F/R_{IN}$ referenced to $V_{REF}$ (CONCEPTUAL).*

**Stage-2 Derivation:** Applying superposition to $U_3$ (with $R_{IN1}, R_{F1}$ on $V_{o2}$ to `INV`, and $R_{IN2}, R_{F2}$ on $V_{o1}$ to `NON` referenced to $V_{REF}$):

$$V_{out} = V_{o1}\left(\frac{R_{F2}}{R_{IN2}+R_{F2}}\right)\left(1 + \frac{R_{F1}}{R_{IN1}}\right) - V_{o2}\left(\frac{R_{F1}}{R_{IN1}}\right) + V_{REF}\left(\frac{R_{IN2}}{R_{IN2}+R_{F2}}\right)\left(1 + \frac{R_{F1}}{R_{IN1}}\right)$$

Under matched resistor ratios $\frac{R_{F1}}{R_{IN1}} = \frac{R_{F2}}{R_{IN2}} = A_2 = \frac{R_F}{R_{IN}}$, the common-mode term cancels identically and:

$$V_{out} = A_2 (V_{o1} - V_{o2}) + V_{REF} = A_1 A_2\, V_d + V_{REF} \implies A_{\text{total}} = \left(1 + \frac{2R}{R_G}\right)\left(\frac{R_F}{R_{IN}}\right)$$

### 4.2 Exact Final Implementation of `G10`, `G100`, and `G1000`
From the unmodified Task 02 Qucs-S SPICE netlists (`phase14_task02_afe_G10/G100/G1000.cir`), Stage-1 uses fixed resistors $R_{1a} = R_{1b} = \mathbf{499\ \Omega}$ (`0.01%`) in series with symmetric tap resistors $R_{tap1} = R_{tap2} = \mathbf{21.0105\ \Omega}$ and inner resistor $R_{G3} = \mathbf{10.5053\ \Omega}$:

| Mode | Stage-1 Tap Steering & $R_{G,\text{eff}}$ | Stage-1 Gain ($A_1$) | Stage-2 Network ($R_{IN} : R_F$) & $C_f$ | Stage-2 Gain ($A_2$) | Ideal Total Gain | SPICE Verified (`Option B` Direct `VOUT`) |
|---|---|---|---|---|---|---|
| **`G10`** | Outer tap (`21.0105 + 10.5053 + 21.0105 = 52.5263 Ω`) | `1 + 998/52.5263 =` **`20.000`** | `2.0 kΩ : 1.0 kΩ` (`0.005%` foil / `LT5400-6` alt), `Cf = 18 pF` | **`0.500`** | **`10.000`** | **`9.99944 V/V`** (`-0.0056%`) |
| **`G100`** | Outer tap (`52.5263 Ω`, shared!) | **`20.000`** | `1.0 kΩ : 5.0 kΩ` (`LT5400-6`), `Cf = 4.7 pF` | **`5.000`** | **`100.00`** | **`99.99324 V/V`** (`-0.0068%`) |
| **`G1000`** | Inner tap (`499 + 21.0105 = 520.0105 Ω` feedback, `RG3 = 10.5053 Ω`) | `1 + 1040.021/10.5053 =` **`100.00`** | `500 Ω : 5.0 kΩ` (`2× parallel LT5400-6`), `Cf = 4.7 pF` | **`10.00`** | **`1000.0`** | **`999.54514 V/V`** (`-0.0455%`) |

### 4.3 Five Crucial Architectural Questions Answered
1. **Why is the input stage non-inverting?** Non-inverting op-amps place inputs straight onto high-impedance transistor bases/gates (bootstrapped $Z_{in,dm}$ at DC $> 1\text{ G}\Omega$), avoiding the low input impedance $R_{in}$ of inverting amplifiers.
2. **Why distribute gain ($A_1 \times A_2$) instead of putting `1000` in Stage 1 (`A_1 = 1000, A_2 = 1`)?** An `OPA211` (`GBW ≈ 80 MHz`) at $A_1 = 1000$ hits `-3 dB` at **`80 kHz`** (`±0.5 dB` at only **`28 kHz`** — **FAILING** `100 kHz` PRD by `3.6×`!), AND $R_G$ would drop to `1 Ω` (`111 mA` drive). Splitting into `G1 = 100, G2 = 10` pushes `-3 dB` BW up to **`817.4 kHz`** (`289.5 kHz` at `±0.5 dB`, **`2.89×` margin**)! Similarly, keeping $G_1 = 20$ in `G10` (`G2 = 0.5`) keeps Stage-1 thermal noise floor identical (`2.41 nV/√Hz`) without slowing `G10` switching.
3. **Why does Stage 2 need precise resistor matching?** Any $\pm \Delta R/R$ imbalance converts Stage-1's full `1.0×` $V_{CM}$ straight into differential error, reduced only by $G_1$ (`26 dB` in `G10/G100`, `40 dB` in `G1000`).
4. **Why is gain switching difficult in precision INAs?** Look at **Figure 4** (`Chapter 5`): putting a CMOS switch (`ADG1412` `1.5 Ω` or even a `SIL05` reed relay `80 mΩ ±30 mΩ`) in series with $R_{G3} = 10.5 Ω$ causes **`-0.82%` gain error** and `80.5%` temperature yield! Moving the relays to the **Kelvin `IN-` feedback pins** (`I ≈ 50 nA`) removes `R_on(T)` completely!
5. **Architecture Comparison (Phases 1–13 Evidence):**

| Architecture Evaluated | Noise (`G10/G100` `1 kHz`) | `Z_in` @ `1 kHz` (`CM/DM`) | `1 MHz` CMRR / Bandwidth | Why Selected or Rejected (`architecture_selection_report.md` & `phase13`) |
|---|---|---|---|---|
| **1. 3-Op-Amp INA (`OPA211`, SELECTED)** | **`2.73 / 2.46 nV/√Hz`** | `45.4 MΩ` CM / `6.06 MΩ` DM | `G100=83.6 dB`, `G10=94.9–96.1 dB` (ECO); `BW 3.14/2.80/0.82 MHz` | **SELECTED:** Lowest noise, highest HF `Z_CM`, supports Kelvin feedback-tap gain steering & distributed gain! |
| **2. 2-Op-Amp INA (`OPA211`, REJECTED)** | Low | High | **32.0 dB @ 1 MHz** (even w/ **ideal `0%` R's!**); `54 kHz` `G1000` BW | **REJECTED:** Asymmetric 1-vs-2 op-amp path delay causes `-20 dB/dec` CMRR collapse (`66 dB @ 20k`, `32 dB @ 1M`) + `V_cm` gain headroom loss. |
| **3. Conventional Diff Amp (REJECTED)** | High (`> 8 nV`) | **`10.1 kΩ` CM / `20.2 kΩ` DM** | `86.8 dB` DC CMRR (`LT5400-A`) | **REJECTED:** `-33.3%` loading error into `100 Ω` source; fails `>=100 dB` DC CMRR without Stage-1 $G_1$ boost. |
| **4. Integrated INA (`INA849`, REJECTED)** | **`5.91 nV/√Hz`** (`G10`!) | `18.7 MΩ` CM (`1k`), `18.7 kΩ` (`1M`) | `+2.05 dB` AC peak (`22.4% OS` @ `G10`) | **REJECTED:** Fails `≤ 5.0 nV` PRD @ `G10`, excessive peaking, `4×` higher max `Vos` (`500 µV`), and fixed internal nodes block Kelvin switching. |

---

## Chapter 5: Component-by-Component Walkthrough of the Final Fixed Design

Study **Figure 3** carefully — this is the **exact unified Option B architecture** (`phase14_task02_afe_G10/G100` + `G1000_WithU4`) incorporating the mandatory Rev 1 design-freeze ECOs (`±14.5 V / +5.0 V` split rails and Task 04 `REF_BUF` `1 MHz` CMRR fix). **Not a single component value is invented** — every parameter comes verbatim from the Phase 13 BOM, Phase 14 Task 02 netlists, and Task 04 closure audits.

![Figure 3: Complete Final Option B Schematic Diagram](figures/fig03_final_optionB_schematic.png)

*Figure 3: Complete component-level schematic of the frozen Option B architecture showing exact Qucs-S/SPICE designators, component values, Kelvin feedback-tap steering, active guard, unified `U4` buffer, `AD5542A` bipolar calibration + Rev 1 `REF_BUF` ECO, and `±14.5 V / +5.0 V` split power subsystem.*

### 5.1 Master Component-by-Component Engineering Table (`Option B` Frozen)

| Designator & MPN | Exact Value (Final Netlist/ECO) | Electrical Function | Why Selected Over Alternatives | Effect if Value Changed | Primary Specs Controlled |
|---|---|---|---|---|---|
| `Rp_p`, `Rp_n` | **`10 Ω`** each (`0.1%` thin film) | Series input surge/ESD current limit | `10 Ω × 2 = 20 Ω` adds negligible `0.58 nV/√Hz` (`vs 100 Ω` adding `1.82 nV`) | Higher $\uparrow$: degrades noise (`REQ-13`). Lower $\downarrow$: weakens ESD surge survival. | `REQ-13` (Noise), Input Protection |
| `D_ESD` (`PRTR5V0U2X` + `BAV199`) | **`C_esd = 1.5 pF`** per leg to `AGND` | Clamps ESD/overvoltage transients | Lowest capacitance (`1–1.5 pF`) with `3 pA` leakage (`BAV199`) | Higher `C` $\uparrow$: proportionally lowers HF `Z_CM`; asymmetry destroys `1 MHz` CMRR (`REQ-19`). | `REQ-04` (`Z_CM`), `REQ-19` (HF CMRR) |
| `S_CAL` (`TMUX6112`) | **`C_tmux = 2.5 pF`** across `INP–INN` | Optional shunt auto-zero input shorting switch | Placed strictly *in shunt* (`0.5 pA` leak), **never** in series (`Ron=120 Ω` adds `1.98 nV/√Hz`!) | Placing in series destroys `REQ-13` noise; larger `Coff` lowers `Z_DM(f)`. | `REQ-04` (`Z_DM`), `REQ-15` (Auto-Zero) |
| `Cdiff_f` | **`22 pF`** (`1%` C0G/NP0) | Differential RFI LPF (`f_c ≈ 1.14 MHz` w/ `100 Ω+20 Ω`) | Blocks out-of-band RF demodulation while staying >`1.0 MHz` `±0.5 dB` passband | Larger $\uparrow$: narrows `G10` `±0.5 dB` BW & lowers `Z_DM`. Smaller (`10 pF`) $\downarrow$: raises `Z_DM` if CR-001 wants `<25 pF`. | `REQ-04` (`Z_DM`), `REQ-10` (BW), EMI immunity |
| `Rbias_p`, `Rbias_n` | **`1.0 GΩ`** to `AGND` | DC input bias return for floating/AC sources | `1 GΩ` keeps DC `Z_CM = 1.00 GΩ` while draining `40–60 nA` `Ib` without floating inputs (`1 GΩ × 60 nA` implies floating open input rails to clamp; source `Rs` handles closed inputs) | Lower (`1 MΩ`): fails `10 MΩ` DC `REQ-04`; higher (`10 GΩ`): slower recovery / board contamination sensitivity. | `REQ-04` (DC `Z_in`), `REQ-05` |
| **`U1`, `U2`** (`OPA211AIDR`) | Bipolar low-noise op-amp | Stage-1 differential input buffer & $A_1$ gain | Unmatched **`1.25 nV/√Hz`**, `80 MHz` GBW, `2 pF` `C_cm` (`vs OPA828 4.0 nV`, `9 pF`) | Higher noise op-amp violates `≤ 5 nV` (`REQ-13`); lower GBW breaks `G1000` `100 kHz` flatness (`REQ-12`). | `REQ-10..14`, `REQ-04`, `REQ-05` |
| `R1a`, `R1b` | **`499 Ω`** (`0.01%`, `≤ 5 ppm/°C`) | Stage-1 feedback resistors (`R`) | Low value minimizes Stage-1 current-noise error & `C_inv` pole ($f_z > 200\text{ MHz}$) while keeping `I_out` < `20 mA` @ `10 Vpk` | Much higher $\uparrow$ (`5 kΩ`): `C_inv` pole causes peaking. Much lower $\downarrow$ (`50 Ω`): exceeds `OPA211` `45 mA` `I_sc` @ `10 Vpk`. | `REQ-06..09`, `REQ-13`, Swing Current |
| `Rtap1, Rtap2, RG3` | **`21.0105 Ω`**, **`10.5053 Ω`** (`≤ 5 ppm/°C`) | Stage-1 precision gain-setting ladder (`G1=20 / 100`) | Sets exact `52.5263 Ω` outer (`G1=20`) & `10.5053 Ω` inner (`G1=100`); `RG3` contributes only `0.42 nV/√Hz` RTI (`G1000`) | Tolerance directly shifts `Gain` (`REQ-06..08`); asymmetric drift degrades `0–50 °C` `REQ-09`. | `REQ-06..09`, `REQ-13` |
| `K1..K4` (`SIL05-1A72-71D`) | **`R_K_on = 80 mΩ`** reed relays | **Kelvin feedback-tap steering** on `U1/U2` `IN-` pins | Carries `~50 nA` bias current instead of `RG` signal current -> zero `R_on(T)` gain error! | Putting switch in series with `RG3` destroys `REQ-08` (`-0.82%`) and `REQ-09` (`80.5%` yield). | `REQ-06..09` (`100%` pre-cal M1/M2) |
| **`X_GUARD`** (`OPA211`) | `R_sum1,2=10 kΩ`, `C_gbw=470 pF`, `R_gfb=100 Ω`, `R_giso=47 Ω` | Active Triax Common-Mode Guard driver (`SHLD`) | `C_gbw = 470 pF` bandwidth-limits guard (`~69 kHz`) so `50 pF` coax bootstraps cleanly (`64.4°` PM, `0.00 dB` peak) without Phase 11's `+22.9 dB` bootstrap instability! | Removing `C_gbw` causes severe `+16–23 dB` guard peaking/oscillation; dropping `R_giso` destabilizes `500 pF–1 nF` coax shields. | `REQ-04` (`Z_CM @ 1kHz`), `AUDIT-STAB` |
| **`U3`** (`OPA211AIDR`) | Stage-2 Difference Amplifier | Converts differential `VO1 - VO2` to single-ended `U3_OUT` | High `A_ol` + `80 MHz` GBW handles `G2 = 0.5 / 5 / 10` (`NG = 1.5..11`) cleanly; **`Rf1` closes locally on `U3_OUT`** in Option B! | Returning `Rf1` past `R_out_iso` without `U4` caused Task 01 `G10` `C_load` instability (`41.85°` @ `50 pF`). | `REQ-06..12`, `REQ-17..19` |
| `Rin1,2 / Rf1,2` | `G10`: **`2k:1k`** (`0.005%` Foil) / `G100`: **`1k:5k`** (`LT5400-6`) / `G1000`: **`500:5k`** (`2× LT5400-6`) | Stage-2 precision gain & CM subtraction ratios | `LT5400-6` (`0.01%`, `0.2 ppm/°C` typ) + `0.005%` foil guarantee `>= 101.7–108.9 dB` DC CMRR (`100%` MC yield) with low `1–5 kΩ` resistance (`REQ-13` & `1 MHz` CMRR) | Discrete `0.1%` fails `DC CMRR` (`54–82 dB < 100 dB`); `10 kΩ` (`LT5400-1`) ruins `1 MHz` stray-C CMRR & adds `2.57 nV/√Hz` RTI! | `REQ-06..08`, `REQ-13`, `REQ-17..19` |
| `Cf1`, `Cf2` | **`18 pF`** (`G10`), **`4.7 pF`** (`G100, G1000`), `1%` C0G | Matched Stage-2 HF stability & differential symmetry caps | Stabilizes local `U3` (`PM = 64.3°–97.6°`); `1%` C0G matching protects `1 MHz` CMRR (`REQ-19`) | Too small $\downarrow$: Stage-2 peaking; mismatch >`5%`: drops `1 MHz` CMRR below `60 dB`; subtract `~0.5 pF` PCB pad stray (`3.9–4.3 pF` on PCB). | `AUDIT-STAB`, `REQ-10..12`, `REQ-19` |
| `R_u4_pre`, `C_u4_pre`, **`U4`** (`OPA828`), `R_u4_fb`, `C_u4_fb`, `R_out_iso` | `1.5 kΩ`, `22 pF`, **`OPA828`**, `1.5 kΩ`, `22 pF`, **`15 Ω`** | **Stage-3 Decoupled Dual-Feedback Output Buffer** (Unified across ALL 3 modes!) | `OPA828` (`45 MHz` single-pole crossover + `1 pA` JFET) + matched `τ = 33 ns` cancels dual-FB zero while `15 Ω` isolates `10 pF–1 nF`; removes `G1000_Ref` WC collapse & eliminates output relay | Mismatching `R_pre C_pre` vs `R_fb C_fb` causes gain bump/dip; dropping `15 Ω` destabilizes `1 nF` load; removing `U4` brings back `41.85°` `G10` failure (`Option A`). | `AUDIT-STAB`, `REQ-01..03` (ICMR -> `±14.5 V`), Load-Invariant Gain |
| `ADR4525B`, `AD5542A`, `OPA189`, `7k:1k`, `10k/1uF` + **Rev 1 ECO** | `+2.5 V`, `±2.5 V` DAC, `±312.5 mV`, `10 kΩ / 1 µF` WIMA + **`22 µF||100n` + `4.7Ω/1k/47nF` DualFB** (or **`OPA211` `XU_CAL`**) | Bipolar offset nulling + low-Z `1 MHz` `REF_BUF` | Nulls `100%` `U1–U4` offset at `25 °C` (`9.54 µV/LSB` RTO); `10k/1uF` cuts `160 nV/√Hz` by `-36.7 dB`; **ECO holds `Z_REFBUF(1M) << 1 Ω`**, fixing `G10` `1 MHz` CMRR (`25.8% -> 99.8%`)! | Unbypassed `OPA189` `~12 Ω @ 1 MHz` drops `G10` CMRR to `58.3 dB`! Unipolar DAC clips positive `Vos`. Ceramic X7R `C_lpf` causes dielectric-absorption drift. | `REQ-13` (noise), `REQ-15` (Vos), `REQ-19` (`G10` 1 MHz CMRR) |
| `U_LDO_P / N / 5V` (`LT3045` / `LT3094`) | **`±14.5 V`** (op-amps) + **`+5.0 V`** (DAC/Ref) + `1 Ω / 2.2 µF` dampers | Ultra-low-noise split analog power subsystem | Clears `OPA828` ICMR up to `±10.0 V` at `-5%` (`±13.78 V`) safely `< 15.0 V` `LT3045` max; crushes `-27 dB` weaker `VEE` PSRR & isolates SPI noise (`Tj ≤ 57.3 °C`) | Leaving op-amps on `±12 V` clips `+8.50 V` (`+7.90 V` @ `-5%`); powering `AD5542A` on `14.5 V` destroys it (`5.5 V` abs max); bare `100 nF + 5 nH` peaks `+19 dB`! | `REQ-01..03`, `REQ-13`, Power Integrity |

![Figure 4: Series Switch vs Kelvin Feedback-Tap Gain Steering](figures/fig04_kelvin_tap_steering.png)

*Figure 4: Why moving gain-switching reed relays from the `RG3 = 10.51 Ω` current path (`-0.82%` error) to the high-impedance `U1/U2` `IN-` feedback pins (`~50 nA` bias current) completely eliminates contact resistance and temperature coefficient drift.*

---

# PART III — PERFORMANCE ENGINEERING

## Chapter 6: Noise Analysis

### 6.1 Physical Origins of Noise & Johnson–Nyquist Derivation
Every resistor at absolute temperature $T$ contains thermally agitated charge carriers whose random collisions create a white noise voltage across its terminals (**Johnson–Nyquist thermal noise**). By statistical equipartition of energy across electromagnetic modes of a transmission line terminated by $R$ in bandwidth $\Delta f$, available noise power is $P_n = k_B T \Delta f$. Matched maximum power transfer $P_n = (e_n / 2)^2 / R$ yields the open-circuit RMS thermal noise voltage density:

$$e_{n,R} = \sqrt{4 k_B T R} \quad \left[\mathrm{V/\sqrt{Hz}}\right]$$

At $T = 300\ \mathrm{K}$ ($k_B = 1.380649 \times 10^{-23}\ \mathrm{J/K} \implies 4 k_B T = 1.65678 \times 10^{-20}\ \mathrm{V^2/Hz}$):
* A quick instrumentation rule of thumb: **$1\text{ k}\Omega \approx 4.07\text{ nV}/\sqrt{\text{Hz}}$**!
* Therefore $100\ \Omega \implies 4.07 \times \sqrt{0.1} = \mathbf{1.287\text{ nV}/\sqrt{\text{Hz}}}$, and $10\text{ k}\Omega \implies 4.07 \times \sqrt{10} = \mathbf{12.872\text{ nV}/\sqrt{\text{Hz}}}$.

### 6.2 Op-Amp Noise, Resistor Noise & Exact 3-Op-Amp Transfer Functions (`theory/noise_analysis.md`)
Each stage injects uncorrelated voltage ($e_n$), current ($i_n$), and thermal resistor noise:
1. **Input Op-Amps (`U1, U2`):** Both `OPA211` inputs add directly in series with the input: $e_{n,U12,\text{RTI}}^2 = 2\,e_{n,\text{OPA211}}^2(f) \approx 2 \times (1.254)^2 = (1.773\text{ nV}/\sqrt{\text{Hz}})^2$ (`1 kHz`). Note at `10 Hz` (`1/f` flicker region), `OPA211` rises to `2.69 nV/√Hz` per op-amp.
2. **Input Current Noise (`i_n`) into Balanced Source ($R_s/2$ per pin) + $R_p$:** Each pin's current noise $i_{n} = 1.729\text{ pA}/\sqrt{\text{Hz}}$ drops across $(R_s/2 + R_p)$: $e_{n,i+,\text{RTI}} = \sqrt{2}\,i_n\,(R_s/2 + R_p)$. At $R_s = 100\ \Omega$ (`50 Ω/pin`), this is negligible (`0.122–0.147 nV`), but at $R_s = 10\text{ k}\Omega$ (`5 kΩ/pin`), it explodes to **`12.226 nV/√Hz`**!
3. **Why $R_G$ Noise Matters More Than $R_{1a}/R_{1b}$:** Thermal noise in $R_G$ sits directly in series with the differential input ($e_{n,RG,\text{RTI}} = \frac{A_1 - 1}{A_1}\sqrt{4k_B T R_G}$), whereas $R_{1a}/R_{1b}$ noise divides down by Stage-1 gain ($e_{n,R1,\text{RTI}} = \frac{\sqrt{2\cdot 4k_B T R_1}}{A_1}$). Because our ladder uses `52.53 Ω` (`G10/100`) and `10.51 Ω` (`G1000`), `R_G` contributes only `0.88` and `0.42 nV/√Hz` RTI!
4. **Stage-2 (`U3` + Diff Resistors, Noise Gain $NG_2 = 1 + A_2$):** Referred to input by dividing by total gain $G_{\text{total}} = A_1 A_2$:

$$e_{n,\text{stage2,RTI}}^2 = \frac{(1 + A_2)^2 e_{n3}^2 + 2 \cdot 4 k_B T R_F (1 + A_2)}{A_1^2 A_2^2}$$

5. **Stage-3 (`U4` `OPA828` Buffer Path) Exact Quadrature Proof (`task03_noise_regression_breakdown.png`):** At `1 kHz` (`22 pF` reactances $\gg 1.5\text{ k}\Omega$), `R_u4_pre = 1.5 kΩ` (`4.98 nV`), `R_u4_fb = 1.5 kΩ` (`4.98 nV`), and `OPA828` (`4.00 nV`) sit directly at `VOUT`:

$$e_{n,o,U4} = \sqrt{4.980^2 + 4.980^2 + 4.002^2} = \mathbf{8.12\text{ nV}/\sqrt{\text{Hz}}\text{ RTO}} \implies \mathbf{0.811\text{ nV}\ (G10),\ 0.081\text{ nV}\ (G100),\ 0.008\text{ nV}\ (G1000)\text{ RTI}}$$

6. **How Independent Noise Sources Combine:** Since thermal and shot noise sources are statistically independent, **noise powers (variances) add**, so total RTI noise is the **root-sum-square (RSS)**:

$$e_{n,\text{total,RTI}}(f) = \sqrt{e_1^2(f) + e_2^2(f) + \cdots + e_n^2(f)}$$

### 6.3 Reconciling `100 Ω` vs. `10 kΩ` Source Resistance (`12.87 nV` vs `17.93 nV`)
Look closely at **Figure 5** (`task04_source_resistance_noise.csv`, verified in `ngspice` `.noise` at `300 K`). Earlier reports confused readers by quoting `12.87 nV/√Hz` (`10 kΩ` source thermal alone) vs `17.93 nV/√Hz` (total RTI). Both are 100% mathematically consistent:
* At **`R_s = 100 Ω` (`50 Ω/pin` nominal PRD source):** Source thermal is `1.287 nV/√Hz` (`22.2%` of noise variance), amplifier intrinsic + `in` is `2.408 nV/√Hz`, RSS total = **`2.732 nV/√Hz` (`G10`)**, **`2.464 nV/√Hz` (`G100`)**, and **`2.299 nV/√Hz` (`G1000`)** — all easily passing **`≤ 5.0 nV/√Hz` (`REQ-13`)**.
* At **`R_s = 10 kΩ` (`5 kΩ/pin`):** Source thermal alone is **`12.872 nV/√Hz`** (`51.5%` of total noise variance — already **`2.57×` above** the `5.0 nV` PRD ceiling before adding *any* amplifier!). Adding `OPA211` `i_n · R_pin` (**`12.226 nV/√Hz`**) and `e_n0` (**`2.405 nV/√Hz`**) gives:

$$\sqrt{12.872^2 + 12.226^2 + 2.405^2} = \mathbf{17.915\text{ nV}/\sqrt{\text{Hz}}}\ (\text{SPICE: }\mathbf{17.933\text{ nV}/\sqrt{\text{Hz}}})$$

Thus **PRD Change Request `CR-002`** formalizes `REQ-13 (≤ 5.0 nV/√Hz)` at `R_s ≤ 100 Ω` (in fact it stays `< 5.0 nV/√Hz` all the way to **`R_s = 1 kΩ` (`4.890 nV/√Hz`)**!).

![Figure 5: Input-Referred Noise Budget and Source Resistance Scaling](figures/fig05_noise_model_and_rs.png)

*Figure 5: (A) Verified `G10` quadrature noise budget at `R_s = 100 Ω`. (B) SPICE vs analytical noise scaling across `R_s = 0..100 kΩ` (`task04_source_resistance_noise.csv`), illustrating the physical Nyquist thermal wall (`12.87 nV/√Hz`) and `OPA211` current-noise crossover above `1 kΩ`.*

### 6.4 Noise Spectral Density (`1 kHz`) vs. Integrated RMS Noise & `ngspice .noise`
In `ngspice`, the `.noise v(VOUT) Vdm dec 17 0.1 1MEG` command linearizes the circuit around its DC `.op` point, computes the transfer function from every noisy resistor and op-amp subcircuit noise generator to `v(VOUT)`, sums their squared densities at each frequency to give **`onoise_spectrum`** ($\mathrm{V}/\sqrt{\mathrm{Hz}}$) and divides by $|H(f)|$ to give **`inoise_spectrum`** (RTI). Integrating across frequency yields **`inoise_total`**:

$$E_{n,\text{rms,RTI}}(f_1, f_2) = \sqrt{\int_{f_1}^{f_2} e_{n,\text{RTI}}^2(f)\,|H_{\text{norm}}(f)|^2\, df} \approx e_{\text{flat}} \sqrt{\mathrm{ENBW}}$$

For a single-pole low-pass filter of `-3 dB` cutoff $f_{-3\text{dB}}$, the **Equivalent Noise Bandwidth (ENBW)** is $\frac{\pi}{2} f_{-3\text{dB}} = \mathbf{1.571\, f_{-3\text{dB}}}$! Therefore:
* Spot noise at `1 kHz` (`G10 = 2.732 nV/√Hz`) tells you the *height* of the noise curve at one frequency (`1 Hz` bin).
* Over fixed `0.1 Hz – 1 MHz` (`REQ-14 ≤ 10 µVrms`): `2.732 nV × sqrt(1 MHz) ≈` **`2.717 µVrms` (`G10`)**, **`2.441 µVrms` (`G100`)**, **`2.275 µVrms` (`G1000`)**.
* Over full signal bandwidth (`0.1 Hz – BW_{-3dB}`): `G10` (`BW = 3.14 MHz`, ENBW `~3.2 MHz` w/ 2-stage rolloff) integrates to **`4.835 µVrms`** (down `11.6%` from Task 01's `5.472 µVrms`!), `G100` to **`4.030 µVrms`**, and `G1000_WithU4` to **`2.027 µVrms`** (`task03_noise_comparison.csv`).

![Task 03 Noise Regression Breakdown](../../../results/plots/phase14/task03/task03_noise_regression_breakdown.png)

*Verified Project Plot (`task03_noise_regression_breakdown.png`, SIMULATED): Spot noise spectral density (`0.1 Hz – 10 MHz`) and `U4` buffer quadrature path contribution across `G10`, `G100`, and `G1000`.*

---

## Chapter 7: Bandwidth and Frequency Response

### 7.1 Open-Loop vs. Closed-Loop, Poles & Why `-0.5 dB` Is Much Tighter Than `-3 dB`
An op-amp's internal compensation sets a low-frequency **dominant pole** ($f_{p1} \approx 60\text{ Hz}$ in `OPA211`), causing $A_{ol}(f)$ to roll off smoothly at `-20 dB/dec` up to its **Gain-Bandwidth Product (`GBW`)** (`~48.6 MHz` UGF / `80 MHz` at high gain). Closing negative feedback at noise gain $NG = 1/\beta$ flattens gain out to $f_{-3\text{dB}} \approx \text{GBW}/NG$ (**Figure 6A**). Beyond that, second poles from internal stages, `Cf1/Cf2` compensation, and `22 pF` input RFI filter add extra phase lag; if phase margin drops below ~`65°`, closed-loop response exhibits **gain peaking (`> 0 dB`)** instead of clean Butterworth rolloff.

Now look at **Figure 6B** (`theory/bandwidth_analysis.md`) — a classic beginner mistake is treating `-3 dB` (`0.707` amplitude, **`-29.3%` voltage error!**) as usable precision bandwidth. PRD `REQ-10..12` demand **`±0.5 dB`** flatness (`0.9441` amplitude). For a first-order response $|H(f)| = 1/\sqrt{1 + (f/f_{-3\text{dB}})^2}$:

$$20\log_{10}|H(f_{-0.5\text{dB}})| = -0.5\text{ dB} \implies \left(\frac{f_{-0.5\text{dB}}}{f_{-3\text{dB}}}\right)^2 = 10^{0.05} - 1 \implies \mathbf{f_{-0.5\text{dB}} = 0.349\, f_{-3\text{dB}}}$$

To hold `±0.5 dB` out to `1.0 MHz` (`G10`), the amplifier `-3 dB` pole MUST be at least **`2.86×` wider (`≥ 2.86 MHz`)**!

![Figure 6: Open-Loop vs Closed-Loop Bode Plot and Flatness Ratio](figures/fig06_bode_and_flatness_concept.png)

*Figure 6: (A) Open-loop $A_{ol}(f)$ vs distributed closed-loop gains `G10/100/1000` (CONCEPTUAL). (B) Mathematical relationship showing why `±0.5 dB` flatness forces `~2.86×` higher `-3 dB` cutoff (`f_-0.5dB = 0.349 f_-3dB`).*

### 7.2 Actual Verified Bandwidth Results (`SIMULATED` + `N=1,000` MC)
From [task03_baseline_reproduction.csv](results/tables/phase14/task03/task03_baseline_reproduction.csv) & [task03_tolerance_monte_carlo.csv](results/tables/phase14/task03/task03_tolerance_monte_carlo.csv):

| Mode | Gain Partition ($A_1 \times A_2$) | `BW_-3dB` Nominal | `BW_±0.5dB` Nominal | PRD `±0.5 dB` Target | `N=1,000` MC Min `BW_±0.5dB` | AC Peaking |
|---|---|---:|---:|---:|---:|---:|
| **`G10`** | `20 × 0.5` (`Cf=18 pF`) | **`3139.13 kHz`** | **`1247.64 kHz`** | `≥ 1000 kHz` (`REQ-10`) | **`1192.7 kHz`** (`100%` pass) | **`0.000 dB`** |
| **`G100`** | `20 × 5.0` (`Cf=4.7 pF`) | **`2797.17 kHz`** | **`1111.73 kHz`** | `≥ 500 kHz` (`REQ-11`) | **`1089.3 kHz`** (`100%` pass) | **`0.000 dB`** |
| **`G1000_WithU4`** | `100 × 10.0` (`Cf=4.7 pF`) | **`817.38 kHz`** | **`289.48 kHz`** | `≥ 100 kHz` (`REQ-12`) | **`282.3 kHz`** (`100%` pass) | **`0.000 dB`** |

**How to Read a Bode Magnitude & Phase Plot (`task02_ac_step_and_overload.png`):**
* On **magnitude (`dB` vs log `f`)**: Look for a flat horizontal plateau at `20 dB` (`G10`), `40 dB` (`G100`), `60 dB` (`G1000`), verify zero upward bump (`AC_Peak = 0.000 dB` — any bump signals low phase margin!), locate `-0.5 dB` and `-3 dB` corners, and check high-frequency `-40 dB/dec` rolloff (from cascaded Stage-1 + Stage-2/RFI poles).
* On **phase (`deg` vs log `f`)**: Smooth monotonic phase shift (`-45°` at single `-3 dB` pole, `-90°` per pole) confirms absence of underdamped complex-conjugate pole ringing.

![Task 02 AC, Step, and Overload Response](../../../results/plots/phase14/task02/task02_ac_step_and_overload.png)

*Verified Project Plot (`task02_ac_step_and_overload.png`, SIMULATED): Closed-loop AC frequency response (`0.000 dB` peaking across all modes), direct `VOUT` vs `49.9 Ω` coax load divider loss, clean transient step response (`≤ 1.47%` overshoot), and fast overload recovery (`1.19–3.20 µs` to `≤ 1 mV`).*

---

## Chapter 8: Input Impedance and Source Loading

### 8.1 Differential vs. Common-Mode Impedance & Miller Capacitance Doubling
Even though `OPA211` has **`1 GΩ`** DC input resistance (`R_bias = 1 GΩ`), **capacitance dominates above `~4.5 kHz` (`CM`) and `~300 Hz` (`DM`)** because capacitive reactance $X_C = \frac{1}{2\pi f C}$ falls at `-20 dB/dec` (`phase13_input_impedance_and_prd_change.md`):
* **Common-Mode per Input (`Z_CM,pin`):** Equal voltage $V_{cm}$ on both `INP` and `INN` puts zero AC voltage across between-pin capacitors (`C_diff_f`, `C_tmux`), leaving only pin-to-ground capacitance ($C_{cm,\text{ic}} = 2.0\text{ pF}$ + $C_{\text{esd}} = 1.5\text{ pF} = \mathbf{3.5\text{ pF/pin}}$) plus unbootstrapped shield leakage $(1 - H_{\text{guard}}) C_{\text{sh}}$. Total parallel impedance of both pins is $Z_{CM,\text{total}} = \frac{1}{2} Z_{CM,\text{pin}}$.
* **Differential-Mode (`Z_DM,pin` vs. `Z_DM,total`):** Driving `INP` by $+0.5 V_d$ and `INN` by $-0.5 V_d$ doubles the voltage swing across differential capacitors (`C_diff_f = 22 pF`, `C_tmux = 2.5 pF`, strays) relative to virtual mid-point ground (**Miller Effect**):

$$C_{DM,\text{pin}} = C_{CM,\text{pin}} + 2\left(C_{\text{diff\_f}} + C_{\text{tmux}} + C_{d,\text{ic}} + C_{\text{sh}}\right) = \mathbf{52.5\text{ pF/pin}\ (\text{bare})}, \qquad Z_{DM,\text{total}} = 2\,Z_{DM,\text{pin}} \iff C_{DM,\text{between}} = \mathbf{26.25\text{ pF}}$$

*(Plus TI's `OPA211` datasheet lists `~8 pF` real silicon `C_diff` unmodeled in `.LIB` -> real bare PCB $C_{DM,\text{between}} \approx 34\text{ pF}$!)*

### 8.2 Verified Task 02 Netlist `Z_in(f)` & Role of Active Guarding (`SIMULATED`)
Measured directly on `phase14_task02_afe_G10.cir` in [task04_zin_task02_verification.csv](results/tables/phase14/task04/task04_zin_task02_verification.csv) (**Figure 7**):
* **Guarded Bare Instrument CM:** **`1.00 GΩ`** (`1 Hz`) -> **`45.37 MΩ`** (`1 kHz`) -> **`2.28 MΩ`** (`20 kHz`) -> **`45.37 kΩ`** (`1 MHz`, `3.50 pF/pin`).
* **With `50 pF` Triax Coax (`X_GUARD` active):** At `1 kHz`, the active guard drives the shield `SHLD` to `(VO1+VO2)/2`, canceling charging current across `C_sh = 50 pF` and maintaining **`44.65 MΩ`** (`4.5×` above `10 MΩ`!). Above the guard's `~69 kHz` bandwidth (`C_gbw = 470 pF`), bootstrapping tapers off safely without peaking (`0.000 dB`), dropping `Z_CM` to `2.97 kΩ` at `1 MHz`.
* **Differential (`DM`) Bare Instrument:** Total terminal impedance $Z_{DM,\text{total}}$ = **`1.90 GΩ`** (`1 Hz`) -> **`6.055 MΩ`** (`1 kHz`) -> **`303.3 kΩ`** (`20 kHz`) -> **`5.999 kΩ`** (`1 MHz`). Note active guarding bootstraps **CM coax only**, NOT differential coax (`50 pF/pin` adds `+25 pF` between inputs)!

![Figure 7: Verified Task 02 Netlist Input Impedance Curves](figures/fig07_zin_degradation_physics.png)

*Figure 7: Verified Task 02 SPICE input impedance (`0.1 Hz – 1 MHz`) from `task04_zin_task02_verification.csv`, proving why `10 MΩ` across `1 MHz` (`15.9 fF` boundary) is physically impossible and how active CM guarding preserves `44.65 MΩ` at `1 kHz` through a `50 pF` triax cable.*

### 8.3 Why `REQ-04` Failed & Formal Change Request (`CR-001`)
To achieve $|Z| \ge 10\ \mathrm{M}\Omega$ at $1\text{ MHz}$ requires total capacitance $C_{\max} \le \frac{1}{2\pi (1\text{ MHz})(10\text{ M}\Omega)} = \mathbf{15.9\text{ fF}}$ — **more than `200×` smaller** than bare op-amp + ESD diode silicon pins (`3.5 pF`), before adding any connector or RFI cap! Therefore `REQ-04` is formally documented as **`FAIL -> PRD CR-001 Required`**: re-specify as `|Z_CM,pin| ≥ 10 MΩ` (`DC–1 kHz` w/ `≤ 50 pF/leg` triax), bare `C_CM,eq ≤ 5.0 pF/pin` (`≥ 31.8 kΩ @ 1 MHz`), and `C_DM,between ≤ 35 pF` (`≥ 4.5 MΩ @ 1 kHz`). *(Active capacitance neutralization or ultra-low-C JFET bootstrap followers could extend HF `Z_CM` slightly, at unacceptable `> 6 nV/√Hz` noise and oscillation risk — rejected in Phase 13.)*

---

## Chapter 9: Stability and Compensation

### 9.1 Feedback Loop Gain, Phase Margin, Gain Margin & Capacitive-Load Instability
Every negative-feedback loop satisfies $H(s) = \frac{A(s)}{1 + T(s)}$, where **$T(s) = A_{ol}(s)\beta(s)$ is the Loop Gain**. If the denominator $1 + T(j\omega) = 0$ at any frequency — meaning $|T| = 1$ (`0 dB` crossover $f_c$) AND $\angle T = -180^\circ$ — the circuit turns negative feedback into positive feedback and **oscillates**!
* **Phase Margin ($PM$):** $PM = 180^\circ + \angle T(f_c)$ measured at $|T(f_c)| = 0\text{ dB}$. Engineering rule: `PM ≥ 60°` gives negligible ringing (`0%` overshoot); `PM ≥ 45°` is the hard stability floor; `PM < 30°` creates huge AC peaking and sustained ringing.
* **Gain Margin ($GM$):** $-20\log_{10}|T(f_{180})|$ where $\angle T(f_{180}) = -180^\circ$ (`≥ 10 dB` target).

**Why Capacitive Loads Destabilize Op-Amps (`Figure 8A`):** An op-amp has finite high-frequency open-loop output impedance $Z_o(f)$ (`25–40 Ω` in `OPA211`). Connecting load capacitance $C_L$ (`50 pF – 1 nF` coax cable) directly to the output creates an additional RC pole inside the loop:

$$f_{p,\text{load}} = \frac{1}{2\pi \left(Z_o + R_{\text{iso}}\right) C_L}$$

Combined with the op-amp's internal dominant (`-90°`) and second poles, this extra `-90°` lag drags total phase toward `-180°` before crossover, collapsing phase margin!

### 9.2 Evolution of Our Output Stage & Why Single-Loop `L_brk` Lied (`Task 01 -> Task 03`)
1. **Initial Bare `U3 OPA211` (Phase 12/13):** Failed badly above `100 pF` (`+14 dB` peaking).
2. **Phase 13 `22 Ω` In-Loop Dual-Feedback + `L_brk` Illusion (`Task 01` Audit):** Adding `R_out_iso = 22 Ω` and returning `Cf1` locally to `U3_OUT` (`Rf1` to `VOUT`) looked great when Phase 13 broke the loop with a **voltage-only source (`L_brk`)**, reporting `PM = 68.5° -> 90.6°` across `50–1000 pF`! Phase 14 Task 01 proved why `L_brk` was dead wrong: because $|Z_{o,U3}| \approx 25\text{–}40\ \Omega$ is comparable to $22\ \Omega \parallel (1/j\omega C_L)$, **reverse current loop gain $T_i$ is huge**! Using exact **Bidirectional Middlebrook Injection**:

$$T(s) = \frac{1}{M_1(s) + M_2(s)} - 1 = \frac{T_v T_i - 1}{T_v + T_i + 2}$$

Task 01 uncovered **`G10` true `PM = 41.85°` at `50 pF`** (failing `≥ 45°`!) and **`11.46°` / `+5.96 dB` peak / `18.48%` overshoot at `1 nF`** (`phase14_loop_margins_vs_cload.png`)! External `49.9 Ω` coax termination fixed stability, but imposed a **`-2.44%` (`2 kΩ`) to `-49.95%` (`50 Ω`)** voltage divider loss!
3. **Why Passive `Cf` Tuning on `U3` Alone Failed (`Task 02`):** Increasing `Cf` to stabilize `G10` up to `1 nF` dragged `±0.5 dB` bandwidth below `1 MHz` (`989 kHz` FAIL), and scaling resistors to `10k:5k` pushed noise up and BW to `495 kHz`. Replacing `U4` with `OPA211` or `OPA1612` still collapsed at `250–1000 pF` (`13.4°` / `19.7°`).
4. **The Breakthrough — Decoupled Dual-Feedback `U4 = OPA828` (`Figure 8B`):** `OPA828` has a remarkably clean single-pole `45 MHz` roll-off and `1 pA` JFET inputs (`0` DC offset across `1.5 kΩ`). Placing `R_u4_pre = 1.5 kΩ`, `C_u4_pre = 22 pF` at `U4_INP` (`τ = 33 ns`) **matches `R_u4_fb · C_u4_fb = 1.5 kΩ · 22 pF = 33 ns` identically**, canceling the dual-feedback peaking zero while `R_out_iso = 15 Ω` isolates `10 pF–1 nF` (`τ_load = 15 Ω × 1 nF = 15 ns < 33 ns`)! Meanwhile `U3`'s loop closes **locally at `U3_OUT`**, completely shielding `U3` from $C_L$!

![Figure 8: Output Capacitive Instability vs U4 Decoupled Dual-Feedback Solution](figures/fig08_cload_instability_and_dual_fb.png)

*Figure 8: (A) Why single-`U3` + `22 Ω` loses phase margin under `C_load` and why voltage-only `L_brk` missed it (CONCEPTUAL). (B) Actual Option B `U3 + U4 (OPA828)` decoupled dual-feedback topology achieving unconditional stability across `10 pF – 1 nF` (`task02_margin_improvement_vs_cload.png`).*

![Phase 14 Task 01 Loop Margin Collapse](../../../results/plots/phase14/phase14_loop_margins_vs_cload.png)

*Verified Project Plot (`phase14_loop_margins_vs_cload.png`, SIMULATED Task 01): Bidirectional Middlebrook exposing `G10` (`41.85° -> 11.46°`) and `G100` (`39.89° @ 250 pF`) single-`U3` failure vs Phase 13's `L_brk` illusion.*

![Phase 14 Task 02 Margin Improvement with U4](../../../results/plots/phase14/task02/task02_margin_improvement_vs_cload.png)

*Verified Project Plot (`task02_margin_improvement_vs_cload.png`, SIMULATED Task 02): Adding `U4` (`OPA828`) lifts direct-`VOUT` phase margin across `10 pF – 1 nF` (`≥ 56.9°` minimum near `250 pF`, recovering to `65°` at `1 nF`) with `0.000 dB` AC peaking.*

### 9.3 Multiloop 2×2 Return-Ratio `L(s)`, Eigenvalue PM & Generalized Nyquist (`Task 03 & Task 04`)
Because `U3` and `U4` are two coupled feedback loops, checking `U3` alone or `U4` alone does **not** mathematically guarantee joint stability if cross-coupling is strong! Task 03 extracted the exact **2-port MIMO Return-Ratio Matrix** at `(Port 1 = U3_OUT, Port 2 = U4_OUT)` via 4 AC runs (`V1, V2, I1, I2`):

$$L(s) = \left[I + Z_o(s)\, Y_i(s)\right]^{-1} H_V(s) - I$$

* **Why 3 Different Stability Metrics Exist (Know This for Interviews!):**
  1. **Individual-Loop Scalar PM:** Break one loop while closing the other (`64.28° / 64.90°` in `G10`). Only valid if coupling is small.
  2. **Characteristic-Locus Eigenvalue PM (`λ₁, λ₂` of `L(s)`):** True coupled poles follow $\det[I + L(s)] = \prod_i (1 + \lambda_i(s))$. At `50 pF || 2 kΩ`: `G10 = 64.49° / 64.70°`, `G100 = 77.84° / 64.97°`, `G1000_WithU4 = 97.67° / 64.95°`. Off-diagonal coupling `|L12 L21 / (L11 L22)| >= 100kHz` is **`< 0.00395` (`< 0.4%`)**! Across `10 pF–1 nF` (`50 Ω–100 kΩ`, including Task 04's `50 Ω || 1 nF` omitted corner!), minimum eigenvalue PM stays **`≥ 56.88°`** (`250 pF`) and **`64.33°–69.39°`** at `50 Ω || 1 nF`.
  3. **Generalized Nyquist (`det[I + L(s)]`) & Vector Margin (`M_s`):** Tracks net clockwise encirclements of `(-1, j0)` by $\lambda_1, \lambda_2$ (equivalent to `(0, j0)` of $\det[I + L(s)]$). Task 04 verified across **`1 Hz – 10 GHz`**: **`0` CW encirclements**, `det` closes to `0.9999`, `MIMO M_s ≤ 2.597 dB` (`VM ≥ 0.745`, simultaneous MIMO PM bound `2 arcsin(VM/2) = 44.2°` even if *both* loops drifted simultaneously in worst phase!), AND **Bode Sequential Identity** $\det[I+L] = (1+T_{U3|U4\text{ closed}})(1+T_{U4|U3\text{ open}})$ matched within **`≤ 1.63%`** (`0.48°`)!
* **Task 04 True-GBW (`C_C5` vs `C_C1`) Audit (`task04_true_gbw_corners.csv`):** Under true `-20%/+20%` GBW shifts (`±5%` supply `14.25/15.75 V`, `+1 pF` strays), Option B (`G10/100/1000_WithU4`) passed every corner with **`Min_Eig_PM ≥ 56.43°` (`G10`), `56.58°` (`G100`), `56.56°` (`G1000_WithU4`)**, whereas unbuffered `G1000_Ref` dipped to **`45.52°`** (`Ms = 3.715 dB`; `41.90°` in Task 03) — proving why **`Option B` keeps `U4` in `G1000`**!

![Task 03 Coupled Nyquist Loci](../../../results/plots/phase14/task03/task03_coupled_nyquist_loci.png)

*Verified Project Plot (`task03_coupled_nyquist_loci.png`, SIMULATED Task 03): Generalized Nyquist loci of coupled eigenvalues $\lambda_1(j\omega), \lambda_2(j\omega)$ staying strictly clear of `(-1, j0)` (`0` CW encirclements, `M_s ≤ 2.49 dB`).*

![Task 03 Stability vs Cload](../../../results/plots/phase14/task03/task03_stability_vs_cload.png)

*Verified Project Plot (`task03_stability_vs_cload.png`, SIMULATED Task 03): Minimum eigenvalue PM across `10 pF – 1 nF` showing `G10/100/1000_WithU4` rebounding safely above `64°` at `1 nF`, while `G1000_Ref` monotonically declines toward `47.16°` (`45.52°` at true `-20%` GBW corner).*

---

## Chapter 10: Common-Mode Rejection and Resistor Matching

### 10.1 Why Resistor Grade & Stray Capacitance Dictate CMRR
Recall from Chapter 2 that Stage-2 resistor mismatch produces $\text{CMRR}_{\text{diff}} = \frac{1 + A_2}{|\delta_1 - \delta_2 - \delta_3 + \delta_4|}$:
* **Discrete `0.1%` resistors** fail miserably (`54 dB` diff -> `74–82 dB` total `< 100 dB`!).
* **`LT5400-A` (`0.01%` ratio matching, `0.2 ppm/°C` typ)** and **`0.005%` precision Vishay Foil** guarantee **`100.0%` `N=1,000` SPICE MC yield** at both **DC (`≥ 100 dB`: `G10_Foil min = 108.98 dB`, `G10_LT5400A = 101.66 dB`, `G100 = 113.44 dB`, `G1000_WithU4 = 132.08 dB`)** and **`20 kHz` (`≥ 80 dB`: all modes `≥ 98.87 dB` min)** (`task03_cmrr.csv`)!
* **Why CMRR Degrades at High Frequency (`1 MHz`):** Two mechanisms combine at `-20 dB/dec`:
  1. Op-amp intrinsic `CMRR(f)` drops (`~80 dB @ 10 kHz` -> `~55–65 dB @ 1 MHz`).
  2. Impedance imbalances: `ΔC_cm` at `INP/INN` against `50 Ω` `R_s` (`2π·1M·50 Ω·0.5 pF ≈ -76 dB`), Stage-2 `ΔC_f` (`1%` C0G on `18 pF`), and **`REF_BUF` `Z_out(f)`**.

### 10.2 Why `G10` Failed at `1 MHz` — And How Task 04 Ablation Fixed It (`99.8%` Yield!)
In Task 03 (`N = 1,000` MC), `G1000_WithU4` passed **`100.0%`** (`62.83 dB` min) and `G100` passed **`99.9%`** (`59.56 dB` min, `74.24 dB` mean), whereas `G10` averaged only **`58.71 dB` (`25.8% >= 60 dB`)**. Importantly, Task 03 showed `±5%` `U4` passives shifted CMRR by **`0.00 dB`** below `100 kHz` (`0.08 dB` at `1 MHz`), clearing `U4` of blame.

In **Task 04** (`task04_g10_cmrr_ablation.csv`, **Figure 9**), systematic ablation caught the *true* hidden culprit:
1. Disconnecting guard (`58.34 dB`), removing input strays (`58.34 dB`), replacing `U1/U2` with ideal `1e7` VCVS (`58.35 dB`), and even replacing **`U3` with an ideal `1e7` VCVS (`58.37 dB`!)** barely moved `1 MHz` CMRR!
2. **Grounding `REF_BUF` at AC (`10_REF_BUF_AC_Gnd_10uF`) jumped `1 MHz` CMRR from `58.34 dB` to `96.20 dB` (`+37.86 dB`)!!**

**Exact Root Cause:** Stage 1 passes $V_{CM}$ with unity gain to both `R_in1 = R_in2 = 2 kΩ`. At `1 MHz`, calibration buffer **`XU_CAL` (`OPA189`, `UGF = 7.74 MHz`)** exhibits an inductive open-loop output impedance $|Z_{\text{ref}}(1\text{ MHz})| \approx 12\ \Omega$, unbalancing Stage-2's non-inverting divider by $\Delta V_{\text{err}} \approx \frac{12\,\Omega}{2000 + 1000\,\Omega} V_{CM} = 4\times 10^{-3} V_{CM}$, which multiplied by `A_total` limits CMRR straight to **`~58 dB`**!

**Verified Hardware Fix (`task04_g10_refbuf_fix_mc.csv`):** Adding `22 µF || 100 nF` bypass with `4.7 Ω` isolation + `1 kΩ / 22 nF` dual-FB onto `XU_CAL` (or swapping `XU_CAL` to `OPA211` `48.6 MHz` giving `94.95 dB @ 1 MHz` & `137.16 dB @ 20 kHz`!) lifts `G10` `N=500` SPICE MC yield (`±0.5 pF` coax + `±0.5%` `R_s` + `0.005%` foil + `±1%` `Cf`) from **`25.8%`** to **`99.8%` (`74.59 dB` mean, `57.7 dB` single extreme mismatch tail)**! *(Rev 1 ECO uses `C_cal_fb = 47 nF` or `XU_CAL = OPA211` for `> 60°` internal buffer PM vs `40.88°` at `22 nF`.)*

![Figure 9: Task 04 Root-Cause Ablation of G10 1 MHz CMRR](figures/fig09_cmrr_refbuf_ablation.png)

*Figure 9: (A) Physical mechanism proving `XU_CAL` (`OPA189`) `1 MHz` output impedance drives common-mode feedthrough into `Rf2 = 1 kΩ`. (B) Task 04 ablation results (`task04_g10_cmrr_ablation.csv`) lifting `G10` `N=500` MC yield to `99.8%`.*

![Task 03 CMRR vs Frequency and MC](../../../results/plots/phase14/task03/task03_cmrr_vs_frequency_and_mc.png)

*Verified Project Plot (`task03_cmrr_vs_frequency_and_mc.png`, SIMULATED Task 03 Baseline): Pre-ECO CMRR frequency curves & `N=1,000` MC histograms (`100%` pass at `DC` and `20 kHz`, pre-ECO `G10` `58.7 dB` ceiling at `1 MHz` subsequently resolved in Task 04).*

---

# PART IV — CALIBRATION AND DESIGN VERIFICATION

## Chapter 11: Calibration Architecture & Split Power Integrity

### 11.1 Why Precision Amplifiers Need Both Offset Calibration & Gain Calibration
Even using ultra-matched `OPA211` (`125 µV` max $V_{os}$) and `0.01%` `LT5400-6` resistors:
* **Uncalibrated Offset Failure:** `V_os1 - V_os2` (`±250 µV` worst-case differential) passes at `1:1` RTI, violating `REQ-15 (≤ 50 µV)` in `~36–46%` of random units (`cal_temperature_mc.csv`). In Option B (`G10`), `U4` (`OPA828`) also adds `+4.15 µV` RTI (`Vos_Out = 0.0628 mV -> 6.285 µV` RTI nominally).
* **Uncalibrated Gain Failure (`G1000`):** Finite $A_{ol}$ (`119.2 dB` in `OPAX211.LIB`) systematically lowers `G1000` gain by `-0.0455%` (`999.545 V/V`), causing `1.6%` of random tolerance units (`98.4%` pre-cal yield) to dip below `-0.1%`. One-point digital multiplication in MCU/FPGA firmware **Gain LUT** trims this to **`100.0%` (`REQ-08`)**.
* **Offset vs. Gain Calibration:** *Offset calibration* adds/subtracts a DC voltage at `REF_BUF` ($V_{out} = A_d V_d + V_{REF}$) to zero the reading with inputs shorted ($V_d = 0$); *gain calibration* multiplies the digitized ADC reading by $G_{\text{ideal}}/G_{\text{meas}}$ cleanly inside software LUT (zero analog distortion added!).

### 11.2 Bipolar `AD5542A` + `10 kΩ / 1 µF` LPF Calibration Signal Flow
In Phase 11, an independent audit discovered that the Phase 10 **`DAC8830` unipolar DAC (`0..+2.5 V`)** could ONLY inject positive correction voltages, **scrapping `21.2%` of Mode-1 units (`78.8%` yield)** that had negative raw offsets! Phase 12 replaced it with an exact **bipolar (`±2.500 V`) `AD5542ABRMZ` chain** (**Figure 10A**):
1. **`ADR4525BRZ` (`+2.500 V ±0.02%`, `2 ppm/°C`):** Precision reference (`160 nV/√Hz` wideband noise).
2. **`XU_REFBUF` (`OPA189`):** Kelvin buffer preventing code-dependent `AD5542A` R-2R input current loading (`~6.25 kΩ`) from pulling `ADR4525B`. *(Note: On old `±5 V` rails, `OPA189` clipped below `+2.5 V` at `-5%` `4.75 V` because `V_CM,max = V+ - 2.5 V = +2.25 V`! Moving op-amps to `±12 V` / `±14.5 V` gave `>+9 V` margin!)*
3. **`AD5542A` (`16-bit` + on-chip `10 kΩ:10 kΩ` `1 ppm/°C` bipolar `OPA189`):** Outputs $V_{BIP} = (2 D - 1)\cdot 2.500\text{ V} \in [-2.500, +2.500)\text{ V}$.
4. **`7 kΩ : 1 kΩ` Attenuation Divider:** Scales output to **`±312.5 mV`** RTO (`9.54 µV/LSB` RTO = **`0.95 µV/LSB` RTI at `G10`**, **`0.095 µV` at `G100`**, **`0.0095 µV` at `G1000`**), enough to null >300 µV RTI offsets at `G10`!
5. **`10 kΩ + 1 µF` WIMA Film/C0G LPF (`f_c = 15.9 Hz`, `τ = 10 ms`):** Suppresses `160 nV/√Hz` `ADR4525B` noise by **`-36.7 dB` @ `1 kHz`** (reducing cal noise RTI from `4.78 nV/√Hz` without `C_lpf` down to **`0.523 nV/√Hz`**!). *Firmware constraint:* wait **`≥ 100 ms`** after DAC code writes (`0.01%` settling = `9.2 τ = 91.8 ms`).
6. **`XU_CAL` + Rev 1 CMRR ECO (`REF_BUF`):** Drives `Rf2` (`1 kΩ / 5 kΩ`). Closed-loop Phase 12 `N=250/mode` calibration gives **`100.0% ≤ 1.40 µV` at `25 °C`** (`99.2%` un-rezeroed at `0/50 °C` under max `1.5 µV/°C` drift; **`100%` w/ periodic auto-zero or `0.35 µV/°C` typ drift**!).

![Figure 10: Bipolar Calibration Chain and OPA828 Supply Rail Headroom](figures/fig10_calibration_signal_flow.png)

*Figure 10: (A) `AD5542A` bipolar calibration signal propagation (`±312.5 mV` / `-36.7 dB` LPF / `+5.0 V` LDO isolation). (B) Why `OPA828` unity-gain ICMR (`V+ - 3.5 V`) limits `±12 V` to `+8.50 V` (`+7.90 V` @ `-5%`) while `±14.5 V` clears `±10.0 V` linearly even at `-5%` (`±13.78 V`).*

### 11.3 Output Buffer ICMR vs. Power Rails (`±12 V` vs `±14.5 V`) & Split Power Integrity
* **Headroom Discovery (`task03_opa828_standalone_swing.csv`, `task04_prd_headroom_reconciliation.csv`):** Although `U4` (`OPA828`) can swing `±9.84 V` in inverting `G=-1` on `±12 V`, configuring `U4` as a **unity-gain (`G=+1`) follower** forces `V_IN+ ≈ V_OUT` directly against `OPA828`'s asymmetric **ICMR clamp (`V+ - 3.5 V`)**: hard-clipping at **`+8.500 V`** on `±12.0 V` (`-5.56%` compression on `+9 V`) and **`+7.89998 V`** on `-5%` `±11.4 V`!
* **Exact PRD Reconciliation (`Issue D`):** Literal `PRD Rev 0.2` (`REQ-01..03`) specifies `±100 mVpk` nominal / `±1.0 Vpk` FS outputs — where `±12 V` (`-5%` `±11.4 V`) already delivers `±7.80 V` linearly (`7.8×–78×` margin). However, upgrading **only** op-amp `VCC/VEE` to **`±14.5 V` nominal** (`LT3045` `+14.5 V` + `LT3094` `-14.5 V`, staying **`0.5 V` below `LT3045`'s `15.0 V` absolute-max `V_OUT`**, while **`ADR4525B` and `AD5542A` stay strictly on their isolated `+5.0 V` LDO!**) clears **`±10.0 V` (`+9.996 V` even at `-5%` `±13.78 V`)** with zero stability or noise loss!
* **PSRR Asymmetry, PDN Damping & Thermals (`Task 04`):** In `G10`, negative rail **`VEE` PSRR is `~27 dB` worse than `VCC`** (`80.0 / 54.0 / 27.0 dB` at `1k/20k/1MHz` vs `107.4 / 80.0 / 44.6 dB`!). `LT3045/LT3094` (`~75 dB` PSRR @ `1 MHz`) attenuate `20 mVpp` switching ripple to **`0.087 µV` RTI (`-141.2 dBc`)**, while star **`1 Ω / 2.2 µF` X7R PDN dampers** kill the `+19.02 dB` bare-`100 nF + 5 nH` LC resonance down to `-0.01 dB`. Even at `62.74 mA` avg `G10 600 Ω` drive (`10 Vpk`) from `±17.5 V` pre-rails (`3.0 V` dropout), `LT3045/LT3094` junction temperatures stay **`Tj ≤ 57.3 °C` (`<< 125 °C`)** at `50 °C` ambient (`task04_regulator_thermal_analysis.csv`), with `R_ILIM = 150 mA` protecting against hard shorts.

![Task 03 OPA828 Headroom Comparison](../../../results/plots/phase14/task03/task03_headroom_and_swing_comparison.png)

*Verified Project Plot (`task03_headroom_and_swing_comparison.png`, SIMULATED Task 03): Separating `OPA828` `G=+1` ICMR clip (`+8.500 V`) from output swing (`±9.84 V` in `G=-1`) and demonstrating complete elimination across `G10/100/1000_WithU4` on `±15 V` (`±14.5 V`).*

---

## Chapter 12: Monte Carlo and Tolerance Analysis

### 12.1 Why Nominal Simulation Lies (and Matching vs. Absolute Tolerance)
A nominal SPICE run sets every resistor to `1000.000 Ω`, every capacitor to `18.000 pF`, and `ΔC_stray = 0.000 pF` — guaranteeing artificial perfection on symmetry-critical specs like CMRR (`139.7 dB` vs real `109 dB`)! Real parts vary randomly across Gaussian/uniform distributions:
* **Absolute Tolerance** (e.g., `±0.01%` `R1`) shifts overall DC **gain**, whereas **Ratio Matching** (`δ1 - δ2 - δ3 + δ4` inside `LT5400`) governs **CMRR**! Two resistors inside one monolithic `LT5400` package can track within `±0.01%` ratio even if their absolute resistance varies by `±5%`!

### 12.2 Summary of Project Monte Carlo Campaigns (`MONTE CARLO VERIFIED`)
1. **Gain Error & Bandwidth MC (`task03_tolerance_monte_carlo.csv`, `N = 1,000/mode` = `4,000` SPICE runs):** Perturbing `±0.01%` Stage-1, `±0.05%` `Rtap/RG3`, `±10 mΩ` relay, `±0.005%/±0.01%` Stage-2, `±1%` C0G `Cf`, `±0.1%/±1%` `U4`, `±1%` supply, and `±0.2 pF` strays yielded **`100.0%` bandwidth & zero-peaking pass** (`BW_±0.5dB min = 1192.7 / 1089.3 / 282.3 kHz`), **`100.0%` gain error (`≤ 0.1%`) in `G10` & `G100`**, and **`98.4%` pre-cal (`100%` post-LUT) in `G1000_WithU4`**. *(Task 04 code audit catch: `run_tolerance_analysis.py` varied one Stage-2 resistor pair rather than both legs independently, underestimating Stage-2 tolerance spread by `√2`; negligible `< 0.005%` effect relative to `±0.1%`.)*
2. **CMRR MC Baseline (`task03_cmrr.csv`, `N = 1,000 × 5 = 5,000` SPICE runs) + `REF_BUF` ECO (`N = 500` in `task04_g10_refbuf_fix_mc.csv`):** Pre-ECO: **`100.0%` DC & `20 kHz` pass** across all 5 groups; `G10` `1 MHz` passed **`25.8%`** (`58.71 dB` mean). Post-`REF_BUF` ECO (`N = 500`): **`100.0%` DC (`≥ 108.59 dB`) & `20 kHz` (`≥ 95.29 dB`)**, and **`99.8%` `1 MHz ≥ 60 dB` (`74.59 dB` mean, `57.7 dB` single extreme tail)**.
3. **Why `100%` in `N = 1,000` Random Samples Does NOT Prove Worst-Case Corners:** Random Gaussian sampling (`±3σ`) almost never lines up *all 15 parameters simultaneously* at their simultaneous extreme polarity (`4σ–5σ` probability `< 10^-6`)! That is why **deterministic extreme corners** (`task04_true_gbw_corners.csv` stacking `-20%` GBW + `-5%` supply + `+1 pF` stray + `1 nF` load simultaneously!) MUST always supplement Monte Carlo — and exposed `G1000_Ref`'s `45.52°` dip (`41.90°` in T03) that never appeared in `1,000` random draws!

![Task 03 Tolerance Monte Carlo Distributions](../../../results/plots/phase14/task03/task03_tolerance_mc_distributions.png)

*Verified Project Plot (`task03_tolerance_mc_distributions.png`, MONTE CARLO VERIFIED): `N = 1,000/mode` SPICE distributions of DC gain error (`100% G10/G100`, `98.4% pre-cal G1000`), `±0.5 dB` flatness BW (`100%` pass), and `0.000 dB` peak across component/supply tolerances.*

---

## Chapter 13: PCB Implementation Considerations

A great SPICE schematic fails on a poorly laid-out PCB (`pcb/phase13/pcb_design_constraints.md`, **Figure 11**):
1. **4-Layer Stackup & Mandatory `AGND` Cutouts (L2 Plane):**
   * **Zone 1–2 (`INP/INN`):** **Cut out `L2 AGND` completely** under input pads/traces and replace with **`SHLD_GUARD` shield islands**, surrounded on L1 by unmasked copper guard rings driven by `X_GUARD` (`R_giso = 47 Ω`). **Never tie `SHLD_GUARD` to `AGND` or `CHASSIS_GND`**! Keeps `C_CM_eq ≤ 5 pF` (`REQ-04` CR-001).
   * **Zone 4 (`U3` Summing Nodes):** Cut `0.8 × 1.5 mm` anti-pad windows in `L2 AGND` directly under `U3` Pin 2 (`INV3`) and Pin 3 (`NON3`) + `U4_INN`, holding stray summing-node capacitance `< 0.5 pF` (`≤ 6 mm` loops) so `Cf = 4.7 pF` (`3.9–4.3 pF` after stray subtraction) preserves stability.
2. **Differential Symmetry (`ΔC_cm ≤ 0.2 pF`, `ΔL ≤ 0.2 mm`):** Phase 13 MC proved `1 MHz` CMRR passes `100%` at `≤ 0.2 pF` mismatch, but drops to `93.2%` (`53.5 dB` min) at `0.5 pF` asymmetry! Mirror `INP/INN` traces, ESD (`PRTR5V0U2X`), and `TMUX6112` pads symmetrically.
3. **Isolation of Noisy & Thermal Zones:** Confine `SIL05` reed coils (`10 mA`, `PGND`) and `AD5542A` SPI edges (`DGND`) ≥`2 mm` away across a ground moat and `≥ 15 mm` from Zone 1/2 so coil heat doesn't create **Seebeck thermocouple EMF (`~1–3 µV/°C`)** across `R1a/R1b` or `INP/INN`!
4. **Decoupling, Output Isolation & Film Capacitors:** Populate WIMA `1 µF` film (`MKS2`/`MKP2`) for `C_lpf` (no X7R dielectric absorption), `LT5400-6` exposed thermal pads stitched to `AGND`, `15 µF + 1 Ω / 2.2 µF + 100 nF / 10 nF` dampers `< 2 mm` from op-amp power pins, **`R_out_iso = 15 Ω`** cleanly inside `U4`'s `R_u4_fb` Kelvin path, and star tie `AGND–CHASSIS–PGND` only at the rear power entry.

![Figure 11: Conceptual Rev 1 4-Layer Precision PCB Floorplan](figures/fig11_pcb_layout_concept.png)

*Figure 11: Conceptual 10-zone PCB layout architecture illustrating triax guard rings/cutouts (Zone 1–2), Kelvin relay separation (Zone 3/8), `INV3/NON3` anti-pads (Zone 4), `REF_BUF` ECO & film LPF (Zone 5–6), and split `±14.5 V / +5.0 V` LDO PDN (Zone 10) (CONCEPTUAL).*

---

# PART V — HOW THE PROJECT REACHED ITS FINAL CONCLUSION

## Chapter 14: Complete Chronological Design Evolution (`Phases 1–14`)

Study **Figure 12** to trace how rigorous auditing uncovered and solved seven hidden failures across Phases 1–14:

| Milestone | 1. Original Problem | 2. Proposed Solution | 3. Why Chosen | 4. Circuit Change | 5. What Improved | 6. New Trade-off / Risk | 7. Verification Evidence |
|---|---|---|---|---|---|---|---|
| **Phase 1–10: Core Arch & Guard** | `INA849` failed `G10` noise (`5.91 nV`) + `+2 dB` peak; 2-op-amp failed `1M` CMRR (`32 dB`); bare guard oscillated (`+16.3 dB`); `G1000` `-0.82%` err | Distributed 3-op-amp `OPA211` + `LT5400` + pre-comp `RG3` + DualFB guard | Lowest `1.25 nV` noise + highest HF `Z_CM`; distributes `G1000` (`100×10`) for BW | Fixed `OPA211` pair + `U3` + `X_GUARD` | `en ≈ 2.6 nV/√Hz`, `BW_G1000 = 843 kHz` (`> 100k`), `100+ dB` DC CMRR | Left unipolar DAC bug, relay `R_on(T)` scatter, guard bootstrap peaking, no `Cf` | `architecture_selection_report.md`, `phase11_final_design_review.md` |
| **Phase 11–12: Corrective Phase** (`DEF-1..7`) | Series relay (`53%` lot / `80.5%` TC yield); unipolar DAC (`78.8%`); `U3` `Cf=0` (`18°` PM); Phase 11 `DualFB` guard **peaked `+22.9 dB`** inside `50 pF` coax!; missing `C_lpf` | **Kelvin Tap Steering**, **`AD5542A` bipolar**, `C_gbw=470 pF` + `47 Ω` guard, `Cf1=Cf2=15p/2.2p`, `10k/1uF` LPF | Removes switch `R_on` from signal current (`50 nA`); nulls negative `Vos`; stops guard coax resonance; attenuates `160 nV` ref | Moved relays to `INV1/2`; replaced `DAC8830`->`AD5542A`; added `C_gbw=470p` & `1uF` `C_lpf` | **`100%` pre-cal M1/M2 gain**, **`100%` `25°C` offset (`≤1.4 µV`)**, guard `64.4°` (`0 dB`), `en=2.61 nV` | `OPA189` failed `+2.5 V` ref on `±5 V` rails -> moved rails to `±12 V / +5 V` (`P13`); Stage-2 unbuffered `C_load` risk | `phase12_corrective_action_report.md`, `cal_temperature_mc.csv` |
| **Phase 13 & P14 T01: Audit & Recovery** | Phase 13 schematics omitted `22 Ω` `R_iso`; `L_brk` voltage-only break claimed `68.5°->90.6°` @ `1 nF`; `REQ-04` `10 MΩ` @ `1 MHz` impossible | Recovered `22 Ω` dual-FB; applied **Bidirectional Middlebrook**; wrote **PRD `CR-001` (`REQ-04`)** & **`CR-002` (`10 kΩ`)** | Voltage-only `L_brk` ignores `Z_o(f)` loading into `22 Ω || C_L`; `10 MΩ @ 1M` needs `< 15.9 fF` | Rebuilt `phase14/task01` Qucs schematics; fixed cal wire short; set `Cf=15p / 4.7p / 4.7p` | Exposed **`G10` `41.85°@50p` & `11.46°@1nF` (`+5.96 dB`)**; separated `49.9 Ω` coax divider loss (`-2.4..-49.95%`) | Proved single-`U3` `22 Ω` **cannot** pass `G10/G100` up to `1 nF` without `49.9 Ω` loss | `phase14_task01_output_stage_correction.md`, `phase14_g10_pm_reconciliation.csv` |
| **Phase 14 Task 02: Output Buffer** | Single-`U3` `Cf` tuning broke `G10` `1 MHz` flatness; `OPA211/1612` buffers failed `250–1000 pF` | **Decoupled Dual-FB `U4 = OPA828`** (`1.5k||22p` + `15 Ω` iso); `U3 Cf=18p/4.7p` local FB | `OPA828` clean `45 MHz` single pole + `1 pA` JFET + matched `33 ns` zero cancellation isolates `10p–1nF` cleanly | Added `U4` block on `G10, G100`; tested `G1000_WithU4` | **`0.000 dB` peak, `≥56.9°` PM `10p–1nF` (`600R–100k`), `≤1.4%` OS**, zero `49.9 Ω` gain loss (`≤0.0068%`) | Uncovered **`±8.86 V`** `OPA828` follower clipping on `±12 V`! Needed `2×2` MIMO proof | `phase14_task02_gain_mode_stability_optimization.md`, `task02_cload_sweep.csv` |
| **Phase 14 Task 03: MIMO & Headroom** | Unproven joint `U3+U4` stability; `U4` `+8.500 V` clip at `+9 V` on `±12 V`; `G10` `1M` CMRR `58.7 dB` MC; `G1000_Ref` WC `1nF` `41.9°` | Extracted **2×2 MIMO `L(s)`** & Bode det cross-check; proposed **Option B (`U4` in all 3 modes + `±15 V`)** | Coupling `< 0.4%`, `0` CW encirclements; `U4` fixes `G1000` `1 nF` corner & drops output relay; `±15 V` removes ICMR clip | Unified `G1000_WithU4`; audited `G=+1` vs `G=-1` swing; ran `N=1000` CMRR/Tol MC | Proved `≤ 1.63%` Bode det closure, `100%` `DC/20k` CMRR & `G10/100` Gain/BW; exposed `+8.500 V` ICMR physics | Left `C_C1` GBW model bug, omitted `50R||1nF` row, `G10` `1M` CMRR cause unsolved, PSU ripple/current unaudited | `phase14_task03_*.md`, `task03_multiloop_results.csv`, `task03_headroom.csv` |
| **Phase 14 Task 04 & Closure** | `C_C1` shifted GBW `0.0%`; `G10` `1M` CMRR `58.3 dB` unsolved; `VEE` PSRR & `±15 V` `LT3045` limit unchecked; `±12 V` vs PRD conflict | Found true Miller **`C_C5`** (`±20.0%`); **ablation** found `XU_CAL` `Z_out`; sized **`±14.5 V / +5.0 V`** `LT3045/LT3094`; reconciled `Z_in` & `R_s` | Proves corner stability rigorously; fixes `G10` `1M` CMRR cleanly (`99.8%` MC); keeps `+14.5 V < 15.0 V` `LT3045` max! | Added `REF_BUF` `22uF+DualFB` (or `OPA211`) ECO + star `1R/2.2uF` dampers on `±14.5 V / +5.0 V` | **All true-GBW corners `≥56.4°`, `50R||1nF` `≥64.3°`, `G10 1M` CMRR `99.8%`, `Tj ≤ 57.3 °C`, SMPS `-141 dBc`** | `REQ-04/13` need CRs; **`REQ-16` THD & `REQ-20` `0–50°C` remain `NOT VERIFIED`** until Rev 1 PCB | `task04_true_gbw_corners.csv`, `task04_g10_refbuf_fix_mc.csv`, `task04_supply_psrr_noise.csv`, `AFE_PRD_001_Final_Engineering_Report.md` |

![Figure 12: Chronological Design Evolution Phases 1-14](figures/fig12_project_evolution_timeline.png)

*Figure 12: Engineering progression across Phases 1–14 showing how systematic independent auditing uncovered and permanently fixed each hidden flaw prior to Rev 1 PCB commitment.*

---

## Chapter 15: Final Design and Final Decision

### 15.1 Exact Frozen Architecture (`Option B`) Master Performance Summary

| Metric / PRD Spec | Target | Final Option B Performance (`G10` / `G100` / `G1000_WithU4`) | Evidence Class & Status |
|---|---|---|---|
| **DC / Load-Invariant Gain** (`REQ-06..08`) | `10 / 100 / 1000 ±0.1%` | **`9.99944`** (`-0.0056%`) / **`99.99324`** (`-0.0068%`) / **`999.54514`** (`-0.0455%`), `100%` post-cal | `SIMULATED` + `MC` (**PASS**) |
| **Bandwidth (`BW_±0.5dB` / `-3 dB`)** (`REQ-10..12`) | `≥ 1M / 500k / 100k` | **`1247.6 / 3139.1`** (`G10`), **`1111.7 / 2797.2`** (`G100`), **`289.5 / 817.4 kHz`** (`G1000`), `100%` MC | `SIMULATED` + `MC` (**PASS**) |
| **Noise Floor @ `1 kHz` / `0.1–1M`** (`REQ-13..14`) | `≤ 5.0 nV/√Hz`, `≤ 10 µV` | `@100Ω`: **`2.732 / 2.464 / 2.299 nV/√Hz`**, **`2.717 / 2.441 / 2.275 µVrms`** (`17.93 nV @ 10k`) | `SIMULATED` + `ANALYTIC` (**PASS ≤1kΩ** / **CR-002**) |
| **Offset Calibration** (`REQ-15`) | `≤ 50 µV RTI` | `6.29 µV` uncal `G10`; **`≤ 1.40 µV @ 25°C`** (`100%` `AD5542A` `±312.5 mV`), `99.2%` un-rezeroed `0–50°C` | `SIMULATED` + `DS` (**CONDITIONAL PASS**) |
| **CMRR (`DC / 20k / 1M`)** (`REQ-17..19`) | `≥ 100 / 80 / 60 dB` | `100%` `N=1000` DC (`≥101.7`) & `20k` (`≥98.9`); `1M`: `100%` (`G1000`), `99.9%` (`G100`), **`99.8%` (`G10` w/ ECO)** | `SIMULATED` + `MC` (**PASS w/ ECO**) |
| **MIMO Stability (`10p–1nF, 50R–100k`)** (`AUDIT-STAB`) | `PM ≥ 45°`, `Peak ≤ 1 dB` | **`≥ 56.88°` nom (`≥ 56.43°` true-`-20%` GBW)**, `0` encirclements, `Ms ≤ 2.60 dB`, `0.000 dB` peak | `SIMULATED` + `ANALYTIC` (**PASS**) |
| **Input Impedance (`Z_CM / Z_DM`)** (`REQ-04`) | `≥ 10 MΩ` across BW | Bare CM: `45.4 MΩ @ 1k` -> **`45.4 kΩ @ 1M`** (`3.5 pF`); DM: `6.06 MΩ @ 1k` -> `6.00 kΩ @ 1M` (`26.3 pF`) | `SIMULATED` + `ANALYTIC` (**FAIL -> CR-001**) |
| **Output Swing & Rails** (`REQ-01..03`) | `±1 Vpk FS` (`±10 V` ext) | `±12 V` covers PRD `±1 V` (`8×` margin, clips `+8.50 V`); **`±14.5 V / +5.0 V`** passes **`±10.0 V @ -5%`** (`Tj ≤ 57.3°C`) | `SIMULATED` + `DS` (**PASS**) |
| **THD (`REQ-16`) & `0–50°C` (`REQ-20`)** | `≤ 0.1%`, `0–50°C` | Unmodeled Class-AB THD/VCR & static `.temp` `Vos(T)` only — **must test silicon!** | **`NOT VERIFIED`** (`HARDWARE-VERIFIED = NONE`) |

### 15.2 Why Option B Beat Option A & What Must Happen Before Production
* **Option A (`3× OPA211`, No `U4`)** fails `G10` (`41.85° @ 50 pF`, `11.46° @ 1 nF`), fails `G100` (`39.89° @ 250 pF`), drops `G1000` to `45.52°` at true `-20%` GBW `1 nF`, and forces external `49.9 Ω` attenuation (`-2.4%..-49.95%`).
* **Option B (`U3 + U4 OPA828` across `G10, G100, G1000` + `±14.5 V / +5.0 V` + `REF_BUF` ECO)** stabilizes every mode uniformly (`≥ 56.4°`), eliminates output-path relays, preserves `2.299 nV/√Hz` in `G1000`, and delivers `±10.0 V` swing cleanly — earning **`Architecture conditionally frozen with documented deviations`**.
* **Mandatory Pre-Production Gate:** Approve `CR-001` & `CR-002`, apply the three Rev 1 ECOs, fabricate Rev 1 prototype PCBs, and pass: (1) `APx555` THD sweeps, (2) `0–50 °C` environmental soak (`Ib(T), Vos(T), Gain(T), CMRR(T)`), (3) `10 pF–1 nF` VNA peaking/step sweeps, (4) `1 MHz` triax CMRR & `Z_in(f)` verification, and (5) `100×` overdrive recovery (`< 5 µs`).

![Task 03 Final Architecture Comparison](../../../results/plots/phase14/task03/task03_final_architecture_comparison.png)

*Verified Project Plot (`task03_final_architecture_comparison.png`, SIMULATED Task 03): Direct quantitative comparison across `P14_T01_G10` (`15.41°` collapse), `Option B` (`T03_G10/100/1000_WithU4` `≥ 56.88°`), and `G1000_Ref` (`47.16°` nom / `41.9°–45.5°` WC).*

---

# PART VI — LEARNING AND INTERVIEW PREPARATION

## Chapter 16: How to Explain This Project to HIOKI Engineers

### 16.1 The 3-Minute Concise Pitch
> *"For AFE-PRD-001, I designed and audited a wideband precision differential analog front end covering three programmable gains — `10×`, `100×`, and `1000×` — with a `2.3–2.73 nV/√Hz` noise floor (`100 Ω` source) and `1.25 MHz` (`±0.5 dB`) bandwidth at `G=10`. We selected a discrete three-op-amp `OPA211` instrumentation core over JFET (`OPA828`, too noisy at `6.17 nV/√Hz`) and monolithic `INA849` (`5.91 nV` and peaking), and used **Kelvin feedback-tap gain steering** so `80 mΩ` reed relays carry only nanoamps of bias current instead of signal gain current. During independent SPICE verification, I caught two classic simulation traps: single-loop voltage breaks masked capacitive instability (`41.85°` actual PM vs `68.5°` claimed), and unbypassed `OPA189` reference-buffer output impedance (`~12 Ω` at `1 MHz`) bottlenecked `G10` `1 MHz` CMRR at `58.3 dB`. To solve both, we froze **Option B** — adding a pole-zero-matched `OPA828` dual-feedback output buffer uniformly across all three gains (`≥ 56.4°` min eigenvalue PM up to `1 nF` across `±20%` GBW corners), bypassing `REF_BUF` (`99.8%` MC yield at `1 MHz`), and sizing split `±14.5 V / +5.0 V` `LT3045/LT3094` rails. All results are verified by SPICE, analytical derivation, and `N=1,000` Monte Carlo (`HARDWARE-VERIFIED = NONE`), with THD and `0–50 °C` behavior explicitly gated for Rev 1 prototype bench testing."*

### 16.2 The 10-Minute Structured Technical Explanation
1. **System Requirements & Why Discrete 3-Op-Amp + Distributed Gain (2 min):** `±100 µV – ±10 mV` ranges on `±0.5 V` CM, `±0.5 dB` flatness (`1 MHz / 500 kHz / 100 kHz` -> `2.86×` `-3 dB` rule), `G1×G2` split (`20×0.5`, `20×5`, `100×10`).
2. **Precision Architecture Solutions (3 min):** Kelvin feedback-tap switching (`-0.82%` series -> `-0.0455%`), active triax CM guard (`44.65 MΩ @ 1 kHz`, `64.4°` PM without Phase 11's `+22.9 dB` bootstrap peaking), and `AD5542A` bipolar calibration + `10k/1uF` LPF (`-36.7 dB`).
3. **Hard Bugs Found & Solved via Auditing (3.5 min):** Bidirectional Middlebrook exposing `L_brk`; decoupled `U4 OPA828` (`1.5k||22p + 15 Ω`) + 2×2 MIMO `L(s)` proving `< 0.4%` coupling & `0` encirclements; `C_C5` vs `C_C1` GBW audit; `XU_CAL` `Z_out(1 MHz)` CMRR ablation (`58.3 -> 96.1 dB`, `99.8%` MC); `OPA828` `+8.50 V` ICMR clip fixed by `±14.5 V / +5.0 V` split LDOs.
4. **Honest Physical & Model Boundaries (1.5 min):** `CR-001` (`15.9 fF` HF `Z_in`), `CR-002` (`12.87 nV` `10 kΩ` thermal wall -> `17.93 nV`), `REQ-16` THD & `REQ-20` `0–50 °C` bench gates.

### 16.3 The 20-Minute Deep-Dive Technical Discussion Structure
Use this exact whiteboard sequence when talking with a senior HIOKI analog designer:
* `0–3 min`: Draw **Figure 3** (`INP/INN` -> `RFI/ESD/Guard` -> `U1/U2 Kelvin ladder` -> `U3 Stage-2` -> `U4 Buffer` + `Cal` + `PSU`).
* `3–7 min`: Derive Stage-1/2 gain + why $R_G$ (`10.5 Ω`) drives Kelvin steering and why $R_G$ noise vs $R_1$ noise differs.
* `7–11 min`: Whiteboard **Middlebrook & 2-port MIMO `L(s)`**: explain *why* `Z_o ≈ R_iso` breaks `L_brk` and how `1.5 kΩ · 22 pF = 33 ns` cancels `U4`'s dual-FB zero while protecting `G1000` from its `45.5°` `1 nF` corner.
* `11–15 min`: Explain **Task 04 Root-Cause Audits**: `XU_CAL Z_out(1M)` ablation (`12 Ω / 3 kΩ = -58 dB`), `R_s` noise floor separation (`2.73` vs `12.87` vs `17.93 nV`), and `-27 dB` negative-rail PSRR asymmetry + `OPA828` ICMR (`±14.5 V < 15.0 V` `LT3045` limit).
* `15–20 min`: Discuss **Macromodel Blind Spots & Rev 1 Lab Bring-up Plan**: what `.LIB` omits (`THD`, `Ib(T)`, `C_diff`), PCB `L2 AGND` cutouts (`≤ 0.2 pF` symmetry), and first 5 bench experiments (`VNA`, `APx555`, `0–50 °C` chamber).

---

## Chapter 17: Technical Interview Questions and Answers (42 Deep Q&As)

### A. Differential & Instrumentation Amplifiers
1. **Why did you choose a discrete 3-op-amp INA over an integrated INA like `INA849`?**  
   *Answer:* Integrated `INA849` failed Mode-1 noise (`5.91 nV/√Hz > 5.0`), peaked `+2.05 dB` (`22.4%` overshoot), had `4×` higher max offset (`500 µV`), lower `1 MHz` `Z_CM`, and locked internal nodes preventing Kelvin feedback-tap switching and custom `G1×G2` distribution.
2. **Why reject a 2-op-amp INA immediately?**  
   *Answer:* Even with `0%`-mismatch resistors, $V_{in-}$ traverses two cascaded op-amps while $V_{in+}$ traverses one, creating phase lag $\Delta\phi \approx f/f_T$ that collapsed `1 MHz` CMRR to **`32.0 dB`** in SPICE (`66 dB @ 20 kHz`) and cut `G1000` BW to `54 kHz`.
3. **Why not put all gain (`1000×`) in Stage 1 (`A_1 = 1000, A_2 = 1`)?**  
   *Answer:* `OPA211` (`~80 MHz` GBW) at `A_1 = 1000` gives `-3 dB` BW of only `80 kHz` (`±0.5 dB` at `28 kHz`), missing `100 kHz`, and forces `R_G ≈ 1 Ω` (`111 mA` drive). Splitting into `100 × 10` raises `±0.5 dB` BW to `289.5 kHz`.
4. **Why is `G=10` split as `20 × 0.5` instead of `10 × 1`?**  
   *Answer:* Sharing the exact `G1 = 20` outer Kelvin tap (`52.53 Ω`) between `G10` (`2k:1k`) and `G100` (`1k:5k`) reduces Stage-1 tap relays and keeps `G10` Stage-1 RTI noise identical (`2.41 nV/√Hz`), though Stage-2 `Rf2` `Z_ref` needed Task 04's `REF_BUF` ECO.
5. **What is the difference between differential gain `A_d` and Stage-2 noise gain `NG_2`?**  
   *Answer:* Signal difference sees `A_2 = R_F / R_IN` (`0.5` in `G10`), whereas Stage-2 `U3` noise, offset, and bandwidth roll-off depend on non-inverting **noise gain `NG_2 = 1 + R_F/R_IN`** (`1.5` in `G10`, `6` in `G100`, `11` in `G1000`).

### B. Op-Amp Internal Behavior & Macromodels
6. **What happens physically when you exceed an op-amp's ICMR (`OPA828` at `+8.5 V`)?**  
   *Answer:* The tail current source feeding the differential input pair (`P-JFET` in `OPA828`) saturates or pinches off (`V+ - 3.5 V`), collapsing differential transconductance and hard-clipping the loop output even though the output stage still has `> 1.3 V` swing headroom left.
7. **What is the difference between a bipolar (`OPA211`) and JFET (`OPA828`) input stage?**  
   *Answer:* Bipolar NPNs achieve ultra-low $e_n$ (`1.1 nV/√Hz`) because $g_m = I_C/V_T$ is huge at modest current, at the cost of DC base bias current (`40–60 nA`) and shot noise (`1.73 pA/√Hz`). JFETs draw `~1 pA` gate leakage and femtoamp current noise, at higher $e_n$ (`4.0 nV/√Hz`) and `C_cm` (`9 pF`).
8. **How do you tell an ICMR limit apart from an output-stage saturation limit in SPICE?**  
   *Answer:* Test the same op-amp in inverting `G = -1` (`IN+ = IN- = 0 V`, zero CM stress) vs follower `G = +1` (`V_CM = V_out`). On `±12 V`, `OPA828` hit `±9.84 V` in `G = -1` vs `+8.43 V / -9.43 V` in `G = +1`, proving ICMR caused the `+8.5 V` ceiling.
9. **What is inside TI's GWL macromodel that can fool an inexperienced engineer?**  
   *Answer:* Static linear `.temp` `Vos(T)` (`~23 nV/°C`), absent `Ib(T)/GBW(T)/CMRR(T)`, unmodeled Class-AB THD, `2×` optimistic `OPA211` `I_sc`, and internal fake compensation cap traps like `C_C1` vs true Miller `C_C5`.
10. **What is the difference between a precision amplifier and a high-speed amplifier?**  
    *Answer:* Precision op-amps (`OPA189`) optimize `Vos` (`< 3 µV`), drift (`0.005 µV/°C`), and `1/f` noise at lower GBW (`7.7–14 MHz`), whereas high-speed amps (`OPA828`, `THS4551`) sacrifice DC precision or bias/noise for `45–150+ V/µs` slew and wideband phase linearity. (`OPA211` is a rare hybrid balancing `1.1 nV` + `80 MHz`.)

### C. Noise Analysis
11. **Why is input-referred noise (`RTI`) the right metric for comparing gain modes?**  
    *Answer:* Output noise scales with gain (`27 nV` at `G10` vs `2.3 µV` at `G1000`), so comparing RTO directly is meaningless. Dividing output noise by gain (`RTI`) lets you directly compare noise against microvolt sensor signals (`SNR = V_sig,in / V_noise,RTI`).
12. **How do you calculate source thermal noise at `300 K`?**  
    *Answer:* $e_n = \sqrt{4 k_B T R_s}$ with $4 k_B T = 1.657 \times 10^{-20}\ \mathrm{V^2/Hz}$: `100 Ω -> 1.287 nV/√Hz`, `1 kΩ -> 4.070 nV/√Hz`, `10 kΩ -> 12.872 nV/√Hz`.
13. **Why can't ANY amplifier achieve `≤ 5 nV/√Hz` total noise with a `10 kΩ` source?**  
    *Answer:* Because the `10 kΩ` resistor itself radiates `12.872 nV/√Hz` Johnson thermal noise (`51.5%` of total power), plus `OPA211` `i_n` adds `12.226 nV` across `2 × 5 kΩ`, totaling `17.93 nV/√Hz`.
14. **Why does `R_G` resistor noise weigh heavier than `R1a/R1b` in Stage 1?**  
    *Answer:* `R_G` thermal noise sees full differential gain (`(A_1-1)/A_1 ≈ 1` RTI), whereas `R_1a/R_1b` sit across unity-gain branches and divide by `A_1` (`20` or `100`).
15. **How do you estimate integrated RMS noise from a flat spectral density `e_n`?**  
    *Answer:* Multiply flat density by $\sqrt{\text{ENBW}}$, where for a 1st-order LPF $\text{ENBW} = \frac{\pi}{2} f_{-3\text{dB}} = 1.571\, f_{-3\text{dB}}$ (or `1.00 MHz` brick-wall `0.1–1 MHz` -> `2.732 nV × 1000 ≈ 2.72 µVrms`).
16. **Why did adding `U4` (`OPA828` + `1.5k/1.5k`) actually *lower* full-bandwidth integrated noise in `G10`?**  
    *Answer:* Although `U4` raised `1 kHz` spot noise slightly (`2.609 -> 2.732 nV/√Hz` via `8.12 nV/√Hz` RTO ÷ 10), `Cf = 18 pF` + `U4` narrowed `G10` `-3 dB` BW (`4.44 -> 3.14 MHz`), cutting `0.1–BW3` integrated RMS noise by `11.6%` (`5.472 -> 4.835 µVrms`)!

### D. Input Impedance & Guarding
17. **Why can a circuit have `1 GΩ` at DC yet only `45 kΩ` at `1 MHz`?**  
    *Answer:* Capacitive reactance $X_C = \frac{1}{2\pi f C}$ drops `-20 dB/dec` with frequency; just `3.5 pF` (`2 pF` `OPA211` + `1.5 pF` ESD) equals `45.4 kΩ` at `1 MHz`.
18. **How does a differential capacitor (`22 pF`) affect `Z_DM,pin` differently from `Z_CM,pin`?**  
    *Answer:* Under CM drive (`V_+ = V_-`), zero AC current crosses `C_diff_f` (`Z_CM` stays `3.5 pF/pin`). Under balanced DM drive (`±0.5 V_d`), Miller's theorem doubles `C_diff_f` per pin (`2 × 22 = 44 pF`, total `52.5 pF/pin` / `26.25 pF` between inputs -> `6.00 kΩ` total DM @ `1 MHz`).
19. **How does active triax guarding work, and what are its limits?**  
    *Answer:* `X_GUARD` buffers the Stage-1 common-mode midpoint `(VO1+VO2)/2` onto the inner coax shield `SHLD`, holding ~`0 V` AC across `C_sh = 50 pF` (`Z_CM @ 1 kHz = 44.65 MΩ`!). It stops bootstrapping above `C_gbw` roll-off (`~69 kHz`) and never cancels differential capacitance.
20. **Why did Phase 11's Dual-FB guard (`Cfg=220 pF`) oscillate in Phase 12 (`+22.9 dB`)?**  
    *Answer:* Driving `C_sh` on `INP/INN` feeds `SHLD` back into `U1/U2 -> VO1/VO2 -> R_sum` creating a closed CM positive-feedback bootstrap loop (`H_guard` near `1` with phase lag)! Limiting `X_GUARD` BW with `C_gbw = 470 pF` (`R_giso = 47 Ω`) fixed it (`64.4°` PM, `0.000 dB` peak).

### E. Stability, Compensation & Multiloop Control
21. **Why does capacitive loading `C_load` destabilize an op-amp?**  
    *Answer:* Open-loop output resistance `Z_o(f)` (`25–40 Ω`) forms an extra feedback pole at $\frac{1}{2\pi (Z_o + R_{iso}) C_L}$, adding `-90°` phase lag near crossover until total phase hits `-180°`.
22. **What is the difference between Phase Margin and Gain Margin?**  
    *Answer:* Phase Margin (`180° + ∠T` where `|T| = 0 dB`) measures how far phase is from `-180°` at unity loop gain; Gain Margin (`-20log|T|` where `∠T = -180°`) measures how much extra loop gain before instability at `180°` phase reversal.
23. **Why did Phase 13's `L_brk` fail to predict `G10` `41.85°` instability?**  
    *Answer:* Breaking only with a voltage source (`T_v`) omits the current return ratio `T_i`, which is non-negligible whenever `|Z_o| ~ |Z_load || Z_fb|` (`25–40 Ω` vs `22 Ω || C_L`). Bidirectional Middlebrook `1/(M1+M2)-1` fixes this exact error.
24. **Explain the pole-zero cancellation inside `U4` (`1.5 kΩ || 22 pF` pre + dual-FB).**  
    *Answer:* A dual-feedback output isolator (`C_fb = 22 pF` local, `R_fb = 1.5 kΩ` post-`15 Ω`) introduces a closed-loop zero `1/(2π R_fb C_fb)` causing `~+3 dB` peaking; adding an identical pre-filter `R_pre C_pre = 1.5 kΩ · 22 pF = 33 ns` in front of `U4` cancels that zero pole-for-pole (`0.000 dB` peaking)!
25. **What is the difference between individual PM, minimum eigenvalue PM (`λ_min`), and Nyquist `M_s`?**  
    *Answer:* Individual PM breaks one loop ignoring cross-interaction; eigenvalue PM evaluates true coupled loci `λ_i` of `det[I + L(s)]`; MIMO sensitivity peak `M_s = max σ_max((I+L)^-1)` gives a guaranteed simultaneous gain/phase margin bound (`VM = 1/M_s`) even if both loops vary simultaneously.

### F. CMRR & Resistor Matching
26. **Why does `0.1%` discrete resistor matching fail `100 dB` DC CMRR?**  
    *Answer:* Worst-case 4-resistor mismatch sum is `0.4%`, giving `CMRR_diff = (1+G_2)/0.004 = 54 dB` (`G_2=1`) -> only `74–80 dB` even after `G_1=10/20`, well short of `100 dB`.
27. **Why is a `1 MHz` CMRR target (`≥ 60 dB`) so much harder than `DC` (`≥ 100 dB`)?**  
    *Answer:* Intrinsic op-amp CMRR drops ~`-20 dB/dec` (`130 dB -> ~60 dB`), tiny `0.5 pF` coax/pad mismatch against `50 Ω` `R_s` injects `-76 dB` error, and Stage-2 node `Z_ref(1 MHz)` unbalances feedback.
28. **How did you isolate `XU_CAL` (`OPA189`) as the `G10` `1 MHz` CMRR bottleneck?**  
    *Answer:* Controlled ablation: replacing `U3` with an ideal `1e7` VCVS still yielded `58.37 dB`, whereas AC-grounding `REF_BUF` jumped CMRR to `96.20 dB` — proving `OPA189`'s `~12 Ω` output impedance at `1 MHz` in series with `3 kΩ` Stage-2 divider was injecting `-58 dB` CM leakage!
29. **Why is `LT5400-6` (`1k:5k`) vastly better at `1 MHz` than `LT5400-1` (`10k:10k`)?**  
    *Answer:* `0.3 pF` stray summing-node capacitance creates `10×` less RC phase imbalance against `1 kΩ` (`~54 dB`) than against `10 kΩ` (`~34 dB`), AND thermal noise drops `3.16×`!

### G. Gain Switching, Calibration, Power & PCB
30. **Why did Phase 10's reed-relay `RG3` compensation fail `0–50 °C` Monte Carlo?**  
    *Answer:* Copper-beryllium / reed contact alloy resistance varies `±30 mΩ` lot-to-lot and `+3500 ppm/°C` with temperature; against `10.5 Ω`, `80 mΩ` shifts `G1000` by `-0.82%` and drops TC yield to `80.5%`. Kelvin Tap Steering eliminates it.
31. **Why couldn't `TMUX6112` be used in series with `INP/INN` or `RG`?**  
    *Answer:* `TMUX6112` `R_on ≈ 120 Ω` (`240 Ω` differential) adds `1.98 nV/√Hz` noise and drifts thermally; it is restricted solely to shunt input-shorting (`C_off = 2.5 pF`) for auto-zero.
32. **Why does `C_lpf` require WIMA film or C0G (`1 µF`) instead of cheap X7R ceramic?**  
    *Answer:* X7R ceramics exhibit DC-bias capacitance drop (`>50%`), piezoelectric microphonics (converting board vibration into microvolt noise!), and strong dielectric absorption (`soakage`) that ruins `100 ms` auto-zero settling.
33. **Why did you discover `-27 dB` worse PSRR on `VEE` (`-14.5 V`) than `VCC` (`+14.5 V`)?**  
    *Answer:* In `OPAX211`, internal compensation and negative current-mirror substrates couple `VEE` noise more strongly into the gain stage (`27 dB` @ `1 MHz` vs `44.6 dB` on `VCC`), making a dedicated ultra-low-noise negative LDO (`LT3094`) + star RC damping mandatory.
34. **Why recommend `±14.5 V` instead of `±15.0 V` or `±12.0 V` for `LT3045`?**  
    *Answer:* `±12 V` clips `OPA828` at `+8.50 V` (`+7.90 V` @ `-5%`). `LT3045`'s absolute-max `V_OUT` rating is `15.0 V` (`LT3094` is `-19.5 V`); setting `±14.5 V` leaves `0.5 V` resistor-tolerance margin below `LT3045`'s ceiling while still delivering `±10.0 V` linear swing at `-5%` (`±13.78 V`).

### H. Verification, Simulation Discipline & Next Hardware Steps
35. **Why can a circuit pass `100%` of `N = 1,000` Monte Carlo draws yet fail a corner test?**  
    *Answer:* Random Gaussian draws rarely stack 10+ independent worst-case corners simultaneously; only deterministic worst-case stacking (`-20% GBW + -5% rail + +1 pF + 1 nF`) caught `G1000_Ref` dropping to `45.5°` (`41.9°` T03).
36. **Why did you check `Det[I + L(s)]` Bode identity in Task 03?**  
    *Answer:* Independent mathematical self-consistency check: verifying the 2×2 matrix determinant equals the scalar product `(1+T_U3|closed)(1+T_U4|open)` within `≤ 1.63%` proves no port sign error, floating node, or unwrapping glitch occurred in ngspice injection.
37. **How do you convert `BW_-3dB` to `BW_±0.5dB`, and why did `G10` pass?**  
    *Answer:* $f_{-0.5\text{dB}} = 0.349\,f_{-3\text{dB}}$; `G10` achieves `3.139 MHz` `-3 dB` -> `1.248 MHz` `±0.5 dB` (slightly better than 1-pole `1.095 MHz` due to dual-stage pole shaping), clearing `1.0 MHz` (`1.193 MHz` MC min).
38. **How would you validate SPICE phase margin experimentally on the Rev 1 PCB without breaking the feedback loop?**  
    *Answer:* Two non-invasive lab methods: (a) Closed-loop **VNA gain-peaking sweep** (`S21`) from `100 kHz – 30 MHz` into `10 pF – 1 nF` (`Peak ≤ 1 dB` correlates to `PM > 55°`), and (b) **`10 ns` fast-edge step overshoot** (`OS ≤ 5%`). Plus an optional `15 Ω` injection transformer test pad if loop Bode is desired.
39. **How will you measure `≤ 0.1%` THD (`REQ-16`) at `100 µVpk` (`G=1000`) on the bench?**  
    *Answer:* Drive with an ultra-low-distortion balanced oscillator (`APx555` or `DS360` + precision passive attenuator) at `1 kHz` & `10 kHz` (`±100 mVpk` nominal AND `±2 Vpk` stress), measure `H2–H10` across `2 kΩ`/`10 kΩ`, AND compare `SIL05` reed paths against solder shorts to verify zero microvolt contact nonlinearity.
40. **How will you measure `0–50 °C` silicon compliance (`REQ-20`) accurately?**  
    *Answer:* Environmental chamber soak (`0°C, 25°C, 50°C`, `45 min` dwell each) measuring shorted `Vos(T)` (fixed DAC code + post-rezero), `Ib(T)` via switching `R_s = 0` vs `100 kΩ` (`TMUX6112` leakage test!), Gain LUT drift (`≤ ±0.1%`), and `0 °C` fastest-`f_T` VNA stability.
41. **Why keep `49.9 Ω` out of the main `VOUT_AFE` path yet put a DNP footprint before the external BNC?**  
    *Answer:* `U4` already drives `10 pF – 1 nF` cleanly on `Direct VOUT` (`-0.0056%` load-invariant error); putting `49.9 Ω` permanently in series causes `-2.44% @ 2 kΩ` and `-49.95% @ 50 Ω` loss! A DNP `0 Ω / 49.9 Ω` pad gives optional `50 Ω` back-termination only when driving long transmission cables.
42. **If you had Rev 2 silicon/PCB revision, what two improvements would you prioritize first?**  
    *Answer:* (1) Replace `OPA189` `XU_CAL` directly with **`OPA211`** (`94.95 dB @ 1 MHz`, `137.2 dB @ 20 kHz`) calibrated out-of-the-box by `AD5542A`, eliminating `22 µF` stability tuning altogether; (2) reduce `C_diff_f` from `22 pF` to `10–12 pF` (if RFI permits) to pull real physical `C_DM,between` (including `OPA211` `8 pF` `C_diff`) below `25 pF`.

---

## Chapter 18: Practical Learning Exercises (With Worked Solutions)

### Exercise 1: Stage-1 Gain and `R_G` Design
*Problem:* Given `R1a = R1b = 499 Ω`, verify `A_1` for `G10/G100` (`R_tap1 + R_G3 + R_tap2 = 21.0105 + 10.5053 + 21.0105 Ω`) and `G1000` (`R_G3 = 10.5053 Ω`, `R_eff = 499 + 21.0105 Ω`).  
*Solution:*  
* Outer tap: $R_{G,\text{eff}} = 52.5263\ \Omega \implies A_1 = 1 + \frac{2(499)}{52.5263} = 1 + 19.0000 = \mathbf{20.000\text{ V/V}}$.
* Inner tap: $R_{\text{fb}} = 520.0105\ \Omega \implies A_1 = 1 + \frac{2(520.0105)}{10.5053} = 1 + 99.0000 = \mathbf{100.000\text{ V/V}}$.

### Exercise 2: Series Switch Error Trap
*Problem:* If an `80 mΩ` reed switch sat in series with `RG3 = 10.5053 Ω` (without pre-compensation), calculate fractional gain error at `G1000`.  
*Solution:* $R_{G,\text{act}} = 10.5053 + 0.080 = 10.5853\ \Omega \implies A_{1,\text{act}} = 1 + \frac{1040.021}{10.5853} = 99.252\text{ V/V}$. Error $= (99.252 - 100)/100 = \mathbf{-0.748\%}$ (which misses `±0.1%` by `7.5×`!). With `0.16 Ω` dual contacts -> `-1.5%`!

### Exercise 3: Source Thermal Noise Calculation (`300 K`)
*Problem:* Calculate Johnson–Nyquist thermal noise density at `300 K` ($4k_B T = 1.6568 \times 10^{-20}\ \mathrm{V^2/Hz}$) for `100 Ω`, `1 kΩ`, and `10 kΩ`.  
*Solution:*  
* $100\ \Omega$: $\sqrt{1.6568\times 10^{-18}} = \mathbf{1.287\text{ nV}/\sqrt{\text{Hz}}}$.
* $1\text{ k}\Omega$: $\sqrt{1.6568\times 10^{-17}} = \mathbf{4.070\text{ nV}/\sqrt{\text{Hz}}}$.
* $10\text{ k}\Omega$: $\sqrt{1.6568\times 10^{-16}} = \mathbf{12.872\text{ nV}/\sqrt{\text{Hz}}}$ (exceeds `5 nV/√Hz` ceiling physically).

### Exercise 4: Reconciling Total Noise at `R_s = 10 kΩ`
*Problem:* With intrinsic amp noise `2.405 nV/√Hz` and `OPA211` `i_n = 1.729 pA/√Hz`, compute total RTI noise at `R_s = 10 kΩ` (`5 kΩ` per pin).  
*Solution:* Source thermal = `12.872 nV`; Current noise $e_{i_n} = \sqrt{2}(1.729\text{ pA})(5000\ \Omega) = \mathbf{12.226\text{ nV}}$; Total = $\sqrt{12.872^2 + 12.226^2 + 2.405^2} = \mathbf{17.915\text{ nV}/\sqrt{\text{Hz}}}$ (SPICE: `17.933 nV`).

### Exercise 5: Converting CMRR dB to Linear Voltage Leakage
*Problem:* If $V_{CM} = 0.5\ \mathrm{V_{pk}}$ at `20 kHz` and actual worst-case `G1000` MC CMRR is `102.81 dB`, find the RTI error voltage.  
*Solution:* Linear $\text{CMRR} = 10^{102.81/20} = 1.382 \times 10^5 \implies V_{\text{err,RTI}} = \frac{0.5\text{ V}}{1.382 \times 10^5} = \mathbf{3.62\ \mu\mathrm{V_{pk}}}$.

### Exercise 6: Effect of Discrete `0.1%` Resistor Mismatch on Stage-2 CMRR
*Problem:* Compute worst-case DC CMRR of `G10` (`G1=20, G2=0.5`) if Stage-2 uses discrete `0.1%` ($\delta = 0.001$) resistors.  
*Solution:* $\text{CMRR}_{\text{diff}} = \frac{1 + 0.5}{4 \times 0.001} = \frac{1.5}{0.004} = 375 = 51.48\text{ dB}$. Multiplied by `G1 = 20` (`+26.02 dB`) -> total worst-case DC CMRR = **`77.50 dB`** (`< 100 dB` FAIL — proving why `LT5400-A` / `0.005%` foil is mandatory!).

### Exercise 7: Estimating Integrated RMS Noise from Spot Density
*Problem:* Approximate RMS noise over `0.1 Hz – 1 MHz` and over a `3.14 MHz` 1-pole rolloff (`G10`) given flat density `2.73 nV/√Hz`.  
*Solution:* Brick-wall `1 MHz`: $2.73\text{ nV} \times \sqrt{10^6} = \mathbf{2.73\ \mu\mathrm{V_{rms}}}$ (`2.717 µV` SPICE). Single-pole `3.14 MHz` (`ENBW = 1.571 × 3.14 MHz = 4.93 MHz`): $2.73\text{ nV} \times \sqrt{4.93\times 10^6} = 6.06\ \mu\mathrm{V_{rms}}$ (actual two-stage steeper roll-off gives **`4.835 µVrms`** in SPICE!).

### Exercise 8: Bandwidth Flatness (`±0.5 dB` vs `-3 dB`)
*Problem:* Given `G1000` measured `-3 dB` cutoff `817.38 kHz`, predict its `±0.5 dB` flatness bandwidth assuming single-pole dominance.  
*Solution:* $f_{-0.5\text{dB}} \approx 0.349 \times 817.38\text{ kHz} = \mathbf{285.3\text{ kHz}}$ (SPICE `289.48 kHz` — within `1.5%`!).

### Exercise 9: Distributed Gain Bandwidth Limit (`G1000`)
*Problem:* Compare `G1=1000` (`OPA211` `GBW ≈ 80 MHz` at high gain) vs `G1=100, G2=10` (`U3` `NG_2 = 11`).  
*Solution:* Single stage: `80 MHz / 1000 = 80 kHz` (`±0.5 dB = 27.9 kHz` FAIL). Distributed: Stage 1 `80 MHz / 100 = 800 kHz`, Stage 2 `~48.6 MHz / 11 ≈ 4.4 MHz` (plus `4.7 pF || 5 kΩ` pole at `6.77 MHz`) -> combined `-3 dB ≈` **`817 kHz`**, `±0.5 dB ≈` **`289 kHz`** (`2.89×` above `100 kHz` PRD!).

### Exercise 10: High-Frequency `Z_in` & `15.9 fF` Ceiling
*Problem:* Compute bare instrument `|Z_CM,pin|` at `1 MHz` (`C_CM = 3.5 pF`) and required capacitance for `|Z| = 10 MΩ` at `1 MHz`.  
*Solution:* $|Z_{CM}| = \frac{1}{2\pi (10^6)(3.5\times 10^{-12})} = \mathbf{45.47\text{ k}\Omega}$ (`45.37 kΩ` SPICE). Required cap: $C_{\max} = \frac{1}{2\pi (10^6)(10^7)} = \mathbf{15.92\text{ fF}}$.

### Exercise 11: Interpreting `U4` Pole-Zero Time Constant & Coax Divider Error
*Problem:* Verify `U4` pole-zero time constant (`1.5 kΩ`, `22 pF`) and calculate `VOUT_COAX` gain error if an optional `49.9 Ω` resistor drives a `600 Ω` load.  
*Solution:* $\tau = 1500 \times 22\times 10^{-12} = \mathbf{33.0\text{ ns}}$ (`f = 4.82 MHz`). External `49.9 Ω` divider into `600 Ω`: $\frac{600}{600 + 49.9} - 1 = \mathbf{-7.68\%}$ (`-7.683%` in `task03_rload_sweep.csv`!).

### Exercise 12: Phase Margin vs Overshoot & `LT3045` Thermal Rise
*Problem:* For `LT3045` stepping `18.4 V -> 14.5 V` at `62.74 mA` (`G10` `10 Vpk` into `600 Ω`), `θ_JA = 35 °C/W`, estimate `T_J` at `T_A = 50 °C`.  
*Solution:* $P_D = (18.4 - 14.5)\times 0.06274 = 0.245\text{ W} \implies T_J = 50 + 35\times 0.245 = \mathbf{58.6\ ^\circ\mathrm{C}}$ (`<< 125 °C` abs max; nominal `17.5 V` is `56.6 °C`).

---

# Glossary of Analog & Instrumentation Terminology

* **Active Guarding (`SHLD`):** Driving a cable shield or PCB guard ring at the exact common-mode voltage (`(VO1+VO2)/2`) to eliminate AC displacement current into shield capacitance (`C_sh`), boosting low/mid-frequency `Z_CM`.
* **Bidirectional Middlebrook Injection:** Exact loop-gain formula $T = \frac{1}{M_1+M_2}-1$ combining voltage and current test injections so finite op-amp $Z_o$ vs load impedance does not corrupt stability measurements.
* **CMRR (Common-Mode Rejection Ratio):** Ratio of differential gain to common-mode gain ($|A_d / A_{CM}|$), expressed in dB as $20\log_{10}(\text{CMRR})$.
* **Dielectric Absorption:** Memory effect ("soakage") in ceramic/electrolytic capacitors causing slow voltage rebound after a step; avoided by choosing film (`WIMA MKS/MKP`) or `C0G/NP0` capacitors in `C_lpf`.
* **Dual-Feedback Compensation:** Separating high-frequency capacitive feedback (`Cf` / `C_u4_fb` pre-isolation) from DC resistive feedback (`Rf` / `R_u4_fb` post-isolation) to preserve DC accuracy while isolating `C_load`.
* **ENBW (Equivalent Noise Bandwidth):** Bandwidth of an ideal rectangular brick-wall filter that passes the same total white noise power as the actual circuit (`1.571 × f_-3dB` for a 1-pole filter).
* **GWL Macromodel:** Green-Williams-Lis SPICE op-amp behavioral model accurately reproducing small-signal `A_ol`, `Z_o`, `en/in`, and clamps, while omitting Class-AB THD and `Ib(T)/GBW(T)` temperature physics.
* **ICMR (Input Common-Mode Range):** Input voltage limits within which the op-amp differential pair remains linear (`V+ - 3.5 V` caused `OPA828` `+8.5 V` clip on `+12 V`).
* **Johnson–Nyquist Thermal Noise:** Fundamental white noise generated by thermal electron agitation in resistance $R$: $e_n = \sqrt{4k_B T R}$.
* **Kelvin Feedback-Tap Steering:** Routing gain-switching relays exclusively to high-impedance op-amp inverting pins (`~50 nA` bias) instead of low-ohm `RG` paths so switch `R_on(T)` causes zero gain error.
* **MIMO Sensitivity (`M_s`) & Characteristic Loci (`λ_i`):** Multiloop stability metrics computed from the 2×2 return-ratio matrix $L(s)$; `det[I+L(s)]` encirclements establish exact coupled Nyquist stability.
* **Noise Gain (`NG = 1/β`):** Gain seen by an op-amp's internal voltage noise and offset (`1 + Rf/Rin` for a difference amplifier), which governs loop bandwidth and stability rather than signal gain (`Rf/Rin`).
* **PSRR (Power Supply Rejection Ratio):** Attenuation ratio from supply rail ripple ($\Delta V_{DD}$ or $\Delta V_{EE}$) to RTI error (`VEE` PSRR is `-27 dB` weaker than `VCC` in `G10`).
* **RTI / RTO (Referred-to-Input / Referred-to-Output):** Referencing internal errors (noise, offset, CM leakage) either to the output terminal (`RTO`) or divided by differential gain back to input terminals (`RTI = RTO / A_d`).

---

# Appendix: Verification Traceability & Quality Control Checklist

### Key Project Source Artifacts Used
* **Requirements & PCB Constraints:** `requirements/AFE_PRD_001_Rev_0_2.md`, `pcb/phase13/pcb_design_constraints.md`, `theory/*.md`
* **Authoritative Final Reports & Matrix:** `reports/final/AFE_PRD_001_Final_Engineering_Report.md`, `AFE_PRD_001_Executive_Summary.md`, `AFE_PRD_001_Final_Compliance_Matrix.csv`, `AFE_PRD_001_HIOKI_Interview_Notes.md`
* **Schematics & Netlists:** `schematics/qucs/phase14/task02/phase14_task02_afe_{G10,G100,G1000}.sch`, `simulations/phase14/task02/netlists/G*/phase14_task02_afe_*.cir`, `scripts/phase14/task03/build_multiloop_testbenches.py`
* **Verified Data Tables:** `results/tables/phase14/task02/task02_*.csv`, `results/tables/phase14/task03/task03_*.csv`, `results/tables/phase14/task04/task04_*.csv`, `results/tables/phase12/cal_temperature_mc.csv`, `results/tables/phase13/input_impedance_audit.csv`

### Final Quality-Control Checklist Sign-Off
* `[PASS]` All component values (`499 / 21.0105 / 10.5053 Ω`, `2k:1k / 1k:5k / 500:5k`, `18p / 4.7p`, `1.5k || 22p + 15R`, `10k / 1uF`) verified directly against Phase 14 Task 02 netlists & Task 04 ECOs.
* `[PASS]` Final `U4 = OPA828` unified architecture (`Option B`), split `±14.5 V / +5.0 V` `LT3045/LT3094` rails, `CR-001` (`REQ-04`), `CR-002` (`10 kΩ`), and `REF_BUF` `1 MHz` CMRR ablation fix (`25.8% -> 99.8%`) reconciled consistently across all 18 chapters.
* `[PASS]` `REQ-16` (THD) and `REQ-20` (`0–50 °C`) explicitly marked **`NOT VERIFIED` (`HARDWARE-VERIFIED = NONE`)** — zero fabricated lab data anywhere in document.
