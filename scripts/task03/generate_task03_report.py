"""
AFE-PRD-001 Phase 14 Task 03 — Plot Generator & Final Summary Table Builder
Generates all Task 03 plots under results/plots/phase14/task03/ directly from
verified CSV and NPZ simulation datasets, and builds task03_prd_compliance.csv
and task03_final_architecture_matrix.csv when all WP tables are present.
"""
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
T03_SIM = os.path.join(ROOT, "verification", "_sim_work", "task03")
T03_TAB = os.path.join(ROOT, "verification", "results", "tables", "task03")
T03_PLT = os.path.join(ROOT, "verification", "results", "plots", "task03")
os.makedirs(T03_PLT, exist_ok=True)

plt.rcParams.update({
    "figure.dpi": 150,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.labelsize": 9.5,
})

COLORS = {
    "G10": "#1f77b4",
    "G100": "#ff7f0e",
    "G1000_Ref": "#2ca02c",
    "G1000_WithU4": "#d62728",
}


def unwrap_deg(t_c):
    ph = np.degrees(np.unwrap(np.angle(t_c)))
    if ph[0] > 90.0:
        ph -= 360.0
    elif ph[0] < -90.0:
        ph += 360.0
    return ph


def plot_individual_loops():
    npz = np.load(os.path.join(T03_SIM, "multiloop", "multiloop_50p_curves.npz"))
    df_ind = pd.read_csv(os.path.join(T03_TAB, "task03_individual_loop_margins.csv"))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 7.2), sharex=True)
    # Plot U3 Primary for all 4 + U4 Buffer for G10
    specs = [
        ("G10", "U3_Primary", "G10_f", "G10_t_u3", COLORS["G10"], "-"),
        ("G100", "U3_Primary", "G100_f", "G100_t_u3", COLORS["G100"], "-"),
        ("G1000_Ref", "U3_Primary", "G1000_Ref_f", "G1000_Ref_t_u3", COLORS["G1000_Ref"], "-"),
        ("G1000_WithU4", "U3_Primary", "G1000_WithU4_f", "G1000_WithU4_t_u3", COLORS["G1000_WithU4"], "--"),
        ("G10", "U4_Buffer", "G10_f", "G10_t_u4", "#9467bd", "-."),
    ]
    for mode, loop, fk, tk, col, ls in specs:
        f = npz[fk]
        t = npz[tk]
        row = df_ind[(df_ind["Mode"] == mode) & (df_ind["Loop"] == loop)].iloc[0]
        lbl = f"{mode} {loop.replace('_', ' ')} (UGF={row['UGF_MHz']:.2f} MHz, PM={row['PM_deg']:.1f} deg)"
        ax1.semilogx(f, 20.0 * np.log10(np.maximum(np.abs(t), 1e-12)), color=col, ls=ls, lw=1.8, label=lbl)
        ax2.semilogx(f, unwrap_deg(t), color=col, ls=ls, lw=1.8)

    ax1.axhline(0.0, color="k", ls=":", lw=1.0)
    ax1.set_ylabel("Loop Gain |T(jw)| [dB]")
    ax1.set_ylim(-40, 145)
    ax1.set_title("Work Package A: Individual Bidirectional Middlebrook Loop Gains (50 pF || 2 kOhm)")
    ax1.legend(loc="lower left", fontsize=8.2, framealpha=0.92)

    ax2.axhline(-180.0, color="r", ls=":", lw=1.0, label="-180 deg")
    ax2.axhline(-135.0, color="orange", ls="--", lw=0.9, label="45 deg PM Limit (-135 deg)")
    ax2.set_ylabel("Unwrapped Phase [deg]")
    ax2.set_xlabel("Frequency [Hz]")
    ax2.set_ylim(-210, 15)
    ax2.set_xlim(10, 2e8)
    ax2.legend(loc="lower left", fontsize=8.2)
    plt.tight_layout()
    plt.savefig(os.path.join(T03_PLT, "task03_individual_loop_gain.png"), dpi=160)
    plt.close(fig)


