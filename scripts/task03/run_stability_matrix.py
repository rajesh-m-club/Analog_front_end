"""
AFE-PRD-001 Phase 14 Task 03 — Script 3: Full Stability Matrix (Work Package B)
Runs the complete Phase 14 Task 03 Work Package B test matrix across all 4 architectures
(G10 U3+U4, G100 U3+U4, G1000_Ref U3-only, G1000_WithU4 U3+U4):
  1. C_load sweep: {10, 25, 50, 75, 100, 250, 500, 750, 1000} pF @ R_load = 2 kOhm (Direct VOUT)
  2. R_load sweep: {50, 600, 2000, 10000, 100000} Ohm @ C_load = 50 pF (Direct VOUT + 49.9R Coax)
  3. Combined worst-case & coax conditions: (600R || 1 nF), (100kR || 1 nF), (49.9R Coax + 2k || 1 nF), (49.9R Coax + 50R || 1 nF)
Measures exact 2x2 Coupled Return-Ratio Matrix L(s) (eigenvalues, GM, PM, MIMO Ms peak,
vector margin, Nyquist encirclements), Closed-Loop AC (BW, peaking), and Step Transient (OS%,
US%, settling 0.01%, sustained oscillation check). Saves Nyquist curves for plotting.
"""
import os
import re
import numpy as np
import pandas as pd
from build_multiloop_testbenches import (
    T03_TAB, ensure_simdir, run_ng, load_task02_netlists, apply_load,
    scalar_margin, run_single_bidir_mb, run_2port_return_ratio_matrix,
    compute_nyquist_encirclements,
)

CLOADS_B = [10, 25, 50, 75, 100, 250, 500, 750, 1000]
RLOADS_B = [50, 600, 2000, 10000, 100000]


def tran_metrics(t_s, v, t0=200e-9):
    pre = np.where(t_s <= t0 - 2e-9)[0]
    vi = float(np.mean(v[pre])) if len(pre) else float(v[0])
    tail = np.where(t_s >= (t_s[-1] - 200e-9))[0]
    vf = float(np.mean(v[tail])) if len(tail) >= 5 else float(v[-1])
    tpp = float(np.max(v[tail]) - np.min(v[tail])) if len(tail) >= 5 else 0.0
    dv = vf - vi
    den = abs(dv) if abs(dv) > 1e-12 else 1e-12
    post = np.where(t_s >= t0)[0]
    vp = v[post]
    os_pct = max(0.0, (float(np.max(vp)) - vf) / den * 100.0) if dv >= 0 else max(0.0, (vf - float(np.min(vp))) / den * 100.0)
    us_pct = max(0.0, (vi - float(np.min(vp))) / den * 100.0) if dv >= 0 else max(0.0, (float(np.max(vp)) - vi) / den * 100.0)
    ps = np.where(t_s >= t0 + 5e-9)[0]
    b001 = np.where(np.abs(v[ps] - vf) > 0.0001 * den)[0]
    s001 = (t_s[ps[b001[-1]]] - t0) * 1e6 if len(b001) else 0.0
    osc = (tpp / den * 100.0) > 0.1
    return round(os_pct, 3), round(us_pct, 3), round(s001, 3), round(tpp * 1e3, 4), bool(osc)


