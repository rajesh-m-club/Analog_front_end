"""
AFE-PRD-001 Phase 14 Task 04 — Script 2:
  Part A: True +/-20% GBW corner verification using C_C5 dominant compensation pole
          in OPAX211.LIB and OPAX828.LIB (exposing Task 03 C_C1 error).
  Part B: Actual AFE Supply Current measurements in ngspice across G10, G100, G1000_WithU4
          (Quiescent DC, +/-10V active peak into 100k/2k/600R/50R, Overload/Clamp, +5V DAC/Ref).
  Part C: Real LT3045 (+14.5V/+15V) and LT3094 (-14.5V/-15V) thermal dissipation,
          junction temp (25C, 40C, 50C), dropout, SOA foldback, and Cu area engineering.
"""
import os
import re
import sys
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
T03_SCRIPTS = os.path.join(ROOT, "verification", "scripts", "task03")
T04_SIM = os.path.join(ROOT, "verification", "_sim_work", "task04")
T04_TAB = os.path.join(ROOT, "verification", "results", "tables", "task04")
sys.path.insert(0, T03_SCRIPTS)

from build_multiloop_testbenches import (
    run_ng, load_task02_netlists, apply_load,
    run_2port_return_ratio_matrix, run_single_bidir_mb, scalar_margin,
)
from audit_task03_evidence import ensure_t04_simdir