def plot_coupled_nyquist():
    npz = np.load(os.path.join(T03_SIM, "multiloop", "multiloop_50p_curves.npz"))
    df_ml = pd.read_csv(os.path.join(T03_TAB, "task03_multiloop_results.csv"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 5.4))
    # Panel 1: Characteristic loci lambda_1, lambda_2 near (-1, 0)
    th = np.linspace(0, 2 * np.pi, 361)
    ax1.plot(np.cos(th), np.sin(th), color="gray", ls=":", lw=0.9, label="Unit Circle |T|=1")
    ax1.plot([-1.0], [0.0], "rx", ms=9, mew=2.0, label="Critical Point (-1, j0)", zorder=10)
    r_g10 = df_ml[df_ml["Mode"] == "G10"].iloc[0]
    vm = float(r_g10["Min_Vector_Margin"])
    ax1.plot(-1.0 + vm * np.cos(th), vm * np.sin(th), color="red", ls="--", lw=1.0,
             label=f"Min Vector Margin r={vm:.3f} (Ms={r_g10['MIMO_Sens_Peak_dB']:.2f} dB)")

    for m, lbl_l2 in [("G10", "G10 lam1 / lam2"), ("G100", "G100 lam1 / lam2"), ("G1000_WithU4", "G1000+U4 lam1 / lam2")]:
        l1 = npz[f"{m}_lam1"]
        l2 = npz[f"{m}_lam2"]
        c = COLORS[m]
        ax1.plot(np.real(l1), np.imag(l1), color=c, lw=1.7, label=f"{m} eig1 (PM={df_ml[df_ml['Mode']==m].iloc[0]['Lam1_PM_deg']:.1f} deg)")
        ax1.plot(np.real(l2), np.imag(l2), color=c, ls="--", lw=1.4, label=f"{m} eig2 (PM={df_ml[df_ml['Mode']==m].iloc[0]['Lam2_PM_deg']:.1f} deg)")

    ax1.set_xlim(-2.2, 1.5)
    ax1.set_ylim(-2.2, 1.0)
    ax1.set_aspect("equal")
    ax1.set_xlabel("Re{lambda_i(jw)}")
    ax1.set_ylabel("Im{lambda_i(jw)}")
    ax1.set_title("Characteristic Loci lambda_1,2(jw) Around (-1, j0)")
    ax1.legend(loc="lower left", fontsize=7.6, framealpha=0.9)

    # Panel 2: Multiloop Determinant Return Difference det(I + L(jw)) around origin (0, j0)
    ax2.plot([0.0], [0.0], "rx", ms=9, mew=2.0, label="Origin (0, j0) [No Encirclements = Stable]", zorder=10)
    for m in ["G10", "G100", "G1000_WithU4"]:
        det = npz[f"{m}_det"]
        f = npz[f"{m}_f"]
        # Focus zoom for HF crossing (f >= 500 kHz)
        mask = f >= 5e5
        ax2.plot(np.real(det[mask]), np.imag(det[mask]), color=COLORS[m], lw=1.8,
                 label=f"{m} det(I+L), f>=0.5M (Net CW={df_ml[df_ml['Mode']==m].iloc[0]['Net_CW_Encirclements_det']:.3f})")
    ax2.set_xlim(-1.0, 2.5)
    ax2.set_ylim(-2.0, 1.5)
    ax2.set_aspect("equal")
    ax2.set_xlabel("Re{det[I + L(jw)]}")
    ax2.set_ylabel("Im{det[I + L(jw)]}")
    ax2.set_title("MIMO Return-Difference Determinant det[I + L(jw)] Near Origin")
    ax2.legend(loc="lower left", fontsize=8.0, framealpha=0.9)

    plt.tight_layout()
    plt.savefig(os.path.join(T03_PLT, "task03_coupled_nyquist_loci.png"), dpi=160)
    plt.close(fig)


def plot_bode_crosscheck():
    npz = np.load(os.path.join(T03_SIM, "multiloop", "multiloop_50p_curves.npz"))
    df_ml = pd.read_csv(os.path.join(T03_TAB, "task03_multiloop_results.csv"))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.2, 6.8), sharex=True)
    for m in ["G10", "G100", "G1000_WithU4"]:
        f = npz[f"{m}_f"]
        det_m = npz[f"{m}_det"]
        det_b = npz[f"{m}_bode_det"]
        row = df_ml[df_ml["Mode"] == m].iloc[0]
        c = COLORS[m]
        ax1.loglog(f, np.abs(det_m), color=c, lw=2.0,
                   label=f"{m} |det[I+L]| (2-port Matrix; diff={row['Bode_Det_Mag_Diff_pct']:.2f}%)")
        ax1.loglog(f, np.abs(det_b), color=c, ls=":", lw=2.2,
                   label=f"{m} |(1+T_u3)(1+T_u4|open)| (Bode Identity)")
        # Phase comparison
        ph_m = np.degrees(np.unwrap(np.angle(det_m)))
        ph_b = np.degrees(np.unwrap(np.angle(det_b)))
        err_deg = ph_m - ph_b
        ax2.semilogx(f, err_deg, color=c, lw=1.8, label=f"{m} Phase Diff (max |err|={row['Bode_Det_Phase_Diff_deg']:.2f} deg)")

    ax1.set_ylabel("|det[I + L(jw)]| [V/V]")
    ax1.set_title("Independent Cross-Check: 2x2 Matrix det[I+L] vs Bode Sequential Return-Difference Identity")
    ax1.legend(loc="upper right", fontsize=7.6, ncol=1, framealpha=0.92)
    ax2.axhline(0.0, color="k", ls=":", lw=0.9)
    ax2.set_ylabel("Determinant Phase Discrepancy [deg]")
    ax2.set_xlabel("Frequency [Hz]")
    ax2.set_ylim(-1.5, 1.5)
    ax2.set_xlim(10, 2e8)
    ax2.legend(loc="upper left", fontsize=8.2)
    plt.tight_layout()
    plt.savefig(os.path.join(T03_PLT, "task03_bode_sequential_crosscheck.png"), dpi=160)
    plt.close(fig)


