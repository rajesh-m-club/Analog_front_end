"""
AFE-PRD-001 Phase 14 Task 03 — Script 2: Independent Multiloop Stability Audit (WP A + Baseline Repro)
  1. Reproduces Task 02 nominal (50 pF || 2 kOhm) DC, AC, Step, and individual PM metrics
     and cross-checks against results/tables/phase14/task02/task02_baseline_metrics.csv.
  2. Executes Method 1 (Individual bidirectional Middlebrook for U3 and U4).
  3. Executes Method 2 (Exact 2x2 Coupled Return-Ratio Matrix L(s) -> det[I+L], eigenvalues
     lam1/lam2, MIMO sensitivity peak ||(I+L)^-1||_2, vector margin, coupling |L12*L21/L11*L22|,
     and Nyquist encirclement counts) across G10, G100, G1000_WithU4, plus G1000_Ref (1x1).
  4. Executes Bode's Sequential Return Difference Identity check:
     det[I+L(s)] vs (1 + T_U3|U4_closed) * (1 + T_U4|U3_open_AC).
  5. Compares all 4 historical stability methodologies (Phase 13 V-only, Task 01 Bidir,
     Task 02 Individual, Task 03 Coupled Multiloop).
"""
import os
import re
import numpy as np
import pandas as pd
from build_multiloop_testbenches import (
    ROOT, T02_TAB, T03_TAB, ensure_simdir, run_ng, load_task02_netlists,
    apply_load, scalar_margin, run_single_bidir_mb, run_2port_return_ratio_matrix,
    compute_nyquist_encirclements,
)

P13_OISO = os.path.join(ROOT, "results", "tables", "phase13", "output_isolation_mitigation.csv")
P14_T01 = os.path.join(ROOT, "results", "tables", "phase14", "phase14_cload_sweep.csv")


def reproduce_task02_nominal(modes, simdir):
    t02_base = pd.read_csv(os.path.join(T02_TAB, "task02_baseline_metrics.csv"))
    rows = []
    for mtag, info in modes.items():
        txt = apply_load(info["txt"], cl_pf=50.0, rl_ohm=2000.0, coax_49p9=False)
        # DC operating point
        ndc = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", "Vdm DM_SRC 0 DC 0", txt)
        ndc = re.sub(r"\.control.*?\.endc", ".control\nop\nprint v(VCC) v(VEE) v(VO1) v(VO2) v(U3_OUT) v(VOUT) v(REF_BUF)\nquit\n.endc", ndc, flags=re.S)
        cdc = os.path.join(simdir, f"repro_dc_{mtag}.cir")
        open(cdc, "w").write(ndc)
        dc_out = run_ng(cdc, cwd=simdir)
        dcv = {}
        for ln in dc_out.splitlines():
            m = re.match(r"\s*v\((\S+)\)\s*=\s*([-+eE0-9.]+)", ln)
            if m:
                dcv[m.group(1).upper()] = float(m.group(2))

        # AC & Tran
        acf = os.path.join(simdir, f"repro_ac_{mtag}.dat")
        trf = os.path.join(simdir, f"repro_tr_{mtag}.dat")
        for p in (acf, trf):
            if os.path.exists(p):
                os.remove(p)
        nac = re.sub(r"\.control.*?\.endc", f".control\nac dec 60 0.1 50Meg\nwrdata {os.path.basename(acf)} v(VOUT)\nquit\n.endc", txt, flags=re.S)
        open(os.path.join(simdir, f"repro_ac_{mtag}.cir"), "w").write(nac)
        run_ng(os.path.join(simdir, f"repro_ac_{mtag}.cir"), cwd=simdir)

        ntr = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", f"Vdm DM_SRC 0 PULSE(0 {info['fs_v']:.6e} 200n 5n 5n 8u 20u)", txt)
        ntr = re.sub(r"\.control.*?\.endc", f".control\ntran 1n 4u\nwrdata {os.path.basename(trf)} v(VOUT)\nquit\n.endc", ntr, flags=re.S)
        open(os.path.join(simdir, f"repro_tr_{mtag}.cir"), "w").write(ntr)
        run_ng(os.path.join(simdir, f"repro_tr_{mtag}.cir"), cwd=simdir)

        dac, dtr = np.loadtxt(acf), np.loadtxt(trf)
        fa, ma = dac[:, 0], np.abs(dac[:, 1] + 1j * dac[:, 2])
        gdc = ma[0]
        bw3 = fa[np.where(ma <= gdc / np.sqrt(2.0))[0][0]] / 1e3
        c05 = np.where((ma > gdc * 10 ** (0.5 / 20.0)) | (ma < gdc * 10 ** (-0.5 / 20.0)))[0]
        bw05 = fa[c05[0]] / 1e3
        pk = 20.0 * np.log10(np.max(ma) / gdc)

        ts, vs = dtr[:, 0], dtr[:, 1]
        vf = float(np.mean(vs[-100:]))
        vi = float(np.mean(vs[ts <= 198e-9]))
        os_pct = max(0.0, (float(np.max(vs[ts >= 200e-9])) - vf) / abs(vf - vi) * 100.0)

        ref = t02_base[t02_base["Mode"] == mtag].iloc[0]
        rows.append({
            "Mode": mtag,
            "VCC_V": round(dcv["VCC"], 3), "VEE_V": round(dcv["VEE"], 3),
            "VOUT_DC_mV": round(dcv["VOUT"] * 1e3, 4),
            "T02_Gain": ref["DC_Gain_VV"], "Repro_Gain": round(gdc, 5),
            "T02_BW3_kHz": ref["BW_3dB_kHz"], "Repro_BW3_kHz": round(bw3, 2),
            "T02_BW05_kHz": ref["BW_0p5dB_kHz"], "Repro_BW05_kHz": round(bw05, 2),
            "Repro_Peak_dB": round(pk, 4), "Repro_OS_pct": round(os_pct, 3),
            "Match_OK": abs(gdc - ref["DC_Gain_VV"]) / gdc < 1e-4 and abs(bw3 - ref["BW_3dB_kHz"]) < 1.0,
        })
    df_rep = pd.DataFrame(rows)
    df_rep.to_csv(os.path.join(T03_TAB, "task03_baseline_reproduction.csv"), index=False)
    print("=== STEP 1: TASK 02 NOMINAL REPRODUCTION CHECK ===")
    print(df_rep.to_string(index=False))
    assert df_rep["Match_OK"].all(), "Task 02 baseline reproduction mismatch!"