def eval_condition(mtag, info, simdir, tag, cl_pf, rl_ohm, coax=False):
    vtxt = apply_load(info["txt"], cl_pf=float(cl_pf), rl_ohm=float(rl_ohm), coax_49p9=coax)
    # 1. Multiloop or 1x1 stability
    if info["has_u4"]:
        m2 = run_2port_return_ratio_matrix(vtxt, simdir, f"{mtag}_{tag}")
        _, ml1, _, _ = (m2["f"], *scalar_margin(m2["f"], m2["lam1"]))
        _, ml2, _, _ = (m2["f"], *scalar_margin(m2["f"], m2["lam2"]))
        enc_det, _ = compute_nyquist_encirclements(m2["det_IplusL"])
        enc_l1, _ = compute_nyquist_encirclements(1.0 + m2["lam1"])
        enc_l2, _ = compute_nyquist_encirclements(1.0 + m2["lam2"])
        pm_min_eig = min(ml1["PM_deg"], ml2["PM_deg"])
        gm_min_eig = min([x for x in (ml1["GM_dB"], ml2["GM_dB"]) if not np.isnan(x)] or [np.nan])
        ms_db = 20.0 * np.log10(np.max(m2["ms_mimo"]))
        vm_min = float(np.min(m2["vec_margin"]))
        max_coup = float(np.max(m2["coupling_ratio"][m2["f"] >= 1e5]))
        nyq_ok = abs(enc_det) < 0.15 and abs(enc_l1) < 0.15 and abs(enc_l2) < 0.15
    else:
        f_u3, t_u3, m_u3, _, _ = run_single_bidir_mb(
            vtxt, simdir, "U3_DRV", "U3_OUT", "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap", f"{mtag}_{tag}"
        )
        enc_det, _ = compute_nyquist_encirclements(1.0 + t_u3)
        ml1, ml2 = m_u3, {"PM_deg": np.nan, "GM_dB": np.nan}
        pm_min_eig = m_u3["PM_deg"]
        gm_min_eig = m_u3["GM_dB"]
        ms_db = m_u3["Sens_Ms_dB"]
        vm_min = float(np.min(np.abs(1.0 + t_u3)))
        max_coup = 0.0
        nyq_ok = abs(enc_det) < 0.15

    # 2. Closed-loop AC & Tran
    probe = "v(VOUT) v(VOUT_COAX)" if coax else "v(VOUT)"
    acf = os.path.join(simdir, f"ac_{mtag}_{tag}.dat")
    trf = os.path.join(simdir, f"tr_{mtag}_{tag}.dat")
    for p in (acf, trf):
        if os.path.exists(p):
            os.remove(p)

    nac = re.sub(r"\.control.*?\.endc", f".control\nac dec 60 0.1 50Meg\nwrdata {os.path.basename(acf)} {probe}\nquit\n.endc", vtxt, flags=re.S)
    open(os.path.join(simdir, f"ac_{mtag}_{tag}.cir"), "w").write(nac)
    run_ng(os.path.join(simdir, f"ac_{mtag}_{tag}.cir"), cwd=simdir)

    ntr = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", f"Vdm DM_SRC 0 PULSE(0 {info['fs_v']:.6e} 200n 5n 5n 8u 20u)", vtxt)
    ntr = re.sub(r"\.control.*?\.endc", f".control\ntran 1n 4u\nwrdata {os.path.basename(trf)} {probe}\nquit\n.endc", ntr, flags=re.S)
    open(os.path.join(simdir, f"tr_{mtag}_{tag}.cir"), "w").write(ntr)
    run_ng(os.path.join(simdir, f"tr_{mtag}_{tag}.cir"), cwd=simdir)

    dac, dtr = np.loadtxt(acf), np.loadtxt(trf)
    fa = dac[:, 0]
    col_mag = np.abs(dac[:, 4] + 1j * dac[:, 5]) if coax else np.abs(dac[:, 1] + 1j * dac[:, 2])
    col_afe = np.abs(dac[:, 1] + 1j * dac[:, 2])
    g_afe = col_afe[0]
    g_out = col_mag[0]
    pk_db = 20.0 * np.log10(np.max(col_mag) / g_out)
    c3 = np.where(col_mag <= g_out / np.sqrt(2.0))[0]
    bw3 = fa[c3[0]] / 1e3 if len(c3) else fa[-1] / 1e3
    c05 = np.where((col_mag > g_out * 10 ** (0.5 / 20.0)) | (col_mag < g_out * 10 ** (-0.5 / 20.0)))[0]
    bw05 = fa[c05[0]] / 1e3 if len(c05) else fa[-1] / 1e3

    v_tr = dtr[:, 3] if coax else dtr[:, 1]
    os_p, us_p, s001, tpp, osc = tran_metrics(dtr[:, 0], v_tr)
    return {
        "Mode": mtag, "Config": "Coax_49R9" if coax else "Direct_VOUT",
        "Probe_Node": "VOUT_COAX" if coax else "VOUT_AFE",
        "Cload_pF": cl_pf, "Rload_Ohm": rl_ohm,
        "Eig1_PM_deg": round(ml1["PM_deg"], 2),
        "Eig2_PM_deg": round(ml2["PM_deg"], 2) if not np.isnan(ml2["PM_deg"]) else np.nan,
        "Min_Eig_PM_deg": round(pm_min_eig, 2),
        "Min_GM_dB": round(gm_min_eig, 2) if not np.isnan(gm_min_eig) else np.nan,
        "MIMO_Ms_dB": round(ms_db, 3),
        "Min_Vector_Margin": round(vm_min, 4),
        "Coupling_gt100k": round(max_coup, 5),
        "Net_CW_Encirc_det": round(enc_det, 4),
        "Nyquist_OK": bool(nyq_ok),
        "Gain_AFE_VV": round(g_afe, 5),
        "Gain_Out_VV": round(g_out, 5),
        "Gain_Out_Err_pct": round((g_out - info["nom"]) / info["nom"] * 100.0, 4),
        "BW_3dB_kHz": round(bw3, 2), "BW_0p5dB_kHz": round(bw05, 2),
        "AC_Peak_dB": round(pk_db, 4),
        "Step_OS_pct": os_p, "Step_US_pct": us_p, "Settle_0p01_us": s001,
        "Tail_PkPk_mV": tpp, "Sustained_Osc": osc,
        "Stable_Pass": bool(nyq_ok and (pm_min_eig >= 45.0) and (pk_db <= 0.5) and (not osc)),
    }