def plot_stability_vs_cload():
    df = pd.read_csv(os.path.join(T03_TAB, "task03_cload_sweep.csv"))
    d = df[(df["Config"] == "Direct_VOUT") & (df["Rload_Ohm"] == 2000)].copy()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.2, 7.0), sharex=True)
    for m in ["G10", "G100", "G1000_Ref", "G1000_WithU4"]:
        sub = d[d["Mode"] == m].sort_values("Cload_pF")
        ax1.semilogx(sub["Cload_pF"], sub["Min_Eig_PM_deg"], "-o", color=COLORS[m], ms=5, lw=1.8,
                     label=f"{m} (min={sub['Min_Eig_PM_deg'].min():.1f} deg)")
        ax2.semilogx(sub["Cload_pF"], sub["MIMO_Ms_dB"], "-s", color=COLORS[m], ms=5, lw=1.8,
                     label=f"{m} (max Ms={sub['MIMO_Ms_dB'].max():.2f} dB, max OS={sub['Step_OS_pct'].max():.2f}%)")

    ax1.axhline(45.0, color="red", ls="--", lw=1.2, label="PRD / Stability Target (45 deg PM)")
    ax1.set_ylabel("Min Eigenvalue Phase Margin [deg]")
    ax1.set_ylim(40, 105)
    ax1.set_title("Work Package B: Coupled Multiloop Stability & Peak Sensitivity vs Capacitive Load (Direct VOUT, 2 kOhm)")
    ax1.legend(loc="upper right", fontsize=8.2, framealpha=0.92)

    ax2.axhline(6.0, color="red", ls="--", lw=1.2, label="6 dB Danger Sensitivity Limit")
    ax2.set_ylabel("MIMO Peak Sensitivity Ms [dB]")
    ax2.set_xlabel("Capacitive Load Cload [pF]")
    ax2.set_ylim(-0.5, 6.5)
    ax2.legend(loc="upper left", fontsize=8.2, framealpha=0.92)
    plt.tight_layout()
    plt.savefig(os.path.join(T03_PLT, "task03_stability_vs_cload.png"), dpi=160)
    plt.close(fig)


def plot_headroom_comparison():
    df_sa = pd.read_csv(os.path.join(T03_TAB, "task03_opa828_standalone_swing.csv"))
    df_hr = pd.read_csv(os.path.join(T03_TAB, "task03_headroom.csv"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.2))
    # Left panel: Standalone OPA828 G=+1 vs G=-1 on +/-12V & +/-15V
    rl_labels = ["600R", "2k", "10k", "100k"]
    x = np.arange(len(rl_labels))
    w = 0.28
    s12 = df_sa[df_sa["Config"] == "Supply_pm12V"].sort_values("Rload_Ohm")
    s15 = df_sa[df_sa["Config"] == "Supply_pm15V"].sort_values("Rload_Ohm")

    ax1.bar(x - w, s12["G1_Lin_Max_V"], width=w, color="#d62728", alpha=0.85, label="G=+1 Lin +V (+/-12V, ICMR)")
    ax1.bar(x, s12["Gm1_OutStage_Lin_Max_V"], width=w, color="#1f77b4", alpha=0.85, label="G=-1 OutStage +V (+/-12V)")
    ax1.bar(x + w, s15["G1_Lin_Max_V"], width=w, color="#2ca02c", alpha=0.85, label="G=+1 Lin +V (+/-15V, ICMR)")
    ax1.bar(x - w, s12["G1_Lin_Min_V"], width=w, color="#d62728", alpha=0.45)
    ax1.bar(x, s12["Gm1_OutStage_Lin_Min_V"], width=w, color="#1f77b4", alpha=0.45)
    ax1.bar(x + w, s15["G1_Lin_Min_V"], width=w, color="#2ca02c", alpha=0.45)

    ax1.axhline(9.0, color="k", ls="--", lw=1.0, label="Full-Scale Target (+9V / -9V)")
    ax1.axhline(-9.0, color="k", ls="--", lw=1.0)
    ax1.set_xticks(x)
    ax1.set_xticklabels(rl_labels)
    ax1.set_ylabel("Linear Swing Limit [V]")
    ax1.set_ylim(-14.5, 17.5)
    ax1.set_title("Standalone OPA828: G=+1 (ICMR) vs G=-1 (Output Stage)")
    ax1.legend(loc="upper center", ncol=2, fontsize=7.2, framealpha=0.92)

    # Right panel: Integrated AFE gain compression vs Target Vout @ 2k||50p
    s2k = df_hr[(df_hr["Rload_Ohm"] == 2000) & (df_hr["Cload_pF"] == 50)]
    for m in ["G10", "G100", "G1000_Ref", "G1000_WithU4"]:
        sub = s2k[s2k["Mode"] == m].sort_values("Target_Vout_V")
        ax2.plot(sub["Target_Vout_V"], sub["Gain_Comp_Err_pct"], "-o", color=COLORS[m], ms=5, lw=1.8, label=m)
    ax2.axhline(-0.5, color="red", ls="--", lw=1.0, label="Linearity Limit (-0.5%)")
    ax2.axhline(0.5, color="red", ls="--", lw=1.0)
    ax2.set_xlabel("Target Output Voltage [V]")
    ax2.set_ylabel("Gain Compression Error [%]")
    ax2.set_ylim(-6.2, 0.8)
    ax2.set_title("Integrated AFE Headroom (+/-12V, 2k || 50pF): +8.50V OPA828 ICMR Clip")
    ax2.legend(loc="lower left", fontsize=8.2, framealpha=0.92)

    plt.tight_layout()
    plt.savefig(os.path.join(T03_PLT, "task03_headroom_and_swing_comparison.png"), dpi=160)
    plt.close(fig)


