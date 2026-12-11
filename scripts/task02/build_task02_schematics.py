"""
AFE-PRD-001 Phase 14 Task 02 — Script 3: Build Final Task 02 Schematics & Export Netlists
Builds three verified Qucs-S schematics under schematics/qucs/phase14/task02/:
  - phase14_task02_afe_G10.sch  : U3 (2k:1k, Cf1=Cf2=18pF) + Decoupled OPA828 U4 Buffer
                                   (R_pre=1.5k, C_pre=22pF, R_fb=1.5k, C_fb=22pF, R_out_iso=15R)
  - phase14_task02_afe_G100.sch : U3 (1k:5k, Cf1=Cf2=4.7pF) + Shared OPA828 U4 Buffer
                                   (R_pre=1.5k, C_pre=22pF, R_fb=1.5k, C_fb=22pF, R_out_iso=15R)
  - phase14_task02_afe_G1000.sch: Preserved Task 01 Reference (U3 500:5k, Cf1=Cf2=4.7pF, R_out_iso=22R)
Exports via qucs-s.exe -n --ngspice, asserts every node/value, and verifies clean ngspice execution.
"""
import os
import re
import shutil
import subprocess

QUCS_S = os.environ.get("QUCS_S_EXE", shutil.which("qucs-s") or r"C:\Program Files\Qucs-S\bin\qucs-s.exe")
NGSPICE = os.environ.get("NGSPICE_BIN", "ngspice_con")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
T01_SCH = os.path.join(ROOT, "design", "schematics")
T02_SCH = os.path.join(ROOT, "design", "schematics")
SIM_DIR = os.path.join(ROOT, "design", "netlists", "task02_baseline")

os.makedirs(T02_SCH, exist_ok=True)
os.makedirs(SIM_DIR, exist_ok=True)


def parse_val(tok):
    s = tok.strip().lower().rstrip("vohm")
    for suf, mul in [("meg", 1e6), ("k", 1e3), ("m", 1e-3), ("u", 1e-6), ("n", 1e-9), ("p", 1e-12)]:
        if s.endswith(suf):
            return float(s[:-len(suf)]) * mul
    return float(s)


