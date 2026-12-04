"""
Generate 12 high-resolution (300 DPI) textbook-grade figures for the
AFE-PRD-001 Complete Engineering Learning Guide.
Every numerical value matches verified Phase 11-14 CSVs/netlists;
conceptual diagrams are explicitly labeled CONCEPTUAL.
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT_DIR = os.path.join(ROOT, "documentation", "learning_guide", "figures")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.titlesize": 9.8,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.5,
    "figure.dpi": 300,
    "savefig.dpi": 300,
})

NAVY = "#1B365D"
BLUE = "#2B6CB0"
TEAL = "#0D9488"
RED = "#C53030"
AMBER = "#B7791F"
GREEN = "#276749"
SLATE = "#4A5568"
LGRAY = "#EDF2F7"


def box(ax, x, y, w, h, text, fc="#FFFFFF", ec=NAVY, lw=1.2, fs=7.3, bold=False, tc="#1A202C", ls="-"):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.05",
                       facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=4)
    ax.add_patch(p)
    if text:
        ax.text(x + w/2, y + h/2, text, ha="center", va="center", fontsize=fs,
                fontweight="bold" if bold else "normal", color=tc, zorder=5)
    return p


def opamp(ax, cx, cy, w=0.95, h=0.72, label="U", flip_inputs=False, fc="#EBF8FF", ec=NAVY):
    """Draw cleanly proportioned op-amp triangle centered at (cx, cy).
    Returns (top_in_pt, bot_in_pt, out_pt).
    If flip_inputs=False: top='+', bot='-'. If True: top='-', bot='+'."""
    xl = cx - w/2
    xr = cx + w/2
    pts = [(xl, cy - h), (xl, cy + h), (xr, cy)]
    poly = Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, linewidth=1.4, zorder=4)
    ax.add_patch(poly)
    ax.text(cx - w*0.03, cy, label, ha="center", va="center", fontsize=7.2, fontweight="bold", color=NAVY, zorder=5)
    top_s, bot_s = ("-", "+") if flip_inputs else ("+", "-")
    yt = cy + h * 0.45
    yb = cy - h * 0.45
    ax.text(xl + 0.11, yt, top_s, ha="center", va="center", fontsize=8.5, fontweight="bold", color=ec, zorder=5)
    ax.text(xl + 0.11, yb, bot_s, ha="center", va="center", fontsize=9.2, fontweight="bold", color=ec, zorder=5)
    return (xl, yt), (xl, yb), (xr, cy)


def save_fig(fig, name):
    p = os.path.join(OUT_DIR, name)
    fig.savefig(p, bbox_inches="tight", pad_inches=0.14, facecolor="white")
    plt.close(fig)
    print("Saved", p)


def make_fig01():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.2))
    fig.subplots_adjust(wspace=0.22)
    for ax in (ax1, ax2):
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 6.2)
        ax.axis("off")

    ax1.set_title("A. High Input Impedance Prevents Source Loading (CONCEPTUAL)", pad=8, color=NAVY, fontsize=9.2)
    box(ax1, 0.2, 1.0, 3.8, 4.4, "", fc="#FFFBEB", ec=AMBER, lw=1.1, ls="--")
    ax1.text(2.1, 5.05, "Signal Source (Sensor)", ha="center", fontsize=8.2, fontweight="bold", color=AMBER, zorder=5)
    ax1.add_patch(patches.Circle((1.1, 3.1), 0.52, fc="white", ec=NAVY, lw=1.3, zorder=5))
    ax1.text(1.1, 3.1, "$V_s$\n10 mV", ha="center", va="center", fontsize=7.2, fontweight="bold", zorder=6)
    ax1.plot([1.1, 1.1], [1.45, 2.58], color=NAVY, lw=1.4, zorder=2)
    ax1.plot([1.1, 1.1, 2.0], [3.62, 4.25, 4.25], color=NAVY, lw=1.4, zorder=2)
    box(ax1, 2.0, 3.92, 1.5, 0.65, "$R_s = 100\\,\\Omega$", fc="#FEEBC8", ec=AMBER, fs=7.2, bold=True)
    ax1.plot([3.5, 6.6], [4.25, 4.25], color=NAVY, lw=1.5, zorder=2)
    ax1.plot([1.1, 6.6], [1.45, 1.45], color=NAVY, lw=1.5, zorder=2)

    box(ax1, 5.3, 1.0, 4.5, 4.4, "", fc="#EBF8FF", ec=BLUE, lw=1.1)
    ax1.text(7.55, 5.05, "Measurement Instrument (AFE)", ha="center", fontsize=8.2, fontweight="bold", color=BLUE, zorder=5)
    box(ax1, 5.9, 2.55, 1.5, 1.1, "$Z_{in}$\n(DC: 1 G$\\Omega$)", fc="white", ec=BLUE, fs=7.2, bold=True)
    ax1.plot([6.65, 6.65], [3.65, 4.25], color=NAVY, lw=1.4, zorder=2)
    ax1.plot([6.65, 6.65], [1.45, 2.55], color=NAVY, lw=1.4, zorder=2)
    ax1.annotate("", xy=(4.95, 4.15), xytext=(4.95, 1.55), arrowprops=dict(arrowstyle="<->", color=RED, lw=1.3))
    ax1.text(4.45, 2.85, "$V_{meas}$", color=RED, fontsize=8.0, fontweight="bold", ha="center")
    box(ax1, 5.15, 0.12, 4.75, 1.05,
        "$V_{meas} = V_s \\cdot Z_{in} / (Z_{in} + R_s)$\n"
        "If $Z_{in} = 200\\,\\Omega$: -33.3% error! | If $Z_{in} = 45\\,\\mathrm{M}\\Omega$: -0.0002% error",
        fc="white", ec=BLUE, lw=0.9, fs=6.4, bold=True)

    ax2.set_title("B. Differential Signal on Large Common-Mode (CONCEPTUAL)", pad=8, color=NAVY, fontsize=9.2)
    t = np.linspace(0, 2*np.pi, 300)
    v_cm = 1.8 * np.sin(t) + 2.6
    v_dm = 0.25 * np.sin(6*t)
    ax_plot = fig.add_axes([0.55, 0.20, 0.40, 0.56])
    ax_plot.plot(t, v_cm + v_dm/2, color=BLUE, lw=1.8, label="$V_+ = V_{CM} + V_d/2$")
    ax_plot.plot(t, v_cm - v_dm/2, color=TEAL, lw=1.5, ls="--", label="$V_- = V_{CM} - V_d/2$")
    ax_plot.plot(t, v_cm, color=SLATE, lw=0.9, ls=":", label="$V_{CM} = \\pm 0.5\\,\\mathrm{V}$ interference")
    ax_plot.set_xticks([])
    ax_plot.set_yticks([])
    ax_plot.set_xlabel("Time", fontsize=8)
    ax_plot.set_ylabel("Terminal Voltage [V]", fontsize=8)
    ax_plot.set_ylim(0.2, 5.8)
    ax_plot.legend(loc="lower left", fontsize=7.0, framealpha=0.94)
    ax_plot.text(3.14, 5.55,
                 "Goal: Measure $V_d = 100\\,\\mu\\mathrm{V}_{pk}$ inside $V_{CM} = 0.5\\,\\mathrm{V}$ ($5000\\times$ larger)\n"
                 "CMRR >= 100 dB ($10^5$) suppresses CM feedthrough < 5 uV RTI",
                 ha="center", va="top", fontsize=6.9, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.25", fc="#FFF5F5", ec=RED, lw=0.8))
    save_fig(fig, "fig01_measurement_loading_cm.png")


def make_fig02():
    fig, ax = plt.subplots(figsize=(11.2, 5.2))
    ax.set_xlim(0, 12.6)
    ax.set_ylim(0, 6.4)
    ax.axis("off")
    ax.set_title("First-Principles Three-Op-Amp Instrumentation Amplifier (CONCEPTUAL)", pad=10, color=NAVY)

    t1, b1, o1 = opamp(ax, 3.0, 4.65, w=1.05, h=0.68, label="$U_1$", flip_inputs=False)
    t2, b2, o2 = opamp(ax, 3.0, 2.05, w=1.05, h=0.68, label="$U_2$", flip_inputs=True)
    t3, b3, o3 = opamp(ax, 9.7, 3.35, w=1.10, h=0.74, label="$U_3$", flip_inputs=True)

    # Inputs (non-inverting pins: t1 for U1, b2 for U2)
    ax.plot([0.7, t1[0]], [t1[1], t1[1]], color=BLUE, lw=1.7, zorder=2)
    ax.plot([0.7, b2[0]], [b2[1], b2[1]], color=TEAL, lw=1.7, zorder=2)
    ax.text(0.35, t1[1], "$V_{in+}$", fontweight="bold", fontsize=9, va="center", color=BLUE)
    ax.text(0.35, b2[1], "$V_{in-}$", fontweight="bold", fontsize=9, va="center", color=TEAL)

    # Feedback & RG ladder cleanly to the right of U1/U2 outputs
    x_fb = 5.15
    # Connect o1 -> x_fb, o2 -> x_fb
    ax.plot([o1[0], x_fb], [o1[1], o1[1]], color=NAVY, lw=1.6, zorder=2)
    ax.plot([o2[0], x_fb], [o2[1], o2[1]], color=NAVY, lw=1.6, zorder=2)
    ax.plot([x_fb, x_fb], [o2[1], o1[1]], color=NAVY, lw=1.5, zorder=2)
    # Tap from b1 (U1 '-') down/right cleanly around U1 bottom without touching U2
    ax.plot([b1[0], 1.95, 1.95, x_fb], [b1[1], b1[1], 3.92, 3.92], color=NAVY, lw=1.3, zorder=2)
    # Tap from t2 (U2 '-') up/right cleanly around U2 top
    ax.plot([t2[0], 1.95, 1.95, x_fb], [t2[1], t2[1], 2.78, 2.78], color=NAVY, lw=1.3, zorder=2)

    box(ax, x_fb-0.50, 4.08, 1.00, 0.42, "$R_{1a}=R$", fc=LGRAY, ec=NAVY, fs=7.3, bold=True)
    box(ax, x_fb-0.46, 3.05, 0.92, 0.56, "$R_G$", fc="#FEFCBF", ec=AMBER, fs=8.0, bold=True)
    box(ax, x_fb-0.50, 2.20, 1.00, 0.42, "$R_{1b}=R$", fc=LGRAY, ec=NAVY, fs=7.3, bold=True)
    ax.annotate("", xy=(5.95, 2.85), xytext=(5.95, 3.80), arrowprops=dict(arrowstyle="<-", color=RED, lw=1.4))
    ax.text(6.15, 3.32, "$I_G = \\frac{V_{in+}-V_{in-}}{R_G}$", fontsize=8.0, color=RED, fontweight="bold", va="center")

    # Stage 1 -> Stage 2 Diff Amp
    # Route Vo1 -> b3 (bottom '+' pin of U3), Vo2 -> t3 (top '-' pin of U3) cleanly
    ax.plot([x_fb, 7.35, 7.35, t3[0]], [o2[1], o2[1], t3[1], t3[1]], color=TEAL, lw=1.5, zorder=2)
    ax.plot([x_fb, 7.65, 7.65, b3[0]], [o1[1], o1[1], b3[1], b3[1]], color=BLUE, lw=1.5, zorder=2)
    ax.text(6.45, 4.82, "$V_{o1} = V_{CM} + \\frac{A_1}{2} V_d$", fontsize=7.8, color=BLUE, fontweight="bold")
    ax.text(6.45, 1.82, "$V_{o2} = V_{CM} - \\frac{A_1}{2} V_d$", fontsize=7.8, color=TEAL, fontweight="bold")

    box(ax, 7.95, t3[1]-0.20, 0.92, 0.40, "$R_{IN1}$", fc=LGRAY, ec=NAVY, fs=7.3, bold=True)
    box(ax, 7.95, b3[1]-0.20, 0.92, 0.40, "$R_{IN2}$", fc=LGRAY, ec=NAVY, fs=7.3, bold=True)

    # Rf1 around U3 top (-) to output
    ax.plot([9.0, 9.0, 11.2, 11.2], [t3[1], 4.85, 4.85, o3[1]], color=NAVY, lw=1.4, zorder=2)
    box(ax, 9.55, 4.65, 1.05, 0.40, "$R_{F1}$", fc=LGRAY, ec=NAVY, fs=7.3, bold=True)
    # Rf2 from U3 (+) to VREF
    ax.plot([9.0, 9.0, 9.75], [b3[1], 1.65, 1.65], color=NAVY, lw=1.4, zorder=2)
    box(ax, 8.52, 2.00, 0.96, 0.40, "$R_{F2}$", fc=LGRAY, ec=NAVY, fs=7.3, bold=True)
    ax.text(9.88, 1.65, "$V_{REF}$ (Cal Null)", fontsize=8.2, fontweight="bold", va="center", color=RED)

    # Output
    ax.plot([o3[0], 11.9], [o3[1], o3[1]], color=NAVY, lw=1.7, zorder=2)
    ax.text(12.0, o3[1], "$V_{out}$", fontweight="bold", fontsize=9.2, va="center", color=NAVY)

    box(ax, 0.4, 0.25, 11.8, 0.90,
        "Stage 1 (Diff Gain, Unity CM):  $A_1 = 1 + \\frac{2R}{R_G}$    |    "
        "Stage 2 (CM-Rejecting Diff Amp):  $A_2 = \\frac{R_F}{R_{IN}}$    |    "
        "Output:  $V_{out} = A_1 A_2 (V_{in+} - V_{in-}) + V_{REF}$",
        fc=LGRAY, ec=NAVY, lw=1.0, fs=7.8, bold=True)
    save_fig(fig, "fig02_three_opamp_ina_core.png")


def make_fig03():
    fig, ax = plt.subplots(figsize=(12.6, 7.6))
    ax.set_xlim(0, 15.6)
    ax.set_ylim(0, 8.8)
    ax.axis("off")
    ax.set_title("Final Frozen Architecture (Option B) — Complete Signal Path, Guard, Buffer, Cal & Split Rails",
                 pad=10, color=NAVY, fontsize=10.5)

    # Zone frames
    ax.add_patch(FancyBboxPatch((0.2, 2.75), 2.6, 5.45, boxstyle="round,pad=0.04", fc="#F7FAFC", ec=SLATE, ls="--", lw=0.9, zorder=1))
    ax.text(1.5, 8.0, "Zone 1: Input / RFI / Prot", ha="center", fontsize=7.6, fontweight="bold", color=SLATE)

    ax.add_patch(FancyBboxPatch((3.0, 2.75), 4.0, 5.45, boxstyle="round,pad=0.04", fc="#EBF8FF", ec=BLUE, ls="--", lw=0.9, zorder=1))
    ax.text(5.0, 8.0, "Zone 2-3: Stage-1 INA + Kelvin Switch", ha="center", fontsize=7.6, fontweight="bold", color=BLUE)

    ax.add_patch(FancyBboxPatch((7.2, 3.85), 3.4, 4.35, boxstyle="round,pad=0.04", fc="#F0FFF4", ec=GREEN, ls="--", lw=0.9, zorder=1))
    ax.text(8.9, 8.0, "Zone 4: Stage-2 Diff Amp (Local FB)", ha="center", fontsize=7.6, fontweight="bold", color=GREEN)

    ax.add_patch(FancyBboxPatch((10.8, 3.85), 4.6, 4.35, boxstyle="round,pad=0.04", fc="#FFF5F5", ec=RED, ls="--", lw=0.9, zorder=1))
    ax.text(13.1, 8.0, "Zone 9: Stage-3 U4 Buffer (Option B)", ha="center", fontsize=7.6, fontweight="bold", color=RED)

    ax.add_patch(FancyBboxPatch((0.2, 0.25), 6.8, 2.2, boxstyle="round,pad=0.04", fc="#E6FFFA", ec=TEAL, ls="--", lw=0.9, zorder=1))
    ax.text(3.6, 2.25, "Zone 7: Active Common-Mode Guard", ha="center", fontsize=7.6, fontweight="bold", color=TEAL)

    ax.add_patch(FancyBboxPatch((7.2, 0.25), 8.2, 3.3, boxstyle="round,pad=0.04", fc="#FFFBEB", ec=AMBER, ls="--", lw=0.9, zorder=1))
    ax.text(11.3, 3.35, "Zones 5-6 & 10: Bipolar Cal (AD5542A + REF_BUF ECO) & Split Rails (±14.5 V / +5.0 V)",
            ha="center", fontsize=7.2, fontweight="bold", color=AMBER)

    # Zone 1
    box(ax, 0.35, 6.75, 2.3, 0.95, "Triax INP / INN\n$R_p=10\\,\\Omega$ | $R_{bias}=1\\,\\mathrm{G}\\Omega$\nPRTR + BAV ($C_{esd}=1.5$ pF)", fc="white", ec=NAVY, fs=6.7)
    box(ax, 0.35, 5.45, 2.3, 1.00, "RFI Filter & Switch\n$C_{diff\\_f}=22$ pF (1% C0G)\n$C_{tmux}=2.5$ pF (Zero cal)", fc="white", ec=NAVY, fs=6.7)
    box(ax, 0.35, 3.45, 2.3, 1.45, "Triax Shield Model\n$C_{sh\\_p,n}=50$ pF $\\to$ SHLD\n(Guard bootstrapped:\n44.65 M$\\Omega$ @ 1 kHz CM)", fc="#E6FFFA", ec=TEAL, fs=6.7)

    # Zone 2-3
    t1, b1, o1 = opamp(ax, 3.75, 6.9, w=0.88, h=0.52, label="U1\n211")
    t2, b2, o2 = opamp(ax, 3.75, 4.45, w=0.88, h=0.52, label="U2\n211", flip_inputs=True)
    ax.plot([2.65, t1[0]], [7.13, t1[1]], color=NAVY, lw=1.4, zorder=2)
    ax.plot([2.65, b2[0]], [4.22, b2[1]], color=NAVY, lw=1.4, zorder=2)
    box(ax, 4.7, 3.15, 2.15, 4.45,
        "Kelvin Feedback Ladder\n"
        "$R_{1a}=499\\,\\Omega$ (0.01%)\n"
        "$R_{tap1}=21.0105\\,\\Omega$\n"
        "$R_{G3}=10.5053\\,\\Omega$\n"
        "$R_{tap2}=21.0105\\,\\Omega$\n"
        "$R_{1b}=499\\,\\Omega$ (0.01%)\n\n"
        "SIL05 (80 m$\\Omega$) on INV1/2\n"
        "$G_1=20$ (M1/M2), $100$ (M3)",
        fc="white", ec=BLUE, fs=6.6)
    ax.plot([o1[0], 4.7], [o1[1], o1[1]], color=NAVY, lw=1.4, zorder=2)
    ax.plot([o2[0], 4.7], [o2[1], o2[1]], color=NAVY, lw=1.4, zorder=2)
    ax.text(4.36, 7.12, "VO1", fontsize=6.5, fontweight="bold", color=BLUE)
    ax.text(4.36, 4.66, "VO2", fontsize=6.5, fontweight="bold", color=BLUE)

    # Zone 4
    box(ax, 7.35, 6.1, 1.75, 1.55,
        "Diff Stage Resistors\nG10: 2k:1k ($G_2=0.5$)\nG100: 1k:5k ($G_2=5$)\nG1000: 500:5k ($G_2=10$)\nLT5400-6 / 0.005% Foil",
        fc="white", ec=GREEN, fs=6.3)
    t3, b3, o3 = opamp(ax, 9.85, 6.0, w=0.88, h=0.52, label="U3\n211", flip_inputs=True)
    ax.plot([6.85, 7.35], [6.9, 6.9], color=NAVY, lw=1.3, zorder=2)
    ax.plot([6.85, 7.35], [4.45, 6.4], color=NAVY, lw=1.3, zorder=2)
    ax.plot([9.1, t3[0]], [6.5, t3[1]], color=NAVY, lw=1.3, zorder=2)
    ax.plot([9.1, b3[0]], [6.2, b3[1]], color=NAVY, lw=1.3, zorder=2)
    box(ax, 7.55, 4.05, 2.8, 1.15,
        "Local HF+DC Feedback\n$C_{f1}=C_{f2}=18$ pF (G10)\n$4.7$ pF (G100, G1000)\n$R_{f1}$ returns to U3_OUT",
        fc="white", ec=GREEN, fs=6.5)

    # Zone 9
    ax.plot([o3[0], 11.0], [o3[1], o3[1]], color=NAVY, lw=1.5, zorder=2)
    ax.text(10.52, 6.18, "U3_OUT", fontsize=6.6, fontweight="bold", color=GREEN)
    box(ax, 11.0, 5.4, 1.35, 1.2, "Pole-Zero Pre\n$R_{u4\\_pre}=1.5\\,\\mathrm{k}\\Omega$\n$C_{u4\\_pre}=22$ pF\n($\\tau=33$ ns)", fc="white", ec=RED, fs=6.4)
    t4, b4, o4 = opamp(ax, 13.0, 6.0, w=0.88, h=0.52, label="U4\n828", flip_inputs=True)
    ax.plot([12.35, b4[0]], [5.77, b4[1]], color=NAVY, lw=1.3, zorder=2)
    box(ax, 11.65, 6.85, 2.65, 0.90, "Dual-Feedback ($\\tau=33$ ns)\n$C_{u4\\_fb}=22$ pF (U4_OUT$\\to$INN)\n$R_{u4\\_fb}=1.5\\,\\mathrm{k}\\Omega$ (VOUT$\\to$INN)", fc="white", ec=RED, fs=6.3)
    box(ax, 12.15, 4.15, 1.15, 0.72, "$R_{out\\_iso}$\n$15\\,\\Omega$", fc="#FED7D7", ec=RED, fs=6.8, bold=True)
    ax.plot([o4[0], 13.8, 13.8, 13.3], [o4[1], o4[1], 4.5, 4.5], color=NAVY, lw=1.5, zorder=2)
    ax.text(14.0, 4.5, "VOUT_AFE\n(10p-1nF\nDirect)", fontsize=6.5, fontweight="bold", color=RED, va="center", ha="left")

    # Zone 7 Guard
    box(ax, 0.45, 0.45, 2.6, 1.55, "$R_{sum1,2}=10\\,\\mathrm{k}\\Omega$ from VO1/VO2\n$C_{gbw}=470$ pF ($f_{-3\\mathrm{dB}}\\approx 69$ kHz)\n$X_{GUARD}$ = OPA211 ($64.4^\\circ$ PM)", fc="white", ec=TEAL, fs=6.6)
    box(ax, 3.45, 0.55, 3.1, 1.35, "Guard Output Isolation\n$R_{gfb}=100\\,\\Omega$, $R_{giso}=47\\,\\Omega \\to$ SHLD\n(Zero bootstrap peaking)", fc="white", ec=TEAL, fs=6.6)
    ax.annotate("", xy=(1.5, 3.45), xytext=(4.8, 1.9), arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.3, ls="--"))

    # Zone 5-6 & 10 Cal & Power
    box(ax, 7.4, 1.80, 3.7, 1.30, "ADR4525B (+2.5 V) $\\to$ OPA189 $\\to$\nAD5542A (16b) $\\to$ 7k:1k ($\\pm 312.5$ mV)\n$10\\,\\mathrm{k}\\Omega / 1\\,\\mu\\mathrm{F}$ WIMA LPF (-36.7 dB)", fc="white", ec=AMBER, fs=6.3)
    box(ax, 11.3, 1.80, 3.9, 1.30, "XU_CAL + Rev 1 CMRR ECO\nOPA189 + 22uF||100nF + 4.7R/1k/47nF\n(or OPA211) $\\to$ REF_BUF (99.8% @ 1M)", fc="#FEFCBF", ec=AMBER, fs=6.3, bold=True)
    ax.annotate("", xy=(9.6, 5.5), xytext=(12.6, 3.1), arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.4, zorder=3))
    ax.text(10.85, 3.60, "REF_BUF", fontsize=6.7, fontweight="bold", color=AMBER)

    box(ax, 7.4, 0.45, 7.8, 1.10,
        "Rev 1 Split Power Architecture:   VCC/VEE = $\\pm 14.5$ V (LT3045 / LT3094, $T_j \\leq 57.3^\\circ$C) for $\\pm 10$ V Swing\n"
        "Isolated +5.0 V LT3045 LDO (AD5542A, ADR4525B, SIL05 Coils)   |   $1\\,\\Omega / 2.2\\,\\mu$F Star PDN Dampers",
        fc="white", ec=NAVY, fs=6.2, bold=True)
    save_fig(fig, "fig03_final_optionB_schematic.png")


def make_fig04():
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 5.2))
    fig.subplots_adjust(hspace=0.32)
    for ax in (ax1, ax2):
        ax.set_xlim(0, 10.5)
        ax.set_ylim(0, 3.1)
        ax.axis("off")

    ax1.set_title("A. Phase 10/11 Defect: Series Reed Switch Inside RG Loop (-0.82% Error & 80.5% 0-50C Yield)", color=RED, pad=6, fontsize=9.4)
    t1, b1, o1 = opamp(ax1, 1.4, 1.5, w=0.85, h=0.52, label="U1")
    box(ax1, 2.4, 1.1, 1.35, 0.8, "$R_{1a}=499\\,\\Omega$", fc=LGRAY, ec=NAVY, fs=7.4)
    box(ax1, 4.15, 1.1, 1.85, 0.8, "$R_{on}=80\\,\\mathrm{m}\\Omega$\n(±30 mΩ, +3500 ppm/C)", fc="#FED7D7", ec=RED, fs=7.0, bold=True)
    box(ax1, 6.4, 1.1, 1.45, 0.8, "$R_{G3}=10.51\\,\\Omega$", fc="#FEFCBF", ec=AMBER, fs=7.3)
    ax1.plot([o1[0], 2.4], [o1[1], 1.5], color=RED, lw=1.6, zorder=2)
    ax1.plot([3.75, 4.15], [1.5, 1.5], color=RED, lw=1.6, zorder=2)
    ax1.plot([6.0, 6.4], [1.5, 1.5], color=RED, lw=1.6, zorder=2)
    ax1.text(8.1, 1.5, "Full $I_G$ signal current\nflows through switch!\n$\\Delta G = -0.82$% (FAIL)",
             va="center", fontsize=7.6, color=RED, fontweight="bold")

    ax2.set_title("B. Phase 12-14 Fix: Kelvin Feedback-Tap Gain Steering (Zero Signal Current in Switch!)", color=GREEN, pad=6, fontsize=9.4)
    t2, b2, o2 = opamp(ax2, 1.4, 1.65, w=0.85, h=0.52, label="U1", flip_inputs=True)
    box(ax2, 2.4, 1.95, 1.30, 0.72, "$R_{1a}=499\\,\\Omega$", fc=LGRAY, ec=NAVY, fs=7.3)
    box(ax2, 4.1, 1.95, 1.50, 0.72, "$R_{tap1}=21.01\\,\\Omega$", fc=LGRAY, ec=NAVY, fs=7.3)
    box(ax2, 6.0, 1.95, 1.50, 0.72, "$R_{G3}=10.51\\,\\Omega$", fc="#FEFCBF", ec=AMBER, fs=7.3)
    ax2.plot([o2[0], 2.4], [2.31, 2.31], color=NAVY, lw=1.6, zorder=2)
    ax2.plot([3.7, 4.1], [2.31, 2.31], color=NAVY, lw=1.6, zorder=2)
    ax2.plot([5.6, 6.0], [2.31, 2.31], color=NAVY, lw=1.6, zorder=2)
    ax2.plot([5.8, 5.8, 4.8], [2.31, 0.85, 0.85], color=GREEN, lw=1.5, zorder=2)
    box(ax2, 2.4, 0.42, 2.4, 0.84, "Kelvin Tap Relay\n$R_{K\\_on}=80\\,\\mathrm{m}\\Omega$ ($I \\approx 50\\,\\mathrm{nA}$)", fc="#C6F6D5", ec=GREEN, fs=7.1, bold=True)
    ax2.plot([2.4, 0.7, 0.7, t2[0]], [0.85, 0.85, t2[1], t2[1]], color=GREEN, lw=1.5, zorder=2)
    ax2.text(7.8, 1.35, "$V_{drop} = 50\\,\\mathrm{nA}\\times 80\\,\\mathrm{m}\\Omega = 4\\,\\mathrm{nV}$\nGain invariant ($0.08\\,\\Omega$ to $2.0\\,\\Omega$)\n100% Post-Cal 0-50C TC yield",
             va="center", fontsize=7.5, color=GREEN, fontweight="bold")
    save_fig(fig, "fig04_kelvin_tap_steering.png")


def make_fig05():
    df = pd.read_csv(os.path.join(ROOT, "results", "tables", "phase14", "task04", "task04_source_resistance_noise.csv"))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.4), gridspec_kw={"width_ratios": [1.05, 1.25]})

    ax1.set_xlim(0, 11.4)
    ax1.set_ylim(0, 6.4)
    ax1.axis("off")
    ax1.set_title("A. Input-Referred Noise Budget (Rs=100 Ω, G10) (SIMULATED)", color=NAVY, pad=8, fontsize=9.2)
    items = [
        ("1. Source Thermal $\\sqrt{4kTR_s}$ (100 Ω)", "1.287 nV/rtHz (22.2% var)", "#FEFCBF", AMBER),
        ("2. Stage-1 U1/U2 OPA211 ($\\sqrt{2}\\times 1.254$)", "1.77 nV/rtHz", "#EBF8FF", BLUE),
        ("3. Stage-1 Ladder $R_{G,eff} + R_1$ + Prot 20 Ω", "1.42 nV/rtHz", LGRAY, SLATE),
        ("4. Stage-2 U3 + Diff Resistors (G2=0.5, ÷20)", "~0.4 nV/rtHz RTI", "#F0FFF4", GREEN),
        ("5. Stage-3 U4 OPA828 + 1.5k/1.5k (8.12 ÷ 10)", "0.811 nV/rtHz RTI", "#FFF5F5", RED),
        ("6. AD5542A/ADR4525B after 10k/1uF (-36.7 dB)", "0.52 nV/rtHz RTI", "#E6FFFA", TEAL),
    ]
    y = 5.25
    for lbl, val, fc, ec in items:
        box(ax1, 0.10, y, 7.05, 0.72, lbl, fc=fc, ec=ec, fs=6.6, bold=True)
        ax1.text(7.35, y + 0.36, val, va="center", fontsize=6.7, fontweight="bold", color=ec)
        y -= 0.85
    box(ax1, 0.10, 0.05, 11.1, 0.65,
        "Quadrature Sum:  G10 = 2.732 nV/rtHz   |   G100 = 2.464 nV/rtHz   |   G1000 = 2.299 nV/rtHz",
        fc=LGRAY, ec=NAVY, fs=6.6, bold=True)

    rs = np.maximum(df["Rs_Total_Ohm"].values, 1.0)
    ax2.loglog(rs, df["SPICE_G10_Total_nV"].values, "o-", color=NAVY, lw=2.2, label="SPICE Total G10 $e_{n,RTI}$")
    ax2.loglog(rs, np.maximum(df["Source_Thermal_300K_nV"].values, 0.05), "s--", color=AMBER, lw=1.7, label="Source Thermal $\\sqrt{4kTR_s}$ (300 K)")
    ax2.loglog(rs, np.maximum(df["Amp_CurrentNoise_inRs_nV"].values, 0.05), "^:", color=RED, lw=1.7, label="OPA211 $i_n \\cdot (R_s/2)\\sqrt{2}$")
    ax2.axhline(df["Amp_en0_RTI_nV"].iloc[0], color=BLUE, ls="-.", lw=1.4, label="Amp $e_{n,0}$ ($R_s=0$: 2.405 nV)")
    ax2.axhline(5.0, color=GREEN, ls="--", lw=1.3, label="PRD Target Ceiling (5.0 nV/rtHz)")
    ax2.axvline(100, color=TEAL, ls=":", lw=1.2)
    ax2.annotate("100 Ω: 2.73 nV\n(22.2% source)", xy=(100, 2.732), xytext=(14, 7.2),
                 arrowprops=dict(arrowstyle="->", color=TEAL), fontsize=7.3, fontweight="bold", color=TEAL)
    ax2.annotate("10 kΩ: 17.93 nV\n(12.87 nV Src Floor!)", xy=(10000, 17.933), xytext=(800, 45),
                 arrowprops=dict(arrowstyle="->", color=RED), fontsize=7.3, fontweight="bold", color=RED)
    ax2.set_xlim(1, 1.5e5)
    ax2.set_ylim(0.2, 200)
    ax2.grid(True, which="both", alpha=0.28)
    ax2.set_xlabel("Total Balanced Differential Source Resistance $R_s$ [$\\Omega$]")
    ax2.set_ylabel("Input-Referred Noise @ 1 kHz [nV/$\\sqrt{\\mathrm{Hz}}$]")
    ax2.set_title("B. Noise Scaling vs Rs (SIMULATED + Analytic Task 04)", color=NAVY, pad=8, fontsize=9.2)
    ax2.legend(loc="lower right", fontsize=6.9, framealpha=0.94)
    save_fig(fig, "fig05_noise_model_and_rs.png")


def make_fig06():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.1))
    fig.subplots_adjust(wspace=0.24)
    f = np.logspace(0, 8, 500)
    aol = 10**(119.23/20.0) / np.sqrt(1 + (f/53.0)**2)
    ax1.semilogx(f, 20*np.log10(aol), color=NAVY, lw=2.2, label="OPA211 $A_{ol}(f)$ (~119 dB DC, 48.6 MHz UGF)")
    for g, c, nm in [(10, BLUE, "G10 (20 dB)  $BW_{-3dB}=3.14$ MHz"),
                     (100, TEAL, "G100 (40 dB) $BW_{-3dB}=2.80$ MHz"),
                     (1000, RED, "G1000 (60 dB) $BW_{-3dB}=817$ kHz")]:
        ax1.axhline(20*np.log10(g), color=c, ls="--", lw=1.4, label=nm)
    ax1.fill_between(f, 0, 20*np.log10(aol), alpha=0.06, color=NAVY)
    ax1.set_xlim(10, 1e8)
    ax1.set_ylim(0, 125)
    ax1.grid(True, which="both", alpha=0.25)
    ax1.set_xlabel("Frequency [Hz]")
    ax1.set_ylabel("Magnitude [dB]")
    ax1.set_title("A. Open-Loop A_ol vs Closed-Loop Gains (CONCEPTUAL)", color=NAVY, fontsize=9.1)
    ax1.legend(loc="upper right", fontsize=6.9)

    fn = np.logspace(-2, 0.5, 300)
    mag_db = -10.0 * np.log10(1.0 + fn**2)
    ax2.semilogx(fn, mag_db, color=BLUE, lw=2.3, label="First-Order Closed-Loop Response")
    ax2.axhline(-0.5, color=TEAL, ls="--", lw=1.3, label="-0.5 dB Flatness ($f = 0.349\\,f_{-3\\mathrm{dB}}$)")
    ax2.axhline(-3.0, color=RED, ls=":", lw=1.4, label="-3.0 dB Cutoff ($f = 1.00\\,f_{-3\\mathrm{dB}}$)")
    ax2.plot(0.349, -0.5, "o", color=TEAL, ms=7)
    ax2.plot(1.0, -3.0, "s", color=RED, ms=7)
    ax2.annotate("G10: 1.248 MHz (-0.5 dB)\nG100: 1.112 MHz\nG1000: 289.5 kHz",
                 xy=(0.349, -0.5), xytext=(0.022, -2.0),
                 arrowprops=dict(arrowstyle="->", color=TEAL), fontsize=7.2, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.25", fc="#E6FFFA", ec=TEAL))
    ax2.annotate("G10: 3.139 MHz (-3 dB)\nG100: 2.797 MHz\nG1000: 817.4 kHz",
                 xy=(1.0, -3.0), xytext=(0.18, -3.3),
                 arrowprops=dict(arrowstyle="->", color=RED), fontsize=7.2, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.25", fc="#FFF5F5", ec=RED))
    ax2.set_xlim(0.015, 2.5)
    ax2.set_ylim(-5.5, 0.5)
    ax2.grid(True, which="both", alpha=0.25)
    ax2.set_xlabel("Normalized Frequency $f / f_{-3\\mathrm{dB}}$")
    ax2.set_ylabel("Normalized Gain [dB]")
    ax2.set_title("B. Why -0.5 dB Flatness Requires 2.86x Wider -3 dB BW", color=NAVY, fontsize=9.1)
    ax2.legend(loc="lower left", fontsize=6.9)
    save_fig(fig, "fig06_bode_and_flatness_concept.png")


def make_fig07():
    df = pd.read_csv(os.path.join(ROOT, "results", "tables", "phase14", "task04", "task04_zin_task02_verification.csv"))
    fig, ax = plt.subplots(figsize=(9.8, 4.4))
    styles = [
        ("T02_G10_Guarded_Bare", "CM", "Z_Per_Pin_Ohm", "o-", BLUE, "Guarded Bare CM per-pin ($C_{CM}=3.5$ pF)"),
        ("T02_G10_Guarded_Coax50pF", "CM", "Z_Per_Pin_Ohm", "s--", TEAL, "Guarded 50 pF Coax CM per-pin (44.7 MΩ @ 1k)"),
        ("T02_G10_Guarded_Bare", "DM", "Z_Total_Term_Ohm", "^-", RED, "Guarded Bare DM total ($C_{DM,btwn}=26.25$ pF)"),
        ("T02_G10_Guarded_Coax50pF", "DM", "Z_Total_Term_Ohm", "d:", AMBER, "Guarded 50 pF Coax DM total (51.25 pF)"),
    ]
    for cfg, exc, col, fmt, c, lbl in styles:
        sub = df[(df["Config"] == cfg) & (df["Excitation"] == exc)]
        ax.loglog(sub["Freq_Hz"], sub[col], fmt, color=c, lw=1.9, ms=5, label=lbl)
    ax.axhline(1e7, color=NAVY, ls="--", lw=1.6, label="PRD REQ-04 Ceiling (10 M$\\Omega$)")
    ax.annotate("REQ-04 Impossible @ 1 MHz:\nRequires $C \\leq 15.9\\,\\mathrm{fF}$\n(vs 3.5 pF bare CM = 45.4 k$\\Omega$)",
                xy=(1e6, 45368), xytext=(1.0e4, 1.8e7),
                arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.3), fontsize=7.8, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.3", fc="#FFF5F5", ec=RED))
    ax.set_xlim(0.08, 1.6e6)
    ax.set_ylim(1e3, 4e9)
    ax.grid(True, which="both", alpha=0.28)
    ax.set_xlabel("Frequency [Hz]")
    ax.set_ylabel("Input Impedance $|Z_{in}(f)|$ [$\\Omega$]")
    ax.set_title("Verified Task 02 Netlist Input Impedance (SIMULATED: Bare Guarded vs 50 pF Coax)", color=NAVY)
    ax.legend(loc="lower left", fontsize=7.5, framealpha=0.94)
    save_fig(fig, "fig07_zin_degradation_physics.png")


def make_fig08():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.6))
    fig.subplots_adjust(wspace=0.14)
    for ax in (ax1, ax2):
        ax.set_xlim(0, 10.4)
        ax.set_ylim(0, 6.4)
        ax.axis("off")

    ax1.set_title("A. Why Single-U3 + C_load Fails (CONCEPTUAL)", color=RED, pad=8, fontsize=9.2)
    t3, b3, o3 = opamp(ax1, 2.0, 3.85, w=0.95, h=0.60, label="U3\n211")
    box(ax1, 3.15, 3.4, 1.55, 0.90, "$Z_{o,U3}(f)$\n25-40 $\\Omega$", fc="#FED7D7", ec=RED, fs=7.2, bold=True)
    box(ax1, 5.15, 3.4, 1.45, 0.90, "$R_{iso}=22\\,\\Omega$", fc="#FEFCBF", ec=AMBER, fs=7.2, bold=True)
    box(ax1, 7.65, 1.85, 1.65, 0.95, "$C_{load}$\n50-1000 pF", fc=LGRAY, ec=NAVY, fs=7.2, bold=True)
    ax1.plot([o3[0], 3.15], [3.85, 3.85], color=NAVY, lw=1.5, zorder=2)
    ax1.plot([4.7, 5.15], [3.85, 3.85], color=NAVY, lw=1.5, zorder=2)
    ax1.plot([6.6, 8.48, 8.48], [3.85, 3.85, 2.80], color=NAVY, lw=1.5, zorder=2)
    ax1.plot([8.48, 8.48], [1.85, 1.40], color=NAVY, lw=1.5, zorder=2)
    ax1.plot([7.25, 7.25, 1.15, 1.15, b3[0]], [3.85, 5.25, 5.25, b3[1], b3[1]], color=BLUE, lw=1.3, zorder=2)
    box(ax1, 3.8, 5.00, 2.1, 0.52, "$R_{f1}=1\\,\\mathrm{k}\\Omega$ (from VOUT)", fc="white", ec=BLUE, fs=7.0)
    box(ax1, 0.3, 0.25, 9.6, 1.10,
        "• Output pole $f_p = 1/[2\\pi(Z_o + 22)C_L]$ adds up to $-90^\\circ$ lag\n"
        "• Voltage-only $L_{brk}$ misses reverse $T_i$ into $Z_o$ ($68.5^\\circ$ false PM)\n"
        "• Bidir Middlebrook proves G10 PM = $41.85^\\circ$ @ 50 pF, $11.5^\\circ$ @ 1 nF",
        fc="#FFF5F5", ec=RED, fs=7.0)

    ax2.set_title("B. How Option B U4 Dual-FB Fixes It (ACTUAL)", color=GREEN, pad=8, fontsize=9.2)
    box(ax2, 0.25, 3.35, 1.95, 1.05, "U3 OPA211\nClosed Locally\n@ U3_OUT", fc="#EBF8FF", ec=BLUE, fs=7.0, bold=True)
    box(ax2, 2.55, 3.25, 2.00, 1.25, "Pre Pole-Zero\n$R_{pre}=1.5\\,\\mathrm{k}\\Omega$\n$C_{pre}=22$ pF (33 ns)", fc="white", ec=TEAL, fs=6.8, bold=True)
    t4, b4, o4 = opamp(ax2, 5.75, 3.85, w=0.95, h=0.60, label="U4\n828", flip_inputs=True)
    box(ax2, 6.95, 3.40, 1.35, 0.90, "$R_{iso}=15\\,\\Omega$", fc="#C6F6D5", ec=GREEN, fs=7.1, bold=True)
    box(ax2, 8.70, 1.85, 1.45, 0.95, "$C_L$\n10p-1nF", fc=LGRAY, ec=NAVY, fs=7.1, bold=True)
    ax2.plot([2.2, 2.55], [3.85, 3.85], color=NAVY, lw=1.4, zorder=2)
    ax2.plot([4.55, b4[0]], [3.58, b4[1]], color=NAVY, lw=1.4, zorder=2)
    ax2.plot([o4[0], 6.95], [3.85, 3.85], color=NAVY, lw=1.4, zorder=2)
    ax2.plot([8.3, 9.42, 9.42], [3.85, 3.85, 2.80], color=NAVY, lw=1.4, zorder=2)
    ax2.plot([6.55, 6.55, 4.95, 4.95, t4[0]], [3.85, 4.88, 4.88, t4[1], t4[1]], color=RED, lw=1.3, zorder=2)
    ax2.text(5.75, 5.04, "$C_{u4\\_fb}=22$ pF (local)", fontsize=6.9, ha="center", color=RED, fontweight="bold")
    ax2.plot([8.52, 8.52, 4.75, 4.75, t4[0]], [3.85, 5.55, 5.55, t4[1], t4[1]], color=BLUE, lw=1.3, zorder=2)
    ax2.text(6.65, 5.72, "$R_{u4\\_fb}=1.5\\,\\mathrm{k}\\Omega$ (DC VOUT)", fontsize=6.9, ha="center", color=BLUE, fontweight="bold")
    box(ax2, 0.3, 0.25, 9.8, 1.10,
        "• $R_{u4\\_pre} C_{u4\\_pre} = R_{u4\\_fb} C_{u4\\_fb} = 33$ ns cancels dual-FB zero\n"
        "• Coupling U3<->U4 < 0.4%; MIMO $M_s \\leq 2.60$ dB across 10 pF-1 nF\n"
        "• Min eigenvalue PM >= 56.9 deg nom (>= 56.4 deg true-GBW +/-20%)",
        fc="#F0FFF4", ec=GREEN, fs=7.0)
    save_fig(fig, "fig08_cload_instability_and_dual_fb.png")


def make_fig09():
    df = pd.read_csv(os.path.join(ROOT, "results", "tables", "phase14", "task04", "task04_g10_cmrr_ablation.csv"))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.7), gridspec_kw={"width_ratios": [0.95, 1.35]})
    fig.subplots_adjust(wspace=0.56)

    ax1.set_xlim(0, 10)
    ax1.set_ylim(0, 6.2)
    ax1.axis("off")
    ax1.set_title("A. Why XU_CAL Z_out Degrades G10 1 MHz CMRR (EXACT)", color=RED, pad=8, fontsize=9.2)
    box(ax1, 0.2, 4.0, 2.5, 1.35, "Stage 1 (U1/U2)\nUnity CM Gain\n$V_{O1}=V_{O2}=V_{CM}$", fc="#EBF8FF", ec=BLUE, fs=6.9, bold=True)
    box(ax1, 3.25, 4.2, 2.25, 0.95, "$R_{in2}=2\\,\\mathrm{k}\\Omega$\n$R_{f2}=1\\,\\mathrm{k}\\Omega$", fc=LGRAY, ec=NAVY, fs=6.9)
    box(ax1, 6.05, 4.10, 3.7, 1.15, "Stage-2 CM Divider\nInjects $\\frac{Z_{ref}}{R_{in2}+R_{f2}} V_{CM}$", fc="#FFF5F5", ec=RED, fs=6.8, bold=True)
    box(ax1, 2.4, 1.8, 5.2, 1.4, "XU_CAL (OPA189, UGF=7.74 MHz)\nAt 1 MHz: $|Z_{out}| \\approx 12\\,\\Omega$\nRatio $12\\,\\Omega / 3000\\,\\Omega = 4\\times 10^{-3} \\Rightarrow 58$ dB!", fc="#FEFCBF", ec=AMBER, fs=6.8, bold=True)
    ax1.plot([2.7, 3.25], [4.68, 4.68], color=NAVY, lw=1.4)
    ax1.plot([5.5, 6.05], [4.68, 4.68], color=NAVY, lw=1.4)
    ax1.annotate("", xy=(4.35, 4.2), xytext=(4.8, 3.2), arrowprops=dict(arrowstyle="->", color=RED, lw=1.5))
    box(ax1, 0.2, 0.15, 9.5, 1.25,
        "Task 04 Fix: Bypass REF_BUF (22 uF||100n + DualFB)\nOR swap XU_CAL to OPA211 (48.6 MHz)\n"
        "Lifts N=500 SPICE MC 1 MHz Yield (>= 60 dB): 25.8% -> 99.8%!",
        fc="#F0FFF4", ec=GREEN, fs=6.8, bold=True)

    keep = [
        ("1_Nominal_G10_Baseline", "1. Baseline (OPA189 XU_CAL)"),
        ("3_U4_Removed_22R", "3. Remove U4 Buffer"),
        ("5_Ideal_U3_DiffAmp_VCVS", "5. Ideal Stage-2 U3 (1e7)"),
        ("6_Ideal_U1_U2_Stage1_VCVS", "6. Ideal Stage-1 U1/U2"),
        ("10_REF_BUF_AC_Gnd_10uF", "10. AC Ground REF_BUF"),
        ("11_REF_BUF_DualFB_22uF_Fix", "11. 22uF+4.7R DualFB Fix"),
        ("13_XU_CAL_OPAx211_Unbypassed", "13. Swap XU_CAL -> OPA211"),
    ]
    sub = df[df["Ablation_Case"].isin([k[0] for k in keep])].set_index("Ablation_Case").loc[[k[0] for k in keep]]
    lbls = [k[1] for k in keep]
    vals = sub["CMRR_1MHz_dB"].values
    colors = [RED if v < 60.0 else GREEN for v in vals]
    y_pos = np.arange(len(vals))[::-1]
    ax2.barh(y_pos, vals, color=colors, edgecolor=NAVY, height=0.62)
    ax2.axvline(60.0, color=NAVY, ls="--", lw=1.5, label="PRD Target (60 dB)")
    for yp, v in zip(y_pos, vals):
        ax2.text(v + 1.0, yp, f"{v:.2f} dB", va="center", fontsize=7.5, fontweight="bold")
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(lbls, fontsize=7.5)
    ax2.set_xlim(0, 114)
    ax2.set_xlabel("G10 Deterministic CMRR at 1 MHz [dB]")
    ax2.set_title("B. Task 04 Root-Cause Ablation Proof (SIMULATED)", color=NAVY, pad=8, fontsize=9.2)
    ax2.grid(True, axis="x", alpha=0.28)
    ax2.legend(loc="lower right", fontsize=7.3)
    save_fig(fig, "fig09_cmrr_refbuf_ablation.png")


def make_fig10():
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 5.5), gridspec_kw={"height_ratios": [1.0, 1.3]})
    fig.subplots_adjust(hspace=0.34)

    ax1.set_xlim(0, 12.2)
    ax1.set_ylim(0, 3.0)
    ax1.axis("off")
    ax1.set_title("A. Bipolar Offset Calibration Chain (AD5542A + 10k/1uF LPF + REF_BUF Isolation)", color=NAVY, pad=6, fontsize=9.3)
    blocks = [
        (0.2, 1.9, "ADR4525B\n+2.500 V Ref\n(160 nV/rtHz)", "#FEFCBF", AMBER),
        (2.45, 1.9, "XU_REFBUF\nOPA189\nKelvin Buffer", "#EBF8FF", BLUE),
        (4.7, 1.9, "AD5542A\n16b Bipolar DAC\n(±2.500 V)", "#F0FFF4", GREEN),
        (6.95, 1.9, "Divider 7k:1k\n±312.5 mV\n(9.54 uV/LSB)", LGRAY, SLATE),
        (9.2, 1.9, "LPF 10k / 1uF\nfc = 14.6-15.9 Hz\n(-36.7 dB @ 1k)", "#E6FFFA", TEAL),
    ]
    for i, (bx, bw, txt, fc, ec) in enumerate(blocks):
        box(ax1, bx, 0.9, bw, 1.35, txt, fc=fc, ec=ec, fs=7.0, bold=True)
        if i < len(blocks) - 1:
            ax1.annotate("", xy=(blocks[i+1][0], 1.57), xytext=(bx+bw, 1.57), arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.4))
    ax1.annotate("", xy=(11.35, 1.57), xytext=(11.1, 1.57), arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.4))
    box(ax1, 11.35, 0.9, 0.72, 1.35, "XU_CAL\nREF_BUF\n(ECO)", fc="#FED7D7", ec=RED, fs=6.5, bold=True)
    ax1.text(6.1, 0.35, "Isolated +5.0 V LT3045 rail holds 50 mV SPI bounce to 6.59 uV (1 kHz) / 0.0086 uV (1 MHz) vs 11.25 mV shared!",
             ha="center", fontsize=7.4, fontweight="bold", color=TEAL)

    rails = ["±11.4 V\n(-5% of 12V)", "±12.0 V\n(Nominal)", "±13.5 V\n(Intermed)", "±13.78 V\n(-5% of 14.5V)", "±15.0 V\n(Max Rail)"]
    vcm_max = [11.4 - 3.5, 12.0 - 3.5, 13.5 - 3.5, 13.78 - 3.5, 15.0 - 3.5]
    meas_pos10 = [7.90, 8.50, 9.999, 9.996, 9.999]
    x = np.arange(len(rails))
    w = 0.34
    ax2.bar(x - w/2, vcm_max, width=w, color="#BEE3F8", edgecolor=BLUE, label="OPA828 $V_{CM,max} = V_+ - 3.5\\,\\mathrm{V}$")
    ax2.bar(x + w/2, meas_pos10, width=w, color=[RED, RED, GREEN, GREEN, GREEN], edgecolor=NAVY, label="G10 Linear +10 V Output Achieved")
    ax2.axhline(1.0, color=SLATE, ls=":", lw=1.3, label="Literal PRD FS (±1.0 V) [±12V gives 8x margin]")
    ax2.axhline(10.0, color=GREEN, ls="--", lw=1.4, label="Extended Instrument Target (+10.0 V)")
    for xi, v in zip(x, meas_pos10):
        ax2.text(xi + w/2, v + 0.28, f"+{v:.2f} V", ha="center", fontsize=7.4, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(rails, fontsize=7.6)
    ax2.set_ylabel("Positive Linear Headroom / Output [V]")
    ax2.set_ylim(0, 13.5)
    ax2.set_title("B. OPA828 Unity-Gain ICMR Limit vs Supply Rails (SIMULATED Task 03 & Task 04)", color=NAVY, pad=6, fontsize=9.3)
    ax2.grid(True, axis="y", alpha=0.28)
    ax2.legend(loc="upper left", fontsize=7.0, ncol=2)
    save_fig(fig, "fig10_calibration_signal_flow.png")


def make_fig11():
    fig, ax = plt.subplots(figsize=(11.4, 5.5))
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    ax.set_title("Rev 1 4-Layer Precision PCB Floorplan & Guard / Ground Partition (CONCEPTUAL)", color=NAVY, pad=8)

    ax.add_patch(FancyBboxPatch((0.2, 0.2), 11.8, 5.7, boxstyle="round,pad=0.05", fc="#F7FAFC", ec=NAVY, lw=2.0))
    box(ax, 0.45, 3.35, 2.75, 2.25, "ZONE 1: Triax Inputs\nJ_INP / J_INN (Pomona)\n• L1/L2 AGND CUTOUT!\n• Driven SHLD_GUARD ring\n• Symm INP/INN (<=0.2 pF)\n• 1.5 pF PRTR + BAV199", fc="#E6FFFA", ec=TEAL, fs=6.7, bold=True)
    box(ax, 3.45, 3.35, 2.55, 2.25, "ZONE 2: High-Z U1/U2\n• Guard rings L1/L2\n• Slot keepout around\n  1 GOhm bias node\n• U1, U2 OPA211 close\n  to input RFI 22 pF C0G", fc="#EBF8FF", ec=BLUE, fs=6.7)
    box(ax, 3.45, 0.45, 2.55, 2.65, "ZONE 3 & 8: Gain Relays\n• SIL05-1A72 (>=15 mm\n  from Zone 1/2!)\n• Kelvin tap lines only\n• PGND/DGND separated\n  by >=2 mm moat from\n  AGND signal core", fc=LGRAY, ec=SLATE, fs=6.6)
    box(ax, 6.25, 3.35, 2.65, 2.25, "ZONE 4: Stage-2 U3\n• LT5400-6 / Foil R's\n• L2 AGND 0.8x1.5 mm\n  cutout under INV3/NON3\n• <=6 mm feedback loops\n• 1% C0G Cf1=Cf2", fc="#F0FFF4", ec=GREEN, fs=6.7)
    box(ax, 9.15, 3.35, 2.60, 2.25, "ZONE 9: U4 + Output\n• U4 OPA828 + 1.5k/22p\n• 15 Ohm in-loop R_iso\n• J_OUT BNC (Direct\n  VOUT or DNP 49.9R\n  coax term pad)", fc="#FFF5F5", ec=RED, fs=6.7)
    box(ax, 6.25, 0.45, 2.65, 2.65, "ZONE 5-6: Cal & REF_BUF\n• ADR4525B -> AD5542A\n• WIMA 1 uF Film LPF\n• XU_CAL + 22uF/4.7R ECO\n• Isolated SPI/DGND\n  on bottom edge only", fc="#FFFBEB", ec=AMBER, fs=6.6)
    box(ax, 9.15, 0.45, 2.60, 2.65, "ZONE 10: Split Power\n• LT3045 (+14.5 V)\n• LT3094 (-14.5 V)\n• LT3045 (+5.0 V DAC)\n• 15uF + 1R/2.2uF PDN\n• Single Star AGND/PGND\n  & Chassis RF Tie", fc="#FFFFFF", ec=NAVY, fs=6.6, bold=True)

    ax.annotate("", xy=(3.45, 4.5), xytext=(3.20, 4.5), arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.6))
    ax.annotate("", xy=(6.25, 4.5), xytext=(6.00, 4.5), arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.6))
    ax.annotate("", xy=(9.15, 4.5), xytext=(8.90, 4.5), arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.6))
    ax.annotate("", xy=(7.55, 3.35), xytext=(7.55, 3.10), arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.5))
    save_fig(fig, "fig11_pcb_layout_concept.png")


def make_fig12():
    fig, ax = plt.subplots(figsize=(11.6, 4.8))
    ax.set_xlim(0, 12.6)
    ax.set_ylim(0, 5.2)
    ax.axis("off")
    ax.set_title("AFE-PRD-001 Chronological Engineering Evolution & Defect Resolution Timeline (Phases 1-14)", color=NAVY, pad=8)

    stages = [
        (0.2, 1.85, "Phases 1-10\nArch Selection", "Selected 3-op-amp\nOPA211 over OPA828\n(noise) & INA849;\nexposed -0.82% G1000\n& +16 dB guard peak", "#EBF8FF", BLUE),
        (2.25, 1.85, "Phase 11 Audit\n& Phase 12 Fixes", "Invented Kelvin Tap\nSteering (-0.006%),\nAD5542A bipolar cal,\nC_gbw=470pF guard,\n& Cf Stage-2 comp", "#F0FFF4", GREEN),
        (4.3, 1.85, "Phase 13 & P14 T01\nMiddlebrook Audit", "Recovered omitted 22R;\nproved L_brk (68.5d)\nmasked 41.85d PM @ 50p\n& 11.5d @ 1nF G10;\nframed CR-001 Zin", "#FFF5F5", RED),
        (6.35, 1.85, "Phase 14 Task 02\nU4 Buffer Synth", "Added decoupled U4\nOPA828 (1.5k||22p +\n15R): >=56.9d PM to\n1nF, 0 dB peak, zero\n49.9R divider loss", "#FEFCBF", AMBER),
        (8.4, 1.85, "Phase 14 Task 03\nMIMO & Headroom", "Proved 2x2 L(s) stable\n(<0.4% coupling); found\nOPA828 +8.5V clip on\n±12V; proposed Opt B", "#E6FFFA", TEAL),
        (10.45, 1.85, "Phase 14 T04 & Final\nClosure Freeze", "Exposed C_C1->C_C5,\ntraced G10 1M CMRR to\nXU_CAL (99.8% MC),\nsized ±14.5V/+5V PSU", LGRAY, NAVY),
    ]
    for i, (sx, sw, title, body, fc, ec) in enumerate(stages):
        box(ax, sx, 3.55, sw, 0.95, title, fc=ec, ec=ec, tc="white", fs=7.1, bold=True)
        box(ax, sx, 1.05, sw, 2.35, body, fc=fc, ec=ec, fs=6.7)
        if i < len(stages) - 1:
            ax.annotate("", xy=(stages[i+1][0], 4.02), xytext=(sx+sw, 4.02), arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.6))

    box(ax, 0.2, 0.15, 12.1, 0.68,
        "FINAL VERDICT: Option B Conditionally Frozen (Rev 1 PCB Ready w/ 3 ECOs + CR-001/002)  |  HARDWARE-VERIFIED = NONE (Pre-Bench Gate)",
        fc="#FFFBEB", ec=NAVY, lw=1.2, fs=7.7, bold=True)
    save_fig(fig, "fig12_project_evolution_timeline.png")


if __name__ == "__main__":
    make_fig01()
    make_fig02()
    make_fig03()
    make_fig04()
    make_fig05()
    make_fig06()
    make_fig07()
    make_fig08()
    make_fig09()
    make_fig10()
    make_fig11()
    make_fig12()
    print("All 12 figures generated cleanly.")
