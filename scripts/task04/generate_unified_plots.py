"""
AFE-PRD-001 — Unified Schematic & Verification Plot Generator
==============================================================
Generates publication-grade figures under `results/plots/unified/`:
  1. AFE_PRD_001_Rev1_Total_schematic.png   (Exact vector rendering from .sch)
  2. AFE_PRD_001_Subsystems_detail.png      (Modular subsystem .sch sheet views)
  3. unified_vs_task04_bode_overlay.png     (AC Gain & Phase vs Task 04)
  4. unified_cmrr_and_noise_overlay.png     (CMRR(f) & RTI Noise Spectral Density)
  5. unified_transient_step_and_swing.png   (Step settling, Sine & Swing headroom)
"""
import os
import re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
QUCS_DIR = os.path.join(ROOT, "design", "schematics")
SUB_DIR = os.path.join(QUCS_DIR, "subsystems")
PLOT_DIR = os.path.join(ROOT, "results", "plots", "unified")
CACHE_PATH = os.path.join(ROOT, "_sim_work", "unified", "plot_cache.npy")

os.makedirs(PLOT_DIR, exist_ok=True)


def parse_sch(path):
    txt = open(path, encoding="utf-8").read()
    def sec(tag):
        m = re.search(rf"<{tag}>(.*?)</{tag}>", txt, re.S)
        return [l.strip() for l in m.group(1).splitlines() if l.strip()] if m else []
    return {
        "symbol": sec("Symbol"),
        "comps": sec("Components"),
        "wires": sec("Wires"),
        "paints": sec("Paintings"),
    }


def parse_symbol_box(sub_path):
    d = parse_sch(sub_path)
    ports = []
    lines = []
    texts = []
    for l in d["symbol"]:
        if l.startswith("<.PortSym "):
            p = l[1:-1].split()
            ports.append((int(p[1]), int(p[2]), int(p[3]), int(p[4])))
        elif l.startswith("<Line "):
            p = l[1:-1].split()
            lines.append((int(p[1]), int(p[2]), int(p[3]), int(p[4]), p[5]))
        elif l.startswith("<Text "):
            m = re.match(r'<Text\s+(-?\d+)\s+(-?\d+)\s+(\d+)\s+(#[0-9a-fA-F]+)\s+\d+\s+"([^"]*)">', l)
            if m:
                texts.append((int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4), m.group(5)))
    return ports, lines, texts