def run_multiloop_audit(modes, simdir):
    indiv_rows = []
    multi_rows = []
    curve_dump = {}

    for mtag, info in modes.items():
        vtxt = apply_load(info["txt"], cl_pf=50.0, rl_ohm=2000.0, coax_49p9=False)

        # Method 1: Individual bidirectional Middlebrook loops
        f_u3, t_u3, m_u3, db_u3, ph_u3 = run_single_bidir_mb(
            vtxt, simdir, "U3_DRV", "U3_OUT", "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap", f"{mtag}_u3_50"
        )
        indiv_rows.append({
            "Mode": mtag, "Loop": "U3_Primary", "Cload_pF": 50, "Rload_Ohm": 2000,
            "Other_Loop_State": "U4_Closed" if info["has_u4"] else "N/A",
            **{k: (round(v, 3) if not np.isnan(v) else np.nan) for k, v in m_u3.items()},
        })

        if info["has_u4"]:
            f_u4, t_u4, m_u4, db_u4, ph_u4 = run_single_bidir_mb(
                vtxt, simdir, "U4_DRV", "U4_OUT", "XU4 U4_INP U4_INN VCC VEE U4_OUT OPAx828_wrap", f"{mtag}_u4_50"
            )
            indiv_rows.append({
                "Mode": mtag, "Loop": "U4_Buffer", "Cload_pF": 50, "Rload_Ohm": 2000,
                "Other_Loop_State": "U3_Closed",
                **{k: (round(v, 3) if not np.isnan(v) else np.nan) for k, v in m_u4.items()},
            })

            # Also measure U4 loop with U3 AC-opened (L_open = 10 kH choke) for exact Bode Identity Check
            _, t_u4_open, m_u4_open, _, _ = run_single_bidir_mb(
                vtxt, simdir, "U4_DRV", "U4_OUT", "XU4 U4_INP U4_INN VCC VEE U4_OUT OPAx828_wrap",
                f"{mtag}_u4_u3open_50", open_u3_ac=True
            )
            indiv_rows.append({
                "Mode": mtag, "Loop": "U4_Buffer_U3Open", "Cload_pF": 50, "Rload_Ohm": 2000,
                "Other_Loop_State": "U3_AC_Open",
                **{k: (round(v, 3) if not np.isnan(v) else np.nan) for k, v in m_u4_open.items()},
            })

            # Method 2: Coupled 2x2 Return-Ratio Matrix L(s)
            m2 = run_2port_return_ratio_matrix(vtxt, simdir, f"{mtag}_50")

            # Bode Identity Cross-Check: det[I+L] vs (1+T_u3_closed)*(1+T_u4_u3open)
            bode_det = (1.0 + t_u3) * (1.0 + t_u4_open)
            rel_diff_mag = np.max(np.abs(np.abs(m2["det_IplusL"]) - np.abs(bode_det)) / np.maximum(np.abs(bode_det), 1e-12)) * 100.0
            rel_diff_ph = np.max(np.abs(np.degrees(np.angle(m2["det_IplusL"] / bode_det))))

            # Eigenvalue scalar-equivalent margins + Generalized Nyquist encirclements
            _, m_lam1, _, _ = (m2["f"], *scalar_margin(m2["f"], m2["lam1"]))
            _, m_lam2, _, _ = (m2["f"], *scalar_margin(m2["f"], m2["lam2"]))
            enc_det, dth_det = compute_nyquist_encirclements(m2["det_IplusL"])
            enc_l1, dth_l1 = compute_nyquist_encirclements(1.0 + m2["lam1"])
            enc_l2, dth_l2 = compute_nyquist_encirclements(1.0 + m2["lam2"])

            ms_mimo_db = 20.0 * np.log10(np.max(m2["ms_mimo"]))
            vec_marg_min = float(np.min(m2["vec_margin"]))
            # Equivalent guaranteed PM = 2 * arcsin(min(VM, 2)/2)
            eq_pm_deg = float(np.degrees(2.0 * np.arcsin(min(vec_marg_min, 2.0) / 2.0)))
            max_coup_hf = float(np.max(m2["coupling_ratio"][m2["f"] >= 1e5]))

            multi_rows.append({
                "Mode": mtag, "Cload_pF": 50, "Rload_Ohm": 2000,
                "Indiv_Min_PM_deg": round(min(m_u3["PM_deg"], m_u4["PM_deg"]), 2),
                "Lam1_PM_deg": round(m_lam1["PM_deg"], 2), "Lam1_GM_dB": round(m_lam1["GM_dB"], 2),
                "Lam2_PM_deg": round(m_lam2["PM_deg"], 2), "Lam2_GM_dB": round(m_lam2["GM_dB"], 2) if not np.isnan(m_lam2["GM_dB"]) else np.nan,
                "MIMO_Sens_Peak_dB": round(ms_mimo_db, 3),
                "Min_Vector_Margin": round(vec_marg_min, 4),
                "Guaranteed_Multiloop_PM_deg": round(eq_pm_deg, 2),
                "Max_Coupling_Ratio_gt100kHz": round(max_coup_hf, 5),
                "Net_CW_Encirclements_det": round(enc_det, 4),
                "Net_CW_Encirclements_lam1": round(enc_l1, 4),
                "Net_CW_Encirclements_lam2": round(enc_l2, 4),
                "Bode_Det_Mag_Diff_pct": round(rel_diff_mag, 4),
                "Bode_Det_Phase_Diff_deg": round(rel_diff_ph, 4),
                "Nyquist_Stable": abs(enc_det) < 0.1 and abs(enc_l1) < 0.1 and abs(enc_l2) < 0.1,
            })

            curve_dump[f"{mtag}_f"] = m2["f"]
            curve_dump[f"{mtag}_t_u3"] = t_u3
            curve_dump[f"{mtag}_t_u4"] = t_u4
            curve_dump[f"{mtag}_det"] = m2["det_IplusL"]
            curve_dump[f"{mtag}_bode_det"] = bode_det
            curve_dump[f"{mtag}_lam1"] = m2["lam1"]
            curve_dump[f"{mtag}_lam2"] = m2["lam2"]
            curve_dump[f"{mtag}_ms_mimo"] = m2["ms_mimo"]
        else:
            enc_det, _ = compute_nyquist_encirclements(1.0 + t_u3)
            vec_marg_min = float(np.min(np.abs(1.0 + t_u3)))
            multi_rows.append({
                "Mode": mtag, "Cload_pF": 50, "Rload_Ohm": 2000,
                "Indiv_Min_PM_deg": round(m_u3["PM_deg"], 2),
                "Lam1_PM_deg": round(m_u3["PM_deg"], 2),
                "Lam1_GM_dB": round(m_u3["GM_dB"], 2) if not np.isnan(m_u3["GM_dB"]) else np.nan,
                "Lam2_PM_deg": np.nan, "Lam2_GM_dB": np.nan,
                "MIMO_Sens_Peak_dB": round(m_u3["Sens_Ms_dB"], 3),
                "Min_Vector_Margin": round(vec_marg_min, 4),
                "Guaranteed_Multiloop_PM_deg": round(float(np.degrees(2.0 * np.arcsin(min(vec_marg_min, 2.0) / 2.0))), 2),
                "Max_Coupling_Ratio_gt100kHz": 0.0,
                "Net_CW_Encirclements_det": round(enc_det, 4),
                "Net_CW_Encirclements_lam1": round(enc_det, 4),
                "Net_CW_Encirclements_lam2": 0.0,
                "Bode_Det_Mag_Diff_pct": 0.0,
                "Bode_Det_Phase_Diff_deg": 0.0,
                "Nyquist_Stable": abs(enc_det) < 0.1,
            })
            curve_dump[f"{mtag}_f"] = f_u3
            curve_dump[f"{mtag}_t_u3"] = t_u3

    df_ind = pd.DataFrame(indiv_rows)
    df_mul = pd.DataFrame(multi_rows)
    df_ind.to_csv(os.path.join(T03_TAB, "task03_individual_loop_margins.csv"), index=False)
    df_mul.to_csv(os.path.join(T03_TAB, "task03_multiloop_results.csv"), index=False)
    np.savez(os.path.join(simdir, "multiloop_50p_curves.npz"), **curve_dump)

    print("\n=== METHOD 1: INDIVIDUAL LOOP MARGINS (50 pF || 2 kOhm) ===")
    print(df_ind.to_string(index=False))
    print("\n=== METHOD 2: COUPLED 2x2 RETURN-RATIO MATRIX L(s) & BODE IDENTITY CHECK ===")
    print(df_mul.to_string(index=False))

    # Historical 4-method cross-check table
    p13 = pd.read_csv(P13_OISO)
    p14t1 = pd.read_csv(P14_T01)
    meth_rows = []
    for mode_s in ["G10", "G100", "G1000"]:
        r13 = p13[(p13["Mode"] == mode_s) & (p13["C_load_pF"] == 50)].iloc[0]
        r14 = p14t1[(p14t1["Mode"] == mode_s) & (p14t1["Config"] == "22R_InLoop_Alone") & (p14t1["Cload_pF"] == 50)].iloc[0]
        m_key = "G1000_Ref" if mode_s == "G1000" else mode_s
        r_m = df_mul[df_mul["Mode"] == m_key].iloc[0]
        meth_rows.append({
            "Mode": mode_s, "Cload_pF": 50,
            "P13_Vonly_Lbrk_PM": r13["PM_deg"],
            "T01_BidirMB_22R_PM": r14["PM_deg"],
            "T02_Indiv_MinPM": r_m["Indiv_Min_PM_deg"],
            "T03_Eig1_PM": r_m["Lam1_PM_deg"],
            "T03_Eig2_PM": r_m["Lam2_PM_deg"],
            "T03_MIMO_Guaranteed_PM": r_m["Guaranteed_Multiloop_PM_deg"],
            "T03_MIMO_Ms_dB": r_m["MIMO_Sens_Peak_dB"],
            "T03_Bode_Det_Diff_pct": r_m["Bode_Det_Mag_Diff_pct"],
        })
    df_meth = pd.DataFrame(meth_rows)
    df_meth.to_csv(os.path.join(T03_TAB, "task03_methodology_crosscheck.csv"), index=False)
    print("\n=== 4-METHOD STABILITY CROSS-CHECK (WP A.3) ===")
    print(df_meth.to_string(index=False))


def main():
    simdir = ensure_simdir("multiloop")
    modes = load_task02_netlists()
    reproduce_task02_nominal(modes, simdir)
    run_multiloop_audit(modes, simdir)


if __name__ == "__main__":
    main()
