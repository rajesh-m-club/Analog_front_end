# Bandwidth, Flatness, Slew Rate & Stability Analysis — AFE-PRD-001

## 1. Closed-Loop Bandwidth vs. Gain

For a voltage-feedback op-amp with dominant-pole open-loop gain $A_{OL}(s) \approx \frac{A_0}{1 + s/\omega_p} \approx \frac{\omega_T}{s}$ (where $f_T = \text{GBW}$):
- **Stage 1 closed-loop transfer function:**
  $$H_1(s) = \frac{G_1}{1 + \frac{s\,G_1}{\omega_{T1}}}, \qquad f_{-3\text{dB},1} = \frac{f_{T1}}{G_1}$$
- **Stage 2 closed-loop transfer function:**
  The noise gain of the 4-resistor difference amplifier is $NG_2 = 1 + G_2$ (for $G_2 = 1$, $NG_2 = 2$!):
  $$H_2(s) = \frac{G_2}{1 + \frac{s\,(1 + G_2)}{\omega_{T2}}}, \qquad f_{-3\text{dB},2} = \frac{f_{T2}}{1 + G_2}$$
- **Combined 2-stage bandwidth & $\pm 0.5\text{ dB}$ passband flatness:**
  For a single-pole rolloff, $|H(f)| = 1/\sqrt{1 + (f/f_{-3\text{dB}})^2}$ drops by $-0.5\text{ dB}$ ($0.9441$) at:
  $$f_{-0.5\text{dB}} = f_{-3\text{dB}} \sqrt{10^{0.05} - 1} \approx \mathbf{0.349\, f_{-3\text{dB}}}$$
  Therefore, achieving $\pm 0.5\text{ dB}$ flatness up to $f_{\text{spec}}$ with a first-order Butterworth rolloff requires:
  - Mode 1 ($f_{\text{spec}} = 1\text{ MHz}$): $f_{-3\text{dB}} \ge \mathbf{2.86\text{ MHz}}$
  - Mode 2 ($f_{\text{spec}} = 500\text{ kHz}$): $f_{-3\text{dB}} \ge \mathbf{1.43\text{ MHz}}$
  - Mode 3 ($f_{\text{spec}} = 100\text{ kHz}$): $f_{-3\text{dB}} \ge \mathbf{286\text{ kHz}}$

## 2. Why Conventional Single-Gain-Stage ($G_2 = 1$) Fails Mode 3 Flatness
With $G_2 = 1$ and $G_1 = 1000$, `OPA211` ($f_T \approx 45\text{ MHz}$ at low gain, $80\text{ MHz}$ at $G=100$) achieves only $f_{-3\text{dB}} \approx 80\text{ kHz} < 100\text{ kHz}$ (and $-0.5\text{ dB}$ at $28\text{ kHz}$).

**Distributed Gain Solution (Optimization Candidate):**
Split gain across Stage 1 and Stage 2 (or add a dedicated Stage 3 gain block):
- **Mode 1 ($G=10$):** $G_1 = 10, G_2 = 1 \implies f_{-3\text{dB},1} \approx 4.5-8\text{ MHz}$ (`OPA211`), $f_{-3\text{dB},2} \approx 22.5\text{ MHz}$ (`OPA828`/`OPA211`) -> Combined $f_{-3\text{dB}} > 4\text{ MHz}$, $-0.5\text{ dB}$ BW $> 1.4\text{ MHz}$!
- **Mode 2 ($G=100$):** $G_1 = 20, G_2 = 5$ (or $G_1 = 50, G_2 = 2$) -> With $G_1 = 20, G_2 = 5$: $f_{-3\text{dB},1} \approx 3-4\text{ MHz}$, $f_{-3\text{dB},2} \approx 45/6 = 7.5\text{ MHz}$ -> Combined $f_{-3\text{dB}} > 2.5\text{ MHz}$, $-0.5\text{ dB}$ BW $> 0.87\text{ MHz} > 500\text{ kHz}$!
- **Mode 3 ($G=1000$):** $G_1 = 200, G_2 = 5$ (or $G_1 = 100, G_2 = 10$) -> With $G_1 = 200, G_2 = 5$: $f_{-3\text{dB},1} \approx 400\text{ kHz}$, $f_{-3\text{dB},2} \approx 7.5\text{ MHz}$ -> Combined $f_{-3\text{dB}} \approx 400\text{ kHz}$, $-0.5\text{ dB}$ BW $\approx 140\text{ kHz} > 100\text{ kHz}$!

## 3. Slew-Rate & Power-Bandwidth Check
Nominal full-scale output is $\pm 100\text{ mV}$ ($V_{pk} = 0.1\text{ V}$). Even at $1\text{ MHz}$:
$$SR_{\min} = 2\pi f_{\max} V_{pk} = 2\pi (10^6)(0.1\text{ V}) = \mathbf{0.628\text{ V}/\mu\text{s}}$$
Even under $10\times$ overload ($\pm 1\text{ V}$ at $1\text{ MHz}$), $SR = 6.28\text{ V}/\mu\text{s}$. `OPA211` ($27\text{ V}/\mu\text{s}$) and `OPA828` ($150\text{ V}/\mu\text{s}$) have $>40\times$ slew-rate margin for nominal full-scale signals.

## 4. Stability & Parasitic Capacitance Effects
- **Input Capacitance Pole on Feedback:** At $U_1, U_2$ inverting pins, $C_{inv} = C_{dm} + C_{cm} + C_{\text{pcb}} \approx 10-12\text{ pF}$ forms a zero in noise gain $1/\beta$ at:
  $$f_z = \frac{1}{2\pi (R \parallel (R_G/2))\, C_{inv}}$$
  - If $R = 500\text{ }\Omega$ (or $1\text{ k}\Omega$), at $G_1=10$ ($R_G/2 = 55.6\text{ }\Omega$): $R \parallel (R_G/2) = 50\text{ }\Omega$, so $f_z = \frac{1}{2\pi (50)(12\text{ pF})} = 265\text{ MHz} \gg f_T$ (completely benign!).
  - If $R$ were $20\text{ k}\Omega$ ($R \parallel (R_G/2) = 2\text{ k}\Omega$), $f_z = 6.6\text{ MHz} < f_T$ -> causes severe peaking and oscillation! Keeping $R \le 1\text{ k}\Omega$ guarantees wide phase margin without large $C_f$ compensation!
- **Switch Parasitic Capacitance ($C_{on}, C_{off}$):** Adding a CMOS switch across $R_G$ adds $C_{sw} \approx 4-45\text{ pF}$ in parallel with $R_G$ (and to ground), which shunts $R_G$ at high frequencies and creates a gain-boosting zero if $C_{sw} R_G$ is non-negligible. With $R_G = 111\text{ }\Omega$ and $C_{sw} = 5\text{ pF}$ (`TMUX6112`), $f = \frac{1}{2\pi(111)(5\text{ pF})} = 286\text{ MHz}$; with `ADG1412` ($C_{sw} = 43\text{ pF}$), $f = 33\text{ MHz}$.
- **Output Capacitive Loading:** Stage 2 (`U3`) driving a coaxial cable or test probe ($C_L \ge 50-100\text{ pF}$) needs a series isolation resistor ($R_{iso} \approx 20-50\text{ }\Omega$) or high capacitive drive margin.