def render_sch_on_ax(ax, sch_path, base_dir, title_override=None, is_top=False):
    d = parse_sch(sch_path)
    ax.set_facecolor("#fefcf5")
    ax.invert_yaxis()

    # Track bounds
    xs, ys = [], []

    # 1. Paintings
    for p in d["paints"]:
        if p.startswith("<Rectangle "):
            tok = p[1:-1].split()
            x, y, w, h, col = int(tok[1]), int(tok[2]), int(tok[3]), int(tok[4]), tok[5]
            ls = "--" if tok[7] == "2" else "-"
            lw = float(tok[6]) * 0.8
            rect = patches.Rectangle((x, y), w, h, fill=False, edgecolor=col, linestyle=ls, linewidth=lw, zorder=1)
            ax.add_patch(rect)
            xs.extend([x, x + w]); ys.extend([y, y + h])
        elif p.startswith("<Line "):
            tok = p[1:-1].split()
            x1, y1, dx, dy, col = int(tok[1]), int(tok[2]), int(tok[3]), int(tok[4]), tok[5]
            ax.plot([x1, x1 + dx], [y1, y1 + dy], color=col, lw=1.0, zorder=1)
        elif p.startswith("<Text "):
            m = re.match(r'<Text\s+(-?\d+)\s+(-?\d+)\s+(\d+)\s+(#[0-9a-fA-F]+)\s+\d+\s+"([^"]*)">', p)
            if m:
                tx, ty, sz, col, s = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4), m.group(5)
                fs = max(4.5, sz * (0.58 if is_top else 0.72))
                ax.text(tx, ty, s, fontsize=fs, color=col, fontweight="bold" if sz >= 10 else "normal", va="top", zorder=5)

    # 2. Wires
    for w in d["wires"]:
        m = re.match(r'<(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+"([^"]*)"\s+(-?\d+)\s+(-?\d+)', w)
        if m:
            x1, y1, x2, y2, lbl, lx, ly = int(m[1]), int(m[2]), int(m[3]), int(m[4]), m[5], int(m[6]), int(m[7])
            ax.plot([x1, x2], [y1, y2], color="#1e3a8a", lw=1.1, zorder=2)
            xs.extend([x1, x2]); ys.extend([y1, y2])
            if lbl:
                ax.text(lx, ly, lbl, fontsize=5.2 if is_top else 6.0, color="#991b1b", fontweight="bold", va="bottom", zorder=6)

    # 3. Components
    for c in d["comps"]:
        tok = c[1:-1].split()
        ctype = tok[0]
        cname = tok[1]
        if ctype in (".DC", ".AC", ".NOISE", ".TR", "Eqn", "SPICEINIT"):
            cx, cy = int(tok[3]), int(tok[4])
            lbl = f"{ctype} {cname}"
            rect = patches.Rectangle((cx, cy), 105, 42, facecolor="#eff6ff", edgecolor="#1d4ed8", lw=0.9, zorder=3)
            ax.add_patch(rect)
            ax.text(cx + 6, cy + 16, lbl, fontsize=5.3, color="#1e3a8a", fontweight="bold", va="top", zorder=5)
            continue

        cx, cy = int(tok[3]), int(tok[4])
        xs.append(cx); ys.append(cy)

        if ctype == "GND":
            ax.plot([cx, cx], [cy, cy + 8], color="#0f172a", lw=1.0, zorder=3)
            ax.plot([cx - 10, cx + 10], [cy + 8, cy + 8], color="#0f172a", lw=1.2, zorder=3)
            ax.plot([cx - 6, cx + 6], [cy + 12, cy + 12], color="#0f172a", lw=1.0, zorder=3)
        elif ctype == "Port":
            ax.add_patch(patches.Circle((cx, cy), 6, facecolor="#fef08a", edgecolor="#854d0e", lw=1.0, zorder=4))
            ax.text(cx + (10 if tok[7] == "2" else -36), cy - 3, cname, fontsize=6.2, fontweight="bold", color="#854d0e", zorder=6)
        elif ctype == "Sub":
            m_sub = re.search(r'"([^"]+\.sch)"', c)
            if m_sub:
                sub_p = os.path.normpath(os.path.join(base_dir, m_sub.group(1)))
                ports, slines, stexts = parse_symbol_box(sub_p)
                for x1, y1, dx, dy, scol in slines:
                    ax.plot([cx + x1, cx + x1 + dx], [cy + y1, cy + y1 + dy], color=scol, lw=1.2, zorder=3)
                for stx, sty, ssz, scol, stxt in stexts:
                    # Shift title away from center middle port labels cleanly in rendered preview
                    y_off = sty - 16 if any(py == 0 for _, py, _, _ in ports) else sty
                    ax.text(cx + stx, cy + y_off, stxt, fontsize=4.3 if is_top else 5.0, color=scol, fontweight="bold", va="top", zorder=5)
                ax.text(cx - 50, cy - 108 if is_top else cy - 52, cname, fontsize=5.2, color="#0f172a", fontweight="bold", zorder=6)
                for px, py, _, _, in ports:
                    ax.plot(cx + px, cy + py, "o", markersize=2.2, color="#0f172a", zorder=4)
        elif ctype == "R":
            rot = int(tok[8])
            val_m = re.search(r'"([^"]+)"', c)
            val = val_m.group(1) if val_m else ""
            if rot == 0:
                ax.plot([cx - 30, cx - 16], [cy, cy], color="#1e3a8a", lw=1.0)
                ax.plot([cx + 16, cx + 30], [cy, cy], color="#1e3a8a", lw=1.0)
                ax.add_patch(patches.Rectangle((cx - 16, cy - 6), 32, 12, facecolor="#ffffff", edgecolor="#0f172a", lw=1.0, zorder=3))
                ax.text(cx - 18, cy - 14, f"{cname}:{val}", fontsize=4.8, color="#0f172a", zorder=6)
            else:
                ax.plot([cx, cx], [cy - 30, cy - 16], color="#1e3a8a", lw=1.0)
                ax.plot([cx, cx], [cy + 16, cy + 30], color="#1e3a8a", lw=1.0)
                ax.add_patch(patches.Rectangle((cx - 6, cy - 16), 12, 32, facecolor="#ffffff", edgecolor="#0f172a", lw=1.0, zorder=3))
                ax.text(cx + 10, cy - 4, f"{cname}\n{val}", fontsize=4.8, color="#0f172a", va="center", zorder=6)
        elif ctype == "C":
            rot = int(tok[8])
            val_m = re.search(r'"([^"]+)"', c)
            val = val_m.group(1) if val_m else ""
            if rot == 0:
                ax.plot([cx - 30, cx - 4], [cy, cy], color="#1e3a8a", lw=1.0)
                ax.plot([cx + 4, cx + 30], [cy, cy], color="#1e3a8a", lw=1.0)
                ax.plot([cx - 4, cx - 4], [cy - 10, cy + 10], color="#0f172a", lw=1.4)
                ax.plot([cx + 4, cx + 4], [cy - 10, cy + 10], color="#0f172a", lw=1.4)
                ax.text(cx - 16, cy - 16, f"{cname}:{val}", fontsize=4.8, color="#0f172a", zorder=6)
            else:
                ax.plot([cx, cx], [cy - 30, cy - 4], color="#1e3a8a", lw=1.0)
                ax.plot([cx, cx], [cy + 4, cy + 30], color="#1e3a8a", lw=1.0)
                ax.plot([cx - 10, cx + 10], [cy - 4, cy - 4], color="#0f172a", lw=1.4)
                ax.plot([cx - 10, cx + 10], [cy + 4, cy + 4], color="#0f172a", lw=1.4)
                ax.text(cx + 10, cy - 4, f"{cname} {val}", fontsize=4.8, color="#0f172a", va="center", zorder=6)
        elif ctype in ("Vdc", "Vac"):
            val_m = re.search(r'"([^"]+)"', c)
            val = val_m.group(1) if val_m else ""
            ax.plot([cx, cx], [cy - 30, cy + 30], color="#1e3a8a", lw=1.0)
            ax.add_patch(patches.Circle((cx, cy), 13, facecolor="#fef9c3", edgecolor="#b45309", lw=1.1, zorder=3))
            ax.text(cx + 16, cy - 6, f"{cname}\n{val}", fontsize=5.0, color="#7c2d12", fontweight="bold", zorder=6)
        elif ctype == "VCVS":
            val_m = re.search(r'"([^"]+)"', c)
            val = val_m.group(1) if val_m else ""
            ax.add_patch(patches.Rectangle((cx - 18, cy - 16), 36, 32, facecolor="#f1f5f9", edgecolor="#334155", lw=1.0, zorder=3))
            ax.text(cx - 14, cy - 5, f"{cname}={val}", fontsize=4.8, color="#0f172a", zorder=6)
        elif ctype == "Diode":
            ax.plot([cx, cx], [cy - 30, cy + 30], color="#1e3a8a", lw=1.0)
            ax.add_patch(patches.Polygon([[cx - 8, cy + 8], [cx + 8, cy + 8], [cx, cy - 8]], facecolor="#fee2e2", edgecolor="#991b1b", lw=1.0, zorder=3))
            ax.plot([cx - 8, cx + 8], [cy - 8, cy - 8], color="#991b1b", lw=1.3, zorder=3)
            ax.text(cx + 10, cy, cname, fontsize=4.5, color="#991b1b", zorder=6)

    if is_top:
        ax.set_xlim(0, 2450)
        ax.set_ylim(1490, 0)
    else:
        pad = 60
        ax.set_xlim(min(xs) - pad, max(xs) + pad + 80)
        ax.set_ylim(max(ys) + pad, min(ys) - pad)
    ax.set_xticks([]); ax.set_yticks([])
    if title_override:
        ax.set_title(title_override, fontsize=10, fontweight="bold", color="#0f172a", pad=6)


