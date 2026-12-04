# AFE-PRD-001 — HIOKI Technical & Engineering Interview Notes

> **Preparation Rule:** Always state clearly what is **`SIMULATED` / `ANALYTICALLY VERIFIED`** vs **`NOT VERIFIED` (`HARDWARE-VERIFIED = NONE`)**. Instrumentation interviewers at HIOKI value honest first-principles reasoning and catching your own simulation flaws far more than pretending every spec passed cleanly.

---

## Part 1: Direct Engineering Answers to the 13 Core Design Questions

### 1. Why did you choose a 3-op-amp instrumentation architecture (`OPA211` front end) instead of a monolithic INA or JFET front end?
- **Vs. JFET (`OPA828`) Front End:** `OPA828` has `4.0 nV/√Hz` input voltage noise vs `OPA211`'s `1.1–1.25 nV/√Hz`. With two input op-amps (`√2`), differential front-end `OPA828` measured **`6.17 nV/√Hz`** RTI at `1 kHz` in `G=100` (`phase13_input_impedance_and_prd_change.md`) — violating the `≤ 5.0 nV/√Hz` PRD (`REQ-13`) — AND its `9.0 pF` `C_cm` yielded **`3×` lower** high-frequency `|Z_CM|` (`15.2 kΩ` vs `45.5 kΩ` @ `1 MHz`).
- **Vs. Monolithic `INA849`:** Although `INA849` hits `2.05 nV/√Hz`, its `500 µV` max `Vos` (`4×` worse), lower HF `|Z_CM|` (`18.7 kΩ @ 1 MHz`), and **inability to insert Kelvin feedback-tap gain steering** around external resistors made discrete `OPA211 + LT5400` superior across gain accuracy and programmable gain modes (`G=10/100/1000`).

### 2. Why did you use Kelvin feedback-tap gain switching?
- In `G=1000`, Stage-1 gain `G1 = 100` uses `R_G3 = 10.5053 Ω`. Putting an `80 mΩ` reed-relay contact (`ΔR_on(T)` `~50–100 mΩ`) in series with `R_G3` caused `-0.82%` error in Phase 10 and dropped `0–50 °C` MC yield to `80.5%`.
- **Kelvin Tap Steering** places the `80 mΩ` relay contacts strictly on the **op-amp `IN-` feedback nodes** (`0 A` signal current — only `40–60 nA` `OPA211` `Ib`), removing switch `R_on` and its `ppm/°C` drift completely from the gain equation.

### 3. Why is the input impedance specification `≥ 10 MΩ` across the full measurement bandwidth physically unachievable?
- At `f = 1 MHz`, achieving `|Z| ≥ 10 MΩ` requires $C_{\text{total}} \le \frac{1}{2\pi(1\text{ MHz})(10\text{ M}\Omega)} = \mathbf{15.9\text{ fF}}$.
- Every protected front end carries unavoidable shunt capacitance: our bare guarded Task 02 input has `3.5 pF/pin` CM (`2 pF` `OPAX211` `C_cm` + `1.5 pF` ESD = **`45.37 kΩ` at `1 MHz`**, `45.37 MΩ` at `1 kHz`), and **`26.25 pF` between inputs** (`22 pF` RFI cap + `2.5 pF` `TMUX6112` + strays -> `6.00 kΩ` total DM at `1 MHz`).

### 4. What is the exact difference between differential-mode (`Z_DM`) and common-mode (`Z_CM`) input impedance?
- **`Z_CM,pin`:** Equal AC potential applied to both `INP` and `INN` (`V_dm = 0`). Capacitance *between* pins (`C_diff_f`, `C_tmux`, `C_diff,ic`) draws zero current, so only shunt elements to `GND` (`C_cm,ic`, `C_esd`) and unbootstrapped `(1 - H_guard) C_sh` load each pin (`3.5 pF/pin` bare; `Z_CM,total = Z_CM,pin / 2`).
- **`Z_DM`:** Balanced `±0.5 V_dm` applied (`V_cm = 0`). By Miller doubling, every `C` bridged across `INP–INN` appears as **`2× C`** per pin to virtual ground (`C_DM,pin = 52.5 pF/pin`, `Z_DM,total = 2 × Z_DM,pin` corresponding to `26.25 pF` between pins). Active guarding bootstraps **CM** triax coax at `1 kHz` (`44.65 MΩ`), NOT **DM** coax (`+50 pF` across shield still adds `25 pF` differential)!