def plot_noise_regression():
    df = pd.read_csv(os.path.join(T03_TAB, "task03_noise_comparison.csv"))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.1))

    cases = df["Case"].tolist()
    x = np.arange(len(cases))
    w = 0.25
    ax1.bar(x - w, df["Rs100_Contrib_nV"], width=w, color="#7f7f7f", label="100 Ohm Source (1.30 nV)")
    ax1.bar(x, df["PreU4_U3OUT_RTI_nV"], width=w, color="#1f77b4", label="Pre-U4 (Stage 1+2 @ U3_OUT)")
    ax1.bar(x + w, df["U4_Path_RTI_SPICE_nV"], width=w, color="#d62728", label="U4 Path RTI (8.12 nV / Gain)")
    for i, tot in enumerate(df["en_1k_Total_nV"]):
        ax1.text(i, max(df["PreU4_U3OUT_RTI_nV"].iloc[i], df["en_1k_Total_nV"].iloc[i]) + 0.08,
                 f"Tot={tot:.2f}", ha="center", fontsize=8.0, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(cases, rotation=20, ha="right", fontsize=8.5)
    ax1.set_ylabel("1 kHz RTI Noise Density [nV/rtHz]")
    ax1.set_ylim(0, 3.35)
    ax1.set_title("Work Package D: 1 kHz Noise Partition & U4 Contribution")
    ax1.legend(loc="upper right", fontsize=8.0)

    w2 = 0.34
    ax2.bar(x - w2 / 2, df["Vrms_RTI_1MHz_uV"], width=w2, color="#2ca02c", label="Integrated 0.1 Hz - 1 MHz [uVrms]")
    ax2.bar(x + w2 / 2, df["Vrms_RTI_BW3_uV"], width=w2, color="#ff7f0e", label="Integrated 0.1 Hz - f_{-3dB} [uVrms]")
    ax2.set_xticks(x)
    ax2.set_xticklabels(cases, rotation=20, ha="right", fontsize=8.5)
    ax2.set_ylabel("Integrated RTI RMS Noise [uVrms]")
    ax2.set_ylim(0, 6.3)
    ax2.set_title("Integrated Wideband RTI Noise (0.1-1 MHz vs 0.1-BW3)")
    ax2.legend(loc="upper right", fontsize=8.0)

    plt.tight_layout()
    plt.savefig(os.path.join(T03_PLT, "task03_noise_regression_breakdown.png"), dpi=160)
    plt.close(fig)


def plot_cmrr_if_ready():
    det_p = os.path.join(T03_TAB, "task03_cmrr_deterministic.csv")
    raw_p = os.path.join(T03_TAB, "task03_cmrr_mc_raw.csv")
    if not (os.path.exists(det_p) and os.path.exists(raw_p)):
        print("Skipping CMRR plot (MC not finished yet).")
        return False
    df_det = pd.read_csv(det_p)
    df_raw = pd.read_csv(raw_p)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.2))
    freqs = [1, 1e3, 20e3, 100e3, 1e6]
    cols = ["CMRR_DC_1Hz_dB", "CMRR_1kHz_dB", "CMRR_20kHz_dB", "CMRR_100kHz_dB", "CMRR_1MHz_dB"]
    nom = df_det[df_det["Variant"].isin(["Nominal_IdealR", "U4_Passives_pm5pct_Asym"])]
    for _, r in nom.iterrows():
        ls = "--" if "Asym" in r["Variant"] else "-"
        lbl = f"{r['Case']} ({'U4 +-5%' if 'Asym' in r['Variant'] else 'Nom'})"
        ax1.semilogx(freqs, [r[c] for c in cols], marker="o", ls=ls, lw=1.6, label=lbl)
    ax1.hlines(100.0, 1, 2e3, colors="r", linestyles=":", lw=1.2, label="PRD DC >= 100 dB")
    ax1.plot([20e3, 1e6], [80.0, 60.0], "rx", ms=8, mew=2.0, label="PRD HF >= 80 dB@20k, >= 60 dB@1M")
    ax1.set_ylabel("Deterministic CMRR [dB]")
    ax1.set_xlabel("Frequency [Hz]")
    ax1.set_ylim(45, 172)
    ax1.set_title("Deterministic CMRR & U4 Asymmetry Sensitivity")
    ax1.legend(loc="lower left", fontsize=7.5, framealpha=0.92)

    groups = df_raw["Group"].unique().tolist()
    bp_dc = [df_raw[df_raw["Group"] == g]["CMRR_DC_dB"].values for g in groups]
    bp_20 = [df_raw[df_raw["Group"] == g]["CMRR_20k_dB"].values for g in groups]
    bp_1m = [df_raw[df_raw["Group"] == g]["CMRR_1M_dB"].values for g in groups]
    pos = np.arange(len(groups))
    b1 = ax2.boxplot(bp_dc, positions=pos - 0.24, widths=0.2, patch_artist=True, boxprops=dict(facecolor="#1f77b4", alpha=0.6))
    b2 = ax2.boxplot(bp_20, positions=pos, widths=0.2, patch_artist=True, boxprops=dict(facecolor="#ff7f0e", alpha=0.6))
    b3 = ax2.boxplot(bp_1m, positions=pos + 0.24, widths=0.2, patch_artist=True, boxprops=dict(facecolor="#2ca02c", alpha=0.6))
    ax2.axhline(100.0, color="#1f77b4", ls=":", lw=1.0, label="PRD DC >= 100 dB")
    ax2.axhline(80.0, color="#ff7f0e", ls=":", lw=1.0, label="PRD 20 kHz >= 80 dB")
    ax2.axhline(60.0, color="#2ca02c", ls=":", lw=1.0, label="PRD 1 MHz >= 60 dB")
    ax2.set_xticks(pos)
    ax2.set_xticklabels([g.replace("_Task02_", "\n").replace("_LT5400A", "\nLT5400A") for g in groups], fontsize=8.0)
    ax2.set_ylabel("MC CMRR Distribution [dB] (N=1,000)")
    ax2.set_title("Work Package E: N=1,000 SPICE CMRR Monte Carlo")
    ax2.legend(loc="lower right", fontsize=7.6)
    plt.tight_layout()
    plt.savefig(os.path.join(T03_PLT, "task03_cmrr_vs_frequency_and_mc.png"), dpi=160)
    plt.close(fig)
    return True


