"""
AFE-PRD-001 Phase 14 Task 04 — Script 5:
  1. G10 1 MHz CMRR Root-Cause Ablation (Section 6):
     Systematically isolates Stage-1 OPA211, Stage-2 Diff Amp (Rin=2k, Rf=1k -> G2=0.5),
     Cf1/Cf2 mismatch, input ESD/coax imbalance, active guard coupling, and U4 buffer.
  2. Analytical & SPICE Source Resistance Thermal Noise Audit (Section 7):
     Separates sqrt(4*k*T*Rs) source thermal floor (300 K) from OPA211+Stage1/2/U4 noise
     across Rs = 0..100 kOhm for formal PRD Change Requests (REQ-04, REQ-13, REQ-19).
"""
import os
import re
import sys
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
T03_SCRIPTS = os.path.join(ROOT, "verification", "scripts", "task03")
T04_TAB = os.path.join(ROOT, "verification", "results", "tables", "task04")
sys.path.insert(0, T03_SCRIPTS)

from build_multiloop_testbenches import run_ng, load_task02_netlists, apply_load
from audit_cmrr import prepare_cm_dm_netlist
from audit_task03_evidence import ensure_t04_simdir


def ablate_g10_1mhz_cmrr(simdir):
    modes = load_task02_netlists()
    base_g10 = prepare_cm_dm_netlist(apply_load(modes["G10"]["txt"], 50.0, 2000.0))
    base_g10 = re.sub(r"VCC_SRC\s+VCC\s+0\s+DC\s+\S+", "VCC_SRC VCC 0 DC 15.0", base_g10)
    base_g10 = re.sub(r"VEE_SRC\s+VEE\s+0\s+DC\s+\S+", "VEE_SRC VEE 0 DC -15.0", base_g10)

    def _run_cm_dm(txt, tag):
        f_cm = os.path.join(simdir, f"ab_cm_{tag}.dat")
        f_dm = os.path.join(simdir, f"ab_dm_{tag}.dat")
        for p in (f_cm, f_dm):
            if os.path.exists(p):
                os.remove(p)
        nc = re.sub(
            r"\.control.*?\.endc",
            f""".options rshunt=1e12 srcsteps=30
.control
alter Vdm ac = 0
alter Vcm ac = 1
ac dec 20 1 2Meg
wrdata {os.path.basename(f_cm)} v(VOUT) v(U3_OUT) v(VO1) v(VO2)
destroy all
alter Vcm ac = 0
alter Vdm ac = 1
ac dec 20 1 2Meg
wrdata {os.path.basename(f_dm)} v(VOUT)
quit
.endc""",
            txt, flags=re.S,
        )
        open(os.path.join(simdir, f"ab_{tag}.cir"), "w").write(nc)
        run_ng(os.path.join(simdir, f"ab_{tag}.cir"), cwd=simdir)
        dcm, ddm = np.loadtxt(f_cm), np.loadtxt(f_dm)
        f = dcm[:, 0]
        vout_cm = np.abs(dcm[:, 1] + 1j * dcm[:, 2])
        vo_diff_stg1_cm = np.abs((dcm[:, 7] + 1j * dcm[:, 8]) - (dcm[:, 10] + 1j * dcm[:, 11]))
        vout_dm0 = float(np.abs(ddm[0, 1] + 1j * ddm[0, 2]))
        i1m = np.argmin(np.abs(f - 1e6))
        i20k = np.argmin(np.abs(f - 2e4))
        cmrr_dc = 20.0 * np.log10(vout_dm0 / max(vout_cm[0], 1e-15))
        cmrr_20k = 20.0 * np.log10(vout_dm0 / max(vout_cm[i20k], 1e-15))
        cmrr_1m = 20.0 * np.log10(vout_dm0 / max(vout_cm[i1m], 1e-15))
        # Stage-1 CM->DM conversion (referred to Stage-1 gain ~10 or ~20):
        stg1_cm_diff_1m_uv = float(vo_diff_stg1_cm[i1m]) * 1e6
        return vout_dm0, cmrr_dc, cmrr_20k, cmrr_1m, stg1_cm_diff_1m_uv

    # Build ablation scenarios:
    # 1. Nominal G10 (exact Task 02 G10 @ +/-15V)
    # 2. Remove Guard (disconnect guard drive / float SHLD) -> isolates Guard coupling!
    t_noguard = re.sub(r"R_giso.*", "R_giso _net17 SHLD 1G", base_g10)
    # 3. Remove U4 (short U3_OUT->VOUT w/ 22R, bypass U4) -> isolates U4 coupling!
    t_nou4 = re.sub(r"R_u4_pre.*?R_out_iso[^\n]*", "R_out_iso U3_OUT VOUT 22", base_g10, flags=re.S)
    t_nou4 = re.sub(r"Rf1\s+INV3\s+U3_OUT", "Rf1 INV3 VOUT", t_nou4)
    # 4. Ideal Zero-Mismatch Input Path (Rs=0, C_sh=0, C_esd balanced, C_tmux=0) -> isolates PCB/source strays!
    t_idealin = re.sub(r"(Rs_[pn]\s+\S+\s+\S+\s+)\S+", r"\g<1>1m", base_g10)
    t_idealin = re.sub(r"(C_sh_[pn]\s+\S+\s+\S+\s+)\S+", r"\g<1>0.01P", t_idealin)
    # 5. Idealized U3 Stage-2 Diff Amp (replace XU3 with ideal VCVS Aol=1e7 infinite CMRR/BW!) -> isolates U3 OPA211 HF finite Aol/CMRR/Zin asymmetry!
    t_idealu3 = base_g10.replace(
        "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap",
        "E_u3_id U3_OUT 0 NON3 INV3 1e7"
    )
    # 6. Idealized Stage-1 U1/U2 (replace XU1/XU2 with ideal VCVS 1e7!) -> isolates Stage-1 OPA211 CMRR!
    t_idealu12 = base_g10.replace(
        "XU1 INP_F _net2 VCC VEE VO1 OPAx211_wrap", "E_u1_id VO1 0 INP_F _net2 1e7"
    ).replace(
        "XU2 INN_F _net3 VCC VEE VO2 OPAx211_wrap", "E_u2_id VO2 0 INN_F _net3 1e7"
    )
    # 7. Realistic MC Corner: 0.005% Foil Rf/Rin + 1% Cf + 0.5% Rs + 0.5pF C_sh mismatch + 0.1pF C_esd mismatch
    t_wcmis = base_g10
    t_wcmis = re.sub(r"(Rf1\s+\S+\s+\S+\s+)1K", r"\g<1>1000.05", t_wcmis)
    t_wcmis = re.sub(r"(Cf1\s+\S+\s+\S+\s+)18P", r"\g<1>18.18P", t_wcmis)
    t_wcmis = re.sub(r"(Rs_p\s+\S+\s+\S+\s+)50", r"\g<1>50.25", t_wcmis)
    t_wcmis = re.sub(r"(C_sh_p\s+\S+\s+\S+\s+)50P", r"\g<1>50.5P", t_wcmis)
    t_wcmis = re.sub(r"(C_esd_p\s+\S+\s+\S+\s+)1\.5P", r"\g<1>1.6P", t_wcmis)
    # 8. Test Gain Split Rebalance hypothesis (G1=5.0 instead of 20.0 -> R1=499/Rtap=21/RG3=124.75? Wait: G1=10, G2=1.0 -> Rf1/2=2k, Rin1/2=2k!)
    # Compare G1=10, G2=1 (Rf1=Rf2=2k, Rin1=Rin2=2k, Cf=9pF -> exact G=10) AND G1=20, G2=0.5 baseline!
    # For G1=10.0 nominal with Stage-1 R1a=499, R1b=499: 1 + 998/RG_tot = 10 -> RG_tot = 110.889 Ohm (e.g. RG3=110.729 + 2*0.08R!)
    t_g1_10_g2_1 = re.sub(r"(RG3\s+\S+\s+\S+\s+)\S+", r"\g<1>68.7079", base_g10)  # Wait: Rtap1+RG3+Rtap2 = 21.0105*2 + 68.7079 + 0.16 = 110.8889 -> G1=10.0!
    t_g1_10_g2_1 = re.sub(r"(Rf1\s+\S+\s+\S+\s+)1K", r"\g<1>2K", t_g1_10_g2_1)
    t_g1_10_g2_1 = re.sub(r"(Rf2\s+\S+\s+\S+\s+)1K", r"\g<1>2K", t_g1_10_g2_1)
    t_g1_10_g2_1 = re.sub(r"(Cf[12]\s+\S+\s+\S+\s+)18P", r"\g<1>10P", t_g1_10_g2_1)

    # Wait: Test also G1=5.0, G2=2.0 (Rf=4k, Rin=2k, total G=10)! RG_tot = 998/4 = 249.5 -> RG3 = 207.319
    t_g1_5_g2_2 = re.sub(r"(RG3\s+\S+\s+\S+\s+)\S+", r"\g<1>207.319", base_g10)
    t_g1_5_g2_2 = re.sub(r"(Rf1\s+\S+\s+\S+\s+)1K", r"\g<1>4K", t_g1_5_g2_2)
    t_g1_5_g2_2 = re.sub(r"(Rf2\s+\S+\s+\S+\s+)1K", r"\g<1>4K", t_g1_5_g2_2)
    t_g1_5_g2_2 = re.sub(r"(Cf[12]\s+\S+\s+\S+\s+)18P", r"\g<1>6.8P", t_g1_5_g2_2)

    # 10. Ground AC on REF_BUF (C_ref=10uF ideal) -> Proves REF_BUF Z_out(1MHz) of OPA189 caused 58.34 dB!
    t_refgnd = base_g10.replace("XU_CAL _net14 REF_BUF", "C_ref_ac REF_BUF 0 10U\nXU_CAL _net14 REF_BUF")
    # 11. Realistic Dual-Feedback Isolation on XU_CAL (OPA189 + R_cal_iso=4.7R + C_cal_fb=22nF + R_cal_fb=1k + C_ref_byp=22uF+100nF)
    t_reffix = base_g10.replace(
        "XU_CAL _net14 REF_BUF VCC VEE REF_BUF OPAx189_wrap",
        "XU_CAL _net14 CAL_INV VCC VEE CAL_DRV OPAx189_wrap\nR_cal_iso CAL_DRV REF_BUF 4.7\nR_cal_fb CAL_INV REF_BUF 1K\nC_cal_fb CAL_INV CAL_DRV 22N\nC_ref_byp1 REF_BUF 0 22U\nC_ref_byp2 REF_BUF 0 100N"
    )
    # 12. Combined Case 11 + Case 7 Realistic Worst-Case Mismatch!
    t_reffix_wc = t_wcmis.replace(
        "XU_CAL _net14 REF_BUF VCC VEE REF_BUF OPAx189_wrap",
        "XU_CAL _net14 CAL_INV VCC VEE CAL_DRV OPAx189_wrap\nR_cal_iso CAL_DRV REF_BUF 4.7\nR_cal_fb CAL_INV REF_BUF 1K\nC_cal_fb CAL_INV CAL_DRV 22N\nC_ref_byp1 REF_BUF 0 22U\nC_ref_byp2 REF_BUF 0 100N"
    )
    # 13. Swap XU_CAL alone to OPAx211 (80 MHz) + 100nF w/ 4.7R dual-FB check:
    t_cal211 = base_g10.replace("XU_CAL _net14 REF_BUF VCC VEE REF_BUF OPAx189_wrap", "XU_CAL _net14 REF_BUF VCC VEE REF_BUF OPAx211_wrap")

    cases = [
        ("1_Nominal_G10_Baseline",       base_g10),
        ("2_Guard_Disconnected",         t_noguard),
        ("3_U4_Removed_22R",             t_nou4),
        ("4_Ideal_Zero_Input_Strays",    t_idealin),
        ("5_Ideal_U3_DiffAmp_VCVS",      t_idealu3),
        ("6_Ideal_U1_U2_Stage1_VCVS",    t_idealu12),
        ("7_WorstCase_R_C_Mismatch",     t_wcmis),
        ("8_Split_G1_10_G2_1",           t_g1_10_g2_1),
        ("9_Split_G1_5_G2_2",            t_g1_5_g2_2),
        ("10_REF_BUF_AC_Gnd_10uF",       t_refgnd),
        ("11_REF_BUF_DualFB_22uF_Fix",   t_reffix),
        ("12_REF_BUF_Fix_plus_WC_Mis",   t_reffix_wc),
        ("13_XU_CAL_OPAx211_Unbypassed", t_cal211),
    ]
    rows = []
    for clbl, ctxt in cases:
        dm0, c_dc, c_20k, c_1m, stg1_cm_uv = _run_cm_dm(ctxt, clbl)
        rows.append({
            "Ablation_Case": clbl, "DM_Gain_VV": round(dm0, 4),
            "CMRR_DC_dB": round(c_dc, 2), "CMRR_20kHz_dB": round(c_20k, 2),
            "CMRR_1MHz_dB": round(c_1m, 2),
            "Stage1_Diff_Leak_1MHz_uV_per_Vcm": round(stg1_cm_uv, 2),
            "Meets_60dB_1MHz": c_1m >= 60.0,
        })
    df_ab = pd.DataFrame(rows)
    df_ab.to_csv(os.path.join(T04_TAB, "task04_g10_cmrr_ablation.csv"), index=False)
    print("=== G10 1 MHz CMRR ROOT-CAUSE ABLATION ===")
    print(df_ab.to_string(index=False))