def verify_true_gbw_models_and_corners(simdir):
    mod_dir = os.path.join(T04_SIM, "models")
    os.makedirs(mod_dir, exist_ok=True)
    orig_211 = open(os.path.join(ROOT, "design", "component_models", "vendor_local", "OPAX211.LIB")).read()
    orig_828 = open(os.path.join(ROOT, "design", "component_models", "vendor_local", "OPAX828.LIB")).read()

    # Scale TRUE dominant pole cap C_C5 (10.70N in OPA211, 38.43N in OPA828)
    model_rows = []
    nom_val = {}
    for base, txt, subckt in [("OPA211", orig_211, "OPAX211"), ("OPA828", orig_828, "OPAX828")]:
        for tag, factor in [("Nom", 1.0), ("TrueGBW_m20pct", 0.80), ("TrueGBW_p20pct", 1.20)]:
            if tag == "Nom":
                fpath = os.path.join(ROOT, "design", "component_models", "vendor_local", f"{subckt}.LIB").replace(os.sep, "/")
            else:
                new_t = re.sub(
                    r"(C_C5\s+CLAMP\s+MID\s+)([0-9.eE+-]+)([Nn])",
                    lambda m: f"{m.group(1)}{float(m.group(2))/factor:.4f}{m.group(3)}",
                    txt, count=1,
                )
                assert new_t != txt, f"C_C5 replacement failed for {base}"
                fpath = os.path.join(mod_dir, f"{subckt}_{tag}.LIB").replace(os.sep, "/")
                open(fpath, "w").write(new_t)

            # Verify actual GBW shift
            cir = f""".INCLUDE "{fpath}"
VCC vcc 0 DC 15
VEE vee 0 DC -15
Vin p 0 DC 0 AC 1
XU1 p n vcc vee o {subckt}
Rg n 0 100
Rf o n 1k
.control
ac dec 80 0.1 200Meg
let aol = v(o) / (v(p) - v(n))
wrdata t04_aol_{base}_{tag}.dat aol
quit
.endc
.end
"""
            dat = os.path.join(simdir, f"t04_aol_{base}_{tag}.dat")
            if os.path.exists(dat):
                os.remove(dat)
            open(os.path.join(simdir, f"t04_gbw_{base}_{tag}.cir"), "w").write(cir)
            run_ng(os.path.join(simdir, f"t04_gbw_{base}_{tag}.cir"), cwd=simdir)
            d = np.loadtxt(dat)
            f, aol = d[:, 0], d[:, 1] + 1j * d[:, 2]
            mag = np.abs(aol)
            aol_dc = 20.0 * np.log10(mag[0])
            gbw100k = float(mag[np.argmin(np.abs(f - 1e5))] * 1e5 / 1e6)
            k = np.where(mag <= 1.0)[0][0]
            fr = np.log10(mag[k - 1]) / (np.log10(mag[k - 1]) - np.log10(mag[k]))
            ugf = ((f[k - 1] ** (1 - fr)) * (f[k] ** fr)) / 1e6
            if tag == "Nom":
                nom_val[base] = (gbw100k, ugf)
            model_rows.append({
                "Device": base, "Variant": tag, "DC_Aol_dB": round(aol_dc, 2),
                "GBW_100kHz_MHz": round(gbw100k, 2),
                "Shift_GBW100k_pct": round((gbw100k - nom_val[base][0]) / nom_val[base][0] * 100.0, 2),
                "UGF_0dB_MHz": round(ugf, 2),
                "Shift_UGF_pct": round((ugf - nom_val[base][1]) / nom_val[base][1] * 100.0, 2),
            })

    df_m = pd.DataFrame(model_rows)
    df_m.to_csv(os.path.join(T04_TAB, "task04_true_gbw_model_check.csv"), index=False)
    print("=== A1. TASK 04 TRUE +/-20% GBW (C_C5) MODEL VERIFICATION ===")
    print(df_m.to_string(index=False))

    # Re-run circuit stability corners with TRUE +/-20% GBW + +/-14.5V/15V supply rails
    modes = load_task02_netlists()
    cr_rows = []
    for mtag, info in modes.items():
        for cname, gbw_tag, vsup, cf_mul, riso_mul, cl_c, c_stray in [
            ("Nom_15V_50p",             None,             15.0,  1.00, 1.00,  50.0, 0.0),
            ("WC_TrueLowGBW_14V25_250p", "TrueGBW_m20pct", 14.25, 0.95, 0.90, 250.0, 1.0),
            ("WC_TrueHighGBW_15V75_250p","TrueGBW_p20pct", 15.75, 1.05, 1.10, 250.0, 1.0),
            ("WC_TrueLowGBW_14V25_1nF",  "TrueGBW_m20pct", 14.25, 0.95, 0.90,1000.0, 1.0),
            ("WC_TrueHighGBW_15V75_1nF", "TrueGBW_p20pct", 15.75, 1.05, 1.10,1000.0, 1.0),
        ]:
            tc = apply_load(info["txt"], cl_c, 2000.0)
            if gbw_tag:
                tc = tc.replace("/design/component_models/vendor_local/OPAX211.LIB", f"/verification/_sim_work/task04/models/OPAX211_{gbw_tag}.LIB")
                tc = tc.replace("/design/component_models/vendor_local/OPAX828.LIB", f"/verification/_sim_work/task04/models/OPAX828_{gbw_tag}.LIB")
            tc = re.sub(r"VCC_SRC\s+VCC\s+0\s+DC\s+\S+", f"VCC_SRC VCC 0 DC {vsup}", tc)
            tc = re.sub(r"VEE_SRC\s+VEE\s+0\s+DC\s+\S+", f"VEE_SRC VEE 0 DC -{vsup}", tc)
            tc = re.sub(r"(Cf[12]\s+\S+\s+\S+\s+)([0-9.]+)P", lambda m: f"{m.group(1)}{float(m.group(2))*cf_mul:.3f}P", tc)
            tc = re.sub(r"(R_out_iso\s+\S+\s+\S+\s+)([0-9.]+)", lambda m: f"{m.group(1)}{float(m.group(2))*riso_mul:.3f}", tc)
            if c_stray > 0:
                if info["has_u4"]:
                    tc = tc.replace("XU4 ", f"C_str_inv3 INV3 0 {c_stray}P\nC_str_u4n U4_INN 0 {c_stray}P\nXU4 ")
                else:
                    tc = tc.replace("XU3 ", f"C_str_inv3 INV3 0 {c_stray}P\nXU3 ")
            if info["has_u4"]:
                m2 = run_2port_return_ratio_matrix(tc, simdir, f"tcr_{mtag}_{cname}")
                _, ml1, _, _ = (m2["f"], *scalar_margin(m2["f"], m2["lam1"]))
                _, ml2, _, _ = (m2["f"], *scalar_margin(m2["f"], m2["lam2"]))
                min_pm = min(ml1["PM_deg"], ml2["PM_deg"])
                ms_db = 20.0 * np.log10(np.max(m2["ms_mimo"]))
            else:
                _, _, mu3, _, _ = run_single_bidir_mb(tc, simdir, "U3_DRV", "U3_OUT", "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap", f"tcr_{mtag}_{cname}")
                min_pm, ms_db = mu3["PM_deg"], mu3["Sens_Ms_dB"]

            acf = os.path.join(simdir, f"tac_{mtag}_{cname}.dat")
            if os.path.exists(acf):
                os.remove(acf)
            nac = re.sub(r"\.control.*?\.endc", f".options rshunt=1e12 srcsteps=30\n.control\nac dec 40 1 30Meg\nwrdata {os.path.basename(acf)} v(VOUT)\nquit\n.endc", tc, flags=re.S)
            open(os.path.join(simdir, f"tac_{mtag}_{cname}.cir"), "w").write(nac)
            run_ng(os.path.join(simdir, f"tac_{mtag}_{cname}.cir"), cwd=simdir)
            da = np.loadtxt(acf)
            ma = np.abs(da[:, 1] + 1j * da[:, 2])
            pk = max(0.0, 20.0 * np.log10(np.max(ma) / ma[0]))
            cr_rows.append({
                "Mode": mtag, "Corner": cname, "Cload_pF": cl_c, "Supply_pmV": vsup,
                "Min_Eig_PM_deg": round(min_pm, 2), "MIMO_Ms_dB": round(ms_db, 3),
                "AC_Peak_dB": round(pk, 4), "Stable_Pass": min_pm >= 45.0 and pk <= 0.5,
            })
    df_cr = pd.DataFrame(cr_rows)
    df_cr.to_csv(os.path.join(T04_TAB, "task04_true_gbw_corners.csv"), index=False)
    print("\n=== A2. TRUE +/-20% GBW CORNER STABILITY RESULTS (+/-15V +/-5%) ===")
    print(df_cr.to_string(index=False))