def make_schematic_figures():
    # 1. Top-level schematic preview
    fig, ax = plt.subplots(figsize=(18, 11.2), dpi=220)
    render_sch_on_ax(ax, os.path.join(QUCS_DIR, "AFE_PRD_001_Rev1_Total.sch"), QUCS_DIR, is_top=True)
    # Also annotate Section 11 placeholder box neatly
    ax.text(1260, 1180, "Live Qucs-S Result Diagrams\n• AC Bode Gain (dB) & Phase (deg)\n• Transient VOUT (+/-1 Vpk @ 10 kHz)\n• DC OP Rails, REF_BUF & Noise Summary\n(Populates automatically on F2 in Qucs-S)",
            fontsize=8.5, color="#1e3a8a", bbox=dict(boxstyle="round,pad=0.5", facecolor="#eff6ff", edgecolor="#93c5fd"))
    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(PLOT_DIR, "AFE_PRD_001_Rev1_Total_schematic.png"), dpi=220)
    plt.close(fig)

    # 2. Subsystems 6-panel detail
    fig, axes = plt.subplots(3, 2, figsize=(18, 16), dpi=180)
    subs = [
        ("AFE_Input_Protection_RFI.sch", "1. Input Protection, BAV199 Clamps, TMUX6112 Zero-Cal & RFI"),
        ("AFE_Stage1_Kelvin_INA.sch", "2. Stage 1 Kelvin-Tap INA (U1/U2 OPA211 + SIL05 Relays)"),
        ("AFE_Stage2_Switched_DiffAmp.sch", "3. Stage 2 Switched Subtractor (U3 OPA211: G10/G100/G1000)"),
        ("AFE_Stage3_OPA828_Buffer.sch", "4. Stage 3 OPA828 Composite Buffer + 15 Ohm Isolation"),
        ("AFE_Offset_Calibration.sch", "5. ADR4525B + AD5542A Bipolar Offset DAC & Task 04 REF_BUF ECO"),
        ("AFE_Power_Management.sch", "6. Power Management: LT3045/LT3094 +/-14.5V, +5V & Star RC PDN"),
    ]
    for ax, (fname, title) in zip(axes.ravel(), subs):
        render_sch_on_ax(ax, os.path.join(SUB_DIR, fname), SUB_DIR, title_override=title, is_top=False)
    plt.suptitle("AFE-PRD-001 Rev 1 Hierarchical Subsystems (Parsed Directly from Qucs-S .sch Files)", fontsize=14, fontweight="bold", y=0.995)
    plt.tight_layout(rect=[0, 0, 1, 0.985])
    plt.savefig(os.path.join(PLOT_DIR, "AFE_PRD_001_Subsystems_detail.png"), dpi=180)
    plt.close(fig)