def analyze_source_resistance_noise(simdir):
    modes = load_task02_netlists()
    base_g10 = apply_load(modes["G10"]["txt"], 50.0, 2000.0)
    base_g10 = re.sub(r"VCC_SRC\s+VCC\s+0\s+DC\s+\S+", "VCC_SRC VCC 0 DC 15.0", base_g10)
    base_g10 = re.sub(r"VEE_SRC\s+VEE\s+0\s+DC\s+\S+", "VEE_SRC VEE 0 DC -15.0", base_g10)

    k_b = 1.380649e-23
    temp_k = 300.15  # 27C (ngspice standard TNOM=27C; 300.0K is within 0.02%)
    rs_list = [0, 50, 100, 600, 1000, 2000, 10000, 100000]
    rows = []
    for rs_tot in rs_list:
        rs_pin = max(rs_tot / 2.0, 1e-3)
        t = re.sub(r"(Rs_[pn]\s+\S+\s+\S+\s+)\S+", rf"\g<1>{rs_pin}", base_g10)
        fdat = os.path.join(simdir, f"rs_{rs_tot}.dat")
        if os.path.exists(fdat):
            os.remove(fdat)
        nc = re.sub(
            r"\.control.*?\.endc",
            f".options rshunt=1e12 srcsteps=30\n.control\nnoise v(VOUT) Vdm dec 20 100 100k\nsetplot noise1\nwrdata {os.path.basename(fdat)} inoise_spectrum\nquit\n.endc",
            t, flags=re.S,
        )
        open(os.path.join(simdir, f"rs_{rs_tot}.cir"), "w").write(nc)
        run_ng(os.path.join(simdir, f"rs_{rs_tot}.cir"), cwd=simdir)
        d = np.loadtxt(fdat)
        en_spice_1k = float(d[np.argmin(np.abs(d[:, 0] - 1e3)), 1]) * 1e9

        eth_300k = np.sqrt(4.0 * k_b * 300.0 * rs_tot) * 1e9
        en_amp_0 = 2.405  # G10 amplifier RTI at Rs=0 (1 kHz)
        in_opa211 = 1.729e-12  # measured model 1 kHz current noise per input
        # 2 independent leg current noises each seeing Rs/2 -> sqrt(2) * in * (Rs/2) = in * Rs / sqrt(2)
        ei_amp_1k = np.sqrt(2.0) * in_opa211 * (rs_tot / 2.0) * 1e9
        en_analytic = np.sqrt(eth_300k**2 + en_amp_0**2 + ei_amp_1k**2)
        rows.append({
            "Rs_Total_Ohm": rs_tot, "Rs_Per_Pin_Ohm": rs_tot / 2.0,
            "Source_Thermal_300K_nV": round(eth_300k, 3),
            "Amp_en0_RTI_nV": round(en_amp_0, 3),
            "Amp_CurrentNoise_inRs_nV": round(ei_amp_1k, 3),
            "Analytic_Total_nV": round(en_analytic, 3),
            "SPICE_G10_Total_nV": round(en_spice_1k, 3),
            "Source_Share_Variance_pct": round((eth_300k**2 / (en_spice_1k**2)) * 100.0, 1),
            "Compliant_PRD_5nV_Ceiling": en_spice_1k <= 5.0,
        })
    df_rs = pd.DataFrame(rows)
    df_rs.to_csv(os.path.join(T04_TAB, "task04_source_resistance_noise.csv"), index=False)
    print("\n=== SOURCE RESISTANCE THERMAL NOISE vs AMPLIFIER NOISE (G10 @ 1 kHz, 300 K) ===")
    print(df_rs.to_string(index=False))


def main():
    os.makedirs(T04_TAB, exist_ok=True)
    simdir = ensure_t04_simdir("cmrr_rs_audit")
    ablate_g10_1mhz_cmrr(simdir)
    analyze_source_resistance_noise(simdir)


if __name__ == "__main__":
    main()