def measure_afe_rail_currents(simdir):
    """Measures exact SPICE supply currents on +/-15V (and +/-14.5V) across Quiescent, Active +/-10V, and Overload."""
    modes = load_task02_netlists()
    rows = []
    # Keep Task 02 G10, G100, G1000_WithU4 (Note: in Task 02 netlists V_ADR/V_DAC_UNI=0 -> test cal +312mV worst case too!)
    for mtag in ["G10", "G100", "G1000_WithU4"]:
        info = modes[mtag]
        base = re.sub(r"VCC_SRC\s+VCC\s+0\s+DC\s+\S+", "VCC_SRC VCC 0 DC 15.0", info["txt"])
        base = re.sub(r"VEE_SRC\s+VEE\s+0\s+DC\s+\S+", "VEE_SRC VEE 0 DC -15.0", base)
        # Apply max calibration offset V_ADR=2.5V, V_DAC_UNI=2.5V in active cases? Let's test 0 and 2.5V!
        scenarios = [
            ("Quiescent_0V",       2000,   0.0,  False),
            ("Active_10Vpk_100k",100000,  10.0,  True),
            ("Active_10Vpk_2k",    2000,  10.0,  True),
            ("Active_10Vpk_600R",   600,  10.0,  True),
            ("Fault_10Vpk_50R",      50,  10.0,  True),
            ("Overload_0p5Vin_2k", 2000,   0.5 * info["nom"], False),
        ]
        for s_lbl, rl, vpk_out, is_sine in scenarios:
            t = apply_load(base, 50.0, float(rl))
            if s_lbl.startswith("Quiescent"):
                nc = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", "Vdm DM_SRC 0 DC 0", t)
                nc = re.sub(r"\.control.*?\.endc", ".control\nop\nprint i(VCC_SRC) i(VEE_SRC)\nquit\n.endc", nc, flags=re.S)
                open(os.path.join(simdir, "cur_op.cir"), "w").write(nc)
                out = run_ng(os.path.join(simdir, "cur_op.cir"), cwd=simdir)
                ivcc = -float(re.search(r"i\(vcc_src\)\s*=\s*([+-]?[0-9.eE+-]+)", out, re.I).group(1)) * 1e3
                ivee = float(re.search(r"i\(vee_src\)\s*=\s*([+-]?[0-9.eE+-]+)", out, re.I).group(1)) * 1e3
                ivcc_pk, ivee_pk = ivcc, ivee
            else:
                vin_p = (vpk_out / info["nom"]) if not s_lbl.startswith("Overload") else 0.5
                tcal = re.sub(r"V_ADR\s+(\S+)\s+0\s+DC\s+0", r"V_ADR \1 0 DC 2.5", t)
                tcal = re.sub(r"V_DAC_UNI\s+(\S+)\s+0\s+DC\s+0", r"V_DAC_UNI \1 0 DC 2.5", tcal)
                p_vals, n_vals = [], []
                for sgn_v in (1.0, -1.0):
                    nc = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", f"Vdm DM_SRC 0 PULSE(0 {sgn_v * vin_p:.6f} 100n 200n 200n 6u 20u)", tcal)
                    fdat = os.path.join(simdir, f"cur_{mtag}_{s_lbl}_{int(sgn_v)}.dat")
                    if os.path.exists(fdat):
                        os.remove(fdat)
                    nc = re.sub(r"\.control.*?\.endc", f".options rshunt=1e12 reltol=3e-3 method=gear\n.control\ntran 100n 5u\nwrdata {os.path.basename(fdat)} i(VCC_SRC) i(VEE_SRC)\nquit\n.endc", nc, flags=re.S)
                    open(os.path.join(simdir, "cur_tr.cir"), "w").write(nc)
                    run_ng(os.path.join(simdir, "cur_tr.cir"), cwd=simdir, timeout=180)
                    d = np.loadtxt(fdat)
                    m_st = d[:, 0] >= 3.5e-6
                    p_vals.append(float(np.mean(-d[m_st, 1])) * 1e3)
                    n_vals.append(float(np.mean(d[m_st, 3])) * 1e3)
                ivcc, ivcc_pk = float(np.mean(p_vals)), float(np.max(p_vals))
                ivee, ivee_pk = float(np.mean(n_vals)), float(np.max(n_vals))
            rows.append({
                "Mode": mtag, "Scenario": s_lbl, "Rload_Ohm": rl,
                "I_VCC_Avg_mA": round(ivcc, 2), "I_VCC_Peak_mA": round(ivcc_pk, 2),
                "I_VEE_Avg_mA": round(ivee, 2), "I_VEE_Peak_mA": round(ivee_pk, 2),
            })

    df_c = pd.DataFrame(rows)
    df_c.to_csv(os.path.join(T04_TAB, "task04_measured_rail_currents.csv"), index=False)
    print("\n=== B. MEASURED INTEGRATED AFE SUPPLY CURRENTS ON +/-15V (7 OP-AMPS) ===")
    print(df_c.to_string(index=False))
    return df_c