def make_result_plots():
    cache = np.load(CACHE_PATH, allow_pickle=True).item()
    colors = {"G10": "#1d4ed8", "G100": "#059669", "G1000": "#dc2626"}

    # Plot 3: Bode Magnitude & Phase Overlay (Unified vs Task 04)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 7.6), sharex=True, dpi=200)
    for m in ("G10", "G100", "G1000"):
        u, r = cache[m]["u"], cache[m]["r"]
        c = colors[m]
        ug_db = 20 * np.log10(u["gmag_arr"])
        rg_db = 20 * np.log10(r["gmag_arr"])
        ax1.semilogx(u["freq_arr"], ug_db, color=c, lw=2.2, label=f"{m} Unified (f-3dB={u['f_3db_mhz']:.3f} MHz)")
        ax1.semilogx(r["freq_arr"], rg_db, color=c, lw=1.4, ls="--", alpha=0.85, label=f"{m} Task 04 Ref (f-3dB={r['f_3db_mhz']:.3f} MHz)")
        ax2.semilogx(u["freq_arr"], u["phase_deg_arr"], color=c, lw=2.0, label=f"{m} Unified")
        ax2.semilogx(r["freq_arr"], r["phase_deg_arr"], color=c, lw=1.3, ls="--", alpha=0.85)
    ax1.set_ylabel("Differential Gain (dB)", fontweight="bold")
    ax1.set_title("AFE-PRD-001 Unified Schematic vs Task 04 Option B — AC Frequency Response (2 kΩ || 50 pF)", fontweight="bold")
    ax1.grid(True, which="both", alpha=0.3)
    ax1.legend(ncol=2, fontsize=8.5, loc="lower left")
    ax2.set_ylabel("Unwrapped Phase (deg)", fontweight="bold")
    ax2.set_xlabel("Frequency (Hz)", fontweight="bold")
    ax2.grid(True, which="both", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOT_DIR, "unified_vs_task04_bode_overlay.png"), dpi=200)
    plt.close(fig)

    # Plot 4: CMRR(f) and RTI Noise Density
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=200)
    for m in ("G10", "G100", "G1000"):
        cm = cache[m]["cmrr"]
        u = cache[m]["u"]
        r = cache[m]["r"]
        c = colors[m]
        ax1.semilogx(cm["cmrr_freq"], cm["cmrr_db"], color=c, lw=2.0,
                     label=f"{m} Det. (1M={cm['cmrr_1m_db']:.1f} dB)")
        ax2.loglog(u["n_freq"], u["ino_spec"] * 1e9, color=c, lw=2.1,
                   label=f"{m} Unified (1k={u['rti_1khz_nv']:.2f} nV/rtHz)")
        ax2.loglog(r["n_freq"], r["ino_spec"] * 1e9, color=c, lw=1.3, ls="--", alpha=0.8)
    ax1.axhline(60, color="#0f172a", ls=":", lw=1.4, label="PRD 1 MHz Target (60 dB)")
    ax1.annotate("Note: Deterministic matched curve;\nTask 04 1 MHz MC yield = 99.8% (G10),\n99.9% (G100), 100.0% (G1000)",
                 xy=(2e4, 72), fontsize=8, bbox=dict(boxstyle="round", facecolor="#f8fafc", edgecolor="#cbd5e1"))
    ax1.set_title("Deterministic CMRR vs Frequency (Nominal Matched)", fontweight="bold")
    ax1.set_xlabel("Frequency (Hz)", fontweight="bold"); ax1.set_ylabel("CMRR (dB)", fontweight="bold")
    ax1.set_ylim(50, 170); ax1.grid(True, which="both", alpha=0.3); ax1.legend(fontsize=8)

    ax2.axhline(5.0, color="#0f172a", ls=":", lw=1.4, label="PRD Target (<= 5 nV/rtHz)")
    ax2.axhline(1.287, color="#64748b", ls="-.", lw=1.2, label="100 Ohm Source Floor (1.29 nV/rtHz)")
    ax2.set_title("Input-Referred Voltage Noise Density (Unified vs Task 04)", fontweight="bold")
    ax2.set_xlabel("Frequency (Hz)", fontweight="bold"); ax2.set_ylabel("RTI Noise Density (nV/rtHz)", fontweight="bold")
    ax2.set_ylim(1.0, 20.0); ax2.grid(True, which="both", alpha=0.3); ax2.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOT_DIR, "unified_cmrr_and_noise_overlay.png"), dpi=200)
    plt.close(fig)

    # Plot 5: Transient Step Response & Rail Headroom Comparison
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=200)
    for m in ("G10", "G100", "G1000"):
        st = cache[m]["step"]
        c = colors[m]
        ax1.plot(st["t_step"] * 1e6, st["v_step"], color=c, lw=2.0,
                 label=f"{m}: OS={st['step_overshoot_pct']:.2f}%, ts(0.1%)={st['step_settle_01pct_us']:.3f} us")
    ax1.axhline(1.0, color="#0f172a", ls=":", lw=1.0)
    ax1.set_xlim(0.0, 2.2); ax1.set_ylim(-0.05, 1.15)
    ax1.set_title("1 V Output Step Response (2 kOhm || 50 pF, Zero Ringing)", fontweight="bold")
    ax1.set_xlabel("Time (us)", fontweight="bold"); ax1.set_ylabel("VOUT (V)", fontweight="bold")
    ax1.grid(True, alpha=0.3); ax1.legend(fontsize=8.5, loc="lower right")

    # Headroom bar chart
    labels = ["Nom +14.5V\n(2 kOhm)", "Nom -14.5V\n(2 kOhm)", "-5% +13.78V\n(600 Ohm)", "-5% -13.78V\n(600 Ohm)"]
    st10 = cache["G10"]["step"]
    vals = [st10["nom_14p5V_2K_max"], abs(st10["nom_14p5V_2K_min"]), st10["low_13p78V_600_max"], abs(st10["low_13p78V_600_min"])]
    bar_cols = ["#059669", "#1d4ed8", "#0284c7", "#0f766e"]
    bars = ax2.bar(labels, vals, color=bar_cols, width=0.52)
    ax2.axhline(10.0, color="#dc2626", ls="--", lw=1.6, label="Required Linear Swing (10.0 Vpk)")
    for b, v in zip(bars, vals):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.25, f"{v:.2f} V", ha="center", fontweight="bold", fontsize=9)
    ax2.set_ylim(0, 14.0)
    ax2.set_ylabel("|VOUT Clipping Limit| (V)", fontweight="bold")
    ax2.set_title("OPA828 Output Headroom Under +/-14.5V & -5% Supply Corner", fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.3); ax2.legend(fontsize=8.5)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOT_DIR, "unified_transient_step_and_swing.png"), dpi=200)
    plt.close(fig)


def main():
    make_schematic_figures()
    make_result_plots()
    print("[PLOTS COMPLETE] Written to:", PLOT_DIR)


if __name__ == "__main__":
    main()