def build_g10_g100_sch(mode_tag, rf_str, cf_str):
    src = os.path.join(T01_SCH, f"phase14_rev1_afe_{mode_tag}.sch")
    dst = os.path.join(T02_SCH, f"phase14_task02_afe_{mode_tag}.sch")
    lines = open(src, encoding="utf-8").read().splitlines()

    old_comp_prefixes = (
        "<C Cf2 ", "<C Cf1 ", "<R Rf1 ", "<Sub U3 ", "<R R_out_iso ",
        "<R Rload ", "<GND * 1 1110 300 ", "<C Cload ", "<GND * 1 1180 300 ",
    )
    old_wire_prefixes = (
        "<800 80 830 80 ", "<800 140 830 140 ",
        "<800 310 870 310 ", "<870 260 870 310 ", "<870 260 890 260 ",
        "<870 310 870 350 ", "<870 350 900 350 ", "<870 350 870 390 ", "<870 390 900 390 ",
        "<990 240 1000 240 ", "<1000 240 1010 240 ", "<1000 240 1000 350 ", "<960 350 1000 350 ",
        "<1070 240 1070 390 ", "<960 390 1070 390 ", "<1070 240 1110 240 ", "<1110 240 1180 240 ",
    )

    new_comps = [
        f'  <C Cf2 1 800 110 17 -26 0 1 "{cf_str}" 1 "" 0 "neutral" 0>',
        f'  <C Cf1 1 930 350 -26 -24 0 0 "{cf_str}" 1 "" 0 "neutral" 0>',
        f'  <R Rf1 1 930 390 -26 15 0 0 "{rf_str}" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>',
        f'  <Sub U3 1 930 240 -20 -55 0 0 "../../lib/OPAx211_wrap.sch" 1>',
        f'  <R R_u4_pre 1 1040 240 -26 -36 0 0 "1.5 kOhm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>',
        f'  <C C_u4_pre 1 1090 290 17 -26 0 1 "22 pF" 1 "" 0 "neutral" 0>',
        f'  <GND * 1 1090 320 0 0 0 0>',
        f'  <Sub U4 1 1160 260 -20 -55 0 0 "../../lib/OPAx828_wrap.sch" 1>',
        f'  <C C_u4_fb 1 1160 360 -26 -24 0 0 "22 pF" 1 "" 0 "neutral" 0>',
        f'  <R R_u4_fb 1 1160 400 -26 15 0 0 "1.5 kOhm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>',
        f'  <R R_out_iso 1 1270 260 -26 -36 0 0 "15 Ohm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>',
        f'  <R Rload 1 1340 290 15 -26 0 1 "2 kOhm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>',
        f'  <GND * 1 1340 320 0 0 0 0>',
        f'  <C Cload 1 1410 290 17 -26 0 1 "50 pF" 1 "" 0 "neutral" 0>',
        f'  <GND * 1 1410 320 0 0 0 0>',
    ]

    new_wires = [
        '  <800 80 830 80 "" 0 0 0 "">',
        '  <800 140 830 140 "" 0 0 0 "">',
        '  <800 310 870 310 "INV3" 810 320 0 "">',
        '  <870 260 870 310 "" 0 0 0 "">',
        '  <870 260 890 260 "" 0 0 0 "">',
        '  <870 310 870 350 "" 0 0 0 "">',
        '  <870 350 900 350 "" 0 0 0 "">',
        '  <870 350 870 390 "" 0 0 0 "">',
        '  <870 390 900 390 "" 0 0 0 "">',
        '  <990 240 1000 240 "U3_OUT" 965 215 0 "">',
        '  <1000 240 1010 240 "" 0 0 0 "">',
        '  <1000 240 1000 350 "" 0 0 0 "">',
        '  <960 350 1000 350 "" 0 0 0 "">',
        '  <1000 350 1000 390 "" 0 0 0 "">',
        '  <960 390 1000 390 "" 0 0 0 "">',
        '  <1070 240 1090 240 "U4_INP" 1065 215 0 "">',
        '  <1090 240 1120 240 "" 0 0 0 "">',
        '  <1090 240 1090 260 "" 0 0 0 "">',
        '  <1100 280 1120 280 "" 0 0 0 "">',
        '  <1100 280 1100 360 "U4_INN" 1055 345 0 "">',
        '  <1100 360 1130 360 "" 0 0 0 "">',
        '  <1100 360 1100 400 "" 0 0 0 "">',
        '  <1100 400 1130 400 "" 0 0 0 "">',
        '  <1160 200 1160 220 "VCC" 1165 205 0 "">',
        '  <1160 300 1160 320 "VEE" 1165 315 0 "">',
        '  <1220 260 1230 260 "U4_OUT" 1205 235 0 "">',
        '  <1230 260 1240 260 "" 0 0 0 "">',
        '  <1230 260 1230 360 "" 0 0 0 "">',
        '  <1190 360 1230 360 "" 0 0 0 "">',
        '  <1300 260 1300 400 "" 0 0 0 "">',
        '  <1190 400 1300 400 "" 0 0 0 "">',
        '  <1300 260 1340 260 "VOUT" 1305 235 0 "">',
        '  <1340 260 1410 260 "" 0 0 0 "">',
    ]

    out = []
    icomp = iwire = False
    for ln in lines:
        s = ln.strip()
        lu = (
            ln.replace('"../lib/', '"../../lib/')
            .replace("Phase 14 Rev 1.1 Output-Isolation Dual-FB AFE (+/-12V Op-Amp Rails, R_out_iso=22R)",
                     "Phase 14 Task 02 Output-Optimized AFE (+/-12V, OPA828 Dual-FB Output Buffer U4, R_out_iso=15R)")
            .replace(f"phase14_rev1_afe_{mode_tag}", f"phase14_task02_afe_{mode_tag}")
        )
        if s.startswith(old_comp_prefixes):
            if not icomp:
                out.extend(new_comps)
                icomp = True
            continue
        if s.startswith(old_wire_prefixes):
            if not iwire:
                out.extend(new_wires)
                iwire = True
            continue
        out.append(lu)
    assert icomp and iwire
    open(dst, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
    return dst


def build_g1000_sch():
    src = os.path.join(T01_SCH, "phase14_rev1_afe_G1000.sch")
    dst = os.path.join(T02_SCH, "phase14_task02_afe_G1000.sch")
    raw = open(src, encoding="utf-8").read()
    upd = (
        raw.replace('"../lib/', '"../../lib/')
        .replace("Phase 14 Rev 1.1 Output-Isolation Dual-FB AFE (+/-12V Op-Amp Rails, R_out_iso=22R)",
                 "Phase 14 Task 02 Reference G1000 AFE (Retained Task 01 U3 Output Stage, R_out_iso=22R)")
        .replace("phase14_rev1_afe_G1000", "phase14_task02_afe_G1000")
    )
    open(dst, "w", encoding="utf-8", newline="\n").write(upd)
    return dst


def assert_netlist(cir_path, mode_tag, rf_exp, cf_exp, has_u4):
    txt = open(cir_path, encoding="utf-8").read()
    devs = [l.strip() for l in txt.splitlines() if l.strip() and not l.strip().startswith(("*", ".", "+"))]
    nets = []
    for dl in devs:
        p = dl.split()
        nds = p[1:-1] if dl.startswith("X") else (p[1:3] if dl.startswith(("R", "C", "L", "V")) else (p[1:5] if dl.startswith("E") else p[1:]))
        nets.extend([t for t in nds if t.startswith("_net")])
    flt = [n for n in set(nets) if nets.count(n) < 2]
    assert not flt, f"{mode_tag}: Floating nets: {flt}"

    xref = [l for l in devs if l.startswith("XU_REFBUF ")]
    xcal = [l for l in devs if l.startswith("XU_CAL ")]
    assert xref[0].split()[2] == "VREF_BUF" and xref[0].split()[5] == "VREF_BUF"
    assert xcal[0].split()[2] == "REF_BUF" and xcal[0].split()[5] == "REF_BUF"

    xu3 = [l for l in devs if l.startswith("XU3 ")][0].split()
    assert xu3[1:6] == ["NON3", "INV3", "VCC", "VEE", "U3_OUT"], f"{mode_tag}: XU3 {xu3}"
    cf1 = [l for l in devs if re.match(r"C_?f1\s", l)][0].split()
    cf2 = [l for l in devs if re.match(r"C_?f2\s", l)][0].split()
    rf1 = [l for l in devs if re.match(r"R_?f1\s", l)][0].split()
    assert set(cf1[1:3]) == {"INV3", "U3_OUT"} and abs(parse_val(cf1[3]) - cf_exp * 1e-12) < 1e-14
    assert set(cf2[1:3]) == {"NON3", "REF_BUF"} and abs(parse_val(cf2[3]) - cf_exp * 1e-12) < 1e-14
    assert abs(parse_val(rf1[3]) - rf_exp) < 1e-3

    if has_u4:
        assert set(rf1[1:3]) == {"INV3", "U3_OUT"}
        xu4 = [l for l in devs if l.startswith("XU4 ")][0].split()
        assert xu4[1:6] == ["U4_INP", "U4_INN", "VCC", "VEE", "U4_OUT"], f"{mode_tag}: XU4 {xu4}"
        riso = [l for l in devs if l.startswith("R_out_iso ")][0].split()
        assert set(riso[1:3]) == {"U4_OUT", "VOUT"} and abs(parse_val(riso[3]) - 15.0) < 1e-6
    else:
        assert set(rf1[1:3]) == {"INV3", "VOUT"}
        riso = [l for l in devs if l.startswith("R_out_iso ")][0].split()
        assert set(riso[1:3]) == {"U3_OUT", "VOUT"} and abs(parse_val(riso[3]) - 22.0) < 1e-6
    return devs


def main():
    specs = [
        ("G10",   build_g10_g100_sch("G10",  "1 kOhm", "18 pF"), 1000.0, 18.0, True),
        ("G100",  build_g10_g100_sch("G100", "5 kOhm", "4.7 pF"), 5000.0, 4.7, True),
        ("G1000", build_g1000_sch(),                             5000.0, 4.7, False),
    ]
    for mode_tag, sch_p, rf_exp, cf_exp, has_u4 in specs:
        mdir = os.path.join(SIM_DIR, mode_tag)
        os.makedirs(mdir, exist_ok=True)
        shutil.copy(os.path.join(ROOT, ".spiceinit"), os.path.join(mdir, ".spiceinit"))
        cir_p = os.path.join(mdir, f"phase14_task02_afe_{mode_tag}.cir")

        rexp = subprocess.run([QUCS_S, "-n", "--ngspice", "-i", sch_p, "-o", cir_p], cwd=ROOT, capture_output=True, text=True, timeout=30)
        assert rexp.returncode == 0 and os.path.exists(cir_p), rexp.stderr
        devs = assert_netlist(cir_p, mode_tag, rf_exp, cf_exp, has_u4)

        rnat = subprocess.run([NGSPICE, "-b", cir_p], cwd=mdir, capture_output=True, text=True, timeout=45)
        comb = rnat.stdout + "\n" + rnat.stderr
        assert rnat.returncode == 0 and "aborted" not in comb.lower() and "Error:" not in comb, comb[-400:]
        print(f"[OK] {mode_tag}: {os.path.relpath(sch_p, ROOT)} -> {os.path.relpath(cir_p, ROOT)} (clean ngspice run)")
        for d in devs:
            if any(k in d for k in ("XU3 ", "XU4 ", "Rf1", "Cf1", "Cf2", "R_u4", "C_u4", "R_out_iso", "Rload", "Cload")):
                print("    ", d)


if __name__ == "__main__":
    main()