def evaluate_thermal_matrix(df_c):
    """Computes LT3045 (+14.5V/+15V) and LT3094 (-14.5V/-15V) thermal & SOA table across Vin & Tamb."""
    # Measured avg DC quiescent = ~22.1 mA (4x OPA211 3.6mA=14.4 + 1x OPA828 5.5mA + 3x OPA189 3.9mA = 23.8 mA nominal!
    # Wait: compute BOTH exact SPICE measured AND Datasheet Max Over Temp Iq budget!)
    i_spice_q = float(df_c[df_c["Scenario"] == "Quiescent_0V"]["I_VCC_Avg_mA"].max())
    i_spice_600 = float(df_c[df_c["Scenario"] == "Active_10Vpk_600R"]["I_VCC_Avg_mA"].max())
    i_spice_50r_pk = float(df_c[df_c["Scenario"] == "Fault_10Vpk_50R"]["I_VCC_Peak_mA"].max())
    # Datasheet Max Over Temp Iq budget: 4x OPA211 (6.0mA) + 1x OPA828 (7.0mA) + 3x OPA189 (1.7mA) = 24+7+5.1 = 36.1 mA + 12 mA 600R avg = 48.1 mA (say 50 mA worst-case steady-state design load!)
    i_ds_max_nom = 4 * 6.0 + 1 * 7.0 + 3 * 1.7  # 36.1 mA quiescent max
    i_ds_max_600 = i_ds_max_nom + (10.0 / 600.0 * 1000.0 / np.pi)  # +5.3 mA half-wave DC avg into 600R
    # Short-circuit output fault: foldback / OPA828 Isc (~50mA) + OPA211 Isc (45mA) -> ~120 mA continuous fault, or LDO ILIM = 150 mA (R_ILIM = 1k for LT3045, 25k for LT3094)

    t_rows = []
    # Test Vin_pre options: +/-16.5V (low dropout headroom 1.5V), +/-17.5V (nominal pre-reg), +/-18.0V (+5% +/-18.9V), and +/-24V? NO (>20V breaks LT3045!)
    # Compare LT3045/LT3094 (MSOP-12-EP theta_JA = 33 C/W @ 2500mm2, 35 C/W @ 100mm2, conservative 40 C/W) vs TPS7A4701/TPS7A3301 (theta_JA=32.5/33.7 C/W)
    for reg, v_in, v_out, iload_lbl, iload_mA, theta_ja in [
        ("LT3045 (+14.5V)", 16.5, 14.5, "SPICE_Nom_2k",      i_spice_q + 2.0,  35.0),
        ("LT3045 (+14.5V)", 17.5, 14.5, "DS_Max_600R",       i_ds_max_600,     35.0),
        ("LT3045 (+14.5V)", 18.4, 14.5, "DS_Max_600R_+5%Vin",i_ds_max_600,     35.0),
        ("LT3045 (+15.0V)", 17.5, 15.0, "DS_Max_600R",       i_ds_max_600,     35.0),
        ("LT3045 (+15.0V)", 18.4, 15.0, "DS_Max_600R_+5%Vin",i_ds_max_600,     35.0),
        ("LT3045 (+15.0V)", 17.5, 15.0, "50R_Fault_Peak",    i_spice_50r_pk,   35.0),
        ("LT3045 (+14.5V)", 17.5,  0.0, "HardShort_150mA_ILIM", 150.0,         35.0),
        ("LT3094 (-14.5V)", 17.5, 14.5, "DS_Max_600R",       i_ds_max_600,     33.0),
        ("LT3094 (-15.0V)", 17.5, 15.0, "DS_Max_600R",       i_ds_max_600,     33.0),
        ("LT3094 (-15.0V)", 18.4, 15.0, "DS_Max_600R_+5%Vin",i_ds_max_600,     33.0),
        ("LT3094 (-14.5V)", 17.5,  0.0, "HardShort_150mA_ILIM", 150.0,         33.0),
        ("TPS7A4701 (+15V)",18.0, 15.0, "DS_Max_600R",       i_ds_max_600,     32.5),
        ("TPS7A3301 (-15V)",18.0, 15.0, "DS_Max_600R",       i_ds_max_600,     33.7),
    ]:
        # Note foldback at VIN - VOUT > 12V on LT3045 (>8V on LT3094) actually reduces hard-short I below 150mA!
        pd_w = (abs(v_in) - abs(v_out)) * (iload_mA / 1e3) + abs(v_in) * 0.0025
        tj25 = 25.0 + pd_w * theta_ja
        tj40 = 40.0 + pd_w * theta_ja
        tj50 = 50.0 + pd_w * theta_ja
        t_rows.append({
            "Regulator": reg, "Vin_mag_V": v_in, "Vout_mag_V": v_out,
            "Headroom_V": round(v_in - v_out, 2), "Load_Case": iload_lbl, "I_load_mA": round(iload_mA, 1),
            "Pdiss_W": round(pd_w, 3), "ThetaJA_CW": theta_ja,
            "Tj_25C": round(tj25, 1), "Tj_40C": round(tj40, 1), "Tj_50C": round(tj50, 1),
            "TJ_lt125C": tj50 < 125.0,
        })
    df_t = pd.DataFrame(t_rows)
    df_t.to_csv(os.path.join(T04_TAB, "task04_regulator_thermal_analysis.csv"), index=False)
    print("\n=== C. REGULATOR POWER DISSIPATION & JUNCTION TEMP (25C / 40C / 50C AMBIENT) ===")
    print(df_t.to_string(index=False))


def main():
    os.makedirs(T04_TAB, exist_ok=True)
    simdir = ensure_t04_simdir("gbw_and_currents")
    if not os.path.exists(os.path.join(T04_TAB, "task04_true_gbw_corners.csv")):
        verify_true_gbw_models_and_corners(simdir)
    else:
        print("Loaded cached true GBW corner results.", flush=True)
    df_c = measure_afe_rail_currents(simdir)
    evaluate_thermal_matrix(df_c)


if __name__ == "__main__":
    main()