### 5. Why does source resistance `10 kΩ` cause `17.93 nV/√Hz` even though the amplifier spec is `≤ 5 nV/√Hz`?
- **Johnson–Nyquist Physics (`300 K`):** A `10 kΩ` resistor itself generates $e_{\text{th}} = \sqrt{4 k_B T (10\,\text{k}\Omega)} = \mathbf{12.872\text{ nV}/\sqrt{\text{Hz}}}$ (`51.5%` of total noise variance — an irreducible physical wall!).
- **BJT Input Current Noise:** `OPA211`'s `1.73 pA/√Hz` base current noise flowing across `2 × 5 kΩ` contributes another $\sqrt{2}\,(1.73\text{ pA})(5\text{ k}\Omega) = \mathbf{12.226\text{ nV}/\sqrt{\text{Hz}}}$, combining with `2.405 nV/√Hz` amp voltage noise in quadrature: $\sqrt{12.872^2 + 12.226^2 + 2.405^2} = \mathbf{17.915\text{ (17.933 SPICE) nV}/\sqrt{\text{Hz}}}$.
- At the instrument `50 Ω/pin = 100 Ω` source, source thermal is `1.287 nV/√Hz` (`22.2%`), yielding **`2.732 nV/√Hz`** (`G10`).

### 6. Why did the single-loop `L_brk` stability method fail in Phase 13, and why did bidirectional Middlebrook / MIMO `L(s)` fix it?
- Phase 13 inserted only a **voltage** test source (`L_brk`), ignoring current return ratio `T_i`. Because `OPAX211`'s open-loop output impedance `|Z_o| ~ 25–40 Ω` at `15–25 MHz` is comparable to `R_out_iso = 22 Ω || (1/jω C_load)` + `1 kΩ` feedback, reverse current transmission is large: `L_brk` falsely predicted `68.5°` (`90.6°` @ `1 nF`), whereas true bidirectional Middlebrook `1/(M1+M2)-1` measured **`41.85° @ 50 pF`** and **`16.37° / +5.96 dB peak @ 1 nF`**!
- For two interacting loops (`U3 + U4`), we extracted the full **2×2 Return-Ratio Matrix** $L(s) = [I + Z_o Y_i]^{-1} H_V - I$ via 4 AC runs (`V1, V2, I1, I2`), verified **`< 0.4%`** off-diagonal coupling, **`0` CW Nyquist encirclements** (`1 Hz–10 GHz`), and matched $\det[I+L(s)]$ against Bode's sequential determinant theorem within **`≤ 1.63%`**.

### 7. Why was the `OPA828` output buffer (`U4`) added, and why keep it in ALL modes (Option B)?
- **Why added:** Passive `Cf` increases or `10 kΩ:5 kΩ` scaling on `U3` alone always broke `G10` `±0.5 dB` bandwidth (`< 1 MHz`) before achieving `≥ 60°` PM at `50 pF`, and `OPA211`/`OPA161x` buffers collapsed at `250–1000 pF`. `U4 = OPA828` (`1 pA` JFET, clean single-pole `45 MHz` roll-off) with pole-zero-matched input decoupling (`1.5 kΩ · 22 pF = 33 ns` matching feedback `1.5 kΩ · 22 pF`) + `15 Ω` in-loop isolation holds **`≥ 56.43°` true-`-20%`-GBW min PM across `10 pF–1 nF`** and eliminates external `49.9 Ω` coax attenuation (`-2.44%..-49.95%`).
- **Why keep in `G1000` too (Option B):** `G1000_Ref` (`U3 + 22 Ω`) drops to `47.16°` nominal / **`45.52°` (`3.72 dB Ms`)** at true `-20%` GBW `1 nF` (`41.90°` in T03), whereas `G1000_WithU4` achieves **`57.86° / 61.29°`**, **`0.000 nV/√Hz`** noise penalty (`2.299 nV/√Hz`), and eliminates an output-path mode relay.

