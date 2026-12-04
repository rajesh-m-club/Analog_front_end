# Frozen Design Requirements — AFE-PRD-001 Rev 0.2

## 1. Input Specifications
- **Input Type:** Differential voltage ($V_{id} = V_{in+} - V_{in-}$)
- **Differential Input Ranges:** $\pm 100\text{ }\mu\text{V}$, $\pm 1\text{ mV}$, $\pm 10\text{ mV}$
- **Nominal Source Impedance:** $50\text{ }\Omega$ on positive lead + $50\text{ }\Omega$ on negative lead ($100\text{ }\Omega$ total balanced differential)
- **Source Impedance Sensitivity Sweep:** $10\text{ }\Omega$, $100\text{ }\Omega$, $1\text{ k}\Omega$, $10\text{ k}\Omega$ total balanced differential
- **Target Input Impedance:** $\ge 10\text{ M}\Omega$ per input (distinguish $Z_{in,diff}$ and $Z_{in,cm}$)
- **Common-Mode Input Voltage ($V_{cm}$):** Initial design target $\pm 0.5\text{ V}$ (verify amplifier ICMR compliance)

## 2. Gain Configurations & Ranges
| Mode | Differential Gain ($A_d$) | Intended Input Range | Nominal Full-Scale Output |
|---|---:|---:|---:|
| Mode 1 | 10 V/V (20 dB) | $\pm 10\text{ mV}$ | $\pm 100\text{ mV}$ |
| Mode 2 | 100 V/V (40 dB) | $\pm 1\text{ mV}$ | $\pm 100\text{ mV}$ |
| Mode 3 | 1000 V/V (60 dB) | $\pm 100\text{ }\mu\text{V}$ | $\pm 100\text{ mV}$ |

- Programmable gain switching via switched gain-setting resistors (ideal switch baseline + non-ideal switch $R_{on}, C_{off}, C_{on}, I_{leak}$ parasitics).
- Prevent output saturation and define overload recovery behavior when oversized inputs occur on high-gain ranges.

## 3. Bandwidth & Flatness
| Gain | Target -3 dB Bandwidth | Passband Flatness |
|---:|---:|---|
| 10 | DC – 1 MHz | $\pm 0.5\text{ dB}$ |
| 100 | DC – 500 kHz | $\pm 0.5\text{ dB}$ |
| 1000 | DC – 100 kHz | $\pm 0.5\text{ dB}$ |

## 4. Noise Specifications
- **Input Voltage Noise Density:** $\le 5\text{ nV}/\sqrt{\text{Hz}}$ at $1\text{ kHz}$
- **Integrated Input-Referred Noise:** $\le 10\text{ }\mu\text{V}_{\text{rms}}$ from $0.1\text{ Hz}$ to $1\text{ MHz}$
- Must include white noise, $1/f$ noise, input current noise, source thermal noise, gain resistor noise, difference amplifier resistor noise, output-stage noise, power-supply noise, and protection network noise.

## 5. Accuracy, Linearity, CMRR & Environment
- **Input-Referred Offset ($V_{os,in}$):** $\le 50\text{ }\mu\text{V}$
- **Gain Error:** $\le 0.1\%$ after calibration
- **THD:** $\le 0.1\%$ under defined test conditions
- **Temperature Range:** $0\text{ }^\circ\text{C}$ to $50\text{ }^\circ\text{C}$ (characterize at $0\text{ }^\circ\text{C}, 25\text{ }^\circ\text{C}, 50\text{ }^\circ\text{C}$)
- **CMRR Targets:**
  - DC: $\ge 100\text{ dB}$
  - 20 kHz: $\ge 80\text{ dB}$
  - 1 MHz: $\ge 60\text{ dB}$
- **Additional Metrics:** Offset drift, gain drift, settling time, overshoot, slew-rate limits, output swing, overload recovery.
- **Proposed Supply Rails:** $\pm 5\text{ V}$ nominal.
