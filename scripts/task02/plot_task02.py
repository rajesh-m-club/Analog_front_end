"""
AFE-PRD-001 Phase 14 Task 02 — Script 5: Generate Task 02 Engineering Plots
Saves plots under results/plots/phase14/task02/:
  1. task02_margin_improvement_vs_cload.png : Task 01 (Direct 22R) vs Task 02 (OPA828 Buffer Direct)
     vs 49.9R Coax across G10, G100, G1000_Ref, G1000_WithU4 (PM, Peaking, OS%).
  2. task02_ac_step_and_overload.png : Baseline AC, Direct vs Coax R_load gain error,
     G10 1000 pF step ringing elimination (18.5% -> 1.40%), and Saturation Overload Recovery waveforms.
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
T01_TAB = os.path.join(ROOT, "verification", "results", "tables", "task01_reconciliation")
T02_TAB = os.path.join(ROOT, "verification", "results", "tables", "task02")
T01_SIM = os.path.join(ROOT, "verification", "_sim_work", "task01")
T02_SIM = os.path.join(ROOT, "verification", "_sim_work", "task02", "matrix")
PLT_DIR = os.path.join(ROOT, "verification", "results", "plots", "task02")
os.makedirs(PLT_DIR, exist_ok=True)

plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10,
    "legend.fontsize": 8, "figure.dpi": 150, "axes.grid": True, "grid.alpha": 0.3,
})


def plot_margins_and_candidates():
    df_t01 = pd.read_csv(os.path.join(T01_TAB, "phase14_cload_sweep.csv"))
    df_t02 = pd.read_csv(os.path.join(T02_TAB, "task02_cload_sweep.csv"))

    fig, axes = plt.subplots(1, 3, figsize=(15.8, 4.9), constrained_layout=True)

    # Panel 1: PM vs Cload (Task 01 Direct 22R vs Task 02 Direct vs G1000_Ref & G1000_WithU4)
    series = [
        (df_t01[(df_t01["Mode"] == "G10") & (df_t01["Config"] == "22R_InLoop_Alone")], "PM_deg", "#d62728", "o--", "G10 Task01 (22R alone)"),
        (df_t02[(df_t02["Mode"] == "G10") & (df_t02["Config"] == "Direct_VOUT")], "PM_Eff_deg", "#d62728", "s-", "G10 Task02 (U4 OPA828 Direct)"),
        (df_t01[(df_t01["Mode"] == "G100") & (df_t01["Config"] == "22R_InLoop_Alone")], "PM_deg", "#1f77b4", "o--", "G100 Task01 (22R alone)"),
        (df_t02[(df_t02["Mode"] == "G100") & (df_t02["Config"] == "Direct_VOUT")], "PM_Eff_deg", "#1f77b4", "s-", "G100 Task02 (U4 OPA828 Direct)"),
        (df_t02[(df_t02["Mode"] == "G1000_Ref") & (df_t02["Config"] == "Direct_VOUT")], "PM_Eff_deg", "#2ca02c", "^-", "G1000 Ref (Task01 22R)"),
        (df_t02[(df_t02["Mode"] == "G1000_WithU4") & (df_t02["Config"] == "Direct_VOUT")], "PM_Eff_deg", "#9467bd", "d:", "G1000 + U4 OPA828 inline"),
    ]
    for sub, col, c, fmt, lbl in series:
        sub = sub.sort_values("Cload_pF")
        axes[0].semilogx(sub["Cload_pF"], sub[col], fmt, color=c, lw=1.8, ms=5, label=lbl)
    axes[0].axhline(60.0, color="k", ls="-.", lw=1.1, label="60 deg nominal target")
    axes[0].axhline(45.0, color="k", ls=":", lw=1.2, label="45 deg min floor")
    axes[0].set_title("Effective Phase Margin vs C_load (Zero 49.9R Loss)")
    axes[0].set_xlabel("C_load (pF)")
    axes[0].set_ylabel("Effective Loop PM (deg)")
    axes[0].set_ylim(0, 105)
    axes[0].legend(fontsize=7.3, loc="lower left")

    # Panel 2: Closed-Loop AC Peaking
    for sub, _, c, fmt, lbl in series[:5]:
        sub = sub.sort_values("Cload_pF")
        axes[1].semilogx(sub["Cload_pF"], sub["AC_Peak_dB"], fmt, color=c, lw=1.8, ms=5, label=lbl)
    axes[1].axhline(1.0, color="k", ls=":", lw=1.1, label="+1.0 dB limit")
    axes[1].set_title("Closed-Loop AC Peaking vs C_load")
    axes[1].set_xlabel("C_load (pF)")
    axes[1].set_ylabel("AC Peaking (dB)")
    axes[1].set_ylim(-0.3, 6.8)
    axes[1].legend(fontsize=7.5, loc="upper left")

    # Panel 3: Step Overshoot (%)
    for sub, _, c, fmt, lbl in series[:5]:
        sub = sub.sort_values("Cload_pF")
        axes[2].semilogx(sub["Cload_pF"], sub["Step_OS_pct"], fmt, color=c, lw=1.8, ms=5, label=lbl)
    axes[2].axhline(5.0, color="k", ls=":", lw=1.1, label="5% OS ref")
    axes[2].set_title("Step Overshoot (%) vs C_load (tr = 5 ns)")
    axes[2].set_xlabel("C_load (pF)")
    axes[2].set_ylabel("Overshoot (%)")
    axes[2].set_ylim(-0.5, 20.5)
    axes[2].legend(fontsize=7.5, loc="upper left")

    fig.suptitle("Phase 14 Task 02 Stability Optimization: Task 01 (22R Alone) vs Task 02 (OPA828 Dual-FB Buffer Direct VOUT)", fontweight="bold")
    out1 = os.path.join(PLT_DIR, "task02_margin_improvement_vs_cload.png")
    fig.savefig(out1)
    plt.close(fig)
    print("Saved", out1)


def plot_ac_step_rload_and_overload():
    df_r = pd.read_csv(os.path.join(T02_TAB, "task02_rload_sweep.csv"))
    fig, axes = plt.subplots(2, 2, figsize=(13.6, 9.2), constrained_layout=True)

    # Top-Left: Baseline Normalized AC (2k || 50 pF, Direct VOUT) across all 4 modes
    specs = [
        ("G10", 10.0, "#d62728", "-", "G10 Task02 (3.14 MHz / 1.25 MHz +-0.5dB)"),
        ("G100", 100.0, "#1f77b4", "-", "G100 Task02 (2.80 MHz / 1.11 MHz +-0.5dB)"),
        ("G1000_Ref", 1000.0, "#2ca02c", "-", "G1000 Ref (817 kHz / 289 kHz +-0.5dB)"),
        ("G1000_WithU4", 1000.0, "#9467bd", "--", "G1000 + U4 inline (817 kHz / 289 kHz)"),
    ]
    for m, g, col, ls, lbl in specs:
        da = np.loadtxt(os.path.join(T02_SIM, m, "ac_cl_dir_50.dat"))
        mdb = 20.0 * np.log10(np.abs(da[:, 1] + 1j * da[:, 2]) / g)
        axes[0, 0].semilogx(da[:, 0] / 1e3, mdb, ls=ls, color=col, lw=2.0, label=lbl)
    axes[0, 0].axhline(-3.0, color="k", ls=":", lw=1.0, label="-3 dB")
    axes[0, 0].axhline(-0.5, color="gray", ls="--", lw=1.0, label="-0.5 dB")
    axes[0, 0].set_title("Baseline Normalized AC Response (Direct VOUT, 2 kOhm || 50 pF)")
    axes[0, 0].set_xlabel("Frequency (kHz)")
    axes[0, 0].set_ylabel("Normalized Gain (dB)")
    axes[0, 0].set_xlim(1, 30000)
    axes[0, 0].set_ylim(-25, 3)
    axes[0, 0].legend(loc="lower left", fontsize=8)

    # Top-Right: G10 1000 pF Step Ringing Eliminated (Task 01 vs Task 02 Direct)
    t_01 = np.loadtxt(os.path.join(T01_SIM, "G10", "tr_cl1_1000.dat"))
    t_02_50 = np.loadtxt(os.path.join(T02_SIM, "G10", "tr_cl_dir_50.dat"))
    t_02_1k = np.loadtxt(os.path.join(T02_SIM, "G10", "tr_cl_dir_1000.dat"))
    t_02_cx = np.loadtxt(os.path.join(T02_SIM, "G10", "tr_cl_cx_1000.dat"))
    axes[0, 1].plot(t_01[:, 0] * 1e9, t_01[:, 1] * 1e3, color="#d62728", ls="--", lw=1.8, label="Task01 22R @ 1000 pF (18.48% OS, PM=16.4 deg)")
    axes[0, 1].plot(t_02_50[:, 0] * 1e9, t_02_50[:, 1] * 1e3, color="#555555", lw=1.8, label="Task02 Direct @ 50 pF (0.00% OS, PM=64.3 deg)")
    axes[0, 1].plot(t_02_1k[:, 0] * 1e9, t_02_1k[:, 1] * 1e3, color="#1f77b4", lw=2.2, label="Task02 Direct @ 1000 pF (1.40% OS, PM=64.3 deg)")
    axes[0, 1].plot(t_02_cx[:, 0] * 1e9, t_02_cx[:, 3] * 1e3, color="#2ca02c", lw=1.8, ls=":", label="Task02 +49.9R Coax @ 1000 pF VOUT_COAX (97.56 mV)")
    axes[0, 1].set_title("G10 Step Response @ C_load = 1000 pF: Ringing Eliminated")
    axes[0, 1].set_xlabel("Time (ns)")
    axes[0, 1].set_ylabel("Output Voltage (mV)")
    axes[0, 1].set_xlim(150, 1000)
    axes[0, 1].set_ylim(-5, 125)
    axes[0, 1].legend(loc="lower right", fontsize=8)

    # Bottom-Left: R_load Gain Error (Direct VOUT vs +49.9R Coax)
    g10_d = df_r[(df_r["Mode"] == "G10") & (df_r["Config"] == "Direct_VOUT")].sort_values("Rload_Ohm")
    g10_ca = df_r[(df_r["Mode"] == "G10") & (df_r["Config"] == "Coax_49R9") & (df_r["Node"] == "VOUT_AFE")].sort_values("Rload_Ohm")
    g10_cc = df_r[(df_r["Mode"] == "G10") & (df_r["Config"] == "Coax_49R9") & (df_r["Node"] == "VOUT_COAX")].sort_values("Rload_Ohm")
    axes[1, 0].semilogx(g10_d["Rload_Ohm"], g10_d["Gain_Err_pct"], "o-", color="#1f77b4", lw=2.2, ms=6, label="Task02 Direct VOUT (0.0056% error @ 600R-100kR)")
    axes[1, 0].semilogx(g10_ca["Rload_Ohm"], g10_ca["Gain_Err_pct"], "s--", color="#2ca02c", lw=1.8, ms=5, label="Task02 +49.9R @ VOUT_AFE (pre-49.9R)")
    axes[1, 0].semilogx(g10_cc["Rload_Ohm"], g10_cc["Gain_Err_pct"], "^-", color="#d62728", lw=2.2, ms=6, label="Task02 +49.9R @ VOUT_COAX (post-49.9R divider)")
    for _, row in g10_cc.iterrows():
        axes[1, 0].annotate(f"{row['Gain_Err_pct']:.2f}%", (row["Rload_Ohm"], row["Gain_Err_pct"]),
                            textcoords="offset points", xytext=(0, -13), ha="center", fontsize=8, color="#d62728")
    axes[1, 0].axhline(0.0, color="k", ls=":", lw=1.0)
    axes[1, 0].set_title("Load-Dependent Gain Error (G10): Direct VOUT vs 49.9R Coax")
    axes[1, 0].set_xlabel("Load Resistance R_load (Ohm)")
    axes[1, 0].set_ylabel("DC Gain Error (%)")
    axes[1, 0].set_ylim(-55, 6)
    axes[1, 0].legend(loc="lower right", fontsize=8)

    # Bottom-Right: Saturation Overload Recovery Waveforms
    for m, col, lbl in [
        ("G10", "#d62728", "G10 (1.25V 125x -> 8.86V OPA828 ICMR clip, rec 3.2us)"),
        ("G100", "#1f77b4", "G100 (125mV 125x -> 8.90V clip, rec 1.2us)"),
        ("G1000_Ref", "#2ca02c", "G1000 Ref (12mV 120x -> 11.61V OPA211 clip, rec 1.8us)"),
    ]:
        do = np.loadtxt(os.path.join(T02_SIM, m, "ol.dat"))
        axes[1, 1].plot(do[:, 0] * 1e6, do[:, 1], color=col, lw=1.8, label=lbl)
    axes[1, 1].set_title("120x-125x Overload Clipping & Recovery Waveforms (VOUT)")
    axes[1, 1].set_xlabel("Time (us)")
    axes[1, 1].set_ylabel("VOUT (V)")
    axes[1, 1].set_xlim(0, 7)
    axes[1, 1].set_ylim(-1, 12.8)
    axes[1, 1].legend(loc="upper right", fontsize=8)

    fig.suptitle("Phase 14 Task 02 AC, Step, Load Regulation & Overload Recovery Verification", fontweight="bold")
    out2 = os.path.join(PLT_DIR, "task02_ac_step_and_overload.png")
    fig.savefig(out2)
    plt.close(fig)
    print("Saved", out2)


if __name__ == "__main__":
    plot_margins_and_candidates()
    plot_ac_step_rload_and_overload()