### 8. Why did `OPA828` clip on `±12 V`, and why keep `±12 V` vs `±15 V` (`±14.5 V`) separate from `+5 V`?
- **Physics:** In `G = -1` (`IN+ = 0 V`), `OPA828` swings `±9.84 V` (`2 kΩ`) on `±12 V`. In unity-gain `U4`, `V_IN+ ≈ V_OUT` hits `OPA828`'s asymmetric ICMR clamp (`V+ - 3.5 V = +8.500 V`, or **`+7.90 V` at `-5%` `±11.4 V`**!).
- **Supply Decision:** While `±12 V` already gives `7.8×–78×` margin over literal PRD `±0.1 Vpk / ±1.0 Vpk` outputs, raising **only** op-amp rails (`VCC/VEE`) to **`±14.5 V`** (`LT3045/LT3094`, keeping `0.5 V` below `LT3045`'s `15.0 V` abs-max output) clears **`±10.0 V`** linearly even at `-5%` (`±13.78 V`) with `Tj ≤ 58 °C` @ `50 °C`! `ADR4525B` (`15 V` abs-max) and `AD5542A` (`5.5 V` abs-max) MUST stay on an isolated **`+5.0 V`** LDO.

### 9. Why did `G10` `1 MHz` CMRR fail initially (`58.7 dB` mean), and what was the exact fix?
- Task 04 ablation proved Stage-1 `OPA211`, Stage-2 `U3` (`58.37 dB` even with ideal `VCVS`), guard, and `U4` were NOT the bottleneck: grounding `REF_BUF` AC node jumped `1 MHz` CMRR from **`58.34 dB` to `96.20 dB`**!
- **`XU_CAL` (`OPA189`, `UGF = 7.74 MHz`)** exhibits `~12 Ω` open-loop-rolled-off `Z_out` at `1 MHz` in series with Stage-2's `3 kΩ` (`2k + 1k`) divider, injecting `~4 mV/V` CM feedthrough (`-58 dB`). Adding **`22 µF || 100 nF` bypass + `4.7 Ω / 1 kΩ / 22–47 nF` Dual-FB** (or using `OPA211` for `XU_CAL`) recovers `94.95–96.14 dB` deterministic and **`99.8%` (`N=500` MC) `≥ 60 dB`** yield!

### 10. Why did Task 03's `C_C1` `±20%` GBW corner test fail to move GBW?
- When Task 04 independently measured `OPAX211_GBW_m20pct.LIB`, modifying `C_C1` shifted `GBW_100kHz` by **`0.00%`** (`OPA211`) and **`0.04%`** (`OPA828`) because `C_C1` is a tiny parasitic cap inside the GWL input stage — the actual integrator Miller cap is **`C_C5 CLAMP MID`** (`10.70 nF` / `38.43 nF`), which gave true `±20.0%` GBW shifts and still passed all Option B corners (`≥ 56.43°`).

### 11. Why are THD (`REQ-16`) and `0–50 °C` (`REQ-20`) classified as `NOT VERIFIED`?
- **THD (`REQ-16`):** TI GWL SPICE macromodels are linear-gain behavioral stages without transistor-level Class-AB crossover distortion, thermal gradients, resistor VCR, or reed-relay microvolt contact nonlinearity.
- **`0–50 °C` (`REQ-20`):** `.temp` only shifts static `Vos*(T-27)` by `~23 nV/°C`, holding `Ib`, `Ios`, `GBW`, `CMRR`, and `TMUX6112`/`BAV199` exponential junction leakage constant.

### 12. Why were some Task 03 `50 Ω || 1 nF Direct_VOUT` cases excluded, and what happens there?
- Task 03 ran `92` matrix cells (`13 C_load` @ `2k` + `10 R_load` @ `50p` + endpoints) rather than full `4×90 = 360`. Task 04 directly simulated the omitted `50 Ω || 250 pF & 1 nF Direct_VOUT` corner and confirmed **all 4 modes pass**: `G10/100/1000_WithU4` maintain **`64.33° / 69.16° / 69.39°` Min_Eig_PM**, `0.0 dB` peak, and `-0.0056%..-0.0455%` gain accuracy (`0` oscillations).

### 13. What would you test first on Rev 1 prototype hardware?
1. Bring-up power rails (`±14.5 V`, `+5.0 V`) under current limit, verify `LT3045/LT3094` `I_LIM` (`150 mA`), absence of PDN peaking, and quiescent current (`~24 mA`).
2. **Closed-loop `VOUT` stability (`10 pF – 1 nF`)** via VNA / `10 ns` step overshoot (catching real silicon `Z_o(f)` & stray capacitance), plus **`REF_BUF` `1 MHz` `Z_out`** CMRR fix verification.
3. **`APx555` THD (`10 Hz – 100 kHz`)**, **`0–50 °C` thermal chamber soak** (`Ib(T)`, `Vos(T)`, `Gain(T)`), and `12 mV / 1.25 V` saturation recovery (`< 5 µs`).

---

## Part 2: Concise Q&A for Tough HIOKI Interviewer Pushback

- **Q: *"Why trust `ngspice` if your macromodel audit found wrong `I_sc` (`2×` high on `OPA211`), zero THD, and no `Ib(T)`?"***  
  **A:** "We don't treat SPICE as silicon sign-off — that's why our compliance matrix states **`HARDWARE-VERIFIED = NONE`** and flags `REQ-16`/`REQ-20` as `NOT VERIFIED`. SPICE was validated for what GWL models **do** represent faithfully (`Aol`, `Z_o(f)` small-signal poles, `e_n/i_n` within 14%, `OPA828` `+8.5 V` ICMR), and we audited its internals directly (`C_C1` vs `C_C5`, `.temp` `23 nV/°C` artifact)."
- **Q: *"If literal PRD `REQ-01..03` only asks for `±1.0 Vpk` output, isn't `±14.5 V` over-engineering?"***  
  **A:** "You're right that `±12 V` already covers `±1.0 Vpk` by `8×` (`±7.8 V` at `-5%`). I explicitly documented both: `±12 V` works for strict `±1 V` FS if asymmetric overload clipping at `+7.9 / -9.5 V` is acceptable, while `±14.5 V` on `LT3045/LT3094` is a zero-stability-cost, thermally cool (`Tj ≤ 58 °C`) upgrade that gives a true symmetric `±10 V` instrumentation output."
- **Q: *"Why did you miss `REF_BUF` causing `G10` `1 MHz` CMRR until Task 04?"***  
  **A:** "Initially, `58.3 dB` looked like Stage-1 `OPA211` CMRR roll-off (`80 -> 60 dB` near `1 MHz`). Only controlled ablation — noticing ideal `U3 = 1e7 VCVS` *still* yielded `58.37 dB` — proved the CM leak entered through `REF_BUF` (`OPA189` `Z_out(1 MHz) ≈ 12 Ω` into Stage-2 `R_in2+R_f2 = 3 kΩ`). That directly shows why ablation beats intuition."
- **Q: *"Your `50 Ω` PDN or `22 µF` on `XU_CAL` — doesn't `22 µF` destabilize `OPA189`?"***  
  **A:** "Unisolated, yes! We verified `XU_CAL` with `4.7 Ω` isolation + `1 kΩ` DC feedback + `22 nF` HF feedback, giving `40.9°` PM in SPICE (`99.8%` `1 MHz` CMRR yield) — and I specifically recommend increasing `C_cal_fb` to `47 nF` or using `OPA211` (`94.95 dB @ 1 MHz`, unbypassed) for `> 60°` loop margin."