def main():
    simdir = ensure_simdir("matrix_wpb")
    modes = load_task02_netlists()

    cl_rows, rl_rows = [], []
    for mtag, info in modes.items():
        print(f"WP-B Matrix: {mtag}...", flush=True)
        for cl in CLOADS_B:
            cl_rows.append(eval_condition(mtag, info, simdir, f"cl_{cl}", cl, 2000, coax=False))

        for rl in RLOADS_B:
            rl_rows.append(eval_condition(mtag, info, simdir, f"rl_dir_{rl}", 50, rl, coax=False))
            rl_rows.append(eval_condition(mtag, info, simdir, f"rl_cx_{rl}", 50, rl, coax=True))

        # Combined worst-case corners
        for wc_tag, cl, rl, cx in [
            ("wc_600R_1nF_dir", 1000, 600, False),
            ("wc_100k_1nF_dir", 1000, 100000, False),
            ("wc_2k_1nF_coax",  1000, 2000, True),
            ("wc_50R_1nF_coax", 1000, 50, True),
        ]:
            cl_rows.append(eval_condition(mtag, info, simdir, wc_tag, cl, rl, coax=cx))

    df_cl = pd.DataFrame(cl_rows)
    df_rl = pd.DataFrame(rl_rows)
    df_cl.to_csv(os.path.join(T03_TAB, "task03_cload_sweep.csv"), index=False)
    df_rl.to_csv(os.path.join(T03_TAB, "task03_rload_sweep.csv"), index=False)

    print("\n=== WP-B: DIRECT VOUT C_LOAD SWEEP + WORST-CASE SUMMARY ===")
    for m in modes:
        sub = df_cl[(df_cl["Mode"] == m) & (df_cl["Config"] == "Direct_VOUT")]
        print(f"-- {m} -- Min Eig PM={sub['Min_Eig_PM_deg'].min():.2f} deg, Max Ms={sub['MIMO_Ms_dB'].max():.2f} dB, Max Peak={sub['AC_Peak_dB'].max():.3f} dB, Max OS={sub['Step_OS_pct'].max():.3f}%, All Stable={sub['Stable_Pass'].all()}")
    print("\n=== WP-B: R_LOAD DIRECT vs 49.9R COAX G10 SAMPLE ===")
    print(df_rl[df_rl["Mode"] == "G10"][["Config", "Rload_Ohm", "Min_Eig_PM_deg", "MIMO_Ms_dB", "Gain_AFE_VV", "Gain_Out_VV", "Gain_Out_Err_pct", "AC_Peak_dB"]].to_string(index=False))


if __name__ == "__main__":
    main()