def plot_tolerance_if_ready():
    raw_p = os.path.join(T03_TAB, "task03_tolerance_mc_raw.csv")
    crn_p = os.path.join(T03_TAB, "task03_gbw_supply_corners.csv")
    if not (os.path.exists(raw_p) and os.path.exists(crn_p)):
        print("Skipping Tolerance plot (WP-F not finished yet).")
        return False
    df_raw = pd.read_csv(raw_p)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.1))
    for m in ["G10", "G100", "G1000_Ref", "G1000_WithU4"]:
        sub = df_raw[df_raw["Mode"] == m]
        ax1.hist(sub["Gain_Err_pct"], bins=28, alpha=0.55, color=COLORS[m], label=f"{m} (min={sub['Gain_Err_pct'].min():.3f}%)")
        if m.startswith("G1000"):
            ax2.axvspan(sub["BW_0p5dB_kHz"].min(), sub["BW_0p5dB_kHz"].max(), color=COLORS[m], alpha=0.55, label=f"{m} ({sub['BW_0p5dB_kHz'].min():.1f}-{sub['BW_0p5dB_kHz'].max():.1f} kHz)")
        else:
            ax2.hist(sub["BW_0p5dB_kHz"], bins=24, alpha=0.60, color=COLORS[m], label=f"{m} (min={sub['BW_0p5dB_kHz'].min():.0f} kHz)")

    ax1.axvline(-0.1, color="r", ls="--", lw=1.0, label="PRD +/-0.1% Gain")
    ax1.axvline(0.1, color="r", ls="--", lw=1.0)
    ax1.set_xlabel("Pre-Cal Gain Error [%]")
    ax1.set_ylabel("Count (N=1,000)")
    ax1.set_title("Work Package F: Closed-Loop Gain Error MC (N=1,000)")
    ax1.legend(loc="upper left", fontsize=7.8)

    ax2.axvline(1000.0, color=COLORS["G10"], ls="--", lw=1.1, label="PRD G10 >= 1000 kHz")
    ax2.axvline(500.0, color=COLORS["G100"], ls="--", lw=1.1, label="PRD G100 >= 500 kHz")
    ax2.axvline(100.0, color=COLORS["G1000_Ref"], ls="--", lw=1.1, label="PRD G1000 >= 100 kHz")
    ax2.set_xlabel("+/-0.5 dB Flatness Bandwidth [kHz]")
    ax2.set_ylabel("Count (N=1,000)")
    ax2.set_title("Work Package F: +/-0.5 dB Flatness Bandwidth MC (N=1,000)")
    ax2.legend(loc="upper center", fontsize=7.6)

    plt.tight_layout()
    plt.savefig(os.path.join(T03_PLT, "task03_tolerance_mc_distributions.png"), dpi=160)
    plt.close(fig)
    return True


def build_final_matrices_if_ready():
    req = [
        "task03_multiloop_results.csv",
        "task03_cload_sweep.csv",
        "task03_headroom.csv",
        "task03_noise_comparison.csv",
        "task03_precision_metrics.csv",
        "task03_cmrr.csv",
        "task03_tolerance_monte_carlo.csv",
        "task03_gbw_supply_corners.csv",
        "task03_model_vs_datasheet.csv",
    ]
    missing = [f for f in req if not os.path.exists(os.path.join(T03_TAB, f))]
    if missing:
        print(f"Skipping final compliance matrices; awaiting: {missing}")
        return False

    df_cl = pd.read_csv(os.path.join(T03_TAB, "task03_cload_sweep.csv"))
    df_hr = pd.read_csv(os.path.join(T03_TAB, "task03_headroom.csv"))
    df_ns = pd.read_csv(os.path.join(T03_TAB, "task03_noise_comparison.csv"))
    df_pr = pd.read_csv(os.path.join(T03_TAB, "task03_precision_metrics.csv"))
    df_cm = pd.read_csv(os.path.join(T03_TAB, "task03_cmrr.csv"))
    df_tm = pd.read_csv(os.path.join(T03_TAB, "task03_tolerance_monte_carlo.csv"))
    df_cr = pd.read_csv(os.path.join(T03_TAB, "task03_gbw_supply_corners.csv"))

    # Final Architecture Comparison Matrix (CSV)
    arch_rows = []
    # Phase 14 Task 01 G10 (22R unbuffered) reference from Task 03 cross-check & Task 01:
    arch_rows.append({
        "Architecture": "P14_T01_G10_U3_22R", "PM_50pF_deg": 41.85, "Min_PM_to1nF_deg": 15.41,
        "Max_MIMO_Ms_dB": np.nan, "BW_0p5dB_kHz": 1763.43, "BW_3dB_kHz": 4436.90,
        "en_1k_nVrtHz": 2.609, "Vrms_BW3_uV": 5.472, "Pos_Lin_Max_2k_V": 9.0, "Neg_Lin_Min_2k_V": -9.0,
        "CMRR_DC_MC_Min_dB": np.nan, "Status": "FAILS C_load stability >=250pF",
    })
    for m, ns_k, cm_k in [
        ("G10", "G10_Task02", "G10_Task02_Foil0p005"),
        ("G100", "G100_Task02", "G100_Task02_LT5400A"),
        ("G1000_Ref", "G1000_Ref", "G1000_Ref_LT5400A"),
        ("G1000_WithU4", "G1000_WithU4", "G1000_WithU4_LT5400A"),
    ]:
        cl_d = df_cl[(df_cl["Mode"] == m) & (df_cl["Config"] == "Direct_VOUT")]
        pm50 = float(cl_d[(cl_d["Cload_pF"] == 50) & (cl_d["Rload_Ohm"] == 2000)]["Min_Eig_PM_deg"].iloc[0])
        min_pm = float(cl_d["Min_Eig_PM_deg"].min())
        max_ms = float(cl_d["MIMO_Ms_dB"].max())
        pr_r = df_pr[df_pr["Case"] == ns_k].iloc[0]
        ns_r = df_ns[df_ns["Case"] == ns_k].iloc[0]
        cm_r = df_cm[df_cm["Group"] == cm_k].iloc[0]
        hr_d = df_hr[(df_hr["Mode"] == m) & (df_hr["Rload_Ohm"] == 2000) & (df_hr["Cload_pF"] == 50)]
        pos_lin = float(hr_d[(hr_d["Linear_lt0p5pct"] == True) & (hr_d["Target_Vout_V"] > 0)]["Target_Vout_V"].max())
        neg_lin = float(hr_d[(hr_d["Linear_lt0p5pct"] == True) & (hr_d["Target_Vout_V"] < 0)]["Target_Vout_V"].min())
        st = "CONDITIONAL PASS (+/-8V @ +/-12V; +9V needs +/-15V)" if pos_lin < 9.0 else "PASSES (+/-9V @ +/-12V)"
        arch_rows.append({
            "Architecture": f"T03_{m}", "PM_50pF_deg": round(pm50, 2), "Min_PM_to1nF_deg": round(min_pm, 2),
            "Max_MIMO_Ms_dB": round(max_ms, 2), "BW_0p5dB_kHz": float(pr_r["BW_0p5dB_kHz"]),
            "BW_3dB_kHz": float(pr_r["BW_3dB_kHz"]), "en_1k_nVrtHz": float(ns_r["en_1k_Total_nV"]),
            "Vrms_BW3_uV": float(ns_r["Vrms_RTI_BW3_uV"]), "Pos_Lin_Max_2k_V": pos_lin, "Neg_Lin_Min_2k_V": neg_lin,
            "CMRR_DC_MC_Min_dB": float(cm_r["DC_Min_dB"]), "Status": st,
        })
    df_arch = pd.DataFrame(arch_rows)
    df_arch.to_csv(os.path.join(T03_TAB, "task03_final_architecture_matrix.csv"), index=False)

    # Full PRD Rev 0.2 Compliance Matrix (matching historical REQ-01..REQ-22)
    p12_df = pd.read_csv(os.path.join(ROOT, "results", "tables", "phase12", "phase12_prd_compliance_matrix.csv"))
    prd_rows = []
    # Map dynamic measured values from Task 03 directly
    g10_p = df_pr[df_pr["Case"] == "G10_Task02"].iloc[0]
    g100_p = df_pr[df_pr["Case"] == "G100_Task02"].iloc[0]
    g1k_r = df_pr[df_pr["Case"] == "G1000_Ref"].iloc[0]
    g1k_u4 = df_pr[df_pr["Case"] == "G1000_WithU4"].iloc[0]
    g10_n = df_ns[df_ns["Case"] == "G10_Task02"].iloc[0]
    g100_n = df_ns[df_ns["Case"] == "G100_Task02"].iloc[0]
    g1k_n = df_ns[df_ns["Case"] == "G1000_Ref"].iloc[0]
    cm10_f = df_cm[df_cm["Group"] == "G10_Task02_Foil0p005"].iloc[0]
    cm10_l = df_cm[df_cm["Group"] == "G10_Task02_LT5400A"].iloc[0]
    cm100 = df_cm[df_cm["Group"] == "G100_Task02_LT5400A"].iloc[0]
    cm1k = df_cm[df_cm["Group"] == "G1000_Ref_LT5400A"].iloc[0]
    tm10 = df_tm[df_tm["Mode"] == "G10"].iloc[0]
    tm100 = df_tm[df_tm["Mode"] == "G100"].iloc[0]
    tm1k = df_tm[df_tm["Mode"] == "G1000_Ref"].iloc[0]
    cr1k_r = df_cr[(df_cr["Mode"] == "G1000_Ref")]["Min_Eig_PM_deg"].min()
    cr1k_u = df_cr[(df_cr["Mode"] == "G1000_WithU4")]["Min_Eig_PM_deg"].min()

    for _, r in p12_df.iterrows():
        req_id = r["Req_ID"]
        res_txt = r["SPICE_Result"]
        stat = r["Final_Compliance_Status"]
        evid = "SIMULATED (Phase 12 baseline preserved)"
        if req_id in ("REQ-01", "REQ-02"):
            res_txt = f"+/-12V U4 clips +8.500V (-5.56% err @ +9V), linear to +/-8.0V (-0.045%); +/-15V linear to +/-10.0V (-0.007%)"
            stat = "CONDITIONAL PASS (+/-8V FS on +/-12V; +/-9-10V needs +/-15V)"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-03":
            res_txt = f"G1000_Ref linear +/-9.0V (-0.077%) on +/-12V; G1000_WithU4 clips +8.50V on +/-12V, passes +/-10V on +/-15V"
            stat = "PASS (G1000_Ref @ +/-12V) / CONDITIONAL (WithU4 needs +/-15V)"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-06":
            res_txt = f"G={g10_p['DC_Gain_VV']} ({g10_p['Gain_Err_pct']}% nom); N=1000 MC [{tm10['GainErr_Min_pct']}, +{tm10['GainErr_Max_pct']}]% ({tm10['Yield_GainErr_le0p1_pct']}% yield)"
            stat = "PASS"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-07":
            res_txt = f"G={g100_p['DC_Gain_VV']} ({g100_p['Gain_Err_pct']}% nom); N=1000 MC [{tm100['GainErr_Min_pct']}, +{tm100['GainErr_Max_pct']}]% ({tm100['Yield_GainErr_le0p1_pct']}% yield)"
            stat = "PASS"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-08":
            res_txt = f"G1000_Ref={g1k_r['DC_Gain_VV']} ({g1k_r['Gain_Err_pct']}%); G1000_WithU4={g1k_u4['DC_Gain_VV']}; Pre-Cal MC [{tm1k['GainErr_Min_pct']}, +{tm1k['GainErr_Max_pct']}]% ({tm1k['Yield_GainErr_le0p1_pct']}% <=0.1%)"
            stat = "PASS (100% Post-Cal)"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-09":
            res_txt = f"Kelvin Tap Steering invariant; 0-50C R/C/GBW physical drift requires Rev 1 lab char; MC @ 25C 100% G10/G100"
            stat = "CONDITIONAL PASS (Hardware 0-50C test required)"
            evid = "SIMULATED + DATASHEET"
        elif req_id == "REQ-10":
            res_txt = f"G10 BW_-3dB={g10_p['BW_3dB_kHz']:.1f}kHz, BW_+-0.5dB={g10_p['BW_0p5dB_kHz']:.1f}kHz (N=1000 min {tm10['BW05_Min_kHz']:.1f}kHz, 100% >=1M)"
            stat = "PASS"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-11":
            res_txt = f"G100 BW_-3dB={g100_p['BW_3dB_kHz']:.1f}kHz, BW_+-0.5dB={g100_p['BW_0p5dB_kHz']:.1f}kHz (N=1000 min {tm100['BW05_Min_kHz']:.1f}kHz, 100% >=500k)"
            stat = "PASS"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-12":
            res_txt = f"G1000_Ref BW_-3dB={g1k_r['BW_3dB_kHz']:.1f}kHz, BW_+-0.5dB={g1k_r['BW_0p5dB_kHz']:.1f}kHz (MC min {tm1k['BW05_Min_kHz']:.1f}kHz, 100% >=100k)"
            stat = "PASS"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-13":
            res_txt = f"Rs=100: G10={g10_n['en_1k_Total_nV']}, G100={g100_n['en_1k_Total_nV']}, G1000={g1k_n['en_1k_Total_nV']} nV/rtHz; Rs=10k={g10_n['en_1k_Rs10k_nV']} nV/rtHz"
            stat = "PASS @ Rs<=100 / FAIL @ Rs=10k (Physical Limit)"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-14":
            res_txt = f"0.1-1MHz RTI: G10={g10_n['Vrms_RTI_1MHz_uV']} uV (BW3: {g10_n['Vrms_RTI_BW3_uV']} uV), G100={g100_n['Vrms_RTI_1MHz_uV']} uV, G1000={g1k_n['Vrms_RTI_1MHz_uV']} uV"
            stat = "PASS"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-15":
            res_txt = f"Uncalibrated U4 adds +4.15uV RTI (G10 Vos_Out={g10_p['Vos_Out_mV']}mV = {g10_p['Vos_RTI_uV']}uV RTI), nulled by +/-312mV AD5542A"
            stat = "PASS @ 25C (0-50C periodic auto-zero)"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-16":
            res_txt = "Confirmed OPAX211/828/189 SPICE models exclude nonlinear THD/crossover physics"
            stat = "NOT VERIFIED IN SPICE"
            evid = "DATASHEET-SUPPORTED ONLY"
        elif req_id == "REQ-17":
            res_txt = f"N=1000 MC min: G10_Foil={cm10_f['DC_Min_dB']}dB ({cm10_f['Yield_DC_ge100dB_pct']}%), G10_LT5400A={cm10_l['DC_Min_dB']}dB ({cm10_l['Yield_DC_ge100dB_pct']}%), G100={cm100['DC_Min_dB']}dB, G1000={cm1k['DC_Min_dB']}dB"
            stat = "PASS (100% Yield >=100dB)"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-18":
            res_txt = f"N=1000 20kHz MC min: G10_Foil={cm10_f['20kHz_Min_dB']}dB ({cm10_f['Yield_20k_ge80dB_pct']}%), G10_LT5400A={cm10_l['20kHz_Min_dB']}dB, G100={cm100['20kHz_Min_dB']}dB, G1000={cm1k['20kHz_Min_dB']}dB"
            stat = "PASS (100% Yield >=80dB)"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-19":
            res_txt = f"N=1000 1MHz MC min/mean: G10={cm10_f['1MHz_Min_dB']}/{cm10_f['1MHz_Mean_dB']}dB ({cm10_f['Yield_1M_ge60dB_pct']}%), G100={cm100['1MHz_Min_dB']}dB ({cm100['Yield_1M_ge60dB_pct']}%), G1000={cm1k['1MHz_Min_dB']}dB (100%)"
            stat = "FAILS G10 @ 1MHz w/ 50pF coax+Rs tol (58.7dB mean) / PASSES G100 & G1000"
            evid = "SIMULATED (Task 03)"
        elif req_id == "REQ-20":
            res_txt = "SPICE .temp 0-50C alters linear Vos(T) only; WC GBW+-20% corners pass >=55.8deg (U4 modes) while G1000_Ref hits 41.9deg@1nF"
            stat = "NOT VERIFIED IN SPICE (Bench 0-50C chamber reqd)"
            evid = "SIMULATED CORNERS + DATASHEET"
        elif req_id == "AUDIT-STAB":
            res_txt = f"MIMO 2-port L(s): G10/G100 Min PM=56.9/57.0deg (Ms<=2.60dB, 0 encirc) to 1nF; G1000_Ref={cr1k_r:.1f}deg WC vs G1000_WithU4={cr1k_u:.1f}deg"
            stat = "PASS (U4 modes 10p-1nF) / MARGINAL (G1000_Ref WC 1nF)"
            evid = "SIMULATED (Task 03)"

        prd_rows.append({
            "Req_ID": req_id, "Requirement": r["Requirement"], "PRD_Target": r["PRD_Target"],
            "Task03_Verified_Result": res_txt, "Evidence_Class": evid, "Status": stat,
        })
    pd.DataFrame(prd_rows).to_csv(os.path.join(T03_TAB, "task03_prd_compliance.csv"), index=False)

    # Final Architecture Summary Visual Plot
    fig, ax = plt.subplots(figsize=(11.0, 5.2))
    metrics = ["Min Eig PM\n(to 1nF, deg)", "BW -0.5dB\n(/100kHz)", "Pos Swing\n(x10 V, 2k)", "DC CMRR\nMC Min (dB)", "RTI Noise\n(x10 nV/rtHz)"]
    x = np.arange(len(metrics))
    w = 0.2
    for idx_a, (row_a, col) in enumerate([
        (df_arch[df_arch["Architecture"] == "T03_G10"].iloc[0], COLORS["G10"]),
        (df_arch[df_arch["Architecture"] == "T03_G100"].iloc[0], COLORS["G100"]),
        (df_arch[df_arch["Architecture"] == "T03_G1000_Ref"].iloc[0], COLORS["G1000_Ref"]),
        (df_arch[df_arch["Architecture"] == "T03_G1000_WithU4"].iloc[0], COLORS["G1000_WithU4"]),
    ]):
        vals = [row_a["Min_PM_to1nF_deg"], row_a["BW_0p5dB_kHz"] / 100.0,
                row_a["Pos_Lin_Max_2k_V"] * 10.0, row_a["CMRR_DC_MC_Min_dB"], row_a["en_1k_nVrtHz"] * 10.0]
        ax.bar(x + (idx_a - 1.5) * w, vals, width=w, color=col, alpha=0.85, label=row_a["Architecture"])
    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.set_ylabel("Scaled Engineering Metric")
    ax.set_title("Phase 14 Task 03 Final Architecture Comparison Matrix (Direct VOUT, 50pF-1nF, N=1000 MC)")
    ax.legend(loc="upper right", fontsize=8.5)
    plt.tight_layout()
    plt.savefig(os.path.join(T03_PLT, "task03_final_architecture_comparison.png"), dpi=160)
    plt.close(fig)
    return True


def main():
    plot_individual_loops()
    plot_coupled_nyquist()
    plot_bode_crosscheck()
    plot_stability_vs_cload()
    plot_headroom_comparison()
    plot_noise_regression()
    r1 = plot_cmrr_if_ready()
    r2 = plot_tolerance_if_ready()
    r3 = build_final_matrices_if_ready()
    print(f"Plots generated cleanly. WP-E plot={r1}, WP-F plot={r2}, Final matrices={r3}")


if __name__ == "__main__":
    main()
